# エアコンパシャッと

フランチャイズ加盟・独立系を問わず個人〜小規模で活動するエアコンクリーニング(訪問分解洗浄)
専門業者向けに、作業後の簡単なメモを送るだけで、AIが(1)依頼者向け作業完了報告メッセージ下書き、
(2)お手入れ案内下書き、(3)簡易な作業履歴記録、の3つをまとめて生成するサービス。

## 概要

- 対象顧客: フランチャイズ加盟・独立開業を問わず個人事業主として活動するエアコンクリーニング
  (分解洗浄)専門業者、ハウスクリーニング業者の中でもエアコン分解洗浄を主力メニューとする
  個人事業主。
- 入力: 作業後のメモ(例:「壁掛け型2.2kW、フィルター・熱交換器・送風ファンまで分解洗浄、
  カビ・ホコリ汚れ中程度、防カビコート施工あり、次回推奨は来年同時期」等)。
- 出力: (1)作業完了報告メッセージ下書き(実施範囲・使用した洗浄剤や防カビコートの有無・
  分解洗浄前後の状態の説明)、(2)お手入れ案内下書き(フィルターの自己清掃目安、次回分解洗浄の
  推奨時期、自己分解洗浄のリスクについての一般的な注意喚起)、(3)簡易な作業履歴記録
  (号数・機種系統・汚れ状況・防カビコート有無の推移が追える形)。
- 実際の分解洗浄作業自体、エアコンの型式判別・冷媒に関する専門的判断は業者本人が行う前提とし、
  本サービスは作業完了報告・お手入れ案内文の下書き作成支援のみを行う(冷媒ガスの取り扱いや
  電気系統に関する専門的助言は行わない)。会員管理・予約受付・決済は扱わない。

## ステータス

- フェーズ140(2026-08-28 11:00 UTC): フェーズ139のpayment-failure-dunning-design.md
  「残課題」のうち、外部サービス接続・アカウント作成を伴わない範囲(状態フィールド追加・
  Webhookイベント種別ディスパッチ)に着手した。`UserProfile`(prototype/user_id_linking.py)へ
  `payment_failure_detected_at`・`payment_suspended_at`の2フィールドを追加し、
  `UserProfileStoreProtocol`/`InMemoryUserProfileStore`にも対応するget/setメソッドを
  追加した。新規`prototype/payment_failure.py`(deletion_candidate.pyと同じ位置づけの
  薄いProtocol・純粋関数)を新設し、`mark_payment_failure_detected()`
  (`invoice.payment_failed`受信時に検知時刻を記録)・`clear_payment_failure_on_success()`
  (`invoice.payment_succeeded`受信時に決済失敗・制限モードの両状態をクリア)の2関数を
  実装した。`stripe_dispatch.py`の`dispatch_stripe_event()`に`payment_store`引数
  (省略時はこれまで通り`ignored_types`扱いとする後方互換)を追加し、この2イベント種別を
  振り分けるようにした。design 6節が予告していた「専用のInMemoryストアを新設するか」
  という論点は、deletion_candidate.pyのように別系統のdictを持つ専用ストアを新設すると
  実Firestore接続時に同一user_profileドキュメントのフィールドが2つのストアオブジェクトに
  分裂して見えてしまうため、専用ストアは新設せず`InMemoryUserProfileStore`が
  `PaymentFailureStoreProtocol`を構造的に(duck typing)満たす形にした。テスト15件追加
  (test_payment_failure.py 8件・test_stripe_dispatch.py 7件)、venture全体235件全件
  パス・schema/validate_test_cases.py 9件全件パスを確認した。承認不要な設計・実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していない
  ためpending-approval.mdへの追記なし。design 6節の残る項目(猶予期間終了後に制限モードへ
  自動移行させるスケジューラ、`_is_generation_paused()`の判定条件拡張・専用メッセージの
  `process_memo_event()`への配線、Stripe Customer Portalの要否検討、猶予期間中の決済成功
  時の復旧通知3分岐の文言出し分け)はいずれも未着手のまま次回以降の課題として残る。次回は
  この中で最も既存パターン(GENERATION_PAUSED_MESSAGE・quick_replyの流用)に近い
  `_is_generation_paused()`の判定条件拡張・専用メッセージ配線を優先候補とする。
- フェーズ139(2026-08-28 08:00 UTC): line-reservation-aiにのみ存在し本venture・
  course-set-pashaには無かった「決済失敗(カード継続課金エラー)時の案内」設計の欠落に
  気づき、payment-failure-dunning-design.mdを新規作成した。line-reservation-aiの
  payment-failure-dunning-design.md(猶予期間7日・Stripeスマートリトライ活用・3段階
  状態遷移)を土台に、本venture固有の前提(「新規予約受付」ではなく既存の`_is_generation_
  paused`/`GENERATION_PAUSED_MESSAGE`(フェーズ138)と同じ「生成一時停止」機構の対象に
  決済失敗由来の理由を追加する設計)へ翻案した。猶予期間中は生成を止めない、猶予期間
  終了後に制限モードへ移行して初めて生成を止める、という3段階構成と、業者向け通知文言
  4種(検知時・終了直前リマインド・制限モード移行時・復旧時、tone-and-manner-guideline.md
  準拠でですます調・絵文字不使用・見出しなし)の初版を作成した。CTA方式は本venture既存の
  postback方式quick_replyを踏襲する一方、支払い方法更新にはcheckout-initiation-flow-
  design.mdの新規Checkout Session発行とは別にStripe Customer Portalが必要になる見込みを
  次回以降の検討課題として明記した。設計のみで、`UserProfile`へのフィールド追加・
  `stripe_dispatch.py`への`invoice.payment_failed`等のイベント種別追加・実装・
  Webhook配線はいずれも未着手のまま次回以降の課題として残した。承認不要な設計作業のみで、
  外部サービスへの公開・アカウント作成・支払い等は今回発生していないためpending-approval.md
  への追記なし。
- フェーズ138(2026-08-28 05:00 UTC): フェーズ137の申し送り通り、トライアル終了後(未
  アップグレード)の「生成一時停止」(trial-end-notification-design.md 4節、
  course-set-pashaのフェーズ114相当)を実装した。`_is_generation_paused(profile)`
  (`profile.trial_end_notified_at`設定済みかつ`profile.upgraded_at`未設定の場合のみTrue)
  と`GENERATION_PAUSED_MESSAGE`を新設し、`process_memo_event()`冒頭(LLM呼び出しより前)で
  該当する場合はLLM呼び出し・月間カウント・トライアル生成回数カウントのいずれも行わず
  一時停止案内を即座に返信する分岐を追加した。本venture固有の対応として、CTA(有料プランへ
  進む)はcourse-set-pashaのLIFF URLプレースホルダ埋め込み方式ではなく、フェーズ137で
  確立したpostback方式のquick_reply(`QuickReplyButton(label=TRIAL_END_BUTTON_LABEL,
  postback_data=START_CHECKOUT_POSTBACK_DATA)`)を一時停止応答にも同じ形で添付する設計とした。
  従来`process_memo_event()`後半でLLM呼び出し結果と共に取得していた`user_id`・`profile`を
  関数冒頭へ前倒しし、一時停止判定と後半の初回セルフチェック・条件A判定の両方で1回の
  `profile_store.get()`を再利用する形にリファクタした(プロフィール状態はLLM呼び出しの
  前後で変化しないため、取得タイミングを早めても既存の挙動に影響しない)。既存テスト
  `test_no_double_send_when_already_notified_by_condition_b`(フェーズ137)は、
  `trial_end_notified_at`設定済み・`upgraded_at`未設定という同条件がそのまま一時停止対象と
  一致するため、期待するふるまいを一時停止応答の内容に合わせて更新した(「二重送信しない」
  という結論自体は変わらない)。テスト6件新規追加(`ProcessMemoEventGenerationPausedTest`、
  LLM呼び出しが一切行われないことを検証する`_MustNotBeCalledLlmClient`を使用)、venture全体
  221件全件パス、schema/validate_test_cases.pyも9件全件パスを確認した。
  trial-end-notification-design.md 4節に実装済みの旨を追記した。承認不要な設計・実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。なお4節2点目に挙げられていた一時停止解除後の
  `upgraded_at`書き込み配線は、`stripe_webhook.py`の`handle_checkout_session_completed()`に
  既にフェーズ135で実装済み(`profile.upgraded_at is None`のときのみ`set_upgraded_at()`を
  呼ぶ「1回だけ書き込む」不変条件を維持)であることを確認し、4節の記述は本フェーズの
  一時停止実装分のみを更新した。次回は他venture・アイデア領域の前進、または本venture内で
  未着手のまま残っている実LLM・実Stripe接続待ちの残課題(オーナー承認待ち)以外の棚卸しを
  優先候補とする。
- フェーズ137(2026-08-28 04:00 UTC): フェーズ136の申し送り「`trial_generation_count`の
  実集計配線」に対応した(trial-end-condition-a-cta-design.md新規作成)。`user_id_linking.py`の
  `UserProfile`に`trial_generation_count`フィールド(既定値0)、
  `UserProfileStoreProtocol.increment_trial_generation_count()`を追加し、
  `process_memo_event()`のstatus=="generated"かつ`upgraded_at`未設定(有料転換前)の経路で
  毎回インクリメントするよう配線した。インクリメント後の値がTRIAL_GENERATION_LIMIT(10、
  pricing-plan.mdの「生成10回到達」と一致)ちょうど、かつ`trial_end_notified_at`未設定
  (=(B)期間到達側の日次スケジューラでまだ未通知)の場合のみ、トライアル終了通知文
  (format_trial_end_condition_a_notice())を返信本文に追記し`set_trial_end_notified_at()`を
  書き込む(course-set-pashaのフェーズ113相当)。本venture固有の課題として、CTA(有料プラン
  へ進む)がLIFF URLではなくpostbackボタンのため、Reply APIへの返信本文への便乗だけでは
  ボタンを表現できない点への対応が必要だった。検討の結果、LINE Messaging APIのquickReply
  機能(テキストメッセージにも添付できるボタン領域)を採用し、`ReplyClient.reply()`に
  `quick_reply: Optional[QuickReplyButton] = None`(キーワード専用引数、既定None)を追加、
  `_reply_with_retry()`はquick_replyがNoneのときはキーワード引数自体を渡さないことで、
  既存の2引数シグネチャのみのテスト用スタブ・呼び出し元を一切変更せずに済ませた。
  `InMemoryReplyClient.sent`の既存タプル形式も変更せず、quick_replyは別属性
  `quick_replies_sent`に記録する形にした。テスト4件追加
  (`ProcessMemoEventTrialEndConditionATest`)、venture全体215件全件パス、
  schema/validate_test_cases.pyも9件全件パスを確認した。設計・実装・テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い等は発生していないためpending-approval.mdへの
  追記なし。次回は引き続き対象外としたトライアル終了後(未アップグレード)の「生成一時停止」
  (trial-end-notification-design.md 4節、course-set-pashaのフェーズ114相当)の実装を
  優先候補とする。
- フェーズ136(2026-08-28 03:00 UTC): first-generation-self-check-design.md「残課題」
  1点目(初回生成時セルフチェック案内の実配線)に対応した。`cloud_function_webhook.py`の
  `process_memo_event()`に`profile_store`・`now`引数を追加し、status=="generated"かつ
  `user_profile.trial_start_at`が未設定(=生涯最初の生成成功)の場合のみ、
  SELF_CHECK_NOTICE_TEXT(業者向け・依頼者への転送不要の旨を明記した確認案内)を
  返信本文末尾に付記し(completion_report・care_guideのbody自体は不変)、
  `profile_store.set_trial_start_at()`で書き込む設計とした。course-set-pashaの原設計
  (`usage_counter`側に別立ての`first_generation_notice_sent`フラグを新設する案)とは
  異なり、本ventureは`trial_start_at`自体が既に「生涯1回だけ書き込む」不変フィールドと
  して`user_profile`に実装済み(フェーズ134)のため、新規フラグを追加せずそれをそのまま
  要否判定に兼用する設計に変更した(trial-start-anchor-decision.md 3節「実装時の変更点」・
  first-generation-self-check-design.md「残課題」に理由を追記)。`process_message_event()`
  から`process_memo_event()`への委譲呼び出しに`profile_store`・`now`を明示的に渡すよう
  配線した。テスト5件追加(`ProcessMemoEventFirstGenerationSelfCheckTest`)、venture全体
  211件のテストがすべて成功、schema/validate_test_cases.pyも9件全件パスを確認した。
  コード実装・テスト追加のみで外部サービスへの公開・アカウント作成・支払い等は発生して
  いないためpending-approval.mdへの追記なし。次回は`trial_generation_count`の実集計配線
  (trial-end-scheduler-design.md・trial-end-notification-design.md 5節で予告されていた、
  トライアル専用生成回数カウンタ。現状`TrialUserState.trial_generation_count`は既定値0の
  まま呼び出し元集計待ちとして残っている)を優先候補とする。
- フェーズ135(2026-08-28 02:00 UTC・前回実行時にREADME記載漏れ、本フェーズで遡って追記):
  trial-end-scheduler-design.md 2節「今後の課題」に残っていた`upgraded_at`書き込み配線を
  `stripe_webhook.py`の`handle_checkout_session_completed()`に実装した。
  `store.get(user_id).upgraded_at`が未設定の場合のみ`store.set_upgraded_at()`を呼ぶ形で
  「有料転換時に1回だけ書き込む」不変条件(UserProfile docstring)を維持した。テスト3件
  追加、venture全体206件のテストがすべて成功、schema/validate_test_cases.pyも9件全件パス
  を確認した。承認不要な実装・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い等は発生していないためpending-approval.mdへの追記なし。
- フェーズ134(2026-08-28 01:57 UTC): フェーズ133の申し送り1点目・2点目に対応し、
  trial-end-scheduler-design.mdの選定ロジック・メッセージ設計を`prototype/`へ実装した。
  `user_id_linking.py`の`UserProfile`/`UserProfileStoreProtocol`/
  `InMemoryUserProfileStore`に`trial_start_at`・`trial_end_notified_at`・`upgraded_at`
  の3フィールドと専用setter(`set_trial_start_at`等、未知の`user_id`にはno-op)を追加した。
  新規`prototype/trial_end_scheduler.py`として、`select_due_trial_end_notifications()`
  (design 3節の抽出条件をそのままコード化)、`build_trial_end_notification_flex_message()`
  (本venture固有のpostbackボタン付きFlex Message組み立て。ボタンのpostbackデータは
  `checkout_session.START_CHECKOUT_POSTBACK_DATA`を再利用し、Checkout Session作成は
  引き続き`process_postback_event()`側の役割とする分離を維持)、`send_trial_end_notifications()`
  (送信成功時のみ`trial_end_notified_at`書き込み、失敗時は次回再試行に委ねる冪等性設計)を
  実装した。テスト29件(test_trial_end_scheduler.py 12件、test_user_id_linking.py新規5件)を
  追加し、venture全体204件のテストがすべて成功することを確認した。トライアル専用生成回数
  カウンタ(`trial_generation_count`の実集計配線)・`handle_checkout_session_completed()`への
  `upgraded_at`書き込み配線・実Cloud Scheduler環境の構築はいずれも次回以降の課題として残る
  (実クラウド接続はオーナー承認待ちの範囲、pending-approval.md参照)。コード実装・テストの
  みで外部サービスへの公開・アカウント作成・支払い等は発生していないためpending-approval.md
  への追記なし。次回は`trial_generation_count`の実集計配線、または`upgraded_at`書き込み配線
  (`handle_checkout_session_completed()`側)を優先候補とする。
- フェーズ133(2026-08-28 00:00 UTC): フェーズ132の申し送り2点目「(B)期間到達判定用の
  日次スケジューラ設計」に着手し、trial-end-scheduler-design.mdを新規作成した。
  course-set-pashaのtrial-end-scheduler-design.md(フェーズ102〜104)を参考にしつつ、
  本venture固有の差分(CTAがLIFF不要のpostbackアクションボタン方式であること、
  通知メッセージ自体もFlex Message組み立てが必要なこと)を整理した。選定ロジック
  `select_due_trial_end_notifications()`の抽出条件(`trial_start_at`設定済み・
  `trial_end_notified_at`未設定・`upgraded_at`未設定・14日経過)を確定し、
  course-set-pashaと同じ安全策(`upgraded_at`書き込み配線が未接続でも二重送信が
  起きない設計)を踏襲した。本フェーズは設計のみで`prototype/`への実装は次回以降の
  課題として残した(UserProfileへの`trial_start_at`等3フィールド追加が実装の前提と
  なるため)。実Cloud Scheduler環境の構築はオーナー承認待ちの範囲(pending-approval.md
  参照)。設計作業のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生
  していないためpending-approval.mdへの追記なし。次回は`UserProfile`への3フィールド
  追加とtrial_end_scheduler.py本体の実装、または`CheckoutSessionClient`実クライアント
  接続に向けた準備を優先候補とする。
- フェーズ132(2026-08-27 23:00 UTC): フェーズ131の残課題1点目に対応し、
  `dispatch_webhook_events()`への`postback`イベント種別の振り分け配線と
  `process_postback_event()`本体(checkout-initiation-flow-design.md 2〜3節)を実装した。
  実Stripe Checkout Session作成API呼び出し自体は実アカウント接続後(オーナー承認待ち)の
  ままだが、`llm_call`/`reply_client`と同じ位置づけの`CheckoutSessionClient`Protocol
  (`create(params) -> str`)を新設し`InMemoryCheckoutSessionClient`スタブで固定URLを返す
  ことで、data判定→user_id取得→user_profile確認→パラメータ組み立て
  (`build_checkout_session_params()`)→URL取得→LINE返信、という一連の処理ロジック自体は
  実接続なしで検証可能にした(course-set-pashaのHTTPレスポンス返却方式と異なり、本venture
  はLINEトーク内完結のため返信文組み立てまでを`process_postback_event()`が担う)。未連携
  user_id(異常系)は既存の`LINKING_REQUIRED_MESSAGE`をそのまま流用し新規メッセージを増やさない
  設計とした。`dispatch_webhook_events()`のignored_types判定から`postback`を除外し(既存の
  follow/message/unfollowと同じ「未接続時は素通り・ignoredには載せない」方針に統一)、
  `receive_webhook()`にも`checkout_session_client`引数を追加した。テスト13件追加
  (`ProcessPostbackEventTest`7件・dispatch経由の新規ルーティング確認2件・既存の
  `ignored_types`関連テスト2件を`postback`が既知種別になったことに合わせて更新)、
  prototype配下全テスト`unittest discover`実行で186件全件パス(既存173件+新規13件)、
  schema/validate_test_cases.pyも9件全件パス。checkout-initiation-flow-design.mdの
  「残課題」を実装済みの記述に更新した。承認不要な設計・実装・テスト追加のみで、外部
  サービスへの公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの
  追記なし。次回は`CheckoutSessionClient`実クライアント接続に向けた準備(実Stripeアカウント
  接続後の差し替え手順の明文化等、承認不要な範囲)、または(B)期間到達判定用の日次
  スケジューラ設計を優先候補とする。
- フェーズ131(2026-08-27 22:00 UTC): フェーズ130の申し送り(次回優先候補1点目)の
  決済導線設計に着手し、checkout-initiation-flow-design.mdを新規作成した。
  trial-end-notification-design.md 3節・6節で繰り返し「未確定」と記録されていた
  CTA「▼有料プランへ進む」リンクの実現方式を、course-set-pashaのLIFF IDトークン検証方式
  ではなく**LINEのpostbackアクションボタン方式**に確定した。本ventureはuser-account-
  linking-design.md 4節の前提(Checkout Session作成時点でuser_idは`user_profile`上で
  判明済み)が成立するため、決済ボタンをLINEトーク内のpostbackアクション
  (`data="action=start_checkout"`)として提供すれば、webhook-http-entry-point-design.md
  の署名検証を経た`event["source"]["userId"]`をそのまま認証済みuser_idとして使え、
  LIFFアプリの追加登録・IDトークン検証実装を本ventureでは省略できるという設計判断を行った。
  course-set-pashaのcheckout_session.py(`build_checkout_session_params()`)を参考に
  `prototype/checkout_session.py`を新規実装し(LIFF依存の`create_checkout_session()`相当は
  本venture不要のため実装せず、パラメータ組み立て純粋関数のみ)、テスト6件を追加した。
  あわせて、CI設定(`.github/workflows/aircon-pasha-tests.yml`)がフェーズ26でテスト
  モジュール名を`test_cloud_function_webhook`・`test_post_generation_checks`の2本に
  ハードコードしたまま、フェーズ102前後で追加された`test_deletion_candidate`・
  `test_stripe_dispatch`・`test_stripe_webhook`・`test_user_id_linking`がCI上で
  実行されないまま放置されていたことに気づき、`unittest discover`方式に変更して解消した
  (ci-setup.md追記)。prototype配下全テストを`python3 -m unittest discover -p
  "test_*.py" -v`で実行し178件全件パス(既存171件+新規7件)、schema/validate_test_cases.py
  も9件全件パスを確認した。`dispatch_webhook_events()`への`postback`種別振り分け・
  `process_postback_event()`本体の実装、実Stripe Checkout Session作成API呼び出しは
  次回以降の課題として残した(承認不要)。次回は上記残課題への着手、または(B)期間到達
  判定用の日次スケジューラ設計を優先候補とする。
- フェーズ130(2026-08-27 21:00 UTC): フェーズ129の申し送り(次回優先候補1点目)に対応し、
  trial-end-notification-design.mdで仮置きしていたトライアル開始起点(初回生成成功時)を
  本venture専用ドキュメントとして正式に確定した(trial-start-anchor-decision.md新規作成)。
  course-set-pashaのtrial-start-anchor-decision.md(フェーズ100)と同じ「初回生成成功時」
  という結論を、本venture固有のユーザー動線(フォーム提出→LINE連携→初回生成)に照らして
  個別に再確認し、動線の順序差(本ventureはフォーム提出が先、course-set-pashaはfollowが先)
  が結論に影響しないことを確認した上で確定した。pricing-plan.mdの「導入から14日間」を
  「初回の作業完了報告生成成功から14日間」に表現統一し、trial-end-notification-design.mdの
  「仮置き」表現・6節の未解決課題を解消済みとして反映した。ドキュメント整備のみで
  `prototype/`への実装・Firestoreフィールド追加・外部接続はいずれも次回以降の課題として
  残した(承認不要)。次回はフェーズ129の申し送り2点目だった決済導線設計の着手、または
  (B)期間到達判定用の日次スケジューラ設計を優先候補とする。
- フェーズ129(2026-08-27 20:00 UTC): フェーズ128「未検証・残課題」2点目
  (`usage_counter`側の`upgraded_at`書き込み配線は、本venture側にまだトライアル終了通知の
  実装自体が無いため対象外、という積み残し)に対応し、本venture未着手だったトライアル終了
  通知を設計した(trial-end-notification-design.md新規作成)。course-set-pashaの
  trial-end-notification-design.md(フェーズ99)を参考に、pricing-plan.mdの二重条件
  (期間14日・生成回数10回のいずれか早い方)に基づくトリガー条件・通知文言案・トライアル終了後の
  生成一時停止方針を整理した。本venture固有の差異として、(1)trial-start-anchor-decision.md
  相当の起点確定ドキュメントが本venture未作成のため、course-set-pashaフェーズ100の結論
  (初回生成成功時起点)を同じ理由でそのまま仮置きとして採用した、(2)「浮いた作業時間の目安」
  相当の試算(course-set-pashaのcontent-generation-time-estimate.md相当)が本venture未作成の
  ため通知文言からは今回除外した、(3)決済導線設計(course-set-pashaのcheckout-initiation-flow-
  design.md相当)も本venture未着手のためCTAリンクの具体的な実現方式は未確定のプレースホルダ
  とした、という3点を明記した。いずれもドキュメント設計のみで、`prototype/`への実装・
  Firestoreフィールド追加・外部接続は次回以降の課題として残した(ドキュメント整備のみのため
  承認不要)。次回はtrial-start-anchor-decision.md相当の本venture専用ドキュメント作成による
  (1)の解消、または決済導線設計の着手による(3)の解消のいずれかを優先候補とする。
- フェーズ128(2026-08-27 18:00 UTC): フェーズ127の残課題だった`checkout.session.completed`
  受信配線を設計・実装した(checkout-session-completed-handling-design.md新規作成)。
  user-account-linking-design.md 4節のとおり本ventureはCheckout Session作成時点で
  `client_reference_id`へ既知の`user_id`をそのまま設定できる前提のため、
  course-set-pashaの`handle_checkout_session_completed()`とほぼ同じ処理をそのまま
  踏襲しつつ、本venture固有の安全策として対応する`user_profile`が存在しない場合
  (想定外の順序でCheckout Sessionが作成された異常系)は書き込みを行わず
  `error="user_profile_not_found"`として区別する分岐を追加した。あわせて
  `stripe_customer_id → user_id`の逆引きを担う`make_resolve_user_id()`を新設し、
  `user_id_linking.py`の`UserProfileStoreProtocol`/`InMemoryUserProfileStore`に
  `set_stripe_customer_id()`・`get_user_id_by_stripe_customer_id()`を追加した。
  `receive_stripe_webhook()`に`user_profile_store`引数を追加し、
  `checkout.session.completed`は`dispatch_stripe_event()`ではなく
  `handle_checkout_session_completed()`へ振り分けるよう分岐した(course-set-pashaの
  `receive_stripe_webhook()`と同じ方針)。テスト12件追加(`checkout.session.completed`で
  紐付けた`user_id`を後続の`customer.subscription.deleted`が正しく逆引きできることを
  確認する一気通貫テストを含む)、`prototype/`配下全テスト実行で171件全件パス
  (既存159件+新規12件)、`schema/validate_test_cases.py`も9件全件パスを確認した。
  実Stripeアカウント接続時のCheckout Session作成(`client_reference_id`設定)自体・
  `stripe_customer_id → user_id`逆引きストアの実Firestore実装はいずれも実接続後の
  課題として残る。実接続・課金・外部公開を伴わないコード実装のみのため承認不要。
- フェーズ127(2026-08-27 17:00 UTC): フェーズ126の申し送り通り、Stripe WebhookのHTTP
  エントリポイント本体を設計・実装した。course-set-pashaのstripe-webhook-http-entry-point-
  design.md(フェーズ95)の初期版(`checkout.session.completed`受信配線を含まない範囲)を
  参照し、stripe-webhook-http-entry-point-design.mdとして本venture向けに新規作成した
  (本venture固有の留意点として、user-account-linking-design.mdの連携コード方式は
  course-set-pashaの`client_reference_id`方式と異なり`checkout.session.completed`受信配線が
  別途必要になる点を「残課題」に明記)。`prototype/stripe_webhook.py`に
  `StripeWebhookReceiverResult`・`receive_stripe_webhook()`を追加し、既存の
  `verify_stripe_signature()`(フェーズ125)と`stripe_dispatch.dispatch_stripe_event()`
  (フェーズ126)を薄く結線した(署名検証失敗時は401、JSONパース失敗・非dictは400、
  それ以外は`dispatch_stripe_event()`に委譲し200)。`prototype/test_stripe_webhook.py`に
  `ReceiveStripeWebhookTest`としてテスト5件を追加し(署名不正時401・dispatch未呼び出しの
  確認を含む)、`prototype/`配下の全テスト実行で159件全件パス(既存154件+新規5件)、
  `schema/validate_test_cases.py`も9件全件パスを確認した。`main(request)`相当の実配線・
  `checkout.session.completed`対応・`resolve_user_id`の実装はいずれも未着手のまま
  次回以降の課題として残る(design「残課題」参照)。実接続・課金・外部公開を伴わない
  コード実装のみのため承認不要。
- フェーズ126(2026-08-25 04:00 UTC): フェーズ125の申し送り通り、Stripe Webhookイベント種別
  ディスパッチ設計に着手した。course-set-pashaのstripe-webhook-event-dispatch-design.md
  (フェーズ94)と同一の方針(`customer` → `user_id`解決を`resolve_user_id`として外部注入、
  対応3種別`customer.subscription.deleted/created/updated`のみ処理し他は`ignored_types`に
  記録)を`stripe-webhook-event-dispatch-design.md`として本venture向けに新規作成した。
  course-set-pasha版は設計のみで留まっていたが、本ventureでは同一フェーズ内で
  `prototype/stripe_dispatch.py`に`dispatch_stripe_event()`・`StripeDispatchResult`を
  実装し(既存の`deletion_candidate.py`の3関数をそのまま呼び出す構成)、
  `prototype/test_stripe_dispatch.py`にテスト13件を追加した(3種別の正常系、対象外type、
  customer未解決、`created`欠落/非数値/bool混入、`updated`のstatus別分岐)。`prototype/`
  配下の全テスト実行で154件全件パス(既存141件+新規13件)を確認した。実Stripeアカウント
  接続・Webhookエンドポイント登録・`resolve_user_id`の実ストア実装(実Firestoreクエリ)は
  引き続きスコープ外(design 5節)。実接続・課金・外部公開を伴わないコード実装のみのため
  承認不要。次回はHTTPエントリポイント本体(`receive_stripe_webhook()`、
  `verify_stripe_signature()`と`dispatch_stripe_event()`を結ぶ薄い配線、course-set-pashaの
  stripe-webhook-http-entry-point-design.md フェーズ95相当)、またはllm-quality-
  verification-plan.mdに残る未確定事項(実測前提のため引き続き着手不可)以外で前進可能な
  領域を検討する。
- フェーズ125(2026-08-25 02:00 UTC): フェーズ124の申し送り通り、Stripe Webhook受信口自体の
  設計(署名検証方式)に着手した。course-set-pashaのstripe-webhook-signature-verification-
  design.md(フェーズ93)と同一のアルゴリズム(`Stripe-Signature`ヘッダのt/v1解析、
  HMAC-SHA256署名比較、300秒のタイムスタンプ許容範囲チェック、v1複数時のシークレット
  ローテーション対応、v0無視)を本venture向けに`stripe-webhook-signature-verification-
  design.md`として新規作成した。実Stripeアカウント接続・Webhookエンドポイント登録なしでも
  机上実装・テスト可能な部分のみを対象とし、`prototype/stripe_webhook.py`に
  `verify_stripe_signature()`を新規実装、`prototype/test_stripe_webhook.py`にテスト7件
  (正常系、ヘッダ欠落・不正形式、署名不一致、許容範囲外〈過去・未来〉、シークレット
  ローテーション、v0のみの旧方式)を追加した。`prototype/`配下の全テスト実行で141件全件
  パス(既存133件+新規8件)を確認した。実Stripe
  Webhookイベント種別ディスパッチ・HTTPエントリポイント本体(`receive_stripe_webhook()`
  相当)・`resolve_user_id`(`stripe_customer_id → user_id`解決)は本フェーズのスコープ外の
  まま残る(design「残課題」参照)。実接続・課金・外部公開を伴わないコード実装のみのため
  承認不要。次回はStripe Webhookイベント種別ディスパッチ設計(course-set-pashaの
  stripe-webhook-event-dispatch-design.md フェーズ94相当)、またはllm-quality-
  verification-plan.mdに残る未確定事項(実測前提のため引き続き着手不可)以外で前進可能な
  領域を検討する。
- フェーズ124(2026-08-25 01:00 UTC): stripe-cancellation-deletion-candidate-trigger-design.md
  (削除候補化トリガーの関数設計)「未解決事項・次の課題」に残っていた「本ドキュメント自体は
  プロトタイプ関数の設計のみで、prototype/配下への実コード化・テスト追加は次回以降の候補」
  に対応した。course-set-pasha/prototype/deletion_candidate.py(フェーズ91)と同一の判定
  ロジックを踏襲しつつ、本venture向けのドキュメント参照・コメントに調整した
  `prototype/deletion_candidate.py`(`mark_deletion_candidate_on_subscription_deleted()`・
  `clear_deletion_candidate_on_subscription_reactivated()`・`list_deletion_candidates()`の
  3関数、`InMemoryProfileDeletionCandidateStore`)を新規作成し、
  `prototype/test_deletion_candidate.py`にテスト12件を追加した(course-set-pasha版と同じ
  観点: 365日後への設定・最新解約日での上書き・他ユーザー非干渉・再契約時のクリアと冪等性・
  now以前/以降の境界値・複数候補のuser_id昇順ソート)。`prototype/`配下の全テスト実行で
  133件全件パス(既存121件+新規12件)を確認した。実Stripe Webhook受信エンドポイント自体
  (署名検証・イベント種別ディスパッチ)は引き続き未設計のまま、実Stripeアカウント接続後の
  課題として残る(design 5節)。実接続・課金・外部公開を伴わないコード実装のみのため承認不要。
  次回はStripe Webhook受信口自体の設計(署名検証方式・エンドポイントURL)、または
  llm-quality-verification-plan.mdに残る未確定事項(実測前提のため引き続き着手不可)以外で
  前進可能な領域を検討する。
- フェーズ123(2026-08-25 00:00 UTC): フェーズ122の申し送り通り、オーナーの初回コンタクト
  承認可否を待つ間に前進可能な領域として、決済手数料以外の周辺コスト項目の再確認に着手した。
  unit-economics-estimate.mdの粗利率試算がこれまで決済手数料・Firestore原価・LLM API原価の
  3要素のみで、tech-stack.mdが採用方針とするGCP Cloud Functions自体の実行課金(呼び出し回数・
  実行時間)が一度も試算に含まれていなかった点に気づいた。WebSearchでCloud Functions(第1世代)の
  公開料金情報(無料枠: 呼び出し200万回/月・400,000 GB秒・200,000 CPU秒、超過分は100万回
  あたり0.4米ドル)を確認し、想定規模(最大1,000業者、繁忙期対応プラン上限を全員が毎月
  使い切る極端な前提でも15万回/月程度)では無料枠内に収まる見込みが高いことを試算した
  (unit-economics-estimate.md「Cloud Functions実行課金の原価試算」新設)。実行メモリ・実測
  実行時間に基づく厳密な試算は実装・実測後の課題として残した。ドキュメント整備のみで
  実装・課金・外部接続は伴わない。次回はllm-quality-verification-plan.mdの残る未確定事項
  (不合格基準の緩め・厳しめ調整、temperatureパラメータ選定、いずれも実測が前提のため
  引き続き着手不可)以外で前進可能な領域を検討するか、オーナーの初回コンタクト承認可否を
  待つ間の他の未着手領域を探る。
- フェーズ122(2026-08-24 18:00 UTC): フェーズ121で申し送った次点候補のうち、
  llm-quality-verification-plan.mdの「残る未確定事項」3点目(検証結果の記録先が未確定)に
  対応した。フェーズ118で作成済みのllm-quality-verification-results-template.mdが既に
  記録先・記入方法・記録表様式を確定していたことを確認し、当該項目を「解消済み」として
  llm-quality-verification-plan.md側に取り消し線付きで反映した(参照先の追記のみで、
  新たな設計判断は伴わない整合作業)。これにより実LLM接続承認後にすぐ着手できる状態の
  ドキュメント整備は一通り出尽くした。残る未確定事項2点(不合格基準の緩め・厳しめ調整、
  temperatureパラメータ選定)はいずれも実測が前提のため、引き続きAPIキー取得・課金の
  オーナー承認待ち。次回はcandidate-readiness-summary.md(フェーズ106)に残る実ヒアリング待ち
  事項以外で、初回コンタクト承認可否を待つ間に前進可能な領域(例: subscription-billing-
  cost-estimate.mdの決済手数料以外の周辺コスト項目の再確認等)を検討する。
- フェーズ121(2026-08-24 11:00 UTC): フェーズ112でdata-retention-policy.mdの「今後の課題」に
  残していた「legal-notices-draft.md 2.4節への本方針の要旨反映(未着手)」に対応した。
  data-retention-policy.mdで確定済みの保存期間ポリシー(トライアル中・有料プラン中は保有継続、
  Stripe解約から1年保有後に削除候補化、LINEブロックのみでは削除起点にならない、削除候補化後は
  LINE pushまたはメールでの最終確認を経てから削除、連絡不能な場合は運営者が個別判断)の要旨を
  legal-notices-draft.md 2.4節に反映し、詳細はdata-retention-policy.mdを参照する形に更新した。
  あわせてdata-retention-policy.md側の「今後の課題」該当項目を解消済みとして記録した。
  (2026-08-23付フェーズ115〜120はgit logを参照。フェーズ120でsubscription-billing-cost-
  estimate.mdの決済手数料3.6%一次情報確認まで完了しており、本フェーズが着手可能な範囲での
  ドキュメント整合作業として残っていた最後の明示的な積み残しだった)。ドキュメント整備のみで
  実装・課金・外部接続は伴わない。次回はcandidate-readiness-summary.md(フェーズ106)に残る
  未確認事項(スタッフ数5名以下の直接確認等、実ヒアリング待ち)以外の未着手領域として、
  llm-quality-verification-plan.mdの「残る未確定事項」(検証結果の記録先は既にフェーズ118で
  テンプレート作成済みのため当該記述の更新)、またはオーナーの初回コンタクト承認可否を待つ間の
  他領域の前進を検討する。
- フェーズ114(2026-08-23 17:00 UTC): フェーズ111「design『残課題』に残っていたもう1点
  (`dispatch_webhook_events()`、3つのイベント種別への振り分け経路自体)は未着手のまま残る」に
  対応した。`prototype/cloud_function_webhook.py`に`DispatchResult`(dataclass)・
  `dispatch_webhook_events()`を新規実装し、course-set-pashaの
  webhook-event-dispatch-design.mdと同じ考え方(受信した`events`配列を`event["type"]`ごとに
  各処理関数へ振り分ける単一の入口)を踏襲した。本venture固有の差異として、(1)
  course-set-pashaのtext-image束ね(`merge_text_and_photo_events()`)は本ventureに存在しない
  ため対応する処理は行わない、(2)`process_follow_event()`の引数順序が本venture版
  (`event, reply_client, *, form_link_provider`)のためcourse-set-pasha版と異なる、(3)
  messageイベントの処理条件に`profile_store`・`linking_store`・`now`が必須である
  (連携済みか未連携かの判定自体にこれらが必要なため、course-set-pashaより必須依存が多い)、
  という3点を反映した。未知の種別(postback・join等)は`ignored_types`に記録するのみで
  処理しない。テスト8件を新規作成し(follow/unfollow/message個別振り分け、必須依存未接続時の
  素通り、未知種別の記録、複数種別混在時の独立処理)、既存101件と合わせて全109件パスを
  確認した(`prototype/test_cloud_function_webhook.py`)。これによりuser-account-linking-
  design.md 3節・follow-unfollow-event-handling-design.mdで挙げられていた「未実装のまま
  残る」項目は解消され、本venture全体の残る大きな課題は実LLM/実LINE API/実Cloud Functions
  デプロイ自体(オーナー承認待ち、pending-approval.md 2026-08-23 04:00 UTC参照)のみとなった。
- フェーズ113(2026-08-23 15:00 UTC): フェーズ111・112の申し送り(follow/unfollow実装後の
  残課題2点のうちの1つ)を受け、user-account-linking-design.md 3節で設計していた
  「follow後の1:1トークで受信したテキストが連携コードか施工メモかを判定する分岐」を実装した。
  course-set-pashaのprototype/user_id_linking.pyを踏襲しつつ、本venture固有の紐付けの向き
  (design 1節: フォーム送信時点でコード発行、LINE側で受信して初めてuser_idが判明)に合わせ、
  新規prototype/user_id_linking.pyに`PendingLink`/`LinkingCodeStoreProtocol`/
  `UserProfile`/`UserProfileStoreProtocol`/`issue_linking_code_on_form_submission()`/
  `resolve_linking_code()`/`purge_expired_links()`を実装した(course-set-pasha版と異なり、
  `resolve_linking_code()`は`code`だけでなく`user_id`も受け取り、解決成功時に`user_profile`を
  新規作成するところまで一体で行う)。あわせてcloud_function_webhook.pyに
  `process_message_event()`を新設し、design 3節の分岐(連携済みなら`process_memo_event()`へ
  委譲、未連携なら受信テキストが`pending_links`の辞書引きに一致するかのみで連携コードと判定し、
  一致すれば連携完了案内、一致しなければ「先に連携コードの送信が必要です」という案内を返す)を
  実装した。design 3節の「解決失敗時の案内文言は次回以降の課題」との記載通り、連携コード自体が
  見つからない場合と未連携のまま施工メモを送った場合とで文言を区別する根拠が無いため、
  現時点では両者に同一の案内文言(`LINKING_REQUIRED_MESSAGE`)を返す仕様とした。
  test_user_id_linking.py(11件)・test_cloud_function_webhook.pyへの
  `ProcessMessageEventLinkingTest`追加(6件)含め、prototype配下の全テスト実行(101件パス)を
  確認した。design「残課題」に残っていたもう1点(`dispatch_webhook_events()`、3つのイベント
  種別への振り分け経路自体)は未着手のまま残る。次回はこちらへの着手、または連携失敗時の
  確定文言のtone-and-manner-guideline.md整合確認を優先候補とする。
- フェーズ111(2026-08-23 10:00 UTC): フェーズ110の申し送り通り、follow-unfollow-event-
  handling-design.md(フェーズ109)で設計済みだった`process_follow_event()`・
  `process_unfollow_event()`をprototype/cloud_function_webhook.pyに実装した。
  followイベントは本venture固有の「フォーム送信 → LINE友だち追加」の順序(コード発行済み)
  を反映し、course-set-pashaと異なり連携コードを発行しない固定文言のウェルカムメッセージ
  (`format_welcome_message()`、`ApplicationFormLinkProvider`/`InMemoryApplicationFormLinkProvider`
  経由でフォームURLを差し込み、未接続時はプレースホルダのまま返す)を返信する構成とした。
  unfollowイベントはdesign 2節「決定のまとめ」通り、`pending_links`・`user_profile`・
  `usage_counter`のいずれにも一切アクセスせず`handled=True`を返すだけの薄い実装とし、
  course-set-pasha版のような`linking_store`引数自体を持たせないことで「削除処理が
  存在しないこと」を構造的に保証した。design「プロトタイプ実装方針」で挙げられていた
  最低3ケース(follow正常系、form_link_provider未接続/接続時のURL差し替え、unfollow時に
  データ変更が発生しないこと)に加え、userId欠落時・イベント種別不一致時の防御的分岐も
  含めテストを追加し(test_cloud_function_webhook.py、ProcessFollowEventTest・
  ProcessUnfollowEventTest新設)、全50件パスを確認した。_demo()にもfollow/unfollow
  イベントの実行例を追加した。design「残課題」に残っていた3項目のうち、本フェーズでは
  follow/unfollow処理本体のみに着手し、(1)`dispatch_webhook_events()`(3つのイベント種別
  への振り分け経路自体)、(2)`process_message_event()`相当(follow後の1:1トークで受信した
  テキストが連携コードか施工メモかを判定する分岐、user-account-linking-design.md 3節)は
  未実装のまま残る。次回はこのうちどちらかへの着手、または候補研究の残る未確認事項
  (スタッフ数5名以下の直接確認等)の整理を優先候補とする。
- フェーズ112(2026-08-23 14:00 UTC): フェーズ108でdata-retention-policy.md作成時点では
  未設計だったため「未決定」のまま切り出していた「LINEブロック(unfollow)時の`user_profile`・
  `usage_counter`の扱い」を、その後フェーズ109・111で確定したfollow-unfollow-event-handling-
  design.mdの内容(unfollow時は`pending_links`・`user_profile`・`usage_counter`のいずれにも
  一切アクセスしない)を踏まえて更新した。保存期間ポリシー表の該当行を「保有継続」で確定させ、
  削除候補化後の最終確認(LINE push経路)の記述もブロック中は送達不可であることが確定した旨に
  更新し、「今後の課題」の該当項目を解消済みとして記録した。data-retention-policy.mdの新規作成
  ではなく、フェーズ108時点で明示的に切り出されていた残課題1点を解消する更新のみで、
  legal-notices-draft.md 2.4節への反映は引き続き未着手のまま次回以降の課題として残る。
- フェーズ110(2026-08-23 07:00 UTC): interview-rehearsal-script.mdがフェーズ104
  (customer-interview-design.mdへのQ11〈SNS絵文字質問〉新設、全13問→全14問)の反映漏れで
  古い13問構成のまま放置されていた不整合を発見・解消した。フェーズ104のREADME記載では
  「実施方法の所要時間目安・未検証の仮説・次のステップ候補の各節にあった『13問』表記も
  整合するよう更新した」とあったが、実際にはcustomer-interview-design.md自体は更新されて
  いたものの、別ファイルのinterview-rehearsal-script.mdは対象に含まれておらず、旧Q11
  (フランチャイズ向け設問)以降の番号(旧Q11→Q12、旧Q12→Q13、旧Q13→Q14)がずれたまま
  だった。想定タイムテーブル(全14問・目標13分に更新、C区分に新Q11の3.5分を追加)、
  オープニング読み上げ台本の問数表記、質問ごとの補足ト書きへの新Q11(SNS発信状況の
  一言確認→非該当ならスキップする運用)の追加、確認ポイントチェックリスト、候補3・7・10・
  12・13・14向けの調整セクション全てで番号を整合させた。あわせて、候補14(FC名物45日研修
  講師)はブログでの継続的自己発信は確認済みだがInstagram等の絵文字を使うSNSでの発信は
  未確認である点を明記し、媒体の違い(ブログかInstagram等か)を区別せず該当有無を断定
  しないよう申し送った。ドキュメント整備のみで実装・課金・外部連絡は伴わない。次回は
  follow/unfollowイベント処理(フェーズ109の申し送り)のprototype/cloud_function_webhook.py
  への実装、または候補研究の残る未確認事項(スタッフ数5名以下の直接確認等)の整理を
  優先候補とする。
- フェーズ109(2026-08-23 05:00 UTC): フェーズ108の申し送り通り、follow/unfollowイベント
  受信時の扱いを設計した(follow-unfollow-event-handling-design.md新規作成)。(1)follow時の
  ウェルカムメッセージは、本ventureはフォーム送信完了時点で既にコード発行済み
  (user-account-linking-design.md 2節)のため、course-set-pashaと異なりコードを埋め込む
  必要がなく固定文言のみで足りることを確認した。(2)unfollow時の扱いはcourse-set-pashaの
  unfollow-event-handling-design.mdを参考にしつつ、本venture固有の差異を発見した:
  `pending_links`がフォーム送信時点(まだfollowしていない段階)で発行されるため`user_id`
  フィールドを持たず、unfollowイベントからは対応する`pending_links`エントリを特定できない。
  course-set-pashaのような`delete_pending_links_for_user()`は適用できないため、本venture版は
  「何もしない(24時間の自然失効に委ねる)」という結論とした。`user_profile`・`usage_counter`・
  Stripe課金の扱いはcourse-set-pashaと同じ(保持・自動解約しない)。ドキュメント整備のみで
  実装は未着手。次回はfollow・unfollow・コード判定分岐(施工メモとの区別)をまとめて
  prototype/cloud_function_webhook.pyへ実装する作業を優先候補とする。
- フェーズ108(2026-08-23 04:00 UTC): フェーズ107のuser-account-linking-design.mdが「残課題」
  として残していた2点に対応した。(1)legal-notices-draft.md 2.4節で保留していた「契約終了後の
  データ保存期間」を、確定済みの3コレクション(`pending_links`・`user_profile`・
  `usage_counter`)を前提に整理したdata-retention-policy.mdを新規作成(course-set-pashaの構成を
  踏襲、Stripe解約日起点で1年保有後に削除候補化する方針。ただし本ventureはunfollowイベント
  処理自体が未設計のため、course-set-pashaと異なり「ブロック時の扱い」は未決定のまま明示的に
  切り出した)。(2)pending-approval.mdに、フォーム送信完了時の連携コード発行を実現するための
  Googleフォーム作成・GAS Webhookデプロイの承認待ち事項を追記(course-set-pashaの同種案件と
  同じ範囲を想定)。ドキュメント整備のみで実装・課金・外部接続は伴わない。次回はunfollow
  イベント処理設計(follow時のウェルカムメッセージ分岐と合わせた検討)、またはコード判定ロジック
  (6文字・辞書引き一致)の境界値をprototype化して机上検証する作業を候補とする。
- フェーズ107(2026-08-23 03:00 UTC): subscription-cancellation-flow-design.mdで指摘されたまま
  未設計だった「Stripe Webhookで受信した最新のプランIDへの紐づけ」、およびtech-stack.mdコンポーネント5が
  前提としていた「usage_counterのみが唯一の永続データ」という整理の不正確さに対応し、
  申込フォーム・LINE・Stripeのアカウント紐付け設計を新規作成した(user-account-linking-design.md)。
  course-set-pashaの連携コード方式(line-user-id-linking-design.md)を参考にしつつ、本ventureは
  「1.申込フォーム→2.LINE友だち追加」という順序が既に確定しているため紐付けの向きを反転させ、
  フォーム送信完了時に発行した連携コードをLINE初回メッセージで送ってもらう方式とした。あわせて、
  Stripe決済(オンボーディングのステップ6)がLINE連携完了より後に発生する本venture固有の構造を
  活かし、Checkout Session作成時に`client_reference_id`へ既知のuser_idをそのまま設定することで
  course-set-pashaのような決済後の逆引き連携コードが不要になる点を整理した。新設が必要な
  `pending_links`・`user_profile`の2コレクション(`usage_counter`と合わせ計3コレクション)を
  表形式で確定し、tech-stack.mdコンポーネント5に追記した。ドキュメント整備のみで実装・課金・
  外部接続は伴わない。次回はuser-account-linking-design.mdを前提としたdata-retention-policy.md
  (legal-notices-draft.md 2.4節で保留していた課題)の新規作成、または候補12関連・
  llm-quality-verification-plan.mdの精緻化等、オーナーの初回コンタクト承認可否を待つ間の
  他領域の前進を検討する。
- フェーズ106(2026-08-22 22:00 UTC): フェーズ104・105の申し送りだった「候補12関連」の
  確認として、candidate-longlist-draft.md(第1〜58弾)・initial-contact-message-draft.mdを
  突き合わせたところ、独立系5候補(候補1・3・7・10・12)・フランチャイズ加盟3候補
  (候補2・13・14)いずれも屋号・所在地・連絡チャネルの一次情報確認が既に完了しており、
  新規のWebSearch調査は不要と判明した。オーナーが承認可否を判断しやすいよう
  candidate-readiness-summary.mdを新規作成し、8候補の連絡チャネル確定状況・残る未確認事項
  (スタッフ数5名以下の直接確認、候補1のドメイン選択、候補7のフォーム有無)を一覧化した。
  これらの未確認事項はWebSearchでの追加調査が繰り返し頭打ちになっている(候補11・12と同傾向)
  ため、ヒアリング実施時に自然に確認する運用とする方針を記録した。ドキュメント整理のみで
  実装・課金・外部連絡を伴わない範囲にとどめた。次回はcharacter-limit-fallback-design.mdの
  残る1点(実LLM接続待ちのため引き続き着手不可)、llm-quality-verification-plan.mdの精緻化、
  またはオーナーの初回コンタクト承認可否を待つ間の他領域の前進を検討する。
- フェーズ105(2026-08-22 21:00 UTC): character-limit-fallback-design.mdの残課題3点目
  だった、LINE文字数上限(5,000文字、UTF-16コード単位)超過時のフォールバック処理の実装に
  着手した。prototype/post_generation_checks.pyに`check_message_length_within_line_limit()`
  を新設し(`_utf16_code_unit_length()`でUTF-16コード単位を算出、completion_report.body・
  care_guide.bodyをそれぞれ判定)、`run_all_checks()`に組み込んだ。エラーメッセージには
  `LENGTH_LIMIT_ERROR_PREFIX`を付与し、cloud_function_webhook.py側で他の検証エラーと
  区別できるようにした。process_memo_event()の最終フォールバック分岐で、検証エラーに
  文字数上限超過が含まれる場合は汎用のVALIDATION_FAILURE_FALLBACK_MESSAGEではなく、
  設計ドキュメント記載の例文通りの`LENGTH_LIMIT_FALLBACK_MESSAGE`(業者向け・入力メモの
  短縮を促す固定文言)を返すよう分岐した。設計方針(切り詰めは行わない)通り、上限超過時は
  部分的な内容であっても依頼者へは一切送信しない。この実装自体は純粋なテキスト処理・
  分岐ロジックであり実LLM・実LINE API接続を必要としないため、これまで「オーナー承認待ちの
  ため未着手」としていた項目のうち着手可能な部分だと判断した(course-set-pashaのStripe
  署名検証実装等と同じ考え方、実際の課金・外部送信を伴う接続作業自体は引き続き承認待ちの
  まま変更なし)。post_generation_checks.py側にサロゲートペア文字(基本多言語面外)を使った
  UTF-16コード単位カウントの境界値テストを含むテスト13件、cloud_function_webhook.py側に
  上限超過時のフォールバック文言選択を確認するテスト1件を追加し、プロトタイプ全体75件・
  schema検証9件をいずれも実行して全件パスを確認した。次回はcharacter-limit-fallback-
  design.mdの残る1点(ソフトな閾値設定の要否、実LLM接続後の生成品質検証で実測データを見て
  検討)、候補12関連、またはオーナーの初回コンタクト承認可否を待つ間の他領域の前進を検討する。
- フェーズ104(2026-08-22 18:00 UTC): フェーズ103の申し送り(tone-and-manner-guideline.md
  「未検証の仮説」2点目、sns-blog-example-observation.mdフェーズ100で確認した「独立系業者
  自身のSNS発信は絵文字を積極的に使う傾向がある」という観察が、本サービスの出力(絵文字
  不使用)への評価にどう影響するかがcustomer-interview-design.mdのヒアリング項目に未反映、
  という積み残し)に対応した。customer-interview-design.mdの「C. 内容・体験の検証」に
  質問11(普段SNSで絵文字を使って発信している業者向けに、本サービスの絵文字不使用・事務的な
  文体を「実務連絡として適切」と感じるか「素っ気ない」と感じるかを問う設問)を新設し、
  全13問→全14問に変更した(course-set-pashaの14問と同水準)。既存のD区分(導入障壁・競合の
  確認)の質問番号を11〜13から12〜14に繰り下げ、実施方法の所要時間目安・未検証の仮説・
  次のステップ候補の各節にあった「13問」表記も整合するよう更新した。tone-and-manner-
  guideline.mdの「未検証の仮説」2点目にも本反映が完了した旨を追記し、実際の回答傾向の
  確認自体は実ヒアリング実施(オーナー承認待ち)まで引き続き未検証のまま残る旨を明記した。
  ドキュメント整備のみで実装・課金を伴わない範囲にとどめた。次回は候補12関連(フランチャイズ
  加盟候補2・13・14の連絡チャネル確認要否整理)、character-limit-fallback-design.md
  「残課題」3点目(`check_message_length_within_line_limit()`のprototype/post_generation_
  checks.pyへの実装・配線、実LLM・実LINE API接続待ちのため引き続き未着手)、またはオーナーの
  初回コンタクト承認可否を待つ間の他領域の前進を検討する。
- フェーズ103(2026-08-22 15:00 UTC): フェーズ102の残課題だった「フォールバック通知文言の
  最終確定(トーン&マナーガイドラインとの整合確認)」に対応し、本ventureにまだ無かった
  tone-and-manner-guideline.mdを新設した(line-reservation-ai/tone-and-manner-guideline.mdの
  構成を踏襲)。依頼者向け文面(completion_report.body・care_guide.body)と業者向け内部
  メッセージ(接続テスト確認案内・入力不足再送依頼・フォールバック通知・解約/プラン変更案内・
  意思確認応答)の2種類を明確に区別する基本方針を軸に、これまで個別に設計してきた業者向け
  文言を一覧化して確認したところ、いずれも絵文字不使用・ですます調で統一されていたことを
  確認した。character-limit-fallback-design.mdのフォールバック通知例文(「生成結果が長く
  なりすぎたため…」)はこのガイドラインと整合しており確定文言として扱ってよいと結論し、
  同ファイルの残課題1点目を解消済みとした。あわせて、フェーズ100で確認した「独立系業者
  自身のSNS発信は絵文字を積極的に使う傾向がある」という観察が本サービスの絵文字不使用方針の
  評価にどう影響するかは、customer-interview-design.mdのヒアリング項目に未反映のままである
  ことを新たな未検証事項として記録した(次回以降の反映候補)。ドキュメント整備のみで
  実装・課金を伴わない範囲にとどめた。
- フェーズ102(2026-08-22 12:00 UTC): フェーズ101の残課題「極端に長い入力メモによる
  文字数上限(5,000文字、UTF-16コード単位)超過時のフォールバック処理」を設計した
  (character-limit-fallback-design.md新規作成)。依頼者へ直接転送される
  `completion_report.body`・`care_guide.body`は誤送信事故リスクを避けるため切り詰めて
  送信する案を採用せず、上限超過時は生成全体を失敗として扱い、業者向けにのみ固定文言の
  フォールバック通知(入力メモを短くして再送を促す)を返す方針とした。あわせて、Python
  の`len()`がUnicodeコードポイント数を返しUTF-16コード単位数と一致しない場合がある点
  (補助文字面の文字はサロゲートペアで2カウント)を実装上の注意として明記し、
  `len(text.encode('utf-16-le')) // 2`でのカウント方式を推奨した。ドキュメント設計のみで
  承認不要な範囲にとどめた。`post_generation_checks.py`への実装・配線は実LLM・実LINE API
  接続がオーナー承認待ちのため未着手。次回はフォールバック通知文言のトーン&マナー整理
  (tone-and-manner-guideline.md相当のドキュメントが本ventureに未整備のため他venture参考に
  新設するか検討)、または候補12関連・他の未着手領域の前進を検討する。
- フェーズ101(2026-08-22 09:00 UTC): フェーズ100の申し送りのうち「実LINE接続後の複数
  メッセージ送信のAPI仕様先行調査」を実施した。LINE Developers公式ドキュメント
  (Send messages、Character counting in a text)をWebSearchで確認し、(1)1回の応答
  (reply token)で送信できるメッセージオブジェクトは最大5件までであり、本ventureの
  初回生成時の最大送信数(completion_report_message・care_guide_message・
  SELF_CHECK_NOTICE_TEXTの3件)は上限内に収まること、(2)テキストメッセージ1件あたりの
  文字数上限は5,000文字(UTF-16コード単位)であることを確認した。この結果を
  first-generation-self-check-design.mdの「残課題」に記載していた「別吹き出し必須制約が
  メッセージ数上限と衝突しないか」という懸念点に反映し解消した(新設の「LINE Messaging
  API のメッセージ数・文字数上限確認」節参照)。一方、極端に長い入力メモによる文字数上限
  超過時のフォールバック処理は新たな未設計事項として残した。ドキュメント整理と公開情報の
  確認のみで承認不要な範囲にとどめた。次回は候補12(東京住まいる)の連絡先確認を継続するか、
  新たに残った文字数上限超過時のフォールバック設計に着手するか、オーナーからの初回コンタクト
  承認可否を待つ間の他の未着手領域を検討する。
- フェーズ100(2026-08-22 05:00 UTC): フェーズ99の申し送り「aircon-pasha自体の未着手領域
  (オーナーからの初回コンタクト承認可否を待つ間の別の前進策)を検討する」に対応し、
  onboarding-guide.mdの「次のステップ候補」に残っていた「ステップ3(接続テスト)省略時の
  フォールバック設計(course-set-pashaのonboarding-settings-and-self-check-design.md・
  first-generation-notice-implementation-design.md相当)の要否・内容」を検討した。
  `first-generation-self-check-design.md`を新規作成し、(1)本ventureもcourse-set-pashaと同じ
  単方向バッチ処理のため同じ設計方針(初回生成成功時のみレスポンス末尾に確認案内を1回だけ
  付記)を採用できると結論、(2)一方で本ventureの出力1・出力2(作業完了報告・お手入れ案内)は
  業者がそのままコピー&ペーストで依頼者(エンドカスタマー)へ転送する運用が正規ルートである
  (course-set-pashaのSNS投稿文はオーナーが一手間置いてから投稿する)ため、確認案内を
  `completion_report.body`等の転送されうるフィールド内部に混入させることは「依頼者への
  誤送信事故」に直結する本venture固有のリスクである点を明記し、確認案内は必ず別メッセージ
  (別吹き出し)としてレスポンス組み立て時に付加する設計を必須要件とした、(3)本ventureは
  屋号・エリア設定項目自体が無いため、course-set-pashaにあった「未設定項目案内」の分岐は
  不要と整理した。`usage_counter`への`first_generation_notice_sent`フィールド追加案・
  疑似コードもcourse-set-pashaのパターンを踏襲する形で示したが、実装はFirestore・LINE API
  接続がオーナー承認待ちのため未着手のまま残す。ドキュメント整理のみで承認不要な範囲に
  とどめた。次回は候補12(東京住まいる)の連絡先確認を継続するか、実LINE接続後の複数メッセージ
  送信のAPI仕様(本ドキュメント「残課題」参照)を先行調査するか、オーナーからの初回コンタクト
  承認可否を待つ間の他の未着手領域を検討する。
- フェーズ99(2026-08-22 01:00 UTC): フェーズ98の申し送りのうち「屋号・ドメイン類似による
  誤結合」教訓の他venture横展開を進めた(もう一方の申し送りだったllm-quality-verification-
  plan.mdの他venture展開は、直前の定例更新でline-reservation-aiにも作成済みとなり両venture
  で完了している)。course-set-pasha・line-reservation-aiのinterview-candidate-selection-
  criteria.mdに、aircon-pashaの候補1・7・8・12で4件連続発生した「WebSearchのAI要約が類似の
  屋号・ドメインを持つ無関係な別会社の情報を候補の情報として誤って返す」事例と、その対策
  (公式ドメイン・掲載ページURLと情報源URLの一致確認を必須手順とする、一致しない情報は
  「未確認」のまま残す)を、それぞれの業種(クライミングジムのチェーン展開、美容室・整体院等の
  同名店舗)に合わせて追記した。ドキュメント整理のみで承認不要な範囲にとどめた。次回は
  course-set-pasha・line-reservation-aiの実際の候補探索で、追記した注意手順が実際に機能するか
  (今後の候補調査で同種の誤結合を未然に防げているか)を確認するか、aircon-pasha自体の
  未着手領域(オーナーからの初回コンタクト承認可否を待つ間の別の前進策)を検討する。
- フェーズ98(2026-08-21 20:00 UTC): フェーズ97の申し送りのうち「実LLM接続後の生成品質検証
  設計」を前進させた。output-samples-validation.mdの「残る未検証事項」節に積み残されていた
  論点(厳守事項1・2・7・6aの遵守率、厳守事項4のデフォルト目安粒度等)を、llm-system-prompt-
  draft.mdの厳守事項1〜8・6aと突き合わせて整理し、機械チェック可能な項目(post_generation_
  checks.py・schema/validate_test_cases.pyの既存ロジックで判定可能なもの)と人手判定が必要な
  項目(効果の推測付け足しの有無等、否定の証明を機械チェックできないもの)を区別した
  `llm-quality-verification-plan.md`を新規作成した。人手判定項目は同一入力で最低3回生成し
  3回中1回でも厳守事項抵触があれば要改善とする暫定基準も定めた。ドキュメント整理のみで
  APIキー取得・課金を伴わないため承認不要な範囲にとどめ、実際のLLM API呼び出しは引き続き
  オーナー承認待ち。次回は本プランをcourse-set-pasha・line-reservation-aiにも同様の形で
  展開するか、フェーズ97のもう一方の申し送り(「屋号・ドメイン類似による誤結合」教訓の
  他venture横展開)を優先するかを判断する。
- フェーズ97(2026-08-21 19:00 UTC): フェーズ96の申し送り通り、候補12(東京住まいる/
  tokyo-smile.jp)の連絡先確認をtokyo-smile.jpドメイン限定のWebSearchで再試行した
  (candidate-longlist-draft.md第五十八弾)。運営会社(株式会社アクシル、東京都千代田区
  麹町、代表・永澤史博氏、2015年3月設立)を一次情報で再確認した上で、tokyo-smile.jpの
  トップページ自体に申込フォームが組み込まれており、フォーム送信後にスタッフから折り返し
  連絡が来る方式であることを新たに確認した。専用の電話番号・メールアドレスは
  引き続き未特定(WebFetchのegress制約でtokyo-smile.jp本体を直接閲覧できないため)だが、
  初回コンタクト手段としては「トップページ申込フォーム」という具体的な経路が確定した。
  無関係な別会社(tokyo-smile.co.jp、株式会社東京スマイル)の電話番号・会社概要を候補12の
  ものと誤認しないよう改めて注意喚起した上で、initial-contact-message-draft.mdの候補12の
  記載を更新した。これにより独立系候補(候補1・3・7・10・12)は全件で何らかの連絡チャネルが
  判明した状態に達した。次回は「屋号・ドメイン類似による誤結合」の教訓の他venture(course-
  set-pasha・line-reservation-ai)への横展開要否の検討、またはオーナーからの初回コンタクト
  承認可否を待つ間の他の未着手領域(実LLM接続後の生成品質検証設計等)の前進を優先する。
- フェーズ89(2026-08-21 02:00 UTC): candidate-longlist-draft.md第五十五弾の申し送り通り、
  候補1(rhinohands.com/リノハンズ)の運営者名確認をWebSearchで再試行した。運営者名が
  「永岡裕隆」(店長・代表、32歳、ハウスクリーニング歴3年、作業実績3000件以上)、所在地が
  「熊本県熊本市中央区下通1-3-8」であることを複数の自社ページ(company-overview/、
  greeting/等)のスニペット要約の一致により確認した。従業員数の直接的な一次情報は
  得られなかったが、rhinohands.com/partner/「協力店募集中」ページの存在から、自社雇用の
  多数スタッフではなく外部協力店との提携モデルである可能性が示唆され、必須条件
  (スタッフ数5名以下)への該当を支持する間接傍証と評価した。候補1は独立系候補の中で
  最も情報が整った候補となったため、次回は候補10・12のスタッフ数確認、または独立系候補の
  情報充足を踏まえた初回コンタクト文面の下書き着手条件の再確認のいずれかを優先する。
  詳細はcandidate-longlist-draft.md第五十六弾参照。
- フェーズ88(2026-08-20 23:59 UTC): candidate-longlist-draft.md第五十四弾の申し送り通り、
  独立系候補のスタッフ数(5名以下)確認について「求人情報・口コミ等の間接的な手がかり」への
  探索軸切り替えを候補7(Clean Labo)・候補3(快線屋)で試行したが、いずれも自社の求人掲載は
  見つからず新情報の増分はなかった(第五十五弾参照)。一方で候補1(rhinohands.com)について
  検索したところ、屋号「リノハンズ」・対応エリア(熊本県・福岡県南部)という副産物的な新情報を
  確認できた(運営者名候補「永岡」・スタッフ数は依然未確認、いずれもスニペット経由で
  一次情報未確認)。求人情報の有無という間接軸自体は候補7・3で早々に頭打ちとなったため、
  次回は候補1の運営者名・スタッフ数確認を優先するか、候補研究以外の未着手領域(初回
  コンタクト文面の下書き着手条件の再確認)へ切り替えるかを判断する。詳細は
  candidate-longlist-draft.md第五十五弾参照。
- フェーズ87(2026-08-20 22:00 UTC): course-set-pasha・line-reservation-aiには既にある
  「申込からLINE公式アカウントでの生成開始まで」を整理したオンボーディングガイドが本ventureに
  未作成だったギャップに対応し、onboarding-guide.mdを新規作成した。course-set-pashaの構成を
  踏襲しつつ、本ventureの出力1・出力2は依頼者本人1名への直接報告・案内でありSNS投稿を含まない
  ため(llm-system-prompt-draft.md・schema/output.schema.jsonを確認し、屋号・エリアを反映する
  フィールドが存在しないことを本フェーズで確認)、course-set-pashaの「ジム名・地域名の初期登録
  (任意)」ステップに相当する項目が本ventureには存在しない点を明記し、他venture比でオンボー
  ディングが最も軽量である旨を整理した。
- フェーズ86(2026-08-20 20:00 UTC): 候補研究がegress制約で3課題(候補3・8・9)とも
  一次情報未到達で行き詰まっていたため、今回は研究を離れコード側を前進させた。
  prototype/post_generation_checks.pyに、厳守事項4関連の追加ヒューリスティックチェック
  check_next_recommended_date_history_care_guide_consistencyを実装した。既存の
  check_next_recommended_date_estimate_consistencyが本文(打消し文言)側との整合を
  見るのに対し、新チェックはcare_guide.next_recommended_date_is_estimate=false
  (メモ由来の具体的な次回目安)と主張しながらhistory_row.next_recommended_dateが
  空という構造化データ側の不整合を検出する。run_all_checksに組み込み、テスト4件を
  追加して全19件パス(webhook側30件も回帰なし)。
- フェーズ1(2026-08-09 13:00 UTC): venture新規作成。ideas.mdの原案(2026-08-09 06:00 UTC)を
  ベースに、市場調査の一次整理(market-research.md)とMVPの入出力フォーマット草案
  (mvp-flow-draft.md)を作成した。course-set-pasha(ボルダリングジム向け同種サービス)で
  確立した「メモ入力→複数下書き生成」のMVP設計パターンを踏襲しつつ、対象業種固有の
  差異(号数・機種系統・防カビコート・冷媒/電気系統への言及回避)を反映した。
- フェーズ2(2026-08-09 14:00 UTC): LLM生成エンジンのシステムプロンプト草案
  (llm-system-prompt-draft.md)を作成した。course-set-pashaの厳守事項リスト形式を踏襲し、
  「冷媒・電気系統への専門的助言を行わない」「メモに無い効果を推測で付け足さない」等を
  厳守事項として明文化した。構造化出力(JSON Schema)については方針のみ整理し、
  実ファイルの作成は次回以降の課題とした。
- フェーズ3(2026-08-09 15:00 UTC): 構造化出力スキーマ(schema/output.schema.json)を
  作成した。llm-system-prompt-draft.mdの方針通り、course-set-pashaのstatus分岐
  (generated/out_of_scope/insufficient_input)パターンを踏襲しつつ、history_rowは
  course-set-pashaのような配列化はせず単一オブジェクトのままとした(1メモ=1件の訪問施工が
  前提のため)。厳守事項1(冷媒・電気系統への言及回避)の検証用フィールドとして
  completion_report.mentions_refrigerant_or_electricalを、厳守事項4(次回推奨時期が
  一般的目安か入力メモ由来かの区別)の検証用フィールドとしてcare_guide.
  next_recommended_date_is_estimateを追加した。python3のjson.loadで構文検証済み
  (実LLM出力での適合性検証は未実施)。
- フェーズ4(2026-08-09 16:00 UTC): 期待JSON出力サンプル(status別5パターン、
  output-samples-validation.md)と机上バリデータ(schema/validate_test_cases.py)を作成した。
  course-set-pashaのvalidate_test_cases.pyと同じ簡易バリデータ方式を踏襲しつつ、本venture
  固有のクロスフィールドルールとして、care_guide.next_recommended_date_is_estimateが
  false(入力メモに次回推奨時期の記載あり)の場合はhistory_row.next_recommended_dateが
  null不可であることの検証を追加した。5件中5件パスを確認(python3実行済み、実LLM検証は未実施)。
- フェーズ5(2026-08-09 17:00 UTC): 料金プラン・無料トライアル条件の仮決め(pricing-plan.md)
  を作成した。course-set-pashaのプラン設計方針を踏襲しつつ、market-research.mdの利用量見積もり
  (個人事業主で月60〜100件程度)を踏まえ、course-set-pashaより一桁多い生成回数を前提とした
  3プラン(基本料+従量課金の併用)を設計した。繁忙期(梅雨〜夏)の季節性が強い業種のため、
  月固定枠の超過分は従量課金で吸収する設計とし、繰越の要否・従量単価の妥当性は未検証事項として
  整理した。
- フェーズ6(2026-08-09 18:00 UTC): 実在のエアコンクリーニング業者・関連情報サイトの
  公開情報をWebSearchで観察し(sns-blog-example-observation.md新規作成)、
  llm-system-prompt-draft.mdの厳守事項3(動作確認への言及)・厳守事項4(次回推奨時期の
  デフォルト目安の粒度、自己分解洗浄リスクの注意喚起の具体的方向性)に反映した。
  個人事業主・独立系業者に絞った実例は今回も直接は見当たらず、業界大手・情報サイトの
  解説記事が中心の観察に留まった(course-set-pashaのsns-tone-research.mdと同じ傾向)。
- フェーズ7(2026-08-09 20:00 UTC): 想定顧客ヒアリング設計(customer-interview-design.md)を
  新規作成した。course-set-pashaのヒアリング設計方針(目的→対象選定→質問項目→実施方法→
  留意点)を踏襲しつつ、本venture固有の論点(pricing-plan.mdの季節性・従量課金設計の妥当性、
  llm-system-prompt-draft.mdの厳守事項1(冷媒・電気系統への言及回避)の現場実務との整合性、
  独立系業者とフランチャイズ加盟業者の導入意欲の差)を反映した全13問の質問案を整理した。
  対象は独立系4〜5件・フランチャイズ加盟2〜3件・複合メニュー業者2件の計8〜10件を想定。
  実在業者への連絡はオーナー承認が必要な範囲のため、設計のみに留めた。
- フェーズ8(2026-08-09 21:00 UTC): ヒアリング対象候補の選定基準・情報源
  (interview-candidate-selection-criteria.md)を新規作成した。course-set-pasha・
  line-reservation-aiの同名ドキュメントの構成(必須条件→望ましい条件→除外条件→情報源→
  選定プロセス)を踏襲しつつ、本venture固有の除外条件(全国チェーン直営・コールセンター
  一括受注で現場作業員個人が報告文作成主体でない業者)と情報源(くらしのマーケット等の
  作業依頼マッチングサイトの公開プロフィール)を追加した。実在業者の特定・連絡は
  オーナー承認が必要な範囲のため、選定方法の設計のみに留めた。
- フェーズ9(2026-08-10 00:00 UTC): interview-candidate-selection-criteria.mdの選定基準に
  沿って、WebSearchで実在の独立系・フランチャイズ加盟エアコンクリーニング業者の公開情報を
  観察し、候補ロングリスト第一弾(candidate-longlist-draft.md)を作成した。独立系2件
  (rhinohands.com運営者、hello-osouji.com運営者)・フランチャイズ加盟1件(篠崎昌則オーナー、
  おそうじ本舗)を候補として記録し、除外条件に該当する可能性が高い大手展開アカウント
  (おそうじドットコム)は候補から除外、設置作業中心で必須条件(分解洗浄)への該当が未確認の
  アカウント(エア魂女子)は保留とした。候補1・3は屋号・所在エリア・スタッフ数(必須条件)が
  未確認、複数メニュー展開のハウスクリーニング業者区分は未着手のため、次回以降の探索課題として
  残った。
- フェーズ10(2026-08-10 02:00 UTC): candidate-longlist-draft.mdの「未確認・次回への申し
  送り」に沿って、候補1・3の会社概要確認、候補2と同区分のフランチャイズ加盟オーナー追加
  探索、複数メニュー展開のハウスクリーニング業者区分の探索をWebSearchで継続した(第二弾)。
  候補1(rhinohands.com)は所在地(熊本市中央区下通)を確認できた一方、協力会社募集ページの
  存在から必須条件(スタッフ数5名以下)への該当が「要精査」と判明、候補3(hello-osouji.com)
  は屋号がAC販売・取付・不用品回収も扱う「ワンストップダイレクト」であることが判明し、
  必須条件(訪問分解洗浄が主力)への該当が「確認中」となったため、いずれも正式な候補確定を
  保留とした。フランチャイズ加盟区分では、候補2と同じ情報源(フランチャイズWEBリポート・
  osoujihonpo-fc.com)に金沢示野店・心斎橋店・宗像中央店の3名のオーナーインタビュー記事を
  新たに発見し、次回候補4〜6として正式化する材料を得た。複数メニュー展開区分は今回も
  大手企業のメニューページが中心で個人事業主の実例は未発見に終わった。
- フェーズ11(2026-08-10 04:00 UTC): candidate-longlist-draft.mdの申し送りに沿って、
  候補4〜6(金沢示野店・心斎橋店・宗像中央店の各オーナー)の記事本文確認を試みた(第三弾)。
  line-reservation-ai・course-set-pashaで既知のパターン通り、osoujihonpo-fc.com・
  osoujihonpo.com・各店舗独自ドメインはいずれもWebFetchがネットワークegressプロキシに
  よりブロックされ直接閲覧はできず、WebSearchのスニペットのみから所在エリア・開業時期・
  経歴を記録した。候補5(心斎橋店・田中オーナー)は「経験豊富なスタッフが充実」「国家資格
  保有スタッフ在籍」、候補6(宗像中央店・前山オーナー)は「従業員も雇用している」との記述が
  あり、いずれも必須条件(スタッフ数5名以下)への該当が疑わしいことが判明した。候補4
  (金沢示野店・山元オーナー)は所在エリア(石川県)のみ判明し開業時期・スタッフ数は不明の
  ままとした。フランチャイズ本部主導のオーナーストーリー記事は成功事例として比較的
  規模の大きい店舗を紹介している可能性がある、という示唆を得た。
- フェーズ12(2026-08-10 05:00 UTC): 前フェーズからの持ち越しだった候補1・3の必須条件
  該当確認をWebSearchで進めた(第四弾)。候補3(hello-osouji.com/ワンストップダイレクト)は
  「取り外しなし壁掛け分解洗浄」〜「取り外し完全分解洗浄」まで4段階の分解洗浄プランを主力
  メニューとして展開していることが確認でき、必須条件(訪問分解洗浄が主力)への該当が明確に
  なったため正式な候補に昇格した(残る不確定要素はスタッフ数のみ)。候補1(rhinohands.com)は
  会社概要ページの存在・店主名・所在地(熊本市中央区下通、既存記録と一致)を再確認できたが、
  協力会社体制の規模感(スタッフ数5名以下への該当)は今回も新情報が得られず「要精査」の
  まま持ち越しとなった。会社概要ページ本文の詳細はline-reservation-ai・course-set-pashaと
  同様にWebFetchがネットワークegressプロキシによりブロックされ直接閲覧できなかった。
- フェーズ13(2026-08-10 06:00 UTC): 候補1・3の必須条件(スタッフ数5名以下)確認を
  WebSearchでさらに進めた(candidate-longlist-draft.md第五弾)。候補1(rhinohands.com)は
  運営法人「リノビー合同会社」(熊本県登記)の存在を新たに確認できたが、店長名の表記揺れ
  (永岡裕隆/永岡浩貴)や合同会社=必ずしも複数名体制を意味しないことから、スタッフ数の
  確定には至らず「要精査」を継続した。候補3(hello-osouji.com)は運営主体が新潟県長岡市の
  「快線屋」であることが判明したが、快線屋自体の会社概要・代表者・従業員数はWebSearchでは
  特定できず、こちらも持ち越しとなった。候補1・3ともcurama.jp等の詳細ページ本文は
  WebFetchがネットワークegressプロキシによりブロックされ直接閲覧できなかった。
- フェーズ14(2026-08-10 08:00 UTC): 候補1のエキテン掲載情報・候補3の運営主体「快線屋」の
  会社概要をWebSearchで確認した(candidate-longlist-draft.md第六弾)。候補1は「女性スタッフも
  在籍」との記述から店長以外に少なくとも1名以上のスタッフがいることが裏付けられた一方、
  エキテン掲載の所在地(熊本市東区上南部)が会社概要ページの所在地(熊本市中央区下通)と
  異なる点が新たに判明し、複数拠点運営の可能性(必須条件との関係で要確認)が浮上した。
  候補3(快線屋)は長岡商工会議所の会員データベース等を確認したが該当情報は見つからず、
  3回連続で会社概要の特定に至らなかった。
- フェーズ15(2026-08-10 09:00 UTC): 候補1の所在地表記の相違(熊本市東区上南部 vs
  熊本市中央区下通)を優先確認した(candidate-longlist-draft.md第七弾)。運営元が
  rhinohands.com・rhinohands.jpの2ドメインを使い分けており、外部掲載媒体(エキテン・
  くらしのマーケット・ミツモア等)は軒並みrhinohands.jp側の住所を採用していることが
  判明。複数拠点運営というより旧住所または用途違いの可能性が高いとみられるが、必須条件
  (スタッフ数5名以下)への該当は依然「要精査」。候補3(快線屋)は3回連続で会社概要が
  特定できなかったため、申し送り通り同じ検索の繰り返しをやめ、curama.jp等の
  マッチングプラットフォーム経由の代替候補探索に切り替えたが、今回は新規候補の特定には
  至らなかった。
- フェーズ16(2026-08-10 10:00 UTC): 「次にやること」2点目だった、候補3(快線屋)の代替
  探索をcurama.jp(くらしのマーケット)のエアコンクリーニングカテゴリ掲載事業者一覧から
  WebSearchで実施した(candidate-longlist-draft.md第八弾)。「【完全自社対応】業界歴15年の
  店長が訪問いたします」を掲げるClean Labo(クリーンラボ、代表 森下将也)を候補7(暫定)、
  ペット・子供向けの安全性を個人色強く訴求する店長プロフィールの事業者を候補8(暫定)として
  発見した。候補7は同名「クリーンラボ」を名乗る事業者が福井・埼玉・石川に複数存在し掲載店の
  拠点特定が未了、候補8は屋号がスニペットにより「ハウスクリーニング幸せの種」「猫の手」と
  表記が割れており真偽確認が必要なため、いずれも正式な候補への昇格は次回以降に持ち越した。
  curama.jp掲載ページ本文はcourse-set-pasha・line-reservation-aiと同様WebFetchが
  ネットワークegressプロキシによりブロックされ直接閲覧できず、WebSearchのスニペットの
  範囲内での記録にとどまった。
- フェーズ17(2026-08-10 12:00 UTC): 「次にやること」1点目だった、候補7(Clean Labo/
  森下将也)の掲載店舗IDの特定をWebSearchで進めた(candidate-longlist-draft.md第九弾)。
  第八弾で記録した店舗ID 630456198は同名別事業者(店長 鈴木健介、屋号「一人一魂」)の
  誤記載だったと判明し、森下将也の店舗IDは544318702が正しいと訂正した。あわせて拠点が
  熊本市であることも判明し、候補1(rhinohands.com/jp)と同一エリアであることが新たに
  分かった。候補8の確認は今回は着手せず持ち越し。curama.jp掲載ページ本文はこれまで通り
  WebFetchがネットワークegressプロキシによりブロックされ直接閲覧できず、WebSearchの
  スニペット範囲内での確認にとどまる。
- フェーズ18(2026-08-10 13:00 UTC): 「次にやること」2点目だった、候補8の屋号表記揺れ
  (「ハウスクリーニング幸せの種」 vs「猫の手」)をWebSearchで確認した
  (candidate-longlist-draft.md第十弾)。curama.jp/849994132/は屋号「猫の手」(店主
  本田二三惠)のページであり、「幸せの種」は前回記録時のAI要約由来の誤情報だったと判断し
  屋号を「猫の手」で確定した。ただし「猫の手」は石垣島・鹿児島・松山/西条・沖縄・千葉等
  全国に同一ブランド名の別事業者が複数存在することが判明し、候補8がどの地域拠点かは
  今回のスニペットのみでは特定できず、スタッフ数(5名以下)への該当も未確認のまま持ち越した。
- フェーズ19(2026-08-10 15:00 UTC): 「次にやること」5点目だった、複数メニュー展開の
  ハウスクリーニング業者区分の探索をキーワードを変えてWebSearchで継続した
  (candidate-longlist-draft.md第十一弾)。開業ノウハウ解説記事・記帳代行業者のブログが
  中心で個人名・屋号が特定できる新規事業者は見つからず、第一弾以降繰り返してきたキーワード
  検索方式の限界が明確になった。次回はキーワードを変えるのではなく、候補7・8を発見した
  curama.jp事業者プロフィール単位の絞り込み方式に探索方法を切り替える申し送りとした。
- フェーズ20(2026-08-10 16:00 UTC): 「次にやること」2点目だった、候補8(猫の手/
  本田二三惠、curama.jp/849994132/)の所在地域特定をWebSearchで継続した
  (candidate-longlist-draft.md第十二弾)。地域を特定できる情報は今回も得られなかった一方、
  以前候補8の掲載サービスと推定していたSER562451587(保護猫3匹の癒し系店長)が、検索結果上
  では屋号「ハウスクリーニング幸せの種」のサービスとして扱われていることが判明し、両者が
  同一事業者か別事業者かという新たな確認事項が生じた。全国の同一/類似ブランド名事業者も
  神戸市西区・愛知県一宮市・千葉市若葉区・相模原市中央区の事例が新たに見つかり、ブランド名
  乱立の広範さが改めて裏付けられた。WebSearchのスニペットのみでの特定は限界に達しつつあり、
  次回はブログ投稿経由の探索か、候補8を保留・除外に回す判断のいずれかに切り替える。
- フェーズ21(2026-08-13 17:00 UTC): 候補ロングリスト探索(WebSearch)がここ数フェーズ
  横ばい・空振りが続いていたため、今回は候補探索を一旦離れ、course-set-pasha/prototype/
  post_generation_checks.pyに相当する後処理チェックスクリプト(prototype/
  post_generation_checks.py)を新規作成した。schema/output.schema.json・
  llm-system-prompt-draft.mdで方針のみ記述していた厳守事項1(冷媒・電気系統への専門的
  助言回避)・厳守事項4(次回推奨時期が一般的目安か入力メモ由来かの区別)・厳守事項6
  (会員管理・予約受付・決済への不応答)・厳守事項3(機種系統・号数/追加施工の本文への
  明示)について、本文とcompletion_report/care_guide/history_rowの構造化フィールドとの
  突き合わせをヒューリスティックに検証する5つのチェック関数を実装した。
  prototype/test_post_generation_checks.pyで15件のユニットテストを作成し全件パス。
  テスト作成の過程でschema/validate_test_cases.mdのG2フィクスチャ
  (history_row.model_type_and_capacity="壁掛け型(お掃除機能付き)"がcompletion_report.body
  の実際の文言「壁掛け型のお掃除機能付き」と表記が一致していない不整合)を発見し、
  schema/validate_test_cases.pyのG2本文を修正した(机上バリデータ実行は5件中5件パス
  を再確認)。
- フェーズ22(2026-08-13 19:59 UTC): 「次にやること」3点目(複数メニュー展開のハウス
  クリーニング業者区分をcurama.jp事業者プロフィール単位の絞り込みに切り替える)をWebSearchで
  試みたが、curama.jpのカテゴリ一覧・大学記事(univ.curama.jp)のみが返り個人名・屋号が
  特定できる新規事業者は今回も得られず、フェーズ19以降指摘してきたWebSearchスニペット方式の
  頭打ちが再確認された。候補探索を追加で繰り返すより他venture(line-reservation-ai・
  course-set-pasha)との整備状況の差分を埋める方が生産的と判断し、本ventureにまだ無かった
  特定商取引法に基づく表記・プライバシーポリシー文面草案(legal-notices-draft.md)を新規
  作成した。course-set-pasha/legal-notices-draft.mdの構成(特商法表記の項目表→プライバシー
  ポリシー2.1〜2.5→次のステップ候補)を踏襲しつつ、本venture固有の論点として、依頼者
  (エンドユーザー)個人情報が業者のメモに誤って混入するケースへの対応方針を新規の未検証事項
  として追加し、course-set-pashaで独自論点だったステルスマーケティング規制は本ventureが
  SNS投稿文でなく一対一の完了報告文を扱うため該当性が薄いと整理した。
- フェーズ23(2026-08-13 20:59 UTC): 「次にやること」1点目だった、他venture同様の
  landing-page-copy-draft.md相当のLP文面草案作成に着手した(landing-page-copy-draft.md
  新規作成)。course-set-pasha/landing-page-copy-draft.mdの構成(ヒーロー→課題提起→
  機能紹介→差別化→料金→FAQ)を踏襲しつつ、本venture固有の差異(出力の宛先が依頼者本人
  1名であること、冷媒・電気系統には踏み込まない旨を安心材料として訴求すること)を反映した。
  market-research.md・pricing-plan.md・sns-blog-example-observation.md・
  legal-notices-draft.mdの既存内容をそのまま反映し、新規の調査・設計判断は発生していない。
  LPワイヤーフレームの作成は本venture未着手のまま次の課題として残した。
- フェーズ24(2026-08-13 21:59 UTC): フェーズ23の残課題だった、landing-page-copy-draft.md
  に対応するLPワイヤーフレーム(セクション配置・画像イメージ)を新規作成した
  (landing-page-wireframe.md)。line-reservation-ai/landing-page-wireframe.mdの構成
  (設計方針→画面構成→画像方針まとめ表→未確定事項)を踏襲しつつ、本venture固有の差異として、
  他ventureのLINEトーク画面・SNS投稿プレビューのモックアップに代えて「入力メモ→完了報告文」の
  ビフォーアフター画像を軸に据えた(1対1の完了報告文書という成果物の性質に合わせた変更)。
  実際の画像制作・HTML/CSS実装・公開はスコープ外のまま次の課題として残した。
- フェーズ25(2026-08-13 22:59 UTC): course-set-pasha・line-reservation-aiには存在するが
  本ventureにまだ無かった、Webhook受信〜LLM呼び出し〜返信のバックエンド処理フローの
  プロトタイプ(prototype/cloud_function_webhook.py)を新規作成した。course-set-pashaの
  同名モジュールの構成(LLM呼び出し・返信送信をProtocolで抽象化、検証失敗時は同一入力で
  1回だけ再生成、それでも失敗すれば定型フォールバック文言)を踏襲しつつ、本venture固有の
  差異として、history_rowが単一オブジェクト(1メモ=1件の訪問施工)であるためCSV変換
  (history_export.py相当)は不要とし表形式の項目名付きテキストへの整形関数
  (format_history_row_text)に単純化した。mvp-flow-draft.mdの出力スキーマに写真添付
  (hasPhoto)相当のフィールドが無いため、course-set-pashaのテキスト・画像束ねロジック
  (merge_text_and_photo_events)・LINE署名検証は移植を見送った。
  prototype/test_cloud_function_webhook.py(13件のユニットテスト、schema/
  validate_test_cases.pyの全フィクスチャ含む)を新規作成し全件パスを確認、
  python3 cloud_function_webhook.pyのデモ実行でも期待通りの返信文が組み立てられることを
  確認した(実LLM・実クラウド接続は未実施、オーナー承認待ち)。
- フェーズ26(2026-08-14 00:59 UTC): course-set-pasha・line-reservation-aiには存在するが
  本ventureにまだ無かった、GitHub Actionsによるテスト自動実行(ci-setup.md)を導入した。
  `.github/workflows/aircon-pasha-tests.yml`を新規作成し、prototype/のunittestスイート
  (test_cloud_function_webhook.py・test_post_generation_checks.py、計28件)と
  schema/validate_test_cases.py(5件)を`ventures/aircon-pasha/`配下への変更時に自動実行する
  構成とした。course-set-pasha/ci-setup.mdの構成(背景→実施内容→確認事項→今後の課題)を
  踏襲した。ローカルでの事前確認は28件・5件とも全件パス済み。実際のコミット後のCI実行結果
  確認(actions_list)は次回以降の課題として残した。
- フェーズ27(2026-08-14 03:00 UTC): フェーズ26の残課題だった、aircon-pasha-tests.ymlの
  初回CI実行結果をmcp__github__actions_list(list_workflow_runs)で確認した。
  フェーズ26のコミット(7940fc4、01:02 UTC)をトリガーに実行されたrun
  (id: 31759422249)はstatus: completed / conclusion: successで、ローカル確認結果
  (unittest計28件・schema検証5件、全件パス)と一致した。course-set-pasha・
  line-reservation-aiと同じ運用がaircon-pashaでも機能していることを確認できた。
  ワークフローはventures/aircon-pasha/配下への変更時のみ起動する構成のため、これ以降の
  02:00 UTC・03:00 UTCコミット(いずれもaircon-pasha配下を変更していない)では新規run
  は発生していない(total_count: 1)。次にaircon-pasha配下を変更するコミットで改めて
  run結果を確認する。
- フェーズ28(2026-08-14 05:00 UTC): 「次にやること」1点目だった、候補8(猫の手/本田二三惠、
  curama.jp/849994132/)の地域特定をブログ投稿・口コミページ経由でWebSearchしたが、いずれも
  所在エリアを示す情報は得られなかった。第十弾・第十二弾と合わせて4回目の試行となり、
  フェーズ20時点の申し送り基準(3回連続未特定なら保留・除外)に達したと判断し、候補8は
  正式に保留・除外とした。空いた独立系候補枠の代替探索も試みたが、個人事業主の経費処理を
  解説する一般記事が中心にヒットし新規候補は見つからなかった(candidate-longlist-draft.md
  第十三弾)。「curama.jp事業者プロフィール単位の絞り込み」への切り替えは複数フェーズにわたり
  申し送りが続いており、次回はキーワード検索ではなくこの方式を優先的に試す。
- フェーズ29(2026-08-14 08:00 UTC): 「次にやること」の候補7(Clean Labo/森下将也)の
  熊本市内詳細所在地確認をWebSearchで進めた(candidate-longlist-draft.md第十四弾)。
  事業者ページの記載から「熊本県熊本市南区大迫4-3-57」まで丁目レベルで特定でき、候補1
  (熊本市中央区下通)とは異なる区であることも判明した。スタッフ数(必須条件5名以下)は
  「完全自社対応」「店長本人が訪問」という間接的な記述に留まり、一次情報での直接確認には
  至らなかった(curama.jpの事業者プロフィール本文はWebFetchがネットワークegressプロキシに
  よりブロックされ引き続き直接閲覧不可のため)。候補7は所在地確認済み・スタッフ数は間接
  推定の状態のまま候補として維持することとした。
- フェーズ30(2026-08-14 12:00 UTC): 「次にやること」だった、候補1の関連法人名
  (「ニシムラ・プロバイズ株式会社」)の裏付け確認をWebSearchで進めた
  (candidate-longlist-draft.md第十五弾)。「ニシムラ・プロバイズ株式会社」自体は今回も
  裏付けが得られず過去のWebSearch要約由来の誤情報と判断し追跡を打ち切った一方、複数の
  法人データベース(企業INDEXナビ・SalesNow DB・全国法人リスト・IRBANK)で運営法人が
  「リノビー合同会社」(法人番号9330003009063、2021年設立)であることを確度高く確認できた。
  あわせて2024年11月20日に本店所在地を熊本市中央区下通から熊本市南区護藤町へ移転した
  記録も見つかり、候補1で懸案だった複数住所表記の一部(中央区下通が移転前の旧本店所在地)を
  整理できた。スタッフ数(必須条件5名以下)の直接的な一次情報での裏付けは今回も得られず、
  合同会社という小規模向けの法人格・設立年の若さを間接的な傍証として記録するに留めた。
- フェーズ31(2026-08-14 16:00 UTC): 「次にやること」だった、候補4(山元オーナー)の
  開業時期・スタッフ数確認を、店舗独自ドメイン・SNS等の追加情報源も含めてWebSearchで
  再試行した(candidate-longlist-draft.md第十六弾)。開業時期は今回も特定できなかったが、
  「全スタッフに心を込めて丁寧に作業を進めるよう徹底させています」という記述が見つかり、
  候補5・6と同様に複数名スタッフ在籍を示唆する結果となった。候補4は第三弾から5回目の
  確認試行で新情報がほぼ増えていないと判断し、候補4〜6(フランチャイズ本部公式の
  オーナーストーリー経由で発見した候補)の個別深掘りをここで打ち切る方針転換を行った。
  今後フランチャイズ加盟区分の代替候補探索は、本部公式ストーリー経由ではなく候補2
  (篠崎オーナー)のような個人のSNS発信・ブログ経由の探索に切り替える。
- フェーズ32(2026-08-14 18:00 UTC): 「次にやること」だった、フランチャイズ加盟区分の
  代替候補探索を新方針(個人のオーナー体験談・レポート経由)でWebSearchした
  (candidate-longlist-draft.md第十七弾)。独立開業情報サイト「アントレ」が
  「おそうじ革命」加盟オーナーの個別レポート(横田有輝さん・柳川敬士さん・細川宗晧さん・
  小浦さゆりさん・高野恭平さん)を氏名付きで公開していることを発見し、新しい探索経路と
  して有望と判断。加盟店実績データからは神奈川県・2019年7月開業・ワンオペ体制・
  年間所得1,300万円という、必須条件(スタッフ5名以下)に明確に合致する実績を発見した
  (候補9・仮)が、氏名までは特定できなかった。横田有輝さんの個別レポートは確認できた
  ものの「東京・2023年3月開業・年商2,900万円」とプロフィールが一致せず除外。氏名の
  特定は次回の課題として持ち越し。
- フェーズ33(2026-08-14 20:00 UTC): フェーズ32で「候補9・仮」(神奈川県・2019年7月開業・
  ワンオペ・年商1,300万円)の氏名特定候補として残った柳川敬士さん・細川宗晧さん・
  小浦さゆりさん・高野恭平さんの各オーナーレポートをWebSearchで個別に確認した
  (candidate-longlist-draft.md第十八弾)。細川さん(2024年8月開業)・高野さん(2024年12月
  開業・夫婦運営)・小浦さん(2023年5月開業・愛知県豊川市)の3名は開業時期または地域・
  体制のいずれかで候補9の実績と矛盾することを確認し除外。消去法で柳川敬士さんが最有力
  候補となったが、本人プロフィールでの開業時期・地域・体制人数の直接確認はWebFetchの
  egress制約(entrenet.jp個別レポートページ本文にアクセス不可)により取れず、氏名確定には
  至らなかった。これ以上スニペット経由の絞り込みを繰り返しても新情報の増分が乏しいと
  判断し、候補9の氏名特定はここで一旦保留、他の未着手課題(候補7のスタッフ数裏付け、
  複数メニュー展開区分の探索)を先行させる方針に転換した。
- フェーズ34(2026-08-14 21:00 UTC): line-reservation-ai・course-set-pashaには存在するが
  本ventureにまだ無かった、月額サブスク決済手数料試算(subscription-billing-cost-estimate.md)を
  新規作成した。course-set-pasha/subscription-billing-cost-estimate.mdの構成・観点を踏襲し、
  本venture固有の料金水準(2,980円/5,980円/8,980円の3プラン)でクレジットカード継続課金
  (3.6%と仮定)の手数料を試算(固定分107〜323円/月、超過分1回あたり1.4〜2.2円)。あわせて、
  market-research.mdの季節性(繁忙期は施工件数が閑散期の2〜3倍)を踏まえると本venture固有の
  課題として、月間生成回数を積算する軽量データストア(Firestore等)の導入方針が
  course-set-pashaと異なりまだ未着手(対応するtech-stack.md自体が未作成)であることを新たに
  整理し、優先度の高い次の課題として記録した。
- フェーズ35(2026-08-14 22:00 UTC): フェーズ34で判明した設計ギャップ(月間生成回数を
  積算する軽量データストアの導入方針が未着手)に対応し、tech-stack.mdを新規作成した。
  course-set-pasha/tech-stack.mdの構成(全体構成イメージ・想定コンポーネント5点・MVP
  スコープ・初期投資/ランニングコスト目安)を踏襲しつつ、本venture固有の季節性(繁忙期は
  施工件数が閑散期の2〜3倍)を踏まえ、上限接近時の事前通知の閾値・タイミング設計は
  course-set-pashaの設計をそのまま流用せず再検討が必要な次の課題として明記した。あわせて、
  月間カウント用データストアの読み書き課金がsubscription-billing-cost-estimate.mdの試算に
  含まれていない点も次の課題として記録した。
- フェーズ36(2026-08-14 23:00 UTC): 「次にやること」1点目だった、本venture固有の季節性
  (繁忙期は施工件数が閑散期の2〜3倍)を踏まえた上限接近時の事前通知設計
  (limit-approaching-notification-design.md)を新規作成した。course-set-pashaの「残り2回」
  閾値は、本ventureの利用ペース(1日3〜5件、course-set-pasha比で一桁多い)ではそのまま
  流用すると通知の実効猶予が不足すると判断し、3プラン共通で「残り5回」(35回目/85回目/
  145回目の生成完了時)に変更した。繁忙期のみ閾値を分ける案は実データが無く妥当性検証
  できないため見送り、実運用データが得られた段階での見直しを次の課題として残した。
- フェーズ37(2026-08-15 01:00 UTC): 「次にやること」だった、月間生成回数カウント用
  データストア(Firestore等)の読み書き課金の原価試算を、subscription-billing-cost-estimate.md
  に追記した。course-set-pasha/subscription-billing-cost-estimate.mdの試算方法(1回の生成
  あたり読み取り1回・書き込み1回の計2回)を踏襲しつつ、本venture固有の季節性(繁忙期は
  施工件数が閑散期の2〜3倍)を踏まえ、最繁忙日の1業者あたり操作数を仮に20回/日と置いて
  試算した結果、書き込み無料枠(20,000回/日)内で約1,000業者分まで収まる計算となった
  (course-set-pashaと同水準)。ただしこの日次操作数の仮定自体が、フェーズ36で「残り5回」
  閾値に変更した根拠(本venture利用ペースがcourse-set-pasha比で一桁多い)からみてやや
  保守的すぎる可能性があり、実運用データでの日次ピーク再検証を新たな未検証事項として残した。
- フェーズ38(2026-08-15 06:00 UTC): candidate-longlist-draft.mdの申し送り(第十八弾)を
  受け、(1)複数メニュー展開のハウスクリーニング業者区分の代替候補探索(個人事業主に
  絞ったキーワード)、(2)候補7(Clean Labo/森下将也)のスタッフ数一次情報での裏付け、の
  2点をWebSearchで試みた(第十九弾)。(1)は3パターンのキーワードを試したがいずれも
  開業ガイド記事止まりで新規候補には到達できず、頭打ちと判断し次回は既発見の独立系候補
  (候補1・3・7)のメニュー内容を個別確認する方針転換を検討することにした。(2)は
  くらしのマーケットの候補7個別ページのスニペットに「【完全自社対応】業界歴15年の
  店長が訪問いたします」という記述を確認し、必須条件(スタッフ5名以下)への間接的な
  裏付けがやや強まったが確定には至らない。あわせて候補7とは別の店舗ID(054122114)が
  くらしのマーケットに存在することを新たに確認し、同一事業者か別事業者かの確認が
  新課題として加わった。詳細はcandidate-longlist-draft.md「第十九弾」参照。
- フェーズ39(2026-08-15 07:00 UTC): フェーズ38・第十九弾の申し送りに沿って、候補1・3・7の
  サービスメニュー内容(訪問分解洗浄が主力メニューの一つに該当するか)をWebSearchで個別
  確認した(candidate-longlist-draft.md「第二十弾」)。候補1(リノハンズ)は「熊本で唯一の
  エアコン完全分解クリーニング」を看板メニューとする自社ページを確認し必須条件への該当を
  明確化。候補7(Clean Labo)も機種別の分解洗浄所要時間・追加料金の詳細な体系を確認し
  同様に該当を明確化。候補3(hello-osouji.com)はクリーニング専門サイトと取付・販売主体の
  姉妹サイト(onestop-direct.com)を分けて運営していることが判明したが、事業全体に占める
  クリーニングの比重は依然不明瞭のため「必須条件の該当確認中」の位置づけを維持した。
  なお候補ドメインへのWebFetchは今回もegress制約でブロックされ、WebSearchのスニペットの
  みでの確認となった。
- フェーズ40(2026-08-15 07:58 UTC): 「次にやること」だった、店舗ID(054122114、屋号
  「クリーンラボ-clean labo-」)が候補7(店舗ID 544318702、森下将也、熊本市拠点)と同一
  事業者か別事業者かをWebSearchで確認した(candidate-longlist-draft.md「第二十一弾」)。
  054122114の所在地が「埼玉県さいたま市緑区」であることが判明し、熊本市拠点の候補7とは
  明確に異なる無関係の別事業者と結論づけて店舗ID重複疑惑を解消した。あわせて「クリーンラボ」
  を屋号・社名に含む事業者(春日部市の株式会社クリーンラボFD、cleanlabo.co.jp、
  株式会社CLEAN Lab JAPAN、株式会社MR.クリーンラボ等)が全国に多数存在することも確認でき、
  候補8(猫の手)で判明したブランド名乱立と同様の教訓(屋号一致だけで同一事業者と即断せず
  所在地・代表者名での個別照合が必須)として記録した。
- フェーズ41(2026-08-15 10:00 UTC): 「次にやること」だった、候補3(hello-osouji.com/
  ワンストップダイレクト)の事業全体における取付・販売とクリーニングの比重確認をWebSearchで
  行った(candidate-longlist-draft.md「第二十二弾」)。hello-osouji.com(クリーニング専用
  サイト)とonestop-direct.com(取付・販売専用サイト)を意図的に別ドメインで運用し、
  それぞれ独立した専門店として打ち出している実態が判明し、クリーニングが取付・販売の
  ついでではなく独立した主力メニューであると判断できたため、必須条件(訪問分解洗浄が主力)
  への該当を確認し候補3を正式候補に昇格させた。これにより独立系候補が候補1・3・7の3件
  そろい、目標件数(6〜7件)の半数に達した。
- フェーズ42(2026-08-15 14:00 UTC): 「次にやること」だった、独立系候補(候補1・3・7)への
  初回コンタクト文面の草案作成に着手した(initial-contact-message-draft.md新規作成)。
  course-set-pashaのinitial-contact-message-draft.mdの構成(想定チャネル→文面草案A・B→
  候補ごとの留意点→未確定事項)を踏襲しつつ、選定基準(interview-candidate-selection-
  criteria.md)の「マッチングサイト経由の直接勧誘は行わない」方針に沿い、curama.jpの
  メッセージ機能を連絡チャネルから除外し公式サイト問い合わせフォーム・電話のみとした。
  候補3は姉妹サイト(onestop-direct.com、取付・販売主体)への誤送信を避ける注意点として
  明記、候補1・7は同一エリア(熊本市)のため連絡時期をずらす等の配慮を検討事項とした。
  実際の送信は行っていない(オーナー承認待ち)。
- フェーズ43(2026-08-15 15:00 UTC): 「次にやること」だった、customer-interview-design.mdの
  未検証仮説(質問13問が10〜15分に収まるか)を検証するリハーサル台本
  (interview-rehearsal-script.md)を新規作成した。course-set-pasha/interview-rehearsal-
  script.mdの構成(想定タイムテーブル→オープニング台本→質問ごとの補足ト書き→クロージング
  台本→確認ポイント)を踏襲し、独立系正式候補である候補1(リノハンズ)を想定回答者とした。
  全13問・目標12.5分で想定時間内に収まる見込みとし、候補1が独立系のためフランチャイズ向け
  Q11は代替質問に置き換える設計とした。実際のリハーサル実施・候補への連絡は行っていない。
- フェーズ44(2026-08-15 16:00 UTC): 「次にやること」だった、リハーサル台本
  (interview-rehearsal-script.md)の候補3(hello-osouji.com)・候補7(Clean Labo)向け展開に
  着手した。候補ごとに台本を作り直すのではなく、候補1版を土台に差分のみを申し送る方式を
  採用(候補7: 個人〈店長本人〉対応前提の一言追加+他候補〈候補1〉への非言及の注意書き、
  候補3: オープニングでのサイト名〈hello-osouji.com〉明示+姉妹サイト〈onestop-direct.com、
  取付・販売主体〉との切り分けの一言追加)。両候補ともQ11(独立系のため代替質問への
  置き換え)・想定時間12.5分は候補1と同じで、候補3のみQ8(冷媒ガス等除外)のト書きに
  取付工事への脱線防止の注意を追加した。
- フェーズ45(2026-08-15 17:00 UTC): 「次にやること」の優先度検討に沿い、独立系候補の
  追加確保(現状3件/目標6〜7件)を先行する方針でWebSearchによる新規候補探索に着手した
  (candidate-longlist-draft.md 第二十三弾)。新規候補として候補10(暫定)「キキのおそうじ屋」
  (クローバーズシステム合同会社、名古屋市中川区)を発見し要精査で追加した。あわせて
  ヒットした「ありがとうエアコンお掃除専門店」は多府県展開・登録スタッフ多数のネットワーク
  型運営と判明し、除外条件(スタッフ数5名以下の想定から外れる)に該当するためロングリスト
  への追加を見送った。
- フェーズ46(2026-08-15 18:00 UTC): 「次にやること」だった、候補10(キキのおそうじ屋)の
  スタッフ数(5名以下)該当・訪問分解洗浄が主力メニューかをWebSearchで確認した
  (candidate-longlist-draft.md「第二十四弾」)。運営法人クローバーズシステム合同会社の
  再確認、電話受付窓口に2名の氏名(小清水・服部)が明記されている点を新たに確認したが、
  サービスメニューがエアコンクリーニングに加え浴室・トイレ・キッチン等幅広いハウス
  クリーニングを展開していることが判明し、候補1・3・7(エアコン分解洗浄を看板メニューと
  する専門店)とは性格が異なる可能性が浮上した。候補3で用いた「専用サイト・専用訴求の
  有無」による判定基準を候補10にも適用する必要があると判断し、正式候補への昇格は見送り
  「必須条件の該当確認中」のまま次回に持ち越した。
- フェーズ47(2026-08-15 19:00 UTC): 「次にやること」だった、候補10(キキのおそうじ屋)の
  専用サイト・専用訴求の有無をWebSearchで確認した(candidate-longlist-draft.md
  「第二十五弾」)。メインドメイン(kikinoosoujiya.com)のトップページ自体が「名古屋の
  低価格エアコンクリーニング業者」を掲げ、業務用エアコンクリーニング専用ページも別途
  用意されている一方、一般的なハウスクリーニングメニューは下層ページ(/house)にまとめ
  られていることを確認した。候補3のような別ドメイン分離ではなく同一ドメイン内のページ
  階層による分離だが、「事業の顔(トップページ)としての訴求対象がエアコンクリーニング」
  という点で必須条件への該当を確認できたと判断し、候補10を正式な候補に昇格させた
  (スタッフ数5名以下は候補1・3・7と同様、間接傍証止まりで未確定)。独立系候補は
  候補1・3・7・10の4件となり、目標(6〜7件)まで残り2〜3件。
- フェーズ48(2026-08-15 21:00 UTC): 「次にやること」だった、独立系候補の追加確保
  (現状4件/目標6〜7件)をキーワードを変えてWebSearchで継続した(candidate-longlist-draft.md
  「第二十六弾」)。新規候補として候補11(暫定)「エアクリ」(aircle.wwww.jp)を発見した。
  分解洗浄・脱着を専門店として前面に掲げ、口コミに「一人での作業」との言及があり個人事業主
  が有力だが、同サイトが「完全分解クリーニング技術セミナー」を実施しており他者への技術
  指導・展開を行っている可能性がある点、所在エリアが未確定な点、類似ドメイン(aircle.net、
  大分県中津市・福岡県豊前市)との異同確認が必要な点を次回への申し送りとした。
- フェーズ49(2026-08-16 00:00 UTC): フェーズ48の申し送りだった候補11(エアクリ)の
  類似ドメイン異同確認をWebSearchで実施した(candidate-longlist-draft.md「第二十七弾」)。
  aircle.net(大分県中津市・福岡県豊前市)、エアクリ株式会社(air-cle.com、埼玉県)、
  エアクリ株式会社(airkuri.com、建築設備管理業)、AIRCLE/エアクル(シェアリング
  エコノミー協会掲載、運転代行配車)の4件はいずれも候補11とは無関係の別事業者と確認でき、
  屋号の混同は解消した。一方で候補11自身の所在エリア・代表者名・スタッフ数は
  aircle.wwww.jp本体へのWebFetchがegress制約でブロックされ続けているため未特定のまま
  残った。新たな論点として、候補11が展開する「完全分解クリーニング技術セミナー」
  (他業者向けの現場同行研修)が本サービスの前提(個人が自分で報告文を作成)とどこまで
  整合するかを次回検討課題とした。
- フェーズ50(2026-08-16 01:00 UTC): 「次にやること」の2点をWebSearch・WebFetchで進めた
  (candidate-longlist-draft.md「第二十八弾」)。(1)候補11(エアクリ)の所在エリア・
  代表者名・スタッフ数は、予約サイト(reserva.be/aircle)の存在を新たに確認したものの
  WebFetchがegress制約で本文に到達できず、WebSearchのスニペットからも特定できなかった。
  類似屋号(aircle.net)の住所が検索結果に混入する誤結合リスクも再確認し、採用は見送った。
  第二十六弾以降3回連続で新情報がほぼ増えていないため、候補11は保留とし独立系の新規候補
  探索(残り2〜3件)を優先する方針に転換した。(2)「技術指導・研修事業を兼業する候補」の
  扱いをinterview-candidate-selection-criteria.mdに新規節として追記し、除外条件には
  追加せず「望ましい条件」の判定材料として扱う方針(スタッフ数確認は研修運営人員も含め
  他候補より一段階厳しく確認、ヒアリング時は候補者自身の施工報告実務に質問を絞る)を整理した。
- フェーズ51(2026-08-16 02:00 UTC): 「次にやること」の方針に沿って、候補11を保留に回し
  独立系の新規候補探索をキーワードを変えてWebSearchで継続した(candidate-longlist-draft.md
  「第二十九弾」)。新たに候補12(暫定、東京住まいる/株式会社アクシル、東京都千代田区、
  代表・永澤史博氏、2015年3月設立)を発見し、会社概要ページから代表者名・所在地・設立年・
  資本金まで一次情報で確認できた。併せて発見した「エアタクミ」(株式会社ウガホームサービス)は
  7都府県展開・研修センター常設・加盟店募集中のフランチャイズ本部と判明したため、除外条件
  (全国チェーン・大手フランチャイズの直営店)に該当すると判断し候補には加えなかった。
  これにより独立系候補は5件(候補1・3・7・10・12暫定)となり目標(6〜7件)まで残り1〜2件。
- フェーズ52(2026-08-16 03:00 UTC): 「次にやること」だった、候補12(東京住まいる)の
  スタッフ数・「住宅メンテナンス事業」表記の事業比重をWebSearchで確認した
  (candidate-longlist-draft.md「第三十弾」)。トップページのタイトルタグが「エアコン
  完全分解クリーニング」であることから候補10と同じ「事業の顔としての訴求対象」基準で
  必須条件(訪問分解洗浄が主力)への該当を支持する材料を得た一方、「電気工事業の登録を
  受けた電気登録事業者」との記述も見つかり、候補3のような明確なドメイン分離のない同一
  サイト内での設置・電気工事関連の言及があることが判明した。スタッフ数は「経験豊富な
  専門スタッフが」という複数名を示唆する表現以外、具体的人数の一次情報は得られず間接
  傍証止まりのまま。tokyo-smile.jp本体へのWebFetchは他候補と同様egress制約でブロック
  され、正式候補への昇格判断は次回に持ち越した。
- フェーズ53(2026-08-16 06:00 UTC): 候補探索が直近複数フェーズで新情報の増分が乏しく
  優先度を下げていたため、別軸の未着手課題に着手した。course-set-pashaには存在するが
  本ventureには無かった「解約・プラン変更時の案内文言・処理フロー設計」
  (subscription-cancellation-flow-design.md)を新規作成した。course-set-pashaの同名
  ファイルの構成(解約フロー→案内文言→ダウングレード時の当月生成回数上限の適用方法)を
  踏襲しつつ、本venture固有の季節性(繁忙期対応プランへの需要が梅雨〜夏に偏る)を反映し、
  「季節に応じたダウングレードの偏り」を本venture固有の論点として追加した。当月上限の
  適用方式(`usage_counter`のcountは維持し上限値のみ差し替え)は決済方式(Stripe Billing)が
  course-set-pashaと共通であることを根拠に流用したが、本venture独自の一次情報確認は
  行っておらず、実際のStripe接続後の検証が残課題として残る。
- フェーズ54(2026-08-16 07:00 UTC): フェーズ53の残課題だった「解約」インテントの誤検知
  境界設計に着手した。llm-system-prompt-draft.mdの厳守事項6に、course-set-pashaの
  厳守事項7a(解約意図検知の境界、フェーズ53・2026-08-15 13:00 UTC)を参考に厳守事項6aを
  新設し、(i)解約意思が明確/(ii)プラン変更(ダウングレード等)の意思表示/(iii)雑談・愚痴の
  域を出ない表現/(iv)判断がつかない場合、の4分岐で判定する境界を整理した。本venture固有の
  留意点として、繁忙期(梅雨〜夏)の施工件数の多さを愚痴る発言をダウングレード意思表示
  ((ii))と混同しないことを明記した。構造化出力の方針(`status`拡張案)・次の課題も
  course-set-pashaのschema/output.schema.json改訂(フェーズ54)を参考に更新したが、
  実際のJSON Schemaファイルへの反映・post_generation_checks.py相当の機械チェック実装は
  次回以降の課題として残す。
- フェーズ55(2026-08-16 09:00 UTC): 第三十弾の申し送りだった候補12(東京住まいる)の
  「クリーニングと設置工事の事業比重」をWebSearchで追加確認した(候補longlist第三十一弾)。
  価格訴求面ではエアコンクリーニングの工賃のみで構成された料金体系が確認でき、電気工事側の
  独立した価格メニューは見当たらなかったため、クリーニング一本化を支持する傍証が上積み
  された。スタッフ数は依然未確定で、次回はスタッフ数確認を優先する。詳細は
  candidate-longlist-draft.md「第三十一弾」参照。
- フェーズ56(2026-08-16 12:00 UTC): 候補12(東京住まいる)のスタッフ数確認をWebSearchで
  再試行したが、第三十弾・第三十一弾に続き3回目も新情報は得られなかった。候補1・7・3の
  スタッフ数確認が「間接傍証止まりで未解決のまま残る」扱いで正式候補入りした前例に照らし、
  候補12(暫定)を正式候補に昇格させた。これにより独立系候補は6件(候補1・3・7・10・12)と
  なり、目標件数(6〜7件)の下限に到達した。詳細はcandidate-longlist-draft.md
  「第三十二弾」参照。
- フェーズ57(2026-08-16 15:00 UTC): 独立系の新規探索が頭打ちになっていたため、候補選定の
  軸足をフランチャイズ加盟系に転換した。web-repo.jp「フランチャイズWEBリポート」で新規
  インタビュー記事(専門学校職員から独立した女性オーナーの4年間の歩み)を発見し、候補13
  〈仮、氏名未確認〉としてロングリストに仮登録した。詳細はcandidate-longlist-draft.md
  「第三十三弾」参照。
- フェーズ58(2026-08-16 17:00 UTC): 候補13〈仮〉の氏名・所在エリアをWebSearchで確認した。
  「金井美樹オーナー(おそうじ本舗 杉並高井戸店、東京都杉並区)」と判明し、正式候補に
  昇格させた。スタッフ数は開業当初(2020年時点)の推測にとどまり、2026年時点の現体制・
  店舗の稼働継続は次回の確認課題として残る。詳細はcandidate-longlist-draft.md
  「第三十四弾」参照。
- フェーズ59(2026-08-16 18:00 UTC): 「次にやること」だった、候補13(金井美樹オーナー、
  おそうじ本舗 杉並高井戸店)が2026年時点でも稼働中かの確認をWebSearchで行った。おそうじ本舗
  公式サイトの現行店舗一覧への掲載、自社サイト・LINE公式・Facebook・エキテンの現存を確認し、
  廃業・屋号変更の兆候は見当たらなかったため稼働継続と判断した。ただしWebFetchはegress制約で
  osoujihonpo.com・osoujihonpo-fc.comに接続できず、店舗詳細ページ本文での一次情報直接確認は
  持ち越しとなった。詳細はcandidate-longlist-draft.md「第三十五弾」参照。
- フェーズ60(2026-08-16 19:00 UTC): 「次にやること」だった、フランチャイズ加盟系候補4〜6
  (「要精査・除外候補寄り」のまま)について、精査継続か除外確定かの判断を行った。3件とも
  「複数名スタッフ在籍」を示唆する記述が一次情報に近い形で確認されており、これ以上の追加調査で
  結論が覆る見込みが薄いため、候補4〜6を正式に除外確定とした。これによりフランチャイズ加盟系の
  正式候補は候補2・13の2件のみとなり、目標件数(3〜4件)の下限を割り込んだため、次回は
  第十六弾で方針転換した「個人のSNS発信・ブログ経由」の探索を再開し新規候補を探す。詳細は
  candidate-longlist-draft.md「第三十六弾」参照。
- フェーズ61(2026-08-16 23:01 UTC): 「次にやること」だった、「個人のSNS発信・ブログ経由」の
  探索方針を再開し、フランチャイズ加盟系の新規候補をWebSearch3クエリで探索した。ameblo.jpの
  記事は複数ヒットしたが加盟店オーナー本人ではなく利用者(顧客)側の体験ブログにとどまり、
  「プロコート株式会社」(大阪府堺市)の1人年商1,000万円という実績も発見したが加盟店オーナーの
  体験談ではなく開業支援事業者自身の創業ストーリーであり候補として不採用と判断した。3クエリとも
  新規候補の発見には至らず、フランチャイズ加盟系の正式候補は候補2・13の2件のまま。次回は
  Instagram・X等のハッシュタグ検索や、ミツモア・くらしのマーケット等の個人事業主向けポータルの
  事業者プロフィール個別ページ経由での探索に切り替える。詳細は上記candidate-longlist-draft.md
  「第三十七弾」参照。
- フェーズ62(2026-08-17 00:59 UTC): 「次にやること」だった、おそうじ本舗以外のブランドからの
  探索をWebSearchで行った。「おそうじ革命」加盟店の店舗公式ブログに、オーナー本人が独立開業の
  経緯を語る記事(世田谷桜新町店「脱サラして独立開業するならおそうじ革命をご検討しませんか?」等)
  を発見し、店舗責任者「濱暁洋オーナー」を氏名確認した。これを候補14(仮)としてロングリストに
  仮登録し、フランチャイズ加盟系の正式候補は候補2・13・14(仮)の3件となり、目標件数(3〜4件)の
  下限に到達した。スタッフ数(5名以下該当)の一次情報確認は次回以降の課題として残る。詳細は
  上記candidate-longlist-draft.md「第三十八弾」参照。
- フェーズ63(2026-08-17 02:00 UTC): 「次にやること」だった、候補14(仮、濱暁洋オーナー)の
  スタッフ数一次情報確認・2026年時点の稼働継続確認をWebSearchで行った。開業時期(2020年4月)と
  ブランド全体の2026年時点での活発な展開(2026年7月に20店舗新規オープン等)から稼働継続中の
  可能性は高いと判断できたが、スタッフ数の一次情報はcurama.jp・osoujikakumei.jpともWebFetchの
  egress制約により今回も直接確認できず、候補2・13と同水準の間接傍証にとどまった。候補2・13の
  昇格時と同基準により候補14を正式候補に昇格させ、フランチャイズ加盟系候補を候補2・13・14の
  3件で確定。新規候補探索(第十六弾開始、3回の試行で増分縮小)はここで打ち切り、次のステップ
  (初回コンタクト文面の草案作成)に進む方針とした。詳細は上記candidate-longlist-draft.md
  「第三十九弾」参照。
- フェーズ64(2026-08-17 03:00 UTC): 「次にやること」だった、フランチャイズ加盟系候補
  (候補2・13・14)確定を受けた初回コンタクト文面の草案作成に着手した。既存の
  initial-contact-message-draft.md(独立系候補1・3・7向け)に、フランチャイズ加盟系候補向けの
  追加節を新設した。独立系との違い(本部の代表窓口ではなく店舗個別の窓口を用いる、本部
  ブランド名ではなく店舗・オーナー個人宛の依頼として文面を調整する)を整理し、候補2は所在
  エリア未特定のため実送信対象に含めないこと、候補13・14は店舗ページの問い合わせフォーム・
  ブログコメント欄の有無確認が次回以降の課題として残ることを明記した。詳細は
  initial-contact-message-draft.md「フランチャイズ加盟系候補(候補2・13・14)への追加留意点」
  参照。
- フェーズ65(2026-08-17 04:00 UTC): 「次にやること」1点目だった、候補2(篠崎昌則オーナー)の
  所在エリア特定をWebSearchで再試行した。これまで混同していた可能性がある東京都江戸川区の
  同名店舗(店長は村上氏で無関係)を除外し、検索語を「阿倍野駅前店 篠崎昌則」に変えたところ、
  本部公式オーナーストーリー(osoujihonpo-fc.com/story/story-7089/)から「大阪府 阿倍野駅前店
  篠崎オーナー」を発見した。脱サラ後にエアコンクリーニング依頼をきっかけに応募したという
  経歴が従前把握していた人物像と整合しており、所在エリアを「大阪府(阿倍野駅前店、登録住所は
  Yahoo!マップ上で大阪市生野区中川)」と暫定特定した。氏名「篠崎昌則」と「阿倍野駅前店
  篠崎オーナー」の同一人物確認は経歴の一致による傍証止まりで、記事本文への直接アクセスは
  WebFetchのegress制約により未確認のまま残る。詳細はcandidate-longlist-draft.md
  「第四十弾」参照。
- フェーズ66(2026-08-17 05:00 UTC): 「次にやること」だった、候補13・14の店舗ページ
  問い合わせフォーム・ブログコメント欄の有無確認をWebSearchで行った。候補13(金井美樹
  オーナー、おそうじ本舗 杉並高井戸店)は本部公式サイト内の店舗別問い合わせフォーム・店舗
  専用ホームページ・LINE公式アカウントを保有していることを確認し、あわせて本部公式サイト内の
  別のオーナーストーリーページ(story-765961305-2)も新たに見つかり氏名・店舗の裏付けが
  一段強化された。候補14(濱暁洋オーナー、おそうじ革命 世田谷桜新町店)は専用ブログに多数の
  記事があり、「開業4年目」「FC名物45日研修の講師を担当」等の記述から独立開業から一定年数が
  経過し本部研修講師を務めるベテランオーナーであることが判明、稼働継続の裏付けが強化された
  (専用問い合わせフォームは未確認、フリーダイヤルでの電話受付は案内あり)。詳細は
  candidate-longlist-draft.md「第四十一弾」参照。
- フェーズ67(2026-08-17 06:00 UTC): interview-rehearsal-script.mdが独立系候補
  (候補1・3・7)のみを対象としており、フランチャイズ加盟系候補(候補13・14)向けの調整が
  未着手だった課題に対応した。候補13・14ではQ11(フランチャイズ向け設問)が独立系のような
  「非該当・代替質問への置き換え」ではなく本題としてそのまま使える点が最大の差分であることを
  整理し、「候補13・候補14向けの調整(フランチャイズ加盟系)」節を新設した。候補13は
  フォーム・LINE経由の日程調整を第一候補、候補14は電話を第一候補とする連絡チャネルの差分、
  候補14固有の研修講師経験を活かした深掘り質問の追加案も記載した。候補2は正式候補への
  昇格が未確定のため本調整の対象外とし、昇格確定後に追加する方針とした。実際のリハーサル
  実施・候補への連絡は行っていない。
- フェーズ68(2026-08-17 09:00 UTC): これまで決済手数料・Firestore課金は
  subscription-billing-cost-estimate.mdで試算済みだったが、原価構造の残る空白だった
  LLM API呼び出し自体のコストが未試算だった点に対応した。llm-system-prompt-draft.md・
  schema/output.schema.jsonの現行ドラフト文字数から入出力トークン数を2シナリオ
  (圧縮後想定/現行ドラフト文字数ベースの上限)で概算し、Claude Haiku 4.5・Sonnet 5・
  Opus 5の生成1回あたりコストを試算した(llm-api-cost-estimate.md新規作成)。
  最も保守的な組み合わせ(Opus 5・上限シナリオ・キャッシュなし)でも従量単価(40〜60円/回)
  の3割程度にとどまり、Sonnet 5+プロンプトキャッシュ利用時は5〜7%程度まで下がる計算となり、
  LLM API原価も決済手数料と同様に事業性を圧迫する主要因にはならないと結論づけた。
- フェーズ69(2026-08-17 12:00 UTC): 「次にやること」だった、候補13・14の店舗ページ
  問い合わせフォーム・ブログコメント欄の有無確認をWebSearch/WebFetchで再試行した。
  WebFetchは本部公式サイト(osoujihonpo.com)・おそうじ革命店舗サイト(osoujikakumei.jp)・
  くらしのマーケット(curama.jp)・本部オーナーストーリーページ(osoujihonpo-fc.com)の
  いずれもEGRESS_BLOCKEDで直接閲覧できず、ドメインを問わず外部サイトへのWebFetchが
  引き続き遮断されていることを改めて確認した。方針を転換し、WebSearchで既に得られていた
  第四十一弾時点の情報(候補13はLINE公式・店舗別問い合わせフォーム・店舗専用HP、候補14は
  専用問い合わせフォームなし・フリーダイヤル0120-849-252)を初回コンタクト連絡チャネルの
  確定情報としてinitial-contact-message-draft.mdに反映した(候補13は第一候補をLINE公式、
  候補14は第一候補を電話に確定)。スタッフ数(5名以下該当)の一次情報での直接確認は
  WebFetch制約により引き続き未達のまま残る。
- フェーズ70(2026-08-17 13:00 UTC): 「次にやること」だった、候補2(篠崎昌則オーナー)の
  所在エリア特定・氏名確認を、これまでのweb-repo.jp系記事に加え本部公式サイトの店舗ページを
  検索対象に加えて再試行した。「おそうじ本舗 店舗検索 阿倍野駅前店 篠崎」のWebSearchにより
  本部公式サイト内の店舗ページ(osoujihonpo.com/shop/detail/15773/)と店舗独自サイト
  (osouji-abenoekimae.com)を新規発見し、フランチャイズ全国大会での優秀賞受賞歴
  (2019・2021・2022・2023年)という稼働継続性の一次情報も確認できた。一方、氏名表記に
  「篠崎」/「篠﨑」の異体字差異が残り、店舗独自サイト経由の問い合わせ窓口有無もWebFetchの
  egress制約により確認できなかったため、候補2は依然初回コンタクトの実送信対象に含めない
  (詳細はcandidate-longlist-draft.md「第四十二弾」参照)。
- フェーズ71(2026-08-17 15:00 UTC): 「次にやること」だった、候補2の氏名表記の異体字差異
  (篠崎/篠﨑)の解消と店舗独自サイト(osouji-abenoekimae.com)の連絡先確認をWebSearchで
  再試行した。本部公式サイトのオーナーインタビューページ(story-7089)・第三者媒体
  (web-repo.jp)双方で氏名表記が「篠崎」に統一されていることを確認し異体字差異を解消。
  また店舗独自サイトの連絡先として電話番号(0120-922-589)・住所(大阪市阿倍野区松虫通)・
  店舗独自LINE公式アカウントを新たに確認し、初回コンタクトチャネルの選択肢を確定した。
  候補2は正式候補への昇格に足る一次情報が揃った状態になったが、最終的な昇格判断・初回
  コンタクト文面への反映は次回に持ち越す(詳細はcandidate-longlist-draft.md
  「第四十三弾」参照)。
- フェーズ72(2026-08-17 17:00 UTC): フェーズ71の残課題だった、候補2を正式候補へ昇格させる
  かの最終判断と、初回コンタクト文面(initial-contact-message-draft.md)への電話・LINE公式
  チャネルの反映を行った(candidate-longlist-draft.md「第四十四弾」参照)。所在エリア・
  実在性・氏名表記・連絡チャネルの4点が揃ったことを踏まえ候補2を正式候補に確定し、
  候補13と同様の理由付け(本人の目に留まりやすく返信のハードルが低い)でLINE公式アカウントを
  第一候補チャネル、フリーダイヤル電話を代替チャネルとした。これによりフランチャイズ加盟系
  候補2・13・14の3件はいずれも正式候補化・連絡チャネル確定が完了した。
- フェーズ73(2026-08-17 18:00 UTC): 「次にやること」だった、候補13・14のスタッフ数
  (5名以下該当)の一次情報確認をWebSearchで再試行した。候補13(金井美樹オーナー、おそうじ
  本舗 杉並高井戸店)は店舗紹介記事に「一人暮らしの女性のお客様にも安心していただけるよう
  女性スタッフが対応しています」との記述を新たに確認し、オーナー本人とは別にスタッフが
  存在する間接傍証を得た(正確な人数は依然不明)。候補14(濱暁洋オーナー、おそうじ革命
  世田谷桜新町店)はスタッフ人数に触れた記述が今回も見つからず、第四十一弾以降2回連続で
  新情報なしとなったため、次回は求人記事経由の探索への切り替えを検討する。詳細は
  candidate-longlist-draft.md「第四十五弾」参照。
- フェーズ74(2026-08-17 19:00 UTC): 「次にやること」だった、候補14のスタッフ数の求人記事
  経由再探索と、候補9(仮)の氏名特定(第十八弾で消去法の最有力候補とした柳川敬士さんの
  本人確認)をWebSearchで試みた。候補14は求人情報が見つからず3回連続で新情報なし。候補9は
  柳川敬士さんの具体的な開業時期・所在地(2018年6月・東京都足立区足立西新井店、おそうじ革命
  KIREI produce)が新たに確認できたが、これは候補9の実績仮説(神奈川県・2019年7月開業)と
  地域・時期の両方で矛盾しており、柳川さんも除外と判断した。第十八弾の消去法候補4名
  (細川さん・高野さん・小浦さん・柳川さん)は全員除外となり、候補9の氏名特定は現アプローチ
  では行き詰まった。詳細はcandidate-longlist-draft.md「第四十六弾」参照。
- フェーズ75(2026-08-17 23:00 UTC): 「未確認・次回への申し送り(第四十六弾時点)」だった、
  候補3(hello-osouji.com/onestop-direct.com)の事業比重再確認をWebSearchで再試行した。
  快線屋(ワンストップダイレクト)の事業の出自が「製品販売から取付工事まで」のワンストップ
  提供にあり、分解洗浄クリーニングは対応業者が0.1%程度という差別化された付加サービスと
  位置付けられていること、メインサイトonestop-direct.comのSEOタイトルが「エアコン取り付け」を
  前面に出していることを新たに確認した。売上比率そのものの一次情報や快線屋の会社概要
  (代表者・従業員数)はWebFetchのegress制約により今回も確認できず、候補3は正式候補の
  ステータスを維持したまま次回に持ち越す(詳細はcandidate-longlist-draft.md「第四十七弾」参照)。
- フェーズ76(2026-08-18 03:00 UTC): limit-approaching-notification-design.mdで設計済み
  だった月間生成回数カウント・上限接近通知を、course-set-pashaのUsageCounterProtocol/
  InMemoryUsageCounter/build_usage_noticeと同じ構成でprototype/cloud_function_webhook.pyに
  実装した。本venture固有の差異として、course-set-pashaのプラン別閾値マッピング
  (PLAN_NOTICE_THRESHOLDS)は持たず、設計2節の方針通り3プラン共通の固定閾値
  (NOTICE_THRESHOLD=5)のみとした。process_memo_event()にusage_counter/plan/month引数を
  追加し、status=="generated"かつevent.source.userIdがある場合のみカウント・通知を行う
  (未接続時は従来通りスキップ)。3プランの境界値(35/85/145回目到達・上限超過)を含む
  テスト13件を新規追加し、test_cloud_function_webhook.py全26件・test_post_generation_
  checks.py全41件がパスすることを確認した。実Firestore接続はオーナー承認待ちのため、
  引き続きInMemoryスタブでの検証にとどまる。
- フェーズ77(2026-08-18 04:00 UTC): 「未確認・次回への申し送り(第四十五弾時点)」以来
  持ち越されていた、候補13(金井美樹オーナー、おそうじ本舗 杉並高井戸店)のスタッフ数
  (5名以下該当)の一次情報確認を、キーワードを変えてWebSearchで再試行した
  (candidate-longlist-draft.md第四十八弾)。求人媒体一般へのリンクと既知の店舗紹介記事が
  再ヒットしたのみで、第四十五弾で確認済みの「女性スタッフが対応」以上の新規情報(実人数)は
  得られず、2回連続で新情報なしとなった。候補14が第四十六弾で辿った経過(3回連続新情報なし→
  優先度低下)と同様の兆候であり、次回は求人記事経由の探索を1回試すか他の未着手課題を
  先行させるかの判断が必要と申し送った。
- フェーズ78(2026-08-18 06:00 UTC): フェーズ77の申し送り通り、候補13のスタッフ数確認を
  求人記事経由の検索式(「おそうじ本舗 杉並高井戸店 求人」「同 スタッフ募集」)に切り替えて
  再試行した(candidate-longlist-draft.md第四十九弾)。本部一括採用ページ・求人媒体一般への
  リンクのみがヒットし、店舗単独の求人票・スタッフ人数を示す記述は得られず3回連続で新情報
  なしとなった。候補14が第四十六弾で辿った経過(3回連続新情報なし→優先度低下)と同一
  パターンに達したため、候補13についてもスタッフ数の個別深掘りを一旦打ち切り「要精査」の
  まま維持する方針に転換した。次回は独立系候補6件の深掘り・候補8の地域特定・候補9の氏名
  特定アプローチ再設計等、他の未着手課題を優先する。
- フェーズ79(2026-08-18 07:00 UTC): course-set-pasha・line-reservation-aiには既にある
  unit-economics-estimate.md(決済手数料・Firestore原価・LLM API原価を統合した1業者
  あたり月次粗利試算)が本ventureには未作成だったため新規作成した。既存の
  pricing-plan.md・subscription-billing-cost-estimate.md・llm-api-cost-estimate.mdの
  試算値を統合し、3プランいずれも粗利率84.8〜87.1%(キャッシュなし)・91.6〜92.5%
  (プロンプトキャッシュ利用時)を確保できる見込みと確認した。course-set-pashaとの比較で、
  本ventureは月間利用回数がひとケタ多いためLLM API原価の絶対額が大きく粗利率が3〜6ポイント
  低いこと、プランが上がるほど粗利率がわずかに下がる本venture固有の傾向があることを新たに
  明らかにした。次回は、市場調査が指摘する強い季節性(繁忙期は閑散期の2〜3倍)を踏まえた
  月別(繁忙期/閑散期)の粗利シミュレーションを残課題として整理する。
- フェーズ80(2026-08-18 08:00 UTC): candidate-longlist-draft.md「第四十九弾」の申し送り
  通り、複数メニュー展開のハウスクリーニング業者区分の新規探索を新キーワード(「個人事業主
  一人で 開業」「くらしのマーケット セット 出張」)で再試行した(candidate-longlist-draft.md
  第五十弾)。いずれも開業ガイド記事・ポータルのカテゴリページ・口コミまとめサイトが上位を
  占め、独立系候補6件探索時と同様に個別事業者名への到達率が低い傾向を確認した。この区分は
  汎用の開業ガイド系キーワードでは頭打ちであり、候補13・14をおそうじ本舗ブランド内で発見
  できた時と同じ「ポータル内の個別プロフィール・口コミ本文を直接手がかりにする」方式への
  切り替えが必要と結論した。次回は独立系候補6件(候補1・3・7・10・12)の深掘り・候補8の
  地域特定・候補9の氏名特定アプローチ再設計を優先する。
- フェーズ81(2026-08-18 11:00 UTC): フェーズ80の申し送り通り、複数メニュー展開の
  ハウスクリーニング業者区分の新規探索を、候補13・14を発見した時と同じ「ポータル内の個別
  プロフィール・口コミ本文を直接手がかりにする」検索式に切り替えて再々試行した
  (candidate-longlist-draft.md第五十一弾)。「くらしのマーケット エアコンクリーニング
  ハウスクリーニング セット 出張 個人事業主 口コミ」「site:curama.jp エアコンクリーニング
  ハウスクリーニング 両方 対応 一人で」のいずれも、カテゴリ一覧ページ・比較記事・マガジン
  記事のみがヒットし個別事業者プロフィールには到達せず、2回連続で候補ゼロのまま変化が
  なかった。次回は地域名を先に絞り込む検索式、またはくらしのマーケット以外のポータル
  (ホットペッパー等)への切り替えを試すか、独立系候補6件の深掘り・候補9の氏名特定
  アプローチ再設計を先行させるかを次回判断する。
- フェーズ82(2026-08-18 12:00 UTC): 候補探索がWebSearchの手詰まりで足踏み中のため、
  技術面の未着手課題に切り替えた。line-reservation-ai・course-set-pashaには既にある
  deployment-runbook.mdが本ventureには未作成だった点を解消し、GCPプロジェクト作成承認後の
  実行手順(GCPプロジェクト作成→Firestore有効化→シークレット管理→Cloud Functionsデプロイ→
  LINE公式アカウント開設→結合テスト→本番投入前チェックリスト)を新規整理した
  (deployment-runbook.md)。course-set-pashaの手順書をベースにしつつ、本venture固有の
  想定利用ペース(月60〜100件、繁忙期はさらに増加)を踏まえ、Cloud Functionsの同時実行数に
  余裕を持たせる必要がある点、LINEメッセージ通数消費がフリープラン上限に収まるか結合テストで
  確認する必要がある点を追記した。本ドキュメント作成自体はアカウント作成・課金を伴わない
  机上整理であり、承認前に着手してよい範囲内の作業として実施(手順の実行自体は引き続き
  pending-approval.md記載のオーナー承認待ち)。
- フェーズ83(2026-08-18 15:00 UTC): course-set-pashaのapi-call-failure-handling.md
  相当のドキュメントが本ventureには未作成だった点を解消した。course-set-pashaと同様
  「単方向バッチ処理・Reply APIのみ・Cloud Tasksなし」という前提が一致するため、方針を
  そのまま踏襲しつつ本venture固有の差異(`generate()`に`has_photo`引数を持たない簡略版)を
  反映した設計ドキュメント(api-call-failure-handling.md)を作成し、
  `LlmApiError`/`ReplyApiError`例外・`_generate_with_api_retry()`/`_reply_with_retry()`
  (即時1回のみリトライ)・`API_FAILURE_FALLBACK_MESSAGE`・`MemoProcessResult.api_failure`を
  `prototype/cloud_function_webhook.py`に実装した。`FlakyOnceLlmClient`/
  `AlwaysFailingLlmClient`/`FlakyOnceReplyClient`/`AlwaysFailingReplyClient`スタブを
  `prototype/test_cloud_function_webhook.py`に追加し、LLM API/Reply API呼び出し失敗時の
  リトライ成功・2回とも失敗時のフォールバックの4パターンをテストで確認した(テスト4件追加、
  全45件パス)。実LLM/実LINE API接続後の一次情報確認・レイテンシ実測は引き続き未検証事項
  (詳細は同ドキュメント「未検証・要検討事項」参照)。
- 最終更新: 2026-08-18 15:00 UTC

## 次にやること(候補)

- (解消済み 2026-09-07 21:00 UTC・フェーズ198: 本セクション直下のフェーズ184エントリが
  次回以降の課題として残していた(2)(3)が、実際にはいずれも既に解消済みであるにも
  かかわらず本セクションの記載が更新されないまま古い状態で残っていた記載漏れを発見・
  解消した。(2)`stripe_webhook.receive_stripe_webhook()`〈実HTTPエントリポイント〉への
  `cancellation_push_client`/`portal_link_provider`配線はフェーズ186
  (2026-09-04 12:00 UTC)で実装済み(`get_stripe_runtime_dependencies()`は既存の
  `push_client`・`recovery_push_client`と同様、実LINE Push API接続・実Stripeカスタマー
  ポータル接続がオーナー承認待ちのため意図的にNoneのまま渡さない設計)。(3)解約取り消し
  案内メッセージの問い合わせ導線文言の見直しはフェーズ188(2026-09-04 21:00 UTC)で
  実施済み(`SUBSCRIPTION_CANCELLATION_RESCHEDULED_MESSAGE`を、実在しないお問い合わせ先
  記載への言及から、実際に機能するトークルームへの自由文質問という導線案内へ修正)。
  なお(1)は既にフェーズ195で解消済みとして本セクション上部に記載されており、これで
  フェーズ184エントリの次回以降の課題(1)〜(3)は全て解消済みとなった。コード変更は無い
  ドキュメント整合性の確認のみで、venture全体474件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した(変更前と同じ結果)。承認不要な
  ドキュメント整合性修正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。)
- (解消済み 2026-09-06 00:00 UTC・フェーズ195: 本セクション直下のフェーズ184エントリが
  次回以降の課題(1)として挙げていた「制限モード中の解約予約受理案内の文言整合性
  チェック」は、フェーズ185で文言自体の実装(is_currently_suspended分岐)まで完了して
  おり、本セクションの記載が更新されないまま古い状態で残っていた。フェーズ185が
  新たに残した「文言の妥当性検証」自体もフェーズ195で机上レビューまで実施済み
  (restricted-mode-cancellation-message-copy-review.md参照、実顧客データによる
  再検証のみ引き続き残る)。コード変更は無いドキュメント整合性の確認。)
- (新規解消・フェーズ184、2026-09-04 10:00 UTC: `customer.subscription.deleted`の解約完了
  案内、`customer.subscription.updated`の`cancel_at_period_end`変化(解約予約受理・解約
  取り消し)案内を新規実装した。詳細は上記フェーズ184・
  subscription-cancellation-notification-design.md参照。次回以降の課題として、
  (1)制限モード中〈`payment_suspended_at`設定済み〉の解約予約受理案内の文言整合性チェック
  〈course-set-pashaフェーズ157の横展開〉、(2)`stripe_webhook.receive_stripe_webhook()`
  〈実HTTPエントリポイント〉への`cancellation_push_client`/`portal_link_provider`配線、
  (3)解約取り消し案内メッセージの問い合わせ導線文言の見直しが残る)
- (解消(効果薄と確認) 2026-08-18 08:00 UTC: フェーズ80で複数メニュー展開のハウスクリー
  ニング業者区分の新規探索を「個人事業主 一人で 開業」「くらしのマーケット セット 出張」の
  新キーワードで再試行したが、開業ガイド記事・ポータルのカテゴリページばかりがヒットし
  個別事業者名には到達しなかった。汎用の開業ガイド系キーワードではなくポータル内の個別
  プロフィール・口コミ本文を直接手がかりにする方式への切り替えが必要と結論し、次回以降は
  独立系候補6件の深掘り・候補8の地域特定・候補9の氏名特定アプローチ再設計を先行させる方針に
  転換した。詳細は上記フェーズ80・candidate-longlist-draft.md「第五十弾」参照)
- (解消・打ち切り 2026-08-18 06:00 UTC: 候補13のスタッフ数確認はフェーズ78・第四十九弾で
  3回連続新情報なしとなり、候補14と同様に個別深掘りを打ち切り「要精査」のまま維持する方針に
  転換した。次回は独立系候補6件〈候補1・3・7・10・12〉の深掘り・候補8の地域特定・候補9の
  氏名特定アプローチ再設計等、他の未着手課題を優先する。詳細は上記フェーズ78・
  candidate-longlist-draft.md「第四十九弾」参照)
- 実LLM接続の承認が得られ次第、`count_tokens`エンドポイント(無料)でllm-api-cost-
  estimate.mdのシナリオA/Bどちらに近いか正確なトークン数を確認し、モデル選定
  (Sonnet 5想定)とプロンプトキャッシュ導入(cache_control付与)を実装する
  (詳細は上記フェーズ68・llm-api-cost-estimate.md参照)。
- (継続 2026-08-17 23:00 UTC: 候補3の事業比重再確認をフェーズ75で再試行した。快線屋の
  事業の出自が販売・取付側にあることを示す間接傍証は得られたが、売上比率そのものの一次
  情報・会社概要(代表者・従業員数)はWebFetchのegress制約により今回も未確認のまま。
  正式候補ステータスは維持。詳細は上記フェーズ75・candidate-longlist-draft.md
  「第四十七弾」参照)
- (一部解消 2026-08-17 18:00 UTC: 候補13・14のスタッフ数確認をフェーズ73で再試行した。
  候補13は「女性スタッフが対応」という間接傍証を新たに得た。候補14は2回連続で新情報が
  得られず、次回は求人記事経由の探索への切り替えを検討する。詳細は上記フェーズ73・
  candidate-longlist-draft.md「第四十五弾」参照)
- (保留へ転換 2026-08-17 19:00 UTC: 候補14のスタッフ数を求人記事経由でフェーズ74で
  再試行したが求人情報自体が見つからず3回連続で新情報なしとなったため、優先度を下げ
  他の未着手課題を先行させる方針に転換した。詳細は上記フェーズ74・
  candidate-longlist-draft.md「第四十六弾」参照)
- (解消済み 2026-08-17 17:00 UTC: 候補2を正式候補へ昇格させるかの最終判断と、初回コンタクト
  文面〈initial-contact-message-draft.md〉への電話・LINE公式チャネルの反映をフェーズ72で
  行った。詳細は上記フェーズ72・candidate-longlist-draft.md「第四十四弾」参照。フランチャイズ
  加盟系候補2・13・14の3件はいずれも正式候補化・連絡チャネル確定が完了し、残るは候補13・14の
  スタッフ数〈5名以下該当〉の一次情報確認)
- (解消済み 2026-08-17 06:00 UTC: フランチャイズ加盟系候補〈候補13・14〉向けの
  ヒアリングリハーサル台本調整をフェーズ67で行った。Q11を本題としてそのまま使う点を
  中心に、連絡チャネル・深掘り質問の差分を整理した。詳細は上記フェーズ67・
  interview-rehearsal-script.md「候補13・候補14向けの調整(フランチャイズ加盟系)」参照。
  候補2は正式候補への昇格が未確定のため対象外とした)
- (解消済み 2026-08-17 05:00 UTC: 候補13・14の店舗ページ問い合わせフォーム・ブログコメント欄の
  有無確認をフェーズ66で行った。候補13は本部公式問い合わせフォーム・専用HP・LINE公式を保有、
  候補14は専用ブログで稼働継続〈開業4年目・研修講師〉を裏付け。詳細は上記フェーズ66・
  candidate-longlist-draft.md「第四十一弾」参照。残るはいずれもスタッフ数の一次情報での
  直接確認〈WebFetch egress制約により持ち越し〉)
- (一部解消 2026-08-17 13:00 UTC: 候補2の所在エリア・店舗の実在性をフェーズ70で本部公式
  サイトの店舗ページ・店舗独自サイトという一次情報で確認した。ただし氏名表記の異体字差異
  〈篠崎/篠﨑〉が残り、店舗独自サイト(osouji-abenoekimae.com)経由の問い合わせ窓口有無も
  WebFetch制約により未確認のため、初回コンタクトの実送信対象には引き続き含めない。詳細は
  上記フェーズ70・candidate-longlist-draft.md「第四十二弾」参照)
- (解消済み 2026-08-17 04:00 UTC: 候補2の所在エリア特定をフェーズ65で行い、「大阪府
  阿倍野駅前店(登録住所は大阪市生野区中川)」と暫定特定した。詳細は上記フェーズ65・
  candidate-longlist-draft.md「第四十弾」参照)
- 候補13・14の店舗ページ問い合わせフォーム・ブログコメント欄の有無確認(WebFetchのegress
  制約により未確認)。
- 候補13・14のスタッフ数(5名以下該当)の一次情報での直接確認は、WebFetchのegress制約により
  引き続き未解決(間接傍証止まり)。実接続(オーナー承認後)の際に優先確認する課題として残す。
- (解消済み 2026-08-17 03:00 UTC: フランチャイズ加盟系候補向けの初回コンタクト文面の草案作成に
  フェーズ64で着手した。詳細は上記フェーズ64・initial-contact-message-draft.md参照)
- (解消済み 2026-08-17 02:00 UTC: 候補14(仮)のスタッフ数・稼働継続確認をフェーズ63で行い、
  候補2・13と同基準で正式候補に昇格、フランチャイズ加盟系候補を候補2・13・14の3件で確定した。
  詳細は上記フェーズ63・candidate-longlist-draft.md「第三十九弾」参照)
- (解消済み 2026-08-17 00:59 UTC: おそうじ本舗以外のブランドからの探索をフェーズ62で行い、
  「おそうじ革命」世田谷桜新町店の濱暁洋オーナーを候補14(仮)として発見・仮登録した。詳細は
  上記フェーズ62・candidate-longlist-draft.md「第三十八弾」参照)
- 候補13の店舗詳細ページ本文・現在のスタッフ数の一次情報での直接確認(WebFetchのegress制約に
  より持ち越し)。次回はWebSearchでの追加スニペット取得や別角度からの確認を試みる。
- (解消済み 2026-08-16 19:00 UTC: フランチャイズ加盟系候補4〜6の精査継続か除外確定かの判断を
  フェーズ60で行った。3件とも複数名スタッフ体制を示唆する記述が確認されたため正式に除外確定と
  した。詳細は上記フェーズ60・candidate-longlist-draft.md「第三十六弾」参照)
- (解消済み 2026-08-16 17:00 UTC: 候補13〈仮〉の氏名・所在エリア確認をフェーズ58で行った。
  「金井美樹オーナー(おそうじ本舗 杉並高井戸店、東京都杉並区)」と判明し正式候補に昇格。
  詳細は上記フェーズ58・candidate-longlist-draft.md「第三十四弾」参照)
- (解消済み 2026-08-16 15:00 UTC: 独立系候補6件〈候補1・3・7・10・12〉で目標下限に到達し
  新規探索が頭打ちだったため、フェーズ57でフランチャイズ加盟系への軸足転換を判断した。詳細は
  上記フェーズ57・candidate-longlist-draft.md「第三十三弾」参照)
- (解消済み 2026-08-16 12:00 UTC: 候補12(東京住まいる)のスタッフ数確認をフェーズ56で
  3回目試行したが新情報なし。候補1・7・3と同様に間接傍証のみで正式候補に昇格させた。詳細は
  上記フェーズ56・candidate-longlist-draft.md「第三十二弾」参照)
- (解消済み 2026-08-16 07:00 UTC: 「解約」インテントの誤検知境界設計をフェーズ54・
  llm-system-prompt-draft.md厳守事項6aで行った。schema/output.schema.json相当への反映
  〈status enum拡張案〉、実LLM接続後の判定精度検証、機械チェック実装は次の課題として残る。
  詳細は上記フェーズ54参照)
- 季節に応じたプラン変更のしやすさへのニーズ確認は、customer-interview-design.mdの質問項目
  追加として今後反映する。(詳細は上記フェーズ53参照)
- 候補12(東京住まいる)のクリーニングと設置工事(電気工事業登録)の事業比重を候補3と
  同様の観点で次回さらに確認し、正式候補への昇格を判断する。スタッフ数(5名以下)の
  確認も引き続き課題。(詳細はcandidate-longlist-draft.md「第三十弾」参照)
- (解消済み 2026-08-16 03:00 UTC: 候補12のスタッフ数・「住宅メンテナンス事業」の事業比重
  確認にフェーズ52で着手した。分解洗浄主力の訴求は確認できたが電気工事関連の言及もあり、
  正式候補への昇格判断は次回に持ち越し。詳細は上記フェーズ52・candidate-longlist-draft.md
  「第三十弾」参照)
- 独立系候補は5件(候補1・3・7・10・12暫定)、目標(6〜7件)まで残り1〜2件のため、
  次回も新規候補探索を継続する。
- (解消済み 2026-08-16 02:00 UTC: 独立系の新規候補探索をフェーズ51で継続し、候補12(暫定・
  東京住まいる)を新規発見した。あわせて発見した「エアタクミ」はフランチャイズ本部と判明し
  除外条件に該当するため候補に加えなかった。詳細は上記フェーズ51・candidate-longlist-draft.md
  「第二十九弾」参照)
- (解消済み 2026-08-16 01:00 UTC: 候補11(エアクリ)は保留とし、独立系の新規候補探索
  (残り2〜3件、目標6〜7件)を優先する方針とした。(詳細はcandidate-longlist-draft.md
  「第二十八弾」参照)
- interview-rehearsal-script.mdへの「技術指導・研修事業を兼業する候補」向け留意点の反映は、
  該当候補が正式候補に確定した段階で行う。(詳細は上記フェーズ50・
  interview-candidate-selection-criteria.md参照)
- (解消済み 2026-08-16 01:00 UTC: 候補11自身の所在エリア・代表者名・スタッフ数の特定を
  フェーズ50で試みたが3回連続で未特定のまま。詳細は上記フェーズ50・candidate-longlist-draft.md
  「第二十八弾」参照)
- (解消済み 2026-08-16 00:00 UTC: 候補11の類似ドメイン異同確認をフェーズ49で行い、
  aircle.net等4件が無関係の別事業者であることを確認した。詳細は上記フェーズ49・
  candidate-longlist-draft.md「第二十七弾」参照)
- (解消済み 2026-08-15 21:00 UTC: 独立系候補の追加確保をフェーズ48で継続し、候補11
  〈エアクリ〉を新規発見した。詳細は上記フェーズ48・candidate-longlist-draft.md
  「第二十六弾」参照)
- 独立系候補は4件(候補1・3・7・10)となり目標(6〜7件)まで残り2〜3件のため、
  次回も新規候補探索を継続する。(詳細はcandidate-longlist-draft.md「第二十五弾」参照)
- (解消済み 2026-08-15 19:00 UTC: 候補10の専用サイト・専用訴求の有無をフェーズ47で
  確認し、必須条件該当を確認して正式候補に昇格させた。詳細は上記フェーズ47・
  candidate-longlist-draft.md第二十五弾参照)
- (解消済み 2026-08-15 18:00 UTC: 候補10のスタッフ数・主力メニュー該当確認にフェーズ46で
  着手した。幅広いメニュー構成が判明し「必須条件の該当確認中」のまま持ち越しとなった。
  詳細は上記フェーズ46・candidate-longlist-draft.md第二十四弾参照)
- (解消済み 2026-08-15 17:00 UTC: 独立系候補の追加確保を先行する方針を採り、候補10
  〈キキのおそうじ屋〉を新規発見した。詳細は上記フェーズ45・candidate-longlist-draft.md
  第二十三弾参照)
- (解消済み 2026-08-15 16:00 UTC: リハーサル台本を候補3〈hello-osouji.com〉・候補7
  〈Clean Labo〉向けにも展開した。詳細は上記フェーズ44・interview-rehearsal-script.md
  「候補3・候補7向けの調整」参照)

- (解消済み 2026-08-15 07:00 UTC: 複数メニュー展開のハウスクリーニング業者区分の新規探索が
  頭打ちのため方針転換し、既発見の独立系候補〈候補1・3・7〉のメニュー内容をフェーズ39で
  個別確認した。候補1・7は必須条件への該当を明確化できたが、候補3は取付・販売主体の
  姉妹サイトとクリーニング専門サイトを分けて運営している実態が判明し、クリーニングの
  事業比重は依然不明瞭なまま残る)
- (解消済み 2026-08-15 07:58 UTC: 候補7と店舗ID〈054122114〉の同一/別事業者確認を
  フェーズ40で行った。054122114は埼玉県さいたま市緑区の無関係の別事業者と判明し、
  店舗ID重複疑惑は解消。候補7のスタッフ数〈5名以下〉一次情報での直接確認は
  「店長本人が訪問」という間接傍証止まりで未解決のまま残る)
- (解消済み 2026-08-15 10:00 UTC: 候補3〈hello-osouji.com/ワンストップダイレクト〉の
  事業全体における取付・販売とクリーニングの比重確認をフェーズ41で行った。取付・販売
  〈onestop-direct.com〉とクリーニング〈hello-osouji.com〉を別ドメインで独立運用している
  実態から必須条件〈訪問分解洗浄が主力〉への該当を確認し正式候補に昇格。スタッフ数
  〈5名以下〉の一次情報での直接確認は候補1・7と同様間接傍証止まりで未解決のまま残る)
- (解消済み 2026-08-15 01:00 UTC: 月間生成回数カウント用データストア〈Firestore等〉の
  読み書き課金の原価試算をフェーズ37・subscription-billing-cost-estimate.mdで行った。
  数百業者規模までは無料枠内に収まる見込みだが、最繁忙日の日次操作数の仮定〈20回/日〉は
  実運用データでの再検証が必要な課題として残る)
- (解消済み 2026-08-14 23:00 UTC: 本venture固有の季節性を踏まえた上限接近時の事前通知設計を
  フェーズ36・limit-approaching-notification-design.mdで行った。「残り5回」固定閾値の
  妥当性検証・繁忙期固有閾値の要否は実運用データ待ちの課題として残る)
- (解消済み 2026-08-14 22:00 UTC: 月間生成回数を積算する軽量データストア〈Firestore等〉の
  導入方針・技術構成をtech-stack.mdとして新規作成した。course-set-pashaの最小構成
  〈ユーザー1人=1ドキュメント、month・countのみ〉を踏襲する方針とした)
- (解消済み 2026-08-14 03:00 UTC: aircon-pasha-tests.ymlの初回CI実行結果をフェーズ27で
  確認した。status: completed / conclusion: success、ローカル確認結果と一致。次に
  aircon-pasha配下を変更するコミットで改めてrun結果を確認する)
- prototype/cloud_function_webhook.pyのLLM呼び出し・返信送信は実クライアント未接続の
  スタブのままのため、実LLM API接続後は実際の生成結果に対してvalidate_llm_outputが
  想定通り機能するかの再検証が必要(オーナー承認待ち)。
- prototype/post_generation_checks.pyのヒューリスティックは、course-set-pashaと同様
  キーワード近傍探索に依存しており、実LLM接続後は拾いきれない違反パターンの収集・
  ルール改善が必要になる見込み(実LLM呼び出しはオーナー承認待ち)。
- 候補8(猫の手/本田二三惠、curama.jp/849994132/)は3回連続で地域特定に至らなかったため、
  次回はブログ投稿経由の探索を試すか、それでも不明なら保留・除外に回して他の代替候補探索に
  切り替えるかを判断する。あわせてSER562451587(保護猫3匹の癒し系店長/屋号「幸せの種」)との
  関係(同一事業者か別事業者か)も整理する。
- 複数メニュー展開のハウスクリーニング業者区分は、curama.jp事業者プロフィール単位の
  絞り込み方式が今回も新規候補につながらなかったため、優先度を下げ他の未着手課題を先行させる。
- (解消済み 2026-08-14 12:00 UTC: 候補1の運営法人をフェーズ30で「リノビー合同会社」
  〈法人番号9330003009063、2021年設立〉と確度高く確認した。「ニシムラ・プロバイズ
  株式会社」は誤情報と判断し追跡打ち切り。2024年11月の本店移転〈中央区下通→南区護藤町〉
  も判明し、複数住所表記の一部を整理できた。残るのは東区上南部〈店舗所在地〉と南区護藤町
  〈法人登記上の本店〉の関係整理のみで、優先度は下げる)
- (解消済み 2026-08-14 16:00 UTC: 候補4〈山元オーナー〉の開業時期・スタッフ数確認を
  フェーズ31で再試行したが、開業時期は依然不明、スタッフ体制は候補5・6と同様「複数名
  在籍」を示唆する間接情報にとどまった。5回目の試行で新情報の増分がほぼ止まったため、
  候補4〜6の個別深掘りは打ち切り、要精査〈除外候補寄り〉のまま維持する方針に転換した)
- (解消済み 2026-08-14 18:00 UTC: フランチャイズ加盟区分の代替候補探索をフェーズ32で
  新方針(アントレの個別オーナーレポート経由)で実施した。神奈川県・2019年7月開業・
  ワンオペ・年商1,300万円という有望な実績〈候補9・仮〉を発見したが氏名は未特定。
  次回は柳川敬士さん・細川宗晧さん・小浦さゆりさん・高野恭平さんの各レポートを
  個別に確認し氏名を特定する)
- (一部解消・保留 2026-08-14 20:00 UTC: フェーズ33で柳川敬士さん・細川宗晧さん・
  小浦さゆりさん・高野恭平さんの各オーナーレポートを個別にWebSearchした。細川さん・
  高野さん・小浦さんの3名は候補9〈神奈川県・2019年7月開業・ワンオペ・年商1,300万円〉の
  実績と矛盾し除外、消去法で柳川さんが最有力だがWebFetchのegress制約により本人確認が
  取れず氏名確定には至らなかった。これ以上の絞り込みは新情報の増分が乏しいと判断し保留、
  他の未着手課題を先行させる方針に転換した)
- (解消(除外確定) 2026-08-17 19:00 UTC: フェーズ74で柳川敬士さんの本人確認を再試行した
  ところ、実際の開業時期・所在地は2018年6月・東京都足立区足立西新井店(おそうじ革命
  KIREI produce)であることが判明し、候補9の実績仮説〈神奈川県・2019年7月開業〉と地域・
  時期の両方で矛盾するため柳川さんも除外と判断した。第十八弾の消去法候補4名は全員除外と
  なり、候補9の氏名特定は現アプローチ〈アントレ個別オーナーレポート経由の消去法〉では
  行き詰まった。次回再開する場合は探索アプローチの再設計〈新キーワード・別媒体〉が必要
  〈詳細はcandidate-longlist-draft.md「第四十六弾」参照〉)
- (解消(打ち切り) 2026-08-18 14:00 UTC: 複数メニュー展開のハウスクリーニング業者区分の
  探索を、くらしのマーケット以外のポータル(ユアマイスター/yourmystar.jp)への切り替えと
  地域先絞り込みの検索式でフェーズ続き(candidate-longlist-draft.md第五十二弾)として再試行
  したが、個別事業者のプロフィールページには到達できず新規候補ゼロだった。第五十弾・
  第五十一弾と合わせ3回連続で新規候補ゼロとなったため、候補13・14と同様の基準で本区分の
  探索を一旦打ち切り、独立系候補6件の深掘り・候補8の地域特定・候補9の氏名特定アプローチ
  再設計・候補3の売上比率確認を優先する方針に転換した)
- ロングリストが選定基準の目標件数(独立系6〜7件・フランチャイズ加盟3〜4件・複合メニュー
  業者3件程度)に近づいた段階で、course-set-pashaのinitial-contact-message-draft.mdに
  相当する初回コンタクト文面の草案を作成する。
- 上記が揃った段階で、line-reservation-aiのinterview-rehearsal-script.mdに
  相当するリハーサル台本を作成し、質問数13問が想定時間(10〜15分)に収まるか机上で検証する。
- 実LLM呼び出し・SNS API連携等、外部サービスとの実接続はオーナー承認が必要なため、
  設計・下書き作成の範囲に留める。
- (解消済み 2026-08-16 15:00 UTC: 独立系候補が6件で目標下限に到達し新規探索が頭打ちに
  なっていたことを受け、フェーズ57で候補選定の軸足を独立系からフランチャイズ加盟系に
  転換した。web-repo.jp「フランチャイズWEBリポート」で候補2〈篠崎昌則オーナー〉と同種の
  新規インタビュー記事(専門学校職員から独立した女性オーナーの4年間の歩み)を発見し、
  候補13〈仮、氏名未確認〉としてcandidate-longlist-draft.md 第三十三弾にロングリスト
  仮登録した。次回は氏名・所在エリア・スタッフ数〈5名以下該当〉の確認を優先する)
- フェーズ84(2026-08-18 18:00 UTC): 候補9(仮、神奈川県・2019年7月開業・ワンオペ・
  年商1,300万円)の氏名特定について、第十七・十八弾で行き詰まった「アントレの個別
  オーナーレポート経由の消去法」とは別の新アプローチ(フランチャイズ本部公式サイトの
  地域別店舗一覧・月次開店告知記事アーカイブ経由)を設計・試行した
  (candidate-longlist-draft.md第五十三弾)。神奈川大和店の開店告知記事等を辿ったが
  開店年が2023年で候補9の実績(2019年)と不一致、月次開店告知アーカイブも2019年7月分の
  番号特定には至らず、WebFetchのegress制約下では新アプローチも手詰まりと判明した。
  候補9の氏名特定は一旦凍結し、次回以降は独立系候補6件の深掘り・候補8の地域特定・
  候補3の売上比率確認を優先する方針とした。
- フェーズ85(2026-08-18 21:00 UTC): 候補3(hello-osouji.com/onestop-direct.com、
  運営主体「快線屋」)の売上比率(%)・会社概要確認をcandidate-longlist-draft.md第五十四弾で
  再試行した。快線屋の公式サイトが従来把握のhello-osouji.com/onestop-direct.comとは別の
  kaisen-niigata.comであることを新たに確認したが、同サイトへのWebFetchはEGRESS_BLOCKED、
  WebSearchのスニペット経由でも会社概要・売上比率につながる情報は得られず、候補8・9と
  同じ構造的制約(egress制約下での一次情報未到達)で行き詰まった。候補3・8・9の3課題は
  いずれも同一制約によるものと判断し、同種アプローチの反復は次回以降停止する方針とした。
  次回は独立系候補のスタッフ数確認について間接的な手がかり(求人情報・口コミ等)への
  探索軸切り替えを試すか、候補研究以外の未着手領域を優先するかを判断する。
- フェーズ91(2026-08-21 08:00 UTC): llm-system-prompt-draft.md「次の課題」の最後の残項目
  だった、post_generation_checks.py相当の機械チェック(course-set-pashaのcheck_subscription_
  notice_consistency()相当)を実装した。厳守事項6aのkind別制約(cancellation_unclearでは
  カスタマーポータル・手続き完了文言の混入禁止、cancellation_intent/downgrade_intentでは
  includes_portal_link=trueと本文中のポータル言及〈PORTAL_KEYWORDS・URLプレースホルダ・
  短縮URLパターン〉との整合)をヒューリスティックに検証するcheck_subscription_notice_
  consistency()を新設し、run_all_checksに組み込んだ。test_post_generation_checks.pyに
  テスト6件を追加(全25件パス)、schema/validate_test_cases.pyのCI1〜CI3フィクスチャが
  新チェックにも違反しないことを確認した(FixtureCasesTest経由、8件パス)。これで
  llm-system-prompt-draft.md「次の課題」欄の項目はすべて解消済みとなった。
- フェーズ90(2026-08-21 05:00 UTC): 候補研究がWebFetchのegress制約で頭打ちのため、
  技術設計側の未着手課題(llm-system-prompt-draft.md「次の課題」1点目)を前進させた。
  厳守事項6a(解約意図検知)の`status`分岐(cancellation_intent/downgrade_intent/
  cancellation_unclear)に対応するschema/output.schema.jsonの改訂(`subscription_procedure_notice`
  フィールド新設)、course-set-pashaのフェーズ54と同じ構成のPortalLinkProvider Protocol・
  render_subscription_procedure_notice()のprototype/cloud_function_webhook.pyへの実装、
  schema/validate_test_cases.pyへのCI1〜CI3フィクスチャ追加(全8件パス)を行った
  (テスト9件追加、全58件パス)。あわせてsubscription-cancellation-flow-design.mdの
  「未検証の仮説・次の課題」欄にあった解約意図検知境界の未着手記述が、実際には
  llm-system-prompt-draft.md厳守事項6aとして既に整理済みだったことを確認し、記述を
  解消済みへ更新した(ドキュメント間の同期漏れの解消)。
- フェーズ92(2026-08-21 10:00 UTC): 候補10・12がcandidate-longlist-draft.md第三十二弾
  (2026-08-16 12:00 UTC)時点で既に正式候補(独立系5件目・6件目相当)に昇格していたにも
  かかわらず、initial-contact-message-draft.mdとinterview-rehearsal-script.mdへの反映が
  漏れたまま5日間放置されていたことを発見し、両ドキュメントに候補10(キキのおそうじ屋/
  kikinoosoujiya.com)・候補12(東京住まいる/tokyo-smile.jp)の記載を追加した。
  initial-contact-message-draft.mdは「候補ごとの留意点」に2候補分の項目を追加し、
  「独立系の目標件数(6〜7件)に対し現状3件」等の古い件数記述を現状(5件)に更新。
  interview-rehearsal-script.mdは既存の「候補3・候補7向けの調整」と同じ構成で
  「候補10・候補12向けの調整」を新設し、両候補とも既存の差分パターン(候補7型の電話冒頭の
  一言・候補3型の話題限定の一言)の組み合わせで対応できることを確認した。両候補とも
  問い合わせフォーム・電話番号等の連絡チャネル自体は一次情報未確認のまま残っており、
  次回はkikinoosoujiya.com・tokyo-smile.jpの連絡窓口確認を優先課題とする。
- フェーズ93(2026-08-21 11:00 UTC): フェーズ92の申し送り通り、候補10(キキのおそうじ屋/
  kikinoosoujiya.com)・候補12(東京住まいる/tokyo-smile.jp)の連絡チャネルをWebSearchで
  確認した(candidate-longlist-draft.md第五十七弾)。候補10は公式サイトの問い合わせ
  フォーム(kikinoosoujiya.com/contact)とメールアドレス(kikinoosoujiya@gmail.com)を確認でき、
  initial-contact-message-draft.mdの連絡チャネル記載を更新した。候補12は連絡先が未確認の
  まま残ったが、その過程でWebSearchのAI要約が無関係な別会社(tokyo-smile.co.jp/株式会社
  東京スマイル、不動産・住宅支援業)の電話番号・会社概要を候補12の情報として誤って返す
  事例を発見した。これは候補1・候補7・候補8で既出の「屋号・ドメイン類似による誤結合」と
  同種のリスクが4件目として現れたものであり、interview-candidate-selection-criteria.mdに
  「屋号・ドメイン類似による誤結合への注意」節を新設し、候補の公式ドメインと情報源URLの
  一致確認を必須手順として明文化した。次回は候補12の連絡先確認(tokyo-smile.jp限定での
  再探索)、または独立系候補が概ね揃ったことを踏まえた初回コンタクト実施の是非をオーナーに
  確認する準備を優先する。
- フェーズ94(2026-08-21 12:00 UTC): フェーズ93の申し送り通り、初回コンタクト実施の是非を
  オーナーに確認する準備を進めた。initial-contact-message-draft.mdを確認したところ、独立系
  候補5件(候補1・3・7・10・12)・フランチャイズ加盟候補3件(候補2・13・14)の計8件について
  連絡チャネル・文面草案・候補ごとの留意点が出揃っており、line-reservation-ai(2026-07-30
  01:58 UTC承認済み)・course-set-pasha(2026-08-09 01:00 UTC)と同じ「顧客ヒアリング実施の
  承認確認」を行える状態に達したと判断した。候補12(東京住まいる)のみ連絡先が一次情報未確認
  のまま残るが、他7件は連絡チャネル確認済みのため、候補12を除く7件から着手できる旨を含めて
  pending-approval.mdに承認確認事項を追記した。本人への電話・メール等の実連絡はオーナーの
  直接指示があるまで一切行わない。次回は候補12の連絡先確認(tokyo-smile.jp限定)を継続するか、
  オーナーからの承認可否を待つ間に他の未着手領域(実LLM接続後の生成品質検証設計等)を
  前進させるかを判断する。
- フェーズ95(2026-08-21 14:00 UTC): フェーズ94の申し送り通り、承認待ちの間に前進できる
  未着手領域として、llm-system-prompt-draft.mdの未検証事項に残っていた「1メモで複数台の
  エアコンを同時に扱うケースの頻度」をWebSearchで調査した(market-research.md追記)。
  「エアコンクリーニング 1回の訪問 複数台 依頼 料金 セット割引」で検索した結果、2台目以降
  1台あたり1,000〜3,300円程度の割引が業界標準として存在すると確認でき、同一訪問先で複数台を
  同時に分解洗浄する依頼は一般的なパターンと判断した。これを受け、course-set-pashaのフェーズ11
  改訂(history_row→history_rows配列化)と同じ設計判断で、出力3を単一オブジェクトから配列に
  変更した。schema/output.schema.json・schema/validate_test_cases.py(複数台ケース
  G4_multiple_units_same_visit新規追加、items対応のバリデータ拡張)・llm-system-prompt-draft.md・
  output-samples-validation.mdに反映し、schema/validate_test_cases.pyを実行して9件全件パスを
  確認した。一方で、prototype/cloud_function_webhook.py・prototype/post_generation_checks.py
  (および対応するtest_*.py)は旧仕様の単一オブジェクト`history_row`のままで未更新のため、
  現時点ではスキーマ・設計ドキュメントとprototypeコードの間に不整合が生じている。次回は
  この2ファイル(+テスト)を`history_rows`配列対応に更新することを最優先とする。
- フェーズ96(2026-08-21 17:00 UTC): フェーズ95の申し送り通り、prototype/cloud_function_webhook.py・
  prototype/post_generation_checks.py(+対応するtest_*.py)を`history_rows`配列対応に更新した。
  cloud_function_webhook.pyはformat_history_row_text()を1台分の整形に据え置きつつ、新設の
  format_history_rows_text()で複数台の場合に「[1台目]」「[2台目]」の見出しを付けて連結する形とした
  (1件のみの場合は従来通り見出し無し、既存の返信文言との後方互換を維持)。post_generation_checks.py
  側はcheck_model_type_mentioned_in_text()・check_additional_treatment_mentioned_in_text()・
  check_next_recommended_date_history_care_guide_consistency()の3チェックをhistory_rows配列を
  要素ごとにループする形に変更した(course-set-pashaのエリア別チェックと同じ設計)。
  この過程で、schema/validate_test_cases.pyのG4_multiple_units_same_visitフィクスチャに
  実データ不整合(history_rows[*].model_type_and_capacityが「壁掛け型2.8kW(リビング)」のような
  表記だったのに対し、completion_report.bodyは「リビングの壁掛け型2.8kW」という語順で記述して
  おり、両者が文字列として一致しない)を発見した。これはcheck_model_type_mentioned_in_text()が
  history_row単数版のままだったフェーズ95時点では検出できなかった潜在バグで、今回の配列化に
  伴い初めて機械チェックの対象になったことで顕在化した。schema/output.schema.jsonのdescription
  記載例(「リビング2.8kW・寝室2.2kW」の語順)に合わせ、history_rows側の値を「リビングの
  壁掛け型2.8kW」「寝室の壁掛け型2.2kW」に修正して解消した(body側は変更不要)。
  prototype配下のtest_cloud_function_webhook.py・test_post_generation_checks.pyにG4フィクスチャ・
  複数台ケースを使った新規テストを追加し、schema/validate_test_cases.py実行(9件パス)・
  prototype配下の全テスト実行(67件パス)をいずれも確認した。次回は候補12(東京住まいる、
  tokyo-smile.jp限定)の連絡先確認、またはオーナーからの初回コンタクト承認可否を待つ間の
  他の未着手領域(実LLM接続後の生成品質検証設計等)の前進を優先する。
- フェーズ97(2026-08-21 19:00 UTC): フェーズ96の申し送り通り、候補12(東京住まいる/
  tokyo-smile.jp)の連絡チャネルをtokyo-smile.jpドメイン限定で再調査し(candidate-longlist-draft.md
  第五十八弾)、トップページ内蔵の申込フォーム(送信後スタッフ折り返し方式)を確認、
  initial-contact-message-draft.mdの候補12欄に反映した。これで独立系候補(候補1・3・7・10・12)
  全件で何らかの連絡チャネルが判明した状態に達した。あわせて、候補1(rhinohands)・候補7
  (「クリーンラボ」)・候補8(「猫の手」)に続き候補12でも発生した「屋号・ドメイン類似による
  AI要約の誤結合」(tokyo-smile.co.jpという無関係な別会社情報が混入)を、通算4件目の再発事例として
  interview-candidate-selection-criteria.mdに探索手順(ドメイン一致確認の徹底、未確認情報は
  確定させない)として明文化した。
- フェーズ98(2026-08-21 20:00 UTC): フェーズ96・97の申し送り通り、承認待ちの間に前進できる
  未着手領域として「実LLM接続後の生成品質検証設計」に着手し、llm-quality-verification-plan.mdを
  新規作成した。output-samples-validation.mdの9ケース(G1〜G4・OOS1・II1・CI1〜CI3)について、
  厳守事項1〜8ごとに検証観点・機械チェック可否・人手判定要否を整理し、人手判定項目は同一入力で
  3回生成し1回でも抵触があれば不合格とする基準を仮設定した。本ドキュメントの作成自体はAPIキー
  取得・課金を伴わない机上作業であり、実際のLLM API呼び出しは引き続きオーナー承認待ちのまま
  未実施。
- フェーズ99(2026-08-22 07:00 UTC): llm-quality-verification-plan.mdの検証手順1が
  「llm_callスタブ相当の関数に注入する」という抽象的な記述だったため、実際に
  prototype/cloud_function_webhook.pyを確認し、既存の`LlmCallClient`Protocol
  (`generate(memo_text, retry_context)`)への差し替えのみで着手可能であることを具体的に
  確認・記述した(呼び出し元の`_generate_with_api_retry()`等の変更は不要)。承認が下り次第
  迷わず着手できる状態を維持する目的の小規模な整備。次回は候補研究の残課題(独立系全件の
  連絡チャネル判明を受け、フランチャイズ加盟候補2・13・14側の連絡チャネル確認の要否整理)、
  またはオーナーの初回コンタクト承認可否を待つ間の他領域の前進を検討する。
- フェーズ100(2026-08-22 08:00 UTC): sns-blog-example-observation.mdの「未検証事項」1点目
  だった、個人事業主・独立系業者に特化したSNS投稿実例の再調査にWebSearchで着手した。
  候補2・13・14の連絡チャネル確認は初回コンタクト文面草案時点(initial-contact-message-
  draft.md)で既に確定済み(2026-08-17)と判明したため優先度を見送った。個別事業者ブログ
  本文への直接アクセスは実行環境のegressプロキシによりブロックされる制約
  (`EGRESS_BLOCKED`)を確認した一方、Instagramの検索結果からは「#エアコンクリーニング」
  「#ビフォーアフター」を付けた独立系・小規模事業者と見られるアカウントが絵文字(🫧・📸等)を
  積極的に使う傾向を確認した。本サービスのですます調・絵文字不使用という出力方針(厳守事項8)
  を変更する根拠にはならないと判断したが、実在業者の「素の」発信スタイルとの差異は今後の
  ヒアリング確認項目候補として記録した。詳細はsns-blog-example-observation.md「追記
  (2026-08-22 08:00 UTC・フェーズ100)」参照。次回はcustomer-interview-design.md相当の
  ヒアリング設計への同項目の反映、またはオーナーの初回コンタクト承認可否を待つ間の
  他領域の前進を検討する。
- (注記: フェーズ101〜114は個別ドキュメント側(follow-unfollow-event-handling-design.md・
  user-account-linking-design.md・data-retention-policy.md等)とgit commitログには記録されて
  いるが、本READMEのフェーズログへの追記がフェーズ100で止まっていた。詳細はgit log
  (b64f15f・b5f9ef9・a7fd472・13488f6等のcommitメッセージ)参照。フェーズ115から本READMEへの
  記録を再開する。)
- フェーズ115(2026-08-23 20:00 UTC): follow-unfollow-event-handling-design.md「残課題」・
  フェーズ114で実装した`dispatch_webhook_events()`の先に残っていた「実HTTPリクエスト
  (署名ヘッダ付きJSONボディ)を受け取り、署名検証を通してからdispatch_webhook_events()へ
  渡す入口」を、webhook-http-entry-point-design.mdとして新規設計した。本ventureには
  course-set-pasha・line-reservation-aiには既にあった`verify_line_signature()`
  (HMAC-SHA256 + Base64、標準ライブラリのみ)自体が未実装だったため、設計・実装ともに
  新設した。あわせて`WebhookReceiverResult`・`receive_webhook()`
  (署名検証→JSONパース→`events`キー確認→`dispatch_webhook_events()`委譲、の4段階、
  course-set-pashaのreceive_webhook()と同じ設計)をprototype/cloud_function_webhook.pyに
  実装し、test_cloud_function_webhook.pyに`VerifyLineSignatureTest`・`ReceiveWebhookTest`
  (計7件)を追加、prototype配下の全テスト実行で116件全件パスを確認した。次回は実際の
  Cloud Functions(`functions_framework`)のリクエストオブジェクトから`body`・署名ヘッダを
  取り出して`receive_webhook()`に渡す`main(request)`薄い配線(course-set-pashaフェーズ83
  相当)を優先する。
- フェーズ116(2026-08-23 21:00 UTC): フェーズ115の申し送り・webhook-http-entry-point-design.md
  「残課題」だった`main(request)`薄い配線に着手した。course-set-pashaのcloud_function_webhook.py
  (`get_runtime_dependencies()`・`main()`)と同じ設計で、`get_runtime_dependencies()`
  (実クレデンシャル未接続のため現時点は空辞書を返すファクトリ)・`main(request)`
  (`functions_framework`のRequestインターフェース`get_data()`・`headers.get(...)`のみに依存し、
  環境変数`LINE_CHANNEL_SECRET`からchannel_secretを取得、`receive_webhook()`へ委譲)を
  prototype/cloud_function_webhook.pyに実装した。テストはcourse-set-pashaの
  `_StubFlaskRequest`・`MainEntryPointTest`をそのまま踏襲し5件追加、prototype配下の全テスト
  実行で121件全件パス・schema/validate_test_cases.py実行(9件パス)をいずれも確認した。これで
  webhook-http-entry-point-design.mdの残課題のうち、実デプロイ・アカウント作成に該当しない
  範囲(署名検証〜HTTPエントリポイントまでの処理ロジック自体)は完了した。次回は本venture未着手の
  llm-quality-verification-plan.md相当(実LLM接続後の生成品質検証設計、course-set-pasha・
  line-reservation-aiには既存)の新規作成、または候補研究の残課題の前進を優先する。
- フェーズ117(2026-08-24 00:00 UTC): フェーズ116の申し送りを確認したところ、
  llm-quality-verification-plan.mdは既にフェーズ98(2026-08-21 20:00 UTC)で新規作成済み
  であり、申し送り自体が古い状態を参照した誤りだったと判明した。改めて各ドキュメントの
  「残課題」を棚卸しした結果、subscription-cancellation-flow-design.md「本venture固有の
  論点: 季節性に伴うダウングレードの偏り」に残っていた「想定顧客ヒアリングで『季節に応じた
  プラン変更のしやすさ』自体へのニーズを確認する必要がある(customer-interview-design.md
  作成時の追加論点候補)」に対応した。customer-interview-design.mdの質問Bセクションに
  質問7a(繁忙期対応プランと通常プランを季節に応じて切り替える運用の手続き・請求の分かり
  やすさ、および「解約せず一時的に生成を止める」選択肢へのニーズを問う質問)を新設し、
  全14問から全15問に更新、所要時間見積もり・未検証の仮説節の記述もあわせて更新した。
  subscription-cancellation-flow-design.md側にも解消済みの旨を追記した。実在の業者への
  ヒアリング実施自体は引き続きオーナー承認待ち(customer-interview-design.md「実施に
  あたっての留意点」参照)。次回はinterview-candidate-selection-criteria.md相当の
  選定基準を踏まえた候補研究の残課題、またはllm-quality-verification-plan.mdに残る
  実LLM接続後の検証(承認待ちのため机上準備のみ可能な範囲)の前進を優先する。
- フェーズ118(2026-08-24 03:00 UTC): candidate-readiness-summary.mdが「次回以降の候補研究は
  優先度が低く、llm-quality-verification-plan.mdの精緻化等を優先する方が生産的」と提案していた
  点、およびフェーズ117の申し送りを踏まえ、llm-quality-verification-plan.md「残る未確定事項」
  3点目(検証結果の記録先を検証着手段階で判断する)への準備として、
  llm-quality-verification-results-template.mdを新規作成した。output-samples-validation.mdの
  9ケース(G1〜G4・OOS1・II1・CI1〜CI3)×各3試行分の記録表(検証観点表#1〜#8に対応する列、
  機械/人手の別を明記)、トークン数・コスト実測記録欄、総合結果サマリ欄を先に用意し、実LLM接続の
  承認が下りた際にその場で記入するだけで着手できる状態にした。本ドキュメント自体は空欄の
  テンプレートでありAPIキー取得・課金を伴わないため承認不要。次回はテンプレートの空欄を実際に
  埋める作業(オーナー承認待ち)以外の残課題として、character-limit-fallback-design.mdの
  ソフト閾値検討(これも実LLM接続待ちで着手不可と記録されている)以外に着手可能な領域が
  無いか棚卸しし、無ければ候補研究の残課題(スタッフ数5名以下の直接確認等)に優先度を戻すことを
  検討する。
- フェーズ119(2026-08-24 06:00 UTC): フェーズ118の申し送りを踏まえ棚卸しした結果、
  unit-economics-estimate.md「残課題(新規)」1点目(季節性を踏まえた月別シミュレーションが
  未着手)が残っていたことに対応した。market-research.mdの季節性言及(繁忙期は施工件数が
  閑散期の2〜3倍)を踏まえ、繁忙期(6〜9月の4ヶ月・倍率2.5倍)/閑散期(8ヶ月)で利用回数が
  変動する前提の年間シミュレーションを追加した。3プランいずれも季節変動を織り込んだ年間
  平均粗利率(86.3〜88.5%)が、既存の「毎月ちょうど使い切る」単純化試算の粗利率
  (84.8〜87.1%)を上回るという結果になり、閑散期の原価減少効果が繁忙期の超過課金コストを
  上回るためと分析した。実LLM・実決済接続やヒアリング実施を要さない机上試算のため承認不要。
  次回はcharacter-limit-fallback-design.mdのソフト閾値検討(実LLM接続待ちで着手不可のまま)
  以外に着手可能な残課題の棚卸しを継続するか、候補研究の残課題(スタッフ数5名以下の直接
  確認等)に優先度を戻すことを検討する。
- フェーズ120(2026-08-24 08:00 UTC): subscription-billing-cost-estimate.md「残課題(新規)」
  2点目、決済手数料3.6%が「一次情報未確認の仮定値」だった点にWebSearchで対応した。Stripe
  Japanの公開情報を確認し、国内カード決済の基本料率3.6%自体は裏付けが取れた一方、本venture
  が想定するStripe Billing(月額サブスクの継続課金)利用時は0.5%が上乗せされ合計4.1%程度に
  なる可能性、JCBブランドでは消費税加算で実質約3.96%になる可能性の2点を新たに確認した。
  「決済手数料3.6%の一次情報確認(2026-08-24追記)」節を新設し、4.1%採用時の固定月額分・
  超過課金分の手数料額を再計算した参考値を記載。いずれもcourse-set-pashaの結論(決済手数料が
  粗利率を左右する優先コスト項目)を変えるほどの差ではないと確認した。正式な料率確定は
  実際の契約時(オーナー承認待ち)の一次情報再確認に委ねる。実LLM・実決済接続を伴わない
  WebSearchでの公開情報確認のみのため承認不要。次回はキャッシュ有効期限1時間TTL側の
  一次情報確認(llm-api-cost-estimate.md記載の残課題)、またはcharacter-limit-fallback-design.md
  以外の棚卸し残課題への着手を検討する。
- フェーズ121(2026-08-24 14:00 UTC): フェーズ120の申し送り通り、キャッシュ有効期限1時間TTLの
  料金条件をWebSearchで確認した(Claude Platform Docs「Prompt caching」等の一次情報系ソースが
  一致)。デフォルト5分TTLの書き込み単価(通常入力の約1.25倍)は既存の前提通りである一方、
  `cache_control`に`"ttl": "1h"`を明示指定する1時間TTLは書き込み単価が通常入力の約2倍になる
  (読み取り単価0.1倍は共通)ことを新たに確認した。1時間TTLは呼び出し間隔が10分を超えて
  空く場合に有効で、概ね3回目以降の生成で書き込みコスト増分を回収できる計算になる。本venture
  は業者ごとの生成間隔にばらつきがあるため、5分TTL固定・1時間TTL固定・間隔に応じた動的切替の
  いずれを採用するかは実LLM接続後の利用間隔実測データを見て判断する方針とし、
  llm-api-cost-estimate.mdに「1時間TTLの一次情報確認(2026-08-24追記)」節として反映した
  (結論・次のステップ候補にも反映)。WebSearchでの公開情報確認のみのため承認不要。これで
  フェーズ118で棚卸しした「character-limit-fallback-design.md以外に着手可能な残課題」は
  一通り解消したため、次回は候補研究の残課題(候補13・14のスタッフ数5名以下の直接確認等、
  WebFetchのegress制約により持ち越し中)に優先度を戻すか、他venture・アイデア領域の前進を
  検討する。
- フェーズ122(2026-08-24 17:00 UTC): フェーズ121の申し送り通り候補研究の残課題(候補13・14の
  スタッフ数5名以下の直接確認)にもう一度取り組み、candidate-longlist-draft.mdの第五十九弾
  としてWebSearchを再試行したが、第四十四弾以降と同じ頭打ちパターンが再現され新規情報は
  得られなかった。8候補全件で屋号・所在地・連絡チャネルの一次情報確認は既に完了しており、
  候補選定プロセスの材料としては揃っている一方、スタッフ数のみWebSearchでの継続調査では
  これ以上の進展が見込めないと判断し、本弾をもってスタッフ数確認のための毎時WebSearch
  再試行を打ち切ることにした(以後は初回コンタクト承認後のヒアリング過程で自然に確認する
  運用に切替え)。candidate-longlist-draft.md・candidate-readiness-summary.mdに打ち切りの
  経緯と方針転換を追記した。WebSearchでの公開情報確認のみで承認不要。次回は候補研究以外の
  他venture・アイデア領域の前進(course-set-pasha・line-reservation-aiの残課題、または
  新規アイデアの検討)を優先する。
- フェーズ123(2026-08-24 22:00 UTC): フェーズ122の申し送り通り候補研究以外の領域に前進先を
  切替え、data-retention-policy.md「今後の課題」に残っていた削除候補化トリガー
  (Stripe解約Webhook受信時の`deletion_candidate_at`マーク付け、course-set-pashaの
  stripe-cancellation-deletion-candidate-trigger-design.md相当)を新規設計した
  (stripe-cancellation-deletion-candidate-trigger-design.md新規作成)。
  `user_profile/{user_id}`への`deletion_candidate_at`フィールド追加、
  `customer.subscription.deleted`受信時に365日後を削除候補時刻として記録する
  `mark_deletion_candidate_on_subscription_deleted()`、再契約時に取り消す
  `clear_deletion_candidate_on_subscription_reactivated()`、月次バッチから呼ぶ想定の
  `list_deletion_candidates()`の3関数を設計した。本venture固有の留意点として、
  Checkout Session作成時に`client_reference_id`へ既知の`user_id`を設定できる
  (user-account-linking-design.md 4節)ため`checkout.session.completed`の処理は
  course-set-pashaより単純化されている一方、`customer.subscription.*`系イベントは
  引き続き`stripe_customer_id → user_id`の逆引きが必要である点を整理した。
  data-retention-policy.md「今後の課題」にも解消済みの旨を追記した。実Stripe Webhook
  受信口の設計・`prototype/`への実装はいずれも未着手のまま次回以降の課題として残る。
- フェーズ141(2026-08-28 12:00 UTC): payment-failure-dunning-design.md「残課題」に
  残っていた「`_is_generation_paused`の判定条件拡張(制限モード状態を含める)」に対応した。
  course-set-pashaフェーズ140の`_is_payment_suspended()`と同じ考え方で、既存関数を拡張
  するのではなく別関数`_is_payment_suspended(profile)`として新設し(判定条件が
  `upgraded_at`の有無で排他的なため責務を分離)、`process_memo_event()`に
  `PAYMENT_SUSPENDED_MESSAGE`を返す分岐(`MemoProcessResult.payment_suspended`)として
  配線した。本ventureはcourse-set-pasha(検知時刻+猶予日数から都度算出)と異なり、
  フェーズ140で追加済みの`payment_suspended_at`フィールドの設定有無で判定する設計を
  踏襲したため、猶予期間経過を検知するスケジューラが未実装の現時点ではこの分岐はまだ
  実際には発火しない(判定ロジック・応答文言・テストのみ先行整備、スケジューラ実装時に
  書き込み配線を追加するだけで機能する)。CTAボタンはpostback方式のquick_replyとし、
  `UPDATE_PAYMENT_METHOD_POSTBACK_DATA`を仮に用意したが、遷移先のStripe Customer Portal
  実装・`process_postback_event()`への配線は未着手のまま次回以降の課題として残す。
  テスト4件追加、venture全体239件全件パス・schema検証9件パスを確認した。承認不要な
  設計・実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は
  発生していないためpending-approval.mdへの追記なし。
- フェーズ142(2026-08-28 15:00 UTC): payment-failure-dunning-design.md「残課題」に
  残っていたStripe Customer Portal(支払い方法更新用URL発行)の要否・実装方式の検討に
  対応した。コード調査の結果、本ventureには既に`render_subscription_procedure_notice()`
  (解約・プラン変更案内向け、フェーズ131以前から存在)が使う`PortalLinkProvider`
  Protocol(`get_portal_url(user_id) -> Optional[str]`でStripe Billing Portalの
  一時URLを取得する差し替え可能な口)があり、新規クライアント種別を追加せずそのまま
  再利用できると判明した。`process_postback_event()`に`portal_link_provider`引数を
  追加し、`UPDATE_PAYMENT_METHOD_POSTBACK_DATA`受信時はこれまでの
  `build_checkout_session_params()`/`checkout_session_client.create()`経路とは別に
  `portal_link_provider.get_portal_url(user_id)`を呼んでURLを案内する分岐
  (`format_payment_portal_reply_message()`新設)を実装した。未接続・取得失敗時は
  `render_subscription_procedure_notice()`と同じ`PORTAL_LINK_UNAVAILABLE_FALLBACK`へ
  差し替える(ボタンタップに無反応で応じることを避けるため)。`dispatch_webhook_events()`
  にも`portal_link_provider`を配線した。テスト5件追加(process_postback_event向け4件・
  dispatch_webhook_events向け1件)、venture全体244件全件パス・schema検証9件パスを
  確認した。承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・アカウント
  作成・支払い等は発生していないためpending-approval.mdへの追記なし。次回は
  猶予期間終了直前リマインドを送信するスケジューラ(trial-end-scheduler-design.mdの
  日次バッチと同種の仕組みを流用できる見込み、payment-failure-dunning-design.md
  「残課題」参照)への着手を検討する。
- フェーズ143(2026-08-28 16:00 UTC): payment-failure-dunning-design.md「残課題」に
  残っていた猶予期間終了直前リマインドを送信するスケジューラを設計・実装した
  (payment-failure-reminder-scheduler-design.md新規作成)。trial-end-scheduler-design.md
  (フェーズ133)と同じ全体構成(Cloud Scheduler日次バッチ→対象抽出→Flex Message送信→
  フラグ書き込み)を踏襲し、猶予期間7日のうち3日前(検知から4日経過時点)に1回のみ
  リマインドを送る設計とした。既存の`payment_failure_detected_at`・`payment_suspended_at`
  だけでは「リマインド送信済みか」を区別できなかったため、`trial_end_notified_at`と
  同じ役割の`payment_failure_reminder_sent_at`フィールドを新設し(user_id_linking.py)、
  `prototype/payment_failure_reminder_scheduler.py`に`select_due_payment_failure_
  reminders()`・`build_payment_failure_reminder_flex_message()`(ボタンは既存の
  `UPDATE_PAYMENT_METHOD_BUTTON_LABEL`/`UPDATE_PAYMENT_METHOD_POSTBACK_DATA`を再利用、
  新規クライアント種別は不要)・`send_payment_failure_reminders()`を実装した。あわせて
  `payment_failure.py`の`clear_payment_failure_on_success()`が新フィールドもクリアする
  よう拡張し(決済成功後に再度失敗した際もリマインドが送れるようにするための対応)、
  テスト19件追加、venture全体263件全件パス・schema検証9件パスを確認した。承認不要な
  設計・実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は
  発生していないためpending-approval.mdへの追記なし。次回は猶予期間(7日)経過後に
  制限モードへ自動移行させるスケジューラ本体(`payment_suspended_at`への書き込み配線、
  payment-failure-reminder-scheduler-design.md「今後の課題」参照)への着手を検討する。
- フェーズ145(2026-08-28 18:00 UTC): payment-failure-reminder-scheduler-design.md
  「今後の課題」に残っていた、猶予期間(7日)経過後に制限モードへ自動移行させる
  スケジューラ本体を実装した。trial_end_scheduler.py・payment_failure_reminder_
  scheduler.pyと同じ全体構成(対象抽出→Flex Message送信→フラグ書き込み)を踏襲し、
  新規モジュール`prototype/payment_suspension_scheduler.py`に
  `select_due_payment_suspensions()`(`payment_failure_detected_at`から7日以上経過かつ
  `payment_suspended_at`未設定のユーザーを抽出、「以上」の範囲条件で日次実行の遅延・
  欠落に耐える設計は他スケジューラと同一)・`build_payment_suspension_flex_message()`・
  `send_payment_suspensions()`を実装した。Push通知の本文はcloud_function_webhook.pyの
  `PAYMENT_SUSPENDED_MESSAGE`(リプライ時に返す文言)をそのまま再利用し、プロアクティブな
  制限モード移行通知とその後のリプライ案内とで文言が食い違わないようにした。書き込みは
  Push送信成功後にのみ行う設計(失敗時は次回バッチで再試行、他スケジューラと同じ
  「書き込み一発+自然な再試行」方式)とした。テスト12件追加、venture全体275件全件パス・
  schema検証9件パスを確認した。承認不要な設計・実装・テスト追加のみで、外部サービスへの
  公開・アカウント作成・支払い等は発生していないためpending-approval.mdへの追記なし。
  これでpayment-failure-dunning-design.md「残課題」に残っていたコード実装系のタスクは
  一通り実装済みとなった(残るのは実Cloud Scheduler・LINE Push Message API接続等、
  オーナー承認待ちのインフラ構築のみ)。次回は他venture(line-reservation-ai・
  course-set-pasha)の状況も踏まえ、本ventureで未着手の領域への着手を検討する。
- フェーズ146(2026-08-28 21:00 UTC): payment-failure-dunning-design.md 4節末尾に先行して
  書き残していた「猶予期間中に決済が成功した場合の復旧通知の3分岐(制限モードからの復旧/
  猶予期間中の完了通知/状態リセットのみ)」を、line-reservation-aiのフェーズ続き115
  (`classify_payment_succeeded()`)と同じ考え方で移植し、新規`prototype/payment_
  recovery_notification.py`に`classify_payment_recovery()`・`handle_payment_succeeded()`
  として実装した。本ventureはline-reservation-aiと異なり決済失敗検知時(段階1)の通知を
  実際に送信する配線がまだ存在しないため、「猶予期間中に一度でも通知済みか」の判定は
  本venture唯一の送信済みフラグである`payment_failure_reminder_sent_at`のみで行う設計
  とした(制限モードからの復旧は既存文言をそのまま使用、猶予期間中の完了通知は新設した
  `PAYMENT_CONFIRMED_IN_GRACE_MESSAGE`(「再開」ではなく「解消」と表現)を使用)。状態の
  クリアは既存の`clear_payment_failure_on_success()`をそのまま再利用した。テスト13件
  追加、venture全体288件全件パス・schema検証9件パスを確認した。承認不要な設計・実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は発生していないため
  pending-approval.mdへの追記なし。実際のStripe Webhook受信エンドポイントからの呼び出し
  配線、および決済失敗検知時(段階1)通知の実送信配線自体は次回以降の課題として残る
  (payment-failure-dunning-design.md該当箇所に追記済み)。
- フェーズ147(2026-08-29 02:00 UTC): payment-failure-dunning-design.md「残課題」に
  残っていた「決済失敗検知時(段階1)通知の実送信配線」に対応した。
  `prototype/payment_failure.py`に`handle_payment_failure_detected()`を新設し、design
  4節「決済失敗検知時(猶予期間開始)」の文言を`build_payment_failure_detected_flex_
  message()`でFlex Message化(既存の`UPDATE_PAYMENT_METHOD_BUTTON_LABEL`/`_POSTBACK_DATA`
  ボタンを再利用、payment_failure_reminder_scheduler.pyと同じ構成)し、送信成功時のみ
  `mark_payment_failure_detected()`で状態を書き込む設計とした(フェーズ146の
  `handle_payment_succeeded()`と対称に、送信失敗時は状態を一切変更せずWebhookリトライに
  委ねる)。`stripe_dispatch.py`の`dispatch_stripe_event()`に`push_client`引数
  (省略時はこれまで通り`mark_payment_failure_detected()`を直接呼び通知は送信しない、
  後方互換)を追加し、`invoice.payment_failed`受信時に配線した
  (`payment_failure_notification_failed_user_ids`を結果へ新設し、送信失敗を区別できる
  ようにした)。テスト6件追加(test_payment_failure.py 4件・test_stripe_dispatch.py 2件)、
  venture全体294件全件パス・schema検証9件パスを確認した。承認不要な設計・実装・テスト
  追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。なお`invoice.payment_succeeded`側の復旧通知
  (`handle_payment_succeeded()`、フェーズ146で実装済みだが`dispatch_stripe_event()`への
  配線は未着手のまま)は、モジュールごとに`LinePushDeliveryError`を別クラスとして定義
  している既存の慣習上、本フェーズの`push_client`とは別の配線検討(例外クラスの共通化、
  または`invoice.payment_succeeded`専用の別引数を設けるか)が必要と判断し、次回以降の
  課題として残した。次回はこの`invoice.payment_succeeded`側の復旧通知配線への着手、
  または他venture・アイデア領域の前進を優先候補とする。
- フェーズ148(2026-08-29 04:00 UTC): フェーズ147の申し送り通り、`invoice.payment_
  succeeded`側の復旧通知配線に着手した。フェーズ147時点で挙がっていた2案(例外クラスの
  共通化/専用の別引数を設ける)のうち、他の各スケジューラ(trial_end_scheduler・
  payment_failure_reminder_scheduler・payment_suspension_scheduler等)がいずれも自分
  専用の`push_client`・`LinePushDeliveryError`を持つ既存パターンとの一貫性を優先し、
  後者(別引数)を採用した。`stripe_dispatch.py`の`dispatch_stripe_event()`に
  `recovery_push_client`引数(省略時はこれまで通り`clear_payment_failure_on_success()`を
  直接呼び通知は送信しない、後方互換)を追加し、`invoice.payment_succeeded`受信時に
  `payment_store`の現在状態を`PaymentFailureReminderUserState`へ詰め替えて
  `handle_payment_succeeded()`(payment_recovery_notification.py、フェーズ146)を呼ぶ
  よう配線した(`payment_recovery_notification_failed_user_ids`を結果へ新設し、送信失敗を
  区別できるようにした。送信失敗時は状態を変更せずWebhookリトライに委ねる設計はフェーズ147の
  `handle_payment_failure_detected()`と対称)。テスト4件追加(制限モードからの復旧通知/
  猶予期間中の無通知リセット/通常課金での無処理/送信失敗時の状態未変更、いずれも
  test_stripe_dispatch.py)、venture全体298件全件パス・schema検証9件パスを確認した。
  承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。これでpayment-failure-dunning-
  design.md 4・6節に残っていた2つの通知実送信配線(段階1検知・決済成功復旧)はいずれも
  `dispatch_stripe_event()`から呼び出し可能な状態になった。実際のStripe Webhook HTTP
  エントリポイント自体・実LINE Push API接続・実Stripeアカウント接続はいずれも引き続き
  オーナー承認待ちのまま残る(pending-approval.md参照)。次回は他venture・アイデア領域の
  前進、または猶予期間(7日)終了後に制限モードへ自動移行させるスケジューラ配線(design 6節
  「残課題」)を検討する。
- フェーズ149(2026-08-29 07:00 UTC): 各設計docの「残課題」を棚卸しした結果、
  stripe-webhook-http-entry-point-design.mdに残る`resolve_user_id`実装(既に
  フェーズ140以降で対応済みだが本節の更新が漏れていた)以外に、コード側の実際の配線漏れを
  発見した。`stripe_dispatch.py`の`dispatch_stripe_event()`は`payment_store`・
  `push_client`・`recovery_push_client`の3引数(フェーズ140・147・148で追加)により
  `invoice.payment_failed`/`invoice.payment_succeeded`(決済失敗検知・復旧通知)を
  処理できる設計になっていたが、`prototype/stripe_webhook.py`の`receive_stripe_webhook()`
  (実HTTPエントリポイントに最も近い層)はこの3引数を一切受け取らず、常に`None`のまま
  `dispatch_stripe_event()`へ委譲していたため、HTTPエントリポイント経由の実際の経路では
  両イベントが`ignored_types`に落ちてしまう配線漏れがあった(`dispatch_stripe_event()`
  単体のテストは既存だったが、`receive_stripe_webhook()`を通した一気通貫のテストが
  無かったため気付かれていなかった)。`receive_stripe_webhook()`に同名の3引数
  (`payment_store`/`push_client`/`recovery_push_client`、いずれも省略時`None`で
  従来通りの後方互換)を追加し、`dispatch_stripe_event()`へそのまま委譲する薄い配線を
  追加して解消した。テスト7件追加(`payment_store`省略時のignored_types確認・
  `payment_store`指定時の状態書き込み・`push_client`指定時の通知送信と送信失敗時の
  状態未変更・`recovery_push_client`指定時の復旧通知送信と送信失敗時の状態未変更、
  いずれも`prototype/test_stripe_webhook.py`
  `ReceiveStripeWebhookPaymentFailureWiringTest`)、venture全体305件全件パス・
  schema検証9件パスを確認した。あわせてstripe-webhook-http-entry-point-design.md
  「残課題」に本フェーズの対応内容と、フェーズ140以降で既に解消済みだった
  `resolve_user_id`項目の更新漏れをまとめて反映した。承認不要な設計・実装・テスト
  追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。なお`main(request)`相当(実Cloud Functionsの
  `functions_framework`リクエストからのbody・`Stripe-Signature`ヘッダ取り出し配線)は
  Stripe側にはまだ存在せず(LINE側`cloud_function_webhook.main()`のみ実装済み)、
  次回以降の課題として残る。
- フェーズ150(2026-08-29 09:00 UTC): フェーズ149末尾で次回課題として残った、Stripe版
  `main(request)`(実Cloud Functionsの`functions_framework`リクエストからの`body`・
  `Stripe-Signature`ヘッダ取り出し配線)をstripe-webhook-http-entry-point-design.md
  「残課題」2点目に沿って実装した。course-set-pashaの`prototype/stripe_webhook.py`の
  `main(request)`・`get_stripe_runtime_dependencies()`を土台としつつ、本venture固有の
  差異(専用の`PaymentFailureStoreProtocol`スタブを持たず`UserProfileStoreProtocol`が
  duck typingで満たす設計)を反映し、`get_stripe_runtime_dependencies()`は
  `InMemoryUserProfileStore()`を1つ生成して`user_profile_store`・`payment_store`の
  両方として渡す形にした。`push_client`・`recovery_push_client`は実LINE Push API接続
  (チャネルアクセストークン)がオーナー承認待ちのため意図的に渡さず、状態の読み書きは
  できるが実通知送信はまだ行われない状態にとどめた(payment-failure-dunning-design.md
  6節と同じ区別)。環境変数名は設計どおり`STRIPE_WEBHOOK_SECRET`とした。テスト13件追加
  (`_StubFlaskRequest`を使った`main()`本体の署名検証・環境変数未設定時401・
  `get_stripe_runtime_dependencies()`の出力が`receive_stripe_webhook()`に受理される
  ことの確認、course-set-pashaと同じ紐付け解決の回帰防止テスト2件を含む、いずれも
  `prototype/test_stripe_webhook.py`)、venture全体312件全件パス・schema検証9件パスを
  確認した。承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い等は今回発生していないためpending-approval.mdへの追記なし。あわせて
  stripe-webhook-http-entry-point-design.md「残課題」2点目を解消済みに更新した。
  実際のStripeアカウント接続・Webhookエンドポイント登録・`STRIPE_WEBHOOK_SECRET`の
  実際の値の取得はいずれも引き続きオーナー承認待ちのまま残る(pending-approval.md参照)。
- フェーズ151(2026-08-29 14:00 UTC): 各設計docの残課題を棚卸しした結果、既に実装済み
  (フェーズ111・112・113・132等)にもかかわらずドキュメント側の更新が漏れていた残課題を
  複数発見・整理した。follow-unfollow-event-handling-design.mdが「未実装」としていた
  `process_follow_event()`・`process_unfollow_event()`・`dispatch_webhook_events()`は
  実際には既に実装済み(prototype/cloud_function_webhook.py)、user-account-linking-design.md
  が「pending-approval.md未記録」としていた申込フォーム作成案件は実際には2026-08-23
  04:00 UTC付けで記録済み、「data-retention-policy.md相当が未作成」としていた点も
  フェーズ108で既に新規作成済みであることを確認し、いずれも解消済みとして更新した。
  その上で、真に未対応だった2点に着手した。(1)user-account-linking-design.md
  「未検証・残課題」の`LINKING_SUCCESS_MESSAGE`・`LINKING_REQUIRED_MESSAGE`
  (連携コード解決成功・連携コード送信依頼の案内文言)の確定文言化を、
  tone-and-manner-guideline.mdに新設した「連携コード関連文言の最終確定」節で行った
  (宛先・見出し要否・謝罪表現のいずれもガイドラインの既存方針と整合することを確認し、
  現行の実装文言のまま確定文言として採用)。(2)同ドキュメントが未実施としていた
  「6文字・辞書引き一致」ロジックの境界値確認(施工メモの書き出し文言との偶然一致
  可能性)について、prototype/test_user_id_linking.pyにテスト2件を追加した
  (コード生成用アルファベットが号数・電圧表記に頻出する`0`・`1`・`O`・`I`・`L`を
  含まないことの確認、および実際にコードが1件発行された状態で「壁掛型2.2」「100V電源」
  等の実際的なメモ書き出し文言や実在コードに酷似する1文字違いの文字列がいずれも
  誤判定されないことの確認)。テスト2件追加、venture全体314件全件パス・schema検証9件
  パスを確認した。承認不要なドキュメント整理・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ152(2026-08-29 17:00 UTC): フェーズ151の棚卸しの続きとして、
  stripe-webhook-http-entry-point-design.md「残課題」に取り残されていたドキュメント記載
  漏れをもう1件発見・解消した。`checkout.session.completed`の受信配線について「本設計の
  範囲外のまま残る」と記載され続けていたが、実際にはcheckout-session-completed-handling-
  design.md(フェーズ140台)で`handle_checkout_session_completed()`として既に実装・
  `receive_stripe_webhook()`へ配線済みであることを確認し、解消済みとして反映した。
  コード変更は無し、設計docの現状反映のみ。venture全体314件全件パスを確認した(変更前と
  同数、テスト自体は変更していないため差分なしを確認する目的での再実行)。承認不要な
  ドキュメント整理のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生して
  いないためpending-approval.mdへの追記なし。
- フェーズ153(2026-08-29 23:00 UTC): trial-end-scheduler-design.md 5節に残っていた
  「トライアル終了後の『生成一時停止』判定の実コード実装は本venture側でまだ未着手」という
  記載が、実際にはフェーズ138で`_is_generation_paused()`として実装済みであるにも
  かかわらず更新されていなかった(同ドキュメントが作成されたフェーズ133時点ではまだ
  未実装だったための書き漏れ)ことに気づき、解消済みとして反映した。あわせて、この
  棚卸しの過程で、`send_trial_end_notifications()`(trial_end_scheduler.py)が書き込む
  `trial_end_notified_at`と`_is_generation_paused()`(cloud_function_webhook.py)が読む
  `trial_end_notified_at`が、実際に同一の`InMemoryUserProfileStore`(user_id_linking.py)を
  介して正しくつながることを確認する一気通貫テストがどちらのテストファイルにも存在
  しなかった(`test_trial_end_scheduler.py`のテストはローカル定義のスタブストア、
  `test_cloud_function_webhook.py`のテストは`trial_end_notified_at`を直接設定した
  ストアを使っており、両モジュールを実際に接続するテストが抜けていた)ことを発見し、
  `test_cloud_function_webhook.py`に`TrialEndSchedulerToGenerationPausedWiringTest`を
  新設した(スケジューラの通知送信→書き込まれた`trial_end_notified_at`により次回メモが
  一時停止応答になることの確認、および14日未満でスケジューラ対象外だったユーザーは
  一時停止しないことの確認、テスト2件)。フェーズ149で発見した`stripe_webhook.py`の
  配線漏れと同種の「単体テストはあるが結線テストが無い」観点の点検。テスト2件追加、
  venture全体316件全件パス・schema検証9件パスを確認した。承認不要なドキュメント整理・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していない
  ためpending-approval.mdへの追記なし。
- フェーズ154(2026-08-30 01:00 UTC): payment-failure-dunning-design.md 6節「残課題」に
  残っていたドキュメント記載漏れを解消した。「`invoice.payment_succeeded`側の復旧通知の
  `dispatch_stripe_event()`への配線は次回以降の課題」という記載が、実際にはフェーズ148で
  `recovery_push_client`引数として既に配線済み、フェーズ149で実HTTPエントリポイント
  (`stripe_webhook.py`の`receive_stripe_webhook()`)側の委譲漏れも解消済みであるにも
  かかわらず未対応のまま残っていた(該当記載がフェーズ147時点で書かれたための書き漏れ)。
  コード変更は無し(ドキュメント整理のみ)、venture全体316件全件パスを再確認した。
  承認不要なドキュメント整理のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。
- フェーズ155(2026-08-30 04:00 UTC): 各設計docの残課題を棚卸しした結果、
  `cloud_function_webhook.py`の`_is_payment_suspended()`直前のコメントに、フェーズ145で
  `payment_suspension_scheduler.py`の`send_payment_suspensions()`として既に実装済みの
  スケジューラを「次回以降の課題として未実装」と記載したままの更新漏れを発見した
  (`user_id_linking.py`側の`UserProfile`docstringは既にフェーズ145実装済みと正しく
  記載していたが、`cloud_function_webhook.py`側のコメントのみ古いままだった)。この
  棚卸しの過程で、`test_payment_suspension_scheduler.py`の各テストがローカル定義の
  スタブストアのみを使っており、`send_payment_suspensions()`が書き込む
  `payment_suspended_at`と`_is_payment_suspended()`が読む`payment_suspended_at`が
  実際に同一の`InMemoryUserProfileStore`を介して正しくつながることを確認する一気通貫
  テストがどちらのテストファイルにも存在しなかった(フェーズ149の`stripe_webhook.py`・
  フェーズ153の`trial_end_scheduler.py`と同種の「単体テストはあるが結線テストが無い」
  観点の抜け)ことを発見し、`test_cloud_function_webhook.py`に
  `PaymentSuspensionSchedulerToPaymentSuspendedWiringTest`を新設した(スケジューラの
  送信→書き込まれた`payment_suspended_at`により次回メモが制限モード応答になることの
  確認、および猶予期間7日未経過のユーザーはスケジューラ対象外で制限モードにならない
  ことの確認、テスト2件)。あわせてコメントをフェーズ145実装済みの旨に更新し、
  payment-failure-dunning-design.md 6節「残課題」にも反映した。テスト2件追加、venture
  全体318件全件パス・schema検証9件パスを確認した。承認不要なドキュメント整理・テスト
  追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ156(2026-08-30 07:00 UTC): trial-end-scheduler-design.md 5節に記載の
  「`user_profile`ストアから対象ユーザーを抽出」部分について、実際に
  `InMemoryUserProfileStore`(`user_id_linking.py`)から`trial_end_scheduler.
  TrialUserState`を組み立てる関数が存在しない配線漏れ(course-set-pashaが
  フェーズ158で解消したのと同種の観点)を発見し、`build_trial_user_states()`を
  新設した。あわせて、`stripe_webhook.handle_checkout_session_completed()`が
  書き込む`upgraded_at`と`trial_end_scheduler.select_due_trial_end_notifications()`
  が読む`upgraded_at`が、`build_trial_user_states()`を介して実際に同一の
  `InMemoryUserProfileStore`経由でつながることを確認する結線テスト
  (`StripeWebhookUpgradedAtToTrialEndSchedulerWiringTest`、
  `test_trial_end_scheduler.py`)を追加した。テスト4件追加、venture全体322件全件
  パス・schema検証9件パスを確認した。承認不要な設計・実装・テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ157(2026-08-30 11:00 UTC): trial-end-scheduler-design.md 2節に残っていた
  「条件(A)(生成回数10回到達)側の実装(`process_memo_event()`相当)は本venture未着手」
  という記載が、実際にはフェーズ137(trial-end-condition-a-cta-design.md)で既に実装
  済み(その後フェーズ138で「生成一時停止」判定にも統合済み)だったにもかかわらず、
  本ドキュメント(フェーズ133作成)側の更新が漏れていた記載漏れを解消した。あわせて、
  `process_memo_event()`が条件A到達時に書き込む`trial_end_notified_at`と、本モジュールの
  `select_due_trial_end_notifications()`(条件B側)が読む`trial_end_notified_at`が、
  `build_trial_user_states()`を介して実際に同一の`InMemoryUserProfileStore`経由で
  つながり、条件A到達後は条件B側の日次送信対象から自動的に除外される(二重送信しない)
  ことを確認する結線テスト(`ConditionAWriteExcludesFromTrialEndSchedulerWiringTest`、
  `test_trial_end_scheduler.py`、条件A未到達〈9回目〉では引き続き条件B側の対象に
  残ることを確認するケースも含め2件)を追加した。テスト2件追加、venture全体324件全件
  パス・schema検証9件パスを確認した。承認不要な設計・テスト追加のみで、外部サービスへの
  公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ158(2026-08-30 14:00 UTC): checkout-initiation-flow-design.md(フェーズ131)
  3節「処理フロー(設計)」手順1・2に残っていた「`dispatch_webhook_events()`へのpostback
  振り分け配線」「`process_postback_event()`は新設予定・次回以降の課題」という記載が、
  実際にはフェーズ132で両方とも実装済み(`prototype/cloud_function_webhook.py`)だった
  にもかかわらず、同ドキュメント下部の「残課題」節は更新済みなのに本文3節側の更新が
  漏れていた記載漏れを解消した。あわせてこの棚卸しの過程で、
  `stripe_webhook.handle_checkout_session_completed()`が書き込む`stripe_customer_id`
  (`store.set_stripe_customer_id()`経由)と、`process_postback_event()`
  (`build_checkout_session_params()`経由)が読む`stripe_customer_id`が、実際に同一の
  `InMemoryUserProfileStore`を介してつながることを確認する結線テストが存在しなかった
  (既存の`test_existing_stripe_customer_id_is_forwarded_to_params`はプロフィール作成時
  に`stripe_customer_id`を直接指定するのみで、書き込み側モジュール`stripe_webhook.py`
  を経由していなかった)ことを発見し、`test_cloud_function_webhook.py`に
  `CheckoutSessionCompletedToPostbackCheckoutWiringTest`を新設した(解約後の再契約等で
  既存Stripe顧客IDが次回のCheckout Session作成パラメータに正しく引き継がれることの
  確認、および書き込み前は`customer`キー自体が付与されないことを対照確認するケースの
  計2件)。フェーズ149・153・155・156・157と同種の「単体テストはあるが結線テストが無い」
  観点の点検。テスト2件追加、venture全体326件全件パス・schema検証9件パスを確認した。
  承認不要なドキュメント整理・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ159(2026-08-30 18:00 UTC): follow-unfollow-event-handling-design.md(フェーズ109)
  「残課題」節に残っていた「本ventureには`follow`/`unfollow`のディスパッチ経路自体が
  まだ存在しない」「`process_message_event()`相当のコード判定分岐も未実装」という記載が、
  実際にはフェーズ111〜113で`process_follow_event()`・`process_unfollow_event()`・
  `process_message_event()`(連携済みユーザーは`process_memo_event()`へ委譲、未連携ユーザーは
  `resolve_linking_code()`でコード一致のみを判定根拠とする分岐)・`dispatch_webhook_events()`
  (follow/unfollow/message/postbackの4種別振り分け)がいずれも実装済み(それぞれ
  `test_cloud_function_webhook.py`の`ProcessMessageEventLinkingTest`・
  `DispatchWebhookEventsTest`でカバー済み、連携済みユーザーのmessageイベントが実際に
  `process_memo_event()`側の生成フローまで到達することを確認する結線テストも含む)だった
  にもかかわらず、本ドキュメント側の更新が漏れていた記載漏れを解消した。フェーズ150台の
  一連の「単体テストはあるが結線テストが無い」棚卸しとは異なり、本件は結線テスト自体は
  既に存在しドキュメントの記載のみが古かったケース。コード変更は無し(ドキュメント整理
  のみ)、venture全体326件全件パス・schema検証9件パスを確認した。承認不要なドキュメント
  整理のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ160(2026-08-30 21:00 UTC): first-generation-self-check-design.mdの
  「LINE Messaging API のメッセージ数・文字数上限確認」節に残っていた「極端に長い
  入力メモが送られた場合の文字数超過時のフォールバック処理(切り詰め・エラー応答等)は
  未設計のまま残課題とする」という記載が、実際にはフェーズ102で
  character-limit-fallback-design.mdとして設計済み、フェーズ105で
  `check_message_length_within_line_limit()`(`prototype/post_generation_checks.py`)・
  `cloud_function_webhook.py`側のフォールバック分岐として実装・テスト済み(テスト13件)
  だったにもかかわらず、本ドキュメント側の更新が漏れていた記載漏れを解消した。
  フェーズ158・159と同種の「本文中の古い記載がその後の実装で追い越されたまま残る」
  棚卸し。コード変更は無し(ドキュメント整理のみ)、venture全体326件全件パス・
  schema検証9件パスを再確認した。承認不要なドキュメント整理のみで、外部サービスへの
  公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの
  追記なし。
- フェーズ161(2026-08-31 00:00 UTC): 直近8フェーズ(149・151・153〜160)が「既に実装済み
  だが更新漏れのドキュメント記載を解消する」棚卸しに偏っていたため、各設計docの
  「残課題」を実装コード側から再点検し、本当に未実装のまま残っている配線漏れを探した。
  user-account-linking-design.md 4節・subscription-cancellation-flow-design.md
  「当月生成回数上限の適用方法」がそれぞれ「`user_profile/{user_id}.current_plan_id`
  フィールドを`customer.subscription.*`受信のたびに更新する」と確定済み(いずれもフェーズ
  107)だったにもかかわらず、`UserProfile.current_plan_id`フィールド自体はフェーズ134で
  追加された既定値`None`のまま、実際に書き込む処理が一度も実装されていなかった(直近の
  棚卸し8件はいずれも「ドキュメント記載の更新漏れ」だったのに対し、これは「コード側の
  実装自体の抜け」という異なる種類のギャップ)。新規`prototype/subscription_plan_sync.py`
  (deletion_candidate.py・payment_failure.pyと同じ位置づけの薄いProtocol・純粋関数)を
  新設し、`resolve_plan_id_from_subscription()`(Stripeの`items.data[0].price.
  lookup_key`から`LOOKUP_KEY_TO_PLAN_ID`経由でpricing-plan.mdの3プラン名へ解決、
  未知のlookup_key・欠落時はNoneで現状維持)・`sync_current_plan_on_subscription_event()`・
  `clear_current_plan_on_subscription_deleted()`の3関数を実装した。`user_id_linking.py`の
  `UserProfileStoreProtocol`/`InMemoryUserProfileStore`に`get_current_plan_id`/
  `set_current_plan_id`を追加し(フェーズ140の`PaymentFailureStoreProtocol`と同じ考え方で、
  専用のInMemoryストアは新設せず`InMemoryUserProfileStore`が`CurrentPlanStoreProtocol`を
  構造的にduck typingで満たす形にした)、`stripe_dispatch.py`の`dispatch_stripe_event()`に
  `plan_store`引数(省略時はこれまで通り同期を行わない後方互換)を追加して
  `customer.subscription.created/updated`受信時の同期・`deleted`受信時のクリアを配線した
  (結果集約用に`plan_synced_user_ids`・`plan_cleared_user_ids`をStripeDispatchResultへ
  新設)。フェーズ149・153・155・156・157・158と同種の「HTTPエントリポイントへの委譲漏れ」
  を防ぐため、`stripe_webhook.py`の`receive_stripe_webhook()`・
  `get_stripe_runtime_dependencies()`にも同じ`plan_store`(`payment_store`と同じ
  `InMemoryUserProfileStore`インスタンスを共用)を配線した。テスト28件追加
  (test_subscription_plan_sync.py新規作成13件、test_stripe_dispatch.py 6件、
  test_stripe_webhook.py 5件、test_user_id_linking.py 4件)、venture全体354件全件パス・
  schema/validate_test_cases.py 9件全件パスを確認した。承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
  `current_plan_id`の書き込み配線は完成したが、`cloud_function_webhook.py`の
  `process_memo_event()`側が`current_plan_id`を読んで月間生成回数の上限判定・上限接近
  通知に使う`plan`引数へ実際に反映する配線(limit-approaching-notification-design.md・
  subscription-cancellation-flow-design.mdが前提とする「Stripeで受信した最新プランIDを
  上限判定に使う」の後段部分)はまだ未着手のまま次回以降の課題として残る(該当箇所に
  追記済み)。次回はこちらへの着手を優先候補とする。
- フェーズ162(2026-08-31 02:00 UTC): フェーズ161の申し送り通り、
  `process_memo_event()`側が`current_plan_id`を読んで月間生成回数の上限判定・上限接近
  通知に使う`plan`引数へ反映する配線(subscription-cancellation-flow-design.md「当月生成
  回数上限の適用方法」節の後段部分、limit-approaching-notification-design.md)を実装した。
  `prototype/cloud_function_webhook.py`に`_resolve_plan_for_limit_check(profile, plan)`を
  新設し、月間カウント処理の直前でこの関数の返り値を実際に使うプランとして
  `build_usage_notice()`へ渡すよう変更した(従来はイベント処理関数の外側から渡される
  静的な`plan`引数のみを使用し、常に`None`のままだった`current_plan_id`との接続が
  存在しなかった)。優先順位は(1)`profile.current_plan_id`が設定済みならそれを最優先
  (値自体は`profile_store.get_current_plan_id(user_id)`と同一だが、
  `process_memo_event()`冒頭で既に取得済みの`profile`をそのまま再利用し、同一ストアへの
  重複呼び出しを避けた、フェーズ138と同じ考え方)、(2)`current_plan_id`が未設定でも
  `profile.upgraded_at`が設定済み(一度は有料転換済みだがStripe Webhookの受信順序次第の
  一時的な同期漏れ)の場合は上限判定自体を省略せず新設の
  `DEFAULT_PLAN_FOR_UNSYNCED_UPGRADED_USER`(スモール、既存の3プラン中で最も低い上限・
  最も高い従量単価という安全側の初期値)を採用、(3)それ以外(トライアル中で
  `upgraded_at`未設定、または`profile_store`未接続・未連携user_id)は既存の呼び出し元
  引数`plan`をそのまま使う、という3段構成にした。(3)を残したのは、pricing-plan.mdの
  月間プラン上限がトライアル終了後にのみ適用対象であり、トライアル中の回数制限は
  既存の`TRIAL_GENERATION_LIMIT`側が別途担うため、ここでプランを補うと本来無制限のはずの
  トライアル生成に誤って月間上限を適用してしまう(既存の`plan is None`時はカウント処理
  自体をスキップするという既存呼び出し元との後方互換も兼ねる)。
  `dispatch_webhook_events()`・`receive_webhook()`は`profile_store`・`plan`のいずれも
  フェーズ113・136で既に`process_message_event()`/`process_memo_event()`まで配線済み
  だったため、Webhookエントリポイント側の追加配線は不要だった(フェーズ161の
  `stripe_webhook.py`側`plan_store`配線とは異なり、本フェーズはStripe側ではなくLINE側の
  受信経路のため対象外)。テスト4件追加
  (`ProcessMemoEventPlanFromProfileTest`3件: 同期済みプランが明示的な`plan`引数より
  優先されること・有料転換済みだが未同期の場合にデフォルトプランへ落ちること・トライアル中
  未同期の場合は月間上限を補わずカウント処理自体をスキップすること、
  `DispatchWebhookEventsPlanFromProfileWiringTest`1件: `dispatch_webhook_events()`
  経由のmessageイベント処理でも`current_plan_id`が実際に反映されることを確認する
  フェーズ158〜160と同種の結線テスト)、venture全体358件全件パス
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  `schema/validate_test_cases.py`9件全件パスを確認した。あわせて
  subscription-cancellation-flow-design.md「当月生成回数上限の適用方法」節の該当箇所に
  本フェーズで解消済みの旨を追記した。承認不要な設計・実装・テスト追加のみで、外部
  サービスへの公開・アカウント作成・支払い等は今回発生していないためpending-approval.md
  への追記なし。これによりフェーズ107・134・161から続いていた
  「`current_plan_id`フィールド追加→書き込み配線→読み取り配線」の一連の配線漏れは
  解消済みとなった。次回は他venture・アイデア領域の前進、または本venture内で
  未着手のまま残っている実LLM・実LINE API・実Stripe接続待ちの残課題(オーナー承認待ち)
  以外の棚卸しを優先候補とする。
- フェーズ163(2026-08-31 07:00 UTC): 各設計docの残課題を棚卸しした結果、
  payment-failure-reminder-scheduler-design.md 6節に残っていた「design 4節末尾で
  触れた『猶予期間中に決済が成功した場合の復旧通知の3分岐』の文言出し分けは引き続き
  次回以降の課題として残る」という記載が、実際にはフェーズ146(`prototype/
  payment_recovery_notification.py`の`classify_payment_recovery()`、制限モードからの
  復旧/猶予期間中の完了通知/dunning対象外/状態リセットのみの4分類)・フェーズ148
  (`stripe_dispatch.py`の`dispatch_stripe_event()`への`recovery_push_client`引数配線)で
  既に対応済みだった記載漏れ(payment-failure-dunning-design.md 6節側は同日中に追記・
  修正済みだったが、本ドキュメント側の「今後の課題」節が未更新のまま取り残されていた)を
  解消した。コード変更は無し(ドキュメント整理のみ)、venture全体358件全件パス
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  `schema/validate_test_cases.py`9件全件パスを再確認した。承認不要なドキュメント整理・
  アイデア追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または
  本venture内で未着手のまま残っている実LLM・実LINE API・実Stripe接続待ちの残課題
  (オーナー承認待ち)以外の棚卸しを優先候補とする。
- フェーズ164(2026-08-31 12:00 UTC): 各設計docの残課題を棚卸しした結果、
  trial-start-anchor-decision.md 5節に残っていた「(B)期間到達判定用の日次スケジューラ
  本体は...別途設計する必要があり、引き続き未着手」という記載が、実際には本ドキュメント
  作成(フェーズ134)より後のフェーズ133〜138でtrial-end-scheduler-design.mdとして
  設計され`prototype/trial_end_scheduler.py`に実装済み(`select_due_trial_end_
  notifications()`・`send_trial_end_notifications()`・
  `build_trial_end_notification_flex_message()`、フェーズ156の`build_trial_user_states()`
  結線まで完了)だった記載漏れ(フェーズ155・157・159・160・163と同種の「本文中の古い
  記載がその後の実装で追い越されたまま残る」棚卸し)を解消した。コード変更は無し
  (ドキュメント整理のみ)、venture全体358件全件パス
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  `schema/validate_test_cases.py`9件全件パスを再確認した。承認不要なドキュメント整理・
  アイデア追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または
  本venture内で未着手のまま残っている実LLM・実LINE API・実Stripe接続待ちの残課題
  (オーナー承認待ち)以外の棚卸しを優先候補とする。
- フェーズ165(2026-08-31 15:00 UTC): フェーズ164の申し送り通り他venture・アイデア領域の
  前進を優先し、follow-unfollow-event-handling-design.md「残課題」に残っていた「『ブロック
  したのに課金だけ続く』場合のオーナー向け運用課題は本venture側でもスコープ外として残る」
  という未着手事項に対応した。course-set-pashaのunfollow-billing-faq.md(フェーズ86)を
  土台に、本venture固有のサービス名・解約フロー(subscription-cancellation-flow-design.md、
  `PortalLinkProvider`)へ翻案したunfollow-billing-faq.mdを新規作成し、(1)LP掲載用FAQ文面
  (「ブロック=解約ではない」の事前周知)、(2)オーナー自身がメール等の問い合わせに使える
  返信テンプレート(事後対応)の2点を整理した。1.のFAQ文面はlanding-page-copy-draft.mdの
  既存FAQセクションに4問目として反映し、follow-unfollow-event-handling-design.md側の
  該当記載にも解消済みの旨を追記した。文面整理のみでコード変更は無し、venture全体358件
  全件パス・schema検証9件パスを再確認した。プロアクティブな検知・通知バッチの要否は
  unfollow-billing-faq.md「今後の課題」として引き続き未着手のまま残る。line-reservation-ai
  にも同種の未着手課題(user-account-linking-design.md周辺)が残っているため次回以降の
  候補とする。承認不要な文書作成・整理のみで、外部サービスへの公開・アカウント作成・
  メール送信等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ166(2026-08-31 17:00 UTC): unfollow-billing-faq.md「今後の課題」節を棚卸しした
  結果、「FAQ文面をlanding-page-copy-draft.mdへ反映する作業(本ドキュメント作成後の別作業
  として実施予定)」という記載が、実際には同一フェーズ165内で既にlanding-page-copy-draft.md
  4問目への反映まで完了していた(landing-page-copy-draft.md該当箇所で確認)にもかかわらず
  未着手のまま記載され続けていた記載漏れ(course-set-pashaの一連のドキュメント整合性
  メンテナンスと同種)であることを発見・解消した。該当項目を解消済みに更新した。コード変更は
  無し(ドキュメント整理のみ)、venture全体358件全件パス・schema検証9件パスを再確認した。
  承認不要なドキュメント整理のみで、外部サービスへの公開・アカウント作成・メール送信等は
  今回発生していないためpending-approval.mdへの追記なし。
- フェーズ167(2026-08-31 21:00 UTC): unfollow-billing-faq.md「今後の課題」に残っていた
  「本サービス側から能動的に『ブロック中かつ契約継続中』の業者を検知するプロアクティブな
  通知バッチの要否・設計は未着手」に対応した。設計に着手する前段階で、そもそも本venture側に
  「誰がLINEをブロックしたか」を記録する手段自体が無かった(process_unfollow_event()が
  design 2節の通り「何もしない」実装だったため)ことを発見し、blocked-but-billing-
  detection-design.mdとして新規設計した。`UserProfile`に`is_following: bool = True`
  フィールドを追加し、`process_follow_event()`/`process_unfollow_event()`が
  follow/unfollowイベント受信のたびに更新するよう配線(`dispatch_webhook_events()`からの
  `profile_store`結線含む)、`prototype/blocked_but_billing_candidates.py`に
  `list_blocked_but_billing_candidates()`(`is_following=False`かつ`current_plan_id`が
  設定されているuser_idを洗い出す読み出し専用関数、deletion_candidate.pyと同じ位置づけ)を
  新規実装した。契約情報(`current_plan_id`等)は従来通り一切変更せず、`is_following`は
  別軸の追加フラグという整理としたためfollow-unfollow-event-handling-design.md 2節の
  既存決定とは矛盾しない。テスト12件追加(follow/unfollowイベント処理4件・dispatch結線
  1件・候補洗い出しロジック6件・postback系の既存動作に影響がないことの確認含む)、
  venture全体370件全件パス・schema検証9件パスを確認した。候補一覧を実際にオーナーへ届ける
  手段(バッチ実行主体・通知チャネル)は未設計のまま残る(blocked-but-billing-detection-
  design.md 4節)。承認不要な設計・実装・テスト追加・アイデア追加のみで、外部サービスへの
  公開・アカウント作成・メール送信等は今回発生していないためpending-approval.mdへの
  追記なし。
- フェーズ168(2026-09-01 21:00 UTC): user-account-linking-design.mdの「未検証・残課題」節に
  残っていた2点の記載漏れを発見・解消した。(1)「tech-stack.mdコンポーネント5の記述の更新が
  必要な残課題」という記載は、実際には同一フェーズ107内でtech-stack.md側に既に追記済み
  (「usage_counterのみが唯一の永続データ」という整理が不正確だった旨、`pending_links`・
  `user_profile`の2コレクションが別途必要である旨)だったことを確認し、解消済みとして訂正
  した。(2)「連携失敗時の確定文言〈`LINKING_SUCCESS_MESSAGE`・`LINKING_REQUIRED_MESSAGE`〉は
  未確定」という記載も、その後tone-and-manner-guideline.md「連携コード関連文言の最終確定」節
  で既にトーン&マナーガイドラインとの整合確認が完了し確定文言として結論済みだったことを
  確認し、同じく解消済みとして訂正した。いずれもドキュメント間の整合確認・記載修正のみで
  コード変更は無し、venture全体370件全件パス・schema検証9件パスを再確認した。なお
  blocked-but-billing-detection-design.md 4節に残る「候補一覧をオーナーへ届ける手段の設計」
  は、実LINE・実Stripe接続後にunfollow発生率が実測できてから設計する方が精度が高いという
  既存の判断(フェーズ167)を踏襲し、本フェーズでは対象外のまま据え置いた。承認不要な
  ドキュメント整理のみで、外部サービスへの公開・アカウント作成・メール送信等は今回発生して
  いないためpending-approval.mdへの追記なし。
- フェーズ169(2026-09-02 00:00 UTC): limit-approaching-notification-design.md「5. 実装への
  影響メモ」に残っていた「設計のみ、実装は次回以降」という記載が、実際にはフェーズ76
  (2026-08-18 03:00 UTC)で`UsageCounterProtocol`/`InMemoryUsageCounter`/固定閾値
  `NOTICE_THRESHOLD = 5`としてprototype/cloud_function_webhook.pyに実装済み(境界値
  35/85/145回目到達・上限超過を含むテスト13件も追加済み)だった記載漏れを発見した。
  あわせて、本節が実装前のイベント処理関数の仮称として書いていた
  `process_visit_memo_event()`も、実装時に実際の関数名`process_memo_event()`へ
  命名変更されていた点も併せて訂正した。ドキュメント間の整合確認・記載修正のみで
  コード変更は無し、venture全体370件全件(`python3 -m unittest discover -s prototype
  -p "test_*.py"`)パスを再確認した。承認不要なドキュメント整理・アイデア追加のみで、
  外部サービスへの公開・アカウント作成・メール送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ170(2026-09-02 07:00 UTC): trial-end-scheduler-design.md 2節・
  trial-end-notification-design.md 4節の両方に残っていた「`handle_checkout_session_
  completed()`は`stripe_customer_id`の書き込みのみで`upgraded_at`(有料転換日時)は
  未書き込み、書き込み配線は次回以降の課題」という記載が、実際には`prototype/
  stripe_webhook.py`のdocstring・`test_stripe_webhook.py`の`test_upgraded_at_
  defaults_to_current_time_when_now_omitted`等のテストが示す通りフェーズ135で
  既に実装済み(`profile.upgraded_at is None`の場合のみ`store.set_upgraded_at()`を
  呼ぶ「1回だけ書き込む」不変条件付き)だった記載漏れを、両ドキュメント作成
  (それぞれフェーズ133・129)以降フェーズ135の実装内容が反映されないまま残っていたと
  発見・解消した。ドキュメント間の整合確認・記載修正のみでコード変更は無し、venture
  全体370件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・
  schema検証9件パスを再確認した。承認不要なドキュメント整理・アイデア追加のみで、
  外部サービスへの公開・アカウント作成・メール送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ171(2026-09-02 09:58 UTC): trial-end-condition-a-cta-design.md「4. 対象外に
  した範囲」に残っていた「trial-end-notification-design.md 4節の『生成一時停止』実装は
  本フェーズでも引き続き対象外・本venture未着手のまま次回以降の課題」という記載が、
  実際には同ドキュメント作成(フェーズ137)の直後のフェーズ138で
  `prototype/cloud_function_webhook.py`に`_is_generation_paused(profile)`・
  `GENERATION_PAUSED_MESSAGE`・`process_memo_event()`冒頭の短絡分岐として実装済み
  (trial-end-notification-design.md 4節側には解消済みの旨が既に記載されていた)だった
  記載漏れ(フェーズ155・157・159・160・163・164・168・169・170と同種のドキュメント
  棚卸し)を発見・解消した。コード変更は無し(ドキュメント整理のみ)、venture全体370件
  全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証9件
  パスを再確認した。承認不要なドキュメント整理・アイデア追加のみで、外部サービスへの
  公開・アカウント作成・メール送信等は今回発生していないためpending-approval.mdへの
  追記なし。次回は他venture・アイデア領域の前進、またはpayment-failure-dunning-design.md
  6節・blocked-but-billing-detection-design.md 4節等に残る実LINE・実Stripe接続待ちの
  残課題(オーナー承認待ち)以外の棚卸しを優先候補とする。
- フェーズ172(2026-09-02 10:58 UTC): 各設計docの残課題を棚卸しした結果、
  character-limit-fallback-design.md冒頭(フェーズ102作成時点)に残っていた
  「実装未着手・動作未検証(実LLM・実LINE API接続はオーナー承認待ちのため)」という記載が、
  実際には同ドキュメント末尾の「残課題」節が示す通りフェーズ103(トーン&マナー整合確認)・
  フェーズ105(`check_message_length_within_line_limit()`の`prototype/post_generation_
  checks.py`への実装、`cloud_function_webhook.py`側の`LENGTH_LIMIT_FALLBACK_MESSAGE`
  分岐配線、テスト13件追加)で実装・検証まで完了済みだった記載漏れ(フェーズ155・157・
  159・160・163・164・168・169・170・171と同種のドキュメント棚卸し。冒頭の課題提起文と
  末尾の解決記録が矛盾したまま長期間放置されていたケース)を発見・解消した。
  `check_message_length_within_line_limit`・`LENGTH_LIMIT_FALLBACK_MESSAGE`・
  `LENGTH_LIMIT_ERROR_PREFIX`が`prototype/post_generation_checks.py`・
  `prototype/cloud_function_webhook.py`に現存し、`test_post_generation_checks.py`・
  `test_cloud_function_webhook.py`双方にテストが存在することをコード上で確認した上で
  冒頭の記載を訂正した。コード変更は無し(ドキュメント整理のみ)、venture全体370件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証9件パスを
  再確認した。承認不要なドキュメント整理・アイデア追加のみで、外部サービスへの公開・
  アカウント作成・メール送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回は他venture・アイデア領域の前進、またはpayment-failure-dunning-design.md 6節・
  blocked-but-billing-detection-design.md 4節等に残る実LINE・実Stripe接続待ちの残課題
  (オーナー承認待ち)以外の棚卸しを優先候補とする。
- フェーズ173(2026-09-02 14:02 UTC): 各設計docの残課題を棚卸しした結果、
  stripe-webhook-signature-verification-design.md「残課題」・stripe-webhook-event-
  dispatch-design.md 3節・5節に残っていた「HTTPエントリポイント本体
  (`receive_stripe_webhook()`)・`resolve_user_id`(`stripe_customer_id → user_id`解決)は
  未実装・次の課題」という記載が、実際にはフェーズ127(stripe-webhook-http-entry-point-
  design.md)で`prototype/stripe_webhook.py`の`receive_stripe_webhook()`・
  `make_resolve_user_id()`として、フェーズ107で`prototype/user_id_linking.py`の
  `get_user_id_by_stripe_customer_id()`として、いずれも実装済みだった記載漏れ(フェーズ155・
  157・159・160・163・164・168・169・170・171・172と同種のドキュメント棚卸し)を発見・
  解消した。あわせて`prototype/stripe_dispatch.py`冒頭のモジュールdocstringに残っていた
  同種の古い記載(「HTTPエントリポイントは本ventureにまだ存在せず」)も訂正した。コード変更は
  無し(ドキュメント・docstring整理のみ)、venture全体370件全件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)パスを再確認した。承認不要なドキュメント整理・
  アイデア追加のみで、外部サービスへの公開・アカウント作成・メール送信等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または
  payment-failure-dunning-design.md 6節・blocked-but-billing-detection-design.md 4節等に
  残る実LINE・実Stripe接続待ちの残課題(オーナー承認待ち)以外の棚卸しを優先候補とする。
- フェーズ174(2026-09-02 19:59 UTC): blocked-but-billing-detection-design.md(フェーズ167)
  4節「未着手のまま残る課題」に残っていた「候補一覧をオーナーへ実際に届ける手段は未設計・
  未接続」に対応した。フェーズ167時点では実LINE・実Stripe接続後の実測データ待ちとして
  あえて先送りしていたが、course-set-pashaが同種の課題をフェーズ143で「固定のオーナー1件へ
  LINE Push」という既存パターンの転用のみ(実測データ不要)で解決していた前例
  (blocked-but-billing-owner-notification-design.md 6節「同様の設計はaircon-pasha側でも
  横展開可能」の記載)に基づき、本venture向けにも横展開した。本venture一貫の
  `LinePushClient`がプレーンテキストではなくFlex Messageのみ(`send_flex_message`)を
  提供する点がcourse-set-pasha版との差分であるため、ボタンを持たないシンプルなbubble形式の
  Flex Messageとして通知文面を組み立てる設計・実装とした
  (blocked-but-billing-owner-notification-design.md新規作成)。
  `prototype/blocked_but_billing_owner_notification.py`に
  `select_new_blocked_but_billing_candidates_for_notification()`・
  `build_blocked_but_billing_owner_notification_flex_message()`・
  `send_blocked_but_billing_owner_notifications()`(Cloud Function G相当)を実装、
  `user_id_linking.py`の`UserProfile`に`blocked_but_billing_owner_notified_at`
  フィールド(1候補=1回のみ通知の冪等性フラグ)を追加し`UserProfileStoreProtocol`/
  `InMemoryUserProfileStore`にget/setメソッドを追加した。フォロー再開・解約確定時の
  クリア配線は次回以降の実装課題として残す(course-set-pashaもフェーズ142→143→144の
  3段階で同じ順序を踏んだ、詳細はdesign 6節参照)。テスト11件追加、venture全体381件全件
  パス・schema検証9件パスを確認した。承認不要な設計・実装・テスト追加のみで、外部サービスへの
  公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ175(2026-09-02 21:59 UTC): フェーズ174「次回以降の実装課題」に残っていた、
  「フォロー再開」・「解約確定」時の`blocked_but_billing_owner_notified_at`クリア配線を
  実装した。course-set-pashaが同種の課題をフェーズ142→143→144の3段階で解決した前例の
  最終段階(フェーズ144相当)に当たる。`blocked_but_billing_owner_notification.py`に
  `clear_blocked_but_billing_owner_notified_at()`(`payment_failure.py`の
  `clear_payment_failure_on_success()`と同じ「設定済みの場合のみクリアしTrue/Falseを
  返す」純粋関数、および読み書き両方を要求する合成Protocol
  `BlockedButBillingOwnerNotifiedAtStoreProtocol`)を新設し、
  `cloud_function_webhook.process_follow_event()`(フォロー再開)・
  `stripe_dispatch.dispatch_stripe_event()`の`customer.subscription.deleted`分岐
  (解約確定)の両方から呼び出す配線を追加した。`dispatch_stripe_event()`・
  `receive_stripe_webhook()`・`get_stripe_runtime_dependencies()`に新規引数
  `blocked_but_billing_store`(省略時は従来通りクリアを行わない後方互換)を追加し、
  `plan_store`等と同じく`InMemoryUserProfileStore`が構造的に満たす設計とした。
  `set_blocked_but_billing_owner_notified_at`の型を`Optional[datetime]`へ拡張し
  `None`渡しでクリアを表現する、本venture一貫の方針を踏襲した。テスト7件追加、
  venture全体388件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`
  相当、pytest実行)パス・schema検証9件パスを確認した。承認不要な設計・実装・テスト
  追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ176(2026-09-03 00:58 UTC): 各設計docの残課題を棚卸しした結果、
  trial-end-notification-design.md 6節に残っていた「`process_postback_event()`本体の実装・
  実Stripe接続はなお次回以降の課題」「4節の『生成一時停止』判定の実コード実装はなお次回以降の
  課題として残る」という2件の記載が、実際にはそれぞれフェーズ132(`prototype/
  cloud_function_webhook.py`の`process_postback_event()`・`dispatch_webhook_events()`への
  `postback`種別振り分け)・フェーズ138(`_is_generation_paused()`・
  `GENERATION_PAUSED_MESSAGE`)で実装済みだった記載漏れ(フェーズ155・157・159・160・163・
  164・168・169・170・171・172・173と同種のドキュメント棚卸し)を発見・解消した。コード上で
  `process_postback_event`・`dispatch_webhook_events`・`_is_generation_paused`がいずれも
  `prototype/cloud_function_webhook.py`に現存することを確認した上で該当箇所を訂正した。
  コード変更は無し(ドキュメント整理のみ)、venture全体388件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証9件パスを
  再確認した。承認不要なドキュメント整理・アイデア追加のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。次回は
  他venture・アイデア領域の前進、または実Cloud Scheduler・実Stripe接続待ち(オーナー承認待ち)
  以外の残課題棚卸しを優先候補とする。
- フェーズ177(2026-09-03 04:01 UTC): 各設計docの残課題を棚卸しした結果、
  `prototype/payment_failure.py`のモジュールdocstring(フェーズ139作成時点のまま)に、
  「猶予期間終了後に制限モードへ移行させるスケジューラ」「`_is_generation_paused()`の
  判定条件拡張・制限モード専用メッセージの配線」「決済成功時の復旧通知3分岐の文言出し分け」
  の3件が「次回以降の課題」として残ったままの記載漏れを発見した。payment-failure-dunning-
  design.md 6節では既にフェーズ143・141・148でそれぞれ対応済みと正しく記録されており
  (前者2件はフェーズ155・176の棚卸しでも`cloud_function_webhook.py`側のコメントは訂正済み
  だったが、`payment_failure.py`自身のdocstringは今回まで未訂正のまま残っていた)、実際に
  `payment_suspension_scheduler.py`(フェーズ145)・`_is_payment_suspended()`
  (フェーズ141)・`payment_recovery_notification.py`+`recovery_push_client`配線
  (フェーズ146・148・149)がいずれも現存することをコード上で確認した上で、docstringを
  解消済みの旨に訂正した。コード変更は無し(docstring整理のみ)、venture全体388件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証9件パスを
  再確認した。承認不要なドキュメント整理のみで、外部サービスへの公開・アカウント作成・
  支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ178(2026-09-03 11:01 UTC): `cloud_function_webhook.py`の`PortalLinkProvider`
  Protocol(`get_portal_url(user_id) -> Optional[str]`)は既存だが、その実装本体
  (実`stripe.billing_portal.Session.create()`呼び出し)が未設計のまま`InMemoryPortalLinkProvider`
  (検証用の固定URLスタブ)のみが存在していたギャップに対応した。course-set-pashaがフェーズ
  148・149で実装した`customer-portal-session-endpoint-design.md`/`StripePortalLinkProvider`
  を横展開したが、本ventureのCheckout Session作成がLIFF IDトークン検証を経由せずLINEの
  postbackイベント(`source.userId`がプラットフォーム自身に認証済み)を前提とする設計
  (checkout_session.py)であるため、対称となるLIFF検証を伴うHTTPエンドポイント
  (`create_portal_session()`)は不要と判断し、`PortalLinkProvider`実装本体
  (`StripePortalLinkProvider`)のみを設計・実装する`portal-session-provider-design.md`を
  新規作成した。前提として、`StripePortalLinkProvider`が必要とする順引きgetter
  `user_id_linking.UserProfileStoreProtocol.get_stripe_customer_id(user_id)`が、
  「現時点でどこからも呼ばれないため未追加」と明記されたまま存在していなかったため、
  `UserProfileStoreProtocol`/`InMemoryUserProfileStore`に追加した。`prototype/portal_session.py`
  (新規)に`build_portal_session_params()`・`StripePortalLinkProvider`・
  `_create_billing_portal_session_not_implemented()`を実装した。テスト11件追加
  (`user_id_linking`側3件・`portal_session`側8件)、venture全体406件全件
  (`python3 -m unittest discover -p "test_*.py"`)パス・schema検証9件パスを確認した。
  実`session_creator`差し替え・呼び出し元(`get_runtime_dependencies()`等)を実際に
  `InMemoryPortalLinkProvider`から`StripePortalLinkProvider`へ差し替える配線は、実Stripe
  アカウント接続(オーナー承認待ち)後の課題として引き続き残す。承認不要な設計・実装・テスト
  追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ179(2026-09-03 17:00 UTC): course-set-pasha・line-reservation-aiの
  「Checkout Sessionが購入プランを記録していない」ギャップの横展開検討中に、本ventureは
  それ以上に根本的なギャップ(`build_checkout_session_params()`が`line_items`を一切
  含めておらず、`mode="subscription"`のCheckout Sessionは実Stripe接続後にAPI呼び出し
  自体が失敗する状態のまま放置されていた)を発見した。
  checkout-session-plan-selection-design.mdを新規作成し、`PLAN_TO_STRIPE_PRICE_ID_
  PLACEHOLDER`(pricing-plan.mdの3プラン名→Price IDプレースホルダ)・
  `DEFAULT_CHECKOUT_PLAN`(`"スタンダード"`)を新設、`build_checkout_session_params()`に
  `plan`引数(既定値`DEFAULT_CHECKOUT_PLAN`、未知の値は`ValueError`)を追加し常に1件の
  `line_items`を含めるようにした。本venture固有の事情(決済導線が単一postbackボタンで
  LIFFプラン選択UIを持たない)を踏まえ、全ユーザーをスタンダードプランで開始させ、開始後の
  プラン変更は既存のStripe Customer Portal導線(フェーズ178)に委ねる設計とした
  (`subscription_plan_sync.py`が`customer.subscription.updated`から`current_plan_id`を
  自動追従するため、追加のアプリ側実装は不要)。`cloud_function_webhook.py`が既に
  `checkout_session.py`をインポートしているため循環インポートを避け、プラン名リテラルは
  本venture既存の重複パターンを踏襲し独立して保持した(course-set-pashaとインポート方向が
  逆のため同じ横展開手法は使えなかった)。テスト5件追加、venture全体411件全件パス・
  schema検証9件パスを確認した。プラン選択UI(postbackボタンの複数分割)・実Price ID確定は
  次回以降の課題として残る。承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ180(2026-09-03 21:00 UTC): フェーズ179「次回以降の課題」に残っていた
  postbackボタンの複数プラン分割に着手した。`checkout_session.py`に
  `build_start_checkout_postback_data(plan)`(`"action=start_checkout&plan=<プラン名>"`を
  組み立て)・`parse_start_checkout_postback_data(data)`(逆にプラン名を解決、プラン未指定の
  `START_CHECKOUT_POSTBACK_DATA`は`DEFAULT_CHECKOUT_PLAN`へ後方互換、未知のプラン名は`None`)
  を新設した。`trial_end_scheduler.build_trial_end_notification_flex_message()`
  (業者が最初にプランを選ぶ主要な入口であるトライアル終了通知Push Message)のFlex
  Messageフッターを、単一ボタンから3プラン分のボタン(スモール/スタンダード/繁忙期対応、
  既定プランのみ`style: primary`)へ変更した。`cloud_function_webhook.process_postback_event()`
  は`parse_start_checkout_postback_data()`でpostbackデータからプラン名を解決し
  `build_checkout_session_params(..., plan=...)`へ渡すよう変更、未知のプラン名は他の
  未対応アクションと同様`handled=False`で素通りする(安全側)。条件A(生成回数到達)・
  一時停止/制限モード通知等、`QuickReplyButton`(現状`Optional`単数)経由の他CTAは
  対象外とし、既定プラン据え置きのまま次回以降の課題として残した(`QuickReplyButton`の
  複数ボタン対応は`ReplyClient.reply()`・`InMemoryReplyClient`・呼び出し元3箇所の変更を
  伴うため)。テスト9件追加(`test_checkout_session.py`7件・`test_cloud_function_webhook.py`
  2件、`test_trial_end_scheduler.py`の既存テスト1件を3ボタン確認に更新)、venture全体
  420件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証
  9件(`python3 schema/validate_test_cases.py`)パスを確認した。詳細は
  checkout-session-plan-selection-design.md「残課題」節参照。実Price ID確定・Stripe
  Customer Portalでのプラン変更許可設定は引き続き実Stripeアカウント接続(オーナー承認待ち)
  後の課題として残る。承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ181(2026-09-03 23:00 UTC): フェーズ180「次回以降の課題」に残っていた、
  条件A(生成回数到達)・生成一時停止通知の`QuickReplyButton`複数ボタン対応に着手した。
  `ReplyClient.reply()`・`InMemoryReplyClient.reply()`・`_reply_with_retry()`の
  `quick_reply`引数を`Optional[QuickReplyButton]`単数から`Optional[list[QuickReplyButton]]`へ
  変更し、新設の`_build_plan_selection_quick_reply()`(`checkout_session.
  PLAN_TO_STRIPE_PRICE_ID_PLACEHOLDER`の3プラン分、`build_start_checkout_postback_data(plan)`で
  postback_dataを組み立て、ラベルは`trial_end_scheduler.build_trial_end_notification_
  flex_message()`のfooterボタンと表記を揃えた`"{plan}プランで始める"`)を`process_memo_event()`の
  条件A・生成一時停止の2経路に適用した。`process_postback_event()`側は
  `parse_start_checkout_postback_data()`で従来通り解釈できるため変更不要。決済失敗時の
  制限モード通知(`UPDATE_PAYMENT_METHOD_POSTBACK_DATA`)はプラン選択ではなく支払い方法の
  更新のCTAのため対象外とし、単一ボタンを要素数1のリストとして渡す形のみ変更した。
  本venture内で`TRIAL_END_BUTTON_LABEL`・`START_CHECKOUT_POSTBACK_DATA`(いずれも旧単一ボタン
  用)がcloud_function_webhook.py側で不要になったためimportを削除した(テスト側は
  払込方法CTAの単一ボタンケース・postbackイベントテストで引き続き使用するため残した)。
  テスト更新のみ(新規テスト追加なし、既存3テストの期待値を単一`QuickReplyButton`から
  3ボタンのリストへ更新)、venture全体420件全件(`python3 -m unittest discover -s prototype
  -p "test_*.py"`)パス・schema検証9件(`python3 schema/validate_test_cases.py`)パスを
  確認した。詳細はcheckout-session-plan-selection-design.md「残課題」節参照。実Price ID確定・
  Stripe Customer Portalでのプラン変更許可設定は引き続き実Stripeアカウント接続
  (オーナー承認待ち)後の課題として残る。承認不要な設計・実装・テスト更新のみで、
  外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ182(2026-09-04 02:00 UTC): 各設計docの残課題を棚卸しした結果、
  blocked-but-billing-detection-design.md 4節「未着手のまま残る課題」の記載
  (フェーズ174時点で追記した「フォロー再開・解約確定時の
  `blocked_but_billing_owner_notified_at`クリア配線は引き続き次回以降の実装課題として
  残る」という一文)が、実際にはフェーズ175で解消済みであるにもかかわらず訂正されずに
  残っていた記載漏れを発見した(フェーズ155・157・159・160・163・164・168・169・170・171・
  172・173・176・177と同種のドキュメント棚卸し)。コード上で
  `blocked_but_billing_owner_notification.clear_blocked_but_billing_owner_notified_at()`が
  `prototype/blocked_but_billing_owner_notification.py`に実装済みであり、
  `prototype/cloud_function_webhook.py`の`process_follow_event()`(フォロー再開)・
  `prototype/stripe_dispatch.py`の`dispatch_stripe_event()`の
  `customer.subscription.deleted`分岐(解約確定)の両方から実際に呼び出されていることを
  確認した上で、4節の該当箇所をフェーズ175での解消内容(新設関数名・呼び出し元2箇所)を
  明記する記載へ訂正した(blocked-but-billing-owner-notification-design.md 6節の記載とも
  整合させた)。コード変更は無し(ドキュメント整理のみ)、venture全体420件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを再確認した(いずれも変更前と同じ件数、
  ドキュメントのみの変更であるため差分なし)。承認不要なドキュメント整理のみで、
  外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。次回はcheckout-session-plan-selection-design.md
  「残課題」に残る実Price ID確定(オーナー承認待ち)以外の、他venture・アイデア領域の
  前進、または未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ183(2026-09-04 09:00 UTC): フェーズ182「次回候補」の「未走査の設計docの残課題
  棚卸し」に沿って各設計docを棚卸しした結果、stripe-webhook-signature-verification-design.md
  「残課題」に残っていた「Stripeイベントの重複配信対策(`event.id`によるべき等性チェック)は、
  エンドポイント本体側の設計課題として次回以降に持ち越す」という記載が、実際には
  stripe-event-idempotency-design.mdとして設計され`prototype/stripe_webhook.py`に
  `StripeEventIdStoreProtocol`・`InMemoryStripeEventIdStore`・`receive_stripe_webhook()`の
  `event_id_store`引数(同一`event.id`の2回目以降の配信ではハンドラを呼び出さず200を返す、
  省略時は従来通り無効という後方互換設計)として実装済み(`test_stripe_webhook.py`の
  `InMemoryStripeEventIdStoreTest`他で検証済み)だった記載漏れを発見・解消した。加えて、
  この実装作業自体はコミット履歴上「フェーズ177」として行われていたにもかかわらず、
  README.md側の現行フェーズ177エントリは別内容(`payment_failure.py`docstring整理、
  当時の並行セッションによるフェーズ番号の重複)であり、本実装のフェーズログ記載自体が
  README.mdから欠落していたことも判明した(コードは既存、ログ記載のみの欠落であるため
  過去フェーズ番号を付け直すことはせず、本フェーズの記載として補記する形で整理した)。
  コード変更は無し(ドキュメント整理のみ)、venture全体420件全件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)パス・schema検証9件(`python3 schema/
  validate_test_cases.py`)パスを再確認した(いずれも変更前と同じ件数、ドキュメントのみの
  変更であるため差分なし)。承認不要なドキュメント整理のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。次回は
  他venture・アイデア領域の前進、またはcheckout-session-plan-selection-design.md「残課題」
  に残る実Price ID確定(オーナー承認待ち)以外の、未走査の設計docの残課題棚卸しを
  優先候補とする。
- フェーズ184(2026-09-04 10:00 UTC): course-set-pashaフェーズ157「次にやること(候補)」に
  残っていた「line-reservation-ai・aircon-pashaが将来解約予約受理通知を実装する際の同判定
  ロジックの横展開」を受け、本ventureの現状を確認したところ、`customer.subscription.deleted`
  (契約終了)受信時の解約完了案内、`customer.subscription.updated`受信時の
  `cancel_at_period_end`変化(解約予約受理・解約取り消し)案内のいずれも未実装(通知配線
  自体が候補にすら挙がっていなかった)ことが判明したため対応した。
  subscription-cancellation-notification-design.mdを新規作成し、course-set-pashaの
  フェーズ155・156を本venture固有の通知パターン(全モジュール共通の
  `LinePushClient.send_flex_message()`によるFlex Message送信、course-set-pashaの
  プレーンテキスト`send_message()`とは異なる)に翻案して1モジュール
  (`prototype/subscription_cancellation_notification.py`)にまとめて実装した。
  `classify_cancel_at_period_end_change()`・`handle_subscription_cancelled()`・
  `handle_subscription_cancellation_update()`を新設し、`stripe_dispatch.
  dispatch_stripe_event()`に`cancellation_push_client`・`portal_link_provider`引数を
  追加して`_SUBSCRIPTION_DELETED`分岐・`_SUBSCRIPTION_UPDATED`分岐(`previous_attributes`
  との比較で`cancel_at_period_end`の変化を検出)へ配線した。`StripeDispatchResult`に
  `cancellation_notified_user_ids`・`cancellation_notification_failed_user_ids`・
  `cancellation_scheduled_notified_user_ids`・`cancellation_rescheduled_notified_user_ids`・
  `cancellation_update_notification_failed_user_ids`を新設した。course-set-pashaフェーズ157
  (制限モード中の文言整合性チェック)は本フェーズのスコープ外とし、design 4・6節に次回以降の
  課題として明記した。`stripe_webhook.receive_stripe_webhook()`(実HTTPエントリポイント)への
  配線も、既存の`payment_store`等の先例(フェーズ139→149)にならい次回以降の課題として残した。
  テスト24件追加(新規モジュール16件・`test_stripe_dispatch.py`8件)、venture全体444件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な設計・実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ185(2026-09-04 11:00 UTC): フェーズ184「残課題」に残っていた「制限モード中
  (`payment_suspended_at`設定済み)の解約予約受理案内の文言整合性チェック(course-set-pasha
  フェーズ157相当)」に対応した。course-set-pashaのsubscription-cancellation-scheduled-
  message-suspension-consistency-design.md(フェーズ157)を横展開し、本venture版として
  同名の設計ドキュメントを新規作成した。ただし実装は同一ではなく本venture固有の設計に
  合わせた: course-set-pashaの`_is_payment_suspended_now()`は猶予日数の定数
  (`PAYMENT_FAILURE_GRACE_PERIOD_DAYS`)から都度期限超過を計算するのに対し、本ventureの
  `cloud_function_webhook._is_payment_suspended()`は猶予期間経過を都度計算せず
  `payment_suspension_scheduler.py`が1回だけ書き込む`payment_suspended_at`フィールドの
  設定有無のみで判定する既存方式のため、`prototype/subscription_cancellation_
  notification.py`に新設した`_is_payment_suspended_now(payment_store, user_id)`も
  同じ判定条件(`payment_store.get_payment_suspended_at(user_id) is not None`)を再利用する
  形にした。判定に必要な状態の読み出しも、`stripe_dispatch.dispatch_stripe_event()`が
  `invoice.payment_failed`/`invoice.payment_succeeded`向けに既に受け取っている
  `payment_store`引数(`payment_failure.PaymentFailureStoreProtocol`)をそのまま
  `handle_subscription_cancellation_update()`へ配線するだけで済み、新規のstore引数は
  追加していない。`render_subscription_cancellation_scheduled_message()`に
  `is_currently_suspended: bool = False`引数を追加し、`True`の場合のみ「生成に制限は
  ありません」の一文を、制限モード中である旨を案内する文言に差し替える。もう一方の
  残課題「`stripe_webhook.receive_stripe_webhook()`への実HTTPエントリポイント配線」は、
  文言矛盾という実害の解消を優先するため今回はスコープ外とし、新設した設計ドキュメント
  6・7節に理由と共に残課題として明記した。テスト15件追加(`test_subscription_
  cancellation_notification.py`12件・`test_stripe_dispatch.py`3件)、venture全体459件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、実行前444件+新規15件)パス・
  schema検証9件(`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な設計・
  実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生して
  いないためpending-approval.mdへの追記なし。次回は`stripe_webhook.receive_stripe_
  webhook()`への`cancellation_push_client`/`portal_link_provider`配線、または他venture・
  アイデア領域の前進を優先候補とする。
- フェーズ186(2026-09-04 12:00 UTC): フェーズ185「残課題」に残っていた
  `stripe_webhook.receive_stripe_webhook()`への`cancellation_push_client`/
  `portal_link_provider`配線を実施した。`dispatch_stripe_event()`はフェーズ184・185で
  これら2引数を受け取り`customer.subscription.deleted`(解約完了案内)・
  `customer.subscription.updated`(解約予約受理・取り消し案内)を送信できる設計だったが、
  `receive_stripe_webhook()`が委譲していなかったため実HTTPエントリポイント経由では常に
  `None`扱いとなり通知が送信されない配線漏れがあった(フェーズ149の`payment_store`・
  フェーズ161の`plan_store`と同種の配線漏れ)。両引数をシグネチャに追加し、
  `dispatch_stripe_event()`への呼び出しにそのまま渡す薄い配線で解消した。
  `get_stripe_runtime_dependencies()`は`push_client`・`recovery_push_client`と同様、
  実LINE Push API接続・実Stripeカスタマーポータル接続がオーナー承認待ちのため
  `cancellation_push_client`・`portal_link_provider`とも意図的に渡さない(省略時は
  `None`のまま、配線はできているが実送信はまだという既存の区別を保つ)。
  テスト3件追加(`test_stripe_webhook.py`の
  `ReceiveStripeWebhookCancellationNotificationWiringTest`: 省略時に通知が送信され
  ないことの後方互換確認・`customer.subscription.deleted`受信時の解約完了通知送信
  確認・`customer.subscription.updated`受信時のポータルURL差し込み済み解約予約受理
  通知送信確認)、venture全体462件全件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`、実行前459件+新規3件)パス・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な設計・実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生して
  いないためpending-approval.mdへの追記なし。フェーズ184・185で残っていた
  `dispatch_stripe_event()`側の配線漏れはこれで解消し、`stripe_webhook.py`の
  `payment_store`/`plan_store`/`blocked_but_billing_store`/`cancellation_push_client`/
  `portal_link_provider`の委譲配線が出揃った。次回は他venture・アイデア領域の前進、
  または未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ187(2026-09-04 18:00 UTC): 未走査の設計docの残課題棚卸しを行った結果、
  subscription-cancellation-scheduled-message-suspension-consistency-design.md
  (フェーズ185)「7. 残課題」に、フェーズ186で既に解消済みの項目
  (`stripe_webhook.receive_stripe_webhook()`への`cancellation_push_client`/
  `portal_link_provider`引数の配線)が未訂正のまま残っていた記載漏れを発見した
  (course-set-pashaフェーズ159・本ventureフェーズ168〜171等で繰り返し見つかっている、
  実装フェーズが先行し設計docの残課題節の更新が追いつかない同種のパターン)。同節の
  該当項目に取り消し線を付け、フェーズ186で解消済みである旨と対応内容の要約を追記した。
  実装・返り値・テストへの影響は無く、venture全体462件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な設計doc記載の
  整合性修正のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または
  引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ188(2026-09-04 21:00 UTC): subscription-cancellation-notification-design.md
  「6. 残課題」に残っていた「解約取り消し案内メッセージの問い合わせ導線文言の見直し」に
  対応した。`SUBSCRIPTION_CANCELLATION_RESCHEDULED_MESSAGE`(`prototype/subscription_
  cancellation_notification.py`)は「トライアル終了案内・生成一時停止のメッセージに
  記載のお問い合わせ先までご連絡ください」という暫定文言だったが、参照先の
  `trial_end_scheduler.py`(TRIAL_END_ALT_TEXT等)・`payment_suspension_scheduler.py`・
  `cloud_function_webhook.PAYMENT_SUSPENDED_MESSAGE`をいずれも確認した結果、
  どのメッセージにもお問い合わせ先の記載自体が存在せず(いずれもFlex Messageのボタン
  誘導のみ)、事実と異なる案内文になっていたことが判明した。本ventureのLLMシステム
  プロンプトはstatus=cancellation_intent/downgrade_intent/cancellation_unclearとして
  トークルームへの自由文の請求関連の質問を既に処理できる
  (`render_subscription_procedure_notice()`)ため、「本トークルームに質問内容を
  メッセージでお送りください」という、生成フロー(業務報告の投稿)との混同を避けつつ
  実際に機能する導線を案内する文言へ修正した。design doc(4節・6節)も合わせて更新した。
  文言定数の変更のみでテストに文字列アサーションが無かったため既存テストの修正は不要、
  venture全体462件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証9件(`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な
  文言修正のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または
  引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ189(2026-09-04 24:00 UTC): 未走査の設計docの残課題棚卸しを行った結果、
  subscription-cancellation-notification-design.md「6. 残課題」に、フェーズ186で
  既に解消済みの項目(`stripe_webhook.receive_stripe_webhook()`への
  `cancellation_push_client`/`portal_link_provider`引数の配線)が「フェーズ185時点で
  未着手のまま残っている」という古い記載のまま残っていた記載漏れを発見した(フェーズ187で
  別ファイルsubscription-cancellation-scheduled-message-suspension-consistency-
  design.mdに見つけた同種のパターンの再発)。実際には`prototype/stripe_webhook.py`
  (57・331行)で両引数とも配線・docstring記載済みであることを確認し、同節の該当項目に
  取り消し線を付けフェーズ186で解消済みである旨を追記した。実装変更は無く、venture全体
  462件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証
  9件(`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な設計doc記載の
  整合性修正のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または
  引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ190(2026-09-05 10:00 UTC): 未走査の設計docの残課題棚卸しを行った結果、
  follow-unfollow-event-handling-design.md(フェーズ109)「残課題」に、フェーズ165で
  「プロアクティブな検知・通知バッチの要否は…今後の課題として引き続き未着手のまま
  残る」と記載したまま更新されていない記載漏れを発見した。実際にはフェーズ165より
  後のフェーズ109〜175で新設されたblocked-but-billing-detection-design.md
  (`is_following`検知・blocked_but_billing判定)・blocked-but-billing-owner-
  notification-design.md(判定結果をオーナーへ届ける日次バッチ設計・
  `prototype/blocked_but_billing_owner_notification.py`実装済み)により、実LINE・
  実Stripe接続を除く設計・実装の範囲では既に解消済みであることを確認した。同節に
  解消済みである旨と対応内容の要約を追記した。実装・返り値・テストへの影響は無く、
  venture全体462件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証9件(`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な
  設計doc記載の整合性修正のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア
  領域の前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ191(2026-09-05 13:00 UTC): 未走査の設計docの残課題棚卸しを行った結果、
  unfollow-billing-faq.md(フェーズ165)「今後の課題」に、フェーズ174の追記として
  「フォロー再開・解約確定時の通知済みフラグのクリア配線は次回以降の実装課題として残る」と
  記載されたまま更新されていない記載漏れを発見した。実際には`prototype/blocked_but_
  billing_owner_notification.py`の`clear_blocked_but_billing_owner_notified_at()`が
  フェーズ175で新設され、`cloud_function_webhook.process_follow_event()`(フォロー再開、
  268行)・`stripe_dispatch.dispatch_stripe_event()`の`customer.subscription.deleted`
  分岐(解約確定、245〜246行、`blocked_but_billing_store`引数経由)の両方から既に
  呼び出されていることを確認した。同じ内容の訂正はblocked-but-billing-detection-
  design.md「4. 未着手のまま残る課題」では既にフェーズ175時点で反映済みだったが、
  参照元として並記されているunfollow-billing-faq.md側のみ「次回以降の実装課題として
  残る」という古い記載のまま取り残されていた(フェーズ187・189・190で繰り返し見つかって
  いる、実装フェーズが先行し関連する複数ファイルの残課題節の更新が追いつかない同種の
  パターンの再発、かつ今回は同一事実を参照する2ファイルのうち1ファイルだけが未訂正のまま
  残っていた点が特徴的だった)。該当項目を解消済みに更新し、フェーズ175での対応内容の
  要約とフェーズ間の記載不整合の経緯を追記した。実装・返り値・テストへの影響は無く、
  venture全体462件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証9件(`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な
  設計doc記載の整合性修正のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア
  領域の前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ192(2026-09-05 18:00 UTC): 直近2フェーズ(190・191)の設計doc棚卸しに続き、
  今回は実質的な前進を優先する方針のもと、trial-end-notification-design.md 3節・6節に
  積み残っていた「course-set-pashaの『浮いた作業時間の目安』相当の一文は、本venture向けの
  content-generation-time-estimate.md相当の試算ドキュメントが未作成のため今回は含めない」
  (フェーズ131以降、ドキュメント作成自体が未着手のまま放置されていた積み残し。直近2フェーズの
  棚卸しでは発見されていなかった)に対応した。course-set-pashaのcontent-generation-time-
  estimate.md(フェーズ109)を参考に、本venture固有の出力構造(completion_report・
  care_guide・history_rows、course-set-pashaの「エリア」に相当する単位が「分解洗浄台数」)に
  合わせて按分式を導出したcontent-generation-time-estimate.mdを新規作成した(1回の生成が
  1台のみの場合の仮置き値13分/回、2台目以降は追加1台につき約5分、`minutes(n) = 8 + 5n`)。
  実装として、`user_id_linking.UserProfile`に`trial_generation_count`と対になる
  `trial_unit_count`(トライアル期間中の分解洗浄台数累計)フィールドを新設し、
  `increment_trial_unit_count()`/`get_trial_unit_count()`を`UserProfileStoreProtocol`・
  `InMemoryUserProfileStore`に実装した。`prototype/trial_end_scheduler.py`に
  `BASE_MINUTES_PER_GENERATION`/`ADDITIONAL_MINUTES_PER_UNIT`・
  `estimate_trial_minutes_saved()`・`format_minutes_saved_line()`を新設し、条件A
  (`cloud_function_webhook.format_trial_end_condition_a_notice()`、新たに
  `trial_end_scheduler`からこの関数をimportして共通化)・条件B
  (`trial_end_scheduler.build_trial_end_notification_flex_message()`)の両方の通知文言に
  「浮いた作業時間の目安: 約○分(1台の分解洗浄につき平均13分、複数台同時分解洗浄時は1台
  追加ごとにさらに約5分と仮定)」の1行を追加した(design 3節「回数到達だから」「期間到達
  だから」で文言を分けない、という既存方針を維持)。`process_memo_event()`は生成成功のたびに
  `len(instance["history_rows"])`分を`increment_trial_unit_count()`で加算する。
  テスト12件追加(`test_user_id_linking.py`5件・`test_trial_end_scheduler.py`6件・
  `test_cloud_function_webhook.py`1件、うち1件はG4_multiple_units_same_visitフィクスチャ
  〈2台〉での複数台分の加算・通知文言反映を確認)、venture全体474件全件(`python3 -m
  unittest discover -s prototype -p "test_*.py"`、実行前462件+新規12件)パス・schema検証
  9件(`python3 schema/validate_test_cases.py`)パスを確認した。あわせて、本フェーズの
  調査中に見つけた記載漏れ2件(いずれも実装済みの内容が「未着手」のまま残っていた
  古い記載)を訂正した: (1)subscription-cancellation-scheduled-message-suspension-
  consistency-design.md 7節の「解約取り消し案内メッセージの問い合わせ導線文言の見直し」
  (実際はフェーズ188で解消済み)、(2)stripe-cancellation-deletion-candidate-trigger-
  design.md 5節の「Stripe Webhook受信口・prototype/への実コード化は未着手」
  (実際はフェーズ150・124でそれぞれ解消済み)。いずれもコード変更を伴わないドキュメント
  整理。承認不要な設計・実装・テスト追加・ドキュメント整理のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
  content-generation-time-estimate.md自体の試算値(1台あたり13分等)は実ヒアリング未実施の
  仮置きのまま残る(同ドキュメント「残課題」参照)。次回は他venture・アイデア領域の前進、
  landing-page-copy-draft.mdへの「時給換算」訴求反映(本ドキュメント「残課題」参照)、
  または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ193(2026-09-05 19:00 UTC): フェーズ192「次回以降の課題」として残っていた
  landing-page-copy-draft.mdへの「時給換算」訴求反映に対応した。course-set-pashaの
  landing-page-copy-draft.md(フェーズ109相当)と同じ構成で、料金・トライアル訴求
  セクション直後に「『時給換算』訴求(補足コピー案)」節を新設し、
  content-generation-time-estimate.mdの`minutes(n) = 8 + 5n`(1台のみの場合13分)と
  pricing-plan.mdの各プラン上限生成回数(スモール40回/スタンダード90回/繁忙期対応150回)
  を掛け合わせた時給換算コピー案(スモール約344円/時・スタンダード約307円/時・繁忙期
  対応約276円/時)を追加した。本venture固有のpricing-plan.md運用(「1メモ=1台=1回」)を
  踏まえ、複数台まとめて送る場合の追加按分(`ADDITIONAL_MINUTES_PER_UNIT`)は上限回数の
  試算には含めず注記でのみ言及するにとどめた。content-generation-time-estimate.md
  「残課題」の該当項目を解消済みに更新した。コード変更は無く、ドキュメントのみの更新
  (数値試算・コピー草案の追加)のため、venture全体のテスト件数に変化は無い(既存の
  474件全件パスは前フェーズ確認済みのまま変化なし)。承認不要なコンテンツ草案作成のみで、
  外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。13分/回・按分係数はいずれも仮置き値であり実ヒアリング
  検証は引き続き課題として残る。次回は他venture・アイデア領域の前進、または引き続き
  未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ194(2026-09-05 22:00 UTC): 未走査の設計docの残課題棚卸しを行った結果、
  `prototype/cloud_function_webhook.py`の`process_memo_event()`docstring 8.に、
  フェーズ141時点の記載「CTAボタン(`UPDATE_PAYMENT_METHOD_POSTBACK_DATA`)の
  `process_postback_event()`側の実処理配線は次回以降の課題として残る
  (payment-failure-dunning-design.md 5節、Stripe Customer Portal要否の検討待ち)」が、
  実際にはフェーズ142で対応済み(既存の`PortalLinkProvider`を再利用し
  `process_postback_event()`に`portal_link_provider`引数を追加、
  `UPDATE_PAYMENT_METHOD_POSTBACK_DATA`受信時に`portal_link_provider.get_portal_url
  (user_id)`を呼ぶ分岐を実装)であるにもかかわらず、docstringのみ更新されずに残っていた
  記載漏れを発見した。payment-failure-dunning-design.md 5節・7節側は既にフェーズ142時点で
  取り消し線付きの解消済み表記に更新されていたが、同じ内容を参照するコード側docstring
  だけが古い記載のまま取り残されていた点が、フェーズ191で見つかった「同一事実を参照する
  複数ファイルのうち1ファイルだけが未訂正」のパターンの再発だった。該当箇所を解消済みの
  旨(対応フェーズ・実装内容の要約)に更新した。実装・返り値への影響は無く、venture全体
  474件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証
  9件(`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な設計doc記載の
  整合性修正のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または
  引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ195(2026-09-06 00:00 UTC): subscription-cancellation-scheduled-message-
  suspension-consistency-design.md(フェーズ185)7節の残課題「制限モード中の解約予約
  受理案内メッセージの具体的な文言は実顧客の問い合わせ実績が無く妥当性検証が必要
  (course-set-pashaフェーズ157と同じ課題)」に対応した。実顧客の反応データが得られない
  現段階でできる範囲として、現行文言(フェーズ185実装)を4つの観点(理解しやすさ・
  行動の明確さ・トーンの煽り過ぎ回避・既存通知文言との一貫性)から自己点検し、代替候補
  2案(生成停止を先に述べる案・2手続きを番号付きで列挙する案)と比較した上で、現行文言を
  維持する結論とその理由を整理した(restricted-mode-cancellation-message-copy-review.md
  新規作成)。コード変更は無く、venture全体のテスト件数に変化は無い(既存の474件全件は
  前フェーズ確認済みのまま変化なし)。実顧客の実測データによる再検証は引き続き未解消の
  課題として残る(course-set-pashaフェーズ157の同種課題も同様に未検証のまま)。承認不要な
  ドキュメントレビューのみで、外部サービスへの公開・アカウント作成・支払い等は今回発生
  していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、
  または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ196(2026-09-06 12:00 UTC): course-set-pashaフェーズ195(prompt-caching-
  design.md新設)に対応するドキュメントが本ventureに無かったため、prompt-caching-
  design.mdを新規作成した。llm-api-cost-estimate.md(フェーズ121)の「1時間TTLの一次
  情報確認」が1業者単独の生成間隔を前提にしていた誤り(course-set-pashaフェーズ195と
  同種のパターン)を訂正し、システムプロンプト+`schema/output.schema.json`
  (本ventureは既に実体があり、course-set-pasha作成時点〈未作成〉と異なる点を明記)を
  対象にした`cache_control`の具体的な配置方法と、全契約業者合算のリクエスト間隔に基づく
  契約業者数別(3/8/20/50/96/200業者)の平均間隔試算を整理した。pricing-plan.mdの1業者
  あたり生成頻度(月40〜150回)がcourse-set-pasha(月8〜30回程度)より一桁多いため、
  1時間TTLが効く帯(平均間隔5〜60分)に届く契約業者数の目安が約8〜96業者と、
  course-set-pasha(50〜200業者)より一桁少ない規模で足りる計算になることを新たに示した。
  llm-api-cost-estimate.md側にも訂正注記と本ファイルへの参照を追加した。コード変更は無く、
  venture全体474件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証9件(`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な
  設計ドキュメント作成・既存記載の訂正のみで、外部サービスへの公開・アカウント作成・
  支払い等は今回発生していないためpending-approval.mdへの追記なし。実際のリクエスト
  時間帯の偏りを踏まえた精緻化は引き続き実LLM接続後の実測待ち。次回は他venture・
  アイデア領域の前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ197(2026-09-06 21:00 UTC): course-set-pashaフェーズ196(2026-09-06 20:00 UTC)が
  発見した「course-set-pasha側prompt-caching-design.mdの誤記の発生源であるaircon-pasha側
  prompt-caching-design.mdの同一bullet(『本ventureは既に実体が存在する点がcourse-set-pasha
  〈作成時点で未作成〉と異なる』)の訂正はaircon-pasha自身の次回以降の課題として残る」と
  明記していた越境課題に対応した。course-set-pasha側のschema/output.schema.jsonは同venture
  のフェーズ54(2026-08-15 08:00 UTC)時点で既に作成済みであり、prompt-caching-design.md新設
  (フェーズ195)時点でも「未作成」ではなかったことが確認済みのため(course-set-pashaフェーズ
  196で自ファイルの同種の誤記を訂正済み)、本ventureのprompt-caching-design.md「`cache_control`
  の配置方法」節に残っていた「本ventureは既に実体が存在する点がcourse-set-pasha〈作成時点で
  未作成〉と異なる」という誤った比較記述を削除し、両ventureとも作成時点で既にschemaの実体が
  存在していた点は同じで差異が無かった旨を訂正注記として追記した。コード変更は無く、venture
  全体474件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した(変更前と同じ結果)。承認不要な
  設計doc記載の整合性修正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ198(2026-09-07 21:00 UTC): 未走査の設計docの残課題棚卸しの一環として、
  「次にやること(候補)」セクション冒頭に残っていたフェーズ184エントリを確認した
  ところ、次回以降の課題として挙げていた(1)〜(3)のうち、(1)は既にフェーズ195で解消済み
  として本セクション上部に記載されていたが、(2)`stripe_webhook.receive_stripe_webhook()`
  への`cancellation_push_client`/`portal_link_provider`配線(フェーズ186で解消済み)・
  (3)解約取り消し案内メッセージの問い合わせ導線文言の見直し(フェーズ188で解消済み)の
  2点は、本文中の履歴(フェーズ186・188)では解消済みと記録されているにもかかわらず、
  本セクション側の記載が更新されないまま古い状態で取り残されていた記載漏れだった
  (フェーズ187・191等で繰り返し見つかっている「実装フェーズが先行し集約セクションの
  更新が追いつかない」同種のパターンの再発)。本セクション冒頭に解消済みである旨・
  対応フェーズと内容の要約を追記した。コード変更は無いドキュメント整合性の確認のみで、
  venture全体474件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証9件(`python3 schema/validate_test_cases.py`)パスを確認した(変更前と同じ
  結果)。承認不要なドキュメント整合性修正のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。次回は他
  venture・アイデア領域の前進、または引き続き未走査の設計docの残課題棚卸しを優先候補
  とする。
- フェーズ199(2026-09-08 09:00 UTC): checkout-session-completed-handling-design.md
  「未検証・残課題」1点目に残っていた、`resolve_linking_code()`(LINE友だち追加時の
  連携コード解決)と`set_stripe_customer_id()`が同じ`user_profile/{user_id}`ドキュメント
  を更新する経路の競合懸念を再検討した。当初懸念していた「LINE連携完了前にStripe決済が
  完了する」順序自体は`handle_checkout_session_completed()`の`user_profile_not_found`
  安全策により発生し得ないと確認できたが、代わりに、決済連携済みの`user_id`が再度
  `resolve_linking_code()`を通ると`UserProfile`が都度新規生成・丸ごと上書きされるため
  `stripe_customer_id`等の決済関連フィールドが消えるデータ消失バグを発見した。
  `prototype/user_id_linking.py`の`resolve_linking_code()`を、再連携時は既存プロフィールの
  決済・トライアル関連フィールドを引き継ぐ実装に修正し、新規テスト1件を追加した(詳細は
  checkout-session-completed-handling-design.md参照)。venture全体474件→475件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)いずれもパスを確認した。承認不要なコード修正・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生
  していないためpending-approval.mdへの追記なし。
- フェーズ200(2026-09-08 16:02 UTC): フェーズ199で発見した`resolve_linking_code()`の
  データ消失バグ(再連携時に`UserProfile`を丸ごと新規生成・上書きし決済関連フィールドが
  消える)が他ventureにも同様に存在しないか横断確認した。course-set-pashaの
  `prototype/user_id_linking.py`の`resolve_linking_code()`はコードから`user_id`を解決する
  のみで`UserProfileStore`への書き込みは行わず、実際の保存は別関数
  `handle_form_submission_with_linking_code()`がフォーム送信内容を個別フィールドとして
  `application_form_submission_flow.handle_form_submission()`へ渡す設計のため、
  `UserProfile`をまるごと上書きする経路が存在せず同型の問題は生じないことを確認した
  (kura-pasha・line-reservation-aiは連携コード方式の`user_id_linking.py`モジュール自体を
  持たないため対象外)。詳細はcheckout-session-completed-handling-design.md「未検証・
  残課題」参照。コード変更は無く確認のみ、venture全体475件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)いずれもパスを確認した(変更前と同じ結果)。
  承認不要な横断確認・設計doc記載のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ201(2026-09-09 16:00 UTC): checkout-session-completed-handling-design.md
  「未検証・残課題」に残っていた「`usage_counter`側の`upgraded_at`書き込み配線は本venture
  未着手のため対象外」という記載が誤りだったことを発見・訂正した。実際には`upgraded_at`は
  本venture固有の設計(`UserProfileStoreProtocol`が直接保持、`usage_counter`のような別
  オブジェクトへの委譲を要さない)により、`handle_checkout_session_completed()`内で
  フェーズ135時点で既に書き込み済みであり(`prototype/stripe_webhook.py`209〜238行目)、
  `prototype/trial_end_scheduler.py`のトライアル終了通知除外条件もその値を正しく参照する
  一気通貫の配線が成立していることを確認した。コード変更は無く、venture全体475件全件・
  schema検証9件いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント整合性
  修正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または
  引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ202(2026-09-11 12:00 UTC): 未走査の設計docの残課題棚卸しの一環として
  landing-page-copy-draft.md「次のステップ候補」1点目に残っていた「上記LPコピーに対応する
  ワイヤーフレームの作成(course-set-pasha・line-reservation-aiは作成済み、本venture
  未着手)」という記載を確認したところ、実際にはその直後のフェーズ24(2026-08-13 21:59 UTC)で
  landing-page-wireframe.mdとして既に作成済みであることが判明した(フェーズ23でLPコピー
  草案作成時に書いた「次の課題」が、フェーズ24で解消された後も同期して更新されないまま
  約1か月近く取り残されていた、webhook-function-a-implementation.md・firestore-data-model.md
  等と同種の「訂正が波及元まで反映されない」記載漏れパターン)。landing-page-copy-draft.mdの
  該当bulletを解消済みに更新した。コード変更は無く、venture全体475件全件(`python3 -m
  unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)いずれもパスを確認した(変更前と同じ結果)。
  承認不要な設計doc記載の整合性修正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア
  領域の前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ203(2026-09-11 15:00 UTC): 未走査の設計docの残課題棚卸しの一環として、
  blocked-but-billing-detection-design.md「4. 未着手のまま残る課題」末尾に残っていた
  「line-reservation-aiにも同種の未着手課題(unfollow時のuser_profile扱い)が残っているため、
  次回以降の展開候補とする」という記載(フェーズ167、2026-08-28頃作成)を確認したところ、
  実際にはline-reservation-ai側で既にフェーズ続き176(2026-09-02 23:02 UTC)にて対応済み
  であることが判明した。line-reservation-aiは本venture固有の`is_following`(user_id単位)を
  そのまま持ち込むのではなく、当該venture固有の事情(LINE公式アカウントを一般顧客とオーナー
  自身の両方がフォローする構造)を踏まえて`owner_is_following`(store_id単位)という別設計へ
  翻案したうえで実装済みであり、本行が想定していた「本venture固有の設計をそのまま持ち込める
  か」という懸念自体は該当せず、対象venture側で個別に適した設計へ翻案する形で既に解消されて
  いた(実装から掲載まで約1週間、doc側が追随できずに残っていた「実装フェーズが先行し集約
  セクションの更新が追いつかない」同種のパターンの再発)。該当箇所を解消済みの旨(対応
  フェーズ・実装内容の要約)に更新した。コード変更は無く、venture全体475件全件(`python3 -m
  unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)いずれもパスを確認した(変更前と同じ結果)。
  承認不要な設計doc記載の整合性修正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア
  領域の前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ204(2026-09-11 19:00 UTC): course-set-pashaフェーズ204(2026-09-11 18:00 UTC)で
  「セッター複数プラン」の想定顧客像「複数店舗を運営する事業者」が、実装
  (`user_profile/{user_id}`単位=1 user_id=1契約)では複数の異なるLINEアカウントでの
  共同利用をサポートしていないというギャップが発見されたのを受け、本ventureのpricing-plan.md
  にも同種の文言(繁忙期対応プランの想定顧客像「複数職人を抱える小規模法人」)が無いか横断
  確認したところ、同じパターンのギャップが見つかった。本venture固有の事情(単方向バッチ処理、
  生成される報告文・案内文の宛先は依頼者(顧客)であり送信した職人個人を宛てた文面ではない
  ため「誰が送ったか」を区別する業務要件が無い)を踏まえて検討した結果、course-set-pashaと
  同じ結論(MVPでは複数user_id対応を見送り、「1つのLINEアカウントを事業所内で複数職人が
  共有運用する」前提と定義)に至り、multi-technician-shared-usage-design.mdを新規作成した
  うえで、pricing-plan.mdの繁忙期対応プラン行の想定顧客像に共有運用前提の補足を追記した
  (コード変更は不要)。venture全体475件全件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証9件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要なアイデア追加・設計文書作成・既存ドキュメントの
  記載明確化のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または引き続き
  未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ205(2026-09-11 23:00 UTC): course-set-pashaフェーズ205(2026-09-11 22:00 UTC)が
  multi-setter-shared-usage-design.md「残る課題」に対応してlanding-page-copy-draft.mdへ
  複数店舗共有運用のFAQを追加したのと同種の対応を、本ventureのmulti-technician-shared-
  usage-design.md(フェーズ204)「残る課題」に残っていた「landing-page-copy-draft.mdに
  複数職人を抱える法人向けの記載・FAQが無い」に対して行った。FAQセクションに「複数職人を
  抱えていますが、職人ごとに契約が必要ですか?」を追加し、同ドキュメントの結論(MVPでは
  複数user_id対応を見送り、1つのLINEアカウントを事業所内で共有運用する前提)を顧客向けの
  言葉に翻訳した。multi-technician-shared-usage-design.mdの該当bulletも解消済みに更新した。
  コード変更は無く、venture全体475件全件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証9件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要な設計文書更新のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ206(2026-09-12 03:00 UTC): course-set-pashaフェーズ206(2026-09-12 02:00 UTC)が
  発見したcross-venture parityのギャップ(kura-pashaがフェーズ57〜58で新設した厳守事項7b
  〈有料プラン開始意図検知〉が、line-reservation-ai・aircon-pasha・course-set-pashaのいずれ
  にも未展開だった件)のうち、本venture分の横展開を行った。本ventureは既存の厳守事項番号が
  6/6a/7/8(会員管理等不応答/解約意図検知/入力不足時再送依頼/文体)であるため、解約意図検知
  (6a)と対になる形で厳守事項6bとして新設した(他venture〈7b〉とは番号が異なるが、位置づけは
  同一)。llm-system-prompt-draft.mdに6b本文を追記し、schema/output.schema.jsonの`status`
  enumへ`checkout_intent`/`pricing_inquiry`/`checkout_intent_unclear`の3値と、これらのとき
  のみ非nullとなる`checkout_notice`フィールド(kind/body/includes_checkout_url)を追加した。
  schema/validate_test_cases.pyに新規テストケース3件(CO1〜CO3)とネガティブテスト1件
  (includes_checkout_url不一致の検出確認)を追加し、schema検証9件→13件全件パスを確認した。
  既存フィクスチャ9件全てに`checkout_notice: None`を追加(スキーマのrequired化に伴う必須
  対応)。venture全体の既存テスト(475件、`python3 -m unittest discover -s prototype -p
  "test_*.py"`)は本フェーズで変更しておらず、変更前と同じ475件パスを確認した。承認不要な
  設計文書作成・schema/テストコード変更のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。実際のCheckout Session
  作成エンドポイントとの配線・実LLMでの動作検証は引き続きLIFF実登録・APIキー取得オーナー
  承認待ち。post_generation_checks.pyへのcheck_checkout_notice_consistency()実装は次の
  課題として残す(line-reservation-aiへの同種横展開も残課題)。
- フェーズ207(2026-09-12 09:00 UTC): フェーズ206で「次の課題」として残していた
  post_generation_checks.pyへのcheck_checkout_notice_consistency()実装に着手した。
  course-set-pasha/kura-pashaのcheck_subscription_notice_consistency()と同じ構成を
  踏襲しつつ、checkout_notice固有の設計差(subscription_procedure_noticeは
  includes_portal_linkをkindに応じてtrue/falseに使い分けるのに対し、checkout_noticeの
  includes_checkout_urlはschema/output.schema.json記載の通りkindによらず常にfalseの
  設計)を反映し、(1)includes_checkout_url=trueそのものの検出、(2)本文への実URL・
  短縮URLらしき記述の検出をkind共通で行ったうえで、(3)kind=checkout_intent_unclearの
  ときのみ、手続き完了を前提にした文言(PROCEDURE_COMPLETION_KEYWORDS流用)と、
  pricing_inquiry向けの案内であるはずの具体的なプラン名(pricing-plan.md記載の
  スモールプラン/スタンダードプラン/繁忙期対応プラン、新規CHECKOUT_PLAN_NAME_KEYWORDS)
  への言及混入を検出する3段構成とした。run_all_checks()に組み込み、
  test_post_generation_checks.pyにCheckoutNoticeConsistencyTestを新設(8件)。
  schema/validate_test_cases.pyの既存フィクスチャCO1〜CO3は本チェックにも違反しない
  ことをFixtureCasesTest経由で確認済み。venture全体483件全件(475件→483件、
  `python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証13件
  (`python3 schema/validate_test_cases.py`)いずれもパスを確認した。承認不要な
  コード・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。line-reservation-aiへの
  同種横展開(フェーズ217のレビューにより、同venture固有の事情でLLM構造化出力への
  横展開自体が不要と結論済み、checkout-intent-detection-parity-review.md参照)は
  既に対応不要と判明しているため残課題としない。次回は他venture・アイデア領域の
  前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ208(2026-09-12 15:00 UTC): 他venture・アイデア領域の前進を優先候補として
  棚卸ししたところ、course-set-pashaのsubscription-plan-change-design.md
  (フェーズ続き154で解消済みの残課題)と同種のギャップが本ventureの
  subscription_plan_sync.pyにも残っていたことを発見し、本フェーズで解消した。
  本ventureの`sync_current_plan_on_subscription_event()`は、`customer.subscription.
  updated`受信のたびに`price.lookup_key`からプランIDを解決できれば常に
  `store.set_current_plan_id()`を呼ぶ実装のままで、支払い方法変更等プランが
  実際には変わらない`.updated`イベントでも無駄な書き込みが発生する設計のまま
  フェーズ161の新規実装以降見直されていなかった。`CurrentPlanStoreProtocol`に
  既存の`InMemoryUserProfileStore.get_current_plan_id()`を型として明示的に追加し、
  `sync_current_plan_on_subscription_event()`側で解決したplan_idを既存の
  `current_plan_id`と比較し、一致する場合は`set_current_plan_id()`を呼ばない差分
  チェックを追加した(戻り値・呼び出し元`stripe_dispatch.py`の`plan_synced_user_ids`
  への追加判定ロジックは変更していない。解決自体は行われたとみなし、書き込みの有無
  のみを変える設計とした)。test_subscription_plan_sync.pyに呼び出し回数を数える
  `_CountingPlanStore`ラッパーを新設し、同一プランが連続して届いた場合に
  `set_current_plan_id`が1回しか呼ばれないこと、プランが実際に変わった場合は
  再度呼ばれることを確認するテストを2件追加した。venture全体485件全件(483件→485件、
  `python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証13件
  (`python3 schema/validate_test_cases.py`)いずれもパスを確認した。承認不要な
  コード・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。course-set-pashaの同種対応
  (フェーズ続き154)とは異なり、本ventureは元々`set_plan()`相当の呼び出し回数を結果
  オブジェクトで区別していなかったため、`plan_synced_user_ids`の意味(「解決できた」
  ことを示す)はそのまま残した。kura-pasha・line-reservation-aiへの同種ギャップの
  横展開要否は次回以降の棚卸し候補として残す。
- フェーズ209(2026-09-13 10:59 UTC): 各設計docの残課題を棚卸しした。
  character-limit-fallback-design.md(ソフト閾値検討)・trial-end-scheduler-design.md
  (同時実行時のトランザクション化)・unit-economics-estimate.md(実行時間の実測)・
  llm-quality-verification-plan.md(実LLM検証)・output-samples-validation.md(実LLM
  検証)・unfollow-billing-faq.md(問い合わせ対応テンプレートの宛先メールアドレス)・
  candidate-readiness-summary.md(候補研究)を確認したが、いずれも実LLM接続・実LINE/
  Stripeアカウント接続・オーナー自身の連絡先確定・実運用データのいずれかを前提とする
  項目であり、承認不要な机上作業の範囲では前進させられる新規ギャップは見当たらなかった
  (kura-pasha・line-reservation-aiへの横展開要否として残っていたsubscription_plan_sync
  周りの棚卸しは、line-reservation-aiフェーズ続き220で全venture分の解消が確認済みのため
  本フェーズでの対応は不要)。念のため回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(485件)・`python3 schema/validate_test_cases.py`
  (13件)を実行し、いずれも変更前と同じ結果でパスすることを確認した。承認不要な
  ドキュメント棚卸し・回帰確認のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は他venture・
  アイデア領域の前進を優先候補とする。
- フェーズ210(2026-09-13 14:00 UTC): llm-system-prompt-draft.mdの「次の課題」に
  取り残されていた記載漏れを修正した。厳守事項6bのpost_generation_checks.pyへの
  check_checkout_notice_consistency()実装は、実際にはフェーズ207(2026-09-12 09:00 UTC)
  で既に完了していた(run_all_checks()への組み込み・test_post_generation_checks.pyへの
  CheckoutNoticeConsistencyTest 8件追加まで完済)にもかかわらず、llm-system-prompt-draft.md
  側の「次の課題」一覧には「次回以降の課題として残す」という古い記載がそのまま取り残されて
  いたため、course-set-pashaフェーズ208(2026-09-12 14:00 UTC)と同種のドキュメント整合性
  修正として解消済みに訂正した。コード変更は無く、念のため回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(485件)・`python3 schema/validate_test_cases.py`
  (13件)を実行し、いずれも変更前と同じ結果でパスすることを確認した。承認不要なドキュメント
  整合性修正・回帰確認のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回
  発生していないためpending-approval.mdへの追記なし。
- フェーズ211(2026-09-13 19:00 UTC): llm-system-prompt-draft.md「次の課題」に残っていた、
  厳守事項4(次回推奨時期のデフォルト目安)の粒度分岐(1〜2年に1回/年1回/年2回)のうち
  「年1回」(高頻度使用時)・「年2回」(ペット・喫煙環境時)の期待JSON出力サンプルが
  未作成だった件に対応した。schema/validate_test_cases.pyへG5_estimate_high_usage_annual・
  G6_estimate_pet_smoking_semiannualの2フィクスチャを追加し(既存G1〜G4・OOS1・II1・
  CI1〜3・CO1〜3・NEG1の13件と合わせて計15件)、
  output-samples-validation.mdのケース一覧・結果件数(9→15、2026-09-12改訂分の反映漏れも
  併せて解消)を更新した。追加当初はprototype/post_generation_checks.pyの
  ESTIMATE_DISCLAIMER_KEYWORDS(「記載が無いため」等の定型打消し文言)チェックに
  引っかかり回帰テストが4件失敗したため、G2・G3と同じ定型表現に文面を揃えて再修正した。
  `python3 schema/validate_test_cases.py`(15件全件パス)・`python3 -m unittest discover
  -s prototype -p "test_*.py"`(485件全件パス)を確認した。承認不要な机上サンプル作成・
  ドキュメント更新・回帰確認のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は実LLM接続後に残る検証課題
  (G5・G6を含む粒度分岐が実際のLLM出力で安定するか)、または他venture・アイデア領域の
  前進を優先候補とする。
- フェーズ212(2026-09-13 23:00 UTC): llm-system-prompt-draft.mdの「構造化出力の方針」節に
  取り残されていた記載漏れを修正した。同節の見出しは「(方針のみ、スキーマファイル未作成)」、
  節末の一文は「実際のJSON Schemaファイル(schema/output.schema.json相当)の作成は次回以降の
  課題とする」のままだったが、実際には構造化出力スキーマ(schema/output.schema.json)は
  フェーズ97相当(「次の課題」節记載の2026-08-21解消済み事項)で既に作成済みであり、
  以降のフェーズ(6a/6bの`status`分岐追加、G1〜G6サンプル整備等)も一貫してこのスキーマ
  ファイルを前提に進められていた。見出し・節末の一文をいずれも「解消済み」に訂正し、
  実装済みである旨と参照先(「次の課題」節)を明記した。コード変更は無く、念のため回帰確認
  として`python3 -m unittest discover -s prototype -p "test_*.py"`(485件)・`python3
  schema/validate_test_cases.py`(15件)を実行し、いずれも変更前と同じ結果でパスすることを
  確認した。承認不要なドキュメント整合性修正・回帰確認のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回は実LLM接続後に残る検証課題、または他venture・アイデア領域の前進を優先候補とする。
- フェーズ213(2026-09-14 06:00 UTC): market-research.mdの「未検証事項(次回以降の課題)」に
  取り残されていた記載漏れを解消した。同節の2点目「依頼者向け完了報告メッセージの実例
  (公開されている業者ブログ・SNS投稿等)の観察は未実施」という記載は、実際にはフェーズ相当の
  作業として2026-08-09 18:00 UTCにsns-blog-example-observation.mdで既に実施済み(WebSearchで
  実在業者の公開情報を観察し、動作確認への言及・防カビコートの効果持続期間の留保表現・
  推奨頻度の粒度・自己分解洗浄リスクの注意喚起の4点をllm-system-prompt-draft.mdの
  厳守事項3・4へ反映済み)であり、course-set-pashaフェーズ208・kura-pashaフェーズ114・
  line-reservation-aiフェーズ続き225で見つかった記載漏れと同種の問題だった。該当箇条書きを
  「解消済み」に訂正し、参照先(sns-blog-example-observation.md)と、個人事業主・独立系業者に
  絞ったSNS投稿の実例自体は見当たらず業界大手・情報サイトの解説記事中心の観察に留まった
  という限界(course-set-pashaのsns-tone-research.mdと同様)は未解消のまま残る旨を明記した。
  コード変更は無く、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(485件)・`python3 schema/validate_test_cases.py`(15件)を実行し、いずれも
  変更前と同じ結果でパスすることを確認した。承認不要なドキュメント整合性修正・回帰確認のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回は市場調査の残課題(BtoB経由の需要調査等)、
  または他venture・アイデア領域の前進を優先候補とする。
- フェーズ214(2026-09-14 08:00 UTC): market-research.mdの「未検証事項(次回以降の課題)」
  3点目「賃貸物件の管理会社・不動産オーナー経由での定期清掃契約等、BtoB経由の需要が
  あるかは未調査」について、WebSearchで一次調査を行った。(1)退去時のエアコンクリーニング
  費用は国交省の原状回復ガイドラインに沿えば通常損耗として大家・管理会社側負担となるのが
  一般的であり、管理会社自身が支払主となるBtoB需要の存在自体は裏付けられた。(2)ただし
  管理会社は既に「提携業者」を確保している運用が一般的で、個人事業主が新規参入するには
  既存業者からの切替コストを超える提案が必要と見られる。(3)複数戸まとめた「一括契約」の
  具体的な契約形態・単価水準は検索結果からは確認できず未解消のまま残る。(4)示唆として、
  管理会社向けには出力1(完了報告メッセージ)の宛先・内容を「原状回復記録・オーナー説明
  資料」向けに翻案できる可能性があるが、通常損耗の該当性判断自体は法的判断であり
  代行しない厳守事項との整合が必要な点をMVP設計上の新たな検討候補として明記した。
  market-research.mdの該当箇条書きを更新のみで、コード変更は無く、念のため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(485件)・`python3
  schema/validate_test_cases.py`(15件)を実行し、いずれも変更前と同じ結果でパスすることを
  確認した。承認不要なWebSearchによる市場調査・ドキュメント更新のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。残る未検証事項(実際の管理会社との提携新規開拓の実例・一括契約の単価水準)は
  実際のヒアリング(オーナー承認待ち)なしには確認できないため、次回以降の課題として
  market-research.mdに明記した。
- フェーズ215(2026-09-14 09:00 UTC): tech-stack.md「次のステップ候補」節に取り残されていた
  記載漏れを発見・訂正した。同節が挙げていた3項目(上限接近時の事前通知設計、Firestore読み書き
  課金の原価試算、システムプロンプト草案・構造化出力スキーマ作成)は、本節作成〈フェーズ33相当〉
  時点では未着手だったが、実際にはフェーズ3(schema/output.schema.json)・フェーズ36
  (limit-approaching-notification-design.md)・フェーズ37(subscription-billing-cost-
  estimate.md)・フェーズ91(llm-system-prompt-draft.mdの残項目)でいずれも解消済みだった
  にもかかわらず、tech-stack.md自体が一度も更新されないまま古い「未着手」表記が取り残されて
  いた。course-set-pashaフェーズ212(mvp-flow-draft.mdの同種記載漏れ)・kura-pashaフェーズ
  114・line-reservation-aiフェーズ続き225と同じ「実装docを扱うコミットとその参照元docの
  更新が同一コミット内で保証されない」パターンだった。3項目それぞれに解消フェーズへの参照を
  付記し、残るのはオーナー承認待ちの範囲(実LLM接続・Cloud Scheduler実行環境・Stripe接続)
  のみである旨を明記した。コード変更は無く、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(485件)・`python3 schema/validate_test_cases.py`(15件)を
  実行し、いずれも変更前と同じ結果でパスすることを確認した。承認不要なドキュメント整合性
  修正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または市場調査の
  残課題(BtoB経由需要の追加調査)を優先候補とする。
- フェーズ216(2026-09-14 13:00 UTC): market-research.mdフェーズ214が新たな検討候補として
  残していた「管理会社向け出力1(作業完了報告メッセージ)の翻案が可能か」というMVP設計課題に
  対応した。btob-management-company-report-variant-design.mdを新規作成し、出力1の宛先
  (recipient: tenant/management_company)を区別する設計とした。管理会社向けは文体を事務的な
  ものに変更したうえで、原状回復における費用負担区分(通常損耗か否か)の法的判定は行わない
  旨の固定ボイラープレート文言を必ず付す方針とし、厳守事項1(冷媒・電気系統への専門的助言を
  しない)・厳守事項2(効果・効能を推測で付け足さない)との整合を確認した(新設・厳守事項8の
  たたき台として位置づけ)。market-research.mdの該当箇条書きを更新し参照先を明記した。
  schema/output.schema.json・llm-system-prompt-draft.mdへの正式な反映、出力2(お手入れ案内)の
  管理会社宛での扱いは未着手のまま次回以降の課題として残した。コード変更は無く、回帰確認
  として`python3 -m unittest discover -s prototype -p "test_*.py"`(485件)・`python3
  schema/validate_test_cases.py`(15件)を実行し、いずれも変更前と同じ結果でパスすることを
  確認した。承認不要な設計文書作成・ドキュメント更新のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回は本設計のschema/システムプロンプトへの正式反映、または他venture・アイデア領域の
  前進を優先候補とする。
- フェーズ217(2026-09-14 15:00 UTC): フェーズ216が次回以降の課題として残していた
  btob-management-company-report-variant-design.mdのschema/システムプロンプトへの正式
  反映に対応した。schema/output.schema.jsonの`completion_report`に`recipient`
  (`tenant`/`management_company`、省略時デフォルトtenant)・
  `includes_liability_determination`(厳守事項9準拠の検証用フィールド、常にfalseを期待、
  既存のmentions_refrigerant_or_electricalと同じ検証パターン)の2フィールドを追加した。
  llm-system-prompt-draft.mdの厳守事項節に厳守事項9(管理会社・オーナー宛の場合の文体・
  固定ボイラープレート)を新設した。実装の過程で、btob-management-company-report-variant-
  design.md(フェーズ216)がこの新設ルールを「厳守事項8」と仮称していたが、既存の厳守事項8
  (文体は「ですます調」・絵文字不使用というルール、フェーズ以前から存在)と番号が衝突して
  いたため、厳守事項9として番号を訂正した(同設計文書側の記載も合わせて訂正)。
  schema/validate_test_cases.pyに管理会社宛の期待JSON出力サンプル
  (G7_management_company_recipient)、およびボイラープレート欠落(厳守事項9違反)を意図的に
  仕込んだネガティブテスト(NEGATIVE_CASE_MANAGEMENT_COMPANY_MISSING_BOILERPLATE)を追加した
  (15件→17件、全件パス)。prototype/post_generation_checks.pyには
  check_management_company_liability_boilerplate()を新設し(話題キーワード「費用負担」
  「原状回復」等と判定語「のご負担となります」等の共起で検出する、既存の
  check_refrigerant_electrical_professional_judgement()と同じ設計思想。recipient=
  management_companyの場合のみボイラープレート必須のマーカー文字列検査も行う)、
  run_all_checks()に配線した。test_post_generation_checks.pyにテスト6件追加
  (485件→491件、全件パス)。出力2(お手入れ案内)を管理会社宛でどう扱うか(省略/転送前提
  文面)、「宛先:管理会社」等のメモ末尾表記の具体的なパース方法(表記ゆれの許容範囲)は、
  btob-management-company-report-variant-design.md記載のとおり引き続き次回以降の課題として
  残る。承認不要な設計文書作成・スキーマ改訂・コード実装・テスト追加のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記
  なし。
- フェーズ218(2026-09-14 16:00 UTC): フェーズ217・btob-management-company-report-variant-
  design.mdが次回以降の課題として残していた2点に対応した。(1)出力2(お手入れ案内)を管理
  会社宛でどう扱うかは、省略せず入居者向けと同一内容のまま生成する方針で確定した(出力2の
  内容はそもそも入居者本人が実施する行為への案内であり、管理会社が入居者へ転送・同封する
  運用と自然に整合するため、省略すると入居者側の有用な情報が失われるデメリットの方が大きい
  こと、宛先別に翻案しようとすると入力メモに無い判断を追加するリスクが生じる一方で得られる
  価値は限定的〈出力1と異なり事務的な文体である必要性が薄い〉ことを理由とする)。このため
  schema/output.schema.jsonのcare_guideにrecipient相当のフィールドを追加する必要は無いと
  判断した。(2)「宛先:管理会社」等のメモ末尾表記の具体的なパース方法(表記ゆれの許容範囲)は、
  course-set-pasha・line-reservation-ai等の既存venture群と同じくコード側の文字列パースでは
  なくLLMの解釈に委ねる設計を踏襲し、llm-system-prompt-draft.md厳守事項9に`management_
  company`と判定すべき具体的な表記例(全角/半角コロン、「管理会社宛」「管理会社宛て」等の
  「宛」表記)と、対象が一意に定まらない曖昧な表記や宛先の明示が無い場合は安全側のデフォルト
  `tenant`として扱う旨(厳守事項1・2と同じ「推測で補わない」原則の踏襲)を追記した。
  btob-management-company-report-variant-design.md「未反映の実装項目」・llm-system-prompt-
  draft.md「次の課題」双方に解消済みの記録を追記し、schema/output.schema.jsonのcare_guide
  周辺の説明文にも今回の設計判断(recipientフィールド不要)を追記した。いずれもコード変更は
  無く、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(491件)・
  `python3 schema/validate_test_cases.py`(17件)を実行し、いずれも変更前と同じ結果でパス
  することを確認した。承認不要な設計文書・システムプロンプト草案・スキーマ説明文の更新の
  みで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。表記ゆれ吸収の実際の判定精度は実LLM接続後(オーナー
  承認待ち)の検証課題として残る。次回は他venture・アイデア領域の前進、または実LLM接続後の
  検証課題の棚卸しを優先候補とする。
- フェーズ219(2026-09-14 20:00 UTC): market-research.md・btob-management-company-report-
  variant-design.md(フェーズ214〜218)で需要の存在自体は裏付けられていたが料金設計が
  未着手のまま残っていた管理会社向け(recipient=management_company)のBtoB一括契約プラン
  について、pricing-plan.mdに仮設計を追加した。個人向けプラン(「1メモ送信=1回」課金)とは
  分け、管理会社の予算感に合わせた「戸(物件)」単位の課金案(管理会社ライト: 月9,800円・
  20戸まで、管理会社スタンダード: 月24,800円・60戸まで、いずれも超過分は従量課金)を
  月間退去精算戸数の概算(管理戸数×年間退去率20%÷12ヶ月)から仮置きした。施工業者向け
  個人プランとの二重課金を避けるため、施工業者が個人向けプランで契約し出力を管理会社へ
  転送するか、管理会社自身が管理会社向けプランで契約し提携業者からのメモ入力を受け付ける
  かのいずれか排他的な契約形態を想定する旨も明記した。課金単位(戸数か生成回数か)・単価
  水準はいずれも未検証であり、実際の管理会社へのヒアリング(2026-08-23 04:00 UTC付で
  pending-approval.mdに記録済みの承認待ち事項)なしには確定できない旨を「未検証」として
  明記した。コード変更は無く、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(491件)・`python3 schema/validate_test_cases.py`(17件)を実行し、
  いずれも変更前と同じ結果でパスすることを確認した。承認不要な料金設計ドキュメントの追加
  のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または本プラン案の
  管理会社ヒアリング後の見直しを優先候補とする。
- フェーズ220(2026-09-15 00:00 UTC): market-research.mdの未検証事項(3)「一括契約」
  「まとめて複数戸を定期契約」の具体的な契約形態・単価水準について、WebSearch「エアコン
  クリーニング 管理会社 複数戸 一括契約 年間契約 単価」「賃貸 退去 エアコンクリーニング
  管理会社 提携業者 契約 料金表 複数台」で追加調査した。本サービス(下書き生成)自体の
  複数戸一括契約事例は今回も確認できなかったが、隣接領域(エアコンクリーニング施工そのもの)
  では複数台同時依頼時に2台目以降が1,000〜3,000円程度割引される料金体系が一般的という
  記述を複数の情報源で確認し、「まとまった台数・戸数ほど1件あたり単価が下がる」という
  業界慣行がpricing-plan.mdの管理会社向けプラン階層(ライト300円/戸→スタンダード250円/戸)
  の方向性と整合することをmarket-research.mdに追記した。ただし下書き生成サービス自体の
  単価水準を裏付けるものではなく傍証に留まるため、単価水準の確定には引き続き実際の管理
  会社・独立系業者へのヒアリング(オーナー承認待ち)が必要という結論に変更は無い。コード
  変更は無く、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (491件)・`python3 schema/validate_test_cases.py`(17件)を実行し、いずれも変更前と
  同じ結果でパスすることを確認した。承認不要な市場調査ドキュメントの追記のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないためpending-
  approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または本調査で得られない
  管理会社側の生の単価感を実ヒアリング(承認待ち)に委ねる旨の整理を優先候補とする。
- フェーズ221(2026-09-15 02:00 UTC): kura-pashaがフェーズ119(2026-09-14 07:00 UTC)で
  指摘していたcross-venture parityの抜け(course-set-pashaが2026-09-14 22:00 UTCの
  フェーズ215で確認したクレジットカード継続課金手数料の改訂「基本料率3.6%+Stripe
  Billing追加手数料0.7%〈2024年に0.5%から引き上げ〉=合計約4.3%」が、kura-pasha・
  line-reservation-aiには順次反映済みだった一方、本venture固有のsubscription-billing-
  cost-estimate.md・unit-economics-estimate.mdだけが2026-08-24時点の独自調査結果
  「基本料率3.6%+Billing追加手数料0.5%=合計約4.1%」のまま未反映で残っていたギャップ)を
  解消した。subscription-billing-cost-estimate.mdに新セクション「決済手数料4.3%への
  改訂」を追加し、旧4.1%仮定との差異(Billing追加手数料が2024年に0.5%→0.7%へ再改定
  されていた点)を明記したうえで、固定月額分・超過課金分の決済手数料試算表を4.3%仮定に
  更新した(スモール約128円/スタンダード約257円/繁忙期対応約386円、超過単価は約2.6円/
  2.2円/1.7円)。unit-economics-estimate.mdの前提・1業者あたり月次粗利試算表(粗利率
  84.8〜87.1%→84.1〜86.4%〈キャッシュなし〉、91.6〜92.5%→90.9〜91.8%〈キャッシュ
  利用時〉)、季節変動を織り込んだ年間シミュレーション表(年間平均粗利率86.3〜88.5%→
  85.6〜87.8%)、course-set-pashaとの比較記述をいずれも4.3%仮定で再計算・更新した
  (更新前の値は各節に参考として残した)。これで4venture全てで決済手数料仮定が4.3%に
  統一された。コード変更は無く、回帰確認としてprototype全491件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証17件(`python3 schema/validate_
  test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント内の
  試算値更新のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。Stripe公式ドキュメントでの一次情報最終確認は
  4venture共通で引き続き契約時の課題として残る。
- 最終更新: 2026-09-15 02:00 UTC(フェーズ221: クレジットカード継続課金手数料の仮定を
  4.1%から4.3%に改訂し、他3venture〈course-set-pasha・kura-pasha・line-reservation-ai〉
  と統一。subscription-billing-cost-estimate.md・unit-economics-estimate.mdの試算表を
  再計算。コード変更は無し)
- フェーズ222(2026-09-15 06:00 UTC): course-set-pasha/support-cost-estimate.md
  (フェーズ216)が「残課題」に残していたcross-venture展開(他venture固有の顧客対応特性に
  合わせた人的サポートコスト試算)の第一弾として、本venture固有のsupport-cost-
  estimate.mdを新規作成した。course-set-pashaとの違い(月間利用回数が一桁多い40〜150回/月、
  繁忙期・閑散期の季節変動、管理会社向けBtoBプランの存在)を踏まえ、問い合わせ頻度が
  利用回数に比例して増えるという仮定のもとオンボーディング20〜35分/件・継続対応月10〜50分/
  件と試算した。2ヶ月目以降の月次対応コストは1,250円相当(course-set-pashaの500円の
  2倍以上)、運営者1人あたりの対応可能顧客数の目安は約48顧客(course-set-pashaの約120顧客
  より少ない)とした。unit-economics-estimate.md「残課題(新規)」に参照・要旨を追記した。
  現金支出コストではなく機会費用のため既存の粗利率試算自体は変更していない。コード変更は
  無く、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (491件)・`python3 schema/validate_test_cases.py`(17件)いずれもパス(変更前と同じ結果)
  を確認した。承認不要なドキュメント新規作成・記載追記のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回はkura-pasha・line-reservation-aiへの同種展開、または他venture・アイデア領域の
  前進を優先候補とする。
- 最終更新: 2026-09-15 06:00 UTC(フェーズ222: course-set-pashaのsupport-cost-
  estimate.mdのcross-venture展開として、本venture固有の人的サポートコスト試算を新規
  作成。unit-economics-estimate.mdの残課題に参照を追記。コード変更は無し)
- フェーズ223(2026-09-15 12:00 UTC): support-cost-estimate.md(フェーズ222)「残課題」が
  「残る2venture(kura-pasha・line-reservation-ai)への横展開は次回以降の課題として残る」と
  記載したままだったが、実際にはkura-pasha(フェーズ121、2026-09-15 07:00 UTC)・
  line-reservation-ai(フェーズ続き230、2026-09-15 08:00 UTC)の両方で既に対応済みであり、
  さらにkura-pashaフェーズ123(2026-09-15 11:00 UTC)で4venture横断比較を行う
  cross-venture-support-cost-comparison.mdが新規作成済みだった記載漏れ(course-set-pasha
  フェーズ217・kura-pashaフェーズ122等と同種のパターン)を発見・訂正した。同ドキュメントの
  結論(line-reservation-aiがサポート負荷軽減策の検討を最優先すべき候補、本venture
  〈対応可能上限約48顧客〉が次点の候補)への参照を追記した。数値・結論自体に誤りは
  無かった。コード変更は無く、回帰確認としてprototype全491件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証17件(`python3 schema/validate_
  test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント記載
  漏れの訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。次回は本venture・他venture共通でサポート
  負荷軽減策(FAQ整備等)の具体的検討、または他venture・アイデア領域の前進を優先候補と
  する。
- 最終更新: 2026-09-15 12:00 UTC(フェーズ223: support-cost-estimate.mdの残課題に
  残っていた「他venture展開は次回以降の課題」という記載漏れを、kura-pasha・
  line-reservation-aiでの対応済み実績〈フェーズ121・続き230〉とcross-venture-support-
  cost-comparison.md〈kura-pashaフェーズ123〉を踏まえて訂正。コード変更は無し)
- フェーズ224(2026-09-15 22:00 UTC): フェーズ223が優先候補として挙げていた「サポート
  負荷軽減策(FAQ整備等)の具体的検討」に対応し、course-set-pasha・line-reservation-aiに
  既にある契約者向けセルフサービスFAQ(owner-operation-self-service-faq.md)の本venture版を
  新規作成した。本ventureの構造(施工業者本人または管理会社が契約者となるBtoC/BtoB併存、
  来店客に相当する層が存在しない点はcourse-set-pashaと同型)を踏まえ、既存設計文書
  (pricing-plan.md・subscription-cancellation-flow-design.md・trial-end-notification-
  design.md・limit-approaching-notification-design.md・multi-technician-shared-usage-
  design.md・unfollow-billing-faq.md・blocked-but-billing-owner-notification-design.md・
  llm-system-prompt-draft.md厳守事項9)を参照根拠に7項目(プラン変更・トライアル条件・
  解約/再開・繁忙期対応プランの複数職人共有・生成回数上限超過時の従量課金・管理会社向け
  プランとの使い分け・生成結果の精度調整)を整理した。他3ventureには無い本venture固有の
  項目として、Q6(管理会社向けプランと個人向けプランの使い分け)を追加した。コード変更は
  無く、回帰確認としてprototype全491件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証17件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要なドキュメント新規作成のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。本FAQへの導線実装(line-reservation-aiのowner-faq-routing-design.mdと同種の
  コマンド方式)、および残る1venture(kura-pasha)への横展開要否の確認を次回以降の課題として
  残す。
- 最終更新: 2026-09-15 22:00 UTC(フェーズ224: 契約者向けセルフサービスFAQ
  〈owner-operation-self-service-faq.md〉を新規作成し、course-set-pasha・
  line-reservation-aiとの横展開を完了。BtoB管理会社プランとの使い分け項目〈Q6〉は
  本venture固有。コード変更は無し)
- フェーズ225(2026-09-15 23:00 UTC): フェーズ224が残課題として挙げていた「本FAQへの
  導線実装」に対応し、course-set-pasha(フェーズ219)・line-reservation-ai(フェーズ続き
  233)・kura-pasha(フェーズ126)に続く4venture目・最後の横展開として、契約者が
  トークルームで「FAQ」→「Q1」〜「Q7」を送信するとその場で内容を返信するコマンド方式を
  設計・実装した(owner-faq-routing-design.md新規作成)。本ventureには来店客に相当する
  層がおらず送信者は常に契約者本人であるため、course-set-pashaと同じくowner_user_idでの
  絞り込みは不要とした。本venture固有としてQ7(他3ventureはQ6まで)まであり、Q6の
  管理会社向けプランとの使い分け項目も含めて7項目をカバーする。FAQコマンド判定は
  `_is_generation_paused()`・`_is_payment_suspended()`より先に行う設計とした(Q2・Q3の
  内容が一時停止・制限モード中の契約者にこそ有用である点、副作用を持たないコマンドで
  ある点は他3ventureと同じ判断根拠)。prototype/owner_faq_router.py新規実装、
  cloud_function_webhook.pyのprocess_memo_event()冒頭(`_is_generation_paused()`判定
  より前)への配線、テスト追加(test_owner_faq_router.py新規18件・
  test_cloud_function_webhook.pyに6件)を行い、回帰確認としてventure全体509件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証17件
  (`python3 schema/validate_test_cases.py`)いずれもパスを確認した。これで4venture
  全てにオーナー・契約者向けセルフサービスFAQのコマンド方式導線実装が完了した。承認不要な
  ドキュメント新規作成・コード実装のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回以降は実運用データ
  取得後の効果検証、またはオンボーディング完了メッセージ等へのFAQ周知文言の追加を候補と
  する。
- 最終更新: 2026-09-15 23:00 UTC(フェーズ225: 本FAQへの導線実装〈owner-faq-routing-
  design.md、コマンド方式、Q1〜Q7〉を行い、4venture全ての横展開を完了)
- フェーズ226(2026-09-17 09:00 UTC): フェーズ225・owner-faq-routing-design.md 5節が
  残課題として挙げていた「『FAQ』という単語自体を契約者が思いつかない可能性があり、
  コマンドの存在をどう周知するか」に対応した。全業者が生涯に一度は必ず受け取る
  唯一確実な導線であるSELF_CHECK_NOTICE_TEXT(初回生成時セルフチェック案内、
  first-generation-self-check-design.md)の末尾に「料金プランの変更・解約方法などよくある
  ご質問は、トークルームで「FAQ」と送信するといつでもご確認いただけます。」を追記した。
  既存の確認依頼部分の文言(分解洗浄の範囲・冷媒/電気系統の当否評価混入チェック等)は
  一切変更しておらず、completion_report・care_guideのbody自体にも触れないため、
  first-generation-self-check-design.md 2節の安全設計(依頼者への誤送信防止)は維持される。
  test_cloud_function_webhook.pyに`test_self_check_notice_mentions_faq_keyword`を新規
  追加(SELF_CHECK_NOTICE_TEXTが"FAQ"というトリガー文言を含み、それが
  `owner_faq_router.is_owner_faq_menu_trigger()`の判定するキーワードと一致することを検証)し、
  first-generation-self-check-design.md(6節新設)・owner-faq-routing-design.md(5節の該当
  残課題を解消済みへ更新)にも決定内容・見送った代替案(LINE公式アカウントの「あいさつ
  メッセージ」機能を使った友だち追加直後の周知、実LINE API接続後の検討課題として残す)を
  記録した。回帰確認としてventure全体510件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証17件(`python3 schema/validate_test_cases.py`)いずれもパスを
  確認した。承認不要なドキュメント更新・コード実装のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。次回は
  他3venture(course-set-pasha・kura-pasha・line-reservation-ai)の同種セルフチェック
  案内・初回案内文言への同じ追記の横展開、または実運用データ取得後の効果検証を優先候補と
  する。
- 最終更新: 2026-09-17 09:00 UTC(フェーズ226: 初回生成時セルフチェック案内
  〈SELF_CHECK_NOTICE_TEXT〉の末尾にFAQコマンドの周知文言を追記し、owner-faq-routing-
  design.md 5節の周知課題に対応)
- フェーズ227(2026-09-18 04:00 UTC): フェーズ226・owner-faq-routing-design.md 5節が
  「友だち追加直後〈初回生成より前〉の周知は実LINE API接続後の検討課題」として残していた
  記載を見直した。course-set-pasha・kura-pasha・line-reservation-aiが既に自身のfollow
  イベントウェルカムメッセージ(実LINE接続前から机上実装・テスト可能な固定テンプレート)に
  FAQ周知文言を追記済みであり、本ventureのformat_welcome_message()も同じ性質の関数である
  ことを確認し、同様に末尾へ「ご利用方法や料金プラン変更・解約などのご質問は、トークルームで
  「FAQ」と送信するといつでもご案内します。」を追記した。これで友だち追加直後〜初回生成
  完了までの間もFAQコマンドの存在を周知でき、4venture全ての横展開が完了した。
  test_welcome_message_mentions_faq_trigger_keywordを新規追加し、回帰確認として
  venture全体511件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証17件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した。
  承認不要なコード実装・ドキュメント更新のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-18 04:00 UTC(フェーズ227: followイベントのウェルカムメッセージ
  〈format_welcome_message()〉末尾にFAQコマンドの周知文言を追記し、4venture全ての
  横展開を完了)
- フェーズ228(2026-09-18 11:00 UTC): owner-operation-self-service-faq.md「次のステップ
  候補」に残っていた2件の記載が、その後の定例更新で既に解消済みだったことを確認し訂正
  した。(1)「本venture向けにもコマンド方式のFAQ導線を横展開できないか」という記載は、
  フェーズ225のowner-faq-routing-design.mdで実装済み(`prototype/owner_faq_router.py`・
  `cloud_function_webhook.py`の`is_owner_faq_menu_trigger()`分岐)であることを再確認した。
  (2)「残る1venture(kura-pasha)は同種FAQが未整備の模様、次回ファイル一覧を確認」という
  記載も、kura-pasha/prototype/owner_faq_router.py(フェーズ126、line-reservation-aiの
  フェーズ続き233と同設計)で既に実装済みであることをファイル確認で裏付けた。これで
  4venture全てにオーナー向けセルフサービスFAQのコマンド方式導線実装が完了している事実を
  ドキュメント側にも反映した。コード変更は無く、回帰確認としてventure全体511件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証17件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要なドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は、4venture共通で
  未検証のまま残っている「実運用データ取得後のFAQ項目一致率・支援コスト削減効果の検証」
  (実LINE API接続後の課題)以外で、机上完結できる改善余地(他venture分含む)の洗い出しを
  優先候補とする。
- 最終更新: 2026-09-18 11:00 UTC(フェーズ228: owner-operation-self-service-faq.mdの
  「次のステップ候補」2件を解消済みへ訂正、4venture全てのFAQコマンド導線完了を確認)
- フェーズ229(2026-09-18 13:00 UTC): course-set-pashaフェーズ221で発見された「オーナー
  向けFAQコマンドのトリガー・項目コード判定(`is_owner_faq_menu_trigger()`・
  `match_owner_faq_item_code()`)が半角英数字の入力のみを想定しており、全角入力
  (『ＦＡＱ』『Ｑ１』)では一致しない」という想定漏れについて、line-reservation-ai
  フェーズ続き240・kura-pashaフェーズ131に続き、本venture分(最後の1件)の横展開を
  実施した。他3ventureと同一の`_normalize_command_text()`
  (`unicodedata.normalize("NFKC", text)`を`strip().upper()`の前段に追加)を新設し、
  `owner_faq_router.py`の`is_owner_faq_menu_trigger()`・`match_owner_faq_item_code()`
  から呼び出すよう変更した。`prototype/test_owner_faq_router.py`に全角入力
  (「ＦＡＱ」「ｆａｑ」「　ＦＡＱ　」「Ｑ１」「ｑ３」)のテストを2件追加し、
  owner-faq-routing-design.md 6節に記録した。回帰確認としてventure全体513件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、511件→513件)・
  schema検証17件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した。
  これで4venture全てにNFKC正規化によるFAQコマンドの全角入力対応が完了した。承認不要な
  コード実装・ドキュメント更新のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は、4venture共通で
  未検証のまま残っている「実運用データ取得後のFAQ項目一致率・支援コスト削減効果の検証」
  以外で、机上完結できる改善余地(他venture分含む)の洗い出しを優先候補とする。
- 最終更新: 2026-09-18 13:00 UTC(フェーズ229: オーナー向けFAQコマンドのトリガー・項目
  コード判定に全角入力対応〈NFKC正規化〉を追加。course-set-pashaフェーズ221の
  cross-venture横展開、4venture全ての横展開完了。テスト2件新規追加、venture全体513件・
  schema検証17件いずれもパス)
- フェーズ230(2026-09-18 17:00 UTC): FAQコマンド関連の4venture横展開が完了し、
  llm-system-prompt-draft.md「次の課題」に残っていた次の候補(机上完結できる改善余地の
  洗い出し)に対応した。(1)厳守事項6a(解約意図検知)の既知の限界として記録されていた
  「(iii)繁忙期の施工件数の多さを愚痴る発言との混同防止」について、具体的な入力メモ
  (「今月は依頼が多すぎて全然回らない」+実際の分解洗浄内容)と期待出力
  (status=generated、subscription_procedure_noticeはNoneのまま)の組み合わせを
  schema/validate_test_cases.pyにG8_busy_season_grumble_not_cancellationとして新規
  追加した。(2)output-samples-validation.mdの一覧表・結果セクションが、フェーズ217
  (2026-09-14 15:00 UTC)で追加されたG7_management_company_recipientとNEG2の反映漏れ
  (schema/validate_test_cases.py側には存在するがドキュメント側の一覧表・パス件数
  〈15件のまま〉が更新されていなかった、他venture・過去フェーズでも繰り返し発生している
  同種の記載漏れパターン)を発見し、G7・NEG2の行と最新のパス件数(18件)を反映した。
  schema検証18件(17件→18件、`python3 schema/validate_test_cases.py`)・venture全体513件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前と同じ結果)いずれも
  パスを確認した。承認不要なドキュメント新規サンプル追加・記載漏れ訂正のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。実LLMが繁忙期の愚痴を実際に解約意図と誤検知しないか
  の検証は、他の6a/6b境界確認と同様に実LLM接続後(オーナー承認待ち)の課題として残る。
- 最終更新: 2026-09-18 17:00 UTC(フェーズ230: 厳守事項6a境界〈繁忙期の愚痴と解約意図の
  混同防止〉の具体サンプルG8を追加、output-samples-validation.mdのG7・NEG2反映漏れを
  訂正。schema検証18件・venture全体513件いずれもパス)
- フェーズ231(2026-09-19 01:00 UTC): llm-system-prompt-draft.md「次の課題」が厳守事項6b
  (2026-09-12新設、有料プラン開始意図検知)の既知の限界として残していた(iii)雑談と(iv)
  判断不能の切り分けについて、フェーズ230でG8として固定した6a(iii)側と対になる6b(iii)側の
  具体例が未着手のままだったことに気付き、schema/validate_test_cases.pyに
  G9_busy_grumble_not_checkout_intentとして新規追加した。入力メモ想定:「今月は忙しくて
  プラン変更とか考える余裕がない」+実際の分解洗浄内容。「プラン変更」の語を含むが申し込み・
  開始意図には触れない雑談の域を出ない表現であるため、status=generatedとして通常どおり
  作業完了報告・お手入れ案内を生成し、checkout_noticeはNoneのままとするのが期待動作。
  output-samples-validation.mdの一覧表・件数(18件→19件)を更新した。schema検証19件
  (18件→19件、`python3 schema/validate_test_cases.py`)・venture全体513件(コード変更は
  無く回帰確認、`python3 -m unittest discover -s prototype -p "test_*.py"`)いずれもパス
  を確認した。承認不要なドキュメント・サンプル追加のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。実LLMが
  6b(iii)の繁忙の愚痴を実際に有料プラン開始意図と誤検知しないかの検証は、6a側と同様に
  実LLM接続後(オーナー承認待ち)の課題として残る。
- 最終更新: 2026-09-19 01:00 UTC(フェーズ231: 厳守事項6b境界〈繁忙の愚痴と有料プラン
  開始意図の混同防止〉の具体サンプルG9を追加、G8〈6a版〉と対になる6b版の境界例を固定。
  schema検証19件・venture全体513件いずれもパス)
- フェーズ232(2026-09-19 07:00 UTC): course-set-pashaフェーズ223(2026-09-19 03:00 UTC)で
  発見・修正された「owner_faq_router.pyのFAQトリガー判定には全角入力(NFKC正規化)対応
  済みだが、同venture内の連携コード解決関数`resolve_linking_code()`には未反映だった」と
  いう横展開漏れが、本venture(aircon-pasha)にも同型で存在することを発見し、
  `prototype/user_id_linking.py`の`resolve_linking_code()`に同じ対応を横展開した。
  user-account-linking-design.md 3節記載のとおり本venture固有の連携コードもLINE友だち
  追加後の最初のトークでスマートフォンから手入力される前提であり、IME全角入力のリスクを
  同様に抱えるため。`unicodedata.normalize("NFKC", text)`を`strip().upper()`の前段に
  追加し、`test_user_id_linking.py`に全角入力(「ＡＢ１２ＣＤ」「　ａｂ１２ｃｄ　」)を
  受理するテストを2件追加した。あわせて他venture分も確認し、course-set-pashaは既に対応
  済みだがkura-pasha/prototype/workshop_linking.pyの`resolve_linking_code()`・
  `resolve_invite_code()`の2箇所が未対応のまま残っていること(line-reservation-aiは
  LIFF方式のため本パターン非該当)を確認し、user-account-linking-design.md「未検証・
  残課題」に次回以降の横展開候補として記録した。テスト2件追加、venture全体515件
  (513件→515件)・schema検証19件いずれもパス。承認不要なコード修正・テスト追加・
  ドキュメント更新のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回
  発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-19 07:00 UTC(フェーズ232: 連携コード解決関数`resolve_linking_code()`
  に全角入力〈NFKC正規化〉対応を横展開。course-set-pashaフェーズ223の同型バグ修正を受けた
  対応。kura-pashaに未対応の同種バグ2箇所が残っていることも確認・記録。テスト2件追加、
  venture全体515件・schema検証19件いずれもパス)
- フェーズ233(2026-09-19 11:00 UTC定例更新): course-set-pashaフェーズ225で発見・解消
  されたcross-venture parityのギャップ(subscription_procedure_notice.includes_portal_link
  不一致を検出するネガティブテストの欠如)が本ventureにも同型で存在することを確認し、
  NEGATIVE_CASE_PORTAL_LINK_MISMATCHをNEG3として新規追加した(本ventureはNEG1・NEG2が
  既存のため3件目)。output-samples-validation.mdの件数表記(19件→20件)も更新した。判定
  ロジック自体に変更は無く、既存ロジックが違反を検出できることを固定するテストの追加のみ。
  schema検証20件(19件→20件)・venture全体515件いずれもパス。承認不要なテストフィクスチャ
  追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。本README.mdへの反映が漏れていたため、次フェーズの
  棚卸し(フェーズ234)で発見・追記した。
- 最終更新: 2026-09-19 11:00 UTC(フェーズ233: cross-venture parityのギャップ
  〈includes_portal_link不一致検出ネガティブテストの欠如〉を解消しNEG3を新規追加。
  schema検証20件・venture全体515件いずれもパス。本README.mdへの反映漏れをフェーズ234で
  事後追記)
- フェーズ234(2026-09-19 15:00 UTC定例更新): README.mdの棚卸し中にフェーズ233の記載漏れ
  (上記)を発見・訂正した。あわせて、course-set-pashaフェーズ226がNEG3
  (NEGATIVE_CASE_EMPTY_HISTORY_ROWS、history_rows空配列禁止ルールの検証)追加時に残した
  「次回はaircon-pasha・line-reservation-ai・kura-pashaへの同種横展開(未確認)」を棚卸し
  した。本venture(aircon-pasha)はcourse-set-pashaと同じ`generated_fields = [...,
  "history_rows"]`構造・同じ「status=generatedのとき空配列は不可」判定を持つため同型の
  ギャップが存在することを確認し、NEGATIVE_CASE_EMPTY_HISTORY_ROWSをNEG4として新規追加
  した(本ventureはNEG1・NEG2・NEG3が既存のため4件目)。なお本venture(訪問時の分解洗浄
  実績)にはcourse-set-pashaのunchanged_areasに相当する「変更なし」を表す代替フィールドが
  存在しないため、フィクスチャは「1回の訪問で0台」という業務上あり得ない状態を想定した。
  一方line-reservation-ai・kura-pashaはそもそもhistory_rows相当のフィールド・空配列禁止
  ルールを持たないスキーマ構造であることを確認し、両venture向けの横展開は対象外と判断した
  (line-reservation-aiはgenerated_fields相当の必須フィールドに配列型が無く、kura-pashaは
  generated_fields = ["order_summary", "delivery_notice", "care_notice"]でリスト型の
  フィールド自体が存在しない)。output-samples-validation.mdの件数表記(20件→21件)も
  更新した。判定ロジック自体に変更は無く、既存ロジックが違反を検出できることを固定する
  テストの追加のみ。schema検証21件(20件→21件)・venture全体515件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)いずれもパス(変更前と
  同じ結果)を確認した。承認不要なテストフィクスチャ追加・ドキュメント記載訂正のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- 最終更新: 2026-09-19 15:00 UTC(フェーズ234: README.mdのフェーズ233記載漏れを訂正。
  course-set-pashaフェーズ226のNEG3〈history_rows空配列禁止〉横展開検討を棚卸しし、本
  ventureに同型のギャップがあることを確認しNEG4として新規追加。line-reservation-ai・
  kura-pashaはスキーマ構造上そもそも対象外であることも確認・記録。schema検証21件
  〈20件→21件〉・venture全体515件いずれもパス)
- フェーズ235(2026-09-19 22:00 UTC定例更新): user-account-linking-design.mdフェーズ232の
  棚卸しを行い、「kura-pasha側の横展開は次回以降の課題として残す」と記載したまま解消状況が
  未反映だった記載漏れを発見した。kura-pasha/prototype/workshop_linking.pyを確認したところ、
  既にkura-pashaフェーズ137(2026-09-19 08:00 UTC、コミットc33adbd)で
  `resolve_linking_code()`・`resolve_invite_code()`の両方に
  `unicodedata.normalize("NFKC", code)`が横展開済み(テスト2件追加、schema検証32件いずれも
  パス)であることを確認し、user-account-linking-design.mdに解消済みとして事後訂正した。
  本venture(aircon-pasha)自体のコード変更は無く、回帰確認としてventure全体515件・
  schema検証21件いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント記載
  訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-19 22:00 UTC(フェーズ235: user-account-linking-design.mdフェーズ232の
  「kura-pasha側の横展開は次回以降の課題」記載について、実際にはkura-pashaフェーズ137
  〈08:00 UTC〉で解消済みだったことを確認し事後訂正。本venture自体のコード変更は無く、
  venture全体515件・schema検証21件いずれもパス)
- フェーズ236(2026-09-20 01:00 UTC定例更新): first-generation-self-check-design.md
  フェーズ226が残していた「他3venture(course-set-pasha・kura-pasha・line-reservation-ai)
  の同種セルフチェック案内・初回案内文言への同じ追記の要否は、各ventureの担当フェーズで
  横展開を検討する」という残課題の棚卸しを行った。各venture側を確認したところ、
  course-set-pasha(`format_welcome_message()`末尾、2026-09-17 19:00 UTCコミットd040375)・
  kura-pasha(`format_follow_welcome_message()`末尾、2026-09-17 20:00 UTC)・
  line-reservation-ai(オンボーディング完了メッセージ末尾、フェーズ続き234)のいずれも
  既に同種の周知文言(「FAQ」と送信すると案内する旨)を追記済みであり、
  course-set-pasha/owner-faq-routing-design.md 5節にも「2026-09-18時点で4venture全ての
  周知対応が完了している」と記録済みであることを確認した。本venture自身もフェーズ226で
  対応済みのため、4venture全ての周知対応は2026-09-18時点で完了していると判断し、
  first-generation-self-check-design.mdの残課題を解消済みとして訂正した。コード変更は
  無く、回帰確認としてventure全体515件・schema検証21件いずれもパス(変更前と同じ結果)を
  確認した。承認不要なドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-20 01:00 UTC(フェーズ236: first-generation-self-check-design.mdの
  残課題「他3ventureへの同種周知文言の横展開要否」を棚卸しし、4venture全てで2026-09-18
  時点までに周知対応が完了済みであることを確認、残課題を解消済みへ訂正。コード変更は
  無くventure全体515件・schema検証21件いずれもパス)
- フェーズ237(2026-09-20 05:00 UTC定例更新): legal-notices-draft.mdが「決済代行サービスの
  選定は本ventureでは未着手」と記載していたが、checkout-initiation-flow-design.md(Stripe
  Checkout Session方式)・subscription-billing-cost-estimate.md(Stripe Billing想定の手数料
  4.3%試算)・deployment-runbook.mdの各設計・試算がいずれもStripeを前提として一貫して
  組み立てられていることを確認し、技術設計上の決済代行事業者の選定は事実上Stripe
  (Checkout/Billing)で確定済みであると判断して該当3箇所(前提・未確定事項/表の支払方法欄/
  加盟店契約の前提条件の注記)を訂正した。実際にStripeアカウントを開設し加盟店契約を
  締結する作業自体は「アカウント作成」に該当しオーナー承認待ちのまま未着手である点は
  変更していない。コード変更は無く、回帰確認としてventure全体515件・schema検証21件
  いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント記載訂正のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- 最終更新: 2026-09-20 05:00 UTC(フェーズ237: legal-notices-draft.mdの「決済代行サービスの
  選定は未着手」という記載を、venture内の既存設計(checkout-initiation-flow-design.md・
  subscription-billing-cost-estimate.md・deployment-runbook.md)がいずれもStripe前提である
  ことを根拠に訂正。技術設計上の選定はStripeで確定済み、実際のアカウント開設・契約のみ
  オーナー承認待ちと整理。コード変更は無くventure全体515件・schema検証21件いずれもパス)
- フェーズ238(2026-09-20 08:00 UTC定例更新): course-set-pashaフェーズ230(2026-09-20
  06:00 UTC)が横展開候補に挙げていた、決済代行サービス側の都度課金(従量課金)対応可否の
  調査結果を本ventureへ反映した。pricing-plan.mdの「未検証の仮説」節に、繁忙期対応プラン・
  管理会社向けプランの従量課金設計を前提とする限りStripe BillingのMeters機能により技術的に
  対応可能であることを確認済みである旨と、course-set-pasha/pricing-plan.mdへの参照を追記
  した。コード変更は無く、回帰確認としてventure全体515件・schema検証21件いずれもパス
  (変更前と同じ結果)を確認した。承認不要なドキュメント記載更新のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。次回は他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-20 08:00 UTC(フェーズ238: course-set-pashaが調査したStripe Billing
  Metersによる都度課金対応可否の結論をpricing-plan.mdの「未検証の仮説」に反映。コード変更は
  無く回帰確認のみ、venture全体515件・schema検証21件いずれもパス)
- フェーズ239(2026-09-20 17:00 UTC定例更新): 他venture(kura-pasha・line-reservation-ai)の
  直近前進を踏まえ、最後に前進させたのが08:00 UTCと最も手薄になっていた本ventureを今回選び、
  未整理の「次のステップ候補」棚卸しを行った。customer-interview-design.md(フェーズ7、
  2026-09-06作成)の「次のステップ候補」2点(選定基準の新規作成・ロングリスト作成、
  リハーサル台本作成)が、いずれも作成当時のまま未着手として残っていたのを発見したが、
  実際にはinterview-candidate-selection-criteria.md(フェーズ8)・candidate-longlist-draft.md
  (第1〜59弾)・candidate-readiness-summary.md(独立系5件・フランチャイズ加盟系3件の
  計8候補を一覧化、フェーズ106時点)・interview-rehearsal-script.md(全14問・想定13分の
  タイムテーブルを机上検証済み)としてすべて対応済みであることを確認した。実装(調査・
  文書作成)が先行し、本ファイル側の「次のステップ候補」記載の更新のみが取り残されていた
  cross-document parityの記載漏れだったと判断し、解消済みへ訂正した。実際の候補への初回
  コンタクトはpending-approval.md(2026-08-21 12:00 UTC記載)のオーナー承認待ちのままで
  変更なし。コード変更は無く、回帰確認としてventure全体515件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`、変更前と同数)・schema検証21件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認不要な
  ドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進を優先候補とする。
- 最終更新: 2026-09-20 17:00 UTC(フェーズ239: customer-interview-design.mdの「次の
  ステップ候補」2点〈選定基準・ロングリスト作成、リハーサル台本作成〉が、実際には
  interview-candidate-selection-criteria.md・candidate-longlist-draft.md・
  candidate-readiness-summary.md・interview-rehearsal-script.mdとしてすでに対応済み
  だった記載漏れを発見・訂正。コード変更は無く回帰確認のみ、venture全体515件・
  schema検証21件いずれもパス)
- フェーズ240(2026-09-20 20:00 UTC定例更新): schema/output.schema.jsonの`status`フィールド
  説明が「厳守事項6a(iii)・6b(iii)(雑談の域を出ない表現)はgenerated/out_of_scope/
  insufficient_inputのいずれかに帰着させる」と記載したまま、実際にどの値に帰着するかを
  固定するテストケースがCI1〜CI3・G8には存在しない(G8は繁忙期の愚痴という特定言い回しに
  限定した個別具体例であり、雑談に分解洗浄内容が一切含まれない一般形は未着手のまま)ことに
  気づいた。course-set-pashaのフェーズ209(厳守事項7a(iii)の同種ギャップをCI4・CI5として
  解消)と同じ検討をsubscription-intent-6a-iii-chitchat-status-mapping-review.mdとして新規
  作成し、厳守事項6a(iii)の帰着基準(分解洗浄内容を含まない雑談のみはinsufficient_input、
  分解洗浄内容も含む雑談はgeneratedに帰着)を確定した。llm-system-prompt-draft.md厳守事項
  6a(iii)本文・schema/output.schema.jsonの`status`説明にこの帰着基準を追記し、
  schema/validate_test_cases.pyにCI4_chitchat_no_work_content(insufficient_input)・
  CI5_chitchat_with_work_content(generated)を新規追加、output-samples-validation.mdの
  一覧表・件数記載を更新した(21件→23件)。厳守事項6b(iii)側(CO4・CO5相当)の同種対応は
  次回以降の課題として残す。回帰確認としてventure全体515件(`python3 -m unittest discover
  -s prototype -p "test_*.py"`、コード変更が無いため変更前と同数)・schema検証23件
  (`python3 schema/validate_test_cases.py`、21件→23件、既存ケースはいずれも新規ケース
  追加後も違反なくパス)を確認した。承認不要な設計文書作成・schema/テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- 最終更新: 2026-09-20 20:00 UTC(フェーズ240: 厳守事項6a(iii)〈雑談の域を出ない表現〉の
  status帰着先の一般形〈G8より広い、分解洗浄内容の有無だけで判定するケース〉が未確定
  だったギャップをsubscription-intent-6a-iii-chitchat-status-mapping-review.mdとして解消。
  CI4・CI5を追加。厳守事項6b(iii)側〈CO4・CO5相当〉は次回以降の課題。コード変更は無く
  回帰確認のみ、venture全体515件・schema検証23件いずれもパス)
- フェーズ241(2026-09-21 00:00 UTC定例更新): フェーズ240が「次回以降の課題」として残した
  厳守事項6b(iii)(有料プラン開始意図には触れない雑談・愚痴の域を出ない表現)側の一般形
  status帰着基準の確定に対応した。6a(iii)側と全く同じ判定構造(雑談部分以外に分解洗浄内容が
  含まれなければinsufficient_input、含まれれば雑談部分を無視してgeneratedに帰着)であることを
  確認し、course-set-pashaの7a(iii)→7b(iii)(CI4・CI5→CO4・CO5)と同じ順序を踏襲して
  checkout-intent-6b-iii-chitchat-status-mapping-review.mdを新規作成した。
  llm-system-prompt-draft.md厳守事項6b(iii)本文・schema/output.schema.jsonの`status`説明に
  帰着基準を追記し(これにより「6b(iii)側は次回以降の課題」という記載を解消)、
  schema/validate_test_cases.pyにCO4_chitchat_no_work_content(insufficient_input)・
  CO5_chitchat_with_work_content(generated)を新規追加、output-samples-validation.mdの
  一覧表・件数記載を更新した(23件→25件)。これにより厳守事項6a(iii)・6b(iii)双方の一般形の
  帰着先確定が完了した。回帰確認としてventure全体515件(`python3 -m unittest discover
  -s prototype -p "test_*.py"`、コード変更が無いため変更前と同数)・schema検証25件
  (`python3 schema/validate_test_cases.py`、23件→25件、既存ケースはいずれも新規ケース
  追加後も違反なくパス)を確認した。承認不要な設計文書作成・schema/テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 00:00 UTC(フェーズ241: 厳守事項6b(iii)〈雑談の域を出ない表現〉の
  status帰着先の一般形〈G9より広い、分解洗浄内容の有無だけで判定するケース〉が未確定
  だったギャップをcheckout-intent-6b-iii-chitchat-status-mapping-review.mdとして解消。
  CO4・CO5を追加。これにより6a(iii)・6b(iii)双方の一般形の帰着先確定が完了。コード変更は
  無く回帰確認のみ、venture全体515件・schema検証25件いずれもパス)
- フェーズ242(2026-09-21 05:00 UTC定例更新): 他venture(kura-pasha・course-set-pasha・
  line-reservation-ai)の直近前進を踏まえ、最後に前進させたのが00:00 UTCと最も手薄になって
  いた本ventureを今回選び、landing-page-copy-draft.mdの棚卸しを行った。pricing-plan.mdの
  「管理会社向け一括契約プラン」節・btob-management-company-report-variant-design.md
  (フェーズ216〜218)で設計済みのBtoBチャネル(管理会社が完了報告の受け取り先として直接
  契約する想定)が、本ドキュメントの料金・トライアル訴求セクション・FAQのいずれにも一切
  反映されておらず、個人事業主向けの案内しか読めない読み手(管理会社)が自社向けプランの
  存在に気づけないという記載漏れを発見した。kura-pashaフェーズ153の「プラン選択案内を
  FAQで補う」という考え方を本venture向けに翻案し、FAQに6問目(管理会社向けプランの案内)
  を追加して解消した。具体的な戸数・料金の内訳までは記載せず「お問い合わせください」に
  留めたのは、pricing-plan.md側の管理会社向けプラン自体がまだ未検証の仮設計段階であるため。
  コード変更は無く、回帰確認としてventure全体515件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`、変更前と同数)・schema検証25件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認不要な
  ドキュメント記載追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 05:00 UTC(フェーズ242: landing-page-copy-draft.mdが管理会社向け
  一括契約プラン(pricing-plan.md・btob-management-company-report-variant-design.md
  で設計済み)に一切触れていなかった記載漏れを発見し、FAQに6問目(管理会社向けプランの
  案内)を追加して解消。コード変更は無く回帰確認のみ、venture全体515件・schema検証25件
  いずれもパス)
- フェーズ244(2026-09-21 09:00 UTC定例更新): 他3venture(course-set-pasha・kura-pasha・
  line-reservation-ai)は既にsupport-cost-selfservice-reduction.mdを作成済みだったが、
  本ventureのみ未着手のまま残っていたcross-venture parityギャップを解消するため新規
  作成した。support-cost-estimate.md(フェーズ222)の試算工数のうち、既存のFAQ・案内
  資産(owner-operation-self-service-faq.md・onboarding-guide.md・owner-faq-routing-
  design.mdのコマンド配信導線)でどこまでセルフサービス化できるかを整理し、継続対応
  工数10〜50分/件→7〜35分程度(粗い試算、未検証)への圧縮余地を見積もった。あわせて、
  owner-operation-self-service-faq.md「未検証の仮説」節に「本FAQへの導線が未設計」という
  記載が残っていたが、同ドキュメント自身の「次のステップ候補」節では既にフェーズ225で
  導線実装済みと記載されており内部で矛盾していた記載漏れを発見し、取り消し線で訂正した。
  コード変更は無く、回帰確認としてventure全体515件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`、変更前と同数)・schema検証25件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認不要な
  ドキュメント新規作成・記載漏れ訂正のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 09:00 UTC(フェーズ244: 他3venture対比で本ventureのみ未着手
  だったsupport-cost-selfservice-reduction.mdを新規作成し、既存FAQ・コマンド配信導線
  資産の棚卸しから継続対応工数の削減余地(粗い試算)を整理。owner-operation-self-
  service-faq.mdの内部矛盾(導線未設計との記載漏れ)も訂正。コード変更は無く回帰確認
  のみ、venture全体515件・schema検証25件いずれもパス)
- フェーズ245(2026-09-21 13:00 UTC定例更新): onboarding-guide.md「次のステップ候補」を
  棚卸しした結果、2点のギャップを発見・解消した。(1)「ステップ3省略時のフォールバック
  設計」は実際にはfirst-generation-self-check-design.md(2026-08-22作成、README.md
  フェーズ136で実配線・テスト済み)により既に解消済みだったが、onboarding-guide.md側の
  「次のステップ候補」記載の更新が漏れていたcross-document parityの記載漏れであり、訂正
  した(実装内容自体に変更なし)。(2)「本ガイドの各ステップを想定顧客ヒアリングの設問に
  反映する」は未着手のままだったため、customer-interview-design.mdにQ15(オンボーディング
  のどのステップが不安・手間か、トライアル条件〈14日間 or 生成10回〉のどちらが先に到達
  しそうか、Q1の施工件数回答を踏まえて聞く設計)を新設して対応した(全15問→全16問)。
  合わせてinterview-rehearsal-script.mdのタイムテーブル(全14問→全15問、目標13分→
  13.5分)・オープニング台本・質問ごとの補足ト書き・実施前チェックリストを更新し、
  cross-document parityを維持した。コード変更は無く、回帰確認としてventure全体515件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前と同数)・schema検証
  25件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。
  承認不要なドキュメント記載訂正・設問追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 13:00 UTC(フェーズ245: onboarding-guide.md「次のステップ候補」の
  棚卸しで、フォールバック設計は既に解消済みだった記載漏れを訂正し、想定顧客ヒアリングへの
  反映(customer-interview-design.md Q15新設・interview-rehearsal-script.md更新)を新規に
  実施。コード変更は無く回帰確認のみ、venture全体515件・schema検証25件いずれもパス)
- フェーズ246(2026-09-21 17:00 UTC定例更新): sns-blog-example-observation.md(フェーズ6、
  2026-08-09作成)の「未検証事項(次回以降の課題)」に残っていた2点の記載漏れを棚卸しで
  発見・訂正した。(1)目安の粒度分岐(1〜2年に1回/年1回/年2回)をデフォルト値として
  どこまで採用するかは「未確定」と記載されていたが、実際には2026-09-13 19:00 UTCに
  output-samples-validation.mdのG5_estimate_high_usage_annual・
  G6_estimate_pet_smoking_semiannual追加時に、単純化せず3パターン全て維持する方針で
  確定済みだった。(2)目安を使ったか否かを表す検証用フィールドの要否は「未検討」と
  記載されていたが、実際には本ファイル作成(フェーズ6)より前のフェーズ3
  (2026-08-09 15:00 UTC)時点で既にschema/output.schema.jsonに
  `care_guide.next_recommended_date_is_estimate`として追加済みで、フェーズ4の
  schema/validate_test_cases.pyでも整合性検証まで実装済みだった。いずれも実装内容自体
  への変更は無く、本ファイルの記載を取り消し線+実際の解消経緯の追記で訂正した。コード
  変更は無く、回帰確認としてventure全体515件(`python3 -m unittest discover -s prototype
  -p "test_*.py"`、変更前と同数)・schema検証25件(`python3 schema/validate_test_cases.py`、
  変更前と同じ結果)いずれもパスを確認した。承認不要なドキュメント記載訂正のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 17:00 UTC(フェーズ246: sns-blog-example-observation.mdの
  「未検証事項」2点が、実際にはより早い他フェーズ(フェーズ3・フェーズ相当2026-09-13)で
  既に解消済みだった記載漏れを発見・訂正。コード変更は無く回帰確認のみ、venture全体515件・
  schema検証25件いずれもパス)
- フェーズ247(2026-09-21 22:00 UTC定例更新): 他3venture(course-set-pasha・kura-pasha・
  line-reservation-ai)が本日中に前進していた一方、本ventureは17:00 UTC(フェーズ246)を
  最後に最も手薄になっていたため今回選び、onboarding-guide.mdステップ1・2の記載を実際の
  設計・実装と突き合わせて棚卸しした。ステップ2「LINE公式アカウント開設・チャネルアクセス
  トークン取得を踏襲する」という記載が、フェーズ106以前(連携コード方式確定前)の初期記述の
  まま残っており、フェーズ107(user-account-linking-design.md)で確定した「業者は公式
  アカウントを友だち追加するだけでよく、独自のMessaging APIチャネル開設・チャネルアクセス
  トークン取得は不要」という実際の設計(共有の単一公式アカウント+連携コード方式、
  course-set-pasha・kura-pashaと同じ)と食い違ったまま4フェーズ以上未修正だった記載漏れを
  発見した。line-reservation-aiは「店舗ごとに1つLINE公式アカウントを発行する」前提
  (store-id-resolution-and-owner-identity-design.md)のため本venture向けにそのまま踏襲した
  記述が実態に合わなくなっていたと判断し、ステップ1(サンクスページでの連携コード表示の
  明記)・ステップ2(友だち追加+連携コード送信のみでよい旨への書き換え、line-reservation-ai
  との違いの明記)・「次のステップ候補」(スクリーンショット対象がLINE Developersコンソール
  操作ではなく友だち追加画面である旨への訂正)を修正した。実装(prototype/
  user_id_linking.py・cloud_function_webhook.py)自体はフェーズ107〜113で既に連携コード方式
  で作られておりコード変更は無く、回帰確認としてventure全体515件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`、変更前と同数)・schema検証25件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認不要な
  ドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 22:00 UTC(フェーズ247: onboarding-guide.mdステップ2が、フェーズ107で
  確定した「共有公式アカウント+連携コード方式」より前の初期記述〈業者が自らLINE公式
  アカウント・チャネルアクセストークンを取得する〉のまま4フェーズ以上未修正だった記載漏れを
  発見・訂正。ステップ1〈連携コード表示の明記〉・次のステップ候補〈スクリーンショット対象の
  訂正〉も合わせて修正。実装内容自体に変更は無く回帰確認のみ、venture全体515件・
  schema検証25件いずれもパス)
- フェーズ248(2026-09-22 02:00 UTC定例更新): support-cost-selfservice-reduction.md
  (フェーズ244)「残課題」節が「残る他venture(course-set-pasha・kura-pasha・
  line-reservation-ai)についてもFAQコマンド導線実装後の削減効果再試算は行われていない」
  として次回以降の課題に残していた点を棚卸しした。確認の結果、course-set-pashaは本
  ドキュメント公開の約20時間後(フェーズ239、2026-09-21 21:00 UTC)に自身の見落とし
  (フェーズ219実装済みのFAQコマンド導線を棚卸しで見落としていた点)を発見・訂正済み
  であり、kura-pasha(フェーズ152)・line-reservation-ai(フェーズ続き255)の同ドキュメント
  はいずれも本ドキュメントより後にFAQコマンド導線実装済みの前提で最初から作成されており
  食い違いが生じていなかったことを確認した。これにより4venture全てでFAQコマンド導線を
  織り込んだ削減効果試算が出揃っていることを確認し、本項目の残課題を解消済みとして記録
  した。コード変更は無く、回帰確認としてventure全体515件(`python3 -m unittest discover
  -s prototype -p "test_*.py"`、変更前と同数)・schema検証25件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認不要な
  ドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。
- フェーズ249(2026-09-22 06:00 UTC定例更新): course-set-pashaフェーズ241で発見・修正された
  「厳守事項6b(有料プラン開始意図検知、2026-09-12追加)のstatus enum(checkout_intent/
  pricing_inquiry/checkout_intent_unclear)がformat_reply_text()に配線されておらず、実際に
  発生するとValueErrorになる」という同種バグが、同じ命名・設計を踏襲した本venture
  (schema/output.schema.jsonのcheckout_notice、prototype/cloud_function_webhook.py)にも
  存在していないか確認したところ、同様に未配線のまま残っていたことを発見・修正した。
  `format_reply_text()`にstatus in ("checkout_intent", "pricing_inquiry",
  "checkout_intent_unclear")の分岐を追加し、`checkout_notice.body`をそのまま返す実装とした
  (`includes_checkout_url`は厳守事項6b(i)によりkindによらず常にfalseのため、
  subscription_procedure_noticeのようなポータルURL解決処理は不要と判断)。
  schema/validate_test_cases.pyには既にCO1〜CO3のフィクスチャが存在していたが
  prototype側のテストからは一度も参照されていなかったため、`ProcessMemoEventCheckoutFlowTest`
  を新設しCO1(checkout_intent)・CO2(pricing_inquiry)・CO3(checkout_intent_unclear)の
  3ケースについてreply_textがcheckout_notice.bodyと一致することを確認するテスト、および
  cancellation系と同様usage_counterがインクリメントされないことを確認するテストを追加した
  (4件新規、515件→519件)。回帰確認としてventure全体519件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証25件
  (`python3 schema/validate_test_cases.py`)いずれもパスを確認した。承認不要なバグ修正・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-22 06:00 UTC(フェーズ249: course-set-pashaフェーズ241と同種の
  status enum未配線バグ〈checkout_intent/pricing_inquiry/checkout_intent_unclearが
  format_reply_text()で未処理、実際に発生するとValueError〉を本ventureでも発見・修正。
  checkout_notice.bodyをそのまま返す分岐を追加、テスト4件新規追加〈515件→519件〉。
  回帰確認としてventure全体519件・schema検証25件いずれもパス)
- フェーズ250(2026-09-22 10:00 UTC定例更新): course-set-pashaフェーズ242(本日09:00 UTC)が
  発見した「llm-quality-verification-plan.md(フェーズ87作成)が、後から新設された厳守事項
  7b(有料プラン開始意図検知)・CO1〜CO3ケースを検証観点表に一度も反映していなかった記載漏れ」
  と同種のギャップが、同じ命名・設計を踏襲した本venture(厳守事項6b・CO1〜CO3、フェーズ
  118作成のllm-quality-verification-plan.md)にも存在していないか確認したところ、同様に
  検証観点表(#1〜#8)に「6a」行(解約意図検知、CI1〜CI3)はあるが「6b」行(有料プラン開始
  意図検知、CO1〜CO3)が一度も追加されていない記載漏れを発見した。加えて、その後追加された
  CI4・CI5(6a(iii)一般形、フェーズ240)・CO4・CO5(6b(iii)一般形、フェーズ241)も表・
  冒頭のケース数記載(「9ケース」のまま)に未反映だったため、あわせて訂正した。
  llm-quality-verification-plan.mdに「6b」行を新設し検証観点・判定方法・対象ケースを整理、
  冒頭の対象ケース数記載を「9ケース(G1〜G4・OOS1・II1・CI1〜CI3)」から「21ケース
  (G1〜G9・OOS1・II1・CI1〜CI5・CO1〜CO5、2026-09-22時点)」へ訂正した。
  llm-quality-verification-results-template.mdにも欠けていたCI4〜CI5・CO1〜CO5の記録表と、
  トークン数記録欄への該当ケース行を追加した(G5〜G9・NEG1〜NEG4は機械チェックのみで
  判定可能な既存項目の追加サンプルであり人手判定を要する新規区分ではないため記録表は
  据え置いた旨を位置づけ節に明記)。コード変更は無く、回帰確認としてventure全体519件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前と同数)・schema検証
  25件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。
  承認不要なドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-22 10:00 UTC(フェーズ250: course-set-pashaフェーズ242と同種の
  llm-quality-verification-plan.md記載漏れ〈厳守事項6b・CO1〜CO3が検証観点表に一度も
  反映されていない〉を本ventureでも発見・訂正。CI4・CI5/CO4・CO5の表・ケース数記載漏れも
  あわせて訂正し、llm-quality-verification-results-template.mdにCI4〜CI5・CO1〜CO5の
  記録表を追加。コード変更は無く回帰確認のみ、venture全体519件・schema検証25件いずれもパス)
- フェーズ251(2026-09-22 15:00 UTC定例更新): market-research.md「未検証事項(次回以降の
  課題)」(4)の記載を棚卸しした。本項目は2026-09-14 13:00 UTC(btob-management-company-
  report-variant-design.md作成時点)の記述のまま「schema/output.schema.json・llm-system-
  prompt-draft.mdへの正式な反映、出力2(お手入れ案内)の管理会社宛での扱いは未着手のまま
  次回以降の課題として残る」としていたが、実際にはその同日中のフェーズ217
  (2026-09-14 15:00 UTC)・フェーズ218(同16:00 UTC)でいずれも解消済みだったことを
  確認した。schema/output.schema.jsonの`completion_report`に`recipient`
  (`tenant`/`management_company`)・`includes_liability_determination`が追加済みで
  あること、llm-system-prompt-draft.mdに厳守事項9(管理会社・オーナー宛の文体・固定
  ボイラープレート)が新設済みであること、出力2(care_guide)は宛先にかかわらず入居者向けと
  同一内容のまま生成する方針が確定済みで`recipient`相当のフィールド追加が不要と判断されて
  いることをそれぞれのファイルで直接確認した。btob-management-company-report-variant-
  design.md自身の「未反映の実装項目」節・llm-system-prompt-draft.md「次の課題」節には
  フェーズ217・218当時から解消済みの記録が残っていたが、この論点の出所である
  market-research.md側の該当箇条書きだけが更新されずに8日近く取り残されていた
  cross-document parityの記載漏れであり、本フェーズで発見・事後訂正した。実装内容自体への
  変更は無い。コード変更は無く、回帰確認としてventure全体519件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`、変更前と同数)・schema検証25件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認不要な
  ドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回
  発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- 最終更新: 2026-09-22 15:00 UTC(フェーズ251: market-research.mdの未検証事項(4)が、
  実際にはフェーズ217・218〈同2026-09-14中〉で解消済みだった「schema/output.schema.json・
  llm-system-prompt-draft.mdへの正式な反映、出力2の管理会社宛での扱い」を「未着手のまま
  次回以降の課題」と誤記したまま取り残されていたcross-document parityの記載漏れを発見・
  訂正。実装内容自体への変更は無く回帰確認のみ、venture全体519件・schema検証25件いずれも
  パス)
- フェーズ252(2026-09-22 19:00 UTC定例更新): フェーズ251に続き、他の設計docの「残課題」
  「今後の課題」節を棚卸しした。limit-approaching-notification-design.md(フェーズ36、
  2026-08-14 23:00 UTC作成)「6. 今後の課題」の末尾に「course-set-pashaと同様、Firestore
  導入に伴う読み書き課金はsubscription-billing-cost-estimate.mdの原価試算にまだ反映されて
  いない」という記載が残っていたが、実際には作成の翌日2026-08-15には
  subscription-billing-cost-estimate.md「Firestore読み書き課金の原価試算
  (2026-08-15追記)」節で既に解消済みだったことを確認した。同節は
  limit-approaching-notification-design.mdを名指しした上でcourse-set-pasha/
  subscription-billing-cost-estimate.mdの試算方法(生成1回あたり読み取り1回・書き込み
  1回)を踏襲し、本venture固有の利用量(月40〜150回、繁忙期2〜3倍)で追試算し、無料枠内に
  収まる見込みが高いと結論している。subscription-billing-cost-estimate.md自身の「残課題」
  節には2026-08-15当時から解消記録が残っていたが、この論点の出所である
  limit-approaching-notification-design.md側の記載だけが更新されずに1か月以上取り残されて
  いたcross-document parityの記載漏れであり、本フェーズで発見・事後訂正した。実装内容
  自体への変更は無い。コード変更は無く、回帰確認としてventure全体519件(`python3 -m
  unittest discover -s prototype -p "test_*.py"`、変更前と同数)・schema検証25件
  (`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。
  承認不要なドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回も他venture・
  アイデア領域の前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- 最終更新: 2026-09-22 19:00 UTC(フェーズ252: limit-approaching-notification-design.mdの
  「6. 今後の課題」のFirestore読み書き課金試算が「まだ反映されていない」という記載が、
  実際には作成翌日の2026-08-15(subscription-billing-cost-estimate.md「Firestore読み書き
  課金の原価試算」節)に解消済みだったまま1か月以上取り残されていたcross-document parityの
  記載漏れを発見・訂正。実装内容自体への変更は無く回帰確認のみ、venture全体519件・
  schema検証25件いずれもパス)
- フェーズ253(2026-09-23 01:00 UTC定例更新): multi-technician-shared-usage-design.md
  (フェーズ204)「残る課題」に残っていた「複数職人を抱える小規模法人への顧客ヒアリングでの
  需要検証、進行中のヒアリングに項目として追加できないか検討する」に対応した。
  customer-interview-design.mdに条件付き質問16(「1つのLINEアカウントを事業所内の複数職人で
  共有運用する」という本venture採用のMVPスコープ〈技術的な複数user_id対応は見送り〉で実務上
  支障がないか、該当者〈対象のハウスクリーニング業者2件等〉にのみ確認する設問)を新設し、
  全16問→全17問とした。multi-technician-shared-usage-design.md側の「残る課題」も本対応を
  反映して更新したが、実際の候補への連絡・ヒアリング実施は引き続きpending-approval.md
  (2026-08-21 12:00 UTC記載)のオーナー承認待ちのままで変更はなく、interview-rehearsal-
  script.mdへの新設質問16の反映は未着手のまま次回以降の課題として残した。コード変更は
  無く回帰確認としてventure全体519件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`、変更前と同数)・schema検証25件(`python3 schema/validate_test_cases.py`、
  変更前と同じ結果)いずれもパスを確認した。承認不要なドキュメント追記のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないためpending-
  approval.mdへの追記なし。次回はinterview-rehearsal-script.mdへの質問16反映、または
  他venture・アイデア領域の前進を優先候補とする。
- フェーズ254(2026-09-23 02:00 UTC定例更新): フェーズ253が残していた、
  interview-rehearsal-script.mdへの質問16(複数職人共有運用の確認)反映に対応した。
  フェーズ245での質問15反映と同じ方針(冒頭に反映履歴の追記、想定タイムテーブル・
  オープニング読み上げ台本・質問ごとの補足ト書き・リハーサルでの確認ポイントの4箇所へ
  反映)を踏襲した。質問16は「複数職人を抱える小規模法人」該当者のみに聞く条件付き設問の
  ため、Q11(SNS絵文字質問)・Q12(フランチャイズ向け設問の代替)と同様に事前確認の一言を
  挟む運用とし、ロングリスト化済みの候補1・3・7・10・12(独立系の個人事業主)・候補13・14
  (フランチャイズ加盟の個人事業主)はいずれも非該当のため現行台本では「該当なしのため
  スキップ」扱いとなる点、該当候補(複数メニュー展開のハウスクリーニング業者)は
  candidate-longlist-draft.mdで継続探索中(2026-08-24時点で一旦打ち切り、初回コンタクト
  承認後のヒアリング過程で確認する運用)である点を明記した。想定タイムテーブルの
  質問数表記を「全15問」から「基本15問+条件付き1問(Q16)」に更新し、Q16が該当する
  場合の時間上振れ(30秒程度)も明記した。customer-interview-design.md側の「未検証の
  仮説」も本対応を反映して更新した。コード変更は無く、回帰確認としてventure全体519件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前と同数)・
  schema検証25件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれも
  パスを確認した。承認不要なドキュメント更新のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  これによりmulti-technician-shared-usage-design.md(フェーズ204)「残る課題」に
  残っていた顧客ヒアリング関連の対応はすべて完了した。次回は他venture・アイデア領域の
  前進を優先候補とする。
- 最終更新: 2026-09-23 02:00 UTC(フェーズ254: フェーズ253が残していたinterview-
  rehearsal-script.mdへの質問16〈複数職人共有運用の確認〉反映に対応。想定タイムテーブル・
  オープニング台本・補足ト書き・確認ポイントの4箇所へ反映し、質問数表記を「基本15問+
  条件付き1問」に更新。ロングリスト化済みの候補はいずれも非該当でスキップ扱いとなる点、
  該当候補は継続探索中である点を明記。コード変更は無く回帰確認のみ、venture全体519件・
  schema検証25件いずれもパス)
- フェーズ255(2026-09-23 06:00 UTC定例更新): 他venture(course-set-pasha・kura-pasha)で
  先行実装されている「制限モード移行時のオーナー(運営者)向け能動通知」パターンが本venture
  には横展開されていないcross-venture parityの抜け漏れを発見した。blocked-but-billing-
  owner-notification-design.md(フェーズ174)冒頭が「course-set-pashaのpayment-
  suspension-owner-notification-design.mdは本venture側でも横展開可能」と既に明記していた
  にもかかわらず、決済失敗まわりの通知一式(段階1検知・段階2リマインド・段階3制限モード
  移行・復旧)がフェーズ139〜149で実装されたのちも、オーナー自身への能動通知だけが
  line-reservation-aiともども取り残されていたことを確認した(blocked_but_billing_owner_
  notification.pyという「別種のオーナー能動通知」の前例は既に存在していたため、実装
  パターン自体は流用できる状態だった)。payment-suspension-owner-notification-design.md
  を新規作成し、course-set-pasha版の検知条件(決済失敗検知からの経過日数を都度再計算)
  ではなく、本venture固有の`payment_suspended_at`フィールド(フェーズ140で追加済み、
  制限モードへの移行時点を`payment_suspension_scheduler.send_payment_suspensions()`が
  明示的に書き込む設計)の設定有無のみで判定する、より単純な条件を採用する設計とした
  (この設計差はpayment_recovery_notification.pyのdocstringが既に説明していた考え方を
  踏襲したもの)。新規`prototype/payment_suspension_owner_notification.py`に
  `select_due_payment_suspension_owner_notifications()`・
  `build_payment_suspension_owner_notification_flex_message()`(ボタンを持たない
  bubble形式、blocked_but_billing_owner_notification.pyと同じ構成)・
  `send_payment_suspension_owner_notifications()`(Cloud Function H相当)を実装した。
  `UserProfile`(user_id_linking.py)に`payment_suspension_owner_notified_at`フィールドを
  新設し、`UserProfileStoreProtocol`/`InMemoryUserProfileStore`にget/setメソッドを
  追加、再連携(re-link)時の既存プロフィール保持ロジックにも反映した。あわせて
  `payment_failure.py`の`PaymentFailureStoreProtocol`・`clear_payment_failure_on_
  success()`を拡張し、`invoice.payment_succeeded`受信時(`payment_recovery_
  notification.handle_payment_succeeded()`経由、既存の呼び出し配線をそのまま利用)に
  新フィールドもあわせてクリアするようにした(クリアしないと次回の決済失敗検知時に
  二度とオーナー通知が飛ばなくなるため)。`blocked_but_billing_owner_notified_at`は
  トリガーが異なる独立した状態のため、意図的にクリア対象へ含めなかった(design 7節に
  理由を明記)。テスト14件追加(test_payment_suspension_owner_notification.py 12件・
  test_payment_failure.py 2件)、venture全体533件全件パス(`python3 -m unittest
  discover -s prototype -p "test_*.py"`、変更前519件+新規14件)・schema検証25件
  (`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。
  実際のオーナーLINEユーザーID設定・実LINE Push Message API接続・実Cloud Scheduler
  作成はいずれも既存の「実LINE API接続はオーナー承認待ちの範囲」(README.md該当箇所、
  フェーズ174のblocked-but-billing-owner-notification-design.mdと同じ扱い)に含まれる
  ため新たな承認待ち事項としては扱わず、pending-approval.mdへの追記は行っていない
  (既存2件の記載〈2026-08-21 12:00 UTC・2026-08-23 04:00 UTC〉と重複しないことを
  事前に確認済み)。次回はdesign 8節に残した「業者識別子をuser_idではなくbusiness_name
  表示にする案の検討」、または他venture・アイデア領域の前進を優先候補とする。
- フェーズ256(2026-09-23 08:00 UTC定例更新): course-set-pashaのchatbot-first-response-
  feasibility.md(フェーズ234)「残課題」がフェーズ248で棚卸しした「本venture・kura-pasha
  への横展開は各venture側の次回以降のフェーズとして申し送る」を受け、本venture向けの
  移植可否を検討したchatbot-first-response-feasibility.mdを新規作成した。course-set-pasha
  執筆時点とは異なり、本ventureは既にowner-faq-routing-design.md(フェーズ225)による
  コマンド方式FAQ(「FAQ」→「Q1」〜「Q7」)が稼働済みであるため、course-set-pasha方式
  (LLM意図分類結果をそのままFAQ回答として返す)をそのまま移植するのではなく、「コマンドを
  知らない契約者の自然文がFAQ導線を素通りしてしまう」ギャップを補う目的に絞り、意図分類で
  該当を検知した場合はLLMに新規回答文を生成させず「FAQ」コマンドへ誘導する案内文を返す、
  より保守的な設計を推奨する結論とした(既存のコマンド方式回答資産の低リスク性を維持する
  ため)。具体的なプロンプト設計・エスカレーション導線の設計は次回以降の課題として残した。
  コード変更は無く机上検討のみのため回帰確認として本venture全体533件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証25件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な新規ドキュメント作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回候補: 本ドキュメント
  3節の案内文誘導方式に基づく意図分類プロンプト設計、kura-pasha側での同種検討、または
  フェーズ255「次回候補」に残る業者識別子表示方式の検討。
- フェーズ257(2026-09-23 09:00 UTC定例更新): フェーズ256の次回候補だった、
  chatbot-first-response-feasibility.md 3節の案内文誘導方式に基づく意図分類プロンプト
  設計に着手し、chatbot-intent-classification-llm-prompt-draft.mdを新規作成した。
  course-set-pashaのchatbot-intent-classification-llm-prompt-draft.md(フェーズ237)を
  下敷きにしつつ、分類カテゴリはFAQ項目別(faq_pricing等)に細分せず、
  completion_report_request/faq_guidance_candidate/other_needs_humanの3分類にとどめた
  (faq_guidance_candidate判定時はLLMに回答文を生成させず「FAQ」コマンドへの案内文を
  返すのみのため、項目別の分類粒度自体が不要と判断)。判定順位は「完了報告書生成を
  最優先」「FAQとother_needs_humanの判別に迷えばother_needs_human」という
  course-set-pasha方式のフェイルセーフ方針をそのまま踏襲した。コード変更は無く机上の
  プロンプト文面設計のみのため回帰確認として本venture全体533件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証25件(`python3 schema/validate_
  test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認不要な新規ドキュメント
  作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: faq_guidance_candidate判定時の案内文・
  completion_report_request判定時の一言追加(course-set-pashaのappend_faq_followup_
  hint()相当)の設計、other_needs_humanのエスカレーション導線設計(course-set-pashaの
  chatbot-intent-classification-escalation-design.md 3節相当)、またはフェーズ255
  「次回候補」に残る業者識別子表示方式の検討。
- 最終更新: 2026-09-23 09:00 UTC(フェーズ257: chatbot-first-response-feasibility.md
  3節の案内文誘導方式に基づく意図分類プロンプト草案chatbot-intent-classification-llm-
  prompt-draft.mdを新規作成。course-set-pasha方式を踏襲しつつ分類は3カテゴリに単純化。
  コード変更は無く回帰確認のみ、venture全体533件・schema検証25件いずれもパス)
- 最終更新: 2026-09-23 08:00 UTC(フェーズ256: course-set-pashaのchatbot-first-response-
  feasibility.mdの横展開申し送りを受け、本venture向けのchatbot-first-response-
  feasibility.mdを新規作成。既存のコマンド方式FAQを活かし、意図分類はコマンドへの案内文
  誘導に絞る保守的設計を推奨。コード変更は無く回帰確認のみ、venture全体533件・
  schema検証25件いずれもパス)
- フェーズ258(2026-09-24 20:00 UTC定例更新): フェーズ257(chatbot-intent-
  classification-llm-prompt-draft.md)「残課題」に残っていた、`faq_guidance_candidate`
  判定時に実際に返す案内文の具体的な文面、および`completion_report_request`判定時への
  一言追加(course-set-pashaの`append_faq_followup_hint()`相当)の実装に着手した。
  chatbot-intent-classification-followup-design.mdを新規作成し、
  `prototype/chatbot_intent_router.py`に`render_faq_guidance_message()`
  (項目別の個別回答文〈owner_faq_router.pyのQ1〜Q7〉は含めず、既存コマンド方式FAQへの
  誘導文のみを返す)・`append_faq_followup_hint()`(完了報告返答文末尾にFAQコマンドへの
  案内一言を常時付加し、複合入力時のFAQ案内欠落という誤判定パターンへ運用回避する、
  course-set-pashaフェーズ238と同じ方式)を新規実装した。分類結果を実際に振り分ける
  入口関数(course-set-pashaの`route_chatbot_intent()`相当)、`other_needs_human`判定時の
  エスカレーション導線設計、`cloud_function_webhook.py`側との結線はいずれも次回以降の
  課題として残した。テスト6件を新規追加(test_chatbot_intent_router.py)、回帰確認として
  venture全体539件(`python3 -m unittest discover -s prototype -p "test_*.py"`、
  変更前533件+新規6件)・schema検証25件(`python3 schema/validate_test_cases.py`、
  変更前と同じ結果)いずれもパスを確認した。承認不要な新規コード・テスト・ドキュメント
  作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: `route_chatbot_intent()`相当の入口関数
  実装、`other_needs_human`判定時のエスカレーション導線設計(payment-suspension-owner-
  notification-design.mdの通知先・文言パターンを流用する案の検討)、またはkura-pasha側
  での同種検討。
- 最終更新: 2026-09-24 20:00 UTC(フェーズ258: chatbot-intent-classification-followup-
  design.mdを新規作成し、faq_guidance_candidate判定時の案内文・completion_report_request
  判定時の一言追加をprototype/chatbot_intent_router.pyに実装。コード変更・テスト追加あり、
  venture全体539件・schema検証25件いずれもパス)
- フェーズ259(2026-09-25 00:00 UTC定例更新): フェーズ258の次回候補のうち、
  other_needs_human判定時のエスカレーション導線(運営者への通知文言・送信経路)の設計、
  および3分類を実際に振り分ける入口関数route_chatbot_intent()(course-set-pashaの
  route_chatbot_intent()相当)の実装に着手した。chatbot-intent-classification-
  escalation-design.mdを新規作成し、course-set-pasha版の検知条件(即時通知・送信済み
  フラグなしの都度通知)・通知文言パターンを踏襲しつつ、送信インターフェースは本venture
  既存の`LinePushClient`プロトコルが`send_message(user_id, text)`ではなく
  `send_flex_message(user_id, alt_text, contents)`のみを要求する設計(payment_
  suspension_owner_notification.py等)に合わせ、ボタンを持たないテキストのみのbubble
  形式のFlex Messageを送る設計に変更した(course-set-pasha版をそのまま移植せず、本
  venture既存の慣行を優先した点が差分)。`prototype/chatbot_intent_router.py`に
  `CHATBOT_INTENT_VALUES`・`format_chatbot_escalation_notification_message()`・
  `build_chatbot_escalation_notification_flex_message()`・`send_chatbot_escalation_
  notification()`・`OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT`・`route_chatbot_intent()`を
  新規実装した。テスト14件を新規追加(test_chatbot_intent_router.py)、回帰確認として
  venture全体553件(`python3 -m unittest discover -s prototype -p "test_*.py"`、
  変更前539件+新規14件)・schema検証25件(`python3 schema/validate_test_cases.py`、
  変更前と同じ結果)いずれもパスを確認した。承認不要な新規コード・テスト・ドキュメント
  作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: `cloud_function_webhook.py`側からの
  実結線(実際にLLM分類結果を受け取りroute_chatbot_intent()を呼び出す配線)、
  kura-pasha側での同種チャットボット一次受付・エスカレーション導線の検討、または
  フェーズ255「次回候補」に残る業者識別子表示方式の検討。
- 最終更新: 2026-09-25 00:00 UTC(フェーズ259: chatbot-intent-classification-
  escalation-design.mdを新規作成し、other_needs_human判定時のエスカレーション導線
  (本venture既存のsend_flex_message()ベースbubble形式に合わせた設計)・入口関数
  route_chatbot_intent()をprototype/chatbot_intent_router.pyに実装。コード変更・
  テスト追加あり、venture全体553件・schema検証25件いずれもパス)
- フェーズ260(2026-09-25 01:00 UTC定例更新): フェーズ259の次回候補だった
  `cloud_function_webhook.py`側からの実結線に着手した(course-set-pashaフェーズ244
  `ChatbotIntentClassifierProtocol`/`_classify_intent_with_retry()`相当を本venture向けに
  移植)。`ChatbotIntentClassifierProtocol`(classify()のみのProtocol)、
  `_classify_intent_with_retry()`(classify()自体のLlmApiErrorに対し即時1回のみリトライし、
  2回とも失敗した場合はWARNINGログ〈`event=chatbot_intent_classification_failed`・
  `memo_length`のみ、本文は含めない〉を出力してNoneを返す)を新規実装し、
  `process_memo_event()`に`intent_classifier`・`escalation_push_client`の2引数を追加した。
  分類結果が"faq_guidance_candidate"ならLLM呼び出しを行わず`render_faq_guidance_message()`を
  返信、"other_needs_human"なら`escalation_push_client`接続時のみ`route_chatbot_intent()`
  経由で運営者へ即時通知(未接続時はフェーズ259設計どおり通知を送らず定型応答のみ返す)、
  "completion_report_request"または分類失敗(None)時は既存の完了報告書生成フローへ
  フォールスルーし、生成成功(status=="generated")時のみ返信文末尾に
  `append_faq_followup_hint()`を適用するよう配線した。`dispatch_webhook_events()`にも
  同2引数を追加し、`process_message_event()`の`**memo_kwargs`経由で`process_memo_event()`まで
  素通しされることを確認した(`intent_classifier`・`escalation_push_client`未接続時は
  messageイベント処理の必須依存関係判定に含めず、既存の未接続時フォールバックに影響しない)。
  course-set-pashaとの主な差異は、本ventureの3分類ではFAQ項目別コード分岐が不要な点
  (`faq_guidance_candidate`は項目を問わず単一の案内文)と、`completion_report_request`が
  course-set-pashaの`post_generation_request`と同じ「フォールスルーして生成後にフックする」
  役割を担う点。テスト12件を新規追加(test_cloud_function_webhook.py、
  `ChatbotIntentRouterWiringTest`9件・`DispatchWebhookEventsIntentClassifierWiringTest`2件、
  既存の`_MustNotBeCalledLlmClient`等の共通スタブを再利用)、回帰確認としてventure全体565件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前553件+新規12件)・
  schema検証25件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれも
  パスを確認した。承認不要な新規コード・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし
  (実LLM分類クライアント自体の接続は既存の「実LLM API接続はオーナー承認待ちの範囲」に
  含まれるため新規追加は不要と判断)。次回候補: kura-pasha側での同種チャットボット一次受付・
  実結線の検討、course-set-pashaのフェーズ249・250相当(意図分類失敗時のCloud Monitoring
  ログベース指標・アラートポリシー設計)の本venture向け横展開検討、またはフェーズ255
  「次回候補」に残る業者識別子表示方式の検討。
- 最終更新: 2026-09-25 01:00 UTC(フェーズ260: `ChatbotIntentClassifierProtocol`・
  `_classify_intent_with_retry()`を新規実装し、`process_memo_event()`/
  `dispatch_webhook_events()`に`intent_classifier`・`escalation_push_client`を配線。
  分類結果に応じてFAQ案内即返信・運営者エスカレーション通知・完了報告書生成後のFAQ折り返し
  文言付加のいずれかへ振り分ける。コード変更・テスト追加あり、venture全体565件・
  schema検証25件いずれもパス)
- フェーズ261(2026-09-25 03:00 UTC定例更新): フェーズ260の次回候補のうち、
  course-set-pashaのフェーズ249・250相当(意図分類失敗時のCloud Monitoringログベース指標・
  アラートポリシー設計)の本venture向け横展開検討に着手した。
  cloud-monitoring-alert-policy-design.mdを新規作成し、フェーズ260で実装済みの
  `_classify_intent_with_retry()`が出力するWARNINGログ(`event=chatbot_intent_
  classification_failed`, `memo_length`)を対象に、course-set-pasha版と同名のログベース
  指標(`chatbot_intent_classification_failure_count`)・同じしきい値のアラートポリシー
  (直近60分で1件以上検知)を設計した。通知チャネルは本venture既存のLINE Push経路
  (`OWNER_LINE_USER_ID_PLACEHOLDER`)とは別に、course-set-pasha版と同じくCloud Monitoring
  標準のメール通知チャネル(`OWNER_ALERT_EMAIL_PLACEHOLDER`)をプレースホルダとして採用する
  方針とした。あわせて、kura-pashaがフェーズ174で本ventureと同一のイベント名・フィールド
  構成のWARNINGログを既に実装済みであることを確認し、本設計はkura-pasha側にもそのまま
  適用可能である旨を4節に記録した。実際のログベース指標・アラートポリシーの作成は、
  course-set-pasha版と同様にGCPプロジェクト作成後のオーナー承認範囲内の作業として実行しない。
  コード変更は無く回帰確認のみ、venture全体565件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`、変更前と同じ結果)・schema検証25件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認不要な
  新規ドキュメント作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: kura-pasha側での本設計の
  正式な横展開ドキュメント化、Cloud Functions採用世代(1st gen / 2nd gen)確定後の
  `resource.type`調整、またはフェーズ255「次回候補」に残る業者識別子表示方式の検討。
- フェーズ262(2026-09-25 06:00 UTC定例更新): フェーズ255「今後の課題」・フェーズ256〜261で
  繰り返し次回候補に残していた業者識別子表示方式の検討に着手し、business-name-owner-
  notification-display-design.mdを新規作成した。course-set-pasha版payment-suspension-
  owner-notification-design.md 7節は同種課題を「顧客管理シートとの突合が必要でventure範囲外」
  として見送っていたが、本ventureの`UserProfile`は`business_name`をオンボーディング必須
  フィールドとして既に保持しており前提が異なることを確認し、実際に採用する結論とした。
  表示形式は「業者名: {business_name}(ID: {user_id})」の併記(business_name未設定時は
  従来通り「業者ID: {user_id}」のみにフォールバック)とし、business_nameのみへの差し替えは
  避けた(個別フォロー時のシステム操作にはuser_idが引き続き必要なため)。
  `payment_suspension_owner_notification.py`の`PaymentSuspensionOwnerNotificationUserState`に
  `business_name: Optional[str] = None`を追加し、新規`_format_business_identifier_line()`を
  `build_payment_suspension_owner_notification_flex_message()`から呼ぶ形に変更した。既存
  呼び出し元は`business_name`省略時デフォルトNoneで従来通り動作するため後方互換。テスト3件
  追加(business_name設定時・None時・空文字列時)。同じ課題を抱える`blocked_but_billing_
  owner_notification.py`(フェーズ174)は関数シグネチャが異なり横展開に追加変更を要するため
  本フェーズでは対応せず次回候補に残した。テスト568件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`、変更前565件+新規3件)・schema検証25件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認不要な
  コード変更・ドキュメント作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: blocked_but_billing_
  owner_notification.pyへの同パターン横展開、kura-pasha側の同種オーナー通知モジュールの
  確認、またはCloud Functions採用世代確定後の`resource.type`調整。
- 最終更新: 2026-09-25 06:00 UTC(フェーズ262: オーナー向け能動通知の業者識別子表示を
  「業者名(ID: user_id)」併記形式に変更するbusiness-name-owner-notification-display-
  design.mdを新規作成し、payment_suspension_owner_notification.pyへ実装。テスト568件・
  schema検証25件いずれもパス)
- フェーズ263(2026-09-25 07:00 UTC定例更新): フェーズ262「次回候補」・business-name-
  owner-notification-display-design.md 5節に残っていた「blocked_but_billing_owner_
  notification.pyへの同パターン横展開」に対応した。同モジュールの`build_blocked_but_
  billing_owner_notification_flex_message(user_id: str)`は`user_id`単体を引数に取る形
  だったため、design 5節で予告した通りdataclass化はせず`business_name: Optional[str] =
  None`引数を追加する最小限のシグネチャ変更で対応した。新規`_format_customer_identifier_
  line()`が、本モジュール既存の「顧客ID: {user_id}」という語(payment_suspension版の
  「業者名/業者ID」とは表記が異なる)を踏襲し、business_name設定時「顧客名:
  {business_name}(ID: {user_id})」・未設定時は従来通り「顧客ID: {user_id}」のみを返す。
  `candidate_user_ids: Sequence[str]`からbusiness_nameを引けるよう新規Protocol
  `BlockedButBillingBusinessNameReader`(`get_business_name(user_id) -> Optional[str]`)を
  追加し、`send_blocked_but_billing_owner_notifications()`に省略可能引数`business_name_
  reader: Optional[...] = None`として追加した(未指定時は全件`user_id`のみの表示となり
  後方互換を維持)。business-name-owner-notification-display-design.md 6節として横展開の
  詳細を追記し、5節の該当項目を「対応済み」に更新した。payment_suspension版と同じく、
  `UserProfileStoreProtocol`への`get_business_name`追加・`cloud_function_webhook.py`
  からの実結線はまだ実装していない(Firestore接続自体がオーナー承認待ちの範囲であるため)。
  新規テスト5件追加(`build_...`のbusiness_name設定時・None時・空文字列時の3件、
  `send_...`のbusiness_name_reader経由での反映確認・reader未指定時のフォールバック確認の
  2件)、venture全体573件(`python3 -m unittest discover -s prototype -p "test_*.py"`、
  変更前568件+新規5件)・schema検証25件(`python3 schema/validate_test_cases.py`、
  変更前と同じ結果)いずれもパスを確認した。承認不要なコード変更・ドキュメント更新のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: kura-pasha側の同種オーナー通知モジュールが
  同じ課題を抱えているかの確認、`UserProfileStoreProtocol`への`get_business_name`追加、
  またはCloud Functions採用世代確定後の`resource.type`調整。
- 最終更新: 2026-09-25 07:00 UTC(フェーズ263: blocked_but_billing_owner_notification.py
  にもbusiness_name併記表示を横展開。`_format_customer_identifier_line()`新設・
  `BlockedButBillingBusinessNameReader`Protocol追加・`send_blocked_but_billing_owner_
  notifications()`へのbusiness_name_reader引数追加。テスト573件(568件+新規5件)・
  schema検証25件いずれもパス)
- フェーズ264(2026-09-25 12:00 UTC定例更新): フェーズ263の申し送り「次回候補」のうち
  `UserProfileStoreProtocol`への`get_business_name`追加に対応した(kura-pasha側の確認は
  kura-pasha自身のフェーズ177で既に完了済みと確認、resource.type調整はcourse-set-pasha
  フェーズ252で既に全venture横展開済みと確認、いずれも対応不要)。`user_id_linking.py`の
  `UserProfileStoreProtocol`に`get_business_name(user_id) -> Optional[str]`を追加し、
  `InMemoryUserProfileStore`に`UserProfile.business_name`をそのまま返す実装(未知の
  user_idには他のgetterと同じくNoneを返す安全側方針)を追加した。これにより
  `InMemoryUserProfileStore`インスタンス自身を`blocked_but_billing_owner_notification.py`の
  `business_name_reader`引数へそのまま渡せることを構造的型付けで確認するテストを追加した
  (business-name-owner-notification-display-design.md 7節参照)。新規テスト3件追加
  (`get_business_name`が保存済みのbusiness_nameを返すこと・未知のuser_idにNoneを返す
  こと・`BlockedButBillingBusinessNameReader`Protocolを構造的に満たすことの確認、
  `test_user_id_linking.py`)、venture全体576件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`、変更前573件+新規3件)・schema検証25件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。実際に
  `cloud_function_webhook.py`(該当スケジューラのエントリポイント)から
  `business_name_reader=store`を渡す配線自体は、Firestore接続がオーナー承認待ちの範囲で
  あるためまだ行っていない(次回候補として残す)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
- 最終更新: 2026-09-25 12:00 UTC(フェーズ264: `UserProfileStoreProtocol`に
  `get_business_name`を追加し、`InMemoryUserProfileStore`が`BlockedButBillingBusinessNameReader`
  Protocolを構造的に満たすことを確認。新規テスト3件、venture全体576件・schema検証25件
  いずれもパス)
- フェーズ265(2026-09-25 14:00 UTC定例更新): kura-pasha/line-price-revision-2026-check.md
  (フェーズ176)・line-reservation-ai/line-price-revision-2026-check.mdが「次回候補」として
  残していた「aircon-pasha・course-set-pashaへの同種確認の横展開」に対応し、本venture
  固有の影響評価を新規作成した(line-price-revision-2026-check.md)。2026年10月1日実施予定の
  LINE公式アカウント追加メッセージ料金改定(無料枠30,000通/月超で20万通まで1通3円・
  20万通超2.5円の2段階体系に一本化)について、本venture最大想定(繁忙期対応プラン月150回×
  最大4通/回=月600通)でも無料枠の2%程度にとどまり、料金プラン設計(pricing-plan.md)の
  見直しは不要と判断した。一次情報(lycbiz.com)は他venture同様egressポリシーによりこの
  実行環境からは確認できず、二次情報源のクロスチェックにとどまる点も明記した。コード変更は
  無く、回帰確認としてventure全体576件・schema検証25件いずれもパス(変更前と同じ結果)を
  確認した。承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  course-set-pashaへの同種確認の横展開(未対応のまま残っている)、または
  `ChatbotIntentClassificationClient`実クライアント接続(実LLM接続、オーナー承認待ち)。
- 最終更新: 2026-09-25 14:00 UTC(フェーズ265: line-price-revision-2026-check.md新規作成。
  2026年10月LINE料金改定について本venture固有の影響評価を実施、料金プラン見直しは不要と
  判断。コード変更なし、venture全体576件・schema検証25件いずれもパス)
- フェーズ266(2026-09-25 19:00 UTC定例更新): course-set-pashaフェーズ253「次回候補」に
  残っていた「aircon-pasha・kura-pashaの各tech-stack.mdへの同決定(Cloud Functions採用世代を
  2nd gen〈Cloud Run functions〉に確定)の反映」のうち、本venture分に対応した。
  line-reservation-ai(フェーズ続き271)は既に反映済みだったが、本venture自身の
  tech-stack.md「想定コンポーネント2」には未反映のまま残っていたことを確認した。
  本venture自身のcloud-monitoring-alert-policy-design.md(フェーズ261)では既にこの確定を
  前提に`resource.type: cloud_run_revision`を採用していたにもかかわらず、決定の一次情報
  であるtech-stack.md側への反映が漏れていたcross-document parityの記載漏れでもあった。
  course-set-pasha版tech-stack.md(フェーズ253)と同じ書きぶりで、コンポーネント2
  「Webhook / バックエンド」の項に、採用世代確定の経緯(course-set-pashaのcloud-functions-
  generation-decision.md参照、Googleが新規プロジェクトからの1st gen新規作成を停止済みで
  製品名も「Cloud Run functions」に改称されているため、GCPプロジェクト未作成の本venture
  含め実際の作成時点では2nd genのみが選択肢となる旨)を追記した。コード変更は無く
  ドキュメント更新のみのため、回帰確認としてventure全体576件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`、変更前と同数)・schema検証25件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: kura-pasha側のtech-stack.mdへの同決定の反映
  (course-set-pashaフェーズ253「次回候補」の残り分)、または`ChatbotIntentClassificationClient`
  実クライアント接続(実LLM接続、オーナー承認待ち)。
- 最終更新: 2026-09-25 19:00 UTC(フェーズ266: course-set-pashaフェーズ253が残していた
  Cloud Functions 2nd gen確定のtech-stack.mdへの反映のうち、本venture分に対応。
  「想定コンポーネント2」に採用世代確定の経緯を追記。コード変更は無く回帰確認のみ、
  venture全体576件・schema検証25件いずれもパス)
- フェーズ267(2026-09-26 03:00 UTC定例更新): フェーズ266「次回候補」に残っていた
  「kura-pasha側のtech-stack.mdへの同決定の反映」を確認したところ、kura-pasha側は
  本フェーズの直後(kura-pashaフェーズ180、2026-09-25 20:00 UTC定例更新コミット内)で
  既に反映済みであることが判明した(kura-pasha/tech-stack.md「想定コンポーネント2」に
  同内容の記載あり)。フェーズ266時点ではまだ着手されておらず「次回候補」として正しい
  記載だったが、その後の解消を追跡できておらず本README側の記載が古いまま残っていた
  (kura-pasha側でも同種の記載漏れが繰り返し発生していたのと同じ経緯)。コード変更は
  無くドキュメント更新のみのため、回帰確認としてventure全体576件(`python3 -m
  unittest discover -s prototype -p "test_*.py"`、変更前と同数)・schema検証25件
  (`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生して
  いないためpending-approval.mdへの追記なし。次回候補: `ChatbotIntentClassificationClient`
  実クライアント接続(実LLM接続、オーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 03:00 UTC(フェーズ267: フェーズ266が残していた「kura-pasha側の
  tech-stack.md反映」次回候補について、kura-pasha側で既に解消済み〈フェーズ180〉で
  あることを確認し記載を更新。コード変更は無くドキュメント更新のみ、venture全体576件・
  schema検証25件いずれもパス)
- フェーズ268(2026-09-26 05:00 UTC定例更新): kura-pasha/requester-personal-info-
  inclusion-handling-design.md(フェーズ181〜184で厳守事項9として実装完了、依頼者以外の
  第三者個人情報を出力2・3に転記しない対応方針)と同種の論点が本ventureで未検討のまま
  残っていないかを棚卸しし、third-party-personal-info-inclusion-handling-design.mdを
  新規作成した。本ventureはkura-pashaと異なり「職人本人の備忘用で依頼者へ転送されない
  出力」が存在せず(出力1のcompletion_reportは既にrecipient〈tenant/management_company〉
  へ転送される前提、出力2のcare_guideも依頼者本人へ転送される前提)、出力3の
  history_rowsのみ定型フィールドのみで自由記述欄が無く対象外という、本venture固有の
  整理を行った上で、出力1・2の両方を対象とする厳守事項10案(依頼者・管理会社以外の
  第三者の氏名等をそのまま転記しない、recipientにより「受け手本人」の定義が変わる点を
  明記)を提示した。本フェーズは方針設計のみで、llm-system-prompt-draft.md・
  schema/output.schema.json・prototype/post_generation_checks.pyへの実際の反映は次回
  以降の実装フェーズとする(kura-pashaが方針設計〈フェーズ181〉→プロンプト反映
  〈フェーズ182〉→機械チェック実装〈フェーズ183〉→案内文言追加〈フェーズ184〉と
  段階的に進めたのと同じ進め方を踏襲する)。コード変更は無く、回帰確認として
  venture全体576件(`python3 -m unittest discover -s prototype -p "test_*.py"`、
  変更前と同数)・schema検証25件(`python3 schema/validate_test_cases.py`、変更前と
  同じ結果)いずれもパスを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  厳守事項10のllm-system-prompt-draft.mdへの実際の反映、または他venture・アイデア
  領域の前進。
- 最終更新: 2026-09-26 05:00 UTC(フェーズ268: third-party-personal-info-inclusion-
  handling-design.md新規作成。kura-pashaの厳守事項9と同種の論点を棚卸しし、本venture
  固有の整理〈出力1・2の両方が対象、出力3は自由記述欄が無く対象外〉の上で厳守事項10案を
  提示。本フェーズは方針設計のみ、コード変更は無くventure全体576件・schema検証25件
  いずれもパス)
- フェーズ269(2026-09-26 06:00 UTC定例更新): third-party-personal-info-inclusion-
  handling-design.md「次の課題」が残していた、厳守事項10本文のllm-system-prompt-
  draft.mdへの実際の反映を行った(kura-pashaがフェーズ181→182で厳守事項9を段階的に
  実装したのと同じ進め方の第一段階)。厳守事項9に続く新規項目として、依頼者(宛先が
  管理会社・オーナーの場合は管理会社・オーナー)以外の第三者の氏名・連絡先等を出力1・2の
  本文にそのまま転記しない旨、必要な文脈であれば一般化した表現に置き換える旨を追記した。
  design.md側の「次の課題」も本項目を解消済みに更新した。コード変更は無くドキュメント
  更新のみのため、回帰確認としてventure全体576件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`、変更前と同数)・schema検証25件(`python3 schema/validate_
  test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: schema/output.schema.jsonのcompletion_reportへの
  third_party_names追加(厳守事項9のorder_summary.third_party_names相当)、
  prototype/post_generation_checks.pyへの機械チェック実装、onboarding-guide.mdへの
  入力時留意事項の文言追加、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 06:00 UTC(フェーズ269: llm-system-prompt-draft.mdに厳守事項10
  本文〈第三者個人情報の出力1・2への転記回避〉を正式追記。design.md「次の課題」を更新。
  コード変更は無く回帰確認のみ、venture全体576件・schema検証25件いずれもパス)
- フェーズ270(2026-09-26 07:00 UTC定例更新): third-party-personal-info-inclusion-
  handling-design.md「次の課題」が残していた2点のうち、schema/output.schema.jsonへの
  third_party_names追加とprototype/post_generation_checks.pyへの機械チェック実装を
  行った(kura-pashaがフェーズ182→183で厳守事項9を段階的に実装したのと同じ進め方の
  第二段階)。`completion_report`にkura-pashaのorder_summary.third_party_namesと
  同じ位置づけの`third_party_names`(受け手以外の第三者を特定できる氏名らしき文字列の
  リスト、requiredには含めない補助フィールド)を追加し、
  `check_no_third_party_name_leak_in_customer_facing_notices()`を新設した。
  design.md 1節の整理(本ventureはkura-pashaと異なり出力1〈completion_report〉自体が
  受け手へ転送される前提)に基づき、kura-pashaでは対象外だった出力1側の本文も
  completion_report.bodyとして突き合わせ対象に含めた点がkura-pasha版との違い
  (出力3のhistory_rowsは定型フィールドのみで自由記述欄が無いため引き続き対象外)。
  テスト6件追加(ThirdPartyNameLeakTest)、venture全体582件(576+6)・schema検証25件
  いずれもパスを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  onboarding-guide.mdへの入力時留意事項の文言追加(kura-pashaフェーズ184と同様の
  対応、design.md「次の課題」最後の1点)、`ChatbotIntentClassificationClient`実
  クライアント接続(実LLM接続、オーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 07:00 UTC(フェーズ270: schema/output.schema.jsonの
  completion_reportへthird_party_names追加、post_generation_checks.pyに
  check_no_third_party_name_leak_in_customer_facing_notices()新設。テスト6件追加、
  venture全体582件・schema検証25件いずれもパス)
- フェーズ271(2026-09-26 08:00 UTC定例更新): third-party-personal-info-inclusion-
  handling-design.md「次の課題」に残っていた最後の1点、onboarding-guide.mdへの入力時
  留意事項の文言追加(kura-pashaフェーズ184と同様の対応)を行った。手順5(本番運用開始)
  に、依頼者以外の第三者の氏名・連絡先等をメモへ記載する際の留意事項(厳守事項10参照)
  を追記し、本ventureは出力1(completion_report)・出力2(care_guide)の両方が留意事項の
  対象である点(kura-pashaは出力2・3が対象)を明記した。これでdesign.md「次の課題」は
  llm-system-prompt-draft.md反映(フェーズ269)・機械チェック実装(フェーズ270)・
  onboarding-guide.md反映(本フェーズ)の3点すべてが解消済みとなった。コード変更は無く
  ドキュメント更新のみ、venture全体582件・schema検証25件いずれもパス(変更前と同数)を
  確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補:
  `ChatbotIntentClassificationClient`実クライアント接続(実LLM接続、オーナー承認待ち)、
  または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 08:00 UTC(フェーズ271: onboarding-guide.md手順5に第三者個人情報の
  入力時留意事項〈厳守事項10〉を追記。third-party-personal-info-inclusion-handling-
  design.md「次の課題」3点すべて解消済み。コード変更なし、venture全体582件・
  schema検証25件いずれもパス)
- フェーズ272(2026-09-26 09:00 UTC定例更新): line-reservation-aiのフェーズ続き273
  (2026-09-26 09:00 UTC、dormant_mode_scheduler.select_due_dormant_events()に
  `suspension_reason == "cancelled"`除外ガードを追加した対応)を受け、本venture・
  kura-pashaへの横展開可否を点検した。本ventureは`dormant_mode`概念自体を持たない
  (subscription_cancellation_notification.classify_cancel_at_period_end_change()の
  既存docstringが明記するとおり`suspension_reason`相当の別立て状態も持たない)ため元の
  ガードそのものの移植対象は無かったが、点検の過程で構造的に類似した別の欠落を発見した。
  `stripe_dispatch.dispatch_stripe_event()`の`_SUBSCRIPTION_DELETED`
  (`customer.subscription.deleted`)分岐は、`plan_store`指定時の`current_plan_id`
  クリア(フェーズ161)・`blocked_but_billing_store`指定時の`blocked_but_billing_owner_
  notified_at`クリア(フェーズ175)を行う一方、`payment_store`指定時に`payment_failure_
  detected_at`・`payment_suspended_at`・`payment_failure_reminder_sent_at`・
  `payment_suspension_owner_notified_at`の4フィールドをクリアする配線が抜けていた。
  猶予期間中(`payment_suspended_at`未設定)に契約が`customer.subscription.deleted`で
  終了した場合、これら4フィールドが残ったままとなり、後日`payment_suspension_
  scheduler.py`・`payment_failure_reminder_scheduler.py`の`select_due_*()`が日次バッチで
  既に解約済みの顧客を誤って再選出し、`handle_subscription_cancelled()`で「ご契約が
  終了しました」と案内済みの顧客に後日「生成を一時停止しました」等の矛盾したPush通知を
  送ってしまう理論上のバグが存在した。line-reservation-aiの元バグ(休止モード移行の
  誤発火)とは現れ方が異なるが、「解約確定イベントを受けても別系統の旧stateが後続の
  スケジューラ判定に生き残る」という構造は同種と判断し対応した。新規のクリア関数は
  追加せず、`invoice.payment_succeeded`受信時に同じ4フィールドをクリアするために既に
  存在する`payment_failure.clear_payment_failure_on_success()`を`_SUBSCRIPTION_DELETED`
  分岐からも呼ぶ形とし、新規引数も追加せず既存の`payment_store`引数を再利用した(未指定
  時はこれまで通りクリアを行わない後方互換)。`StripeDispatchResult`に
  `payment_failure_cleared_on_deletion_user_ids`フィールドを追加し、クリアが実際に
  発生したuser_idを記録するようにした。`stripe_webhook.receive_stripe_webhook()`は
  既に`payment_store`を`dispatch_stripe_event()`へ委譲済みのため、本フェーズの変更のみで
  実HTTPエントリポイント経由でも即座に有効になる(追加配線は不要)。詳細はpayment-failure-
  state-clear-on-subscription-deleted-design.md参照。テスト3件追加
  (`test_clears_payment_failure_state_when_payment_store_provided`・
  `test_payment_failure_state_untouched_when_already_unset`・
  `test_payment_failure_state_untouched_when_payment_store_not_provided`、
  test_stripe_dispatch.py)、venture全体585件全件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`、変更前582件+新規3件)・schema検証25件
  (`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。
  なお、kura-pashaへの同種の横展開可否確認は本フェーズでは着手しておらず次回以降の課題
  として残す。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補: kura-pashaに同種の
  「customer.subscription.deleted時の決済失敗系フィールドクリア漏れ」が無いかの横断
  確認、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 09:00 UTC(フェーズ272: line-reservation-aiフェーズ続き273の
  横断確認を受け、stripe_dispatch.dispatch_stripe_event()の`customer.subscription.
  deleted`分岐に`payment_store`指定時の決済失敗系4フィールドクリア配線を追加
  〈payment-failure-state-clear-on-subscription-deleted-design.md〉。既存の
  `clear_payment_failure_on_success()`を再利用し新規引数なし。テスト3件追加、
  venture全体585件・schema検証25件いずれもパス)
- フェーズ273(2026-09-26 18:00 UTC定例更新): フェーズ272「次回候補」に残っていた
  「kura-pashaに同種の『customer.subscription.deleted時の決済失敗系フィールドクリア
  漏れ』が無いかの横断確認」に対応した。kura-pashaのプロトタイプコード
  (`ventures/kura-pasha/prototype/stripe_webhook.py`)を確認したところ、kura-pasha
  自身のフェーズ187(2026-09-26 13:00 UTC定例更新)が既にこの横断確認・対応を完了済み
  であることが判明した(`handle_customer_subscription_deleted()`に`payment_failure_
  detected_at`設定済み時のみ`workshop_store.clear_payment_failure_detected_at()`を
  呼ぶ配線を実装済み、テスト2件追加・kura-pasha venture全体173件・schema検証32件
  パス済み、design docstring内でaircon-pashaフェーズ272を直接参照)。フェーズ267
  (tech-stack.md反映確認)と同型の「他venture側で既に解消済みだった」パターンであり、
  本venture側での追加のコード変更は不要と判断した。あわせて、kura-pashaフェーズ187が
  同時に点検したcourse-set-pasha・line-reservation-aiへの横展開状況(line-reservation-
  aiは該当する統合ハンドラ自体が未実装のため対象外、course-set-pashaには同種ギャップが
  当時未対応のまま残っていたとの記載)を把握したため、course-set-pasha/README.mdを
  直接確認したところ、kura-pashaフェーズ187より後のcourse-set-pashaフェーズ256・257
  (それぞれ2026-09-26 14:00/17:00 UTC)で既に同ギャップおよび関連する後方互換パスの
  漏れが解消済みであることを確認した。kura-pashaフェーズ187の記述は本フェーズ時点で
  陳腐化していたため、payment-failure-state-clear-on-subscription-deleted-design.md
  6節に最新状況として記録した(いずれのventureも対応済みのため本venture側の追加実装
  なし)。コード変更は無く、回帰確認
  としてventure全体585件(`python3 -m unittest discover -s prototype -p "test_*.py"`、
  変更前と同数)・schema検証25件(`python3 schema/validate_test_cases.py`、変更前と
  同じ結果)いずれもパスを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  `ChatbotIntentClassificationClient`実クライアント接続(実LLM接続、オーナー承認待ち)、
  または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 18:00 UTC(フェーズ273: フェーズ272が残していた「kura-pashaへの
  横断確認」次回候補について、kura-pasha側で既に解消済み〈フェーズ187〉であり、かつ
  kura-pashaフェーズ187が当時未対応と記載していたcourse-set-pasha側のギャップも
  その後のcourse-set-pashaフェーズ256・257で解消済みであることを確認し、
  payment-failure-state-clear-on-subscription-deleted-design.md 6節に最新状況として
  記録。コード変更は無くドキュメント更新のみ、venture全体585件・schema検証25件
  いずれもパス)
- フェーズ274(2026-09-26 22:00 UTC定例更新): payment_recovery_notification.pyの
  docstringにフェーズ146時点から書き残されていた懸案(「検知時通知の送信配線
  〈フェーズ147〉が実装された際は、その送信済みを示す新規フラグをOUTCOME_CONFIRMED_
  IN_GRACE判定に含める拡張が必要になる」)に対応した。実際に`stripe_dispatch.
  dispatch_stripe_event()`は`push_client`未指定時(後方互換経路)には`mark_payment_
  failure_detected()`を直接呼ぶため、`payment_failure_detected_at`が設定済みでも
  業者へ検知時通知が実際に届いたとは限らず、「検知した」ことと「通知が届いた」ことを
  区別できていなかった(実運用でpush_client配線後にこのギャップが放置されると、猶予
  期間中に検知時通知だけを受け取った業者が決済を成功させても「解消されました」の
  フォローアップが届かず、状態だけ静かにリセットされてしまうバグとなる)。新規フィールド
  `payment_failure_detection_notified_at`(user_id_linking.py)を追加し、
  `payment_failure.handle_payment_failure_detected()`が検知時通知の送信成功時のみ
  書き込むようにした(`clear_payment_failure_on_success()`もあわせてクリア)。
  `payment_recovery_notification.classify_payment_recovery()`は本フィールドと
  `payment_failure_reminder_sent_at`のいずれかが設定済みであればOUTCOME_CONFIRMED_IN_
  GRACEを返すよう拡張し、`stripe_dispatch.py`の`invoice.payment_succeeded`分岐にも
  新フィールドの読み取りを配線した。テスト11件追加(test_user_id_linking.py 5件
  〈get/set・クリア・再連携時の引き継ぎ〉・test_payment_failure.py 3件・
  test_payment_recovery_notification.py 2件・test_stripe_dispatch.py 1件)、
  venture全体596件全件パス(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証25件パス(`python3 schema/validate_test_cases.py`)を
  確認した。詳細はpayment-failure-dunning-design.md 6節参照。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: `ChatbotIntentClassificationClient`実クライアント接続
  (実LLM接続、オーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 22:00 UTC(フェーズ274: payment_recovery_notification.pyが
  フェーズ146から書き残していた懸案に対応し、新規フィールド`payment_failure_
  detection_notified_at`を追加。検知時通知のみ送信済み〈リマインド未送信〉のユーザーが
  決済成功した場合もOUTCOME_CONFIRMED_IN_GRACEとして正しく復旧通知が届くように修正。
  テスト11件追加、venture全体596件・schema検証25件いずれもパス)
- フェーズ275(2026-09-26 23:00 UTC定例更新): kura-pashaフェーズ188・course-set-pasha
  フェーズ258が「他venture(aircon-pasha・line-reservation-ai)への横展開確認」として
  残していた論点(「解約確定が専用分岐を持たず既存の生成可否判定に紛れて扱われていないか」)
  を、本venture側で実コードで確認した。aircon-pashaもcourse-set-pashaと同じく個別
  タイムスタンプ方式(`_is_generation_paused`=トライアル終了未アップグレード、
  `_is_payment_suspended`=決済失敗猶予期間超過)で生成可否を判定しており、
  `customer.subscription.deleted`受信時にはどちらの判定にも使われるフィールドが
  書き込まれていなかった。そのため、既に有料転換済み(`upgraded_at`設定済み)かつ
  決済失敗を一度も経験していないユーザーが解約した場合、解約確定後も**無期限に**
  生成を使い続けられてしまう欠落(course-set-pashaフェーズ258と同型)が実際に存在する
  ことを確認した。`UserProfile`に`subscription_canceled_at`を追加(`UserProfileStore
  Protocol`の`get`/`set`、`InMemoryUserProfileStore`実装、`resolve_linking_code()`の
  再連携時引き継ぎも対応)、`_is_subscription_canceled(profile)`判定関数と
  `SUBSCRIPTION_CANCELED_MESSAGE`を新設し、`process_memo_event()`内で既存の2判定より
  先に(トライアル進捗・決済失敗猶予期間の状態によらず)解約確定を判定するようにした。
  `stripe_dispatch.py`の`customer.subscription.deleted`分岐で(決済失敗検知の有無に
  よらず)常に`subscription_canceled_at`を書き込み、`customer.subscription.created`
  (再契約)分岐でクリアするよう配線した。詳細はsubscription-canceled-immediate-block-
  design.md参照。テスト14件追加(test_cloud_function_webhook.py 5件・
  test_stripe_dispatch.py 4件・test_user_id_linking.py 5件)、venture全体610件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前596件+新規14件)・
  schema検証25件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれも
  パスを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: line-reservation-ai
  への同じ横展開確認(kura-pashaフェーズ187時点で「該当する統合ハンドラ自体が未実装の
  ため対象外」と記録されていたが実装状況次第では再点検が必要)、実Stripeアカウント接続
  (オーナー承認待ち)、または他venture・アイデア領域の前進。
- フェーズ276(2026-09-27 06:00 UTC定例更新): 上記フェーズ275の「次回候補」のうち
  line-reservation-aiへの横展開確認は、line-reservation-ai側のsubscription-canceled-
  block-crosscheck.md(フェーズ続き279に先立つ確認、`suspension_reason`という単一enum
  フィールド設計のため同型の欠落自体が存在しないと既に結論済み)で対応済みであることを
  確認した。代わりに、フェーズ275で追加した`resolve_linking_code()`の「再連携時に
  `subscription_canceled_at`を引き継ぐ」という対応自体が、他venture(course-set-pasha・
  kura-pasha)にも必要な構造かを横断確認した。両venture共通で、`resolve_linking_code()`は
  いずれも初回登録(申込フォームのuser_idひも付け、workshop新規作成)にのみ使われ、
  「既に確定したuser_idのプロファイルを別のuser_idへ引き継ぐ再連携」という概念自体が
  存在しないため、同型の引き継ぎ漏れは構造的に発生し得ないと判断した。詳細は
  relinking-subscription-canceled-crosscheck.md参照。コード変更は無く確認・文書化のみ、
  venture全体610件・schema検証25件いずれも変更前と同じ結果でパスを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)実Stripeアカウント接続(オーナー承認待ち)、
  (2)候補研究は第五十九弾で打ち切り済みのため、実LLM接続待ちで着手不可のもの以外の
  未着手領域の棚卸し、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-09-27 06:00 UTC(フェーズ276: フェーズ275「次回候補」のline-reservation-ai
  横展開確認は既に別途対応済みと判明したため、代わりに「再連携時のsubscription_canceled_at
  引き継ぎ」という構造自体がcourse-set-pasha・kura-pashaにも存在するかを横断確認。両venture
  ともresolve_linking_code()は初回登録専用で既存プロファイルを別user_idへ引き継ぐ概念が
  無く、同型の欠落は発生し得ないと判断。コード変更なし、venture全体610件・schema検証25件
  いずれもパス)
- フェーズ277(2026-09-27 09:00 UTC定例更新): フェーズ276「次回候補」(1)の実Stripeアカウント
  接続について、course-set-pashaフェーズ259・260・kura-pashaフェーズ191で発見された
  「オーナー承認待ちと設計書に明記されているにもかかわらずpending-approval.mdに記録されて
  いない」記載漏れと同型の欠落が本venture自身にも存在するかを監査した。checkout-initiation-
  flow-design.md(フェーズ131)3節手順5・「残課題」で実Stripe接続後の対応が繰り返し
  「オーナー承認待ち」と記述され「pending-approval.md参照」とまで明記されていたにも
  かかわらず、pending-approval.mdの既存aircon-pasha関連エントリ(2026-08-23 04:00 UTCの
  Googleフォーム+GAS Webhook、2026-08-21 12:00 UTCの顧客ヒアリング連絡の2件)には実Stripe
  アカウント接続の承認依頼が含まれておらず、記載漏れであることを確認した。同ドキュメント
  「残課題」で併記されていた`success_url`/`cancel_url`の実際のLPドメイン確定(LP実装自体、
  同じくオーナー承認待ち)も同様に未記録だったため、今回まとめて新規記録した。なお本venture
  はcheckout-initiation-flow-design.md 1節の設計判断により決済ボタンをLINE Flex Message内の
  postbackアクションとして提供する構成のため、course-set-pasha・kura-pashaと異なりLIFF
  アプリ登録自体は不要でありLIFF関連の記載漏れは該当しないことも確認した。コード変更は無く
  確認・pending-approval.md記録のみのため、venture全体610件(`python3 -m unittest discover
  -s prototype -p "test_*.py"`)・schema検証25件(`python3 schema/validate_test_cases.py`)
  いずれも変更前と同じ結果でパスすることを再実行し確認した。承認が必要なアクション自体は
  今回新規に発生したものではなく既存の未承認事項の記載漏れ是正のため、pending-approval.md
  への追記はこの是正分のみ。次回候補: (1)フェーズ276「次回候補」(2)の実LLM接続待ちで着手
  不可のもの以外の未着手領域の棚卸し、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-09-27 09:00 UTC(フェーズ277: checkout-initiation-flow-design.mdで
  「オーナー承認待ち・pending-approval.md参照」と明記されていた実Stripeアカウント接続・
  LPドメイン確定〈LP実装〉の承認依頼が、course-set-pasha・kura-pashaで発見された記載漏れ
  と同型のまま本venture自身では一度も記録されていなかったことを発見し、新規に記録した。
  LIFFアプリ登録は本venture設計上不要と再確認。コード変更なし、venture全体610件・
  schema検証25件いずれもパス)
- フェーズ278(2026-09-27 10:00 UTC定例更新): フェーズ276「次回候補」(2)「実LLM接続待ちで
  着手不可のもの以外の未着手領域の棚卸し」に対応した。`未着手`を全文検索し設計docを
  棚卸しした結果、data-retention-policy.md「削除候補化後の最終確認」節が、削除候補
  (`deletion_candidate.list_deletion_candidates()`)に対する最終確認の経路(主経路:
  LINE push、代替経路: 実メール送信〈オーナー承認待ちのため対象外〉)を方針レベルでのみ
  整理しており、実行可能なコード・テストが一切存在しない未着手領域であることを確認した
  (実メール送信を除く主経路〈LINE push〉自体はis_followingの読み取りのみで完結し、
  実LLM・実外部API接続を必要としないため今回の対象として着手可能と判断した)。新規
  `prototype/deletion_candidate_final_confirmation.py`を実装し、`user_profile.
  is_following`(フェーズ167)に基づき経路を判定する`route_deletion_candidate_
  confirmation()`(フォロー中はLINE_PUSH、ブロック中はMARK_UNREACHABLE)、絞り込み用の
  `select_due_deletion_candidate_final_confirmations()`(送達成功済み〈`deletion_
  confirmation_sent_at`設定済み〉のみ除外し、ブロック中で送信を試みなかった候補は毎回
  再判定対象に残す設計とし、再フォロー後にLINE push経路へ自動的に切り替わる余地を残した)、
  実送信本体`send_deletion_candidate_final_confirmations()`(送達成功時のみ`deletion_
  confirmation_sent_at`、ブロック中は送信を試みず`deletion_confirmation_unreachable_at`
  のみを書き込む)を設けた。`LinePushClient`/`InMemoryLinePushClient`/
  `LinePushDeliveryError`はtrial_end_scheduler.pyの既存定義を再利用し(payment_
  suspension_owner_notification.py等と同じ方針)、新規のFirestoreフィールド用ストアは
  本モジュール専用の薄いProtocol(`DeletionConfirmationStateWriter`)として追加し、
  user_id_linking.UserProfileStoreProtocol自体の変更は行わなかった。案内文言は、実際の
  削除実行バッチ(Cloud Scheduler)がまだ存在しないことを踏まえ、具体的な削除予定日には
  言及しない設計とした。あわせて、data-retention-policy.mdの棚卸し中に、「今後の課題」
  節に残っていた「実Stripe Webhook受信口・prototype/への実装は引き続き未着手」
  (フェーズ123時点の記載)という記述が、実際にはフェーズ126(同venture内、数時間後)の
  `stripe_dispatch.dispatch_stripe_event()`実装で既に解消済みだった、stale化した記載
  であることも発見し、あわせて是正した。テスト11件追加
  (test_deletion_candidate_final_confirmation.py: 経路判定2件・絞り込み3件・
  Flex Message構成1件・送信配線5件)、venture全体621件全件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`、変更前610件+新規11件)・schema検証25件
  (`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。
  詳細はdata-retention-policy.md「削除候補化後の最終確認」節・「今後の課題」節参照。
  承認が必要なアクション自体は今回新規に発生していない(実メール送信・実削除バッチの
  Cloud Scheduler構築はいずれも既存記載どおり引き続きオーナー承認待ちのまま、着手も
  していない)ため、pending-approval.mdへの追記なし。ただし棚卸しの過程で、
  webhook-http-entry-point-design.md「実際の`channel_secret`の値はLINE公式アカウント
  開設(アカウント作成、オーナー承認待ち)」・tech-stack.md「実際のCloud Scheduler実行
  環境の構築...もオーナー承認待ちとして残る」という、本venture自体の稼働に必須の前提
  (LINE公式アカウント開設・Messaging APIチャネルアクセストークン取得、および
  trial_end_scheduler.py等の日次バッチ用Cloud Scheduler作成)が、pending-approval.mdの
  既存aircon-pasha関連3件(2026-08-21・08-23・09-27)のいずれにも含まれておらず、
  course-set-pasha(2026-09-11 04:00 UTC)・kura-pasha(2026-09-15 03:00 UTC)には
  存在する同種の明示的な承認依頼エントリが本venture側には一度も記録されていない
  可能性がある記載漏れ候補を確認した。フェーズ277までの一連の記載漏れ是正
  (Stripe・LP・LIFF)と同型の疑いがあるが、本フェーズは実装増分を主眼としたため
  pending-approval.mdの追記自体はオーナー確認事項として次回以降に持ち越す。次回候補:
  (1)上記のLINE公式アカウント開設・Cloud Scheduler作成に関する承認依頼記載漏れの
  有無を正式に確認しpending-approval.mdへ記録するかどうかの判断、(2)実LLM接続待ちで
  着手不可のもの以外の未着手領域の棚卸しの継続(`chatbot-intent-classification-llm-
  prompt-draft.md`「残課題」等、実LLM接続が前提のものは引き続き対象外)、(3)他venture・
  アイデア領域の前進。
- フェーズ279(2026-09-27 13:00 UTC定例更新): フェーズ278「次回候補」(2)の棚卸しの過程で、
  user-account-linking-design.md 2節が発行契機として設計した
  `issue_linking_code_on_form_submission()`(user_id_linking.py、フェーズ113実装済み)を
  実際に呼び出す「GAS Webhookエントリポイント」側の処理が一度も実装されていなかった
  (kura-pashaフェーズ192で発見された`resolve_checkout_intent()`/
  `resolve_workshop_invite_request()`の非対称な抜けと同種のパターン)ことを発見した。
  course-set-pashaが同じ位置づけで既に`prototype/application_form_submission_flow.py`を
  実装済みだったのに対し、本ventureには対応するモジュールが存在しなかったため、
  course-set-pasha版と同じ位置づけで新設し、`handle_form_submission()`がGAS Webhook
  ペイロード(`form_submission_id`・`business_name`・`business_type`・`email`、design 5節の
  `pending_links`必須フィールド)を検証した上で`issue_linking_code_on_form_submission()`へ
  委譲するよう実装した。詳細はuser-account-linking-design.md「未検証・残課題」フェーズ279
  参照。テストを`test_application_form_submission_flow.py`に10件新規追加、venture全体631件
  (621件→631件、`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証
  25件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した。承認が必要な
  アクション(実Googleフォーム作成・実GAS Webhookデプロイ・実メール送信)は今回発生していない
  (実接続なしで検証可能なロジックの実装に留まる)ため、pending-approval.mdへの追記なし。
  なお、本venture自体のLINE公式アカウント開設・Cloud Scheduler作成に関する承認依頼記載漏れ
  (フェーズ278「次回候補」(1))は、同フェーズ内で既にpending-approval.mdへ記録済み
  (2026-09-27 10:00 UTC)であることを確認した。次回候補: 他venture(line-reservation-ai・
  course-set-pasha)に同種の「発行契機の意図検知はあるが実際の発行呼び出しが無い」パターンが
  残っていないかの横断確認、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-27 13:00 UTC(フェーズ279: `issue_linking_code_on_form_submission()`の
  呼び出し元が存在しなかった配線漏れを発見し、course-set-pasha版と同じ位置づけの
  `prototype/application_form_submission_flow.py`を新設して解消。テスト10件追加、
  venture全体631件・schema検証25件いずれもパス)
- フェーズ280(2026-09-27 22:00 UTC定例更新): course-set-pashaフェーズ262が「次回候補」と
  して残していた、Stripe Webhook配信順序入れ替わりガード(subscription-event-out-of-order-
  guard-design.md)が他venture(aircon-pasha・kura-pasha・line-reservation-ai)にも必要かの
  横断確認のうち、aircon-pasha側を実施した。確認の結果、`deletion_candidate.py`の
  `mark_deletion_candidate_on_subscription_deleted()`/`clear_deletion_candidate_on_
  subscription_reactivated()`、および`stripe_dispatch.py`が`customer.subscription.deleted`/
  `.created`受信のたびに書き込む`subscription_canceled_at`(フェーズ275)のいずれも、
  course-set-pashaが修正前に持っていたのと同型の「イベント到着順を無条件に真実とする」
  実装のままだったことを発見した。course-set-pashaフェーズ261・262と同じ考え方で、
  `deletion_candidate.py`には`store`自身に`get_deletion_candidate_state_event_time()`/
  `set_deletion_candidate_state_event_time()`を、`user_id_linking.py`の`UserProfile`には
  `subscription_state_event_time`フィールド(`resolve_linking_code()`の再連携時引き継ぎにも
  追加)をそれぞれ追加し、hasattr方針でstale判定・記録を行うよう`stripe_dispatch.py`の
  `customer.subscription.deleted`/`.created`分岐を修正した(`_SUBSCRIPTION_CREATED`分岐は
  従来`event.created`を読んでいなかったため読み取りを新規追加)。詳細はsubscription-event-
  out-of-order-guard-design.md参照。テスト7件追加(`test_deletion_candidate.py`に
  `StaleEventGuardTest`4件、`test_stripe_dispatch.py`にケースA・ケースB・後方互換確認3件)、
  venture全体638件(`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前631件+
  新規7件)・schema検証25件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: kura-pasha・line-reservation-aiは`subscription_
  status`列挙型の単一フィールド方式のため本フェーズと同一の実装パターンはそのまま適用できず、
  列挙型方式における配信順序入れ替わりの影響を別途検討する必要がある(design 5節参照)、または
  他venture・アイデア領域の前進。
- 最終更新: 2026-09-27 22:00 UTC(フェーズ280: Stripe Webhook配信順序入れ替わりガードを
  `deletion_candidate_at`・`subscription_canceled_at`の両方に追加。course-set-pashaフェーズ
  261・262の横展開。テスト7件追加、venture全体638件・schema検証25件いずれもパス)
- フェーズ281(2026-09-28 07:00 UTC定例更新): フェーズ280が「次回候補」として残していた
  「kura-pasha・line-reservation-aiのenum/文字列方式における配信順序入れ替わり」への横展開
  検討は、kura-pashaフェーズ194(subscription-status-event-order-guard-design.md)・
  line-reservation-ai側(subscription-event-order-guard-design.md)でそれぞれ独自実装済み
  であることを確認した(course-set-pashaフェーズ263の3venture横断確認と同じ結論)。代わりに、
  フェーズ280のガードが`subscription_canceled_at`・`deletion_candidate_at`のみを対象と
  しており、`invoice.payment_failed`/`invoice.payment_succeeded`(dunning側、
  `payment_failure_detected_at`等)の配信順序入れ替わりが本venture自身では未対応のまま
  残っていることを発見し(kura-pashaフェーズ194「ケースB」・line-reservation-ai側の
  「スコープ外」記載と同種の指摘)、対応した。`UserProfile`に`payment_failure_state_
  event_time`を追加(`UserProfileStoreProtocol`の`get`/`set`、`InMemoryUserProfileStore`
  実装、`resolve_linking_code()`の再連携時引き継ぎも対応)、`stripe_dispatch.py`に
  `_is_stale_payment_failure_event()`/`_record_payment_failure_event_time()`を新設し、
  `_INVOICE_PAYMENT_FAILED`/`_INVOICE_PAYMENT_SUCCEEDED`分岐の双方にstale判定を配線した
  (フェーズ280と同じ「stale全体スキップ」方針: staleなら状態の書き込み・通知送信のいずれも
  行わない)。`_INVOICE_PAYMENT_SUCCEEDED`分岐はこれまで`event.created`を読んでいなかった
  ため読み取りを新規追加した(既存の`created`未指定のテストは`event_time=None`により
  常に非stale判定〈後方互換〉となることを既存テストの無改変での成功で確認)。詳細は
  payment-failure-event-order-guard-design.md参照。テスト4件追加(`test_stripe_dispatch.py`
  にケースA・push_client指定時の通知未送信確認・ケースB・recovery_push_client指定時の
  通知未送信確認)、venture全体642件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`、変更前638件+新規4件)・schema検証25件(`python3 schema/validate_test_
  cases.py`)いずれもパスを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないため、pending-approval.mdへの追記なし。次回候補:
  他venture・アイデア領域の前進。
- 最終更新: 2026-09-28 07:00 UTC(フェーズ281: Stripe Webhook配信順序入れ替わりガードを
  dunning側〈`payment_failure_detected_at`等〉へ横展開。`payment_failure_state_event_time`
  新設、`invoice.payment_failed`/`invoice.payment_succeeded`双方にstale判定を配線。
  テスト4件追加、venture全体642件・schema検証25件いずれもパス)
- フェーズ282(2026-09-28 09:00 UTC定例更新): payment-failure-event-order-guard-
  design.md 4節「スコープ外」の棚卸しで、course-set-pashaフェーズ263が自venture側で
  発見・是正した「stale全体スキップ」方針(`customer.subscription.deleted`受信時、
  `subscription_canceled_at`設定がstale判定でスキップされる場合、決済失敗フィールド
  クリア・解約確定案内通知も連動してスキップする)が、本venture自身には未反映のまま
  「無条件に呼ぶ設計を維持」と明記されて残っていたことを発見し、是正した。
  `stripe_dispatch.py`の`customer.subscription.deleted`分岐で`_is_stale_subscription_
  state_event()`による判定を先頭で1回だけ評価(`is_stale_deleted_event`)し、
  `clear_payment_failure_on_success()`呼び出しと`handle_subscription_cancelled()`
  による解約確定案内通知の両方をこの判定でガードするよう変更した(`subscription_
  canceled_at`設定自体は既存のガードのまま)。詳細はpayment-failure-event-order-guard-
  design.md 6節参照。テスト2件追加(`test_stale_deleted_event_does_not_clear_payment_
  failure_state`・`test_stale_deleted_event_sends_no_cancellation_notice`)、venture
  全体`python3 -m unittest discover -s prototype -p "test_*.py"`644件(642→644)・
  schema検証25件(`python3 schema/validate_test_cases.py`、変更なし)いずれもパスを
  確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補:
  `clear_current_plan_on_subscription_deleted()`・`clear_blocked_but_billing_owner_
  notified_at()`へのstale全体スキップ適用の要否検討、または他venture・アイデア領域の
  前進。
- 最終更新: 2026-09-28 09:00 UTC(フェーズ282: `customer.subscription.deleted`分岐の
  決済失敗フィールドクリア・解約確定案内通知を、既存の`subscription_canceled_at`
  stale判定と共通のガードに統一。course-set-pashaフェーズ263の横展開。テスト2件追加、
  venture全体644件・schema検証25件いずれもパス)
- フェーズ283(2026-09-28 11:00 UTC定例更新): フェーズ282が「次回候補」として残していた
  `clear_current_plan_on_subscription_deleted()`(plan_store側)・`clear_blocked_but_
  billing_owner_notified_at()`(blocked_but_billing_store側)へのstale全体スキップ適用を
  対応した。両呼び出しとも`is_stale_deleted_event`算出より前に無条件で実行されており、
  staleなdeletedイベントが遅延到着すると、既に新契約で有効な利用者の`current_plan_id`を
  誤ってNone(未契約)へ戻したり、`blocked_but_billing_owner_notified_at`を実際にはまだ
  契約継続中にもかかわらず誤って早期クリアしてしまう欠落があった。`stripe_dispatch.py`の
  `customer.subscription.deleted`分岐で`is_stale_deleted_event`の算出を`mark_deletion_
  candidate_on_subscription_deleted()`呼び出し直後まで前倒しし、`plan_store`・
  `blocked_but_billing_store`双方の呼び出しをこの判定でガードするよう変更した(フェーズ282と
  同じ「stale全体スキップ」方針、`payment_store`未指定時は従来通り無条件適用の後方互換を
  維持)。詳細はsubscription-event-out-of-order-guard-design.md 6節参照。テスト2件追加
  (`test_stale_deleted_event_does_not_clear_current_plan_id`・`test_stale_deleted_event_
  does_not_clear_blocked_but_billing_owner_notified_at`)、venture全体`python3 -m
  unittest discover -s prototype -p "test_*.py"`646件(644→646)・schema検証25件
  (`python3 schema/validate_test_cases.py`、変更なし)いずれもパスを確認した。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。これで`customer.subscription.deleted`分岐が持つ
  5箇所の副作用(deletion_candidate・plan・blocked_but_billing・payment_failure・
  cancellation通知)すべてが共通のstale判定でガードされた状態になった。次回候補:
  他venture・アイデア領域の前進。
- 最終更新: 2026-09-28 11:00 UTC(フェーズ283: `customer.subscription.deleted`分岐の
  plan_store・blocked_but_billing_storeクリアも、既存のstale判定と共通のガードに統一。
  テスト2件追加、venture全体646件・schema検証25件いずれもパス)
- フェーズ284(2026-09-28 15:00 UTC定例更新): フェーズ283が「次回候補」として残していた
  「他venture・アイデア領域の前進」を受け、コード側に残課題がなくpending-approval.md
  記載の4件(LINE公式アカウント開設+Cloud Scheduler作成〈2026-09-27 10:00 UTC〉・
  Googleフォーム作成+GAS Webhook〈2026-08-23 04:00 UTC〉・Stripeアカウント開設+LP公開
  〈2026-09-27 09:00 UTC〉・顧客ヒアリング実施〈2026-08-21 12:00 UTC〉、いずれも
  オーナー承認待ち)のみが残っていることを確認した。kura-pasha(フェーズ196)・
  line-reservation-ai(フェーズ続き286)に倣い、launch-readiness-checklist.mdを
  新規作成し、上記4件を依存順(LINE公式アカウント/Scheduler→Googleフォーム/GAS→
  Stripe/LP→顧客ヒアリング)に整理した。コード変更・pending-approval.mdへの新規記載
  はなし(いずれも記載済みの内容を集約したのみ)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: 上記4件のいずれかがオーナーから承認された場合はその着手を
  最優先とし、それまでは他venture・アイデア領域の前進、または本チェックリストと
  pending-approval.mdの記載齟齬の定期棚卸しを行う。
- 最終更新: 2026-09-28 15:00 UTC(フェーズ284: kura-pasha同様のlaunch-readiness-
  checklist.mdを新規作成し、承認待ち事項4件を依存順に集約。コード変更なし)
- フェーズ285(2026-09-28 18:00 UTC定例更新): フェーズ284が「次回候補」として残していた
  「本チェックリストとpending-approval.mdの記載齟齬の定期棚卸し」を実施した。
  launch-readiness-checklist.mdの承認待ち事項4件(LINE公式アカウント開設+Cloud
  Scheduler作成〈2026-09-27 10:00 UTC〉・Googleフォーム作成+GAS Webhook
  〈2026-08-23 04:00 UTC〉・Stripeアカウント開設+LP公開〈2026-09-27 09:00 UTC〉・
  顧客ヒアリング実施〈2026-08-21 12:00 UTC〉)を、pending-approval.md本体の該当4件と
  1件ずつ突き合わせたところ、日時・内容・依存順いずれも齟齬なく一致していることを確認
  した(新規の記載漏れ・古い情報は発見されず)。あわせて、line-reservation-aiが持つ
  ASSUMED_MINUTES_SAVED_PER_AUTO_HANDLED_CASE(trial_end_report_scheduler.py)と、
  本venture・course-set-pasha・kura-pashaが持つcontent-generation-time-estimate.md
  相当の「浮いた作業時間の目安」機能とで、ファイル名・実装形は異なるが同種の概算削減
  時間提示機能がline-reservation-ai側にも既に存在する(ASSUMED_MINUTES_SAVED_PER_
  AUTO_HANDLED_CASE = 7.5分・trial-end報告メッセージへの配線済み)ことを確認し、
  ファイル名の相違だけでは横展開漏れとはみなせないことを申し送りとして記録する。
  コード変更・pending-approval.mdへの新規記載なし(確認のみ)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: 上記4件のいずれかがオーナーから承認された場合はその着手を
  最優先とし、それまでは他venture・アイデア領域の前進、または本チェックリストと
  pending-approval.mdの記載齟齬の定期棚卸しを継続する。
- 最終更新: 2026-09-28 18:00 UTC(フェーズ285: launch-readiness-checklist.mdと
  pending-approval.mdの記載齟齬を棚卸しし、齟齬なしを確認。line-reservation-aiの
  時間削減提示機能がファイル名は異なるが実装済みであることも確認。コード変更なし)
- フェーズ286(2026-09-28 23:00 UTC定例更新): course-set-pashaフェーズ267・kura-pasha
  フェーズ198(2026-09-28 21:00 UTC台)が発見・是正した「`customer.subscription.updated`
  ハンドラに配信順序入れ替わりガードが一度も実装されていなかった」欠落が、両venture共に
  「他venture(aircon-pasha・line-reservation-ai)への横断確認」として申し送っていた点を
  受け、aircon-pasha自身を点検したところ同型の欠落が存在することを確認・是正した。
  `UserProfileStoreProtocol`(user_id_linking.py)に`get/set_subscription_updated_
  event_time()`(`UserProfile.subscription_updated_event_time`フィールド、既存の
  `subscription_state_event_time`とは独立)を新設し、`stripe_dispatch.py`に
  `_is_stale_subscription_updated_event()`/`_record_subscription_updated_event_time()`
  を追加、`_SUBSCRIPTION_UPDATED`分岐の先頭でstale判定を行い、staleの場合はplan同期・
  解約予約受理/取り消し通知・reactivated状態クリアのいずれも行わず丸ごとスキップする
  方針で配線した。詳細はsubscription-updated-event-order-guard-design.md参照。テスト
  4件追加(`test_stripe_dispatch.py`)、venture全体`python3 -m unittest discover -s
  prototype -p "test_*.py"`(653件、649→653)・schema検証`python3 schema/
  validate_test_cases.py`(25件、変更なし)いずれもパスを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: line-reservation-aiの`customer.
  subscription.updated`ハンドラに同種のガード欠落が残っていないかの横断確認、または
  他venture・アイデア領域の前進、launch-readiness-checklist.mdとpending-approval.mdの
  記載齟齬の定期棚卸し。
- 最終更新: 2026-09-28 23:00 UTC(フェーズ286: `customer.subscription.updated`ハンドラに
  Stripe Webhook配信順序入れ替わりガードを新設。`subscription_updated_event_time`新設、
  stale時はplan同期・通知・reactivated状態クリアを丸ごとスキップする方針で配線。テスト
  4件追加、venture全体653件・schema検証25件いずれもパス)
- フェーズ288(2026-09-29 05:00 UTC定例更新): フェーズ286が「次回候補」として残していた
  「launch-readiness-checklist.mdとpending-approval.mdの記載齟齬の定期棚卸し」を実施
  した。launch-readiness-checklist.mdの承認待ち事項4件(LINE公式アカウント開設+Cloud
  Scheduler作成〈2026-09-27 10:00 UTC〉・Googleフォーム作成+GAS Webhook
  〈2026-08-23 04:00 UTC〉・Stripeアカウント開設+LP公開〈2026-09-27 09:00 UTC〉・
  顧客ヒアリング実施〈2026-08-21 12:00 UTC〉)を、pending-approval.md本体の該当4件と
  日時ベースで1件ずつ突き合わせたところ、いずれも一致しており齟齬は発見されなかった。
  あわせて、checkout-session-completed-event-order-guard-design.md(フェーズ287、
  2026-09-28 17:04 UTCコミット済み)が対応した`stripe_customer_id`配信順序ガードに
  ついて、コミットメッセージには詳細が記録済みだった一方、本README.mdのフェーズ履歴には
  記載が漏れていたことに気付いたため、事後に触れておく(該当コード・テスト・
  checkout-session-completed-event-order-guard-design.mdは既に存在し、launch-
  readiness-checklist.mdの「現状」節にも反映済みのため、コード変更は不要と判断した)。
  再度`python3 -m unittest discover -s prototype -p "test_*.py"`(653件)・
  `python3 schema/validate_test_cases.py`(25件)を実行し、いずれもパスすることを
  再確認した。コード変更なし。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補: 候補12
  (東京住まいる)の連絡先(電話・メール)確認は過去複数回のWebSearchで頭打ちと判断済み
  (candidate-readiness-summary.md参照、フォーム経由のみ利用可能)のため再着手は見送り、
  他venture・アイデア領域の前進、またはオーナーからの承認・回答を待つ。
- 最終更新: 2026-09-29 05:00 UTC(フェーズ288: launch-readiness-checklist.mdと
  pending-approval.mdの記載齟齬を棚卸しし、齟齬なしを確認。フェーズ287の記載漏れに
  言及。コード変更なし、テスト653件・schema検証25件いずれもパス)
- フェーズ289(2026-10-02 03:00 UTC定例更新): 他3venture(kura-pasha・course-set-pasha・
  line-reservation-ai)が直近でlanding-page/index.htmlの新規作成等を完了し本venture側の
  LPドラフトも既に揃っていることを確認した上で、本venture自体については前回棚卸し
  (フェーズ288、2026-09-29 05:00 UTC)から日数が経過したためlaunch-readiness-checklist.md
  の承認待ち事項1〜4(LINE公式アカウント開設+Cloud Scheduler作成〈2026-09-27 10:00 UTC〉・
  Googleフォーム作成+GAS Webhook実装〈2026-08-23 04:00 UTC〉・Stripeアカウント開設+LP
  公開〈2026-09-27 09:00 UTC〉・顧客ヒアリング実施〈2026-08-21 12:00 UTC〉)を
  pending-approval.mdの該当4件と改めて突き合わせたところ、件数・対象・依存順いずれも
  一致しており記載漏れ・齟齬は発見されなかった。候補12(東京住まいる)の連絡先確認は
  過去複数回のWebSearchで頭打ちと判断済みのため再着手は見送った。回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(653件)・
  `python3 schema/validate_test_cases.py`(25件)を再実行し、いずれもパスすることを
  確認した。コード変更なし。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  上記1〜4のいずれかがオーナーから承認された場合はその着手を最優先とし、それまでは
  他venture・アイデア領域の前進を行う。
- 最終更新: 2026-10-02 03:00 UTC(フェーズ289: launch-readiness-checklist.mdと
  pending-approval.mdの記載齟齬を再棚卸しし、齟齬なしを確認。コード変更なし、
  テスト653件・schema検証25件いずれもパス)
- フェーズ290(2026-10-02 05:00 UTC定例更新): landing-page-wireframe.md「未確定・
  今後の課題」で長らく保留だった「ビフォーアフター画像制作のツール・素材が未検討」
  (course-set-pasha・kura-pashaのREADMEでも共通課題として言及されてきた論点)に
  ついて選定を行った。Canva等の外部デザインツールはアカウント連携が発生しうるため
  オーナー承認が必要になる可能性があり採用せず、`landing-page/index.html`自身のCSS
  のみで「手書き風メモ(セリフ体・わずかな傾き・付箋風配色)」→「整形済み完了報告文
  (タイトル+横線で文章行を模した書式)」のモックアップを実装し、従来のテキストのみの
  プレースホルダー枠を置き換えた。実際の生成文面は引用せず、レイアウトを表現する抽象的な
  線で代替している。新規の外部依存・アカウント作成は発生していない。Playwright
  (chromium)でレンダリング結果を確認し、意図通り表示されることを確認した。
  landing-page-wireframe.mdの「未確定・今後の課題」節・「実装状況」節に経緯を追記した。
  コード(prototype/)の変更はないため回帰確認として`python3 -m unittest discover
  -s prototype -p "test_*.py"`(653件)・`python3 schema/validate_test_cases.py`
  (25件)を再実行し、いずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: 同種のCSSのみのビフォーアフター/画面モックアップ方針を
  course-set-pasha(SNS投稿プレビュー)・kura-pasha(新規制作/修理2パターン)・
  line-reservation-ai(LINEトーク画面)へも横展開できるか、各venture側で個別に検討する。
- 最終更新: 2026-10-02 05:00 UTC(フェーズ290: ヒーローのビフォーアフターを
  テキストプレースホルダーからCSSのみのモックアップ〈手書き風メモ→整形済み文書〉に
  差し替え、画像制作ツール未決定の課題を解消。外部依存・アカウント作成なし。
  コード変更なし、テスト653件・schema検証25件いずれもパス)
- フェーズ291(2026-10-02 07:00 UTC): landing-page/index.htmlとlanding-page-copy-draft.md
  との間のクロスファイル整合性を監査したところ、FAQセクションに記載漏れを発見した。
  landing-page-copy-draft.mdのFAQ案はフェーズ165(LINEブロックと解約の別手続き)・
  フェーズ205(複数職人の契約単位)・フェーズ242(管理会社向けプラン案内)で順次
  3問が追加され計6問になっていたが、landing-page-wireframe.mdのテキストワイヤー
  フレーム・landing-page/index.html(フェーズ継続・2026-10-01 22:00 UTC作成)の
  いずれも最初の3問(フランチャイズ加盟・写真要否・冷媒ガス/電気系統)のみを反映した
  まま更新されておらず、追加済みの3問が初回のLP実装ドラフト化の際に反映されていなかった。
  landing-page-copy-draft.md本文の既存の文言をそのまま転記する形で、
  landing-page/index.htmlに`<details>`要素3件を追加し、landing-page-wireframe.mdの
  ASCIIワイヤーフレームのFAQ節にも該当3問を追記して是正した(新規の文言作成・
  料金プラン等の設計変更は行っていない)。あわせてlanding-page/index.html冒頭コメント・
  landing-page-wireframe.mdの「実装状況」節に経緯を追記した。HTMLの`<details>`/`<div>`
  タグ数が開閉一致していることをPythonでの機械的カウントにより確認した。
  prototype/配下のコード変更はないため回帰確認として`python3 -m unittest discover
  -s prototype -p "test_*.py"`(653件)・`python3 schema/validate_test_cases.py`
  (25件)を再実行し、いずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし(本ドラフトはドメイン未取得・非公開のローカル静的ファイルのまま)。
  次回候補: 同種のFAQ拡充(フェーズ165・205・242相当)が他venture
  (course-set-pasha・kura-pasha・line-reservation-ai)のLP実装ドラフトにも
  反映漏れとして残っていないか、各venture側で個別に横断確認する。または
  launch-readiness-checklist.mdとpending-approval.mdの記載齟齬の定期棚卸し。
- フェーズ292(2026-10-02 13:00 UTC定例更新): kura-pashaフェーズ204(2026-10-02 12:00 UTC)が
  発見・是正した「legal-notices-draft.mdに決済代行サービス選定が未着手との記載が残っている」
  記載漏れについて、「次回候補」で指示された横展開確認を本ventureでも実施した。本venture
  では「前提・未確定事項」節・支払方法欄・1節の加盟店契約に関する注記はフェーズ237で
  既にStripe確定済みの記載へ是正済みだったが、「次のステップ候補」節の1行のみフェーズ237の
  是正から取り残され、旧い「決済代行サービスの選定を行い支払方法欄を具体化する」という
  記載のままになっていたことを発見・是正した。コード(prototype/)の変更はないため回帰確認
  として`python3 -m unittest discover -s prototype -p "test_*.py"`(653件)・`python3
  schema/validate_test_cases.py`(25件)を再実行し、いずれもパスすることを確認した。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: 他venture・アイデア領域の前進。
- フェーズ293(2026-10-02 14:00 UTC定例更新): フェーズ237以降、4venture間で軽微な文書
  記載漏れの発見→是正→横展開確認を連鎖的に繰り返してきたことを棚卸しし、
  launch-readiness-checklist.mdに「重複作業の抑制方針」節を追加した。承認待ち事項
  1〜4(LINE公式アカウント・Stripeアカウント・Cloud Scheduler・Googleフォーム、
  いずれも外部サービス側の設定が前提)は本venture側の設計・実装・テストでは解消
  できない状態まで前進済みであり、実質的な変更を伴わない横展開確認フェーズは
  これ以上追加しない方針とした。コード変更なし、回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(653件)・`python3
  schema/validate_test_cases.py`(25件)を再実行し、いずれもパスすることを確認した。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの追記なし。
  次回候補: 承認待ち事項1〜4のいずれかが承認されるまでは、他venture・アイデア領域
  (ideas.md・presentations.md)の前進を優先する。
- 最終更新: 2026-10-02 14:00 UTC(フェーズ293: 上記の重複作業抑制方針の追加。
  コード変更なし、テスト653件・schema検証25件いずれもパス)
- フェーズ294(2026-10-07 11:00 UTC定例更新): フェーズ293の「承認待ち事項1〜4のいずれかが
  承認されるまでは他venture・アイデア領域の前進を優先する」方針を見直し、line-reservation-ai
  フェーズ続き297・kura-pashaフェーズ209が行った「承認不要な範囲での実Firestore接続アダプタの
  先行設計」と同種の前進を本ventureにも横展開した。`prototype/user_id_linking.py`の
  `LinkingCodeStoreProtocol`(`pending_links/{code}`、save/get/delete/itemsの4メソッド)・
  `UserProfileStoreProtocol`(`user_profile/{user_id}`、20件超のget/setメソッド)のうち、
  本venture側には実Firestore接続アダプタの設計が一件も存在していなかったことを確認し、
  メソッド数が少なく1ドキュメント1エントリの単純な構造の`LinkingCodeStoreProtocol`に
  限定して具象クラス`FirestorePendingLinkStore`を設計した
  (firestore-provider-adapter-design.md新規作成)。`save`/`get`/`delete`はドキュメント
  単位の読み書き、`items()`(期限切れパージ用)は`pending_links`コレクション全体の
  `stream()`で実装する方針、`get()`の例外時は「未発見」(None)に合流させる方針(no-op系
  の`set_*`とは非対称)、書き込みは`set()`(使い切りトークンのため部分マージ不要)で行う
  方針を整理した。メソッド数が多い`UserProfileStoreProtocol`は一度に設計すると検討が
  発散するため対象外とし、次回候補として個別に残した(kura-pashaフェーズ209と同じ区切り方)。
  コード変更はなく、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(653件、変更なし)・`python3 schema/validate_test_cases.py`(25件、
  変更なし)を再実行し、いずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合はその
  着手を最優先、(2)`UserProfileStoreProtocol`の実Firestore接続アダプタ設計(関連する
  薄いProtocol群単位で段階的に範囲を区切ることを検討)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-07 11:00 UTC(フェーズ294: `LinkingCodeStoreProtocol`の実Firestore
  接続アダプタ`FirestorePendingLinkStore`をfirestore-provider-adapter-design.mdに
  新規設計。コード変更なし、テスト653件・schema検証25件いずれもパス)
- フェーズ295(2026-10-07 18:00 UTC定例更新): フェーズ294の次回候補(2)に着手し、
  `UserProfileStoreProtocol`(20件超のget/setメソッド)の実Firestore接続アダプタ設計を、
  kura-pashaフェーズ209と同じ「最小の関連グループから着手する」方針で開始した。本フェーズは
  (1)基盤3メソッド(`save`/`get`/`exists`、他の全get/setメソッドの前提となる
  `_doc_ref(user_id)`ヘルパーを含む)、(2)Stripe顧客IDグループ(`set_stripe_customer_id`/
  `get_user_id_by_stripe_customer_id`/`get_stripe_customer_id`)の2グループに限定し、
  `FirestoreUserProfileStore`を`firestore-provider-adapter-design.md`5節に新規設計した。
  Stripe顧客IDの逆引きは`user_profile`コレクション全体へのクエリではなく専用の逆引き
  コレクション`stripe_customer_index/{stripe_customer_id}`を`WriteBatch`で同時書き込みする
  方式を採用し、`InMemoryUserProfileStore`が逆引き用の別辞書を持つ既存設計と対応させた。
  残りのグループ(trial系・payment_failure系・current_plan_id・is_following+
  all_user_ids・owner_notified_at系4種・event_time系4種)は6節に次回候補として残した。
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(653件、変更なし)・`python3 schema/validate_test_cases.py`(25件、
  変更なし)を再実行し、いずれもパスすることを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合はその
  着手を最優先、(2)`UserProfileStoreProtocol`の残りのグループ(上記6種)の実Firestore
  接続アダプタ設計を1グループずつ継続、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-07 18:00 UTC(フェーズ295: `UserProfileStoreProtocol`の基盤3メソッド
  (save/get/exists)+Stripe顧客IDグループの実Firestore接続アダプタ`FirestoreUserProfileStore`
  をfirestore-provider-adapter-design.md 5節に新規設計。コード変更なし、
  テスト653件・schema検証25件いずれもパス)
- フェーズ296(2026-10-07 21:00 UTC定例更新): フェーズ295の次回候補(2)を受け、
  `UserProfileStoreProtocol`の残りのグループのうちtrial系(`set_trial_start_at`/
  `set_trial_end_notified_at`/`set_upgraded_at`/`increment_trial_generation_count`/
  `increment_trial_unit_count`/`get_trial_unit_count`、計6メソッド)の実Firestore接続
  アダプタ設計を`firestore-provider-adapter-design.md`7節に新規追加した。設計の過程で、
  `increment_trial_generation_count`・`increment_trial_unit_count`の`InMemoryUserProfileStore`
  実装(user_id_linking.py 585〜597行目)が、kura-pashaフェーズ212で発見・是正された
  `UsageCounterStoreProtocol.check_and_increment_usage()`と同種の「get→ローカル変数で
  +1→set」構成であり、Firestore接続時に同じ並行書き込み競合(加算の取り落とし)を
  再現しうることを確認した。対応方針として、kura-pashaが採った`@firestore.transactional`
  方式(月替わりリセットという条件分岐を伴うため必要だった)ではなく、条件分岐のない単純な
  加算のみである本グループにはFirestoreの`Increment`センチネル(フィールド変換による
  サーバー側加算)を採用し、クライアント側read-modify-writeを完全に排除する設計とした
  (書き込み直後の`get()`再読込には「自分の加算分だけを反映した値」を厳密には保証しない
  限界が残るが、値の欠落は発生しないため許容する旨を7.3節に明記)。コード変更なし、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(653件、
  変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を再実行し、
  いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合はその着手を最優先、
  (2)`UserProfileStoreProtocol`の残りのグループ(payment_failure系・current_plan_id・
  is_following+all_user_ids・owner_notified_at系4種・event_time系4種)の実Firestore
  接続アダプタ設計を継続、(3)本フェーズで確認したread-modify-write構成を他venture
  (course-set-pasha・line-reservation-ai・forklift-pasha)の同種カウンタ系Protocolが
  持っていないか横展開確認、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-07 21:00 UTC(フェーズ296: `UserProfileStoreProtocol`のtrial系
  グループ〈6メソッド〉の実Firestore接続アダプタ設計を7節に新規追加。2つの
  `increment_*`メソッドにFirestoreの`Increment`センチネルを採用しクライアント側
  read-modify-writeを排除。コード変更なし、テスト653件・schema検証25件いずれもパス)
- フェーズ297(2026-10-08 03:00 UTC定例更新): フェーズ296の次回候補(2)を受け、
  残りのグループのうちpayment_failure系4フィールド
  (`payment_failure_detected_at`・`payment_suspended_at`・
  `payment_failure_reminder_sent_at`・`payment_failure_detection_notified_at`)の
  実Firestore接続アダプタ設計を`firestore-provider-adapter-design.md` 9節に新規追加した。
  本グループはいずれも`Optional[datetime]`の単純な読み書きのみで、7節のtrial系2メソッド
  (`increment_*`)と異なり現在値を見てから計算する操作を持たないため、Firestore接続時の
  read-modify-write競合リスク自体が存在しないことを確認した(横展開確認の対象外である旨を
  9.3節に明記)。コード変更なし、回帰確認として`python3 -m unittest discover -s prototype
  -p "test_*.py"`(653件、変更なし)・`python3 schema/validate_test_cases.py`(25件、
  変更なし)を再実行し、いずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合はその
  着手を最優先、(2)`UserProfileStoreProtocol`の残りのグループ(current_plan_id・
  is_following+all_user_ids・owner_notified_at系4種・event_time系4種)の実Firestore
  接続アダプタ設計を継続(owner_notified_at系4種は本フェーズと同種の単純な読み書きのみで
  次に着手しやすい候補)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-08 03:00 UTC(フェーズ297: `UserProfileStoreProtocol`の
  payment_failure系グループ〈4フィールド・8メソッド〉の実Firestore接続アダプタ設計を
  9節に新規追加。read-modify-write競合リスクが存在しないことを確認。コード変更なし、
  テスト653件・schema検証25件いずれもパス)
- フェーズ298(2026-10-08 09:00 UTC定例更新): フェーズ297の次回候補(2)を受け、
  残りのグループのうちowner_notified_at系2フィールド
  (`blocked_but_billing_owner_notified_at`・`payment_suspension_owner_notified_at`、
  計4メソッドget/set)の実Firestore接続アダプタ設計を`firestore-provider-adapter-design.md`
  11節に新規追加した。本グループは9節のpayment_failure系と同じ「現在値を見てから計算する
  操作を持たない単純なOptional[datetime]の読み書きのみ」の構成であり、設計も9節の4メソッドと
  完全に同型(`_doc_ref(user_id)`上の`merge=True`部分更新+`get()`経由の単純読み取り)である
  ことを確認し、read-modify-write競合リスクが存在しないことを11.3節に明記した。コード変更
  なし、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(653件、
  変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を再実行し、
  いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合はその着手を最優先、
  (2)`UserProfileStoreProtocol`の残りのグループ(current_plan_id・is_following+
  all_user_ids・event_time系4種)の実Firestore接続アダプタ設計を継続(current_plan_idは
  型がOptional[str]である点を除き9節・11節と同型のため次に着手しやすい候補、
  is_following+all_user_idsは`all_user_ids()`という全件走査系メソッドを含み設計が
  やや複雑になる見込み)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-08 09:00 UTC(フェーズ298: `UserProfileStoreProtocol`の
  owner_notified_at系グループ〈2フィールド・4メソッド〉の実Firestore接続アダプタ設計を
  11節に新規追加。read-modify-write競合リスクが存在しないことを確認。コード変更なし、
  テスト653件・schema検証25件いずれもパス)
- フェーズ299(2026-10-09 00:00 UTC定例更新): フェーズ298の次回候補(2)を受け、
  残りのグループのうち`current_plan_id`(1フィールド・2メソッドget/set)の実Firestore
  接続アダプタ設計を`firestore-provider-adapter-design.md` 13節に新規追加した。
  9節・11節と同じ「現在値を見てから計算する操作を持たない単純な読み書きのみ」の構成で
  あり、型が`Optional[datetime]`ではなく`Optional[str]`である点を除けば設計は完全に
  同型であることを確認した。`stripe_dispatch.py`側の無駄な`set`を避ける最適化
  (読んだ値と異なる場合のみ書き込む)が正当性に影響しないことも13.3節で確認した。
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype
  -p "test_*.py"`(653件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を再実行し、いずれもパスすることを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合は
  その着手を最優先、(2)`UserProfileStoreProtocol`の残りのグループ(is_following+
  all_user_ids・event_time系4種)の実Firestore接続アダプタ設計を継続(is_following+
  all_user_idsは`all_user_ids()`という全件走査系メソッドを含み設計がやや複雑になる
  見込み)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-09 00:00 UTC(フェーズ299: `UserProfileStoreProtocol`の
  `current_plan_id`の実Firestore接続アダプタ設計を13節に新規追加。read-modify-write
  競合リスクが存在しないことを確認。コード変更なし、テスト653件・schema検証25件
  いずれもパス)
- フェーズ300(2026-10-09 10:00 UTC定例更新): フェーズ299の次回候補(2)を受け、
  残りのグループのうち`is_following`+`all_user_ids`(2フィールド・3メソッド
  `get_is_following`/`set_is_following`/`all_user_ids`)の実Firestore接続アダプタ設計を
  `firestore-provider-adapter-design.md` 15節に新規追加した。`get_is_following`/
  `set_is_following`自体は9節・11節・13節と同型の単純な読み書きだが、`all_user_ids()`は
  本`UserProfileStoreProtocol`グループでは初めての`user_profile`コレクション全体の
  列挙系メソッドであるため、2節・3節で設計した`LinkingCodeStoreProtocol.items()`
  (`pending_links`コレクション全体の`stream()`)と同じ論点(走査コスト・列挙順序への
  非依存)を踏襲して設計した。`set_is_following`の`merge=True`書き込みが
  `InMemoryUserProfileStore`のno-op契約と厳密には一致しない(存在しないドキュメントを
  新規作成してしまう)点も検討したが、5節で確立した`merge=True`方針に最初から内在する
  既知の差分であり、呼び出し元(LINE Platformのフォロー/アンフォローWebhook想定)が
  常に連携済みユーザーのみを対象とするため実害なしと判断した。コード変更なし、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(653件、
  変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を再実行し、
  いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合はその着手を
  最優先、(2)`UserProfileStoreProtocol`の残りのグループ(event_time系4種)の実
  Firestore接続アダプタ設計を継続、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-09 10:00 UTC(フェーズ300: `UserProfileStoreProtocol`の
  `is_following`+`all_user_ids`グループの実Firestore接続アダプタ設計を15節に新規追加。
  `all_user_ids()`の列挙コスト・順序非依存を検討。コード変更なし、テスト653件・
  schema検証25件いずれもパス)
- フェーズ301(2026-10-09 16:00 UTC定例更新): フェーズ300の次回候補(2)を受け、
  `UserProfileStoreProtocol`の残りグループだった`event_time`系4種
  (`subscription_state_event_time`・`payment_failure_state_event_time`・
  `checkout_session_completed_event_time`・`subscription_updated_event_time`、
  各get/set計8メソッド)の実Firestore接続アダプタ設計を`firestore-provider-adapter-
  design.md`17節に新規追加した。これで`UserProfileStoreProtocol`の全7グループの設計が
  完了した(`_profile_to_dict`/`_profile_from_dict`ヘルパー自体の実装を除く)。
  4フィールドはいずれもStripe Webhookの配信順序ガードの基準線としてのみ使われ、
  `get_*`が接続エラーで`None`を返すとガードが「記録済み時刻未設定」扱いとなり無条件適用に
  倒れる(9節で確立した「処理を止めない方向の安全側」と同方向)ことを17.3節で確認した。
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(653件、変更なし)・`python3 schema/validate_test_cases.py`(25件、
  変更なし)を再実行し、いずれもパスすることを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合はその
  着手を最優先、(2)`_profile_to_dict`/`_profile_from_dict`ヘルパーの具体的な実装、
  (3)本designでは未対象の他Protocolの実Firestore接続アダプタ設計、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-09 16:00 UTC(フェーズ301: `UserProfileStoreProtocol`の
  event_time系4種〈8メソッド〉の実Firestore接続アダプタ設計を17節に新規追加し、
  全7グループの設計が完了。コード変更なし、テスト653件・schema検証25件いずれもパス)
- フェーズ302(2026-10-09 23:00 UTC定例更新): フェーズ301の次回候補(2)を受け、5節の
  `save()`/`get()`以来プレースホルダーとして名前のみ参照されていた`_profile_to_dict`/
  `_profile_from_dict`ヘルパーの具体的な設計を`firestore-provider-adapter-design.md`
  19節に新規追加した。`UserProfile`がネストしたdataclass・list/dict型フィールドを
  持たないフラットな22フィールド構成であることから、`dataclasses.asdict()`ではなく
  `dataclasses.fields()`+`getattr`の素朴なループで`_profile_to_dict`を実装し、
  `_profile_from_dict`は`UserProfile(**data)`でそのまま復元する設計とした。最大の
  着眼点は、フェーズ167(`is_following`追加)等より前に`save()`で作成された既存
  ドキュメントには後から追加されたフィールドのキー自体が存在しないが、Firestoreの
  `snapshot.to_dict()`は存在するキーのみを返すため`UserProfile(**data)`がdataclass
  自身の既定値に自動的にフォールバックし、明示的なバックフィル処理なしに9節〜17節の
  全フィールド追加履歴と後方互換することを19.3節で確認した点である。あわせて、
  9節以降の個別`set_*`が使うキー名(dataclass属性名そのまま)と`_profile_to_dict`が
  生成するキー名が完全に一致することも確認し、`save()`後に個別`set_*`で部分更新した
  ドキュメントを`_profile_from_dict`で読み戻してもキーの不整合が起きないことを
  検証した。本節により`UserProfileStoreProtocol`(本designの対象範囲)の設計が
  完全に完了した。コード変更なし、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(653件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を再実行し、いずれもパスすることを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合は
  その着手を最優先、(2)本designでは未対象の他Protocol(`SubscriptionDeletionCandidate
  StoreProtocol`等)の実Firestore接続アダプタ設計、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-09 23:00 UTC(フェーズ302: `_profile_to_dict`/`_profile_from_dict`
  ヘルパーの実装設計を19節に新規追加し、`UserProfileStoreProtocol`の設計が完全に完了。
  コード変更なし、テスト653件・schema検証25件いずれもパス)
- フェーズ303(2026-10-10 00:00 UTC定例更新): フェーズ302の次回候補(2)を受け、本design
  未対象の他Protocolの実Firestore接続アダプタ設計に着手した。対象クラス名を
  `prototype/deletion_candidate.py`で確認したところ、18節・20節の記載
  「`SubscriptionDeletionCandidateStoreProtocol`」は正式名
  `ProfileDeletionCandidateStoreProtocol`の誤記であったことが判明し、本フェーズで
  是正した。設計の過程で、本Protocolが対象とする`deletion_candidate_at`・
  `deletion_candidate_state_event_time`の2フィールドが`UserProfile`dataclass
  (`user_id_linking.py`)に存在せず、`InMemoryUserProfileStore`も該当メソッドを
  実装していないこと(`deletion_candidate.py`は自前の別スタブ
  `InMemoryProfileDeletionCandidateStore`を使っている)を発見した。9節・13節・15節
  までの他の薄いProtocolとは異なりInMemory実装の段階で既に`UserProfileStoreProtocol`
  から分離しているというずれだが、Protocol自身のdocstringが述べる設計意図(同一
  `user_profile`ドキュメント)を優先し、`FirestoreUserProfileStore`に5メソッドを
  追加する設計を`firestore-provider-adapter-design.md`21節として新規追加した。
  `all_user_ids()`は15節の既存実装をそのまま再利用できることも確認した。発見した
  ずれの解消(`UserProfile`への2フィールド追加・`InMemoryUserProfileStore`の統合)は
  既存呼び出し経路への影響確認が先に必要と判断し、次回候補に残した。コード変更なし、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (653件、変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を
  再実行し、いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント
  作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合はその着手を
  最優先、(2)`UserProfile`への`deletion_candidate_at`等2フィールド追加・
  `InMemoryUserProfileStore`統合の実装(本フェーズで発見したずれの解消)、
  (3)course-set-pasha側の`deletion_candidate.py`(フェーズ91)が同種のProtocol分離を
  抱えているかのcross-venture parity確認、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-10 00:00 UTC(フェーズ303: `ProfileDeletionCandidateStoreProtocol`
  〈旧記載の誤記を是正〉の実Firestore接続アダプタ設計を21節に新規追加。設計過程で
  `UserProfile`dataclassに対応フィールドが存在せずInMemory実装が別スタブに分離している
  ずれを発見し、次回候補として記録した。コード変更なし、テスト653件・schema検証25件
  いずれもパス)
- フェーズ304(2026-10-10 09:00 UTC定例更新): フェーズ303の次回候補(3)を受け、
  course-set-pasha/prototype/deletion_candidate.py(フェーズ91)がaircon-pashaと
  同種のProtocol分離を抱えているかのcross-venture parity確認を実施し、
  firestore-provider-adapter-design.md 22節に結論を記録した。course-set-pasha側の
  `ProfileDeletionCandidateStoreProtocol`はクラス構成・docstringともに本venture
  (21.1節)と同型だが、`UserProfile`dataclass・`InMemoryUserProfileStore`
  (application_form_submission_flow.py)を確認した結果、そちらも対応フィールドを
  保持せず常に別ストア`InMemoryProfileDeletionCandidateStore`を使う設計であり、
  フェーズ91時点から一貫して分離を選択していることを確認した。したがって21.2節で
  発見した「design docの記載〈統合済みのはず〉と実装〈別ストアに分離〉のずれ」は
  aircon-pasha固有の設計記載の誤りであり、course-set-pashaへの横展開是正は不要と
  判断した。コード変更なし、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(653件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を再実行し、いずれもパスすることを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合は
  その着手を最優先、(2)21.4節「コード側の是正」(`UserProfile`への
  `deletion_candidate_at`等2フィールド追加・`InMemoryUserProfileStore`統合)の実装
  (既存呼び出し経路`deletion_candidate.py`・`deletion_candidate_final_confirmation.py`・
  `blocked_but_billing_candidates.py`・`stripe_webhook.py`・`subscription_plan_sync.py`・
  `payment_failure.py`・`stripe_dispatch.py`への影響範囲の精査から着手)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-10 09:00 UTC(フェーズ304: course-set-pasha側の
  `ProfileDeletionCandidateStoreProtocol`分離状況のcross-venture parity確認を実施。
  course-set-pashaはフェーズ91時点から一貫して分離を選択しており、21.2節の「ずれ」は
  aircon-pasha固有の設計記載の誤りと判断、横展開是正は不要と結論。コード変更なし、
  テスト653件・schema検証25件いずれもパス)
- フェーズ305(2026-10-10 16:00 UTC定例更新): フェーズ304の次回候補(2)を受け、
  `UserProfile`(user_id_linking.py)へ`deletion_candidate_at`・`deletion_candidate_
  state_event_time`の2フィールドを追加し、`UserProfileStoreProtocol`/
  `InMemoryUserProfileStore`に対応するget/setメソッドを実装した
  (`all_user_ids()`は既存メソッドを再利用)。`resolve_linking_code()`の再連携時引き継ぎ
  処理にも2フィールドを追加し、他の「不変フィールドではない」系フィールドと同じ扱いに
  揃えた。影響範囲の精査(次回候補(2)で指示された7ファイル: deletion_candidate.py・
  deletion_candidate_final_confirmation.py・blocked_but_billing_candidates.py・
  stripe_webhook.py・subscription_plan_sync.py・payment_failure.py・stripe_dispatch.py)
  の結果、実際に書き換えが必要だったのは`stripe_webhook.py`の
  `get_stripe_runtime_dependencies()`のみであることを確認した(他6ファイルは
  `ProfileDeletionCandidateStoreProtocol`/構造的Protocolを介して`store`引数を
  受け取るだけで、具象クラスに依存していないため無変更で動作する)。同ファクトリの
  `"store"`キーが生成していた独立インスタンス`InMemoryProfileDeletionCandidateStore()`を
  `user_profile_store`と同一インスタンスへ差し替え、design意図どおり同一
  `user_profile`ドキュメント内のフィールドとして扱う構成に揃えた(`InMemoryProfileDeletion
  CandidateStore`クラス自体はdeletion_candidate.py単体テスト群がそのまま使い続けるため
  削除せず維持)。新規テストとしてtest_user_id_linking.pyに
  `InMemoryUserProfileStoreDeletionCandidateFieldTest`(5件: 既定値None・set/get・
  None設定でクリア・不明user_idでno-op・再連携時の引き継ぎ)、test_stripe_webhook.pyに
  `GetStripeRuntimeDependenciesDeletionCandidateStoreTest`(2件: `store`と
  `user_profile_store`が同一インスタンスであることの確認、`customer.subscription.
  deleted`受信後に書き込まれた`deletion_candidate_at`が`user_profile_store`からも
  同じ値で読めることの回帰確認)を追加し、計7件増加。`python3 -m unittest discover -s
  prototype -p "test_*.py"`(660件、+7)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)いずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合は
  その着手を最優先、(2)他venture(kura-pasha・forklift-pasha・line-reservation-ai等)に
  本フェーズと同種の「design docの記載〈統合済みのはず〉と実装〈別ストアに分離〉の
  ずれ」が存在するかのcross-venture parity確認、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-10 16:00 UTC(フェーズ305: `UserProfile`へ`deletion_candidate_at`等
  2フィールドを追加し`InMemoryUserProfileStore`を`ProfileDeletionCandidateStoreProtocol`
  に統合、`get_stripe_runtime_dependencies()`の`store`を`user_profile_store`と同一
  インスタンスへ差し替え。フェーズ303で発見した設計とのずれを解消。テスト660件
  (+7)・schema検証25件いずれもパス)
- フェーズ306(2026-10-10 22:00 UTC定例更新): フェーズ305の次回候補(2)を受け、他venture
  (kura-pasha・forklift-pasha・line-reservation-ai)にフェーズ303〜305で見つかった
  「`UserProfile`相当のdeletion_candidate_at等フィールドが別ストアに分裂している」
  パターンと同種のずれが存在するか調査した。line-reservation-aiは既にフェーズ続き310
  (2026-10-10 11:00 UTC、本README該当箇所参照)で`deletion_candidate.py`相当の
  モジュール自体が存在しない(店舗単位モデルのため該当機能が無い)と結論済みのため
  再調査は行わなかった。kura-pashaは`stripe_webhook.py`のコメント(143行目)で
  course-set-pasha/aircon-pasha型の`subscription_canceled_at`・`deletion_candidate_at`
  分離設計ではなく、単一enumフィールド`subscription_status`で状態を表現する
  別設計を採用していることを確認し、deletion_candidate_at等の個別フィールドを
  複数ストアに分裂させるという本パターン自体が構造的に発生しない設計であることを
  確認した。forklift-pashaはStripe連携用のプロトタイプコード(`stripe_webhook.py`等)
  自体がまだ存在せず(Stripeアカウント開設が2026-10-06 22:00 UTC記載分で承認待ちの
  ため未着手)、deletion_candidate相当の機能も存在しないため本パターンは適用対象外
  であることを確認した。以上により、本パターンの横展開是正はaircon-pasha(フェーズ305で
  解消済み)・course-set-pasha(フェーズ91時点から統合済みと既確認)以外では不要と
  結論した。コード変更なし、回帰確認として`python3 -m unittest discover -s prototype
  -p "test_*.py"`(660件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を再実行し、いずれもパスすることを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された場合は
  その着手を最優先、(2)他venture・アイデア領域の前進。
- フェーズ307(2026-10-11 04:00 UTC定例更新): フェーズ306の次回候補(2)を受け本venture
  自体の点検を行い、`deletion_candidate_final_confirmation.py`(フェーズ278)が
  モジュールdocstring上「対象user_id一覧・is_followingの実際の読み取りは呼び出し側
  (Cloud Scheduler経由の月次バッチ)が行う想定」としたまま、その呼び出し側(store
  wiring)自体が未実装で、`send_deletion_candidate_final_confirmations()`が要求する
  `DeletionConfirmationStateWriter`を満たす実ストアも存在しない(`UserProfile`に
  対応フィールドが無い)ギャップを発見した。フェーズ303〜305で発見・解消した
  `ProfileDeletionCandidateStoreProtocol`のギャップと同種のもの。`UserProfile`へ
  `deletion_confirmation_sent_at`・`deletion_confirmation_unreachable_at`の2フィールドを
  追加し`InMemoryUserProfileStore`に対応するget/set 4メソッドを実装、
  `deletion_candidate_final_confirmation.py`に`build_deletion_candidate_confirmation_
  states()`・`run_due_deletion_candidate_final_confirmations(store, now, push_client)`を
  追加して`deletion_candidate.list_deletion_candidates()`からの状態組み立て→送信までを
  1本の関数として実行可能にした。詳細はfirestore-provider-adapter-design.md 23節・
  data-retention-policy.md「削除候補化後の最終確認」節参照。テスト10件追加(prototype全
  670件)・schema検証25件いずれもパス。実Cloud Scheduler作成・実LINE Push API接続は
  引き続きオーナー承認待ちのため新規配線は行っていない(新規の承認待ち事項ではない)。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項1〜4のいずれかが
  オーナーから承認された場合はその着手を最優先、(2)`run_due_deletion_candidate_final_
  confirmations()`を呼び出す月次Cloud Schedulerエントリポイントの設計、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-11 04:00 UTC(フェーズ307: 上記参照)
- フェーズ308(2026-10-11 13:00 UTC定例更新): フェーズ307の次回候補(2)に対応し、
  `run_due_deletion_candidate_final_confirmations()`を実際に起動するCloud Scheduler構成を
  trial-end-scheduler-design.md・payment-failure-reminder-scheduler-design.mdと同じ型式で
  設計した(deletion-candidate-final-confirmation-scheduler-design.md新規作成)。
  他の日次バッチ群と異なり削除候補化自体が数ヶ月単位で発生する事象であるため月次1回
  (暫定JST 05:00、他venture日次バッチ〈04:00台〉と重ならない時間帯)を暫定案とし、
  `route_deletion_candidate_confirmation()`が返すLINE_PUSH/MARK_UNREACHABLEの2経路分岐を
  Cloud Function側がそのままログ出力のみで受け取る構成とした(連絡不能候補への対応は
  deletion_candidate_final_confirmation.pyのモジュールdocstring記載のとおり「オーナーが
  対話セッションで個別に削除可否を判断する」運用のため、自動のオーナーLINE通知は
  今回は設けず、必要であれば連絡不能件数が一定数を超えた場合のダイジェスト通知を
  次回以降の課題として記載した)。コード変更は行わず設計doc新設のみのため、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(660件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を再実行し、いずれもパスする
  ことを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし(実Cloud Scheduler作成自体は
  2026-09-27 10:00 UTC記載分に本月次バッチも同種の追加ジョブとして含まれる想定であり、
  新たな承認待ち事項ではない)。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから
  承認された場合はその着手を最優先、(2)`prototype/cloud_function_send_deletion_
  candidate_final_confirmations.py`相当の薄いエントリポイント(実Firestore接続の
  `user_profile_store`・実LINE Push Clientを組み立てる依存ファクトリ関数)の実装、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-11 13:00 UTC(フェーズ308: 上記参照)
- 最終更新: 2026-10-11 04:00 UTC(フェーズ307: 上記参照)
- フェーズ309(2026-10-11 19:00 UTC定例更新): フェーズ308の次回候補(2)に対応し、
  `run_due_deletion_candidate_final_confirmations()`を実際に起動する薄いCloud
  Functionsエントリポイントを実装した(`prototype/cloud_function_send_deletion_
  candidate_final_confirmations.py`新規作成)。本venture自身の`cloud_function_
  webhook.py`・line-reservation-aiの`conversation_event_processor_assembly.py`と
  同じ「本体は依存注入でテスト可能、`main(request)`だけが実`functions_framework`
  リクエストオブジェクトを扱う薄い配線」構成を踏襲した。`get_deletion_candidate_
  final_confirmation_runtime_dependencies()`は、実Firestore接続・実LINE Push
  Message API接続がいずれも実GCPプロジェクト・実LINE公式アカウント開設後でなければ
  構築できないため(オーナー承認待ち、pending-approval.md参照)、
  `cloud_function_webhook.get_runtime_dependencies()`と同じ考え方で検証用の
  `InMemoryUserProfileStore`・`InMemoryLinePushClient`を返す設計とした。本関数は
  Cloud Scheduler(月次・暫定JST 05:00、deletion-candidate-final-confirmation-
  scheduler-design.md参照)がHTTPトリガーとして起動する想定のため、Stripe/LINE
  Webhookと異なりリクエストのbody・署名ヘッダのいずれも参照せず、常に200を返す設計
  とした(失敗〈failed〉が残っても次回起動時に自然に再試行される既存design方針のため、
  5xxでのリトライ誘導は不要と判断)。`test_cloud_function_send_deletion_candidate_
  final_confirmations.py`を新規作成しテスト5件(依存ファクトリがInMemory実装を返す
  こと・呼び出しごとに新規インスタンスを返すこと・その出力が`run_due_deletion_
  candidate_final_confirmations()`にそのまま渡せること、`main()`が常に200/"OK"を
  返すこと・連続呼び出しでも例外が伝播しないこと)を追加、全5件パス。回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(675件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を再実行し、いずれも
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし(実Cloud Scheduler
  作成・実Firestore/LINE接続自体は既存の承認待ち事項の範囲内であり、新たな承認待ち
  事項ではない)。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから承認された
  場合はその着手を最優先、(2)他venture(course-set-pasha・kura-pasha・
  line-reservation-ai・forklift-pasha)に同種の「薄いCloud Functionsエントリポイント
  未実装のスケジューラ本体」が残っていないかの横断点検、(3)他venture・アイデア領域の
  前進。
- 最終更新: 2026-10-11 19:00 UTC(フェーズ309: `prototype/cloud_function_send_
  deletion_candidate_final_confirmations.py`を新設し、`run_due_deletion_candidate_
  final_confirmations()`を起動する薄いCloud Functionsエントリポイントを実装。
  テスト5件追加、全675件パス)
- フェーズ310(2026-10-12 15:00 UTC定例更新): フェーズ309の次回候補(2)を受け、他4
  venture(course-set-pasha・kura-pasha・line-reservation-ai・forklift-pasha)に
  「スケジューラから呼ばれる`run_due_*`等の本体関数に対応する薄いCloud Functions
  エントリポイント(`cloud_function_*.py`)が未実装のまま残っていないか」の横断点検を
  実施した(コード変更なし、確認作業のみ)。各venture `prototype/`配下で`run_due_`
  プレフィックスおよびスケジューラ的な命名(`run_daily_*`等)の関数定義を検索し、
  対応する`cloud_function_*.py`の存在を照合した結果、course-set-pasha(`run_due_
  payment_failure_reminders`→`cloud_function_send_payment_failure_reminders.py`、
  `run_due_payment_suspension_owner_notifications`→対応ファイル、`run_due_trial_
  end_notifications`→対応ファイル、いずれもフェーズ304等で既に是正済み)・
  kura-pasha(`run_daily_workshop_checks`→`cloud_function_run_daily_workshop_
  checks.py`)・forklift-pasha(`run_due_trial_end_emails`→`cloud_function_send_
  trial_end_emails.py`、フェーズ139以前に実装済み)はいずれも薄いエントリポイントが
  既に存在し欠落なしと確認した。line-reservation-aiは`run_due_*`という命名の関数が
  存在せず、`cloud_function_send_dormant_notifications.py`等の各Cloud Functions
  ファイル自身が`send_dormant_notifications()`等の本体ロジックを直接定義する構成
  (本体とエントリポイントを分離しない設計)を採用しており、aircon-pasha等が踏襲する
  「本体を別関数に分離し`main(request)`だけが薄い配線を担う」構成とは異なるアーキ
  テクチャだが、いずれの通知経路にも未配線のまま取り残された本体関数は見つからず、
  これも欠落ではないと判断した。したがってフェーズ309時点で懸念されていた「薄い
  Cloud Functionsエントリポイント未実装のスケジューラ本体」の横展開は、aircon-pasha
  自身(フェーズ309で是正済み)以外のventureには残っていないことを確認した。回帰
  確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(675件、
  変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を再実行し、
  いずれもパスすることを確認した。承認が必要なアクションは今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項1〜4のいずれかが
  オーナーから承認された場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-10-12 15:00 UTC(フェーズ310: 他4ventureの「薄いCloud Functions
  エントリポイント未実装のスケジューラ本体」横断点検を実施し、いずれも欠落なしと
  確認。コード変更なし、テスト675件・schema検証25件いずれもパス)
- フェーズ311(2026-10-13 05:00 UTC定例更新): line-reservation-aiフェーズ続き319
  「次回候補(2)」(aircon-pasha・course-set-pasha・kura-pashaの`deletion_candidate.py`
  関連モジュールに「連絡不能オーナーレビュー用レポート」機能が欠けていないかの横断
  点検・展開)を受け、本venture自身を確認した結果、フェーズ307で`deletion_confirmation_
  unreachable_at`フィールドの記録までは実装済みだが、このフラグ付き候補をオーナーが
  対話セッションで参照する一覧表示機能が未設計のまま残っていたことを確認した。
  deletion-candidate-unreachable-owner-review-design.mdを新規文書化し、line-
  reservation-ai版の設計方針(読み取り専用、自動削除・自動送信は一切行わない)を
  踏襲しつつ、本venture固有のストア構成(`user_profile/{user_id}`を`all_user_ids()`で
  列挙する構成)に合わせて設計した。`prototype/deletion_candidate_final_confirmation.py`
  に`UnreachableDeletionCandidate`データクラス・`UnreachableDeletionCandidateReader`
  Protocol・`list_unreachable_deletion_candidates()`・`render_unreachable_deletion_
  candidates_report()`を実装した(`InMemoryUserProfileStore`は既存メソッドでそのまま
  構造的にProtocolを満たすため、ストア側の変更は不要)。テスト6件追加、全681件パス
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証25件
  (`python3 schema/validate_test_cases.py`)いずれも変更なしでパス。本機能は読み取り
  専用ロジックのみのため新たな承認待ち事項は発生していない。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-
  approval.mdへの追記なし。次回候補: (1)承認待ち事項1〜4のいずれかがオーナーから
  承認された場合はその着手を最優先、(2)course-set-pashaの`deletion_candidate_final_
  confirmation.py`にも同種の機能を展開(kura-pashaは`deletion_candidate.py`相当の
  構成自体を持たず対象外と確認済み)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-13 05:00 UTC(フェーズ311: deletion-candidate-unreachable-
  owner-review-design.mdを新規文書化し、`deletion_candidate_final_confirmation.py`に
  `list_unreachable_deletion_candidates()`・`render_unreachable_deletion_candidates_
  report()`を実装。line-reservation-aiフェーズ続き319と同種の「連絡不能オーナー
  レビュー用レポート」機能を展開。テスト6件追加、全681件パス・schema検証25件パス)
- フェーズ312(2026-10-13 11:00 UTC定例更新): kura-pashaのfirestore-security-
  rules-draft.md(フェーズ231)「次回候補」(他venture〈aircon-pasha・course-set-
  pasha・line-reservation-ai〉への同種deny-allルール草案の横展開)を受け、本venture
  向けにfirestore-security-rules-draft.mdを新規文書化した。本venture固有の点として、
  `deletion_candidate`・`payment_failure`・`blocked_but_billing`等の状態をいずれも
  単一の`user_profile`ドキュメントへ統合する設計のため、対象コレクションは
  `user_profile`・`pending_links`・`usage_counter`の3件(kura-pashaの5件より少ない)に
  絞られた。全コレクションへの`allow read, write: if false`によるdeny-all方針・
  `match /{document=**}`での明示的な二重化はkura-pasha版の方針をそのまま踏襲し、
  実Firestoreプロジェクト作成・実デプロイ自体は引き続きオーナー承認待ちの範囲
  (pending-approval.md参照)のため行わない。コード変更なし、文書のみの追加のため
  既存テスト681件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証25件(`python3 schema/validate_test_cases.py`)いずれも変更なしで
  パスすることを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)course-set-pashaへの同種ルール草案の横展開(forklift-
  pashaはクライアント直接アクセスの有無を要個別確認のまま)、(3)他venture・アイデア
  領域の前進。
- 最終更新: 2026-10-13 11:00 UTC(フェーズ312: firestore-security-rules-draft.mdを
  新規文書化。kura-pasha版のdeny-all方針を本venture固有の3コレクション〈user_profile・
  pending_links・usage_counter〉に合わせて横展開。コード変更なし)
- フェーズ313(2026-10-13 13:00 UTC定例更新): line-reservation-aiフェーズ続き320
  (store_deletion_candidate.py)の次回候補(2)「同種の理由コード区分をaircon-pasha・
  course-set-pasha・kura-pashaの`deletion_candidate.py`にも横展開するか検討」を受け、
  本ventureに連絡不能の理由区分を追加した。本venture固有の点として、
  `route_deletion_candidate_confirmation()`がis_followingのみで経路判定し(push送信
  失敗時は`failed`に積んで次回再試行するだけで即時には連絡不能化しない、
  line-reservation-aiとの違い)、連絡不能経路は「ブロック中」の1種類のみのため、
  理由コードは`UNREACHABLE_REASON_NOT_FOLLOWING`の1件で足りた。`UserProfile`
  (user_id_linking.py)に`deletion_confirmation_unreachable_reason`フィールドを追加し、
  `UserProfileStoreProtocol`/`InMemoryUserProfileStore`に対応するget/setメソッドを追加、
  再連携時の既存フィールド引き継ぎ処理にも組み込んだ。
  `deletion_candidate_final_confirmation.py`では`send_deletion_candidate_final_
  confirmations()`がMARK_UNREACHABLE時に理由コードも書き込むよう配線し、
  `UnreachableDeletionCandidate`に`unreachable_reason`フィールド・
  `unreachable_reason_label`プロパティ(本フィールド追加前の既存候補はNoneのまま「不明」
  表示にフォールバックし後方互換を保つ、line-reservation-ai版と同じ方針)を追加、
  `render_unreachable_deletion_candidates_report()`の各行に理由ラベルを追記した。
  テスト8件追加(test_deletion_candidate_final_confirmation.py 5件・
  test_user_id_linking.py 3件)、venture全体684件全件パス
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証25件
  (`python3 schema/validate_test_cases.py`)いずれもパスすることを確認した。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)同種の理由コード横展開をcourse-set-pasha・kura-pasha
  (いずれもpush送信失敗時に即時連絡不能化する経路を持つため、line-reservation-ai同様
  2種類の理由コードが必要になる見込み)にも展開、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-13 13:00 UTC(フェーズ313: line-reservation-aiフェーズ続き320の
  次回候補を受け、連絡不能の理由区分〈`UNREACHABLE_REASON_NOT_FOLLOWING`〉を追加。
  `UserProfile`に`deletion_confirmation_unreachable_reason`フィールドを追加し、
  レポート表示に理由ラベルを追記。テスト8件追加、全684件パス・schema検証25件パス)
- フェーズ314(2026-10-13 19:00 UTC定例更新): forklift-pasha(フェーズ150)・
  kura-pasha(フェーズ234)が確立したFirestore複合インデックス集約方針(venture全体に
  分散している複合インデックス必要箇所を1ドキュメントに集約し、デプロイ可能な
  `firestore.indexes.json`を先行して書き出す)を本venture向けに横展開した。
  firestore-composite-index-plan.mdを新規文書化し、`user_profile`コレクションに必要な
  複合インデックス4件(1: `blocked_but_billing_candidates.list_blocked_but_billing_
  candidates()`の`is_following == False AND current_plan_id != null`、2:
  `payment_suspension_scheduler.select_due_payment_suspensions()`の
  `payment_suspended_at == null AND payment_failure_detected_at`範囲、3:
  `payment_failure_reminder_scheduler.select_due_payment_failure_reminders()`の
  `payment_suspended_at == null AND payment_failure_reminder_sent_at == null AND
  payment_failure_detected_at`範囲、4: `trial_end_scheduler.select_due_trial_end_
  notifications()`の`trial_end_notified_at == null AND upgraded_at == null AND
  trial_start_at`範囲)を洗い出し、`firestore.indexes.json`を先行して書き出した。
  `deletion_candidate.list_deletion_candidates()`(単一フィールド`deletion_candidate_at`
  の範囲条件のみ)は単一フィールド索引で足りるため対象外、`pending_links`・
  `usage_counter`も複合クエリが発生しないため対象外と確認した。コード変更なし、
  文書・JSON作成のみのため既存テスト684件(`python3 -m unittest discover -s prototype
  -p "test_*.py"`)・schema検証25件(`python3 schema/validate_test_cases.py`)いずれも
  変更なしでパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし(実
  デプロイ自体は既存の承認待ち事項〈実GCPプロジェクト作成・Firestore有効化〉の範囲内
  であり、新たな承認待ち事項ではない)。次回候補: (1)承認待ち事項がオーナーから承認
  された場合はその着手を最優先、(2)#4(trial_end_scheduler.py)用のCloud Functions
  エントリポイント(日次Cloud Scheduler配線)自体がまだ存在しない点の設計・実装、
  (3)course-set-pashaへの同種の複合インデックス集約の横展開、(4)他venture・アイデア
  領域の前進。
- 最終更新: 2026-10-13 19:00 UTC(フェーズ314: firestore-composite-index-plan.mdを
  新規文書化。forklift-pasha・kura-pasha版の集約方針を横展開し、`user_profile`
  コレクションに必要な複合インデックス4件〈blocked_but_billing・payment_suspension・
  payment_failure_reminder・trial_end〉を洗い出し`firestore.indexes.json`を書き出した。
  コード変更なし)
- フェーズ315(2026-10-14 00:00 UTC定例更新): フェーズ314の次回候補(2)「#4
  (trial_end_scheduler.py)用のCloud Functionsエントリポイント(日次Cloud Scheduler配線)
  自体がまだ存在しない」を受け着手した。実際にtrial_end_scheduler.py(Cloud Function E)・
  payment_failure_reminder_scheduler.py(Cloud Function F)・payment_suspension_
  scheduler.py(Cloud Function G)の3モジュールを確認した結果、候補の記載は`trial_end_
  scheduler.py`のみを挙げていたが、実際には3モジュールすべてに同じ欠落(選定・送信配線
  本体は実装済みだがCloud SchedulerからのHTTPエントリポイントが一度も実装されていない)が
  あることを確認した。これはtrial-end-scheduler-design.md・payment-failure-reminder-
  scheduler-design.mdがいずれも最初から想定していた「同一ジョブから続けて呼び出す」
  構成でもあるため、kura-pasha/prototype/daily_scheduler.py +
  cloud_function_run_daily_workshop_checks.pyと対称の構成で、新規`daily_scheduler.py`
  (3モジュールを1回の日次起動から呼び出す結合層、`payment_failure_reminder_scheduler`・
  `payment_suspension_scheduler`用に`build_*_states()`を新設)・
  `cloud_function_run_daily_checks.py`(薄いHTTPエントリポイント)を実装した。結合して
  初めて動かした際、`payment_failure_reminder_scheduler.select_due_payment_failure_
  reminders()`が猶予期間(7日)経過後の上限チェックを持たないため、「ちょうど制限モード
  移行対象になった(7日以上経過・まだ`payment_suspended_at`未設定)」ユーザーが
  payment_suspension・payment_failure_reminderの双方の抽出条件に同時に合致し、
  「制限モード移行」通知と「まもなく期限」のリマインドが同一バッチ内で二重送信されうる
  相互作用を発見した(各モジュール単独では気づかれていなかった、初めて同じバッチで
  組み合わせたことで判明した実行順序の要件)。3モジュールいずれの選定ロジック自体も
  変更せず、`run_daily_checks()`内でpayment_suspensionをpayment_failure_reminderより
  先に実行する順序とすることで(先に`payment_suspended_at`を書き込めば後続の
  reminder側の抽出条件`payment_suspended_at is None`で自然に除外される)解消した。
  テスト12件追加(test_daily_scheduler.py 7件・test_cloud_function_run_daily_checks.py
  5件、境界値ユーザーが二重送信されないことを確認するテストを含む)、venture全体696件
  全件パス(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証25件
  (`python3 schema/validate_test_cases.py`)いずれもパスすることを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし(実デプロイ自体は既存の承認待ち事項〈実GCPプロジェクト
  作成・Firestore有効化・実LINE公式アカウント開設〉の範囲内であり、新たな承認待ち事項
  ではない)。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)既存の月次`cloud_function_send_deletion_candidate_final_confirmations.py`
  (deletion_candidate_final_confirmation.py)を本`daily_scheduler.py`に統合するか
  (周期が日次と異なるため本フェーズでは意図的に対象外としたが、kura-pashaのように単一
  Cloud Functionへ統合する運用上の利点〈Cloud Scheduler無料枠節約〉もある。実インフラ
  構築時にコスト・運用面から判断)、(3)course-set-pashaへの同種のCloud Functions
  エントリポイント欠落横展開調査(フェーズ295次回候補(2)が未着手のまま残っている)、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-14 00:00 UTC(フェーズ315: trial_end_scheduler.py・payment_failure_
  reminder_scheduler.py・payment_suspension_scheduler.pyの3モジュールに共通して存在した
  Cloud Functionsエントリポイント欠落を解消。daily_scheduler.py・
  cloud_function_run_daily_checks.pyを新規実装し、結合して初めて判明した「制限モード
  移行とリマインドの同一バッチ内二重送信」の相互作用を実行順序の工夫で解消。テスト12件
  追加、全696件パス・schema検証25件パス)
- フェーズ316(2026-10-15 19:00 UTC定例更新): course-set-pashaフェーズ295の次回候補(2)
  「同種のCloud Functions HTTPエントリポイント欠落が他venture(aircon-pasha・kura-pasha・
  line-reservation-ai)にも無いかの横展開調査」を受け着手した。kura-pasha・
  line-reservation-aiはいずれもGoogleフォームによる申込チャネルを持たず本件非該当だが、
  aircon-pashaには同型の欠落がそのまま残っていることを確認した: user-account-linking-
  design.md(フェーズ107)・application_form_submission_flow.handle_form_submission()
  (フェーズ279実装済み、ペイロード検証→連携コード発行への委譲ロジック本体)までは
  完了していたが、実際のGAS Webhook POSTリクエストを受け取る`main(request)`配線
  (他の全Cloud Functionが備える構成)がこの経路にだけ存在しなかった。
  application-form-submission-http-entry-point-design.mdを新規文書化し、course-set-pasha
  版との向きの違い(本ventureはフォーム送信が連携コードの発行契機のため、レスポンスに
  発行済み`linking_code`自体を含める必要がある点)を整理した上で、
  `prototype/application_form_submission_http_entry.py`
  (`receive_application_form_submission()`、認証→JSONパース→
  `handle_form_submission()`への委譲→`linking_code`を含むレスポンス組み立ての順で
  処理する本体)・`prototype/cloud_function_application_form_submission.py`
  (薄い`main(request)`配線、他Cloud Functionと同じ構成)を新規実装した。あわせてGAS側
  `onFormSubmit`トリガー関数のコード草案(`gas-script-draft.md`、実行・デプロイは
  伴わないテキストのみ)も記録した。テスト19件追加(`test_application_form_submission_
  http_entry.py`13件・`test_cloud_function_application_form_submission.py`6件)、
  全715件パス(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証25件(`python3 schema/validate_test_cases.py`)いずれもパスすることを
  確認した。本機能はロジック・コード草案の実装のみ(実シークレット値の生成・環境変数
  設定・GASへの実デプロイはいずれもGoogleフォーム作成+GAS Webhook設定という既存の
  承認待ち事項〈pending-approval.md 2026-08-23 04:00 UTC記載〉の範囲内)のため、
  新たな承認待ち事項は発生していない。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)design 7節で記録した「GAS側が受け取ったlinking_codeをどう顧客に届けるか
  (サンクスページ表示は制約で不可、確認メール送信が現実的な候補)」の検討、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-15 19:00 UTC(フェーズ316: course-set-pashaフェーズ295の次回候補を
  受け、申込フォーム提出フローのCloud Functions HTTPエントリポイント欠落が本venture
  にも残っていたことを発見・是正。application-form-submission-http-entry-point-
  design.mdを新規文書化、`application_form_submission_http_entry.py`・
  `cloud_function_application_form_submission.py`を新規実装、GAS側コード草案も記録。
  テスト19件追加、全715件パス・schema検証25件パス)
- フェーズ317(2026-10-15 21:00 UTC定例更新): application-form-submission-http-entry-
  point-design.md 7節の次回候補「GAS側が受け取ったlinking_codeをどう顧客に届けるか」を
  検討した。linking-code-delivery-method-decision.mdを新規文書化し、サンクスページ表示
  (GAS onFormSubmitトリガーからは動的書き換え不可で技術的に不可能)・独自LP+フォーム
  埋め込み(ホスティング等の新たな構築コストが必要で「初期投資ほぼ不要」の前提から外れる)
  のいずれも不採用、確認メール送信(`MailApp.sendEmail()`、追加のホスティング・契約不要、
  tone-and-manner-guideline.mdの既存確定文言が元々メール経由を想定済み)を採用する決定を
  行った。決定に基づきgas-script-draft.mdの`onFormSubmit`草案に
  `sendLinkingCodeConfirmationEmail()`を追記し、メール送信失敗時はログのみ残す方針
  (Firestore側に発行済みのlinking_code自体は失われないため)とした。コード変更は
  草案(.gs、実行環境なし)のみのため既存テストへの影響なし、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(715件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行し、いずれも変更なしで
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし(確認メールの実送信
  自体はLINE公式アカウント開設・Googleフォーム作成+GAS Webhook設定という既存の承認待ち
  事項〈pending-approval.md 2026-08-23 04:00 UTC記載〉の範囲内)。次回候補:
  (1)承認待ち事項がオーナーから承認された場合、`SERVICE_DISPLAY_NAME`・
  `LINE_ADD_FRIEND_URL`の実値確定とメール本文最終稿化から着手、(2)他venture・
  アイデア領域の前進。
- フェーズ318(2026-10-16定例更新): course-set-pashaフェーズ296の次回候補(2)「同種の
  記載整合性棚卸しを未実施の他venture(aircon-pasha・line-reservation-ai)への横展開」を
  受け、本ventureに横展開して棚卸しを実施した。各設計ファイル内の「解消済み・フェーズNN」
  形式の注記をgrepで抽出した結果(follow-unfollow-event-handling-design.md・
  gas-script-draft.md・landing-page-copy-draft.md・onboarding-guide.md(2件)・
  owner-operation-self-service-faq.md・trial-end-notification-design.md(3件)・
  trial-end-scheduler-design.md・user-account-linking-design.md(2件)の計12件、重複する
  フェーズ番号を除くと24・112・113・130・131・133・135・151・225・245・271・317の12種)、
  該当する全フェーズ番号がREADME.md側にも記載済みであることを確認した。
  course-set-pasha・kura-pashaで実施済みの同種棚卸しと同様、forklift-pashaフェーズ151で
  発見されたような「設計ファイル側にのみ記録され、README.mdへの記録が一度も行われて
  いない」記載漏れは本ventureには見つからなかった。コード変更なし、棚卸し結果の記録のみ
  のため回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (715件、変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を実行し、
  いずれも変更なしでパスすることを確認した。承認が必要なアクション(支払い・アカウント
  作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合、`SERVICE_DISPLAY_NAME`・
  `LINE_ADD_FRIEND_URL`の実値確定とメール本文最終稿化から着手、(2)同種の記載整合性
  棚卸しの最後の未実施venture(line-reservation-ai)への横展開、(3)他venture・アイデア
  領域の前進。
- フェーズ319(2026-10-16定例更新): kura-pashaフェーズ238(runtime-dependency-switching-
  design.md)の次回候補(2)「`KURA_PASHA_FIRESTORE_ENABLED`という名前・値の形式を他
  venture(aircon-pasha・course-set-pasha・line-reservation-ai・forklift-pasha)へ
  `<venture-prefix>_FIRESTORE_ENABLED`の命名規則として横展開する」を受け、本ventureに
  最初に適用した。runtime-dependency-switching-design.mdを新設し、本ventureに存在する5つの
  `get_.*_runtime_dependencies()`(webhook・daily_checks・application_form_submission・
  deletion_candidate_final_confirmation・stripe)の現状(「空dictが未接続を表す」/「常に
  非Noneを返す」の2パターン)を棚卸しした上で、`AIRCON_PASHA_FIRESTORE_ENABLED`
  (値`"1"`で有効、未設定時は安全側でInMemoryにフォールバック)を切り替え条件とする
  設計を各エントリポイントへの適用案として文書化した。本ventureにはkura-pashaの
  workshop-store-firestore-adapter-design.mdに相当するFirestoreアダプタ自体の設計文書が
  まだ無いため、アダプタ設計・実コード化は承認後の結合実装フェーズに持ち越す旨を明記した。
  コード変更なし、文書追加のみのため回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(715件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行し、いずれも変更なしでパスすることを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)残る横展開先(course-set-pasha・line-reservation-ai・
  forklift-pasha)への同種設計の適用、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-16 09:00 UTC(フェーズ319: kura-pashaフェーズ238の次回候補(2)を受け、
  `<venture-prefix>_FIRESTORE_ENABLED`命名規則の横展開を本ventureに適用。
  runtime-dependency-switching-design.mdを新設し5つのruntime_dependencies関数の
  切り替え設計を文書化。コード変更なし)
- フェーズ320(2026-10-16 14:00 UTC定例更新): kura-pashaフェーズ239(deletion-candidate-
  query-consolidation-decision.md)の次回候補「同種のパターンが他venture(aircon-pasha・
  course-set-pasha・forklift-pasha・line-reservation-ai)の削除候補・通知系処理にも存在する
  かの横展開検討」を受け、本ventureに最初に横展開した。`deletion_candidate.list_deletion_
  candidates()`(単一フィールド範囲クエリ)と`build_deletion_candidate_confirmation_
  states()`(インメモリでの`deletion_confirmation_sent_at == null`フィルタ)の2段階構成を、
  実Firestore接続後に複合インデックス#5(`deletion_confirmation_sent_at` ASC,
  `deletion_candidate_at` ASC、本フェーズでfirestore-composite-index-plan.mdに追記)を使う
  1クエリへ統合する方針を決定し、deletion-candidate-query-consolidation-decision.mdを新設
  した。kura-pashaとの差異として、本venture固有の`route_deletion_candidate_confirmation()`
  が`MARK_UNREACHABLE`(LINEブロック中)判定した候補は`deletion_confirmation_sent_at`が
  設定されないため統合後も単一クエリに残り続ける点を追加の論点として記録した。InMemory実装・
  既存テストの変更は行わない方針(Protocolのシグネチャ変更が不要なため)。実コード化自体は
  他の実Firestore接続作業と同様、オーナー承認後の結合実装フェーズに持ち越す。コード変更なし、
  文書追加のみのため回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(715件、変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)
  を実行し、いずれも変更なしでパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記
  なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)残る
  横展開先(course-set-pasha・forklift-pasha・line-reservation-ai)への同種の統合検討の
  適用、(3)`MARK_UNREACHABLE`候補の扱いの追加検討、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-16 14:00 UTC(フェーズ320: kura-pashaフェーズ239の次回候補を受け、
  deletion_candidate_final_confirmationの2段階クエリ構成を実Firestore接続後に1クエリへ
  統合する方針を決定〈deletion-candidate-query-consolidation-decision.md新設〉。複合
  インデックス#5をfirestore-composite-index-plan.mdに追記。コード変更なし)
- フェーズ321(2026-10-16 21:00 UTC定例更新): フェーズ320の次回候補(3)「`MARK_UNREACHABLE`
  候補の扱いの追加検討」に着手した。`MARK_UNREACHABLE`に倒れた候補(LINEブロック中で最終
  確認が送達できなかった候補)が、統合後の単一クエリに永久に残り続ける問題を、blocked-
  but-billing-owner-notification-design.md 6節「クリア配線」(フェーズ175)と同じ考え方で
  解消した。`prototype/deletion_candidate_final_confirmation.py`に`clear_deletion_
  confirmation_unreachable_at()`を新設し、`cloud_function_webhook.process_follow_event()`
  の再フォロー時(既存の`blocked_but_billing_owner_notified_at`クリアと並ぶ位置)に配線した。
  これにより再フォロー後は`deletion_confirmation_unreachable_at`・`unreachable_reason`が
  クリアされ、次回バッチで通常のLINE push経路に戻れる。firestore-composite-index-plan.md
  の複合インデックス#5を(`deletion_confirmation_sent_at` ASC, `deletion_confirmation_
  unreachable_at` ASC, `deletion_candidate_at` ASC)の3フィールド構成に更新し、
  firestore.indexes.jsonに追記した(フェーズ320時点ではJSON未反映だった漏れも合わせて
  修正)。InMemory実装は`test_deletion_candidate_final_confirmation.py`に
  `ClearDeletionConfirmationUnreachableAtTest`3件、`test_cloud_function_webhook.py`に
  `test_refollow_clears_deletion_confirmation_unreachable_at`1件を追加して検証した
  (新規追加分含め全719件・schema検証25件パス)。実Firestore接続自体は引き続きオーナー
  承認後の結合実装フェーズに持ち越す。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)同種のクリア配線が
  残る横展開先(course-set-pasha・forklift-pasha・line-reservation-ai)の削除候補処理にも
  必要かの横展開検討、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-16 21:00 UTC(フェーズ321: `MARK_UNREACHABLE`候補が統合後の単一クエリに
  永久に残り続ける問題を、再フォロー時の「クリア配線」追加で解消。複合インデックス#5を
  3フィールド構成に更新しfirestore.indexes.jsonへの反映漏れも修正。InMemory実装・テスト
  4件追加、テスト719件・schema検証25件パス)
- フェーズ322(2026-10-17 04:00 UTC定例更新): フェーズ321の次回候補(2)「同種のクリア配線が
  残る横展開先(course-set-pasha・forklift-pasha・line-reservation-ai)の削除候補処理にも
  必要かの横展開検討」の状況を確認したところ、本フェーズ着手前に3venture全てで既に対応済み
  であることが判明した(course-set-pashaフェーズ300〈2026-10-16 22:00 UTC、`clear_
  deletion_confirmation_unreachable_at()`新設〉、line-reservation-aiフェーズ続き327
  〈2026-10-17 00:00 UTC、`clear_store_deletion_confirmation_unreachable_at()`新設〉、
  forklift-pashaフェーズ163〈2026-10-17 02:00 UTC、連絡経路がメール1本のみで「ブロック→
  再フォロー」に相当する自然復帰イベントが存在しないため、本venture固有の判断としてクリア
  配線は適用せず連絡不能候補を恒久的に対象外とする方針を明記〉)。本フェーズでは横展開先
  それぞれの対応状況の確認のみを行い、コード変更は加えていない。代わりに、本venture自身の
  firestore-composite-index-plan.md(フェーズ314新設、フェーズ320・321で加筆)の「残る
  課題」節に残っていた「#4(trial_end_scheduler.py)の実際のCloud Functionsエントリポイント
  〈日次Cloud Scheduler配線〉自体がまだ存在しない」という記述が、実際には本ファイルの
  初版〈フェーズ314、2026-10-15頃〉より前のフェーズ315時点で`daily_scheduler.py`への統合・
  `cloud_function_run_daily_checks.py`としての配線が既に完了していたにもかかわらず、
  フェーズ314新設時からそのまま誤って記載され続け、フェーズ320・321の加筆時にも見落とされ
  ていたことに気づいた。`cloud_function_run_daily_checks.py`(`daily_scheduler.run_daily_
  checks()`を呼び出す薄いCloud FunctionsエントリポイントでCloud Scheduler日次〈暫定JST
  04:00〉トリガーを想定済み)・`daily_scheduler.py`(`trial_end_scheduler.send_trial_end_
  notifications()`を呼び出す配線)の両ファイルを確認し、実際に配線済みであることを確証
  した上で、firestore-composite-index-plan.mdの該当項目を「解消済み」の注記に修正した。
  コード変更なし、文書修正のみのため回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(719件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行し、いずれも変更なしでパスすることを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合は
  その着手を最優先、(2)他の設計文書(trial-end-scheduler-design.md等)にも同種の記載漏れ・
  陳腐化した「残る課題」記述が残っていないかの棚卸し、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-17 04:00 UTC(フェーズ322: course-set-pasha・forklift-pasha・
  line-reservation-aiの3venture全てがMARK_UNREACHABLE相当のクリア配線(または本venture固有
  の理由による対象外判断)に対応済みであることを確認。あわせてfirestore-composite-index-
  plan.mdに残っていた「Cloud Functionsエントリポイント未着手」という陳腐化した記述(実際は
  フェーズ315時点で配線済み)を発見し修正。コード変更なし、テスト719件・schema検証25件
  いずれも変更なしでパス)
- フェーズ323(2026-10-17 17:00 UTC定例更新): フェーズ322の次回候補(2)「他の設計文書にも
  同種の記載漏れ・陳腐化した『残る課題』記述が残っていないかの棚卸し」に着手した。
  「残る課題」を含む全9ファイル(multi-technician-shared-usage-design.md・
  interview-rehearsal-script.md・blocked-but-billing-detection-design.md・
  customer-interview-design.md・README.md・blocked-but-billing-owner-notification-
  design.md・deletion-candidate-query-consolidation-decision.md・
  firestore-composite-index-plan.md・landing-page-copy-draft.md)を確認した結果、
  フェーズ322のような記載漏れ・誤記は見つからなかった(既存の「残る課題」はいずれも
  解消済みの注記が正しく反映済み)。一方、firestore-composite-index-plan.mdの「インメモリ
  全件走査から索引付きクエリへの切り替えタイミング(ユーザー数の閾値等)はforklift-pasha版
  と同様、未確定のまま次回以降の課題とする」という項目は、記載漏れではなく実際に数値化
  されていない設計判断そのものであったため、本フェーズで数値化した。`all_user_ids()`の
  呼び出し元を洗い出した結果、日次バッチ4箇所(daily_scheduler.py内3箇所・
  blocked_but_billing_candidates.py)が合計4N回/日(N=総登録ユーザー数)の読み取りを
  発生させることを確認し、subscription-billing-cost-estimate.mdが既に確立したFirestore
  Sparkプラン無料枠(読み取り50,000回/日)の前提を流用して、保守的にその半分(25,000回/日)
  を日次バッチに割り当てる配分から逆算し、N=5,000を切り替え検討のトリガーとする決定を
  full-scan-to-indexed-query-threshold-decision.mdに新設した。月次バッチ2箇所
  (deletion_candidate.py・deletion_candidate_final_confirmation.py)は月間無料枠に対する
  影響が小さいため個別の閾値は設けず、同じN=5,000到達時点で合わせて見直す方針とした。
  forklift-pasha/firestore-composite-index-plan.mdに残る同種の「未確定」記述への横展開は、
  対象コレクション・業者あたりの操作頻度が本venture固有のものであり数値をそのまま流用
  できないため、次回候補として残した。コード変更なし、文書追加のみのため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(719件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行し、いずれも変更なしで
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち
  事項がオーナーから承認された場合はその着手を最優先、(2)forklift-pashaへの同種の閾値
  決定の横展開、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-17 17:00 UTC(フェーズ323: 「残る課題」記述の棚卸しを実施(記載漏れは
  発見されず)。firestore-composite-index-plan.mdの「全件走査→索引付きクエリ切り替え閾値
  未確定」を、無料枠予算からの逆算でN=5,000と決定し
  full-scan-to-indexed-query-threshold-decision.mdに記録。コード変更なし、全719件・
  schema検証25件パス)
- フェーズ324(2026-10-17 22:00 UTC定例更新): line-reservation-aiフェーズ続き329の
  次回候補(2)「他venture(course-set-pasha・aircon-pasha・kura-pasha・forklift-pasha)の
  『次回候補』記述に陳腐化がないかの点検」を受け、本venture側でも同種の点検を行った。
  フェーズ323の次回候補(2)「forklift-pashaへの全件走査→索引付きクエリ切り替え閾値決定の
  横展開」について、forklift-pasha/README.mdを確認した結果、forklift-pashaフェーズ166
  (2026-10-17 19:01 UTC、本venture フェーズ323〈17:00 UTC〉より後)で既に本venture
  フェーズ323の決定を受けて横展開が完了済み(forklift-pasha固有の全件走査箇所2箇所・
  2N回/日からN=10,000を決定)であることを確認した。本venture側のfirestore-composite-
  index-plan.md「残る課題」に残っていた「forklift-pasha版への同種の横展開は引き続き次回
  候補として残る」という記述がこの完了を反映しておらず陳腐化していたため、完了済みである
  旨を追記して是正した。他の「残る課題」「次回候補」記述(フェーズ322・323が既に棚卸し済み)
  に新たな陳腐化は見つからなかった。コード変更なし、文書修正のみのため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(719件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行し、いずれも変更なしで
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)他venture
  (course-set-pasha・kura-pasha・forklift-pasha)側でも同種の「次回候補」陳腐化点検を
  行う価値がある(line-reservation-aiフェーズ続き329の次回候補(2)はaircon-pasha分の
  本フェーズで対応したが、他3venture分は未着手)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-17 22:00 UTC(フェーズ324: line-reservation-aiフェーズ続き329の
  次回候補を受け、他venture「次回候補」記述の陳腐化点検を実施。フェーズ323の次回候補(2)
  〈forklift-pashaへの横展開〉はforklift-pashaフェーズ166で既に完了済みであることを発見し、
  firestore-composite-index-plan.mdの該当記述を是正。コード変更なし)
- フェーズ325(2026-10-18 11:00 UTC定例更新): forklift-pashaフェーズ173の次回候補(3)
  「他venture(kura-pasha・course-set-pasha・aircon-pasha・line-reservation-ai)でも同種の
  『完了宣言後の追加フィールド反映漏れ』棚卸しを行う価値がある」を受け、本venture分として
  着手した。payment_failure.py・payment_failure_reminder_scheduler.py・
  payment_suspension_owner_notification.pyの実装を基準に、`user_profile`ドキュメントの
  決済失敗関連5フィールド(`payment_failure_detected_at`・`payment_suspended_at`・
  `payment_failure_reminder_sent_at`〈フェーズ143追加〉・`payment_suspension_owner_
  notified_at`〈フェーズ255追加〉・`payment_failure_detection_notified_at`〈フェーズ274
  追加〉)それぞれについて、firestore-provider-adapter-design.mdにget/setメソッドが
  設計済みかを`grep`で突き合わせたところ、5フィールド全てについて該当するget/setメソッド
  (計10メソッド)が既に同ドキュメントに反映済みであることを確認した。本venture自身は
  firestore-data-model.mdを独立ファイルとして持たず(他venture間との違い)、フィールド
  定義をfirestore-provider-adapter-design.md自体に統合している設計のため、forklift-pasha
  フェーズ173のような「データモデル文書とアダプタ設計文書の不一致」という形の反映漏れは
  構造的に起きにくいことも併せて確認した。あわせてfirestore-security-rules-draft.mdは
  コレクション単位のdeny-all方針(フィールド単位の記載を行わない設計)であるため、本棚卸し
  の対象外であることも確認した。結果として本venture分の反映漏れは発見されなかった
  (他venture〈kura-pasha・course-set-pasha・line-reservation-ai〉分は未着手、次回以降の
  候補として残る)。コード変更なし、文書修正も発生せず、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(719件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)他venture
  (kura-pasha・course-set-pasha・line-reservation-ai)分の同種棚卸しの実施、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-18 11:00 UTC(フェーズ325: forklift-pashaフェーズ173の次回候補(3)を
  受け、本venture分の「完了宣言後の追加フィールド反映漏れ」棚卸しを実施。決済失敗関連5
  フィールド全てについてfirestore-provider-adapter-design.mdへの反映済みを確認し、反映漏れ
  なし。コード変更なし、全719件・schema検証25件パス)
- フェーズ326(2026-10-18 13:00 UTC定例更新): market-research.md「残る未検証事項」に
  長く残っていた「複数戸一括契約の具体的な契約形態・単価水準」(2026-09-14〜15調査、(3)
  追加調査)について、WebSearchで再調査を行った。本サービス(報告書・お手入れ案内の
  下書き生成)自体、および不動産管理会社向け法人契約条件の具体例は今回も確認できず、この点
  自体は変わらず未解消のまま残る。一方で隣接領域(施工料金)において、「5台以上」を一つの
  単価区分として統一する料金表の慣行(ある事例では8,000円/台)を新たに確認できたため、
  market-research.mdに(5)として追記した。これはpricing-plan.mdの管理会社向けプラン(戸数
  区切りの単価階層、ライト300円/戸→スタンダード250円/戸)の閾値設定を今後見直す際の参考
  傍証となるが、下書き生成サービス自体の単価を裏付けるものではない限界は従来と同じである
  ため、pricing-plan.md自体の変更は行わなかった。コード変更なし、文書追記のみのため回帰
  確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(719件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)他venture
  (kura-pasha・course-set-pasha・line-reservation-ai)分の「完了宣言後の追加フィールド
  反映漏れ」棚卸し(フェーズ325の次回候補(2)、持ち越し)、(3)他venture・アイデア領域の
  前進。
- 最終更新: 2026-10-18 13:00 UTC(フェーズ326: market-research.mdの複数戸一括契約単価の
  未解消事項について追加WebSearch調査を実施し、隣接領域の「5台以上」単価区分の慣行を(5)
  として追記。pricing-plan.md自体の変更は無し。コード変更なし、全719件・schema検証25件
  パス)
- フェーズ327(2026-10-18 22:00 UTC定例更新): フェーズ325・326の次回候補(2)として
  持ち越していた「他venture(kura-pasha・course-set-pasha・line-reservation-ai)分の
  『完了宣言後の追加フィールド反映漏れ』棚卸し」を実施した。発端はcourse-set-pasha
  フェーズ313(21:00 UTC)の`increment_and_mark_notice()`(count・
  first_generation_notice_sent・trial_start_atの3フィールド単一トランザクション結合)
  実コード化であり、同種のパターンが他venture側に反映漏れとして残っていないかを調査
  した。結果、kura-pashaは3フィールドがそもそも別ドキュメント(usage_counter側と
  workshop側)に分かれており結合の論点が発生しないデータモデル差異、forklift-pashaは
  `UsageCounterStoreProtocol`の実Firestore接続アダプタ自体が未着手で時期尚早、
  aircon-pasha自身(フェーズ281)は月替わり条件分岐が無いためFirestoreの`Increment`
  フィールド変換を意図的に採用した別方式、line-reservation-aiは生成回数カウンター・
  初回生成通知フラグという機能自体が存在しない、という4パターンでいずれも反映漏れに
  該当しないことを確認した(increment-and-mark-notice-horizontal-survey.md新規作成)。
  コード変更なし、文書追記のみのため回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(719件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)forklift-pashaの`UsageCounterStoreProtocol`実Firestore
  接続アダプタが将来着手される際、本調査で整理した「月替わり条件分岐の有無によるトランザ
  クション必要性」の判断基準を参照するよう申し添える、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-18 22:00 UTC(フェーズ327: フェーズ325・326の次回候補(2)だった
  他venture分の「完了宣言後の追加フィールド反映漏れ」棚卸しを実施し、4venture全てで
  反映漏れに該当しないことを確認(increment-and-mark-notice-horizontal-survey.md新規
  作成)。コード変更なし、全719件・schema検証25件パス)
- フェーズ328(2026-10-19 01:00 UTC定例更新): firestore-security-rules-draft.md 4節
  「未検証・残課題」(実Firestoreプロジェクトが無いためルール草案自体をFirebase Local
  Emulator Suiteで検証できていない)を、forklift-pashaフェーズ174・line-reservation-ai
  フェーズ続き332と同じ手法(デモプロジェクトID`demo-aircon-pasha`指定、実GCPプロジェクト・
  課金設定・Firebaseログインいずれも不要)で解消した。本venture配下に`firebase.json`・
  `firestore.rules`・`emulator-test/run_rules_check.sh`を新設し、`firebase emulators:exec
  --project demo-aircon-pasha --only firestore`経由で未認証クライアントアクセス5件
  (`user_profile`・`pending_links`・`usage_counter`への書き込み、想定外コレクションへの
  書き込み、`user_profile`の読み取り)が全て`403 PERMISSION_DENIED`になることを確認した
  (firestore-security-rules-emulator-verification.md新規作成)。本検証は支払い・
  アカウント作成を伴わないためオーナー承認を待たずに実施した。なお本フェーズは実際には
  2026-10-19 01:00 UTC定例更新のコミット(ideasへの「トレーニングあんぜんパシャっと」等
  追加と合算)で既に実施・pushされていたが、本README側へのフェーズ番号としての記録が
  漏れていたため、今回(フェーズ329着手時点)の点検で発見し、遡って記録した(forklift-
  pashaフェーズ173・aircon-pasha自身のフェーズ278等で過去に発見された同種の「記載漏れ」
  パターンと同じ)。コード変更なし、文書記録の遡及追記のみのため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(719件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-19 01:00 UTC(フェーズ328: firestore-security-rules-draft.mdの
  未検証残課題をFirebase Local Emulator Suite〈デモプロジェクトID〉で解消した作業
  〈2026-10-19 01:00 UTC定例更新コミットで実施済み〉について、README側のフェーズ記録
  漏れを今回発見し遡及記録。コード変更なし、全719件・schema検証25件パス)
- フェーズ329(2026-10-20 18:00 UTC定例更新): firestore-provider-adapter-design.md
  5節(UserProfileStoreProtocol基盤3メソッド+Stripe顧客IDグループ)・19節
  (`_profile_to_dict`/`_profile_from_dict`ヘルパー)の設計を実コード化した
  (kura-pasha・course-set-pashaと同じ、実SDKをimportしない最小インターフェース方式)。
  `prototype/firestore_user_profile_adapter.py`を新規作成し、`FirestoreUserProfileStore`
  (`save`/`get`/`exists`/`set_stripe_customer_id`/`get_user_id_by_stripe_customer_id`/
  `get_stripe_customer_id`)と両ヘルパーを実装した。`set_stripe_customer_id`は設計通り
  `firestore_client.batch()`で`user_profile/{user_id}`の部分更新と
  `stripe_customer_index/{stripe_customer_id}`逆引きドキュメント作成を同時書き込みする。
  `prototype/test_firestore_user_profile_adapter.py`を新規作成し、保存・取得の往復、
  未知user_idに対するNoneフォールバック、19.3節が述べたフィールド追加前の既存ドキュメント
  (キー欠落)に対する後方互換性、Stripe顧客IDの順引き・逆引き・他フィールド非破壊・
  user_idごとの独立性を検証するテスト10件を追加した。回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(719→729件、新規10件含めて全件パス)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれもパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項が
  オーナーから承認された場合はその着手を最優先、(2)design.md残り6グループ(trial系・
  payment_failure系・current_plan_id・is_following+all_user_ids・owner_notified_at系・
  event_time系4種)の実コード化、(3)旧stripe_customer_idからの付け替え時の旧インデックス
  エントリ削除(5.3節で次回候補とされていた未対応分)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-20 18:00 UTC(フェーズ329: firestore-provider-adapter-design.md
  5節・19節の設計を実コード化。`prototype/firestore_user_profile_adapter.py`新規作成。
  コード変更あり、テスト729件〈新規10件〉・schema検証25件パス)
- フェーズ330(2026-10-21 01:00 UTC定例更新): フェーズ329の次回候補(2)に対応し、
  firestore-provider-adapter-design.md 7節(trial系グループ: `set_trial_start_at`/
  `set_trial_end_notified_at`/`set_upgraded_at`/`increment_trial_generation_count`/
  `increment_trial_unit_count`/`get_trial_unit_count`、計6メソッド)を実コード化した。
  design.md 7.2節のコード例は実SDKの`google.cloud.firestore.Increment`を前提にして
  いたが、本venture共通の「実SDK非依存方針」を保つため、同じ「サーバー側フィールド
  変換として加算する」意味論のみを運ぶ本モジュール独自の`Increment`センチネルクラスを
  新設し、`firestore_user_profile_adapter.py`に追加した(実SDK接続時はこのセンチネルを
  `google.cloud.firestore.Increment`に読み替えるだけで済む設計)。
  `test_firestore_user_profile_adapter.py`の`_FakeDocumentRef.set()`も、このセンチネルを
  検出して現在値に加算してから書き込むよう拡張した。テスト10件追加
  (729→739件、trial系3つの`set_*`の往復・2つの`increment_*`の単発/複数回呼び出しでの
  累積・ユーザー間の独立性・他フィールド非破壊を検証)、既存の基盤3メソッド+Stripe顧客ID
  グループのテストと合わせて全件パス。schema検証25件も変更なしでパスを確認した(回帰なし)。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)design.md残り5グループ(payment_failure系4フィールド・
  current_plan_id・is_following+all_user_ids・owner_notified_at系4種・event_time系4種)の
  実コード化、(3)旧stripe_customer_idからの付け替え時の旧インデックスエントリ削除
  (5.3節で次回候補とされていた未対応分)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-21 01:00 UTC(フェーズ330: firestore-provider-adapter-design.md
  7節(trial系グループ、6メソッド)を実コード化。実SDK非依存の`Increment`センチネルを
  新設。コード変更あり、テスト739件〈新規10件〉・schema検証25件パス)
- フェーズ331(2026-10-21 08:00 UTC定例更新): フェーズ330の次回候補(2)に対応し、
  firestore-provider-adapter-design.md 9節(payment_failure系グループ:
  `payment_failure_detected_at`・`payment_suspended_at`・`payment_failure_reminder_sent_at`・
  `payment_failure_detection_notified_at`の4フィールド、計8メソッドget/set)を実コード化
  した。本グループは7節のtrial系と異なり`increment_*`のような加算を伴わず、常に呼び出し元が
  確定した値をそのまま書き込むだけのため、design.md 9.3節が明記する通りread-modify-write
  競合のリスク自体が存在しない(横展開確認の対象外)。実装は5節の基盤3メソッドと同じ
  `_doc_ref(user_id).set({...}, merge=True)`部分更新・`get()`経由の単純読み取りで、
  `firestore_user_profile_adapter.py`に8メソッドをそのまま追加した。
  `test_firestore_user_profile_adapter.py`に、4フィールドそれぞれの往復、`None`書き込み
  によるクリア(dunning系呼び出し元の「`None`=未発生/解消済み」という既存契約の確認)、
  未知user_idに対する`None`フォールバック、他フィールド非破壊、user_idごとの独立性を
  検証するテスト8件を追加した。回帰確認として`python3 -m unittest discover -s prototype
  -p "test_*.py"`(739→747件、新規8件含めて全件パス)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)design.md残り4グループ(current_plan_id・is_following+
  all_user_ids・owner_notified_at系4種・event_time系4種)の実コード化、(3)旧
  stripe_customer_idからの付け替え時の旧インデックスエントリ削除(5.3節で次回候補とされて
  いた未対応分)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-21 08:00 UTC(フェーズ331: firestore-provider-adapter-design.md
  9節(payment_failure系グループ、4フィールド8メソッド)を実コード化。
  コード変更あり、テスト747件〈新規8件〉・schema検証25件パス)
- フェーズ332(2026-10-23 00:00 UTC定例更新): フェーズ331の次回候補(2)に対応し、
  firestore-provider-adapter-design.md 13節(current_plan_idグループ: 1フィールド・
  get/set計2メソッド)を実コード化した。本フィールドは9節のpayment_failure系と同じ
  「現在値を見てから計算する操作を持たない単純な読み書きのみ」の構成であり、型が
  `Optional[datetime]`ではなく`Optional[str]`である点を除けば設計が完全に同型のため、
  13.3節が明記する通りread-modify-write競合のリスク自体が存在しない(横展開確認の
  対象外)。実装は`firestore_user_profile_adapter.py`に`get_current_plan_id`/
  `set_current_plan_id`の2メソッドをそのまま追加した。`test_firestore_user_profile_adapter.py`
  に、設定・取得の往復、`None`書き込みによるクリア(`subscription_plan_sync.
  clear_current_plan_id_on_cancellation()`呼び出し元の「`None`=未契約」という既存契約の
  確認)、未知user_idに対する`None`フォールバック、他フィールド非破壊、user_idごとの
  独立性を検証するテスト5件を追加した。回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(747→752件、新規5件含めて全件パス)・`python3
  schema/validate_test_cases.py`(25件、変更なし)を実行しいずれもパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)design.md
  残り2グループ(is_following+all_user_ids・owner_notified_at系4種)の実コード化
  (このうちowner_notified_at系は11節で設計済みのためis_following+all_user_idsより
  着手しやすい候補と見込む)、(3)旧stripe_customer_idからの付け替え時の旧インデックス
  エントリ削除(5.3節で次回候補とされていた未対応分)、(4)他venture・アイデア領域の
  前進。
- 最終更新: 2026-10-23 00:00 UTC(フェーズ332: firestore-provider-adapter-design.md
  13節(current_plan_idグループ、1フィールド2メソッド)を実コード化。
  コード変更あり、テスト752件〈新規5件〉・schema検証25件パス)
- フェーズ333(2026-10-23 14:00 UTC定例更新): フェーズ332の次回候補(2)に対応し、
  firestore-provider-adapter-design.md 11節(owner_notified_at系グループ:
  `blocked_but_billing_owner_notified_at`・`payment_suspension_owner_notified_at`の
  2フィールド、計4メソッドget/set)を実コード化した。本グループは9節のpayment_failure系・
  13節のcurrent_plan_idと同じ「現在値を見てから計算する操作を持たない単純な読み書きのみ」の
  構成であり、11.3節が明記する通りread-modify-write競合のリスク自体が存在しない
  (横展開確認の対象外)。実装は`firestore_user_profile_adapter.py`に4メソッドをそのまま
  追加した。`test_firestore_user_profile_adapter.py`に、2フィールドそれぞれの往復、
  `None`書き込みによるクリア(`blocked_but_billing_owner_notification.
  clear_blocked_but_billing_owner_notified_at()`・`payment_failure.py`の
  `payment_suspension_owner_notified_at`クリア呼び出し元の「`None`=未通知/再送可能」
  という既存契約の確認)、未知user_idに対する`None`フォールバック、他フィールド非破壊
  (blocked_but_billing側のみ)、user_idごとの独立性を検証するテスト9件を追加した。
  回帰確認として`python3 -m unittest discover -p "test_*.py"`(752→761件、新規9件含めて
  全件パス)・`python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)design.md残り1
  グループ(is_following+all_user_ids)の実コード化(真偽値の単純な読み書きに加え、
  `all_user_ids()`という全件走査系メソッドを含むため走査方法の検討が必要、
  event_time系4種は既に17節で設計済みのため並行して着手可能)、(3)旧
  stripe_customer_idからの付け替え時の旧インデックスエントリ削除(5.3節で次回候補と
  されていた未対応分)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-23 14:00 UTC(フェーズ333: firestore-provider-adapter-design.md
  11節(owner_notified_at系グループ、2フィールド4メソッド)を実コード化。
  コード変更あり、テスト761件〈新規9件〉・schema検証25件パス)
- フェーズ334(2026-10-23 15:00 UTC定例更新): フェーズ333の次回候補(2)に対応し、
  firestore-provider-adapter-design.md 15節(is_following+all_user_idsグループ:
  `get_is_following`/`set_is_following`/`all_user_ids`の2フィールド・計3メソッド)を
  実コード化した。`get_is_following`は`get()`の`None`フォールバックに「未発見→
  フォロー中扱い(`True`)」の1分岐を乗せるのみ、`set_is_following`は9・11・13節までと
  同型の単純な`merge=True`書き込み。`all_user_ids()`は15.2節の設計通り
  `user_profile`コレクションの`stream()`全走査を採用し、15.3節が指摘した「過剰設計の
  見送り」判断(本venture想定規模ではFirestore無料枠の範囲に収まるため`where`絞り込みや
  専用インデックスは不要)をそのまま踏襲した。実装は`firestore_user_profile_adapter.py`に
  3メソッドを追加するのみで、`_FakeCollection`に`stream()`を持たないテスト用フェイクには
  `test_firestore_user_profile_adapter.py`側で`stream()`(`_FakeSnapshot`に`id`属性を
  追加)を実装して対応した。テストは、`is_following`の往復(True→False→True)・
  未知user_idに対する`True`フォールバック・他フィールド非破壊・user_idごとの独立性・
  `all_user_ids()`の全件列挙(複数user_id・0件双方)の計8件を追加した。回帰確認として
  `python3 -m unittest discover -p "test_*.py"`(761→769件、新規8件含めて全件パス)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれもパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項が
  オーナーから承認された場合はその着手を最優先、(2)design.md最後の残りグループ
  (event_time系4種、17節で設計済みのため実コード化に着手可能)、(3)旧
  stripe_customer_idからの付け替え時の旧インデックスエントリ削除(5.3節で次回候補と
  されていた未対応分)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-23 15:00 UTC(フェーズ334: firestore-provider-adapter-design.md
  15節(is_following+all_user_idsグループ、2フィールド3メソッド)を実コード化。
  コード変更あり、テスト769件〈新規8件〉・schema検証25件パス)
- フェーズ335(2026-10-23 16:00 UTC定例更新): フェーズ334の次回候補(2)に対応し、
  firestore-provider-adapter-design.md 17節(event_time系4種グループ:
  `subscription_state_event_time`・`payment_failure_state_event_time`・
  `checkout_session_completed_event_time`・`subscription_updated_event_time`、
  各get/set計8メソッド)を実コード化した。これにより design.md が5・7・9・11・13・15・
  17節の7グループに分けて設計した`UserProfileStoreProtocol`の全グループの実コード化が
  完了した(`_profile_to_dict`/`_profile_from_dict`ヘルパー自体は19節で別途設計・実装済み)。
  4フィールドはいずれも9・11・13節までと同型の単純な`merge=True`書き込み・`get()`の
  `None`フォールバックであり、17.3節が確認した「`set_*`のno-op契約との非対称は既知の差分
  (呼び出し元は常にuser_id解決済みの既存プロファイルのみを対象とするため実害なし)」の
  判断をそのまま踏襲した。実装は`firestore_user_profile_adapter.py`に8メソッドを追加する
  のみ(新規フェイクの追加実装は不要、既存の`_FakeDocumentRef`/`_FakeCollection`で足りる)。
  テストは、4フィールドそれぞれの往復・未知user_idに対する`None`フォールバックの計8件に
  加え、user_idごとの独立性・他フィールド非破壊の計2件、合計10件を追加した。回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(769→779件、新規10件含めて
  全件パス)・`python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)旧
  stripe_customer_idからの付け替え時の旧インデックスエントリ削除(5.3節で次回候補と
  されていた未対応分)、(3)`UserProfileStoreProtocol`実コード化完了を受け、本venture
  内の他Protocol(`ProfileDeletionCandidateStoreProtocol`等)の実コード化状況の棚卸し、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-23 16:00 UTC(フェーズ335: firestore-provider-adapter-design.md
  17節(event_time系4種グループ、4フィールド8メソッド)を実コード化。これにより
  `UserProfileStoreProtocol`全7グループの実コード化が完了。コード変更あり、
  テスト779件〈新規10件〉・schema検証25件パス)
- フェーズ336(2026-10-23 22:00 UTC定例更新): フェーズ335の次回候補(2)に対応し、
  5.3節で次回候補として残っていた「旧`stripe_customer_id`からの付け替え時の旧
  インデックスエントリ削除」を`FirestoreUserProfileStore.set_stripe_customer_id`
  (`firestore_user_profile_adapter.py`)に実装した。`InMemoryUserProfileStore.
  set_stripe_customer_id`(`user_id_linking.py`614行目付近)と同じ方針で、新ID書き込み
  前に`get_stripe_customer_id`で現在の`stripe_customer_id`を読み、新IDと異なる場合のみ
  `stripe_customer_index/{旧ID}`ドキュメントを同一バッチで`delete`する(新ID==旧IDの
  再設定は旧実装通りno-op)。これに伴いテスト用フェイク(`_FakeBatch`・
  `_FakeDocumentRef`)に`delete`操作を追加し、本物のFirestore `WriteBatch.delete()`と
  同じ粒度でのバッチ削除を模倣した。テストは、付け替え後に旧インデックスが引けなくなり
  新インデックスのみが引けることの確認・同一IDへの再設定がno-opであることの確認・
  複数user_id間で付け替えが互いに影響しないことの確認、計3件を追加した。回帰確認として
  `python3 -m unittest discover -p "test_*.py"`(779→782件、新規3件含めて全件パス)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれもパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項が
  オーナーから承認された場合はその着手を最優先、(2)`UserProfileStoreProtocol`実コード化
  完了を受け、本venture内の他Protocol(`ProfileDeletionCandidateStoreProtocol`等)の
  実コード化状況の棚卸し、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-23 22:00 UTC(フェーズ336: 旧stripe_customer_idからの付け替え時の
  旧インデックスエントリ削除を実コード化。コード変更あり、テスト782件〈新規3件〉・
  schema検証25件パス)
- フェーズ337(2026-10-24 02:00 UTC定例更新): kura-pashaフェーズ261(2026-10-23 19:00 UTC)の
  申し送り「aircon-pasha・course-set-pasha・forklift-pashaについても同種の記載漏れがないか
  未確認」を受け、本venture側を棚卸しした。firestore-provider-adapter-design.md
  (111〜115行目「4. 残課題・次回候補」)が「実Firestoreプロジェクト・GCPアカウントの開設
  自体はオーナー承認待ち(pending-approval.md参照)」と一貫して記述し、
  `UserProfileStoreProtocol`全7グループの実コード化(フェーズ336で完了)までテスト・schema
  検証を積み上げてきたが、pending-approval.md全体を確認した結果、この前提となる承認依頼自体が
  一度も独立したエントリとして記録されていなかった記載漏れであることを確認した(既存の
  aircon-pasha関連4件は顧客ヒアリング連絡・Googleフォーム連携・Stripe/LP関連・LINE公式
  アカウント開設+Cloud Scheduler作成のみで、いずれもFirestoreデータベース作成を対象として
  いない)。pending-approval.mdに新規エントリ(2026-10-24 02:00 UTC)を記録し、
  firestore-provider-adapter-design.md 4節に是正済みである旨を追記した。コード変更なし
  (記載漏れの発見・記録・是正のみ)、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(782件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要な
  アクションは今回新規にpending-approval.mdへ記録した(上記)。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)course-set-pasha・forklift-pashaについても同種の記載漏れ(実GCPプロジェクト・
  Firestoreデータベース作成の承認依頼の記録有無)がないかの棚卸し、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-24 02:00 UTC(フェーズ337: 実GCPプロジェクト・Firestoreデータベース
  作成の承認依頼が本venture固有のエントリとしてpending-approval.mdに記録されていなかった
  記載漏れを発見し、新規に記録・firestore-provider-adapter-design.mdに是正を追記。コード
  変更なし、テスト782件・schema検証25件いずれも変更なしでパス)
- フェーズ338(2026-10-24 11:00 UTC定例更新): フェーズ335・336の次回候補(3)
  「`UserProfileStoreProtocol`実コード化完了を受け、本venture内の他Protocol
  (`ProfileDeletionCandidateStoreProtocol`等)の実コード化状況の棚卸し」に対応した。
  firestore-provider-adapter-design.md 21節が既に設計済みだった
  `ProfileDeletionCandidateStoreProtocol`向けFirestoreアダプタ(`deletion_candidate_at`・
  `deletion_candidate_state_event_time`の2フィールド、get/set計4メソッド)が
  `firestore_user_profile_adapter.py`に未実装のまま残っていたことを確認し、21.3節の
  コード例通り実コード化した(`all_user_ids`は15節の既存実装を再利用するため追加実装
  不要)。棚卸しの過程で、21.4節が「次フェーズ以降の候補」としていた`UserProfile`
  dataclass・`InMemoryUserProfileStore`側の対応は、本design節とは独立にフェーズ305・307で
  既に完了済みであったこと(ドキュメント更新漏れ)も発見し、design.md 21.5節に是正を
  追記した。`test_firestore_user_profile_adapter.py`に、`deletion_candidate_at`の
  往復・`None`クリア・未知user_idフォールバック・他フィールド非破壊・user_id独立性、
  `deletion_candidate_state_event_time`の往復・未知user_idフォールバックの計7件を
  追加した。回帰確認として`python3 -m unittest discover -p "test_*.py"`
  (782→789件、新規7件含めて全件パス)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)course-set-pasha側の
  `deletion_candidate.py`(フェーズ91)が同種のProtocol分離を抱えているかのcross-venture
  parity確認、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-24 11:00 UTC(フェーズ338: `ProfileDeletionCandidateStoreProtocol`
  向けFirestoreアダプタ〈deletion_candidate_at・deletion_candidate_state_event_timeの
  2フィールド、4メソッド〉を実コード化。コード変更あり、テスト789件〈新規7件〉・
  schema検証25件パス)
- フェーズ339(2026-10-24 15:00 UTC定例更新): フェーズ338の次回候補(2)
  「course-set-pasha側の`deletion_candidate.py`(フェーズ91)が同種のProtocol分離を
  抱えているかのcross-venture parity確認」に着手しようとしたところ、同じ確認作業が
  firestore-provider-adapter-design.md 22節(フェーズ304)で既に実施済みであり、
  course-set-pashaはフェーズ91時点から一貫して別ストアに分離する設計を選んでおり
  横展開是正は不要、という結論まで出ていたことが判明した。フェーズ338執筆時に22節の
  既存結論が参照されず同じ項目が再度次回候補として書かれてしまった陳腐化した記載漏れ
  であり、design.md 24節に発見・是正を追記し、次回候補リストから当該項目を除去した。
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(789件、変更なし)・`python3 schema/validate_test_cases.py`(25件、
  変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)design.md 23節
  次回候補(2)「`run_due_deletion_candidate_final_confirmations()`の月次スケジューラ
  エントリポイント設計」、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-24 15:00 UTC(フェーズ339: フェーズ338次回候補(2)が22節〈フェーズ304〉
  で既に解消済みだった陳腐化記載であることを発見・是正。コード変更なし、全789件・
  schema検証25件パス)
- フェーズ340(2026-10-24 20:00 UTC定例更新): kura-pashaフェーズ262(2026-10-24 10:00 UTC)が
  申し送っていた「外部ベンダー侵害時キー緊急ローテーション手順runbookの他venture横展開
  (aircon-pasha・course-set-pasha・forklift-pasha・line-reservation-ai・
  event-komiguai-pashaの5件)」のうち、course-set-pashaフェーズ329・line-reservation-ai
  フェーズ続き341に続く3件目として、本venture側にvendor-breach-key-rotation-runbook.mdを
  新規作成した。本venture固有の依存先キー一覧(LINEチャネルアクセストークン/シークレット・
  Stripeシークレットキー/Webhook署名シークレット・LLM APIキー・GCPサービスアカウント鍵)を
  tech-stack.mdコンポーネント1〜5から整理し、kura-pashaと同じ5段階の緊急対応手順(検知→
  一次切断→再配線→不正利用痕跡確認→個人情報保護法対応との並走)を踏襲した。本venture固有の
  論点として、checkout-initiation-flow-design.md 1節の設計判断(決済ボタンをLINE Flex
  Message内のpostbackアクションとして提供)により、course-set-pasha・kura-pashaと異なり
  LIFFアプリを使用せずLIFFアプリIDに紐づくシークレットは対象外であることを明記した。実アカウント
  開設自体は引き続きオーナー承認待ち(pending-approval.md参照)のため、コード変更・実際の
  キー発行/失効は行っていない。回帰確認として`python3 -m unittest discover -p "test_*.py"`
  (789件、変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を実行し
  いずれもパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント
  作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし(既存の
  承認待ち事項に変更なし)。次回候補: (1)承認待ち事項がオーナーから承認された場合はその
  着手を最優先、(2)design.md 23節次回候補(2)「`run_due_deletion_candidate_final_
  confirmations()`の月次スケジューラエントリポイント設計」、(3)残る横展開先(forklift-pasha・
  event-komiguai-pasha)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-24 20:00 UTC(フェーズ340: kura-pashaフェーズ262の横展開として外部
  ベンダー侵害時キー緊急ローテーション手順runbookを新規作成〈LIFFアプリID非依存を本venture
  固有の論点として明記〉。コード変更なし、全789件・schema検証25件いずれも変更なしでパス)
- フェーズ341(2026-10-25 02:00 UTC定例更新): フェーズ340の次回候補(2)「design.md 23節
  次回候補(2)`run_due_deletion_candidate_final_confirmations()`の月次スケジューラ
  エントリポイント設計」に着手しようとしたところ、設計(deletion-candidate-final-
  confirmation-scheduler-design.md、フェーズ308、2026-10-11)・実コードの薄いエントリ
  ポイント(`prototype/cloud_function_send_deletion_candidate_final_confirmations.py`の
  `get_deletion_candidate_final_confirmation_runtime_dependencies()`・`main(request)`)
  のいずれも既に実装済みであることが判明した。`prototype/daily_scheduler.py`冒頭
  docstringが「既存のdeletion_candidate_final_confirmation.pyはフェーズ308で別個の
  月次Cloud Scheduler・cloud_function_send_deletion_candidate_final_confirmations.py
  として既に実装・デプロイ設計済み」と明記していたにもかかわらず、firestore-provider-
  adapter-design.md 23節(フェーズ307)・24節(フェーズ339)のいずれもこの事実を参照せず、
  同じ項目を次回候補として再掲し続けていた陳腐化記載だった。同design.md 25節に発見・
  是正を追記した。`prototype/cloud_function_send_deletion_candidate_final_
  confirmations.py`を実行(`_demo()`、`body='OK', status_code=200`)・個別テスト5件
  実行でいずれも既に実装・テスト済みであることを直接確認した。コード変更なし(確認・
  ドキュメント是正のみ)、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(789件、変更なし)・`python3 schema/validate_test_cases.py`(25件、
  変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)同種の「次回候補の
  陳腐化」が他venture側にも残っていないかの棚卸し、(3)残る横展開先(forklift-pasha・
  event-komiguai-pasha)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-25 02:00 UTC(フェーズ341: フェーズ340次回候補(2)が、フェーズ308で
  既に設計・実装済みだった月次スケジューラエントリポイントを未着手として再掲していた
  陳腐化記載であることを発見し是正。コード変更なし、全789件・schema検証25件いずれも
  変更なしでパス)
- フェーズ342(2026-10-25 09:00 UTC定例更新): フェーズ341の次回候補(3)「残る横展開先
  (forklift-pasha・event-komiguai-pasha)」が陳腐化記載であることを発見した。
  `ls`コマンドで全6venture配下を直接確認したところ、forklift-pasha(フェーズ187)・
  event-komiguai-pasha(フェーズ48)のいずれも`vendor-breach-key-rotation-runbook.md`を
  既に作成済みであり、event-komiguai-pasha側README.mdフェーズ48自体が「全6venture横展開
  完了」と明記済みだったにもかかわらず、本venture側のフェーズ341(25節)には反映されず
  「残る横展開先」のまま次回候補に再掲され続けていた。firestore-provider-adapter-
  design.md 26節に発見・是正を記録した(詳細は同節参照)。コード変更なし(確認・ドキュメント
  是正のみ)、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (789件、変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)本フェーズで発見した「横展開完了後も次回候補に残り続ける」パターンが他venture側の
  README.mdにも残っていないかの棚卸し、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-25 09:00 UTC(フェーズ342: フェーズ341次回候補(3)「残る横展開先
  (forklift-pasha・event-komiguai-pasha)」が、両venture側で既に完了済みだった横展開を
  未完了として再掲していた陳腐化記載であることを発見し是正。コード変更なし、全789件・
  schema検証25件いずれも変更なしでパス)
- フェーズ343(2026-10-25 14:00 UTC定例更新): kura-pashaフェーズ263(runtime-dependency-
  switching-design.md 6節)の次回候補(3)「ログ+re-raise、InMemory自動フォールバック
  禁止方針の他4venture側への横展開」を受け、本venture(aircon-pasha)に最初に適用した。
  4節の残課題「フラグが`"1"`のまま実クライアント構築が例外を投げるケースのハンドリングは
  未設計」に対応し、本venture固有の5エントリポイント(`cloud_function_webhook.py`・
  `stripe_webhook.py`・`cloud_function_application_form_submission.py`・
  `cloud_function_run_daily_checks.py`・`cloud_function_send_deletion_candidate_final_
  confirmations.py`)それぞれについて、フラグON時の実クライアント構築失敗はログ出力の
  上で例外を再raiseする方針(InMemoryへの自動フォールバック禁止)を5節として新規設計した。
  呼び出し元別の例外伝播後の挙動(Webhook系は5xx→送信元再送、申込フォームは5xx、
  日次/月次スケジューラはCloud Loggingへのエラー記録)も整理し、本venture既存の
  cloud-monitoring-alert-policy-design.mdとの関係(アラート設計自体の横展開は不要)も
  確認した。実アカウント開設自体は引き続きオーナー承認待ち(pending-approval.md参照)の
  ため、コード変更・実際のキー発行/失効は行っていない。回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(789件、変更なし)・`python3
  schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしでパスする
  ことを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)残る
  2venture(course-set-pasha・forklift-pasha・line-reservation-ai)側への本方針の横展開、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-25 14:00 UTC(フェーズ343: kura-pashaフェーズ263の横展開として、
  本venture固有の5エントリポイント向けにフラグON時の実クライアント構築失敗時はログ+
  re-raiseする方針を新規設計。コード変更なし、全789件・schema検証25件いずれも変更なしで
  パス)
- フェーズ344(2026-10-26 06:00 UTC定例更新、本節は本来この時点で追記されるべきだったが
  README.md側への反映が漏れていたため、フェーズ346で遅れて追記): kura-pashaフェーズ265の
  指摘(検知対象がLLM API起因の意図分類失敗かGCP認証・権限起因のFirestoreランタイム依存
  構築失敗かで別指標が必要)を受け、runtime-dependency-switching-design.md 5.3節が「既存の
  ログベース指標・アラートポリシーに本例外のログも含まれる想定」としていた記載の不正確さを
  是正し、cloud-monitoring-alert-policy-design.md 5節として本venture固有のFirestore
  ランタイム依存構築失敗アラート(ログベース指標+アラートポリシー、対象エントリポイント
  5つを1指標に集約)を新規設計した。あわせてforklift-pashaフェーズ192の「kura-pasha・
  aircon-pasha・course-set-pasha・forklift-pashaの4venture全てに揃った」という記載が、
  本venture・course-set-pashaの2venture分について当時不正確だったことを確認した。コード
  変更なし、全789件・schema検証25件いずれも変更なしでパス。承認が必要なアクションは今回
  発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-10-26 06:00 UTC(フェーズ344: 詳細は上記。コード変更なし、全789件・
  schema検証25件いずれも変更なしでパス)
- フェーズ346(2026-10-26 18:00 UTC定例更新): フェーズ344完了時点でのREADME.md未反映を
  発見し、上記エントリとして遅れて追記した(本フェーズ自身の発見)。あわせて
  cloud-monitoring-alert-policy-design.md 5.3節「course-set-pasha側は未対応」が、
  course-set-pashaフェーズ335(2026-10-26 14:00 UTC)で既に解消済みだった残課題を未対応の
  まま参照し続けていた陳腐化記載であることを発見し、同ファイル6節に是正を記録した。
  runtime-dependency-switching-design.md 5.4節「残る2venture...への横展開」についても
  同様に、course-set-pasha側がフェーズ343で既に対応済みだった残課題を未対応のまま参照し
  続けていた陳腐化記載であることを発見し、同ファイル6節に是正を記録した(「ログ+re-raise、
  InMemory自動フォールバック禁止」方針は5venture全てで横展開完了済みであることを確認)。
  さらに全6venture横断棚卸しにより、event-komiguai-pashaのみがcloud-monitoring-alert-
  policy-design.md・runtime-dependency-switching-design.md相当の設計パターン自体を持たない
  「真の横展開漏れ」であることを新たに発見した(同ventureもtech-stack.mdでFirestore依存を
  明記しているため)。本venture側からの一方的な実装は避け、event-komiguai-pasha側の次回
  候補として記録するに留めた。コード変更なし、回帰確認として`python3 -m unittest discover
  -s prototype -p "test_*.py"`(789件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)event-komiguai-pasha側のcloud-monitoring-alert-policy-design.md・runtime-
  dependency-switching-design.md相当の設計の新規作成(本venture側の対応範囲外、
  event-komiguai-pasha側の次回候補として申し送り)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-26 18:00 UTC(フェーズ346: 詳細は上記。README.mdのフェーズ344反映漏れ
  を是正、cloud-monitoring-alert-policy-design.md・runtime-dependency-switching-
  design.mdの陳腐化記載2件を是正、event-komiguai-pasha側の真の横展開漏れを新たに発見して
  申し送り。コード変更なし、全789件・schema検証25件いずれも変更なしでパス)
- フェーズ347(2026-10-27 07:00 UTC定例更新): application-form-submission-http-entry-
  point-design.md 4節が200/401/400の3パターンのみを定義し、依存構築
  (`get_application_form_submission_runtime_dependencies()`)自体が失敗した場合の
  `main()`側レスポンスが未設計のまま残っていたことを発見し、
  firestore-runtime-dependency-failure-form-submission-response-design.mdとして新規
  設計した。forklift-pashaフェーズ194(申込者が`<a href>`を直接クリックする経路のため
  人間向けHTML案内文が必要だった事例)とは前提が異なり、本venture申込フォーム経路の
  呼び出し元はGAS(`UrlFetchApp.fetch()`)のサーバー間リクエストであるため、人間向け
  HTML案内文は不要と判断し、既存401/400と同じJSON形状(`{"ok", "linking_code",
  "error"}`)で503を返す方針とした。一方で401/400(申込者側の入力・認証起因)とは異なり
  503は申込者本人に落ち度のない失敗である点を踏まえ、GASの`UrlFetchApp.fetch()`に
  自動リトライ機構が無いことを確認した上で、GAS側スクリプト内での指数バックオフ
  リトライ(最大3回、`Utilities.sleep()`)を対応方針として設計した(Cloud Function側に
  新たなリトライ・通知ロジックは追加しない)。コード変更なし〈設計文書新規作成のみ〉、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(789件、
  変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(pending-approval.md 2026-08-23 04:00 UTC記載)がオーナーから
  承認された場合、本設計の`.py`実装への反映・GAS側リトライループの
  gas-script-draft.mdへの追記から着手、(2)course-set-pasha側にも同種の欠落(依存構築
  失敗時の`main()`側レスポンス未設計)が無いかの確認(本venture側の対応範囲外、
  course-set-pasha側の次回候補として申し送り)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-27 07:00 UTC(フェーズ347: 詳細は上記。
  firestore-runtime-dependency-failure-form-submission-response-design.mdを新規作成。
  コード変更なし、全789件・schema検証25件いずれも変更なしでパス)
- フェーズ348(2026-10-27 09:00 UTC定例更新): cloud-monitoring-alert-policy-design.md
  5.2節(フェーズ344)が列挙する5エントリポイントのうち、フェーズ347は
  application-form-submission-http-entry-point-design.md向けの「Firestoreランタイム
  依存構築失敗時のmain()側レスポンス」ギャップのみを解消していたが、同venture内の対称な
  欠落として、stripe-webhook-http-entry-point-design.md(4節)も200/401/400の3パターンのみ
  定義で同種のギャップを抱えていたことを発見し、
  stripe-webhook-runtime-dependency-failure-response-design.mdとして新規設計した。
  呼び出し元がGAS(自動リトライなし)だったフェーズ347とは異なり、呼び出し元がStripe自身で
  標準の自動再送機構を備えるため、venture側での追加リトライ設計は不要と判断し、既存401/400
  と同じプレーン文字列形式(JSON dict形ではない)で503を返す方針とした。
  stripe-webhook-http-entry-point-design.md「残課題」にも本設計への参照を追記した。
  残り2エントリポイント(`get_daily_checks_runtime_dependencies()`・
  `get_deletion_candidate_final_confirmation_runtime_dependencies()`)の同種確認、および
  他venture側のStripe Webhookエントリポイントの同種確認は次回候補として残す
  (`get_runtime_dependencies()`〈LINE webhook〉は常に空dictを返し何も構築しないため対象外)。
  コード変更なし〈設計文書新規作成のみ〉、回帰確認として`python3 -m unittest discover
  -s prototype -p "test_*.py"`(789件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)cloud-monitoring-alert-policy-design.md 5.2節の残り2エントリポイント
  (daily_checks・deletion_candidate_final_confirmation)の同種ギャップ確認、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-27 09:00 UTC(フェーズ348: 詳細は上記。
  stripe-webhook-runtime-dependency-failure-response-design.mdを新規作成。
  コード変更なし、全789件・schema検証25件いずれも変更なしでパス)
- フェーズ349(2026-10-27 20:00 UTC定例更新): フェーズ348の次回候補(2)「残り
  2エントリポイント(`get_daily_checks_runtime_dependencies()`・`get_deletion_candidate_
  final_confirmation_runtime_dependencies()`)の同種ギャップ確認」に対応した。確認の結果、
  フェーズ347・348のギャップ(呼び出し元がレスポンス本文を業務的に解釈するGAS/Stripeを
  前提とした`main()`側レスポンス設計の欠落)はこの2エントリポイントには転用できないと
  判断した(呼び出し元のCloud Schedulerはレスポンス本文を一切解釈しないため)。一方で、
  Cloud Scheduler自体のジョブ内`retry_config`(未設定のまま)という別種の論点を新たに
  発見し、1回の起動失敗時の次回再試行までの待機期間が日次バッチ(最大約24時間、既存の
  冪等な抽出条件により実質無害)と月次バッチ(最大約1ヶ月、data-retention-policy.mdの
  削除猶予期間の実効性に関わる可能性)で大きく異なる点を整理した。
  daily-checks-and-deletion-candidate-final-confirmation-dependency-failure-response-
  design.mdとして新規設計した。コード変更なし〈設計文書新規作成のみ〉、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(789件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)月次バッチ用`retry_config`を設計するかどうかの検討、(3)Cloud Schedulerの
  `retry_config`未決定が他venture共通の欠落かどうかの横断確認(各venture側への申し送り)、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-27 20:00 UTC(フェーズ349: 詳細は上記。
  daily-checks-and-deletion-candidate-final-confirmation-dependency-failure-response-
  design.mdを新規作成。コード変更なし、全789件・schema検証25件いずれも変更なしでパス)
- フェーズ350(2026-10-27 23:00 UTC定例更新): フェーズ349の次回候補(2)「月次バッチ用
  `retry_config`を設計するかどうかの検討」に対応した。deletion-candidate-final-
  confirmation-scheduler-design.mdに4節を新規作成し、月次バッチ
  (`send_deletion_candidate_final_confirmations`)は1回の起動失敗で次回再試行が最大
  約1ヶ月後になり、data-retention-policy.mdが定める削除実行までの猶予期間の実効性が
  下がる実害があるため`retry_config`を設定する方針を確定した。具体的な値として
  `retry_count: 5`・指数バックオフ(`min_backoff_duration: 300s`〜`max_backoff_
  duration: 3600s`、`max_doublings: 3`)を暫定値とし、5回失敗時は既存のcloud-
  monitoring-alert-policy-design.md 5節のアラートに委ねオーナーが手動実行する運用を
  整理した。日次バッチ側は実害が無いため`retry_config`未設定のまま維持する方針を
  フェーズ349から変更していない(3節として明記)。設計文書作成のみでコード変更は
  行っていない、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(789件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生して
  いないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)`deployment-runbook.md`等、実デプロイ手順書への`retry_config`パラメータの反映
  (実Cloud Scheduler構築とセットの結合実装フェーズに持ち越し)、(3)Cloud Schedulerの
  `retry_config`未決定が他venture共通の欠落かどうかの横断確認(フェーズ349から持ち越し、
  各venture側への申し送り)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-27 23:00 UTC(フェーズ350: 詳細は上記。deletion-candidate-final-
  confirmation-scheduler-design.mdに4節を新規作成し、月次バッチの`retry_config`
  (retry_count: 5、指数バックオフ5分〜1時間)を確定。日次バッチは未設定を維持。
  コード変更なし、全789件・schema検証25件いずれも変更なしでパス)
- フェーズ351(2026-10-29 22:00 UTC定例更新): フェーズ350の次回候補(3)「Cloud Scheduler
  の`retry_config`未決定が他venture共通の欠落かどうかの横断確認」の完了状況を棚卸しした。
  本venture発の申し送りを受け、course-set-pasha(フェーズ340)・forklift-pasha
  (フェーズ197)・kura-pasha(フェーズ271)・line-reservation-ai(フェーズ続き357)・
  event-komiguai-pasha(フェーズ73)の5venture全てが、各venture固有の月次・低頻度バッチ
  への対応方針(本venture確定値である`retry_count: 5`・指数バックオフ`300s`〜`3600s`の
  採用、または該当バッチが存在せず対応不要との結論)を既に自ventureのREADME.md・設計文書に
  記録済みであることを確認した(event-komiguai-pashaフェーズ73時点で「6venture全ての
  横断確認が完了」と明記されている)。本venture自身が確認対象に含まれるのは論理的に不要
  (申し送りの発信元であり、確定値はフェーズ350で既に本venture側に反映済み)であるため、
  本棚卸しをもって次回候補(3)を完了として扱う。次回候補(2)「deployment-runbook.md等、
  実デプロイ手順書への`retry_config`パラメータの反映」は、実Cloud Scheduler構築とセットの
  結合実装フェーズに持ち越す方針(フェーズ350時点の判断)を変更していないため、依然未着手
  のまま残す。コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(789件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)実LLM接続後の処理時間実測を待って確定するCloud Functions同時実行数・タイムアウトの
  具体値決定(deployment-runbook.mdステップ4、承認・実接続待ちのため現時点では着手不可)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-29 22:00 UTC(フェーズ351: 詳細は上記。フェーズ350の次回候補(3)
  「retry_config他venture横断確認」が5venture全てで完了済みであることを棚卸し確認し完了
  扱いとした。コード変更なし、全789件・schema検証25件いずれも変更なしでパス)
- フェーズ352(2026-10-30 18:00 UTC定例更新): deployment-runbook.md「ステップ6: 結合テスト」
  に残っていた「ステップ5で洗い出したLINEメッセージ通数消費の実測値を、フリープラン上限と
  突き合わせて有償プランへの切替要否を判断する」という未解決の論点、およびline-price-
  revision-2026-check.md「本ventureの利用量見積もり」が前提としていた「生成完了報告の
  返信も配信通数としてカウントされる」という仮定を検証した。WebSearch経由でLINE公式ヘルプ
  (lycbiz.com)の二次情報を確認した結果、Messaging APIのReply API(応答メッセージ)は
  Push・Multicast・Broadcast・Narrowcast APIによる「メッセージ配信」とは別扱いで、課金・
  無料メッセージ通数カウントのいずれも対象外であることが分かった。
  prototype/cloud_function_webhook.pyを確認し、completion_report/care_guide/history_row・
  上限接近通知・プラン変更案内・決済関連の返信が全て`reply_client.reply()`
  (`_reply_with_retry()`経由、reply_token使用)のみで送信されていること、本venture内で
  Push API呼び出しが存在するのは削除候補最終確認の月次バッチ
  (`test_following_user_routes_to_line_push`)のみであることを確認した。
  この結果、本venture最大の利用量ドライバー(生成完了報告の返信、月8〜600通規模)は
  通数カウント自体の対象外であり、line-price-revision-2026-check.mdの「2026年10月の料金
  改定は影響しない」という結論はそのままに、根拠をより強いものに訂正した
  (line-price-revision-2026-check.md追記)。一次情報(lycbiz.com公式ページ)への直接
  アクセスは本エージェントの実行環境ではegressポリシーにより依然不可のため、二次情報源の
  クロスチェックにとどまる留保は解消していない。設計文書更新のみでコード変更は行っていない、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(789件、変更
  なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更
  なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント
  作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)本訂正(応答メッセージは通数カウント対象外)のcourse-set-pasha・kura-pasha・
  line-reservation-aiへの横展開(各venture側でPush API呼び出しの有無を個別確認する必要
  がある)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-30 18:00 UTC(フェーズ352: 詳細は上記。line-price-revision-2026-
  check.mdに追記し、生成完了報告の返信がLINE Reply APIのみで送信され通数カウント対象外
  であることを確認・訂正。コード変更なし、全789件・schema検証25件いずれも変更なしでパス)
- フェーズ353(2026-10-31 20:00 UTC定例更新): フェーズ352の次回候補(2)「応答メッセージは
  通数カウント対象外」訂正のcourse-set-pasha・kura-pasha・line-reservation-aiへの横展開
  の完了状況を棚卸しした。各venture側のREADME.mdを確認し、course-set-pasha(フェーズ343)・
  kura-pasha(フェーズ273)は本venture同様にReply API中心設計であり訂正を自身のline-
  price-revision-2026-check.mdに反映済みであること、line-reservation-ai(フェーズ続き360)
  は設計上Push API方式に全件統一しているため訂正の対象外であり2026-08-02時点で既により
  厳密な評価が完了済み(line-api-pricing.mdに集約)であることを確認した。3venture全てで
  対応完了のため次回候補(2)を完了として扱い、line-price-revision-2026-check.mdの
  「次のステップ候補」から当該項目を除去した(同ファイル追記参照)。設計文書の棚卸し確認
  のみでコード変更は行っていない、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(789件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)実LLM接続後の処理時間実測を待って確定するCloud Functions同時実行数・タイムアウトの
  具体値決定(deployment-runbook.mdステップ4、承認・実接続待ちのため現時点では着手不可)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-31 20:00 UTC(フェーズ353: 詳細は上記。line-price-revision-2026-
  check.mdへの横展開がcourse-set-pasha・kura-pasha・line-reservation-aiの3venture全てで
  完了済みであることを棚卸し確認。コード変更なし、全789件・schema検証25件いずれも変更
  なしでパス)
- フェーズ354(2026-11-01 13:00 UTC定例更新): market-research.md「未検証事項」(5)で
  残っていた「個人事業主が管理会社との提携を新規開拓した実例・成功率」について、WebSearch
  「エアコンクリーニング 個人事業主 不動産管理会社 提携 開拓 事例 ブログ」で追加調査した。
  直接の成功事例・体験記は今回も見当たらず未解消のまま残るが、(a)退去後清掃(原状回復
  クリーニング)業者がエアコン洗浄をセット受注する例、(b)個人事業主歓迎の協力業者募集、
  (c)大手ハウスクリーニング会社の協力業者として実績を積み年間1000台以上の施工実績に
  発展した例、の3件を確認し、「既存BtoB受注経路への相乗り」「協力業者網経由での実績
  づくり」という2つの現実的な迂回参入経路の傍証として market-research.mdに(6)として
  追記した。この傍証は単価・契約形態自体を裏付けるものではないため「残る未検証事項」
  (実ヒアリングが必要)という結論は変更せず、将来ヒアリングが実施できる際の質問項目の
  候補として記録した。設計文書更新のみでコード変更は行っていない、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(789件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)実LLM接続後の処理時間実測を待って確定するCloud Functions同時実行数・タイムアウトの
  具体値決定(deployment-runbook.mdステップ4、承認・実接続待ちのため現時点では着手不可)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-01 13:00 UTC(フェーズ354: 詳細は上記。market-research.mdに管理会社
  チャネルへの迂回参入経路2パターンの傍証を追記。コード変更なし、全789件・schema検証25件
  いずれも変更なしでパス)
- フェーズ355(2026-11-02 06:00 UTC定例更新): kura-pasha・forklift-pasha・
  event-komiguai-pashaのprototype/post_generation_checks.pyには既に実装済みの
  check_no_emoji_anywhere()(絵文字不使用の機械チェック)が、本venture(aircon-pasha)
  には未実装のまま残っていたcross-venture parityギャップを発見・解消した。
  tone-and-manner-guideline.md方針2・3(厳守事項8、依頼者向け・業者向け文面は
  「ですます調・絵文字不使用」を厳格に維持する)はこれまで方針の記述のみで機械的に
  保証されていなかった。prototype/post_generation_checks.pyにEMOJI_PATTERN
  (他3venture共通の文字コード範囲)・_collect_all_body_texts()(out_of_scope_message・
  missing_fields_request・completion_report.body・care_guide.body・
  subscription_procedure_notice.body・checkout_notice.bodyの6フィールドを対象、
  statusによらず全体を対象とする点もforklift-pasha等と同方針)・check_no_emoji_anywhere()
  を新規実装し、run_all_checks()に追加した。prototype/test_post_generation_checks.pyに
  NoEmojiAnywhereTestを新規追加(完了報告・お手入れ案内・対象外応答それぞれへの絵文字混入
  検出、絵文字なしでのパスの計4ケース)。コード変更は新規関数・テスト追加のみで既存関数の
  変更なし、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (既存789件+新規4件=793件、全件パス)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)同種のcheck_no_emoji_anywhere()未実装ギャップがoshien-pasha・line-reservation-aiに
  も残っていないかの横展開確認(本フェーズではaircon-pasha単体の解消に限定したため未着手)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-02 06:00 UTC(フェーズ355: 詳細は上記。check_no_emoji_anywhere()を
  新規実装しcross-venture parityギャップを解消。テスト4件追加〈793件〉・schema検証25件
  いずれもパス)
- フェーズ356(2026-11-02 21:00 UTC定例更新): フェーズ355次回候補(2)に対応し、
  check_no_emoji_anywhere()未実装ギャップがoshien-pasha・line-reservation-aiにも残って
  いないかの横展開確認を実施した。oshien-pashaは`prototype/`配下を確認したところ
  `access_url_resend_handler.py`・`fan_pass_store.py`・`usage_counter.py`のみで、
  `out_of_scope_message`等の自由文出力フィールド自体がまだprototype側にコード化されて
  いない(本venture自身のREADME次回候補(2)に「自由文メッセージをprototype側にコード化
  する際の絵文字不使用機械チェックの追加」として既に記録済み)ため、現時点では
  check_no_emoji_anywhere()相当のチェックを追加する対象コードが存在せず「未解消ギャップ」
  ではなく「該当フィールド未実装のため時期尚早」と判断した。line-reservation-aiは
  `prototype/`に`post_generation_checks.py`相当のファイル自体が存在せず(`engine.py`・
  `cloud_function_process_event.py`にEMOJI_PATTERN類の絵文字ゼロチェックはない)、確認した
  ところ本ventureはSNS投稿文生成型の他venture群とは異なりLINE会話ボット型で、casualトーンの
  確認・仮押さえメッセージに`emoji_allowed`引数と`consume_casual_emoji_allowance()`
  (message-tone-variants.md「絵文字頻度上限」準拠)により絵文字を意図的かつ頻度制限付きで
  使用する設計であることを確認した。したがって他4venture(aircon-pasha・course-set-pasha・
  kura-pasha・forklift-pasha・event-komiguai-pasha)の「全体で絵文字不使用」方針とは
  前提が異なり、本件はcross-venture parityギャップではなく意図的な設計差分であると結論した。
  以上により、本venture発の横展開確認はいずれも「ギャップなし(対象外/時期尚早)」として
  完了とする。コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(793件、変更なし)・`python3 schema/validate_test_cases.py`(25件、変更
  なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)実LLM接続後の処理時間実測を待って確定するCloud Functions同時実行数・タイムアウトの
  具体値決定(deployment-runbook.mdステップ4、承認・実接続待ちのため現時点では着手不可)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-02 21:00 UTC(フェーズ356: 詳細は上記。check_no_emoji_anywhere()の
  横展開確認をoshien-pasha・line-reservation-aiに実施し、いずれもギャップなし〈時期尚早/
  意図的設計差分〉と結論。コード変更なし、全793件・schema検証25件いずれも変更なしでパス)
- フェーズ357(2026-11-03定例更新): 他venture(event-komiguai-pasha)の
  prototype/post_generation_checks.pyには実装済みのcheck_no_heading_brackets_anywhere()
  (見出し記法【】不使用の機械チェック)が、本venture(aircon-pasha)には未実装のまま残って
  いたcross-venture parityギャップを発見・解消した。tone-and-manner-guideline.md方針4
  (業者向け文言のうち【ご確認のお願い】等の特定の注記にのみ【】見出しを用い、それ自体が
  独立した返信として完結する文言には見出しを付けない)・「用途別文言一覧」を確認したところ、
  本schema/output.schema.jsonの出力フィールド(_collect_all_body_texts対象の6フィールド:
  out_of_scope_message・missing_fields_request・completion_report.body・care_guide.body・
  subscription_procedure_notice.body・checkout_notice.body)はいずれも見出し使用「なし」と
  整理済みであり、方針4で唯一【】を使う「【ご確認のお願い】」(first-generation-self-check-
  design.md)はこのLLM構造化出力の対象フィールドではなく別途ハードコードされる業者向け文言
  であることを確認した。したがって「全6フィールドで【】不使用」というチェックを追加しても
  既存の意図的な設計(【ご確認のお願い】)と衝突しないことを確認した上で、
  prototype/post_generation_checks.pyにHEADING_BRACKET_PATTERN・
  check_no_heading_brackets_anywhere()を新規実装し、run_all_checks()に追加した。
  prototype/test_post_generation_checks.pyにNoHeadingBracketsAnywhereTestを新規追加
  (完了報告・お手入れ案内・対象外応答それぞれへの【】混入検出、【】なしでのパスの計4ケース)。
  コード変更は新規関数・テスト追加のみで既存関数の変更なし、回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(既存793件+新規4件=797件、全件パス)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれもパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)同種のcheck_no_heading_brackets_anywhere()未実装ギャップがkura-pasha・forklift-pasha・
  course-set-pashaにも残っていないかの横展開確認(本フェーズではaircon-pasha単体の解消に
  限定したため未着手)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-03定例更新(フェーズ357: 詳細は上記。check_no_heading_brackets_anywhere()
  を新規実装しcross-venture parityギャップを解消。テスト4件追加〈797件〉・schema検証25件
  いずれもパス)
- フェーズ358(2026-11-03 18:00 UTC定例更新): 7venture中最も更新が止まっていた本ventureを
  前進。フェーズ357次回候補(2)「check_no_heading_brackets_anywhere()未実装ギャップが
  kura-pasha・forklift-pasha・course-set-pashaにも残っていないかの横展開確認」に対応した。
  (a)kura-pasha: 本日15:00 UTC定例更新(フェーズ278)でHEADING_BRACKET_PATTERN・
  check_no_heading_brackets_anywhere()を新規実装済み(テスト5件追加、300件)であることを
  README.mdで確認した。(b)course-set-pasha: 同フェーズ278で実装を試みた結果、既存フィクス
  チャCO5でsns_post.body自体に意図的な【】見出しが含まれる設計差分であることが判明し、実装
  は見送られ意図的差分として記録済みであることを確認した。(c)forklift-pasha: README.mdフェー
  ズ204(本日12:00 UTC以前、aircon-pashaフェーズ357より先行)で既にHEADING_BRACKET_PATTERN・
  check_no_heading_brackets_anywhere()が実装済み(テスト6件追加、93→99件)であり、
  prototype/post_generation_checks.py・test_post_generation_checks.py(NoHeadingBrackets
  AnywhereTestクラス)にコードが存在することを直接確認した。以上により、本件の横展開確認は
  対象5venture(aircon-pasha・event-komiguai-pasha・kura-pasha・forklift-pasha・
  course-set-pasha)すべてで完了(4件実装済み・1件は意図的差分として記録済み)しており、
  未解消ギャップは残っていないと結論した。コード変更なし、回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(797件、変更なし)・`python3
  schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしでパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)実LLM接続後の処理時間実測を待って確定するCloud Functions同時実行数・タイムアウトの
  具体値決定(deployment-runbook.mdステップ4、承認・実接続待ちのため現時点では着手不可)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-03 18:00 UTC(フェーズ358: 詳細は上記。check_no_heading_brackets_anywhere()
  横展開確認を完了し、対象5venture全てで解消済み〈実装済みまたは意図的差分〉と結論。
  コード変更なし、全797件・schema検証25件いずれも変更なしでパス)
- フェーズ359(2026-11-04 15:00 UTC定例更新): 7venture中最も更新が止まっていた本ventureを
  前進。character-limit-fallback-design.md(フェーズ102〜105、`check_message_length_
  within_line_limit()`)を読み直したところ、作成当時はcompletion_report.body・
  care_guide.bodyの2フィールドのみが対象だったが、その後フェーズ54(厳守事項6a)・
  厳守事項6bで追加されたout_of_scope_message・missing_fields_request・
  subscription_procedure_notice.body・checkout_notice.bodyの4フィールドは、
  cloud_function_webhook.pyのformat_reply_text()により業者向け1通として同じ
  reply_client.reply()経由で送信される設計であるにもかかわらず本チェックの対象に
  追加されないまま残っていたcross-field parityギャップであることを発見した。うち
  out_of_scope_message・missing_fields_requestはschema/output.schema.json上もmaxLength
  制約のない自由記述のLLM出力であり、上限超過時にチェックが素通りすると
  reply_client.reply()自体がLINE API側のエラーで失敗し業者への応答が一切届かなくなる
  リスクが未検証のまま残っていた。prototype/post_generation_checks.pyの
  `check_message_length_within_line_limit()`を改修し、上記4フィールドも対象に追加した
  (検出時はcloud_function_webhook.py側の既存の分岐をそのまま再利用でき、
  LENGTH_LIMIT_FALLBACK_MESSAGEに差し替わる。この分岐自体のコード変更は不要)。
  character-limit-fallback-design.md「残課題」に本改修を追記した。
  prototype/test_post_generation_checks.pyに新規テスト5件(4フィールドそれぞれの
  上限超過検出1件+いずれも上限内でフラグなしの確認1件)を追加。
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (既存797件+新規5件=802件、全件パス)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)同種のcheck_message_length_within_line_limit()対象フィールド不足ギャップが
  course-set-pasha・kura-pasha等の他venture側にも残っていないかの横展開確認
  (本フェーズではaircon-pasha単体の解消に限定したため未着手)、
  (3)実LLM接続後の処理時間実測を待って確定するCloud Functions同時実行数・タイムアウトの
  具体値決定(deployment-runbook.mdステップ4、承認・実接続待ちのため現時点では着手不可)、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-04 15:00 UTC(フェーズ359: 詳細は上記。
  check_message_length_within_line_limit()の対象フィールドをout_of_scope_message・
  missing_fields_request・subscription_procedure_notice.body・checkout_notice.bodyの
  4件に拡張しcross-field parityギャップを解消。テスト5件追加〈802件〉・schema検証25件
  いずれもパス)
- フェーズ360(2026-11-04 23:00 UTC定例更新): 7venture中最も更新が止まっていた本ventureを
  前進。フェーズ359の「次回候補(2)」(check_message_length_within_line_limit()対象フィールド
  不足ギャップの他venture横展開確認)に着手する前に、フェーズ359自体の実装を読み直したところ、
  拡張したチェック関数自体ではなく呼び出し元cloud_function_webhook.pyの`validate_llm_output()`
  が`if instance.get("status") == "generated"`のときのみ`run_all_checks(instance)`を呼ぶ
  従来のガードのままだったことに気づいた。out_of_scope_message等の4フィールドはいずれも
  status!="generated"のときのみ非nullとなる設計(mutually exclusive)であるため、
  このガードが残っている限り拡張した4フィールドのチェックは実行条件(status=="generated"
  かつ当該フィールドが非null)が両立せず、一度も実行されないdead codeになっていた。
  実際にstatus=out_of_scopeでout_of_scope_messageを6,000文字(上限超過)にしたインスタンスを
  `validate_llm_output()`に通して検証エラー0件であることを再現確認した上で、
  `run_all_checks(instance)`の呼び出しをstatus分岐の外に移し無条件実行に変更した
  (run_all_checks内の他の検定済みチェックはいずれも対象セクションがNoneの場合を安全に
  スキップする設計であることをコードで確認済みのため、非generatedステータスで新たな例外は
  発生しない)。character-limit-fallback-design.md「残課題」に本件を追記し、同じ再現手順を
  固定する回帰テスト`test_out_of_scope_message_over_line_limit_is_detected`を追加した。
  修正後は同インスタンスで`LENGTH_LIMIT_EXCEEDED`エラーが検出されることを確認した。
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (既存802件+新規1件=803件、全件パス)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)同種の「チェック関数自体は拡張したが呼び出し元のstatus分岐ガードが更新されずdead
  codeになる」パターンが他venture(course-set-pasha・kura-pasha等)のstatus分岐構造にも
  潜んでいないかの横展開確認(今回はaircon-pasha単体の発見・解消に限定したため未着手)、
  (3)実LLM接続後の処理時間実測を待って確定するCloud Functions同時実行数・タイムアウトの
  具体値決定(deployment-runbook.mdステップ4、承認・実接続待ちのため現時点では着手不可)、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-04 23:00 UTC(フェーズ360: 詳細は上記。
  validate_llm_output()のrun_all_checks呼び出しをstatus=="generated"限定から無条件実行に
  変更し、フェーズ359で拡張した4フィールドのチェックが実行されないdead codeだった不具合を
  解消。回帰テスト1件追加〈803件〉・schema検証25件いずれもパス)
- フェーズ361(2026-11-05 18:00 UTC定例更新): 7venture中最も更新が止まっていた本ventureを
  前進。フェーズ360の「次回候補(2)」(同種の「チェック関数自体は拡張したが呼び出し元の
  status分岐ガードが更新されずdead codeになる」パターンが他venture〈course-set-pasha・
  kura-pasha等〉のstatus分岐構造にも潜んでいないかの横展開確認)に着手した。まず
  course-set-pashaの`cloud_function_webhook.py`を確認したところ、直近の別フェーズ(同venture
  フェーズ353、本venture視点では確認時点で既に対応済み)で`validate_llm_output()`内の
  `run_all_checks(instance)`呼び出しが既に無条件実行へ是正され、本フェーズ360の発見を参照する
  コメントも付与済みであることを確認した(本venture側での追加対応は不要)。続けて残る4
  venture(kura-pasha・forklift-pasha・event-komiguai-pasha・line-reservation-ai)を点検した
  結果、kura-pashaは後処理ヒューリスティック(post_generation_checks相当)自体が存在せず
  対象外、forklift-pasha・event-komiguai-pashaはいずれも`validate_llm_output()`
  (前者は`form_submission_flow.py`、後者は`mock_llm_client.py`)が`run_all_checks(instance)`を
  既に無条件実行しておりstatus分岐ガードによるdead code化は発生していないことを確認した
  (いずれも`check_message_length_within_line_limit()`相当の「複数フィールドへの後からの
  対象拡張」も行われておらず、本venture〈aircon-pasha〉固有の経緯で生じた不具合パターン
  であったと判断する)。line-reservation-aiは`validate_llm_output`/`run_all_checks`に相当する
  関数自体が存在しない(フェーズ310で確認済みの通り、本体とエントリポイントを分離しない
  別アーキテクチャ)ため対象外。以上によりフェーズ360の次回候補(2)は全venture分の横展開
  確認が完了し、本venture以外に追加の是正が必要な箇所は見つからなかった。コード変更は
  行っておらず(確認作業のみ)、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(803件、変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を
  再実行しいずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)実LLM接続後の処理時間実測を待って確定するCloud Functions同時実行数・タイムアウトの
  具体値決定(deployment-runbook.mdステップ4、承認・実接続待ちのため現時点では着手不可)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-05 18:00 UTC(フェーズ361: フェーズ360の次回候補(2)「status分岐ガード
  更新漏れによるdead code」パターンの他venture横展開確認を完了。course-set-pashaは既に
  是正済み、kura-pasha・forklift-pasha・event-komiguai-pasha・line-reservation-aiはいずれも
  対象外または既に問題なしと確認。コード変更なし、テスト803件・schema検証25件いずれもパス)
- フェーズ362(2026-11-06 01:00 UTC定例更新): 7venture中最も更新が止まっていた本ventureを
  前進。payment-failure-event-order-guard-design.md末尾の「次回候補」(`clear_current_
  plan_on_subscription_deleted()`・`clear_blocked_but_billing_owner_notified_at()`への
  stale全体スキップ適用の要否検討)を確認したところ、同日の次の定例更新であるフェーズ283
  (2026-09-28 11:00 UTC、詳細はsubscription-event-out-of-order-guard-design.md 6節)で
  既に対応済みであり、同ファイルの「次回候補」が約2ヶ月分更新されないまま解消済みの課題を
  未対応と書き続けていた陳腐化記載だったことが判明した(cloud-monitoring-alert-policy-
  design.md 6節・フェーズ346と同種のパターン)。同ファイルに追記して是正した。コード変更
  なし(確認・ドキュメント是正のみ)、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(803件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)他ventureの設計ドキュメント末尾にも同種の陳腐化した
  「次回候補」(解消済みなのに未対応と書き続けている記載)が残っていないかの棚卸し、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-06 01:00 UTC(フェーズ362: 詳細は上記。payment-failure-event-order-
  guard-design.mdの陳腐化した「次回候補」〈約2ヶ月前に解消済みの課題を未対応と記載し続けて
  いた〉を発見・是正。コード変更なし、テスト803件・schema検証25件いずれもパス)
- フェーズ363(2026-11-06 08:00 UTC定例更新): 7venture中最も更新が止まっていた本ventureを
  前進。フェーズ362の次回候補(2)「他ventureの設計ドキュメント末尾にも同種の陳腐化した
  『次回候補』(解消済みなのに未対応と書き続けている記載)が残っていないかの棚卸し」に
  対応した。aircon-pasha以外の6venture(course-set-pasha・kura-pasha・forklift-pasha・
  oshien-pasha・event-komiguai-pasha・line-reservation-ai)それぞれのREADME.md末尾の
  直近フェーズの「次回候補」節を確認したところ、いずれも既に解消済みの課題を未対応のまま
  書き続けている陳腐化記載は見つからなかった(各venture、直近フェーズの次回候補は新規課題
  または継続方針の記載であり、フェーズ362のaircon-pasha自身の事例とは異なり、各venture
  本体のREADME.mdでは毎フェーズ末尾の「次回候補」が都度上書き・更新される運用が徹底されて
  いるため構造的に陳腐化しにくいと判断した)。確認結果の詳細は
  stale-next-candidate-cross-venture-survey.mdとして新規作成した。今回発見した知見として、
  README.md本体ではなく個別のdesign.mdファイル末尾に残された「次回候補」記載(フェーズ362の
  payment-failure-event-order-guard-design.mdのように、README.mdから都度上書きされない
  形で残っているもの)には同様の陳腐化リスクが構造的に残るため、今後各venture内の個別
  design.mdファイル末尾の「次回候補」記載についても同様の棚卸しを行う価値があることを
  次回候補として残した。コード変更なし(確認・ドキュメント作成のみ)、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(803件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)各venture内の個別design.mdファイル末尾の「次回候補」
  記載についての同種棚卸し(README.md本体ではなく個別ファイル単位)、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-06 08:00 UTC(フェーズ363: 詳細は上記。他6venture分の「次回候補」
  陳腐化棚卸しを実施し追加の是正対象なしを確認。stale-next-candidate-cross-venture-
  survey.mdを新規作成。コード変更なし、テスト803件・schema検証25件いずれもパス)
- フェーズ364(2026-11-06 19:00 UTC定例更新): 7venture中最も更新が止まっていた本ventureを
  前進。フェーズ363の次回候補(2)「各venture内の個別design.mdファイル末尾の『次回候補』
  記載についての同種棚卸し(README.md本体ではなく個別ファイル単位)」に着手した。本venture
  (aircon-pasha)内で「次回候補」を含むdesign系ファイル28件のうち、まず
  application-form-submission-http-entry-point-design.md 7節を確認したところ、同節の
  次回候補(2)「GAS側が受け取ったlinking_codeをサンクスページにどう表示するか」は、
  同節自身が参照する後続ドキュメントlinking-code-delivery-method-decision.md
  (フェーズ317、作成日2026-10-15)で既に「(B)確認メール送信方式を採用」という決定が
  下され解決済みであるにもかかわらず、7節側には解決済みを示す注記が一度も付与されておらず
  未対応のまま書き続けられていた陳腐化記載であることを発見した(同じ7節内の別項目には
  既に「[フェーズ347で対応済み]」の注記慣行があり、本件のみ注記が漏れていた)。
  application-form-submission-http-entry-point-design.md 7節に
  「[フェーズ317で対応済み]」の注記と解決内容の要約を追記して是正した。残り27件の
  個別design.mdファイルの棚卸しは未完了のため次回以降に持ち越す。コード変更なし
  (ドキュメント是正のみ)、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(803件、変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)
  を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)残り27件の個別design.mdファイル(次回候補を含む
  ファイル一覧はvendor-breach-key-rotation-runbook.md・payment-failure-event-order-
  guard-design.md等、本フェーズのgrep結果を参照)の棚卸しの継続、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-06 19:00 UTC(フェーズ364: 詳細は上記。
  application-form-submission-http-entry-point-design.md 7節の陳腐化した「次回候補」
  〈linking-code-delivery-method-decision.mdで既に解決済みだったGAS側連携コード届け方の
  検討〉を発見・是正。コード変更なし、テスト803件・schema検証25件いずれもパス)
- フェーズ365(2026-11-07 03:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ364の次回候補(2)「残り27件の個別design.mdファイルの棚卸しの継続」に
  対応し、cloud-monitoring-alert-policy-design.md 5.3節の次回候補(2)を確認した。
  同節はフェーズ346(2026-10-26 18:00 UTC)の時点で「event-komiguai-pashaのみ本設計
  パターン自体を持たない真の横展開漏れ」として記録されたものだったが、event-komiguai-pasha
  側README.mdを確認したところ、同venture側フェーズ62(2026-10-26 21:00 UTC)で
  cloud-monitoring-alert-policy-design.mdを新規作成、続くフェーズ63(同日)で前提となる
  runtime-dependency-switching-design.mdも新規作成しており、記録のわずか3時間後には
  横展開漏れ自体が解消済みだったことが判明した。約1ヶ月半にわたり解消済みの課題を未対応と
  書き続けていた陳腐化記載であったため、同節に[フェーズ365で対応済み]の注記と解決内容の
  要約を追記して是正した。他2件(business-name-owner-notification-display-design.md・
  daily-checks-and-deletion-candidate-final-confirmation-dependency-failure-response-
  design.md)の次回候補も確認したが、いずれも未解決の継続課題であり陳腐化記載ではないことを
  確認した(是正不要)。コード変更なし(ドキュメント是正のみ)、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(803件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)残り24件の個別design.mdファイルの棚卸しの継続、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-07 03:00 UTC(フェーズ365: 詳細は上記。cloud-monitoring-alert-policy-
  design.md 5.3節の陳腐化した「次回候補」〈event-komiguai-pasha側の横展開漏れは同venture
  フェーズ62-63で既に解消済み〉を発見・是正。他2件は未解決の継続課題と確認。コード変更なし、
  テスト803件・schema検証25件いずれもパス)
- フェーズ366(2026-11-07 11:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ365の次回候補(2)「残り24件の個別design.mdファイルの棚卸しの継続」に
  対応し、full-scan-to-indexed-query-threshold-decision.md 4節の次回候補(2)「forklift-
  pasha/firestore-composite-index-plan.md 57〜58行目に残る同種の『未確定』記述への
  本決定と同じ方法論の横展開」を確認した。forklift-pasha側のfirestore-composite-index-
  plan.md「残る課題」節を確認したところ、同venture自身のフェーズ166(2026-10-17 19:00
  UTC、本venture側フェーズ323より後)で「総事業者数Nが10,000を超えた時点で索引付きクエリ
  への切り替えを検討するトリガーとする」という、本decisionと同じ方法論によるforklift-
  pasha固有の数値での横展開が既に完了していたことが判明した。本venture側の次回候補欄には
  この事実が一度も反映されず、約3週間(forklift-pasha側解消からの経過)にわたり未対応と
  書き続けていた陳腐化記載だったため、4節に[フェーズ366で対応済み]の注記と解決内容の
  要約を追記して是正した。コード変更なし(ドキュメント是正のみ)、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(803件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)残り23件の個別design.mdファイルの棚卸しの継続、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-07 11:00 UTC(フェーズ366: 詳細は上記。full-scan-to-indexed-query-
  threshold-decision.md 4節の陳腐化した「次回候補」〈forklift-pasha横展開は同venture
  フェーズ166で既に完了済み〉を発見・是正。コード変更なし、テスト803件・schema検証25件
  いずれもパス)
- フェーズ367(2026-11-07 18:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ366の次回候補(2)「残り23件の個別design.mdファイルの棚卸しの継続」に
  対応し、deletion-candidate-unreachable-owner-review-design.md 7節の次回候補(2)
  「course-set-pashaのdeletion_candidate_final_confirmation.pyにも同種の機能(連絡不能
  削除候補のオーナー向け読み取り専用レポート)を展開」を確認した。course-set-pasha側
  README.mdを確認したところ、同venture側フェーズ293(2026-10-13 06:00 UTC、本項目が
  本venture側フェーズ311で記録されたわずか数時間後)で`UnreachableDeletionCandidate`
  データクラス・`list_unreachable_deletion_candidates()`・
  `render_unreachable_deletion_candidates_report()`が実装済み(テスト6件追加)で、同
  フェーズの記載に「4venture(aircon-pasha・course-set-pasha・line-reservation-ai)の
  横展開が完了」ともあることを確認した。約1ヶ月弱にわたり解消済みの課題を未対応のまま
  書き続けていた陳腐化記載だったため、同7節に[フェーズ367で対応済み]の注記と解決内容の
  要約を追記して是正した。コード変更なし(ドキュメント是正のみ)、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(803件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)残り22件の個別design.mdファイルの棚卸しの継続、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-07 18:00 UTC(フェーズ367: 詳細は上記。deletion-candidate-unreachable-
  owner-review-design.md 7節の陳腐化した「次回候補」〈course-set-pashaへの横展開は同venture
  フェーズ293で既に完了済み〉を発見・是正。コード変更なし、テスト803件・schema検証25件
  いずれもパス)
- フェーズ368(2026-11-08 01:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ367の次回候補(2)「残り22件の個別design.mdファイルの棚卸しの継続」に
  対応し、vendor-breach-key-rotation-runbook.md 4節の次回候補「残る横展開先はforklift-
  pasha・event-komiguai-pashaの2件」を確認した。両venture側の同名ファイルを確認した
  ところ、forklift-pasha側は最終更新2026-10-24 21:00 UTC・event-komiguai-pasha側は
  同22:00 UTCの記載でそれぞれ横展開完了済み(event-komiguai-pasha側は「6venture全てへの
  展開を完了した」と明記)であることが判明した。本項目が本ファイルに記録された直後
  (本venture側フェーズの同日20:00 UTCからわずか1〜2時間後)には両venture側で解消済み
  だったにもかかわらず、約2週間にわたり未対応のまま書き続けていた陳腐化記載だった
  ため、同4節に[フェーズ368で対応済み]の注記と解決内容の要約を追記して是正した。
  コード変更なし(ドキュメント是正のみ)、回帰確認として`python3 -m unittest discover
  -s prototype -p "test_*.py"`(803件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)残り21件の個別design.mdファイルの棚卸しの継続、
  (3)他venture・アイデア領域の前進。
- フェーズ369(2026-11-08 09:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ368の次回候補(2)「残り21件の個別design.mdファイルの棚卸しの継続」に
  対応し、firestore-provider-adapter-design.mdを棚卸しした。同design 10・12・14・16・18節
  (9・11・13・15・17節それぞれの「残課題・次回候補」)が共通して「`_profile_to_dict`/
  `_profile_from_dict`ヘルパーの具体的な実装は未着手」と記載し続けていたが、同design
  19節で既にこのヘルパーの設計が完了し、20節で「5節の基盤3メソッドを含む
  `UserProfileStoreProtocol`全グループの実Firestore接続アダプタ設計が完了した」と
  明記されている上、`prototype/firestore_user_profile_adapter.py` 61-75行目に
  `_profile_to_dict`/`_profile_from_dict`として実コード化済み(docstringにも「全
  グループの実コード化は完了済み」と明記)であることを確認した。10節は同一内容の
  箇条書きが2行連続で重複記載されている編集時の取り残しでもあった。5件(10・12・14・
  16・18節)いずれにも[フェーズ369で対応済み]の取り消し線+解決内容の要約を追記して
  是正し、10節の重複行は統合した。コード変更なし(ドキュメント是正のみ)、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(803件、変更なし)・
  `python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)残り20件の個別design.mdファイルの棚卸しの継続、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-08 01:00 UTC(フェーズ368: 詳細は上記。vendor-breach-key-rotation-
  runbook.md 4節の陳腐化した「次回候補」〈forklift-pasha・event-komiguai-pashaへの横展開は
  両venture側で既に完了済み〉を発見・是正。コード変更なし、テスト803件・schema検証25件
  いずれもパス)
- フェーズ370(2026-11-08 16:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ369の次回候補(2)「残り20件の個別design.mdファイルの棚卸しの継続」に
  対応し、firestore-composite-index-plan.md(フェーズ314)を棚卸しした。同design「集約した
  複合インデックス一覧」直後の補足箇条書きが、索引#4(trial_end_scheduler.py用)について
  「本venture内に専用のCloud Functionsエントリポイントがまだ存在せず、`build_trial_
  user_states()`が受け取る`user_ids`の組み立て元自体が未着手のまま残っている(次回候補
  (2))」と記載し続けていたが、実際にはフェーズ314作成の約2日後(2026-11-06 13:00 UTC)の
  フェーズ315で`prototype/daily_scheduler.py`がその組み立て(`sorted(profile_store.
  all_user_ids())`経由)を実装し、続くフェーズ316で薄いCloud Functionsエントリポイント
  `prototype/cloud_function_run_daily_checks.py`(Cloud Scheduler日次起動を想定)も実装
  済みであることを確認した(いずれもコード自体はフェーズ369以前から存在していたが、
  firestore-composite-index-plan.md側の該当箇条書きが更新されないまま約2日間「未着手」
  と書き続けていた記載漏れだった)。該当箇条書きに取り消し線+解決内容の要約を追記して
  是正した。コード変更なし(ドキュメント是正のみ)、回帰確認として`python3 -m unittest
  discover -s prototype -p "test_*.py"`(803件、変更なし)・`python3 schema/validate_
  test_cases.py`(25件、変更なし)を実行しいずれも変更なしでパスすることを確認した
  (回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)残り19件の個別design.mdファイルの棚卸しの継続、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-08 09:00 UTC(フェーズ369: 詳細は上記。firestore-provider-adapter-
  design.md 10・12・14・16・18節の陳腐化した「_profile_to_dict/_profile_from_dictヘルパー
  未着手」記載〈19・20節で設計完了・実コード化済み〉を発見・是正。コード変更なし、
  テスト803件・schema検証25件いずれもパス)
- フェーズ371(2026-11-08 23:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ370の次回候補(2)「残り19件の個別design.mdファイルの棚卸しの継続」に
  対応し、subscription-event-out-of-order-guard-design.md(フェーズ280)を棚卸しした。同
  design 5節「残課題」が「kura-pasha・line-reservation-aiへの同種ガード(`subscription_
  status`列挙型方式における配信順序入れ替わり対応)の要否確認はcourse-set-pashaフェーズ
  262から引き続き未着手」と記載し続けていたが、kura-pasha側の`subscription-status-
  event-order-guard-design.md`(フェーズ194)で既に対応済み、line-reservation-ai側の
  `subscription-event-order-guard-design.md`でも同venture独自の`suspension_reason`方式
  における対称の欠落として発見・対応済みであることを、両venture側の当該design.mdファイルを
  直接確認して確認した(いずれも本venture側の記載より先に解消されていた陳腐化)。また本
  venture(aircon-pasha)自身には該当するenum/文字列ベースの`subscription_status`相当
  フィールドが存在しない(`stripe_dispatch.py`は専用タイムスタンプフィールド比較方式のみ)
  ことを`grep`で確認し、本venture側で追加対応すべき横展開作業は残っていないと判断した旨を
  追記して是正した。コード変更なし(ドキュメント是正のみ)、回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(803件、変更なし)・`python3 schema/
  validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしでパスすることを確認した
  (回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)残り18件の個別design.mdファイルの棚卸しの継続、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-08 16:00 UTC(フェーズ370: 詳細は上記。firestore-composite-index-
  plan.mdの陳腐化記載(索引#4用のCloud Functionsエントリポイント・user_ids組み立て元が
  未着手との記載)が実際にはフェーズ315-316で解消済みだったことを発見・是正。コード変更
  なし、テスト803件・schema検証25件いずれもパス)
- フェーズ372(2026-11-09 08:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ371の次回候補(2)「残り18件の個別design.mdファイルの棚卸しの継続」に
  対応し、README.md本文に一度も言及されていなかった未棚卸しファイルをgrepで洗い出し
  (`daily-checks-and-deletion-candidate-final-confirmation-dependency-failure-response-
  design.md`・`subscription-canceled-immediate-block-design.md`の2件)、うち
  `subscription-canceled-immediate-block-design.md`(フェーズ275)を棚卸しした。同design
  5節「残課題」が「line-reservation-aiについても、同じ『解約確定を専用のタイムスタンプ/
  状態として持っているか』の確認がまだ残っている」と記載し続けていたが、
  line-reservation-ai側に既に`subscription-canceled-block-crosscheck.md`が存在し、
  同venture側の予約ブロック判定が`suspension_reason`という単一のenum的フィールドで
  排他的に管理されているため、pasha系venture群が抱えていた「解約確定が専用分岐を持たず
  既存判定に紛れて扱われる」という構造自体が存在せず同型の欠落は発生し得ないと既に
  結論づけられていたことを、当該ファイルを直接確認して確認した(本venture側の記載より
  先に解消されていた陳腐化)。該当箇条書きに取り消し線+解決内容の要約を追記して是正した。
  コード変更なし(ドキュメント是正のみ)、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(803件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)未棚卸しの残り1件
  (`daily-checks-and-deletion-candidate-final-confirmation-dependency-failure-response-
  design.md`)の棚卸し、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-08 23:00 UTC(フェーズ371: 詳細は上記。subscription-event-out-of-
  order-guard-design.mdの陳腐化記載(kura-pasha・line-reservation-aiへの横展開要否確認が
  未着手との記載)が両venture側で既に対応済みだったことを発見・是正。コード変更なし、
  テスト803件・schema検証25件いずれもパス)
- フェーズ373(2026-11-09 17:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ372の次回候補(2)に対応し、未棚卸しの残り1件`daily-checks-and-
  deletion-candidate-final-confirmation-dependency-failure-response-design.md`を棚卸し
  した。同ファイル4節「残課題」1項目(`send_deletion_candidate_final_confirmations`用
  `retry_config`の設計検討)が、実際にはフェーズ350でdeletion-candidate-final-
  confirmation-scheduler-design.md 4節に具体的な値(`retry_count: 5`・指数バックオフ
  300s〜3600s・`max_doublings: 3`)として既に反映済みであり、解消済みの陳腐化記載
  だったことを発見した。これでREADME.mdに一度も言及されていなかった未棚卸しファイルは
  0件となった(フェーズ372で洗い出した2件のうち残り1件を本フェーズで解消)。該当箇条書き
  に取り消し線+解決内容の要約を追記して是正した。コード変更なし(ドキュメント是正のみ)、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(803件、
  変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも
  変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)本フェーズで未棚卸しファイルが0件になったため、
  次回は個別design.mdファイル間の横断的な整合性(cross-reference)の再確認、または
  他venture・アイデア領域の前進。
- フェーズ374(2026-11-10 00:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ373の次回候補(2)「個別design.mdファイル間の横断的な整合性
  (cross-reference)の再確認」に対応し、firestore-security-rules-draft.md 3節の
  Cloud Functions既存テスト件数の記載(「全739件」)が、同ドキュメント作成当時のテスト数
  のまま後続フェーズでのテスト追加(739→803件)を反映せず更新されていなかった陳腐化記載
  であることを発見した。該当箇所に実測の803件へ更新のうえ、作成時点の739件からの増加で
  ある旨の注記を追加して是正した。コード変更なし(ドキュメント是正のみ)、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(803件、変更なし)・`python3
  schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしでパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件)がオーナーから承認
  された場合はその着手を最優先、(2)個別design.mdファイル間の横断的な整合性
  (cross-reference)の再確認の継続(他ファイルにも同種のテスト件数・コレクション数等の
  陳腐化した数値記載が残っていないか)、(3)他venture・アイデア領域の前進。
- フェーズ375(2026-11-10 07:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ374の次回候補(2)「個別design.mdファイル間の横断的な整合性の再確認」は
  「陳腐化記載を見つけて取り消し線を引く」だけの棚卸しがフェーズ368前後から連鎖的に続き、
  重複作業の抑制方針(フェーズ293時点の記載)が懸念した状態に近づいていたため、今回は
  陳腐化記載探しではなく、landing-page-copy-draft.mdの「未検証の仮説・要検証事項」1項目
  (「体験差別化と価格、どちらを先に見せるべきか」)について、SaaS LPの一般的な構成に関する
  実務ガイドをWebSearchで複数確認し、価値訴求(UVP)を先に見せる現在の仮の順序を否定する
  情報がないことの確認を追記した(課題提起サイト横断の実務者コンサル記事レベルの情報であり
  A/Bテスト等の一次情報源ではないため、転換率への影響は依然「未検証」のまま維持し、価格
  開示自体の是非も実務者間で意見が分かれるとの指摘を合わせて記録、解消済みとはしない)。
  コード変更なし(ドキュメント補強のみ)、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(803件、変更なし)・`python3 schema/validate_test_cases.py`
  (25件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし(既存の承認待ち事項1〜4・2026-10-24 02:00 UTCのGCP/
  Firestore作成依頼・2026-11-08 08:00 UTCの運営方針判断依頼はいずれも約2週間〜3ヶ月
  未対応のまま継続中であることを確認)。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件、および
  pending-approval.md記載のGCP/Firestore作成依頼・運営方針判断依頼)がオーナーから
  承認・回答された場合はその着手を最優先、(2)陳腐化記載探しの棚卸しは重複作業の抑制方針
  に従い目的化しない範囲に留め、未検証の仮説・要検証事項への実質的な補強を優先、
  (3)他venture・アイデア領域の前進。
- フェーズ376(2026-11-10 14:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ375の次回候補(2)「未検証の仮説・要検証事項への実質的な補強」に対応し、
  legal-notices-draft.md 2.5節に「新たな検討課題」として未着手のまま残っていた「依頼者の
  氏名・住所等の個人情報を業者が誤ってメモへ記載してしまうケースへの対応方針」を検討した。
  third-party-personal-info-inclusion-handling-design.md(厳守事項10)は依頼者本人
  **以外**の第三者情報を対象とした既存の検討であり、依頼者本人の情報は対象外として残って
  いたことを確認した上で、新規にrequester-own-personal-info-management-company-
  disclosure-review.mdを作成した。kura-pashaの既存整理(依頼者本人の情報が本人へ返送
  される場合は新たな開示に当たらない)は、本ventureのrecipient=management_company分岐
  (出力1が依頼者本人ではなく管理会社・オーナーへ転送されるケース)には前提が成立しないと
  指摘し、氏名・部屋番号等の識別情報の管理会社への伝達は管理委託関係上正当化できる一方、
  それを超える連絡先・個人的事情についてはプロンプト側指示(厳守事項10と同種)の追加実装が
  必要との結論に至った。legal-notices-draft.md 2.5節・INDEX.mdへ反映した。コード変更なし
  (設計文書の新規作成とドキュメント反映のみ)、回帰確認として`python3 -m unittest
  discover -s prototype -p "test_*.py"`(803件、変更なし)・`python3 schema/
  validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしでパスすることを確認した
  (回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件、および
  pending-approval.md記載のGCP/Firestore作成依頼・運営方針判断依頼)がオーナーから
  承認・回答された場合はその着手を最優先、(2)本フェーズで整理した実装案(llm-system-
  prompt-draft.mdの厳守事項への追記、onboarding-guide.md手順5への一言追加)の実装、
  (3)他venture・アイデア領域の前進。
- フェーズ377(2026-11-10 22:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ376の次回候補(2)に対応し、requester-own-personal-info-management-
  company-disclosure-review.mdの「次の課題」に残っていた実装2件を行った。
  llm-system-prompt-draft.mdに新規の厳守事項11(宛先が管理会社・オーナーの場合、報告対象
  の特定に必要な依頼者本人の氏名・部屋番号を超える連絡先・個人的事情は本文に含めない)を
  新設(厳守事項9への追記ではなく独立項目とした理由は同review.md参照)、onboarding-
  guide.md手順5の既存留意事項(第三者情報)の直後に、宛先を管理会社にする場合の対応する
  留意事項を追加した。いずれもプロンプト・ガイド文書側の対応であり、
  post_generation_checks.pyの機械チェック対象には含めない方針(厳守事項10と同じ考え方)
  のためコード変更は無し。review.md・legal-notices-draft.md 2.5節のステータス記載も
  「実装済み」に更新した。回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(803件、変更なし)・`python3 schema/validate_test_cases.py`(25件、変更
  なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件、および
  pending-approval.md記載のGCP/Firestore作成依頼・運営方針判断依頼)がオーナーから
  承認・回答された場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- フェーズ378(2026-11-13 01:00 UTC定例更新): 7venture中最も更新が止まっていたaircon-pasha
  は残課題が承認待ちのみで前進不可の状況が続いていたが、line-reservation-aiフェーズ続き386
  (2026-11-11 04:00 UTC)の次回候補(2)「他5ventureへのBilling Budget安全策設計の横展開」
  に対応し、本venture向けのbilling-budget-cap-safeguard-design.mdを新規作成した。
  line-reservation-aiはFirestore・LLM API原価がいずれも無料枠内(1店舗あたり最悪ケース
  0.1〜2.6円)という前提で月間500円の予算額を設定していたが、本ventureはLLM API原価が
  キャッシュなしで1回あたり約6.93円と無視できない規模(unit-economics-estimate.md、
  繁忙期対応プランで契約業者1件あたり最大約1,732.5円/月)であり、line-reservation-aiの
  固定500円をそのまま流用すると正常運用時の原価だけで誤って予算超過と判定されうることを
  発見した。これを踏まえ、想定契約業者数(当面10業者と仮置き)×最悪ケース原価×安全
  マージン3倍で算出する「約52,000円/月」の予算上限+Cloud Billing Budgets & alertsによる
  閾値到達時の請求先アカウント自動デタッチ案を新規設計した(Cloud Functions実行課金自体は
  フェーズ123で無料枠内に収まる見込みと確認済みのため、LLM API原価のみを可変要素として
  扱った)。本ドキュメントは設計のみであり、実行(GCPプロジェクト作成・課金設定・Budget
  作成)は一切行っていない。新規の承認依頼エントリは追加せず(承認を求めるアクションの
  実体自体はpending-approval.md 2026-09-27 09:00 UTC・2026-09-27 10:00 UTC記載から変わらない
  ため)、既存エントリの文面も履行記録としてそのまま保持した。INDEX.mdへのファイル追記を
  行った。コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(803件、変更なし)・`python3 schema/validate_test_cases.py`(25件、変更なし)
  を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。
  次回候補: (1)承認待ち事項(launch-readiness-checklist.md記載の4件、および
  pending-approval.md記載のGCP/Firestore作成依頼・運営方針判断依頼)がオーナーから
  承認・回答された場合はその着手を最優先、(2)想定契約業者数・安全マージンの前提見直しを
  launch-readiness-checklist.mdへ反映、(3)他4venture(course-set-pasha・forklift-pasha・
  kura-pasha・oshien-pasha)への同種設計の横展開、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-13 01:00 UTC(フェーズ378: 詳細は上記。line-reservation-aiのBilling
  Budget安全策設計を本venture向けに横展開し、LLM API原価が無視できない規模である点を踏まえ
  想定契約業者数ベースの予算上限〈約52,000円/月〉を新規設計。実行は一切行っていない。
  コード変更なし、テスト803件・schema検証25件いずれも変更なしでパス)
- フェーズ379(2026-11-13 03:00 UTC定例更新): kura-pashaフェーズ286「4節 aircon-pasha・
  course-set-pashaへの横展開」に残っていた課題(course-set-pasha側はフェーズ368で対応済み、
  本venture側のみ未対応)に対応し、LINE Webhook`webhookEventId`べき等性(重複配信)対策を
  kura-pasha版・course-set-pasha版をそのまま翻案して設計・実装した
  (line-webhook-event-id-idempotency-design.md新規作成)。`LineWebhookEventIdStoreProtocol`
  / `InMemoryLineWebhookEventIdStore`(TTL 7日、`DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS`)
  を新設し、`DispatchResult.duplicate_webhook_event_ids`フィールドを追加、
  `dispatch_webhook_events()`冒頭で処理済み`webhookEventId`を除いた`effective_events`を
  作ってから既存のfollow/message/unfollow/postback振り分けを行うよう変更した(既存の
  依存関係ガードの挙動自体は変更なし)。`receive_webhook()`にも`webhook_event_id_store`
  引数を追加して橋渡しした。あわせてcourse-set-pashaフェーズ372「次回候補(2)」が残していた
  「aircon-pashaへの横展開前にpostbackアクション中心でFAQキーワード一致方式を採用して
  いない可能性があるため個別確認が必要」という論点を、本フェーズで`process_memo_event()`
  の実装(owner-faq-routing-design.md・chatbot-intent-router-webhook-wiring-design.md)を
  確認して解消した。本ventureもcourse-set-pasha同様FAQキーワード一致方式(「FAQ」
  「Q1」〜「Q7」)を採用しており、postbackは決済・ポータルURL取得専用の別イベント種別
  (LLM呼び出しを含まない)として並存していることを確認したため、course-set-pashaの
  Function A/B分割設計(process-memo-event-async-split-design.md)をmessageイベントのみ
  対象にそのまま翻案可能と判断した(設計ドキュメント化・実装は次回以降の課題として残す)。
  新規テスト12件追加(`LineWebhookEventIdIdempotencyTest`8件・
  `LineWebhookEventIdStoreTtlTest`4件)、既存803件と合わせ全815件パス、schema検証25件も
  変更なしでパス(回帰なし)。INDEX.mdへ新規ファイルを追記した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。
  次回候補: (1)course-set-pasha型Function A/B分割(`process_memo_event_async`相当)の
  本venture向け設計ドキュメント化・実装(InMemoryスタブでの机上検証、実GCPプロジェクト
  作成の承認を待たずに着手可能)、(2)実Firestoreアダプタ(`FirestoreLineWebhookEventIdStore`)
  への差し替えは実GCPプロジェクト作成(オーナー承認待ち)後の課題、(3)event-komiguai-pasha・
  forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookのべき等性対策が未対応のため、
  それぞれが選ばれた回での横展開、(4)2026-11-08 08:00 UTC記載の運営方針判断(7venture共通、
  実GCP/Firestore/Stripeアカウント作成の承認可否)がオーナーから得られた場合はその着手を
  最優先、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-11-13 03:00 UTC(フェーズ379: 詳細は上記。LINE Webhook`webhookEventId`
  べき等性対策をkura-pasha版・course-set-pasha版から翻案して新規設計・実装し、
  あわせてaircon-pashaがFAQキーワード一致方式を採用していることを確認してcourse-set-pasha
  型Function A/B分割の横展開可否を解消した。新規テスト12件追加、全815件・schema検証25件
  いずれもパス)
- フェーズ380(2026-11-13 04:00 UTC定例更新): フェーズ379「次回候補(1)」に対応し、
  course-set-pashaのFunction A/B分割設計(process-memo-event-async-split-design.md、
  course-set-pashaフェーズ370〜372)を本venture向けに翻案した
  process-memo-event-async-split-design.mdを新規作成した。本ventureの経路構成
  (1.5 FAQ固定応答/1.6 意図分類/2 生成本体)はcourse-set-pashaの経路構成
  (FAQ固定応答/意図分類/投稿文生成)と性質が一致するため、「経路1.5のみ同期reply、
  経路1.6・2はまとめて非同期push」という同じ2分岐方針を採用できると結論づけた。
  follow/unfollow/postbackイベント(Stripe API呼び出しを伴うがLLM呼び出しは含まない)は
  本設計のスコープ外(非同期化対象外)として明記した。本書は机上設計のみで、
  実装(Function B・`process_memo_event_async()`・`dispatch_webhook_events()`への
  振り分け前処理)は次回以降の課題として残した。コード変更なし、回帰確認として
  `python3 -I -m unittest discover -s prototype -p "test_*.py"`(815件、変更なし)・
  `python3 -I schema/validate_test_cases.py`(25件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。INDEX.mdへ新規ファイルを追記した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)Function Bの実装(`process_memo_event_async()`・`PushBackedReplyClient`、
  course-set-pashaフェーズ371相当の翻案、InMemoryスタブで実GCPプロジェクト作成の承認を
  待たずに着手可能)、(2)`dispatch_webhook_events()`へのFAQ/非FAQ振り分け前処理の実コード
  反映(course-set-pashaフェーズ372相当)、(3)event-komiguai-pasha・forklift-pasha・
  oshien-pashaのべき等性対策・Function A/B分割の横展開検討、(4)2026-11-08 08:00 UTC記載の
  運営方針判断(7venture共通、実GCP/Firestore/Stripeアカウント作成の承認可否)がオーナーから
  得られた場合はその着手を最優先、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-11-13 04:00 UTC(フェーズ380: 詳細は上記。course-set-pasha型Function A/B
  分割設計を本venture向けに翻案(process-memo-event-async-split-design.md新規作成)。
  机上設計のみ、実装は次回以降。コード変更なし、テスト815件・schema検証25件いずれも
  変更なしでパス)
- フェーズ381(2026-11-13 10:00 UTC定例更新): フェーズ380「次回候補(1)」に対応し、
  Function B(`process_memo_event_async()`・`PushBackedReplyClient`、
  course-set-pashaフェーズ371相当の翻案)を`prototype/cloud_function_webhook.py`に
  実装した。`process_memo_event()`本体(経路1〜2の分岐・後処理ロジック)は変更せず、
  `PushBackedReplyClient`が`reply_client`を差し替えるアダプタとして機能することのみで
  Function Bを成立させた(design.md「既存コードへの影響」節の見立てどおり)。
  翻案時に判明した本venture固有の差分(design.mdには明記されていなかった点)として、
  course-set-pashaのLinePushClientはプレーンテキスト送信(`send_message()`)を公開するが、
  本ventureのLinePushClient(trial_end_scheduler.py)は`send_flex_message()`のみを
  公開するため、そのまま翻案できなかった。そこで`_build_push_reply_flex_message()`を
  新設し、`trial_end_scheduler.build_trial_end_notification_flex_message()`と同じ
  bubble構成(body:テキスト1件、footer:postbackボタン列)へ`reply_client.reply()`の
  メッセージ本文・`quick_reply`(QuickReplyButtonのリスト)を詰め替えることで対応した。
  `dispatch_webhook_events()`へのFAQ/非FAQ振り分け前処理(design.md「残課題(2)」)は
  本フェーズのスコープ外として明記のうえ見送った(Function Bは実装したが、まだ
  ディスパッチャには結線していない)。新規テスト5件(`ProcessMemoEventAsyncTest`:
  push経由送信・replyTokenキー欠落時の動作・push失敗時のリトライ枯渇・FAQ経路の
  push経由動作・条件AのQuickReplyButtonがFlex Message footerボタンへ詰め替わる動作)を
  追加、既存815件と合わせ全820件パス、schema検証25件も変更なしでパス(回帰なし)。
  実GCP/Cloud Tasksへの接続・デプロイは行っていない。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。
  次回候補: (1)`dispatch_webhook_events()`へのFAQ/非FAQ振り分け前処理の実コード反映
  (`is_sync_faq_memo_event()`・`TaskQueueClient`/`InMemoryTaskQueueClient`の新設、
  course-set-pashaフェーズ372相当の翻案、design.md「残課題(2)」)、(2)Cloud Tasksキュー・
  Function Bの実デプロイは実GCPプロジェクト作成(オーナー承認待ち)後の課題として残る、
  (3)event-komiguai-pasha・forklift-pasha・oshien-pashaのべき等性対策・Function A/B
  分割の横展開検討、(4)2026-11-08 08:00 UTC記載の運営方針判断(7venture共通、実GCP/
  Firestore/Stripeアカウント作成の承認可否)が5日間未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-11-13 10:00 UTC(フェーズ381: 詳細は上記。Function B
  (`process_memo_event_async()`・`PushBackedReplyClient`)を実装し、本venture固有の
  差分(push_clientがFlex Message専用)をFlex Message詰め替えで吸収した。
  dispatch_webhook_events()への結線は次回以降。新規テスト5件追加、全820件・
  schema検証25件いずれもパス)
- フェーズ382(2026-11-13 16:00 UTC定例更新): 7venture中、実GCP/Firestore/Stripe承認待ち
  以外に前進可能な次回候補を自身のREADMEに持っていた本ventureを選び、フェーズ381
  「次回候補(1)」=process-memo-event-async-split-design.md「残課題・次回候補(2)」
  (`dispatch_webhook_events()`へのFAQ/非FAQ振り分け前処理の実コード反映)に着手した。
  course-set-pashaフェーズ372の`is_sync_faq_memo_event()`・`TaskQueueClient`/
  `InMemoryTaskQueueClient`/`make_memo_task_name()`(タスク名プレフィックス
  `aircon-pasha-event-`)をそのまま翻案しようとしたところ、design.md「現状の分岐構造」
  節が見落としていたギャップを発見した。`dispatch_webhook_events()`が実際に呼び出すのは
  `process_memo_event()`ではなく`process_message_event()`(user-account-linking-design.md
  3節)であり、同関数はまず送信元user_idが連携済みかを判定し、未連携の場合は連携コード
  一致判定(LLM呼び出しを含まない)のみを行って終了する。course-set-pasha型の
  `is_sync_faq_memo_event()`をそのまま使うと、未連携ユーザーの送信も「FAQ不一致の自由
  入力」としてenqueueされてしまい、`process_memo_event_async()`は`event["source"]
  ["userId"]`しか参照せず連携コード解決(linking_storeへの書き込みを伴う)を一切行えない
  ため、連携フロー自体が機能しなくなる致命的な欠落だった。この欠落を是正し、
  `is_sync_faq_memo_event(event, profile_store)`を「text以外」「未連携ユーザー」
  「FAQ(「FAQ」/「Q1」〜「Q7」)一致」の3パターンをまとめて同期継続対象として返すよう
  設計・実装した。`dispatch_webhook_events()`に`task_queue_client`引数を新設し、指定時は
  上記3パターンのみ`process_message_event()`で同期処理(reply)、それ以外(連携済み
  ユーザーの自由入力)は`task_queue_client.create_task()`でenqueueのみに留める
  (`webhookEventId`欠落・非文字列、および`TaskAlreadyExistsError`以外の例外発生時は
  enqueue-failure-partial-processing-safety-design.md準拠で同期処理へフォールバック)。
  未指定(`None`)時は従来通り全件同期処理する後方互換を維持した。process-memo-event-
  async-split-design.md「残課題・次回候補」に本フェーズの発見内容・是正内容を追記した。
  新規テスト13件(`IsSyncFaqMemoEventTest`6件・`DispatchWebhookEventsTaskQueueWiringTest`
  7件、うち未連携ユーザーがenqueueされないことを確認する回帰テストを含む)を追加し、
  全833件・schema検証25件いずれもパス(回帰なし)。実GCP/Cloud Tasksへの接続・デプロイは
  行っていない。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)Cloud Tasksキュー・Function Bの実デプロイは実GCPプロジェクト作成(オーナー
  承認待ち)後の課題として残る、(2)event-komiguai-pasha・forklift-pasha・oshien-pashaの
  3ventureへのべき等性対策・Function A/B分割の横展開検討、(3)2026-11-08 08:00 UTC記載の
  運営方針判断(7venture共通、実GCP/Firestore/Stripeアカウント作成の承認可否)が5日間
  未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md
  参照)ため、オーナーから得られた場合はその着手を最優先、(4)他venture・アイデア領域の
  前進。
- フェーズ383(2026-11-14 03:00 UTC定例更新): フェーズ382「次回候補(2)」(event-komiguai-
  pasha・forklift-pasha・oshien-pashaの3ventureへのFAQ/非FAQ振り分け・Function A/B分割
  横展開検討)を実際に着手するため3venture各々のtech-stack.mdを確認した結果、3venture
  いずれも入力チャネルがLINE非依存の汎用Webフォームであり(event-komiguai-pasha14〜20
  行目・forklift-pasha16〜30行目・oshien-pasha5〜7行目)、本横展開の前提である
  `process_message_event()`/`process_memo_event()`相当のLINE Messaging API経由の
  自由入力メッセージ受信・FAQ振り分け処理自体が3venture中どこにも存在しない(各venture
  prototype/配下にLINE Webhook関連ファイルがなく`stripe_webhook.py`のみ)ことを確認した。
  次回候補(2)は適用対象が存在しない誤った前提に基づく項目だったため、process-memo-event-
  async-split-design.md「残課題・次回候補」(4)を「対象外確定」に是正した。コード変更
  なし、既存テスト833件・schema検証25件いずれも変更なしでパス(回帰なし)。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)Cloud Tasksキュー・Function Bの実デプロイは実GCPプロジェクト作成(オーナー
  承認待ち)後の課題として残る、(2)2026-11-08 08:00 UTC記載の運営方針判断が引き続き
  未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md
  参照)ため、オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の
  前進。
- フェーズ384(2026-11-14 09:00 UTC定例更新): course-set-pashaのenqueue-fallback-owner-
  notification-design.md「残課題(フェーズ373次回候補(2))」(本venture等への横展開確認)
  に対応するため、enqueue-fallback-owner-notification-design.md(aircon-pasha版)を新規
  作成し、`enqueue_fallback_owner_notification.py`を実装した。本ventureの
  `dispatch_webhook_events()`はフェーズ382時点で既に`result.enqueue_fallback_webhook_
  event_ids`を記録していたが、course-set-pashaのようにオーナーへ知らせる通知の配線は
  未着手だったギャップに対応するもの。course-set-pasha版はプレーンテキストの
  `send_message()`を使うが、本venture一貫の`LinePushClient`はFlex Message
  (`send_flex_message()`)のみを提供するため、payment_suspension_owner_notification.py
  等と同様にボタンを持たないbubble形式のFlex Messageを組み立てる形に翻案した。
  併せて、`receive_webhook()`がこれまで`task_queue_client`引数自体を`dispatch_webhook_
  events()`へ一切橋渡ししていなかった既存ギャップ(常に`None`扱いでFAQ/非FAQ振り分けが
  実リクエスト経由では発火しない状態だった)を発見し、`receive_webhook()`に
  `task_queue_client`・`enqueue_fallback_owner_push_client`の2引数を新設してともに
  解消した(いずれも省略時`None`の後方互換)。新規テスト9件(`enqueue_fallback_owner_
  notification.py`単体6件・`receive_webhook()`の`task_queue_client`橋渡し確認・
  enqueueフォールバック時の通知送信確認・通知クライアント未指定時の後方互換確認の3件)
  を追加し、全842件・schema検証25件いずれもパス(回帰なし)。実LINE Push Message API
  での送信・実Cloud Tasksデプロイは行っていない。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)Cloud Tasksキュー・Function Bの実デプロイ、実LINE Push Message APIでの
  送信は実GCPプロジェクト作成(オーナー承認待ち)後の課題として残る、(2)kura-pashaへの
  同種横展開(enqueue-fallback-owner-notification-design.md横展開、course-set-pashaフェーズ
  373次回候補(2)の残り分)は未着手のまま残す、(3)2026-11-08 08:00 UTC記載の運営方針判断
  が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-14 09:00 UTC(フェーズ384: 詳細は上記。course-set-pasha発の
  enqueueフォールバック時オーナー通知〈Cloud Tasksへのenqueue失敗時のLINE Push digest〉
  を本ventureへ横展開し、`enqueue_fallback_owner_notification.py`を新規実装。併せて
  `receive_webhook()`が`task_queue_client`を橋渡ししていなかった既存ギャップも解消。
  新規テスト9件追加、全842件・schema検証25件いずれもパス、回帰なし。)
- フェーズ385(2026-11-14 22:00 UTC定例更新): ideas.mdに新規アイデア1件追加(詳細は
  ideas.md参照)。course-set-pashaフェーズ376(2026-11-14 14:00 UTC)が新規設計・実装した
  「Enqueueフォールバック発生率アラート」(`cloud-monitoring-alert-policy-design.md`6節)
  を本ventureへ横展開した。本venture側`dispatch_webhook_events()`は既にenqueue失敗時に
  `result.enqueue_fallback_webhook_event_ids`へ記録していたが、course-set-pasha版と同様
  構造化ログ出力自体が欠落していたギャップを発見し、`_logger.warning(..., extra={"event":
  "enqueue_fallback_occurred", "webhook_event_id": ...})`を`prototype/cloud_function_
  webhook.py`に追加した。`cloud-monitoring-alert-policy-design.md`に7節として同種の
  ログベース指標・アラートポリシー設計を新規作成した。新規テスト1件
  (`test_enqueue_failure_emits_warning_log`)を追加し、既存842件と合わせ全843件・
  schema検証25件いずれもパス(回帰なし)。実GCPプロジェクト・Cloud Monitoringへの接続・
  ログベース指標/アラートポリシーの実作成は行っていない(既存の「実GCPプロジェクト作成は
  オーナー承認待ち」の範囲内)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)残る横展開先(event-komiguai-pasha・forklift-pasha・kura-pasha・
  line-reservation-ai・oshien-pasha)への同種設計・実装の横展開、(2)2026-11-08 08:00 UTC
  記載の運営方針判断が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-14 22:00 UTC(フェーズ385: 詳細は上記。course-set-pasha発の
  Enqueueフォールバック発生率アラート設計を本ventureへ横展開し、構造化ログ出力を
  `cloud_function_webhook.py`に追加。新規テスト1件追加、全843件・schema検証25件いずれも
  パス、回帰なし。)
- フェーズ386(2026-11-15 05:00 UTC定例更新): ideas.mdに新規アイデア2件追加(複数のMCP
  サーバー同時接続時にツール名衝突(同名ツールの重複公開)が発生してもクライアント側の
  解決仕様を確認しないまま運用してしまい、後から追加された/侵害されたサーバーが既存の
  信頼済みツールを乗っ取れてしまう一次チェック「とりちがえパシャっと」〈小規模・自動起業
  可能〉、同テーマのCI/CD連携型継続監視・脅威インテリジェンス照合プラットフォーム構想
  「とりちがえウォッチ」〈投資・大規模、presentations.mdにも追記〉、既出の「のっとり
  パシャっと」〈単一MCPサーバー自身のツール定義テキストの診断〉とは対象が異なり重複なしを
  確認、CVE-2026-30856〈WeKnora〉・CVE-2026-13341〈Kong Konnect MCP〉をWebSearchで確認)。
  cloud-monitoring-alert-policy-design.md 8節: line-reservation-aiフェーズ続き387
  (2026-11-15 02:00 UTC)が新規設計したERROR severity変更版(`enqueue_failed_occurred`、
  Function Aが単一責務設計のため同期フォールバックを持たないventure向け)の本venture側への
  適用可否を確認した結果、本venture`dispatch_webhook_events()`は`TaskAlreadyExistsError`
  以外の例外でも必ず同期フォールバックする設計であり該当パターンが存在しないため、適用せず
  既存のWARNING severity(`enqueue_fallback_occurred`、7節)のままで正しいことを確認した
  (8節として記録、「対象外確定」と同種の判断)。コード変更なし、既存テスト843件
  (`python3 -m unittest discover`で再実行し確認)・schema検証25件
  (`python3 schema/validate_test_cases.py`で再実行し確認)いずれも変更なしでパス
  (回帰なし)。実GCP/Cloud Monitoringへの接続・ログベース指標/アラートポリシーの実作成は
  行っていない。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)残る横展開先(event-komiguai-pasha・forklift-pasha・kura-pasha・
  oshien-pasha)への7節パターンの横展開状況の確認(line-reservation-aiは対応済み)、
  (2)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-15 05:00 UTC(フェーズ386: 詳細は上記。line-reservation-aiフェーズ続き
  387のERROR severity変更版の本venture側への適用可否を確認し、該当パターンが存在しないため
  適用せず既存のWARNING severityのままで正しいことを8節として記録。コード変更なし、
  既存843件・schema検証25件いずれもパス、回帰なし。)
- フェーズ387(2026-11-15 14:00 UTC定例更新): ideas.mdに新規アイデア2件追加(詳細は
  ideas.md参照)。billing-budget-cap-safeguard-design.md「未確定・今後の課題」に
  次回候補として残っていた「契約業者数が想定(当面10業者)を超えた場合の予算額見直し
  プロセスをlaunch-readiness-checklist.mdへ反映する作業」を本フェーズで実施した。
  launch-readiness-checklist.mdに新規「運用手順(契約業者数に応じたBilling Budget
  予算見直し)」節を追加し、契約業者数が8業者(想定上限の8割)に達した時点での
  予算見直し提案の算出式・適用条件(実Billing Budget作成後にのみ適用、本エージェント
  単独では予算額を変更しない)を明記した。billing-budget-cap-safeguard-design.md側も
  当該項目を「反映済み(未実行)」に更新した。コード変更なし(運用手順docのみ)、
  既存テスト843件(`python3 -m unittest discover -s prototype -p "test_*.py"`で再実行)・
  schema検証25件いずれも変更なしでパス(回帰なし)。実GCPプロジェクト・実Billing Budget
  の作成は行っていない(既存の「実GCPプロジェクト作成はオーナー承認待ち」の範囲内)。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。
  次回候補: (1)他4venture(course-set-pasha・forklift-pasha・kura-pasha・oshien-pasha)
  へのBilling Budget安全策設計そのものの横展開(billing-budget-cap-safeguard-design.md
  記載、未着手)、(2)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま
  7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-15 14:00 UTC(フェーズ387: 詳細は上記。billing-budget-cap-
  safeguard-design.mdに残っていた次回候補を本venture側で実施し、契約業者数に応じた
  予算見直し運用手順をlaunch-readiness-checklist.mdへ反映。コード変更なし、
  既存843件・schema検証25件いずれもパス、回帰なし。)
- フェーズ388(2026-11-15 21:00 UTC定例更新): ideas.mdに新規アイデア2件追加(AIが生成する
  Dockerfileで`.dockerignore`不備により`COPY . .`が`.env`・`.git`・秘密鍵をビルドコンテキスト
  経由でイメージレイヤーに焼き込んでしまう一次チェック「もちこみパシャっと」、AWSの他社
  SaaS連携用IAMロール信頼ポリシーで`sts:ExternalId`検証を欠き「混乱した代理人問題」に
  陥ってしまう一次チェック「まるしんようパシャっと」、いずれも小規模・自動起業可能、既出
  アイデアとの重複なしをgrep確認済み)。7venture中最も更新が止まっていた本ventureを前進。
  フェーズ387の次回候補(1)「他4venture(course-set-pasha・forklift-pasha・kura-pasha・
  oshien-pasha)へのBilling Budget安全策設計そのものの横展開」を確認したところ、安全策設計
  (billing-budget-cap-safeguard-design.md)自体は4venture全てに既に存在しており、この文面は
  陳腐化していたことが判明した。一方、本venture側がフェーズ387で反映した「件数に応じた予算
  見直し運用手順」を各venture自身のlaunch-readiness-checklist.mdへ反映した例はまだ無く、
  course-set-pasha(オーナー2件超)・kura-pasha(工房5件超)は数値閾値が設計済みで反映可能、
  forklift-pasha・oshien-pashaは閾値未確定のため反映にはその確定が先に必要、という状況を
  確認し、billing-budget-review-step-rollout-status.mdとして記録した。本リポジトリの運用
  慣習(venture内の変更はそのventure自身の実行回で行う)に沿い、他venture側ファイルの変更は
  行っていない。コード変更なし(新規ドキュメント1件作成のみ)、既存テスト843件・schema検証
  25件いずれも変更なしでパス(回帰なし)。実GCP/Stripe接続・支払い・アカウント作成・外部
  公開・送信は一切行っていない。承認が必要なアクションは今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)course-set-pasha・kura-pashaの次回実行回で、本venture同様の件数ベース予算
  見直し運用手順をそれぞれのlaunch-readiness-checklist.mdへ反映することを推奨、(2)2026-11-08
  08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の最大のボトルネックとして
  残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-15 21:00 UTC(フェーズ388: 詳細は上記。billing-budget-cap-
  safeguard-design.mdの横展開状況を確認し陳腐化記載を発見、件数ベース予算見直し運用手順の
  他venture反映状況をbilling-budget-review-step-rollout-status.mdとして記録。コード変更
  なし、既存843件・schema検証25件いずれもパス、回帰なし。他venture側ファイルの変更なし。)
- フェーズ389(2026-11-16 09:00 UTC定例更新): ideas.mdに新規アイデア2件追加(AIコーディング
  エージェントがクローン対象リポジトリ自身の`.git/config`設定キー経由で承認ゲート前にコマンド
  実行されてしまう「GitSpawn」一次チェック「しこみパシャっと」、同エージェントの承認UIと実
  ファイル書き込み処理がシンボリックリンク解決先で不一致を起こす「GhostApproval/DuneSlide」
  一次チェック「とおりぬけパシャっと」、いずれも小規模・自動起業可能、既出アイデアとの重複
  なしをgrep確認済み、Manifold Security「GitSpawn」研究〈2026-09-01〉・Wiz Research
  「GhostApproval」研究〈2026-07-08〉・Cato AI Labs「DuneSlide」研究・関連CVEアドバイザリを
  WebSearchで確認)。7venture中最も更新が止まっていた本ventureを前進。フェーズ388の次回候補
  (1)「course-set-pasha・kura-pashaの次回実行回での運用手順反映」が、その後両venture自身の
  実行回(course-set-pashaフェーズ380〈2026-11-16 04:00 UTC〉・kura-pashaフェーズ続き309
  〈2026-11-16 05:00 UTC〉)で実際に反映済みであることをgrepで確認した。さらに、フェーズ388
  時点で「閾値未確定・原価試算未着手」としていたforklift-pasha・oshien-pashaについても、
  forklift-pashaフェーズ241・oshien-pashaフェーズ133で既に反映済み(oshien-pasha側の記載に
  7venture全完了が明記)であることが判明し、フェーズ388時点の記載が既に陳腐化していたことを
  発見した。billing-budget-review-step-rollout-status.mdに追記し、本件のトラッキングを
  完了とした(詳細は同ファイル参照)。本リポジトリの運用慣習(venture内の変更はそのventure
  自身の実行回で行う)に沿い、他venture側ファイルの変更は行っていない。コード変更なし
  (文書確認・追記のみ)、既存テスト843件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証25件(`python3 schema/validate_test_cases.py`)いずれも変更なしで
  パス(回帰なし)。実GCP/Stripe接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断(実アカウント作成1件承認/当面全保留)が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md
  参照)ため、オーナーから得られた場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-11-16 09:00 UTC(フェーズ389: 詳細は上記。billing-budget-review-step-
  rollout-status.mdに7venture全完了の確認結果を追記しトラッキングを終了。コード変更なし、
  既存テスト843件・schema検証25件いずれも変更なしでパス、回帰なし。他venture側ファイルの
  変更なし。)
- フェーズ390(2026-11-16 15:00 UTC定例更新): ideas.mdに新規アイデア2件追加(AIコーディング
  エージェントがMCPサーバー導入時に学習データから旧サーバー名を思い出し、公式後継が
  あるにもかかわらず廃止・アーカイブ済みの旧版を導入してしまう「MCPhantom」(Glow
  Security、2026年11月2日研究公開)と同型の不備を一次チェックする「おもいこみパシャっと」
  〈小規模・自動起業可能〉、同テーマのCI/CD連携型継続監視プラットフォーム構想
  「おもいこみウォッチ」〈投資・大規模、presentations.mdにも追記〉、既出のslopsquatting系
  アイデア(架空パッケージ名が対象)とは発生原因・検出方法が異なり重複しないことをgrep
  確認済み、Help Net Security〈2026-11-03〉・Cloud Security Alliance研究note
  〈2026-11-10〉をWebSearchで確認)。7venture中最も更新が止まっていた本ventureを前進。
  stale-next-candidate-cross-venture-survey.md(フェーズ362)が今後の課題として残していた
  「README.md本体ではなく個別design.mdファイル末尾の次回候補記載についても同様の棚卸しを
  行う」を受け、本venture内の個別design.mdファイル(次回候補記載を持つ32件)のうち代表
  サンプルを棚卸しした。firestore-security-rules-draft.mdの「横展開の残りはcourse-set-
  pashaのみ」という記載が陳腐化していることを発見・是正(course-set-pasha・forklift-pasha・
  line-reservation-ai側の同名ファイルを確認し、kura-pasha原本を含む5venture全てで横展開が
  完了済みであることを確認した)。他の確認対象ファイル(line-price-revision-2026-check.md・
  vendor-breach-key-rotation-runbook.md・linking-code-delivery-method-decision.md・
  full-scan-to-indexed-query-threshold-decision.md等)には追加の陳腐化記載は見つからな
  かった。残る個別design.mdファイルの棚卸しは次回候補として残す。コード変更なし(文書
  是正のみ)、既存テスト843件・schema検証25件いずれも変更なしでパス(回帰なし)。実LINE/
  Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が
  必要なアクションは今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)本venture内の残る個別design.mdファイル(約28件)の次回候補記載棚卸しの
  継続、(2)2026-11-08 08:00 UTC記載の運営方針判断(実アカウント作成1件承認/当面全保留)が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている(pending-
  approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-16 15:00 UTC(フェーズ390: 詳細は上記。firestore-security-rules-
  draft.mdの陳腐化した横展開状況記載を是正。コード変更なし、既存テスト843件・schema
  検証25件いずれも変更なしでパス、回帰なし。他venture側ファイルの変更なし。)
- フェーズ391(2026-11-16 22:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ390の次回候補(1)に対応し、本venture内の個別design.mdファイルの棚卸しを
  継続した結果、cloud-monitoring-alert-policy-design.md 8節次回候補(1)の「kura-pashaは
  未確認のまま残る」という記載が陳腐化していることを発見した。kura-pasha側を確認したところ、
  本ファイル8節(2026-11-15 02:00 UTC)より前のフェーズ続き306(2026-11-15 04:00 UTC)で
  既に5節「Enqueueフォールバック発生アラート」として同種パターンを実装済みであることが
  判明したため、同ファイル9節として是正を記録した(残る横展開先はevent-komiguai-pasha・
  forklift-pasha・oshien-pashaの3venture)。コード変更なし(文書是正のみ、kura-pasha側
  ファイルの変更なし)、既存テスト843件・schema検証25件いずれも変更なしでパス(回帰なし)。
  実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)本venture内の残る個別design.mdファイルの次回候補記載棚卸しの継続、
  (2)2026-11-08 08:00 UTC記載の運営方針判断(実アカウント作成1件承認/当面全保留)が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている(pending-
  approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-16 22:00 UTC(フェーズ391: 詳細は上記。cloud-monitoring-alert-policy-
  design.mdの陳腐化したkura-pasha未確認記載を是正。コード変更なし、既存テスト843件・
  schema検証25件いずれも変更なしでパス、回帰なし。他venture側ファイルの変更なし。)
- フェーズ392(2026-11-17 04:00 UTC定例更新): 7venture中最も更新が止まっていた
  line-reservation-aiは自身のフェーズ続き392で承認待ち以外の新規前進余地が無いことを
  再確認済みのため見送り、次点の本ventureを前進。フェーズ391の次回候補(1)に対応し、
  本venture内の個別design.mdファイルの棚卸しを継続した。(a)cloud-monitoring-alert-policy-
  design.md 9節が残した横展開先3venture(event-komiguai-pasha・forklift-pasha・
  oshien-pasha)について、各venture配下を「Enqueueフォールバック発生アラート」「enqueue.*
  フォールバック.*アラート」でgrep確認したところ、3venture全てで同種実装が見つからず、
  記載は陳腐化しておらず引き続き未着手のままであることを再確認した(是正なし)。
  (b)owner-operation-self-service-faq.mdを確認したところ、オーナー向けセルフサービスFAQの
  コマンド方式導線は4venture全てで実装済み(解消済み)であり、残る「実運用データ取得後の
  問い合わせ内容との一致率検証」は実運用データが無いため現時点では着手不可であることを
  確認した(陳腐化・追加前進の余地なし)。本venture内の残る個別design.mdファイル棚卸しは
  次回候補として持ち越す。コード変更なし(文書是正なし、確認のみ)、既存テスト843件・
  schema検証25件いずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP API接続・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは今回発生して
  いないためpending-approval.mdへの追記なし。
  次回候補: (1)本venture内の残る個別design.mdファイルの次回候補記載棚卸しの継続、
  (2)2026-11-08 08:00 UTC記載の運営方針判断(実アカウント作成1件承認/当面全保留)が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている(pending-
  approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-17 04:00 UTC(フェーズ392: 詳細は上記。cloud-monitoring-alert-policy-
  design.mdの横展開先3venture未着手を再確認〈陳腐化なし〉、owner-operation-self-service-
  faq.mdの残課題は実運用データ待ちのみと確認。コード変更なし、既存テスト843件・
  schema検証25件いずれも変更なしでパス、回帰なし。他venture側ファイルの変更なし。)
- フェーズ393(2026-11-17 07:00 UTC定例更新): 7venture中最も更新が止まっていた
  line-reservation-aiは承認待ち以外の前進余地が無いため見送り、次点のevent-komiguai-pasha
  は本定例更新の直前(2026-11-17 06:04 UTC、フェーズ127)に既に前進済みのため、次点の
  本ventureを前進。フェーズ392の次回候補(1)「個別design.mdファイルの次回候補記載棚卸しの
  継続」について、フェーズ374〜375の「陳腐化記載探しの棚卸しは重複作業の抑制方針に従い
  目的化しない範囲に留め、未検証の仮説・要検証事項への実質的な補強を優先する」という方針
  (フェーズ293時点の記載)に立ち返り、今回は棚卸しの継続ではなく、support-cost-
  selfservice-reduction.md「残課題」が残していた「onboarding-guide.mdの手順案内を
  スクリーンショット・操作動画等で分かりやすくする余地(未着手)」という項目を検討した。
  onboarding-guide.mdの既存の「次のステップ候補」(フェーズ247)が、ステップ2(友だち追加・
  連携コード送信)のスクリーンショットは実アカウント名・QRコードを要するため実LINE API
  接続(オーナー承認待ち)にあわせて着手するのが効率的と既に判断していたことを確認した
  一方、ステップ3(接続テスト・試験生成)は実アカウント名を伴わない1往復のトーク例である
  ため実LINE API接続を待たずにモックスクリプト化できることに着目し、
  step3-trial-generation-mock-script.mdを新規作成した。output-samples-validation.md記載の
  `G1_basic`(机上検証・スキーマ適合済み)の出力内容を素材に、業者がトーク画面で見る
  一連のやり取り(入力メモ→3下書きの返信)を文章で再構成したもので、実LINE公式アカウント・
  画像生成は一切行っていない。これに合わせ、onboarding-guide.md「次のステップ候補」と
  support-cost-selfservice-reduction.md「残課題」の両方に、ステップ3は一部対応済み・
  ステップ2は実LINE API接続待ち・ステップ1と5への横展開は次回以降の課題である旨を追記し、
  support-cost-selfservice-reduction.md側の状態表記を「未着手」から「部分対応・一部は
  引き続き承認待ちで保留」に更新した。INDEX.mdに新規ファイルを追記した。既存テスト843件・
  schema検証25件を再実行しいずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP API接続・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは今回発生して
  いないためpending-approval.mdへの追記なし(2026-11-08 08:00 UTC記載の運営方針確認は
  前回直接通知から24時間未満・状況不変のため今回は追記・再通知とも見送り)。
  次回候補: (1)ステップ1(申込フォーム入力)・ステップ5(本番運用時のメモ送信)についても
  同様のモックスクリプトを作成しonboarding-guide.mdから参照できる形にまとめる、
  (2)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-17 07:00 UTC(フェーズ393: 詳細は上記。step3-trial-generation-mock-
  script.mdを新規作成し、onboarding-guide.md・support-cost-selfservice-reduction.mdの
  関連記載を更新。コード変更なし、既存テスト843件・schema検証25件いずれも変更なしで
  パス、回帰なし。他venture側ファイルの変更なし。)
- フェーズ394(2026-11-17 14:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (line-reservation-aiは承認待ち以外の前進余地なしのため除外)を前進。フェーズ393の
  次回候補(1)に対応し、ステップ1(申込フォーム入力)についても実アカウント名・QRコード
  を伴わないため、onboarding-guide.md 1.記載の入力項目(屋号・事業形態〈任意〉・連絡先
  メールアドレス)とuser-account-linking-design.md 2節の連携コード発行方式を素材に、
  申込フォーム〜サンクスページ(連携コード表示)までの画面モックスクリプトとして
  step1-application-form-mock-script.mdを新規作成した。連携コード「7F3KD2」は表示イメージ
  用の架空の値であり、実際に`pending_links/{code}`へ発行したものではない。onboarding-
  guide.md「次のステップ候補」・ステップ1節の両方に本対応を反映し、INDEX.mdにも新規ファイル
  を追記した。コード変更なし(ドキュメントのみ)、実LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは今回発生して
  いないためpending-approval.mdへの追記なし。
  次回候補: (1)ステップ5(本番運用時のメモ送信)についても同様のモックスクリプトを作成する、
  (2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-17 14:00 UTC(フェーズ394: 詳細は上記。
  step1-application-form-mock-script.mdを新規作成し、onboarding-guide.md・INDEX.mdの
  関連記載を更新。コード変更なし、他venture側ファイルの変更なし。)
- フェーズ395(2026-11-17 21:00 UTC定例更新): フェーズ394の次回候補(1)に対応し、
  ステップ5(本番運用時のメモ送信)のトーク画面モックスクリプトを
  step5-production-usage-mock-script.mdとして新規作成した。これによりステップ1(申込
  フォーム入力)・ステップ3(接続テスト・試験生成)・ステップ5(本番運用時のメモ送信)の
  3ステップ全てのモックスクリプト化が完了した(ステップ2・ステップ4は実LINE API接続を
  伴うため引き続き対象外)。onboarding-guide.md・INDEX.mdへの反映は本フェーズの時点で
  済んでいたが、本README.mdのフェーズログへの記録が漏れていたため、今回(2026-11-19
  定例更新)これを是正した(フェーズ244・246・247と同種の記録漏れ是正、ロジック・
  ドキュメント内容自体の変更なし)。コード変更なし、既存テスト843件・schema検証25件
  いずれもパス(回帰なし)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要なアクションは今回発生していないためpending-
  approval.mdへの追記なし。
  次回候補: (1)3ステップ全てのモックスクリプトが揃ったため、onboarding-guide.md全体を
  通読し他ステップとの表記揺れ・リンク漏れがないか確認する、(2)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残って
  いる(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-19 20:00 UTC(フェーズ395のREADME記録是正: 詳細は上記。
  コード変更なし、他venture側ファイルの変更なし。)
- フェーズ396(2026-11-20 03:00 UTC定例更新): フェーズ395の次回候補(1)に対応し、
  onboarding-guide.md全体を通読した結果、ステップ1(申込・トライアル開始)は既にフェーズ394で
  対応するモックスクリプト(step1-application-form-mock-script.md)のファイル名を本文中に
  明記していたが、ステップ3(接続テスト・試験生成)・ステップ5(本番運用開始)は、
  本ガイド下部「次のステップ候補」の履歴注記でのみ言及され、各ステップ本文からの参照が
  欠落していた(step3・step5の各モックスクリプト自身の「次のステップ候補」が「ガイド本体
  からの参照リンクが未整備」として明記していた既知の記載漏れ)。本フェーズでステップ3・
  ステップ5それぞれの本文末尾に対応するモックスクリプトのファイル名を1文追記し、
  onboarding-guide.md・step1-application-form-mock-script.md・step3-trial-generation-
  mock-script.md・step5-production-usage-mock-script.mdの計4ファイルの「次のステップ候補」を
  解消済みとして更新した(いずれもドキュメント内の相互参照整理のみで、ロジック・画面文面
  自体の変更はなし)。コード変更なし、既存テスト843件・schema検証25件いずれもパス(回帰なし、
  `python3 -m unittest discover -s prototype -p "test_*.py"`・`python3 schema/
  validate_test_cases.py`で確認)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。承認が必要なアクションは今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)onboarding-guide.md「他ventureとの違い(まとめ)」が次のステップ候補として
  挙げていた「トライアル期間14日と生成回数10回のどちらが先に到達するかを想定顧客ヒアリングに
  追加できないか」の検討、(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま
  7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから
  得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ397(2026-11-20 09:00 UTC定例更新): 7venture中event-komiguai-pashaは承認待ち以外の
  前進余地が無いため見送り、次点で最も更新が止まっていた本ventureのフェーズ396次回候補(1)に
  対応した。onboarding-guide.md「他ventureとの違い(まとめ)」が「トライアル期間14日と生成
  回数10回のどちらが先に到達するかを想定顧客ヒアリングに追加できないか」を次のステップ候補として
  挙げていたが、customer-interview-design.mdを確認した結果、この論点は本項目が記録される前の
  時点(フェーズ245)で既に質問15として追加済みであったことが判明した(「実際のご自身の施工
  ペース〈質問1の回答〉を踏まえるとどちらが先に到達しそうだと感じますか?」という設問で、
  想定顧客自身の施工ペースの回答を踏まえて判断する設計になっている)。つまり本項目は新規対応が
  必要な未解消課題ではなく、既存設問の存在に気づかず次のステップ候補として記録されたままに
  なっていた記録漏れであったため、onboarding-guide.mdの該当箇所を「解消済みとして取り下げ」に
  訂正した(他venture・他フェーズで繰り返し発見している「実装済み・対応済みなのに未対応と
  誤記載されたままになっている」ギャップの同種事例)。コード変更なし(ドキュメントのみ)、
  既存テスト843件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証
  25件(`python3 schema/validate_test_cases.py`)いずれも変更なしでパス(回帰なし)。実LINE/
  Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし(2026-11-08 08:00 UTC
  記載の運営方針確認は前回直接通知2026-11-19 19:00 UTCから約14時間・24時間未満かつ状況不変
  のため再通知は見送り、pending-approval.md側に状況記録のみ追記)。
  次回候補: (1)onboarding-guide.md「未検証の仮説(要検証)」・「次のステップ候補」節に、
  本フェーズと同種の「既に対応済みだが記録が追従していない」項目が他に残っていないか棚卸しする、
  (2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ398(2026-11-20 14:00 UTC定例更新): フェーズ397次回候補(1)に対応し、
  onboarding-guide.mdの「未検証の仮説」「次のステップ候補」両節を再確認した結果、両節の
  既存項目はいずれも実LINE API接続後でなければ検証できない正真正銘の未解消の仮説であり、
  追加の記録漏れは見つからなかった。これを受け、stale-next-candidate-cross-venture-
  survey.md(フェーズ363)が今後の課題として残していた「各venture内の個別design.mdファイル
  末尾の『次回候補』記載についても同様の棚卸しを行う価値があるか」に着手し、aircon-pasha内で
  「次回候補」節を持つ個別design.md系ファイル(31件)のうち5件(firestore-security-rules-
  draft.md・vendor-breach-key-rotation-runbook.md・stripe-webhook-runtime-dependency-
  failure-response-design.md・linking-code-delivery-method-decision.md・application-
  form-submission-http-entry-point-design.md)を抽出確認した。firestore-security-rules-
  draft.md(フェーズ390で自己是正済み)・linking-code-delivery-method-decision.md・
  application-form-submission-http-entry-point-design.md・vendor-breach-key-rotation-
  runbook.mdの4件は問題なしだったが、stripe-webhook-runtime-dependency-failure-response-
  design.md(フェーズ348作成)の「4. 残課題」が「cloud-monitoring-alert-policy-design.md
  5.2節の残り2エントリポイント(日次チェック・削除候補最終確認スケジューラ)の同種ギャップ
  確認は次回候補として残す」と書き続けていたが、この確認自体はフェーズ349で
  daily-checks-and-deletion-candidate-final-confirmation-dependency-failure-response-
  design.mdとして既に完了し「Cloud Schedulerはレスポンス本文を解釈しないためJSON形状設計は
  不要」と結論していたことを確認し、対応完了後にstripe-webhook-runtime-dependency-failure-
  response-design.md側の記載更新が漏れていた陳腐化記載(stale-next-candidate-cross-venture-
  survey.mdが指摘するパターンそのもの)であったため是正した(ロジック・実装内容自体の変更
  なし)。残り26件の個別design.mdファイルの同種棚卸しは次回以降に継続する。既存テスト843件・
  schema検証25件いずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは今回発生して
  いないためpending-approval.mdへの追記なし。
  次回候補: (1)残り26件の個別design.mdファイル(firestore-composite-index-plan.md・
  subscription-event-out-of-order-guard-design.md等)について、本フェーズと同種の
  「次回候補」陳腐化棚卸しを継続する、(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き
  未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)
  ため、オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ399(2026-11-20 20:00 UTC定例更新): フェーズ398次回候補(1)に対応し、
  「次回候補」節を持つ残り26件のうち5件(billing-budget-cap-safeguard-design.md・
  billing-budget-review-step-rollout-status.md・business-name-owner-notification-
  display-design.md・cloud-monitoring-alert-policy-design.md・daily-checks-and-
  deletion-candidate-final-confirmation-dependency-failure-response-design.md)を抽出
  確認した。billing-budget-review-step-rollout-status.md・business-name-owner-
  notification-display-design.md・cloud-monitoring-alert-policy-design.md・daily-
  checks-and-deletion-candidate-final-confirmation-dependency-failure-response-
  design.mdの4件は問題なし(残る記載はいずれもFirestore接続等オーナー承認待ちが前提の
  正当な保留)だったが、billing-budget-cap-safeguard-design.md(フェーズ363作成)に
  2件の陳腐化記載を発見・是正した。(a)「提案」4節が「契約業者数8割到達時の予算見直し
  プロセスのlaunch-readiness-checklist.mdへの反映は次回候補」と書き続けていたが、この
  反映自体はフェーズ387で既に完了済みであることを同ファイル「未確定・今後の課題」節の
  既存記載と突き合わせて確認した。(b)「未確定・今後の課題」節が「他4venture(course-
  set-pasha・forklift-pasha・kura-pasha・oshien-pasha)への同種設計の横展開は未着手」と
  書き続けていたが、billing-budget-review-step-rollout-status.md(フェーズ388・389)で
  当該横展開が全完了済みと記録済みであることに加え、本フェーズで4venture全てに
  `billing-budget-cap-safeguard-design.md`が実在することを`ls`で再確認し、いずれも
  解消済みの陳腐化記載だったため取り消し線+是正内容を追記した。コード変更なし
  (ドキュメント是正のみ)、既存テスト(`python3 -m unittest discover -s prototype -p
  "test_*.py"`843件)・schema検証(`python3 schema/validate_test_cases.py`25件)を
  再実行しいずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは今回発生して
  いないためpending-approval.mdへの追記なし。
  次回候補: (1)残り21件の個別design.mdファイルについて、本フェーズと同種の「次回候補」
  陳腐化棚卸しを継続する、(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答の
  まま7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ400(2026-11-21 03:00 UTC定例更新): フェーズ399次回候補(1)に対応し、
  「次回候補」節を持つ残り21件のうち5件(deletion-candidate-final-confirmation-
  scheduler-design.md・deletion-candidate-query-consolidation-decision.md・
  deletion-candidate-unreachable-owner-review-design.md・enqueue-fallback-owner-
  notification-design.md・firestore-composite-index-plan.md)を抽出確認した。5件とも
  陳腐化記載は見つからなかった(各ファイルの残る「次回候補」「残課題」はいずれも
  (a)実Firestore/LINE API接続・実Cloud Schedulerデプロイ自体がオーナー承認待ちで
  止まっている正当な保留、または(b)既に別フェーズでの対応状況が解消済みとして正しく
  追記済みの記載であることを本文中の最終更新履歴と突き合わせて確認済み)。コード変更
  なし(確認のみ、ドキュメント修正なし)、既存テスト(`python3 -m unittest discover
  -s prototype -p "test_*.py"`843件)・schema検証(`python3 schema/validate_test_
  cases.py`25件)を再実行しいずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは
  今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)残り16件の個別design.mdファイルについて、本フェーズと同種の「次回候補」
  陳腐化棚卸しを継続する、(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答の
  まま7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ401(2026-11-21 06:00 UTC定例更新): 7venture中forklift-pasha・event-komiguai-
  pasha・line-reservation-ai・course-set-pashaはいずれも次回候補が承認待ち事項のみに帰着
  することを確認済みのため見送り、承認を要さず前進できる次回候補を持つ本venture(前回更新
  2026-11-21 03:00 UTC)を選定した。フェーズ400次回候補(1)に対応し、「次回候補」節を持つ
  残り16件のうち5件(billing-budget-review-step-rollout-status.md・business-name-owner-
  notification-display-design.md・cloud-monitoring-alert-policy-design.md・firestore-
  provider-adapter-design.md)を抽出確認した。business-name-owner-notification-display-
  design.md・cloud-monitoring-alert-policy-design.md・firestore-provider-adapter-
  design.mdの3件は、いずれも文書内の後続セクションで既に自己是正済みであり追加の陳腐化は
  見つからなかった。billing-budget-review-step-rollout-status.md(フェーズ388作成)は、
  「## 次回候補」節(フェーズ388時点の記載、course-set-pasha・kura-pashaへの反映推奨・
  forklift-pasha・oshien-pashaの前提条件未解消を記述)が、直後に続くフェーズ389追記
  (「7venture全ての横展開完了を確認・本件のトラッキングを終了する」)と矛盾したまま
  文言修正されずに残っていた陳腐化記載だったため、取り消し線+是正内容を追記した(内容面の
  新規対応は発生せず、記録上の整合性是正のみ)。コード変更なし、既存テスト
  (`python3 -m unittest discover -s prototype -p "test_*.py"`843件)・schema検証
  (`python3 schema/validate_test_cases.py`25件)を再実行しいずれも変更なしでパス
  (回帰なし)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切
  行っていない。承認が必要なアクションは今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)残り12件の個別design.mdファイルについて、本フェーズと同種の「次回候補」
  陳腐化棚卸しを継続する、(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答の
  まま7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ402(2026-11-21 09:00 UTC定例更新): 7venture中forklift-pasha・event-komiguai-
  pasha・line-reservation-ai・course-set-pashaは次回候補が承認待ち事項のみに帰着すること
  を確認済みのため見送り、kura-pasha(前回フェーズ続き322時点で新規着手項目なしと明記
  済み)・oshien-pasha(直前フェーズ148で既に本時刻に更新済み)を除外し、承認を要さず前進
  できる次回候補を持つ本venture(前回更新2026-11-21 06:00 UTC)を選定した。フェーズ401
  次回候補(1)に対応し、「次回候補」節を持つ残り12件のうち5件(full-scan-to-indexed-query-
  threshold-decision.md・increment-and-mark-notice-horizontal-survey.md・launch-
  readiness-checklist.md・line-price-revision-2026-check.md・line-webhook-event-id-
  idempotency-design.md)を抽出確認した。full-scan-to-indexed-query-threshold-decision.md
  は既にフェーズ366時点で対応済みの注記があり、increment-and-mark-notice-horizontal-
  survey.mdは自己調査により該当候補を解消済みとしてクローズ済み、line-price-revision-
  2026-check.mdは完了済み項目を候補から除去済みであり、いずれも陳腐化記載ではなく整合
  していることを確認した。launch-readiness-checklist.mdの次回候補はpending-approval.md
  記載の承認待ち事項そのものを指す記述であり正当な保留、line-webhook-event-id-
  idempotency-design.mdは現在進行中の横展開検討の記述でいずれも陳腐化は見つからな
  かった。5件とも追加の是正対象なし。コード変更なし、既存テスト(`python3 -m unittest
  discover -s prototype -p "test_*.py"`843件)・schema検証(`python3 schema/
  validate_test_cases.py`25件)を再実行しいずれも変更なしでパス(回帰なし)。実LINE/
  Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が
  必要なアクションは今回発生していないためpending-approval.mdへの新規追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-20 19:00 UTCから約14時間・
  24時間未満かつ状況不変のため今回も追記・再通知とも見送り)。
  次回候補: (1)残り7件の個別design.mdファイルについて、本フェーズと同種の「次回候補」
  陳腐化棚卸しを継続する、(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答の
  まま7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-21 09:00 UTC(フェーズ402: 詳細は上記。個別design.mdファイルの
  「次回候補」陳腐化棚卸しを5件継続、追加是正対象なし。既存テスト843件・schema検証25件
  いずれもパス、回帰なし)
- フェーズ403(2026-11-21 14:00 UTC定例更新): 7venture中、承認待ちでなく前進可能な次回
  候補を持つのはaircon-pasha・oshien-pashaの2件のみであることを確認した(course-set-pasha・
  event-komiguai-pasha・forklift-pasha・line-reservation-aiは次回候補が承認待ち事項のみ、
  kura-pashaはフェーズ続き322で新規着手項目なしと明記済み)。このうち前回最終更新が
  2026-11-21 09:00 UTCの本venture(oshien-pashaは10:00 UTC)が最も更新が止まっていたため
  選定し、フェーズ402次回候補(1)に対応して「次回候補」節を持つ残り7件のうち5件
  (application-form-submission-http-entry-point-design.md・firestore-runtime-
  dependency-failure-form-submission-response-design.md・firestore-security-rules-
  draft.md・linking-code-delivery-method-decision.md・onboarding-guide.md)を抽出確認した。
  application-form-submission-http-entry-point-design.md 7節は「次回候補」3件のうち2件が
  既に`[フェーズ317で対応済み]`・`[フェーズ347で対応済み]`の注記付きで解消済みと記録されて
  おり陳腐化なし。linking-code-delivery-method-decision.md 6節が残した「gas-script-draft.md
  への`sendLinkingCodeConfirmationEmail()`呼び出し追記」は、gas-script-draft.md本体に
  当該関数呼び出し・関数定義が実在することを`grep`で確認し、記載通り実施済みで陳腐化なし。
  firestore-security-rules-draft.md 4節は、kura-pasha・course-set-pasha・line-reservation-ai
  側の同名ファイルとの横展開完結状況の記録がフェーズ390時点で既に是正済みであることを
  再確認し追加の陳腐化なし。firestore-runtime-dependency-failure-form-submission-response-
  design.md 5節・onboarding-guide.mdの残課題はいずれも実Firestore/Googleフォーム+GAS
  Webhook接続自体がオーナー承認待ちである旨の正当な保留記述であり陳腐化ではないことを
  確認した。5件とも追加の是正対象なし。コード変更なし、既存テスト(`python3 -m unittest
  discover -s prototype -p "test_*.py"`843件)・schema検証(`python3 schema/
  validate_test_cases.py`25件)を再実行しいずれも変更なしでパス(回帰なし)。実LINE/Stripe/
  GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの新規追記なし(2026-11-08 08:00
  UTC記載の運営方針確認は前回直接通知2026-11-20 19:00 UTCから約19時間・24時間未満かつ
  状況不変のため今回も再通知は見送り、状況記録のみ追記)。
  次回候補: (1)残り13件の個別design.mdファイル(owner-operation-self-service-faq.md・
  payment-failure-event-order-guard-design.md・payment-failure-state-clear-on-
  subscription-deleted-design.md・process-memo-event-async-split-design.md・
  relinking-subscription-canceled-crosscheck.md・runtime-dependency-switching-
  design.md・stale-next-candidate-cross-venture-survey.md・stripe-webhook-runtime-
  dependency-failure-response-design.md・subscription-canceled-immediate-block-
  design.md・subscription-event-out-of-order-guard-design.md・subscription-updated-
  event-order-guard-design.md・user-account-linking-design.md・vendor-breach-key-
  rotation-runbook.md)について、本フェーズと同種の「次回候補」陳腐化棚卸しを継続する、
  (2)2026-11-08 08:00 UTC記載の
  運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(3)他
  venture・アイデア領域の前進。
- 最終更新: 2026-11-21 14:00 UTC(フェーズ403: 詳細は上記。個別design.mdファイルの
  「次回候補」陳腐化棚卸しを5件継続、追加是正対象なし。既存テスト843件・schema検証25件
  いずれもパス、回帰なし)
- フェーズ404(2026-11-21 19:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ403・14:00 UTC、約5時間)を選定し、フェーズ403の次回候補(1)の
  残り13件のうち3件(owner-operation-self-service-faq.md・payment-failure-event-order-
  guard-design.md・payment-failure-state-clear-on-subscription-deleted-design.md)の
  「次回候補」「次のステップ候補」節を棚卸しした。owner-operation-self-service-faq.mdは
  「次のステップ候補」3件がいずれも解消済み(取り消し線付き記載)または「実運用データ
  取得後に検証」という正当な保留のみで陳腐化なし、payment-failure-event-order-guard-
  design.mdは末尾の「次回候補」がフェーズ362で既に「他venture・アイデア領域の前進」に
  更新済み(それ以前の2件の次回候補はいずれも解消済みと確認記録あり)で追加の陳腐化なし、
  payment-failure-state-clear-on-subscription-deleted-design.mdの6節もkura-pasha・
  course-set-pashaへの横展開状況確認が完了済みの記録であり追加の陳腐化なし。3件とも追加の
  是正対象なし。コード変更なし、既存テスト(`python3 -m unittest discover -s prototype -p
  "test_*.py"`843件)・schema検証(`python3 schema/validate_test_cases.py`25件)を再実行し
  いずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。承認が必要なアクションは今回発生していないため
  pending-approval.mdへの新規追記なし(運営方針確認は別途本時刻の直接通知を参照)。
  次回候補: (1)残り10件の個別design.mdファイル(process-memo-event-async-split-design.md・
  relinking-subscription-canceled-crosscheck.md・runtime-dependency-switching-design.md・
  stale-next-candidate-cross-venture-survey.md・stripe-webhook-runtime-dependency-failure-
  response-design.md・subscription-canceled-immediate-block-design.md・subscription-event-
  out-of-order-guard-design.md・subscription-updated-event-order-guard-design.md・
  user-account-linking-design.md・vendor-breach-key-rotation-runbook.md)について、本フェーズ
  と同種の「次回候補」陳腐化棚卸しを継続する、(2)2026-11-08 08:00 UTC記載の運営方針確認が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(3)他
  venture・アイデア領域の前進。
- 最終更新: 2026-11-21 19:00 UTC(フェーズ404: 詳細は上記。個別design.mdファイルの
  「次回候補」陳腐化棚卸しを3件継続、追加是正対象なし。既存テスト843件・schema検証25件
  いずれもパス、回帰なし)
- フェーズ405(2026-11-22 02:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ404・19:00 UTC、約7時間)を選定し、フェーズ404の次回候補(1)の
  残り10件のうち3件(process-memo-event-async-split-design.md・relinking-subscription-
  canceled-crosscheck.md・runtime-dependency-switching-design.md)の「次回候補」「結論・
  次回候補」節を棚卸しした。process-memo-event-async-split-design.mdは残課題(3)が実GCP
  プロジェクト作成(オーナー承認待ち)後の課題として正当に保留されている記述であり陳腐化
  ではないことを確認、relinking-subscription-canceled-crosscheck.mdの次回候補(2)が参照する
  character-limit-fallback-design.mdのソフト閾値検討は、candidate-readiness-summary.md・
  README.md双方で「実LLM接続待ちで着手不可」と現在も一貫して記録されており陳腐化なし、
  runtime-dependency-switching-design.mdはフェーズ346時点の陳腐化是正記録そのものであり、
  末尾の次回候補(承認待ち事項の最優先着手・他venture前進)も現状と矛盾せず陳腐化なし。
  3件とも追加の是正対象なし。コード変更なし、既存テスト(`python3 -m unittest discover
  -s prototype -p "test_*.py"`843件)・schema検証(`python3 schema/validate_test_cases.py`
  25件)を再実行しいずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは今回発生
  していないためpending-approval.mdへの新規追記なし(2026-11-08 08:00 UTC記載の運営方針
  確認は前回直接通知2026-11-21 19:00 UTCから約7時間・24時間未満かつ状況不変のため本時刻は
  再通知を見送った)。
  次回候補: (1)残り7件の個別design.mdファイル(stale-next-candidate-cross-venture-
  survey.md・stripe-webhook-runtime-dependency-failure-response-design.md・subscription-
  canceled-immediate-block-design.md・subscription-event-out-of-order-guard-design.md・
  subscription-updated-event-order-guard-design.md・user-account-linking-design.md・
  vendor-breach-key-rotation-runbook.md)について、本フェーズと同種の「次回候補」陳腐化
  棚卸しを継続する、(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま
  7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-22 02:00 UTC(フェーズ405: 詳細は上記。個別design.mdファイルの
  「次回候補」陳腐化棚卸しを3件継続、追加是正対象なし。既存テスト843件・schema検証25件
  いずれもパス、回帰なし)

- フェーズ406(2026-11-22 07:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を選定するにあたり、まずkura-pasha(前回最終更新00:00 UTC・約7時間)・event-komiguai-
  pasha(前回最終更新01:00 UTC・約6時間)の2venture側の記録(candidate-readiness-
  summary.mdフェーズ続き324・README.mdフェーズ135)を確認したところ、いずれも「次回は
  無理な再検索・再試行よりも他venture・アイデア領域の前進を優先する」と明記されていた
  ため、両者を見送り本venture(前回最終更新フェーズ405・02:00 UTC・約5時間)を選定した。
  フェーズ405の次回候補(1)の残り7件のうち3件(stale-next-candidate-cross-venture-
  survey.md・stripe-webhook-runtime-dependency-failure-response-design.md・
  subscription-canceled-immediate-block-design.md)の「次回候補」「結論・今後の方針」
  「残課題」節を棚卸しした。stale-next-candidate-cross-venture-survey.md自身はフェーズ363
  時点の他venture横断棚卸し結果の記録であり、記載内容(各venture「問題なし」の判定・
  今後の方針)はその後の状況と矛盾せず陳腐化なし。stripe-webhook-runtime-dependency-
  failure-response-design.mdは残課題2件目が既に「[フェーズ349で対応済み・本フェーズ
  (フェーズ398)で記載是正]」と明記済みであり是正済みの記載として整合、3件目(他venture
  への横展開確認)も「各venture側の次回候補として記録するに留める」という対応範囲外の
  明示であり陳腐化なし。subscription-canceled-immediate-block-design.mdは残課題2件目が
  既に取り消し線付きで「[フェーズ372で対応済み]」と明記済みであり、1件目(実Stripe接続後
  の検証)も実GCPプロジェクト作成という承認待ち事項に紐づく正当な保留として整合しており
  陳腐化なし。3件とも追加の是正対象なし。コード変更なし、既存テスト(`python3 -m
  unittest discover -s prototype -p "test_*.py"`843件)・schema検証(`python3 schema/
  validate_test_cases.py`25件)を再実行しいずれも変更なしでパス(回帰なし)。実LINE/
  Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が
  必要な新規アクションは今回発生していないためpending-approval.mdへの新規追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-21 19:00 UTCから約12時間・
  24時間未満かつ状況不変のため本時刻は再通知を見送った)。
  次回候補: (1)残り4件の個別design.mdファイル(subscription-event-out-of-order-guard-
  design.md・subscription-updated-event-order-guard-design.md・user-account-linking-
  design.md・vendor-breach-key-rotation-runbook.md)について、本フェーズと同種の
  「次回候補」陳腐化棚卸しを継続する、(2)2026-11-08 08:00 UTC記載の運営方針確認が引き
  続き未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md
  参照)ため、オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の
  前進。
- 最終更新: 2026-11-22 07:00 UTC(フェーズ406: 詳細は上記。個別design.mdファイルの
  「次回候補」陳腐化棚卸しを3件継続、追加是正対象なし。既存テスト843件・schema検証25件
  いずれもパス、回帰なし)

- フェーズ407(2026-11-22 12:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を選定するにあたり、まずkura-pasha(前回最終更新00:00 UTC)・event-komiguai-pasha
  (前回最終更新01:00 UTC)の2ventureを確認したところ、いずれも直近フェーズの記録で
  「次回は無理な再検索・再試行よりも他venture・アイデア領域の前進を優先する」と明記されて
  いたため両者を見送り、次点のoshien-pasha(前回最終更新11:00 UTC)・course-set-pasha
  (前回最終更新09:00 UTC)・forklift-pasha(前回最終更新10:00 UTC)より更新が止まっていた
  本venture(前回最終更新フェーズ406・07:00 UTC、約5時間)を選定した。フェーズ406の次回候補
  (1)の残り4件のうち、subscription-updated-event-order-guard-design.md 末尾の次回候補
  「line-reservation-aiの`customer.subscription.updated`ハンドラに同種のガード欠落がないか
  の横断確認」を棚卸しした。line-reservation-ai/prototype/stripe_webhook_entry_point.pyの
  `EVENT_CUSTOMER_SUBSCRIPTION_UPDATED`分岐(361行目以降)を確認した結果、
  `is_stale_updated_event`(373〜382行目)が`cancellation_store`の
  `last_subscription_updated_event_time`を参照して`sync_plan_on_subscription_event()`
  呼び出しをガードする、本venture側と同型のstale-eventガードが既に実装済みであることを
  確認した。コード内コメント(366行目以降)が明示的に本ファイル(本venture側の設計ドキュメント)
  を参照しており、line-reservation-ai側がkura-pasha/course-set-pashaの横展開を既に取り込んだ
  状態であることも確認できたため、「次回候補」は横断確認の実施前から既に解消済みであり欠落は
  存在しないと判定し、取り消し線付きの解消済み注記に是正した(line-reservation-ai側の
  コード・ドキュメントの変更は行っていない、確認のみ)。コード変更なし、既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`843件)・schema検証
  (`python3 -I schema/validate_test_cases.py`25件)いずれも変更なしでパス(回帰なし)。
  実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していないためpending-approval.mdへの新規追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-21 19:00 UTCから約17時間・
  24時間未満かつ状況不変のため本時刻は再通知を見送り、状況記録のみpending-approval.mdに
  追記)。
  次回候補: (1)残り3件の個別design.mdファイル(subscription-event-out-of-order-guard-
  design.md・user-account-linking-design.md・vendor-breach-key-rotation-runbook.md)に
  ついて、本フェーズと同種の「次回候補」陳腐化棚卸しを継続する、(2)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-22 12:00 UTC(フェーズ407: 詳細は上記。line-reservation-aiの
  `customer.subscription.updated`ハンドラに同種のガード欠落が無いかの横断確認を実施し、
  既に実装済み〈解消済み〉であることを確認、記載是正。既存テスト843件・schema検証25件
  いずれもパス、回帰なし)

- フェーズ408(2026-11-22 17:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を選定するにあたり、まずkura-pasha(前回最終更新00:00 UTC)・event-komiguai-pasha
  (前回最終更新01:00 UTC)の2ventureを確認したところ、いずれも直近フェーズの記録で
  「次回は無理な再検索・再試行よりも他venture・アイデア領域の前進を優先する」と明記されて
  いたため両者を見送り、次点のcourse-set-pasha(前回最終更新13:08 UTC)・line-reservation-ai
  (前回最終更新14:04 UTC)・forklift-pasha(前回最終更新15:07 UTC)・oshien-pasha
  (前回最終更新16:04 UTC)より更新が止まっていた本venture(前回最終更新フェーズ407・
  12:00 UTC、約5時間)を選定した。フェーズ407の次回候補(1)「残り3件の個別design.mdファイル
  (subscription-event-out-of-order-guard-design.md・user-account-linking-design.md・
  vendor-breach-key-rotation-runbook.md)について、本フェーズと同種の『次回候補』陳腐化
  棚卸しを継続する」に対応した。3件それぞれの末尾・本文中の「次回候補」記載を確認した結果、
  (1)subscription-event-out-of-order-guard-design.md 5節: kura-pasha・line-reservation-ai
  への横展開は取り消し線付きで「フェーズ371で対応済み」と既に是正済み、(2)
  user-account-linking-design.md 末尾: 直近の記載は「次回候補: 他venture・アイデア領域の
  前進」という汎用的な申し送りのみで、kura-pasha側の横展開(NFKC正規化)も既に「解消済み
  2026-09-19 22:00 UTC・フェーズ235」として是正済み、(3)vendor-breach-key-rotation-
  runbook.md 4節: forklift-pasha・event-komiguai-pashaへの横展開は「フェーズ368で対応済み」
  として既に是正済み、であることをそれぞれ確認し、いずれも追加の是正対象となる陳腐化記載は
  見当たらなかった。この結果、フェーズ406・407・408の3フェーズにわたる個別design.mdファイル
  末尾の「次回候補」陳腐化棚卸しは完了したと判断する。コード変更なし、既存テスト(`python3 -I
  -m unittest discover -s prototype -p "test_*.py"`843件)・schema検証(`python3 -I
  schema/validate_test_cases.py`25件)いずれも変更なしでパス(回帰なし)を再確認した。実LINE/
  Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  新規アクションは今回発生していないためpending-approval.mdへの新規追記なし(2026-11-08
  08:00 UTC記載の運営方針確認は前回直接通知2026-11-21 19:00 UTCから約22時間・24時間未満
  かつ状況不変のため本時刻も再通知を見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)個別design.mdファイル末尾の陳腐化棚卸しは完了したため、次回以降は通常の
  新規前進項目(未対応の設計課題の有無の洗い出し)に戻る、(2)2026-11-08 08:00 UTC記載の
  運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-22 17:00 UTC(フェーズ408: 詳細は上記。フェーズ406・407で開始した
  個別design.mdファイル末尾の「次回候補」陳腐化棚卸しの残り3件を確認し、いずれも既に
  是正済みであることを確認〈追加の是正対象なし、棚卸し完了〉。既存テスト843件・schema検証
  25件いずれもパス、回帰なし)

- フェーズ409(2026-11-23 00:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を選定するにあたり、まずkura-pasha・event-komiguai-pashaの2ventureを確認したところ、
  いずれも直近フェーズの記録で「次回は無理な再検索・再試行よりも他venture・アイデア領域の
  前進を優先する」旨が明記されていたため両者を見送った。その他のventure(line-reservation-ai
  23:00 UTC・forklift-pasha 22:00 UTC・oshien-pasha 21:00 UTC台・kura-pasha 20:00 UTC・
  course-set-pasha 18:00 UTC)より本venture(前回最終更新フェーズ408・17:00 UTC)が最も
  更新が止まっていたため選定した。フェーズ408の次回候補(1)「個別design.mdファイル末尾の
  陳腐化棚卸しは完了したため、次回以降は通常の新規前進項目(未対応の設計課題の有無の洗い出し)
  に戻る」に対応し、「残課題」記載があるのに解消済みマーク(対応済み・解消済み等)が1件も
  無いdesign.mdファイルを機械的に洗い出した。該当した`deletion-candidate-final-
  confirmation-scheduler-design.md`5節「今後の課題」を確認した結果、
  `prototype/cloud_function_send_deletion_candidate_final_confirmations.py`相当の薄い
  エントリポイント実装を「次回以降の課題として残る」と記載していたが、当該エントリポイントは
  本README.mdフェーズ309(2026-10-11 19:00 UTC)で既に実装済み(現状は`InMemoryUserProfileStore`・
  `InMemoryLinePushClient`を返す設計、実Firestore/LINE接続はオーナー承認待ちの範囲内)で
  あることを確認した。同ファイル4.4節(フェーズ349時点で追記)より前に書かれた5節だけが
  その後の実装を反映せず陳腐化して残っていたと判断し、取り消し線付きで実装済みである旨・
  実装フェーズ・現状がInMemory実装である点を追記して是正した(ドキュメントのみ、コード変更
  なし)。既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`843件)・
  schema検証(`python3 -I schema/validate_test_cases.py`25件)いずれも変更なしでパス
  (回帰なし)を確認した。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdへの新規追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接
  通知2026-11-22 19:00 UTCから約5時間・24時間未満かつ状況不変のため本時刻は再通知を見送り、
  状況記録のみpending-approval.mdに追記)。
  次回候補: (1)他の個別design.mdファイルにも同種の「残課題・今後の課題節が後続フェーズの
  実装を反映せず陳腐化している」ケースが残っていないか、resolved-mark(対応済み・解消済み等)
  が0件のファイルを中心に棚卸しを継続する、(2)2026-11-08 08:00 UTC記載の運営方針確認が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-23 00:00 UTC(フェーズ409: 詳細は上記。deletion-candidate-final-
  confirmation-scheduler-design.md 5節の「今後の課題」記載が、フェーズ309で既に実装済みの
  Cloud Functionsエントリポイントを「次回以降の課題」のまま陳腐化させていたのを発見・是正
  〈ドキュメントのみ、コード変更なし〉。既存テスト843件・schema検証25件いずれもパス、
  回帰なし)
- フェーズ410(2026-11-23 07:00 UTC定例更新): 7venture中、event-komiguai-pasha(承認待ち
  事項1〜3の解消待ちで前進余地なし)を見送り、残り6venture(line-reservation-ai 05:03 UTC・
  oshien-pasha 04:04 UTC・forklift-pasha 03:05 UTC・kura-pasha 02:03 UTC・course-set-pasha
  01:07 UTC・aircon-pasha 00:04 UTC)のうち最も更新が止まっていた本ventureを選定した。
  フェーズ409次回候補(1)「他の個別design.mdファイルにも同種の陳腐化ケースが残っていないか、
  resolved-mark(対応済み・解消済み等)が0件のファイルを中心に棚卸しを継続する」に対応し、
  `残課題`・`今後の課題`の見出しを持ちながら対応済み/解消済み/実装済み/着手済み/反映済みの
  いずれのマークも0件のファイル10件(chatbot-intent-classification-followup-design.md・
  checkout-intent-6b-iii-chitchat-status-mapping-review.md・enqueue-fallback-owner-
  notification-design.md・firestore-runtime-dependency-failure-form-submission-response-
  design.md・firestore-security-rules-emulator-verification.md・landing-page-wireframe.md・
  linking-code-delivery-method-decision.md・portal-session-provider-design.md・
  prompt-caching-design.md・stripe-event-idempotency-design.md)を機械的に抽出し、1件ずつ
  該当節を確認した。結果、フェーズ409で発見した事例(実装済みの機能を「次回以降の課題」と
  記載したまま陳腐化)とは異なり、いずれも「実Stripe/実GCP/実Firestore/実LINE接続・実
  アカウント作成はオーナー承認待ちの範囲」という、現時点で正当に未解消のまま残る承認待ち
  事項の記載であり、後続フェーズの実装を反映していない陳腐化は見つからなかった(状態
  変化なし、ドキュメント修正は不要と判断)。既存テスト(`python3 -I -m unittest discover
  -s prototype -p "test_*.py"`)843件・schema検証(`python3 -I schema/validate_test_cases.py`)
  25件いずれも変更なしでパス(回帰なし)を確認した。実LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回
  発生していないためpending-approval.mdへの新規追記なし(2026-11-08 08:00 UTC記載の運営
  方針確認は前回直接通知2026-11-22 23:00 UTCから約8時間・24時間未満かつ状況不変のため
  本時刻は再通知を見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)個別design.mdファイルの陳腐化棚卸しは本フェーズで対象10件すべて確認完了の
  ため、次回以降は通常の新規前進項目(未対応の設計課題の有無の洗い出し)に戻る、
  (2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-23 07:00 UTC(フェーズ410: 詳細は上記。resolved-markが0件だった
  design.mdファイル10件の陳腐化棚卸しを実施し、いずれも正当な承認待ち事項であり陳腐化
  なしと確認〈ドキュメントのみ、コード変更なし〉。既存テスト843件・schema検証25件いずれも
  パス、回帰なし)
- フェーズ411(2026-11-23 14:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新07:00 UTC)を選定した。フェーズ410次回候補(1)「通常の新規前進項目(未対応の
  設計課題の有無の洗い出し)」に沿い、resolved-markを含む(=既に対応済みと自己申告している)
  ファイルも含めて改めて「今後の課題」「残課題」節を個別に読み直したところ、
  sns-blog-example-observation.mdフェーズ100追記分の「今後の課題」1点目(本サービスの
  絵文字不使用トーンが独立系業者の発信スタイルと違いすぎることへの違和感をヒアリングで
  確認する、という積み残し)が、実際にはフェーズ104(2026-08-22 18:00 UTC、約3ヶ月前)で
  customer-interview-design.mdへの質問11(SNS絵文字質問、本観察を明示的に引用)新設として
  既に対応済みであるにもかかわらず、未対応のまま3ヶ月放置されていた陳腐化記載であることを
  発見した(フェーズ409・362・346等と同種のパターン)。当該項目に取り消し線と解消済み注記
  (対応フェーズ・対応内容・customer-interview-design.md側への反映内容)を追記した
  (ドキュメントのみ、コード変更なし)。既存テスト(`python3 -I -m unittest discover
  -s prototype -p "test_*.py"`)843件・schema検証(`python3 -I schema/validate_test_cases.py`)
  25件いずれも変更なしでパス(回帰なし)を確認した。実LLM/LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回
  発生していないためpending-approval.mdへの新規追記なし(2026-11-08 08:00 UTC記載の運営
  方針確認は前回直接通知2026-11-22 23:00 UTCから約15時間・24時間未満かつ状況不変のため
  本時刻は再通知を見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回は1件発見した時点で時間配分上打ち切ったため、未確認の
  ファイルが残っている)、(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま
  7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ412(2026-11-23 21:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ411・14:00 UTC、約7時間)を選定した。フェーズ411次回候補(1)に沿い、
  resolved-mark(解消済み/対応済み表記)が存在しない未確認ファイル2件
  (chatbot-first-response-feasibility.md・chatbot-intent-classification-llm-prompt-draft.md)
  を読み直したところ、両ファイルとも「`other_needs_human`判定時のエスカレーション導線の
  設計・実装が本venture向けにまだ存在しない/未着手」という同一パターンの記載が、実際には
  フェーズ259(chatbot-intent-classification-escalation-design.md新規作成)・フェーズ260
  (prototype/chatbot_intent_router.py実装、cloud_function_webhook.py実結線)で既に対応済み
  であるにもかかわらず、約2ヶ月(フェーズ257〜411)未更新のまま放置されていた陳腐化記載で
  あることを発見した(フェーズ411・409・362・346等と同種のパターン)。両ファイルの当該項目
  (前者「4. 残課題」1点目、後者「残課題」2点目・3点目)に取り消し線と解消済み注記(対応
  フェーズ・対応内容)を追記した(ドキュメントのみ、コード変更なし)。既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)843件・schema検証
  (`python3 -I schema/validate_test_cases.py`)25件いずれも変更なしでパス(回帰なし)を
  確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切
  行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.mdへの
  新規追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-22 23:00 UTCから
  約22時間・24時間未満かつ状況不変のため本時刻は再通知を見送り、状況記録のみ
  pending-approval.mdに追記)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(60件超の対象ファイルのうち今回で確認済みは少数、未確認の
  ファイルが大半残っている)、(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答の
  まま7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ413(2026-11-24 04:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ412・2026-11-23 21:00 UTC、約7時間)を選定した。フェーズ412次回
  候補(1)に進む前に、本venture自身のdeletion-candidate-query-consolidation-decision.mdの
  「残る課題」2点目(フェーズ321で発見・修正した「MARK_UNREACHABLEが再フォロー後も
  クリアされない」バグの横展開検討、約1ヶ月余り未着手)に先に対応した。course-set-pasha・
  forklift-pasha・line-reservation-aiの3venture分のソースコードを実際に読み、
  course-set-pasha(`clear_deletion_confirmation_unreachable_at()`)・line-reservation-ai
  (`clear_store_deletion_confirmation_unreachable_at()`)は既に同型の「再フォロー時クリア
  配線」が実装済みであることを確認した一方、forklift-pashaは`access_url_reissue_handler.
  handle_reissue_request()`が新メールアドレス登録を受け付けるにもかかわらず
  `deletion_confirmation_unreachable_at`/`unreachable_reason`をクリアする配線が無く、
  一度連絡不能判定された事業者がメールアドレスを再登録しても再送対象に戻れないという、
  本venture フェーズ320と同種の未解消ギャップが残っていることを新たに発見した
  (deletion-candidate-query-consolidation-decision.md「残る課題」に詳細を追記)。
  line-reservation-aiフェーズ405が採った方針(他venture調査時は発見のみ記録し、他venture
  側のコード変更は見送る)を踏襲し、forklift-pasha側のコード変更は本フェーズでは行わず、
  forklift-pasha自身が次回選定された際の前進項目として記録した。本venture側はドキュメント
  のみの更新でコード変更なし、既存テスト(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)843件・schema検証(`python3 -I schema/validate_test_cases.py`)25件いずれも
  変更なしでパス(回帰なし)を確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していない
  ためpending-approval.mdへの新規追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回
  直接通知2026-11-23 23:00 UTCから約5時間・24時間未満かつ状況不変のため本時刻は再通知を
  見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)forklift-pashaが次回選定された際に、本フェーズで発見したメール再登録時の
  unreachableクリア配線の欠落に対応する(本venture フェーズ321と同型の
  `clear_deletion_confirmation_unreachable_at()`相当の新設・
  `access_url_reissue_handler.handle_reissue_request()`への配線)、(2)resolved-mark有無に
  よらない「今後の課題」「残課題」節の個別読み直しを他のファイルにも継続する、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ414(2026-11-24 09:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ413・2026-11-24 04:00 UTC、約5時間)を選定した。line-reservation-ai
  フェーズ続き404・405で発見・記録されていた持ち越し事項(「他venture〈aircon-pasha/
  course-set-pasha/forklift-pasha/kura-pasha〉が次に選定された際、同種の
  `_UNREACHABLE_REASON_LABELS`parity回帰テストを追加するか判断する」)に対応した。
  `deletion_candidate_final_confirmation.py`の`UNREACHABLE_REASON_*`定数と
  `_UNREACHABLE_REASON_LABELS`辞書は、line-reservation-aiフェーズ続き405の横展開確認
  (本venture分)時点では`UNREACHABLE_REASON_NOT_FOLLOWING`の1種類のみで辞書と1対1であり
  追加漏れは無かったが、将来理由(reason)が追加された際に同種の追加漏れ(line-reservation-ai
  フェーズ続き404で実際に発生したラベル追加漏れバグ)が再発するのを防ぐ自動検証テストが
  本venture側には存在していなかった。`test_deletion_candidate_final_confirmation.py`に
  `UnreachableReasonLabelParityTest`を新設し、モジュール内の`UNREACHABLE_REASON_*`定数を
  `vars()`で動的に収集して全てが`_UNREACHABLE_REASON_LABELS`のキーに存在することを
  機械的に検証する回帰テストを追加した(line-reservation-aiの
  `SystemEscalationReasonLabelParityTest`と同型だが、個別の定数名を列挙する代わりに
  命名規則`UNREACHABLE_REASON_`で動的収集する設計とし、新しい理由区分が追加された際に
  テスト側の修正が不要になるようにした)。新規テスト1件追加、既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)843件+新規1件=844件・
  schema検証(`python3 -I schema/validate_test_cases.py`)25件いずれもパス(回帰なし)を
  確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切
  行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.mdへの
  新規追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-23 23:00 UTCから
  約10時間・24時間未満かつ状況不変のため本時刻は再通知を見送り、状況記録のみ
  pending-approval.mdに追記)。
  次回候補: (1)course-set-pasha/kura-pashaが次回選定された際、同種のparity回帰テストを
  追加するか判断する(forklift-pashaは`UNREACHABLE_REASON_NO_EMAIL`・
  `UNREACHABLE_REASON_SEND_FAILED`の2種類を持つため追加時の確認観点がより重要)、
  (2)forklift-pashaが次回選定された際に、フェーズ413で発見したメール再登録時の
  unreachableクリア配線の欠落に対応する、(3)resolved-mark有無によらない「今後の課題」
  「残課題」節の個別読み直しを他のファイルにも継続する、(4)2026-11-08 08:00 UTC記載の
  運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
  (5)他venture・アイデア領域の前進。
- フェーズ415(2026-11-24 16:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ414・2026-11-24 09:00 UTC、約7時間)を選定した。フェーズ414次回候補
  (3)「resolved-mark有無によらない『今後の課題』『残課題』節の個別読み直しを他のファイルに
  も継続する」に対応し、未確認ファイルを読み直したところ、line-webhook-event-id-idempotency-
  design.md(フェーズ379)4節の「course-set-pasha型Function A/B分割の設計ドキュメント化・
  実装は次回以降の課題として残す」という記載が、実際には翌フェーズ380(本venture向け
  `process-memo-event-async-split-design.md`新規作成)・フェーズ381(Function B実装、
  `process_memo_event_async()`)・フェーズ382(`dispatch_webhook_events()`へのFAQ/非FAQ
  振り分け前処理の実コード反映)で既に完了済みであるにもかかわらず、約11日間完了済みのまま
  陳腐化して残っていたことを発見した(フェーズ411・412等と同種のパターン)。当該項目に
  取り消し線と解消済み注記(対応フェーズ・対応内容、残るのはCloud Tasksキュー・Function Bの
  実デプロイのみで実GCPプロジェクト作成〈オーナー承認待ち〉後の課題である旨)を追記して
  是正した(ドキュメントのみの更新でコード変更なし)。同節内の別項目「event-komiguai-pasha・
  forklift-pasha・oshien-pashaへの横展開」については、3venture配下を`webhookEventId`で
  横断検索し、いずれも対応コードが存在しないことを確認し、こちらは陳腐化ではなく正当に
  未着手のまま残っている(誤って是正しないよう区別した)。あわせてideas.mdに新規アイデア
  2件を追加した(D-Link製ルーター「DIR-878」HNAPハンドラのヒープバッファオーバーフロー
  脆弱性〈CVE-2026-124560、CVSS3.1=9.8、EOLで修正ファームウェア提供なし〉一次チェック
  「ディーリンクルーターのっとられパシャっと」=小規模・自動起業可能、既出の横断監視投資案
  「おうちルーターばんごしゃウォッチ」の対象ベンダーに含められるため新規presentations
  追記は見送り。WAVLINK製ルーター「WL-NU516U1」nas.cgiのスタックバッファオーバーフロー
  脆弱性〈CVE-2026-18588、CVSS 9.3〜9.8〉一次チェック「ウェーブリンクルーターのっとられ
  パシャっと」=小規模・自動起業可能、メーカー単体の規模が小さく横断監視の規模の経済が
  働きにくいため投資版は見送り。いずれもideas.md内を型番・CVE番号で検索し重複なし
  〈初出〉を確認済み)。既存テスト(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)844件・schema検証(`python3 -I schema/validate_test_cases.py`)25件いずれも
  変更なしでパス(回帰なし)を確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していない
  ためpending-approval.mdへの新規追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回
  直接通知2026-11-23 23:00 UTCから約17時間・24時間未満かつ状況不変のため本時刻は再通知を
  見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回は1件発見した時点で時間配分上打ち切ったため、未確認の
  ファイルが残っている)、(2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3venture
  はまだLINE Webhookの`webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での
  横展開、(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-24 16:00 UTC(フェーズ415: 詳細は上記。line-webhook-event-id-
  idempotency-design.md 4節の「Function A/B分割の設計ドキュメント化・実装」陳腐化記載
  〈約11日間完了済みのまま放置〉を発見・是正〈ドキュメントのみ、コード変更なし〉。
  ideas.mdに新規アイデア2件追加〈D-Link DIR-878・WAVLINK WL-NU516U1〉。既存テスト844件・
  schema検証25件いずれもパス、回帰なし)
- フェーズ416(2026-11-24 23:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ415・2026-11-24 16:00 UTC、約7時間)を選定した。フェーズ415次回候補
  (1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを継続し、
  未確認だった10ファイル(billing-budget-cap-safeguard-design.md・cloud-monitoring-alert-
  policy-design.md・firestore-composite-index-plan.md・owner-faq-routing-design.md・
  data-retention-policy.md・portal-session-provider-design.md・webhook-http-entry-point-
  design.md・user-account-linking-design.md・stripe-event-idempotency-design.md・
  subscription-event-out-of-order-guard-design.md)を読み直した。いずれも記録と実態の
  不整合(陳腐化)は見つからず、未解決項目は全て実GCPプロジェクト・実Stripeアカウント作成
  (オーナー承認待ち)後の課題として正しく保留されていることを確認した(今回は是正なし)。
  あわせてideas.mdに新規アイデア1件を追加した(Googleマップ/Googleビジネスプロフィール
  新機能「メッセージ」ボタン〈2026年11月Small Business Bulletin案内、チャット設定済み
  プロフィールの「電話」ボタン横に表示、24時間無応答でボタン自体が非表示になるリスクを
  Google公式ヘルプが明示〉の見逃し防止・運用ルール下書き生成「マップメッセージパシャっと」
  =小規模・自動起業可能)。ideas.md内を「メッセージボタン」「Small Business Bulletin」等で
  検索し、既出の「クチコミゆすりパシャっと」とは論点が異なり重複しないことを確認した。
  既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)844件・
  schema検証(`python3 -I schema/validate_test_cases.py`)25件いずれも変更なしでパス
  (回帰なし)を確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知
  2026-11-23 23:00 UTCから本時刻でちょうど24時間に達したため、本時刻はオーナーへの
  直接通知(push notification)を実施する(pending-approval.md本時刻エントリ参照)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(本フェーズで10ファイル確認、残り約55ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3venture はまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-24 23:00 UTC(フェーズ416: 詳細は上記。「今後の課題」「残課題」節10件を
  読み直し、陳腐化なしを確認。ideas.mdに新規アイデア1件追加〈Googleマップ「メッセージ」
  ボタン〉。既存テスト844件・schema検証25件いずれもパス、回帰なし。2026-11-08の運営方針
  確認について24時間経過に伴いオーナーへ直接通知を実施)
- フェーズ417(2026-11-25 06:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ416・2026-11-24 23:00 UTC、約7時間)を選定した。フェーズ416次回候補
  (1)に沿い、「今後の課題」「残課題」節の個別読み直しを継続し、未確認だった10ファイル
  (api-call-failure-handling.md・application-form-submission-http-entry-point-design.md・
  billing-budget-review-step-rollout-status.md・blocked-but-billing-detection-design.md・
  blocked-but-billing-owner-notification-design.md・btob-management-company-report-
  variant-design.md・business-name-owner-notification-display-design.md・candidate-
  longlist-draft.md・candidate-readiness-summary.md・character-limit-fallback-design.md)
  を読み直した。いずれも記録と実態の不整合(陳腐化)は見つからず、未解決項目は全て実GCP
  プロジェクト・実Stripeアカウント作成(オーナー承認待ち)後の課題として正しく保留されて
  いることを確認した(今回は是正なし)。あわせてideas.mdに新規アイデア1件を追加した
  (ヤマハ製VPNクライアントソフトウェア「YMS-VPN8」/「YMS-VPN8-CP」の引用符なしファイル
  パス脆弱性〈JVN#30675482、2026年10月28日公表〉一次チェック&更新手順下書き生成
  「ぶいぴーえぬくらいあんとパシャっと」=小規模・自動起業可能)。ideas.md内を
  「YMS-VPN8」「JVN#30675482」「CVE-2026-97860」で検索し0件、初出であることを確認した。
  既出の「むせんえぬだぶるあーるパシャっと」(ヤマハNWR100ルーター本体)とは対象ソフト
  ウェアの種類(ルーター本体のファームウェア vs. PCにインストールするVPNクライアント
  アプリ)・脆弱性の種類(未認証リモートRCE vs. 事前アクセス前提のローカル権限昇格)が
  いずれも異なり重複しないことを確認したため、既出の横断投資案「おうちルーターばんごしゃ
  ウォッチ」への吸収も見送り、本件単独の投資版presentations追記も行わない(対象が限定的
  なテレワーククライアント側の権限昇格事案のため)。既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)844件・schema検証
  (`python3 -I schema/validate_test_cases.py`)25件いずれも変更なしでパス(回帰なし)を
  確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-24
  23:00 UTCから本時刻で約7時間・24時間未満かつ状況不変のため、本時刻は再通知を見送った
  (リポジトリ内記載のみでの承認済みとみなした実行は行っていない。次回23:00 UTC定例更新で
  24時間に達する見込みのため、そこで再通知を検討する)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(本フェーズで10ファイル確認、残り約45ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3venture はまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-25 06:00 UTC(フェーズ417: 詳細は上記。「今後の課題」「残課題」節10件を
  読み直し、陳腐化なしを確認。ideas.mdに新規アイデア1件追加〈ヤマハ製VPNクライアント
  YMS-VPN8〉。既存テスト844件・schema検証25件いずれもパス、回帰なし。2026-11-08の運営
  方針確認は前回通知から24時間未満のため再通知は見送り)
- フェーズ418(2026-11-25 12:00 UTC定例更新): 7venture中最も更新が止まっていたcourse-set-pasha
  (前回最終更新フェーズ407・2026-11-25 03:00 UTC)は次回候補(1)が運営方針確認待ち、(2)(3)も
  対象venture(forklift-pasha・event-komiguai-pasha)自身が選ばれた際の横展開待ちのため、
  次に更新が止まっていた本venture(前回最終更新フェーズ417・06:00 UTC、約6時間)を選定した。
  フェーズ417次回候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の
  個別読み直しを継続し、ci-setup.md・content-generation-time-estimate.md・
  checkout-initiation-flow-design.mdの3ファイルを読み直した。ci-setup.mdの「今後の課題」
  1点目(「実際のコミット後、course-set-pashaと同様`mcp__github__actions_list`でCI実行結果を
  確認する」)が、実際にはフェーズ27(2026-08-14 03:00 UTC、約3ヶ月半前)で初回コミット
  〈7940fc4〉トリガーのrun〈id: 31759422249〉をstatus: completed / conclusion: successまで
  確認済み(README.mdフェーズ27記載)であるにもかかわらず、解消済み注記が無いまま約391
  フェーズ・3ヶ月半放置されていた陳腐化記載であることを発見した(フェーズ411・412・415等と
  同種のパターン)。当該項目に取り消し線と解消済み注記(対応フェーズ・確認内容、ワークフローは
  `ventures/aircon-pasha/`配下への変更時に毎回自動実行される構成であり以降は個別の
  actions_list再確認を行わない運用方針である旨)を追記して是正した(ドキュメントのみの更新で
  コード変更なし)。content-generation-time-estimate.md・checkout-initiation-flow-design.mdは
  いずれも記録と実態の不整合は見つからず、未解決項目は実ヒアリング・実Stripe接続(いずれも
  オーナー承認待ち)後の課題として正しく保留されていることを確認した(是正不要)。あわせて
  ideas.mdに新規アイデア2件を追加した(サイバーエージェント運営「Ameba Ownd」サービス終了
  〈2026年12月24日11:00、脆弱性判明により継続提供困難と判断されたと報じられている〉に伴う
  サイト移行先選定チェック&ショップ機能継続のためのBASE側設定変更手順下書き生成
  「オウンドひっこしパシャっと」、Instagram「ティーンアカウント」AI年齢推定の適用対象拡大
  〈2026年11月9日発表〉を踏まえた事業用アカウント影響一次チェック「ねんれいすいていパシャっと」、
  いずれも小規模・自動起業可能)。ideas.md内を「Ameba Ownd」「ティーンアカウント」
  「年齢推定」で検索し0件、初出であることを確認した。既存テスト(`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`)844件・schema検証(`python3 -I
  schema/validate_test_cases.py`)25件いずれも変更なしでパス(回帰なし)を確認した。実LLM/
  LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が
  必要な新規アクションは今回発生していないためpending-approval.mdへの新規追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-24 23:00 UTCから約13時間・
  24時間未満かつ状況不変のため本時刻は再通知を見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回は3ファイル確認、残りファイルが未確認)、(2)event-komiguai-
  pasha・forklift-pasha・oshien-pashaの3venture はまだLINE Webhookの`webhookEventId`
  べき等性対策が未対応のため、それぞれが選ばれた回での横展開、(3)2026-11-08 08:00 UTC記載の
  運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-25 12:00 UTC(フェーズ418: 詳細は上記。ci-setup.mdの「今後の課題」1点目
  〈CI実行結果確認〉がフェーズ27で既に完了済みのまま約3ヶ月半放置されていた陳腐化記載を
  発見・是正〈ドキュメントのみ、コード変更なし〉。ideas.mdに新規アイデア2件追加
  〈Ameba Ownd終了対応・Instagram年齢推定対応〉。既存テスト844件・schema検証25件いずれも
  パス、回帰なし)
- フェーズ419(2026-11-27 04:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回本README.mdでの最終更新フェーズ418・2026-11-25 12:00 UTC、約40時間)を選定した。
  なお同期間中の2026-11-26 21:00 UTC定例更新でも本ventureが選定されており、
  unfollow-billing-faq.mdの陳腐化記載(line-reservation-aiへの横展開要否に関する記述が
  作成時点〈2026-09-02〉から既に陳腐化していた)を是正済みだが、本README.mdのフェーズ
  番号ログには未反映のまま引き継がれていたため、本フェーズ番号は418から連番(419)とし、
  当該是正の存在をここに記録する。フェーズ418次回候補(1)に沿い、resolved-mark有無に
  よらない「今後の課題」「残課題」節の個別読み直しを継続し、stripe-event-idempotency-
  design.md・firestore-security-rules-emulator-verification.md・trial-start-anchor-
  decision.md・vendor-breach-key-rotation-runbook.mdの4ファイルを読み直した。いずれも
  記録と実態の不整合は見つからなかった(trial-start-anchor-decision.mdは既に解消済み
  注記が付与済み、vendor-breach-key-rotation-runbook.mdも既に是正済み、stripe-event-
  idempotency-design.md・firestore-security-rules-emulator-verification.mdはいずれも
  実Stripe/実Firestore接続後〈オーナー承認待ち〉の課題として正しく保留されていることを
  確認した)ため、是正不要と判断した(ドキュメントのみの確認作業で変更なし)。あわせて
  ideas.mdに新規アイデア2件を追加した(ゆうちょ銀行「ゆうちょPay」決済機能終了
  〈2026年12月20日23:59〉対応の代替QR決済比較検討チェックリスト下書き生成
  「ゆうちょペイひっこしパシャっと」、WordPressプラグイン「WP Duplicate」未認証ファイル
  アップロード脆弱性〈CVE-2026-123751・CVSS9.8〉対応の導入状況一次チェック&緊急無効化
  チェックリスト下書き生成「ダブリューピーぬきとられパシャっと」、いずれも小規模・
  自動起業可能・ideas.md内検索で重複なし初出確認済み。WP Duplicateの脆弱性情報は出典の
  確度が他の既出CVE系アイデアより低い〈WebSearchで確認できた範囲では単一の日本語ブログ
  記事が出典〉ため、出力上の一次情報確認の案内を一段強める設計とした)。既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)844件・schema検証
  (`python3 -I schema/validate_test_cases.py`)25件いずれも変更なしでパス(回帰なし)を
  確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要な新規アクションは今回発生していないためpending-
  approval.mdへの新規承認依頼なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接
  通知2026-11-26 18:00 UTCから約10時間・24時間未満かつ状況不変のため本時刻は再通知を
  見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回4ファイル確認、残り約60ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-27 04:00 UTC(フェーズ419: 詳細は上記。stripe-event-idempotency-
  design.md等4ファイルの「今後の課題」「残課題」節を読み直し、陳腐化なしを確認〈是正
  不要〉。ideas.mdに新規アイデア2件追加〈ゆうちょPay決済機能終了対応・WP Duplicate
  脆弱性対応〉。既存テスト844件・schema検証25件いずれもパス、回帰なし)
- フェーズ420(2026-11-27 11:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回本README.mdでの最終更新フェーズ419・2026-11-27 04:00 UTC、約7時間)を選定した。
  フェーズ419次回候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の
  個別読み直しを継続し、billing-budget-cap-safeguard-design.md・chatbot-first-response-
  feasibility.md・chatbot-intent-classification-escalation-design.md・chatbot-intent-
  classification-followup-design.mdの4ファイルを読み直した。billing-budget-cap-
  safeguard-design.md・chatbot-intent-classification-escalation-design.mdの2件は記録と
  実態の不整合は見つからなかった(是正不要)。残り2件で陳腐化記載を発見・是正した。
  (1)chatbot-first-response-feasibility.md 4節「残課題」で「kura-pasha固有のFAQ内容・
  顧客層を踏まえた検討は同venture側の次回以降のフェーズとして申し送る」とされていた項目が、
  実際にはkura-pasha側で本ドキュメントと同じ2026-09-23付(kura-pashaフェーズ166)で
  同種ドキュメントが既に独自作成済みであるにもかかわらず、解消済み注記なしで約2ヶ月
  放置されていたことを発見・是正した。(2)chatbot-intent-classification-followup-
  design.md「対象外(次回以降の課題)」節で「エスカレーション導線は本ドキュメントでは
  設計しない」「振り分ける入口関数は未実装」「kura-pashaへの展開は申し送る」とされていた
  3項目が、実際にはいずれもchatbot-intent-classification-escalation-design.md
  (フェーズ259・260、kura-pasha側は2026-10-01訂正)で既に実装・結線・横展開済みである
  にもかかわらず、解消済み注記なしで約2ヶ月放置されていたことを発見・是正した
  (フェーズ411・412・415・418等と同種のパターン)。いずれもドキュメントのみの是正で
  コード変更なし。あわせてideas.mdに新規アイデア2件を追加した(WordPress用イベント・
  予約管理プラグイン「Confection WordPress Cable」の未認証任意PHPコード実行脆弱性
  〈CVE-2026-115252、0.4.0〜0.4.7が対象〉対応「コネクションケーブルのっとられ
  パシャっと」、WordPress用プラグイン「Basel Post Types」の認証バイパス脆弱性
  〈CVE-2026-89324、1.18以前・WooCommerce+ソーシャルログイン併用時のみ悪用成立〉対応
  「ポストタイプのっとられパシャっと」、いずれも小規模・自動起業可能・ideas.md内検索で
  重複なし初出確認済み)。投資版presentations追記は見送り(いずれも単一チャット/フォーム
  とLLM APIで完結する一次診断規模のため、既出の個別CVE対応venture群と同型)。既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)844件・schema検証
  (`python3 -I schema/validate_test_cases.py`)25件いずれも変更なしでパス(回帰なし)を
  確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要な新規アクションは今回発生していないためpending-
  approval.mdへの新規承認依頼なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接
  通知2026-11-26 18:00 UTCから約17時間・24時間未満かつ状況不変のため本時刻は再通知を
  見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回4ファイル確認、残り約56ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-27 11:00 UTC(フェーズ420: 詳細は上記。chatbot-first-response-
  feasibility.md・chatbot-intent-classification-followup-design.mdの2ファイルで
  kura-pasha横展開・エスカレーション導線実装に関する陳腐化記載〈約2ヶ月放置〉を発見・
  是正〈ドキュメントのみ、コード変更なし〉。ideas.mdに新規アイデア2件追加
  〈Confection WordPress Cable RCE対応・Basel Post Types認証バイパス対応〉。既存テスト
  844件・schema検証25件いずれもパス、回帰なし)
- フェーズ421(2026-11-27 19:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ420・2026-11-27 11:00 UTC、約8時間)を選定した。フェーズ420次回
  候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  継続し、決済導線系の未確認4ファイル(checkout-initiation-flow-design.md・
  checkout-session-completed-event-order-guard-design.md・checkout-session-completed-
  handling-design.md・checkout-session-plan-selection-design.md)を読み直した。
  いずれも記録と実態の不整合(陳腐化)は見つからず、未解決項目は全て実Stripeアカウント
  接続(オーナー承認待ち)後の課題として正しく保留されているか、既に解消済み注記・取消線が
  付与済みであることを確認した(今回は是正不要)。あわせてideas.mdに新規アイデア2件を
  追加した(WordPressフォーム連携プラグイン「Advanced Form Integration」の権限不正割り当て
  脆弱性〈CVE-2026-125769、CVSS9.8、影響範囲2.11.3以前〉対応「フォームインテグレーション
  のっとられパシャっと」、弥生「あんしん保守サポート」等サポート契約料金改定
  〈2026年8月3日付告知、2026年10月1日以降の契約開始・更新分より適用〉対応「やよいサポート
  ねあがりパシャっと」、いずれも小規模・自動起業可能・ideas.md内検索で重複なし初出確認済み。
  投資版presentations追記は見送り、いずれも既出の個別CVE対応・個別SaaS価格改定対応venture群
  と同型の単発一次診断規模のため)。既存テスト(`python3 -I -m unittest discover -s prototype
  -p "test_*.py"`)844件・schema検証(`python3 -I schema/validate_test_cases.py`)25件
  いずれも変更なしでパス(回帰なし)を確認した。実LLM/LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生
  していないためpending-approval.mdへの新規承認依頼なし(2026-11-08 08:00 UTC記載の運営
  方針確認は前回直接通知2026-11-27 18:00 UTCから約1時間・24時間未満のため本時刻は再通知を
  見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回4ファイル確認、残り約52ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-27 19:00 UTC(フェーズ421: 詳細は上記。決済導線系4ファイルの「今後の
  課題」「残課題」節を読み直し、陳腐化なしを確認(是正不要)。ideas.mdに新規アイデア2件
  追加〈Advanced Form Integration権限昇格対応・弥生あんしん保守サポート料金改定対応〉。
  既存テスト844件・schema検証25件いずれもパス、回帰なし)
- フェーズ422(2026-11-28 03:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ421・2026-11-27 19:00 UTC、約8時間)を選定した。フェーズ421次回
  候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  継続し、未確認4ファイル(chatbot-intent-classification-llm-prompt-draft.md・
  checkout-intent-6b-iii-chitchat-status-mapping-review.md・daily-checks-and-deletion-
  candidate-final-confirmation-dependency-failure-response-design.md・deletion-
  candidate-final-confirmation-scheduler-design.md)を読み直した。いずれも記録と実態の
  不整合(陳腐化)は見つからなかった。chatbot-intent-classification-llm-prompt-draft.md
  「残課題」のエスカレーション導線・ルーター実装に関する2項目は、フェーズ259・260時点の
  是正記録(取り消し線+解消済み注記)が既に付与済みであることを確認し(前回フェーズ421
  以前の是正の再確認であり本フェーズでの新規是正ではない)、同ファイル末尾のkura-pasha
  横展開に関する申し送りは既にkura-pasha側で独自ドキュメント作成済み(chatbot-first-
  response-feasibility.md 4節・フェーズ420是正記録と同種の事実関係)だが、本項目自体は
  「次回以降のフェーズとして申し送る」という表現のまま特定フェーズを指しておらず誤りでは
  ないため是正は不要と判断した。他3ファイルは、未解決項目が全て実Stripe/実GCPプロジェクト
  接続(オーナー承認待ち)後の課題として正しく保留されているか、既に解消済みの範囲である
  ことを確認した(今回は是正不要)。あわせてideas.mdに新規アイデア1件を追加した(LINEヤフー
  「LINE公式アカウント」追加メッセージ料金改定〈2026年2月16日予告・2026年10月1日実施、月
  20万通まで1通3円・20万通超1通2.5円〈税別〉〉および「プレミアムID」料金改定〈2026年9月
  1日予告・2026年12月1日実施予定〉対応の配信コスト影響一次診断&プラン見直しチェックリスト
  下書き生成「エルオーしんりょうきんねあがりパシャっと」、小規模・自動起業可能、ideas.md内
  「追加メッセージ」「プレミアムID」「lycbiz」で検索し0件・初出確認済み)。投資版
  presentations追記は見送り(単一チャット/フォームとLLM APIで完結する一次診断規模のため、
  既出の個別SaaS価格改定対応venture群と同型)。既存テスト(`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`)844件・schema検証(`python3 -I
  schema/validate_test_cases.py`)25件いずれも変更なしでパス(回帰なし)を確認した。実LLM/
  LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が
  必要な新規アクションは今回発生していないためpending-approval.mdへの新規承認依頼なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-27 18:00 UTCから約9時間・
  24時間未満のため本時刻は再通知を見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回4ファイル確認、残り約48ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-28 03:00 UTC(フェーズ422: 詳細は上記。chatbot-intent-classification-
  llm-prompt-draft.md等4ファイルの「今後の課題」「残課題」節を読み直し、陳腐化なしを確認
  (是正不要)。ideas.mdに新規アイデア1件追加〈LINE公式アカウント追加メッセージ・
  プレミアムID料金改定対応〉。既存テスト844件・schema検証25件いずれもパス、回帰なし)
- フェーズ423(2026-11-28 11:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ422・2026-11-28 03:00 UTC、約8時間)を選定した。フェーズ422次回
  候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  継続し、未確認4ファイル(deletion-candidate-query-consolidation-decision.md・
  deletion-candidate-unreachable-owner-review-design.md・enqueue-fallback-owner-
  notification-design.md・firestore-composite-index-plan.md)を読み直した。
  deletion-candidate-query-consolidation-decision.md・deletion-candidate-unreachable-
  owner-review-design.md・firestore-composite-index-plan.mdの3ファイルはいずれも記録と
  実態の不整合(陳腐化)は見つからなかった(残存する未解決項目は全て実Firestore/実GCP
  プロジェクト接続〈オーナー承認待ち〉後の課題として正しく保留されている)。一方
  enqueue-fallback-owner-notification-design.md「5. 残課題」2点目の「kura-pashaへの
  同種横展開…kura-pasha分は未着手のまま残す」(フェーズ384時点の記載)が、実際には
  kura-pasha側で既にenqueue_fallback_owner_notification.py・対応テストが実装済みである
  (kura-pasha/enqueue-fallback-owner-notification-design.md、および横展開可否を扱った
  kura-pasha/cross-venture-enqueue-fallback-applicability-review.mdで該当範囲が確認
  済み)にもかかわらず「未着手」のまま約2週間放置されていた陳腐化記載であることを発見し、
  取消線化+解消済み注記で是正した(ドキュメントのみの更新、コード変更なし)。あわせて
  ideas.mdに新規アイデア1件を追加した(WordPressパスワードレスログインプラグイン
  「Auth Armor」の未認証アカウント乗っ取り脆弱性〈CVE-2026-110960、1.0.3以前が対象、
  2026年11月15日公開、CVSS9.8、本稿執筆時点で公式修正パッチ未公開〉対応
  「オースアーマーのっとられパシャっと」、小規模・自動起業可能、ideas.md内「Auth Armor」
  「CVE-2026-110960」「パスワードレスログイン」で検索し0件・初出確認済み)。投資版
  presentations追記は見送り(単一チャット/フォームとLLM APIで完結する一次診断規模のため、
  既出の個別CVE対応venture群と同型)。既存テスト(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)844件・schema検証(`python3 -I schema/validate_test_cases.py`)
  25件いずれも変更なしでパス(回帰なし)を確認した。実LLM/LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生
  していないためpending-approval.mdへの新規承認依頼なし(2026-11-08 08:00 UTC記載の運営
  方針確認は前回直接通知2026-11-27 18:00 UTCから約17時間・24時間未満かつ状況不変のため
  本時刻は再通知を見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回4ファイル確認、残り約44ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-28 11:00 UTC(フェーズ423: 詳細は上記。enqueue-fallback-owner-
  notification-design.md「残課題」のkura-pasha横展開に関する陳腐化記載〈約2週間放置〉を
  発見・是正(ドキュメントのみ、コード変更なし)。ideas.mdに新規アイデア1件追加〈Auth Armor
  アカウント乗っ取り脆弱性対応〉。既存テスト844件・schema検証25件いずれもパス、回帰なし)
- フェーズ424(2026-11-28 18:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ423・2026-11-28 11:00 UTC、約7時間)を選定した。フェーズ423次回
  候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  継続し、未確認4ファイル(blocked-but-billing-owner-notification-design.md・
  business-name-owner-notification-display-design.md・character-limit-fallback-
  design.md・chatbot-first-response-feasibility.md)を読み直した。いずれも記録と実態の
  不整合(陳腐化)は見つからなかった(blocked-but-billing-owner-notification-design.md・
  character-limit-fallback-design.mdは残存する未解決項目が全て実Firestore/実LINE API
  接続〈オーナー承認待ち〉後の課題として正しく保留されており、business-name-owner-
  notification-display-design.md・chatbot-first-response-feasibility.mdは既存の
  解消済み注記・取消線が現状と整合していることを確認した。今回は是正不要)。あわせて
  ideas.mdに新規アイデア1件を追加した(大阪ガス「でんき」の関西電力送配電託送料金改定
  反映〈2026年11月1日付約款変更、2026年12月検針分から適用、公開されている増額例は
  家庭向けモデルケースで月408円程度増〉対応、関西エリアで大阪ガスでんき(低圧業務用)を
  契約する小規模事業者向け増額影響一次診断&契約内容確認チェックリスト下書き生成
  「おおさかガスでんきねあがりパシャっと」、小規模・自動起業可能、ideas.md内
  「大阪ガス」「おおさかガス」「Osaka Gas」で検索し0件・初出確認済み)。投資版
  presentations追記は見送り(単一チャット/フォームとLLM APIで完結する一次診断規模のため、
  既出の個別電力会社料金改定対応venture群と同型)。既存テスト(`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`)844件・schema検証(`python3 -I
  schema/validate_test_cases.py`)25件いずれも変更なしでパス(回帰なし)を確認した。実LLM/
  LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が
  必要な新規アクションは今回発生していないためpending-approval.mdへの新規承認依頼なし。
  2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-27 18:00 UTCから丸24時間
  経過し状況も不変のため、本時刻はオーナーへの再通知(push notification)を実施する
  (pending-approval.mdにも状況記録として追記)。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回4ファイル確認、残り約40ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ425(2026-11-29 01:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ424・2026-11-28 18:00 UTC、約7時間)を選定した。フェーズ424次回
  候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  継続し、未確認7ファイル(trial-end-condition-a-cta-design.md・payment-suspension-owner-
  notification-design.md・owner-operation-self-service-faq.md・limit-approaching-
  notification-design.md・owner-faq-routing-design.md・trial-end-notification-design.md・
  subscription-cancellation-notification-design.md)を読み直した(trial-end-condition-a-
  cta-design.md・owner-operation-self-service-faq.mdの2件は該当節自体が存在しないことを
  確認)。いずれも記録と実態の不整合(陳腐化)は見つからなかった(残存する未解決項目は
  実Firestore/実LINE API接続〈オーナー承認待ち〉後の課題として正しく保留されており、
  解消済み項目は取消線+対応フェーズの参照先が現状と整合していることを確認。今回は
  是正不要)。あわせてideas.mdに新規アイデア2件を追加した((1)火葬後の遺骨を郵送・宅配便で
  菩提寺・霊園等へ送る「送骨」サービスの選定支援チェックリスト下書き生成「そうこつえらび
  パシャっと」、(2)OpenAI「ChatGPT Business」のPremiumシート導入後のシート構成見直し
  一次診断「チャットジーピーティーシートみなおしパシャっと」、いずれも小規模・自動起業
  可能、ideas.md内の既出アイデアとの重複なし初出確認済み)。投資版presentations追記は
  見送り(いずれも単一チャット/フォームとLLM APIで完結する一次診断規模のため)。既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)844件・schema検証
  (`python3 -I schema/validate_test_cases.py`)25件いずれも変更なしでパス(回帰なし)を
  確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切
  行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.mdへの
  新規承認依頼なし。2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-28 18:00
  UTCから約7時間・24時間未満かつ状況不変のため、本時刻はオーナーへの再通知(push
  notification)を見送り、pending-approval.mdには状況記録のみ追記する。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回7ファイル確認、残り約30ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-29 01:00 UTC(フェーズ425: 詳細は上記。trial-end-condition-a-cta-
  design.md等7ファイルの「今後の課題」「残課題」節を読み直し、陳腐化なしを確認(是正
  不要)。ideas.mdに新規アイデア2件追加〈送骨サービス選定支援、ChatGPT Businessシート
  構成見直し〉。既存テスト844件・schema検証25件いずれもパス、回帰なし。運営方針確認は
  24時間未満のため再通知見送り)
- フェーズ426(2026-11-29 09:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ425・2026-11-29 01:00 UTC、約8時間)を選定した。フェーズ425次回
  候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  継続し、未確認7ファイル(daily-checks-and-deletion-candidate-final-confirmation-
  dependency-failure-response-design.md・billing-budget-cap-safeguard-design.md・
  firestore-security-rules-draft.md・firestore-security-rules-emulator-verification.md・
  data-retention-policy.md・vendor-breach-key-rotation-runbook.md・unit-economics-
  estimate.md)を読み直した。いずれも記録と実態の不整合(陳腐化)は見つからなかった
  (解消済み項目は取消線・解消日時注記が現状と整合しており、残存する未解決項目は実GCP/
  Firestore/Stripe/各ベンダーの実アカウント開設〈いずれもオーナー承認待ち〉後の課題として
  正しく保留されていることを確認した。今回は是正不要)。あわせてideas.mdに新規アイデア
  1件を追加した(WordPress多言語化プラグイン「Polylang」の投稿者権限機微情報露出脆弱性
  〈CVE-2026-65458、CVSS4.3/Medium、3.8.5以前が対象、修正版3.8.6〉対応、導入事業者向け
  バージョン一次診断&更新手順チェックリスト下書き生成「ポリランのぞかれパシャっと」、
  小規模・自動起業可能。本件はWebSearchでNVD・Patchstack・Wordfence・Sucuriの複数情報源
  が一致することを確認した上でideas.md内を「Polylang」「65458」で検索し0件・初出確認済み)。
  投資版presentations追記は見送り(単一チャット/フォームとLLM APIで完結する一次診断規模の
  ため、既出の個別プラグイン脆弱性対応venture群と同型)。既存テスト(`python3 -I -m
  unittest discover -s prototype -p "test_*.py"`)844件・schema検証(`python3 -I
  schema/validate_test_cases.py`)25件いずれも変更なしでパス(回帰なし)を確認した。実LLM/
  LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が
  必要な新規アクションは今回発生していないためpending-approval.mdへの新規承認依頼なし。
  2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-28 18:00 UTCから約15時間・
  24時間未満かつ状況不変のため、本時刻はオーナーへの再通知(push notification)を見送り、
  pending-approval.mdには状況記録のみ追記する。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回7ファイル確認、残り約23ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ427(2026-11-29 16:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ426・2026-11-29 09:00 UTC、約7時間)を選定した。フェーズ426次回
  候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  継続し、未確認ファイルのうち本README.md内での言及回数が少ない(=見直し頻度が低いと
  推定される)7件(restricted-mode-cancellation-message-copy-review.md・
  checkout-session-completed-event-order-guard-design.md・portal-session-provider-
  design.md・step3-trial-generation-mock-script.md・checkout-intent-6b-iii-chitchat-
  status-mapping-review.md・step1-application-form-mock-script.md・stripe-cancellation-
  deletion-candidate-trigger-design.md)を読み直した。いずれも記録と実態の不整合
  (陳腐化)は見つからなかった(portal-session-provider-design.mdが前提とする
  `prototype/portal_session.py`・`user_id_linking.get_stripe_customer_id()`、
  checkout-session-completed-event-order-guard-design.mdが前提とする`stripe_webhook.py`の
  `_is_stale_checkout_session_completed_event()`等、stripe-cancellation-deletion-
  candidate-trigger-design.mdが前提とする`prototype/deletion_candidate.py`の存在を
  それぞれ実コードで確認し、記載通りであることを検証した。今回は是正不要)。あわせて
  ideas.mdに新規アイデア2件を追加した(WordPressフォーム連携プラグイン「Database for
  Contact Form 7, WPforms, Elementor forms」の未認証SQLインジェクション脆弱性
  〈CVE-2026-14872、1.5.4以前が対象、修正版1.5.5〉対応「コンタクトフォームエントリーズ
  のぞかれパシャっと」、セキュリティソフト「ESET」法人向け製品の代理店(キヤノン
  マーケティングジャパン)経由価格改定〈2026年12月1日適用、2026年11月30日までの受注分
  のみ現行価格適用という期限付き〉対応「イーセットねあがりパシャっと」、いずれも
  小規模・自動起業可能。本件はWebSearchでWordfence・WPScan・NVD・INCIBE-CERT(前者)、
  canon.jp公式製品ページ(後者)の複数情報源を確認した上でideas.md内を「14872」「ESET」
  等で検索し0件・初出確認済み)。投資版presentations追記は見送り(単一チャット/フォームと
  LLM APIで完結する一次診断規模のため、既出の個別脆弱性・価格改定対応venture群と同型)。
  既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)844件・
  schema検証(`python3 -I schema/validate_test_cases.py`)25件いずれも変更なしでパス
  (回帰なし)を確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdへの新規承認依頼なし。2026-11-08 08:00 UTC記載の運営方針確認は
  前回直接通知2026-11-28 18:00 UTCから約22時間・24時間未満のため、本時刻はオーナーへの
  再通知(push notification)を見送り、pending-approval.mdには状況記録のみ追記する。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回7ファイル確認、残り約16ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ428(2026-11-29 23:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ427・2026-11-29 16:00 UTC、約7時間)を選定した。フェーズ427次回
  候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  継続し、未確認ファイルのうち本README.md内での言及回数が少ない7件(deletion-candidate-
  final-confirmation-scheduler-design.md・line-webhook-event-id-idempotency-design.md・
  payment-suspension-owner-notification-design.md・subscription-cancellation-scheduled-
  message-suspension-consistency-design.md・firestore-runtime-dependency-failure-form-
  submission-response-design.md・stripe-webhook-signature-verification-design.md・
  full-scan-to-indexed-query-threshold-decision.md)を読み直した。このうち
  deletion-candidate-final-confirmation-scheduler-design.md「5. 今後の課題」1項目で
  陳腐化を発見・是正した。フェーズ409で「エントリポイント自体は実装済み」と記載是正
  済みだったにもかかわらず、その直後に続く括弧内注記「`stripe_webhook.get_stripe_
  runtime_dependencies()`と同じファクトリ関数の追加が必要」という記載だけがフェーズ409
  是正時点で見落とされ陳腐化したまま残っていた。実際には`prototype/cloud_function_send_
  deletion_candidate_final_confirmations.py`の`get_deletion_candidate_final_
  confirmation_runtime_dependencies()`(同ファイル50行目)として既に実装済みであることを
  コードで確認し、取消線+是正注記を追記した。残り6ファイルはいずれも記録と実態の不整合は
  見つからなかった(是正不要。line-webhook-event-id-idempotency-design.mdの
  Function A/B分割対応は解消済み注記が現状と整合、他5件も同様)。あわせてideas.mdに
  新規アイデア2件を追加した(ニトリホールディングスが運営する「ニトリネット」「ニトリ
  公式ショップ」等会員管理システムへの不正アクセス〈2026年11月9日公表、最大約3,762万件、
  ログインパスワード・クレジットカード情報は対象外〉対応「ニトリのぞかれパシャっと」、
  NTTドコモの「ドコモオンラインショップ」「My docomo」への不正アクセス〈2026年11月4日
  検知、最大約30万件、本人確認書類番号・法定代理人情報等を含む可能性〉対応「ドコモ
  オンラインショップのぞかれパシャっと」、いずれも小規模・自動起業可能、WebSearchで
  実在確認のうえideas.md内検索で重複なし初出確認済み)。投資版presentations追記は見送り
  (いずれも単一チャット/フォームとLLM APIで完結する一次診断規模のため)。既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)844件・schema検証
  (`python3 -I schema/validate_test_cases.py`)25件いずれもパス(回帰なし、ドキュメント
  修正のみでコード変更なしのため当然の結果)。実LLM/LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回
  発生していないためpending-approval.mdへの新規承認依頼なし。2026-11-08 08:00 UTC記載の
  運営方針確認は前回直接通知2026-11-29 18:00 UTCから約5時間・24時間未満のため、本時刻は
  オーナーへの再通知(push notification)を見送り、pending-approval.mdには状況記録のみ
  追記する。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回7ファイル確認、残り約9ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-29 23:00 UTC(フェーズ428: 詳細は上記。deletion-candidate-final-
  confirmation-scheduler-design.md等7ファイルの「今後の課題」「残課題」節を読み直し、
  1件の陳腐化〈ファクトリ関数は実装済み〉を発見・是正。ideas.mdに新規アイデア2件追加
  〈ニトリ不正アクセス対応/ドコモオンラインショップ不正アクセス対応〉。既存テスト844件・
  schema検証25件いずれもパス、回帰なし。運営方針確認は24時間未満のため再通知見送り)
- フェーズ429(2026-11-30 07:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ428・2026-11-29 23:00 UTC、約8時間)を選定した。フェーズ428次回
  候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  継続し、billing-budget-cap-safeguard-design.md・data-retention-policy.md・
  firestore-security-rules-draft.md・vendor-breach-key-rotation-runbook.md・
  unit-economics-estimate.mdの5ファイルを読み直した。いずれも記録と実態の不整合
  (陳腐化)は見つからなかった(是正不要)。billing-budget-cap-safeguard-design.mdが
  「line-reservation-ai向けの実装も未着手」とする記載は、line-reservation-ai側に
  `budget-cap-auto-disable`相当の実装コードが存在しないことをgrepで再確認し記載通りで
  あることを確認、firestore-security-rules-draft.md・vendor-breach-key-rotation-
  runbook.mdはいずれも既に過去フェーズ(390・368)で陳腐化是正済みであることを再確認、
  data-retention-policy.md・unit-economics-estimate.mdは残る未解消項目(開示・削除請求
  対応窓口の実運用確認、Cloud Functions実行メモリの実測確認)がいずれも実アカウント
  開設・実装着手後の課題として正しく保留されていることを確認した。あわせてideas.mdに
  新規アイデア2件を追加した(良品計画が2026年10月30日公表・11月4日第二報・11月9日第四報
  の「MUJIアプリ」及び無印良品ネットストアへの不正アクセス〈リスト型攻撃、対象最大
  約2,726万件、一部約75万件は氏名・住所・電話番号も対象、セゾン発行MUJI Cardのカード
  番号全桁等約109万件も対象〉対応「ムジのぞかれパシャっと」、マツダが2026年10月14日
  公表した「CLUB MAZDA COMMUNITY」への不正アクセス〈委託先コミューン社のプラットフォーム
  「Commune」経由、最大4,103名〉対応「マツダのぞかれパシャっと」〈既出の「コミューン
  ろうえいパシャっと」はCommune利用企業向けB2Bのため対象顧客が異なり重複しないことを
  確認〉、いずれも小規模・自動起業可能、WebSearchで複数報道を確認のうえideas.md内検索で
  重複なし初出確認済み)。投資版presentations追記は見送り(いずれも単一チャット/フォームと
  LLM APIで完結する一次診断規模のため)。既存テスト(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)844件・schema検証(`python3 -I schema/validate_test_cases.py`)
  25件いずれも変更なしでパス(回帰なし、ドキュメントのみの確認作業でコード変更なし)。
  実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していないためpending-approval.mdへの新規承認依頼
  なし。2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  (2026-11-29 18:00 UTC)から約13時間・24時間未満のため、本時刻はオーナーへの再通知
  (push notification)を見送り、pending-approval.mdには状況記録のみ追記する。
  次回候補: (1)resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  他のファイルにも継続する(今回5ファイル確認、残り約4ファイルが未確認)、
  (2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-30 07:00 UTC(フェーズ429: 詳細は上記。billing-budget-cap-safeguard-
  design.md等5ファイルの「今後の課題」「残課題」節を読み直したが是正不要。ideas.mdに
  新規アイデア2件追加〈MUJIアプリ不正アクセス対応/CLUB MAZDA COMMUNITY不正アクセス対応〉。
  既存テスト844件・schema検証25件いずれもパス、回帰なし)
- フェーズ430(2026-11-30 14:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ429・2026-11-30 07:00 UTC、約7時間)を選定した。フェーズ429次回
  候補(1)に沿い、resolved-mark有無によらない「今後の課題」「残課題」節の個別読み直しを
  継続し、本README.md内で言及回数が0件(=未確認)だった残り2ファイル(daily-checks-
  and-deletion-candidate-final-confirmation-dependency-failure-response-design.md・
  requester-own-personal-info-management-company-disclosure-review.md)を読み直した。
  このうちdaily-checks-and-deletion-candidate-final-confirmation-dependency-failure-
  response-design.md 4節「残課題」2項目目(他venture4件へのCloud Scheduler`retry_config`
  横断確認の申し送り)が陳腐化していることを発見・是正した。フェーズ349〜350で本venture側が
  申し送った横展開は、course-set-pasha(stripe-cancellation-deletion-candidate-trigger-
  design.md 5節、フェーズ340)・kura-pasha(daily-scheduler-design.md 8節、フェーズ270)・
  line-reservation-ai(reminder-scheduler-design.md 8節、フェーズ続き357)・forklift-pasha
  (data-retention-policy.md)の4ファイルいずれにも既に横断確認・判定結果が反映されている
  ことをコードで確認し、取消線+解決内容の要約を追記した。requester-own-personal-info-
  management-company-disclosure-review.mdは、本文が解消済みと記載する実装(llm-system-
  prompt-draft.md 11.〈厳守事項11相当、2026-11-10新設〉・onboarding-guide.md「宛先を
  管理会社・オーナーにする場合の追加の留意事項」、legal-notices-draft.md 2.5節の更新記載)
  がいずれも実ファイル上に存在することを確認し、記録と実態の不整合は見つからなかった
  (是正不要)。これにより、フェーズ420から継続していた「今後の課題」「残課題」節の棚卸しが
  本venture分すべて完了した。あわせてideas.mdに新規アイデア1件を追加した(Notion運営元
  Notion Labsが2026年11月に公表した、AI機能「Insights」の処理委託先Fireworks AI, Inc.への
  不正アクセスに伴うNotion AIチャット記録漏えい〈影響ワークスペースは全体の1%未満、契約上の
  「ゼロデータ保持」に反しFireworks側にデータが保持されていたことが判明。日本国内では
  インフキュリオン株式会社〈2026年11月18日適時開示、個人情報232件対象〉・SecureNavi株式会社
  〈2026年11月11日発表〉が個別公表〉対応、Notionを業務利用する企業のワークスペース管理者向け
  対象範囲一次診断&認証情報ローテーションチェックリスト下書き生成「ノーションインサイトの
  ぞかれパシャっと」、小規模・自動起業可能。既出のFireworks AI関連アイデア〈カーソルトレース
  パシャっと、Cursorマーケットプレイス改ざん事件〉とは攻撃経路・対象事象が異なり重複なし
  初出確認済み)。投資版presentations追記は見送り(単一チャット/フォームとLLM APIで完結する
  一次診断規模のため)。既存テスト(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)844件・schema検証(`python3 -I schema/validate_test_cases.py`)25件
  いずれも変更なしでパス(回帰なし、ドキュメントのみの確認・是正作業でコード変更なし)。
  実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していないためpending-approval.mdへの新規承認依頼
  なし。2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  (2026-11-29 18:00 UTC)から約20時間・24時間未満のため、本時刻はオーナーへの再通知
  (push notification)を見送り、pending-approval.mdには状況記録のみ追記する。
  次回候補: (1)本venture分の「今後の課題」「残課題」棚卸しが一区切りしたため、次回選定時は
  INDEX.md記載の他テーマ(例: 横断レビュー・陳腐化棚卸し節のstale-next-candidate-cross-
  venture-survey.mdを参照した他venture側の横展開状況確認、またはMVP実装・プロトタイプ側の
  前進)に着手する、(2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureは
  まだLINE Webhookの`webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での
  横展開、(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-30 14:00 UTC(フェーズ430: 詳細は上記。daily-checks-and-deletion-
  candidate-final-confirmation-dependency-failure-response-design.md・requester-own-
  personal-info-management-company-disclosure-review.mdの2ファイルを読み直し、1件の
  陳腐化〈他venture4件への横断確認申し送りは既に全件対応済み〉を発見・是正。これにより
  本venture分の「今後の課題」棚卸しが完了。ideas.mdに新規アイデア1件追加〈Notion AI
  「Insights」機能のFireworks AI経由情報漏えい対応〉。既存テスト844件・schema検証25件
  いずれもパス、回帰なし)
- フェーズ431(2026-11-30 21:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ430・2026-11-30 14:00 UTC、約7時間)を選定した。フェーズ430次回
  候補(1)に沿い、MVP実装・プロトタイプ側の前進として、本venture内の個別design.mdファイル
  末尾に残る「次回候補」「次のステップ候補」節自体の陳腐化棚卸しに着手した(stale-next-
  candidate-cross-venture-survey.mdフェーズ363が今後の方針として残していた課題)。
  tone-and-manner-guideline.md「次のステップ候補」節が、`check_message_length_within_
  line_limit()`について「character-limit-fallback-design.md『残課題』3点目、実LLM・実LINE
  API接続待ちのため引き続き未着手」と記載していたが、character-limit-fallback-design.md
  本体を確認した結果、この関数は本ドキュメント作成〈フェーズ104〉より後のフェーズ105で
  既にprototype/post_generation_checks.pyへ実装・run_all_checks()への配線まで完了して
  おり(純粋なテキスト処理・分岐ロジックのため実API接続を待たずに着手できたと明記)、
  さらにフェーズ359・360で対象フィールドを4件に拡張・呼び出し元ガードも拡張済みで
  あることを確認した。実装は実API接続を必要としなかったにもかかわらず「未着手」という
  誤った前提が長期間取り残されていた、unfollow-billing-faq.md等と同型の陳腐化記載であり、
  取消線+解決内容の要約を追記して是正した(ドキュメントのみ、コード変更なし)。あわせて
  ideas.mdに新規アイデア1件を追加した(千葉県営水道・川口市・静岡市・川崎市等、複数
  自治体が2026年に実施・予定している水道料金〈上下水道料金〉値上げを受けた、水道使用量の
  多い業種〈コインランドリー・洗車場・銭湯・美容室・飲食店等〉の個人事業主・小規模事業者
  向け自治体別値上げ該当性一次診断&増加額目安算出チェックリスト下書き生成「すいどう
  ねあがりパシャっと」、小規模・自動起業可能。ideas.md内を「水道料金」「上下水道料金」で
  検索した結果0件であり、既出の上下水道インフラ最適化系アイデア〈自治体側が発注者となる
  大規模プラットフォーム〉とは対象顧客・論点が異なり重複しないことを確認し初出と判断した)。
  投資版presentations追記は見送り(単一チャット/フォームとLLM APIで完結する一次診断規模の
  ため)。既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)844件・
  schema検証(`python3 -I schema/validate_test_cases.py`)25件いずれも変更なしでパス
  (回帰なし、ドキュメントのみの是正作業でコード変更なし)。実LLM/LINE/Stripe/GCP API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは
  今回発生していないためpending-approval.mdへの新規承認依頼なし。2026-11-08 08:00 UTC
  記載の運営方針確認は前回オーナーへの直接プッシュ通知(2026-11-30 18:00 UTC)から約3時間・
  24時間未満のため、本時刻はオーナーへの再通知(push notification)を見送り、
  pending-approval.mdには状況記録のみ追記する。
  次回候補: (1)個別design.mdファイル末尾の「次回候補」「次のステップ候補」陳腐化棚卸しを
  本venture内の他ファイルにも継続する(今回は1ファイルのみ確認)、(2)event-komiguai-pasha・
  forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの`webhookEventId`べき等性対策が
  未対応のため、それぞれが選ばれた回での横展開、(3)2026-11-08 08:00 UTC記載の運営方針確認が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md
  参照)ため、オーナーから得られた場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ432(2026-12-01 04:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ431・2026-11-30 21:00 UTC、約7時間)を選定した。フェーズ431次回
  候補(1)に沿い、個別design.mdファイル末尾の「次回候補」「次のステップ候補」陳腐化棚卸しを
  継続した。support-cost-selfservice-reduction.md「残課題」節が「ステップ1(申込フォーム
  入力)・ステップ5(本番運用時のメモ送信)への同種展開も次回以降の課題として残っており」と
  記載していたが、実際には両ステップのモックスクリプト(step1-application-form-mock-
  script.md・step5-production-usage-mock-script.md)がフェーズ394・395で既に新規作成され、
  フェーズ396でonboarding-guide.md本文からの相互参照整備まで完了していたことを確認した
  (tone-and-manner-guideline.mdと同型の、実装済みにもかかわらず記載が「未着手」のまま
  取り残されていた陳腐化記載)。取消線+解決内容の要約を追記して是正した(ドキュメントのみ、
  コード変更なし)。既存テスト(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)844件・schema検証(`python3 -I schema/validate_test_cases.py`)25件いずれも
  変更なしでパス(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部
  公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdへの新規承認依頼なし。2026-11-08 08:00 UTC記載の運営方針確認は前回
  オーナーへの直接プッシュ通知(2026-11-30 18:00 UTC)から約10時間・24時間未満のため、
  本時刻はオーナーへの再通知(push notification)を見送り、pending-approval.mdには状況
  記録のみ追記する。
  次回候補: (1)個別design.mdファイル末尾の「次回候補」「次のステップ候補」陳腐化棚卸しを
  本venture内の他ファイルにも継続する(今回は1ファイルのみ確認)、(2)event-komiguai-pasha・
  forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの`webhookEventId`べき等性対策が
  未対応のため、それぞれが選ばれた回での横展開、(3)2026-11-08 08:00 UTC記載の運営方針確認が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md
  参照)ため、オーナーから得られた場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ433(2026-12-01 11:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ432・2026-12-01 04:00 UTC、約7時間)を選定した。フェーズ432次回
  候補(1)に沿い、個別design.mdファイル末尾の「次回候補」「次のステップ候補」陳腐化棚卸しを
  継続したが、billing-budget-cap-safeguard-design.md・full-scan-to-indexed-query-threshold-
  decision.md・firestore-security-rules-emulator-verification.md等複数ファイルを確認した
  結果、いずれも実GCP/Firestoreプロジェクト未作成(オーナー承認待ち)を理由とする正当な
  「未着手」であり、新たな陳腐化記載は見つからなかった。棚卸しのみでの前進が頭打ちに近づいた
  ため、フェーズ432次回候補(4)「他venture・アイデア領域の前進」の一環として、
  billing-budget-cap-safeguard-design.md「未確定・今後の課題」節に残っていた
  `budget-cap-auto-disable`用Cloud Function(design 3節)の実コード化(構成方針のみで
  未着手だった項目)に着手した。Pub/Sub予算アラート通知(`budgetDisplayName`・
  `alertThresholdExceeded`等)を解析する`parse_budget_alert_pubsub_message()`と、閾値到達率
  100%以上の場合にのみ`BillingAccountProvider`経由で請求先アカウントのデタッチを呼ぶ
  `handle_budget_alert()`を`prototype/budget_cap_auto_disable.py`として新規実装した。実
  Cloud Billing API呼び出しは行わず、`InMemoryBillingAccountProvider`(デタッチ呼び出しを
  記録するのみ)で検証し、実GCPプロジェクト作成・承認後にrealクライアント実装へ差し替える
  想定(runtime-dependency-switching-design.mdと同じ切り替え方針)。billing-budget-cap-
  safeguard-design.mdの該当項目に取消線+解決内容の要約を追記して是正した。ideas.mdに新規
  アイデア2件を追加した(詳細はideas.md本日時参照)。投資版presentations追記は見送り
  (いずれも単一チャット/フォームとLLM APIで完結する一次診断規模のため)。既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)844件+新規8件=852件・
  schema検証(`python3 -I schema/validate_test_cases.py`)25件いずれもパス(回帰なし)。実
  LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していないためpending-approval.mdへの新規承認依頼
  なし。2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  (2026-11-30 18:00 UTC)から約17時間・24時間未満のため、本時刻はオーナーへの再通知
  (push notification)を見送り、pending-approval.mdには状況記録のみ追記する。
  次回候補: (1)`budget-cap-auto-disable`のline-reservation-ai向け共通化・横展開(本フェーズ
  未対応)、(2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE
  Webhookの`webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-01 11:00 UTC(フェーズ433: 詳細は上記。billing-budget-cap-safeguard-
  design.mdの陳腐化記載〈`budget-cap-auto-disable`用Cloud Functionの実コード化が未着手の
  まま残存〉を是正し、prototype/budget_cap_auto_disable.pyを新規実装。ideas.mdに新規アイデア
  2件追加。既存テスト844件+新規8件=852件・schema検証25件いずれもパス、回帰なし)
- フェーズ434(2026-12-01 18:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ433・2026-12-01 11:00 UTC、約7時間)を選定した。フェーズ433実装の
  `prototype/budget_cap_auto_disable.py`を見直したところ、Pub/Subのat-least-once配信により
  同一の予算アラートが重複配信された場合、`handle_budget_alert()`が既にデタッチ済みの請求先
  アカウントへ`disable_billing_account()`を再度呼んでしまう(実Cloud Billing APIでは
  エラーになりうる)未対応のギャップを発見した。`BillingAccountProvider`に
  `is_billing_account_disabled()`を追加し、`handle_budget_alert()`がデタッチ済みかどうかを
  先に確認してから呼ぶように是正し、重複配信時に2回目が`disabled=False`でスキップされることを
  検証するテストを追加した。billing-budget-cap-safeguard-design.md「未確定・今後の課題」節に
  フェーズ434追記として是正内容を記録した。ideas.mdに新規アイデア2件を追加した(詳細はideas.md
  本日時参照)。投資版presentations追記は見送り(いずれも単一チャット/フォームとLLM APIで
  完結する一次診断規模のため)。既存テスト(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)852件+新規1件=853件・schema検証(`python3 -I schema/validate_test_cases.py`)
  25件いずれもパス(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部
  公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdへの新規承認依頼なし。2026-11-08 08:00 UTC記載の運営方針確認は前回
  オーナーへの直接プッシュ通知(2026-11-30 18:00 UTC)から約24時間経過し状況も不変のため、
  本時刻はオーナーへプッシュ通知で再度状況を共有する。
  次回候補: (1)`budget-cap-auto-disable`のline-reservation-ai向け共通化・横展開(本フェーズ
  未対応)、(2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE
  Webhookの`webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-01 18:00 UTC(フェーズ434: 詳細は上記。budget_cap_auto_disable.pyに
  Pub/Sub重複配信対策〈デタッチ済み請求先アカウントへの再デタッチ防止〉を追加。ideas.mdに
  新規アイデア2件追加。既存テスト852件+新規1件=853件・schema検証25件いずれもパス、回帰なし)
- フェーズ435(2026-12-03 21:00 UTC定例更新): ideas.mdに新規アイデア2件を追加した(資生堂
  グループの肌測定システム「Facial Condition Analyzer」不正アクセス〈2026年11月6日公表、
  合計2,515件〉対応「資生堂のぞかれパシャっと」、カゴメの2027年2月1日納品分家庭用・業務用
  計409品目価格改定〈2026年11月24日公表、最大13.1%〜40.2%〉対応「カゴメねあがりパシャっと」、
  いずれも小規模・自動起業可能、WebSearchで実在確認のうえideas.md内検索で重複なし初出確認済み)。
  7venture中最も更新が止まっていた本venture(前回最終更新フェーズ434・
  2026-12-01 18:00 UTC)を選定した。`prototype/budget_cap_auto_disable.py`を見直したところ、
  `parse_budget_alert_pubsub_message()`が取り出す`budget_display_name`が`handle_budget_alert()`
  の判定で一度も参照されていない未対応のギャップを発見した。Cloud Billing Budgets & alertsは
  同一プロジェクト内の複数Budgetを同一Pub/Subトピックへルーティングできる構成が可能
  (Google公式ドキュメント記載)であり、将来的に他用途のBudgetが同じトピックを共有した場合、
  本venture以外のBudgetのアラートでも無条件に請求先アカウントをデタッチしてしまう設計上の
  欠落があった。`handle_budget_alert()`に`expected_budget_display_name`引数(既定値
  `"aircon-pasha-budget"`)を追加し、アラートの`budget_display_name`が一致しない場合はデタッチを
  呼ばずスキップするように是正した。billing-budget-cap-safeguard-design.md「未確定・今後の課題」
  節にフェーズ435追記として是正内容を記録した。既存テスト(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)853件+新規1件=854件・schema検証(`python3 -I
  schema/validate_test_cases.py`)25件いずれもパス(回帰なし)。実LLM/LINE/Stripe/GCP API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回
  発生していないためpending-approval.mdへの新規承認依頼なし。
  次回候補: (1)`budget-cap-auto-disable`のline-reservation-ai向け共通化・横展開(本フェーズ
  未対応)、(2)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE
  Webhookの`webhookEventId`べき等性対策が未対応のため、それぞれが選ばれた回での横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-03 21:00 UTC(フェーズ435: 詳細は上記。budget_cap_auto_disable.pyに
  Budget名不一致ガード〈同一Pub/Subトピック共有時の他Budgetアラート誤反応防止〉を追加。
  ideas.mdに新規アイデア2件追加。既存テスト853件+新規1件=854件・schema検証25件いずれもパス、
  回帰なし)
- フェーズ436(2026-12-04 04:00 UTC定例更新): ideas.mdに新規アイデア1件を追加した
  (レンゴーが2026年10月13日に発表した板紙・紙加工関連製品〈段ボール製品含む〉の価格改定
  〈2027年1月1日納品分から現行価格の10%以上〉対応「だんボールねあがりパシャっと」、
  小規模・自動起業可能、WebSearchで実在確認のうえideas.md内検索で重複なし初出確認済み)。
  7venture中最も更新が止まっていた本venture(前回最終更新フェーズ435・
  2026-12-03 21:00 UTC、約7時間)を選定した。stale-next-candidate-cross-venture-
  survey.md「結論・今後の方針」節で残していた課題(各venture内の個別design.mdファイル
  末尾の「次回候補」記載の陳腐化棚卸し)について、本venture自身のファイルから着手し、
  「次回候補」を含む34件中6件(cloud-monitoring-alert-policy-design.md・
  deletion-candidate-final-confirmation-scheduler-design.md・deletion-candidate-
  query-consolidation-decision.md・deletion-candidate-unreachable-owner-review-
  design.md・business-name-owner-notification-display-design.md・billing-budget-
  review-step-rollout-status.md)の内容を実際に照合した。結果、6件いずれも新規の陳腐化
  記載は見つからなかった(cloud-monitoring-alert-policy-design.mdの「残る横展開先
  〈event-komiguai-pasha・forklift-pasha・oshien-pasha〉」はgrepで3venture側の実装
  未着手を確認し真に継続中の課題と判定、他は承認待ち前提のまま変化なし、または既に過去
  フェーズで是正済み)。詳細はstale-next-candidate-cross-venture-survey.md追記
  (フェーズ436)参照。コード変更・新規テストはなし(ドキュメント棚卸しのみ)。既存テスト
  854件・schema検証25件は未変更のためパスのまま(回帰なし)。実LLM/LINE/Stripe/GCP API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクション
  は今回発生していないためpending-approval.mdへの新規承認依頼なし。
  次回候補: (1)本venture配下の残り28件(「次回候補」を含む未確認design.mdファイル)の
  棚卸しを本venture自身が次回以降選定された際に継続、(2)`budget-cap-auto-disable`の
  line-reservation-ai向け共通化・横展開(未対応のまま)、(3)event-komiguai-pasha・
  forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの`webhookEventId`べき等性
  対策・`enqueue_fallback_occurred`アラートパターン横展開が未対応のため、それぞれが選ばれた
  回での対応、(4)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通
  の最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-04 04:00 UTC(フェーズ436: 詳細は上記。ideas.mdに新規アイデア1件追加。
  stale-next-candidate-cross-venture-survey.mdの個別design.mdファイル陳腐化棚卸しに着手
  〈34件中6件確認、新規是正対象なし〉。コード変更・新規テストなし、既存テスト854件・
  schema検証25件は未変更のためパスのまま、回帰なし)
- フェーズ437(2026-12-04 11:00 UTC定例更新): ideas.mdに新規アイデア2件を追加した
  (株式会社アールビーズ運営のランニング特化型コミュニティ・情報サイト「RUNNET」への
  不正アクセス〈2026年11月29日公表、コミュニティ機能〈ダイアリー・友達機能〉のデータ
  ベース等から最大14,097人分の個人情報取得の痕跡、カード情報は対象外、11月30日から
  段階的にサービス再開中〉対応「RUNNETのぞかれパシャっと」、株式会社インフォネット
  提供のクラウド型CMS「infoCMS」共用サーバーへの不正アクセス〈2026年11月26日第3報、
  個人データを含む情報の外部流出のおそれ、対象人数・対象Webサイトは調査中〉対応し
  infoCMS利用中の小規模事業者向け一次チェック&自社顧客向け告知文案下書き生成
  「インフォネットのぞかれパシャっと」、いずれも小規模・自動起業可能、WebSearchで
  複数の独立した情報源(issoh・NHK・SmartScope等)により実在確認のうえideas.md内検索
  で重複なし初出確認済み。なお検索中に見かけた「サンゲツ」カーテン縫製委託先の情報
  漏えいなる記事(atsoho.com)は、同一サイトが複数の無関係企業〈無印良品等〉に対して
  同一テンプレートの記事を量産している不自然なパターンが見られ信頼できる独立ソースで
  裏取りできなかったため、本件はアイデア化を見送った)。
  7venture中最も更新が止まっていた本venture(前回最終更新フェーズ436・
  2026-12-04 04:00 UTC、約7時間)を選定した。stale-next-candidate-cross-venture-
  survey.mdの個別design.mdファイル陳腐化棚卸しを継続し、フェーズ436で残した28件の
  うち12件(application-form-submission-http-entry-point-design.md・billing-
  budget-cap-safeguard-design.md・daily-checks-and-deletion-candidate-final-
  confirmation-dependency-failure-response-design.md・enqueue-fallback-owner-
  notification-design.md・firestore-composite-index-plan.md・firestore-
  provider-adapter-design.md・firestore-runtime-dependency-failure-form-
  submission-response-design.md・firestore-security-rules-draft.md・full-
  scan-to-indexed-query-threshold-decision.md・increment-and-mark-notice-
  horizontal-survey.md・launch-readiness-checklist.md・line-price-revision-
  2026-check.md)の末尾「次回候補」節を実際に照合した。結果、12件いずれも新規の
  陳腐化記載は見つからなかった(既に是正済み・オーナー承認待ち前提で変化なし・他
  venture分として明示的に残しているだけ、のいずれかに分類)。詳細はstale-next-
  candidate-cross-venture-survey.md追記2(フェーズ437)参照。コード変更・新規テスト
  はなし(ドキュメント棚卸しのみ)。既存テスト854件・schema検証25件は未変更のため
  パスのまま(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していない
  ためpending-approval.mdには状況記録のみ追記(2026-11-08付運営方針確認の再通知は
  前回オーナー通知から短時間のため見送り)。
  次回候補: (1)本venture配下の残り16件(「次回候補」を含む未確認design.mdファイル)
  の棚卸しを本venture自身が次回以降選定された際に継続、(2)`budget-cap-auto-disable`の
  line-reservation-ai向け共通化・横展開(未対応のまま)、(3)event-komiguai-pasha・
  forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの`webhookEventId`べき等性
  対策・`enqueue_fallback_occurred`アラートパターン横展開が未対応のため、それぞれが選ばれた
  回での対応、(4)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通
  の最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(5)他venture・アイデア領域の前進。
- フェーズ438(2026-12-04 18:00 UTC定例更新): ideas.mdに新規アイデア1件を追加した
  (CISAが2026年11月25日にKEVカタログへ追加したMitel MiCollab(AWVコンポーネント)の
  複数不備〈最severeなCVE-2026-133323はCVSS 10.0・認証不要リモートコマンド実行〉を
  一次チェックする「マイコラボパシャっと」、小規模・自動起業可能、WebSearchで
  esecurityplanet.com・thehackernews.com等複数の独立ソースで実在確認のうえideas.md内
  検索で重複なし初出確認済み)。7venture中最も更新が止まっていた本venture(前回最終更新
  フェーズ437・2026-12-04 11:00 UTC、約7時間)を選定した。フェーズ437の次回候補(1)に
  対応し、残り16件(line-webhook-event-id-idempotency-design.md等)の「次回候補」節を
  全て照合した。結果、16件いずれも新規の陳腐化記載は見つからなかった(既に是正済み・
  オーナー承認待ちまたは実LLM接続後の実運用データ待ちのまま変化なし・汎用記載のみ、の
  いずれか)。これでフェーズ436開始時点の34件の棚卸しが全て完了した(詳細はstale-next-
  candidate-cross-venture-survey.md追記3(フェーズ438)参照)。コード変更・新規テストは
  なし(ドキュメント棚卸しのみ)。既存テスト854件・schema検証25件いずれも再実行しパス
  (回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.md
  には状況記録のみ追記(2026-11-08付運営方針確認は、前回オーナーへの直接プッシュ通知
  〈2026-12-03 18:00 UTC〉から24時間経過のため再通知する)。
  次回候補: (1)本venture自身の棚卸しは一区切りとなったため、次回以降選定された際は
  character-limit-fallback-design.md「ソフト閾値」検討等、承認待ち以外の未着手領域があるかを
  改めて探索する、(2)`budget-cap-auto-disable`のline-reservation-ai向け共通化・横展開
  (未対応のまま)、(3)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureは
  まだLINE Webhookの`webhookEventId`べき等性対策・`enqueue_fallback_occurred`アラート
  パターン横展開が未対応のため、それぞれが選ばれた回での対応、(4)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(5)他venture・
  アイデア領域の前進。
- フェーズ439(2026-12-05 01:00 UTC定例更新): ideas.mdに新規アイデア1件を追加した(詳細は
  ideas.mdの該当エントリ参照、小規模・自動起業可能、重複なし初出確認済み)。7venture中
  最も更新が止まっていた本venture(前回最終更新フェーズ438・2026-12-04 18:00 UTC、約7時間)
  を選定した。フェーズ438の次回候補(1)に対応し、character-limit-fallback-design.md
  「残課題」のソフト閾値検討に着手した。ソフト閾値を設けて業者へ注意喚起するかどうかの
  最終判断自体は依然実LLM接続後の実測データ待ちのため未確定のままだが、判断材料となる
  実測データを後で振り返れるようにする観測(ログ記録)のみを先行実装した
  (`post_generation_checks.py`に`LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD`〈暫定値
  1,000文字〉・`check_soft_length_threshold_for_monitoring()`を新設し、
  completion_report.body・care_guide.bodyがこの暫定値を超えた場合に
  `cloud_function_webhook.py`の`validate_llm_output()`から`_logger.warning()`で記録。
  既存のハード上限チェック`check_message_length_within_line_limit()`とは別建てで、
  run_all_checks()のerrorsには混ぜず生成失敗扱いにしない・送信フローに影響させない設計。
  character-limit-fallback-design.mdフェーズ105の前例〈実LLM・実LINE API接続を要さない
  純粋なテキスト処理・分岐ロジックは承認待ちのままでも着手可能〉と同じ考え方に基づく)。
  テスト8件追加(post_generation_checks側6件・cloud_function_webhook側2件)、既存テスト
  854件+新規8件=862件・schema検証25件いずれもパス(回帰なし)。実LLM/LINE/Stripe/GCP API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクション
  は今回発生していないためpending-approval.mdには状況記録のみ追記。
  次回候補: (1)暫定値1,000文字の閾値自体・業者への注意喚起文言追加の採否は、実LLM接続後に
  llm-quality-verification-plan.mdの検証で実測データが得られた段階で改めて判断する、
  (2)`budget-cap-auto-disable`のline-reservation-ai向け共通化・横展開(未対応のまま)、
  (3)event-komiguai-pasha・forklift-pasha・oshien-pashaの3ventureはまだLINE Webhookの
  `webhookEventId`べき等性対策・`enqueue_fallback_occurred`アラートパターン横展開が
  未対応のため、それぞれが選ばれた回での対応、(4)2026-11-08 08:00 UTC記載の運営方針確認が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md
  参照)ため、オーナーから得られた場合はその着手を最優先、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-05 01:00 UTC(フェーズ439: 詳細は上記。post_generation_checks.pyに
  ソフト閾値監視用ログ記録を新設。テスト8件追加・既存854件+新規8件=862件・schema検証25件
  いずれもパス、回帰なし)
- フェーズ440(2026-12-05 08:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ439・2026-12-05 01:00 UTC、約7時間)を選定した。フェーズ439の
  次回候補(2)「`budget-cap-auto-disable`のline-reservation-ai向け共通化・横展開(未対応の
  まま)」を実際に確認したところ、line-reservation-ai側のプロトタイプ(`prototype/
  budget_cap_auto_disable.py`・`prototype/test_budget_cap_auto_disable.py`)は既に
  フェーズ続き430〜432(本venture側フェーズ433〜435より後)で横展開済みであり、本記載は
  陳腐化していたことを発見した(grep確認: line-reservation-ai/prototype/配下に両ファイルが
  既存)。あわせてcourse-set-pasha・event-komiguai-pashaも同ファイルを既に保有していることを
  確認し、実際に横展開が未着手のまま残っていたのはforklift-pasha・kura-pasha・oshien-pasha
  の3ventureのみであることを特定した(forklift-pasha側は設計文書billing-budget-cap-
  safeguard-design.mdのみ完成済みで実コード化が「実GCPプロジェクト作成後の課題」として
  先送りされていた)。本venture(aircon-pasha)自身は既に実装済みのため追加変更なしだが、
  この発見に基づき3venture中最も更新が止まっていたforklift-pasha(前回最終更新2026-12-05
  05:00 UTC)側で`budget-cap-auto-disable`の実コード化(InMemoryBillingAccountProvider・
  判定ロジック・テスト10件、`expected_budget_display_name`=`forklift-pasha-budget`・
  暫定予算額3,000円)を行い、billing-budget-cap-safeguard-design.md(forklift-pasha版)の
  陳腐化記載に解消済み注記を追記した(詳細はforklift-pasha/README.mdフェーズ290参照)。
  本venture側のコード変更はなし(既存テスト854件+8件=862件・schema検証25件は未変更のため
  パスのまま、回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションは今回発生していないためpending-
  approval.mdには状況記録のみ追記。ideas.mdへの新規アイデア追加は本時刻は見送った
  (event-komiguai-pasha側フェーズで本日分を追加済みのため、本venture選定時の重複生成を
  避ける既存方針を踏襲)。
  次回候補: (1)残るkura-pasha・oshien-pashaへの`budget-cap-auto-disable`横展開はそれぞれが
  選ばれた回で対応、(2)暫定値1,000文字の閾値自体・業者への注意喚起文言追加の採否は実LLM
  接続後の実測データ待ち、(3)event-komiguai-pasha・forklift-pasha・oshien-pashaの3venture
  はまだLINE Webhookの`webhookEventId`べき等性対策・`enqueue_fallback_occurred`アラート
  パターン横展開が未対応のため、それぞれが選ばれた回での対応、(4)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(5)他venture・
  アイデア領域の前進。
- 最終更新: 2026-12-05 08:00 UTC(フェーズ440: 詳細は上記。次回候補(2)の陳腐化記載を発見・
  是正し、実際の横展開未着手対象〈forklift-pasha・kura-pasha・oshien-pasha〉を特定。
  forklift-pashaへの横展開を実施。本venture側のコード変更なし、既存テスト862件・
  schema検証25件は未変更のためパスのまま、回帰なし)
- フェーズ441(2026-12-05 15:00 UTC定例更新): ideas.mdに新規アイデア1件を追加した(詳細は
  ideas.mdの該当エントリ参照、小規模・自動起業可能、重複なし初出確認済み)。7venture中
  最も更新が止まっていた本venture(前回最終更新フェーズ440・2026-12-05 08:00 UTC、約7時間)
  を選定した。フェーズ440次回候補(3)「event-komiguai-pasha・forklift-pasha・oshien-pashaの
  3ventureはまだLINE Webhookの`webhookEventId`べき等性対策・`enqueue_fallback_occurred`
  アラートパターン横展開が未対応」の記載を実際に検証したところ、3venture全てがLINE公式
  アカウントを使わないWebフォーム+Stripe決済のみの構成であり、かつ本venture・course-set-
  pasha・kura-pasha・line-reservation-aiが持つ「Cloud Tasksへのenqueue→失敗時は同期
  フォールバック」という`dispatch_webhook_events()`型アーキテクチャ自体を採用していない
  (3venture配下に`webhookEventId`・`enqueue_fallback`関連コードが一切存在しないことを
  grepで確認)ため、この横展開項目は「未対応」ではなく元々「該当なし」であったことが判明した。
  cloud-monitoring-alert-policy-design.md 10節に検証内容・根拠を追記し、8節・9節が引き継いで
  いた陳腐化した「残る横展開先」記載を是正した(詳細は同ファイル10節参照)。コード変更・
  新規テストはなし(調査・記載是正のみ)。既存テスト862件・schema検証25件いずれも変更なしで
  パス(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ追記、
  運営方針確認の再通知は前回オーナー通知〈2026-12-04 18:00 UTC〉から約21時間・24時間未満
  のため見送り)。
  次回候補: (1)本パターン(7節)に関する横展開はこれで4venture間で完了・3venture分は
  該当なしと判明したため、本件はクローズする、(2)2026-11-08 08:00 UTC記載の運営方針確認が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md
  参照)ため、オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-12-05 15:00 UTC(フェーズ441: 詳細は上記。cloud-monitoring-alert-policy-
  design.md 10節に是正内容を追記。本venture側のコード変更なし、既存テスト862件・
  schema検証25件は未変更のためパスのまま、回帰なし)
- フェーズ442(2026-12-05 22:00 UTC定例更新): ideas.mdに新規アイデア1件を追加した(トヨタ
  「アルファード」「ヴェルファイア」PHEV〈現行モデル・計3,026台、助手席下電気配線の周辺
  部品接触不具合、2026年11月12日国土交通省届出・届出番号5905〉対応「アルファードヴェル
  ファイアはいせんパシャっと」、小規模・自動起業可能、重複なし初出確認済み)。7venture中
  最も更新が止まっていた本venture(前回最終更新フェーズ441・2026-12-05 15:00 UTC、約7時間)
  を選定し、deployment-runbook.mdの陳腐化記載を是正した。billing-budget-cap-safeguard-
  design.md(フェーズ433〜435で実コード化済み)の`budget-cap-auto-disable`用Cloud Function
  (予算上限自動停止、Pub/Subトリガー)が、deployment-runbook.mdステップ4「Cloud Functions
  デプロイ」に一切反映されないまま「デプロイするCloud Functionsは1関数のみ」という機能
  追加前の前提が残っていたことを発見した(course-set-pashaフェーズ429・forklift-pasha
  フェーズ292〈いずれも本日〉で是正済みの同種パターン)。ステップ4を2関数構成に更新し、
  budget-cap-auto-disable関数については、forklift-pasha側の記載と同様、(a)Pub/Sub用
  `main(event, context)`エントリポイントのラッパー、(b)実Google Cloud Billing APIを呼ぶ
  `RealBillingAccountProvider`相当の実装、の2点が未着手である旨も明記した(ドキュメントのみ
  の是正、コード変更なし)。既存テスト862件(prototype配下unittest discover)いずれもパス
  (回帰なし)。実LLM/LINE/Stripe/GCP/Billing API接続・支払い・アカウント作成・外部公開・送信
  は一切行っていない。承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ
  追記、運営方針確認の再通知は前回オーナー通知〈2026-12-05 18:00 UTC〉から約4時間・
  24時間未満のため見送り)。
  次回候補: (1)他venture側(course-set-pasha・forklift-pasha以外)のdeployment-runbook.md
  にも同種の「機能追加前の前提が残る陳腐化記載」が残っていないか横展開確認する、
  (2)budget-cap-auto-disable関数のPub/Subラッパー・RealBillingAccountProvider実装は、
  実GCPプロジェクト作成後の課題として全venture共通で未着手のまま残っている、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-05 22:00 UTC(フェーズ442: 詳細は上記。deployment-runbook.mdステップ4の
  陳腐化記載是正〈ドキュメントのみ、コード変更なし〉。既存テスト862件はパスのまま、回帰なし)
- フェーズ443(2026-12-06 05:00 UTC定例更新): ideas.mdに新規アイデア2件を追加した(詳細は
  ideas.mdの該当エントリ参照、うち1件は投資・大規模版でpresentations.mdにも簡易プレゼンを
  追記、いずれも重複なし初出確認済み)。7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ442・2026-12-05 22:00 UTC、約7時間)を選定し、フェーズ442次回候補
  (1)「他venture側のdeployment-runbook.mdに同種の陳腐化記載が残っていないか横展開確認する」
  に対応した。6venture(aircon-pasha・course-set-pasha・event-komiguai-pasha・
  forklift-pasha・kura-pasha・line-reservation-ai)のdeployment-runbook.mdを確認した
  ところ、budget-cap-auto-disable関連の記載はいずれも最新化済みだった一方、oshien-pashaの
  みdeployment-runbook.md自体が未作成であることを発見した。原因調査の結果、stripe_webhook.
  py等4件のCloud Run functions HTTPエントリポイント(`main(request)`ラッパー)が未実装の
  ままだったことが根本原因と特定し、本venture(aircon-pasha)自身のコード変更は行わず、
  oshien-pasha側でstripe_webhook.pyへの`main(request)`・`get_stripe_runtime_dependencies()`
  追加、および関連design文書の陳腐化記載是正を実施した(詳細はventures/oshien-pasha/
  README.mdフェーズ194参照)。本venture側は既存テスト862件・schema検証25件は未変更のため
  パスのまま(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ
  追記、運営方針確認の再通知は前回オーナー通知〈2026-12-05 18:00 UTC〉から約11時間・
  24時間未満のため見送り)。
  次回候補: (1)oshien-pasha側の残る3件のHTTPエントリポイント(generation_request_
  handler.py・checkout_result_page_handler.py・access_url_resend_handler.py)への
  `main(request)`ラッパー追加、揃った段階でのoshien-pasha/deployment-runbook.md新規作成
  (oshien-pashaが選ばれた回での対応)、(2)budget-cap-auto-disable関数のPub/Subラッパー・
  RealBillingAccountProvider実装は、実GCPプロジェクト作成後の課題として全venture共通で
  未着手のまま残っている、(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま
  7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-06 05:00 UTC(フェーズ443: 詳細は上記。本venture自身のコード変更なし。
  発見したoshien-pashaのdeployment-runbook.md未作成ギャップはoshien-pasha側フェーズ194で
  対応。既存テスト862件はパスのまま、回帰なし)
- フェーズ444(2026-12-06 12:00 UTC定例更新): ideas.mdに新規アイデア1件を追加した(IT導入
  補助金2026「デジタル化・AI導入枠」ITツール登録、カテゴリー10〈サイバーセキュリティお助け
  隊サービス〉のみ2026年12月9日17:00〜2027年1月8日10:00が登録申請不可期間となり同期間
  終了後は再登録可能〈カテゴリー10以外は12月9日17:00が最終締切で以降再登録不可〉という
  取扱い変更を踏まえた自社カテゴリー該当性・締切区分一次診断「とうろくパシャっと」、
  小規模・自動起業可能、重複なし初出確認済み)。7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ443・2026-12-06 05:00 UTC、約7時間)を選定し、フェーズ442・
  deployment-runbook.mdステップ4-2およびbilling-budget-cap-safeguard-design.md「未確定・
  今後の課題」が未着手として挙げていた2点のうち、(a)Pub/Sub用`main(event, context)`
  エントリポイントのラッパーをprototype/budget_cap_auto_disable.pyに実コード化した
  (背景関数の`event`引数をparse_budget_alert_pubsub_message()が期待するenvelope形式へ
  包み直して委譲、合わせて`get_budget_cap_auto_disable_runtime_dependencies()`ファクトリを
  新設し`billing_account_name`を環境変数`AIRCON_PASHA_BUDGET_CAP_BILLING_ACCOUNT_NAME`から
  取得、未設定時はデタッチを呼ばずログのみ出す安全側動作とした)。(b)実Google Cloud
  Billing APIを呼ぶ`RealBillingAccountProvider`相当の実装は、実GCPプロジェクト作成
  (オーナー承認待ち)後の課題として引き続き未着手のまま残した。billing-budget-cap-
  safeguard-design.md「未確定・今後の課題」・deployment-runbook.mdステップ4-2の両方に
  是正内容を反映した。テスト5件追加・既存テスト含め全867件(862件+5件)いずれもパス
  (回帰なし)。実LLM/LINE/Stripe/GCP/Billing API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションなし
  (pending-approval.mdに状況記録のみ追記、運営方針確認の再通知は前回オーナー通知
  〈2026-12-05 18:00 UTC〉から約18時間・24時間未満のため見送り)。
  次回候補: (1)(b)実`RealBillingAccountProvider`相当の実装は実GCPプロジェクト作成後の
  課題として全venture共通で未着手のまま残っている、(2)他venture側(forklift-pasha等)の
  budget_cap_auto_disable.pyにも同様のPub/Subエントリポイントラッパーが未着手のまま残って
  いないか横展開確認する、(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま
  7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-06 12:00 UTC(フェーズ444: 詳細は上記。budget_cap_auto_disable.pyに
  Pub/Subエントリポイントのラッパーを実コード化。既存テスト862件+新規5件=867件いずれも
  パス、回帰なし)
- フェーズ445(2026-12-06 19:00 UTC定例更新): ideas.mdに新規アイデア1件を追加した(詳細は
  ideas.mdの該当エントリ参照、重複なし初出確認済み)。7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ444・2026-12-06 12:00 UTC、約7時間)を選定し、フェーズ444次回候補(2)
  「他venture側(forklift-pasha等)のbudget_cap_auto_disable.pyにも同様のPub/Subエントリ
  ポイントラッパーが未着手のまま残っていないか横展開確認する」を調査した。forklift-pasha・
  event-komiguai-pashaは既に`main(cloud_event, *, runtime_dependencies=None)`形式
  (tech-stack.mdが確定済みの2nd gen Cloud Run functions構成に合致)でラッパーを実装済み
  だった一方、フェーズ444で本venture自身が実コード化した`main(event, context)`は1st gen
  (Background Functions)形式のままであり、本venture自身のtech-stack.md(コンポーネント2)が
  確定済みの2nd gen構成と矛盾する陳腐化記載であることを発見した。本venture側
  prototype/budget_cap_auto_disable.pyのmain()を`main(cloud_event, *,
  runtime_dependencies=None)`形式(forklift-pasha版と同型)へ是正し、`cloud_event.data`
  属性からのenvelope取り出し・`BudgetAlertParseError`発生時の再配信ループ防止(例外を再スロー
  せずログのみ出力して正常終了)・テスト注入用`runtime_dependencies`引数を合わせて実装した
  (billing-budget-cap-safeguard-design.md・deployment-runbook.mdの該当記載も是正)。
  テスト2件追加・既存テスト含め全869件(867件+2件)・schema検証25件いずれもパス(回帰なし)。
  実LLM/LINE/Stripe/GCP/Billing API接続・支払い・アカウント作成・外部公開・送信は一切
  行っていない。承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ追記、
  運営方針確認の再通知は前回オーナー通知〈2026-12-06 18:00 UTC〉から約1時間・24時間未満の
  ため見送り)。
  次回候補: (1)他venture側(kura-pasha・course-set-pasha・line-reservation-ai・
  oshien-pasha)のbudget_cap_auto_disable.py実装状況(未着手/1st gen形式のまま/2nd gen済み)の
  横展開確認、(2)実`RealBillingAccountProvider`相当の実装は実GCPプロジェクト作成後の課題として
  全venture共通で未着手のまま残っている、(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き
  未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-06 19:00 UTC(フェーズ445: 詳細は上記。budget_cap_auto_disable.pyの
  main()を1st gen形式から2nd gen形式〈main(cloud_event, ...)〉へ是正。既存テスト867件+
  新規2件=869件・schema検証25件いずれもパス、回帰なし)
- フェーズ446(2026-12-07 05:00 UTC定例更新、フェーズ445次回候補(1)対応): 7venture中
  最も更新が止まっていた本venture(前回最終更新フェーズ445・2026-12-06 19:00 UTC、約10時間)
  を選定し、フェーズ445次回候補(1)「他venture側(kura-pasha・course-set-pasha・
  line-reservation-ai・oshien-pasha)のbudget_cap_auto_disable.py実装状況」の横展開確認を
  実施した。kura-pasha・course-set-pasha・line-reservation-ai・forklift-pasha・
  event-komiguai-pashaはいずれも`main(cloud_event, *, runtime_dependencies=None)`形式
  (本ventureフェーズ445と同型)のエントリポイントを実装済みだった一方、oshien-pashaのみ
  判定ロジック本体(`handle_budget_alert`等)は実コード化済みだがPub/Subトリガーの
  エントリポイント(`main()`)自体が未着手のまま残っていることを発見した(oshien-pasha側
  design文書〈billing-budget-cap-safeguard-design.md〉の記載は「実コード化した」と
  完了扱いになっていたが、実際にはmain()本体が存在しない陳腐化だった)。この発見を受けて
  oshien-pasha側のprototype/budget_cap_auto_disable.pyに本ventureと同型のmain()・
  get_budget_cap_auto_disable_runtime_dependencies()を追加する是正を実施した(oshien-pasha
  フェーズ199、詳細はoshien-pasha/README.md参照)。これで7venture全てでbudget_cap_auto_
  disable.pyのエントリポイント配線が揃った。本venture自身のコード変更は無いため、本venture
  側の既存テスト869件・schema検証25件は変更なくパス(回帰なし)。ideas.mdに新規アイデアを
  追加した(詳細はideas.md本日時欄参照)。実LLM/Stripe/GCP/Firestore/Billing API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションなし
  (pending-approval.mdに状況記録のみ追記)。
  次回候補: (1)実`RealBillingAccountProvider`相当の実装は実GCPプロジェクト作成後の課題として
  全venture共通で未着手のまま残っている、(2)budget_cap_auto_disable.pyのエントリポイント
  配線が7venture全てで揃ったため、次の横展開候補としてdeployment-runbook.md側の記載
  (エントリポイント形式の表記)が各venture側で実装と一致しているかの全体点検、(3)2026-11-08
  08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして
  残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-07 05:00 UTC(フェーズ446: 詳細は上記。7venture横展開確認でoshien-pasha
  のbudget_cap_auto_disable.py main()未着手を発見、oshien-pasha側で是正〈テスト6件追加・
  66件パス〉。本venture自身のコード変更なし、既存テスト869件・schema検証25件は変更なく
  パス)
- フェーズ447(2026-12-07 12:00 UTC定例更新、フェーズ446次回候補(2)対応): ideas.mdに
  新規アイデア1件を追加した(富国生命「フコク生命お客さまマイページ」への不正アクセス公表
  〈2026年12月2日、約52万人に影響の可能性〉を踏まえた一次診断ツール、小規模・自動起業
  可能、ideas.md内「フコク生命」検索で過去1件〈裏付け不足で見送り済みの記録のみ〉、
  本事案を扱ったアイデアは初出であることを確認済み)。7venture中最も更新が止まっていた
  本venture(前回最終更新フェーズ446・2026-12-07 05:00 UTC、約7時間)を選定し、フェーズ446
  次回候補(2)「budget_cap_auto_disable.pyのエントリポイント配線が7venture全てで揃った
  ため、次の横展開候補としてdeployment-runbook.md側の記載(エントリポイント形式の表記)が
  各venture側で実装と一致しているかの全体点検」を実施した。7venture全ての
  `prototype/budget_cap_auto_disable.py`の`main()`署名(いずれも`main(cloud_event, *,
  runtime_dependencies=None)`形式、2nd gen)を確認した上で、各venture側deployment-
  runbook.mdの記載を横断grep点検したところ、aircon-pasha・event-komiguai-pasha・
  forklift-pasha・kura-pasha・line-reservation-ai・oshien-pashaの6ventureはいずれも
  budget_cap_auto_disable.pyのPub/Subエントリポイントを関数一覧に明記済みだった一方、
  course-set-pashaのみdeployment-runbook.mdステップ4の関数一覧(「実際には合計9関数」、
  HTTPトリガー5関数・Cloud Scheduler経由4関数の列挙)に、Pub/Subトリガーの本関数が丸ごと
  記載されていない陳腐化(コード自体は実装済み、billing-budget-cap-safeguard-design.mdには
  記載済みだが、deployment-runbook.md側の関数一覧には一度も反映されていなかった)を発見
  した。この発見を受けてcourse-set-pasha側のdeployment-runbook.mdに本関数を10番目の関数
  として追記する是正を実施した(course-set-pashaフェーズ437、詳細はcourse-set-pasha/
  README.md参照)。本venture自身のコード・ドキュメント変更は無いため、本venture側の既存
  テスト869件・schema検証25件は変更なくパス(回帰なし)。実LLM/Stripe/GCP/Firestore/
  Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  新規アクションなし(pending-approval.mdに状況記録のみ追記)。
  次回候補: (1)実`RealBillingAccountProvider`相当の実装は実GCPプロジェクト作成後の課題として
  全venture共通で未着手のまま残っている、(2)deployment-runbook.md側の関数一覧点検は
  budget_cap_auto_disable.py以外の関数(HTTPトリガー・Cloud Scheduler経由の各関数)についても
  実装との不一致が残っていないか、7venture全体で横展開確認する、(3)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-12-07 12:00 UTC(フェーズ447: 詳細は上記。7venture横展開確認でcourse-
  set-pashaのdeployment-runbook.mdにbudget_cap_auto_disable.pyのPub/Subエントリポイント
  記載が漏れていたことを発見、course-set-pasha側で是正〈ドキュメントのみ、既存テスト953件・
  54 subtests・schema検証22件パス〉。本venture自身のコード・ドキュメント変更なし、既存
  テスト869件・schema検証25件は変更なくパス)
- フェーズ448(2026-12-07 19:00 UTC定例更新、フェーズ447次回候補(2)対応): 7venture中
  最も更新が止まっていた本venture(前回最終更新フェーズ447・2026-12-07 12:00 UTC、約7時間)
  を選定し、フェーズ447次回候補(2)「deployment-runbook.md側の関数一覧点検はbudget_cap_
  auto_disable.py以外の関数についても実装との不一致が残っていないか」を、まず本venture
  自身を対象に実施した。prototype/配下を`^def main(`で機械的に棚卸ししたところ、実装済みの
  エントリポイント関数は6件(cloud_function_webhook.py・budget_cap_auto_disable.py・
  stripe_webhook.py・cloud_function_application_form_submission.py・cloud_function_
  run_daily_checks.py・cloud_function_send_deletion_candidate_final_confirmations.py)
  であるのに対し、deployment-runbook.mdステップ4の見出しは「Cloud Functions デプロイ
  (2関数)」のままで、cloud_function_webhook.py・budget_cap_auto_disable.pyの2件しか
  記載されておらず、残り4件(いずれも各designドキュメントには記載済み・コードも実装済み)が
  本ドキュメントの関数一覧に反映されないまま取り残されていた陳腐化を発見した。
  course-set-pashaのdeployment-runbook.md是正(フェーズ437、2026-12-07 12:00 UTC)と
  同じパターン(機能追加の都度、本ドキュメントへの反映が追従していなかった)であるため、
  同様の方針でステップ4に残り4関数を追記し、見出しを「6関数」に是正した(各関数のトリガー
  種別・起動元・参照設計文書を記載)。ドキュメントのみの是正でprototype/配下のコード変更は
  なし、既存テスト869件(`python3 -m unittest discover`)いずれもパス(回帰なし)。実LLM/
  Stripe/GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ
  追記)。
  次回候補: (1)同種の関数一覧陳腐化が残っていないか、残り5venture(event-komiguai-pasha・
  forklift-pasha・kura-pasha・line-reservation-ai・oshien-pasha)のdeployment-runbook.mdに
  ついても`^def main(`棚卸しと突き合わせる横展開確認、(2)実`RealBillingAccountProvider`
  相当の実装は実GCPプロジェクト作成後の課題として全venture共通で未着手のまま残っている、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-07 19:00 UTC(フェーズ448: 詳細は上記。deployment-runbook.mdステップ4
  の「2関数」記載が実際には6関数であった陳腐化を発見・是正〈ドキュメントのみ、既存テスト
  869件パス、回帰なし〉)
- フェーズ449(2026-12-08 02:00 UTC定例更新、フェーズ448次回候補(1)対応): 7venture中
  最も更新が止まっていた本venture(前回最終更新フェーズ448・2026-12-07 19:00 UTC、約7時間)
  を選定し、フェーズ448次回候補(1)「同種の関数一覧陳腐化が残っていないか、残り5venture
  (event-komiguai-pasha・forklift-pasha・kura-pasha・line-reservation-ai・oshien-pasha)の
  deployment-runbook.mdについても`^def main(`棚卸しと突き合わせる横展開確認」を実施した。
  各venture配下のprototype/を`^def main(`で機械的に棚卸しし(run_all_tests.py等のテスト
  実行用ファイルは実デプロイ対象外のため除外)、deployment-runbook.mdステップ4の記載
  件数・内容と突き合わせた結果、(1)kura-pasha: 「3関数」記載で実装3件(webhook受信・
  日次スケジューラ〈実エントリポイントはcloud_function_run_daily_workshop_checks.py〉・
  budget_cap_auto_disable.py)と一致、陳腐化なし。(2)event-komiguai-pasha: 「5関数」記載で
  実装5件と一致、陳腐化なし。(3)line-reservation-ai: 見出し自体が既に「3関数 → 実際は
  4関数+通知用スケジュール関数群」と自己記載済みで、陳腐化は既に発見・記録済みの状態
  (本フェーズでの新規是正不要)。(4)forklift-pasha・(5)oshien-pashaはいずれもステップ4の
  見出しに関数件数の明記自体が無い形式(個別関数名の列挙のみ)であり、本件パターンの
  陳腐化リスクが構造的に存在しない。以上により、残り5venture全てで新たな是正対象は
  見つからなかった(確認のみ、ドキュメント・コードいずれも変更なし)。既存テスト869件
  (`python3 -m unittest discover`)いずれもパス(回帰なし)。ideas.mdに新規アイデア1件を
  追加した(株式会社アップルワールドが2026年11月13日に公表した、旅行会社向け予約手配
  システム「Rikisha Easy REZ!」への不正アクセス〈予約者情報最大582,024件・取引先旅行会社
  情報最大3,542社13,834名分〉を踏まえた、取引先旅行会社担当者向け一次診断&委託先管理・
  なりすまし見分け方下書き生成「りきしゃパシャっと」、小規模・自動起業可能。既出の
  「のぞかれパシャっと」系が一般消費者向けB2Cである点に対し本件は取引先旅行会社担当者
  というB2B企業担当者を主軸対象とする点で重複なしをgrep・WebSearch確認済み。詳細は
  ideas.md本日時欄参照)。投資・大規模版は今回起案していないためpresentations.mdへの
  追記はなし。実LLM/Stripe/GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。承認が必要な新規アクションなし(pending-approval.mdに
  状況記録のみ追記)。
  次回候補: (1)実`RealBillingAccountProvider`相当の実装は実GCPプロジェクト作成後の課題として
  全venture共通で未着手のまま残っている、(2)2026-11-08 08:00 UTC記載の運営方針確認が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md
  参照)ため、オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-12-08 02:00 UTC(フェーズ449: 詳細は上記。残り5venture全てのdeployment-
  runbook.md関数件数記載を`^def main(`棚卸しと突き合わせ、新たな陳腐化は無しと確認〈確認のみ、
  コード変更なし、既存テスト869件パス、回帰なし〉)
- フェーズ450(2026-12-08 11:00 UTC定例更新、フェーズ449次回候補(1)対応): 7venture中
  最も更新が止まっていた本venture(前回最終更新フェーズ449・2026-12-08 02:00 UTC、約9時間)
  を選定し、フェーズ449次回候補(1)「実`RealBillingAccountProvider`相当の実装は実GCP
  プロジェクト作成後の課題として全venture共通で未着手のまま残っている」に対応した。
  `prototype/budget_cap_auto_disable.py`に`RealBillingAccountProvider`クラスを追加し、
  `BillingAccountProvider`プロトコル(`is_billing_account_disabled()`・
  `disable_billing_account()`)に準拠させた。Cloud Billing APIの`get_project_billing_info`/
  `update_project_billing_info`(`projects/{project_id}`形式のプロジェクト名を扱う)に
  対応させ、`update_project_billing_info`へは`{"billing_account_name": ""}`という素のdict
  を渡す設計(proto-plusベースのクライアントがメッセージ型の代わりにdictを受け付ける仕様を
  利用し、`google.cloud.billing_v1`のメッセージ型importを本クラス自体からは不要にする)
  とした。`client`省略時のみ`google.cloud.billing_v1.CloudBillingClient()`を遅延import
  する(runtime-dependency-switching-design.mdと同じ思想)ため、`google-cloud-billing`が
  未インストールの本実行環境でも、フェイククライアント注入によるユニットテストが成立する
  (sys.modulesへフェイクモジュールを差し込むテストで、importを伴う既定経路自体も確認済み)。
  `get_budget_cap_auto_disable_runtime_dependencies()`に環境変数
  `AIRCON_PASHA_BILLING_API_ENABLED`(`"1"`で有効)・`AIRCON_PASHA_GCP_PROJECT_NAME`による
  切り替えを追加し、runtime-dependency-switching-design.md 2節と同じ安全側設計(いずれか
  未設定時は常に`InMemoryBillingAccountProvider`へフォールバック)に揃えた。実GCPプロジェクト
  ・実Billing Budget自体は依然未作成(オーナー承認待ち)のため両環境変数とも未設定であり、
  実デプロイまでは従来通りInMemory実装が使われる(挙動変更なし)。残るのは実GCPプロジェクト
  作成後に実クライアントへ対する最終検証のみであり、billing-budget-cap-safeguard-design.md
  「未確定・今後の課題」フェーズ450追記・deployment-runbook.mdステップ4-2(b)に反映した。
  テスト8件追加(877件、既存869件含め全件パス)、schema検証25件(変更なし)いずれもパス
  (回帰なし)。ideas.mdに新規アイデア1件を追加した(NHKが「随時更新」形式で公表している
  2026年の不正アクセス・情報漏えい公表企業一覧〈同年11月末時点で延べ5億8,000万件超〉を
  踏まえ、利用者が使っているサービス一覧を入力するだけで今年1年分の対象可能性をまとめて
  一次診断する「ことねんパシャっと」。既出venture群が1社ごとの単発診断である点とは異なり、
  利用者のサービス一覧全体を一度に横断照合する設計思想のため重複なし初出確認済み。詳細は
  ideas.md本日時欄参照)。投資・大規模版は今回起案していないためpresentations.mdへの追記は
  なし。実LLM/Stripe/GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ
  追記)。
  次回候補: (1)実GCPプロジェクト作成後、本フェーズのRealBillingAccountProviderを実
  Cloud Billing APIクライアントに対して最終検証する(オーナー承認待ち)、(2)2026-11-08
  08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして
  残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-12-08 11:00 UTC(フェーズ450: 詳細は上記。RealBillingAccountProviderを
  I/F適合スケルトンとして実コード化〈テスト8件追加、877件全件パス、回帰なし〉)
- フェーズ451(2026-12-10 18:00 UTC定例更新、フェーズ450次回候補(3)対応): 次回候補(1)
  (実GCPプロジェクト作成後の最終検証)・(2)(運営方針確認の再回答)はいずれもオーナー
  承認・回答待ちで本フェーズ側からは着手できないため、(3)「他venture・アイデア領域の前進」
  として、7venture中最も更新が止まっていた本venture(前回最終更新フェーズ450・2026-12-08
  11:00 UTC)を選定し、line-webhook-event-id-idempotency-design.md「4. 未検証・残課題」に
  残っていた「InMemory実装の限界」(Firestoreアダプタへの差し替えが必要)に対応した。
  kura-pashaフェーズ288の`firestore_line_webhook_event_id_adapter.py`
  (`FirestoreLineWebhookEventIdStore`)を横展開し、本venture`prototype/`配下にも同名
  ファイルで実コード化した(venture固有のドメイン型に依存しないモジュールのため差分なし
  で移植可能と確認済み)。`LineWebhookEventIdStoreProtocol`準拠、`firestore_client
  .collection("line_webhook_event_ids").document(webhook_event_id)`の`get()`/`set()`
  のみに依存するダックタイピング設計(`google-cloud-firestore`非依存、firestore-provider-
  adapter-design.md・firestore_user_profile_adapter.pyと同じ方針)。`InMemoryLineWebhook
  EventIdStore`と異なり能動的なTTL失効は行わず、`expires_at`フィールドをFirestoreネイティブ
  TTLポリシーに委譲する(kura-pasha版と同じ判断)。着手前に7venture全体を`LineWebhookEvent
  IdStore`でgrepし、kura-pasha以外に本件のFirestoreアダプタを持つventureが無いことを確認
  済み(event-komiguai-pasha・forklift-pasha・oshien-pashaは本件自体〈webhookEventId
  べき等性対策〉がまだ未対応のため対象外)。テスト7件追加(`test_firestore_line_webhook_
  event_id_adapter.py`、kura-pasha版と同一のフェイクFirestoreクライアントで検証)、既存
  877件+新規7件=884件全件パス、回帰なし。ideas.mdに新規アイデア2件を追加した(詳細はideas.md
  本日時欄参照)。投資・大規模版についてもpresentations.mdに1件追記した。実LLM/Stripe/GCP/
  Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ追記)。なお本実行環境では
  前回コミット(2026-12-08 18:04 UTC)から本フェーズ着手(2026-12-10 17:58 UTC)まで約47時間の
  スケジューラ実行間隔の空白があったことを検出したが、git履行状態(main/origin/main/HEADの
  一致)自体に不整合は無く、データ損失・矛盾は確認されなかった(参考情報としてのみ記録)。
  次回候補: (1)実GCPプロジェクト・実Firestore作成後、本フェーズのFirestoreLineWebhook
  EventIdStoreを実クライアントに対して最終検証する(オーナー承認待ち)、(2)`cloud_function_
  webhook.py`呼び出し側でInMemory/Firestoreを環境変数で切り替える配線(billing-budget-
  cap-safeguard-design.mdのランタイム依存切り替えと同じパターンを流用できる見込み)、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-10 18:00 UTC(フェーズ451: 詳細は上記。FirestoreLineWebhookEventIdStore
  をkura-pashaフェーズ288から横展開して実コード化〈テスト7件追加、884件全件パス、回帰なし〉)
- フェーズ452(2026-12-11 01:00 UTC定例更新、フェーズ451次回候補(2)対応): 7venture中
  最も更新が止まっていた本venture(前回最終更新フェーズ451・2026-12-10 18:00 UTC)を
  再度選定し、フェーズ451次回候補(2)「`cloud_function_webhook.py`呼び出し側でInMemory/
  Firestoreを環境変数で切り替える配線」を実コード化した。`budget_cap_auto_disable.py`の
  `get_budget_cap_auto_disable_runtime_dependencies()`(フェーズ444)と同じ安全側パターンで、
  `cloud_function_webhook.py`に`get_line_webhook_event_id_store_runtime_dependency()`を
  新設: 環境変数`AIRCON_PASHA_FIRESTORE_ENABLED`が`"1"`かつ`AIRCON_PASHA_GCP_PROJECT_NAME`
  が設定されている場合のみ、フェーズ451で実コード化した
  `firestore_line_webhook_event_id_adapter.FirestoreLineWebhookEventIdStore`を実
  `google.cloud.firestore.Client`(遅延import、`RealBillingAccountProvider`の
  `google.cloud.billing_v1`遅延import方針と同じ思想)で構築し、いずれか未設定時は従来通り
  `InMemoryLineWebhookEventIdStore()`にフォールバックする。これを`get_runtime_
  dependencies()`に`webhook_event_id_store`として組み込んだ。実GCPプロジェクト自体は
  依然未作成(オーナー承認待ち)のため両環境変数とも未設定のままであり、本番相当の呼び出しでも
  実際の挙動は変わらない。ただし従来の`get_runtime_dependencies()`は空辞書を返し
  `webhook_event_id_store`自体が`None`(=べき等性チェックをスキップ)だったため、本フェーズ
  以降は未承認の現状でも`InMemoryLineWebhookEventIdStore()`が渡りべき等性チェックが機能する
  点が実質的な改善である(プロセス起動ごとにリセットされる既知の限界は残る)。テスト3件追加
  (`GetLineWebhookEventIdStoreRuntimeDependencyTest`、budget_cap_auto_disable.pyの
  `GetBudgetCapAutoDisableRuntimeDependenciesTest`と同型のフェイクFirestoreモジュール
  差し込みで検証)、既存の`test_get_runtime_dependencies_output_is_accepted_by_receive_
  webhook`を新しい戻り値形に更新、既存884件+新規3件=887件全件パス、schema検証25件もパス、
  回帰なし。ideas.mdに新規アイデア2件を追加した(詳細はideas.md本日時欄参照)。投資・大規模版
  についてもpresentations.mdに1件追記した。実LLM/Stripe/GCP/Firestore/LINE/Billing API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクション
  なし(pending-approval.mdに状況記録のみ追記、運営方針確認の再通知は前回〈2026-12-10
  23:00 UTC〉から約2時間・24時間未満のため見送り)。
  次回候補: (1)実GCPプロジェクト・実Firestore作成後、本フェーズのFirestore切り替え配線を
  実クライアントに対して最終検証する(オーナー承認待ち)、(2)他の依存関係(LINE/LLM/
  プロフィール/連携コード等)についても同種のInMemoryデフォルトを検討する(現状は空の
  Noneのままで、今回のwebhook_event_id_storeのみ先行させた)、(3)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-12-11 01:00 UTC(フェーズ452: 詳細は上記。`get_line_webhook_event_id_store_
  runtime_dependency()`を新設し`get_runtime_dependencies()`に配線〈テスト3件追加、887件
  全件パス、schema検証25件パス、回帰なし〉)
- フェーズ453(2026-12-11 08:00 UTC定例更新、フェーズ452次回候補(2)対応): 7venture中
  最も更新が止まっていた本venture(前回最終更新フェーズ452・2026-12-11 01:00 UTC)を
  再度選定し、フェーズ452次回候補(2)「LINE/LLM/プロフィール/連携コード等の他の依存関係
  についても同種のInMemoryデフォルトを検討する」のうち、既にFirestoreアダプタ
  (`firestore_user_profile_adapter.FirestoreUserProfileStore`)とInMemory実装
  (`user_id_linking.InMemoryUserProfileStore`)の両方が実コード化済みで横展開しやすい
  `profile_store`を対象に着手した。`cloud_function_webhook.py`に`get_user_profile_
  store_runtime_dependency()`を新設し、`get_line_webhook_event_id_store_runtime_
  dependency()`(フェーズ452)と同じ環境変数(`AIRCON_PASHA_FIRESTORE_ENABLED`+
  `AIRCON_PASHA_GCP_PROJECT_NAME`)・同じ安全側フォールバック設計を転用: いずれか
  未設定時は`InMemoryUserProfileStore()`、両方設定済みの場合のみ`google.cloud.firestore`
  を遅延importして`FirestoreUserProfileStore`を構築する。`webhook_event_id_store`と
  同じGCPプロジェクト上で`user_profile`/`stripe_customer_index`コレクションを共用する
  想定のため専用の環境変数は設けていない(firestore-security-rules-draft.mdの対象
  コレクション一覧と一致)。これを`get_runtime_dependencies()`に`profile_store`として
  追加配線した。実GCPプロジェクト自体は依然未作成(オーナー承認待ち)のため両環境変数とも
  未設定のままであり、本番相当の呼び出しでも実際の挙動は変わらない。ただし従来の
  `get_runtime_dependencies()`は`profile_store`自体が`None`(=連携・トライアル等の
  プロフィール依存処理をスキップ)だったため、本フェーズ以降は未承認の現状でも
  `InMemoryUserProfileStore()`が渡りプロフィール依存処理が機能する点が実質的な改善である
  (プロセス起動ごとにリセットされる既知の限界は残る、フェーズ452のwebhook_event_id_store
  と同じ性質)。テスト3件追加(`GetUserProfileStoreRuntimeDependencyTest`、
  `GetLineWebhookEventIdStoreRuntimeDependencyTest`と同型のフェイクFirestoreモジュール
  差し込みで検証)、既存の`test_get_runtime_dependencies_output_is_accepted_by_receive_
  webhook`を新しい戻り値形(`{"webhook_event_id_store", "profile_store"}`)に更新、
  既存887件+新規3件=890件全件パス、schema検証(`ValidateLlmOutputTest.test_all_fixture_
  cases_pass_validation`、TEST_CASES21件)もパス、回帰なし。ideas.mdに新規アイデア2件を
  追加した(詳細はideas.md本日時欄参照)。投資・大規模版についてもpresentations.mdに1件
  追記した。実LLM/Stripe/GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。承認が必要な新規アクションなし(pending-approval.mdに
  状況記録のみ追記、運営方針確認の再通知は前回〈2026-12-10 23:00 UTC〉から約9時間・
  24時間未満のため見送り)。
  次回候補: (1)実GCPプロジェクト・実Firestore作成後、本フェーズのFirestore切り替え配線を
  実クライアントに対して最終検証する(オーナー承認待ち)、(2)残る依存関係(LINE Messaging
  API返信クライアント・LLM呼び出し・連携コードストア等)は実クレデンシャル自体が無いと
  InMemory化しても意味を持たない(連携コードストアはInMemoryLinkingCodeStoreが既に
  あるが実LINEアカウント連携前は呼び出し経路自体が発生しない)ため、現時点では
  webhook_event_id_store・profile_storeの2つで打ち止めとし、無理に対象を広げない、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-11 08:00 UTC(フェーズ453: 詳細は上記。`get_user_profile_store_
  runtime_dependency()`を新設し`get_runtime_dependencies()`に配線〈テスト3件追加、890件
  全件パス、schema検証21件パス、回帰なし〉)
- フェーズ454(2026-12-11 16:00 UTC定例更新、kura-pashaフェーズ続き371次回候補(2)対応):
  7venture中最も更新が止まっていた本venture(前回最終更新フェーズ453・2026-12-11 08:00 UTC)
  を今回も選定した。kura-pashaフェーズ続き371の次回候補(2)「course-set-pasha・aircon-pasha・
  line-reservation-aiの各venture自身の次回選定フェーズでllm-api-cost-estimate.mdをHaiku 5.5/
  Sonnet 5.5/Opus 5.5へ是正する」に対応し、本venture側のllm-api-cost-estimate.md(作成日
  2026-08-17、旧世代のHaiku 4.5・Sonnet 5・Opus 5の料金を記載したまま陳腐化していた)を
  claude-apiスキル記載の現行料金(キャッシュ日時2026-11-03、Haiku 5.5 $0.10/$0.50・
  Sonnet 5.5 $2.00/$10.00・Opus 5.5 $4.00/$20.00、Sonnet 5.5のキャッシュ読み取りは明示値
  $0.10/100万トークン)に是正した。生成1回あたりのコスト試算表(シナリオA/B)・プロンプト
  キャッシュ適用時試算(Sonnet 5.5、約1.77円に是正・削減率約62%)・pricing-plan.mdとの比較表
  (Opus 5.5・シナリオB・キャッシュなし約9.24円を基準に再計算、最安従量単価40円に対して約23%)
  をいずれも再計算し、結論部分のモデル名表記もSonnet 5.5/Opus 5.5に更新した。現行Claude 5
  世代はOpus 5単体の旧料金(約11.55円)より総じて割安であり、「LLM API原価は事業性を圧迫する
  主要因にならない」という既存の結論はより強まる形で維持されることを確認した。文書のみの
  是正でコード変更は伴わないため、既存テスト890件・schema検証25件を実行しいずれもパス
  (回帰なし)を確認した。同venture内のunit-economics-estimate.mdもSonnet 5のシナリオB
  (6.93円)を前提にした統合試算表を持つため同様に陳腐化しているが、月次粗利表全体の再計算を
  要する別スコープの作業のため本フェーズでは着手せず次回候補として残す。ideas.mdに新規アイデア
  は本フェーズでは追加しない(次回候補(4)で引き続き検討)。実LLM/Stripe/GCP/Firestore/LINE/
  Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  新規アクションなし(pending-approval.mdに状況記録のみ追記、運営方針確認の再通知は前回
  〈2026-12-10 23:00 UTC〉から約17時間と24時間未満のため見送り)。
  次回候補: (1)unit-economics-estimate.mdの月次粗利試算表をHaiku 5.5/Sonnet 5.5/Opus 5.5の
  新料金で再計算する(本フェーズの是正を踏まえた統合試算の更新)、(2)course-set-pasha・
  line-reservation-ai側の同種llm-api-cost-estimate.mdも同パターンで是正する(各venture自身の
  次回選定フェーズで)、(3)実GCPプロジェクト・実Firestore作成後、フェーズ452/453のFirestore
  切り替え配線を実クライアントに対して最終検証する(オーナー承認待ち)、(4)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(5)他venture・
  アイデア領域の前進。
- 最終更新: 2026-12-11 16:00 UTC(フェーズ454: 詳細は上記。llm-api-cost-estimate.mdをHaiku 5.5/
  Sonnet 5.5/Opus 5.5の現行料金に是正。文書のみ、コード変更なし。既存テスト890件・schema検証
  25件いずれもパス、回帰なし)
- フェーズ455(2026-12-11 23:00 UTC定例更新、フェーズ454次回候補(1)対応・ログ追記漏れを
  本フェーズで是正): フェーズ454次回候補(1)に対応してunit-economics-estimate.mdの月次
  粗利試算表・季節変動シミュレーション・結論部分をllm-api-cost-estimate.mdフェーズ454是正済み
  のSonnet 5.5単価に合わせて再計算した(文書のみ、コード変更なし、既存テスト890件全件パス、
  回帰なし。該当コミットdda002b)。ただし当該コミットのコミットメッセージ・pending-approval.md
  には記録があるものの、本README.mdへのフェーズログ追記が漏れていたことを本フェーズ(456)
  着手時に発見した。過去のデータを書き換えず、本フェーズで本エントリを追記することで補完する。
  次回候補: フェーズ456(下記)を参照。
- 最終更新: 2026-12-11 23:00 UTC(フェーズ455: 詳細は上記。unit-economics-estimate.mdを
  Sonnet 5.5現行料金で再計算。文書のみ、コード変更なし、既存テスト890件全件パス、回帰なし)
- フェーズ456(2026-12-12 06:00 UTC定例更新、フェーズ455ログ追記漏れの是正・stale-next-
  candidate-cross-venture-survey.md追記2の継続対応): 7venture中最も更新が止まっていた本
  venture(前回最終更新フェーズ455・2026-12-11 23:00 UTC)を今回も選定した。まず上記フェーズ
  455のREADME.mdログ追記漏れを是正した。続いて、stale-next-candidate-cross-venture-
  survey.md「追記2」(フェーズ437)の次回候補(2)「`budget-cap-auto-disable`の
  line-reservation-ai向け共通化・横展開は依然未対応のまま」という記載が現時点でも正しいかを
  line-reservation-ai側を`grep`で確認したところ、`prototype/budget_cap_auto_disable.py`・
  `prototype/test_budget_cap_auto_disable.py`が既に存在しており(導入コミットfbba981、
  2026-11-07時点)、本件は既に解消済みであるにもかかわらず未対応のまま書き続けられていた
  陳腐化記載であることが判明した。stale-next-candidate-cross-venture-survey.mdに追記4として
  この是正を記録した(詳細は同ファイル参照)。ドキュメントのみの是正でコード変更は伴わない
  ため、既存テスト890件・schema検証25件を実行しいずれもパス(回帰なし)を確認した。ideas.mdに
  新規アイデア2件を追加した(医療相談プラットフォーム「メディカルノート」不正アクセス
  〈2026年11月25〜26日発生・12月1日公表、会員約57.7万件・予約者12,428件・医療相談
  5,858件/3,684名が対象〉を踏まえた一次診断「メディカルノートもれてないかパシャっと」
  〈小規模・自動起業可能〉・その投資版〈投資・大規模、presentations.mdにも追記〉、いずれも
  ideas.md内「メディカルノート」「Hospital Manager」「富山赤十字」検索で0件、初出確認済み)。
  実LLM/Stripe/GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ追記)。
  起動時にdetached HEAD再発を検知し、`git fetch origin main`でHEAD〈690b656〉とorigin/main
  が同一コミットであることを確認した上で`git checkout -B main origin/main`でローカルmain
  参照のみを復旧した(データ損失・分岐なし、push不要)。運営方針確認(2026-11-08 08:00 UTC)
  への無回答が続くが、前回プッシュ通知(2026-12-11 23:00 UTC)から約7時間・24時間未満かつ
  状況に本質的変化がないため、本時刻は再通知を見送り、pending-approval.mdに状況記録のみ
  追記する。
  次回候補: (1)stale-next-candidate-cross-venture-survey.mdで本venture側の棚卸しが未完了の
  残課題(character-limit-fallback-design.md「ソフト閾値」検討等、実LLM接続後の実運用データ
  待ちの項目)を改めて確認する、(2)実GCPプロジェクト・実Firestore作成後、フェーズ452/453の
  Firestore切り替え配線を実クライアントに対して最終検証する(オーナー承認待ち)、(3)2026-11-08
  08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして
  残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-12 06:00 UTC(フェーズ456: 詳細は上記。フェーズ455のログ追記漏れを是正し、
  stale-next-candidate-cross-venture-survey.mdの陳腐化記載〈budget-cap-auto-disable横展開〉を
  発見・是正。文書のみ、コード変更なし、既存テスト890件・schema検証25件いずれもパス、回帰なし)

- フェーズ457(2026-12-12 13:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ456・2026-12-12 06:00 UTC)を今回も選定した。まず既存テスト890件・
  schema検証25件を再実行し回帰なしを確認した(検証のみ)。続いて、フェーズ456でstale-next-
  candidate-cross-venture-survey.md側の記載として発見・是正した「budget-cap-auto-disable」の
  line-reservation-ai向け共通化に関する陳腐化が、同じ内容を記述する本venture自身の個別design.md
  ファイル(billing-budget-cap-safeguard-design.md、フェーズ433・434・435の各追記)にも
  同様に残っていたことを発見し、同ファイルへ是正注記(フェーズ457是正)を追加した
  (ドキュメント確認のみ、コード変更・新規テストなし、既存テスト890件・schema検証25件は
  未変更のためパスのまま、回帰なし)。ideas.mdに新規アイデア1件を追加した(宮城県消費生活
  センターが2026年12月1日付で注意喚起した「消費生活センターをかたる電話」による個人情報
  聞き出し詐欺への対応セルフチェック&通報文下書き生成「センターかたられてないかパシャっと」
  〈小規模・自動起業可能〉。既出の「サポート詐欺かもパシャっと」とは詐欺手口が異なり重複
  しないことを確認、ideas.md内「消費生活センターをかたる」「未納料金があります」「センターを
  名乗」検索0件で初出確認済み。特定企業の漏えい事案ではなく公的機関の一般注意喚起に基づく
  ため、既出の「のぞかれパシャっと」系とは対象層の性質が異なる点も確認した)。実LLM/Stripe/
  GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ追記)。起動時の
  `git status`を確認した(detached HEADなし、origin/mainと同期済み)。運営方針確認
  (2026-11-08 08:00 UTC)への無回答が依然継続中であり、前回のオーナー通知(2026-12-11
  23:00 UTC、運営方針確認の定例分)から約14時間・24時間未満のためその定例分の再通知は
  見送るが、前フェーズ(456)で発見された既存アイデア「ハウステンボスのぞかれパシャっと」
  の年表記誤り(2025年の事案を2026年の新規事案として誤って起案した可能性)については、
  前フェーズが「本フェーズ(457)でオーナーへ別途プッシュ通知で報告する」としていたため、
  本フェーズでその通知を実施する(pending-approval.md参照)。
  次回候補: (1)他venture側の個別design.mdファイルにも同種の陳腐化記載(他venture側の対応で
  解消済みにもかかわらず「未対応」のまま書き続けられている記載)が残っている可能性があるため、
  各venture自身が次回選定された際に自己確認することが望ましい、(2)character-limit-fallback-
  design.md「ソフト閾値」検討等、実LLM接続後の実運用データを要する項目(いずれも承認待ち)、
  (3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き7venture共通の最大のボトルネックであり、
  オーナーから得られた場合はその着手を最優先、(4)ideas.md内の「のぞかれパシャっと」系(50件超)
  の年表記再検証(フェーズ454次回候補、pending-approval.md参照)、(5)他venture・アイデア領域の
  前進。
- 最終更新: 2026-12-12 13:00 UTC(フェーズ457: 詳細は上記。billing-budget-cap-safeguard-
  design.mdの陳腐化記載を是正、ideas.mdに新規アイデア1件追加。文書のみ、コード変更なし、
  既存テスト890件・schema検証25件いずれもパス、回帰なし)

- フェーズ458(2026-12-12 23:57 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ457・2026-12-12 13:00 UTC)を今回も選定した。まず既存テスト890件を
  再実行し回帰なしを確認した(検証のみ)。続いて、market-research.mdの「競合・代替手段の仮説」
  節が一次整理に留まっていた点を踏まえ、event-komiguai-pasha・kura-pasha等で確立済みの
  competitor-comparison.md形式を踏襲し、本venture向けに新規作成した。WebSearchにより
  清掃業・ハウスクリーニング業向けの業務管理SaaS(kintone構築例、国内の予約・顧客管理ツール、
  海外のZenMaid・ClickUp・MaidManage等)の料金・機能を調査した結果、作業完了報告文・お手入れ
  案内文を業界固有語彙(号数・防カビコート等)を踏まえて自動生成する機能に特化した製品は
  発見できず、既存SaaSはいずれも予約・顧客・スタッフの管理台帳が主機能であることを確認した。
  本ventureは会員管理・予約受付・決済を扱わない設計(README.md「概要」参照)のため、これら
  既存SaaSと競合するのではなく、それらを導入する予算・規模のない個人事業主が報告書・案内文の
  作成のみをAIに任せる補完的な位置づけであるというmarket-research.mdの仮説を、今回の価格・
  機能比較調査によっても否定する情報は見つからず、仮説を補強する結果となった(詳細は
  competitor-comparison.md参照)。ドキュメントのみの追加でコード変更は伴わないため、既存
  テスト890件・schema検証25件いずれもパス(回帰なし)を確認した。ideas.mdに新規アイデア2件を
  追加した(電子帳簿保存法の電子取引データ保存要件セルフチェック&事務処理規程下書き生成
  「でんちょうほうまるわかりパシャっと」〈小規模・自動起業可能、ideas.md内「電帳法」
  「電子帳簿保存法」検索0件で初出確認済み、既出の「インボイス制度」系アイデア群とは根拠法が
  異なり重複しないことを確認済み〉・その投資版〈クラウド会計API連携「電帳法対応自動仕分け・
  保存基盤」、投資・大規模、presentations.mdにも追記〉)。実LLM/Stripe/GCP/Firestore/
  Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  新規アクションなし(pending-approval.mdに状況記録のみ追記)。2026-11-08 08:00 UTC記載の
  運営方針確認への無回答が依然継続中であり、前回のオーナー通知(2026-12-12 22:57 UTC、
  forklift-pasha選定フェーズでの定例通知)から約1時間・24時間未満のため、本フェーズでの
  再通知は見送り、pending-approval.mdに状況記録のみ追記する。
  次回候補: (1)他venture(kura-pasha・forklift-pasha・line-reservation-ai)にも
  competitor-comparison.mdが未作成のものがあれば、各venture自身が次回選定された際に同形式で
  整備することが望ましい、(2)character-limit-fallback-design.md「ソフト閾値」検討等、実LLM
  接続後の実運用データを要する項目(いずれも承認待ち)、(3)2026-11-08 08:00 UTC記載の運営
  方針確認が引き続き7venture共通の最大のボトルネックであり、オーナーから得られた場合はその
  着手を最優先、(4)ideas.md内の「のぞかれパシャっと」系(50件超)の年表記再検証(フェーズ454
  次回候補、pending-approval.md参照)、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-12 23:57 UTC(フェーズ458: 詳細は上記。competitor-comparison.md新規
  作成、ideas.mdに新規アイデア2件追加。文書のみ、コード変更なし、既存テスト890件いずれも
  パス、回帰なし)

- フェーズ459(2026-12-13 06:57 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ458・2026-12-12 23:57 UTC)を今回も選定した。まず既存テスト890件を
  再実行し回帰なしを確認した(検証のみ)。続いて、フェーズ454次回候補(4)・フェーズ457
  次回候補(4)で残されていたideas.md内「のぞかれパシャっと」系アイデアの年表記再検証
  (nozokareta-year-label-audit.md、2026-12-12 20:00 UTCフェーズ458で3件検証済み)を
  2件継続し、WebSearchで「ミズノのぞかれパシャっと」(BIZ MANAGER不正アクセス、発生
  2026年11月25日・公表11月27日)・「ニトリのぞかれパシャっと」(ニトリネット不正アクセス、
  確認2026年11月6日・公表11月9日)を独立に再確認した。いずれもideas.md記載の日付・件数と
  一致し、ハウステンボスの事例のような年ずれは見つからなかった(詳細はnozokareta-year-
  label-audit.md参照、検証ログに2件追記)。問題が見つからなかったためpending-approval.mdへの
  新規記録は不要。あわせてideas.mdに新規アイデア2件を追加した(高齢者のお正月もち誤嚥事故
  予防一次チェック&応急対応ガイド生成「おもちむせないパシャっと」〈小規模・自動起業可能、
  ideas.md内「誤嚥」「お餅」検索いずれも0件で初出確認済み、既出の餅屋向け受注文案生成
  「かがみもちパシャっと」とは事業者支援/消費者安全という論点が異なり重複しないことを確認済み〉・
  その投資版〈全国消防本部・高齢者施設向け注意喚起配信&事故データ収集プラットフォーム、
  投資・大規模、presentations.mdにも追記〉)。文書のみの追加・検証でコード変更は伴わないため、
  既存テスト890件・schema検証25件いずれもパス、回帰なしを確認した。実LLM/Stripe/GCP/
  Firestore/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ追記)。2026-11-08
  08:00 UTC記載の運営方針確認への無回答が依然継続中であり、前回のオーナー通知
  (2026-12-12 22:57 UTC、forklift-pasha選定フェーズでの定例通知)から約8時間・24時間
  未満のため、本フェーズでの再通知は見送り、pending-approval.mdに状況記録のみ追記する。
  次回候補: (1)nozokareta-year-label-audit.mdの続き(残り130件超のうち未検証分を2〜3件
  ずつ継続)、(2)他venture(kura-pasha・forklift-pasha・line-reservation-ai)にも
  competitor-comparison.mdが未作成のものがあれば各venture自身が次回選定時に整備、
  (3)character-limit-fallback-design.md「ソフト閾値」検討等、実LLM接続後の実運用データを
  要する項目(承認待ち)、(4)2026-11-08 08:00 UTC記載の運営方針確認が引き続き7venture共通の
  最大のボトルネックであり、オーナーから得られた場合はその着手を最優先、(5)他venture・
  アイデア領域の前進。
- 最終更新: 2026-12-13 06:57 UTC(フェーズ459: 詳細は上記。nozokareta-year-label-audit.md
  に検証2件追記、ideas.mdに新規アイデア2件追加。文書のみ、コード変更なし、既存テスト890件
  いずれもパス、回帰なし)

- フェーズ460(2026-12-13 13:57 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ459・2026-12-13 06:57 UTC)を今回も選定した。まず既存テスト890件を
  再実行し回帰なしを確認した(検証のみ)。続いてフェーズ459次回候補(1)のnozokareta-year-
  label-audit.md継続として、「とういんサポのぞかれパシャっと」(国民民主党「党サポマイページ」
  不正アクセス、2026年12月3〜5日攻撃・同9日公表・924人)・「きょうとぎんこうローンのぞかれ
  パシャっと」(NTTデータ「ローンデジタルプラットフォーム」/京都銀行、2026年11月30日検知・
  同12月2日公表・10,638件)の2件をWebSearchで独立に再確認した。いずれもideas.md記載の
  日付・件数と一致し、年ずれ等の問題は見つからなかった(詳細はnozokareta-year-label-audit.md
  参照、検証ログに2件追記)。問題が見つからなかったためpending-approval.mdへの新規記録は
  不要。あわせてideas.mdに新規アイデア2件を追加した(ディスカウントストア「トライアル」
  運営の電子マネー「SU-PAY」顧客管理システム不正アクセス〈2026年12月11日公表、約1万人
  〈報道により約1万300人の情報もあり〉分の個人情報漏えいの可能性、マイナンバーカード表面
  情報に関する記載も報じられている〉対応一次診断「SU-PAYのぞかれパシャっと」〈小規模・
  自動起業可能、ideas.md内「トライアルHD」「SU-PAY」検索いずれも0件で初出確認済み〉・その
  投資版〈電子マネー・コード決済事業者横断インシデント対応・本人確認書類漏えい対策
  プラットフォーム、投資・大規模、presentations.mdにも簡易プレゼン追記〉)。文書のみの
  追加・検証でコード変更は伴わないため、既存テスト890件・schema検証25件いずれもパス、
  回帰なしを確認した。実LLM/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。承認が必要な新規アクションなし(pending-
  approval.mdに状況記録のみ追記)。2026-11-08 08:00 UTC記載の運営方針確認への無回答が
  依然継続中であり、前回のオーナー通知(2026-12-12 22:57 UTC、forklift-pasha選定フェーズ
  での定例通知)から約15時間・24時間未満のため、本フェーズでの再通知は見送り、pending-
  approval.mdに状況記録のみ追記する。
  次回候補: (1)nozokareta-year-label-audit.mdの続き(残り126件超のうち未検証分を2〜3件
  ずつ継続)、(2)他venture(kura-pasha・forklift-pasha・line-reservation-ai)にも
  competitor-comparison.mdが未作成のものがあれば各venture自身が次回選定時に整備、
  (3)character-limit-fallback-design.md「ソフト閾値」検討等、実LLM接続後の実運用データを
  要する項目(承認待ち)、(4)2026-11-08 08:00 UTC記載の運営方針確認が引き続き7venture共通の
  最大のボトルネックであり、オーナーから得られた場合はその着手を最優先、(5)他venture・
  アイデア領域の前進。
- 最終更新: 2026-12-13 13:57 UTC(フェーズ460: 詳細は上記。nozokareta-year-label-audit.md
  に検証2件追記、ideas.mdに新規アイデア2件追加。文書のみ、コード変更なし、既存テスト890件
  いずれもパス、回帰なし)

- フェーズ461(2026-12-13 20:57 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ460・2026-12-13 13:57 UTC)を今回も選定した。まず既存テスト890件を
  再実行し回帰なしを確認した(検証のみ)。続いてフェーズ460次回候補(1)のnozokareta-year-
  label-audit.md継続として、「アフィbのぞかれパシャっと」(afb/フォーイット、2026年12月5〜6日
  発生・同7日検知・同10日公表・パートナー最大約48万件+クライアント最大約1万件)・「SU-PAYの
  ぞかれパシャっと」(トライアルHD、2026年12月7日検知・同10日第一報・約1万人)・「カーブスの
  ぞかれパシャっと」(カーブスジャパン利用の「i-entry」/スカラコミュニケーションズ、2026年
  12月9日公表・最大328,453件)の3件をWebSearchで独立に再確認した。いずれもideas.md記載の
  年・件数と一致し年ずれ等の問題は見つからなかった(SU-PAYのみ、二次情報間で「公表日」が
  12月10日〈トライアルHD第一報〉か12月11日〈NHK報道・件数確認基準日〉かの数日の表記揺れが
  あったが年ずれではないため留保記録に留めた。詳細はnozokareta-year-label-audit.md参照、
  検証ログに3件追記)。問題が見つからなかったためpending-approval.mdへの新規記録は不要。
  あわせてideas.mdに新規アイデア1件を追加した(テレビ朝日、2026年12月10日公表〈同8日検知〉の
  社内業務システム不正アクセス〈件数・漏えい情報種類は調査中〉対応一次診断「あさひテレビの
  ぞかれパシャっと」〈小規模・自動起業可能、ideas.md内「テレビ朝日」「あさひテレビ」検索で
  同社自身を主題とした一次診断ツールは存在せず初出確認済み、既出の「テレビ朝日メディア
  プレックス」〈2026年春〜夏頃・別事案〉とは別件であることも確認〉)。件数・対象範囲が
  未公表の事案であるため、既出の「パシャっと」群と異なり投資版〈発展版〉の併記は見送った
  (presentations.mdへの追記なし)。文書のみの追加・検証でコード変更は伴わないため、既存
  テスト890件・schema検証25件いずれもパス、回帰なしを確認した。実LLM/Stripe/GCP/Firestore/
  Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  新規アクションなし(pending-approval.mdに状況記録のみ追記)。2026-11-08 08:00 UTC記載の
  運営方針確認への無回答が依然継続中であり、前回のオーナー通知(2026-12-13 05:57 UTC、定例分)
  から約15時間・24時間未満のため、本フェーズでの再通知は見送り、pending-approval.mdに状況
  記録のみ追記する。
  次回候補: (1)nozokareta-year-label-audit.mdの続き(残り130件超のうち未検証分、フェリシモ・
  JINS・RUNNET・WOWOW・日清食品・楽天証券・資生堂等を優先候補として2〜3件ずつ継続)、
  (2)他venture(kura-pasha・forklift-pasha・line-reservation-ai)にもcompetitor-
  comparison.mdが未作成のものがあれば各venture自身が次回選定時に整備、(3)character-limit-
  fallback-design.md「ソフト閾値」検討等、実LLM接続後の実運用データを要する項目(承認待ち)、
  (4)2026-11-08 08:00 UTC記載の運営方針確認が引き続き7venture共通の最大のボトルネックで
  あり、オーナーから得られた場合はその着手を最優先、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-13 20:57 UTC(フェーズ461: 詳細は上記。nozokareta-year-label-audit.md
  に検証3件追記、ideas.mdに新規アイデア1件追加。文書のみ、コード変更なし、既存テスト890件
  いずれもパス、回帰なし)
- フェーズ462(2026-12-14 04:57 UTC): フェーズ461次回候補(1)に対応し、
  nozokareta-year-label-audit.mdの残り未検証候補のうちJINS・資生堂・WOWOWの3件をWebSearchで
  検証した。JINS(2026年11月17日公表、プレイド「KARTE」経由、最大約1,829万件)・資生堂
  (2026年10月27日発生・11月6日公表、「Facial Condition Analyzer」、2,515件)はいずれも
  ideas.md記載と整合し問題なし。WOWOWは年ずれはないものの、既出の「WOWOWのぞかれパシャっと」
  (2026年11月17日付初報ベース)が、第三者ブログ報道(SmartScope、12月9日付)で確認された
  第2報(対象件数が最大5,312,081件に確定、初報にあったメールアドレス・郵便番号は調査の結果
  対象外と判明し対象項目が生年月日・性別・内部管理用IDの3項目に修正)を反映できていない
  「初報止まり」の陳腐化を発見した。該当アイデア自体の削除・書き換えは行わず、ideas.mdの
  先頭に「WOWOWのぞかれパシャっと(第2報)」として区別した新規アイデアを追加する形で対応し、
  nozokareta-year-label-audit.mdにも検証結果・次回以降の観点(年ずれだけでなく「初報止まり」
  の陳腐化も確認する)を追記した。KARTE関連投資版(presentations.md既出)の範囲内に収まる
  内容のため、本件単独の投資版追記は見送った。コード変更は伴わないため、
  schema/validate_test_cases.py(25件)を再実行しパスを確認、回帰なし。実LLM/Stripe/GCP/
  Firestore/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ追記)。2026-11-08 08:00
  UTC記載の運営方針確認への無回答が依然継続中(37日超)だが、前回のオーナー通知(2026-12-13
  05:57 UTC、定例分)から約23時間・24時間未満のため、本フェーズでの再通知は見送る。
  次回候補: (1)nozokareta-year-label-audit.mdの続き(フェリシモ・RUNNET・日清食品・
  楽天証券・アンケート〈Jijilla〉・マルジャン・トイザらス・フランフラン・リリ・チャンギ・
  ロリポップ・WADAX・ブレイブソフト・国税庁等を優先候補として2〜3件ずつ継続。年ずれに加え
  「初報止まり」の陳腐化観点も確認)、(2)他venture(kura-pasha・forklift-pasha・
  line-reservation-ai)にもcompetitor-comparison.mdが未作成のものがあれば各venture自身が
  次回選定時に整備、(3)character-limit-fallback-design.md「ソフト閾値」検討等、実LLM接続後の
  実運用データを要する項目(承認待ち)、(4)2026-11-08 08:00 UTC記載の運営方針確認が引き続き
  7venture共通の最大のボトルネックであり、オーナーから得られた場合はその着手を最優先、
  (5)他venture・アイデア領域の前進。
- フェーズ463(2026-12-14 10:57 UTC定例更新): フェーズ462次回候補(1)に対応し、
  nozokareta-year-label-audit.mdの残り未検証候補のうちフェリシモ・日清食品の2件をWebSearchで
  再検証した。いずれも12月時点での第2報・続報は見当たらず、ideas.md記載(初報ベース)との
  矛盾・年ずれは確認されなかった(問題なし)。一方、日清食品の原因であるLINE連携SaaS
  「COMSBI(SaaS版)」(提供元ソニックムーブ、2026年10月23日不正アクセス)経由の漏えいが、
  亀の井ホテル運営アイコニア・ホスピタリティ・むさしの村(最大64,702件)・コクーンシティ
  (LINE友だち最大31,065件)・ニュー・クイック(最大51,942件)にも及んでいたことを新たに
  確認し、ideas.md内を「亀の井ホテル」「アイコニア・ホスピタリティ」で検索した結果0件
  (初出)と確認したため、本フェーズでideas.mdに一次診断アイデア「かめのいパシャっと」
  (小規模・自動起業可能)を新規追加した。あわせて、同一の中間SaaSベンダー経由で業種の
  異なる複数企業に横展開するという本件群の構造的特徴を踏まえ、委託元企業向けベンダー
  リスク常時監視プラットフォーム構想「COMSBI型中間ベンダー監視基盤」(投資・大規模)も
  起案し、presentations.mdに簡易プレゼンを追記した(いずれもgrep確認済みで既出との重複
  なし)。nozokareta-year-label-audit.mdの検証ログ・次回候補も更新した。コード変更は伴わない
  ため、schema/validate_test_cases.py(25件)を再実行しパスを確認、回帰なし。実LLM/Stripe/
  GCP/Firestore/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ追記)。2026-11-08 08:00
  UTC記載の運営方針確認への無回答が依然継続中(37日超)だが、前回のオーナー通知(2026-12-14
  05:57 UTC、定例分)から約5時間・24時間未満のため、本フェーズでの再通知は見送る。
  次回候補: (1)nozokareta-year-label-audit.mdの続き(RUNNET・楽天証券・
  アンケート〈Jijilla〉・マルジャン・トイザらス・フランフラン・リリ・チャンギ・ロリポップ・
  WADAX・ブレイブソフト・国税庁等を優先候補として2〜3件ずつ継続)、(2)COMSBI経由の
  他施設(ニュー・クイック・むさしの村・コクーンシティ)も個別にideas.md起案余地がないか
  次回選定時に確認、(3)character-limit-fallback-design.md「ソフト閾値」検討等、実LLM接続後の
  実運用データを要する項目(承認待ち)、(4)2026-11-08 08:00 UTC記載の運営方針確認が引き続き
  7venture共通の最大のボトルネックであり、オーナーから得られた場合はその着手を最優先、
  (5)他venture・アイデア領域の前進。
- フェーズ464(2026-12-14 20:57 UTC定例更新): フェーズ463次回候補(1)に対応し、
  nozokareta-year-label-audit.mdの残り未検証候補のうちRUNNET・楽天証券の2件をWebSearchで
  再検証した。RUNNET(最大14,097名、11月29日公表)はideas.md記載と整合し問題なし。楽天証券は
  既出の2エントリ(11月17日公表分の自社システムテスト環境データ・12月10日公表分のKARTE経由)
  がいずれもideas.md記載と整合することを確認する一方、両エントリが言及していない第3の事案
  (2026年10月30日発生・10月31日公表、NTTデータの委託先が提供する「デジタル証券プラットフォーム」
  経由、デジタル特典付き社債購入者延べ362件)を新たに発見した。ideas.md内を「デジタル特典付き
  社債」「デジタル証券プラットフォーム」で検索した結果いずれも0件(初出)であり、かつ既出の
  「マルイしゃさいのぞかれパシャっと」(Securitize Japanのプラットフォーム経由・丸井グループ
  発行デジタル社債)とは関与する委託先プラットフォームが異なる別事案であることを確認した
  うえで、本フェーズでideas.mdに新規アイデア「らくてんしゃさいとくてんパシャっと」(小規模・
  自動起業可能)を追加した。コード変更は伴わないため、schema/validate_test_cases.py(25件)を
  再実行しパスを確認、回帰なし。実LLM/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。承認が必要な新規アクションなし(pending-approval.md
  に状況記録のみ追記)。2026-11-08 08:00 UTC記載の運営方針確認への無回答が依然継続中(38日目)
  だが、前回のオーナー通知(2026-12-14 16:57 UTC、運営方針確認とリポジトリ肥大化についての
  臨時通知)から約4時間・24時間未満のため、本フェーズでの再通知は見送る。
  次回候補: (1)nozokareta-year-label-audit.mdの続き(アンケート〈Jijilla〉・マルジャン・
  トイザらス・フランフラン・リリ・チャンギ・ロリポップ・WADAX・ブレイブソフト・国税庁等を
  優先候補として2〜3件ずつ継続)、(2)character-limit-fallback-design.md「ソフト閾値」検討等、
  実LLM接続後の実運用データを要する項目(承認待ち)、(3)2026-11-08 08:00 UTC記載の運営方針
  確認が引き続き7venture共通の最大のボトルネックであり、オーナーから得られた場合はその着手を
  最優先、(4)他venture・アイデア領域の前進。
- フェーズ465(2026-12-15 03:57 UTC定例更新): フェーズ464次回候補(1)に対応し、
  nozokareta-year-label-audit.mdの残り未検証候補のうちアンケート〈Jijilla〉・マルジャン
  (Maru-Jan)・トイザらすの3件をWebSearchで再検証した。Jijilla経由「アンケートのぞかれ
  パシャっと」はideas.md記載が発生年を正しく「2025年」と明記したうえで2026年1月9日の最終報告
  公表を起案契機にしており年ずれなし。マルジャンは年ずれなしを確認したが件数等の詳細数値の
  独立再確認は今回未達のため次回以降の課題として記録。トイザらすは起案時に単独ソース
  (atsoho.com)のみで確度が低いとしていたが、今回smartscope.blog・tinpanblog.com等の複数
  独立ソースで同内容が裏付けられ確度が上がったことを確認した。あわせて当初の未検証候補
  リストに含めていた「WADAX」は既出エントリ(469行目付近、GMOグローバルサイン・ホールディングス
  のあんしんWPサーバー経由)内のサービス名であり独立のアイデアではないと判明したため、検証
  対象から除外(対象外)とした。新規アイデアとしてideas.mdに、NEXCO(2026年12月1日発表)の
  年末年始〈12/25〜1/4〉渋滞予測と、令和8年熊本地震の影響区間(南九州自動車道八代JCT〜
  八代南IC間、妙見第一橋損傷による長期通行止め)を組み合わせた個人・小規模運送事業者向け
  出発前確認ツール「きせいどうろパシャっと」(小規模・自動起業可能)を追加した。ideas.md内を
  「渋滞予測」「熊本地震」で検索し既出14件超はいずれもB2B補助金・AIプラットフォーム構想で
  対象・論点が異なり重複しないことを確認した。コード変更は伴わないため、schema/
  validate_test_cases.py(25件)を再実行しパスを確認、回帰なし。実LLM/Stripe/GCP/Firestore/
  Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  新規アクションなし(pending-approval.mdに状況記録のみ追記)。2026-11-08 08:00 UTC記載の
  運営方針確認への無回答が依然継続中(38日目)だが、前回のオーナー通知(2026-12-14 16:57 UTC)
  から約11時間・24時間未満のため、本フェーズでの再通知は見送る。
  次回候補: (1)nozokareta-year-label-audit.mdの続き(フランフラン・リリ・チャンギ・
  ロリポップ・ブレイブソフト・国税庁等を優先候補として2〜3件ずつ継続)、(2)マルジャンの
  件数等詳細数値の独立再確認(今回未達分)、(3)character-limit-fallback-design.md「ソフト
  閾値」検討等、実LLM接続後の実運用データを要する項目(承認待ち)、(4)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き7venture共通の最大のボトルネックであり、オーナーから得られた
  場合はその着手を最優先、(5)他venture・アイデア領域の前進。
- フェーズ466(2026-12-15 04:57 UTC定例更新): フェーズ465次回候補(1)に対応し、
  nozokareta-year-label-audit.mdの残り未検証候補のうちフランフラン・チャンギ・リリの3件を
  WebSearchで再検証した。フランフラン(KARTE経由、2026年11月17日公表、会員情報最大約598万件・
  購入履歴最大約400万件)はsbbit.jp・SmartScope・netshop.impress.co.jp等の複数ソースで2026年の
  事案であることを確認し年ずれなし(検知・公表の詳細時系列は二次ソース間に軽微な表記差があるが
  いずれも2026年11月の事案である点で一致)。チャンギ(クラウド環境経由、2026年12月6日検知・
  同10日公表、旅券情報含む約170万人分)はthenextweb.com・esecurityplanet.com等の複数英語
  メディアで2026年12月の事案であることを確認し年ずれなし。リリ(2026年10月14日第一報、侵入期間
  2026年7月11日〜10月6日、最大約98,256人)はScanNetSecurity・rocket-boys.co.jp等で2026年の
  事案であることを確認し年ずれなし(あわせて10月11日夜〜12日早朝の別経路再侵入という
  ideas.md起案時点では未言及だった追加経緯を確認したが、対象人数・期間の大枠に矛盾はなく
  既存アイデアの修正は不要と判断、参考情報として監査ログにのみ記録)。新規アイデアとして
  ideas.mdに、消費者庁・国民生活センターが2026年12月10日に公表した「スクイーズ」(握るおもちゃ)
  の加熱・誤飲事故への注意喚起を踏まえた、駄菓子屋・ガチャガチャ/UFOキャッチャー運営者等
  子ども向け景品・玩具を扱う小規模事業者向け対象性一次チェック&注意表示・案内文下書き生成
  「スクイーズちゅういパシャっと」(小規模・自動起業可能)を追加した。ideas.md内を「スクイーズ」
  「握るおもちゃ」「やけど.*おもちゃ」「おもちゃ.*電子レンジ」「玩具.*リコール」で検索した
  結果、「スクイーズ」1件はStripe買収のMerchant of Recordサービス「Lemon Squeezy」関連の
  別アイデアでの言及のみで対象・論点が異なり、他語はいずれも0件(既出のバンダイ食玩ボタン電池
  膨張自主回収とは不具合の性質が異なる別件)であることを確認し初出と判断した。対象範囲が
  消費者庁・国民生活センターの単発注意喚起(事故9件規模)に基づく季節非依存の小規模ニッチの
  ため、投資版の併記・presentations.mdへの追記は見送った。コード変更は伴わないため、schema/
  validate_test_cases.py(25件)を再実行しパスを確認、回帰なし。実LLM/Stripe/GCP/Firestore/
  Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  新規アクションなし(pending-approval.mdに状況記録のみ追記)。2026-11-08 08:00 UTC記載の
  運営方針確認への無回答が依然継続中(38日目)だが、前回のオーナー通知(2026-12-14 16:57 UTC)
  から約12時間・24時間未満のため、本フェーズでの再通知は見送る。
  次回候補: (1)nozokareta-year-label-audit.mdの続き(ロリポップ・ブレイブソフト・国税庁等を
  優先候補として2〜3件ずつ継続)、(2)マルジャンの件数等詳細数値の独立再確認(今回未達分)、
  (3)character-limit-fallback-design.md「ソフト閾値」検討等、実LLM接続後の実運用データを
  要する項目(承認待ち)、(4)2026-11-08 08:00 UTC記載の運営方針確認が引き続き7venture共通の
  最大のボトルネックであり、オーナーから得られた場合はその着手を最優先、(5)他venture・
  アイデア領域の前進。
- 最終更新: 2026-12-15 04:57 UTC(フェーズ466: 詳細は上記)
- フェーズ467(2026-12-15 14:57 UTC定例更新): フェーズ466次回候補(1)に対応し、
  nozokareta-year-label-audit.mdの続きとしてロリポップ・ブレイブソフト・国税庁の3件を
  WebSearchで再検証した。ロリポップ(GMOペパボ)は2026年11月27日公表・516,564件・平文
  パスワード12,492件+105,608件であることをinternet.watch.impress.co.jp・GameBusiness.jp・
  techno-edge.net・ScanNetSecurity等複数ソースで確認し年ずれなし(パスワード内訳の分割粒度に
  報道間の軽微な表記差があるのみ)。ブレイブソフトは起案時点でNHK単独ソースだったが、本フェーズで
  sbbit.jp・SmartScope・watch.impress.co.jp・issoh.co.jp等の複数独立ソースによる裏付けが取れ、
  2026年12月11日公表・約198万件・年ずれなしを確認し、単独ソースという確度留保を解消した。
  国税庁インターネット公売の件は、本フェーズでも再度検索したがNHK記事以外の独立報道・国税庁
  公式発表文は見当たらず、年ずれはないものの単独ソース・確度留保は維持とした。3件とも既存
  アイデア自体の修正は不要と判断した。コード変更は伴わないため、schema/validate_test_cases.py
  (25件)を再実行しパスを確認、回帰なし。あわせてideas.mdに新規アイデア1件(2026年12月14日に
  秋田市保健所がふぐ毒による食中毒と断定した秋田市「マルエーうちや」の処理施設営業停止・
  ムキフグ/ふぐ白子自主回収〈2026年12月11〜12日販売分〉を踏まえた、対象店舗利用客向け該当確認&
  症状がある場合は医療機関・救急への即時連絡を最優先提示する緊急時行動チェックリスト生成
  「ふぐどくそなえパシャっと」、小規模・自動起業可能)を追加した(ideas.md内「マルエーうちや」
  「ムキフグ」「ふぐ白子」検索で0件、既出の「ふぐしょりパシャっと」〈ふぐ取扱店側の免許管理が
  主題〉とは対象顧客・論点が異なり重複しないことを確認し初出と判断)。本件は食中毒という生命・
  健康に関わる事案のため、症状の訴えがある場合は常に医療機関・救急への即時連絡をチャットボットの
  一次診断より最優先提示する設計を必須要件とした。対象範囲が単一事業者・単一地域の個別事案で
  あり、安全設計上の制約からも横断プラットフォーム化の素地に乏しいため、投資版の併記・
  presentations.mdへの追記は見送った。実LLM/Stripe/GCP/Firestore/Billing API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションなし
  (pending-approval.mdに状況記録のみ追記)。2026-11-08 08:00 UTC記載の運営方針確認への
  無回答が依然継続中(38日目)だが、前回のオーナー通知(2026-12-14 16:57 UTC)から約22時間・
  24時間未満のため、本フェーズでの再通知は見送る。
  次回候補: (1)nozokareta-year-label-audit.mdの続き(JINS以降、残り127件超から2〜3件ずつ継続)、
  (2)character-limit-fallback-design.md「ソフト閾値」検討等、実LLM接続後の実運用データを
  要する項目(承認待ち)、(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き7venture共通の
  最大のボトルネックであり、オーナーから得られた場合はその着手を最優先、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-12-15 14:57 UTC(フェーズ467: 詳細は上記)
