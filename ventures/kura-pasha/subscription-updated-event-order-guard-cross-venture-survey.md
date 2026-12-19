# customer.subscription.updated イベント順序ガードの横断棚卸し(フェーズ続き376)

- 発端: subscription-updated-event-order-guard-design.md「次回候補」(本venture自身の
  `handle_customer_subscription_updated()`へ`event_time`ベースのstaleガードを導入した際に
  残した「他venture(aircon-pasha・course-set-pasha・line-reservation-ai)の
  `customer.subscription.updated`ハンドラに同種のガード欠落がないかの横断確認」)への対応。

## 調査方法

各venture配下の`prototype/`を対象に、`customer.subscription.updated`(`cancel_at_period_end`
の前後比較による解約予約受理・取り消し通知)を処理するハンドラの実装を確認し、本venture
(kura-pasha)が持つ「記録済みの直近`event_time`以下(同時刻含む)のイベントは丸ごとスキップ
する」ガードに相当する仕組みの有無をgrep・コード直接確認で横断棚卸しした。

## 結果

1. **course-set-pasha**: `_is_stale_subscription_state_event()`という汎用ガード関数が既に
   実装済みで、`stale_subscription_updated_user_ids`という専用の戻り値フィールドも存在する。
   本venture・line-reservation-aiより広い「複数イベント種別共通のstale判定」という設計方針の
   違いはあるが、`customer.subscription.updated`も対象に含まれているため**対応済み**と判定。
2. **line-reservation-ai**: `cloud_function_subscription_cancelled_webhook.py`の
   `handle_subscription_updated()`が、`state.last_subscription_updated_event_time`との比較
   (`event_time <= state.last_subscription_updated_event_time`時に`OUTCOME_STALE_EVENT`・
   `stale=True`を返す)という、本venture設計(`subscription-updated-event-order-guard-
   design.md`)を明示的に引用した横展開実装を既に持つ。コード内コメントが「kura-pashaフェーズ
   ...」を直接参照しており、過去のいずれかのフェーズで横展開済みであることを確認した。
   **対応済み**と判定。
3. **aircon-pasha**: `subscription_cancellation_notification.py`の
   `handle_subscription_cancellation_update(user_id, cancel_at_period_end_before,
   cancel_at_period_end_after, current_period_end, push_client, portal_link_provider=None,
   payment_store=None)`には`event_time`相当の引数が一切存在せず、呼び出し元
   (`dispatch_stripe_event()`、共有モジュール側)にも`stale`/`event_time`/`order_guard`に
   該当する識別子がgrepで見つからなかった。**唯一、本ガードが未導入のまま残っているventure**
   と判定した。

## 結論・次回候補

- 3venture中2venture(course-set-pasha・line-reservation-ai)は既に対応済みであり、
  横断展開作業の大部分は過去フェーズで完了済みだったことを確認した(新たな横展開は不要)。
- **aircon-pasha**のみ、`customer.subscription.updated`の配信順序入れ替わり(遅延配信された
  古いイベントが、既に確定した新しい状態を誤って再通知してしまう問題)に対する対策が未実装で
  残っている。次回、aircon-pashaを選定した際に、本venture・line-reservation-ai同等の
  `event_time`引数追加・staleスキップ判定を設計・実装することを最優先候補とする(design doc
  新規作成 → `handle_subscription_cancellation_update()`への`event_time`引数追加・呼び出し元
  配線の順で進める想定)。
- 本調査は文書・コード確認のみで、本venture(kura-pasha)側のコード変更は行っていない
  (既存テスト379件・schema検証32件を再実行し回帰なしを確認済み)。他venture
  (aircon-pasha・course-set-pasha・line-reservation-ai)側のコードも一切変更していない
  (読み取り確認のみ)。

## 追記(event-komiguai-pashaフェーズ202、2026-12-19 00:57 UTC): 上記「結果」節3.の判定誤りを訂正

本サーベイ(2026-12-12 22:00 UTC実施)の「結果」節3.は、aircon-pashaの
`subscription_cancellation_notification.py`内の`handle_subscription_cancellation_update()`
自体に`event_time`引数が存在しないことをもって「ガード未導入」と判定していたが、これは
調査範囲の誤りであることが判明した。

aircon-pashaの配信順序ガードは、本サーベイが調べた関数自体ではなく、その**呼び出し元**
である`stripe_dispatch.py`の`_SUBSCRIPTION_UPDATED`分岐(フェーズ286、2026-09-28付。
本サーベイの実施〈2026-12-12〉より前に完了済み)に実装されている。同分岐は
`_is_stale_subscription_updated_event()`でstale判定を行い、staleと判定した場合は
`handle_subscription_cancellation_update()`を**呼び出す前に`return`**するため
(`stripe_dispatch.py:550-552`)、course-set-pasha・line-reservation-aiと同じ「丸ごと
スキップ」方針を、ハンドラ関数自体ではなく呼び出し元(dispatcher)側で実現している。
挙動としては対応済みの2venture(course-set-pasha・line-reservation-ai)と同等であり、
aircon-pashaに実装上のガード欠落は存在しない。

本訂正はaircon-pasha側のコードを一切変更していない(読み取り確認のみ)。3venture
(course-set-pasha・aircon-pasha・line-reservation-ai)全てが対応済みであるため、
本サーベイが「結論・次回候補」節に残した「次回aircon-pasha選定時の最優先候補」は
取り下げる。ventures/kura-pasha/INDEX.mdの該当要約行もあわせて訂正した。

本件は、kura-pashaのstripe-webhook-tolerance-seconds-cross-venture-survey.mdが
event-komiguai-pashaフェーズ201で発見した「結合実装が進むとventure横断の棚卸し文書が
陳腐化する」パターンとは異なり、実装の後追いによる陳腐化ではなく、調査時点から一貫して
存在していた「ガードの実装箇所(呼び出し元か、ハンドラ関数自体か)がventureごとに異なり
得る」という調査範囲の見落としによる誤判定だった。他の横断棚卸し文書(cross-venture-
discover-compatibility-review.md・cross-venture-enqueue-fallback-applicability-review.md
等)についても、同種の「ハンドラ関数自体ではなく呼び出し元で対応している」ケースが
見落とされていないかは、次回以降の横断確認候補として申し送る。
