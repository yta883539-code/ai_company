# デプロイ手順書(GCPアカウント作成承認後に実施)

## 位置づけ
本ドキュメントは、pending-approval.md記載の「GCPプロジェクト作成・APIキー取得(アカウント作成・
支払いが発生するためオーナー承認が必要なアクション)」が承認された際に、実際に何をどの順番で
行うかを事前に整理した実行手順書である。**本ドキュメント作成自体はアカウント作成・課金を一切
伴わない机上整理であり、承認前に着手してよい範囲内の作業として実施した。** 承認が得られるまでは
本手順書のいずれのステップも実行しない。

これまでの設計(hosting-platform-selection.md・firestore-data-model.md・
webhook-async-processing-design.md・firestore-transaction-design.md等)とprototype/配下の
コード(cloud_function_webhook.py・cloud_function_process_event.py・reminder_scheduler.py・
engine.py)は、以下の手順に沿ってそのまま接続できる設計にしてある。

## 手順

### ステップ0: 前提の確認(承認後、着手前に再確認)
- オーナーが承認したのは「(1)GCPプロジェクト作成、(2)Firestore有効化、(3)Cloud Functions/
  Cloud Tasks/Cloud Schedulerの有効化、(4)LLM APIキー取得、(5)LINE公式アカウント・
  Messaging APIチャネル開設」のどこまでかを、pending-approval.mdのオーナー回答文言で
  再確認する。範囲外のステップ(例: 本番ドメイン取得、決済機能等)は別途pending-approval.mdに
  追記して承認を待つ。

### ステップ1: GCPプロジェクト作成
- 新規GCPプロジェクトを作成(プロジェクトIDは`line-booking-mvp`等、本README「概要」の
  サービス名と紐づく命名を想定)。
- 請求先アカウントを紐づける(=支払い設定。この時点で初めて課金が発生しうるため、
  承認範囲に含まれていることを必ず確認してから実施する)。
- 想定コストの参考値: firestore-traffic-cost-estimate.mdの試算(プロプラン相当で
  無料枠内32〜130店舗規模)。MVP規模(協力店舗数店)であれば当面ほぼ無料枠内に収まる見込み。

### ステップ2: Firestore有効化・コレクション初期設定
- firestore-data-model.mdの設計通り、Native modeでFirestoreを有効化。
- コレクション(conversations・escalationWindows・notificationLogEntries等)はコード側の
  初回書き込みで自動作成されるため、事前の手動作成は不要。ただし複合クエリを使う箇所のみ、
  デプロイ前に`firestore.indexes.json`(venture直下、firestore-composite-index-plan.md
  〈フェーズ続き198〉で集約・生成済み)を`gcloud firestore deploy --only firestore:indexes`
  で先行作成する。escalationWindows・conversationsは全店舗横断のcollection groupクエリの
  ため`queryScope: COLLECTION_GROUP`の指定が必須である点に注意(詳細は同ドキュメント参照)。
- セキュリティルールは、venture直下に既にある`firebase.json`・`firestore.rules`
  (firestore-security-rules-draft.md 2節のdeny-allルールそのもの。Firebase Local
  Emulator Suiteでの未認証アクセス403検証済み、firestore-security-rules-emulator-
  verification.md参照)を書き換えずにそのまま使い、`firebase deploy --only
  firestore:rules --project <実GCPプロジェクトID>`で適用する(`firebase.json`の
  `emulators`設定はデプロイ対象外のため無視され、`firestore.rules`のみが反映される)。
  承認後に初めて実GCPプロジェクトIDが確定するため、エミュレータ検証で使った
  `demo-line-reservation-ai`をそのまま本番に流用しないこと。

### ステップ3: シークレット管理
- LLM APIキー・LINE Channel Secret/Channel Access Tokenは環境変数に直書きせず、
  Secret Managerに登録し、Cloud Functionsのランタイムから参照する。
- prototype/engine.pyの`llm_call`スタブ・cloud_function_webhook.pyの
  `verify_line_signature`が受け取るchannel_secretは、いずれもSecret Manager参照に
  差し替えるだけで済む引数設計に既にしてある(コード変更不要、注入方法の変更のみ)。
- Stripe APIキー・Webhook署名シークレット(`stripe_webhook_entry_point.py`の
  `verify_stripe_signature`が受け取る`webhook_secret`)も同様にSecret Manager登録のみで
  差し替えられる引数設計にしてある(コード変更不要)。本項目は当初このステップに未記載
  だったため、フェーズ続き439で追記した(下記ステップ4注記と同じ陳腐化の一環)。

### ステップ4: Cloud Functions デプロイ(3関数 → 実際は4関数+通知用スケジュール関数群)
**本ステップはLINE Webhook導入時(フェーズ続き159以前)に書かれたままで、その後に
追加されたStripe課金関連のCloud Function群(billing-upgrade-flow-design.md・
payment-failure-dunning-design.md・trial-end-scheduler-design.md・
dormant-mode-renotification-design.md等)が反映されていなかった。フェーズ続き439で
是正した(course-set-pasha/aircon-pashaのdeployment-runbook.mdで同種の陳腐化記載が
フェーズ429・442で見つかったのと同じパターン、ドキュメントのみ、コード変更なし)。**

LINE Webhook系(当初の3関数、変更なし):
1. **Function A(`webhook_receiver`, cloud_function_webhook.py)**: LINE Webhookの
   受信エンドポイント。署名検証→即時ACK→Cloud Tasksへエンキューのみを行う
   (webhook-async-processing-design.md通り)。HTTPトリガー、LINE側のWebhook URLに設定。
2. **Function B(`ConversationEventProcessor`, cloud_function_process_event.py)**:
   Cloud Tasksからディスパッチされる本処理。LLM呼び出し・状態遷移・LINE Push送信を行う。
   Cloud Tasksトリガー(またはHTTPターゲットとしてCloud Tasksから叩く構成)。
3. **Function C(`send_reminders()`, cloud_function_send_reminders.py)**: `reminder_
   scheduler.py`のselect_due_initial_reminders/select_due_resendsとengine.pyのメッセージ
   整形関数・LinePushClientを実際に呼び出して配線した本体(フェーズ続き時点で実コード化
   済み)。前日リマインド・再通知の定期実行。Cloud Schedulerトリガー(cron、
   reminder-scheduler-design.md通り5〜15分間隔を想定)。
   (フェーズ続き524で是正: 本項目が実デプロイ対象のCloud Functionファイル名
   〈cloud_function_send_reminders.py〉を記載せず、呼び出し先の業務ロジックファイル
   〈reminder_scheduler.py〉のみを記載していたため、Function A・B・Dが実デプロイファイル名を
   明記しているのに対し本項目だけ揃っていなかった陳腐化。prototype/配下を確認し
   cloud_function_send_reminders.py `send_reminders()`が実際のデプロイ対象であることを
   確認して追記した)

Stripe課金系(フェーズ続き159以降に追加、当初本ステップに未記載だったため追記):
4. **Function D(`stripe_webhook_receiver`, stripe_webhook_entry_point.pyの
   `receive_stripe_webhook()`)**: `checkout.session.completed`・
   `invoice.payment_succeeded`・`invoice.payment_failed`・
   `customer.subscription.updated`・`customer.subscription.deleted`を`route_stripe_event()`
   で一括受信するStripe Webhookの統合エントリポイント(stripe-webhook-http-entry-point-
   design.md通り)。HTTPトリガー、Stripe側のWebhook URLに設定。`cloud_function_
   payment_webhook.py`・`cloud_function_subscription_activated_webhook.py`・
   `cloud_function_subscription_cancelled_webhook.py`は、この統合エントリポイントが
   呼び出すハンドラ本体(`handle_payment_succeeded()`等)の実装モジュールとして現役で
   使われており、個別デプロイ対象ではない(design doc 0節の経緯通り)。
5. **Cloud Scheduler起動の通知送信関数群**(いずれもHTTPトリガー、Cloud Schedulerから
   定期起動する構成はFunction Cと同型):
   - `send_dunning_notifications`(cloud_function_send_dunning_notifications.py): 決済
     失敗検知・リマインド・制限モード移行通知。
   - `send_trial_end_reports`(cloud_function_send_trial_end_reports.py): トライアル
     終了時レポート送信。
   - `send_dormant_notifications`(cloud_function_send_dormant_notifications.py): 休止
     モード関連の再通知。
   - `send_store_deletion_confirmations`(cloud_function_send_store_deletion_confirmations.py):
     削除候補店舗への最終確認送信。
6. **設定保存フロー同期呼び出し**(Cloud Schedulerではなくowner-settings-wireframe.mdの
   フォーム保存処理から都度呼ばれる想定、デプロイ形態はFunction B等と同じHTTP関数): 
   `send_onboarding_completion_message`(cloud_function_send_onboarding_completion_message.py)。
7. **予算上限自動停止**(Pub/Subトリガー、Cloud Billing Budgets & alertsの予算アラート通知を
   起点とする。本項目はフェーズ続き442で追記、forklift-pashaのdeployment-runbook.md同項と
   同型): billing-budget-cap-safeguard-design.md(2節)・prototype/budget_cap_auto_disable.py
   `main(cloud_event, ...)`(expected_budget_display_name=`line-reservation-ai-budget`、
   暫定予算額500円、閾値到達率100%以上でのみ請求先アカウントをデタッチ)。上記6関数とは異なり
   `main(request)`形式ではなく、`@functions_framework.cloud_event`で受けるCloudEvent 1個を
   引数とする`main(cloud_event)`形式(2nd gen Pub/Subトリガー)。実Google Cloud Billing APIを
   呼ぶ`RealBillingAccountProvider`相当の実装は、実GCPプロジェクト作成・Blazeプランへの
   アップグレード(オーナー承認待ち)後でなければ構築できないため先送りする
   (billing-budget-cap-safeguard-design.md「未確定・今後の課題」)。実デプロイ時は、
   Billing Budget作成・Pub/Subトピックへのルーティング設定後に`RealBillingAccountProvider`を
   実装してから本関数をデプロイする必要がある。

いずれもPython 3.x ランタイム、prototype/配下のコードをそのままエントリポイントとして
デプロイできる設計(クラウドSDK呼び出し部分のみ後付けで注入するスタブ構成のため)。

### ステップ5: Cloud Tasks / Cloud Scheduler 設定
- Cloud Tasksキューを1つ作成し、Function Aからのエンキュー先とする
  (make_task_name()による決定的タスク名でLINE再送時の重複排除、webhook-async-processing-design.md通り)。
- Cloud Schedulerジョブを作成し、Function Cおよび上記ステップ4-5の通知送信関数群
  (send_dunning_notifications・send_trial_end_reports・send_dormant_notifications・
  send_store_deletion_confirmations)をそれぞれ定期起動する(本項目も当初Function Cの
  1ジョブのみの記載だったため、フェーズ続き439で対象関数を追記した)。

### ステップ6: LINE公式アカウント・Messaging APIチャネル開設
- LINE Developersでチャネルを作成し、Channel Secret/Channel Access Tokenを取得、
  ステップ3のSecret Managerに登録。
- Webhook URLをFunction AのURLに設定し、Webhook利用をON。
- line-api-pricing.md・line-price-revision-2026-check.mdの最新料金プランを踏まえ、
  MVP検証中はフリープラン(月間メッセージ通数上限内)での運用を基本とする。

### ステップ7: 結合テスト
- schema-validation-report.md・conversation-samples-test-cases.mdのN1〜N4・E1〜E16を、
  実LLM APIに投入して自然文・構造化出力の安定性を確認する
  (これがpending-approval.md記載の「実LLM呼び出しでの安定生成確認」そのもの)。
- テスト用LINEアカウント(オーナー自身の個人アカウント等)からFunction Aへの実Webhookを
  1件流し、Function B→LINE Push応答までのエンドツーエンド疎通を確認する。

### ステップ8: 本番投入前チェックリスト
- data-retention-policy.mdの保存期間設定が反映されているか。
- legal-notices-draft.mdの特定商取引法表記・プライバシーポリシーが実際のLLMプロバイダ名で
  更新されているか(landing-page-copy-draft.mdの残課題)。
- escalation周りの通知先(owner_user_id)が協力店舗ごとに正しく設定されているか
  (owner-notification-channel-design.md)。

## 未確定事項・承認前に決めておきたいこと
- 請求先アカウントの支払い方法(オーナー個人のクレジットカード等)をどれにするかは、
  承認時にオーナーから指定してもらう必要がある(本エージェントは決済手段を選定・登録できない)。
- LLM APIプロバイダ(Claude API等)の選定自体は未確定。schema-validation-report.mdの
  机上検証はプロバイダ非依存の構造化出力設計になっているため、承認後にプロバイダを決めても
  手戻りは小さい見込み。
