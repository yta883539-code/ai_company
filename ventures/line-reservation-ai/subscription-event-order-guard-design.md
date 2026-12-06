# サブスクリプションイベント順序保証ガード設計

kura-pashaのsubscription-status-event-order-guard-design.md(フェーズ194)の横展開。
aircon-pashaフェーズ280が「次回候補」に残していた「subscription_status列挙型方式
(kura-pasha・line-reservation-ai共通)におけるStripe Webhook配信順序入れ替わり」の
影響検討を、本venture固有のアーキテクチャ(suspension_reason文字列 + 用途別ハンドラ
モジュール分割)に沿って検討し、対応した記録。

## 1. 前提の訂正

aircon-pashaフェーズ280は「kura-pasha・line-reservation-ai共通のsubscription_status
列挙型方式」としていたが、本venture(line-reservation-ai)はkura-pashaのような単一の
`subscription_status`列挙型ではなく、`suspension_reason`(None/"trial_unselected"/
"payment_failed"/"payment_suspended"/"cancelled")という別方式を採る。そのため
kura-pashaのガード実装をそのまま横展開することはできず、本venture独自の設計が必要
だった。

## 2. 発見した欠落(kura-pashaの「ケースA」と対称)

`cloud_function_subscription_cancelled_webhook.handle_subscription_deleted()`
(`customer.subscription.deleted`受信)と`cloud_function_subscription_activated_
webhook.handle_subscription_activated()`(`subscription_activated`受信、再契約時にも
呼ばれる)は、いずれも`suspension_reason`を無条件に書き換えていた。

- **ケースA(解約直後の即再契約)**: 解約(`customer.subscription.deleted`)発生後、
  オーナーが即座に再契約すると`subscription_activated`が発行され
  `suspension_reason`がNoneに戻る。ここで解約時の`customer.subscription.deleted`が
  何らかの理由で遅延配信されると、有効な契約を誤って`"cancelled"`へ書き換え、
  「ご契約が終了しました」という事実と異なる通知を送ってしまう。
- **ケースB(ケースAと対称)**: 逆に、契約が解約確定した後、それより前に発生していた
  (が遅延配信された)`subscription_activated`が届くと、既に`"cancelled"`へ書き換え
  済みの状態を誤って解除し、終了済みの契約に「ご登録ありがとうございます」の案内を
  送ってしまう。

いずれも実際に店舗が混乱する通知を送ってしまう欠落であり、kura-pashaの発見と同種。

## 3. 対応

`StoreSubscriptionState`(両ファイルにそれぞれ定義された同型のdataclass。既存の
「同じFirestoreフィールドを指す別クラス」という重複は本対応のスコープ外)に
`last_subscription_event_time: datetime | None = None`を追加した。`handle_subscription_
deleted()`・`handle_subscription_activated()`双方に`event_time: Optional[datetime] =
None`引数を追加し、`event_time <= state.last_subscription_event_time`の場合は
状態更新・通知のいずれも行わず`OUTCOME_STALE_EVENT`(`stale=True`)を返して丸ごと
スキップする(kura-pashaと同じ「stale全体スキップ」方針。状態だけスキップして通知だけ
送ると実際の契約状態と矛盾する通知を送ってしまうため)。適用時は
`last_subscription_event_time`をその`event_time`で更新する。

`event_time`省略時、または`state.last_subscription_event_time`が未設定(`None`、
本ガード導入前からの既存店舗等)の場合はチェックを行わず従来通り無条件適用する
(後方互換)。

`route_stripe_event()`(stripe_webhook.py)は現状これらのハンドラを呼び出す統合
エントリポイントを持たない(design「残課題」のとおり別途の課題)ため、`event.created`
から`event_time`を算出して各ハンドラへ渡す配線自体は、統合エントリポイント実装時の
課題として残る。

## 4. スコープ外

- `handle_subscription_updated()`(`cancel_at_period_end`変化)は`suspension_reason`を
  変更しないため対象外(kura-pashaが`customer.subscription.updated`を対象外とした
  のと同じ理由)。
- `cloud_function_payment_webhook.py`の`handle_payment_succeeded()`/
  `handle_payment_failed()`との間の順序入れ替わり(dunning側)は、`suspension_reason`
  が`"payment_failed"`/`"payment_suspended"`のときは両モジュールとも自分の担当外として
  触れない設計(既存の役割分担)のため直接の重複書き換えは起きないが、`payment_failure_
  detected_at`側の順序入れ替わり自体は未検討であり、次回以降の課題として残す。

## 5. テスト

`test_cloud_function_subscription_cancelled_webhook.py`に3件
(`test_applies_when_event_time_newer_than_recorded`〈正常順序の回帰確認〉・
`test_skips_when_deleted_event_is_stale_after_reactivation`〈ケースA〉・
`test_applies_unconditionally_when_event_time_omitted`)、さらに
`test_applies_unconditionally_when_store_lacks_recorded_event_time`
(store未対応時の後方互換確認)を追加(計4件)。`test_cloud_function_subscription_
activated_webhook.py`に3件(同様の正常順序確認・
`test_skips_when_reactivation_event_is_stale_after_later_cancellation`〈ケースB〉・
後方互換確認)を追加。

venture全体`python3 -m unittest discover -s prototype -p "test_*.py"`(877件、
+7)・schema検証`python3 schema/validate_test_cases.py`(28件)いずれもパスを確認した。

承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
ため、pending-approval.mdへの追記なし。

## 6. 追記(2026-09-28定例更新・フェーズ続き286)

aircon-pashaフェーズ282・course-set-pashaフェーズ263で見つかった非対称(`customer.
subscription.deleted`受信時、一部のstate書き込みはstale判定でガードされる一方、
別のstate書き込み・通知は無条件に実行される)が、本venture自身の`stripe_webhook_
entry_point.receive_stripe_webhook()`にも残っていたことが判明したため是正した。

具体的には、`EVENT_CUSTOMER_SUBSCRIPTION_DELETED`分岐で`cancellation_store`側は
`handle_subscription_deleted()`内部の`event_time <= state.last_subscription_
event_time`判定でstale(遅延配信された古いイベント)を正しくスキップしていたが、
`store_profile_store.set_suspension_reason(store_id, "cancelled")`と
`clear_dunning_state_on_subscription_deleted()`(dunning_store側のクリア)は
この判定より前に無条件で実行されていた。dunning-state-clear-on-subscription-
deleted-design.md(フェーズ続き275)が定めた「通知の成否とは独立」という方針が、
別軸の「イベントの新旧」判定とは独立ではない、という取り違えが原因。解約直後に
即再契約した後、それより前に発生していたが遅延配信された`customer.subscription.
deleted`が届くと、`cancellation_store`側は正しく無視する一方で
`store_profile_store`側のsuspension_reasonは誤って`"cancelled"`に、dunning_store
側の決済失敗フィールドは誤ってクリアされてしまう欠落だった。

`receive_stripe_webhook()`の当該分岐冒頭で`cancellation_store.get_cancellation_
state(store_id)`を1回読み、`last_subscription_event_time`と`event_time`を比較して
`is_stale_deleted_event`を算出し、`store_profile_store`書き込み・`dunning_store`
クリアの両方をこの判定でガードするよう変更した(kura-pasha/aircon-pasha/
course-set-pashaと同じ「stale全体スキップ」方針への統一。`cancellation_store`
またはevent_timeが無い場合は判定不能として従来通り無条件適用する後方互換)。

`test_stripe_webhook_entry_point.py`の`ReceiveStripeWebhookSubscriptionDeletedTest`
に`test_stale_event_does_not_set_store_profile_store_suspension_reason`・
`test_stale_event_does_not_clear_dunning_state`の2件を追加。venture全体893件
(`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前891件+新規2件)・
schema検証28件(`python3 schema/validate_test_cases.py`、変更なし)いずれもパスを
確認した。

承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
ため、pending-approval.mdへの追記なし。

次回候補: `route_stripe_event()`から各ハンドラへの統合エントリポイント配線実装時に
`event_time`を実際に渡す配線、または`payment_failure_detected_at`側の順序入れ替わり
検討、あるいは他venture・アイデア領域の前進。

(解消済み 2026-12-06 15:00 UTC・フェーズ続き441: 上記候補は両方とも既に別フェーズで
解消済みであることを`prototype/stripe_webhook_entry_point.py`で確認した。前段は
`receive_stripe_webhook()`が`_event_time_from_created()`で算出した`event_time`を
`handle_checkout_session_completed()`・`handle_subscription_activated()`・
`handle_subscription_updated()`・`handle_subscription_deleted()`・
`handle_payment_succeeded()`・`handle_payment_failed()`の全呼び出しへ既に渡しており
(フェーズ続き439が同じ内容を確認済み)、後段はpayment-failure-detected-at-event-
order-guard-design.mdの対応(フェーズ続き283)で`event_created_at=event_time`が
`EVENT_INVOICE_PAYMENT_SUCCEEDED`・`EVENT_INVOICE_PAYMENT_FAILED`両分岐に配線済み
であることを確認した。いずれも本ファイル作成〈フェーズ続き282〉当時は未着手だった
ため「次回候補」として残っていたが、その後の別フェーズ対応により文言自体が陳腐化した
まま放置されていた。コード変更なし、確認・文書化のみ。)
