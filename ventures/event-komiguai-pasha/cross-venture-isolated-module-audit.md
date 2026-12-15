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

## フェーズ193時点の調査範囲・結果(1/6venture完了)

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

### 未調査(次回以降)

- line-reservation-aiの1ventureが本フェーズでは未着手。次回以降のフェーズで継続する。

## 次回フェーズへの引き継ぎ

- 本監査の継続(残り1venture: line-reservation-ai)。
- forklift-pashaが次に選定されたフェーズで、(1)`issue_initial_access_token()`を配線する
  「初回登録(メールアドレス入力)」用HTTPエントリポイント設計文書・InMemoryスタブ実装・
  テストの新規作成(オーナー承認不要な設計・スタブ段階まで前進可能)、(2)
  `render_deletion_candidate_final_confirmation_message()`の用途確認、(3)
  `apply_current_plan_highlight()`をプラン選択画面HTML生成経路に配線するか設計文書で
  明示的に先送りとするかの判断、を検討する(上記forklift-pasha調査結果参照)。
  `should_remind()`・`compute_next_due_date()`は実LLM接続(オーナー承認待ち)に連動する
  未着手のため優先度は上記3件より低い。
- [対応済み・フェーズ456] course-set-pashaが次に選定されたフェーズで、LIFF用HTTP
  エントリポイントが未設計である旨の記録をINDEX.mdの「既知の運営課題」に追記するか検討する
  (上記course-set-pasha調査結果参照)→ course-set-pasha/INDEX.mdの「既知の運営課題」に
  追記済み(course-set-pasha/README.mdフェーズ456参照)。
- oshien-pashaが次に選定されたフェーズで、上記2件(`apply_venue_match_postprocessing`・
  `run_all_checks`)の配線修正(または意図的に配線しない設計判断であればその理由の明記)を
  検討する。
- aircon-pashaで発見した`render_unreachable_deletion_candidates_report()`は意図的な
  未配線(設計通り)のため、aircon-pasha側での追加対応は不要。kura-pashaの同種関数も
  deletion-candidate-final-confirmation-design.md 7節で同じ「対話セッション内で手動参照
  する設計」であることを確認済み(上記kura-pasha調査結果参照)。残るcourse-set-pasha・
  forklift-pasha・line-reservation-aiの同種レポート関数(存在する場合)についても、
  残り3venture監査の際にあわせて確認する。
