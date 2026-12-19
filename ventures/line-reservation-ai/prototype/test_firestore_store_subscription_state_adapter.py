"""firestore_store_subscription_state_adapter.FirestoreStoreSubscriptionStateStoreのテスト。

本物のgoogle-cloud-firestore SDKへは接続しない(実Firestoreプロジェクト自体がオーナー
承認待ち)。test_firestore_store_dunning_state_adapter.pyと同じ軽量フェイク(collection/
document/get/set(merge=True対応) のみを満たす最小インターフェース)を使う。
"""

import unittest
from datetime import datetime

from cloud_function_subscription_activated_webhook import StoreSubscriptionState
from firestore_store_subscription_state_adapter import FirestoreStoreSubscriptionStateStore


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

    def set(self, data: dict, merge: bool = False) -> None:
        if merge and self._doc_id in self._store:
            self._store[self._doc_id].update(data)
        else:
            self._store[self._doc_id] = dict(data)

    def update(self, data: dict) -> None:
        if self._doc_id not in self._store:
            raise KeyError(self._doc_id)
        self._store[self._doc_id].update(data)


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


class FirestoreStoreSubscriptionStateStoreTest(unittest.TestCase):
    def setUp(self):
        self.client = _FakeFirestoreClient()
        self.adapter = FirestoreStoreSubscriptionStateStore(self.client)

    def test_get_subscription_state_for_unknown_store_is_none(self):
        self.assertIsNone(self.adapter.get_subscription_state("store-1"))

    def test_get_subscription_state_for_store_never_contracted_is_none(self):
        # planが一度も設定されていない(契約したことがない)店舗。
        self.client._store["store-1"] = {"ownerUserId": "owner-1"}
        self.assertIsNone(self.adapter.get_subscription_state("store-1"))

    def test_get_subscription_state_builds_state_from_stored_fields(self):
        last_event_at = datetime(2026, 8, 17, 9, 55)
        self.client._store["store-1"] = {
            "ownerUserId": "owner-1",
            "plan": "スタンダードプラン",
            "nextBillingDate": "2026-09-17",
            "messageTone": "gentle",
            "suspensionReason": None,
            "lastSubscriptionEventTime": last_event_at,
        }
        state = self.adapter.get_subscription_state("store-1")
        self.assertEqual(state.store_id, "store-1")
        self.assertEqual(state.owner_line_user_id, "owner-1")
        self.assertEqual(state.plan_name, "スタンダードプラン")
        self.assertEqual(state.next_billing_date, "2026-09-17")
        self.assertEqual(state.message_tone, "gentle")
        self.assertIsNone(state.suspension_reason)
        self.assertEqual(state.last_subscription_event_time, last_event_at)

    def test_get_subscription_state_defaults_missing_owner_tone_and_billing_date(self):
        self.client._store["store-1"] = {"plan": "スタータープラン"}
        state = self.adapter.get_subscription_state("store-1")
        self.assertEqual(state.owner_line_user_id, "")
        self.assertEqual(state.message_tone, "standard")
        self.assertEqual(state.next_billing_date, "")
        # lastSubscriptionEventTime未保存(本ガード導入前からの既存店舗等)はNoneのまま。
        self.assertIsNone(state.last_subscription_event_time)

    def test_set_subscription_state_merges_without_clobbering_other_fields(self):
        self.client._store["store-1"] = {
            "ownerUserId": "owner-1",
            "businessName": "店舗A",
        }
        last_event_at = datetime(2026, 8, 17, 9, 55)
        state = StoreSubscriptionState(
            store_id="store-1",
            owner_line_user_id="owner-1",
            plan_name="プロプラン",
            next_billing_date="2026-09-20",
            message_tone="standard",
            suspension_reason=None,
            last_subscription_event_time=last_event_at,
        )
        self.adapter.set_subscription_state("store-1", state)
        stored = self.client._store["store-1"]
        self.assertEqual(stored["plan"], "プロプラン")
        self.assertEqual(stored["nextBillingDate"], "2026-09-20")
        self.assertEqual(stored["messageTone"], "standard")
        self.assertIsNone(stored["suspensionReason"])
        self.assertEqual(stored["lastSubscriptionEventTime"], last_event_at)
        # マージ書き込みのため、既存の無関係フィールドは消えない。
        self.assertEqual(stored["ownerUserId"], "owner-1")
        self.assertEqual(stored["businessName"], "店舗A")

    def test_set_then_get_subscription_state_round_trips_last_subscription_event_time(self):
        last_event_at = datetime(2026, 8, 17, 9, 55)
        state = StoreSubscriptionState(
            store_id="store-1",
            owner_line_user_id="owner-1",
            plan_name="スタンダードプラン",
            next_billing_date="2026-09-17",
            last_subscription_event_time=last_event_at,
        )
        self.adapter.set_subscription_state("store-1", state)
        self.assertEqual(
            self.adapter.get_subscription_state("store-1").last_subscription_event_time,
            last_event_at,
        )


if __name__ == "__main__":
    unittest.main()
