# cancellation_store(StoreCancellationStateStoreProtocol)の実Firestore接続アダプタ設計

## 1. 背景・範囲

subscription-store-firestore-adapter-design.md 4節の次回候補1.「`cancellation_store`
(`StoreCancellationStateStoreProtocol`)のFirestoreアダプタ設計」、および
フェーズ続き469(`subscription_store`の孤立モジュール是正)の次回候補(1)を受け、
本フェーズはこれに対応する。

対象は`StoreCancellationStateStoreProtocol`(`prototype/stripe_webhook_entry_point.py`
159-162行目)、状態型は`cloud_function_subscription_cancelled_webhook.StoreSubscriptionState`
(`stripe_webhook_entry_point.py`では`StoreCancellationState`としてimportされる別名、
同ファイル63-118行目、11フィールド)。subscription-deleted-event-routing-design.md 3節の
とおり、`subscription_store`の状態型(`cloud_function_subscription_activated_webhook.
StoreSubscriptionState`、7フィールド)とは同名だが別クラスであり、フィールド構成が異なる。

## 2. 永続化対象フィールドの棚卸し

`firestore-data-model.md`(`stores/{storeId}`)・既存の他アダプタ設計(dunning-store-
firestore-adapter-design.md・subscription-store-firestore-adapter-design.md)と
突き合わせると以下の通り分かれる。

| フィールド | 型 | 既存のFirestore定義 | 本フェーズの扱い |
| --- | --- | --- | --- |
| `store_id` | str | `stores/{storeId}`のドキュメントID自体 | 既存。新規フィールド不要 |
| `owner_line_user_id` | str | 定義済み(`ownerUserId`) | 既存フィールドを再利用(subscription_storeと共通) |
| `plan_name` | str | 定義済み(`plan`) | 既存フィールドを再利用(subscription-store-firestore-adapter-design.md 2.1節と同じ判断) |
| `message_tone` | str | 定義済み(`messageTone`) | 既存フィールドを再利用 |
| `suspension_reason` | str \| None | 定義済み(`suspensionReason`) | 既存フィールドを再利用 |
| `last_subscription_event_time` | datetime \| None | 定義済み(`lastSubscriptionEventTime`、subscription-store-firestore-adapter-design.md 2.3節) | **subscription_storeと同一フィールドを共有**(2.1節参照。両ストアとも`stores/{storeId}`の同一ドキュメントを指すため) |
| `blocked_but_billing_owner_notified_at` | str \| None | 定義済み(`blockedButBillingOwnerNotifiedAt`、store-profile-store-firestore-adapter-design.md 13節・blocked-but-billing-owner-email-notification-design.md 3節) | **store_profile_storeと同一フィールドを共有**(2.2節参照) |
| `period_end_date` | str | 未定義 | 新規フィールド`periodEndDate`(string)として定義(2.3節) |
| `cancel_at_period_end` | bool | 定義済み(`cancelAtPeriodEnd`、firestore-data-model.md) | 既存フィールドを再利用 |
| `current_period_end` | datetime \| None | 定義済み(`currentPeriodEnd`、firestore-data-model.md) | 既存フィールドを再利用 |
| `last_subscription_updated_event_time` | datetime \| None | 未定義 | 新規フィールド`lastSubscriptionUpdatedEventTime`として定義(2.4節) |

### 2.1. `last_subscription_event_time`はsubscription_storeと同一フィールドを指す(設計上の確認)

`stripe_webhook_entry_point.py`344-352行目のコメントが既に指摘しているとおり、
`suspension_reason`・`last_subscription_event_time`は実運用では`subscription_store`・
`cancellation_store`の双方が同一の`stores/{storeId}`ドキュメントの同一フィールドを
参照する想定である。`handle_subscription_activated()`(アクティベーション)と
`handle_subscription_deleted()`/`handle_subscription_updated()`(解約系)はいずれも
「この店舗のsuspension_reasonを最後に変更したイベント時刻」という同じ意味の値を
読み書きするため、本アダプタは`lastSubscriptionEventTime`を新設せず、
`firestore_store_subscription_state_adapter.py`と同じフィールド名を読み書きする。
2ストアが同一フィールドへ`merge=True`で書き込む構成自体は、dunning_store・
subscription_storeが既に`suspensionReason`を共有しているのと同型であり、新たな
整合性リスクを追加するものではない。

### 2.2. `blocked_but_billing_owner_notified_at`はstore_profile_storeと同一フィールドを指す

subscription-deleted-event-routing-design.md 3節の表でも触れられているとおり、
`handle_subscription_deleted()`はこのフィールドを「ブロック中だが決済は継続中」通知済み
フラグのクリア(blocked-but-billing-owner-email-notification-design.md 5節)に使う。
このフラグ自体は`StoreProfileStoreProtocol`側の`get_blocked_but_billing_owner_notified_at`/
`set_blocked_but_billing_owner_notified_at`(store-profile-store-firestore-adapter-design.md
13節、実コード化済み・`firestore_store_profile_store.py`172-195行目)が既に
`blockedButBillingOwnerNotifiedAt`として読み書きしているため、本アダプタも新規フィールドを
設けず同じ名前を再利用する。`cancellation_store`経由の読み書きは「`StoreCancellationState`
全体を1回のget/setで出し入れする」粒度である一方、`store_profile_store`側は専用の
get/setメソッドを持つという経路の違いはあるが、Firestore上の実体は同一フィールドであり、
どちらの経路で読んでも同じ値が返る(書き込みタイミングが競合しうる点は5節に記載)。

### 2.3. `period_end_date`は新規文字列フィールドとして定義する(`currentPeriodEnd`との違いに注意)

`period_end_date`(str)は`render_cancellation_scheduled_message()`等のメッセージ文面
(197-299行目)にそのまま埋め込まれる、呼び出し元が整形済みの表示用文字列である。
一方、既存の`current_period_end`(`currentPeriodEnd`、Timestamp)はStripe Webhook
ペイロードの`current_period_end`(Unix時刻)をそのまま保持する生の値であり、ステータス
表示側(owner-settings-wireframe.md)が別途日付フォーマットへ変換する用途である。
両者は「請求期間終了日」という同じ事実を指しているが、型(string vs Timestamp)・
書き込み元(呼び出し側で整形済み文字列 vs Webhookペイロードの生値)・用途
(LINEメッセージ本文への直接埋め込み vs オーナー設定画面のステータス表示)が異なり、
`next_billing_date`(subscription-store-firestore-adapter-design.md 2.2節)と同じ扱い
(パース・タイムゾーン変換を行わず文字列のまま読み書き)とする。将来的に一本化できるかは
本設計のスコープ外とし、5節6.に次回候補として残す(推測で統合すると、どちらの表示経路に
合わせるべきかの判断や既存呼び出し元・テストへの影響確認が必要になり、本フェーズの
「個々のストアを忠実にFirestore化する」範囲を超えるため)。

### 2.4. `last_subscription_updated_event_time`は`last_subscription_event_time`と同型の新規フィールド

subscription-updated-event-order-guard-design.md(35-73行目)が導入した
`last_subscription_updated_event_time`は、`customer.subscription.updated`
(`cancel_at_period_end`変化)専用の順序ガード用タイムスタンプであり、`.deleted`/
有効化用の`last_subscription_event_time`とは独立したフィールドである(同design文書が
明記)。`lastSubscriptionEventTime`(2.1節)と同型の未解決ギャップのため、本フェーズで
`lastSubscriptionUpdatedEventTime`として新規定義し、本アダプタの読み書き対象に含める。

## 3. 設計方針・コード例

- **コレクション**: `stores/{storeId}`(新規コレクションなし、dunning_store・
  subscription_storeと同一ドキュメント)。
- **新規フィールド**: `periodEndDate`(string、2.3節)・`lastSubscriptionUpdatedEventTime`
  (Firestoreのtimestamp型、未設定時はキー自体が存在しない。2.4節)。
- **読み取り失敗時フォールバック**: dunning_store・subscription_storeの既存方針
  (例外を再raise、InMemoryへの自動フォールバック禁止)を踏襲する。
- **`get_cancellation_state()`の未登録/未契約店舗判定**: `subscription_store`と同じく
  `plan`が`None`の場合は「一度も契約したことがない店舗」とみなし`None`を返す。
- **`set_cancellation_state()`**: `merge=True`で書き込む(他アダプタ群と同じ理由)。

```python
class FirestoreStoreCancellationStateStore:
    """StoreCancellationStateStoreProtocolのstores/{storeId}向け実Firestore接続実装。
    plan_name・owner_line_user_id・message_tone・suspension_reason・
    last_subscription_event_time・blocked_but_billing_owner_notified_at・
    cancel_at_period_end・current_period_endはsubscription_store/store_profile_storeと
    同一フィールドを共有する(2.1節・2.2節)。period_end_date・
    last_subscription_updated_event_timeのみ本アダプタが新規に定義する(2.3節・2.4節)。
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
            # 一度も契約したことがない店舗(subscription-store-firestore-adapter-design.md 2.1節と同じ判断)。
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
```

`get_cancellation_state()`が`ownerUserId`を返すのに対し、`set_cancellation_state()`も
`ownerUserId`を書き込む点はsubscription_store側のコード例(読み取りのみ、書き込みは
行わない)と異なる。これは意図的な差分で、`handle_subscription_deleted()`/
`handle_subscription_updated()`はアクティベーション後のオーナー変更を扱わないため
通常は値が変化しないが、`get_cancellation_state()`→(ハンドラ処理)→`set_cancellation_state()`
という読み取り→書き戻しの往復構成(3節冒頭・stripe_webhook_entry_point.py 362-370行目・
403-430行目)である以上、読み取った値をそのまま書き戻さないと次回読み取り時に
空文字列へ後退するリスクがあるため、書き込み対象に含める。

## 4. `get_stripe_webhook_runtime_dependencies()`への結線

`subscription_store`(フェーズ続き469)と同じ`LINE_RESERVATION_AI_FIRESTORE_ENABLED`
環境変数・同一Firestoreクライアントで切り替える。読み取り・書き込み失敗時は常に例外を
再raiseする設計(3節)のため、Firestoreクライアント構築自体の失敗と合わせて
`store_profile_store`と同じtry/except配下でまとめて再raiseされる。

## 5. 残課題・次回候補

1. [2026-12-18 18:57 UTC対応済み] 3節のコード例(`FirestoreStoreCancellationStateStore`)を
   `prototype/firestore_store_cancellation_state_adapter.py`として実コード化し、
   `test_firestore_store_cancellation_state_adapter.py`(7件)を新規追加した。3節のコード例
   どおり、読み取り失敗時のフォールバック禁止・`plan is None`判定・`merge=True`書き込み・
   `ownerUserId`の読み取り→書き戻しをテストで確認済み(詳細はテストファイル参照)。
   既存テスト1173件と合わせ、`python3 -I -m unittest discover -s prototype -p "test_*.py"`
   1180件(新規7件含む)がいずれもパス(回帰なし)。
2. [2026-12-19 00:57 UTC対応済み] 4節のとおり`get_stripe_webhook_runtime_dependencies()`
   への結線を実施した。`stripe_webhook_entry_point.py`の`InMemoryStoreCancellationStateStore()`
   直書きを、`subscription_store`と同じ`LINE_RESERVATION_AI_FIRESTORE_ENABLED`分岐で
   `FirestoreStoreCancellationStateStore`に切り替える配線を追加し、
   `test_stripe_webhook_entry_point.py`の`GetStripeWebhookRuntimeDependenciesFirestoreSwitchTest`
   (フラグ未設定時・設定時それぞれ)を更新した。既存テスト1180件(新規追加なし、既存アサーション
   の更新のみ)がいずれもパス、`schema/validate_test_cases.py`28件もパス(回帰なし)。
3. [2026-12-19 04:57 UTC対応済み] 2.まで完了したため、`dunning_store`・`subscription_store`・
   `cancellation_store`の3ストアがいずれも同一の`stores/{storeId}`ドキュメントへ書き込む
   状態になった。subscription-store-firestore-adapter-design.md 4節5.と同じ「複数Stripe
   イベントがほぼ同時に届いた場合の書き込み競合」の課題がcancellation_store分も加わる点は、
   concurrent-webhook-store-document-write-race-design.mdとして設計・再現テスト化され
   (フェーズ続き473)、フェーズ続き474で本ストアを含む3アダプタに`self._last_read`との
   差分比較に基づく部分更新(`.update()`)化を実装し、再現テストを「lost updateが解消される」
   内容に書き換えて解消済み。firestore-transaction-design.mdのトランザクション方式ではなく
   diffベースの部分更新方式を採用した(詳細は同design.md 7節参照)。
4. [2026-12-28 19:57 UTC確認・是正不要、フェーズ続き516] 2.2節の
   `blocked_but_billing_owner_notified_at`共有に伴い、`cancellation_store`経由の
   `set_cancellation_state()`と`store_profile_store`側の
   `set_blocked_but_billing_owner_notified_at()`/`clear_blocked_but_billing_owner_notified_at()`
   が異なる呼び出し経路から同一フィールドへほぼ同時に書き込む可能性がある点の整合性確認
   (3.の書き込み競合課題と同種、実Firestore接続後にまとめて検証する、としていた課題)。
   `cloud_function_subscription_cancelled_webhook.py` 482-484行目(`handle_subscription_
   cancelled`相当)が解約確定時に`state.blocked_but_billing_owner_notified_at = None`を
   メモリ上でクリアすることを確認し、この変更後の`set_cancellation_state()`呼び出しが
   実際に本フィールドを書き込み得ることを特定した。一方、concurrent-webhook-store-
   document-write-race-design.md 9節(フェーズ続き493)の確認により`store_profile_store`
   側の`set_blocked_but_billing_owner_notified_at()`/`clear_blocked_but_billing_owner_
   notified_at()`は単一フィールドのみを`merge=True`で書き込む設計であり、また同design.md
   4節・7節(フェーズ続き473・474)で`cancellation_store`側も「実際に変更したフィールドのみ
   `.update()`で書き込む」diffベースの部分更新方式に是正済みであることを踏まえると、両経路
   とも本フィールド以外の無関係フィールドを巻き戻すことはない(3.で問題としたlost update、
   すなわち「今回読んだだけで変更していない他フィールドを古い値で上書きする」経路は両方とも
   既に解消済み)。残るのは「同一フィールドへの最後勝ち(last-write-wins)」という通常の
   Firestore単一フィールド書き込みのセマンティクスのみであり、これは他フィールドの消失を
   招かないため、本design.mdが対象とするlost update問題としては是正不要と判断した。
   検証はコード読解のみで、プロダクションコードの変更は行っていない。既存テスト1241件・
   schema検証28件を独立実行で再検証しいずれもパス(回帰なし)。
5. [2026-12-30 19:57 UTC対応済み、フェーズ続き523] firestore-data-model.mdの
   `stores/{storeId}`スキーマ一覧は、subscription-store-firestore-adapter-design.md
   4節7.で指摘済みのとおり実スキーマより古いままであり、本設計が新規定義する
   `periodEndDate`・`lastSubscriptionUpdatedEventTime`、および2.2節の共有フィールド
   `blockedButBillingOwnerNotifiedAt`の3件がいずれも未反映であることを確認し、
   firestore-data-model.md「1. `stores/{storeId}`」節に3件とも追記して解消した。
   ドキュメント追記のみでコード変更は伴わない。
6. 2.3節で触れた`periodEndDate`(string)と`currentPeriodEnd`(Timestamp)が同じ
   「請求期間終了日」を指しながら型・書き込み元が異なる点について、将来的に一本化すべきか
   どうかの検討(影響範囲が大きいため本フェーズでは判断を保留)。

実GCPプロジェクト自体は依然未作成(オーナー承認待ち)のため、本設計の実コード化
(3節)はテスト用フェイクFirestoreクライアントでの検証に留まり、机上設計の段階を
出ていない。

最終更新: 2026-12-18 18:57 UTC(フェーズ続き471〈詳細はREADME.md参照〉。5節次回候補1.の
実コード化対応。`prototype/firestore_store_cancellation_state_adapter.py`を新規作成し、
3節のコード例をそのまま実装した。`test_firestore_store_cancellation_state_adapter.py`
(7件)を新規追加し、既存テスト1173件と合わせ`python3 -I -m unittest discover -s prototype
-p "test_*.py"`1180件すべてパス(回帰なし)を確認した。`get_stripe_webhook_runtime_
dependencies()`への結線(4節)は次回候補として持ち越し。実LLM/Stripe/GCP/Firestore
API接続・支払い・アカウント作成・外部公開・送信は一切行っていない)。

---

最終更新: 2026-12-18 11:57 UTC(新規作成。subscription-store-firestore-adapter-design.md
4節の次回候補1.・フェーズ続き469の次回候補(1)に対応。`last_subscription_event_time`・
`blocked_but_billing_owner_notified_at`が既存の他ストア用フィールドをそのまま共有できる
という設計上の単純化〈2.1節・2.2節〉、`period_end_date`と既存`currentPeriodEnd`の違い
〈2.3節〉、`last_subscription_updated_event_time`が未解決の新規フィールドであること
〈2.4節〉を発見・記録した。コード変更は伴わないため既存テスト1173件・schema検証28件は
本フェーズ実行対象外〈次回候補1.の実コード化時に再実行〉。実LLM/Stripe/GCP/Firestore
API接続・支払い・アカウント作成・外部公開・送信は一切行っていない)。
