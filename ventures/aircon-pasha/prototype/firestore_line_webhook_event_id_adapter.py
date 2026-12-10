"""line-webhook-event-id-idempotency-design.md(本venture側の次回候補として残っていた
「実装時(オーナー承認後)はFirestoreアダプタへの移行」)に対し、kura-pashaフェーズ288の
firestore_line_webhook_event_id_adapter.pyをそのまま横展開したもの(InMemoryと異なり
venture固有のドメイン型に依存しないため、差分なしで移植可能)。
firestore_user_profile_adapter.pyと同型の方針を踏襲し、google-cloud-firestore SDKを
直接importしない(`firestore_client`に`collection(name).document(id)`で取得した
ドキュメント参照が`get()`(`.exists`・`.to_dict()`を持つSnapshotを返す)・`set(data)`を
持てば実SDKでもテスト用フェイクでも差し替え可能)。

`InMemoryLineWebhookEventIdStore`(cloud_function_webhook.py)と異なり、TTL超過の能動的な
失効処理は実装しない。`expires_at`フィールドをFirestoreネイティブの「TTLポリシー」機能の
対象に設定することでドキュメントの自動削除をFirestore側に委譲する設計のため(kura-pasha
design.md 2節と同じ判断)。
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

#: line-webhook-event-id-idempotency-design.md 4節で定義したデフォルト値
#: (cloud_function_webhook.pyのDEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDSと同じ値だが、
#: 循環import回避のためここでは独立した定数として持つ)。
DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS = 7 * 24 * 60 * 60


class FirestoreLineWebhookEventIdStore:
    """LineWebhookEventIdStoreProtocol(line_webhook_event_ids/{webhookEventId}向け)の
    実Firestore接続実装。
    """

    def __init__(
        self,
        firestore_client,
        *,
        ttl_seconds: int = DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS,
    ) -> None:
        self._collection = firestore_client.collection("line_webhook_event_ids")
        self._ttl_seconds = ttl_seconds

    def has_processed(
        self, webhook_event_id: str, *, now: Optional[datetime] = None
    ) -> bool:
        try:
            snapshot = self._collection.document(webhook_event_id).get()
        except Exception:
            # ネットワークエラー・権限エラー等は「未処理」(False)に倒す。重複排除ストアが
            # 一時的に読めない場合でも、LINE側の再送を正常にハンドルできるよう処理続行を
            # 優先する安全側の判断(kura-pasha design.md 2節と同じ)。
            return False
        return bool(snapshot.exists)

    def mark_processed(
        self, webhook_event_id: str, *, now: Optional[datetime] = None
    ) -> None:
        resolved_now = now if now is not None else datetime.now(timezone.utc)
        self._collection.document(webhook_event_id).set(
            {
                "processed_at": resolved_now,
                "expires_at": resolved_now + timedelta(seconds=self._ttl_seconds),
            }
        )
