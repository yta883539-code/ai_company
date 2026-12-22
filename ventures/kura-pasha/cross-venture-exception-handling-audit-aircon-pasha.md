# 横断点検: aircon-pashaのprototype/*.py「未処理例外・except節の網羅性」(フェーズ405)

## 経緯

フェーズ401で本venture(kura-pasha)の`cloud_function_webhook.py`
`process_memo_event()`にて、`select_message_context()`→`process_generation_request()`
経路で送出されうる`SubscriptionCanceledError`・`MemberRemovedError`・
`WorkshopNotLinkedError`の3例外が`process_memo_event()`内のtry/exceptで未捕捉のまま
呼び出し元へ伝播し、Cloud Function自体がエラー終了する(LINEへ200が返らない)欠落を
発見・是正した。フェーズ404の次回候補(2)で「残る3venture(line-reservation-ai・
event-komiguai-pasha・aircon-pasha)側のprototype/*.py横展開点検」を予定しており、
本フェーズではそのうちaircon-pashaを対象に点検した(残り2venture: line-reservation-ai・
event-komiguai-pashaは次回以降に継続)。

## 点検内容

`ventures/aircon-pasha/prototype/cloud_function_webhook.py`の
`process_memo_event()`(947行目〜)・`dispatch_webhook_events()`(1849行目〜)・
`receive_webhook()`(2086行目〜)・`main()`(2192行目〜)を直接確認した。

1. **解約確定・生成一時停止・決済失敗制限モードの判定方式そのものが異なる**:
   kura-pashaは`SubscriptionCanceledError`等の専用例外クラスを深い呼び出し階層
   (`select_message_context()`→`process_generation_request()`)から送出し、
   `process_memo_event()`側のtry/exceptで捕捉する設計だったのに対し、aircon-pashaは
   そもそも例外を使わず、`_is_subscription_canceled(profile)`・
   `_is_generation_paused(profile)`・`_is_payment_suspended(profile)`という真偽値を
   返すヘルパー関数で`process_memo_event()`冒頭(LLM呼び出しより前、1112〜1147行目)
   に直接判定する設計になっている。この3関数はいずれも`profile`オブジェクトの
   フィールド(`subscription_canceled_at`・`trial_end_notified_at`+`upgraded_at`未設定・
   `payment_suspended_at`)を見るだけの純粋関数で、例外を送出しうる深い呼び出しを
   経由しない。したがって「深い階層で送出された専用例外が途中のtry/exceptで
   捕捉されず伝播する」というkura-pashaフェーズ401と同型のバグが発生しうる
   コードパス自体が存在しない。
   なお、docstring 7節に明記されている通り、この3判定自体は
   `subscription-canceled-immediate-block-design.md`で「kura-pashaフェーズ188・
   course-set-pashaフェーズ258相当の横展開」として既に実装済み(本フェーズより前)
   であり、解約確定後も無期限に生成を使い続けられてしまう欠落(kura-pashaフェーズ188
   と同型)自体は既に別途是正済みであることを確認した。
2. **`MemberRemovedError`・`WorkshopNotLinkedError`相当の概念が存在しない**:
   kura-pashaの欠落は`user_profile_store`・`workshop_store`・`linking_store`の
   3ストアが全て接続されている場合のみ連携判定が機能する構造(複数ストアの合成)に
   起因していたが、aircon-pashaは「縮小処理で除外されたメンバー」
   (`MemberRemovedError`相当)や「工房(workshop)への未連携」
   (`WorkshopNotLinkedError`相当)という複数人が所属する組織単位の概念自体を
   持たない(1契約者=1 LINEユーザーの単純な構造)。`grep`で
   `MemberRemoved`・`WorkshopNotLinked`・`SubscriptionCanceledError`のクラス定義を
   検索したが、aircon-pasha側の`prototype/*.py`にはいずれも該当がないことを確認した
   (`class.*Error(Exception)`で定義されている例外は`LlmApiError`・`ReplyApiError`・
   `TaskAlreadyExistsError`・各スケジューラの`LinePushDeliveryError`のみ)。
3. **より広い観点: トップレベルの catch-all 例外境界の有無**:
   kura-pashaフェーズ401の欠落とは別の観点として、`dispatch_webhook_events()`→
   `receive_webhook()`→`main()`の経路全体を確認したが、`task_queue_client.
   create_task()`呼び出し周り(1999〜2006行目、`TaskAlreadyExistsError`は個別に
   捕捉し、その他の例外は`enqueue-failure-partial-processing-safety-design.md`に
   従い同期処理へフォールバックする設計で捕捉済み)を除き、`process_message_event()`・
   `process_follow_event()`・`process_unfollow_event()`・`process_postback_event()`
   自体が送出しうる「設計外の予期しない例外」(例: 接続済みストアのメソッドが
   一時的障害で例外を送出する場合等)を捕捉するcatch-all節は`main()`まで存在しない。
   ただし、本venture(kura-pasha)の`cloud_function_webhook.py`側の`main()`/
   `receive_webhook()`を確認したところ、同様にcatch-all節は存在せず、この点は
   aircon-pasha固有の欠落ではなく7venture共通の既存設計(Cloud Functions側の
   予期しないエラーはHTTP 500として返し、LINE Platform側のリトライに委ねる、
   意図的なfail-loud方針)であることを確認した。したがって本フェーズでは
   aircon-pasha固有の是正事項としては扱わず、新規の欠落発見なしと判断した。

## 結論

aircon-pashaについては、kura-pashaフェーズ401と同型の「深い階層の専用例外が
未捕捉のまま伝播する」欠落は**発生しない**(例外ベースではなく真偽値ヘルパー関数に
よる判定方式のため)。また、kura-pashaフェーズ401の根本原因であった
`MemberRemovedError`・`WorkshopNotLinkedError`相当の概念自体がaircon-pashaには
存在しない。解約確定後に無期限に生成を使い続けられる欠落(真因は異なるが症状が
類似するkura-pashaフェーズ188相当の問題)については、aircon-pasha側は本フェーズ
より前に`subscription-canceled-immediate-block-design.md`で既に是正済みであることを
再確認した。コード変更は伴わない(監査のみ)。

## 次回候補

- 残る2venture(line-reservation-ai・event-komiguai-pasha)側のprototype/*.py
  「未処理例外・except節の網羅性」横断点検を継続する。
- line-reservation-aiは決済Webhook関連ファイルが6種(`cloud_function_payment_webhook.py`・
  `cloud_function_subscription_activated_webhook.py`・
  `cloud_function_subscription_cancelled_webhook.py`等)に分かれているため、
  aircon-pasha・kura-pashaより構造が異なり、点検には追加の読み込みが必要になる見込み。
