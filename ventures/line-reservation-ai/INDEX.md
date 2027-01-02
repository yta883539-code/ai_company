# ドキュメント索引(フェーズ時点のスナップショット)

本venture配下のMarkdown設計文書が150件超に達し、新規ファイル名だけでは全体像を
把握しにくくなったため、kura-pashaのINDEX.md(フェーズ続き292)と同様にテーマ別の
索引を作成した。新しいトピックに着手する前に、まず本ファイルで既存文書の有無を確認し、
重複する設計の再生産を避けること。個々の文書の最新状況は各ファイル自身とREADME.mdの
フェーズログを参照する(本索引はファイル一覧の整理のみを目的とし、内容の要約・ステータス
追跡は行わない)。

## 事業・市場・コスト試算
- market-research.md / tech-stack.md / hosting-platform-selection.md
- pricing-plan.md / unit-economics-estimate.md
- support-cost-estimate.md / support-cost-selfservice-reduction.md
- llm-api-cost-estimate.md / firestore-traffic-cost-estimate.md
- payment-gateway-fee-estimate.md / subscription-billing-cost-estimate.md
- line-api-pricing.md / line-price-revision-2026-check.md
- cloud-scheduler-invocation-cost-estimate.md
- billing-budget-cap-safeguard-design.md

## 顧客ヒアリング・LP・公開準備・法務
- customer-interview-design.md / interview-candidate-selection-criteria.md
- interview-rehearsal-script.md / interview-request-package.md
- candidate-longlist-draft.md / initial-contact-message-draft.md
- landing-page-copy-draft.md / landing-page-wireframe.md / landing-page/
- launch-announcement-draft-design.md / launch-readiness-checklist.md
- legal-notices-draft.md / data-retention-policy.md
- deployment-runbook.md / ci-setup.md / vendor-breach-key-rotation-runbook.md

## 会話フロー・LLMプロンプト・構造化出力
- conversation-flow.md / conversation-flow-construction-design.md
- conversation-flow-state-machine-design.md / conversation-event-processor-assembly-design.md
- conversation-state-persistence-design.md / conversation-state-wiring-design.md
- conversation-state-cleanup.md / conversation-samples-test-cases.md
- llm-system-prompt-draft.md / llm-turn-context-design.md / llm-quality-verification-plan.md
- json-output-retry-fallback.md / json-schema-multi-intent-extension.md
- intent-to-flow-mapping.md / chatbot-first-response-architecture-comparison.md
- channel-agnostic-session-id.md / character-limit-fallback-design.md
- message-tone-variants.md / tone-and-manner-guideline.md / fixed-vocabulary-tone-check-design.md
- cross-venture-tone-manner-guideline-audit-line-reservation-ai.md(kura-pasha起点の横並び点検、
  SUSPENDED_NEW_BOOKING_MESSAGEの掲載漏れを発見・是正)
- new-year-holiday-hours-announcement-design.md(年末年始の臨時休業アナウンス文面設計、
  店主からの一斉送信用、顧客への即時返信とは別カテゴリ。連続区間検出・翌営業日算出の
  専用ロジック、3トーン出し分けの文面生成本体〈`build_closed_range_announcement_
  message()`〉、および両者を結合した`build_announcement_drafts()`はいずれも
  prototype/closed_date_range_announcement.pyとして実装済み〈フェーズ続き505・506〉。
  実LINE API呼び出し・自動一斉送信の配線自体は引き続き未着手、MVPはコピー&ペースト運用)
- multi-turn-scenario-harness-design.md / candidate-selection-multiturn-crosscheck.md
- candidate-presentation-and-selection-design.md / candidate-selection-details-suspension-recheck-design.md
- prompt-caching-design.md / precheck-strengthening.md / mandatory-two-step-order-enforcement-design.md

## 予約・空き枠検索・二重予約防止
- booking-slot-manager-design.md / booking-record-store-design.md
- booking-conflict-candidate-representation.md / double-booking-prevention.md
- availability-closed-weekday-support.md / ad-hoc-closed-dates-support.md
- business-hours-lunch-break.md / business-hours-raw-to-searcher-assembly-design.md
- weekday-specific-business-hours.md / slot-search-component-design.md
- candidate-buffer-analysis.md / candidate-label-weekday-fix.md
- pending-new-booking-context-ttl-design.md / pending-timeout-ux.md
- new-booking-needs-owner-check-notification-design.md / new-booking-suspension-guard-parity-review.md
- monthly-booking-limit-notification-design.md
- menu-pricing-faq-topic-decision.md / menu-unmentioned-vs-unregistered-design.md
- no-show-handling.md

## キャンセル・変更・確定済み予約の処理
- cancel-intent-handling-design.md / change-intent-handling-design.md
- confirmed-state-archival.md / archive-trigger-unification-design.md
- candidates-expired-notification-design.md / secondary-state-classes-persistence-conclusion.md
- restricted-mode-cancellation-consistency-review.md / subscription-canceled-block-crosscheck.md
- concurrent-booking-per-customer-state-overwrite-design.md

## 課金・Stripe
- checkout-initiation-flow-design.md / checkout-intent-detection-parity-review.md
- checkout-session-plan-selection-design.md / checkout-session-completed-event-order-guard-design.md
- stripe-customer-id-reverse-lookup-design.md / stripe-event-idempotency-design.md
- stripe-webhook-event-dispatch-design.md / stripe-webhook-http-entry-point-design.md
- stripe-webhook-signature-verification-design.md
- subscription-cancellation-flow-design.md / subscription-deleted-event-routing-design.md
- subscription-event-order-guard-design.md / subscription-plan-sync-design.md
- subscription-updated-event-order-guard-design.md / customer-subscription-updated-event-routing-design.md
- dunning-state-clear-on-subscription-deleted-design.md
- payment-failure-detected-at-event-order-guard-design.md / payment-failure-dunning-design.md
- dunning-store-firestore-adapter-design.md / subscription-store-firestore-adapter-design.md
- cancellation-store-firestore-adapter-design.md(実コード化: prototype/
  firestore_store_cancellation_state_adapter.py、get_stripe_webhook_runtime_dependencies()
  への結線まで完了済み〈フェーズ続き472〉)
- stripe-event-id-store-firestore-adapter-design.md(実コード化: prototype/
  firestore_stripe_event_id_adapter.py、get_stripe_webhook_runtime_dependencies()への
  結線まで完了済み〈フェーズ続き453〉。文書自体の「結線は次フェーズ以降の候補」「他3
  ストアは未設計」という陳腐化した記述はフェーズ480で是正済み〈dunning_store・
  subscription_store・cancellation_storeもいずれも設計・実装・結線完了済みと確認〉)
- billing-upgrade-flow-design.md
- blocked-but-billing-detection-design.md / blocked-but-billing-owner-email-notification-design.md
- trial-end-scheduler-design.md / trial-to-paid-billing-flow-consistency-check.md / trial-start-anchor-decision.md
- portal-session-provider-design.md / unfollow-billing-faq.md / follow-unfollow-event-handling-design.md

## Firestore・データモデル・インフラ基盤
- firestore-data-model.md / firestore-provider-adapter-design.md
- firestore-security-rules-draft.md / firestore-security-rules-emulator-verification.md
- firestore-transaction-design.md / firestore-composite-index-plan.md
- firestore.indexes.json / firestore.rules / firebase.json
- store-profile-store-firestore-adapter-design.md
- store-profile-store-firestore-adapter-design-onboarding-flag.md
- processor-cache-persistence-design.md / runtime-dependency-switching-design.md
- idle-conversation-trigger-design.md / store-id-resolution-and-owner-identity-design.md
- conversation-state-wiring-design.md(実コード化: prototype/
  firestore_conversation_state_adapter.py、
  conversation_event_processor_assembly.get_process_conversation_event_runtime_
  dependencies()への結線まで完了済み〈フェーズ続き499。他6アダプタ(profile/
  settings/dunning/subscription/cancellation/document_provider)より遅れて
  実コード化された最後のFirestoreアダプタ〉)
- booking-record-store-design.md(実コード化: prototype/
  firestore_booking_record_adapter.py〈フェーズ続き501〉。本venture初の
  Firestoreクエリ〈where()チェーン・collection_group()〉ベースのアダプタ。
  詳細はfirestore-data-model.md 6節。ランタイム組み立て関数
  〈conversation_event_processor_assembly.build_conversation_event_processor_
  for_payload()・get_process_conversation_event_runtime_dependencies()〉への
  結線もフェーズ続き502で完了済み)

## 店舗・オーナー設定・オンボーディング
- store-settings-save-flow-design.md / owner-settings-wireframe.md
- store-settings-submission-http-entry-point-design.md
- owner-faq-routing-design.md / owner-operation-self-service-faq.md / owner-notification-channel-design.md
- store-deletion-candidate-final-confirmation-design.md
- store-deletion-candidate-unreachable-owner-review-design.md
- store-deletion-confirmation-unreachable-clear-wiring-design.md / store-deletion-execution-design.md
- onboarding-completion-message-design.md / onboarding-guide.md
- line-account-connection-stepguide.md / line-account-connection-video-script.md

## 通知・リマインド・エスカレーション・FAQ
- reminder-scheduler-design.md / reminder-timing-and-resend-rules.md
- reminder-scheduler-composite-index-design.md / reminder-scheduler-suspension-independence-review.md
- reminder-blocked-delivery-owner-signal-design.md
- escalation-consolidation-logic.md / escalation-digest-flush-trigger-design.md / escalation-notification-templates.md
- faq-escalation-boundary.md / faq-escalation-customer-reply-implementation.md / faq-response-templates.md
- hours-other-faq-topic-resolution.md / single-item-faq-schema-decision.md
- needs-owner-check-notification-audit-across-intents.md
- notification-log-classification-labels.md / duplicate-topic-notification-log-rule.md
- customer-reply-detection-design.md / first-booking-self-check-notification-design.md
- dormant-mode-renotification-design.md / system-event-log-gap-fix.md
- suspension-reason-new-booking-block-design.md / grace-period-apology-intensity-fix.md
- api-call-failure-handling.md

## ウェブフック・監視・決済手段調査
- webhook-async-processing-design.md / webhook-function-a-implementation.md / webhook-function-b-implementation.md
- cloud-monitoring-alert-policy-design.md
- enqueue-fallback-owner-notification-design.md / enqueue-notification-source-decision-cross-venture-status.md
- deposit-payment-research.md / deposit-payment-processor-unification-design.md
- target-datetime-denormalization-contingency-design.md

## 実装・テスト
- prototype/ (prototype-engine-design.md / automated-test-suite.md)
- schema/ (schema-validation-report.md)
- emulator-test/

## 横断レビュー
- cross-venture-readme-index-lag-check.md(フェーズ続き478。他6venture横断の
  「README.mdフェーズログとINDEX.mdの反映タイミングのずれ」点検。コミット日時ベースの
  機械的スクリーニングでは他venture中に同型ギャップなしと確認)

## 既知の運営課題
- 実GCPプロジェクト・Firestore・Stripeアカウント・LINE公式アカウントの作成が未承認で
  止まっており(pending-approval.md 2026-08-xx以降の記録、2026-11-08 08:00 UTCの
  運営方針確認依頼を参照)、設計・InMemoryスタブ実装の蓄積が実サービス稼働に直結していない
  状態が続いている。
- (是正済み 2026-12-15 12:57 UTC、フェーズ続き465): オーナー設定フォームから入力したFAQ情報
  (住所・駐車場有無・支払い方法)が、customer向けFAQ応答ロジックが実際に参照する保存先に
  配線されていなかった問題(フェーズ続き464の他venture横断監査
  〈event-komiguai-pasha/cross-venture-isolated-module-audit.md〉で発見)を是正した。
  `store_settings_save_flow.py`に、オーナー向け確認表示用の`set_faq_info()`呼び出しとは別に、
  customer向けFAQ応答ロジックが読む形(`parking`はavailable/capacityのdict、`payment_methods`
  はスネークケース)へ変換する`normalize_store_faq_info()`を新設し、送信ハンドラから
  `store.set_store_faq_info()`を呼び出すよう配線した。あわせて、変換先の形
  (`{"available": True/False, "capacity": ...}`)に合わせて`_render_faq_segment()`
  (cloud_function_process_event.py)が駐車場「なし」の明示登録を見落として常に未登録扱いの
  保留文言に倒していた副次バグも発見・是正し(`format_faq_parking_unavailable_message()`を
  engine.pyに新設)、テスト11件追加・全1155件パス(schema検証28件も回帰なし)。
- (是正済み 2026-12-18 08:57 UTC、フェーズ続き469): 本venture自身のprototype/に
  event-komiguai-pasha方式の孤立モジュール監査を初適用し、
  `firestore_store_subscription_state_adapter.py`(`FirestoreStoreSubscriptionStateStore`)が
  既に実コード化済みだったにもかかわらず`stripe_webhook_entry_point.get_stripe_webhook_
  runtime_dependencies()`への結線が抜けていた件を発見・是正した。`subscription_store`を
  他3ストアと同じ`LINE_RESERVATION_AI_FIRESTORE_ENABLED`環境変数・同一Firestoreクライアント
  で切り替えるよう配線し、既存2テストのアサーションを拡張(新規テスト関数追加なし)。
  `cancellation_store`は専用Firestoreアダプタ未設計のため次回以降に持ち越し。全1173件パス
  (schema検証28件も回帰なし)。
- (是正済み 2026-12-18 23:57 UTC、フェーズ続き472): 上記`subscription_store`と同様に、
  `firestore_store_cancellation_state_adapter.py`(`FirestoreStoreCancellationStateStore`、
  フェーズ続き471で実コード化済み)の`get_stripe_webhook_runtime_dependencies()`への結線が
  抜けていた件を発見・是正した。`cancellation_store`を他4ストアと同じ
  `LINE_RESERVATION_AI_FIRESTORE_ENABLED`環境変数・同一Firestoreクライアントで切り替える
  よう配線し、既存2テストのアサーションを拡張(新規テスト関数追加なし)。これで本venture側の
  全5ストアの結線が完了した。全1180件パス(schema検証28件も回帰なし)。
- concurrent-webhook-store-document-write-race-design.md(フェーズ続き473): subscription_
  store・cancellation_storeが同一`stores/{storeId}`ドキュメントの共有フィールドへほぼ同時に
  書き込む場合のlost update(失われる更新)リスクを調査・設計。対応案(a)Firestore
  トランザクション化・(b)部分更新(update)化・(c)直列化キューを比較し、承認不要で着手できる
  (b)を優先候補として記録(実装は次回以降)。prototype/test_concurrent_store_document_
  write_race.pyで現行実装でのlost update発生を再現確認。
- (是正済み 2026-12-19 04:57 UTC、フェーズ続き474): 上記design.md 4節の対応案(b)を
  `subscription_store`・`cancellation_store`・`dunning_store`の3アダプタに実装した。各
  アダプタがstore_id単位で`get()`時点の生データを記録し、`set()`では実際に変化した
  フィールドのみ`.update()`する方式に変更し、lost updateを解消した(初回書き込みは従来通り
  `.set(merge=True)`)。test_concurrent_store_document_write_race.pyの再現テストを
  「lost updateが解消される」内容に書き換えて回帰確認テストとした。
- (再検証・クローズ 2026-12-19 09:57 UTC、フェーズ続き475): フェーズ続き474で「持ち越し」と
  していた次回候補(2)(`handle_xxx()`戻り値からの変更差分の機械的導出)について、
  `stripe_webhook_entry_point.py`の呼び出し箇所とhandle_subscription_activated()の
  早期return経路をコード根拠で再確認した結果、state未変更のoutcome(STALE_EVENT・
  ALREADY_ACTIVE等)ではset_subscription_state()に渡るstateがget()時点の値と完全一致し、
  フェーズ続き474で実装済みのアダプタ内部diffにより`changed={}`となって書き込み自体が
  自動的にスキップされることを確認した。別途`handle_xxx()`側に変更差分を明示させる設計は
  不要であり、次回候補(2)は実質クローズ済みと判断した(詳細:
  concurrent-webhook-store-document-write-race-design.md 8節)。ドキュメント訂正のみで
  コード変更なし。全1182件・schema検証28件いずれもパス(回帰なし)。
- (是正済み 2026-12-19 15:57 UTC、フェーズ続き476): 他venture(subscription_store・
  cancellation_storeの結線漏れ、フェーズ続き469・472)と同種の〈孤立モジュール〉監査を
  本venture固有のstore_name_provider/region_name_providerに適用し、
  `firestore_store_document_provider.FirestoreStoreDocumentProvider`
  (StoreNameProviderProtocol・RegionNameProviderProtocolの両方をstores/{storeId}の
  1回読みで実装済み)が、`conversation_event_processor_assembly.
  build_conversation_event_processor_for_payload()`・
  `get_process_conversation_event_runtime_dependencies()`のいずれにも結線されておらず、
  ウェルカムメッセージ・SNS告知文への店舗名/地域名差し込みが常に未接続時のフォールバック
  (空文字列・共通文言)のままになっていたことを発見・是正した。`build_conversation_event_
  processor_for_payload()`・`process_conversation_event_from_payload()`に
  `store_name_provider`/`region_name_provider`引数を追加してConversationEventProcessorへ
  渡すよう配線し、`get_process_conversation_event_runtime_dependencies()`では`store`と
  同じ`LINE_RESERVATION_AI_FIRESTORE_ENABLED`環境変数・同一Firestoreクライアントで
  `FirestoreStoreDocumentProvider`(両プロバイダに同一インスタンス)へ切り替えるよう結線した
  (未設定時は`InMemoryStoreNameProvider()`/`InMemoryRegionNameProvider()`、いずれも既定で
  空文字列を返しNoneを渡した場合と同じ安全側フォールバックに帰着する)。新規テスト3件
  (pass-through確認2件・runtime_dependencies戻り値確認1件の拡張)を追加し、全1184件
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・schema検証28件
  (`python3 -I schema/validate_test_cases.py`)いずれもパス(回帰なし)を確認した。
  実GCP/Firestoreプロジェクト自体の作成は引き続きオーナー承認待ちのため、本フェーズでも
  実Firestore接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
- (確認・是正不要 2026-12-22 19:57 UTC、フェーズ続き493): フェーズ続き474で
  subscription_store・cancellation_store・dunning_storeの3アダプタに実装したlost update
  対応(diffベースの部分更新化)を、`stores/{storeId}`を共有する残り2アダプタ
  (store_profile_store・store_settings_store)へも横展開確認した。両ファイルの全setterは
  自分の担当する1フィールドのみを`merge=True`で書き込む設計のため、他setter・他アダプタとの
  同時書き込みがあってもlost updateが構造的に発生しないことを確認した(是正不要、詳細は
  concurrent-webhook-store-document-write-race-design.md 9節)。全1190件・schema検証28件
  いずれもパス(回帰なし)。
  次回候補: (1)実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、
  (2)他venture・アイデア領域の前進。
- (確認・是正不要 2026-12-23 19:57 UTC、フェーズ続き500): フェーズ続き499で新規実装した
  `firestore_conversation_state_adapter.FirestoreConversationStateStore`(`stores/{storeId}/
  conversations/{sessionId}`サブコレクション)についても、4節〜9節と同種のlost updateリスク
  (同一ドキュメントへの複数書き込み元による取りこぼし)が残っていないかを横展開確認した。
  firestore-data-model.md 3節・396行目のコレクション対応表を確認したところ、当該ドキュメント
  パスへの書き込み元は本アダプタ(`_persist_conversation_state()`経由)のみであり、他5アダプタ
  (いずれも`stores/{storeId}`直下が対象でサブコレクション`conversations/{sessionId}`は非対象)
  を含め他のどのコードパスも書き込まないことを確認した。また1回のWebhookリクエスト処理につき
  同一セッションへの書き込みは`ConversationFlowStateMachine`から高々1回である設計とも整合する
  ため、本アダプタが採用した「部分更新(diffベースupdate)ではなく全置換のパススルー」という
  フェーズ続き499の設計判断は、lost update観点からも是正不要と判断した(詳細:
  concurrent-webhook-store-document-write-race-design.md 10節)。コード変更なし、既存テスト
  1217件・schema検証28件いずれもパス(回帰なし)。これで本文書が対象とする6アダプタ全てで
  lost update観点の確認が完了した。
  次回候補: (1)実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、
  (2)他venture・アイデア領域の前進。
- (確認・是正不要 2026-12-28 04:57 UTC、フェーズ続き514): 他venture(subscription_store・
  cancellation_store等の結線漏れ発見、フェーズ続き469・472・476)で実績のある「孤立
  モジュール監査」(prototype配下の各.pyファイルが他のどのモジュールからも呼び出されて
  いない=結線漏れがないか)を本venture全体に初めて機械的に適用した。grepベースの一次
  スクリーニングで11件が候補に挙がったが、個別確認の結果いずれもCloud Functionsの
  エントリポイント(Cloud Scheduler/HTTPトリガー起動が正しい設計)か、`from X import Y`
  形式の参照を正規表現が拾えなかっただけであり、実際の結線漏れは見つからなかった
  (是正不要)。既存テスト1241件・schema検証28件いずれもパス(回帰なし)。
  次回候補: (1)実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、
  (2)他venture・アイデア領域の前進。
- (是正済み 2026-12-28 11:57 UTC、フェーズ続き515): aircon-pasha等で実績のある「design.md
  末尾『次回候補』節の陳腐化棚卸し」を本venture自身のファイルから継続し、
  cancellation-store-firestore-adapter-design.md 5節の項目3(複数ストアの書き込み競合
  確認を「次回以降の確認課題として持ち越す」としていた記載)が、実際にはフェーズ続き473
  (concurrent-webhook-store-document-write-race-design.md新規作成)・フェーズ続き474
  (3アダプタへのdiffベース部分更新実装)で既に解消済みだったにもかかわらず[対応済み]
  マーカーが付いていなかった陳腐化記載を発見・是正した。文書修正のみでコード変更は
  伴わず、既存テスト1241件・schema検証28件を独立実行で再検証しいずれもパス(回帰なし)。
  次回候補: (1)実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、
  (2)同design.md項目4(blocked_but_billing_owner_notified_at共有に伴う書き込み競合確認)
  が、フェーズ続き493の「store_profile_store/store_settings_storeは単一フィールドのみ
  merge=True書き込みのため構造的にlost updateが発生しない」という確認で実質的に解消
  済みと言えるかの再確認、(3)他venture・アイデア領域の前進。
- (確認・是正不要 2026-12-28 19:57 UTC、フェーズ続き516): 上記次回候補(2)に対応し、
  cancellation-store-firestore-adapter-design.md 5節項目4(`cancellation_store`経由の
  `set_cancellation_state()`と`store_profile_store`側の`set/clear_blocked_but_billing_
  owner_notified_at()`が同一フィールドへほぼ同時に書き込む可能性)を再確認した。
  `cloud_function_subscription_cancelled_webhook.py` 482-484行目で解約確定時に本フィールド
  をメモリ上クリアすることを特定した上で、(i)フェーズ続き493で確認済みの`store_profile_
  store`側が単一フィールドのみ`merge=True`で書き込む設計であること、(ii)フェーズ続き473・
  474で`cancellation_store`側も実際に変更したフィールドのみ`.update()`する diffベースの
  部分更新方式に是正済みであることの2点から、両経路とも無関係フィールドを巻き戻す経路は
  既に解消済みであり、残るのは同一フィールドへの通常のlast-write-wins挙動のみ(他フィールド
  消失なし)と判断し、項目4を是正不要としてdesign.md本文に確認結果を追記した。文書修正のみ
  でコード変更は伴わず、既存テスト1241件・schema検証28件を独立実行で再検証しいずれも
  パス(回帰なし)。これで同design.md 5節の次回候補(1)実アカウント作成待ちを除く項目は
  いずれも解消・クローズ済みとなった。
  次回候補: (1)実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、
  (2)他venture・アイデア領域の前進。
- (是正済み 2027-01-01 00:57 UTC、フェーズ続き527): design.md陳腐化棚卸しの対象を
  store設定系(`stores/{storeId}`本体のフィールド群)に広げ、firestore-data-model.md
  「1. `stores/{storeId}`」節の`businessHours`・`weekdayBusinessHours`という記載が、
  実際のFirestoreフィールド名(`businessHoursRaw`・`weekdayBusinessHoursRaw`、
  business-hours-raw-to-searcher-assembly-design.md 2節の生値書式のまま保存)と
  一致していなかった陳腐化を発見・是正した。`prototype/firestore_store_settings_store.py`・
  `prototype/store_settings_save_flow.py`のフィールド名を根拠に、該当2行を実フィールド名へ
  修正した。他フィールド(slotIntervalMinutes・concurrentCapacity・businessName・
  regionName等)はfirestore_store_settings_store.pyのdocstringが明示する既知の未結線
  (store-settings-save-flow-design.md側のGAS Webhookエントリポイント自体が未実装)であり
  新たな陳腐化ではないため是正対象外とした。文書修正のみでコード変更は伴わず、既存テスト
  1241件・schema検証28件を独立実行で再検証しいずれもパス(回帰なし)。
  次回候補: (1)実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、
  (2)design.md陳腐化棚卸しの対象をconversationSessions(顧客側セッションドキュメント)の
  スキーマ領域にも広げて継続する、(3)他venture・アイデア領域の前進。
- (是正済み 2026-12-30 07:57 UTC、フェーズ続き517): design.md陳腐化棚卸しを本venture自身の
  llm-system-prompt-draft.md・intent-to-flow-mapping.mdに適用し、両ファイルの
  2026-08-23 06:00 UTC追記(change予約変更フロー経由でのメニュー未言及時専用文言は
  「引き続き未対応」「次回以降の課題」とする記載)が、実際には同日2026-08-23 16:00 UTC・
  フェーズ128で`CHANGE_REASK_MENU_MESSAGE`として既に実装済み(menu-unmentioned-vs-
  unregistered-design.md「既知の限界・今回のスコープ外」に解消済み記録あり、
  `prototype/cloud_function_process_event.py`・`prototype/test_cloud_function_process_event.py`
  に実装・テストとも存在を確認)であったにもかかわらず、両ファイル側の記載のみ
  「未対応」のまま陳腐化していたことを発見・是正した(解消済み注記を追記)。文書修正のみで
  コード変更は伴わず、既存テスト1241件(`python3 -I -m unittest discover -s prototype
  -p "test_*.py"`)・schema検証28件(`python3 -I schema/validate_test_cases.py`)いずれも
  パス(回帰なし)。実GCP/Firestore/Stripe/LINE API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。
  次回候補: (1)実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、
  (2)他venture・アイデア領域の前進。
- (是正済み 2027-01-01 07:57 UTC、フェーズ続き528): design.md陳腐化棚卸しの対象を
  conversationSessions(`stores/{storeId}/conversations/{sessionId}`)の
  processorCacheスキーマ領域に広げ、firestore-data-model.md 3節の`processorCache`
  サブフィールド一覧(candidates/heldLabel/searchContext/pendingNewBookingContextの
  4件のみ記載)から、candidate-selection-details-suspension-recheck-design.md
  (フェーズ続き277)で追加済みの5番目のサブフィールド`changeContext`が完全に抜け落ちて
  いた記載漏れを発見・是正した。`prototype/cloud_function_process_event.py`の
  `_export_processor_cache_for_user()`/`_import_processor_cache_for_user()`
  (787-841行目)の実装を根拠とし、文書修正のみでコード変更は伴わない。既存テスト1241件・
  schema検証28件を独立実行で再検証しいずれもパス(回帰なし)。
  次回候補: (1)実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、
  (2)design.md陳腐化棚卸しの対象をnotificationLogEntries等の残りのスキーマ領域にも
  広げて継続する、(3)他venture・アイデア領域の前進。
- (確認・是正不要 2027-01-01 14:57 UTC、フェーズ続き529): 上記次回候補(2)に対応し、
  design.md陳腐化棚卸しの対象をfirestore-data-model.md 4節`notificationLogEntries`
  スキーマ領域に広げて点検した。同節が定義するフィールド(date/sessionId/topic/category/
  escalationReason/resolved/createdAt)と、現行の集計ロジック`engine.py`
  `NotificationLogAggregator.record()`を突き合わせた結果、(i)`record()`の引数名は
  `user_id`だが、これはchannel-agnostic-session-id.md「セッションIDの生存期間・
  タイムアウト定義」節で確認済みの設計方針(現行MVPはLINE単独提供のためuserId固定、
  永続化時の汎用フィールド名`sessionId`にLINEのuserIdをそのまま値として入れる想定)と
  整合しており陳腐化ではないこと、(ii)`category:"auto_handled_faq"`(resolved:true、
  `faq_segments[].resolved:true`由来)がdedup(`notificationLogUniqueTopics`書き込み)
  対象外である設計と、`record()`が`auto_handled_faq_count`を無条件加算する実装が
  一致していること、(iii)`category:"unimplemented_feature"`/`"consultation"`/
  `"system_event"`各分岐で`resolved`値はスキーマ上`null`が入る想定であり、これらの
  カテゴリが`resolved`を持つFAQセグメントとは別経路(`output.get("escalation_reason")`/
  `intent`判定)で加算されている実装とも矛盾しないこと、の3点を確認し、是正不要と
  判断した。コード変更は伴わず、既存テスト1241件(`python3 -I -m unittest discover
  -s prototype -p "test_*.py"`)・schema検証28件(`python3 -I schema/validate_test_cases.py`)
  を独立実行で再検証しいずれもパス(回帰なし)。実GCP/Firestore/Stripe/LINE API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。
  次回候補: (1)実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、
  (2)design.md陳腐化棚卸しの対象を`notificationLogUniqueTopics`コレクション自体の
  TTL・削除方針(棚卸し未実施)に広げて継続する、(3)他venture・アイデア領域の前進。
- (確認・是正不要 2027-01-02 14:57 UTC、フェーズ続き530): 上記次回候補(2)に対応し、
  `notificationLogUniqueTopics`コレクションのTTL・削除方針の棚卸しを実施した。
  data-retention-policy.md 48-50行目の保存期間表を確認した結果、`notificationLogEntries`
  (生ログ)・`notificationLogUniqueTopics`(ユニーク化補助データ)はいずれも**6か月**で
  揃えて削除する方針が既に明記されており、「棚卸し未実施」としていた前回の認識は、
  firestore-data-model.md側(4節)にTTL記載が無いことと混同していたもので、実際には
  別文書(data-retention-policy.md)側で既に方針策定済みであったと判明した。さらに
  同文書102-141行目の削除実行方式(MVPでは専用の削除バッチジョブを実装せず、
  削除候補の洗い出しのみ低頻度バッチ化し、実削除はオーナーとの個別対話判断に委ねる
  運用とする方針)とも矛盾がないことを確認し、是正対象なしと判断した。文書修正・
  コード変更いずれも伴わず、既存テスト1241件(`python3 -I -m unittest discover
  -s prototype -p "test_*.py"`)・schema検証28件(`python3 -I schema/validate_test_cases.py`)
  を独立実行で再検証しいずれもパス(回帰なし)。実GCP/Firestore/Stripe/LINE API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。
  次回候補: (1)実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、
  (2)firestore-data-model.md 4節に`notificationLogEntries`・`notificationLogUniqueTopics`
  双方へdata-retention-policy.md側のTTL方針への参照リンクを追記し、今回のような
  文書間の認識齟齬の再発を防ぐ小さな改善を検討する、(3)他venture・アイデア領域の前進。
