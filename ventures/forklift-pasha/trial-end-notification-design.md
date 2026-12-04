# トライアル終了通知メッセージ設計(フェーズ119)

trial-end-condition-design.md(フェーズ118)「6. 今後の課題」2点目「(A)生成5回到達・(B)期間30日
到達のいずれの経路で検知した場合も、通知メッセージの文言自体(aircon-pasha/trial-end-
notification-design.md相当)は本venture未設計。次回候補とする」に対応し、本venture未着手だった
トライアル終了通知の文言・配信方法を設計する。aircon-pasha/trial-end-notification-design.md
(フェーズ129)を参考にしつつ、本venture固有の事情(入力チャネルがLINEではなく汎用Webフォーム、
tech-stack.mdフェーズ70)を踏まえて設計する。

## 1. 配信方法の確定: LINE pushが使えないことへの対応

既存シリーズ(aircon-pasha・course-set-pasha・kura-pasha・line-reservation-ai)はいずれも
LINE公式アカウントを入力チャネルとするため、期間到達(生成イベントに便乗できない条件)の
通知は日次スケジューラからのLINE pushメッセージで配信できる。本venture(forklift-pasha)は
tech-stack.md(フェーズ70)で入力チャネルを汎用Webフォーム(LINE非依存)に確定しているため、
この配信手段を持たない。トリガー条件(A)(B)それぞれで配信方法を分ける。

- **(A) 生成回数到達**: usage-and-fleet-overage-notification-design.md(フェーズ115)2節・
  3節が既に採用している「生成完了時の返却テキスト(整形済み点検記録簿)への追記」方式を
  そのまま踏襲する。生成イベントに便乗できるため、新たな配信経路を追加しない。
- **(B) 期間到達**: 生成イベントに便乗できないため、payment-identity-verification-design.md
  (フェーズ95)2節で確定済みの、初回登録時に入力されたメールアドレス宛のメール配信を使う。
  line-reservation-ai/reminder-scheduler-design.md・kura-pasha/daily-scheduler-design.md相当の
  日次スケジューラ(Cloud Scheduler)で対象者(`trialStartAt`から30日経過かつ
  `trialEndNotifiedAt`未設定の`fleet_operator`)を抽出し、メール送信する設計とする。
  実際のCloud Scheduler実行環境の構築(GCPプロジェクトの課金設定を伴う)、およびメール送信自体
  (外部への送信)はいずれもオーナーの許可が必要なアクションに該当するため、本フェーズでは
  トリガー判定ロジック・メール文言の机上設計のみを行い、6節の通り新規にpending-approval.mdへ
  記録する。

## 2. トリガー条件(二重条件のいずれか早い方)

trial-end-condition-design.md(フェーズ118)4節の`is_trial_period_over()`が真となった時点で、
以下いずれかの経路に応じて通知する。

- **(A) 生成回数到達**: `record_generation_for_trial()`等の生成完了処理内で、当該事業者の
  `trialGenerationCount`が5(`TRIAL_GENERATION_LIMIT`)に達した時点(5回目の生成完了時、
  返却テキストの直後)。
- **(B) 期間到達**: トライアル開始(`trialStartAt`、初回生成成功時に1回だけ設定)から30日
  経過した時点。日次スケジューラ実行時に判定する。
- **いずれか早い方で1回のみ送信**し、もう一方の条件はその後判定しない。aircon-pasha
  フェーズ129と同じく`trialEndNotifiedAt`(Timestamp、未設定時はNone)を`fleet_operator`に
  新設し、既に設定済みの場合は両条件とも判定をスキップする。
- (A)(B)いずれの経路で送信された場合も、内容面では同一の事実(トライアル終了・利用実績・
  CTA)を伝える。配信先(返却テキストへの追記 vs メール本文)が異なるため文面の体裁のみ
  分ける(3節)。

## 3. 通知メッセージ内容(草案)

### (A) 生成回数到達時: 返却テキストへの追記文(1文、usage-and-fleet-overage-notification-
design.md 3節と同じ「末尾に追記」方式)

```
※無料トライアルの生成回数(5回)に達しました。引き続きご利用いただくには、登録時にお送りした
アクセスURLからプランをお選びください。このまま何もしなければ自動課金は発生せず、生成のみ
一時停止となります。
```

### (B) 期間到達時: メール本文(日次スケジューラから送信)

```
件名: 【フォークリフトパシャっと】無料トライアル終了のお知らせ

いつもフォークリフトパシャっとをご利用いただきありがとうございます。
本日で無料トライアル期間(30日間)が終了しました。

これまでの点検記録整形実績: ○回

引き続きご利用いただく場合は、以下のアクセスURLからプランをお選びください。
このまま何もしなければ自動課金は発生せず、生成のみ一時停止となります。

▼ アクセスURL
https://<ドメイン>/f/{accessToken}
```

- pricing-plan.md「トライアル終了時: 自動課金はせず...継続を希望する場合のみ本人がプランを
  選択する形にする」をそのまま踏まえ、両文面で「何もしなければ自動課金なし」を明記する
  (llm-system-prompt-draft.md 7節のですます調・絵文字不使用方針を踏襲)。
- 「浮いた作業時間の目安」(aircon-pashaのcontent-generation-time-estimate.md相当)は、本
  venture向けの試算ドキュメントが未作成のため今回は含めない(6節「今後の課題」に残す)。
  利用実績(生成回数)のみを事実として提示するにとどめる。
- アクセスURLの遷移先(プラン選択・決済導線)自体は、本venture側にcheckout-initiation-
  flow-design.md相当のStripe決済導線設計がまだ存在しないため未確定。5節に次回候補として
  残す。

## 4. トライアル終了後(未アップグレード)の挙動

既存シリーズ(aircon-pashaの`_is_generation_paused()`等)と同様、通知送信後に実際にトライアル
終了条件(A/Bいずれか)へ達した以降のWebフォーム送信は、課金なしで従来通り記録整形を続けるの
ではなく「生成一時停止」とし、固定文言の一時停止案内を返す設計を想定する。`trialEndNotifiedAt`
設定済みかつ`upgradedAt`(有料転換時に設定、本venture未設計のフィールド)が未設定の場合に
短絡する分岐を設ける方針とするが、実装・`upgradedAt`の書き込み元(Stripe Checkout完了処理、
本venture未設計)はいずれも次回以降の課題とする(6節)。

## 5. 実装への影響メモ(設計のみ、実装は次回以降)

- `trial_management.py`の`FleetOperatorStoreProtocol`・`InMemoryFleetOperatorStore`に、
  `trialEndNotifiedAt`(2節の通知送信時に1回だけ設定)フィールドの追加が必要になる想定。
  `get_trial_end_notified_at`/`set_trial_end_notified_at`の2メソッドを追加し、未設定時の
  既定値は`None`とする(他venture同様の設計)。**フェーズ120で実装済み。**
  `should_notify_trial_end()`(2節「いずれか早い方で1回のみ送信」の判定を
  `is_trial_period_over()`と`trialEndNotifiedAt`未設定チェックの組み合わせで行う純粋関数)
  も合わせて実装した。テスト7件追加、全21件パス。(A)(B)経路からの実際の呼び出し配線
  (Webフォーム処理・日次スケジューラ本体、いずれも未実装)は次回以降の課題のまま。
- (A)経路の判定・返却テキストへの追記は、`record_generation_for_trial()`の呼び出し元
  (Webフォーム送信処理、mvp-flow-draft.md)側で、生成完了直後に`trialGenerationCount`が
  ちょうど5に達したかどうかを確認する実装が必要(usage-and-fleet-overage-notification-
  design.md 2節の90%閾値判定と同型の「today's increment後にちょうど到達したか」判定)。
- (B)経路の日次スケジューラ本体・メール送信処理の実装は、実行環境(Cloud Scheduler)・
  メール送信手段(送信元ドメイン・SMTP/メールAPIの選定)がいずれも未確定のため、設計のみに
  留め実装は次回以降とする。

## 6. 今後の課題

- ~~本venture向けの「浮いた作業時間の目安」試算ドキュメント(content-generation-time-
  estimate.md相当)は未作成。作成後、両文面に1行追加する(aircon-pashaフェーズ192と同型の
  対応)。~~ → フェーズ210でcontent-generation-time-estimate.mdを新規作成し解消済み
  (下記追記参照)。
- 生成一時停止(4節)の純粋関数`is_generation_paused()`はフェーズ122で実装済み(下記追記
  参照)。Webフォーム送信処理本体(mvp-flow-draft.md、本venture未実装)からの実際の呼び出し
  配線、および`upgradedAt`書き込み元となるStripe決済導線設計(checkout-initiation-flow-
  design.md相当、本venture未着手)はいずれも残課題のまま。
- 日次スケジューラ(Cloud Scheduler)実行環境の構築・メール送信手段の確定・実際のメール送信
  は、いずれも外部サービス側のアカウント作成・課金設定・送信行為に該当するためオーナー承認
  待ちの範囲。本フェーズでpending-approval.mdに新規記録した(forklift-pashaの既存記録は
  2026-10-05 21:00 UTC〈建荷協等への顧客ヒアリング連絡〉・2026-10-06 22:00 UTC〈Stripe
  アカウント開設〉の2件のみで、Cloud Scheduler・メール送信に関する承認依頼はまだ記録されて
  いなかった)。

最終更新: 2026-10-10 18:00 UTC(フェーズ119: トライアル終了通知の配信方法〈入力チャネルが
汎用Webフォームのため、生成回数到達は返却テキスト追記・期間到達はメール配信に分ける〉・
トリガー条件・メッセージ文言草案を設計。コード変更なし)

追記: 2026-10-10 23:00 UTC(フェーズ120: 5節「実装への影響メモ」1点目を実装。
`trial_management.py`に`trialEndNotifiedAt`フィールド〈get/set、初回設定後は不変〉・
`should_notify_trial_end()`〈いずれか早い方で1回のみ送信の判定〉を追加。テスト7件追加、
全21件パス。(A)(B)経路からの実際の呼び出し配線は次回以降の課題のまま)

追記: 2026-10-11 03:00 UTC(フェーズ121: フェーズ120「次回候補(2)」を受け、5節2点目の
(A)経路呼び出し配線を実装した。`trial_management.py`に3節の返却テキスト追記文を
`TRIAL_END_RETURN_TEXT_NOTICE`として定数化し、`record_generation_and_get_trial_end_notice()`
〈`record_generation_for_trial()`で生成を記録した直後に`should_notify_trial_end()`で判定し、
到達していれば`trialEndNotifiedAt`を設定して追記文を返す〉を追加した
(`overage_notifications.py`の`record_generation_and_get_usage_notice()`と同型の
「加算+1回のみ通知判定」をまとめる設計)。`test_trial_management.py`にテスト8件追加
(5回目到達時のみ通知文を返す・通知済み後の6回目はNone・(B)経路で既に通知済みの場合は
(A)経路でもNoneになることを確認)、全29件パス。`run_all_tests.py`(6ファイル)・
`schema/validate_test_cases.py`(11件)もいずれも変更なしでパス。実際にこの関数を
Webフォーム送信処理本体から呼び出す配線(mvp-flow-draft.mdが指すWebフォーム処理自体が
本venture未実装)、および(B)経路(日次スケジューラ・メール送信、オーナー承認待ち)は
次回以降の課題のまま。承認が必要なアクションは今回発生していないためpending-approval.md
への追記なし)

追記: 2026-10-11 05:00 UTC(フェーズ122: 4節「トライアル終了後(未アップグレード)の挙動」の
一時停止判定`is_generation_paused()`を実装した。aircon-pasha/cloud_function_webhook.pyの
`_is_generation_paused()`と同じ契約(`trialEndNotifiedAt`設定済み・`upgradedAt`未設定の
場合のみTrue)を踏襲し、`FleetOperatorStoreProtocol`/`InMemoryFleetOperatorStore`に
`get_upgraded_at`/`set_upgraded_at`(aircon-pashaの`set_upgraded_at()`と同じく上書き可、
「初回のみ」の制約は設けない)を追加、固定の一時停止案内文`GENERATION_PAUSED_NOTICE`も
定数化した。`test_trial_management.py`にテスト5件追加(未設定時はFalse・通知済みかつ
未アップグレードでTrue・アップグレード後はFalse・アップグレードのみでもFalse・operator間の
独立性)、全34件パス。`run_all_tests.py`(6ファイル)・`schema/validate_test_cases.py`
(11件)もいずれも変更なしでパス。Webフォーム送信処理本体(mvp-flow-draft.md、本venture
未実装)からこの関数を呼び出し`GENERATION_PAUSED_NOTICE`を返す分岐の実配線、および
`upgradedAt`の書き込み元となるStripe決済導線設計(本venture未着手)はいずれも次回以降の
課題のまま。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生
していないためpending-approval.mdへの追記なし)

追記: 2026-10-12 06:00 UTC(フェーズ132: フェーズ131〈line-reservation-aiとの解約確定専用
状態の横展開確認〉の「次回候補(2)」として残していた、(B)経路〈日次/月次スケジューラ〉
実装時の`is_subscription_canceled()`の組み込み位置を明文化した。現状の唯一の呼び出し元
`process_form_submission()`では`is_generation_paused()`より先に本関数を最優先で判定する
構成になっている(フェーズ131で確認済み)。将来(B)経路のスケジューラ本体(日次バッチで
トライアル終了・決済失敗リマインドをまとめて処理する想定)を実装する際も、対象operator
ごとに同様の順序──`is_subscription_canceled()`を他の全判定(`is_generation_paused()`・
トライアル終了判定・決済失敗判定等)より先に評価し、Trueであれば以降の通知・処理対象から
即時除外する──で組み込む設計指針として、本ファイルの次回候補欄に記載を追加した。これは
course-set-pasha・kura-pasha・aircon-pashaが抱えていた「解約確定が既存の複数独立フラグに
紛れて専用分岐を持たない」欠落の再発を、(B)経路実装時点から防ぐための事前申し送りである。
コード変更は無く設計指針の文書化のみのため、`python3 prototype/run_all_tests.py`(10ファイル)・
`python3 schema/validate_test_cases.py`(11件)を再実行し、いずれも変更前と同じ結果でパス
することを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項が
オーナーから承認された場合はその着手を最優先、(2)(B)経路のスケジューラ本体実装自体
(Cloud Scheduler作成はオーナー承認待ち事項のため、ロジック本体の机上実装から着手可能)、
(3)Webフォームのプラン選択UI自体の実装、(4)他venture・アイデア領域の前進)

追記: 2026-10-12 07:00 UTC(フェーズ133: フェーズ132「次回候補(2)」であった(B)経路の
スケジューラ本体ロジック自体を机上実装した。`prototype/trial_end_email_scheduler.py`を
新設し、`is_trial_end_email_due()`(design 1節(B)「`trialStartAt`から30日経過かつ
`trialEndNotifiedAt`未設定」をそのままコード化。フェーズ132の設計指針どおり
`trial_management.is_subscription_canceled()`を他の全判定より最優先で評価し、解約済み
事業者を即時除外する)・`select_due_trial_end_emails()`・本文組み立て
`render_trial_end_email_body()`(3節(B)の文面草案をそのまま使用。アクセスURLは
payment-identity-verification-design.mdが定めるアクセストークンストアが本venture未実装
のため`AccessUrlProvider`〈未接続時はNone〉で抽象化し、未接続時はサポート窓口への案内に
フォールバックする安全側の設計とした〈次回候補〉)・送信配線`send_trial_end_emails()`/
`run_due_trial_end_emails()`(送信成功時のみ`trial_end_notified_at`を書き込み、失敗時は
次回起動時に自然に再試行される冪等性設計、course-set-pasha/payment_failure_reminder_
scheduler.pyと同型)を実装した。`trial_management.py`の`FleetOperatorStoreProtocol`/
`InMemoryFleetOperatorStore`に`all_internal_ids()`(登録済み全事業者の列挙。
payment-identity-verification-design.mdの通りメールアドレスは初回登録時に必ず設定される
ため`_email`のキー集合を返す)を追加した。実際のCloud Functionsエントリポイントとして
`prototype/cloud_function_send_trial_end_emails.py`(course-set-pasha/cloud_function_
send_payment_failure_reminders.pyと同じ「本体は依存注入でテスト可能、`main(request)`
のみが薄い配線」構成)も新設した。`test_trial_end_email_scheduler.py`を新規作成しテスト
16件(抽出条件6件・メッセージ整形3件・送信配線6件・store列挙1件)を追加、全16件パス。
回帰確認として`python3 prototype/run_all_tests.py`(11ファイルに増加、全パス)・
`python3 schema/validate_test_cases.py`(11件、変更なし)を実行し、いずれもパスする
ことを確認した。実際のCloud Scheduler実行環境の構築・実際のメール送信自体は既存の
承認待ち事項(2026-10-10 18:00 UTC記載)の範囲内であり、新たな承認待ち事項ではない。
次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)アクセス
トークンの発行・読み書きを行う実ストア(payment-identity-verification-design.md相当)の
実装、および`AccessUrlProvider`の具象実装への接続、(3)Webフォームのプラン選択UI自体の
実装、(4)他venture・アイデア領域の前進)

追記: 2026-11-05 03:00 UTC(フェーズ210: 6節1点目「本venture向けの『浮いた作業時間の目安』
試算ドキュメントは未作成」の積み残しを解消した。content-generation-time-estimate.mdを新規
作成し、本ventureの出力構造(台数配列ではなく点検種別daily/monthly/annualで分岐)に合わせた
区分別試算を行った上で、trialGenerationCountが種別を区別しないことを踏まえ加重平均で単一の
代表値(3分/回)に統合した。`trial_management.py`に`BASE_MINUTES_PER_GENERATION`・
`estimate_trial_minutes_saved()`・`format_minutes_saved_line()`を実装し、(A)経路
(`record_generation_and_get_trial_end_notice()`)・(B)経路
(`trial_end_email_scheduler.render_trial_end_email_body()`)の両方の通知文言末尾に
「浮いた作業時間の目安」の1行を追加した(aircon-pashaフェーズ192と同型の対応)。
`test_trial_management.py`に新規テスト3件、`test_trial_end_email_scheduler.py`に新規
テスト1件を追加し、既存の統合テスト(`test_form_submission_flow.py`)の期待値も新しい
文言に合わせて更新した。回帰確認として`python3 -m unittest discover -s prototype -p
"test_*.py"`(100件、変更なし)・`python3 schema/validate_test_cases.py`(11件、変更
なし)・`python3 prototype/run_all_tests.py`(24ファイル全パス)を実行しいずれもパスする
ことを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
送信等)は今回発生していないためpending-approval.mdへの追記なし。
次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)~~アクセス
トークンの発行・読み書きを行う実ストア(payment-identity-verification-design.md相当)の
実装、および`AccessUrlProvider`の具象実装への接続~~ → 解消済み(フェーズ173・
access-token-store-firestore-adapter-design.md参照。`firestore_access_token_store.py`が
InMemoryAccessTokenStoreと振る舞い一致を検証済みのアダプタとして実装されている。実
Firestoreアカウントへの接続自体は既存の承認待ち事項〈2026-10-06 22:00 UTC記載〉の範囲内で
未着手のまま)、(3)~~Webフォームのプラン選択UI自体の実装~~ → 解消済み(フェーズ140・142・
144。`web-form-mockup/plan-selection.html`・`checkout_session.py`の`main(request)`で実装済み、
stripe-checkout-plan-id-design.md 7節参照)、(4)他venture・アイデア領域の前進)

追記: 2026-12-04 15:00 UTC(フェーズ287: 上記(2)(3)の陳腐化記載〈いずれも本フェーズ
時点で既に解消していたにもかかわらず未着手のまま次回候補欄に残存していた〉を発見・是正
した。ドキュメントのみの是正でコード変更なし、回帰確認として`python3 -m unittest
discover -s prototype -p "test_*.py"`・`python3 prototype/run_all_tests.py`
(27ファイル)・`python3 schema/validate_test_cases.py`(11件)を実行しいずれも変更なしで
パスすることを確認した。実LLM/Stripe/GCP API接続・支払い・アカウント作成・外部公開・
送信は一切行っていない。承認が必要な新規アクションは今回発生していない。)
