"""firestore_inquiry_adapter.FirestoreInquiryCollectionのテスト。

本物のgoogle-cloud-firestore SDKへは接続しない(pending-approval.md記載の通り実
Firestoreプロジェクト自体がオーナー承認待ち)。InMemoryInquiryCollection
(inquiry_collection_store.py)と観測可能な振る舞いが一致すること(渡されたdocumentを
そのまま1ドキュメントとして永続化する橋渡しに徹すること)を検証する。
"""

import unittest

from firestore_inquiry_adapter import FirestoreInquiryCollection


class _FakeDocumentRef:
    def __init__(self, store: dict, doc_id: str):
        self._store = store
        self._doc_id = doc_id

    def set(self, data: dict) -> None:
        self._store[self._doc_id] = dict(data)


class _FakeCollection:
    def __init__(self, store: dict):
        self._store = store

    def document(self, doc_id: str) -> _FakeDocumentRef:
        return _FakeDocumentRef(self._store, doc_id)


class _FakeFirestoreClient:
    def __init__(self):
        self._store: dict = {}

    def collection(self, name: str):
        assert name == "inquiry"
        return _FakeCollection(self._store)


class FirestoreInquiryCollectionTest(unittest.TestCase):
    def setUp(self):
        self.client = _FakeFirestoreClient()
        self.collection = FirestoreInquiryCollection(self.client)

    def test_add_stores_document_as_is(self):
        document = {"email": "user@example.com", "message": "問い合わせ本文"}
        self.collection.add("inquiry-aaaa", document)
        self.assertEqual(self.client._store["inquiry-aaaa"], document)

    def test_add_does_not_mutate_caller_document_reference(self):
        document = {"email": "user@example.com"}
        self.collection.add("inquiry-bbbb", document)
        document["email"] = "mutated@example.com"
        self.assertEqual(self.client._store["inquiry-bbbb"]["email"], "user@example.com")

    def test_add_with_different_ids_keeps_documents_independent(self):
        self.collection.add("inquiry-cccc", {"message": "1件目"})
        self.collection.add("inquiry-dddd", {"message": "2件目"})
        self.assertEqual(self.client._store["inquiry-cccc"]["message"], "1件目")
        self.assertEqual(self.client._store["inquiry-dddd"]["message"], "2件目")


if __name__ == "__main__":
    unittest.main()
