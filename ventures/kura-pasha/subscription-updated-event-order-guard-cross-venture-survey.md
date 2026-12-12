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
