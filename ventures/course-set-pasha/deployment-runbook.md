# デプロイ手順書(GCPアカウント作成承認後に実施)

## 位置づけ
本ドキュメントは、pending-approval.md記載の「GCPプロジェクト作成・APIキー取得(アカウント作成・
支払いが発生するためオーナー承認が必要なアクション)」が承認された際に、実際に何をどの順番で
行うかを事前に整理した実行手順書である。**本ドキュメント作成自体はアカウント作成・課金を一切
伴わない机上整理であり、承認前に着手してよい範囲内の作業として実施した。** 承認が得られるまでは
本手順書のいずれのステップも実行しない。line-reservation-ai/deployment-runbook.mdと同じ位置づけの
ドキュメントを本venture向けに作成したもの(line-reservation-aiには既存、本ventureには未着手
だったため今回新規作成)。

これまでの設計(tech-stack.md・hosting-platform-selection.md〈line-reservation-ai流用〉・
webhook-processing-flow-design.md・limit-approaching-notification-design.md等)とprototype/配下の
コード(cloud_function_webhook.py・history_export.py・post_generation_checks.py)は、以下の手順に
沿ってそのまま接続できる設計にしてある。

## line-reservation-aiとの構成上の違い(本手順書に影響する点)
- 会話状態を保持する双方向のやり取りがなく、「1メモ受信→LLM呼び出し→3種類のテキスト生成→
  即時返信」の単純なリクエスト/レスポンス型で完結する(tech-stack.md参照)。そのため
  line-reservation-aiのFunction B(Cloud Tasks経由の非同期本処理)に相当するものは不要で、
  LINE Webhook自体の処理(受信〜生成〜返信)は1関数で完結する。
  (2026-12-05 02:00 UTC訂正: 本節作成時点〈フェーズ94前後〉では「デプロイするCloud
  Functionsは1関数のみ」としていたが、その後のフェーズでStripe決済・申込フォーム・
  トライアル終了/決済失敗/支払い停止/削除候補確定通知等が設計・実装され、runtime-
  dependency-switching-design.md 5.3節の確定済み構成どおり、実際には合計9関数(後述
  ステップ4参照)をデプロイする必要がある。旧「1関数のみ」の記載はLINE Webhook単体の
  処理方式〈受信〜生成〜返信を1関数内で同期処理する〉を指していたもので、venture全体の
  デプロイ対象関数数とは異なる点を区別できていなかった陳腐化記載だったため本フェーズで
  是正した。line-reservation-aiのFunction C〈リマインド定期実行〉に相当するものが不要、
  という従来の記載も誤りで、実際には本venture側にもCloud Scheduler経由のライフサイクル
  通知関数が複数存在する〈後述〉)。
- 永続データストア(Firestore)は、予約枠・会話状態の保持は不要である(2027-01-02 15:57 UTC
  訂正: 本節作成時点〈フェーズ94前後〉では「月間生成回数カウント〈`usage_counter`〉専用の
  最小構成に限られ、複雑なコレクションは存在しない」としていたが、その後のフェーズで
  Stripe決済・LINE連携・削除候補確定処理等が設計・実装され、firestore-security-rules-
  draft.md(フェーズ489時点の記載)のとおり実際には`usage_counter`(契約状態・プラン・
  月次利用回数カウンタ等)・`user_profile`(LINEユーザー連携状態・削除候補系フィールド)・
  `stripe_customer_index`(Stripe Customer ID逆引き)・`pending_links`(連携コード保留状態)・
  `processed_stripe_events`(Stripe Webhookべき等性チェック)の計5コレクションが存在する。
  旧「usage_counter専用の最小構成」という記載は、デプロイ構成がline-reservation-aiより
  単純である点〈会話状態を持たない〉を指したものだったが、コレクション数自体への言及が
  その後の実装追加に追従できていなかった陳腐化だったため本フェーズで是正した)。

## 手順

### ステップ0: 前提の確認(承認後、着手前に再確認)
- オーナーが承認したのは「(1)GCPプロジェクト作成、(2)Firestore有効化(usage_counter用途のみ)、
  (3)Cloud Functionsの有効化、(4)LLM APIキー取得、(5)LINE公式アカウント・Messaging API
  チャネル開設」のどこまでかを、pending-approval.mdのオーナー回答文言で再確認する。範囲外の
  ステップ(例: 本番ドメイン取得、決済代行サービス契約等)は別途pending-approval.mdに追記して
  承認を待つ。

### ステップ1: GCPプロジェクト作成
- 新規GCPプロジェクトを作成(プロジェクトIDは`course-set-pasha-mvp`等、本README「概要」の
  サービス名と紐づく命名を想定)。line-reservation-aiと同一GCPプロジェクト内で別リソースとして
  同居させるか、venture単位で別プロジェクトに分けるかは、承認時にオーナーへ確認する
  (どちらでも設計上は動作するが、課金・アクセス権限の管理単位として別プロジェクトを推奨)。
- 請求先アカウントを紐づける(=支払い設定。この時点で初めて課金が発生しうるため、承認範囲に
  含まれていることを必ず確認してから実施する)。
- 想定コストの参考値: subscription-billing-cost-estimate.md・llm-api-cost-estimate.mdの試算。
  月間生成回数の想定規模であれば当面ほぼ無料枠内〜低額に収まる見込み(詳細は各ドキュメント参照)。

### ステップ2: Firestore有効化・usage_counter初期設定
- limit-approaching-notification-design.md・tech-stack.md「6. 月間生成回数カウントの保存先」の
  設計通り、Native modeでFirestoreを有効化。
- コレクションはコード側の初回書き込みで自動作成されるため、事前の手動作成は不要。
  削除候補最終確認処理(`deletion_candidate.list_deletion_candidates()`の
  `deletion_candidate_at <= now`と、フェーズ299・300で統合方針を決定した
  `deletion_confirmation_sent_at == null`・`deletion_confirmation_unreachable_at == null`
  の2つの等価条件)には複合インデックス1件(`deletion_confirmation_sent_at` ASC,
  `deletion_confirmation_unreachable_at` ASC, `deletion_candidate_at` ASC)が必要になる。
  トライアル終了通知・決済失敗リマインド・支払い停止オーナー通知の各抽出クエリ(いずれも
  `usage_counter`コレクション)に必要な複合インデックス3件を含め、本venture全体で必要な
  複合インデックス計4件はfirestore-composite-index-plan.md(フェーズ301)に集約し、
  `firestore.indexes.json`として書き出し済み。結合実装フェーズでFirestoreアダプタを
  実装する際にこのJSONをデプロイする(deletion-candidate-query-consolidation-decision.md・
  firestore-composite-index-plan.md参照。本ステップ記載は従来「複合インデックスを要する
  クエリは無い」としていたが、フェーズ299の棚卸しにより誤りと判明したため修正した)。

### ステップ3: シークレット管理
- LLM APIキー・LINE Channel Secret/Channel Access Tokenは環境変数に直書きせず、
  Secret Managerに登録し、Cloud Functionsのランタイムから参照する
  (line-reservation-aiと同じ方針)。
- prototype/cloud_function_webhook.pyの`LlmCallClient`・`ReplyClient`の各Protocolは、
  Secret Manager参照に差し替えるだけで済む引数設計に既にしてある(コード変更不要、
  注入方法の変更のみ)。

### ステップ4: Cloud Functions デプロイ(実際には合計10関数。2026-12-05 02:00 UTC訂正:
旧版は「1関数のみ」としていたが、runtime-dependency-switching-design.md 5.3節確定済みの
構成に合わせて是正、2026-12-07 12:00 UTC追記: 下記9関数の列挙からbudget_cap_auto_
disable.pyのPub/Subトリガー関数が漏れていた陳腐化を発見・是正し10関数とした)
- **HTTPトリガー(5関数)**:
  1. `cloud_function_webhook.py`(`process_memo_event`、LINE Webhook): 署名検証→メモ本文の
     抽出→LLM呼び出し(3出力生成)→post_generation_checks.pyによる機械チェック→
     usage_counterへの加算・上限接近通知判定→LINE返信送信、までを同期処理で行う。LINE側の
     Webhook URLに設定。
  2. `stripe_webhook.py`: Stripe Webhook受信・署名検証・イベント種別ディスパッチ。Stripe側の
     Webhook URLに設定。
  3. `checkout_session.py`: Checkout Session作成エンドポイント(LIFFアプリから呼び出し)。
  4. `portal_session.py`: カスタマーポータルSessionエンドポイント(LIFFアプリから呼び出し)。
  5. `cloud_function_application_form_submission.py`: 申込フォーム提出エンドポイント(GASの
     `onFormSubmit`トリガーから呼び出し。application-form-submission-http-entry-point-
     design.md参照)。
- **Cloud Scheduler経由(4関数、いずれも日次cron)**:
  6. `cloud_function_send_trial_end_notifications.py`(trial-end-scheduler-design.md「Cloud
     Function D」)。
  7. `cloud_function_send_payment_failure_reminders.py`(payment-failure-reminder-scheduler-
     design.md「Cloud Function E」)。
  8. `cloud_function_send_payment_suspension_owner_notifications.py`
     (payment-suspension-owner-notification-design.md「Cloud Function F」)。
  9. `cloud_function_send_deletion_candidate_final_confirmations.py`。
- **Pub/Subトリガー(1関数)**:
  10. **予算上限自動停止**(Cloud Billing Budgets & alertsの予算アラート通知を起点とする):
      billing-budget-cap-safeguard-design.md(提案2項)・`prototype/budget_cap_auto_disable.py`
      `handle_budget_alert()`相当(`expected_budget_display_name`既定値
      `course-set-pasha-budget`、暫定予算額月間500円、50%・90%・100%到達時にオーナー宛
      通知、100%以上到達時のみ請求先アカウントをデタッチ)。他9関数(HTTPトリガー・
      Cloud Schedulerいずれも`main(request)`形式)とは異なり、本関数のみPub/Subトリガーの
      ため、tech-stack.md確定済みのGCP Cloud Functions (Python) 2nd gen構成に合わせて
      `@functions_framework.cloud_event`で受けるCloudEvent 1個(`cloud_event`)を引数と
      する`main(cloud_event, *, runtime_dependencies=None)`形式でデプロイする。判定ロジック
      本体・エントリポイントのラッパーともに`prototype/budget_cap_auto_disable.py`に実装済み
      (billing-budget-cap-safeguard-design.md参照)。残る未着手事項は、実Google Cloud
      Billing APIを呼ぶ`RealBillingAccountProvider`相当の実装のみで、実GCPプロジェクト
      作成・Blazeプランへのアップグレード(オーナー承認待ち)後でなければ構築できないため
      先送りする(他6venture共通の課題)。
- line-reservation-aiのようなCloud Tasksへのエンキュー・非同期化は、LINE Webhook単体の処理
  (上記1)については応答時間の見込み(LLM呼び出し1回分)がタイムアウト内に収まる想定のため、
  現時点では不要と判断(応答遅延が実測で問題になった場合は、Function A/Bへの分割を再検討)。
  ※フェーズ368で訂正: LINE公式のWebhookタイムアウトは実際には2秒であり、LLM API呼び出し
  (構造化出力生成)は通常これを超えるため、上記「タイムアウト内に収まる想定」は誤った前提
  だった(kura-pashaフェーズ286で発見)。非同期化自体は上記の費用対効果判断により見送るが、
  Webhook再送による重複実行は`webhook_event_id_store`(line-webhook-event-id-idempotency-
  design.md)で別途対症療法として対策済み。
- いずれもPython 3.x ランタイム、prototype/配下のコードをそのままエントリポイントとして
  デプロイできる設計(クラウドSDK呼び出し部分のみ後付けで注入するスタブ構成のため)。
  各関数の実行時依存構築はruntime-dependency-switching-design.mdの`get_runtime_dependencies()`
  系関数(関数ごとに個別定義)に準拠する。

### ステップ5: LINE公式アカウント・Messaging APIチャネル開設
- LINE Developersでチャネルを作成し、Channel Secret/Channel Access Tokenを取得、
  ステップ3のSecret Managerに登録。
- Webhook URLをステップ4の関数URLに設定し、Webhook利用をON。
- line-api-pricing.mdの料金プランを踏まえ、MVP検証中はフリープラン(月間メッセージ通数上限内)
  での運用を基本とする(line-reservation-aiと同一の料金体系を参照)。

### ステップ6: 結合テスト
- schema/validate_test_cases.py・output-samples-validation.mdのstatus別5パターンを、
  実LLM APIに投入して自然文・構造化出力の安定性を確認する
  (これがpending-approval.md記載の「実LLM API呼び出しによる自動テスト」に相当)。
- テスト用LINEアカウント(オーナー自身の個人アカウント等)からWebhookへ実メモを1件流し、
  生成〜返信までのエンドツーエンド疎通を確認する。
- usage_counterの加算・limit-approaching-notification-design.mdで設計した上限接近通知が、
  実際のFirestore書き込みと連動して動作するかを確認する。

### ステップ7: 本番投入前チェックリスト
- legal-notices-draft.mdの特定商取引法表記・プライバシーポリシーが実際のLLMプロバイダ名で
  更新されているか(landing-page-copy-draft.mdの残課題)。
- post_generation_checks.pyの機械チェック(厳守事項2・3・4・5・7・9)が実LLM出力に対して
  誤検知・見落としなく機能しているか(実LLM接続後に生成文の実例で確認、README「残る未解決
  事項」参照)。
- pricing-plan.md・subscription-cancellation-flow-design.mdの決済代行サービス選定・契約自体は
  本ステップの範囲外(別途オーナー承認・契約が必要)。

## 未確定事項・承認前に決めておきたいこと
- 請求先アカウントの支払い方法(オーナー個人のクレジットカード等)をどれにするかは、
  承認時にオーナーから指定してもらう必要がある(本エージェントは決済手段を選定・登録できない)。
- LLM APIプロバイダ(Claude API等)の選定自体は未確定。schema/output.schema.jsonの
  机上検証はプロバイダ非依存の構造化出力設計になっているため、承認後にプロバイダを決めても
  手戻りは小さい見込み(line-reservation-aiと同様)。
- line-reservation-aiと同一GCPプロジェクトに同居させるか別プロジェクトに分けるかは
  ステップ1の通り未確定。
