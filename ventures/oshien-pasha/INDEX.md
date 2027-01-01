# ドキュメント索引(フェーズ時点のスナップショット)

本venture配下のMarkdown設計文書が58件に達し、ファイル名だけでは全体像を
把握しにくくなったため、kura-pasha・course-set-pasha・forklift-pasha・
line-reservation-ai・aircon-pashaと同様にテーマ別の索引を作成した。新しい
トピックに着手する前に、まず本ファイルで既存文書の有無を確認し、重複する設計の
再生産を避けること。個々の文書の最新状況は各ファイル自身とREADME.mdのフェーズ
ログを参照する(本索引はファイル一覧の整理のみを目的とし、内容の要約・ステータス
追跡は行わない)。

## 事業・市場・コスト試算
- market-research.md / tech-stack.md / pricing-plan.md
- unit-economics-estimate.md(LLM API原価・決済手数料・Firestore原価の統合試算)

## 顧客ヒアリング・LP・公開準備・法務
- customer-interview-design.md
- interview-rehearsal-script.md(ヒアリング設問12問が8〜12分に収まるかのリハーサル用台本)
- landing-page-copy-draft.md / landing-page-wireframe.md / landing-page/
- legal-notices-draft.md / data-retention-policy.md
- ci-setup.md / vendor-breach-key-rotation-runbook.md / tone-and-manner-guideline.md
- launch-readiness-checklist.md(公開までの承認待ち事項・未決定の運営判断の一覧)

## LLM・生成フロー
- llm-system-prompt-draft.md / llm-quality-verification-plan.md
- input-output-sample-mapping.md / generation-count-design.md
- result-display-page-generation-request-design.md / input-form-ui-ux-design.md
- result-display-wireframe.md / llm-generation-failure-handling-design.md
- risk-level-badge-color-spec.md
- venue-info-staleness-output-reflection-design.md(last_verified_date・naming_rights_review_dueの利用者向け出力への反映方針の検討)

## 会場(venue)マスタ・名寄せ・ゴロ合わせ入力
- venue-master-data-structure-design.md / venue-master-draft.md
- venue-match-confidence-and-staleness-design.md
- venue-matcher-llm-postprocessing-integration-design.md
- venue-name-normalization-design.md / venue-operational-status-output-reflection-design.md
- venue-alias-input-text-logging-design.md / venue-alias-verification-and-naming-rights-risk.md
- multi-venue-hashigo-schema-design.md / goods-line-participation-input-field-design.md
- naming-rights-review-due-reconfirmation-rule.md(再確認の優先順位・手順の明文化)
- last-verified-date-update-criteria-design.md(`last_verified_date`はoperational_status再確認専用、エイリアス裏取り日は新設`alias_verified_date`で別管理する運用統一方針)
- access-mode-alternative-to-walk-minutes-note-design.md(徒歩圏外会場向け`access_mode`/`access_note`設計)
- venue-matcher-prefecture-mismatch-detection.md(地名表現と実開催都道府県の不一致検知、`prefecture`フィールド・`prefecture-aliases.json`を含む)
- naming_rights_review_due棚卸し(フェーズ235): 全66会場の最も早い再確認期限は2027-02-28で、
  本日(2026-12-19)時点ではいずれも期限超過・到来なし。2027-02-28まではnaming_rights観点での
  新規WebSearch作業が自然発生しないため、次回以降のventure選定優先度を下げてよい。

## 課金・プラン(都度/月額/推し活パス)
- checkout-result-http-entry-point-design.md / stripe-webhook-entry-point-design.md
- checkout-result-combined-migration-decision.md
- payment-method-design.md / plan-change-billing-design.md
- monthly-pass-identity-design.md / monthly-pass-trial-decision.md
- monthly-pass-user-identification-design.md / one-time-plan-access-token-design.md
- fan-pass-store-protocol-design.md / fan-pass-canceled-access-block-design.md
- subscription-updated-event-order-guard-preemptive-note.md
- subscription-updated-past-due-grace-period-reconsideration.md
- usage-counter-store-protocol-design.md
- one-time-plan-access-token-design.md / one-time-pass-expiry-unconsumed-no-refund-design.md
  (都度プランの`one_time_pass`永続化・1回使用後の失効設計、および期限切れ未消費時は
  返金対象外とする方針。フェーズ260)

## アクセストークン・再送・通知
- access-token-client-storage-design.md / access-url-resend-api-design.md
- access-url-resend-http-entry-point-design.md / email-lookup-necessity-review.md

## Firestore・インフラ・監視
- firestore-data-model.md / firestore-security-rules-draft.md
- cloud-monitoring-alert-policy-design.md
- billing-budget-cap-safeguard-design.md(月間500円予算上限+閾値100%到達時の自動停止設計。実コード化はprototype/budget_cap_auto_disable.py)

## デプロイ・実装・テスト
- deployment-runbook.md(GCPプロジェクト作成・Stripeアカウント開設の承認後に実施する6ステップのデプロイ手順書)
- prototype/ (run_all_tests.py / input-form.html / result-display.html含む) / schema/
- regression-check-run-all-tests-coverage-gap-audit.md(フェーズ224以降、回帰確認が`run_all_tests.py`実行ではなく`unittest discover`〈66件〉のみに置き換わり、test_venue_matcher.py等6ファイルが未検証のまま「回帰なし」と記録され続けていた運用上の退行の監査。フェーズ233)
