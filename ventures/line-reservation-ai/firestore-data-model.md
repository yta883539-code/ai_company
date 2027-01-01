# Firestoreデータモデル設計

hosting-platform-selection.md でホスティング基盤の第一候補として選定した
GCP Cloud Functions (Python) + Firestore を前提に、prototype/engine.py の各クラス
(BookingSlotManager / ConversationFlowStateMachine / NotificationLogAggregator /
EscalationConsolidator)が現在オンメモリの `dict` で保持している状態を、
Firestoreのコレクション/ドキュメントとしてどう分割するかを設計する。
実際のGCPプロジェクト作成・Firestore有効化(アカウント作成に該当)は着手時に
別途オーナー承認が必要なため、本設計は机上のスキーマ整理のみに留める。

## 設計方針

- engine.py の各クラスが持つメソッド(hold/confirm/release、present_candidates/
  select_slot 等)のシグネチャ・戻り値の型はそのまま維持し、内部の保持先だけを
  `dict` → Firestore ドキュメントの読み書きに差し替えられる形を目指す
  (呼び出し側であるLLM出力ハンドラのコードを変えずに済むようにするため)。
- 店舗(オーナー)ごとにデータを分離する必要があるため、全コレンクションで
  `storeId` をドキュメントIDまたはパスの先頭に含める(将来のマルチテナント対応)。
- channel-agnostic-session-id.md の方針(userId不在チャネルはセッションID代替)に
  合わせ、顧客を指す識別子は全コレクションで `sessionId`(LINEの場合は現状の
  userIdをそのまま使う)という共通名で統一する。

## コレクション構成

### 1. `stores/{storeId}`
店舗単位の設定ドキュメント。owner-settings-wireframe.md の「営業情報設定ページ」
に対応する。
```
{
  businessHoursRaw: "09:00-12:00,15:00-19:00", // business-hours-raw-to-searcher-assembly-design.md
                                     // 2節で確定した生値書式(カンマ区切りで複数区間対応、
                                     // business-hours-lunch-break.mdの昼休憩対応はこの生値を
                                     // AvailabilitySearcher構築時に構造化してから反映される)。
                                     // 本フィールド名は実装当初(store-settings-save-flow-
                                     // design.md)から`businessHoursRaw`(文字列)であり、
                                     // 構造化後の`list[tuple[int,int]]`は保存しない。
                                     // 旧記載`businessHours`(構造化配列)は実際のFirestore
                                     // フィールド名と一致しない陳腐化だったため本フェーズで是正。
  weekdayBusinessHoursRaw: {"5": "10:00-15:00", "6": "定休日"}, // weekday-specific-business-hours.md
                                     // (曜日は0=月〜6=日)の生値版。firestore_store_settings_
                                     // store.pyではFirestoreのmap型キー制約によりキーを文字列化
                                     // して保存し、読み出し時にint(key)へ戻す(同ファイル
                                     // docstring参照)。旧記載`weekdayBusinessHours`(構造化
                                     // map)も実際のフィールド名と一致しない陳腐化だったため
                                     // 本フェーズで是正。
  closedWeekdays: [0],                                          // availability-closed-weekday-support.md
  messageTone: "standard",                                      // message-tone-variants.md: formal|standard|casual
  faqInfo: {address: "...", parking: "...", paymentMethods: [...]}, // faq-response-templates.md 9a用
  repeatCustomerVisitThreshold: 3,  // owner-settings-wireframe.md「常連客とみなす来店回数」、
                                     // precheck-strengthening.md案Aの簡略化判定に使う閾値(整数、既定3回)。
                                     // store-settings-save-flow-design.md 7節でstore_settings_save_flow.py
                                     // からの書き込みを結線(2026-08-31定例更新)。
  menus: [{name: "カット", durationMinutes: 30}, ...],
  suspensionReason: null,           // owner-settings-wireframe.md「4節へのsuspension_reason分岐の反映」
                                     // null | "trial_unselected" | "payment_failed" | "payment_suspended"
  paymentFailureDetectedAt: null,   // payment-failure-dunning-design.md 3節の猶予期間起点日時
                                     // (Timestamp、決済失敗検知時にWebhookが設定、決済成功復旧時にnullへ戻す)。
                                     // suspensionReasonが"payment_failed"の間、猶予期間の残り日数は
                                     // paymentFailureDetectedAt + 7日 − 現在日時 で算出する
                                     // (owner-settings-wireframe.md 555行目付近の設計どおり、
                                     // 別途「残り日数」フィールドは持たない)
  stripeCustomerId: null,            // checkout-initiation-flow-design.md 3節手順3・
                                     // prototype/store_profile_store.py`StoreProfileStoreProtocol`に対応
                                     // (Stripe Checkout Session作成時、既存契約歴のある店舗が同一customerを
                                     // 再利用できるようにするための順引きフィールド。文字列 | null。
                                     // `checkout.session.completed`イベント受信時にWebhookが設定する想定
                                     // 〈course-set-pasha/stripe-customer-id-linking-design.mdと同じ書き込み
                                     // タイミングだが、本ventureでは逆引き用の別コレクションは現時点で不要〉)
  trialStartAt: null                 // trial-start-anchor-decision.mdで確定。店舗全体で最初の予約確定
                                     // 成功時に1回だけ設定、以降不変(Timestamp | null)。
                                     // first-booking-self-check-notification-design.mdの
                                     // `_first_booking_self_check_sent`がTrueになる分岐と同一タイミングで
                                     // 書き込む(InMemory版はConversationFlowStateMachine._trial_start_at・
                                     // get_trial_start_at()として実装済み。実Firestore書き込み配線は
                                     // 実接続フェーズの課題として引き続き残る)。
  trialEndReportSentAt: null         // trial-end-scheduler-design.mdで新規追加。トライアル終了時の
                                     // 利用実績レポート送信済み時刻(Timestamp | null)。
                                     // dormant-mode-renotification-design.mdのGRACE_PERIOD_DAYSは
                                     // このタイムスタンプを起点とする。InMemory版は
                                     // ConversationFlowStateMachine._trial_end_report_sent_at・
                                     // get_trial_end_report_sent_at()/mark_trial_end_report_sent()
                                     // として実装済み。
  dormantTransitionedAt: null,       // dormant-mode-renotification-design.md「5. 送信要否の判定」で
                                     // 新規追加。休止モード1通目(移行時)通知の送信済み時刻
                                     // (Timestamp | null)。dormant_mode_scheduler.py
                                     // select_due_dormant_events()の冪等性フラグ。
  dormantRenotifyCount: 0,           // 同上。休止モード2〜4通目(7/30/90日後)のうち
                                     // 何通送信済みか(0〜3の整数)。3に達すると2節の
                                     // 「4回で打ち切り」方針どおり以降送信しない。
  dormantFinalRenotifySentAt: null,  // store-deletion-candidate-final-confirmation-
                                     // design.md 3節で新規追加。休止モード4通目(final、
                                     // 90日後)を実際に送信した時刻(Timestamp | null)。
                                     // dormantRenotifyCountが3に達した送信と同一トラン
                                     // ザクションで設定する。店舗レコード削除候補化
                                     // (store_deletion_candidate.py)の起点測定に使う。
  storeDeletionConfirmationSentAt: null, // 同上。削除候補化後の最終確認(LINE push)
                                     // 送信済み時刻(Timestamp | null)。再送を防ぐ
                                     // 冪等性フラグ(aircon-pasha/course-set-pasha/
                                     // kura-pashaの同名フィールドに相当)。
  storeDeletionConfirmationUnreachableAt: null, // 同上。LINE push送信が失敗した、または
                                     // owner_user_id未設定で連絡不能と判定された時刻
                                     // (Timestamp | null)。自動削除には進まず、オーナー
                                     // (本リポジトリの運営者)が対話セッションで個別に
                                     // 削除可否を判断する運用のためのフラグ。
  storeDeletionConfirmationUnreachableReason: null, // store-deletion-candidate-unreachable-
                                     // owner-review-design.md 3節・フェーズ続き320で新規追加
                                     // (文字列 | null)。連絡不能と判定された理由
                                     // ("owner_line_user_id_not_set" | "line_push_delivery_failed")。
                                     // 本フィールド追加前に連絡不能と記録された既存候補は
                                     // nullのままで「不明」表示にフォールバックする
                                     // (store_deletion_candidate.UnreachableStoreDeletionCandidate.
                                     // unreachable_reason_label参照)。
  bookingConfirmedCount: 0           // trial-end-scheduler-design.md 5節(フェーズ続き150)で
                                     // 新規追加。予約確定累計回数(InMemory版の
                                     // InMemoryBookingRecordStore.count_confirmed_bookings()
                                     // 相当)。件数条件(3節、20件到達判定)を都度の
                                     // 集計クエリではなく本フィールドの単純な読み取りで
                                     // 判定するためのカウンタ。`bookingSlots/{slotKey}`の
                                     // confirm()書き込み(2節)と同一トランザクション内で
                                     // FieldValue.increment(1)する。キャンセル・変更後も
                                     // 減算しない(count_confirmed_bookings()と同じく
                                     // 「実際に確定させた回数」の指標のため)。
  onboardingCompletionMessageSentAt: null // onboarding-completion-message-design.md
                                     // (フェーズ続き155)で新規追加。オンボーディング完了
                                     // メッセージの送信済み時刻(Timestamp | null)。
                                     // 「MVPの最低限必須項目が初めて全て揃った」保存時に
                                     // 1回だけ書き込む冪等性フラグ。InMemory版は
                                     // InMemoryStoreProfileStoreの
                                     // is_onboarding_completion_message_sent()/
                                     // mark_onboarding_completion_message_sent()として
                                     // 実装済み(現状は真偽値相当のset保持、実Firestore化時に
                                     // Timestampへ拡張する)。
  slotIntervalMinutes: null,         // owner-settings-wireframe.md「予約枠の間隔」に対応する
                                     // フィールドが未定義だった欠落を2026-08-30(フェーズ続き155)
                                     // で追加。MVPの最低限必須項目(onboarding-guide.md
                                     // ステップ3)の1つ。AvailabilitySearcherの
                                     // slot_interval_minutesコンストラクタ引数に対応。
  concurrentCapacity: null,          // 同上、「同時受付可能数」に対応するフィールドの欠落を
                                     // 同時に解消。MVPの最低限必須項目の1つ。
  businessName: null,                // owner-settings-wireframe.md「店舗名」欄に対応
                                     // (フィールド定義がfollow-unfollow-event-handling-
                                     // design.md 2節策定〈StoreNameProviderProtocol〉時点から
                                     // 本スキーマ一覧に未反映だった欠落を2026-10-03定例更新で
                                     // 解消。文字列 | null、未設定時は空文字列扱いで店舗名なし
                                     // 文言にフォールバック)。InMemory版は
                                     // InMemoryStoreNameProvider。
  regionName: null                   // owner-settings-wireframe.md「地域名(任意)」欄に対応
                                     // (launch-announcement-draft-design.md 7節・9節、
                                     // RegionNameProviderProtocol、フェーズ続き294で
                                     // フィールド追加されたが本スキーマ一覧には未反映だった
                                     // 欠落を2026-10-03定例更新で解消)。文字列 | null、
                                     // 未設定時は空文字列扱いでSNS告知文の地域タグなしに
                                     // フォールバック。InMemory版はInMemoryRegionNameProvider。
  cancelAtPeriodEnd: false,          // owner-settings-wireframe.md「4節へのsuspension_reason
                                     // 分岐の反映」に追加した「解約手続き中」ステータス表示
                                     // (2026-10-20定例更新)に対応するフィールドの欠落を解消。
                                     // subscription-cancellation-flow-design.md 1節の
                                     // `customer.subscription.updated`(`cancel_at_period_end`
                                     // が`false→true`/`true→false`)で、Webhookが同値をそのまま
                                     // 書き込む(真偽値)。suspensionReasonとは独立したフラグで、
                                     // trueの間もsuspensionReasonはnullのまま変更しない(3節方針)。
  currentPeriodEnd: null,            // 同上。cancelAtPeriodEndがtrueの間、ステータス表示の
                                     // 「利用終了日: {日付}」算出に使う請求期間終了日時
                                     // (Timestamp | null)。Stripe Webhookペイロードの
                                     // `current_period_end`をそのまま書き込む想定
                                     // (subscription-cancellation-flow-design.md 3節の案内
                                     // メッセージが使う終了日と同一の値)。cancelAtPeriodEndが
                                     // false→trueの遷移時に設定し、true→false(解約取り消し)・
                                     // `customer.subscription.deleted`(契約実終了)のいずれでも
                                     // nullへ戻す(以後は`suspensionReason == "cancelled"`側の
                                     // 表示に切り替わるため不要になる)。
  ownerUserId: null,                 // store-profile-store-firestore-adapter-design.md 19節で
                                     // get_owner_user_id()/set_owner_user_id()として実コード化
                                     // 済みだったが、本スキーマ一覧への反映が漏れていた欠落を
                                     // フェーズ続き463で解消(文字列 | null、LINEのuserId)。
  plan: null,                        // subscription_plan_sync.pyのLOOKUP_KEY_TO_PLANが
                                     // Stripeのprice.lookup_keyから解決した表示名
                                     // (「スタータープラン」等)をそのまま書き込む(文字列 | null)。
                                     // 同上の欠落をフェーズ続き463で解消。
  nextBillingDate: null,             // subscription-store-firestore-adapter-design.md 2.2節。
                                     // StoreSubscriptionState.next_billing_dateの型どおり
                                     // Firestoreのstring型(ISO 8601等)で、Stripe Webhookが
                                     // 返す請求期間終端の文字列をパースせずそのまま書き込む
                                     // (文字列 | null)。フェーズ続き463でスキーマ一覧へ反映。
  lastSubscriptionEventTime: null,   // subscription-store-firestore-adapter-design.md 2.3節。
                                     // subscription-event-order-guard-design.mdの重複/古い
                                     // イベント判定に使う順序ガード用タイムスタンプ
                                     // (Timestamp | 未設定)。lastPaymentEventTimeと同型。
                                     // フェーズ続き463でスキーマ一覧へ反映。
  lastPaymentEventTime: null,        // dunning-store-firestore-adapter-design.md 7節(フェーズ
                                     // 続き458)で実装済みだったが、本スキーマ一覧への反映が
                                     // 漏れていた欠落をフェーズ続き463で解消(Timestamp |
                                     // 未設定、Stripeイベントのcreated時刻をそのまま書き込む)。
  sentEventKeys: [],                 // dunning-store-firestore-adapter-design.md 2節・3節。
                                     // 送信済みStripeイベントキーのstring配列(Firestoreの
                                     // array型、初期値は空配列)。書き込み時はsorted()してから
                                     // 保存する(dunning-store-firestore-adapter-design.md 3節)。
                                     // 同上の欠落をフェーズ続き463で解消。
  periodEndDate: null,               // cancellation-store-firestore-adapter-design.md 2.3節。
                                     // 請求期間終了日(文字列、ISO 8601等)。型・書き込み元が
                                     // 異なる`currentPeriodEnd`(Timestamp)とは別フィールド
                                     // (一本化すべきかは同design.md 5節6.で判断保留中)。
                                     // FirestoreStoreCancellationStateStore(フェーズ続き471)
                                     // が読み書きする。本スキーマ一覧への反映漏れを定例更新で解消。
  lastSubscriptionUpdatedEventTime: null, // cancellation-store-firestore-adapter-design.md
                                     // 2.4節。lastSubscriptionEventTimeと同型の新規フィールド
                                     // (Timestamp | 未設定)。同上、反映漏れを定例更新で解消。
  blockedButBillingOwnerNotifiedAt: null // cancellation-store-firestore-adapter-design.md
                                     // 2.2節。store_profile_store側のset_blocked_but_billing_
                                     // owner_notified_at()/clear_blocked_but_billing_owner_
                                     // notified_at()と、cancellation_store経由のset_cancellation_
                                     // state()の両方から書き込まれうる共有フィールド
                                     // (Timestamp | null)。concurrent-webhook-store-document-
                                     // write-race-design.md 9節(フェーズ続き493)で両経路とも
                                     // 単一フィールドのみをmerge=Trueで書き込む設計であることを
                                     // 確認済み(lost updateなし)。本スキーマ一覧への反映漏れを
                                     // 定例更新で解消。
}
```
書き込み頻度は低く(オーナーが設定画面を更新した時、またはWebhookで決済状態が変化した時のみ)、
読み取りは全会話処理で毎回参照するホットパスのため、Cloud Functionsインスタンス内キャッシュ
(TTL数分程度)を挟む余地がある。

### 2. `stores/{storeId}/bookingSlots/{slotKey}`
BookingSlotManager の `_Slot` に対応する、仮押さえ→確定の2段階予約枠管理。
`slotKey` はこれまでの `(date, time)` タプルを `"2026-08-09_15:30"` のような
文字列に正規化してドキュメントIDとする(Firestoreドキュメントキーはタプル不可のため)。
```
{
  status: "pending" | "confirmed",
  sessionId: "U1234...",
  heldAt: <Timestamp>
}
```
- `hold()`/`confirm()` は「読み込み→空きチェック→書き込み」を1つの
  Firestoreトランザクション(`runTransaction`)にまとめることで、
  BookingSlotManagerのコメントに残っていた「MVP段階では単一プロセス前提で
  真の並行アクセス未対応」という制約をFirestore側で解消できる
  (Cloud Functionsは同時多重起動されうるため、この置き換えが実装上のメリットになる)。
- `HOLD_TIMEOUT`(5分)超過のpendingは、読み取り時に`heldAt`をチェックして
  失効扱いにする従来のロジック(`_expire_if_needed`)をそのまま踏襲しつつ、
  加えてFirestoreのTTLポリシー(`heldAt`に有効期限フィールドを別途持たせる)で
  古いpendingドキュメントを自動削除し、ストレージコストを抑える
  (TTL削除の実行タイミングは保証されないため、正しさは読み取り時チェックに
  依存し、TTLはあくまで掃除目的と位置づける)。
- confirmed状態のドキュメントはTTL対象外とする(予約実績として保持)。

### 3. `stores/{storeId}/conversations/{sessionId}`
ConversationFlowStateMachine の `_ConversationState` に対応する会話状態。
conversation-state-persistence-design.md(フェーズ続き188)で新設した
`export_state_for_persistence()`/`import_state_from_persistence()`が読み書きする
plain dictの形と一致する(下記スキーマは同メソッドの実装が正)。
```
{
  stage: "candidates_presented" | "awaiting_details" | "confirmed",
  slotKey: "2026-08-09_15:30" | null,   // (storeId, dateStr, timeStr)の3要素タプルからstoreIdを
                                          // 除いた文字列。storeIdはドキュメントパス自体に含まれる
                                          // ため復元時はパスのstoreIdを使う(2節のslotKeyと同じ形式)
  name: "山田太郎" | null,
  menu: "カット" | null,
  candidates: [{slotKey: "...", label: "8/9(土) 15:30〜", startMinutes: 840}, ...] | null,
                                          // startMinutesはAvailabilitySearcherが算出した営業開始
                                          // 時刻からの分数(_Candidate.start_minutes)。当初この
                                          // フィールドの記載漏れがあったが、実際に永続化対象の
                                          // dictへ変換する際にlabel再構築へ必要と判明し追記した
                                          // (conversation-state-persistence-design.md参照)
  reconfirmCount: 0,
  lastActivityAt: <Timestamp>,
  emojiUsedLast: false,                  // message-tone-variants.md「絵文字頻度上限」用
                                          // (consume_casual_emoji_allowance()が参照する内部状態)。
                                          // 当初本ドキュメントへの記載が漏れていた
                                          // (conversation-state-persistence-design.md参照)
  processorCache: {                      // processor-cache-persistence-design.md(フェーズ続き190)
                                          // 準拠。ConversationFlowStateMachineではなく
                                          // Cloud Function B本体(ConversationEventProcessor)が
                                          // 案内文言組み立てのためだけに保持するキャッシュ。
                                          // いずれのサブフィールドも該当データが無ければ
                                          // キー自体を省略する。
    candidates: [{slotKey: "...", label: "8/9(土) 15:30〜", startMinutes: 840}, ...],
                                          // 直近提示した候補一覧(hold時の案内文言の候補ラベル用)。
                                          // 上記candidatesフィールドと同じ形式。
    heldLabel: "8/9(土) 15:30〜",         // holdした枠のラベル(confirm時の予約内容ラベル用)。
    searchContext: {                     // 直近の空き枠検索条件。確定操作競合時の再検索・
                                          // メニュー名のターン間引き継ぎ(_carried_over_menu())用。
      output: { /* LLM構造化出力(booking_output.schema.json準拠) */ },
      menuMinutes: 30
    },
    pendingNewBookingContext: {          // メニュー未言及時の聞き返し中に保持する日時範囲等。
                                          // pending-new-booking-context-ttl-design.md準拠、
                                          // setAtから30分(CONVERSATION_IDLE_TIMEOUT)超過分は
                                          // 読み出し時に破棄する。stage等の他フィールドが
                                          // 存在せずprocessorCacheのみのドキュメントになりうる
                                          // (present_candidates()未実行のケース、下記参照)。
      output: { /* LLM構造化出力 */ },
      setAt: <Timestamp>
    },
    changeContext: true                  // candidate-selection-details-suspension-recheck-design.md
                                          // (フェーズ続き277)準拠、5番目のprocessorCacheサブ
                                          // フィールド。change経由(予約変更、旧予約を既に解放済み)
                                          // で候補提示が始まったかどうかの真偽値。Cloud Function
                                          // 再起動を挟んでもこの識別状態が失われず、suspension
                                          // 中の誤再チェックでブロックされないようにするため
                                          // `_change_context_by_user`と同じタイミングで永続化する
                                          // (該当エントリが無ければキー自体を省略)。
  }
}
```
`processorCache`の各サブフィールドは、`stage`等の`_ConversationState`由来フィールドとは
独立して存在しうる。「新規予約1ターン目でメニュー未言及のため聞き返した」場合は
`present_candidates()`が未実行で`_states`にエントリが無いため、ドキュメント全体が
`{processorCache: {pendingNewBookingContext: {...}}}`(`stage`キー無し)になる
(`ConversationEventProcessor._hydrate_conversation_state()`はこの場合`import_state_from_
persistence()`を呼ばずスキップする設計)。
- `release_idle_conversations()`(30分無応答失効)・`archive_completed_conversations()`
  は idle-conversation-trigger-design.md で設計済みの「Webhook便乗+5分間引き」方式
  のまま、Cloud Functions側でLINE Webhook受信のたびに`lastActivityAt`が
  閾値を超えたドキュメントをクエリして処理する。Firestoreは`lastActivityAt`への
  範囲クエリ(複合インデックス: storeId昇順+lastActivityAt昇順)で失効候補を
  効率的に取得できる(全店舗横断のcollection groupクエリになる点を含め、具体的な
  `firestore.indexes.json`定義はfirestore-composite-index-plan.md〈フェーズ続き198〉に
  集約済み)。
- confirmed状態は前日リマインド等で参照され続けるため、アーカイブ時は削除ではなく
  `archivedAt`フィールドを立てるだけに留め(conversation-state-cleanup.md方針を踏襲)、
  前日リマインド送信バッチは`stage == "confirmed" AND archivedAt == null`のクエリで
  対象を拾う。
- reminder-scheduler-design.mdで設計したCloud Function C(send_reminders)の冪等性・
  再送判定のため、以下4フィールドを追加する(2026-08-02 13:00 UTC追記)。
  ```
  reminderSentAt: <Timestamp> | null,   // 初回リマインド送信済み時刻(未送信はnull)
  reminderSkipped: false,               // 確定時点で目標送信時刻を既に過ぎていたためスキップ
  resendSentAt: <Timestamp> | null,     // 当日朝の再送済み時刻(未送信はnull)
  customerRepliedAt: <Timestamp> | null // 確定後の顧客からの返信検知時刻(配線はcustomer-reply-detection-design.mdで設計・実装済み)
  ```
  (訂正 2026-09-08 16:00 UTC: 上記4フィールドは`prototype/reminder_scheduler.py`の
  `ReminderBooking`データクラス(フェーズ続き40)で`reminder_sent_at`/`reminder_skipped`/
  `resend_sent_at`/`customer_replied_at`として既に実装済みであり、
  `prototype/cloud_function_send_reminders.py`が送信成功時に`reminder_sent_at`/
  `resend_sent_at`へ実際に書き込んでいることをコードで確認した。この記載漏れ自体は
  reminder-scheduler-design.md側ではフェーズ続き120(2026-08-21 23:00 UTC)で既に訂正
  済みだったが、その訂正元である本ファイルの記載が同期して更新されないまま「実装は
  未着手」の表記だけが取り消し線無しで残っていた。未着手のまま残るのは、この4
  フィールドを実際のFirestoreドキュメントとして読み書きする接続自体(GCPプロジェクト
  作成・オーナー承認待ち)のみ。)

### 4. `stores/{storeId}/notificationLogEntries/{autoId}`
NotificationLogAggregator が集計する元データを、集計値ではなく生ログとして
追記型(append-only)で保存する。Firestoreにはクライアント側でのユニークカウント
機能がないため、`record()`が行っていた「(日付, sessionId, topic)でユニーク化」を
そのままオンメモリ集合(`_seen_topics`)で再現するのではなく、以下の2案を検討した。

- **案A(採用)**: `notificationLogEntries`には毎回そのまま追記し、
  ユニーク化はドキュメントID自体を `{date}_{sessionId}_{topic}` の決定的な文字列にした
  別コレクション `stores/{storeId}/notificationLogUniqueTopics/{date}_{sessionId}_{topic}`
  への「存在すれば上書き(冪等)」書き込みで表現する。集計画面はこの
  `notificationLogUniqueTopics`コレクションに対する`count()`集約クエリ
  (Firestoreが提供するサーバーサイドのドキュメント数カウント)で件数を取得でき、
  全件読み出し不要のため低コスト。
- 案B(不採用): Cloud Functions側でCloud Schedulerによる日次バッチ集計を行い
  事前計算済みの集計ドキュメントを作る方式。リアルタイム性は落ちるが読み取りは
  さらに軽量になる。MVPでは案Aの`count()`集約クエリで十分なコスト・速度が
  見込めるため、案Bは規模拡大時の代替案として残す。

`escalation_reason`が`unimplemented_feature`/`SYSTEM_ESCALATION_REASONS`
(`booking_conflict`・`candidate_selection_unresolved`)/それ以外(consultation)の
3区分は、`notificationLogEntries`の`category`フィールドに正規化して書き込み、
集計画面側は`category`でフィルタした`count()`クエリを使い分ける
(notification-log-classification-labels.mdの区分をそのまま踏襲)。

trial-end-scheduler-design.md 5節(フェーズ続き148)で`NotificationLogAggregator`に
追加した`auto_handled_faq_count`(`faq_segments[].resolved:true`の集計、トライアル
終了レポートの「自動対応できたお問い合わせ」の実集計元)も、4区分目の
category:"auto_handled_faq"として同じ`notificationLogEntries`に書き込む
(`resolved:false`の`unresolved_faq`と異なり`notificationLogUniqueTopics`側への
ユニーク化書き込みは行わない。値引き目的の重複排除が不要なため、実際に自動応答した
回数分だけ`notificationLogEntries`に追記すればそのまま件数になる)。

```
// notificationLogEntries/{autoId}
{
  date: "2026-08-09",
  sessionId: "U1234...",
  topic: "parking" | null,          // faq_segments由来、consultation/system_eventはnull
  category: "unresolved_faq" | "unimplemented_feature" | "consultation" | "system_event" | "auto_handled_faq",
  escalationReason: "booking_conflict" | null,
  resolved: false | true | null,
  createdAt: <Timestamp>
}

// notificationLogUniqueTopics/{date}_{sessionId}_{topic}  (存在チェック用、値は空でも可。category:"unresolved_faq"のみ書き込む)
{ createdAt: <Timestamp> }
```

#### トライアル期間(14日)を跨いだ集計クエリ

`auto_handled_faq_count`は「30日分の読み取り専用画面」(オーナー向け通知ログ集計画面)
とは異なり、trial-end-scheduler-design.md 2節が定義する「トライアル開始日時
(`trialStartAt`)から14日間」という店舗ごとに起点が異なる期間で集計する必要がある。
オーナー向け画面側の`category`等値フィルタ`count()`クエリに加えて、Cloud Function E
(`send_trial_end_reports()`)側では以下のレンジクエリを`count()`集約で実行する:

```
stores/{storeId}/notificationLogEntries
  .where("category", "==", "auto_handled_faq")
  .where("createdAt", ">=", trialStartAt)
  .where("createdAt", "<", trialStartAt + 14days)
  .count()
```

等値(`category`)+範囲(`createdAt`)の複合条件になるため、Firestoreは
`(category ASC, createdAt ASC)`の複合インデックスを要求する(単一フィールド
インデックスでは不足)。件数のみ必要で内訳(topic別等)は不要なため、`count()`集約
クエリのみでよく全件読み出しは発生しない(4節冒頭の設計方針と同じ低コスト特性)。
本クエリは`storeId`が既知の1店舗内サブコレクションへの問い合わせのためcollection group
指定は不要。具体的な`firestore.indexes.json`定義はfirestore-composite-index-plan.md
〈フェーズ続き198〉に集約済み(実GCPプロジェクト作成・デプロイ自体はオーナー承認待ちの
まま)。

### 5. `stores/{storeId}/escalationWindows/{sessionId}`
EscalationConsolidator の `_Window`(集約通知の時間窓管理)に対応する。
```
{
  windowOpenedAt: <Timestamp>,
  lastEventAt: <Timestamp>,
  reopenCount: 0,       // escalation-consolidation-logic.md「再発火3回目で都度通知」用
  queued: [],           // ウィンドウ内に貯めたイベント本体(まとめ通知の送信元データ)
  queuedCount: 0        // queuedの件数を複製した数値フィールド。Firestoreは配列の
                         // 非空判定を効率的にクエリできないため、flush_due_windows()の
                         // 横断クエリ(`queuedCount > 0 AND windowOpenedAt < ...`)用に
                         // queuedと同時に更新する(firestore-transaction-design.md
                         // 「flush_due_windows()のクエリ設計」準拠)
}
```
(訂正 2026-12-31 05:57 UTC: 上記は従来`windowStartAt`・`countInWindow`という
フィールド名で記載されていたが、本ファイルより後に作成されたfirestore-transaction-
design.md(2026-08-01 23:00 UTC新規作成、README.md参照)が`flush_due_windows()`の
横断クエリ実現のため`queued`配列+`queuedCount`数値フィールドを並存させる設計に
具体化し、firestore-composite-index-plan.md・firestore-traffic-cost-estimate.mdも
いずれも`windowOpenedAt`/`queuedCount`の名称で複合インデックス・課金試算を整理
済みだったにもかかわらず、本ファイルの元のスキーマ記載だけが更新時の名称変更・
フィールド追加に追従しないまま残っていた〈`countInWindow`という実体の無いフィールド
名も含め、EscalationConsolidatorの`_Window`データクラス〈window_opened_at・
last_event_at・refire_count・queued〉とも不整合だった〉。今回、authoritativeな
firestore-transaction-design.md側の名称・構造に合わせて是正した。)

書き込み頻度は集約対象になるエスカレーション発生時のみで、`bookingSlots`と同様
Firestoreトランザクションでの読み書きが必要になる可能性が高い
(同一顧客からの連続イベントが短時間に重なるケースがあるため)。

### 6. `stores/{storeId}/bookingRecords/{autoId}`

`InMemoryBookingRecordStore`(booking-record-store-design.md)に対応する、確定予約の
履歴を1件ずつ保持する追記型(append-only)コレクション。`bookingSlots`(2節)が
「現在の枠の状態」のみを持つ1ドキュメント=1枠のモデルなのに対し、本コレクションは
「過去に確定した予約の記録」を時系列で積み上げるモデルで、同一の`slotKey`が
キャンセル・タイムアウト後に別の顧客へ再提供されるケースでも新規ドキュメントとして
追記される(ドキュメントIDをslotKeyにすると上書きされてしまうため、自動採番IDを使う)。

```
// bookingRecords/{autoId}
{
  slotKey: "2026-08-09_15:30",      // (storeId, dateStr, timeStr)からstoreIdを除いた文字列
                                      // (2節・3節と同じ形式)。status更新系メソッドの検索キー。
  bookingDate: "2026-08-09",        // ISO8601の日付文字列。範囲クエリで文字列比較のまま
                                      // 大小判定できるようTimestamp型ではなく文字列を採用
                                      // (他のdateフィールドと異なり時刻精度が不要なため)。
  startMinutes: 930,                // 0時からの分数(InMemoryBookingRecordStoreと同じ)
  customerName: "田中太郎",
  menu: "カット",
  statusOverride: null | "キャンセル済み" | "変更済み" | "来店済み" | "無断キャンセル確定",
  reminderReplied: false            // customer-reply-detection-design.md準拠
}
```

- `list_booking_entries(store_id, start_date, end_date)`は`statusOverride == null`
  (等値)と`bookingDate`の範囲(`>=`/`<=`)を組み合わせるため、Firestoreの複合インデックス
  (`statusOverride` ASC, `bookingDate` ASC、COLLECTIONスコープ)を要求する。
  firestore-composite-index-plan.md索引#6として本フェーズで追加した。
- `customer_records(customer_name)`は`InMemoryBookingRecordStore`の実装がstore_idを
  受け取らず全店舗を横断検索する仕様をそのまま踏襲するため、`collection_group
  ("bookingRecords")`によるコレクショングループクエリになる。`customerName`の等値
  フィルタ1個のみなのでFirestoreの自動インデックスで足り、追加の複合インデックスは不要。
- `find_upcoming_bookings_for_customer(store_id, customer_name)`は`customerName`+
  `statusOverride`の2つの等値フィルタの組み合わせのみ(範囲条件を含まない)のため、
  これもFirestoreの自動インデックスで足りる。
- `count_confirmed_bookings`/`count_unique_customers`は全件ストリーム読み取りで集計する
  素朴な実装にとどめている。Firestoreの`count()`集約クエリに置き換えて読み取りコストを
  抑える余地は残るが、本フェーズでは機能実装を優先し次回以降の課題として残す
  (firestore-traffic-cost-estimate.mdの残課題〈実測待ち〉と同列)。
- 実装: `prototype/firestore_booking_record_adapter.py`
  (`FirestoreBookingRecordStore`、本フェーズで新規コード化)。

## engine.pyとの対応関係のまとめ

| engine.pyのクラス/メソッド | Firestore側 |
|---|---|
| `BookingSlotManager._slots` (dict) | `stores/{storeId}/bookingSlots/{slotKey}` |
| `ConversationFlowStateMachine._states` (dict) | `stores/{storeId}/conversations/{sessionId}` |
| `NotificationLogAggregator._seen_topics` (set) | `stores/{storeId}/notificationLogUniqueTopics/{...}` |
| `NotificationLogAggregator.consultation_count`等 | `notificationLogEntries`への`category`別`count()`クエリ |
| `EscalationConsolidator._windows` (dict) | `stores/{storeId}/escalationWindows/{sessionId}` |
| `stores`設定(owner-settings-wireframe.md) | `stores/{storeId}` |
| `InMemoryBookingRecordStore._records` (list) | `stores/{storeId}/bookingRecords/{autoId}` |

## 残課題

- (解消済み 2026-08-17 08:00 UTC: owner-settings-wireframe.md「4節へのsuspension_reason
  分岐の反映」の残課題だった、決済失敗検知日時のフィールドを`stores`コレクションに反映した。
  `suspensionReason`(既存のフラグ機構、値はpayment-failure-dunning-design.md 3節・
  owner-settings-wireframe.mdに準拠)と`paymentFailureDetectedAt`〈猶予期間の起点日時、
  Webhook受信時に設定〉の2フィールドを追加。実際のWebhookハンドラでの書き込み実装・
  Stripe Billing等の決済代行サービスとの接続は引き続きオーナー承認待ち)
- `hold()`/`confirm()`・`escalationWindows`更新をFirestoreトランザクションに
  置き換える際の実装(現状engine.pyは`dict`直接操作のため、Firestore
  クライアントライブラリの`transaction`デコレータへの書き換えが必要)は
  実装フェーズ(Cloud Functions雛形作成)の課題として残す。
- ~~Firestoreの読み書き課金・無料枠(1日あたりの読み取り/書き込み回数上限)が
  想定トラフィックで収まるかの試算は、hosting-platform-selection.mdでは
  定性的な比較に留めており、次の課題として残す。~~ (解消済み 2026-08-02 02:00 UTC
  〈firestore-traffic-cost-estimate.md新設、hold()/confirm()等の基本試算〉、および
  2026-12-30 00:57 UTC〈同ファイルにflush_due_windows()分の試算を追加し、escalation
  Windows関連の読み書きも含めて網羅〉。実測はGCPプロジェクト作成後の課題として残る)
- 実際のFirestoreデータベース作成・GCPプロジェクトの請求先設定は
  「アカウント作成」に該当するため、着手時に改めてオーナー承認が必要
  (pending-approval.md参照)。
