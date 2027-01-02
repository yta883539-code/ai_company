# course-set-pasha ドキュメント索引

配下のMarkdown設計文書が増加し、新規着手前の重複確認コストが増大していたため、
テーマ別に索引化した(kura-pasha・line-reservation-aiのINDEX.mdと同種の整理、
pending-approval.md 2026-11-08 08:00 UTC記載の「整理(重複排除・要約インデックス化)」
提案への対応の一環)。内容の要約・ステータス追跡は行わず一覧整理のみ。

## 事業・市場
- market-research.md / competitor-comparison.md / pricing-plan.md / unit-economics-estimate.md
- customer-interview-design.md / interview-candidate-selection-criteria.md
- interview-rehearsal-script.md / interview-request-package.md / candidate-longlist-draft.md
- llm-api-cost-estimate.md / subscription-billing-cost-estimate.md
- support-cost-estimate.md / support-cost-selfservice-reduction.md
- payment-processor-metered-billing-usage-research.md
- sns-post-example-observation.md / sns-tone-research.md
- overage-price-value-validation.md / notification-threshold-per-plan-review.md
- multi-area-mixed-case-review.md / multi-setter-shared-usage-design.md

## LLM・チャットボット・生成品質
- mvp-flow-draft.md / llm-system-prompt-draft.md
- llm-quality-verification-plan.md / llm-quality-verification-results-template.md
- chatbot-first-response-feasibility.md
- chatbot-intent-classification-escalation-design.md
- chatbot-intent-classification-llm-prompt-draft.md
- chatbot-intent-router-webhook-wiring-design.md
- checkout-intent-iii-chitchat-status-mapping-review.md
- subscription-intent-iii-chitchat-status-mapping-review.md
- intent-classification-failure-observability-design.md
- character-limit-fallback-design.md / prompt-caching-design.md
- content-generation-time-estimate.md / first-generation-notice-implementation-design.md
- text-image-bundling-design.md / history-export-usage-guide.md
- apology-tone-horizontal-check-result.md / header-summary-edge-case-review.md
- removal-only-notice-edge-case-review.md / count-null-vs-zero-cross-venture-review.md
- post-generation-checks-cross-area-review.md / schema-structured-output-compat-check.md
- output-samples-validation.md
- rendered-output-sample-gallery.md(G1・G2・G5の3ケースをSNS投稿/LINE・LIFF通知/内部記録の
  実際の表示イメージに整形した、ヒアリング・デモ提示用の人間向け資料。フェーズ続き465+1。
  フェーズ468で、本文がschema構造検証用フィクスチャの転記であり現行厳守事項4〈対象層・
  来店訴求・鮮度訴求〉を完全には反映していない旨の留意事項を追記)
- trial-order-and-recording-responsibility-design.md(実LLM接続後、3回ずつ生成する際の
  試行順序・記録担当〈機械チェックは本エージェント、人手項目は一次判定→不合格/要確認分のみ
  オーナー最終判定〉を具体化。フェーズ457)
- owner-review-queue.md(オーナー確認待ち生成文リストの保管場所。pending-approval.mdとは
  性質が異なるため専用ファイルとして新設、フォーマットのみ確定し実施開始までは空。フェーズ458)

## 課金・Stripe・サブスク状態管理
- checkout-initiation-flow-design.md / checkout-session-cloud-function-entry-point-design.md
- checkout-session-completed-event-order-guard-design.md / checkout-session-endpoint-design.md
- checkout-session-plan-selection-design.md / customer-portal-session-endpoint-design.md
- stripe-cancellation-deletion-candidate-trigger-design.md / stripe-customer-id-linking-design.md
- stripe-event-id-store-firestore-adapter-design.md / stripe-event-idempotency-design.md
- stripe-liff-integration-sequence-design.md / stripe-webhook-cloud-function-entry-point-design.md
- stripe-webhook-event-dispatch-design.md / stripe-webhook-http-entry-point-design.md
- stripe-webhook-signature-verification-design.md
- subscription-canceled-immediate-block-design.md / subscription-cancellation-flow-design.md
- subscription-cancellation-scheduled-message-suspension-consistency-design.md
- subscription-cancellation-scheduled-notification-design.md / subscription-cancelled-notification-design.md
- subscription-event-out-of-order-guard-design.md / subscription-plan-change-design.md
- subscription-updated-event-order-guard-design.md
- payment-failure-dunning-design.md / payment-failure-event-order-guard-design.md
- payment-failure-reminder-scheduler-design.md / payment-failure-state-clear-on-subscription-deleted-design.md
- payment-suspension-owner-notification-design.md
- blocked-but-billing-detection-design.md / blocked-but-billing-owner-notification-design.md
- blocked-but-billing-owner-notification-stale-event-guard-fix.md
- deletion-candidate-query-consolidation-decision.md / deletion-candidate-stale-event-guard-design.md
- trial-end-condition-a-implementation-design.md / trial-end-notification-design.md
- trial-end-scheduler-design.md / trial-start-anchor-decision.md / unfollow-billing-faq.md

## LINE連携・申込フォーム
- application-form-submission-flow-design.md / application-form-submission-http-entry-point-design.md
- line-user-id-linking-design.md / line-image-content-api-review.md / line-price-revision-2026-check.md
- liff-plan-selection-ui-wireframe.md / follow-event-welcome-message-design.md
- unfollow-event-handling-design.md / gas-script-draft.md / contact-email-field-design.md
- webhook-event-dispatch-design.md / webhook-processing-flow-design.md
- receive-webhook-http-entry-point-design.md / onboarding-settings-and-self-check-design.md
- limit-approaching-notification-design.md / linking-code-purge-trigger-design.md
- linking-code-reissue-command-design.md
- line-webhook-event-id-idempotency-design.md
- webhook-sync-reply-timeout-root-cause-review.md
- process-memo-event-async-split-design.md
- enqueue-failure-partial-processing-safety-design.md
- enqueue-fallback-owner-notification-design.md
- liff-status-http-entry-point-design.md(LIFFプラン選択画面向け「現在のご利用状況」・
  プランカード遷移先アクションをまとめて返すHTTPエントリポイント設計。`liff_usage_status.py`・
  `liff_plan_card_action.py`の呼び出し元配線を新設。フェーズ459)

## インフラ・運用
- tech-stack.md / firebase.json / firestore.rules / firestore.indexes.json
- firestore-security-rules-draft.md(フェーズ491で陳腐化棚卸し2巡目として点検、`firestore.
  rules`との5コレクションdeny-all一致は確認したが、検証方針節の既存テスト件数「全761件」が
  現在963件に追従していなかった陳腐化を発見・是正) / firestore-security-rules-
  emulator-verification.md
- firestore-composite-index-plan.md / firestore-provider-adapter-design.md
- firestore-runtime-dependency-failure-form-submission-response-design.md
- runtime-dependency-switching-design.md / api-call-failure-handling.md
- cross-venture-runtime-dependency-switching-entry-point-audit.md(フェーズ493。他6venture
  横展開調査。本venture同型の記載漏れ事例は他に存在せず、oshien-pashaの文書不在・他venture
  言及0件項目は各venture自身の次回棚卸しに持ち越し)
- cloud-functions-generation-decision.md / cloud-monitoring-alert-policy-design.md
  (フェーズ490で陳腐化棚卸し2巡目として点検、`prototype/cloud_function_webhook.py`の
  ログイベント名との整合を確認し是正対象なし)
- data-retention-policy.md(フェーズ490で陳腐化棚卸し2巡目として点検、`user_profile.email`
  収集経路の実装一致を確認し是正対象なし) / vendor-breach-key-rotation-runbook.md
  (フェーズ491で陳腐化棚卸し2巡目として点検、フェーズ415時点の是正内容と矛盾しないことを
  確認し是正対象なし)
- billing-budget-cap-safeguard-design.md(フェーズ496で陳腐化棚卸し2巡目として点検、
  `prototype/budget_cap_auto_disable.py`の`expected_budget_display_name`既定値
  `course-set-pasha-budget`・`handle_budget_alert()`のbudget_display_name検証・
  `main(cloud_event, ...)`エントリポイントがいずれも本文書フェーズ426・435の記載と
  一致することを確認し是正対象なし)
- deployment-runbook.md(フェーズ497で陳腐化棚卸し2巡目として点検、「Firestoreは
  usage_counter専用の最小構成」という記載が、firestore-security-rules-draft.md・
  firestore.rules・firestore.indexes.jsonが示す実際の5コレクション構成〈usage_counter・
  user_profile・stripe_customer_index・pending_links・processed_stripe_events〉に
  追従していなかった長期陳腐化を発見・是正。ステップ4の関数列挙・ステップ2の複合
  インデックス件数は実ファイルと一致していたため是正対象外) / launch-readiness-
  checklist.md / ci-setup.md
- schema/ (output.schema.json, validate_test_cases.py) / prototype/ (InMemoryスタブ実装・テスト)
- emulator-test/
- index-content-consistency-check.md(フェーズ482。INDEX.md⇔実ファイル一覧の整合性点検。
  是正対象なし)

## 顧客向け文面・法務
- landing-page/ / landing-page-copy-draft.md / landing-page-wireframe.md(フェーズ494で
  陳腐化棚卸し2巡目として点検、pricing-plan.md・trial-start-anchor-decision.mdのトライアル
  条件〈14日間/生成5回到達いずれか早い方、カード登録不要〉・プラン価格が実ファイル
  landing-page/index.htmlの表示文言と一致することを確認し是正対象なし)
- initial-contact-message-draft.md / onboarding-guide.md
- owner-faq-routing-design.md / owner-operation-self-service-faq.md(フェーズ488で陳腐化
  棚卸し2巡目として点検、`prototype/owner_faq_router.py`とのNFKC正規化実装一致を含め是正
  対象なしを確認)
- tone-and-manner-guideline.md / legal-notices-draft.md
- restricted-mode-cancellation-message-copy-review.md(フェーズ489で陳腐化棚卸し2巡目として
  点検、`prototype/subscription_cancellation_notification.py`との実装一致を確認し是正
  対象なし)
- third-party-personal-info-inclusion-handling-design.md(フェーズ489で陳腐化棚卸し2巡目
  として点検、厳守事項10・schema・post_generation_checks.py・onboarding-guide.mdの4点の
  反映を再確認し是正対象なし)

## 既知の運営課題
- 実GCPプロジェクト・Firestore・Stripeアカウント・LINE公式アカウントの作成が未承認で
  止まっており(pending-approval.md 2026-09-27 03:00 UTC・2026-09-27 07:00 UTC・
  2026-09-28 20:00 UTC・2026-10-24 09:00 UTC記載、2026-11-08 08:00 UTCの運営方針確認
  依頼を参照)、設計・InMemoryスタブ実装の蓄積が実サービス稼働に直結していない状態が
  続いている。
- [対応済み・フェーズ459] LIFF(LINE Front-end Framework)用のHTTPエントリポイント設計が
  未着手だった件(フェーズ456、event-komiguai-pasha経由の横断監査cross-venture-isolated-
  module-audit.mdで判明)。`liff_usage_status.py`・`liff_plan_card_action.py`は実LIFF SDK
  接続なしで検証できるよう実装済みだったが、呼び出し元となるCloud Functions側のHTTP
  エントリポイントが本venture全体に存在しなかった。forklift-pashaの
  `issue_initial_access_token()`事例に倣い、オーナー承認を要しない範囲(設計文書作成・
  InMemoryスタブ実装・テスト追加)でliff-status-http-entry-point-design.md・
  `prototype/liff_status_endpoint.py`を新規作成し解消した(テスト10件追加、全963件パス)。
  実LIFF SDK接続・実Firestore接続・フロントエンド(HTML/JS)実装自体は引き続き運営方針判断
  待ちで未着手のまま残る。
