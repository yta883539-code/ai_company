#!/usr/bin/env python3
"""budget_cap_auto_disable.pyのテスト(line-reservation-ai版)。
billing-budget-cap-safeguard-design.md 2〜3節の挙動を検証する。"""

from __future__ import annotations

import base64
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from budget_cap_auto_disable import (  # noqa: E402
    AUTO_DISABLE_THRESHOLD_RATIO,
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
                "budgetDisplayName": "line-reservation-ai-budget",
                "alertThresholdExceeded": 1.0,
                "costAmount": 500.0,
                "budgetAmount": 500.0,
                "currencyCode": "JPY",
            }
        )
        alert = parse_budget_alert_pubsub_message(envelope)
        self.assertEqual(alert.budget_display_name, "line-reservation-ai-budget")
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
        envelope = _make_envelope({"budgetDisplayName": "line-reservation-ai-budget"})
        with self.assertRaises(BudgetAlertParseError):
            parse_budget_alert_pubsub_message(envelope)

    def test_default_currency_code_is_jpy(self) -> None:
        envelope = _make_envelope(
            {
                "budgetDisplayName": "line-reservation-ai-budget",
                "alertThresholdExceeded": 0.5,
                "costAmount": 250.0,
                "budgetAmount": 500.0,
            }
        )
        alert = parse_budget_alert_pubsub_message(envelope)
        self.assertEqual(alert.currency_code, "JPY")


class HandleBudgetAlertTest(unittest.TestCase):
    def _alert(self, ratio: float) -> BudgetAlert:
        return BudgetAlert(
            budget_display_name="line-reservation-ai-budget",
            alert_threshold_exceeded=ratio,
            cost_amount=500.0 * ratio,
            budget_amount=500.0,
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
            cost_amount=500.0,
            budget_amount=500.0,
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


class MainEntryPointTest(unittest.TestCase):
    """main(cloud_event, ...)のPub/Subエントリポイントラッパー(フェーズ続き442)を検証する。"""

    def _demo_cloud_event(self, ratio: float = 1.0) -> dict:
        payload = {
            "budgetDisplayName": "line-reservation-ai-budget",
            "alertThresholdExceeded": ratio,
            "costAmount": 500.0 * ratio,
            "budgetAmount": 500.0,
            "currencyCode": "JPY",
        }
        encoded = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
        return {"message": {"data": encoded}}

    def test_main_disables_when_threshold_reached(self) -> None:
        provider = InMemoryBillingAccountProvider()
        result = main(
            self._demo_cloud_event(AUTO_DISABLE_THRESHOLD_RATIO),
            runtime_dependencies={"provider": provider},
        )
        self.assertTrue(result.disabled)

    def test_main_does_not_disable_below_threshold(self) -> None:
        provider = InMemoryBillingAccountProvider()
        result = main(
            self._demo_cloud_event(0.5),
            runtime_dependencies={"provider": provider},
        )
        self.assertFalse(result.disabled)
        self.assertEqual(provider.disabled_billing_account_names, [])

    def test_main_accepts_cloud_event_with_data_attribute(self) -> None:
        """実functions_framework.cloud_eventが渡すCloudEventオブジェクト相当
        (`.data`属性を持つオブジェクト)でも動作することを確認する。"""

        class _FakeCloudEvent:
            def __init__(self, data: dict) -> None:
                self.data = data

        provider = InMemoryBillingAccountProvider()
        fake_event = _FakeCloudEvent(self._demo_cloud_event(AUTO_DISABLE_THRESHOLD_RATIO))
        result = main(fake_event, runtime_dependencies={"provider": provider})
        self.assertTrue(result.disabled)

    def test_main_skips_without_raising_on_malformed_message(self) -> None:
        provider = InMemoryBillingAccountProvider()
        malformed_event = {"message": {"data": base64.b64encode(b"not json").decode("ascii")}}
        result = main(malformed_event, runtime_dependencies={"provider": provider})
        self.assertFalse(result.disabled)
        self.assertEqual(provider.disabled_billing_account_names, [])

    def test_main_uses_default_runtime_dependencies_when_omitted(self) -> None:
        # runtime_dependencies省略時にget_budget_cap_auto_disable_runtime_dependencies()の
        # 戻り値(新規InMemory実装)が使われ、例外なく完了することを確認する。
        result = main(self._demo_cloud_event(AUTO_DISABLE_THRESHOLD_RATIO))
        self.assertTrue(result.disabled)


class GetBudgetCapAutoDisableRuntimeDependenciesTest(unittest.TestCase):
    def test_returns_fresh_in_memory_provider(self) -> None:
        deps = get_budget_cap_auto_disable_runtime_dependencies()
        self.assertIsInstance(deps["provider"], InMemoryBillingAccountProvider)
        self.assertEqual(deps["provider"].disabled_billing_account_names, [])


if __name__ == "__main__":
    unittest.main()
