"""subscription-store-firestore-adapter-design.md 3節の設計を実コードに落としたもの。
firestore_store_dunning_state_adapter.pyと同型の方針を踏襲し、google-cloud-firestore
SDKを直接importしない(`firestore_client`が`collection(name).document(id)`で取得した
ドキュメント参照が`get()`(`.exists`を持つSnapshotを返す)・`set(data, merge=True)`を
持てば実SDKでもテスト用フェイクでも差し替え可能)。

design.md 3節の方針により、`get_subscription_state()`・`set_subscription_state()`は
いずれも読み取り・書き込み失敗時に例外を再raiseする(未設定側への自動フォールバック禁止。
課金・契約状態の整合性に関わるため安全側ではなく明示的なエラーとする)。

`plan_name`は専用フィールドを持たず、既存の`plan`フィールド(表示名そのもの、design.md
2.1節)をそのまま読み書きする。`plan`が未設定(None)の場合は「一度も契約したことがない
店舗」とみなしNoneを返す(design.md 3節)。

concurrent-webhook-store-document-write-race-design.md 4節(b)の部分更新方式を実装した
(フェーズ続き474)。`get_subscription_state()`が読んだ生データをstore_id単位で
`self._last_read`に記録しておき、`set_subscription_state()`では読み取り時点の値と
書き込み時点の値を比較して実際に変化したフィールドのみ`update()`する。これにより、
他アダプタ(cancellation_store等)が自分の`get()`より後に書き込んだ共有フィールドを、
古い値のまま無条件に上書きしてしまうlost updateを防ぐ。このインスタンスで一度も
`get()`していない(または未契約だった)store_idへの初回書き込みは比較の基準がないため、
従来通り`set(merge=True)`で全フィールドを書き戻す。
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).parent))

from cloud_function_subscription_activated_webhook import (  # noqa: E402
    StoreSubscriptionState,
)


class FirestoreStoreSubscriptionStateStore:
    """StoreSubscriptionStateStoreProtocolのstores/{storeId}向け実Firestore接続実装
    (subscription-store-firestore-adapter-design.md 3節)。
    """

    def __init__(self, firestore_client) -> None:
        self._stores = firestore_client.collection("stores")
        self._last_read: dict[str, dict] = {}

    def get_subscription_state(self, store_id: str) -> Optional[StoreSubscriptionState]:
        snapshot = self._stores.document(store_id).get()
        if not snapshot.exists:
            self._last_read.pop(store_id, None)
            return None
        data = snapshot.to_dict() or {}
        plan = data.get("plan")
        if plan is None:
            # 一度も契約したことがない店舗(design.md 2.1節・3節)。
            self._last_read.pop(store_id, None)
            return None
        self._last_read[store_id] = dict(data)
        return StoreSubscriptionState(
            store_id=store_id,
            owner_line_user_id=data.get("ownerUserId", ""),
            plan_name=plan,
            next_billing_date=data.get("nextBillingDate", ""),
            message_tone=data.get("messageTone", "standard"),
            suspension_reason=data.get("suspensionReason"),
            last_subscription_event_time=data.get("lastSubscriptionEventTime"),
        )

    def set_subscription_state(self, store_id: str, state: StoreSubscriptionState) -> None:
        new_values = {
            "plan": state.plan_name,
            "nextBillingDate": state.next_billing_date,
            "messageTone": state.message_tone,
            "suspensionReason": state.suspension_reason,
            "lastSubscriptionEventTime": state.last_subscription_event_time,
        }
        baseline = self._last_read.get(store_id)
        if baseline is None:
            # このインスタンスでget()していない(または未契約だった)店舗への初回書き込み。
            # 差分比較の基準がないため、従来通り全フィールドを書き戻す。
            self._stores.document(store_id).set(new_values, merge=True)
        else:
            changed = {k: v for k, v in new_values.items() if baseline.get(k) != v}
            if changed:
                self._stores.document(store_id).update(changed)
        self._last_read[store_id] = {**(baseline or {}), **new_values}
