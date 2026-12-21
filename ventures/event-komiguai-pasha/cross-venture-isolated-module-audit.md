# 他venture横断「孤立モジュール」監査(フェーズ189次回候補(2)の実施記録)

フェーズ189(2026-12-13)で、本venture(event-komiguai-pasha)の`inquiry_response_drafting`
配線調査中に「判定・整形ロジックは実装済みだが実際の配線先(呼び出し元)が存在しない孤立
モジュール」というパターンを発見したことを受け、同種のパターンが他6venture(aircon-pasha・
course-set-pasha・forklift-pasha・kura-pasha・line-reservation-ai・oshien-pasha)にも
存在しないか横断確認する調査。1回のフェーズで全6venture・全モジュールを調査するのは
過大なため、複数フェーズに分けて進める(本ファイルは監査の進捗記録。各ventureの修正自体は
そのventureが次に選定されたフェーズで行う)。

## 調査方法

各ventureの`prototype/`配下で、本体コード(`test_*.py`を除く)に定義された関数・クラスが、
テストファイル以外のどの本体コードからも呼び出されていない(=実行時の配線先が存在しない)
ケースを`grep`で抽出する簡易監査。設計ドキュメント(design.md等)で「次回以降に配線」と
明記済みの既知ギャップは対象外とし、設計上は配線済みの前提であるにもかかわらず実際には
呼ばれていないものを優先して記録する。

## フェーズ続き464時点の調査範囲・結果(6/6venture完了)

### oshien-pasha(調査済み)

- `prototype/itinerary_draft_postprocessor.py`の`apply_venue_match_postprocessing()`:
  `test_itinerary_draft_postprocessor.py`からのみ呼び出されており、
  `generation_request_handler.py`等の本体コードからは一切呼び出されていないことを確認した。
  会場マスタとの突合・競合検出ロジックが実装済みであるにもかかわらず、生成リクエスト処理の
  実行経路に配線されていない状態(event-komiguai-pashaの`summarize_generated_output()`が
  フェーズ192まで未配線だったのと同型のパターン)。
- `prototype/post_generation_checks.py`の`run_all_checks()`(内部で`check_no_emoji_anywhere()`・
  `check_no_heading_brackets_anywhere()`を呼び出す、生成結果の絵文字・見出し記号混入チェック):
  `post_generation_checks.py`自身以外から呼び出されておらず、`generation_request_handler.py`に
  一切importされていない。他venture(例: course-set-pashaの類似チェック関数、INDEX.md記載の
  cross-venture parity言及あり)では生成直後にこの種のポストチェックが配線されている可能性が
  高く、oshien-pashaのみ配線漏れである疑いがある(他venture側の配線状況は本フェーズでは未確認、
  次回以降の調査対象)。
- 上記2件はいずれもoshien-pasha自身のコード変更は行わず、発見・記録のみに留めた(本venture
  〈event-komiguai-pasha〉の選定フェーズでは他ventureのコードを変更しない方針のため)。
  実際の配線修正はoshien-pashaが次に選定されたフェーズで対応する前提とする。

### aircon-pasha(調査済み、フェーズ194)

- `prototype/`配下31ファイル(test_*.pyを除く)の全`def`定義(トップレベル関数)を対象に、
  「同一ファイル内も含め、本体コード側のどこからも呼び出されていない(=テストファイル
  からのみ呼び出されている)」ものを`grep`で機械的に抽出した(oshien-pasha調査時より精度を
  上げ、定義ファイル自身を比較対象から除外しない方式に修正。単純な「定義ファイル以外からの
  呼び出し件数」で判定すると、同一ファイル内の別関数〈エントリポイント等〉から呼ばれている
  正当なケースまで大量に誤検出することが判明したため)。
- 結果、本体コード側から一切呼ばれていないのは`deletion_candidate_final_confirmation.py`の
  `render_unreachable_deletion_candidates_report()`の1件のみだった。ただし
  `deletion-candidate-unreachable-owner-review-design.md`(フェーズ311)を確認した結果、
  本関数は自動削除・自動送信のパイプラインには意図的に配線せず、オーナーが対話セッション内で
  手動参照する読み取り専用レポートとして設計されたものであることが明記されており、
  oshien-pashaの2件(`apply_venue_match_postprocessing`・`run_all_checks`、設計上は配線
  必須だが実装時に配線漏れしていたパターン)とは異なり、「意図的に自動パイプラインへ配線
  しない設計」であって配線漏れのバグではないと判断した(修正不要)。
- あわせて、oshien-pashaフェーズ193で「他ventureでは配線されている可能性が高い」と留保して
  いた`post_generation_checks.run_all_checks()`について、aircon-pashaでは
  `cloud_function_webhook.py`の`process_message_event()`等から`errors += run_all_checks(
  instance)`の形で実際に配線されていることを確認した(`grep`で該当行を確認済み)。これにより、
  oshien-pashaのみが`run_all_checks()`の配線漏れを起こしており、他venture(少なくとも
  aircon-pasha)では正しく配線済みであるという当初の推測が裏付けられた。

### kura-pasha(調査済み、フェーズ続き382。本venture自身の選定フェーズで実施)

- aircon-pasha調査時と同じ手法(prototype/配下30ファイルのtest_*.py以外のトップレベル
  関数定義のうち、同一ファイル内を含む本体コード側のどこからも呼び出されていないものを
  機械抽出)で4件を検出。`deliver_enqueued_kura_message_task`・`receive_stripe_webhook`は
  Cloud Functions/Cloud Tasksのエントリポイント(GCPランタイムから外部的に呼び出される
  設計)であり配線漏れではない。`render_unreachable_deletion_candidates_report`は
  deletion-candidate-final-confirmation-design.md 7節に「実際の削除実行バッチ自体は
  本設計のスコープ外(オーナーが対話セッションで個別に判断する運用)」と明記されており、
  aircon-pashaの同種関数と同型の意図的な未配線(修正不要)。
- `post_generation_checks.run_all_checks()`は本体コードのどこからも呼ばれていない正真の
  配線漏れだった(oshien-pashaの`run_all_checks()`と同型のバグ)。原因は
  `cloud_function_webhook.validate_llm_output()`のdocstringに「後処理ヒューリスティック
  〈post_generation_checks相当〉は本ventureに存在しないため対象外」という誤った記載が
  残っていたこと(post_generation_checks.py自体は本venture作成当初から存在)。kura-pasha
  自身が選定されたフェーズでの発見だったため、他venture発見分(oshien-pashaの2件)とは
  異なり本フェーズで直接是正した(`validate_llm_output()`に
  `errors += run_all_checks(instance)`を追加、docstring是正、新規テスト2件追加、
  既存テスト379件+新規2件=381件・schema検証32件いずれもパス・回帰なし。詳細は
  kura-pasha/README.mdフェーズ続き382参照)。

### course-set-pasha(調査済み、本フェーズ)

- oshien-pasha・kura-pasha調査時と同じ手法(`prototype/`配下64ファイル中test_*.py以外の
  トップレベル関数定義のうち、同一ファイル内を含む本体コード側のどこからも呼び出されて
  いないものを機械抽出)で、全152個の定義済みトップレベル関数のうち4件を検出した。
- `deletion_candidate_final_confirmation.py`の`render_unreachable_deletion_candidates_report()`:
  aircon-pasha・kura-pashaで既に確認済みの同型パターンで、
  deletion-candidate-final-confirmation-design.md 7節に「実際の削除実行バッチ自体は本設計の
  スコープ外(オーナーが対話セッションで個別に判断する運用)」と明記されている意図的な
  未配線であることを確認した(修正不要)。
- `liff_usage_status.py`の`get_current_usage_status()`・`format_usage_status_line()`、
  `liff_plan_card_action.py`の`resolve_plan_card_action()`:
  いずれもliff-plan-selection-ui-wireframe.mdが参照するLIFF画面(「現在のご利用状況」欄・
  プランカードのボタン遷移先)の表示ロジックを実LIFF SDK接続なしで検証可能にしたもので、
  各モジュール自身のdocstringに「実LIFF SDK接続・実Firestore接続はいずれもオーナー承認後の
  課題として引き続き未着手」(liff_usage_status.py)と明記されている。oshien-pashaの
  `apply_venue_match_postprocessing()`型の「配線漏れが疑われるケース」とは異なり、他の
  Cloud Functions HTTPエントリポイント(`cloud_function_webhook.py`等)側にもこの3関数を
  呼び出す設計が一切存在しないことを確認した。これは「配線先であるLIFSフロントエンド
  自体がまだ存在しない(=実LIFF接続着手前)」ことによる未配線であり、oshien-pashaのケース
  (バックエンド内で配線されるはずが漏れていた)とは性質が異なる。次回course-set-pashaが
  選定されたフェーズで、LIFF用HTTPエントリポイント設計(`liff-status-http-entry-point-
  design.md`相当)が未着手である旨をINDEX.mdの「既知の運営課題」に追記するかどうかを
  検討する(いずれにせよ実LIFF SDK接続自体はオーナー承認待ちのため、設計の追記のみ)。

### forklift-pasha(調査済み、フェーズ195)

- oshien-pasha・aircon-pasha・kura-pasha・course-set-pasha調査時と同じ手法
  (`prototype/`配下、`run_all_tests.py`を除く本体コード25ファイルのトップレベル関数定義
  115個のうち、同一ファイル内を含む本体コード側のどこからも呼び出されていないものを機械
  抽出)で5件を検出した。
- `deletion_candidate.py`の`render_unreachable_deletion_candidates_report()`・
  `render_deletion_candidate_final_confirmation_message()`:
  前者はaircon-pasha・kura-pasha・course-set-pashaで既に確認済みの同型パターン
  (`deletion-candidate-query-consolidation-decision.md`で「実際の削除実行バッチ自体は
  オーナーが対話セッションで個別判断する運用」と明記された意図的未配線)。後者は
  `send_deletion_candidate_final_confirmations()`が送信文面を別途その場で構築しており
  本関数自体を呼び出していないことを確認したが、deletion-candidate-design.mdに本関数の
  用途についての明記はなく、他venture調査時には見られなかった新しいパターン(用途不明の
  未配線関数)のため「修正不要」と断定せず、forklift-pashaが次に選定されたフェーズでの
  要確認事項として残す。
- `due_date_logic.py`の`should_remind()`(・`compute_next_due_date()`):
  `payment_failure_reminder_scheduler.py`の`is_payment_failure_reminder_due()`は別venture
  概念(支払い失敗リマインド)であり無関係。`should_remind()`自体は`test_due_date_logic.py`・
  `test_due_date_integration.py`・`test_should_remind_integration.py`という3本のテスト
  ファイルから手厚く検証されているが本体コードからは一切呼ばれていない。
  `form_submission_flow.py`はLLM生成結果の`record.get("reminder_notice")`を読み取って
  応答に連結するのみで、`reminder_notice`を`should_remind()`・`compute_next_due_date()`から
  動的に算出する配線は存在しない。`due_date_logic.py`自身の冒頭docstring(フェーズ26)に
  「本モジュールはLLM生成後の機械的な期限算出・検証に使う想定(実LLM接続はAPIキー取得が
  オーナー承認待ちという位置づけ)」と明記されており、実LLM接続自体がオーナー承認待ちで
  未着手のため、それに連動する`reminder_notice`算出配線も未着手のまま残置されている
  (バグというより承認待ちに付随する未着手)と考えられる。
- `plan_selection_highlight.py`の`apply_current_plan_highlight()`:
  plan-selection-current-plan-highlight-design.mdを確認した結果、プラン選択画面
  (`web-form-mockup/plan-selection.html`相当)で現在契約中のプランを視覚的にハイライト
  表示するための関数だが、HTML生成経路(`form_submission_flow.py`の
  `render_monthly_or_annual_form_for_get()`等)側にこの関数を呼び出す設計が一切存在しない
  ことを確認した。設計文書自体はhtml文字列を受け取り加工する関数として独立実装する方針を
  明記しているのみで、呼び出し元の配線は未記載(course-set-pashaのLIFF関連3件と同種の
  「配線先となるフロントエンド生成経路側の実装自体が本フェーズ以降の課題」というパターン)。
- `access_token_store.py`の`issue_initial_access_token()`(**新しいパターン、重要**):
  onboarding-guide.md(フェーズ225)を確認した結果、本venture唯一の導入起点である
  「1. 初回登録(メールアドレス入力)」ステップは「サーバー側で`fleet_operator/{internal_id}`
  を新規作成し、推測不能なランダム文字列を`accessToken`として発行する」と明記されており、
  これはまさに`issue_initial_access_token()`が担う処理そのものである。しかし本venture内に
  `access-url-reissue-http-entry-point-design.md`(再発行用)・
  `checkout-session-cloud-function-entry-point-design.md`(決済用)・
  `stripe-webhook-entry-point-design.md`(Webhook用)に相当する「初回登録用」のHTTP
  エントリポイント設計文書・実装ファイルが存在しない。つまり、本venture唯一の新規事業者
  獲得経路(オンボーディング手順1)自体にHTTPエントリポイントが未実装であり、
  `issue_initial_access_token()`は実装済みだが呼び出される入口が本venture全体に存在しない
  状態になっている。これは、course-set-pashaのLIFF3件・本venture自身の
  `apply_current_plan_highlight()`(フロントエンド側が未着手)とも、oshien-pashaの2件
  (バックエンド内配線漏れ)とも異なる、「オンボーディングの入口そのものが未実装」という
  より上位の構造的ギャップである。実際のメール送信・Firestore接続自体はオーナー承認待ちの
  実運用課題だが、HTTPエントリポイント設計文書の作成・InMemoryスタブでの実装・テスト追加
  自体はオーナー承認を要しない設計作業であり、他venture同様の「InMemoryスタブ先行実装」の
  方針に沿って本来先行着手できたはずの作業が漏れていたと考えられる。

### line-reservation-ai(調査済み、フェーズ続き464。本ファイルの属するevent-komiguai-pasha
ではなくline-reservation-ai自身が選定されたフェーズで実施)

- 他6venture調査時と同じ手法(`prototype/`配下、`test_*.py`を除く本体コード39ファイルの
  トップレベル関数・メソッド定義のうち、同一ファイル内を含む本体コード側のどこからも
  呼び出されていないものを機械抽出)を行った。抽出結果には多数のgetter/setter(各種
  Firestoreアダプタ・Protocol実装)が含まれたが、大半はコンストラクタ注入された別の
  インスタンス経由(`self.xxx_store.get_plan(...)`等)で正しく呼ばれており、本手法では
  呼び出し元のインスタンス変数名に関わらず関数名の一致のみで判定しているため、以下の
  2系統に絞って個別確認した。
- `store_deletion_execution.py`の`render_deletion_execution_review_report()`・
  `is_fully_deleted`(プロパティ)、`store_deletion_candidate.py`の
  `render_unreachable_store_deletion_candidates_report()`:
  store-deletion-execution-design.md冒頭のモジュールdocstringに「本モジュールはいかなる
  スケジューラ・Cloud Functionsからも呼び出されない(そのための`main(request)`配線を
  意図的に用意しない)。削除実行は本リポジトリとの対話セッションでオーナーが`store_id`を
  指定して直接関数を呼ぶ想定」と明記されており、aircon-pasha・kura-pashaで既に確認済みの
  「対話セッション内で手動参照する設計」と同型の意図的未配線であることを確認した(修正
  不要)。これにより、フェーズ193引き継ぎ事項「残るcourse-set-pasha・forklift-pasha・
  line-reservation-aiの同種レポート関数についても確認する」のうちline-reservation-ai分を
  解消した(course-set-pasha・forklift-pashaの同種関数は本フェーズでは未確認のまま残る)。
- `store_profile_store.py`の`set_store_faq_info()`/`get_store_faq_info()`と
  `store_settings_save_flow.py`の`set_faq_info()`/`get_faq_info()`(**新しいパターン、
  他venture未発見の実バグ**):
  `conversation-event-processor-assembly-design.md`どおり、customer向けFAQ応答ロジック
  (`cloud_function_process_event.py`のFAQ応答処理)は`conversation_event_processor_
  assembly.py`経由で`store.get_store_faq_info(store_id)`を読み取る設計であり、Firestore
  アダプタ側の`set_store_faq_info()`も実装済みである。一方、store-settings-save-flow-
  design.md 7節(オーナー設定フォームからの店舗FAQ情報入力)は、これとは別の
  `store_settings_save_flow.py`内`_faq_info`辞書への書き込み(`set_faq_info()`)として
  独立に実装されており、`handle_store_settings_submission()`が呼ぶのはこちらのみ。
  `grep`で確認した結果、本体コードのどこからも`set_store_faq_info()`は一切呼び出されて
  いない(Protocol宣言・InMemory実装・Firestoreアダプタ実装の3箇所の定義のみで、呼び出し
  箇所が0件)。すなわち、オーナーが設定フォームでFAQ情報(住所・駐輪場有無・支払い方法)を
  入力しても`_faq_info`側にのみ保存され、customer向けFAQ応答が実際に参照する
  `_store_faq_info`側には一切反映されない。これは他venture・他フェーズで確認してきた
  「意図的な未配線(design docに明記された先送り)」とは性質が異なり、設計書(7.2節)は
  「`stores/{storeId}`ドキュメントの...`faqInfo`へ書き込む」としている一方、実際にFAQ応答
  ロジックが読むのは別名の`storeFaqInfo`フィールドであるという、2つの機能が互いを知らずに
  独立進化した結果と考えられる「本物の配線バグ」である。さらに、両者のデータ形状も
  一致していない(設定フォーム側は`{"address": str, "parking": str, "paymentMethods":
  list}`、FAQ応答側は`parking`がdict〈`capacity`キー保持〉を期待し、キーも`payment_
  methods`とsnake_caseであるなど)。加えて、FAQ応答側は`hours`・`menu`トピックも
  参照するが設定フォーム側はこの2項目を収集する入力欄自体を持たない(engine.py 2104行目
  コメントに「store_faq_infoに'hours'キーを設定しない設計」と記載があるのみで、設定
  フォーム側との関係は未整理)。本フェーズではコード変更・設計変更は行わず、発見・記録に
  留めた(本venture自身の選定フェーズではあるが、正しい統合後の形状設計〈どちらのdesign
  docを正とするか、キー名・parking構造の統一〉を決めずに見切り発車で直すと再度ズレを
  生みかねないため)。line-reservation-aiが次に選定されたフェーズでの最優先候補とする。

**[対応済み・2026-12-15 12:57 UTC、line-reservation-aiフェーズ続き465]** 上記の
`store_faq_info`系配線バグはline-reservation-ai自身が次に選定されたフェーズで対応済み。
`normalize_store_faq_info()`を新設して`handle_store_settings_submission()`→
`set_store_faq_info()`の配線を是正し、あわせて駐車場「なし」登録時に未登録扱いの保留文言に
倒れていた副次バグも`format_faq_parking_unavailable_message()`新設により是正した(新規テスト
11件追加、既存1144件+新規11件=1155件・schema検証28件いずれもパス、回帰なし。詳細は
ventures/line-reservation-ai/README.md「2026-12-15 12:57 UTC追記(フェーズ続き465)」参照)。
本件は本監査が発見した「意図的な未配線とは性質が異なる本物の配線バグ」の初検出事例であり、
対応も完了したため本venture分としてはクローズ扱いとする。

## 次回フェーズへの引き継ぎ

- 本監査は6venture全てで最低1巡完了した(本ファイル自体の対象であるevent-komiguai-pasha
  自身は、フェーズ189時点の発見元であるため対象外のまま)。以後は各venture個別のREADME/
  INDEXで継続管理し、本ファイルへの追記は新しいパターンの孤立モジュールを発見した場合のみ
  とする。
- [対応済み・2026-12-15 12:57 UTC] line-reservation-aiの`store_faq_info`系配線バグは
  同venture自身のフェーズ続き465で対応済み(詳細は上記「[対応済み]」注記参照)。
- [対応済み・2026-12-15 17:57 UTC、forklift-pashaフェーズ318] 上記(1)`issue_initial_
  access_token()`を配線する「初回登録(メールアドレス入力)」用HTTPエントリポイントは
  forklift-pasha自身が次に選定されたフェーズで対応済み。initial-registration-http-
  entry-point-design.md・prototype/initial_registration_handler.py・test_initial_
  registration_handler.py(新規テスト21件)を新設し、本venture唯一の新規事業者獲得経路に
  入口が存在しなかった構造的ギャップを解消した(既存テスト29ファイル・schema検証11件
  いずれもパス、回帰なし。詳細はventures/forklift-pasha/README.md「2026-12-15 17:57 UTC
  追記(フェーズ318)」参照)。本件は本監査が発見した「オンボーディングの入口そのものが
  未実装」という構造的ギャップの初検出・初対応事例であり、対応も完了したため本venture分
  としてはクローズ扱いとする。
  `should_remind()`・`compute_next_due_date()`は実LLM接続(オーナー承認待ち)に連動する
  未着手のため、残る優先度は引き続き低いまま残る。
- [対応済み・2026-12-15 22:57 UTC、forklift-pashaフェーズ319] 残っていた(2)
  `render_deletion_candidate_final_confirmation_message()`の用途確認、(3)
  `apply_current_plan_highlight()`の配線判断、いずれもforklift-pasha自身が次に選定された
  フェーズで対応済み。(2)は実際に本物の配線漏れ(`EmailSenderProtocol.send()`が文面を
  受け取る引数自体を持たず、aircon-pashaのLINE push経路と非対称だった)と判明したため
  `send(internal_id, email, message)`へシグネチャ変更し`send_deletion_candidate_final_
  confirmations()`から文面を渡すよう修正した。(3)は`plan_selection_highlight.py`の
  モジュールdocstring自体に「Webフォームバックエンドのルーティング未確定のため未実装」と
  既に明示されていることを確認し、意図的な先送りとして追加対応不要と判断した。既存テスト
  29ファイル・schema検証11件いずれもパス、回帰なし(詳細はventures/forklift-pasha/
  deletion-candidate-design.md「8. 文面が実送信経路に渡っていなかった配線漏れの修正
  (フェーズ319)」参照)。これにより本監査が残していたforklift-pasha分の未対応事項は
  全てクローズした。
- [対応済み・フェーズ456] course-set-pashaが次に選定されたフェーズで、LIFF用HTTP
  エントリポイントが未設計である旨の記録をINDEX.mdの「既知の運営課題」に追記するか検討する
  (上記course-set-pasha調査結果参照)→ course-set-pasha/INDEX.mdの「既知の運営課題」に
  追記済み(course-set-pasha/README.mdフェーズ456参照)。
- oshien-pashaが次に選定されたフェーズで、上記2件(`apply_venue_match_postprocessing`・
  `run_all_checks`)の配線修正(または意図的に配線しない設計判断であればその理由の明記)を
  検討する。
- aircon-pashaで発見した`render_unreachable_deletion_candidates_report()`は意図的な
  未配線(設計通り)のため、aircon-pasha側での追加対応は不要。kura-pasha・
  line-reservation-aiの同種関数も同じ「対話セッション内で手動参照する設計」であることを
  確認済み(上記kura-pasha・line-reservation-ai調査結果参照)。残るcourse-set-pasha・
  forklift-pashaの同種レポート関数(存在する場合)についても、それぞれの次回選定フェーズで
  あわせて確認する。
- [対応済み・フェーズ198] event-komiguai-pasha自身のprototype/配下には本監査を一度も
  適用していなかったため、本venture自身が次に選定されたフェーズ198で初適用した。
  `customer_email_matching.py`(customer-email-normalization-design.md、フェーズ56)が
  実装以来どの書き込み/読み出し経路からも呼ばれていない孤立モジュールと判明。原因は
  admin-search-ui-necessity-design.md(フェーズ57、同モジュール実装の直後)がオーナー側の
  二段階照合をGCPコンソールの生の等価フィルタによる手動操作に確定したため、フェーズ56の
  正規化ロジックを適用する呼び出し元が存在しなくなっていたこと。他venture監査で見つかった
  配線バグ(line-reservation-aiの`store_faq_info`等)と同種の「判定ロジックは実装済みだが
  配線先がない」ギャップのため、Firestore書き込み経路2箇所(`stripe_webhook.handle_
  checkout_session_completed()`・`inquiry_form_intake.build_inquiry_document()`)に
  正規化を配線して是正した(詳細はevent-komiguai-pasha/README.mdフェーズ198参照)。本監査
  手法(自モジュールのgrep横断チェック)を残る未適用venture(次回候補参照)にも展開できないか
  検討する。
- [再確認・フェーズ200] 本venture(event-komiguai-pasha)が7venture中最も更新が止まって
  いたため再度選定され、フェーズ198で是正した書き込み経路に新たな孤立モジュールが
  発生していないか、prototype/配下全ファイルの関数定義に対して同監査(grepによる
  参照元横断チェック)を再実行した。トップレベルの`def`で「どのファイルからも一切
  参照されない」ものは0件(フェーズ198是正以降の回帰なし)。一方、「テストファイル自身
  以外から参照されない」関数として`customer_email_matching.py`の`customer_emails_match()`
  (bool比較関数)が今回も検出されたが、これはフェーズ198で配線した`normalize_customer_
  email()`(正規化関数、別関数)とは別物であり、admin-search-ui-necessity-design.md
  (フェーズ57)で確定済みの「二段階照合の2段目はオーナーがGCPコンソールの生の等価フィルタで
  手動実施し、プログラムによる比較関数は呼び出さない」という設計方針どおりの意図的な
  未配線であることをstripe_webhook.py:348〜355行目のコメントで再確認した。したがって
  追加の配線修正は不要と判断した。`get_X_runtime_dependencies()`系・`verify_stripe_
  signature()`等、同様に検出された残りの項目はいずれもクラウド関数エントリポイント自身の
  同一ファイル内デフォルト引数・内部呼び出しであり、誤検知(監査スクリプトが同一ファイル内
  参照を除外してしまう仕様上の限界)と判断した。既存テスト247件・schema検証22件を再実行し
  いずれもパス(回帰なし)。コード変更は伴わない。
- [再確認・フェーズ216] 本venture(event-komiguai-pasha)が7venture中最も更新が止まって
  いたため再度選定され、フェーズ200以降(フェーズ215のドキュメント陳腐化是正を含む)で
  新たな孤立モジュールが発生していないか、`prototype/`配下全47ファイル(本体23ファイル・
  テスト24ファイル)の関数定義に対して同監査(grepによる参照元横断チェック)を再実行した。
  トップレベルの`def`で「どのファイルからも一切参照されない」ものは今回も0件(フェーズ198
  是正以降、回帰なし)。「テストファイル自身以外から参照されない」関数として検出された
  19件も、`customer_emails_match()`(フェーズ200で確認済みの意図的な未配線)・`get_X_
  runtime_dependencies()`系7件・`verify_stripe_signature()`を含め、フェーズ200時点の
  内訳(同種19件前後)と性質が一致しており、新規の配線漏れは確認されなかった。あわせて、
  llm-api-cost-estimate.md・unit-economics-estimate.mdのモデル名表記がkura-pashaフェーズ
  続き381発の横展開候補(course-set-pasha・aircon-pasha・line-reservation-ai向け、「Haiku
  5.5/Sonnet 5.5/Opus 5.5への是正」)の対象に本venture(event-komiguai-pasha)が含まれて
  いなかった理由も確認したところ、本venture側は作成時点(フェーズ50)から既にClaude
  5.5世代の表記(Haiku 5.5/Sonnet 5.5/Opus 5.5)で統一されており是正対象ではなかったことを
  確認した(該当ファイルを実際に確認し、旧世代名の残存なしと確認済み)。既存テスト252件
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・schema検証22件
  (`python3 -I schema/validate_test_cases.py`)を再実行し、いずれもパス(回帰なし)を確認
  した。コード変更は伴わない。
