"""dunning-store-firestore-adapter-design.md 3節の設計を実コードに落としたもの。
firestore_store_profile_store.py・firestore_stripe_event_id_adapter.pyと同型の方針を踏襲し、
google-cloud-firestore SDKを直接importしない(`firestore_client`が
`collection(name).document(id)`で取得したドキュメント参照が`get()`(`.exists`を持つ
Snapshotを返す)・`set(data, merge=True)`を持てば実SDKでもテスト用フェイクでも差し替え可能)。

design.md 3節の方針により、`get_dunning_state()`・`set_dunning_state()`はいずれも
読み取り・書き込み失敗時に例外を再raiseする(FirestoreStoreProfileStore等の一部メソッドと
異なり「未設定」側へフォールバックしない。design.md 3節: 二重予約防止と同種の、課金状態の
整合性が崩れるリスクを避けるため)。

`StoreDunningState`(cloud_function_send_dunning_notifications.py)には本設計時点より後に
`last_payment_event_time`(payment-failure-detected-at-event-order-guard-design.md)が
追加されている。design.md 5節5.(フェーズ続き457で発見)を受け、本フェーズで新規フィールド
`lastPaymentEventTime`として永続化対応した(design.md 5節1.と同じ`stores/{storeId}`
ドキュメント内、新規コレクションなし)。他の日時フィールド(`paymentFailureDetectedAt`)と
同じく、未設定時は`None`(Firestore上は未設定キー)として扱う。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from checkout_session import DEFAULT_LIFF_ID, build_liff_checkout_link  # noqa: E402
from cloud_function_send_dunning_notifications import StoreDunningState  # noqa: E402
from dunning_notification_scheduler import config_for_plan  # noqa: E402


class FirestoreStoreDunningStateStore:
    """StoreDunningStateStoreProtocolのstores/{storeId}向け実Firestore接続実装
    (design.md 3節)。configフィールドは永続化せず`plan`から`config_for_plan()`で都度導出し、
    payment_page_urlも永続化せず`build_liff_checkout_link()`で都度組み立てる(design.md 2.1節・
    4節)。last_payment_event_timeは`lastPaymentEventTime`として永続化する(design.md 5節5.)。
    """

    def __init__(self, firestore_client, *, liff_id: str = DEFAULT_LIFF_ID) -> None:
        self._stores = firestore_client.collection("stores")
        self._liff_id = liff_id

    def get_dunning_state(self, store_id: str) -> StoreDunningState | None:
        snapshot = self._stores.document(store_id).get()
        if not snapshot.exists:
            return None
        data = snapshot.to_dict() or {}
        if data.get("paymentFailureDetectedAt") is None and data.get("suspensionReason") is None:
            # dunning対象になったことが一度もない店舗。呼び出し元の既存の
            # 「state is None の場合は処理をスキップ」フォールバックに委ねる(design.md 3節)。
            return None
        return StoreDunningState(
            store_id=store_id,
            owner_line_user_id=data.get("ownerUserId", ""),
            payment_failure_detected_at=data.get("paymentFailureDetectedAt"),
            config=config_for_plan(data.get("plan")),
            payment_page_url=build_liff_checkout_link(store_id, liff_id=self._liff_id),
            message_tone=data.get("messageTone", "standard"),
            suspension_reason=data.get("suspensionReason"),
            sent_event_keys=set(data.get("sentEventKeys", [])),
            last_payment_event_time=data.get("lastPaymentEventTime"),
        )

    def set_dunning_state(self, store_id: str, state: StoreDunningState) -> None:
        self._stores.document(store_id).set(
            {
                "paymentFailureDetectedAt": state.payment_failure_detected_at,
                "messageTone": state.message_tone,
                "suspensionReason": state.suspension_reason,
                "sentEventKeys": sorted(state.sent_event_keys),
                "lastPaymentEventTime": state.last_payment_event_time,
            },
            merge=True,
        )
