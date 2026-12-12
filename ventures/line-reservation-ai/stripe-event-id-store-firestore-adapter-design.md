# event.idべき等性Store(processed_stripe_events)の実Firestore接続アダプタ設計

## 1. 背景

runtime-dependency-switching-design.md 3.3節は`get_stripe_webhook_runtime_dependencies()`の
5ストア(`dunning_store`・`subscription_store`・`cancellation_store`・`store_profile_store`・
`event_id_store`)のうちFirestoreアダプタが未設計の4ストアを残課題としていた。フェーズ続き452で
`store_profile_store`分は既存の`FirestoreStoreProfileStore`を再利用して実コード化済みのため、
本ドキュメントは残り3ストア(`dunning_store`・`subscription_store`・`cancellation_store`)より先に、
対応するFirestoreアダプタ自体が最も単純な`event_id_store`(`StripeEventIdStoreProtocol`、
stripe-event-idempotency-design.md)について設計する。

kura-pashaのstripe-event-id-store-firestore-adapter-design.md(フェーズ続き290相当)が
line-webhook-event-id-store-firestore-adapter-design.mdの前例を踏まえて確立した方針
「Firestoreアダプタは実GCPプロジェクト・実SDKへ接続しない純粋なPythonコードとして
机上実装可能」をそのまま横展開する。

## 2. 設計方針

- **コレクション名**: `processed_stripe_events`(kura-pashaと同名。本ventureのstoreは
  `stores/{storeId}`サブコレクション構成だが、Stripeイベントの重複排除は店舗に紐づかない
  グローバルな`event.id`単位のため、kura-pashaと同じくトップレベルコレクションとする)。
  ドキュメントIDは`event_id`。
- **フィールド**: `processed_at`(`mark_processed`時刻)のみ。TTL(`expires_at`)は本フェーズの
  対象外とする。kura-pasha側の裏取り(フェーズ続き291、WebSearchによる複数の独立した技術系
  解説記事での確認。Stripe公式ドキュメントでの一次確認は未達)と同じ前提
  (Stripeイベントの再送は通常数日〈目安72時間前後〉以内に収まる)を採用し、将来必要になった
  場合に改めて検討する。
- **`has_processed()`**: ドキュメントの`exists`をそのまま返す。
- **`mark_processed()`**: `processed_at`を`set()`で書き込む(冪等キーのため再呼び出しも許容)。
- **読み取り失敗時のフォールバック**: 本venture既存の`FirestoreStoreProfileStore`・
  `FirestoreStoreSettingsStore`は`get()`失敗時に例外を再raiseする方針(二重予約防止の前提を
  崩さないため)だが、本ストアは性質が異なる。`has_processed()`が読み取り失敗時に例外を伝播させると
  Stripe側の正常な再送処理自体がブロックされてしまうため、kura-pashaと同じ判断で「未処理」
  (`False`)に倒す安全側フォールバックを採用する(重複排除が一時的に機能しなくても、最悪
  ハンドラが同一イベントを2回処理するだけで、処理自体は継続できる)。`mark_processed()`の
  書き込み失敗は吸収せず、呼び出し元(`receive_stripe_webhook()`)への例外伝播を許容する
  (他アダプタと同じ)。

```python
class FirestoreStripeEventIdStore:
    """StripeEventIdStoreProtocol(processed_stripe_events/{eventId}向け)の
    実Firestore接続実装。TTLは本フェーズの対象外。
    """

    def __init__(self, firestore_client) -> None:
        self._collection = firestore_client.collection("processed_stripe_events")

    def has_processed(self, event_id: str) -> bool:
        try:
            snapshot = self._collection.document(event_id).get()
        except Exception:
            return False
        return bool(snapshot.exists)

    def mark_processed(self, event_id: str) -> None:
        self._collection.document(event_id).set({"processed_at": datetime.now(timezone.utc)})
```

## 3. 検討事項

- **`firestore.rules`の更新**: 本venture既存のルールは`match /{document=**} { allow read,
  write: if false; }`という全コレクション共通のdeny-allフォールバックを既に持つ
  (kura-pashaのようなコレクション個別列挙方式ではない)。新規コレクション`processed_stripe_events`
  もこのフォールバックで既にdeny-allとなるため、`firestore.rules`自体の変更は不要。
- **複合インデックス**: `has_processed()`/`mark_processed()`いずれもドキュメントID
  (`event_id`)単位の直接アクセスのみで範囲クエリ・ソートを伴わないため、
  firestore-composite-index-plan.mdの対象外。
- **依存ライブラリ**: 他アダプタと同じく`google-cloud-firestore`を想定し、
  `firestore_client`をコンストラクタ注入する(直接importしない)。実SDK未接続の間は
  `InMemoryStripeEventIdStore`を使い続ける。
- **`get_stripe_webhook_runtime_dependencies()`への結線**: 本ドキュメントはアダプタの
  机上設計のみを対象とする。実際の結線(`LINE_RESERVATION_AI_FIRESTORE_ENABLED`フラグ経由での
  `event_id_store`差し替え)は次フェーズ以降の候補として残す。

## 4. 残課題・次回候補

- 実Firestoreプロジェクト・GCPアカウントの開設自体はオーナー承認待ちであり、本クラスを実際に
  `receive_stripe_webhook()`へ注入する結合作業は承認後に行う。
- `get_stripe_webhook_runtime_dependencies()`への結線(`store_profile_store`分と同じ
  `LINE_RESERVATION_AI_FIRESTORE_ENABLED`環境変数パターン)。
- `dunning_store`・`subscription_store`・`cancellation_store`の3ストアは対応するFirestore
  アダプタ自体が未設計のまま残る。

最終更新: 2026-12-12 05:00 UTC(新規作成。runtime-dependency-switching-design.md 3.3節の
残り4ストアのうち、kura-pashaの前例を横展開しやすい`event_id_store`を先行して設計)。
