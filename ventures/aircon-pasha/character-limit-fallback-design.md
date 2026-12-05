# LINEテキストメッセージ文字数上限超過時のフォールバック設計(フェーズ102)

first-generation-self-check-design.md「LINE Messaging API のメッセージ数・文字数上限確認
(フェーズ101で解消)」に残っていた残課題、「極端に長い入力メモが送られた場合の文字数
上限(5,000文字、UTF-16コード単位)超過時のフォールバック処理は未設計のまま」に対応する。
(2026-09-02 10:58 UTC・フェーズ172で訂正: 本行はフェーズ102作成時点の「実装未着手」の
まま長期間更新されずに残っていた記載漏れ。実際には下記「残課題」節にある通りフェーズ103
(トーン&マナー整合確認)・フェーズ105(`check_message_length_within_line_limit()`の実装・
`cloud_function_webhook.py`への分岐配線・テスト13件追加)で実装・検証まで完了済みであり、
実LLM・実LINE API接続を要さない純粋なテキスト処理・分岐ロジックのため承認待ちの対象にも
該当しない。実LLM接続後の実運用での動作確認のみ、残課題節の記載通り引き続き未実施)。

## 前提の再確認

- LINE Messaging APIのテキストメッセージ1件あたりの文字数上限は5,000文字、
  UTF-16コード単位でのカウント(フェーズ101、first-generation-self-check-design.md参照)。
- 本ventureの出力のうち`completion_report.body`(作業完了報告)・`care_guide.body`
  (お手入れ案内)は、業者がそのままコピー&ペーストで依頼者(エンドカスタマー)へ転送する
  運用が正規ルート(フェーズ100)。この2つは「依頼者への誤送信事故」に直結する本venture
  固有のリスクがあるため、上限超過時の扱いは特に慎重に設計する必要がある。

## 想定される超過の原因

- 入力メモ自体が極端に長い(コピー&ペースト時の誤操作、無関係な文章の混入等)。
- LLMが指示から逸脱し、通常想定(数百文字程度、mvp-flow-draft.md参照)を大きく超える
  長文を生成してしまうケース(プロンプト崩れ・幻覚的な冗長生成)。
- いずれの原因であっても、送信直前の機械チェックでは原因を区別せず一律に「上限超過」として
  扱う(原因の切り分けはログに残し事後改善の材料とするが、フォールバック処理の分岐条件には
  しない)。

## 設計方針: 切り詰めは行わない

候補として「上限に収まるよう末尾を切り詰めて送信する」案も検討したが、採用しない。

- `completion_report.body`・`care_guide.body`は依頼者へ直接転送される文面であり、
  末尾を機械的に切り詰めると文が不完全な状態(「本日は熱交換器の洗浄まで実施し、防カビ
  コートは」のような尻切れ)のまま依頼者に送られてしまう危険がある。これは
  first-generation-self-check-design.mdで整理した「本venture固有の誤送信事故リスク」を
  悪化させる方向の対応であり、既存の設計思想(厳守事項1「実際の安全確認・専門的判断への
  不介入」、確定的な内容は業者本人の確認に委ねる)とも相容れない。
- よって、上限超過は「切り詰めて送る」のではなく「送らずに生成失敗として扱う」方針とする
  (json-output-retry-fallback.md(line-reservation-ai)の「フォーマット崩れ時は楽観的に
  処理を進めず安全側に倒す」という既存の設計思想を踏襲)。

## 検知・フォールバックのフロー

1. LLM生成後、LINE APIへの送信メッセージ組み立て前に、`completion_report.body`・
   `care_guide.body`それぞれについて文字数チェックを行う(post_generation_checks.pyに
   新規関数`check_message_length_within_line_limit()`として追加する想定)。
2. いずれか一方でも5,000文字(UTF-16コード単位)を超えていた場合、他の項目のチェック結果に
   関わらず「送信失敗」として扱い、通常の`completion_report_message`・`care_guide_message`
   は一切組み立てない(依頼者へ転送されうる文面は、たとえ一部でも生成しない・送信しない)。
3. 代わりに、業者(LINE公式アカウントの発話者本人)向けにのみ、定型のフォールバック通知
   メッセージを1件返す。例:
   「生成結果が長くなりすぎたため、報告文を作成できませんでした。恐れ入りますが、入力
   メモを少し短くして再度お送りください。」
   このメッセージ自体は固定文言(LLM生成物ではない)とし、依頼者へ転送されることを想定しない
   業者向けの操作案内という位置づけを明確にする。
4. 「簡易な作業履歴記録」(history_row相当)については、依頼者へ転送される文面ではなく
   内部記録であるため、上限超過時も切り詰めて保存すること自体は誤送信事故には直結しない。
   ただし一貫性のため、本設計では history_row も含め3つの生成物のいずれかが上限超過した
   時点で今回の生成全体を「失敗」として扱い、部分的な記録の保存(history_rowのみ保存し
   報告文は送らない、等の中途半端な状態)は行わない方針とする。

## UTF-16コード単位カウントの実装上の注意

Python の `len(str)` はUnicodeコードポイント数を返すため、そのままではUTF-16コード単位数と
一致しない場合がある。具体的には、基本多言語面(BMP)外の文字(補助文字面、U+10000以降。
一部の異体字・稀な漢字や絵文字等)はUTF-16では2コード単位(サロゲートペア)としてカウント
されるが、Pythonの`len()`では1文字として数えられる。本ventureの生成文は厳守事項8により
絵文字を使用しない方針だが、稀な人名・地名漢字等が補助文字面に該当する可能性はゼロでは
ないため、正確を期すなら`len(text.encode('utf-16-le')) // 2`でUTF-16コード単位数を算出する
実装とする(単純な`len(text)`での代用は誤って上限判定を見逃す方向のズレのみ生じるため
致命的ではないが、正確なチェックのため上記方式を採用する)。

## 残課題

- (解消済み 2026-08-22 15:00 UTC・フェーズ103: tone-and-manner-guideline.mdを新設し、
  本ファイルのフォールバック通知例文がトーン&マナーガイドライン(宛先区別・見出し不要・
  謝罪1回のみ)と整合していることを確認した。例文はそのまま確定文言として扱う)
- (一部着手 2026-12-05 01:00 UTC・フェーズ439: 「ソフトな閾値を設けて業者へ注意喚起する」
  という対応自体の採否は依然、実LLM接続後の実測データ(llm-quality-verification-plan.md)
  を見てから判断する必要があり未確定のままだが、判断材料となる実測データを後で振り返れる
  ようにするための観測(ログ記録)のみを先行して用意した。`post_generation_checks.py`に
  `LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD`(暫定値1,000文字)と
  `check_soft_length_threshold_for_monitoring()`を新設し、completion_report.body・
  care_guide.bodyがこの暫定値を超えた場合に`cloud_function_webhook.py`
  `validate_llm_output()`から`_logger.warning()`で記録するようにした。本チェックは
  `check_message_length_within_line_limit()`と異なりrun_all_checks()のerrorsには混ぜず、
  生成失敗扱いにしない・送信フローにも一切影響させない(ブロッキングしない)。これにより
  実LLM接続後は自動的にログが蓄積される状態になったが、(1)暫定値1,000文字という閾値自体が
  妥当か、(2)業者への注意喚起文言を実際に追加するかどうかは、依然実測データを見てからの
  判断待ちのまま変化していない。テスト8件追加(post_generation_checks側6件・
  cloud_function_webhook側2件)、既存テスト854件+新規8件=862件・schema検証25件いずれも
  パス(回帰なし))。
- (解消済み 2026-08-22 21:00 UTC・フェーズ105: `check_message_length_within_line_limit()`を
  prototype/post_generation_checks.pyに実装しrun_all_checks()に組み込んだ(UTF-16コード単位で
  completion_report.body・care_guide.bodyをそれぞれ判定)。cloud_function_webhook.py側では
  検証エラーがLENGTH_LIMIT_ERROR_PREFIXを含む場合、汎用のVALIDATION_FAILURE_FALLBACK_MESSAGE
  ではなく本設計の例文通りのLENGTH_LIMIT_FALLBACK_MESSAGEを返すよう分岐した。実装自体は
  純粋なテキスト処理・分岐ロジックであり実LLM・実LINE API接続を必要としないため、承認待ちの
  ままでも着手可能と判断した(course-set-pashaのStripe署名検証実装等と同じ考え方)。
  テスト13件追加(サロゲートペア文字によるUTF-16コード単位カウントの境界値テストを含む)、
  プロトタイプ全体75件・schema検証9件いずれもパス。実LLM接続後の実運用での動作確認自体は
  引き続き未実施のまま残る)。
- (解消済み 2026-11-04 15:00 UTC・フェーズ359: 本ファイル作成時点(フェーズ102)では
  completion_report.body・care_guide.bodyの2フィールドのみを対象としていたが、フェーズ54
  (厳守事項6a)・フェーズ(厳守事項6b)で後から追加されたout_of_scope_message・
  missing_fields_request・subscription_procedure_notice.body・checkout_notice.bodyの
  4フィールドも、cloud_function_webhook.pyのformat_reply_text()により業者向け1通として
  同じreply_client.reply()経由で送信される設計であるにもかかわらず、本チェックの対象に
  追加されないまま残っていたcross-field parityギャップとして発見・解消した。この4フィールド
  は依頼者への誤送信事故リスクという本ファイル冒頭の懸念そのものではないが(業者本人向けの
  1通であるため「切り詰めは行わない」方針の根拠である誤送信事故リスクは直接当てはまらない)、
  うちout_of_scope_message・missing_fields_requestはschema/output.schema.json上もmaxLength
  制約のない自由記述のLLM出力であり、上限超過時に放置すればreply_client.reply()自体がLINE
  API側のエラーで失敗し業者への応答が一切届かなくなるリスクが未検証のまま残っていた。
  一貫性のため4フィールド全てを`check_message_length_within_line_limit()`の対象に追加し、
  検出時は既存の仕組みのまま`LENGTH_LIMIT_FALLBACK_MESSAGE`に差し替わる(コード変更なし
  で既存のcloud_function_webhook.py側の分岐をそのまま再利用できることを確認済み)。テスト5件
  追加(802件)・schema検証25件いずれも変更なしでパス)。
- (解消済み 2026-11-04 23:00 UTC・フェーズ360: フェーズ359で`check_message_length_within_
  line_limit()`自体は4フィールドに拡張したが、呼び出し元のcloud_function_webhook.py
  `validate_llm_output()`が`if instance.get("status") == "generated": errors +=
  run_all_checks(instance)`という従来のガードのままだったため、この4フィールド
  (out_of_scope_message・missing_fields_request・subscription_procedure_notice.body・
  checkout_notice.body)はstatus!="generated"のときのみ非nullになる設計上、実際には
  run_all_checksが一度も呼ばれない状態(=拡張したチェック自体がdead code)になっていた
  ことを発見した。実際にstatus=out_of_scopeでout_of_scope_messageを6,000文字(上限超過)
  にしたインスタンスをvalidate_llm_output()へ通すと検証エラーが0件になることを再現確認
  した上で、`validate_llm_output()`の`run_all_checks(instance)`呼び出しを
  status分岐の外へ移し無条件実行に変更した(run_all_checks内の他チェックはいずれも
  対象セクションがNoneの場合を安全にスキップする設計のため、非generatedステータスで
  新たな例外は発生しないことを確認済み)。回帰テストとして
  `test_out_of_scope_message_over_line_limit_is_detected`を追加し、同じ再現手順で
  検証エラーが検出されることを確認した。既存テスト802件+新規1件=803件・schema検証
  25件いずれもパス(回帰なし)。
