"""firestore_store_cancellation_state_adapter.FirestoreStoreCancellationStateStoreのテスト。

本物のgoogle-cloud-firestore SDKへは接続しない(実Firestoreプロジェクト自体がオーナー
承認待ち)。test_firestore_store_subscription_state_adapter.pyと同じ軽量フェイク
(collection/document/get/set(merge=True対応) のみを満たす最小インターフェース)を使う。
"""

import unittest
from datetime import datetime

from cloud_function_subscription_cancelled_webhook import StoreSubscriptionState
from firestore_store_cancellation_state_adapter import FirestoreStoreCancellationStateStore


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


class FirestoreStoreCancellationStateStoreTest(unittest.TestCase):
    def setUp(self):
        self.client = _FakeFirestoreClient()
        self.adapter = FirestoreStoreCancellationStateStore(self.client)

    def test_get_cancellation_state_for_unknown_store_is_none(self):
        self.assertIsNone(self.adapter.get_cancellation_state("store-1"))

    def test_get_cancellation_state_for_store_never_contracted_is_none(self):
        # planが一度も設定されていない(契約したことがない)店舗(design.md 3節)。
        self.client._store["store-1"] = {"ownerUserId": "owner-1"}
        self.assertIsNone(self.adapter.get_cancellation_state("store-1"))

    def test_get_cancellation_state_builds_state_from_stored_fields(self):
        last_event_at = datetime(2026, 8, 17, 9, 55)
        last_updated_event_at = datetime(2026, 12, 1, 3, 0)
        current_period_end_at = datetime(2026, 12, 20, 0, 0)
        self.client._store["store-1"] = {
            "ownerUserId": "owner-1",
            "plan": "スタンダードプラン",
            "periodEndDate": "2026-12-20",
            "messageTone": "gentle",
            "suspensionReason": None,
            "blockedButBillingOwnerNotifiedAt": "2026-11-30T10:00:00Z",
            "lastSubscriptionEventTime": last_event_at,
            "lastSubscriptionUpdatedEventTime": last_updated_event_at,
            "cancelAtPeriodEnd": True,
            "currentPeriodEnd": current_period_end_at,
        }
        state = self.adapter.get_cancellation_state("store-1")
        self.assertEqual(state.store_id, "store-1")
        self.assertEqual(state.owner_line_user_id, "owner-1")
        self.assertEqual(state.plan_name, "スタンダードプラン")
        self.assertEqual(state.period_end_date, "2026-12-20")
        self.assertEqual(state.message_tone, "gentle")
        self.assertIsNone(state.suspension_reason)
        self.assertEqual(state.blocked_but_billing_owner_notified_at, "2026-11-30T10:00:00Z")
        self.assertEqual(state.last_subscription_event_time, last_event_at)
        self.assertEqual(state.last_subscription_updated_event_time, last_updated_event_at)
        self.assertTrue(state.cancel_at_period_end)
        self.assertEqual(state.current_period_end, current_period_end_at)

    def test_get_cancellation_state_defaults_missing_optional_fields(self):
        self.client._store["store-1"] = {"plan": "スタータープラン"}
        state = self.adapter.get_cancellation_state("store-1")
        self.assertEqual(state.owner_line_user_id, "")
        self.assertEqual(state.period_end_date, "")
        self.assertEqual(state.message_tone, "standard")
        self.assertIsNone(state.suspension_reason)
        self.assertIsNone(state.blocked_but_billing_owner_notified_at)
        # lastSubscriptionEventTime等、未保存(本ガード導入前からの既存店舗等)はNoneのまま。
        self.assertIsNone(state.last_subscription_event_time)
        self.assertIsNone(state.last_subscription_updated_event_time)
        self.assertFalse(state.cancel_at_period_end)
        self.assertIsNone(state.current_period_end)

    def test_set_cancellation_state_merges_without_clobbering_other_fields(self):
        self.client._store["store-1"] = {
            "ownerUserId": "owner-1",
            "businessName": "店舗A",
        }
        last_event_at = datetime(2026, 8, 17, 9, 55)
        state = StoreSubscriptionState(
            store_id="store-1",
            owner_line_user_id="owner-1",
            plan_name="プロプラン",
            period_end_date="2026-12-25",
            message_tone="standard",
            suspension_reason=None,
            blocked_but_billing_owner_notified_at=None,
            last_subscription_event_time=last_event_at,
            last_subscription_updated_event_time=None,
            cancel_at_period_end=True,
            current_period_end=None,
        )
        self.adapter.set_cancellation_state("store-1", state)
        stored = self.client._store["store-1"]
        self.assertEqual(stored["plan"], "プロプラン")
        self.assertEqual(stored["periodEndDate"], "2026-12-25")
        self.assertEqual(stored["messageTone"], "standard")
        self.assertIsNone(stored["suspensionReason"])
        self.assertEqual(stored["lastSubscriptionEventTime"], last_event_at)
        self.assertTrue(stored["cancelAtPeriodEnd"])
        # マージ書き込みのため、既存の無関係フィールドは消えない。
        self.assertEqual(stored["ownerUserId"], "owner-1")
        self.assertEqual(stored["businessName"], "店舗A")

    def test_set_then_get_cancellation_state_round_trips_new_fields(self):
        last_updated_event_at = datetime(2026, 12, 1, 3, 0)
        state = StoreSubscriptionState(
            store_id="store-1",
            owner_line_user_id="owner-1",
            plan_name="スタンダードプラン",
            period_end_date="2026-12-20",
            last_subscription_updated_event_time=last_updated_event_at,
        )
        self.adapter.set_cancellation_state("store-1", state)
        round_tripped = self.adapter.get_cancellation_state("store-1")
        self.assertEqual(round_tripped.period_end_date, "2026-12-20")
        self.assertEqual(round_tripped.last_subscription_updated_event_time, last_updated_event_at)

    def test_set_cancellation_state_writes_owner_line_user_id_to_avoid_regression_on_next_read(self):
        # design.md 3節末尾: get→(ハンドラ処理)→setの往復構成のため、読み取った値を
        # そのまま書き戻さないと次回読み取り時にownerUserIdが空文字列へ後退するリスクがある。
        self.client._store["store-1"] = {"ownerUserId": "owner-1", "plan": "スタンダードプラン"}
        state = self.adapter.get_cancellation_state("store-1")
        state.suspension_reason = "cancelled"
        self.adapter.set_cancellation_state("store-1", state)
        self.assertEqual(self.client._store["store-1"]["ownerUserId"], "owner-1")


if __name__ == "__main__":
    unittest.main()
