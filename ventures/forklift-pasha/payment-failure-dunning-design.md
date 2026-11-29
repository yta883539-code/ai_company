# 決済失敗(カード継続課金エラー)時の猶予期間・制限モード設計

作成日: 2026-10-17(フェーズ167)

## 背景

line-reservation-ai・aircon-pasha・course-set-pasha・kura-pashaはいずれも
payment-failure-dunning-design.md(決済失敗検知〜猶予期間〜制限モードの設計)を既に
持つが、本venture(forklift-pasha)にはこれに相当する文書・実装が存在せず、既存の
状態判定(`is_trial_period_over`・`is_generation_paused`・`is_subscription_canceled`、
いずれも`trial_management.py`)は「無料トライアル終了後・未アップグレード」「解約済み」の
2系統しか扱っていなかった。有料転換後(`upgraded_at`設定済み・`canceled_at`未設定)に
カード期限切れ等で毎月の自動課金自体が失敗する状態(dunning)を一切扱っていない欠落が
あったため、他venture4件の設計を本venture固有の前提へ翻案し、本ドキュメントで正式に
設計する。

決済代行サービス自体の契約・実LINE/メール送信配線は引き続きオーナー承認待ち
(pending-approval.md参照)のため、本ドキュメントは机上の設計と、実Stripe接続なしで
検証可能なプロトタイプコードの実装のみを行い、実際の課金・送信は行わない。

## 1. 本venture固有の前提整理(他venture4件との違い)

- 本ventureは`subscription_status`(trialing/active/past_due/canceled等の列挙値)を
  持たない。既存の`is_trial_period_over`・`is_generation_paused`・
  `is_subscription_canceled`がいずれも個別のタイムスタンプフィールド
  (`trial_start_at`・`trial_end_notified_at`・`upgraded_at`・`canceled_at`)からの
  都度計算で状態を表現する設計のため、決済失敗も同じ流儀で
  `payment_failure_detected_at`という単一のタイムスタンプフィールドのみを新設し、
  専用の状態文字列は持たない(aircon-pashaの`UserProfile`も同種のタイムスタンプ
  直接保持方式であり、本venture既存の設計思想とも合致する)。
- 顧客接点はLINEではなくメール(`email`フィールド、payment-identity-verification-
  design.md・cloud_function_send_trial_end_emails.py)である。したがって通知は
  他venture4件のLINE Push文言ではなく、メール文言として設計する。
- Customer Portal相当のURL発行(`PortalLinkProvider`)は本venture未実装
  (portal-session-provider-design.mdに相当する文書自体が存在しない)。本ドキュメントの
  通知文言はkura-pashaと同じく、URLを差し込まず「ご契約時にご案内した画面」という
  表現に留める簡略化を採る。
- 本フェーズ(167)では、他venture4件が複数フェーズに分けて実装した
  (検知→猶予期間→制限モード→リマインド→運営者通知→復旧通知、の一連)うち、
  MVPとして優先度が高い中核3機構(検知記録・猶予期間判定・復旧時クリア)のみを
  設計・実装する。リマインド送信スケジューラ・運営者向け通知・復旧時メール送信配線は
  5節「残課題」に明記し、次回以降のフェーズに委ねる。

## 2. 再試行(リトライ)方針

他venture4件で確認済みの一次情報(Stripe Billingのスマートリトライ: 標準設定は最大2週間で
最大8回)をそのまま踏襲する。本venture固有の再検証は不要と判断した。

## 3. 猶予期間と記録整形可否の扱い

決済失敗検知後、即座に記録整形(点検記録簿整形・期限リマインド生成)を止めない。
他venture4件と同じ「猶予期間7日」を暫定値として踏襲する。

| 段階 | 判定条件 | 記録整形可否 |
|---|---|---|
| 1. 通常運用 | `payment_failure_detected_at`未設定 | 可 |
| 2. 猶予期間 | `payment_failure_detected_at`設定済み・経過7日未満 | 可 |
| 3. 制限モード | `payment_failure_detected_at`設定済み・経過7日以上 | 不可 |

判定対象は有料転換済み(`upgraded_at`設定済み)かつ未解約(`canceled_at`未設定)の
事業者のみとする。トライアル中・解約済みの事業者は既存の`is_generation_paused`・
`is_subscription_canceled`がそれぞれ優先的に処理するため、本設計の対象外。

呼び出し側での優先順位は既存の`is_subscription_canceled` → 本設計の
`is_payment_suspended` → 既存の`is_generation_paused`の順とする(解約が決済失敗より
優先、決済失敗がトライアル終了判定より優先。解約済みなら`canceled_at`が常に真実を
表し、決済失敗の状態は意味を持たなくなるため)。

## 4. 通知文言(メール、ですます調・絵文字不使用)

本venture既存のメール文言(trial-end-notification-design.md相当、本venture未作成だが
`cloud_function_send_trial_end_emails.py`のdocstringに沿う)と同じトーンを踏襲する。
宛先は`email`フィールド(事業者の経営者・現場責任者)。

### 決済失敗検知時(猶予期間開始、`invoice.payment_failed`受信時に即送信)

```
【フォークリフトパシャっと】お支払いの確認をお願いします

いつもご利用ありがとうございます。
今回のお支払い手続きが完了できませんでした(カードの有効期限切れ・利用限度額等が
考えられます)。

現在、点検記録簿の整形・期限リマインドの生成は通常どおりご利用いただけます。
7日以内にお支払い方法をご確認・更新いただけますようお願いします(ご契約時に
ご案内した画面からご確認いただけます)。
```

### 制限モード移行時(段階3、生成リクエスト時に返す応答文言)

```
お支払い手続きが確認できないため、点検記録簿の整形・期限リマインドの生成を
一時停止しています。お支払い方法をご確認いただければ、確認完了後に自動で
生成を再開します。
```

### 決済成功による復旧時

**(2026-11-28 13:00 UTC追記・フェーズ273で陳腐化発見、フェーズ274で対応)** 本節は
当初2分岐のみとしていたが、payment-failure-reminder-scheduler-design.md
(フェーズ169〜171)で`payment_failure_reminder_sent_at`フラグが追加済みとなった
ことを受け、aircon-pashaのclassify_payment_recovery()と同じ考え方で3分岐に精緻化した。
aircon-pashaが持つ`payment_failure_detection_notified_at`(検知時通知送信済みフラグ、
フェーズ274追加)相当のフラグは本ventureには存在しないため、aircon-pashaの4分類では
なく3分類とする。

| 分岐 | 判定条件 | 文言 |
|---|---|---|
| 1. 制限モードからの復旧 | 経過日数 ≧ 7日だった | 「再開しました」 |
| 2. 猶予期間中の解消(通知済み) | 経過日数 < 7日 かつ `payment_failure_reminder_sent_at`設定済み | 「解消しました」(「再開」とは書かない。生成自体は止まっていないため) |
| 3. 猶予期間中の解消(無通知) | 経過日数 < 7日 かつ `payment_failure_reminder_sent_at`未設定 | 通知なし、状態のみクリア |

```
【フォークリフトパシャっと】お支払いを確認しました

お支払い手続きが完了しました。ご不便をおかけしました。
点検記録簿の整形・期限リマインドの生成を再開しましたので、引き続きよろしく
お願いします。
```

分岐2(猶予期間中の解消・通知済み)の文言は以下(`PAYMENT_RESOLVED_IN_GRACE_EMAIL_NOTICE`、
`prototype/payment_failure.py`フェーズ274追加):

```
【フォークリフトパシャっと】お支払いを確認しました

お支払い手続きが完了しました。ご不便をおかけしました。
点検記録簿の整形・期限リマインドの生成は止まっておりませんので、このまま
引き続きよろしくお願いします。
```

## 5. 実装方針

- `trial_management.py`: `FleetOperatorStoreProtocol`/`InMemoryFleetOperatorStore`へ
  `get_payment_failure_detected_at`/`set_payment_failure_detected_at`
  (`None`渡しでクリア、`set_canceled_at`と同じ「上書き可・Noneでpop」方針)を追加する。
- `prototype/payment_failure.py`(新規): `PAYMENT_FAILURE_GRACE_PERIOD_DAYS = 7`定数、
  `mark_payment_failure_detected()`(複数回の失敗通知でも最新の失敗日時で上書き、
  aircon-pashaと同じ「安全側」判断)・`clear_payment_failure_on_success()`・
  `is_payment_suspended(internal_id, now, store)`(3節の経過日数判定、`upgraded_at`
  未設定または`canceled_at`設定済みの場合は常にFalse)・4節の3文言定数・
  `classify_payment_recovery()`(2分岐の判定のみ)を実装する。
- `stripe_webhook.py`: `handle_invoice_payment_failed()`/
  `handle_invoice_payment_succeeded()`を追加し、`receive_stripe_webhook()`が
  受理するイベント種別に`invoice.payment_failed`/`invoice.payment_succeeded`を
  加えて配線する。いずれも`data_object.customer`から
  `get_internal_id_by_stripe_customer_id()`で逆引きする(既存3ハンドラと同じパターン)。

## 6. 残課題

- (解消済み 2026-10-20頃・フェーズ169〜171: 猶予期間終了直前のリマインド送信・運営者向け
  通知は、payment-failure-reminder-scheduler-design.mdとして設計・実装済み
  〈`payment_failure_reminder_scheduler.run_due_payment_failure_reminders()`/
  `run_due_payment_suspension_owner_notifications()`、`cloud_function_send_payment_failure_
  reminders.py`。検知時・復旧時メールの実送信配線は同ファイルの`EmailSenderClient`再利用
  設計で対応済み〉。4節「決済成功による復旧時」の3分岐化〈`payment_failure_reminder_sent_at`
  の有無での精緻化〉は(解消済み 2026-11-28 20:00頃・フェーズ274:
  `classify_payment_recovery()`に`reminder_sent_at`引数を追加して3分岐化、
  `handle_invoice_payment_succeeded()`から`store.get_payment_failure_reminder_sent_at()`を
  渡すよう配線し、新文言`PAYMENT_RESOLVED_IN_GRACE_EMAIL_NOTICE`を追加した。実際の
  メール送信クライアントへの新文言の配線〈`cloud_function_send_payment_failure_
  reminders.py`等、"resolved_within_grace_period_notified"時に実送信する処理〉は
  未着手のため次回候補として残す)。)(解消済み 2026-11-29 02:00頃・フェーズ275:
  `prototype/payment_failure.py`に`send_payment_recovery_notice()`を新設し、
  `classify_payment_recovery()`の3分岐すべて〈"recovered_from_suspension"は
  `PAYMENT_RECOVERED_EMAIL_NOTICE`、"resolved_within_grace_period_notified"は
  `PAYMENT_RESOLVED_IN_GRACE_EMAIL_NOTICE`、"resolved_within_grace_period_silent"は
  送信なし〉の実送信配線を完成させた。`handle_invoice_payment_succeeded()`
  (stripe_webhook.py)が`clear_payment_failure_on_success()`でクリアする"前"に本関数を
  呼び、送信成功時のみクリアする(送信失敗時は`error="send_failed"`を返し状態を残す、
  aircon-pasha/course-set-pashaの`handle_payment_succeeded()`と同じ「送信失敗時は状態を
  変えず次のWebhook再送に委ねる」設計)。`email_client`は`receive_stripe_webhook()`/
  `get_stripe_runtime_dependencies()`まで配線し、デフォルトは
  `InMemoryEmailSenderClient()`(実メール送信手段の確定はオーナー承認待ち)。ただし
  本venture・`receive_stripe_webhook()`は現時点で全イベント種別を常に200で受理するため、
  `error="send_failed"`を実際にStripe側の自動リトライへ繋げる(5xxを返す)ステータス
  コード配線は未着手のまま次回候補として残す)。(解消済み 2026-11-29 11:00頃・
  フェーズ276: `receive_stripe_webhook()`の`invoice.payment_succeeded`分岐で、
  `invoice_payment_succeeded_result.error == "send_failed"`の場合は200ではなく500を
  返すよう配線した。合わせて、この場合は`event_id_store.mark_processed()`を呼ばない
  (送信失敗時は状態をわざと残しているのに、処理済みとマークしてしまうとStripeの再送が
  `has_processed()`で弾かれ再試行されなくなる矛盾を避けるため)。)(解消済み
  2026-11-29 18:00頃・フェーズ277: 決済失敗検知時〈`invoice.payment_failed`受信時〉の
  実送信配線を完成させた。`prototype/payment_failure.py`に`send_payment_failure_detected_
  notice()`を新設し、`PAYMENT_FAILURE_DETECTED_EMAIL_NOTICE`を実送信する。
  `handle_invoice_payment_failed()`(stripe_webhook.py)から`mark_payment_failure_
  detected()`で状態を記録した"後"に呼ぶ(`handle_invoice_payment_succeeded()`と異なり
  取り消す対象の状態変更が無いため、状態記録自体は送信結果に関わらず先に確定させる)。
  送信失敗時は`error="send_failed"`を返し、`receive_stripe_webhook()`側で500を返して
  `event_id_store.mark_processed()`もスキップする(フェーズ276で`invoice.payment_
  succeeded`側に配線した設計と同じ)。`email_client`は`receive_stripe_webhook()`まで
  配線済み(`get_stripe_runtime_dependencies()`の既定値`InMemoryEmailSenderClient()`を
  再利用)。これで`invoice.payment_failed`/`invoice.payment_succeeded`いずれも実送信
  配線・Stripe自動リトライ連動が完成した。)
- 猶予期間7日という値は、他venture共通で実測データの無い暫定値のまま。
- 実際のWebhook受信・状態保存・メール送信配線(実Stripe/メール送信サービス接続)は
  引き続きオーナー承認待ち(pending-approval.md参照)。
