#!/usr/bin/env python3
"""budget_cap_auto_disable.pyのテスト(event-komiguai-pasha版)。
billing-budget-cap-safeguard-design.md 3節の挙動を検証する。"""

from __future__ import annotations

import base64
import json
import os
import sys
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))

from budget_cap_auto_disable import (  # noqa: E402
    AUTO_DISABLE_THRESHOLD_RATIO,
    BILLING_API_ENABLED_ENV_VAR,
    GCP_PROJECT_NAME_ENV_VAR,
    BudgetAlert,
    BudgetAlertParseError,
    InMemoryBillingAccountProvider,
    RealBillingAccountProvider,
    get_budget_cap_auto_disable_runtime_dependencies,
    handle_budget_alert,
    main,
    parse_budget_alert_pubsub_message,
)


class _FakeCloudBillingClient:
    """google.cloud.billing_v1.CloudBillingClientの、本テストが使う2メソッドのみを
    模したフェイク(`google-cloud-billing`未インストール環境でもRealBillingAccountProvider
    のI/F適合を検証できるようにする。aircon-pashaフェーズ450の同名フェイクを横展開)。"""

    def __init__(self, *, billing_enabled: bool, billing_account_name: str) -> None:
        self.billing_enabled = billing_enabled
        self.billing_account_name = billing_account_name
        self.update_calls: list[dict] = []

    def get_project_billing_info(self, *, name: str):
        self.get_calls_project_name = name
        return mock.Mock(
            billing_enabled=self.billing_enabled,
            billing_account_name=self.billing_account_name,
        )

    def update_project_billing_info(self, *, name: str, project_billing_info: dict):
        self.update_calls.append({"name": name, "project_billing_info": project_billing_info})
        self.billing_account_name = project_billing_info.get("billing_account_name", "")
        self.billing_enabled = bool(self.billing_account_name)


def _patch_fake_google_cloud_billing_v1_module(fake_client):
    """`google-cloud-billing`が未インストールの本CI環境でも、`RealBillingAccountProvider`の
    `client`省略時パス(`from google.cloud import billing_v1; billing_v1.CloudBillingClient()`)
    を実行できるよう、sys.modulesへ最小限のフェイクモジュールを差し込むcontext managerを返す。"""
    fake_billing_v1 = types.ModuleType("google.cloud.billing_v1")
    fake_billing_v1.CloudBillingClient = lambda: fake_client
    fake_cloud_pkg = types.ModuleType("google.cloud")
    fake_cloud_pkg.billing_v1 = fake_billing_v1
    return mock.patch.dict(
        sys.modules,
        {"google.cloud": fake_cloud_pkg, "google.cloud.billing_v1": fake_billing_v1},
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


class RealBillingAccountProviderTest(unittest.TestCase):
    """RealBillingAccountProviderのI/F適合確認(フェイククライアント使用、`google-cloud-billing`
    未インストールの本CI環境でも実行できる。実Cloud Billing APIに対しては未検証、design
    「未確定・今後の課題」節に明記。aircon-pashaフェーズ450の同名テストを横展開)。"""

    def test_is_billing_account_disabled_false_when_matching_account_is_enabled(self) -> None:
        client = _FakeCloudBillingClient(
            billing_enabled=True, billing_account_name="billingAccounts/AAAA-AAAA-AAAA"
        )
        provider = RealBillingAccountProvider(project_name="projects/p", client=client)
        self.assertFalse(
            provider.is_billing_account_disabled("billingAccounts/AAAA-AAAA-AAAA")
        )
        self.assertEqual(client.get_calls_project_name, "projects/p")

    def test_is_billing_account_disabled_true_when_billing_not_enabled(self) -> None:
        client = _FakeCloudBillingClient(billing_enabled=False, billing_account_name="")
        provider = RealBillingAccountProvider(project_name="projects/p", client=client)
        self.assertTrue(
            provider.is_billing_account_disabled("billingAccounts/AAAA-AAAA-AAAA")
        )

    def test_is_billing_account_disabled_true_when_account_name_differs(self) -> None:
        client = _FakeCloudBillingClient(
            billing_enabled=True, billing_account_name="billingAccounts/BBBB-BBBB-BBBB"
        )
        provider = RealBillingAccountProvider(project_name="projects/p", client=client)
        self.assertTrue(
            provider.is_billing_account_disabled("billingAccounts/AAAA-AAAA-AAAA")
        )

    def test_disable_billing_account_sends_empty_billing_account_name(self) -> None:
        client = _FakeCloudBillingClient(
            billing_enabled=True, billing_account_name="billingAccounts/AAAA-AAAA-AAAA"
        )
        provider = RealBillingAccountProvider(project_name="projects/p", client=client)
        provider.disable_billing_account("billingAccounts/AAAA-AAAA-AAAA")
        self.assertEqual(
            client.update_calls,
            [{"name": "projects/p", "project_billing_info": {"billing_account_name": ""}}],
        )
        self.assertTrue(
            provider.is_billing_account_disabled("billingAccounts/AAAA-AAAA-AAAA")
        )

    def test_default_constructor_lazily_imports_google_cloud_billing_v1(self) -> None:
        fake_client = _FakeCloudBillingClient(billing_enabled=True, billing_account_name="")
        with _patch_fake_google_cloud_billing_v1_module(fake_client):
            provider = RealBillingAccountProvider(project_name="projects/p")
        self.assertIs(provider._client, fake_client)


class GetBudgetCapAutoDisableRuntimeDependenciesTest(unittest.TestCase):
    def test_falls_back_to_in_memory_when_billing_api_flag_unset(self) -> None:
        with mock.patch.dict(os.environ, {GCP_PROJECT_NAME_ENV_VAR: "projects/p"}, clear=False):
            os.environ.pop(BILLING_API_ENABLED_ENV_VAR, None)
            deps = get_budget_cap_auto_disable_runtime_dependencies()
        self.assertIsInstance(deps["provider"], InMemoryBillingAccountProvider)

    def test_falls_back_to_in_memory_when_project_name_unset_even_if_flag_enabled(self) -> None:
        # EVENT_KOMIGUAI_PASHA_GCP_PROJECT_NAME未設定時はRealへ切り替えない(安全側: 誤って
        # 空のproject_nameでCloud Billing APIを呼ばない)。
        with mock.patch.dict(os.environ, {BILLING_API_ENABLED_ENV_VAR: "1"}, clear=False):
            os.environ.pop(GCP_PROJECT_NAME_ENV_VAR, None)
            deps = get_budget_cap_auto_disable_runtime_dependencies()
        self.assertIsInstance(deps["provider"], InMemoryBillingAccountProvider)

    def test_returns_real_provider_when_flag_enabled_and_project_name_set(self) -> None:
        fake_client = _FakeCloudBillingClient(billing_enabled=True, billing_account_name="")
        with _patch_fake_google_cloud_billing_v1_module(fake_client), mock.patch.dict(
            os.environ,
            {BILLING_API_ENABLED_ENV_VAR: "1", GCP_PROJECT_NAME_ENV_VAR: "projects/p"},
            clear=False,
        ):
            deps = get_budget_cap_auto_disable_runtime_dependencies()
        self.assertIsInstance(deps["provider"], RealBillingAccountProvider)
        self.assertEqual(deps["provider"]._project_name, "projects/p")
        self.assertIs(deps["provider"]._client, fake_client)


class MainCloudEventEntryPointTest(unittest.TestCase):
    """main()(Pub/Subトリガーの2nd gen Cloud Functionsエントリポイント、
    functions_framework.cloud_event想定、フェーズ173で新規実コード化)の配線を検証する。"""

    def setUp(self) -> None:
        os.environ.pop("BILLING_ACCOUNT_NAME", None)

    def tearDown(self) -> None:
        os.environ.pop("BILLING_ACCOUNT_NAME", None)

    def _envelope(self, ratio: float = 1.0) -> dict:
        payload = {
            "budgetDisplayName": "event-komiguai-pasha-budget",
            "alertThresholdExceeded": ratio,
            "costAmount": 500.0 * ratio,
            "budgetAmount": 500.0,
            "currencyCode": "JPY",
        }
        encoded = base64.b64encode(json.dumps(payload).encode("utf-8")).decode("ascii")
        return {"message": {"data": encoded}}

    def test_disables_with_injected_provider_and_dict_envelope(self) -> None:
        """`cloud_event`に`.data`属性を持たない素のdict(テスト・ローカル実行想定)を
        渡した場合でも、それ自体をenvelopeとして扱えることを確認する。"""
        provider = InMemoryBillingAccountProvider()
        result = main(self._envelope(1.0), runtime_dependencies={"provider": provider})
        self.assertTrue(result.disabled)
        self.assertEqual(
            provider.disabled_billing_account_names,
            ["billingAccounts/<請求先アカウントID未確定>"],
        )

    def test_below_threshold_does_not_disable(self) -> None:
        provider = InMemoryBillingAccountProvider()
        result = main(self._envelope(0.9), runtime_dependencies={"provider": provider})
        self.assertFalse(result.disabled)
        self.assertEqual(provider.disabled_billing_account_names, [])

    def test_uses_billing_account_name_env_var_when_set(self) -> None:
        os.environ["BILLING_ACCOUNT_NAME"] = "billingAccounts/REAL-ACCOUNT-ID"
        provider = InMemoryBillingAccountProvider()
        result = main(self._envelope(1.0), runtime_dependencies={"provider": provider})
        self.assertTrue(result.disabled)
        self.assertEqual(
            provider.disabled_billing_account_names,
            ["billingAccounts/REAL-ACCOUNT-ID"],
        )

    def test_real_cloud_event_like_object_with_data_attribute(self) -> None:
        """実functions_framework.cloud_eventが渡すCloudEventオブジェクト相当
        (`.data`属性経由でenvelopeを保持する)の配線も確認する。"""

        class _FakeCloudEvent:
            def __init__(self, data: dict) -> None:
                self.data = data

        provider = InMemoryBillingAccountProvider()
        result = main(
            _FakeCloudEvent(self._envelope(1.0)),
            runtime_dependencies={"provider": provider},
        )
        self.assertTrue(result.disabled)

    def test_malformed_message_does_not_raise(self) -> None:
        """不正な形式のメッセージはPub/Subへの再配信要求(例外の再スロー)を行わず、
        disabled=Falseで正常終了することを確認する(再配信ループ防止)。"""
        provider = InMemoryBillingAccountProvider()
        result = main({"message": {}}, runtime_dependencies={"provider": provider})
        self.assertFalse(result.disabled)
        self.assertEqual(provider.disabled_billing_account_names, [])

    def test_default_runtime_dependencies_uses_in_memory_provider(self) -> None:
        """`runtime_dependencies`省略時は`InMemoryBillingAccountProvider`が新規生成され、
        実Billing API接続を要さないことを確認する。"""
        result = main(self._envelope(1.0))
        self.assertTrue(result.disabled)


if __name__ == "__main__":
    unittest.main()
