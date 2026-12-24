# 年末年始休業に伴う既存受注・新規問い合わせ向け案内文面設計(フェーズ410)

line-reservation-ai/new-year-holiday-hours-announcement-design.md(予約システムの
`closed_dates`から休業区間を検出し告知文面を生成する設計)の考え方を踏まえ、本venture
(鞍パシャッと)にも年末年始休業に伴う案内文面の設計が未着手だったことに着目した
(ideas.md・ventures/kura-pasha内を「年末年始」「正月」「休業」で検索し該当なし、初出)。

## 本ventureとline-reservation-aiの前提の違い

- line-reservation-aiは日時指定の予約システムを持ち、`closed_dates`(カレンダー上の
  休業日)という既存の構造化データがある。
- 本ventureには予約カレンダーが無く、出力1(受注内容整理メモ)・出力2(納品案内下書き)・
  出力3(お手入れ案内下書き)はいずれも職人からの自由記述メモを起点に都度生成される
  (README.md「入力」参照)。そのため休業区間を検出する既存の構造化フィールドが無く、
  line-reservation-aiのような「検出→自動算出」ではなく、職人が休業開始日・終了日を
  メモに含めて入力した場合に案内文を生成する、より単純な設計とする。

## 課題

- 鞍・馬具の制作は発注から納品まで数週間〜3ヶ月規模(README.md入力例「競技用、納期
  3ヶ月」)であり、年末年始休業(多くの個人工房は12/29〜1/5頃)を跨ぐ案件が常時
  発生しうる。休業を跨ぐ既存受注先への納期見込みの再案内を怠ると、顧客側が「納期通り
  届くはず」と誤解したまま年始を迎え、問い合わせが集中するリスクがある。
- 休業期間中に新規の制作・修理依頼(乗馬クラブ・牧場・個人馬主からのLINEメッセージ)が
  届いた場合、出力1(受注内容整理メモ)の生成自体は可能だが、職人本人の返信(見積り・
  納期回答)は休業明けになる旨を顧客へ伝えないと、回答が来ないことへの不安を招く。

## 設計方針

1. **既存受注先向け(年末前の一斉案内)**: 職人が「休業期間(開始日・終了日)」と
   「休業を跨ぐ進行中の受注リスト(受注内容整理メモで既に記録済みの案件から職人が
   選択、わかる範囲)」を入力すると、AIが案件ごとに(a)休業前に完了可能か、
   (b)休業を跨ぐ場合は休業明け以降に納期がずれ込む旨、を案内する文面下書きを生成する。
   既出の出力2(納品案内下書き)のテンプレートを流用し、新規区分「休業案内」として
   llm-system-prompt-draft.mdのプロンプト定義に追加する。
2. **新規問い合わせ向け(休業期間中の自動的な一次応答ではなく、下書き)**: 休業期間中に
   届いた新規メッセージに対し、出力1(受注内容整理メモ)は通常通り生成しつつ、文末に
   「休業明け(休業終了日の翌日)にあらためてご連絡いたします」という一文を付記する
   派生テンプレートを設計する。実際の送信判断(休業中でも緊急対応するか等)は職人
   本人が行う前提とし、本サービスは文面下書きの提供にとどまる。
3. **トーン**: tone-and-manner-guideline.mdの基本方針(ですます調・絵文字不使用を
   出力1〜3・運用メッセージの全てに一貫適用)をそのまま踏襲する。line-reservation-ai
   のようなカジュアル/standard/フォーマルの3トーン出し分け(message-tone-variants.md)
   は本ventureには存在しないため、本案内文面も単一トーンのみとする。
4. **スコープ外**: 休業区間の自動算出(カレンダー連携)・新規受注の自動締切設定・
   休業期間中の自動一斉送信機能はいずれも実装しない。職人が休業期間を都度メモに
   含めて入力する運用を前提とし、構造化データ化・自動化は実LINE API接続・予約機能
   拡張がオーナー未承認のため見送る(他「パシャッと」系venture群と同型のstatus
   分岐方針を踏襲)。

## 文面案

```
【休業前の納期案内(既存受注先向け、出力2派生)】
いつもご用命いただきありがとうございます。
誠に勝手ながら、12/29〜1/5は工房を休業とさせていただきます。
ご依頼いただいております◯◯(鞍の型・用途)につきましては、休業期間を挟むため、
納期の目安が1/6以降へずれ込む見込みです。恐れ入りますがご了承くださいませ。
```

```
【休業期間中の新規問い合わせへの返信(出力1派生、文末付記)】
(受注内容整理メモ本文に続けて)
なお、誠に勝手ながら12/29〜1/5は工房を休業とさせていただいております。
詳しいお見積り・納期のご案内は1/6以降にあらためてご連絡申し上げます。
```

## 既存テストへの影響

本フェーズはドキュメント新規作成のみで、`prototype/`配下のコード・プロンプト定数は
変更していない(出力テンプレートへの区分追加は本ドキュメントでの設計提案段階であり、
実装への反映は次フェーズ以降の課題とする)。既存テスト379件・schema検証32件を再実行し
パス(回帰なし)を確認した。

## 次フェーズへの申し送り

- (フェーズ411で反映済み)上記テンプレート案は、出力1〜3とは独立した「出力4(休業案内
  下書き)」としてllm-system-prompt-draft.mdの方針に反映し、tone-and-manner-guideline.md
  の「用途別文言一覧」表にも2行追記した。
- schema/output.schema.jsonへの構造化出力(`closure_notice`フィールド)への反映・
  prototype/配下への実装着手は、出力4自体の実装が決まった次フェーズ以降の課題として
  継続する。

## フェーズ412追記: (a)(b)の構造的差異の整理(スキーマ反映前の設計判断)

フェーズ411の次回候補(2)に対応し、実際にschema/output.schema.jsonへ`closure_notice`を
追加しようとしたところ、(a)既存受注先向け一斉案内と(b)新規問い合わせ文末付記は
出力1〜3および既存のsubscription_procedure_notice等とは性質が異なり、両者をそのまま
1つの`status`enum値・1つの`closure_notice`オブジェクトとして追加すると既存の設計思想
(「顧客からのメッセージ1件→status分岐→構造化出力」という1:1モデル)と整合しない
ことが判明した。安易に実装へ進む前に、本フェーズで以下の構造的差異を整理し、反映方針を
確定させる。

- **(a) 既存受注先向け一斉案内**: トリガーは顧客からのメッセージではなく、職人自身が
  休業期間(開始日・終了日)と対象受注(受注内容整理メモで既に記録済みの案件から職人が
  選択)を入力する操作である(本design.md「設計方針1」参照)。これはline-reservation-ai
  の「休業アナウンス生成ボタン」(owner-settings-wireframe.md)と同じ性質の、職人・店主
  側の管理操作であり、顧客メッセージに対する`status`分岐とは別系統の機能である。
  したがって(a)は本venture共通のoutput.schema.json(顧客メッセージ→構造化出力用)には
  含めず、将来実装する場合は専用の入出力スキーマ(例: `closure_batch_notice`用の別
  JSONスキーマファイルまたは別エンドポイント)として切り出す方針とする。
- **(b) 休業期間中の新規問い合わせ文末付記**: 顧客からの新規メッセージ自体は通常通り
  status=generatedとして処理されるが、文末への付記要否は「現在休業期間中かどうか」という
  アプリケーション側の状態(職人が事前登録した休業期間データ)に依存し、メッセージ内容
  からstatusを分岐させるものではない。この点はcontractor_transfer_confirmation
  (厳守事項的にアプリケーション側がpending状態を文脈注入する設計、design.md 2節)に近い。
  したがって(b)は新しい`status`enum値を追加するのではなく、status=generatedのときに
  限り任意で非nullとなる補助フィールド(例: `closure_notice_suffix`、型は
  `["string","null"]`で、アプリケーション側が現在休業期間中と判定した場合のみLLMへの
  入力コンテキストとして「休業期間中である」旨を注入し、付記文を生成させて本フィールドに
  格納する想定)として設計するのが整合的と判断した。third_party_names(フェーズ183、
  補助的な網としてrequired対象外)と同様、既存のrequiredフィールド群とは別枠で追加する。

本フェーズはこの構造判断の確定までにとどめ、実際のschema/output.schema.json・
validate_test_cases.py(1,322行、既存32件のテストケース定義を保持)・prototype/配下への
実装(特にアプリケーション側で「休業期間中か」をどう判定・保持するか、休業期間データの
永続化先の設計が未着手)は、影響範囲の精査(既存32件のschema検証ケースへの影響確認含む)
を要するため、次フェーズ以降に改めて着手する。ドキュメント追記のみでコード変更は
一切伴わない。

## フェーズ413追記: (b) closure_notice_suffixのschema反映

フェーズ412の次回候補(3)に対応し、(b)新規問い合わせ文末付記の構造判断(status=generated
のときのみ非null許容の補助フィールド)を実際にschema/output.schema.jsonへ反映した。

- `closure_notice_suffix`(型`["string","null"]`)をトップレベルのプロパティとして追加し、
  third_party_names(フェーズ183)と同様、`required`配列には含めなかった(既存フィクスチャ
  への後方互換性を保つため)。
- validate_test_cases.pyのvalidate_cross_field_rules()に、closure_notice_suffixが非null
  のときstatus=generated以外であればエラーとする片方向チェックを追加した(逆方向、すなわち
  休業期間中なら必ず非nullであるべきという制約はアプリケーション側の状態に依存するため
  スキーマ検証の対象外とした、上記フェーズ412追記の整理のとおり)。
- 新規ポジティブケース`G_CN1_new_during_closure_period`(status=generatedかつ
  closure_notice_suffix非null)、新規ネガティブケース
  `NEGATIVE_CASE_CLOSURE_NOTICE_SUFFIX_PRESENT_WHEN_STATUS_MISMATCH`
  (status=out_of_scopeなのにclosure_notice_suffixが非nullのまま残る違反)を追加し、
  schema検証33件(既存32件+新規1件、テストケース自体は23→24件に1件増)がいずれもパスする
  ことを確認した。既存テスト(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)379件も再実行し回帰なしを確認した。

## 残課題(フェーズ413時点)

- (a) 既存受注先向け一斉案内用の別スキーマ(`closure_batch_notice`等)は未着手のまま。
- 休業期間データ自体の永続化先(「現在休業期間として登録済みの期間内か」をどこに保持し、
  アプリケーション側がどう判定するか)は未設計のまま。他ventureの各種stateストア
  (例: kura-pasha自身のpending_contractor_transfer、line-reservation-aiのclosed_dates)
  と同様、workshop単位のFirestoreドキュメント(例: `closure_period`フィールドに
  `{start_date, end_date}`または将来の複数期間対応を見込んだリスト)として持たせる方針が
  有力だが、実Firestore接続自体がオーナー承認待ちのため、設計の具体化は次フェーズ以降に
  持ち越す。
- closure_notice_suffix自体を実際にLLMへ生成させるプロンプト側の指示(llm-system-prompt-
  draft.mdへの反映)も未着手。

## フェーズ415追記: 休業期間データの永続化(実コード化)

フェーズ413残課題の2点目(休業期間データ自体の永続化先設計)に対応し、上記で有力とした
方針(workshop単位のFirestoreドキュメントに`closure_period: {start_date, end_date}`)を
実コード化した。単一期間のみを対象とし(複数期間対応は見送り、前節の通り将来課題として
残す)、`pending_contractor_transfer`(7節、map型フィールド)と同型の設計を踏襲した。

- `prototype/usage_counter_workshop.py`: `ClosurePeriod`データクラス(`start_date`/
  `end_date`、いずれも`date`型)を新設し、`WorkshopStoreProtocol`に`get_closure_period`/
  `set_closure_period`/`clear_closure_period`の3メソッドを宣言、`InMemoryWorkshopStore`
  に実装した。あわせて、closure_notice_suffix生成要否(「現在休業期間中か」の判定)を
  表す純粋関数`is_within_closure_period(closure, today) -> bool`を追加した
  (開始日・終了日いずれも含む判定、`closure`が`None`〈休業期間未設定〉の場合は常に
  `False`を返す安全側デフォルト)。
- `prototype/firestore_workshop_adapter.py`: 同じく`pending_contractor_transfer`系の
  実装(マップフィールド全体を常に丸ごと書き込み/Noneで明示的にクリア)を踏襲した
  `get_closure_period`/`set_closure_period`/`clear_closure_period`を追加し、
  `WorkshopStoreProtocol`の実コード化対象を全8グループから全9グループ(closure_period系
  グループ)へ拡張した。

テストは`test_usage_counter_workshop.py`(script形式)に4件(set/get/clear往復、workshop
間の独立性、`is_within_closure_period`のNoneケース・境界値〈開始日当日・終了日当日を
含む/含まないの4点〉)、`test_firestore_workshop_adapter.py`(unittest.TestCase形式)に
6件(デフォルトNone・往復・clear・merge時の無関係フィールド非破壊2件・workshop間独立性)を
追加した。discover集計(TestCase形式のみ)は379件→385件、`run_all_tests.py`(29ファイル
全件、script形式8ファイル含む)・`schema/validate_test_cases.py`(34件、本フェーズでの
変更なし)はいずれも回帰なくパスした。

本フェーズはいずれも`prototype/`配下のロジック・InMemory実装・Firestoreアダプタ実装
(フェイク接続によるテストのみ)であり、実GCP/Firestoreプロジェクトへの接続は行っていない
(引き続きオーナー承認待ち、pending-approval.md参照)。

## 残課題(フェーズ415時点)

- (a) 既存受注先向け一斉案内用の別スキーマ(`closure_batch_notice`等)は未着手のまま
  (フェーズ412からの持ち越し)。
- `is_within_closure_period()`を実際に呼び出し、closure_notice_suffix生成時にLLMへの
  入力コンテキストへ注入する、メッセージ処理側の配線(`cloud_function_process_event.py`
  または同等のエントリーポイント)は未着手。
- 職人が休業期間(開始日・終了日)を入力する操作自体(LINEトーク上の入力フロー・
  `set_closure_period`の呼び出し元)の設計・実装も未着手。
- `closure_period`終了後の自動クリア(`clear_closure_period`の呼び出しタイミング)は
  日次バッチ(daily_scheduler.py等)での実施を想定しているが、具体的な配線は未設計。

## フェーズ416追記: (b)メッセージ処理側への配線(closure_period_active文脈注入)

フェーズ415残課題の2点目(`is_within_closure_period()`をメッセージ処理側へ配線する)に
対応した。本venture側のエントリーポイントは`cloud_function_process_event.py`ではなく
`cloud_function_webhook.process_memo_event()`(select_message_context()の(d)
`generation_request`経路)である。

- `usage_counter_workshop.py`に新定数`MESSAGE_CONTEXT_CLOSURE_PERIOD_ACTIVE =
  "closure_period_active"`を追加した。これは(a)(b)(c)が使う`MessageContext.kind`
  (通常生成を差し替える強制文脈)とは別レイヤーであり、(d)の通常生成と共存する追加の
  LLM入力コンテキストという位置づけを明記した(既存4定数とコメントで区別)。
- `process_memo_event()`の(d)経路(`generation_result = context.generation_result`
  以降)で、`workshop_store.get_closure_period(workshop_id)`と`is_within_closure_
  period()`を呼び出し、休業期間中(開始日・終了日いずれも含む)の場合のみ
  `{"kind": MESSAGE_CONTEXT_CLOSURE_PERIOD_ACTIVE, "closure_end_date": "YYYY-MM-DD"}`
  を組み立て、通常生成の初回呼び出し・検証エラー後の再生成呼び出しの両方へ
  `context=`として渡すようにした(休業期間中でない場合・`closure_period`未設定の場合は
  従来通り`context=None`のままで、既存の全呼び出し元の挙動を変えない)。
- llm-system-prompt-draft.mdフェーズ414追記が明記した契約(「現在休業期間中である」旨を
  システムプロンプトへ注入し、`closure_notice_suffix`に付記文を生成させる)のうち、
  アプリケーション側の文脈注入部分を実コード化した。実際のプロンプト組み立て自体は
  `LlmCallClient.generate()`がProtocol(実LLM未接続)であるため、実LLM接続後の課題として
  引き続き残る(contractor_transfer系(a)(b)(c)と同じ位置づけ)。

新規テスト3件(`test_cloud_function_webhook.py`、休業期間中はcontextが注入される/
登録済み休業期間の範囲外では注入されない/`closure_period`自体が未設定の既存workshopでは
従来通りcontextを渡さない、の3パターン)を追加した。`python3 -I -m unittest discover -s
prototype -p "test_*.py"`385件・`python3 -I prototype/run_all_tests.py`29ファイル全件
(script形式8ファイル含む)・`python3 -I schema/validate_test_cases.py`34件をいずれも
再実行しパス(回帰なし)を確認した。本フェーズはいずれも`prototype/`配下のロジック・
InMemory実装のみであり、実GCP/Firestore/LINE API接続、支払い・アカウント作成・外部公開・
送信は一切行っていない(引き続きオーナー承認待ち、pending-approval.md参照)。

## 残課題(フェーズ416時点)

- (a) 既存受注先向け一斉案内用の別スキーマ(`closure_batch_notice`等)は未着手のまま
  (フェーズ412からの持ち越し)。
- 職人が休業期間(開始日・終了日)を入力する操作自体(LINEトーク上の入力フロー・
  `set_closure_period`の呼び出し元)の設計・実装は未着手のまま。
- `closure_period`終了後の自動クリア(`clear_closure_period`の呼び出しタイミング)は
  日次バッチ(daily_scheduler.py等)での実施を想定しているが、具体的な配線は未設計。
