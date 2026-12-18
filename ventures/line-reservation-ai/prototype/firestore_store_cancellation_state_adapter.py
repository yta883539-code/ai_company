"""cancellation-store-firestore-adapter-design.md 3節の設計を実コードに落としたもの。
firestore_store_subscription_state_adapter.py・firestore_store_dunning_state_adapter.pyと
同型の方針を踏襲し、google-cloud-firestore SDKを直接importしない(`firestore_client`が
`collection(name).document(id)`で取得したドキュメント参照が`get()`(`.exists`を持つ
Snapshotを返す)・`set(data, merge=True)`を持てば実SDKでもテスト用フェイクでも差し替え可能)。

design.md 3節の方針により、`get_cancellation_state()`・`set_cancellation_state()`は
いずれも読み取り・書き込み失敗時に例外を再raiseする(未設定側への自動フォールバック禁止。
課金・契約状態の整合性に関わるため安全側ではなく明示的なエラーとする)。

`plan_name`・`owner_line_user_id`・`message_tone`・`suspension_reason`・
`last_subscription_event_time`・`blocked_but_billing_owner_notified_at`・
`cancel_at_period_end`・`current_period_end`は`subscription_store`・`store_profile_store`と
同一のFirestoreフィールドを共有する(design.md 2.1節・2.2節)。`period_end_date`
(`periodEndDate`)・`last_subscription_updated_event_time`(`lastSubscriptionUpdatedEventTime`)
のみ本アダプタが新規に定義するフィールドである(design.md 2.3節・2.4節)。
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent))

from cloud_function_subscription_cancelled_webhook import (  # noqa: E402
    StoreSubscriptionState as StoreCancellationState,
)


class FirestoreStoreCancellationStateStore:
    """StoreCancellationStateStoreProtocolのstores/{storeId}向け実Firestore接続実装
    (cancellation-store-firestore-adapter-design.md 3節)。
    """

    def __init__(self, firestore_client) -> None:
        self._stores = firestore_client.collection("stores")

    def get_cancellation_state(self, store_id: str) -> Optional[StoreCancellationState]:
        snapshot = self._stores.document(store_id).get()
        if not snapshot.exists:
            return None
        data = snapshot.to_dict() or {}
        plan = data.get("plan")
        if plan is None:
            # 一度も契約したことがない店舗(design.md 3節、subscription_storeと同じ判断)。
            return None
        return StoreCancellationState(
            store_id=store_id,
            owner_line_user_id=data.get("ownerUserId", ""),
            plan_name=plan,
            period_end_date=data.get("periodEndDate", ""),
            message_tone=data.get("messageTone", "standard"),
            suspension_reason=data.get("suspensionReason"),
            blocked_but_billing_owner_notified_at=data.get("blockedButBillingOwnerNotifiedAt"),
            last_subscription_event_time=data.get("lastSubscriptionEventTime"),
            last_subscription_updated_event_time=data.get("lastSubscriptionUpdatedEventTime"),
            cancel_at_period_end=data.get("cancelAtPeriodEnd", False),
            current_period_end=data.get("currentPeriodEnd"),
        )

    def set_cancellation_state(self, store_id: str, state: StoreCancellationState) -> None:
        self._stores.document(store_id).set(
            {
                "plan": state.plan_name,
                "ownerUserId": state.owner_line_user_id,
                "periodEndDate": state.period_end_date,
                "messageTone": state.message_tone,
                "suspensionReason": state.suspension_reason,
                "blockedButBillingOwnerNotifiedAt": state.blocked_but_billing_owner_notified_at,
                "lastSubscriptionEventTime": state.last_subscription_event_time,
                "lastSubscriptionUpdatedEventTime": state.last_subscription_updated_event_time,
                "cancelAtPeriodEnd": state.cancel_at_period_end,
                "currentPeriodEnd": state.current_period_end,
            },
            merge=True,
        )
