"""conversation-state-wiring-design.md 3.1節`ConversationStateStoreProtocol`に対する
実Firestore接続実装。firestore_store_dunning_state_adapter.py等と同型の方針を踏襲し、
google-cloud-firestore SDKを直接importしない(`firestore_client`が
`collection(name).document(id)`を辿って得たドキュメント参照が`get()`(`.exists`を持つ
Snapshotを返す)・`set(data)`・`delete()`を持てば実SDKでもテスト用フェイクでも差し替え可能)。

firestore-data-model.md 3節準拠、`stores/{storeId}/conversations/{sessionId}`
(sessionId = LINE userId)のサブコレクション1件分のget/set/deleteのみを扱う。永続化対象の
dictは`engine.ConversationFlowStateMachine.export_state_for_persistence()`/
`cloud_function_process_event.ConversationEventProcessor._persist_conversation_state()`
が既に同スキーマ(camelCaseキー、processorCacheを含む)へ変換済みのため、本アダプタ自身は
フィールド名の変換を一切行わない薄いパススルー(`InMemoryConversationStateStore`と同じ
挙動、実Firestoreへの差し替え先のみが異なる)。

本クラスのFirestoreアダプタ自体は他6アダプタ(profile/settings/dunning/subscription/
cancellation/document_provider/stripe_event_id)と同様コード化済みだが、
`conversation_event_processor_assembly.get_process_conversation_event_runtime_dependencies()`
への結線は本フェーズまで抜けていた〈孤立モジュール〉(subscription_store・
cancellation_store・store_name_provider/region_name_providerがそれぞれフェーズ続き469・
472・476で辿った経路と同型)。本フェーズで結線する。

読み取り・書き込み・削除失敗時は例外を再raiseする(dunning_store・subscription_store・
cancellation_store等、会話の冪等性・一貫性に関わるストアと同じ安全側方針。
`get_process_conversation_event_runtime_dependencies()`の「Firestoreクライアント構築自体の
失敗は再raiseする」方針とも整合する)。`set()`はドキュメント全体を置き換える(mergeしない)。
会話状態ドキュメントは本ストアのみが所有するフィールド集合であり(他アダプタのような
`stores/{storeId}`直下での他フィールドとの同居が無い)、`_persist_conversation_state()`が
`export_state_for_persistence()`と`_export_processor_cache_for_user()`の結果を呼び出し側で
既にマージ済みのdictを渡してくるため、部分更新による差分計算は不要。
"""

from __future__ import annotations

from typing import Optional


class FirestoreConversationStateStore:
    """ConversationStateStoreProtocolの`stores/{storeId}/conversations/{sessionId}`向け
    実Firestore接続実装(design 3節)。
    """

    def __init__(self, firestore_client) -> None:
        self._client = firestore_client
        self._stores = firestore_client.collection("stores")

    def get(self, store_id: str, user_id: str) -> Optional[dict]:
        snapshot = self._conversations(store_id).document(user_id).get()
        if not snapshot.exists:
            return None
        return snapshot.to_dict() or None

    def set(self, store_id: str, user_id: str, data: dict) -> None:
        self._conversations(store_id).document(user_id).set(data)

    def delete(self, store_id: str, user_id: str) -> None:
        self._conversations(store_id).document(user_id).delete()

    def _conversations(self, store_id: str):
        return self._stores.document(store_id).collection("conversations")
