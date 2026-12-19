"""firestore_store_dunning_state_adapter.FirestoreStoreDunningStateStoreのテスト。

本物のgoogle-cloud-firestore SDKへは接続しない(実Firestoreプロジェクト自体がオーナー
承認待ち)。test_firestore_store_profile_store.pyと同じ軽量フェイク(collection/document/
get/set(merge=True対応) のみを満たす最小インターフェース)を使う。
"""

import unittest
from datetime import datetime

from checkout_session import DEFAULT_LIFF_ID, build_liff_checkout_link
from cloud_function_send_dunning_notifications import StoreDunningState
from dunning_notification_scheduler import DUNNING_CONFIG_A_7DAYS
from firestore_store_dunning_state_adapter import FirestoreStoreDunningStateStore


class _FakeSnapshot:
    def __init__(self, exists: bool, data: dict | None):
        self.exists = exists
        self._data = data

    def to_dict(self):
        return self._data


class _FakeDocumentRef:
    def __init__(self, store: dict, doc_id: str):
        self._store = store
        self._doc_id = doc_id

    def get(self):
        data = self._store.get(self._doc_id)
        return _FakeSnapshot(exists=data is not None, data=dict(data) if data else None)

    def update(self, data: dict) -> None:
        if self._doc_id not in self._store:
            raise KeyError(self._doc_id)
        self._store[self._doc_id].update(data)

    def set(self, data: dict, merge: bool = False) -> None:
        if merge and self._doc_id in self._store:
            self._store[self._doc_id].update(data)
        else:
            self._store[self._doc_id] = dict(data)


class _FakeCollection:
    def __init__(self, expected_name: str, name: str, store: dict):
        assert name == expected_name
        self._store = store

    def document(self, doc_id: str) -> _FakeDocumentRef:
        return _FakeDocumentRef(self._store, doc_id)


class _FakeFirestoreClient:
    def __init__(self):
        self._store: dict = {}

    def collection(self, name: str):
        return _FakeCollection("stores", name, self._store)


class FirestoreStoreDunningStateStoreTest(unittest.TestCase):
    def setUp(self):
        self.client = _FakeFirestoreClient()
        self.adapter = FirestoreStoreDunningStateStore(self.client)

    def test_get_dunning_state_for_unknown_store_is_none(self):
        self.assertIsNone(self.adapter.get_dunning_state("store-1"))

    def test_get_dunning_state_for_store_never_dunning_is_none(self):
        # ownerUserId等の通常フィールドだけが存在し、決済失敗が一度も検知されていない店舗。
        self.client._store["store-1"] = {"ownerUserId": "owner-1", "plan": "standard"}
        self.assertIsNone(self.adapter.get_dunning_state("store-1"))

    def test_get_dunning_state_builds_state_from_stored_fields(self):
        detected_at = datetime(2026, 8, 17, 10, 0)
        last_event_at = datetime(2026, 8, 17, 9, 55)
        self.client._store["store-1"] = {
            "ownerUserId": "owner-1",
            "paymentFailureDetectedAt": detected_at,
            "messageTone": "gentle",
            "suspensionReason": None,
            "sentEventKeys": ["detected"],
            "plan": "standard",
            "lastPaymentEventTime": last_event_at,
        }
        state = self.adapter.get_dunning_state("store-1")
        self.assertEqual(state.store_id, "store-1")
        self.assertEqual(state.owner_line_user_id, "owner-1")
        self.assertEqual(state.payment_failure_detected_at, detected_at)
        self.assertEqual(state.config, DUNNING_CONFIG_A_7DAYS)
        self.assertEqual(
            state.payment_page_url,
            build_liff_checkout_link("store-1", liff_id=DEFAULT_LIFF_ID),
        )
        self.assertEqual(state.message_tone, "gentle")
        self.assertIsNone(state.suspension_reason)
        self.assertEqual(state.sent_event_keys, {"detected"})
        self.assertEqual(state.last_payment_event_time, last_event_at)

    def test_get_dunning_state_defaults_missing_owner_and_tone(self):
        self.client._store["store-1"] = {"suspensionReason": "payment_failed"}
        state = self.adapter.get_dunning_state("store-1")
        self.assertEqual(state.owner_line_user_id, "")
        self.assertEqual(state.message_tone, "standard")
        self.assertEqual(state.sent_event_keys, set())
        # lastPaymentEventTime未保存(本ガード導入前からの既存店舗等)はNoneのまま
        # (payment-failure-detected-at-event-order-guard-design.md 2節の後方互換方針通り)。
        self.assertIsNone(state.last_payment_event_time)

    def test_set_dunning_state_merges_without_clobbering_other_fields(self):
        self.client._store["store-1"] = {
            "ownerUserId": "owner-1",
            "plan": "standard",
            "businessName": "店舗A",
        }
        detected_at = datetime(2026, 8, 17, 10, 0)
        last_event_at = datetime(2026, 8, 17, 9, 55)
        state = StoreDunningState(
            store_id="store-1",
            owner_line_user_id="owner-1",
            payment_failure_detected_at=detected_at,
            config=DUNNING_CONFIG_A_7DAYS,
            payment_page_url=build_liff_checkout_link("store-1"),
            message_tone="standard",
            suspension_reason=None,
            sent_event_keys={"detected", "reminder:midpoint"},
            last_payment_event_time=last_event_at,
        )
        self.adapter.set_dunning_state("store-1", state)
        stored = self.client._store["store-1"]
        self.assertEqual(stored["paymentFailureDetectedAt"], detected_at)
        self.assertEqual(stored["messageTone"], "standard")
        self.assertIsNone(stored["suspensionReason"])
        self.assertEqual(stored["sentEventKeys"], ["detected", "reminder:midpoint"])
        self.assertEqual(stored["lastPaymentEventTime"], last_event_at)
        # マージ書き込みのため、既存の無関係フィールドは消えない。
        self.assertEqual(stored["ownerUserId"], "owner-1")
        self.assertEqual(stored["businessName"], "店舗A")

    def test_set_then_get_dunning_state_round_trips_last_payment_event_time(self):
        last_event_at = datetime(2026, 8, 17, 9, 55)
        state = StoreDunningState(
            store_id="store-1",
            owner_line_user_id="owner-1",
            payment_failure_detected_at=datetime(2026, 8, 17, 10, 0),
            config=DUNNING_CONFIG_A_7DAYS,
            payment_page_url=build_liff_checkout_link("store-1"),
            sent_event_keys={"detected"},
            last_payment_event_time=last_event_at,
        )
        self.adapter.set_dunning_state("store-1", state)
        self.assertEqual(
            self.adapter.get_dunning_state("store-1").last_payment_event_time,
            last_event_at,
        )

    def test_set_dunning_state_writes_sent_event_keys_sorted(self):
        self.client._store["store-1"] = {}
        state = StoreDunningState(
            store_id="store-1",
            owner_line_user_id="owner-1",
            payment_failure_detected_at=datetime(2026, 8, 17, 10, 0),
            config=DUNNING_CONFIG_A_7DAYS,
            payment_page_url=build_liff_checkout_link("store-1"),
            sent_event_keys={"reminder:final", "detected"},
        )
        self.adapter.set_dunning_state("store-1", state)
        self.assertEqual(
            self.client._store["store-1"]["sentEventKeys"], ["detected", "reminder:final"]
        )


if __name__ == "__main__":
    unittest.main()
