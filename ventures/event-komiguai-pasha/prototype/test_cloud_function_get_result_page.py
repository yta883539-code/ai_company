#!/usr/bin/env python3
"""cloud_function_get_result_page.pyの机上テスト(実Cloud Functions環境・実クラウド
接続なし)。python3 -m unittest discover -s ventures/event-komiguai-pasha/prototype
-p "test_*.py"から実行される想定(他venture/prototypeディレクトリと同じ発見方式)。
"""

import json
import os
import sys
import types
import unittest
from unittest import mock

from cloud_function_get_result_page import (
    FIRESTORE_ENABLED_ENV_VAR,
    get_get_result_page_runtime_dependencies,
    main,
)
from stripe_webhook import InMemoryOneTimeDraftStore


class _StubRequest:
    def __init__(self, path: str) -> None:
        self.path = path


class MainTest(unittest.TestCase):
    def test_unknown_draft_id_returns_200_ttl_expired_state(self):
        body, status_code = main(_StubRequest("/result/draft_never_existed"))
        self.assertEqual(status_code, 200)
        parsed = json.loads(body)
        self.assertEqual(parsed["page_state"], "ttl_expired_or_invalid")

    def test_missing_draft_id_returns_400(self):
        body, status_code = main(_StubRequest("/result/"))
        self.assertEqual(status_code, 400)
        parsed = json.loads(body)
        self.assertFalse(parsed["ok"])


class GetGetResultPageRuntimeDependenciesFirestoreSwitchTest(unittest.TestCase):
    """get_get_result_page_runtime_dependencies()の`draft_store`Firestore切り替え
    (runtime-dependency-switching-design.md 3.3節・5節、本フェーズで実コード化)。
    test_cloud_function_handle_stripe_webhook.pyの同種テストと同型のfakeモジュール注入の構成。"""

    def tearDown(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)

    def test_falls_back_to_in_memory_when_flag_unset(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)
        deps = get_get_result_page_runtime_dependencies()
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
            deps = get_get_result_page_runtime_dependencies()
        self.assertIsInstance(deps["draft_store"], FirestoreOneTimeDraftStore)
        self.assertIs(deps["draft_store"]._drafts, fake_client.collection("one_time_draft"))

    def test_reraises_without_in_memory_fallback_when_client_construction_fails(self):
        # design 3.3節・5.1節: Firestoreクライアント構築失敗時はInMemoryへ自動フォール
        # バックせず例外を再raiseする(他3関数と同じ方針)。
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
                get_get_result_page_runtime_dependencies()


if __name__ == "__main__":
    unittest.main()
