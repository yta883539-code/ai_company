"""firestore_conversation_state_adapter.FirestoreConversationStateStoreのテスト。

本物のgoogle-cloud-firestore SDKへは接続しない(実Firestoreプロジェクト自体がオーナー
承認待ち)。test_firestore_store_dunning_state_adapter.py等と同じ軽量フェイクをベースに、
本アダプタが使う`stores/{storeId}/conversations/{sessionId}`サブコレクション(`delete()`
を含む)に対応させた最小インターフェースを使う。
"""

import unittest

from firestore_conversation_state_adapter import FirestoreConversationStateStore


class _FakeSnapshot:
    def __init__(self, exists: bool, data: dict | None):
        self.exists = exists
        self._data = data

    def to_dict(self):
        return self._data


class _FakeSubDocumentRef:
    def __init__(self, store: dict, doc_id: str):
        self._store = store
        self._doc_id = doc_id

    def get(self):
        data = self._store.get(self._doc_id)
        return _FakeSnapshot(exists=data is not None, data=dict(data) if data else None)

    def set(self, data: dict) -> None:
        self._store[self._doc_id] = dict(data)

    def delete(self) -> None:
        self._store.pop(self._doc_id, None)


class _FakeConversationsCollection:
    def __init__(self, store: dict):
        self._store = store

    def document(self, doc_id: str) -> _FakeSubDocumentRef:
        return _FakeSubDocumentRef(self._store, doc_id)


class _FakeStoreDocumentRef:
    def __init__(self, conversations_by_store: dict, store_id: str):
        self._conversations_by_store = conversations_by_store
        self._store_id = store_id

    def collection(self, name: str) -> _FakeConversationsCollection:
        assert name == "conversations"
        conversations = self._conversations_by_store.setdefault(self._store_id, {})
        return _FakeConversationsCollection(conversations)


class _FakeStoresCollection:
    def __init__(self, conversations_by_store: dict):
        self._conversations_by_store = conversations_by_store

    def document(self, store_id: str) -> _FakeStoreDocumentRef:
        return _FakeStoreDocumentRef(self._conversations_by_store, store_id)


class _FakeFirestoreClient:
    def __init__(self):
        # {store_id: {user_id: data}}
        self.conversations_by_store: dict = {}

    def collection(self, name: str):
        assert name == "stores"
        return _FakeStoresCollection(self.conversations_by_store)


class FirestoreConversationStateStoreTest(unittest.TestCase):
    def setUp(self):
        self.client = _FakeFirestoreClient()
        self.adapter = FirestoreConversationStateStore(self.client)

    def test_get_for_unknown_conversation_is_none(self):
        self.assertIsNone(self.adapter.get("store-1", "user-1"))

    def test_set_then_get_round_trips_full_document(self):
        data = {
            "stage": "candidates_presented",
            "slotKey": "2026-08-09_15:30",
            "name": None,
            "menu": "カット",
            "candidates": [{"slotKey": "2026-08-09_15:30", "label": "8/9(土) 15:30〜", "startMinutes": 840}],
            "reconfirmCount": 0,
            "lastActivityAt": "2026-08-09T06:00:00",
            "emojiUsedLast": False,
            "processorCache": {"heldLabel": "8/9(土) 15:30〜"},
        }
        self.adapter.set("store-1", "user-1", data)
        self.assertEqual(self.adapter.get("store-1", "user-1"), data)

    def test_set_replaces_document_entirely_without_merge(self):
        # InMemoryConversationStateStoreと同じ「ドキュメント全体を置き換える」挙動
        # (他アダプタのような部分merge/updateは行わない、docstring参照)。
        self.adapter.set("store-1", "user-1", {"stage": "awaiting_details", "menu": "カット"})
        self.adapter.set("store-1", "user-1", {"stage": "confirmed"})
        self.assertEqual(self.adapter.get("store-1", "user-1"), {"stage": "confirmed"})

    def test_delete_removes_conversation_document(self):
        self.adapter.set("store-1", "user-1", {"stage": "confirmed"})
        self.adapter.delete("store-1", "user-1")
        self.assertIsNone(self.adapter.get("store-1", "user-1"))

    def test_delete_of_unknown_conversation_is_idempotent(self):
        self.adapter.delete("store-1", "user-1")  # 例外を送出しないこと

    def test_different_users_and_stores_are_isolated(self):
        self.adapter.set("store-1", "user-1", {"stage": "confirmed"})
        self.adapter.set("store-1", "user-2", {"stage": "awaiting_details"})
        self.adapter.set("store-2", "user-1", {"stage": "candidates_presented"})
        self.assertEqual(self.adapter.get("store-1", "user-1"), {"stage": "confirmed"})
        self.assertEqual(self.adapter.get("store-1", "user-2"), {"stage": "awaiting_details"})
        self.assertEqual(self.adapter.get("store-2", "user-1"), {"stage": "candidates_presented"})


if __name__ == "__main__":
    unittest.main()
