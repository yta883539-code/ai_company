#!/usr/bin/env python3
"""cloud_function_submit_inquiry.pyの机上テスト(実Cloud Functions環境・実Firestore接続なし)。
python3 -m unittest discover -s ventures/event-komiguai-pasha/prototype -p "test_*.py"
から実行される想定(他venture/prototypeディレクトリと同じ発見方式)。
"""

import json
import os
import sys
import types
import unittest
from unittest import mock

from cloud_function_submit_inquiry import (
    FIRESTORE_ENABLED_ENV_VAR,
    get_submit_inquiry_runtime_dependencies,
    main,
)
from inquiry_collection_store import InMemoryInquiryCollection


class _StubRequest:
    def __init__(self, body: bytes) -> None:
        self._body = body

    def get_data(self) -> bytes:
        return self._body


class MainTest(unittest.TestCase):
    def test_valid_submission_returns_200(self):
        body_bytes = json.dumps(
            {
                "draft_id": "draft-1",
                "customer_email": "a@b.com",
                "category": "メール未着",
            }
        ).encode("utf-8")
        body, status_code = main(_StubRequest(body_bytes))
        self.assertEqual(status_code, 200)
        parsed = json.loads(body)
        self.assertTrue(parsed["ok"])
        self.assertIsNotNone(parsed["inquiry_id"])

    def test_missing_fields_returns_400(self):
        body_bytes = json.dumps({"draft_id": "draft-1"}).encode("utf-8")
        body, status_code = main(_StubRequest(body_bytes))
        self.assertEqual(status_code, 400)
        parsed = json.loads(body)
        self.assertFalse(parsed["ok"])

    def test_invalid_json_returns_400(self):
        body, status_code = main(_StubRequest(b"not json"))
        self.assertEqual(status_code, 400)


class GetSubmitInquiryRuntimeDependenciesFirestoreSwitchTest(unittest.TestCase):
    """get_submit_inquiry_runtime_dependencies()の`collection`Firestore切り替え
    (runtime-dependency-switching-design.md 3.4節・5節、本フェーズで実コード化)。
    test_cloud_function_get_result_page.pyの同種テストと同型のfakeモジュール注入の構成。"""

    def tearDown(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)

    def test_falls_back_to_in_memory_when_flag_unset(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)
        deps = get_submit_inquiry_runtime_dependencies()
        self.assertIsInstance(deps["collection"], InMemoryInquiryCollection)

    def test_returns_firestore_collection_when_flag_enabled(self):
        from firestore_inquiry_adapter import FirestoreInquiryCollection

        fake_client = mock.Mock()
        fake_firestore_module = types.ModuleType("google.cloud.firestore")
        fake_firestore_module.Client = lambda: fake_client
        fake_cloud_pkg = types.ModuleType("google.cloud")
        fake_cloud_pkg.firestore = fake_firestore_module
        with mock.patch.dict(
            sys.modules,
            {"google.cloud": fake_cloud_pkg, "google.cloud.firestore": fake_firestore_module},
        ), mock.patch.dict(os.environ, {FIRESTORE_ENABLED_ENV_VAR: "1"}, clear=False):
            deps = get_submit_inquiry_runtime_dependencies()
        self.assertIsInstance(deps["collection"], FirestoreInquiryCollection)
        self.assertIs(deps["collection"]._inquiries, fake_client.collection("inquiry"))

    def test_reraises_without_in_memory_fallback_when_client_construction_fails(self):
        # design 3.4節・5.1節: Firestoreクライアント構築失敗時はInMemoryへ自動フォール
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
                get_submit_inquiry_runtime_dependencies()


if __name__ == "__main__":
    unittest.main()
