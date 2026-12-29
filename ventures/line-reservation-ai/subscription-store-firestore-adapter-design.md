# subscription_store(StoreSubscriptionStateStoreProtocol)の実Firestore接続アダプタ設計

## 1. 背景・範囲

dunning-store-firestore-adapter-design.md 5節2.の次回候補「`subscription_store`
(`StoreSubscriptionStateStoreProtocol`)のFirestoreアダプタ設計」を受け、本フェーズは
これに対応する。`cancellation_store`(`StoreCancellationStateStoreProtocol`)は
フィールド構成が異なる別クラス(subscription-deleted-event-routing-design.md 3節)の
ため、引き続き次回候補とする(4節)。

対象は`StoreSubscriptionStateStoreProtocol`
(`prototype/stripe_webhook_entry_point.py` 140-143行目)、状態型は
`cloud_function_subscription_activated_webhook.StoreSubscriptionState`
(同ファイル72-91行目、7フィールド)。

## 2. 永続化対象フィールドの棚卸し

`firestore-data-model.md`(`stores/{storeId}`)・既存の他アダプタ設計と突き合わせると
以下の通り分かれる。

| フィールド | 既存のFirestore定義 | 本フェーズの扱い |
| --- | --- | --- |
| `store_id` | `stores/{storeId}`のドキュメントID自体 | 既存。新規フィールド不要 |
| `owner_line_user_id` | 定義済み(`ownerUserId`、store-profile-store-firestore-adapter-design.md 19節) | 既存フィールドを再利用 |
| `message_tone` | 定義済み(`messageTone`、firestore-data-model.md 1節) | 既存フィールドを再利用 |
| `suspension_reason` | 定義済み(`suspensionReason`、firestore-data-model.md 1節) | 既存フィールドを再利用 |
| `plan_name` | 定義済み(`plan`、store-profile-store-firestore-adapter-design.md 15節周辺) | **既存フィールドをそのまま再利用**(2.1節) |
| `next_billing_date` | 未定義 | 新規フィールド`nextBillingDate`(string)として定義(2.2節) |
| `last_subscription_event_time` | 未定義 | 新規フィールド`lastSubscriptionEventTime`として定義(2.3節、`lastPaymentEventTime`〈dunning-store-firestore-adapter-design.md 7節〉と同型) |

### 2.1. `plan_name`は`plan`フィールドをそのまま再利用できる(新規発見)

`dunning_store`側の`config`(2.1節、都度導出方針)と同様に、`plan_name`も専用フィールドが
要るか確認したところ、**専用フィールド不要**という結論に至った。`subscription_plan_sync.py`
の`LOOKUP_KEY_TO_PLAN`(55-59行目)は、Stripeの`price.lookup_key`を
「スタータープラン」「スタンダードプラン」「プロプラン」という表示名そのものへ解決しており、
`sync_plan_on_subscription_event()`はこの表示名文字列を直接`store.set_plan()`
(`stores/{storeId}.plan`)へ書き込んでいる。`cloud_function_subscription_activated_
webhook.py`のテストケース(235・254・269行目)で使われる`plan_name="スタンダードプラン"`も
同一の文字列である。つまり`plan`フィールドは最初から「プラン表示名」を保持しており、
`dunning_store`の`config`のような形式変換(キー→設定オブジェクト)は不要で、
`get_subscription_state()`は`data.get("plan")`をそのまま`plan_name`に充てればよい。

### 2.2. `next_billing_date`の型

`StoreSubscriptionState.next_billing_date`はdataclass定義上`str`型(72-91行目、
`datetime`ではない)であり、Stripeの請求期間終端をどのような文字列形式(ISO 8601日付等)で
保持するかはWebhookペイロード解決側(本設計の対象外)の責務とする。本アダプタは
受け取った文字列をそのまま`nextBillingDate`(Firestoreのstring型)として読み書きする
だけで、日付パース・タイムゾーン変換は行わない(`checkoutSessionCompletedEventTime`等の
Timestamp型フィールドとは異なる扱いである点に注意)。

### 2.3. `last_subscription_event_time`は`lastPaymentEventTime`と同型の次回候補を解消する

subscription-event-order-guard-design.md(41-49行目)は`last_subscription_event_time`
を「同時刻以前のイベントを重複/古いとみなして無視する」順序ガードに使っており、
payment-failure-detected-at-event-order-guard-design.mdの`last_payment_event_time`
(dunning-store-firestore-adapter-design.md 5節5.で発見・7節で解消済み)と全く同じ構造の
ギャップである。本フェーズで併せて`lastSubscriptionEventTime`として定義し、
`FirestoreStoreSubscriptionStateStore`の読み書き対象に含める(3節)。これにより、
実Firestore接続後にプロセス再起動をまたいでも順序ガードが有効になる
(dunning側7節と同じ効果)。

## 3. 設計方針・コード例

- **コレクション**: `stores/{storeId}`(新規コレクションなし、dunning_storeと同一ドキュメント)。
- **新規フィールド**: `nextBillingDate`(string)・`lastSubscriptionEventTime`
  (Firestoreのtimestamp型、未設定時はキー自体が存在しない。2.3節)。
- **読み取り失敗時フォールバック**: dunning_store・store_profile_storeの既存方針
  (例外を再raise、InMemoryへの自動フォールバック禁止)を踏襲する。課金・契約状態の
  整合性に関わるため安全側ではなく明示的なエラーとする(dunning-store-firestore-
  adapter-design.md 3節と同じ判断)。
- **`get_subscription_state()`の未登録/未契約店舗判定**: `plan`が`None`の場合は
  「一度も契約したことがない店舗」とみなし`None`を返す(呼び出し元の既存の
  「state is None の場合は処理をスキップ」フォールバックに委ねる、dunning_store
  47-51行目と同型の判断)。
- **`set_subscription_state()`**: `merge=True`で書き込む(`stores/{storeId}`は他の
  多数のフィールドを同時に保持するドキュメントのため上書き禁止、既存アダプタ群と
  同じ理由)。

```python
class FirestoreStoreSubscriptionStateStore:
    """StoreSubscriptionStateStoreProtocolのstores/{storeId}向け実Firestore接続実装。
    plan_nameは専用フィールドを持たず、既存の`plan`フィールド(表示名そのもの、2.1節)を
    そのまま読み書きする。
    """

    def __init__(self, firestore_client) -> None:
        self._stores = firestore_client.collection("stores")

    def get_subscription_state(self, store_id: str) -> Optional[StoreSubscriptionState]:
        snapshot = self._stores.document(store_id).get()
        if not snapshot.exists:
            return None
        data = snapshot.to_dict() or {}
        plan = data.get("plan")
        if plan is None:
            # 一度も契約したことがない店舗(2.1節・3節)。
            return None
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
        self._stores.document(store_id).set(
            {
                "plan": state.plan_name,
                "nextBillingDate": state.next_billing_date,
                "messageTone": state.message_tone,
                "suspensionReason": state.suspension_reason,
                "lastSubscriptionEventTime": state.last_subscription_event_time,
            },
            merge=True,
        )
```

`set_subscription_state()`が`plan`フィールドを書き込む点は、`subscription_plan_sync.py`
の`sync_plan_on_subscription_event()`(`customer.subscription.updated`専用、差分がある
場合のみ`set_plan()`を呼ぶ)と書き込み元が重複しうる。両者は呼び出しタイミングが異なる
想定(`sync_plan_on_subscription_event()`は`.updated`、本ストアは
`handle_subscription_activated()`経由の初回契約時)だが、実際の結線時(5節4.)に
二重書き込みで不整合が生じないか確認が必要な点を次回候補とする(5節6.)。

## 4. 残課題・次回候補

1. ~~`cancellation_store`(`StoreCancellationStateStoreProtocol`)のFirestoreアダプタ設計
   (`subscription_store`とはフィールド構成が異なる別クラスである点に注意、
   subscription-deleted-event-routing-design.md 3節)。~~
   → cancellation-store-firestore-adapter-design.mdとして新規作成・実コード化
   (`prototype/firestore_store_cancellation_state_adapter.py`)・結線
   (`get_stripe_webhook_runtime_dependencies()`の`cancellation_store`引数)まで完了済み
   (フェーズ続き471・472)。本項目は2026-12-29 16:57 UTC(フェーズ続き520)の棚卸しで
   陳腐化(既に対応済みを未着手のまま記載)と判明し訂正。
2. ~~本ドキュメント3節のコード例(`FirestoreStoreSubscriptionStateStore`)自体の実コード化
   (`prototype/firestore_store_subscription_state_adapter.py`新規作成)・テスト追加。~~
   → フェーズ続き462で実施済み(下記フェーズログ参照)。
3. ~~2.の実コード化後、`get_stripe_webhook_runtime_dependencies()`への結線
   (`subscription_store`引数)。まだ未着手(本クラスは現時点でどこからも呼び出されない、
   孤立モジュール)。~~
   → `prototype/stripe_webhook_entry_point.py`の`get_stripe_webhook_runtime_dependencies()`
   (532-568行目)で`subscription_store`引数への結線が完了していることをコードで確認した
   (フェーズ続き469)。本項目は2026-12-29 16:57 UTC(フェーズ続き520)の棚卸しで陳腐化
   (既に対応済みを未着手のまま記載)と判明し訂正。
4. ~~1.の実コード化後、`get_stripe_webhook_runtime_dependencies()`への結線
   (`cancellation_store`引数)。~~
   → 同関数(229行目引数・361行目以降の呼び出し箇所)で`cancellation_store`引数への結線が
   完了していることをコードで確認した(フェーズ続き472)。1.と同時に訂正。
5. ~~全箇所の実コード化・結線完了後、dunning_store・subscription_store・cancellation_store
   の3ストアがいずれも同一の`stores/{storeId}`ドキュメントへ書き込むため、
   Stripe Webhookの複数イベント種別がほぼ同時に届いた場合の書き込み競合(読み取り→更新の
   非アトミック性)が残課題として残る。firestore-transaction-design.mdの既存方針で
   対応可能か要確認。~~
   → concurrent-webhook-store-document-write-race-design.md(フェーズ続き473)で調査・
   設計し、3アダプタをdiffベースの部分更新(`.update()`、実際に変更したフィールドのみ
   書き込み)方式に是正済み(フェーズ続き474)。lost update(無関係フィールドの巻き戻り)
   は解消済み。本項目も同じ棚卸しで陳腐化と判明し訂正。
6. `set_subscription_state()`の`plan`書き込みと
   `subscription_plan_sync.sync_plan_on_subscription_event()`の`set_plan()`書き込みが
   同一フィールドに対して異なる呼び出し経路から行われる点の整合性確認(両者が同時に
   結線された場合に後勝ちで不整合が生じないか)。
   → 2026-12-29 16:57 UTC(フェーズ続き520)に再確認した。`set_subscription_state()`は
   `checkout.session.completed`分岐でのみ呼ばれ(`stripe_webhook_entry_point.py`
   297-314行目)、`sync_plan_on_subscription_event()`は`customer.subscription.updated`
   分岐でのみ呼ばれる(同400-427行目)。両者とも書き込み先は`firestore_store_profile_
   store.py`/本ドキュメント3節のアダプタがいずれも`stores/{storeId}`の`plan`フィールドへ
   `merge=True`の単一フィールド更新を行う設計であり(他フィールドを巻き戻す経路はない)、
   フェーズ続き493・516で他ストア間の同種ケースについて確認済みの「残るのは同一フィールド
   への通常のlast-write-wins挙動のみ(他フィールド消失は伴わない)」という結論がそのまま
   当てはまる。両イベントは異なるStripeイベント種別(サブスクリプション作成直後の
   checkout.session.completedと、その後の内容変更を示すcustomer.subscription.updated)で
   あり、いずれも配信時点でのStripe側の最新のplan値を書き込むため、後勝ちになっても
   直近の正しい値に収束する(データ不整合には当たらない)。よって追加の実装対応は不要と
   判断し、是正不要としてクローズする。
7. (フェーズ続き462で新たに判明)firestore-data-model.mdの`stores/{storeId}`スキーマ
   一覧には、本設計が参照する`ownerUserId`・`plan`・`nextBillingDate`・
   `lastSubscriptionEventTime`を含む複数フィールド(dunning_store側の`plan`・
   `lastPaymentEventTime`・`sentEventKeys`等も含む)が未記載で、同ドキュメントが
   実際のFirestoreスキーマより古い状態のまま更新されていないことを確認した。
   個別アダプタ設計ドキュメント群(本ドキュメント・dunning-store-firestore-adapter-
   design.md等)は正として機能しているが、firestore-data-model.mdの一括更新は
   スコープが大きいため別フェーズの次回候補とする。

実GCPプロジェクト自体は依然未作成(オーナー承認待ち)のため、本設計の実コード化
(3節)はテスト用フェイクFirestoreクライアントでの検証に留まり、机上設計の段階を
出ていない。

最終更新: 2026-12-14 08:57 UTC(新規作成。dunning-store-firestore-adapter-design.md
5節2.の次回候補に対応。`plan_name`が既存の`plan`フィールドをそのまま再利用できるという
設計上の単純化〈2.1節〉、および`last_subscription_event_time`が`last_payment_event_time`
と同型の未解決ギャップであること〈2.3節〉を新たに発見・記録した。コード変更は伴わないため
既存テスト1142件・schema検証28件は本フェーズ実行対象外〈次回候補2.の実コード化時に再実行〉)。
最終更新: 2026-12-14 21:57 UTC(フェーズ続き462: 次回候補2.を実施し、3節のコード例を
そのまま`prototype/firestore_store_subscription_state_adapter.py`として実コード化、
`test_firestore_store_subscription_state_adapter.py`に6テスト追加〈dunning_store側の
テストと同じ軽量フェイクFirestoreクライアントを使用〉。既存テスト1142件+新規6件=1148件
全てパス、回帰なし〈schema検証28件は本クラスが参照しないため対象外〉。実Firestore接続・
`get_stripe_webhook_runtime_dependencies()`への結線は行っていない〈次回候補3.として
継続、結線まではこのクラスは孤立モジュールのまま〉。firestore-data-model.mdの記載が
実スキーマと乖離している点を新たに発見し次回候補7.として記録した。実LLM/Stripe/GCP/
Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が
必要な新規アクションなし)。
最終更新: 2026-12-29 16:57 UTC(フェーズ続き520: 4節「残課題・次回候補」の棚卸しを実施。
項目1・3・4・5が、cancellation-store-firestore-adapter-design.md・
concurrent-webhook-store-document-write-race-design.md・stripe_webhook_entry_point.py
の実コードでいずれも既に対応済み〈フェーズ続き469・471・472・473・474〉だったにも
かかわらず未着手のまま記載されていた陳腐化を発見・是正した。項目6
〈subscription_store/store_profile_store間のplanフィールド二重書き込みの整合性〉も
コード上の呼び出し経路〈checkout.session.completed分岐 vs customer.subscription.updated
分岐〉を再確認し、他ストアで確認済みの「last-write-wins・データ消失なし」という
結論が同様に当てはまるため是正不要としてクローズした。文書修正のみでコード変更は
伴わず、既存テスト〈`python3 -I -m unittest discover -s prototype -p "test_*.py"`〉
1241件を独立実行で再確認し、いずれもパス〈回帰なし〉。実LLM/Stripe/GCP/Firestore/
LINE API接続・支払い・アカウント作成・外部公開・送信は一切行っていない)。
