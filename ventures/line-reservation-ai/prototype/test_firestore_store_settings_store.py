"""firestore_store_settings_store.FirestoreStoreSettingsStoreのテスト。

本物のgoogle-cloud-firestore SDKへは接続しない(test_firestore_store_profile_store.pyと
同じ方針)。store.document().get()/.set(merge=True)のみを満たす軽量フェイクを実装し、
InMemoryStoreSettingsStore(store_settings_save_flow.py)と観測可能な振る舞いが一致する
こと、および`weekdayBusinessHoursRaw`のFirestoreマップキー文字列化/復元(モジュール
docstring参照)を検証する。
"""

import unittest

from firestore_store_settings_store import FirestoreStoreSettingsStore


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


class _FakeCollection:
    def __init__(self, store: dict):
        self._store = store

    def document(self, doc_id: str) -> _FakeDocumentRef:
        return _FakeDocumentRef(self._store, doc_id)


class _FakeFirestoreClient:
    def __init__(self):
        self._collections: dict[str, dict] = {}

    def collection(self, name: str) -> _FakeCollection:
        return _FakeCollection(self._collections.setdefault(name, {}))


class _RaisingDocumentRef:
    def get(self):
        raise RuntimeError("firestore permission denied")


class _RaisingCollection:
    def document(self, doc_id: str) -> _RaisingDocumentRef:
        return _RaisingDocumentRef()


class _RaisingFirestoreClient:
    def collection(self, name: str) -> _RaisingCollection:
        return _RaisingCollection()


class FirestoreStoreSettingsStoreTest(unittest.TestCase):
    def test_get_business_hours_raw_returns_empty_string_when_document_missing(self):
        store = FirestoreStoreSettingsStore(_FakeFirestoreClient())
        self.assertEqual(store.get_business_hours_raw("store-1"), "")

    def test_set_then_get_business_hours_raw_round_trips(self):
        store = FirestoreStoreSettingsStore(_FakeFirestoreClient())
        store.set_business_hours_raw("store-1", "10:00-19:00")
        self.assertEqual(store.get_business_hours_raw("store-1"), "10:00-19:00")

    def test_get_business_hours_raw_returns_empty_string_on_connection_error(self):
        store = FirestoreStoreSettingsStore(_RaisingFirestoreClient())
        self.assertEqual(store.get_business_hours_raw("store-1"), "")

    def test_set_then_get_closed_weekdays_round_trips(self):
        store = FirestoreStoreSettingsStore(_FakeFirestoreClient())
        store.set_closed_weekdays("store-1", [0, 6])
        self.assertEqual(store.get_closed_weekdays("store-1"), [0, 6])

    def test_get_closed_weekdays_returns_empty_list_when_unset(self):
        store = FirestoreStoreSettingsStore(_FakeFirestoreClient())
        self.assertEqual(store.get_closed_weekdays("store-1"), [])

    def test_set_then_get_closed_dates_round_trips(self):
        store = FirestoreStoreSettingsStore(_FakeFirestoreClient())
        store.set_closed_dates("store-1", ["2026-12-31", "2027-01-01"])
        self.assertEqual(
            store.get_closed_dates("store-1"), ["2026-12-31", "2027-01-01"]
        )

    def test_set_then_get_slot_interval_minutes_round_trips(self):
        store = FirestoreStoreSettingsStore(_FakeFirestoreClient())
        store.set_slot_interval_minutes("store-1", 15)
        self.assertEqual(store.get_slot_interval_minutes("store-1"), 15)

    def test_get_slot_interval_minutes_returns_none_when_unset(self):
        store = FirestoreStoreSettingsStore(_FakeFirestoreClient())
        self.assertIsNone(store.get_slot_interval_minutes("store-1"))

    def test_set_then_get_weekday_business_hours_raw_round_trips_as_int_keys(self):
        # モジュールdocstring: Firestoreのmap型はキーに文字列しか使えないため書き込み時に
        # str化するが、読み出し時はparse_weekday_business_hours_raw()の契約通りint keyへ
        # 復元する。
        store = FirestoreStoreSettingsStore(_FakeFirestoreClient())
        store.set_weekday_business_hours_raw("store-1", {5: "10:00-15:00", 6: "休業"})

        result = store.get_weekday_business_hours_raw("store-1")

        self.assertEqual(result, {5: "10:00-15:00", 6: "休業"})
        self.assertTrue(all(isinstance(key, int) for key in result))

    def test_weekday_business_hours_raw_stored_with_string_keys(self):
        client = _FakeFirestoreClient()
        store = FirestoreStoreSettingsStore(client)
        store.set_weekday_business_hours_raw("store-1", {0: "10:00-19:00"})

        raw_document = client._collections["stores"]["store-1"]

        self.assertEqual(raw_document["weekdayBusinessHoursRaw"], {"0": "10:00-19:00"})

    def test_get_weekday_business_hours_raw_returns_empty_dict_when_unset(self):
        store = FirestoreStoreSettingsStore(_FakeFirestoreClient())
        self.assertEqual(store.get_weekday_business_hours_raw("store-1"), {})

    def test_get_weekday_business_hours_raw_skips_invalid_keys_defensively(self):
        # 通常はこのアダプタ経由で書き込んだ値のみが読み出される想定だが、design記載の
        # 防御的処理(非数値・範囲外キーの除外)自体を検証する。
        client = _FakeFirestoreClient()
        client._collections["stores"] = {
            "store-1": {
                "weekdayBusinessHoursRaw": {
                    "2": "09:00-18:00",
                    "not-a-number": "10:00-19:00",
                    "9": "10:00-19:00",
                }
            }
        }
        store = FirestoreStoreSettingsStore(client)

        self.assertEqual(store.get_weekday_business_hours_raw("store-1"), {2: "09:00-18:00"})

    def test_fields_share_the_same_store_document(self):
        # firestore_store_profile_storeの既存フィールド(ownerUserId等)と同一ドキュメントを
        # 共有する設計(モジュールdocstring)を確認する。
        store = FirestoreStoreSettingsStore(_FakeFirestoreClient())
        store.set_owner_user_id("store-1", "U123")
        store.set_business_hours_raw("store-1", "10:00-19:00")

        self.assertEqual(store.get_owner_user_id("store-1"), "U123")
        self.assertEqual(store.get_business_hours_raw("store-1"), "10:00-19:00")


if __name__ == "__main__":
    unittest.main()
