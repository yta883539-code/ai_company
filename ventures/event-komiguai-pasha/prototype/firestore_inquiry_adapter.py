"""one-time-draft-and-inquiry-store-firestore-adapter-design.md(フェーズ153)3節の設計を
実コードに落とした、`inquiry`コレクション向けの実Firestore接続実装。

firestore_idempotency_key_index_adapter.pyと同じ方針で、google-cloud-firestore SDKを
直接importしない。呼び出し元(inquiry_form_http_entry.receive_inquiry_form_submission)は
重複検知済みの場合のみ本メソッドを呼ぶ(inquiry_collection_store.py docstring参照)ため、
本アダプタは衝突検知を持たない素直な`set()`で新規作成する(design.md 3節)。

実`google-cloud-firestore`接続・実GCPプロジェクト作成はオーナー承認待ちのため、本モジュールは
机上設計をコード化したのみで、実際のFirestoreへの接続は行わない。
"""

from __future__ import annotations


class FirestoreInquiryCollection:
    """InquiryCollectionProtocol(inquiry_collection_store.py)の実Firestore接続実装
    (inquiry/{inquiry_id}への新規書き込みのみを行う)。"""

    def __init__(self, firestore_client) -> None:
        self._inquiries = firestore_client.collection("inquiry")

    def add(self, inquiry_id: str, document: dict) -> None:
        self._inquiries.document(inquiry_id).set(document)
