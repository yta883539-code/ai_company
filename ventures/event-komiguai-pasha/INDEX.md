# ドキュメント索引(フェーズ時点のスナップショット)

本venture配下のMarkdown設計文書が40件超に達し、新規ファイル名だけでは全体像を
把握しにくくなったため、テーマ別に索引を作成した(kura-pasha/INDEX.md・
course-set-pasha/INDEX.md・line-reservation-ai/INDEX.md・forklift-pasha/INDEX.md・
aircon-pasha/INDEX.mdと同型)。新しいトピックに着手する前に、まず本ファイルで既存
文書の有無を確認し、重複する設計の再生産を避けること。個々の文書の最新状況は各
ファイル自身とREADME.mdのフェーズログを参照する(本索引はファイル一覧の整理のみを
目的とし、内容の要約・ステータス追跡は行わない)。

## 事業・市場・候補者開拓
- market-research.md / competitor-comparison.md / mvp-flow-draft.md
- pricing-plan.md / unit-economics-estimate.md / candidate-longlist-draft.md
- customer-interview-design.md / interview-rehearsal-script.md
- (フェーズ257。market-research.md・competitor-comparison.md・candidate-longlist-draft.md
  の陳腐化点検を実施、いずれも是正対象なし。本節の棚卸しは一区切り)
- subscription-plan-future-design.md(フェーズ229。継続課金プラン〈ライト・
  スタンダード〉将来実装時のアカウント登録・accessToken識別方式・Webhookハンドラ分岐の
  机上先行設計。実装着手は未確定)
- subscription-payment-failed-and-post-cancellation-access-design.md(フェーズ230。
  上記フェーズ229の未確定事項2点〈`invoice.payment_failed`猶予期間・解約後`accessToken`
  アクセス〉への対応方針。oshien-pashaフェーズ99・フェーズ34の整理を準用。実装着手は未確定)
- organizer-account-data-retention-policy.md(フェーズ231。継続課金プラン
  〈`organizer_account`〉向けの保存期間・削除方針。既存のdata-retention-policy.md
  〈フェーズ60、単発利用`one_time_draft`・`inquiry`のみ対象〉では未整理だった欠落を解消。
  実装着手は未確定)

## LLM・出力品質
- llm-system-prompt-draft.md / llm-api-cost-estimate.md
- llm-quality-verification-plan.md / output-samples-validation.md
- (フェーズ258。4文書全ての陳腐化点検を実施、いずれも是正対象なし。本節の棚卸しは一区切り)

## 申込フォーム・UI・LP
- inquiry-form-ui-draft.md / inquiry-handling-design.md
- event-form-ui-draft.md
- web-form-ui-design.md / web-form-hosting-selection.md
- admin-search-ui-necessity-design.md
- landing-page-wireframe.md / landing-page-copy-draft.md
- custom-domain-vs-default-url-decision.md
- faq-draft.md

## 決済・Stripe
- one-time-checkout-no-account-design.md
- checkout-session-success-cancel-url-design.md
- stripe-checkout-session-params-design.md
- stripe-event-idempotency-design.md
- stripe-webhook-signature-verification-design.md

## 冪等性・重複/衝突制御
- idempotency-key-duplicate-detection-firestore-query-design.md
- idempotency-key-write-conflict-control-design.md
- draft-id-last4-collision-design.md

## Cloud Run functions HTTPエントリポイント
- inquiry-form-http-entry-point-design.md
- submit-event-form-http-entry-point-design.md
- handle-stripe-webhook-http-entry-point-design.md
- get-result-page-http-entry-point-design.md

## ドラフト生成・結果配信・TTL
- draft-creation-and-event-memo-storage-design.md
- result-page-ttl-access-design.md / ttl-expiry-result-delivery-refund-design.md
- operational-message-templates-draft.md / result-page-display-copy-draft.md
- initial-contact-message-draft.md

## 他venture配下の横断ドキュメントで本ventureに言及しているもの
- ventures/kura-pasha/stripe-webhook-tolerance-seconds-cross-venture-survey.md
  (フェーズ201で本venture・oshien-pashaの実装状況の陳腐化記載を発見・是正。実体は
  kura-pasha配下に置かれたまま)

## 顧客対応・文面・法務・横断レビュー
- customer-email-normalization-design.md / legal-notices-draft.md
- tone-and-manner-guideline.md
- cross-venture-inquiry-collection-naming-parity-review.md
- inquiry-response-drafting-wiring-design.md(フェーズ189〜192。問い合わせ返信下書き
  生成フローの配線設計・実コード化・`generation_result_text`用フィールド確認・
  `summarize_generated_output()`要約整形関数の実コード化)
- cross-venture-faq-draft-html-parity-audit.md(フェーズ224。フェーズ223で発覚した
  「独立したLP向けFAQ下書き文書を後から作成した結果、index.html側の既存FAQ記載を
  見落とす」というパターンが他6venture側に再発していないか監査。6venture全てでLP向け
  FAQはindex.htmlに直接記述済みで該当する独立文書自体が存在しないため、再発リスクなしと
  確認しクローズ)
- cross-venture-isolated-module-audit.md(フェーズ193〜196。他6venture横断の「判定ロジックは
  実装済みだが配線先が存在しない孤立モジュール」監査の進捗記録。6venture全てで最低1巡完了
  (oshien-pasha・aircon-pasha・kura-pasha・course-set-pasha・forklift-pasha・
  line-reservation-ai)。line-reservation-aiで発見された`store_faq_info`系配線バグは
  同venture自身のフェーズ続き465で対応済み(フェーズ196で本ファイルに追記)。
  forklift-pashaでは`issue_initial_access_token()`が唯一の導入起点〈初回登録〉用HTTP
  エントリポイント自体の未実装により孤立しているという、他ventureより上位の構造的ギャップを
  新たに発見〈フェーズ195〉)

## インフラ・運用
- tech-stack.md / firebase.json / firestore.rules
- firestore-security-rules-draft.md / firestore-security-rules-emulator-verification.md
- runtime-dependency-switching-design.md / cloud-monitoring-alert-policy-design.md
- alert-threshold-function-count-cross-venture-audit.md(フェーズ254。7venture全ての
  アラート閾値・対象関数件数の横並び監査、齟齬なし)
- notification-channel-placeholder-cross-venture-audit.md(フェーズ255。7venture全ての
  `OWNER_ALERT_EMAIL_PLACEHOLDER`用途説明文言の横並び監査、齟齬なし)
- one-time-draft-and-inquiry-store-firestore-adapter-design.md
- data-retention-policy.md / vendor-breach-key-rotation-runbook.md
- billing-budget-cap-safeguard-design.md
- launch-readiness-checklist.md
- ci-setup.md(フェーズ259。本文中の実行件数・ファイル数表記〈フェーズ165時点の
  206件・20ファイルのまま据え置かれていた〉が再陳腐化していたのを発見・是正
  〈現況252件・23ファイル〉。deployment-runbook.md・billing-budget-cap-safeguard-
  design.mdの2件も併せて点検し是正対象なし)
- deployment-runbook.md(フェーズ259で記載内容〈ステップ4の5関数構成・参照ファイル名・
  環境変数名〉と実コードの突き合わせ点検、是正対象なし)

## コード・スキーマ・テスト(ディレクトリ)
- prototype/ (実装コード・テスト) / schema/ (スキーマ検証) / emulator-test/
- landing-page/ (index.html / inquiry.html / result.html / event-form.html)
