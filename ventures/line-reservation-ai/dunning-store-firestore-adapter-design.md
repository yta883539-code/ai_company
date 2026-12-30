# dunning_store(StoreDunningStateStoreProtocol)の実Firestore接続アダプタ設計

## 1. 背景・範囲

stripe-event-id-store-firestore-adapter-design.md 4節の次回候補「`dunning_store`・
`subscription_store`・`cancellation_store`の3ストアは対応するFirestoreアダプタ自体が
未設計のまま残る」を受け、本フェーズはこのうち`dunning_store`
(`StoreDunningStateStoreProtocol`、`prototype/cloud_function_send_dunning_notifications.py`
120-137行目)について設計する。`subscription_store`・`cancellation_store`は引き続き
次回候補とする(4節)。

## 2. 永続化対象フィールドの棚卸し

`StoreDunningState`(`prototype/cloud_function_send_dunning_notifications.py` 55-75行目)
は7フィールドを持つ。`firestore-data-model.md`(`stores/{storeId}`)側の既存定義と
突き合わせると以下の通り分かれる。

| フィールド | 既存のFirestore定義 | 本フェーズの扱い |
| --- | --- | --- |
| `store_id` | `stores/{storeId}`のドキュメントID自体 | 既存。新規フィールド不要 |
| `suspension_reason` | 定義済み(`suspensionReason`、1節40行目) | 既存フィールドを再利用 |
| `payment_failure_detected_at` | 定義済み(`paymentFailureDetectedAt`、1節42行目) | 既存フィールドを再利用 |
| `message_tone` | 定義済み(`messageTone`、1節33行目) | 既存フィールドを再利用 |
| `owner_line_user_id` | 定義済み(`ownerUserId`、store-profile-store-firestore-adapter-design.md 19節`get_owner_user_id`/`set_owner_user_id`と同一フィールド) | **確認済み**(4節)。既存フィールドを再利用 |
| `payment_page_url` | 未定義。他Cloud Function(`cloud_function_send_trial_end_reports.py` 221行目等)はいずれもFirestoreに保存せず`build_liff_checkout_link(store_id)`で都度組み立てている | **永続化しない**方針を採る(4節)。`get_dunning_state()`内で都度算出する |
| `sent_event_keys` | 未定義 | 新規フィールド`sentEventKeys`(string配列)として定義 |
| `config`(`DunningConfig`) | 未定義 | **永続化しない**方針を採る(3節) |

### 2.1. `config`を永続化しない理由

`prototype/cloud_function_payment_webhook.py`・`cloud_function_send_dunning_notifications.py`
の現状の呼び出し箇所は、いずれも`DUNNING_CONFIG_A_7DAYS`を無条件にハードコードしており、
`plan`に応じた`DUNNING_CONFIG_B_14DAYS`との二択(payment-failure-dunning-design.md 5節)は
実際には未結線のままである(本フェーズで新たに確認した事実)。したがって`config`は
「店舗ごとに書き込んで読み戻す状態」ではなく「`plan`から都度導出する値」として扱うのが
データの正規化上正しく、Firestore側に別フィールドとして重複保存すべきではないと判断する。
アダプタの`get_dunning_state()`は、読み取った`plan`(既存の`planグループ`、
store-profile-store-firestore-adapter-design.md 15節)を`DUNNING_CONFIG_A_7DAYS`/
`DUNNING_CONFIG_B_14DAYS`へ対応付ける関数(未実装、次回候補)経由で`config`を都度構築する
想定とする。この対応付け関数自体の実装は本ドキュメントの対象外とする(4節)。

## 3. 設計方針

- **コレクション**: `stores/{storeId}`(新規コレクションなし)。
- **新規フィールド**: `sentEventKeys`(string配列、Firestoreのarray型。初期値は空配列)。
- **`get_dunning_state()`の読み取り失敗時フォールバック**: `store-profile-store-firestore-
  adapter-design.md`の既存方針(例外を再raise、InMemoryへの自動フォールバック禁止)を
  踏襲する。runtime-dependency-switching-design.md 5節の全venture共通方針(dunning関連の
  冪等性チェックがInMemory上のみで行われ再起動ごとにリセットされるリスクを避ける)にも
  合致する。
- **`set_dunning_state()`**: `merge=True`で書き込む(store-profile-store-firestore-adapter-
  design.md 3節と同じ理由。`stores/{storeId}`は他の多数のフィールドを同時に保持するドキュメント
  のため、上書きではなくマージが必須)。

```python
class FirestoreStoreDunningStateStore:
    """StoreDunningStateStoreProtocolのstores/{storeId}向け実Firestore接続実装。
    configフィールドは永続化せず、planから都度導出する(2.1節、config_for_plan()実装済み)。
    payment_page_urlも永続化せず、他Cloud Functionと同じくbuild_liff_checkout_link()で
    都度組み立てる(4節)。
    """

    def __init__(self, firestore_client, *, liff_id: str = DEFAULT_LIFF_ID) -> None:
        self._stores = firestore_client.collection("stores")
        self._liff_id = liff_id

    def get_dunning_state(self, store_id: str) -> Optional[StoreDunningState]:
        snapshot = self._stores.document(store_id).get()
        if not snapshot.exists:
            return None
        data = snapshot.to_dict() or {}
        if data.get("paymentFailureDetectedAt") is None and data.get("suspensionReason") is None:
            # dunning対象になったことが一度もない店舗。呼び出し元の既存の
            # 「state is None の場合は処理をスキップ」フォールバックに委ねる。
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
        )

    def set_dunning_state(self, store_id: str, state: StoreDunningState) -> None:
        self._stores.document(store_id).set(
            {
                "paymentFailureDetectedAt": state.payment_failure_detected_at,
                "messageTone": state.message_tone,
                "suspensionReason": state.suspension_reason,
                "sentEventKeys": sorted(state.sent_event_keys),
            },
            merge=True,
        )
```

`sentEventKeys`を`sorted()`してから書き込むのは、`set[str]`はFirestoreのarray型に
直接対応しないため一旦リスト化する必要があり、テストでの差分比較を安定させる目的で
順序を固定するため(他venture側の同種フィールドでの前例は未確認だが、妥当な実装判断
として本フェーズで採用する)。

## 4. 検討事項・確認済み事項

- **`owner_line_user_id`の既存フィールドとの重複確認**: `prototype/firestore_store_
  profile_store.py` 112-128行目の`get_owner_user_id`/`set_owner_user_id`が読み書きする
  `ownerUserId`フィールドと同一の値であることをコード上で確認した(いずれも`stores/
  {storeId}`ドキュメントの同一フィールド、`cloud_function_send_dunning_notifications.py`
  側のdataclassフィールド名`owner_line_user_id`は本クラス独自の命名に過ぎない)。
  **確認済み**(2節表を更新)。
- **`payment_page_url`**: `prototype/cloud_function_send_trial_end_reports.py` 221行目
  (`build_liff_checkout_link(candidate.store_id, liff_id=liff_id)`)・`store_settings_
  save_flow.py`等、本venture内の他箇所はいずれも固定URLをFirestoreに保存せず
  `store_id`から`build_liff_checkout_link()`で都度組み立てている。Stripe Billing Portalの
  `portal_link_provider`(別軸、portal-session-provider-design.md)とは別物で、本クラスの
  `paymentPageUrl`のような専用フィールドは他に存在しない。したがって新規フィールドは
  **追加しない**こととし、`get_dunning_state()`内で`build_liff_checkout_link(store_id)`を
  呼んで都度算出する方針に変更した(3節コード例を更新)。**確認済み**。
- **`config_for_plan`導出関数の実装**: `prototype/dunning_notification_scheduler.py`に
  `config_for_plan(plan)`を実装済み(本フェーズ)。決済代行サービスの選定(config A/B)・
  プラン別の構成差別化はいずれも未決着のため、`plan`の値(未設定・未知の値を含む)に関わらず
  `DUNNING_CONFIG_A_7DAYS`を返す(既存の実挙動を変えない)。将来これらが決定した場合は
  本関数の中身のみを変更すればよい。
- **`firestore.rules`・複合インデックス**: `stores/{storeId}`は既存コレクションのため
  いずれも追加不要(store-profile-store-firestore-adapter-design.md 3節の既存方針を
  継承)。
- 実GCPプロジェクト自体は依然未作成(オーナー承認待ち)のため、本アダプタも他アダプタ
  同様、机上設計・先行実装の段階に留まる。

## 5. 残課題・次回候補

1. ~~本ドキュメント3節のコード例(`FirestoreStoreDunningStateStore`)自体の実コード化
   (`prototype/firestore_store_dunning_state_adapter.py`新規作成)・テスト追加。~~
   **完了**(フェーズ続き457、6節)。
2. ~~`subscription_store`(`StoreSubscriptionStateStoreProtocol`)のFirestoreアダプタ設計。~~
   **完了**(subscription-store-firestore-adapter-design.md、2026-12-14 08:57 UTC)。
3. ~~`cancellation_store`(`StoreCancellationStateStoreProtocol`)のFirestoreアダプタ設計
   (`subscription_store`とはフィールド構成が異なる別クラスである点に注意、
   subscription-deleted-event-routing-design.md 3節)。~~ **完了**(cancellation-store-
   firestore-adapter-design.md、フェーズ続き470〜471、2026-12-18)。
4. ~~1.の実コード化後、`get_stripe_webhook_runtime_dependencies()`への結線。~~ **完了**
   (`dunning_store`・`subscription_store`・`cancellation_store`いずれも
   `prototype/stripe_webhook_entry_point.py`の`get_stripe_webhook_runtime_dependencies()`
   に結線済み。`dunning_store`自体はフェーズ続き457時点〈6節〉で既に結線されていたが、
   `subscription_store`はフェーズ続き469、`cancellation_store`はフェーズ続き472で
   それぞれ孤立モジュール監査により結線漏れが発見・是正されるまで未結線のままだった。
   本節は長期間この完了を反映していなかった〈8節、フェーズ続き522で是正〉)。
5. ~~`last_payment_event_time`(payment-failure-detected-at-event-order-guard-design.md、
   本設計〈2節・3節〉より後に`StoreDunningState`へ追加されたフィールド)のFirestore
   永続化設計。~~ **完了**(フェーズ続き458、7節)。

## 6. 実コード化(フェーズ続き457)

5節1.の通り、3節のコード例をほぼそのまま`prototype/firestore_store_dunning_state_
adapter.py`へ実装した(`FirestoreStoreDunningStateStore`)。3節のコード例と異なり、
`get_dunning_state()`・`set_dunning_state()`はいずれも例外をtry/exceptで捕捉せず
そのまま呼び出し元へ伝播させる(2節「読み取り失敗時フォールバック」方針の通り、
`FirestoreStoreProfileStore`の一部メソッドのような「失敗時は未設定扱いにフォールバック」
を採らない。課金状態の整合性に関わるため安全側ではなく明示的なエラーとする判断)。

実装中に、`StoreDunningState`(`cloud_function_send_dunning_notifications.py`)が本設計
時点(2節時点の7フィールド)より後に`last_payment_event_time`フィールドを追加されており
(payment-failure-detected-at-event-order-guard-design.md)、本設計のコード例がこの
フィールドを対象にしていなかったという事実を新たに確認した。影響範囲を確認したところ、
当該order-guard設計ドキュメント自体もFirestore側のフィールド名を定義しておらず
(grep確認済み)、Firestore永続化は現状どの設計書にも存在しない。したがって本アダプタの
`get_dunning_state()`は`last_payment_event_time=None`を返す(実Firestore接続後は、
決済Webhook側の順序ガードがプロセス再起動のたびにリセットされるリスクを抱えたままになる
点に注意。5節5.で次回候補化)。

新規テスト6件(`test_firestore_store_dunning_state_adapter.py`: 未登録店舗・dunning未検知
店舗はNone、保存済みフィールドからの復元〈`last_payment_event_time`がNoneになることを
含む〉、owner/tone欠落時のデフォルト、`merge=True`書き込みで無関係フィールドを消さないこと、
`sentEventKeys`がソート済みで書き込まれること、をそれぞれ検証)。既存1135件+新規6件=1141件
全件パス、schema検証28件パス、回帰なし。実GCPプロジェクト自体は依然未作成(オーナー承認待ち)
のため、`get_stripe_webhook_runtime_dependencies()`への結線(5節4.)は引き続き次回候補。

最終更新: 2026-12-13 10:57 UTC(フェーズ続き457: 上記の通り`FirestoreStoreDunningState
Store`を実コード化。`last_payment_event_time`が本設計の対象外のまま残っている事実を発見し
5節に次回候補として追加)。

## 7. last_payment_event_timeの永続化(フェーズ続き458)

5節5.の次回候補に対応した。`stores/{storeId}`ドキュメントに新規フィールド
`lastPaymentEventTime`(他の日時フィールドと同じくFirestoreのtimestamp型、未設定時は
キー自体が存在しない)を追加し、`FirestoreStoreDunningStateStore.get_dunning_state()`/
`set_dunning_state()`の両方でこのフィールドを読み書きするようにした
(`prototype/firestore_store_dunning_state_adapter.py`)。他の日時フィールド
(`paymentFailureDetectedAt`)と同じ素朴な読み書きであり、`config`・`payment_page_url`
(2.1節・4節)のような「都度導出」方針は採らない(`last_payment_event_time`自体が
「Stripeイベントの`created`時刻」という外部からの入力値であり、店舗の他の状態から
導出できる値ではないため)。

新規テスト2件(保存済み`lastPaymentEventTime`からの復元、`set_dunning_state()`→
`get_dunning_state()`のround-trip)に加え、既存の「保存済みフィールドからの復元」
テストも`lastPaymentEventTime`を含む入力に更新した。既存1141件+新規1件(正味、
1件は既存テストの更新)=1142件全件パス、schema検証28件パス、回帰なし。実GCP
プロジェクト自体は依然未作成(オーナー承認待ち)のため、実Firestore環境での
`cloud_function_payment_webhook.py`側の順序ガード(payment-failure-detected-at-event-
order-guard-design.md)が再起動をまたいで有効になることの実機確認は引き続き未着手。

最終更新: 2026-12-13 17:57 UTC(フェーズ続き458: `last_payment_event_time`の
Firestore永続化〈`lastPaymentEventTime`〉を実装。新規テスト、既存1141件+新規1件=
1142件全件パス、schema検証28件パス、回帰なし。5節の次回候補はすべて解消し、
残るは5節2.〜4.〈subscription_store・cancellation_store・結線〉のみ)。

## 8. 5節残課題3.・4.の陳腐化是正(フェーズ続き522)

他venture配下の同種design.mdに対する「残課題」記載陳腐化棚卸し(aircon-pasha・
oshien-pasha・forklift-pashaが継続実施中の手法)を本ドキュメントにも適用した。5節
3.(`cancellation_store`のFirestoreアダプタ設計)・4.(結線)はいずれも既に完了
していたにもかかわらず、本ドキュメント側の5節が更新されないまま長期間(3.は
約12日、4.は約11日)放置されていたことを発見した。

- 3.: cancellation-store-firestore-adapter-design.mdが2026-12-18 11:57〜18:57 UTC
  (フェーズ続き470・471)で新規設計・実コード化済みであることをコード
  (`prototype/firestore_store_cancellation_state_adapter.py`)で確認した。
- 4.: `prototype/stripe_webhook_entry_point.py`の
  `get_stripe_webhook_runtime_dependencies()`を確認したところ、`dunning_store`
  (本フェーズ続き457で結線済み)・`subscription_store`(フェーズ続き469で結線漏れを
  発見・是正)・`cancellation_store`(フェーズ続き472で同様に結線漏れを発見・是正)の
  3ストアすべてが現状`FirestoreStore*State Store`へ実際に結線されていることを確認した。

5節の該当2項目に取り消し線と完了根拠を追記した(上記)。コード変更は伴わない
ドキュメント是正のみ。`python3 -I -m unittest discover -s prototype -p "test_*.py"`
(1241件)・`python3 -I schema/validate_test_cases.py`(28件)をいずれも独立実行で
再検証し、差分なし(回帰なし)であることを確認した。実GCPプロジェクト自体は依然
未作成(オーナー承認待ち)のため、実Firestore環境での動作確認自体は引き続き未着手。

最終更新: 2026-12-30 12:57 UTC(フェーズ続き522: 5節残課題3.・4.が既に完了済みで
あったにもかかわらず未反映のまま放置されていた陳腐化を発見・是正。ドキュメント
修正のみでコード変更なし。既存テスト1241件・schema検証28件再確認、回帰なし)。
