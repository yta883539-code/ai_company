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
| `owner_line_user_id` | 未定義だが`owner_user_id`グループ(store-profile-store-firestore-adapter-design.md 19節)が同義のフィールドを別途定義済みの可能性が高い | **要確認**(4節) |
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
    configフィールドは永続化せず、planから都度導出する(2.1節、導出関数は次回候補)。
    """

    def __init__(self, firestore_client, *, config_for_plan) -> None:
        self._stores = firestore_client.collection("stores")
        self._config_for_plan = config_for_plan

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
            owner_line_user_id=data.get("ownerUserId", ""),  # 4節: 要確認
            payment_failure_detected_at=data.get("paymentFailureDetectedAt"),
            config=self._config_for_plan(data.get("plan")),
            payment_page_url=data.get("paymentPageUrl", ""),  # 4節: 要確認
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

## 4. 検討事項・要確認事項

- **`owner_line_user_id`の既存フィールドとの重複確認**: store-profile-store-firestore-
  adapter-design.md 19節の`owner_user_id`グループが指す`ownerUserId`フィールドと
  同一の値のはずだが、本ドキュメントでは実コードを確認していないため「要確認」のまま
  残す(上記コード例は`ownerUserId`キーを仮に採用した)。
- **`payment_page_url`**: `firestore-data-model.md`に該当フィールドが見つからなかった。
  Stripe Billing Portalの`portal_link_provider`(別軸、portal-session-provider-design.md)
  とは別物であり、固定の決済ページURL(プラン契約ページ等)を指すと推測されるが、
  実体が未確認のため新規フィールド`paymentPageUrl`として定義する前提で次回フェーズに
  持ち越す。
- **`config_for_plan`導出関数の実装**: 2.1節で述べた`plan → DunningConfig`の対応付け
  関数自体は本フェーズでは未実装(設計のみ)。関数実装時に`DUNNING_CONFIG_A_7DAYS`/
  `DUNNING_CONFIG_B_14DAYS`のどちらをデフォルト(`plan`が未設定または未知の値の場合)
  とするかも併せて決定する必要がある。
- **`firestore.rules`・複合インデックス**: `stores/{storeId}`は既存コレクションのため
  いずれも追加不要(store-profile-store-firestore-adapter-design.md 3節の既存方針を
  継承)。
- 実GCPプロジェクト自体は依然未作成(オーナー承認待ち)のため、本アダプタも他アダプタ
  同様、机上設計・先行実装の段階に留まる。

## 5. 残課題・次回候補

1. `owner_line_user_id`/`payment_page_url`の既存フィールドとの重複有無の確認(4節)、
   および`config_for_plan`導出関数の実装。
2. `subscription_store`(`StoreSubscriptionStateStoreProtocol`)のFirestoreアダプタ設計。
3. `cancellation_store`(`StoreCancellationStateStoreProtocol`)のFirestoreアダプタ設計
   (`subscription_store`とはフィールド構成が異なる別クラスである点に注意、
   subscription-deleted-event-routing-design.md 3節)。
4. 本ドキュメントのコード例の実コード化・テスト追加、および
   `get_stripe_webhook_runtime_dependencies()`への結線。

最終更新: 2026-12-12 19:00 UTC(新規作成。runtime-dependency-switching-design.md 3.3節の
残り3ストアのうち`dunning_store`を設計。`config`フィールドを永続化しない方針と、その
根拠となる「`plan`別configの二択が実際には未結線だった」という新事実を記録した)。
