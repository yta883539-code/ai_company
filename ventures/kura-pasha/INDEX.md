# ドキュメント索引(フェーズ時点のスナップショット)

本venture配下のMarkdown設計文書が90件超に達し、新規ファイル名だけでは全体像を
把握しにくくなったため、テーマ別に索引を作成した。新しいトピックに着手する前に、
まず本ファイルで既存文書の有無を確認し、重複する設計の再生産を避けること。
個々の文書の最新状況は各ファイル自身とREADME.mdのフェーズログを参照する
(本索引はファイル一覧の整理のみを目的とし、内容の要約・ステータス追跡は行わない)。

## 事業・市場
- market-research.md / mvp-flow-draft.md / pricing-plan.md
- unit-economics-estimate.md / support-cost-estimate.md / support-cost-selfservice-reduction.md
- billing-budget-cap-safeguard-design.md
- cross-venture-support-cost-comparison.md / cross-venture-support-selfservice-reduction-comparison.md
- cross-venture-discover-compatibility-review.md
- candidate-longlist-draft.md / candidate-readiness-summary.md
- interview-candidate-selection-criteria.md / interview-rehearsal-script.md / customer-interview-design.md

## LLM・チャットボット
- cross-venture-third-party-leak-check-survey.md(フェーズ続き389。
  post_generation_checksによる第三者名漏れチェックの横展開要否をventure横断で確認。
  line-reservation-aiのみ未保有だが構造化JSON出力方式でリスク自体が存在しないことを
  確認しクローズ)
- llm-system-prompt-draft.md / llm-api-cost-estimate.md / prompt-caching-design.md
- cross-venture-llm-cost-estimate-staleness-survey.md(他6venture側llm-api-cost-
  estimate.mdのモデル世代陳腐化棚卸し。フェーズ続き369で発見、フェーズ続き384で
  全6venture是正完了・サーベイ自体の記載更新も含め完全クローズ)
- llm-quality-verification-plan.md / llm-quality-verification-results-template.md
- output-samples-validation.md / content-generation-time-estimate.md
- chatbot-first-response-feasibility.md / chatbot-intent-classification-design.md
- chatbot-intent-classification-llm-prompt-draft.md / chatbot-intent-classification-wiring-design.md
- intent-classification-failure-observability-design.md / message-context-selection-design.md
- character-limit-fallback-design.md / first-generation-self-check-notification-design.md

## 課金・Stripe
- checkout-initiation-flow-design.md / stripe-webhook-checkout-completed-design.md
- stripe-webhook-tolerance-seconds-cross-venture-survey.md
- stripe-event-idempotency-design.md / stripe-event-id-store-firestore-adapter-design.md
- checkout-session-completed-plan-event-order-guard-design.md
- subscription-billing-data-model-design.md / subscription-plan-sync-design.md
- subscription-status-event-order-guard-design.md / subscription-updated-event-order-guard-design.md
- subscription-updated-event-order-guard-cross-venture-survey.md(フェーズ続き376。
  course-set-pasha・line-reservation-aiは既に同種ガード対応済みと確認。aircon-pashaは
  当初調査でガード未導入と誤判定したが、event-komiguai-pashaフェーズ202〈2026-12-19
  00:57 UTC〉でstripe_dispatch.py側〈呼び出し元、フェーズ286〉に既に実装済みだったことが
  判明し訂正済み。3venture全て対応済みでクローズ)
- subscription-canceled-webhook-design.md / subscription-canceled-immediate-block-design.md
- subscription-cancellation-flow-design.md / subscription-cancellation-notification-design.md
- subscription-cancellation-scheduled-notification-design.md
- payment-failure-dunning-design.md / payment-failure-reminder-scheduler-design.md
- payment-failure-state-clear-on-subscription-deleted-design.md
- payment-suspension-owner-notification-design.md
- blocked-but-billing-detection-design.md / blocked-but-billing-owner-notification-design.md
- downgrade-excess-member-handling-design.md / member-retention-notice-design.md
- trial-end-condition-design.md / trial-end-notification-design.md
- portal-session-provider-design.md / unfollow-billing-faq.md / line-price-revision-2026-check.md

## LINE連携・会員/職人まわり
- craftsman-account-linking-design.md / linking-code-store-firestore-adapter-design.md
- invite-code-store-firestore-adapter-design.md
- line-webhook-event-id-idempotency-design.md / line-webhook-event-id-store-firestore-adapter-design.md
- contractor-transfer-design.md / contractor-transfer-confirmation-detection-design.md
- contractor-transfer-expired-notice-design.md / contractor-transfer-non-contractor-message-design.md
- closure-period-input-flow-design.md(フェーズ続き417。職人が休業期間を自由文で伝える
  入力フローの設計。contractor-transfer方式〈自由文+LLM抽出+2段階確認〉を踏襲する方針。
  詳細は上記new-year-closure-notice-design.mdのフェーズ417追記欄を参照)
- requester-personal-info-inclusion-handling-design.md
- usage-counter-workshop-key-design.md / firestore-usage-counter-provider-adapter-design.md
- limit-approaching-notification-design.md
- workshop-name-owner-notification-display-design.md / workshop-store-firestore-adapter-design.md
- craftsman-profile-collection-design.md(屋号・連絡先メール・想定利用形態をLINEトーク上の
  追加質問応答3問で収集する設計決定。フェーズ続き316。`WorkshopStoreProtocol`実装は
  フェーズ続き317、Webhookハンドラ〈process_memo_event()〉への分岐配線はフェーズ続き318、
  屋号を尋ねる質問文言〈LINKING_SUCCESS_MESSAGE〉の設計・実装間の食い違い是正はフェーズ
  続き319で実装済み。ステップ1・2のモックスクリプトはフェーズ続き320で
  `step1-2-linking-and-profile-collection-mock-script.md`として対応済み)
- deletion-candidate-final-confirmation-design.md / deletion-candidate-query-consolidation-decision.md
- deletion-candidate-query-consolidation-horizontal-survey.md
- stripe-cancellation-deletion-candidate-trigger-design.md
- member-user-profile-deletion-candidate-design.md(フェーズ続き341。workshop単位の
  上記deletion_candidate.pyと対になる、余剰メンバー解除〈downgrade-excess-member-
  handling-design.md〉で除外されたuser_profile単位の削除候補化。`unlink()`への
  `unlinked_at`記録・`member_user_profile_deletion_candidate.list_member_deletion_
  candidates()`を実コード化。フェーズ続き342で日次バッチへの配線
  〈member_deletion_candidate_final_confirmation.py、daily_scheduler.py〉も完了)

## インフラ・運用
- tech-stack.md / firebase.json / firestore.rules / firestore.indexes.json
- firestore-security-rules-draft.md / firestore-security-rules-emulator-verification.md
- firestore-composite-index-plan.md / firestore-provider-adapter-design.md
- runtime-dependency-switching-design.md / daily-scheduler-design.md
- cloud-monitoring-alert-policy-design.md / api-call-failure-handling.md
- data-retention-policy.md / vendor-breach-key-rotation-runbook.md
- deployment-runbook.md / launch-readiness-checklist.md / ci-setup.md
- cross-venture-enqueue-fallback-applicability-review.md(forklift-pasha・
  event-komiguai-pasha・oshien-pashaの3ventureはCloud Tasks非同期キュー構成を
  そもそも採用していないため、enqueue-fallback-owner-notification-design.md・
  cloud-monitoring-alert-policy-design.md 5節のパターンはいずれも「該当なし」
  と結論。フェーズ続き305・306の次回候補(2)をクローズ)
- webhook-sync-reply-timeout-root-cause-review.md(本venture単独の経路構造確認・
  根本対策費用対効果検討、course-set-pashaフェーズ369の個別確認版)
- cross-venture-exception-handling-audit-aircon-pasha.md(フェーズ405。フェーズ401
  〈本venture`process_memo_event()`の`SubscriptionCanceledError`等3例外未捕捉
  欠落の是正〉と同型の欠落がaircon-pashaに無いかを点検。aircon-pashaは例外ではなく
  真偽値ヘルパー関数による判定方式のため該当コードパス自体が存在せず、是正不要と結論。
  残る2venture〈line-reservation-ai・event-komiguai-pasha〉は次回以降に継続)
- cross-venture-exception-handling-audit-event-komiguai-pasha.md(フェーズ406。
  フェーズ401・405の点検を継続し、event-komiguai-pashaを対象に実施。単発購入モデルの
  ため`SubscriptionCanceledError`等に相当する概念自体が存在せず、固有例外階層
  `GenerationError`/`DraftEventMemoMissingError`もリトライループ直下で確実に捕捉
  される設計のため同型の欠落なしと結論。残る1venture〈line-reservation-ai〉は次回
  以降に継続)
- webhook-async-two-function-design.md(process_message_event()のWebhook即時ACK・
  Cloud Tasks非同期処理・Push API応答への2関数構成翻案設計、上記review次回候補への対応。
  Function B(`process_message_event_async()`・`PushBackedReplyClient`)はフェーズ続き300で、
  `dispatch_webhook_events()`への振り分け前処理〈残課題(2)、`is_sync_kura_message_event()`・
  `TaskQueueClient`/`InMemoryTaskQueueClient`/`make_kura_message_task_name()`〉はフェーズ
  続き302で`prototype/cloud_function_webhook.py`へ実装済み。実デプロイ(Cloud Tasksキュー・
  Function Bの結線)のみ未着手)
- enqueue-fallback-owner-notification-design.md(course-set-pasha/aircon-pasha版の横展開。
  Cloud Tasksへのenqueue失敗時に同期フォールバックした件数をオーナーへdigest通知する設計。
  併せて`receive_webhook()`が`task_queue_client`を`dispatch_webhook_events()`へ橋渡しして
  いなかったギャップも本フェーズで解消)
- schema/ (output.schema.json, validate_test_cases.py) / prototype/ (InMemoryスタブ実装・テスト)
- emulator-test/
- firestore-adapter-wiring-isolated-module-audit.md(フェーズ続き391。line-reservation-ai・
  course-set-pasha由来の「孤立モジュール」機械的監査をFirestoreアダプタ7件に適用。
  いずれも`get_runtime_dependencies()`の単一スイッチ設計上は是正不要と判断、承認後の
  配線チェックリストを記録)
- push-delivery-quick-reply-cta-text-mismatch-design.md(フェーズ続き392〜393。
  `PushBackedReplyClient`のquick_reply読み捨てにより、トライアル終了通知本文の
  「下のボタンから」表記が実在しないボタンを指す不整合になる実害を発見・文書化〈392〉。
  フェーズ続き393で是正済み: `ReplyClient.supports_quick_reply`を新設し、
  `format_trial_end_notification_message()`・`TRIAL_PERIOD_OVER_NOTICE`双方を
  ボタン添付可否で文面出し分け。daily_scheduler.send_trial_end_reports()経由では
  100%の頻度で発生する確定的バグだったことも判明。新規テスト1件追加、既存380件・
  schema検証32件パス。※フェーズ397で判明: この「380件」はdiscover収集対象外の
  script形式ファイルへの追加分を誤って加算したもので、discover実測値は一貫して379件
  〈回帰ではなく記録上の計算ミス、詳細はrun_all_tests.pyのdocstring・README.md
  フェーズ397参照〉)
- cross-venture-quick-reply-cta-text-mismatch-survey.md(フェーズ続き394。上記バグの
  他6venture横展開調査。aircon-pashaはFlex Message化済みで構造的に非該当、
  course-set-pashaはquick_reply概念自体が無く非該当、残り4ventureは「ボタンから」の
  用例がWebフォーム/LPのHTMLボタンでLINE quick_replyと無関係と確認し、いずれも
  非該当としてクローズ)
- [フェーズ400で根本対応済み] 上記フェーズ続き393の応急対応(文面出し分け)は、
  `LinePushClient.send_message()`にquick_reply対応を追加したことで`PushBackedReplyClient.
  supports_quick_reply`が`True`に戻り、通常は発動しなくなった(分岐ロジック自体は他実装の
  ために温存)。詳細はsubscription_cancellation_notification.py・cloud_function_webhook.py・
  README.mdフェーズ400参照。

## 顧客向け文面・法務
- landing-page-wireframe.md / landing-page-copy-draft.md / landing-page/
- initial-contact-message-draft.md / onboarding-guide.md
- step3-trial-generation-mock-script.md(onboarding-guide.md手順3の試験生成を題材にした
  トーク画面モックスクリプト。aircon-pashaフェーズ393版の横展開)
- step1-2-linking-and-profile-collection-mock-script.md / step4-production-usage-mock-
  script.md(フェーズ続き320)
- step2-invite-code-join-mock-script.md(複数職人プラン・招待コード参加のオンボーディング
  モックスクリプト。フェーズ続き321)
- step1-2-free-text-variations-mock-script.md(連絡先メール実入力・利用形態自由記述の
  バリエーション。フェーズ続き322)
- step4-non-happy-path-mock-script.md(insufficient_input・out_of_scopeの正常系以外の
  ケースのモックスクリプト化。フェーズ続き328)
- step4-multi-craftsman-member-usage-mock-script.md(複数職人プランの非契約者メンバーが
  自分のLINEアカウントから直接メモを送信するケースのモックスクリプト化。フェーズ続き329)
- step4-cancellation-downgrade-mock-script.md(解約・ダウングレード意図検知時〈C1/C2/C3〉の
  トーク画面モックスクリプト化。フェーズ続き330)
- third-party-name-leak-mock-script.md(厳守事項9〈第三者個人情報の取り扱い〉の違反
  検出/一般化成功の2ケースを、test_post_generation_checks.pyの既存フィクスチャから
  トーク画面モックスクリプト化。フェーズ続き387)
- third-party-name-leak-violation-handling-audit.md(third-party-name-leak-mock-
  script.mdが申し送った「違反検出後の再生成・注意喚起フローのUI/UX設計」は、
  validate_llm_output()配下の既存汎用リトライ+フォールバックフロー〈フェーズ続き382で
  配線済み〉で既に実現済みであり独立設計は不要だったと確認。フェーズ続き388)
- owner-faq-routing-design.md / owner-operation-self-service-faq.md
- tone-and-manner-guideline.md / legal-notices-draft.md
- cross-venture-tone-manner-guideline-audit-aircon-pasha.md(フェーズ408。フェーズ402
  次回候補(3)の横並び点検をaircon-pasha向けに実施。生成ブロック中の即時返信3件
  〈GENERATION_PAUSED_MESSAGE等〉がaircon-pasha自身のtone-and-manner-guideline.md
  表から漏れていたことを発見し是正。course-set-pasha・line-reservation-aiは次回以降に継続)
- cross-venture-tone-manner-guideline-audit-course-set-pasha.md(フェーズ409。フェーズ402
  次回候補(3)の横並び点検をcourse-set-pasha向けに実施。生成ブロック中の即時返信1件
  〈SUBSCRIPTION_CANCELED_MESSAGE〉がcourse-set-pasha自身のtone-and-manner-guideline.md
  表から漏れていたことを発見し是正。対象3venture〈aircon-pasha・line-reservation-ai・
  course-set-pasha〉の点検が完了しクローズ)
- new-year-closure-notice-design.md(フェーズ410。line-reservation-ai/new-year-
  holiday-hours-announcement-design.mdの考え方を踏まえ、本venture未着手だった年末年始
  休業に伴う既存受注先向け納期再案内・休業中の新規問い合わせへの返信文面を設計。
  ドキュメント新規作成のみでコード変更は無く、次フェーズ以降で実装反映を判断する)
  → フェーズ411でllm-system-prompt-draft.mdへ出力4(休業案内下書き、既存受注先向け/
  新規問い合わせ付記の2パターン)として方針を反映し、tone-and-manner-guideline.mdの
  用途別文言一覧表にも2行追加した。プロンプト草案・ガイドライン文書への方針明記のみで、
  `status`enum拡張やschema/output.schema.jsonへの実装・prototype/配下のコード変更は
  伴わない(実装着手は出力4の実装自体が決まった次フェーズ以降の課題)。
  → フェーズ412で実際にschema/output.schema.jsonへ反映しようとした結果、(a)既存受注先
  向け一斉案内(職人側の管理操作、line-reservation-aiの休業アナウンス生成ボタンと同系統
  のため本venture共通スキーマには含めず別スキーマで切り出す方針)と(b)新規問い合わせ
  文末付記(status=generatedのまま補助フィールド`closure_notice_suffix`想定で追加する
  方針)の構造的差異を整理・確定した(設計判断のみ、スキーマ・コードの実反映は次フェーズ
  以降)。
  → フェーズ413で(b)を実際にschema/output.schema.jsonへ反映した。`closure_notice_suffix`
  (型`["string","null"]`、third_party_namesと同様requiredには含めないトップレベル補助
  フィールド)を追加し、validate_test_cases.pyにstatus=generated以外で非nullなら違反と
  する片方向チェック・新規ポジティブケース1件・ネガティブケース1件を追加した(schema検証
  32件→33件、テストケース23→24件、いずれもパス)。既存テスト379件も再実行し回帰なしを
  確認した。(a)の別スキーマ切り出し、および休業期間データ自体の永続化先設計は未着手の
  まま次フェーズ以降の課題として残る。
  → フェーズ414でllm-system-prompt-draft.mdの出力4節が、フェーズ412・413の決定
  (「(a)(b)を単一closure_notice〈variant〉に統合せず分離、(b)はclosure_notice_suffix
  として実装済み」)を反映できておらずフェーズ411時点の古い想定のままだった記載漏れを
  発見・是正した。プロンプト草案ドキュメントの記載修正のみでschema/output.schema.json・
  `prototype/`配下のコードは変更していない。既存テスト379件・schema/validate_test_cases.py
  (現在34件、いずれもパス)を再実行し回帰なしを確認した。(a)の別スキーマ切り出し・
  休業期間データの永続化先設計は引き続き次フェーズ以降の課題。
  → フェーズ415で残課題のうち「休業期間データ自体の永続化先設計」を実コード化した。
  `usage_counter_workshop.py`に`ClosurePeriod`データクラス(`start_date`/`end_date`)・
  `WorkshopStoreProtocol`への`get_closure_period`/`set_closure_period`/
  `clear_closure_period`の3メソッド宣言・`InMemoryWorkshopStore`実装・純粋関数
  `is_within_closure_period(closure, today)`(境界日を含む判定、closure未設定時は常に
  False)を追加し、`firestore_workshop_adapter.py`にも`pending_contractor_transfer`系
  グループ(7節)と同型のFirestoreアダプタ実装(`closure_period`map型フィールド、
  `WorkshopStoreProtocol`対象を全8→全9グループに拡張)を追加した。テストは
  `test_usage_counter_workshop.py`(script形式)に4件、`test_firestore_workshop_adapter.py`
  (TestCase形式)に6件追加(discover集計379→385件)。(a)既存受注先向け一斉案内用の
  別スキーマ切り出し、および`closure_notice_suffix`生成時に本`is_within_closure_period()`
  を実際に呼び出すメッセージ処理側の配線(`cloud_function_process_event.py`等)は未着手の
  まま次フェーズ以降の課題として残る。実Firestore接続自体は引き続きオーナー承認待ち。
  → フェーズ416で上記の配線を実コード化した。本venture側のエントリーポイントは
  `cloud_function_process_event.py`ではなく`cloud_function_webhook.process_memo_event()`
  であるため、`usage_counter_workshop.py`に(a)(b)(c)の`MessageContext.kind`とは別レイヤーの
  新定数`MESSAGE_CONTEXT_CLOSURE_PERIOD_ACTIVE`を追加し、`process_memo_event()`の(d)
  `generation_request`経路で`get_closure_period()`・`is_within_closure_period()`を
  呼び出して休業期間中のみ`{"kind": ..., "closure_end_date": ...}`をLLM呼び出しの
  context引数へ渡すよう配線した(休業期間外・未設定時は従来通りcontext=Noneのまま)。
  新規テスト3件(test_cloud_function_webhook.py、script形式)を追加し、discover集計385件
  (増減なし)・run_all_tests.py 29ファイル全件・schema検証34件いずれもパス(回帰なし)。
  (a)の別スキーマ切り出し、職人が休業期間を入力する操作自体の設計、`clear_closure_period()`
  の自動クリア配線は未着手のまま次フェーズ以降の課題として残る。
  → フェーズ417で「職人が休業期間を入力する操作自体の設計」に着手し、
  closure-period-input-flow-design.mdを新設した。固定3問シーケンス方式
  (craftsman-profile-collection-design.md)ではなく、contractor-transfer方式
  (自由文+LLMによる日付抽出+2段階確認、`pending_contractor_transfer`と同型の状態保持)
  を踏襲する方針を決定し、status enumへの追加候補5状態
  (`closure_period_registration_selection`/`_unclear`/`_confirmed`/`_cancelled`/
  `_reconfirm_unclear`)・`pending_closure_period_registration`フィールド・既存
  `closure_period`上書き時の確認文言分岐を設計した。設計決定のみでschema/output.schema.json・
  `prototype/`配下のコード変更は伴わない(実コード化・llm-system-prompt-draft.mdへの反映は
  次フェーズ以降の課題)。`clear_closure_period()`の自動クリア配線・休業の後からの解除操作は
  引き続き別課題として持ち越す。
  → フェーズ418でschema改訂に着手し、schema/output.schema.jsonの`status` enumへ
  フェーズ417設計の5状態を実際に追加した(既存19状態+5=24状態)。`closure_period_notice`
  (contractor_transfer_noticeと同じ設計思想、start_date/end_dateを保持)・
  `closure_period_confirmation`(contractor_transfer_confirmationと同じ設計思想)の
  2フィールドを新設し、third_party_names/closure_notice_suffixの前例に倣いrequiredには
  含めなかった(既存34フィクスチャの改訂を不要にするため)。validate_test_cases.pyに
  対応する非null制約・kind一致検証を追加し、新規フィクスチャ6件(正常系5+ネガティブ1)を
  追加(schema検証34件→40件)。`pending_closure_period_registration`の状態保持実装・
  `usage_counter_workshop.py`・`firestore_workshop_adapter.py`・Webhookハンドラへの実配線は
  引き続き次フェーズ以降の課題として残る。
  → フェーズ419で`pending_closure_period_registration`の状態保持を実コード化した。
  `PendingClosurePeriodRegistration`データクラス(`start_date`/`end_date`のみ、
  design.md3節・5節の方針により`expires_at`は持たない)・`WorkshopStoreProtocol`への
  get/set/clearの3メソッドを追加し、`InMemoryWorkshopStore`・`FirestoreWorkshopStore`
  (merge=True方針、`pending_contractor_transfer`・`closure_period`と同型)の双方に
  実装、テスト8関数・メソッド(`test_usage_counter_workshop.py`2件、
  `test_firestore_workshop_adapter.py`6件)を新設した。既存テスト385件+新規6件・
  run_all_tests.py 29ファイル全件(391件)・schema検証40件いずれもパス(回帰なし)。
  Webhookハンドラ(`cloud_function_webhook.py`)への分岐配線は次フェーズ以降の課題として
  残る。
  → フェーズ420で`format_reply_text()`への`closure_period_registration`系2分岐(応答文
  組み立てのみ)を配線し、`apply_closure_period_registration`/`cancel_pending_closure_
  period_registration`の2関数を新設したが、pendingを書き込む側(`closure_period_
  registration_selection`検知時のWebhookハンドラ分岐)は未着手のまま残っていた。
  フェーズ422でこの残課題を是正: `usage_counter_workshop.py`に`start_pending_closure_
  period_registration()`(`start_pending_contractor_transfer`と同型)を新設し、
  `cloud_function_webhook.py`のprocess_memo_event()内に`closure_period_registration_
  selection`検知時の新規elif分岐を追加してこれを呼び出すようにした。これにより
  `pending_closure_period_registration`が初めて実際に書き込まれるようになったが、
  確認応答(「はい」「いいえ」)受信後に`apply_closure_period_registration`/
  `cancel_pending_closure_period_registration`を呼び出す確認文脈への遷移処理
  (contractor_transfer側の`_process_contractor_transfer_confirmation()`に相当する
  処理関数・文脈注入)はまだ存在せず、次フェーズ以降の課題として残る。テスト1関数
  (check()3件)を新設。既存テスト391件(変更なし)・run_all_tests.py 29ファイル全件・
  schema検証40件いずれもパス(回帰なし)。
  → フェーズ423でこの残課題も是正: `is_closure_period_registration_confirmation_
  context()`(expires_atを持たない設計のため期限判定なし)・`MESSAGE_CONTEXT_CLOSURE_
  PERIOD_REGISTRATION_CONFIRMATION`・`select_message_context()`(b2)分岐・
  `_process_closure_period_registration_confirmation()`を新設し、確認応答受信後の
  `apply_closure_period_registration`/`cancel_pending_closure_period_registration`
  呼び出しを実配線した。これにより本venture作成時から未着手だった休業期間登録フロー
  全体が実際に到達可能になった。テスト10関数(usage_counter_workshop側6・
  cloud_function_webhook側4)を新設。run_all_tests.py 29ファイル全件・schema検証40件
  いずれもパス(回帰なし)。
  ※フェーズ423記載の「既存テスト963件」は誤記(フェーズ425で発見・是正。詳細は
  README.mdフェーズ425参照。discover集計の正しい値は391件のまま変更なし)。
  → フェーズ424で4節「次回候補」最後の項目だった上書き確認文言を確定した。既存
  `closure_period`が未設定/設定済みの2パターンで`closure_period_notice.body`の
  生成基準を文書化(設定済みの場合は既存期間→新期間の順で明示)。LLM入力コンテキストへの
  `closure_period`現在値注入・schema説明文への反映は、llm-system-prompt-draft.md反映時に
  あわせて行う次フェーズ以降の課題として残した。文書修正のみ、コード変更なし。
  → フェーズ426でllm-system-prompt-draft.mdへの反映に着手した。休業期間登録意図の初回
  検知を厳守事項7d(7a〜7cと同型)として新設、年未指定の日付(「12/29〜1/5」等)を年
  またぎと解釈する補完ルールを確定(適用には受信日の年が必要なため、新規`reference_date`
  コンテキストをLINE Webhookの既存タイムスタンプから渡す方針を追加決定)、確認応答受信
  時のプロンプト文脈(b2)を新設し上書き時の完了報告文言(既存期間→新期間の語順)を確定した。
  schema反映・`reference_date`の実配線・(a)(b)(c)節前文の「7a〜7c」→「7a〜7d」更新は
  次フェーズ以降の課題として残る。文書修正のみ、コード変更なし。既存テスト391件・
  run_all_tests.py 29ファイル全件・schema検証40件いずれもパス(回帰なし)。
  → フェーズ427で(a)(b)(c)節前文の「7a〜7c」→「7a〜7d」更新(計3箇所)を実施した。
  → フェーズ428で`reference_date`の実配線を実施した。`_reference_date_from_event()`
  (LINE Webhookの`event["timestamp"]`をUTC日付のISO 8601文字列へ変換)を新設し、
  `LlmCallClient.generate()`・4つの文脈別ヘルパー・`process_memo_event()`本体の
  全呼び出し経路へ「生成呼び出し共通コンテキスト」として配線した。`reference_date`の
  値を用いた年補完ルールの実際のプロンプト文言反映・schema反映は引き続き次フェーズ
  以降の課題として残る。テスト5件新設。既存テスト391件・run_all_tests.py 29ファイル
  全件(572件)・schema検証40件いずれもパス(回帰なし)。
  → フェーズ429でschema/output.schema.jsonの`closure_period_notice.body`フィールド
  説明文への反映を実施した。closure-period-input-flow-design.md4節(フェーズ424)で
  確定済みの、既存`closure_period`の有無による確認文言の2パターン分岐基準(未設定時は
  そのまま登録確認、設定済み時は既存期間→新期間の語順で上書きを明示)をフィールド
  説明文に追記し、design.md4節・llm-system-prompt-draft.mdの「次の課題」リストの
  該当項目をクローズした。LLM入力コンテキストへの既存`closure_period`現在値注入の
  実配線、およびreference_dateを用いた年補完ルールの実際のプロンプト文言反映は引き続き
  次フェーズ以降の課題として残る。文書修正のみ、コード変更なし。既存テスト391件・
  run_all_tests.py 29ファイル全件(572件)・schema検証40件いずれもパス(回帰なし)。
  → フェーズ430でllm-system-prompt-draft.mdに2a節を新設し、reference_dateを用いた
  年補完ルールの実際のプロンプト文言(7d(i)に続く指示文)を反映した。残る課題は
  LLM入力コンテキストへの既存`closure_period`現在値注入のみ。文書修正のみ、
  コード変更なし。既存テスト391件・run_all_tests.py 29ファイル全件・schema検証40件
  いずれもパス(回帰なし)。
  → フェーズ431で既存`closure_period`現在値のLLM入力コンテキストへの実配線を実施した。
  `LlmCallClient.generate()`へ`existing_closure_period_start_date`/
  `existing_closure_period_end_date`を新設し、(d)generation_request経路でのみ
  `workshop_store.get_closure_period()`の戻り値から算出して常時渡すよう配線、
  llm-system-prompt-draft.md 1a節へ4節の確認依頼文言2パターンを実際のプロンプト
  指示文として反映した。あわせて、test_cloud_function_webhook.pyの`if __name__`
  呼び出しブロックに本フェーズまで一度も実行されていなかった既存テスト3件
  (closure_period_active文脈注入関連)の呼び出し漏れを新規発見・是正した(`unittest.
  TestCase`ベースではなく明示的な関数呼び出し列挙方式のため、呼び出し漏れがあっても
  検出されずに「既存テストいずれもパス」と記録され続けていた)。新規発見の別課題として、
  (b2)確認応答検知側の`context`辞書(`candidate_start_date`等)がまだ未配線のまま
  残っていることが判明し、次フェーズ以降の課題とした。新規テスト2件(+呼び出し漏れ
  是正3件)を含め既存テスト391件・run_all_tests.py 29ファイル全件(585件)・
  schema検証40件いずれもパス(回帰なし)。

## 既知の運営課題
- 実GCPプロジェクト・Firestore・Stripeアカウント・LINE公式アカウントの作成が未承認で
  止まっており(pending-approval.md 2026-08-xx以降の記録、2026-11-08 08:00 UTCの
  運営方針確認依頼を参照)、設計・InMemoryスタブ実装の蓄積が実サービス稼働に
  直結していない状態が続いている。
- (フェーズ続き390でクローズ)payment_failure_notification.py・daily_scheduler.pyに
  「PortalLinkProvider相当が未実装のため」という、フェーズ129(StripePortalLinkProvider
  実装)以前の記述が残っていた陳腐化を是正済み。実際に未実装のまま残るのは
  session_creator(実Stripe Billing Portal API呼び出し、実Stripe接続待ち)のみ。
