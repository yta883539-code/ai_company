#!/usr/bin/env python3
"""budget_cap_auto_disable.pyのテスト(event-komiguai-pasha版)。
billing-budget-cap-safeguard-design.md 3節の挙動を検証する。"""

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
    handle_budget_alert,
    parse_budget_alert_pubsub_message,
)


def _make_envelope(payload: dict) -> dict:
    encoded = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
    return {"message": {"data": encoded}}


class ParseBudgetAlertPubsubMessageTest(unittest.TestCase):
    def test_parses_valid_envelope(self) -> None:
        envelope = _make_envelope(
            {
                "budgetDisplayName": "event-komiguai-pasha-budget",
                "alertThresholdExceeded": 1.0,
                "costAmount": 500.0,
                "budgetAmount": 500.0,
                "currencyCode": "JPY",
            }
        )
        alert = parse_budget_alert_pubsub_message(envelope)
        self.assertEqual(alert.budget_display_name, "event-komiguai-pasha-budget")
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
        envelope = _make_envelope({"budgetDisplayName": "event-komiguai-pasha-budget"})
        with self.assertRaises(BudgetAlertParseError):
            parse_budget_alert_pubsub_message(envelope)

    def test_default_currency_code_is_jpy(self) -> None:
        envelope = _make_envelope(
            {
                "budgetDisplayName": "event-komiguai-pasha-budget",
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
            budget_display_name="event-komiguai-pasha-budget",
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


if __name__ == "__main__":
    unittest.main()
