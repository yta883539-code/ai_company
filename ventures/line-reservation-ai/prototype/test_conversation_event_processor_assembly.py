#!/usr/bin/env python3
"""conversation_event_processor_assembly.pyの単体テスト。
conversation-event-processor-assembly-design.md 4節で残っていた最上位の組み立て関数
build_conversation_event_processor_for_payload()を検証する。"""

import os
import sys
import types
import unittest
import unittest.mock
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent))

from cloud_function_process_event import (  # noqa: E402
    ConversationEventProcessor,
    InMemoryLinePushClient,
    InMemoryRegionNameProvider,
    InMemoryStoreNameProvider,
    MissingDestinationError,
)
from engine import InMemoryBookingRecordStore  # noqa: E402
from conversation_event_processor_assembly import (  # noqa: E402
    FIRESTORE_ENABLED_ENV_VAR,
    _reset_firestore_client_cache_for_tests,
    build_conversation_event_processor_for_payload,
    get_process_conversation_event_runtime_dependencies,
    main,
    process_conversation_event_from_payload,
)
from store_settings_save_flow import InMemoryStoreSettingsStore  # noqa: E402


def _payload(destination: str = "store-1") -> dict:
    return {"destination": destination, "events": []}


def _new_booking_event(destination: str = "store-1") -> dict:
    return {
        "destination": destination,
        "type": "message",
        "source": {"userId": "U1"},
        "message": {"text": "来週土曜カットでお願いします"},
    }


def _new_booking_llm_call() -> dict:
    return {
        "intent": "new_booking",
        "name": None,
        "menu": "カット",
        "datetime_candidate": "来週土曜の空き候補",
    }


class BuildConversationEventProcessorForPayloadTest(unittest.TestCase):
    def setUp(self):
        self.store = InMemoryStoreSettingsStore()
        self.store.set_business_hours_raw("store-1", "10:00-19:00")
        self.store.set_slot_interval_minutes("store-1", 30)
        self.store.set_owner_user_id("store-1", "U-owner")
        self.store.set_menu_durations("store-1", {"カット": 30})
        self.push_client = InMemoryLinePushClient()

    def test_returns_processor_wired_from_store_id(self):
        processor = build_conversation_event_processor_for_payload(
            _payload(), self.store, self.push_client
        )
        self.assertIsInstance(processor, ConversationEventProcessor)
        self.assertEqual(processor._store_id, "store-1")
        self.assertEqual(processor._owner_user_id, "U-owner")
        self.assertEqual(processor._menu_durations, {"カット": 30})

    def test_missing_business_hours_raw_raises(self):
        # business_hours_rawを設定していない未オンボーディング店舗
        self.store.set_owner_user_id("store-2", "U-owner-2")
        with self.assertRaises(ValueError):
            build_conversation_event_processor_for_payload(
                _payload("store-2"), self.store, self.push_client
            )

    def test_missing_destination_raises(self):
        with self.assertRaises(MissingDestinationError):
            build_conversation_event_processor_for_payload(
                {"events": []}, self.store, self.push_client
            )

    def test_store_name_and_region_name_providers_default_to_none(self):
        # firestore_store_document_provider.FirestoreStoreDocumentProviderの結線漏れ
        # (本フェーズで是正)以前の既定動作: 未指定時はNoneのまま(店舗名/地域名なしの
        # 共通文言フォールバックに委ねる)。
        processor = build_conversation_event_processor_for_payload(
            _payload(), self.store, self.push_client
        )
        self.assertIsNone(processor._store_name_provider)
        self.assertIsNone(processor._region_name_provider)

    def test_store_name_and_region_name_providers_are_wired_through(self):
        store_name_provider = InMemoryStoreNameProvider("テスト店舗")
        region_name_provider = InMemoryRegionNameProvider("テスト地域")
        processor = build_conversation_event_processor_for_payload(
            _payload(),
            self.store,
            self.push_client,
            store_name_provider=store_name_provider,
            region_name_provider=region_name_provider,
        )
        self.assertIs(processor._store_name_provider, store_name_provider)
        self.assertIs(processor._region_name_provider, region_name_provider)

    def test_record_store_defaults_to_none(self):
        # firestore_booking_record_adapter.FirestoreBookingRecordStoreの結線漏れ
        # (本フェーズで是正)以前の既定動作: 未指定時はNoneのまま(予約レコードの永続化を
        # 行わない後方互換動作に委ねる)。
        processor = build_conversation_event_processor_for_payload(
            _payload(), self.store, self.push_client
        )
        self.assertIsNone(processor._flow._record_store)

    def test_record_store_is_wired_through(self):
        record_store = InMemoryBookingRecordStore()
        processor = build_conversation_event_processor_for_payload(
            _payload(), self.store, self.push_client, record_store=record_store
        )
        self.assertIs(processor._flow._record_store, record_store)

    def test_processor_can_process_a_new_booking_message(self):
        processor = build_conversation_event_processor_for_payload(
            _payload(), self.store, self.push_client
        )
        now = datetime(2026, 8, 3, 10, 0)  # 月曜
        event = {"source": {"userId": "U1"}, "message": {"text": "来週土曜カットでお願いします"}}

        def llm_call() -> dict:
            return {
                "intent": "new_booking",
                "name": None,
                "menu": "カット",
                "datetime_candidate": "来週土曜の空き候補",
            }

        result = processor.process(event, llm_call, now)
        self.assertIsNotNone(result)
        self.assertTrue(self.push_client.sent)


class ProcessConversationEventFromPayloadTest(unittest.TestCase):
    """process_conversation_event_from_payload()(フェーズ続き196)の検証。
    build_conversation_event_processor_for_payload()とhandle_process_conversation_event()を
    1件のpayloadから順に呼び出すCloud Function B本体の配線。"""

    def setUp(self):
        self.store = InMemoryStoreSettingsStore()
        self.store.set_business_hours_raw("store-1", "10:00-19:00")
        self.store.set_slot_interval_minutes("store-1", 30)
        self.store.set_owner_user_id("store-1", "U-owner")
        self.store.set_menu_durations("store-1", {"カット": 30})
        self.push_client = InMemoryLinePushClient()
        self.now = datetime(2026, 8, 3, 10, 0)  # 月曜

    def test_message_event_returns_200_and_pushes(self):
        result = process_conversation_event_from_payload(
            _new_booking_event(), self.store, self.push_client, _new_booking_llm_call, self.now
        )
        self.assertEqual(result.status_code, 200)
        self.assertTrue(self.push_client.sent)

    def test_missing_destination_returns_400_without_raising(self):
        payload = {"type": "message", "source": {"userId": "U1"}, "message": {"text": "こんにちは"}}
        result = process_conversation_event_from_payload(
            payload, self.store, self.push_client, _new_booking_llm_call, self.now
        )
        self.assertEqual(result.status_code, 400)

    def test_unonboarded_store_returns_400_without_raising(self):
        self.store.set_owner_user_id("store-2", "U-owner-2")
        result = process_conversation_event_from_payload(
            _new_booking_event("store-2"), self.store, self.push_client, _new_booking_llm_call, self.now
        )
        self.assertEqual(result.status_code, 400)

    def test_unknown_event_type_returns_200_ignored(self):
        payload = {"destination": "store-1", "type": "postback"}
        result = process_conversation_event_from_payload(
            payload, self.store, self.push_client, _new_booking_llm_call, self.now
        )
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.detail, "ignored")


class _StubFlaskRequest:
    """functions_frameworkが渡すFlask Requestインターフェースの必要最小限のスタブ
    (checkout_session._StubFlaskRequest・stripe_webhook_entry_point._StubFlaskRequestと
    対称。本エンドポイントはCloud Tasksからのpush配信を受けるためJSONボディのみを扱う)。"""

    def __init__(self, json_body):
        self._json_body = json_body

    def get_json(self, silent: bool = False):
        return self._json_body


class GetProcessConversationEventRuntimeDependenciesTest(unittest.TestCase):
    def tearDown(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)
        # checkout_session.GetCheckoutRuntimeDependenciesTest.tearDownと同じ理由:
        # モジュールスコープのFirestoreクライアントキャッシュをテストケースをまたいで
        # リセットする(他テストのfake_clientを引き継がないようにするため)。
        _reset_firestore_client_cache_for_tests()

    def test_returns_expected_keys(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)
        deps = get_process_conversation_event_runtime_dependencies()
        self.assertEqual(
            set(deps.keys()),
            {
                "store",
                "push_client",
                "llm_call",
                "store_name_provider",
                "region_name_provider",
                "conversation_state_store",
                "record_store",
            },
        )
        self.assertIsInstance(deps["store"], InMemoryStoreSettingsStore)
        self.assertIsInstance(deps["push_client"], InMemoryLinePushClient)
        self.assertIsInstance(deps["store_name_provider"], InMemoryStoreNameProvider)
        self.assertIsInstance(deps["region_name_provider"], InMemoryRegionNameProvider)
        # 未設定時はNoneのまま(ConversationEventProcessorのhydrate/dehydrateを行わない
        # 既定の後方互換動作に委ねる、firestore_conversation_state_adapter.py docstring参照)。
        self.assertIsNone(deps["conversation_state_store"])
        # record_storeも同様に未設定時はNoneのまま(予約レコードの永続化を行わない
        # 既定の後方互換動作に委ねる、firestore_booking_record_adapter.py docstring参照)。
        self.assertIsNone(deps["record_store"])

    def test_llm_call_placeholder_raises_not_implemented(self):
        deps = get_process_conversation_event_runtime_dependencies()
        with self.assertRaises(NotImplementedError):
            deps["llm_call"]()

    def test_falls_back_to_in_memory_when_flag_unset(self):
        os.environ.pop(FIRESTORE_ENABLED_ENV_VAR, None)
        deps = get_process_conversation_event_runtime_dependencies()
        self.assertIsInstance(deps["store"], InMemoryStoreSettingsStore)

    def test_returns_firestore_store_when_flag_enabled(self):
        # runtime-dependency-switching-design.md 3.2節(本フェーズで実コード化)。
        # checkout_session.GetCheckoutRuntimeDependenciesTestと同じfakeモジュール注入の構成。
        from firestore_store_settings_store import FirestoreStoreSettingsStore
        from firestore_store_document_provider import FirestoreStoreDocumentProvider
        from firestore_conversation_state_adapter import FirestoreConversationStateStore
        from firestore_booking_record_adapter import FirestoreBookingRecordStore

        fake_client = mock.Mock()
        fake_firestore_module = types.ModuleType("google.cloud.firestore")
        fake_firestore_module.Client = lambda: fake_client
        fake_cloud_pkg = types.ModuleType("google.cloud")
        fake_cloud_pkg.firestore = fake_firestore_module
        with mock.patch.dict(
            sys.modules,
            {"google.cloud": fake_cloud_pkg, "google.cloud.firestore": fake_firestore_module},
        ), mock.patch.dict(os.environ, {FIRESTORE_ENABLED_ENV_VAR: "1"}, clear=False):
            deps = get_process_conversation_event_runtime_dependencies()
        self.assertIsInstance(deps["store"], FirestoreStoreSettingsStore)
        self.assertIs(deps["store"]._client, fake_client)
        self.assertIsInstance(deps["push_client"], InMemoryLinePushClient)
        # store_name_provider・region_name_providerはfirestore_store_document_provider.
        # FirestoreStoreDocumentProviderの結線漏れ(フェーズ続き476で是正済み)。storeと同一の
        # Firestoreクライアントを共有し、両プロバイダに同一インスタンスを渡す。
        self.assertIsInstance(deps["store_name_provider"], FirestoreStoreDocumentProvider)
        self.assertIs(deps["store_name_provider"], deps["region_name_provider"])
        self.assertIs(deps["store_name_provider"]._client, fake_client)
        # conversation_state_storeはfirestore_conversation_state_adapter.
        # FirestoreConversationStateStoreの結線漏れ(本フェーズで是正)。storeと同一の
        # Firestoreクライアントを共有する。
        self.assertIsInstance(deps["conversation_state_store"], FirestoreConversationStateStore)
        self.assertIs(deps["conversation_state_store"]._client, fake_client)
        # record_storeはfirestore_booking_record_adapter.FirestoreBookingRecordStoreの
        # 結線漏れ(本フェーズで是正)。storeと同一のFirestoreクライアントを共有する。
        self.assertIsInstance(deps["record_store"], FirestoreBookingRecordStore)
        self.assertIs(deps["record_store"]._client, fake_client)

    def test_reraises_without_in_memory_fallback_when_client_construction_fails(self):
        # design 3.2節: Firestoreクライアント構築失敗時はInMemoryへ自動フォールバックせず
        # 例外を再raiseする(checkout_session側と同じ方針)。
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
                get_process_conversation_event_runtime_dependencies()

    def test_reuses_cached_firestore_client_across_calls(self):
        # checkout_session.test_reuses_cached_firestore_client_across_callsの横展開
        # (README.mdフェーズ続き483次回候補(1))。同一プロセス内(ウォームスタート)での
        # 2回目以降の呼び出しでは`firestore_sdk.Client()`を再構築せず、モジュールスコープに
        # キャッシュされたクライアントを再利用する。
        from firestore_store_settings_store import FirestoreStoreSettingsStore

        build_count = {"n": 0}

        def _counting_client():
            build_count["n"] += 1
            return mock.Mock()

        fake_firestore_module = types.ModuleType("google.cloud.firestore")
        fake_firestore_module.Client = _counting_client
        fake_cloud_pkg = types.ModuleType("google.cloud")
        fake_cloud_pkg.firestore = fake_firestore_module
        with mock.patch.dict(
            sys.modules,
            {"google.cloud": fake_cloud_pkg, "google.cloud.firestore": fake_firestore_module},
        ), mock.patch.dict(os.environ, {FIRESTORE_ENABLED_ENV_VAR: "1"}, clear=False):
            deps1 = get_process_conversation_event_runtime_dependencies()
            deps2 = get_process_conversation_event_runtime_dependencies()
        self.assertEqual(build_count["n"], 1)
        self.assertIsInstance(deps1["store"], FirestoreStoreSettingsStore)
        self.assertIs(deps1["store"]._client, deps2["store"]._client)
        self.assertIs(deps1["store_name_provider"], deps1["region_name_provider"])
        self.assertIs(
            deps1["store_name_provider"]._client, deps2["store_name_provider"]._client
        )

    def test_does_not_cache_failed_client_construction(self):
        # checkout_session.test_does_not_cache_failed_client_constructionの横展開
        # (README.mdフェーズ続き483次回候補(2)のポイズンキャッシュ回避回帰テスト)。
        # 構築失敗時はキャッシュに保存されないため、原因(環境変数等)を是正した後の
        # 次回呼び出しでは再度構築を試み、成功する。`firestore_store_settings_store`は
        # `with`ブロックに入る前にimportしておく(test_returns_firestore_store_when_flag_
        # enabledと同じ理由: `mock.patch.dict(sys.modules, ...)`はブロック終了時に
        # sys.modules全体を入室前のスナップショットへ復元するため、ブロック内で新規に
        # importされたモジュールはブロックを抜けた時点でsys.modulesから消え、ブロックの外で
        # 再importすると別のモジュールオブジェクトになりisinstanceが偽になってしまう)。
        from firestore_store_settings_store import FirestoreStoreSettingsStore

        attempt = {"n": 0}

        def _fails_once_then_succeeds():
            attempt["n"] += 1
            if attempt["n"] == 1:
                raise RuntimeError("boom")
            return mock.Mock()

        fake_firestore_module = types.ModuleType("google.cloud.firestore")
        fake_firestore_module.Client = _fails_once_then_succeeds
        fake_cloud_pkg = types.ModuleType("google.cloud")
        fake_cloud_pkg.firestore = fake_firestore_module
        with mock.patch.dict(
            sys.modules,
            {"google.cloud": fake_cloud_pkg, "google.cloud.firestore": fake_firestore_module},
        ), mock.patch.dict(os.environ, {FIRESTORE_ENABLED_ENV_VAR: "1"}, clear=False):
            with self.assertRaises(RuntimeError):
                get_process_conversation_event_runtime_dependencies()
            deps = get_process_conversation_event_runtime_dependencies()
        self.assertEqual(attempt["n"], 2)
        self.assertIsInstance(deps["store"], FirestoreStoreSettingsStore)


class MainEntryPointTest(unittest.TestCase):
    """main()(functions_frameworkエントリポイント)のテスト(フェーズ続き197)。
    process_conversation_event_from_payload()自体の分岐は
    ProcessConversationEventFromPayloadTestで既にカバー済みのため、ここではCloud Tasksの
    JSONボディ取り出し配線・欠落時の空dictフォールバックのみを検証する。"""

    def test_missing_destination_payload_returns_400(self):
        request = _StubFlaskRequest({"type": "message"})

        response_body, status_code = main(request)

        self.assertEqual(status_code, 400)

    def test_empty_body_does_not_raise_and_returns_400(self):
        request = _StubFlaskRequest(None)

        response_body, status_code = main(request)

        self.assertEqual(status_code, 400)

    def test_llm_call_not_implemented_surfaces_as_500(self):
        payload = {
            "destination": "store-1",
            "type": "message",
            "source": {"userId": "U1"},
            "message": {"text": "来週土曜カットでお願いします"},
        }
        store = InMemoryStoreSettingsStore()
        store.set_business_hours_raw("store-1", "10:00-19:00")
        store.set_slot_interval_minutes("store-1", 30)
        store.set_owner_user_id("store-1", "U-owner")
        store.set_menu_durations("store-1", {"カット": 30})

        # get_process_conversation_event_runtime_dependencies()と同じ組み合わせのうち
        # storeのみ差し替えて、未実装のllm_callがdispatch経路で実際に呼ばれることを確認する。
        deps = get_process_conversation_event_runtime_dependencies()
        deps["store"] = store
        with unittest.mock.patch(
            "conversation_event_processor_assembly."
            "get_process_conversation_event_runtime_dependencies",
            return_value=deps,
        ):
            request = _StubFlaskRequest(payload)
            response_body, status_code = main(request)

        self.assertEqual(status_code, 500)
        self.assertIn("llm_call is not implemented yet", response_body)


if __name__ == "__main__":
    unittest.main()
