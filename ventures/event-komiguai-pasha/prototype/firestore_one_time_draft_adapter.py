"""one-time-draft-and-inquiry-store-firestore-adapter-design.md(フェーズ153)2節・5節の
設計を実コードに落とした、`one_time_draft`コレクション向けの実Firestore接続実装。

firestore_idempotency_key_index_adapter.pyと同じ方針で、google-cloud-firestore SDKを
直接importしない(`firestore_client`に`collection(name).document(id)`で取得したドキュメント
参照が、`get()`〈`.exists`・`.to_dict()`を持つSnapshotを返す〉・`set(data, merge=...)`を
満たせば、実SDKでもテスト用フェイクでも差し替え可能)。

design.md 5節が確定した安全側フォールバック方針どおり、`get()`はfail-open(接続エラー時は
`None`に合流し「見つからない」案内分岐へ委ねる)、`mark_payment_confirmed`・
`mark_expired_after_payment`・`mark_generation_result`はfail-closed(`.get()`の接続エラーを
捕捉せず伝播させ、Stripe Webhookの自動再送に委ねる)とする。

実`google-cloud-firestore`接続・実GCPプロジェクト作成はオーナー承認待ちのため、本モジュールは
机上設計をコード化したのみで、実際のFirestoreへの接続は行わない。
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from stripe_webhook import OneTimeDraft


class FirestoreOneTimeDraftStore:
    """OneTimeDraftStoreProtocol(stripe_webhook.py)の実Firestore接続実装
    (one_time_draft/{draft_id}を読み書きする)。InMemoryOneTimeDraftStoreと同じ契約を
    維持する(design.md 2節)。"""

    def __init__(self, firestore_client) -> None:
        self._drafts = firestore_client.collection("one_time_draft")

    def _doc_ref(self, draft_id: str):
        return self._drafts.document(draft_id)

    def create_draft(
        self,
        draft_id: str,
        *,
        event_memo: dict,
        expires_at: Optional[datetime] = None,
        status: str = "awaiting_payment",
    ) -> None:
        data = {
            "status": status,
            "eventMemo": event_memo,
            "draftIdLast4": draft_id[-4:] if draft_id else None,
        }
        if expires_at is not None:
            data["expireAt"] = expires_at
        self._doc_ref(draft_id).set(data)

    def get(self, draft_id: str) -> Optional[OneTimeDraft]:
        # design.md 5.2節: fail-open。接続エラー時は「見つからない」案内分岐に合流させる。
        try:
            snapshot = self._doc_ref(draft_id).get()
        except Exception:
            return None
        if not snapshot.exists:
            return None
        data = snapshot.to_dict() or {}
        return OneTimeDraft(
            draft_id=draft_id,
            status=data["status"],
            expires_at=data.get("expireAt"),
            checkout_session_id=data.get("checkoutSessionId"),
            customer_email=data.get("customerEmail"),
            payment_intent_id=data.get("paymentIntentId"),
            event_memo=data.get("eventMemo"),
            draft_id_last4=data.get("draftIdLast4"),
            generated_output=data.get("generatedOutput"),
        )

    def mark_payment_confirmed(
        self,
        draft_id: str,
        *,
        checkout_session_id: str,
        customer_email: Optional[str],
        payment_intent_id: Optional[str] = None,
    ) -> None:
        # design.md 5.3節: fail-closed。.get()の接続エラーは捕捉せず伝播させる
        # (Stripe Webhookの自動再送に委ねる)。
        snapshot = self._doc_ref(draft_id).get()
        if not snapshot.exists:
            return
        data = {
            "checkoutSessionId": checkout_session_id,
            "customerEmail": customer_email,
            "paymentIntentId": payment_intent_id,
            "status": "payment_confirmed",
        }
        self._doc_ref(draft_id).set(data, merge=True)

    def mark_expired_after_payment(self, draft_id: str) -> None:
        snapshot = self._doc_ref(draft_id).get()
        if not snapshot.exists:
            return
        self._doc_ref(draft_id).set({"status": "expired_after_payment"}, merge=True)

    def mark_generation_result(
        self, draft_id: str, *, status: str, output: Optional[dict] = None
    ) -> None:
        snapshot = self._doc_ref(draft_id).get()
        if not snapshot.exists:
            return
        data = {"status": status}
        if output is not None:
            data["generatedOutput"] = output
        self._doc_ref(draft_id).set(data, merge=True)
