#!/usr/bin/env python3
"""liff_status_endpoint.pyの単体テスト。
liff-status-http-entry-point-design.mdの処理順序に沿った挙動を確認する。"""

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from liff_status_endpoint import (  # noqa: E402
    get_liff_status,
    get_liff_status_runtime_dependencies,
    main,
)


class _StubUserProfileStore:
    def __init__(self, plans: dict = None):
        self._plans = dict(plans or {})

    def get_plan(self, user_id: str):
        return self._plans.get(user_id)


class _StubUsageCounter:
    def __init__(self, counts: dict = None, trial_start_at: dict = None,
                 trial_generation_count: dict = None):
        self._counts = dict(counts or {})
        self._trial_start_at = dict(trial_start_at or {})
        self._trial_generation_count = dict(trial_generation_count or {})

    def get_trial_start_at(self, user_id: str):
        return self._trial_start_at.get(user_id)

    def get_trial_generation_count(self, user_id: str) -> int:
        return self._trial_generation_count.get(user_id, 0)

    def get_count(self, user_id: str, month: str) -> int:
        return self._counts.get((user_id, month), 0)


_NOW = datetime(2026, 12, 16, 0, 0, tzinfo=timezone.utc)


class GetLiffStatusTest(unittest.TestCase):
    def test_missing_authorization_header_returns_401_without_verifying(self):
        verify_calls = []
        result = get_liff_status(
            None,
            verify_id_token=lambda token: verify_calls.append(token) or "Uabc123",
            user_profile_store=_StubUserProfileStore(),
            usage_counter=_StubUsageCounter(),
            now=_NOW,
            current_month="2026-12",
        )
        self.assertEqual(result.status_code, 401)
        self.assertEqual(result.error, "missing_or_malformed_authorization_header")
        self.assertIsNone(result.usage_status_line)
        self.assertIsNone(result.card_actions)
        self.assertEqual(verify_calls, [])

    def test_non_bearer_authorization_header_returns_401_without_verifying(self):
        verify_calls = []
        result = get_liff_status(
            "Basic xxx",
            verify_id_token=lambda token: verify_calls.append(token) or "Uabc123",
            user_profile_store=_StubUserProfileStore(),
            usage_counter=_StubUsageCounter(),
            now=_NOW,
            current_month="2026-12",
        )
        self.assertEqual(result.status_code, 401)
        self.assertEqual(result.error, "missing_or_malformed_authorization_header")
        self.assertEqual(verify_calls, [])

    def test_invalid_id_token_returns_401_without_querying_stores(self):
        result = get_liff_status(
            "Bearer invalid-token",
            verify_id_token=lambda token: None,
            user_profile_store=_StubUserProfileStore(),
            usage_counter=_StubUsageCounter(),
            now=_NOW,
            current_month="2026-12",
        )
        self.assertEqual(result.status_code, 401)
        self.assertEqual(result.error, "invalid_id_token")

    def test_trial_user_gets_trial_usage_status_line_and_all_cards_start_checkout(self):
        result = get_liff_status(
            "Bearer valid-token",
            verify_id_token=lambda token: "Uabc123",
            user_profile_store=_StubUserProfileStore(),
            usage_counter=_StubUsageCounter(trial_generation_count={"Uabc123": 2}),
            now=_NOW,
            current_month="2026-12",
        )
        self.assertEqual(result.status_code, 200)
        self.assertIsNone(result.error)
        self.assertIn("トライアル残り", result.usage_status_line)
        self.assertIsNone(result.current_plan)
        self.assertEqual(
            result.card_actions,
            {"ライト": "start_checkout", "スタンダード": "start_checkout", "セッター複数": "start_checkout"},
        )

    def test_paid_user_gets_plan_usage_status_line_and_card_actions_split_by_plan(self):
        result = get_liff_status(
            "Bearer valid-token",
            verify_id_token=lambda token: "Uabc123",
            user_profile_store=_StubUserProfileStore({"Uabc123": "ライト"}),
            usage_counter=_StubUsageCounter(counts={("Uabc123", "2026-12"): 3}),
            now=_NOW,
            current_month="2026-12",
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.usage_status_line, "現在のプラン: ライト")
        self.assertEqual(result.current_plan, "ライト")
        self.assertEqual(
            result.card_actions,
            {"ライト": "current_plan", "スタンダード": "open_portal", "セッター複数": "open_portal"},
        )


class GetLiffStatusRuntimeDependenciesTest(unittest.TestCase):
    def test_returns_stores_and_placeholder_verify_id_token(self):
        deps = get_liff_status_runtime_dependencies()
        self.assertIn("user_profile_store", deps)
        self.assertIn("usage_counter", deps)
        self.assertIn("verify_id_token", deps)
        self.assertIn("now", deps)
        self.assertIn("current_month", deps)
        self.assertIsNone(deps["user_profile_store"].get_plan("Uabc123"))
        self.assertEqual(deps["usage_counter"].get_count("Uabc123", deps["current_month"]), 0)
        with self.assertRaises(NotImplementedError):
            deps["verify_id_token"]("some-id-token")

    def test_current_month_matches_now(self):
        deps = get_liff_status_runtime_dependencies()
        self.assertEqual(deps["current_month"], deps["now"].strftime("%Y-%m"))


class _StubFlaskRequest:
    """functions_frameworkが渡すFlask Requestインターフェースの必要最小限のスタブ
    (test_checkout_session._StubFlaskRequestと対称)。"""

    def __init__(self, headers: dict):
        self.headers = headers


class MainEntryPointTest(unittest.TestCase):
    """main()(functions_frameworkエントリポイント、LIFF利用状況版)のテスト。
    liff-status-http-entry-point-design.mdで設計した、実リクエストオブジェクトからの
    Authorizationヘッダ取り出し配線・verify_id_token未実装時の501分岐を検証する
    (get_liff_status()自体の分岐はGetLiffStatusTestで既にカバー済み)。"""

    def test_missing_authorization_header_returns_401(self):
        request = _StubFlaskRequest({})

        response_body, status_code = main(request)

        self.assertEqual(status_code, 401)
        self.assertEqual(response_body, "missing_or_malformed_authorization_header")

    def test_non_bearer_authorization_header_returns_401(self):
        request = _StubFlaskRequest({"Authorization": "Basic xxx"})

        response_body, status_code = main(request)

        self.assertEqual(status_code, 401)
        self.assertEqual(response_body, "missing_or_malformed_authorization_header")

    def test_well_formed_bearer_header_returns_501_pending_verify_id_token(self):
        request = _StubFlaskRequest({"Authorization": "Bearer some-id-token"})

        response_body, status_code = main(request)

        self.assertEqual(status_code, 501)
        self.assertEqual(response_body, "verify_id_token_not_implemented")


if __name__ == "__main__":
    unittest.main()
