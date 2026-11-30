"""firestore_one_time_draft_adapter.FirestoreOneTimeDraftStoreのテスト。

本物のgoogle-cloud-firestore SDKへは接続しない(pending-approval.md記載の通り実
Firestoreプロジェクト自体がオーナー承認待ち)。test_firestore_idempotency_key_index_
adapter.pyと同じ軽量フェイク(collection/document/get/set のみを満たす最小インター
フェース)を使い、InMemoryOneTimeDraftStore(stripe_webhook.py)と観測可能な振る舞いが
一致すること、およびdesign.md 5節が確定したfail-open/fail-closedの安全側フォールバック
方針を検証する。
"""

import unittest
from datetime import datetime, timezone

from firestore_one_time_draft_adapter import FirestoreOneTimeDraftStore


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


class _RaisingDocumentRef:
    """`.get()`が常に接続エラーを送出するドキュメント参照(fail-open/fail-closed検証用)。"""

    def get(self):
        raise RuntimeError("simulated network error")

    def set(self, data: dict, merge: bool = False) -> None:
        raise AssertionError("get()失敗時はset()に到達しないはず")


class _RaisingCollection:
    def document(self, doc_id: str):
        return _RaisingDocumentRef()


class _FakeFirestoreClient:
    def __init__(self, *, raise_on_get: bool = False):
        self._store: dict = {}
        self._raise_on_get = raise_on_get

    def collection(self, name: str):
        assert name == "one_time_draft"
        if self._raise_on_get:
            return _RaisingCollection()
        return _FakeCollection(self._store)


class FirestoreOneTimeDraftStoreTest(unittest.TestCase):
    def setUp(self):
        self.client = _FakeFirestoreClient()
        self.store = FirestoreOneTimeDraftStore(self.client)
        self.now = datetime(2026, 11, 30, 19, 0, tzinfo=timezone.utc)

    def test_create_draft_writes_status_event_memo_and_last4(self):
        self.store.create_draft(
            "draft-aaaa1234", event_memo={"event_name": "テスト祭"}, expires_at=self.now
        )
        stored = self.client._store["draft-aaaa1234"]
        self.assertEqual(stored["status"], "awaiting_payment")
        self.assertEqual(stored["eventMemo"], {"event_name": "テスト祭"})
        self.assertEqual(stored["draftIdLast4"], "1234")
        self.assertEqual(stored["expireAt"], self.now)

    def test_create_draft_without_expires_at_omits_expire_field(self):
        self.store.create_draft("draft-bbbb", event_memo={})
        self.assertNotIn("expireAt", self.client._store["draft-bbbb"])

    def test_get_returns_none_when_document_missing(self):
        self.assertIsNone(self.store.get("no-such-draft"))

    def test_get_maps_camel_case_fields_back_to_dataclass(self):
        self.store.create_draft("draft-cccc", event_memo={"k": "v"})
        self.store.mark_payment_confirmed(
            "draft-cccc",
            checkout_session_id="cs_123",
            customer_email="user@example.com",
            payment_intent_id="pi_123",
        )
        draft = self.store.get("draft-cccc")
        self.assertEqual(draft.status, "payment_confirmed")
        self.assertEqual(draft.checkout_session_id, "cs_123")
        self.assertEqual(draft.customer_email, "user@example.com")
        self.assertEqual(draft.payment_intent_id, "pi_123")
        self.assertEqual(draft.event_memo, {"k": "v"})

    def test_get_is_fail_open_on_connection_error(self):
        raising_client = _FakeFirestoreClient(raise_on_get=True)
        store = FirestoreOneTimeDraftStore(raising_client)
        self.assertIsNone(store.get("draft-aaaa"))

    def test_mark_payment_confirmed_is_noop_when_draft_missing(self):
        self.store.mark_payment_confirmed(
            "no-such-draft", checkout_session_id="cs_1", customer_email=None
        )
        self.assertNotIn("no-such-draft", self.client._store)

    def test_mark_expired_after_payment_updates_status(self):
        self.store.create_draft("draft-dddd", event_memo={})
        self.store.mark_expired_after_payment("draft-dddd")
        self.assertEqual(self.client._store["draft-dddd"]["status"], "expired_after_payment")

    def test_mark_generation_result_writes_output_only_when_given(self):
        self.store.create_draft("draft-eeee", event_memo={})
        self.store.mark_generation_result("draft-eeee", status="generated", output={"a": 1})
        self.assertEqual(self.client._store["draft-eeee"]["generatedOutput"], {"a": 1})

        self.store.create_draft("draft-ffff", event_memo={})
        self.store.mark_generation_result("draft-ffff", status="out_of_scope")
        self.assertNotIn("generatedOutput", self.client._store["draft-ffff"])

    def test_mark_methods_are_fail_closed_on_connection_error(self):
        raising_client = _FakeFirestoreClient(raise_on_get=True)
        store = FirestoreOneTimeDraftStore(raising_client)
        with self.assertRaises(RuntimeError):
            store.mark_payment_confirmed(
                "draft-aaaa", checkout_session_id="cs_1", customer_email=None
            )
        with self.assertRaises(RuntimeError):
            store.mark_expired_after_payment("draft-aaaa")
        with self.assertRaises(RuntimeError):
            store.mark_generation_result("draft-aaaa", status="generated")


if __name__ == "__main__":
    unittest.main()
