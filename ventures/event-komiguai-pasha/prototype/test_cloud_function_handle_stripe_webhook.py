#!/usr/bin/env python3
"""cloud_function_handle_stripe_webhook.pyの机上テスト(実Cloud Functions環境・実クラウド
接続なし)。python3 -m unittest discover -s ventures/event-komiguai-pasha/prototype
-p "test_*.py"から実行される想定(他venture/prototypeディレクトリと同じ発見方式)。
"""

import hashlib
import hmac
import json
import os
import sys
import time
import types
import unittest
from unittest import mock

from cloud_function_handle_stripe_webhook import (
    FIRESTORE_ENABLED_ENV_VAR,
    get_handle_stripe_webhook_runtime_dependencies,
    main,
)
from stripe_webhook import InMemoryOneTimeDraftStore


class _StubRequest:
    """functions_frameworkが渡すFlask Requestインターフェースの必要最小限のスタブ
    (aircon-pasha/course-set-pasha/prototype/test_stripe_webhook.py `_StubFlaskRequest`
    と対称)。"""

    def __init__(self, body: bytes, headers: dict) -> None:
        self._body = body
        self.headers = headers

    def get_data(self) -> bytes:
        return self._body


class MainTest(unittest.TestCase):
    ENV_SECRET = "demo-webhook-secret"

    def _signed_header(self, body: bytes, secret: str) -> str:
        timestamp = int(time.time())
        signed_payload = f"{timestamp}.{body.decode('utf-8')}".encode("utf-8")
        sig = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
        return f"t={timestamp},v1={sig}"

    def setUp(self):
        self._original_secret = os.environ.get("STRIPE_WEBHOOK_SECRET")
        os.environ["STRIPE_WEBHOOK_SECRET"] = self.ENV_SECRET

    def tearDown(self):
        if self._original_secret is None:
            os.environ.pop("STRIPE_WEBHOOK_SECRET", None)
        else:
            os.environ["STRIPE_WEBHOOK_SECRET"] = self._original_secret

    def test_valid_signature_unhandled_type_returns_200_ok(self):
        body = json.dumps({"id": "evt_1", "type": "unhandled.event"}).encode("utf-8")
        request = _StubRequest(
            body, {"Stripe-Signature": self._signed_header(body, self.ENV_SECRET)}
        )

        response_body, status_code = main(request)

        self.assertEqual(status_code, 200)
        self.assertEqual(response_body, "OK")

    def test_valid_signature_checkout_completed_without_matching_draft_returns_200(self):
        body = json.dumps(
            {
                "id": "evt_2",
                "type": "checkout.session.completed",
                "data": {"object": {"client_reference_id": "draft_unknown"}},
            }
        ).encode("utf-8")
        request = _StubRequest(
            body, {"Stripe-Signature": self._signed_header(body, self.ENV_SECRET)}
        )

        response_body, status_code = main(request)

        # draft_storeは呼び出しごとに新規生成されるインメモリ実装のため、draft_unknownは
        # 常に見つからない(draft_not_found)。署名検証・JSONパース・振り分け配線自体が
        # 正しく機能し200を返すことのみを確認する(design 3節の既知の限界)。
        self.assertEqual(status_code, 200)
        self.assertEqual(response_body, "OK")

    def test_invalid_signature_returns_401_with_error_body(self):
        body = json.dumps({"id": "evt_1", "type": "unhandled.event"}).encode("utf-8")
        request = _StubRequest(body, {"Stripe-Signature": "t=1,v1=invalid"})

        response_body, status_code = main(request)

        self.assertEqual(status_code, 401)
        self.assertEqual(response_body, "invalid_signature")

    def test_missing_signature_header_returns_401(self):
        body = json.dumps({"id": "evt_1", "type": "unhandled.event"}).encode("utf-8")
        request = _StubRequest(body, {})

        response_body, status_code = main(request)

        self.assertEqual(status_code, 401)

    def test_missing_webhook_secret_env_returns_401(self):
        os.environ.pop("STRIPE_WEBHOOK_SECRET", None)
        body = json.dumps({"id": "evt_1", "type": "unhandled.event"}).encode("utf-8")
        request = _StubRequest(
            body, {"Stripe-Signature": self._signed_header(body, self.ENV_SECRET)}
        )

        response_body, status_code = main(request)

        self.assertEqual(status_code, 401)

    def test_invalid_json_body_returns_400(self):
        body = b"not json"
        request = _StubRequest(
            body, {"Stripe-Signature": self._signed_header(body, self.ENV_SECRET)}
        )

        response_body, status_code = main(request)

        self.assertEqual(status_code, 400)


class GetHandleStripeWebhookRuntimeDependenciesFirestoreSwitchTest(unittest.TestCase):
    """get_handle_stripe_webhook_runtime_dependencies()の`draft_store`Firestore切り替え
    (runtime-dependency-switching-design.md 3.2節・5節、本フェーズで実コード化)。
    test_cloud_function_submit_event_form.pyの同種テストと同型のfakeモジュール注入の構成。"""

    def tearDown(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)

    def test_falls_back_to_in_memory_when_flag_unset(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)
        deps = get_handle_stripe_webhook_runtime_dependencies()
        self.assertIsInstance(deps["draft_store"], InMemoryOneTimeDraftStore)

    def test_returns_firestore_store_when_flag_enabled(self):
        from firestore_one_time_draft_adapter import FirestoreOneTimeDraftStore

        fake_client = mock.Mock()
        fake_firestore_module = types.ModuleType("google.cloud.firestore")
        fake_firestore_module.Client = lambda: fake_client
        fake_cloud_pkg = types.ModuleType("google.cloud")
        fake_cloud_pkg.firestore = fake_firestore_module
        with mock.patch.dict(
            sys.modules,
            {"google.cloud": fake_cloud_pkg, "google.cloud.firestore": fake_firestore_module},
        ), mock.patch.dict(os.environ, {FIRESTORE_ENABLED_ENV_VAR: "1"}, clear=False):
            deps = get_handle_stripe_webhook_runtime_dependencies()
        self.assertIsInstance(deps["draft_store"], FirestoreOneTimeDraftStore)
        self.assertIs(deps["draft_store"]._drafts, fake_client.collection("one_time_draft"))

    def test_reraises_without_in_memory_fallback_when_client_construction_fails(self):
        # design 3.2節・5.1節: Firestoreクライアント構築失敗時はInMemoryへ自動フォール
        # バックせず例外を再raiseする(submit_event_form側と同じ方針)。
        fake_firestore_module = types.ModuleType("google.cloud.firestore")

        def _raise_client(*args, **kwargs):
            raise RuntimeError("boom")

        fake_firestore_module.Client = _raise_client
        fake_cloud_pkg = types.ModuleType("google.cloud")
        fake_cloud_pkg.firestore = fake_firestore_module
        with mock.patch.dict(
            sys.modules,
            {"google.cloud": fake_cloud_pkg, "google.cloud.firestore": fake_firestore_module},
        ), mock.patch.dict(os.environ, {FIRESTORE_ENABLED_ENV_VAR: "1"}, clear=False):
            with self.assertRaises(RuntimeError):
                get_handle_stripe_webhook_runtime_dependencies()


if __name__ == "__main__":
    unittest.main()
