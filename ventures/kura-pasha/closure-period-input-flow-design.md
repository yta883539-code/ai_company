# 休業期間入力フロー設計(フェーズ続き417)

new-year-closure-notice-design.md フェーズ416「残課題」2点目、
「職人が休業期間(開始日・終了日)を入力する操作自体(LINEトーク上の入力フロー・
`set_closure_period`の呼び出し元)の設計・実装」に着手する。本ドキュメントは設計決定
のみを行い、実コード化(schema改訂・`usage_counter_workshop.py`へのフィールド追加・
Webhookハンドラへの配線)は次フェーズ以降に持ち越す。実LLM/Firestore接続・実際の
職人への送信は一切行わない。

## 1. 方式の選定: 固定3問シーケンス方式ではなく、contractor-transfer方式(自由文入力+
   2段階確認)を踏襲する

craftsman-profile-collection-design.md(3問シーケンス、オンボーディング専用の決定的な
状態機械)と、contractor-transfer-design.md(自由文からのLLM意図検知+2段階確認、
`pending_contractor_transfer`による状態保持)という、本venture内に既に2つの異なる
入力方式が存在する。休業期間の登録はどちらに近いかを検討する。

- プロフィール収集3問方式が成立するのは「workshop新規作成直後の1回きりの固定シーケンス」
  という前提があるためであり、`profile_collection_step`という専用の進行状態を
  常時保持してもワークフロー全体を阻害しない(収集完了までは通常の受注メモ処理に
  入れない設計のため)。休業期間登録は任意のタイミングで何度でも発生しうる
  (年末年始に限らず、盆休み・体調不良等の臨時休業を含めうる)操作であり、固定の
  「質問→質問→質問」シーケンスを新設すると、通常の受注メモ処理との分岐条件
  (いつ3問シーケンスに入るかのトリガー検知)が新たに必要になり、プロフィール収集方式の
  前提(workshop作成直後の1回きり)が成立しない。
- 一方、contractor-transfer方式(職人が自由文で意図を示し、LLMが日付等を抽出した上で
  1回確認を挟んでから実際の状態変更を行う)は、まさに「任意のタイミングで自由文から
  意図と詳細情報を読み取り、誤操作防止のため確認を1回挟む」という本件の要件に
  直接合致する。chatbot-intent-classification-design.md 0節が明記する通り、本venture
  の意図検知は独立した事前チェック関数ではなく、`process_generation_request()`が
  呼び出す単一の受注メモ生成LLMコールの出力statusとして実現する構造になっており、
  解約意図・契約者譲渡意図と同じレイヤーに休業期間登録意図を追加する方が、
  既存アーキテクチャとの整合性が高い。

**結論: 休業期間登録はcontractor-transfer方式(自由文+LLMによる日付抽出+2段階確認)を
採用する。** 職人が「年末年始は12/29〜1/5まで休業します」「1月いっぱいお休みします」
等、自然文で休業期間を伝えるメッセージを送るだけで開始できる想定とし、新規の固定
キーワードコマンド(例:「休業設定」等の定型文入力)は要求しない(キーワード方式は
職人が覚える必要のある操作手順を増やすため、自由文方式より使い勝手が劣ると判断した)。

## 2. schema/output.schema.json への追加(設計、実改訂は次フェーズ)

contractor_transfer系(selection/unclear/confirmed/cancelled/reconfirm_unclear の
5状態)と対称の5状態を`status` enumに追加する。

- `closure_period_registration_selection`: 休業期間の開始日・終了日の両方を自由文
  から一意に抽出できた場合。`closure_period_notice`オブジェクト(新設、`kind`に
  `"closure_period_registration_selection"`、`start_date`・`end_date`をISO 8601
  〈`YYYY-MM-DD`〉で保持)に抽出結果を格納し、「〇〇年〇〇月〇〇日から〇〇年〇〇月
  〇〇日まで休業期間として登録します。よろしいですか?」という確認文言下書きを
  生成する(即時反映しない、2段階方式)。
- `closure_period_registration_unclear`: 休業の意図自体は検知できたが、
  (a)開始日・終了日のいずれかまたは両方が自由文から一意に特定できない(例:「年末年始
  しばらく休みます」のように具体的な日付の言及がない)、(b)終了日が開始日より前に
  なる等、抽出できた日付が論理的に矛盾する、のいずれかに該当する場合。
  `closure_period_notice.kind`を`"closure_period_registration_unclear"`とし、
  「休業期間の開始日と終了日を、具体的な日付(例:12月29日〜1月5日)でもう一度
  教えてください」という再入力依頼文言を生成する(contractor-transfer-design.md
  「名指しされた相手が`member_user_ids`に含まれない場合」の再依頼パターンと同型)。
- `closure_period_registration_confirmed` / `closure_period_registration_cancelled` /
  `closure_period_registration_reconfirm_unclear`: `closure_period_registration_
  selection`の確認文言送信後の返信を判定する2段階目。`closure_period_confirmation`
  オブジェクト(新設、`contractor_transfer_confirmation`と同型)の`kind`に格納する。
  「はい」等の肯定応答で`confirmed`、「いいえ」等の否定応答で`cancelled`、それ以外の
  判定困難な応答で`reconfirm_unclear`(確認待ち状態を維持したまま再確認を促す)。

既存の19状態に本5状態を加え、本venture側のstatus enumは24状態となる見込み(設計上の
見込みであり、実改訂時にschema/validate_test_cases.mdの検証件数等とあわせて最終確認する)。

## 3. 状態保持: `pending_closure_period_registration`(`pending_contractor_transfer`と同型)

2段階確認の間、抽出済みの開始日・終了日を保持する必要がある。`pending_contractor_
transfer`(7節、map型フィールド、`craftsman_workshop/{workshop_id}`直下)と同型の
`pending_closure_period_registration: {start_date, end_date}`フィールドを
`WorkshopStoreProtocol`に追加する方針とする(get/set/clear の3メソッド、
`get_pending_contractor_transfer`/`set_pending_contractor_transfer`/
`cancel_pending_contractor_transfer`の命名パターンをそのまま踏襲)。

`closure_period_registration_selection`検知時にこのpendingフィールドへ書き込み、
確認応答(`confirmed`)を受けた時点で初めて`set_closure_period()`
(`ClosurePeriod(start_date, end_date)`)を呼び出し、同時にpendingフィールドを
クリアする。`cancelled`の場合はpendingフィールドのみクリアし`closure_period`自体は
更新しない。`reconfirm_unclear`の場合はpendingフィールドを維持したまま再確認を促す
(いずれもcontractor-transfer-design.md 3節の既存パターンと完全に同型)。

## 4. 既存の`closure_period`との関係・上書きの扱い

既に`closure_period`が設定済み(別の休業期間として登録済み)の状態で新たな休業期間の
申告があった場合の取り扱いを明確にしておく。本設計では、既存の`closure_period`の
有無にかかわらず、新たな`closure_period_registration_selection`の確認が`confirmed`
となった時点で`set_closure_period()`により**常に上書き**する方針とする
(`pending_contractor_transfer`が既存の`contractor_user_id`を単純に上書きするのと
同型)。

**確定した文言方針(フェーズ424)**: `closure_period_notice.body`(2節で新設する
フィールド)の内容は、既存の`closure_period`の有無で以下の2パターンに分岐する。

- 既存の`closure_period`が未設定の場合:2節で既に確定済みの
  「〇〇年〇〇月〇〇日から〇〇年〇〇月〇〇日まで休業期間として登録します。
  よろしいですか?」をそのまま用いる。
- 既存の`closure_period`が設定済みの場合:
  「現在、〇〇年〇〇月〇〇日から〇〇年〇〇月〇〇日まで休業期間として登録されています。
  新しい期間(〇〇年〇〇月〇〇日から〇〇年〇〇月〇〇日まで)に置き換えます。
  よろしいですか?」とする(既存期間→新期間の順で明示し、職人が「上書きされる」こと
  自体を見落とさないよう、既存期間を先に・新期間を後に置く語順で固定する)。

この分岐を成立させるには、LLMが応答生成時点で現在の`closure_period`の値(設定済みか
否か、設定済みなら開始日・終了日)を認識できる必要がある。`contractor_transfer_notice`
が`member_user_ids`の既存メンバー一覧を入力コンテキストとして受け取っているのと同じ
構造で、`closure_period`の現在値もLLM入力コンテキストに含める想定とするが、具体的な
コンテキスト注入の文面・フィールド名は、5節に既に記載の通りllm-system-prompt-draft.md
への反映時(年の補完ルール等、他の未着手事項とまとめて対応する)に確定する。
本フェーズでは「上書き時に既存期間を明示する」という文言方針そのものの確定までとし、
schema/output.schema.jsonへの`closure_period_notice.body`フィールド説明文(contractor_
transfer_notice.bodyの説明文と同じ設計思想で、上記2パターンの生成基準を記述する)への
反映、およびllm-system-prompt-draft.mdへのコンテキスト注入設計は、いずれも次フェーズ
以降の実装時に行う。

## 5. 本ドキュメントのスコープ外(別課題として残す)

- `closure_period`の**解除**(休業を予定より早く切り上げる、または誤登録の取り消しを
  2段階確認を経ずに後から行う)操作フローは、本ドキュメントでは扱わない。
  `clear_closure_period()`の呼び出し元は、new-year-closure-notice-design.md
  フェーズ415残課題が既に明記する「`closure_period`終了後の自動クリア(日次バッチ)」
  と、本フローが生む誤登録取り消しニーズ(cancelled経路で対応可能な範囲を除く)の
  両方を統合的に検討する必要があり、別ドキュメントでの設計が妥当と判断し持ち越す。
- pending状態の有効期限切れ処理(`check_and_expire_pending_contractor_transfer()`
  相当)は、契約者譲渡ほど長期間放置されるリスク・影響(解約権限の所在)が大きくないと
  考えられるため、本フェーズでは要否検討自体を見送る(必要性が確認された場合に別途
  設計する)。
- 開始日・終了日の年の補完ルール(例:「12/29〜1/5」のように年を明示しない自由文から、
  日付が過去方向に逆転する場合は年またぎと解釈する等)はLLMのプロンプト設計側の
  論点であり、llm-system-prompt-draft.mdへの反映時にあわせて確定する(本ドキュメントは
  抽出結果を受け取った後のアプリケーション側の分岐のみを対象とする)。

## 6. 次回候補

- ~~本ドキュメント3節の設計を`prototype/usage_counter_workshop.py`
  (`pending_closure_period_registration`のget/set/clear追加)・
  `prototype/firestore_workshop_adapter.py`へ実コード化する。~~
  → フェーズ419で対応済み。`PendingClosurePeriodRegistration`データクラス
  (`start_date`/`end_date`のみ、3節の方針通り`expires_at`は持たない)・
  `WorkshopStoreProtocol`への3メソッド(get/set/clear)・
  `InMemoryWorkshopStore`実装・`FirestoreWorkshopStore`実装
  (`pending_contractor_transfer`・`closure_period`と同型のmerge=True方針)を
  いずれも追加し、両モジュールのテスト(各6件、計12件)を新設した。既存テスト385件・
  run_all_tests.py 29ファイル全件(391件)・schema検証40件いずれもパス(回帰なし)。
- ~~2節の設計(`schema/output.schema.json`への5状態追加)~~ → フェーズ418で対応済み
  (`closure_period_notice`・`closure_period_confirmation`オブジェクト定義を含む)。
- ~~Webhookハンドラ(`cloud_function_webhook.py`)への分岐配線(751行目付近の
  contractor_transfer分岐、1052〜1056行目付近の確認結果処理と対称の位置に追加)~~ →
  フェーズ420で対応済み。`format_reply_text()`へ5状態→2フィールド(`closure_period_notice`/
  `closure_period_confirmation`)の2分岐を追加し、`usage_counter_workshop.py`へ
  `apply_closure_period_registration()`/`cancel_pending_closure_period_registration()`
  (`apply_contractor_transfer`/`cancel_pending_contractor_transfer`と同型)の2関数を
  新設した。ただし、status=closure_period_registration_selection検知時に
  `pending_closure_period_registration`を書き込む側(`start_pending_contractor_transfer`
  相当)・確認待ち文脈の検知(`is_contractor_transfer_confirmation_context`相当)・
  `process_memo_event()`のcontext.kind分岐への組み込みは、contractor_transfer側でも
  同種の書き込み・検知関数(`resolve_contractor_transfer_target`・
  `start_pending_contractor_transfer`・`is_contractor_transfer_confirmation_context`)が
  現状`cloud_function_webhook.py`のどこからも呼び出されていない(フェーズ420で新規発見した
  既存の配線漏れ)ため、design.md本来のスコープ(751行目・1052〜1056行目の2箇所への対称配線)
  を超えるとして今回は対応を見送った。contractor_transfer側のこの配線漏れの是正方針と
  あわせて別課題として次フェーズ以降に残す。
  → contractor_transfer側の配線漏れはフェーズ420〜421で是正済み。closure_period_
  registration側の`pending_closure_period_registration`書き込み(`start_pending_
  closure_period_registration`呼び出し)自体の配線漏れはフェーズ422で新規発見・是正
  済み(`set_pending_closure_period_registration`が本venture作成時から一度も呼び出され
  ていなかった、contractor_transfer側より根本的な配線漏れ)。確認待ち文脈の検知
  (`is_closure_period_registration_confirmation_context`、`is_contractor_transfer_
  confirmation_context`相当だがexpires_atを持たない設計のため期限内判定は行わない)・
  `select_message_context()`への(b2)分岐追加(`MESSAGE_CONTEXT_CLOSURE_PERIOD_
  REGISTRATION_CONFIRMATION`、(b)契約者譲渡確認と(c)残すメンバー連絡の間に挿入し、
  両者が同時に成立する場合は実装順により(b)を優先)・`process_memo_event()`への
  `_process_closure_period_registration_confirmation()`(`_process_contractor_
  transfer_confirmation`と同型)の組み込みは、フェーズ423で対応済み。これにより
  本節(3節)が設計した2段階確認フロー全体(selection検知→pending書き込み→確認応答
  受信→apply/cancel確定処理)が実際に到達可能になった。usage_counter_workshop.py・
  test_usage_counter_workshop.py(新規6件)・cloud_function_webhook.py・
  test_cloud_function_webhook.py(新規4件)を改訂。既存テスト963件+新規10件・
  run_all_tests.py 29ファイル全件・schema検証40件いずれもパス(回帰なし)。
- llm-system-prompt-draft.mdへ、休業期間登録意図の検知基準・日付抽出ルール
  (5節が残した年補完ルールを含む)、`kind=closure_period_registration_
  confirmation`文脈注入時のプロンプト指示(フェーズ423で`context`辞書の組み立てのみ
  先行実装、文言自体は未反映)、および4節で本フェーズ(424)確定した上書き時の
  既存`closure_period`値のコンテキスト注入設計を反映する。
- ~~4節の上書き確認文言の具体的な文面確定。~~ → フェーズ424で対応済み(既存
  `closure_period`の有無で分岐する2パターンの文言を確定、詳細は4節)。
  ~~schema/output.schema.jsonの`closure_period_notice.body`フィールド説明文への反映~~
  → フェーズ429で対応済み(4節確定の2パターン分岐基準をフィールド説明文に反映)。
  ~~LLM入力コンテキストへの`closure_period`現在値注入の実配線・プロンプト文言反映~~ →
  フェーズ431で対応済み。`LlmCallClient.generate()`へ`existing_closure_period_
  start_date`/`existing_closure_period_end_date`を新設し、(d)generation_request経路
  (workshop_id解決後)でのみ`workshop_store.get_closure_period()`の戻り値から算出して
  常時渡すよう配線し、llm-system-prompt-draft.md 1a節へ本4節の確認依頼文言2パターンを
  実際のプロンプト指示文として反映した。~~(b2)確認応答検知
  (`_process_closure_period_registration_confirmation`)側の`context`辞書は本フェーズ
  時点でも`{"kind": ...}`のみであり、llm-system-prompt-draft.md 3節のプロンプト文面が
  既に参照している`{candidate_start_date}`〜`{candidate_end_date}`・
  `{existing_start_date}`〜`{existing_end_date}`はいずれもまだ実際のコンテキストとして
  渡されていない(フェーズ431で新規発見、別課題として次フェーズ以降に残す)。~~ →
  フェーズ432で対応済み。`context`辞書自体は`{"kind": ...}`のまま変えず、
  `LlmCallClient.generate()`に`candidate_start_date`/`candidate_end_date`/
  `existing_start_date`/`existing_end_date`を新設し、`_process_closure_period_
  registration_confirmation()`内で`workshop_store.get_pending_closure_period_
  registration()`(candidate値、常に非None)・`get_closure_period()`(existing値、
  未設定ならNone)から算出して常時渡すよう配線した。~~プロンプトテンプレート本文への
  実際の埋め込み処理(1a節と同様の反映)は、既存値がNoneかどうかで3節が元々
  想定していた分岐文言を確定させる必要があり、引き続き次フェーズ以降の課題として残す。~~
  → フェーズ437で対応済み。`prototype/prompt_context_builder.py`に
  `build_closure_period_registration_confirmation_context_block()`を新設し、
  `candidate_start_date`/`candidate_end_date`/`existing_start_date`/
  `existing_end_date`の4値をllm-system-prompt-draft.md 3節(b2)の実際のプロンプト
  テンプレート文字列へ埋め込む処理を実コード化した(値がNoneの場合はブロック自体を
  省略せず明示的なプレースホルダ文に置き換える方針、フェーズ436までと同様)。これにより
  closure_period_registration機能一式(7d(i)判定・1a節確認依頼文言・3節完了報告文言・
  各プロンプトテンプレート埋め込み)の実コード化は本フェーズ(437)時点で一通り完了した
  (フェーズ438で本リストの陳腐化〈未完了のまま放置〉を発見・是正)。
- 5節のpending状態の有効期限切れ処理の要否再検討(本フェーズ時点でも見送り継続)。
