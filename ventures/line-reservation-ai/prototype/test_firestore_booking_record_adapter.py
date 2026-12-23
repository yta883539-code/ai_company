"""firestore_booking_record_adapter.FirestoreBookingRecordStoreのテスト。

本物のgoogle-cloud-firestore SDKへは接続しない(実Firestoreプロジェクト自体がオーナー
承認待ち)。test_firestore_conversation_state_adapter.py等と同じ軽量フェイクをベースに、
本アダプタが使う`stores/{storeId}/bookingRecords/{autoId}`サブコレクション(自動採番ID・
`where()`チェーン・`collection_group()`)に対応させた最小インターフェースを使う。
"""

import itertools
import unittest
from datetime import date

from firestore_booking_record_adapter import FirestoreBookingRecordStore


def _matches(data: dict, filters: list) -> bool:
    for field, op, value in filters:
        actual = data.get(field)
        if op == "==":
            if actual != value:
                return False
        elif op == ">=":
            if not (actual >= value):
                return False
        elif op == "<=":
            if not (actual <= value):
                return False
        else:  # pragma: no cover - 本テストでは未使用の演算子
            raise AssertionError(f"unsupported op: {op}")
    return True


class _FakeSnapshot:
    def __init__(self, doc_id: str, data: dict, reference):
        self.id = doc_id
        self._data = data
        self.reference = reference

    def to_dict(self):
        return dict(self._data)


class _FakeRecordDocRef:
    def __init__(self, records: dict, doc_id: str):
        self._records = records
        self.id = doc_id

    def set(self, data: dict) -> None:
        self._records[self.id] = dict(data)

    def update(self, partial: dict) -> None:
        self._records[self.id].update(partial)


class _FakeQuery:
    def __init__(self, records: dict, filters: list):
        self._records = records
        self._filters = filters

    def where(self, field: str, op: str, value):
        return _FakeQuery(self._records, self._filters + [(field, op, value)])

    def stream(self):
        for doc_id, data in list(self._records.items()):
            if _matches(data, self._filters):
                yield _FakeSnapshot(doc_id, data, _FakeRecordDocRef(self._records, doc_id))


class _FakeBookingRecordsCollection:
    _id_counter = itertools.count(1)

    def __init__(self, records: dict):
        self._records = records

    def document(self, doc_id: str | None = None) -> _FakeRecordDocRef:
        if doc_id is None:
            doc_id = f"auto-{next(self._id_counter)}"
        return _FakeRecordDocRef(self._records, doc_id)

    def where(self, field: str, op: str, value):
        return _FakeQuery(self._records, [(field, op, value)])

    def stream(self):
        return _FakeQuery(self._records, []).stream()


class _FakeStoreDocumentRef:
    def __init__(self, records_by_store: dict, store_id: str):
        self._records_by_store = records_by_store
        self._store_id = store_id

    def collection(self, name: str) -> _FakeBookingRecordsCollection:
        assert name == "bookingRecords"
        records = self._records_by_store.setdefault(self._store_id, {})
        return _FakeBookingRecordsCollection(records)


class _FakeStoresCollection:
    def __init__(self, records_by_store: dict):
        self._records_by_store = records_by_store

    def document(self, store_id: str) -> _FakeStoreDocumentRef:
        return _FakeStoreDocumentRef(self._records_by_store, store_id)


class _FakeCollectionGroupQuery:
    def __init__(self, records_by_store: dict, filters: list):
        self._records_by_store = records_by_store
        self._filters = filters

    def where(self, field: str, op: str, value):
        return _FakeCollectionGroupQuery(self._records_by_store, self._filters + [(field, op, value)])

    def stream(self):
        for records in self._records_by_store.values():
            yield from _FakeQuery(records, self._filters).stream()


class _FakeFirestoreClient:
    def __init__(self):
        # {store_id: {doc_id: data}}
        self.records_by_store: dict = {}

    def collection(self, name: str):
        assert name == "stores"
        return _FakeStoresCollection(self.records_by_store)

    def collection_group(self, name: str):
        assert name == "bookingRecords"
        return _FakeCollectionGroupQuery(self.records_by_store, [])


class FirestoreBookingRecordStoreTest(unittest.TestCase):
    def setUp(self):
        self.client = _FakeFirestoreClient()
        self.store = FirestoreBookingRecordStore(self.client)

    def test_list_booking_entries_filters_by_store_and_date_range_and_sorts(self):
        self.store.record_confirmed(
            "store-1", ("store-1", "2026-08-10", "10:00"), "佐藤", "カラー"
        )
        self.store.record_confirmed(
            "store-1", ("store-1", "2026-08-09", "15:30"), "田中", "カット"
        )
        self.store.record_confirmed(
            "store-1", ("store-1", "2026-08-15", "09:00"), "山田", "パーマ"
        )  # 範囲外
        self.store.record_confirmed(
            "store-2", ("store-2", "2026-08-09", "11:00"), "鈴木", "カット"
        )  # 別店舗

        entries = self.store.list_booking_entries(
            "store-1", date(2026, 8, 9), date(2026, 8, 10)
        )

        self.assertEqual([e.customer_name for e in entries], ["田中", "佐藤"])
        self.assertEqual(entries[0].store_id, "store-1")
        self.assertEqual(entries[0].slot_key, ("store-1", "2026-08-09", "15:30"))

    def test_count_confirmed_bookings_counts_per_store_including_cancelled(self):
        slot_a = ("store-1", "2026-08-09", "15:30")
        slot_b = ("store-1", "2026-08-10", "10:00")
        self.store.record_confirmed("store-1", slot_a, "田中", "カット")
        self.store.record_confirmed("store-1", slot_b, "佐藤", "カラー")
        self.store.record_cancelled("store-1", slot_a, "キャンセル済み")

        self.assertEqual(self.store.count_confirmed_bookings("store-1"), 2)
        self.assertEqual(self.store.count_confirmed_bookings("store-2"), 0)

    def test_customer_records_searches_across_all_stores(self):
        self.store.record_confirmed(
            "store-1", ("store-1", "2026-08-09", "15:30"), "田中", "カット"
        )
        self.store.record_confirmed(
            "store-2", ("store-2", "2026-08-11", "12:00"), "田中", "シェービング"
        )
        self.store.record_confirmed(
            "store-1", ("store-1", "2026-08-12", "13:00"), "佐藤", "カラー"
        )

        records = self.store.customer_records("田中")

        self.assertEqual(len(records), 2)
        self.assertEqual({r.menu for r in records}, {"カット", "シェービング"})

    def test_record_cancelled_excludes_from_booking_list_but_keeps_in_customer_records(self):
        slot = ("store-1", "2026-08-09", "15:30")
        self.store.record_confirmed("store-1", slot, "田中", "カット")

        self.store.record_cancelled("store-1", slot, "キャンセル済み")

        self.assertEqual(
            self.store.list_booking_entries("store-1", date(2026, 8, 1), date(2026, 8, 31)),
            [],
        )
        records = self.store.customer_records("田中")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].status, "キャンセル済み")

    def test_record_visited_and_no_show_confirmed_update_status(self):
        slot_visited = ("store-1", "2026-08-09", "15:30")
        slot_no_show = ("store-1", "2026-08-10", "10:00")
        self.store.record_confirmed("store-1", slot_visited, "田中", "カット")
        self.store.record_confirmed("store-1", slot_no_show, "佐藤", "カラー")

        self.store.record_visited("store-1", slot_visited)
        self.store.record_no_show_confirmed("store-1", slot_no_show)

        tanaka = self.store.customer_records("田中")[0]
        sato = self.store.customer_records("佐藤")[0]
        self.assertEqual(tanaka.status, "来店済み")
        self.assertEqual(sato.status, "無断キャンセル確定")

    def test_record_reminder_replied_sets_flag_independent_of_status(self):
        slot = ("store-1", "2026-08-09", "15:30")
        self.store.record_confirmed("store-1", slot, "田中", "カット")

        self.store.record_reminder_replied("store-1", slot)

        self.assertTrue(self.store.customer_records("田中")[0].reminder_replied)

    def test_record_cancelled_for_unknown_slot_does_not_raise(self):
        self.store.record_cancelled("store-1", ("store-1", "2026-08-09", "15:30"), "キャンセル済み")  # 例外なし

    def test_find_upcoming_bookings_for_customer_excludes_cancelled_and_other_customers(self):
        upcoming = ("store-1", "2026-08-09", "15:30")
        cancelled = ("store-1", "2026-08-10", "10:00")
        self.store.record_confirmed("store-1", upcoming, "田中", "カット")
        self.store.record_confirmed("store-1", cancelled, "田中", "カラー")
        self.store.record_cancelled("store-1", cancelled, "キャンセル済み")
        self.store.record_confirmed("store-1", ("store-1", "2026-08-11", "09:00"), "佐藤", "パーマ")

        result = self.store.find_upcoming_bookings_for_customer("store-1", "田中")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0].slot_key, upcoming)

    def test_count_unique_customers_deduplicates_repeat_visits(self):
        self.store.record_confirmed("store-1", ("store-1", "2026-08-09", "15:30"), "田中", "カット")
        self.store.record_confirmed("store-1", ("store-1", "2026-08-16", "15:30"), "田中", "カット")
        self.store.record_confirmed("store-1", ("store-1", "2026-08-10", "10:00"), "佐藤", "カラー")

        self.assertEqual(self.store.count_unique_customers("store-1"), 2)

    def test_rebooking_same_slot_after_cancellation_creates_second_record_not_overwrite(self):
        # 同じslot_keyが一度キャンセルされた後、別の顧客が同じ日時枠を再度予約したケース
        # (auto採番IDを使う理由そのもの)。
        slot = ("store-1", "2026-08-09", "15:30")
        self.store.record_confirmed("store-1", slot, "田中", "カット")
        self.store.record_cancelled("store-1", slot, "キャンセル済み")
        self.store.record_confirmed("store-1", slot, "佐藤", "カラー")

        self.assertEqual(self.store.count_confirmed_bookings("store-1"), 2)
        entries = self.store.list_booking_entries("store-1", date(2026, 8, 1), date(2026, 8, 31))
        self.assertEqual([e.customer_name for e in entries], ["佐藤"])


if __name__ == "__main__":
    unittest.main()
