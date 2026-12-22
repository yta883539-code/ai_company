# cross-venture-exception-handling-audit-line-reservation-ai.md

フェーズ407(2026-12-22 16:57 UTC定例更新)。フェーズ405次回候補(2)「残る2venture
(event-komiguai-pasha・line-reservation-ai)側のprototype『未処理例外・except節の網羅性』
横断点検」のうち、フェーズ406で未実施だったline-reservation-aiを対象に実施した
(event-komiguai-pashaはフェーズ406で実施済み、欠落なし)。

## 対象と方法

line-reservation-aiは決済Webhook関連ファイルが6種
(`cloud_function_payment_webhook.py`・`cloud_function_subscription_activated_webhook.py`・
`cloud_function_subscription_cancelled_webhook.py`・`cloud_function_webhook.py`・
`stripe_webhook.py`・`stripe_webhook_entry_point.py`)に分かれ、他venture
(kura-pasha・aircon-pasha・event-komiguai-pasha)より構造が複雑なため、フェーズ401と
同じ観点(「専用例外が中間呼び出し階層を素通りして未捕捉のまま伝播し続ける構造」の
有無)で以下を確認した。

1. 上記6ファイルで定義される専用例外クラスを`grep`で洗い出したところ、
   `cloud_function_webhook.py`の`TaskAlreadyExistsError`のみが該当した。
2. `prototype/`配下全体(`grep -rn "^class.*Error"`)では他に
   `BusinessHoursRawFormatError`・`DeletionNotConfirmedError`・`ReminderConfigError`・
   `ConversationFlowError`・`BusinessHoursConfigError`・`BudgetAlertParseError`・
   `LinePushDeliveryError`/`LinePushBlockedError`・`MissingDestinationError`が
   定義されているが、Stripe Webhook呼び出し連鎖(`stripe_webhook_entry_point.py`の
   `receive_stripe_webhook()`→`cloud_function_payment_webhook.handle_payment_succeeded()`等)
   に関係するのは`LinePushDeliveryError`(`cloud_function_process_event.py`)のみであり、
   これを対象に追加確認した。

## 確認結果

- `TaskAlreadyExistsError`は`cloud_function_webhook.py`内で送出(71行目)・捕捉(137行目)
  がいずれも`handle_webhook_event()`という同一関数内にあり、中間呼び出し階層を挟まない
  ため素通りの余地がない(フェーズ401のkura-pasha側欠落とは構造が異なる)。
- `LinePushDeliveryError`(サブクラス`LinePushBlockedError`含む)は、
  `cloud_function_payment_webhook.py`(159行目)・
  `cloud_function_subscription_activated_webhook.py`(217行目)・
  `cloud_function_subscription_cancelled_webhook.py`(421・464行目)・
  `cloud_function_send_dunning_notifications.py`(117行目)のいずれも、LINE
  プッシュ送信を呼び出す各関数自身の中で`except LinePushDeliveryError`により直接
  捕捉されている。
- `stripe_webhook_entry_point.py`の`receive_stripe_webhook()`はこれらのハンドラ関数
  (`handle_subscription_activated()`・`handle_payment_succeeded()`・
  `handle_subscription_deleted()`)を呼び出すのみで、呼び出し元の`receive_stripe_webhook()`
  自身が`LinePushDeliveryError`を捕捉する必要はない(callee側で既に完結しているため)。
- `main(request)`(575行目)自体にcatch-all境界がない点は、course-set-pasha・
  aircon-pasha・kura-pashaと同様の7venture共通fail-loud設計(フェーズ405(d)で確認済み)
  であり是正対象ではない。

**結論: 新規の欠落発見なし、是正不要。** フェーズ401のkura-pasha側欠落
(専用例外が中間呼び出し階層を素通り)と同型の取りこぼしが起きる構造自体が、
line-reservation-aiのStripe Webhook連鎖には存在しないことを確認した。

これにより、フェーズ405次回候補(2)で予定していた「残る2venture
(event-komiguai-pasha・line-reservation-ai)への横展開」が両方完了した
(event-komiguai-pasha: フェーズ406、line-reservation-ai: 本フェーズ407)。
対象外の3venture(course-set-pasha・forklift-pasha・oshien-pasha)は運営方針確認の
承認待ちのため、本横断監査の対象外として扱う(次回候補に記録)。

## 回帰確認

コード変更は一切伴わない(文書追記・既存コードの直接確認のみ)。

- kura-pasha: `python3 -I -m unittest discover -s prototype -p "test_*.py"`(379件)・
  `python3 -I prototype/run_all_tests.py`(29ファイル全てOK)・
  `python3 -I schema/validate_test_cases.py`(32件)・
  `python3 prototype/test_cloud_function_webhook.py`(単体実行、PASS=535 FAIL=0)
  いずれもパス(回帰なし)。
- line-reservation-ai(点検対象側): `python3 -I -m unittest discover -s prototype
  -p "test_*.py"`(1190件)・`python3 -I schema/validate_test_cases.py`(28件)
  いずれもパス(回帰なし)。
