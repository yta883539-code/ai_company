# デプロイ手順書(GCPプロジェクト作成・Stripeアカウント開設の承認後に実施)

## 位置づけ

aircon-pasha・course-set-pasha・event-komiguai-pasha・kura-pasha・forklift-pasha・
line-reservation-aiにはいずれも既にdeployment-runbook.mdがあるが、本venture
(oshien-pasha)のみ未作成だったcross-venture parityギャップに対応する(承認待ち事項が
承認された場合にすぐ着手できる手順を事前に整理したもの)。

**本ドキュメント作成自体はGCPプロジェクト作成・Stripeアカウント開設・課金を一切伴わない
机上整理であり、承認前に着手してよい範囲内の作業として実施した。** tech-stack.md・
vendor-breach-key-rotation-runbook.md記載の承認待ち事項(実GCPプロジェクト作成+
Firestoreデータベース新規作成、実Stripeアカウント開設、LLM APIキー取得)がオーナーから
承認されるまでは、本手順書のいずれのステップも実行しない。

これまでの設計(tech-stack.md・firestore-data-model.md・firestore-security-rules-
draft.md・各Stripe関連設計文書)とprototype/配下のコードは、以下の手順に沿ってそのまま
接続できる設計にしてある。

## 他venture(aircon-pasha等)との構成上の違い(本手順書に影響する点)

- 入力チャネルがLINE公式アカウントではなく、汎用Webフォーム(tech-stack.md・
  payment-method-design.md確定、URLアクセスのみ・アカウント登録不要)である。B2C・
  個人消費者(ファン)向けで利用が当落発表後の短期間に集中するという利用シーンの特性上、
  LINE公式アカウント開設の外部依存を追加するメリットが薄いと判断した方針であり、LINE
  Developersでのチャネル開設は不要(event-komiguai-pashaと同型の「Web単体」構成)。
- 課金モデルが都度プラン(Stripe Checkout `mode=payment`、1回480円)と月額フリーパス
  (`mode=subscription`、980円/月)の2本立てであり、checkout-result-combined-migration-
  decision.mdの決定どおり両対応の`receive_checkout_result_request_combined()`1系統の
  エントリポイントで両モードを処理する(forklift-pasha等の単一サブスクのみの構成と異なる)。
- Firestoreコレクションは月額フリーパス契約者のみを永続化する`fan_pass/{internal_id}`
  (firestore-data-model.md)で、都度プランは識別子を持たず永続化しない(one_time_pass_store.py
  はプロセス内の一時的なアクセストークン管理のみ)。
- HTTPエントリポイントは4件(stripe_webhook・generation_request_handler・
  checkout_result_page_handler・access_url_resend_handler)で、フェーズ197までに全件
  `main(request)`ラッパーが揃っている(prototype/配下で確認済み)。

## 手順

### ステップ0: 前提の確認(承認後、着手前に再確認)

- オーナーが承認したのは「(1)GCPプロジェクト作成、(2)Firestoreデータベース新規作成、
  (3)Cloud Run functionsの有効化、(4)LLM APIキー取得、(5)Stripeアカウント開設・本番用
  APIキー取得(`mode=payment`・`mode=subscription`双方の有効化含む)、(6)Webフォーム
  ホスティング先の確定」のどこまでかを、pending-approval.mdのオーナー回答文言で再確認
  する。
- 他venture(line-reservation-ai・course-set-pasha・aircon-pasha等)と同一GCPプロジェクト
  内で同居させるか、venture単位で別プロジェクトに分けるかは、承認時にオーナーへ確認する
  (課金・アクセス権限の管理単位として別プロジェクトを推奨するのは他ventureと同じ)。

### ステップ1: GCPプロジェクト作成

- 新規GCPプロジェクトを作成(プロジェクトIDは`oshien-pasha-mvp`等)。
- 請求先アカウントを紐づける(=支払い設定。この時点で初めて課金が発生しうるため、承認範囲に
  含まれていることを必ず確認してから実施する)。
- billing-budget-cap-safeguard-design.mdで設定済みの月間予算(暫定500円、B2C都度利用型の
  ピーク集中リスクを踏まえ実利用開始後に見直す前提)のBilling Budgetを本プロジェクトに
  対して作成し、50%・90%・100%閾値到達時の自動課金停止を有効化する
  (`budget_display_name`は`oshien-pasha-budget`、他venture横展開済みの手順をそのまま適用)。

### ステップ2: Firestoreデータベース新規作成・コレクション初期設定

- Native modeでFirestoreを有効化。
- firestore-data-model.mdで確定済みの`fan_pass`コレクション(月額フリーパス契約者のみ、
  都度プランは永続化対象外)はコード側の初回書き込みで自動作成されるため、事前の手動作成は
  不要。
- firestore-security-rules-draft.mdで確定済みのセキュリティルール(deny-all、Firebase
  Admin SDK経由のみ許可)をデプロイする。

### ステップ3: シークレット管理

- LLM APIキー、Stripe本番用APIキー・Webhook署名シークレット(`whsec_...`)は環境変数に
  直書きせず、Secret Managerに登録し、Cloud Run functionsのランタイムから参照する
  (vendor-breach-key-rotation-runbook.mdと同じ方針)。
- Webフォームホスティング先の管理用トークン・APIキー(event-komiguai-pashaの選定結果を
  流用予定、tech-stack.md参照)も同様にSecret Managerへ登録する。
- prototype/配下の4エントリポイントはいずれも`get_*_runtime_dependencies()`で依存注入する
  設計済みのため、Secret Manager参照に差し替えるだけで済む(コード変更不要)。

### ステップ4: Cloud Run functions デプロイ

以下はprototype/配下に`main(request)`形式のHTTPエントリポイントが既にあり、そのまま
デプロイできるもの(いずれも2nd gen、Python 3.xランタイム)。

1. **生成リクエスト受付**(POST): result-display-page-generation-request-design.md相当
   (prototype/generation_request_handler.py `main()`)。access_tokenで本人特定し、
   schema/output.schema.jsonのstatus分岐に応じた4出力(itinerary_draft・day_timetable・
   cost_estimate・hashigo_check)を生成する。
2. **Stripe Webhook受信**(POST): stripe-webhook-entry-point-design.md相当
   (prototype/stripe_webhook.py `main()`)。署名検証→冪等性チェック→
   `checkout.session.completed`(都度/月額の2モード)・サブスク系イベントのハンドラ呼び出し
   の順で処理する。
3. **決済結果ページ**(GET、`?session_id={CHECKOUT_SESSION_ID}`): checkout-result-http-
   entry-point-design.md・checkout-result-combined-migration-decision.md相当
   (prototype/checkout_result_page_handler.py `main()`)。
   `receive_checkout_result_request_combined()`のみを配線し、都度プラン・月額フリーパス
   両方のStripe Checkout Session結果をこの1エンドポイントで処理する。
4. **アクセスURL再送**(POST、`application/x-www-form-urlencoded`): access-url-resend-
   http-entry-point-design.md相当(prototype/access_url_resend_handler.py `main()`)。
   `request.form.get("email")`からメールアドレスを取り出し、月額フリーパス契約者が
   クロスデバイスでアクセストークンを再取得する手段を提供する。
5. **予算上限自動停止**(Pub/Subトリガー): billing-budget-cap-safeguard-design.md・
   prototype/budget_cap_auto_disable.py `main(cloud_event, ...)`(`functions_framework.
   cloud_event`想定の2nd genエントリポイント、forklift-pasha版と同型。内部で
   `handle_budget_alert()`〈`expected_budget_display_name=oshien-pasha-budget`〉を呼ぶ)。
   請求先アカウント名は環境変数`BILLING_ACCOUNT_NAME`から取得する。他venture同様、実Google
   Cloud Billing APIを呼ぶ`RealBillingAccountProvider`相当の実装は実GCPプロジェクト作成後
   でなければ構築できないため、デプロイ時点ではインメモリ実装のまま残し先送りする。

### ステップ5: Webフォームホスティング

- tech-stack.mdの方針どおり、Cloud Run(2nd gen)の同一サービス内でフォーム配信(GET `/`)と
  処理(POST `/submit`)を統合する構成とする(event-komiguai-pashaの選定結果を流用)。
- 入力フォーム(prototype/input-form.html)・結果表示ページ(prototype/result-display.html)
  はいずれも既存の静的アセットとして同梱できる状態にある。

### ステップ6: デプロイ後の確認

- 都度プラン(`mode=payment`)・月額フリーパス(`mode=subscription`)の両方で、Stripe
  テストモードのCheckout Session完了→Webhook受信→アクセストークン発行→生成リクエスト→
  4出力表示、の一連のフローを通しで確認する。
- 月額フリーパス契約者のクロスデバイスアクセス(access_url_resend_handler経由のメール再送)
  も合わせて確認する。
- Billing Budgetの50%閾値アラートが実際にメール通知されるか、低額のテスト予算で一度確認する。

## 未解決事項(本手順書作成時点)

- Webフォームホスティング先そのものの確定(event-komiguai-pashaの選定結果を流用する前提
  だが、本venture独自の要件〈ハシゴ複数公演入力のUI等〉で差異が出るかは未検証)。
- unit-economics-estimate.md相当の原価試算文書が本venture未作成のため、暫定予算500円の
  妥当性(B2C都度利用型のピーク集中リスクを踏まえた見直し)は実装着手後に再検討する。

## ステータス

- 2026-12-06 23:00 UTC: 本ファイルを新規作成。4件のHTTPエントリポイントすべてに
  `main(request)`が揃った段階(README.mdフェーズ197)を受けて、forklift-pasha/
  deployment-runbook.mdをテンプレートに、本venture固有の構成(Web単体・都度/月額2モード・
  `fan_pass`コレクションのみ永続化)を反映して作成した。コード変更・外部サービス接続・
  実GCPプロジェクト作成・Stripeアカウント開設は一切行っていない。承認が必要な新規アクション
  なし。
  次回候補: (1)unit-economics-estimate.md相当の原価試算文書の新規作成(暫定予算500円の
  妥当性再検討の前提作業)、(2)Webフォームホスティング先確定に向けた本venture固有UI要件
  (ハシゴ複数公演入力)の検証、(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答の
  まま7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先。
