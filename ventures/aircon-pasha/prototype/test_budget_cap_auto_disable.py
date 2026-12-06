#!/usr/bin/env python3
"""budget_cap_auto_disable.pyのテスト(aircon-pasha版)。
billing-budget-cap-safeguard-design.md 3〜4節の挙動を検証する。"""

from __future__ import annotations

import base64
import json
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))

from budget_cap_auto_disable import (  # noqa: E402
    AUTO_DISABLE_THRESHOLD_RATIO,
    BILLING_ACCOUNT_NAME_ENV_VAR,
    BudgetAlert,
    BudgetAlertParseError,
    InMemoryBillingAccountProvider,
    get_budget_cap_auto_disable_runtime_dependencies,
    handle_budget_alert,
    main,
    parse_budget_alert_pubsub_message,
)


def _make_envelope(payload: dict) -> dict:
    encoded = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
    return {"message": {"data": encoded}}


class ParseBudgetAlertPubsubMessageTest(unittest.TestCase):
    def test_parses_valid_envelope(self) -> None:
        envelope = _make_envelope(
            {
                "budgetDisplayName": "aircon-pasha-budget",
                "alertThresholdExceeded": 1.0,
                "costAmount": 52000.0,
                "budgetAmount": 52000.0,
                "currencyCode": "JPY",
            }
        )
        alert = parse_budget_alert_pubsub_message(envelope)
        self.assertEqual(alert.budget_display_name, "aircon-pasha-budget")
        self.assertEqual(alert.alert_threshold_exceeded, 1.0)
        self.assertEqual(alert.currency_code, "JPY")

    def test_missing_message_data_raises(self) -> None:
        with self.assertRaises(BudgetAlertParseError):
            parse_budget_alert_pubsub_message({"message": {}})

    def test_non_json_data_raises(self) -> None:
        bad_envelope = {"message": {"data": base64.b64encode(b"not json").decode("ascii")}}
        with self.assertRaises(BudgetAlertParseError):
            parse_budget_alert_pubsub_message(bad_envelope)

    def test_missing_required_field_raises(self) -> None:
        envelope = _make_envelope({"budgetDisplayName": "aircon-pasha-budget"})
        with self.assertRaises(BudgetAlertParseError):
            parse_budget_alert_pubsub_message(envelope)

    def test_default_currency_code_is_jpy(self) -> None:
        envelope = _make_envelope(
            {
                "budgetDisplayName": "aircon-pasha-budget",
                "alertThresholdExceeded": 0.5,
                "costAmount": 26000.0,
                "budgetAmount": 52000.0,
            }
        )
        alert = parse_budget_alert_pubsub_message(envelope)
        self.assertEqual(alert.currency_code, "JPY")


class HandleBudgetAlertTest(unittest.TestCase):
    def _alert(self, ratio: float) -> BudgetAlert:
        return BudgetAlert(
            budget_display_name="aircon-pasha-budget",
            alert_threshold_exceeded=ratio,
            cost_amount=52000.0 * ratio,
            budget_amount=52000.0,
            currency_code="JPY",
        )

    def test_below_threshold_does_not_disable(self) -> None:
        provider = InMemoryBillingAccountProvider()
        result = handle_budget_alert(
            self._alert(0.9),
            billing_account_name="billingAccounts/XXXXXX-XXXXXX-XXXXXX",
            provider=provider,
        )
        self.assertFalse(result.disabled)
        self.assertEqual(provider.disabled_billing_account_names, [])

    def test_at_threshold_disables(self) -> None:
        provider = InMemoryBillingAccountProvider()
        result = handle_budget_alert(
            self._alert(AUTO_DISABLE_THRESHOLD_RATIO),
            billing_account_name="billingAccounts/XXXXXX-XXXXXX-XXXXXX",
            provider=provider,
        )
        self.assertTrue(result.disabled)
        self.assertEqual(
            provider.disabled_billing_account_names,
            ["billingAccounts/XXXXXX-XXXXXX-XXXXXX"],
        )

    def test_above_threshold_disables(self) -> None:
        provider = InMemoryBillingAccountProvider()
        result = handle_budget_alert(
            self._alert(1.5),
            billing_account_name="billingAccounts/XXXXXX-XXXXXX-XXXXXX",
            provider=provider,
        )
        self.assertTrue(result.disabled)

    def test_alert_for_different_budget_does_not_disable(self) -> None:
        """同一Pub/Subトピックを他Budget(他venture用等)と共有している場合を想定し、
        budget_display_nameが一致しないアラートではデタッチを呼ばないことを確認する。"""
        provider = InMemoryBillingAccountProvider()
        other_budget_alert = BudgetAlert(
            budget_display_name="some-other-venture-budget",
            alert_threshold_exceeded=1.0,
            cost_amount=52000.0,
            budget_amount=52000.0,
            currency_code="JPY",
        )
        result = handle_budget_alert(
            other_budget_alert,
            billing_account_name="billingAccounts/XXXXXX-XXXXXX-XXXXXX",
            provider=provider,
        )
        self.assertFalse(result.disabled)
        self.assertEqual(provider.disabled_billing_account_names, [])

    def test_duplicate_alert_after_disable_is_idempotent(self) -> None:
        """Pub/Subのat-least-once配信による同一アラートの再配信を想定し、
        2回目の呼び出しではdisable_billing_accountを再度呼ばないことを確認する。"""
        provider = InMemoryBillingAccountProvider()
        billing_account_name = "billingAccounts/XXXXXX-XXXXXX-XXXXXX"

        first_result = handle_budget_alert(
            self._alert(AUTO_DISABLE_THRESHOLD_RATIO),
            billing_account_name=billing_account_name,
            provider=provider,
        )
        second_result = handle_budget_alert(
            self._alert(AUTO_DISABLE_THRESHOLD_RATIO),
            billing_account_name=billing_account_name,
            provider=provider,
        )

        self.assertTrue(first_result.disabled)
        self.assertFalse(second_result.disabled)
        self.assertEqual(
            provider.disabled_billing_account_names,
            [billing_account_name],
        )


class GetBudgetCapAutoDisableRuntimeDependenciesTest(unittest.TestCase):
    def test_returns_in_memory_provider_and_env_billing_account_name(self) -> None:
        with mock.patch.dict(
            os.environ, {BILLING_ACCOUNT_NAME_ENV_VAR: "billingAccounts/XXXXXX-XXXXXX-XXXXXX"}
        ):
            deps = get_budget_cap_auto_disable_runtime_dependencies()
        self.assertIsInstance(deps["provider"], InMemoryBillingAccountProvider)
        self.assertEqual(deps["billing_account_name"], "billingAccounts/XXXXXX-XXXXXX-XXXXXX")

    def test_billing_account_name_defaults_to_empty_string(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(BILLING_ACCOUNT_NAME_ENV_VAR, None)
            deps = get_budget_cap_auto_disable_runtime_dependencies()
        self.assertEqual(deps["billing_account_name"], "")


class MainCloudEventEntryPointTest(unittest.TestCase):
    def _cloud_event_data(self, payload: dict) -> dict:
        """2nd gen Pub/Sub CloudEventの`.data`形式(MessagePublishedData)を模す。"""
        encoded = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
        return {"message": {"data": encoded}}

    def test_skips_disable_when_billing_account_name_env_var_unset(self) -> None:
        cloud_event_data = self._cloud_event_data(
            {
                "budgetDisplayName": "aircon-pasha-budget",
                "alertThresholdExceeded": 1.0,
                "costAmount": 52000.0,
                "budgetAmount": 52000.0,
                "currencyCode": "JPY",
            }
        )
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(BILLING_ACCOUNT_NAME_ENV_VAR, None)
            # 環境変数未設定時はparse_budget_alert_pubsub_message()にすら到達せず
            # 安全にスキップすることを確認する(例外を投げずNoneを返す)。
            self.assertIsNone(main(cloud_event_data))

    def test_disables_billing_account_when_threshold_reached(self) -> None:
        cloud_event_data = self._cloud_event_data(
            {
                "budgetDisplayName": "aircon-pasha-budget",
                "alertThresholdExceeded": 1.0,
                "costAmount": 52000.0,
                "budgetAmount": 52000.0,
                "currencyCode": "JPY",
            }
        )
        provider = InMemoryBillingAccountProvider()
        result = main(
            cloud_event_data,
            runtime_dependencies={
                "provider": provider,
                "billing_account_name": "billingAccounts/XXXXXX-XXXXXX-XXXXXX",
            },
        )
        self.assertTrue(result.disabled)
        self.assertEqual(
            provider.disabled_billing_account_names,
            ["billingAccounts/XXXXXX-XXXXXX-XXXXXX"],
        )

    def test_below_threshold_does_not_disable_via_main(self) -> None:
        cloud_event_data = self._cloud_event_data(
            {
                "budgetDisplayName": "aircon-pasha-budget",
                "alertThresholdExceeded": 0.9,
                "costAmount": 46800.0,
                "budgetAmount": 52000.0,
                "currencyCode": "JPY",
            }
        )
        provider = InMemoryBillingAccountProvider()
        result = main(
            cloud_event_data,
            runtime_dependencies={
                "provider": provider,
                "billing_account_name": "billingAccounts/XXXXXX-XXXXXX-XXXXXX",
            },
        )
        self.assertFalse(result.disabled)
        self.assertEqual(provider.disabled_billing_account_names, [])

    def test_accepts_object_with_data_attribute(self) -> None:
        """実Cloud Functions環境では`cloud_event`が`.data`属性を持つCloudEventオブジェクトと
        して渡される(dictそのものではない)ため、その形も受理できることを確認する。"""

        class _FakeCloudEvent:
            def __init__(self, data: dict) -> None:
                self.data = data

        cloud_event = _FakeCloudEvent(
            self._cloud_event_data(
                {
                    "budgetDisplayName": "aircon-pasha-budget",
                    "alertThresholdExceeded": 1.0,
                    "costAmount": 52000.0,
                    "budgetAmount": 52000.0,
                    "currencyCode": "JPY",
                }
            )
        )
        provider = InMemoryBillingAccountProvider()
        result = main(
            cloud_event,
            runtime_dependencies={
                "provider": provider,
                "billing_account_name": "billingAccounts/XXXXXX-XXXXXX-XXXXXX",
            },
        )
        self.assertTrue(result.disabled)

    def test_malformed_message_is_skipped_without_raising(self) -> None:
        """Pub/Subの再配信ループを防ぐため、不正な形式のメッセージは例外を再スローせず
        disabled=Falseの結果を返すことを確認する。"""
        provider = InMemoryBillingAccountProvider()
        result = main(
            {"message": {}},
            runtime_dependencies={
                "provider": provider,
                "billing_account_name": "billingAccounts/XXXXXX-XXXXXX-XXXXXX",
            },
        )
        self.assertFalse(result.disabled)
        self.assertEqual(provider.disabled_billing_account_names, [])


if __name__ == "__main__":
    unittest.main()
