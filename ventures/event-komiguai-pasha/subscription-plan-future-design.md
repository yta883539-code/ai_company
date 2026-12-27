# 継続課金プラン(ライト・スタンダード)将来実装設計(フェーズ229)

pricing-plan.md(フェーズ227)「次回候補(3)」に対応する。MVP(初回リリース)は単発利用
(500円/回、アカウント登録なし)のみとし、ライトプラン(780円・月3件まで)・スタンダード
プラン(1,980円・月10件まで)は実装未着手のままMVPスコープ外(将来検討)とされているが、
将来着手する場合に必要となるアカウント登録・認証、Stripe Subscription連携、Webhook
ハンドラの設計一式を机上で先行整理し、実際の着手判断(オーナー承認(1)実GCPプロジェクト・
Firestore、(2)実Stripeアカウント開設を経た後)に備える。本フェーズは設計文書の作成のみで
あり、実際のコード実装・Stripe/GCP/Firestoreへの接続は一切行わない。

## 1. 前提の整理

- tech-stack.md(フェーズ7)は「アカウント登録不要」を本venture差別化要因として確定させた
  一方、継続課金プランを実装するにはアカウント登録・認証の仕組みが別途必要になる。この
  2つは矛盾しない。単発利用はアカウント登録なしのまま維持し、継続課金プランのみ別フローで
  アカウント登録を要求する、という**並存設計**とする(pricing-plan.mdフェーズ227の決定を
  踏襲)。
- 本ventureにはLINE公式アカウントが存在しない(tech-stack.mdフェーズ7の決定)ため、他5
  venture(aircon-pasha・course-set-pasha・kura-pasha・forklift-pasha・
  line-reservation-ai)のLINEユーザーIDを識別子とする方式は使えない。この点はoshien-pasha
  (同じくLINE非依存のB2C venture)と共通の制約であり、oshien-pashaの
  monthly-pass-user-identification-design.md(フェーズ34)が整理した「forklift-pashaの
  accessToken方式を流用する」解法をそのまま準用できる。

## 2. 利用者識別方式: forklift-pashaのaccessToken分離方式を採用

forklift-pashaのaccess-token-reissue-design.md(フェーズ96)が確立した「FirestoreドキュメントID
(`internal_id`、Stripeの`client_reference_id`と紐付け)と、利用者に配布するアクセストークン
(`accessToken`フィールド)を分離する」設計をそのまま採用する。

- `organizer_account/{internal_id}`(自動生成ID): `accessToken`・`stripe_customer_id`・
  `plan_id`(`light`/`standard`)・`subscription_status`・`trial_start_at`・
  `current_period_end`を保持(tech-stack.mdフェーズ7が「次回検討課題」としていたコレクション
  構造を、forklift-pashaのフィールド構成に合わせて具体化)。
- アクセスURLは`https://<ドメイン>/o/{accessToken}`形式とする(forklift-pashaの`/f/`、
  oshien-pashaの`/m/`と区別する本venture専用パス)。
- アクセス時の特定は`accessToken`への単一フィールドクエリ(追加インデックス不要、
  forklift-pasha・oshien-pashaと同一方式)。
- 漏洩時・URL紛失時の再発行フローもforklift-pasha・oshien-pashaと同一(現トークン失効→
  新トークン発行→登録済みメールアドレスへ送付)に統一する。

## 3. 登録フロー(メールアドレス+マジックリンク)

tech-stack.md(フェーズ7)が候補として残していた「メールアドレス+認証(マジックリンク等)」
を採用する。

1. 申込者がプラン選択ページでメールアドレスを入力し、ライト/スタンダードいずれかを選択。
2. バックエンドがStripe Checkout Session(`mode: "subscription"`、該当プランのPrice ID)を
   発行し、`client_reference_id`に`organizer_account`の`internal_id`(事前に空ドキュメントを
   作成して採番)を設定。
3. Checkout完了後、Stripe Webhook(`checkout.session.completed`)受信時に`accessToken`を
   新規発行し、アクセスURLをマジックリンクとして登録メールアドレスへ送信する(パスワード
   設定自体は不要。one-time-draft-and-inquiry-store-firestore-adapter-design.mdのメール送信
   基盤を流用する想定)。
4. 以降の利用は3.で送付されたアクセスURL(`accessToken`)経由で行う。ログインID/パスワード
   方式は採用しない(oshien-pashaフェーズ34の整理と同じ判断)。

## 4. Stripe Subscription Webhookハンドラ設計(机上)

既存の単発利用(`handle-stripe-webhook-http-entry-point-design.md`、`checkout.session.completed`
のみを処理)とは別の、継続課金専用のイベント分岐を追加する必要がある。

| イベント | 処理内容(案) |
|---|---|
| `checkout.session.completed`(`mode: "subscription"`) | 3.の`accessToken`発行・メール送信、`plan_id`・`subscription_status`を`trialing`に設定 |
| `customer.subscription.updated` | `subscription_status`・`current_period_end`を最新化。プラン変更(ライト⇔スタンダード)時は`plan_id`も更新 |
| `customer.subscription.deleted` | `subscription_status`を`canceled`に設定。`accessToken`自体は即時失効させず、過去生成結果の閲覧専用アクセスを時限なしで許可する(フェーズ230・subscription-payment-failed-and-post-cancellation-access-design.mdで確定済み) |
| `invoice.payment_failed` | `subscription_status`は`active`のまま維持する(Stripe側スマートリトライに委ね、自前の猶予期間管理は持たない。フェーズ230で確定済み。`past_due`扱いは廃止) |

既存の`stripe-event-idempotency-design.md`(冪等性キー設計)・
`stripe-webhook-signature-verification-design.md`(署名検証)は継続課金イベントにもそのまま
適用でき、新規設計は不要であることを確認した。

## 5. 月間生成回数カウンタとの接続

`usage_counter/{internal_id}`(`month`・`count`)はcourse-set-pasha等の既存構造をそのまま
踏襲する。単発利用(`one_time_draft`コレクション)と継続課金(`organizer_account`+
`usage_counter`)は参照するコレクションが完全に分離しており、カウンタロジックが競合することは
ない(pricing-plan.mdフェーズ4の「プラン間でカウンタ参照ロジックを分岐させない」方針を
単発/継続課金の分離という形で維持する)。

## 6. 未確定事項・次回候補

- [フェーズ230で解消済み] `invoice.payment_failed`時の猶予期間の有無・解約後の`accessToken`
  アクセスの扱いは、subscription-payment-failed-and-post-cancellation-access-design.md
  (フェーズ230)で確定済み(上記4.の表も本フェーズで反映した)。
- 同フェーズ230が新たに残した次回候補として、`organizer_account`向けのdata-retention-policy.md
  相当の文書(継続課金ユーザーの生成履歴・`customer_email`の保存期間)が未作成のまま残っている。
- legal-notices-draft.md・faq-draft.md Q6への反映は、本設計自体がまだ机上段階であり
  実装着手が確定していないため見送る(継続課金プラン自体の実装着手が決まった時点で改めて
  反映する)。
- 本設計はpricing-plan.mdフェーズ227の決定どおり「将来検討」の位置づけのままであり、本
  フェーズの作成によって継続課金プランの実装着手が確定したわけではない。オーナー承認
  (1)実GCPプロジェクト・Firestore、(2)実Stripeアカウント開設が得られ、かつ単発利用MVPの
  実績(利用実態)を踏まえたうえで、着手要否を改めて判断する。

最終更新: 2026-12-25 08:57 UTC(フェーズ229: 新規作成。forklift-pasha・oshien-pashaの
既存設計を本venture向けに準用し、継続課金プラン実装時のアカウント登録・識別方式・Webhook
ハンドラ分岐を机上整理した。コード変更なし、既存テスト252件・schema検証22件いずれもパス、
回帰なし。実Stripe/GCP/Firestore接続・アカウント作成・課金設定は一切行っていない)。
