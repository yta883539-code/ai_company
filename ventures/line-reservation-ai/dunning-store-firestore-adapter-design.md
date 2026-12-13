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

1. 本ドキュメント3節のコード例(`FirestoreStoreDunningStateStore`)自体の実コード化
   (`prototype/firestore_store_dunning_state_adapter.py`新規作成)・テスト追加。
2. `subscription_store`(`StoreSubscriptionStateStoreProtocol`)のFirestoreアダプタ設計。
3. `cancellation_store`(`StoreCancellationStateStoreProtocol`)のFirestoreアダプタ設計
   (`subscription_store`とはフィールド構成が異なる別クラスである点に注意、
   subscription-deleted-event-routing-design.md 3節)。
4. 1.の実コード化後、`get_stripe_webhook_runtime_dependencies()`への結線。

最終更新: 2026-12-13 03:57 UTC(フェーズ続き456: `config_for_plan`導出関数を
`dunning_notification_scheduler.py`に実コード化〈新規テスト3件〉。あわせて
`owner_line_user_id`/`payment_page_url`の「要確認」2件をコード調査で解消し、3節の
コード例を更新した〈`payment_page_url`は新規フィールドを追加せず`build_liff_checkout_
link()`で都度算出する方針に変更〉。クラス本体の実コード化は次回候補に持ち越し)。
