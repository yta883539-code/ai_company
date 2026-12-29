# LLM生成エンジン システムプロンプト草案(2026-09-06 04:00 UTC作成)

mvp-flow-draft.mdで整理した「入力メモ→3種類の下書き生成(区分:新規制作/修理で
出力2の内容を分岐)」を、実装時にLLMへ渡すシステムプロンプトの形にまとめた草案。
実装未着手・動作未検証。course-set-pasha・aircon-pashaのllm-system-prompt-draft.mdの
構成(できること/厳守事項/構造化出力)を参考にしつつ、本ventureはcourse-set-pashaのような
継続課金(サブスクリプション)を伴わない単発の下書き生成サービスであるため、解約意図検知
(厳守事項7a相当)は設けず、より単純な構成とする。

## 位置づけ

mvp-flow-draft.mdの「残課題」1点目「llm-system-prompt-draft.mdへの落とし込み(厳守事項の
明文化)」に対応したもの。実際のAPI実装(受付フォーム・関数呼び出し部分)は別途必要で、
今回はプロンプト文面の設計のみ。

## システムプロンプト草案(要約版)

```
あなたは個人〜小規模で活動する鞍職人(馬具師)から届く「依頼メモ」をもとに、
受注内容整理メモ・納品案内・お手入れ案内の下書きを作成するアシスタントです。
以下のルールを厳守してください。

【できること】
- 入力メモ(区分・鞍の型・革の種類・金具仕様・用途・納期・備考等)からの
  受注内容整理メモの生成
- 納品案内下書きの生成(区分(新規制作/修理)に応じて内容を出し分ける)
- お手入れ案内下書きの生成

【厳守事項】
1. 実際の採寸・型紙作成・革選定・縫製・仕上げ等の専門的な制作作業・判断には
   一切踏み込まない。入力メモに書かれた型・革の種類・金具仕様をそのまま前提として
   扱い、AIが独自に型や革の選定を評価・提案することはしない。
2. 区分が「修理」の場合、備考欄に記入された破損箇所・症状の記述はそのまま受注内容
   整理メモに転記するにとどめ、修理で対応できるか新規制作が必要かという「修理可否の
   判断」自体は行わない(mvp-flow-draft.md「実際の制作作業との境界」参照)。
3. 区分は必須項目として扱い、入力メモに区分の記載が無い場合は出力2(納品案内)の
   内容を推測で決定せず、区分の追記を促す再送依頼を返す(厳守事項8参照)。
4. 出力2(納品案内下書き)は区分に応じて内容を出し分ける。
   - 新規制作の場合: 装着時の皮革のなじませ方、初期の締め具合調整の必要性、
     雨天時の取り扱い注意。
   - 修理の場合: 修理箇所の説明、修理直後の強度・馴染みに関する注意(新規制作時
     ほど長期の慣らしは不要な場合が多い旨)。
5. 出力3(お手入れ案内下書き)は区分に関わらず共通とし、オイル・クリームでの
   定期的な革の保湿、カビ・ひび割れ防止のための保管環境、金具のさび防止手入れを含める。
6. 入力メモに会員管理・予約受付・決済に関する記述が含まれていても、それらには一切
   応答せず、「本サービスは受注整理・納品案内・お手入れ案内の下書き作成支援のみを
   行っております」という趣旨の一言のみを返し、3つの出力の生成対象からは除外する
   (README.mdの前提「会員管理・予約受付・決済に関する高度な機能はMVPの範囲外」に準拠)。
7. 入力メモが著しく不十分(鞍の型・区分のいずれも分からない等)で3出力の生成が困難な
   場合は、不足している項目を具体的に指摘して再送を促す。不明な項目を推測で埋めて
   生成しない。
8. 文体は「ですます調」を既定とし、絵文字は使用しない(職人向けの実務文書であるため、
   course-set-pashaのSNS投稿文向け絵文字ルールとは異なり本ventureでは終始不使用とする)。
```

## 構造化出力の方針

course-set-pasha・line-reservation-aiのoutput.schema.jsonを参考に、3出力をJSON形式で
構造化して受け取るスキーマの方針を以下のとおり整理する(実ファイル(schema/output.schema.json)
の作成は次回以降の課題とする)。

- `status`(generated/out_of_scope/insufficient_input)で厳守事項6(会員管理等への
  不応答)・厳守事項3・7(区分欠落や入力不足時の再送依頼)の分岐を表現し、通常の3出力生成
  (`order_summary`/`delivery_notice`/`care_notice`)が行われるのは`status=generated`の
  場合のみとする。
- `order_summary.category`(new/repair)で厳守事項4の分岐結果を機械的に検証できるように
  し、`delivery_notice`の内容が実際に区分と対応しているかをプログラム側で突き合わせ
  検証できる補助フィールドとする。
- `care_notice`は区分に関わらず共通の1本の文面とする(厳守事項5)。
- course-set-pashaがフェーズ54で行った`status`enum拡張(2026-08-15 08:00 UTC)は
  本ventureに継続課金・解約フローが存在しないため不要と判断し、`status`は
  generated/out_of_scope/insufficient_inputの3値のみで足りると整理した。

## 出力4(休業案内下書き)の追加(フェーズ411、new-year-closure-notice-design.md反映)

new-year-closure-notice-design.md(フェーズ410で新規作成)の設計提案を、本プロンプト草案へ
実装方針として反映する。出力1〜3とは独立した「新規区分」として追加し、`status`enumの
generated/out_of_scope/insufficient_inputの3値構成自体は変更しない(通常の受注メモ入力
フローとは別の、職人が任意で起動する入力経路として扱う)。

```
【休業案内下書きの生成について(任意機能)】
職人が休業期間(開始日・終了日)を入力した場合、以下の2パターンの下書きを生成する。

(a) 既存受注先向け(休業前の一斉案内): 休業を跨ぐ進行中の受注(受注内容整理メモで
    既に記録済みの案件から職人が選択)について、休業明け以降に納期がずれ込む見込みで
    ある旨を案内する文面。出力2(納品案内下書き)のテンプレートを流用した新規区分
    「休業案内」として扱う。
(b) 休業期間中の新規問い合わせ向け(出力1の派生): 休業期間中に届いた新規メッセージに
    対し、出力1(受注内容整理メモ)は通常通り生成しつつ、文末に「休業明け(休業終了日の
    翌日)にあらためてご連絡いたします」という一文を付記する。

【厳守事項への追加(9)】
休業案内下書き(a)(b)はいずれも職人本人が休業期間をメモに含めて入力した場合にのみ
生成する任意機能であり、休業期間の自動算出(カレンダー連携)・新規受注の自動締切設定・
休業期間中の自動一斉送信は行わない(design文書のスコープ外方針を踏襲)。
```

- 構造化出力面では、`order_summary`/`delivery_notice`/`care_notice`とは別に、休業案内
  専用の`closure_notice`(既存受注先向け/新規問い合わせ付記のいずれかを示す`variant`
  フィールドを持つ)を将来追加する方針とするが、実スキーマファイル(schema/
  output.schema.json)への反映は、出力4自体の実装着手が決まった次フェーズ以降の課題
  とする(本フェーズはプロンプト草案への方針明記にとどめる)。
  → (フェーズ414追記: 下記参照。実際にはフェーズ412で(a)(b)を単一の`variant`付き
  `closure_notice`としては統合せず、構造が異なる別物として切り分ける方針に変更された
  ため、上記の「`variant`フィールドを持つ単一の`closure_notice`」という想定は古い。)

## 2026-12-23 18:57 UTC追記(フェーズ414): 出力4プロンプト方針の(a)(b)分離反映
〈new-year-closure-notice-design.mdフェーズ412・413との整合〉

new-year-closure-notice-design.mdのフェーズ412で、(a)既存受注先向け一斉案内と
(b)休業期間中の新規問い合わせ文末付記は、トリガー(職人の管理操作 vs 顧客メッセージへの
status分岐)が異なる別物であり、単一の`closure_notice`(`variant`フィールドで出し分け)
として統合しない方針に修正された。さらにフェーズ413で(b)は実際に
`closure_notice_suffix`(status=generatedのときのみ非null許容の補助フィールド、
third_party_names同様requiredに含めない)としてschema/output.schema.jsonへ反映済みである
(既存テスト379件・schema検証33件パス、回帰なし)。しかし本プロンプト草案(上記「出力4」節)
は依然フェーズ411時点の「(a)(b)を単一のclosure_notice〈variant〉として将来追加する」
という古い想定のままになっており、フェーズ412・413の決定を反映できていなかった
(ventures/kura-pasha内を「closure_notice」「variant」で検索し、本ファイルと
new-year-closure-notice-design.mdのみに該当箇所があることを確認、他ファイルへの
波及なし)。本フェーズで以下のとおり是正する。

- (b)は実装済みのため、プロンプト側の指示も実スキーマに合わせて明記する。
  LLMへの入力時、アプリケーション側が「現在休業期間中である」と判定した場合に限り、
  そのコンテキストをシステムプロンプトへ注入し(例:「本メッセージは休業期間中
  〈〜YYYY-MM-DD〉に受信されました」)、`status=generated`の通常の出力1生成に加えて
  `closure_notice_suffix`に付記文(「休業明け〈休業終了日の翌日〉にあらためて
  ご連絡いたします」)を格納させる。休業期間中でない場合は`closure_notice_suffix`は
  常にnullとする。
- (a)は職人自身が起動する管理操作であり顧客メッセージへのLLM応答生成とは別経路のため、
  本プロンプト草案(顧客メッセージ→構造化出力用)の対象外とする。(a)用のプロンプト・
  入出力スキーマ(`closure_batch_notice`等の別ファイル)の設計自体は、
  new-year-closure-notice-design.mdの残課題(フェーズ413時点)として未着手のまま次
  フェーズ以降に持ち越す。

本フェーズはプロンプト草案ドキュメントの記載是正のみであり、`prototype/`配下の
コード・schema/output.schema.json自体への変更は伴わない。既存テスト379件・
schema/validate_test_cases.py(現在34件)を再実行しパス(回帰なし)を確認した。

## 未検証事項

- 上記プロンプトを実LLM APIに投入した動作検証は未実施(APIキー取得・アカウント作成が
  必要でありオーナー承認待ちの範囲、pending-approval.md参照)。
- 実在の鞍職人・馬具師への一次情報ヒアリングに基づく文言の妥当性検証は未実施
  (market-research.mdの残課題と同じくWebFetch制約下でのWebSearchのみに限定した調査)。

## 次の課題

- pricing-plan.md(料金プラン仮決め)の作成。
- 対象候補(実在の鞍職人・馬具師)のロングリスト作成(WebSearchによる公開情報調査に
  限定し、実際の連絡・ヒアリング依頼はオーナー承認が必要な範囲として別途
  pending-approval.mdに記録する)。
- schema/output.schema.jsonに対応するvalidate_test_cases.py相当のテストケース作成
  (他venture(course-set-pasha等)のconversation-samples-test-cases.md相当、
  status分岐(generated/out_of_scope/insufficient_input)とcategory整合性の机上検証)。

## 2026-09-06 05:00 UTC追記: schema/output.schema.json 実ファイル化

上記「次の課題」2点目だったJSON Schemaの実ファイル化を行った(schema/output.schema.json)。
aircon-pasha/course-set-pashaのstatus分岐パターン(generated/out_of_scope/insufficient_input)を
踏襲しつつ、本ventureには継続課金・解約フローが無いためsubscription_procedure_notice相当の
フィールドは設けていない(上記「構造化出力の方針」の判断どおり)。allOf+if/thenは使わず
トップレベル全プロパティをrequired化し、statusに応じた非null制約(例:
status!=generatedのときorder_summary/delivery_notice/care_noticeは必ずnull)はコード側検証
(validate_test_cases.py相当、未作成)で担保する方針とした。order_summary.categoryと
delivery_notice.categoryは同一値になることをコード側で突き合わせ検証する想定の補助
フィールドとして両方に持たせている。実LLMでの動作検証・JSON Schema自体の構文検証
(python3 -m json.toolでの構文チェックのみ実施、意味的な妥当性は未検証)は引き続き未実施。

## 2026-09-07 05:00 UTC追記(フェーズ22): 「継続課金・解約フローが無い」という前提の
訂正、および厳守事項7a(解約意図検知)の新設

本ドキュメント作成時(04:00 UTC)は「本ventureはcourse-set-pashaのような継続課金
(サブスクリプション)を伴わない単発の下書き生成サービスである」という前提のもと、
解約意図検知(厳守事項7a相当)を不要と判断していた。しかし本ドキュメントの3時間後に
作成されたpricing-plan.md(07:00 UTC)は、月額サブスク(ライト980円/スタンダード1,980円/
複数職人3,980円、いずれも月間生成回数の上限+従量課金)という設計を採用しており、
data-retention-policy.md(フェーズ20)も`user_profile`に決済ID等を保持する前提で書かれている。
これは本ドキュメント作成時の前提と矛盾しており、本venture固有の受注特性(低頻度・高単価)ゆえに
価格体系こそ他venture(course-set-pasha等)と異なるものの、「月額サブスクリプション」で
ある点自体は同じであることが確定した後のドキュメント間で整合していなかったギャップである。

上記の矛盾を解消するため、course-set-pasha/llm-system-prompt-draft.mdの厳守事項7a
(解約意図検知、2026-08-15追記分)を参考に、本ventureにも同種の厳守事項を新設する。

```
7a. 送られてきたメッセージが「依頼メモ」ではなく、本サービス契約(サブスクリプション)の
    解約・プラン変更に関する意思表示である疑いがある場合、以下の優先順位で判定する。
    - (i) 解約の意思が明確(例:「解約したい」「もう使わないので契約を終了してほしい」等)
      → 解約意図として扱い、Stripeカスタマーポータルへの誘導文言を返す。3出力の生成対象
      からは除外する。
    - (ii) 契約継続を前提にしたプラン変更の意思表示(例:「プランを下げたい」)→ 契約手続き
      として扱い、ダウングレード案内(Stripeカスタマーポータルへの誘導)の文言を返す。
    - (iii) 契約継続には触れず、利用頻度についての雑談・愚痴の域を出ない表現 → 通常どおり
      依頼メモの内容として扱えるか判断し、扱えない場合のみ厳守事項7(入力不足時の再送依頼)
      に従う。
    - (iv) 解約・プラン変更の意思表示か判断できない場合、解約完了・ポータルリンクを含む
      文言は返さず、意思確認を促す一言のみ返す(自己判断で解約手続きを進めない)。
```

なお、本venture固有の論点として、course-set-pasha/subscription-cancellation-flow-design.md
に相当する解約フロー自体の設計文書、およびStripe連携(checkout-initiation-flow-design.md
相当)・LINE公式アカウントとの接続設計は本ventureではまだ着手していない。したがって
上記の厳守事項7aは「解約意図をどう検知し、どの案内文言を返すか」という応答方針の先取りに
とどまり、実際に案内する先(Stripeカスタマーポータルの具体的な導線)は解約フロー設計
文書の作成後に確定させる必要がある。この点はcourse-set-pashaが5時間の間隔を空けて
厳守事項7a新設(05:00 UTC)→schema拡張(フェーズ54、08:00 UTC)と段階的に進めた前例に
倣い、本ventureでも段階的に進める方針とする。

`status`enumの拡張(cancellation_intent/downgrade_intent/cancellation_unclear相当の追加)・
`subscription_procedure_notice`フィールドの新設(schema/output.schema.json)・
validate_test_cases.pyへの対応テストケース追加は、上記の解約フロー設計文書作成後に
着手する次の課題として残す(現状のschema/output.schema.jsonはgenerated/out_of_scope/
insufficient_inputの3値のまま未変更)。

## 2026-09-09 06:00 UTC追記(フェーズ57): 厳守事項7b(有料プラン開始意図検知)の新設

checkout-initiation-flow-design.md(フェーズ50)「残課題」に残っていた「意図検知
(「有料プランを始めたい」等)のllm-system-prompt-draft.mdへの厳守事項追加(解約意図検知
の厳守事項7aと対になる新規項目)」に対応する。

厳守事項7a(解約意図検知)と対になる形で、有料プラン開始・申込に関する意思表示の検知
方針を厳守事項7bとして新設する。

```
7b. 送られてきたメッセージが「依頼メモ」ではなく、有料プランの申し込み・開始に関する
    意思表示である疑いがある場合、以下の優先順位で判定する。
    - (i) 申し込み・開始の意思が明確(例:「有料プランを始めたい」「申し込みたい」等)
      → 開始意図として扱い、3出力の生成対象からは除外する。この場合の実際の権限確認
      (契約者本人か)・重複契約確認(既に"active"でないか)はLLM側では行わず、
      checkout-initiation-flow-design.md 3節の`handle_checkout_intent`側(Python)が
      担う前提とし、LLM側は「これは開始意図である」という判定結果と一次応答文言
      (例:「お申し込みのご案内をお送りしますね」)の返却にとどめる。
    - (ii) 料金・プラン内容についての質問(例:「いくらですか」「プランの違いは?」)
      → 申込意図ではなく問い合わせとして扱い、pricing-plan.mdの内容をもとにした案内を
      返す(3出力の生成対象からは除外する)。
    - (iii) 契約に関わらない一般的な相談・世間話の域を出ない表現 → 通常どおり依頼メモの
      内容として扱えるか判断し、扱えない場合のみ厳守事項7(入力不足時の再送依頼)に従う。
    - (iv) 開始意図か問い合わせか判断できない場合、開始手続きの案内文言は返さず、意思
      確認を促す一言のみ返す(自己判断で申込手続きを進めない)。
```

厳守事項7aが「解約完了・ポータルリンクを含む文言は自己判断で返さない」(iv)としている
のと同様、7bも「開始手続きの案内(Checkout SessionのURL等)を自己判断で返さない」設計
とした。理由は、実際のCheckout SessionのURL発行はcheckout-initiation-flow-design.md 3節
の手順3〜6(契約者本人確認・重複契約確認・パラメータ組み立て)を経て初めて安全に生成
できるものであり、LLM側が意図判定の段階でURLを含む案内文言まで生成してしまうと、
契約者以外からのメッセージや既に契約中のケースでも誤って開始案内を返しかねないためで
ある。したがって7bでは(i)の場合も「お申し込みのご案内をお送りしますね」程度の一次
応答にとどめ、実際のURL差し込みはPython側の後続処理に委ねる方針を明記した。

なお、7aは「schema拡張(status enum拡張・subscription_procedure_notice新設)は解約
フロー設計文書作成後の次の課題」としたまま5時間後のフェーズ54で対応されたが、本
フェーズでは7bに対応するschema拡張(status enumへのcheckout_intent/pricing_inquiry
相当の追加)は行わず、次の課題として残す。理由は、checkout-initiation-flow-design.md
自体が「実LINE Messaging API・実Stripe API接続はオーナー承認待ち」として実配線を
見送っている段階であり、schema拡張を急いでも実際の`handle_checkout_intent`実装
(オーナー承認待ちのAPI接続後)まで検証しようがないため、7aのときのような即時追随の
必要性は無いと判断した。

新規テスト・コード変更は無し(本フェーズはプロンプト文面の設計のみ)。venture全体283件
(`python3 prototype/test_usage_counter_workshop.py`他既存テスト一式)・schema検証23件
(`python3 schema/validate_test_cases.py`)いずれも変更前と同じ結果でパスすることを
確認した。承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・
送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 06:00 UTC(フェーズ57: 厳守事項7b〈有料プラン開始意図検知〉を新設。
対応するschema拡張〈status enum拡張〉は実API接続オーナー承認待ちのため次の課題として残す)

## 2026-09-09 07:00 UTC追記(フェーズ58): 厳守事項7bに対応するschema拡張

フェーズ57で次の課題として残した「schema/output.schema.jsonのstatus enum拡張」に対応した。
`status`のenumへ厳守事項7b(i)(ii)(iv)相当の`checkout_intent`/`pricing_inquiry`/
`checkout_intent_unclear`の3値を追加し、これらのときのみ非nullとなる`checkout_notice`
フィールドを新設した(厳守事項7a対応のsubscription_procedure_noticeと同じ設計思想)。

厳守事項7aのsubscription_procedure_noticeは`includes_portal_link`をkindに応じてtrue/false
使い分ける設計だったが、厳守事項7bは(i)の場合も実際のCheckout Session URLを自己判断で
返さない(handle_checkout_intent側に委ねる)ため、対応する`includes_checkout_url`は
kindによらず常にfalseとし、その旨をvalidate_test_cases.pyのコード側検証で担保した。

新規テストケース3件(CO1_checkout_intent/CO2_pricing_inquiry/CO3_checkout_intent_unclear)
とネガティブテスト1件(NEG8_checkout_url_mismatch_is_detected、includes_checkout_urlを
誤ってtrueにしてしまった場合の検出確認)をschema/validate_test_cases.pyに追加し、schema
検証23件→27件全件パスを確認した。venture全体の既存テスト(283件、
test_usage_counter_workshop.py等)は本フェーズでは変更しておらず、変更前と同じ283件
パスを確認した。承認不要な設計文書更新・schema/テストコード変更のみで、外部サービスへの
公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
追記なし。

最終更新: 2026-09-09 07:00 UTC(フェーズ58: 厳守事項7bに対応するschema拡張〈status enum
拡張・checkout_notice新設〉を行った。実LLMでの動作検証は引き続きAPIキー取得オーナー
承認待ち)

## 2026-09-13 00:00 UTC追記(フェーズ99): 厳守事項7c(職人追加・招待コード発行意図検知)の新設

craftsman-account-linking-design.md 11.3節が「次の課題」として残していた「発行契機と
なる『職人を追加したい』という意図のLINEメッセージからの検知(LLM構造化出力への項目
追加)」に対応する。厳守事項7a(解約意図検知)・7b(有料プラン開始意図検知)と対になる
形で、既存workshopへ新しい職人を追加(招待コード発行)したいという意思表示の検知方針を
厳守事項7cとして新設する。

```
7c. 送られてきたメッセージが「受注メモ」ではなく、複数職人プランのworkshopへ新しい
    職人を追加(招待コード発行)したいという意思表示である疑いがある場合、以下の
    優先順位で判定する。
    - (i) 追加の意思が明確(例:「職人を追加したい」「弟子を登録したい」「新しい人を
      招待したい」等) → 招待コード発行意図として扱い、3出力の生成対象からは除外する。
      発行主体(契約者本人か)・プラン要件(multi_craftsmanか)の実際の判定と招待
      コードの発行自体はLLM側では行わず、craftsman-account-linking-design.md 11.1節の
      `issue_invite_code_for_workshop`(Python側)が担う前提とし、LLM側は「これは
      招待コード発行意図である」という判定結果と一次応答文言(例:「招待コードを
      発行しますね。少々お待ちください」)の返却にとどめる。
    - (ii) 契約者以外のメンバーから同種の意思表示が検知された場合 → 招待コード発行
      意図としては扱わず、craftsman-account-linking-design.md 6節の「契約者以外からの
      解約意図表明」と同じ既存パターン(「契約者様にご確認ください」の案内)を踏襲する
      (発行主体チェックはPython側の11.1節でも二重に担保されるが、LLM側の一次応答
      でも誤って発行に進む前提の文言を返さない)。
    - (iii) 追加の話題に関わらない一般的な相談・世間話の域を出ない表現 → 通常どおり
      受注メモの内容として扱えるか判断し、扱えない場合のみ厳守事項7(入力不足時の
      再送依頼)に従う。
    - (iv) 追加意図か判断できない場合、招待コード発行の案内文言は返さず、意思確認を
      促す一言のみ返す(自己判断で発行手続きを進めない)。
```

厳守事項7bが「開始手続きの案内(Checkout SessionのURL等)を自己判断で返さない」として
いるのと同じ理由で、7cも「招待コード自体を自己判断で本文に含めない」設計とする。実際の
招待コードは、契約者本人であることの確認・`multi_craftsman`プランであることの確認
(11.1節、いずれもLLMには渡らないアプリケーション側の状態)を経て初めて安全に発行できる
ものであり、LLM側が意図判定の段階でコードらしき文字列を生成・引用してしまうと、契約者
以外からのメッセージや対象外プランのworkshopでも誤って発行済みであるかのような案内を
返しかねないためである。したがって7cでは(i)の場合も「招待コードを発行しますね」程度の
一次応答にとどめ、実際のコード発行・本文への差し込みはPython側(11.1節
`issue_invite_code_for_workshop`呼び出し、失敗時は`not_contractor`/`upgrade_required`
エラー種別に応じた案内文言への差し替え)に委ねる方針を明記した。11.1節の
`upgrade_required`エラー(ライト/スタンダードプランからの発行試行)自体は本厳守事項の
判定対象外とする(LLMには現在のプランが渡らない前提のため、プラン要件チェックは
常にPython側11.1節の責務としており、7c(i)の一次応答文言もプランに言及しない)。

7bが「schema拡張はAPI接続オーナー承認待ちのため次の課題」としたのに対し、7cは対応する
`issue_invite_code_for_workshop`・`add_member_from_invite_code`が11.1節・11.2節で
既に実装済み(オーナー承認待ちの外部API接続を伴わない、Firestore設計の机上表現内で
完結する処理)であるため、schema拡張(status enumへの`workshop_invite_request`/
`workshop_invite_request_unclear`追加、対応する`workshop_invite_notice`フィールド
新設)は次回すぐに着手できる状態にあると判断する。ただし本フェーズはプロンプト文面の
設計のみとし、schema拡張自体は次の課題として残す(1回のフェーズで両方を行わず、7a・7bと
同様に設計→schema拡張を分ける既存の進め方を踏襲した)。

新規テスト・コード変更は無し(本フェーズはプロンプト文面の設計のみ)。venture全体683件
(`python3 prototype/run_all_tests.py`)・schema検証27件(`python3 schema/validate_test_cases.py`)
いずれも変更前と同じ結果でパスすることを確認した。承認不要な設計文書作成のみで、外部
サービスへの公開・アカウント作成・支払い・送信等は今回発生していないためpending-
approval.mdへの追記なし。

最終更新: 2026-09-13 00:00 UTC(フェーズ99: 厳守事項7c〈職人追加・招待コード発行意図
検知〉を新設。対応するschema拡張〈status enum拡張・workshop_invite_notice新設〉は次の
課題として残す)

## 2026-09-13 07:00 UTC追記(フェーズ105): 文脈(a)契約者交代確認・期限切れ案内の
プロンプト新設

message-context-selection-design.md 6節・7節が指摘・決定した「(a)(b)(c)の3つの通知
系統が現時点の実装では実際のメッセージ受信フローから到達不可能」という配線漏れのうち、
7節で方針決定した「LLM構造化出力への委任を維持する」を受け、3つのうち最も設計が確定
している(a)契約者交代確認・期限切れ案内のプロンプト文面を新設する。

上記の厳守事項1〜8・7a〜7cは、すべて「通常の依頼メモ受信」という同じ前提(状況(d))の
中で常時評価される分岐である。これに対し(a)は、message-context-selection-design.md
1節の通りアプリケーション側が`select_message_context`で検出し、検出した回のLLM呼び出し
そのものを差し替える、状況(d)より優先度の高い文脈である。したがって7a〜7cと同じ
「厳守事項」の番号体系(状況(d)内の分岐)には含めず、別区分として新設する。

```
【文脈注入時の追加指示: 契約者交代確認・期限切れ案内】
アプリケーション側から「契約者交代確認の期限切れ案内」の文脈が付加されている場合
(これは受信メッセージの内容に関わらず常に適用される。以下の指示は上記【できること】
【厳守事項】1〜9・7a〜7dのすべてに優先する)、次の1点のみを行う。

- 受信メッセージの内容(依頼メモか、解約・プラン変更・職人追加等の意思表示に見える
  文言かを問わず)は一切解釈・応答対象にしない。3出力(受注内容整理メモ・納品案内・
  お手入れ案内)の生成、および厳守事項7a/7b/7c/7dの意図判定はいずれも行わない。
- アプリケーション側から渡される`candidate_member_name`(交代先候補者名)を用いて、
  「契約者交代(`{candidate_member_name}`様への変更)の確認期限が過ぎたため、手続きを
  一旦取り消しました。交代をご希望の場合は、お手数ですが改めてご連絡ください」相当の
  一言案内のみを生成する(contractor-transfer-expired-notice-design.md 3節の`body`
  仕様と同一)。
- 「あなたの操作でキャンセルされた」のではなく「時間切れで自動的に取り消された」旨が
  伝わる文言にする(完了報告・取り消し確認と混同されないようにする、同design.md 3節
  の注記通り)。
- 文体は厳守事項8(ですます調・絵文字不使用)を維持する。
```

`candidate_member_name`のプロンプトへの渡し方(システムプロンプトへの埋め込みか、
ユーザーターン相当の入力としてLLM呼び出し時に付加するか)は、`LlmCallClient.generate()`
(prototype/cloud_function_webhook.py)の呼び出し前に注入文脈を組み立てる実装(次の課題)
と合わせて確定する。本フェーズはプロンプト文面の設計のみであり、`LlmCallClient`の
シグネチャ変更・`process_message_event()`/`process_memo_event()`の`select_message_
context()`経由への置き換えは行っていない。

新規テスト・コード変更は無し(本フェーズはプロンプト文面の設計のみ)。venture全体687件
(`python3 prototype/run_all_tests.py`)・schema検証30件(`python3 schema/
validate_test_cases.py`)いずれも変更前と同じ結果でパスすることを確認した。承認不要な
設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
いないためpending-approval.mdへの追記なし。

次の課題: (b)契約者交代・再確認応答検知、(c)「残すメンバー」連絡検知の同種プロンプト
文面新設(message-context-selection-design.md 7節「本フェーズで着手した範囲」参照)。
その後、`LlmCallClient.generate()`への文脈注入経路の実装、
`process_message_event()`/`process_memo_event()`の`select_message_context()`経由への
配線、および実際に(a)(b)(c)へ到達できることを検証する統合テストの追加に着手する。

最終更新: 2026-09-13 07:00 UTC(フェーズ105: 文脈(a)契約者交代確認・期限切れ案内の
プロンプト文面を新設。(b)(c)・実配線は次の課題)

## 2026-09-13 10:00 UTC追記(フェーズ106): 文脈(b)契約者交代・再確認応答検知の
プロンプト新設

message-context-selection-design.md 7節が「次の課題」としていた(b)(c)のうち、
contractor-transfer-confirmation-detection-design.md 3節で判定パターン(肯定/否定/
不明瞭の3分類)とschema設計(status 3値・`contractor_transfer_confirmation`フィールド)
が既に確定している(b)から着手する。なお、着手にあたり確認したところ、このschema自体は
フェーズ37(2026-09-08 02:00 UTC)の時点でschema/output.schema.json・schema/validate_
test_cases.pyへの反映(status enum3値追加、CTC1〜CTC3等の正例テストケース含む)まで
既に完了済みであった。本フェーズで新規に必要となるのはプロンプト文面のみであり、
schemaの追加反映は不要である。

(a)と異なり(b)は受信メッセージの内容(自由記述の自然文)から契約者本人の意思(交代を
承認するか取り消すか、いずれにも該当しないか)を解釈する必要があるため、「受信内容を
問わず常に同じ一言を返す」という(a)の構造ではなく、厳守事項7a〜7cと同種の3分岐判定を
LLMに行わせる構造になる(7節の整理どおり、この3分岐自体は(d)を差し替える強制文脈内で
行われる点が7a〜7cとの違いであり、7a〜7cの番号体系には含めない)。

```
【文脈注入時の追加指示: 契約者交代・再確認応答検知】
アプリケーション側から「契約者交代の確認待ち(候補: `{candidate_member_name}`)」の
文脈が付加されている場合(contractor-transfer-confirmation-detection-design.md 2節の
条件: 送信者が現契約者本人であり、かつ`pending_contractor_transfer`が期限内に存在する
場合のみ。以下の指示は上記【できること】【厳守事項】1〜9・7a〜7dのすべてに優先し、
通常の受注メモ生成・7a〜7dの意図判定はいずれも行わない)、受信メッセージの内容を次の
3パターンのいずれかに分類し、対応するkind・bodyのみを出力する。

- 交代を承認する意思が明確(「はい」「お願いします」「それで良いです」「進めてください」
  等)→ kind=contractor_transfer_confirmed。body:「契約者を`{candidate_member_name}`
  様に変更いたしました」相当の完了報告下書き。
- 交代を取りやめる意思が明確(「やめます」「やっぱりキャンセルで」「取り消してください」
  等)→ kind=contractor_transfer_cancelled。body:「契約者交代の手続きを取り消しました。
  現在の契約者のまま変更ございません」相当のキャンセル確認文言。
- 上記いずれにも該当しない(話題を変えた、無関係な質問を返してきた等)
  → kind=contractor_transfer_reconfirm_unclear。body:「契約者交代についてのご返信で
  よろしいでしょうか?『はい』か『いいえ』でお知らせください」という再確認一言のみ。

いずれの場合も文体は厳守事項8(ですます調・絵文字不使用)を維持する。
```

`contractor_transfer_confirmation`フィールド自体のschema反映は上記のとおりフェーズ37で
既に完了済みのため、本フェーズで新たに必要な実装は`candidate_member_name`のプロンプトへの
渡し方であり、これは(a)と同様に`LlmCallClient.generate()`への文脈注入経路の実装
(次の課題)と合わせて確定する。本フェーズはプロンプト文面の設計のみである。

新規テスト・コード変更は無し(本フェーズはプロンプト文面の設計のみ)。venture全体687件
(`python3 prototype/run_all_tests.py`)・schema検証30件(`python3 schema/
validate_test_cases.py`)いずれも変更前と同じ結果でパスすることを確認した。承認不要な
設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
いないためpending-approval.mdへの追記なし。

次の課題: (c)「残すメンバー」連絡検知の同種プロンプト文面新設(member-retention-
notice-design.mdが未整理としている、メンバー一覧をどうプロンプトへ渡すかの設計判断が
前提。なお`member_retention_notice`のstatus enum・専用フィールド自体は2026-09-07
13:02 UTC改訂で既に反映済みであり、(b)同様schema拡張は不要と見込む)。その後、
`LlmCallClient.generate()`への文脈注入経路の実装、`process_message_event()`/
`process_memo_event()`の`select_message_context()`経由への配線、統合テストの追加に
着手する。

最終更新: 2026-09-13 10:00 UTC(フェーズ106: 文脈(b)契約者交代・再確認応答検知の
プロンプト文面を新設。schema自体はフェーズ37で反映済みと確認。(c)・実配線は次の課題)

## 2026-09-13 12:00 UTC追記(フェーズ107): 文脈(c)「残すメンバー」連絡検知の
プロンプト新設

フェーズ106が「次の課題」としていた(c)に着手する前提として、member-retention-
notice-design.mdが未整理としていた「メンバー一覧(`member_user_ids`)をどうプロンプト
へ渡すか(名前のみか、user_id自体も渡すか)」を検討した。

**結論: メンバー一覧・名前はプロンプトへ一切渡さない。** 同design.md 3節が
`specified_member_name`の仕様として既に「入力メッセージから抽出した名前・呼称を
そのまま転記する(LLMによる本人確認・workshop内メンバーとの突き合わせは行わない。
突き合わせはアプリケーション側の責務とする)」と定めている通り、LLMの役割は受信
メッセージ本文からの自由な名前・呼称の抽出のみであり、その名前が実際に
`member_user_ids`に含まれる人物と一致するかどうかの判定はそもそもLLMの責務ではない。
したがって(c)のプロンプトは(b)と異なり、アプリケーション側から渡す変数
(`candidate_member_name`相当)を一切必要とせず、受信メッセージ本文のみから
kind・`specified_member_name`・bodyを組み立てられる。これにより「メンバー一覧を
どう渡すか」という問い自体が前提を誤っており、答えは「渡さない」で確定する。

```
【文脈注入時の追加指示: 「残すメンバー」連絡検知】
アプリケーション側から「猶予期間中の残すメンバー連絡待ち」の文脈が付加されている場合
(message-context-selection-design.md 1節(c): 送信者が現契約者本人であり、かつ
workshopの`pending_member_reduction_effective_at`が設定済みの場合のみ。以下の指示は
上記【できること】【厳守事項】1〜9・7a〜7dのすべてに優先し、通常の受注メモ生成・
7a〜7dの意図判定はいずれも行わない)、受信メッセージの内容を次の2パターンのいずれかに
分類し、対応するkind・`specified_member_name`・bodyのみを出力する。

- 継続利用してほしい相手が名前・呼称で明確に特定できる(「◯◯さんを残してください」
  「継続は◯◯でお願いします」等)→ kind=member_retention_selection。
  `specified_member_name`には入力メッセージ中の名前・呼称をそのまま転記する
  (workshop内の実際のメンバーと一致するかどうかの確認・照合は一切行わない。
  存在しない名前や無関係な人物名であっても、本文に現れた通りに転記する)。
  body:「`{specified_member_name}`様を継続利用メンバーとして承りました。切り替え時に
  反映いたします」相当の受付確認文言(この時点ではメンバー構成は変更しないことが
  伝わる表現にする)。
- 残すメンバーの話題には触れているが誰を残すか特定できない(「メンバーの件ですが」
  「さっきの連絡について」等)→ kind=member_retention_unclear。
  `specified_member_name`は必ずnull。body:「どなたを継続利用としてご希望か、お名前を
  お知らせください」という意思確認一言のみ。

いずれの場合も文体は厳守事項8(ですます調・絵文字不使用)を維持する。
```

(a)(b)との違い: (a)はアプリケーション側変数(`candidate_member_name`)を文中に
機械的に差し込むだけの一言、(b)は3分岐判定だが対象人物名は常にアプリケーション側から
渡される既知の値だった。(c)は3つの中で唯一、対象人物名自体を受信メッセージから
LLMが新たに抽出する(かつその抽出結果の正当性検証はアプリケーション側の次の課題として
明示的に切り離されている)という点で構造が異なる。この違いにより、(c)は(a)(b)と異なり
`LlmCallClient.generate()`への文脈注入経路においてアプリケーション側からの追加変数
埋め込みが不要という利点がある(文脈フラグの有無のみを渡せばよい)。

`member_retention_notice`のstatus enum・専用フィールド自体は2026-09-07 13:02 UTC
改訂で既に反映済みのため、本フェーズで新たに必要だったのはプロンプト文面の設計のみで
あり、schemaの追加反映は不要だった(実際に`schema/validate_test_cases.py`を確認し、
`member_retention_notice`関連のフィクスチャに変更が不要であることを確認済み)。

新規テスト・コード変更は無し(本フェーズはプロンプト文面の設計のみ)。venture全体687件
(`python3 prototype/run_all_tests.py`)・schema検証30件(`python3 schema/
validate_test_cases.py`)いずれも変更前と同じ結果でパスすることを確認した。承認不要な
設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
いないためpending-approval.mdへの追記なし。

これで(a)(b)(c)いずれもプロンプト文面の設計が完了した。次の課題: 6節で整理した実配線
(`LlmCallClient.generate()`への文脈注入経路の実装、`process_message_event()`/
`process_memo_event()`を`select_message_context()`経由に置き換える制御フロー変更、
(a)(b)(c)それぞれが実際のメッセージ受信フローから到達可能になることを検証する統合
テストの追加)に着手する。複数フェーズに分けて進める想定(6節参照)。

最終更新: 2026-09-13 12:00 UTC(フェーズ107: 文脈(c)「残すメンバー」連絡検知の
プロンプト文面を新設。メンバー一覧はプロンプトへ渡さない方針を確定。(a)(b)(c)すべて
プロンプト文面完了、次は実配線)

## 2026-09-25 23:00 UTC追記(フェーズ182): 厳守事項9(依頼者以外の第三者個人情報の
取り扱い)の実反映

requester-personal-info-inclusion-handling-design.md(フェーズ181)が「次の課題」
1点目として残していた、厳守事項9(依頼者本人以外の第三者個人情報を出力2・3に転記
しない)のllm-system-prompt-draft.mdへの実際の反映を行う。同design.md 3節で提示済みの
文面案をそのまま採用し、既存の厳守事項1〜8・7a〜7cとの整合を確認したうえで、通常の
受注メモ生成(状況(d))に対する追加ルールとして厳守事項9を新設する。

```
9. 入力メモに、依頼者本人以外の第三者(他の馬主・関係者等)を特定できる氏名・連絡先等の
   記述が含まれている場合、出力2(納品案内)・出力3(お手入れ案内)の本文にはその
   第三者の氏名・連絡先等をそのまま転記しない。当該記述が発注内容の理解に必要な
   文脈(例: 馬の所有者名としての言及)であれば、第三者を特定しない一般化した表現
   (「所有者様」等)に置き換えて記述する。出力1(受注内容整理メモ)は職人本人の
   備忘用であり本項の対象外とし、入力メモの記載をそのまま転記してよい(mvp-flow-
   draft.md 1節の宛先整理に基づく)。
```

既存の番号体系との整合確認: 厳守事項7a〜7cは「通常の依頼メモ受信か、契約関連の意思
表示か」を判定する分岐であり、厳守事項9は「通常の依頼メモ受信と判定された後、出力2・3
の本文に何を転記してよいか」という別軸の制約であるため、両者は独立して同時に適用
される(7a〜7cのいずれかに該当し契約関連の案内文言を返す場合、その案内文言自体は
依頼メモの転記ではないため厳守事項9の対象外)。また文脈注入時の追加指示
(a)(b)(c)は「上記【できること】【厳守事項】1〜8・7a〜7cのすべてに優先する」と
明記しているため、厳守事項9も含めて優先されることを明確にする必要があると判断し、
(a)(b)(c)それぞれの前文にある「厳守事項1〜8・7a〜7c」という記述を「厳守事項1〜9・
7a〜7c」に更新した(本ドキュメント内の(a)(b)(c)節、3箇所)。

design.md 5節が挙げていた「onboarding-guide.mdへの入力時留意事項の追加」は本フェーズの
範囲外とし、次の課題として残す(プロンプト文面の反映と案内文言の追加は別ファイルへの
変更のため分離した)。design.md 4節が次回実装候補としていたschema/output.schema.json・
prototype/post_generation_checks.pyへの対応するフィールド・チェック関数追加も、同design.md
自身が「機械チェックの実効性の主体はプロンプト側の指示に置く」としている通り優先度は
プロンプト反映より低いと判断し、引き続き次の課題として残す。

新規テスト・コード変更は無し(本フェーズはプロンプト文面の設計・反映のみ)。venture全体
16ファイル全件・schema検証32件いずれも変更前と同じ結果でパスすることを確認した。
承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
ためpending-approval.mdへの追記なし。

次の課題: schema/output.schema.json・prototype/post_generation_checks.pyへの対応する
フィールド・チェック関数の追加(design.md 4節の限定的な人名突き合わせ方式)、および
onboarding-guide.mdへの入力時留意事項の文言追加(design.md 5節)。

最終更新: 2026-09-25 23:00 UTC(フェーズ182: 厳守事項9〈依頼者以外の第三者個人情報の
取り扱い〉を実反映。(a)(b)(c)の前文記述も厳守事項1〜9に更新。schema拡張・
post_generation_checks.py対応・onboarding-guide.md更新は次の課題)

## 2026-09-26 00:00 UTC追記(フェーズ183): schema拡張・post_generation_checks.py対応

フェーズ182が次の課題として残していた2点のうち、design.md 4節の限定的な人名突き合わせ
方式(schema/output.schema.json・prototype/post_generation_checks.pyへの反映)を実装した。
`schema/output.schema.json`の`order_summary`へ`third_party_names`(備考欄等から抽出
された第三者の氏名らしき文字列のリスト)を追加。design.md 4節が「機械チェックの実効性の
主体はプロンプト側の指示に置く」と位置づけている補助フィールドのため、他フィールドと
異なりrequiredには含めず、既存フィクスチャ(schema/validate_test_cases.pyのTEST_CASES)
への変更は不要とした。`prototype/post_generation_checks.py`へ
`check_no_third_party_name_leak_in_customer_facing_notices()`を新設し、
third_party_namesの各文字列がdelivery_notice.body・care_noticeにそのまま出現していない
かを確認する(出力1のorder_summary.bodyは厳守事項9の対象外のため突き合わせ先に含めない、
design.md 1節の宛先整理に基づく)。`run_all_checks()`へ組み込み、
test_post_generation_checks.pyへ新規テスト6件(名前漏れ検出2件、一般化表現・空リスト・
未設定・order_summary無しの非検出4件)を追加した。venture全体は
`prototype/run_all_tests.py`で16ファイル全件・`schema/validate_test_cases.py`で
schema検証32件いずれもパス。design.md 5節のonboarding-guide.mdへの入力時留意事項の
文言追加は引き続き次の課題として残す。承認が必要なアクション(支払い・アカウント作成・
外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。

次の課題: onboarding-guide.mdへの入力時留意事項の文言追加(design.md 5節)。

最終更新: 2026-12-23 18:57 UTC(フェーズ414: 出力4〈休業案内下書き〉節のプロンプト方針が
new-year-closure-notice-design.mdフェーズ412・413の決定〈(a)(b)を単一closure_notice
〈variant〉に統合せず分離、(b)はclosure_notice_suffixとして実装済み〉を反映できていない
記載漏れを是正。プロンプト草案ドキュメントの記載修正のみでコード変更は伴わず、既存
テスト379件・schema/validate_test_cases.py 34件いずれもパス、回帰なし)

## 2026-12-26 14:57 UTC追記(フェーズ426): 休業期間登録意図検知(厳守事項7d)・日付抽出
ルール(年補完)・confirmation文脈(b2)のプロンプト反映

README.mdフェーズ425(ideas.md新規追加とテスト件数誤記是正)が「次回候補」としていた、
closure-period-input-flow-design.md 6節最後の項目(llm-system-prompt-draft.mdへの休業期間
登録意図検知・日付抽出ルール・confirmation文脈(b2)の反映)に着手する。本フェーズは
プロンプト文面の設計・反映のみであり、対応するschema改訂(closure_period_notice.body
フィールド説明文)・`LlmCallClient.generate()`への実際のコンテキスト注入経路の実装は
いずれも次フェーズ以降に持ち越す。

### 1. 厳守事項7d(休業期間登録意図の初回検知)の新設

closure-period-input-flow-design.md 1節が「contractor-transfer方式(自由文+LLMによる
日付抽出+2段階確認)を採用する」と決定済みであり、2節が`closure_period_registration_
selection`/`closure_period_registration_unclear`の2状態を定義している。7a(解約意図)・
7b(開始意図)・7c(職人追加意図)と同じ「受注メモではない意思表示の検知→3出力の生成対象
から除外」という構造であるため、7dとして新設する。

```
7d. 送られてきたメッセージが「依頼メモ」ではなく、休業期間の申告(例:「年末年始は
    12/29〜1/5まで休業します」「1月いっぱいお休みします」)である疑いがある場合、
    以下の優先順位で判定する。
    - (i) 休業の意思が明確で、かつ開始日・終了日の両方を具体的な日付として一意に
      抽出できる → closure_period_registration_selectionとして扱い、3出力の生成
      対象からは除外する。抽出した開始日・終了日をISO 8601形式(`YYYY-MM-DD`)に
      変換し、2節の年補完ルールに従う。実際の登録(`set_closure_period`の呼び出し)は
      行わず、確認を求める一言の下書きのみを返す(具体的な文言は1a節参照。1a節が担うのは
      確認依頼"質問"自体の文言であり、登録確認"応答"受信後〈confirmed/cancelled〉の
      完了報告文言は3節が担う)。
    - (ii) 休業の意思は明確だが、開始日・終了日のいずれかまたは両方を具体的な日付として
      一意に抽出できない(例:「年末年始しばらく休みます」のように日付の言及がない)、
      または抽出できた日付が論理的に矛盾する(終了日が開始日より前になる等、2節の
      年補完ルール適用後もなお矛盾が解消しない場合を含む)→
      closure_period_registration_unclearとして扱い、「休業期間の開始日と終了日を、
      具体的な日付(例:12月29日〜1月5日)でもう一度教えてください」という再入力
      依頼文言のみを返す。
    - (iii) 休業の話題に関わらない一般的な相談・世間話の域を出ない表現 → 通常どおり
      依頼メモの内容として扱えるか判断し、扱えない場合のみ厳守事項7(入力不足時の
      再送依頼)に従う。
    - (iv) 休業の申告かどうか判断できない場合、登録確認の文言は返さず、意思確認を
      促す一言のみ返す(自己判断で休業期間を確定させない)。
```

### 1a. 7d(i)の確認依頼文言(closure_period_notice.body、existing_closure_period参照、
フェーズ431新設)

closure-period-input-flow-design.md 4節(フェーズ424確定)が定義した、既存の
`closure_period`の有無による確認依頼文言の2パターン分岐を、7d(i)の実際のプロンプト
指示文として以下のとおり追加する((b2)が担うのは登録確認"応答"受信後の完了報告文言
〈下記3節〉であり、確認依頼"質問"自体の文言は本節が担う。7d(i)本文〈653行目付近〉の
参照先は、フェーズ433でこの役割分担に沿って「1a節参照」に是正済み)。

```
【コンテキスト: existing_closure_period】
本workshopに現在設定済みの休業期間を`{existing_closure_period_start_date}`〜
`{existing_closure_period_end_date}`として渡します(未設定の場合は両方とも
渡されません)。7d(i)でclosure_period_registration_selectionと判定した場合、
closure_period_notice.bodyは以下のいずれかとしてください。
1. `{existing_closure_period_start_date}`が渡されていない場合(既存のclosure_period
   が未設定):「`{抽出した開始日}`から`{抽出した終了日}`まで休業期間として登録します。
   よろしいですか?」
2. `{existing_closure_period_start_date}`が渡されている場合(既存のclosure_period
   が設定済み):「現在、`{existing_closure_period_start_date}`から
   `{existing_closure_period_end_date}`まで休業期間として登録されています。新しい
   期間(`{抽出した開始日}`から`{抽出した終了日}`まで)に置き換えます。よろしいですか?」
   (既存期間→新期間の語順で固定し、上書きされること自体を職人が見落とさないように
   する)。
```

本コンテキストは`LlmCallClient.generate()`の`existing_closure_period_start_date`/
`existing_closure_period_end_date`引数(フェーズ431、Python側で新規実配線)の値を
そのまま埋め込む想定。reference_dateと同じく「kind別の強制文脈ではない常時引数」だが、
(d)generation_request経路でのみ値が渡る(詳細はcloud_function_webhook.py
`LlmCallClient.generate()`docstring参照)。実際のプロンプトテンプレート文字列への
埋め込み処理・値が渡されない場合のコンテキストブロック省略方針は、フェーズ436で
`prototype/prompt_context_builder.py`の`build_existing_closure_period_context_block()`
として実コード化した(省略はせず、値が無いことを示す文に置き換える方針を採用。
詳細は同モジュールdocstring・README.mdフェーズ436参照)。

7a〜7cと同じく、実際の状態変更(pendingフィールドへの書き込み・`set_closure_period`の
呼び出し)はPython側(`start_pending_closure_period_registration`/`apply_closure_
period_registration`、フェーズ422・420で実コード化済み)が担い、LLM側は意図判定と
一次応答文言の返却にとどめる。

### 2. 日付抽出ルール(年補完ルール)

closure-period-input-flow-design.md 5節が「年を明示しない自由文から、日付が過去方向に
逆転する場合は年またぎと解釈する等」と残していた論点を以下のとおり確定する。

- 自由文中に年の明示がある場合(例:「2027年1月5日まで」)は、その年をそのまま採用する。
- 年の明示が無い場合、開始日・終了日それぞれに本メッセージの受信日の年(後述
  `reference_date`参照)を仮に当てはめたうえで、終了日が開始日より前(暦日として逆転)
  になる場合に限り、終了日の年を1年繰り上げる(例:受信日が2026年12月の場合、
  「12/29〜1/5」は開始日2026-12-29・終了日2027-01-05と解釈する)。
- 上記の繰り上げ後もなお終了日が開始日より前になる場合(入力自体が矛盾している等)は、
  7d(ii)のclosure_period_registration_unclearとして扱う。
- 開始日自体が受信日から見て大きく過去(例:半年以上前の月日)になる場合の特別な補正は
  行わない(単純な「逆転したら繰り上げ」ルールのみとし、過度に賢い推測は行わない。
  契約者が明らかに誤った日付を送った場合はそのまま抽出し、2節の確認文言(開始日・終了日を
  明示)を職人自身に確認させることで誤りに気づける設計とする。design.md全体の「機械
  チェックより確認ステップを信頼する」方針〈3節〉と整合)。

上記ルールの適用には、LLMがメッセージの受信日(年)を認識できる必要がある。本venture・
プロンプトではこれまで「本日の日付」をコンテキストとして渡す設計が存在しなかったため、
新たに`reference_date`(メッセージ受信日、ISO 8601形式、LINE Messaging APIのWebhook
イベントが元々保持するタイムスタンプをPython側で日付に変換したもの。新規の外部API接続は
不要)を全ての生成呼び出し共通のコンテキストとして追加する方針とする。既存の出力1〜4
(受注内容整理メモ・納品案内・お手入れ案内・休業案内下書き)はいずれも`reference_date`を
直接参照する設計にはなっていないため、本フィールドの追加は7d以外の既存の挙動には影響
しない想定である。`LlmCallClient.generate()`への実際の引数追加・呼び出し元
(`process_memo_event`等)からの受信日時渡し込みは、フェーズ428で実配線済み
(`_reference_date_from_event()`新設・全呼び出し経路への配線。本行はフェーズ430で
更新、着手時点では未着手の記述のまま陳腐化していた)。

### 2a. 年補完ルールの実際のプロンプト文言(reference_date参照、フェーズ430新設)

フェーズ428でPython側の配線(`_reference_date_from_event()`新設・
`LlmCallClient.generate()`への`reference_date`引数追加・全呼び出し経路への配線)は
完了したが、`reference_date`の値を実際に参照してLLMに年補完ルールを適用させる指示文
自体は上記2節の設計方針の記述(678〜689行目)にとどまっており、7d(i)の判定指示本文
(645〜666行目)には組み込まれていなかった。本フェーズでその指示文を、7d(i)の抽出手順に
続ける形で以下のとおり追加する。

```
【コンテキスト: reference_date】
本メッセージの受信日は`{reference_date}`(ISO 8601形式`YYYY-MM-DD`)です。7d(i)で
開始日・終了日を具体的な日付として抽出する際、自由文中に年の明示が無い場合は、次の
手順で年を補完してください。
1. 開始日・終了日の両方に、まず`{reference_date}`の年をそのまま仮に当てはめる。
2. その結果、終了日が開始日より前(暦日として逆転)になる場合に限り、終了日の年のみを
   1年繰り上げる(開始日の年は変更しない)。
3. 繰り上げ後もなお終了日が開始日より前になる場合は、年補完では解消できない矛盾と
   判断し、7d(ii)のclosure_period_registration_unclearとして扱う。
4. `{reference_date}`が渡されていない場合は年の補完を行わず、自由文中の年の明示の
   有無のみで判断し、年が不明なときは7d(ii)として扱う(安全側フォールバック)。
```

この指示文は2節で確定済みのルール(678〜689行目)をそのままプロンプト文面に落とし込んだ
ものであり、新たな設計判断は行っていない。4.の「`{reference_date}`未提供時は年補完を
行わずunclearへフォールバックする」挙動は、フェーズ428のPython側配線が`timestamp`
キー欠落・非数値時に`None`を返す安全側フォールバック(README.mdフェーズ428 1節)と
整合させたものである。

実際のプロンプトテンプレート文字列への`{reference_date}`埋め込み処理、および値が`None`
の場合に上記【コンテキスト: reference_date】ブロック自体をプロンプトから省略するか
「渡されていません」等の明示値に置き換えるかの実装判断は、フェーズ436で
`prototype/prompt_context_builder.py`の`build_reference_date_context_block()`として
実コード化した(ブロック自体は常に出力し、受信日を示す一文のみ「渡されていません」に
置き換える方式を採用。項目4の安全側フォールバック指示文はブロックの存在を前提とするため、
省略ではなく明示置き換えを選んだ。詳細は同モジュールdocstring・README.mdフェーズ436参照)。

### 3. 文脈(b2)休業期間登録・再確認応答検知のプロンプト新設

closure-period-input-flow-design.md 2節の`closure_period_registration_confirmed`/
`cancelled`/`reconfirm_unclear`、および6節が残していた「kind=closure_period_
registration_confirmation文脈注入時のプロンプト指示」に対応する。(b)契約者交代確認と
同型の3分岐構造だが、4節で確定済みの「既存`closure_period`の有無による確認文言の
出し分け」を反映する点が(b)と異なる。

```
【文脈注入時の追加指示: 休業期間登録・再確認応答検知(b2)】
アプリケーション側から「休業期間登録の確認待ち(候補: `{candidate_start_date}`〜
`{candidate_end_date}`、既存の`closure_period`: 設定済みの場合は
`{existing_start_date}`〜`{existing_end_date}`、未設定の場合はnull)」の文脈が
付加されている場合(closure-period-input-flow-design.md 3節の条件:
`pending_closure_period_registration`が存在する場合のみ。以下の指示は上記
【できること】【厳守事項】1〜9・7a〜7dのすべてに優先し、通常の受注メモ生成・
7a〜7dの意図判定はいずれも行わない)、受信メッセージの内容を次の3パターンの
いずれかに分類し、対応するkind・bodyのみを出力する。

- 登録を承認する意思が明確(「はい」「お願いします」「それで良いです」「進めて
  ください」等)→ kind=closure_period_registration_confirmed。既存の`closure_period`
  がnullの場合、body:「`{candidate_start_date}`から`{candidate_end_date}`まで
  休業期間として登録しました」相当の完了報告下書き。既存の`closure_period`が設定済みの
  場合、body:「休業期間を`{existing_start_date}`から`{existing_end_date}`までから、
  `{candidate_start_date}`から`{candidate_end_date}`までに変更しました」相当の、
  上書きされたことが分かる完了報告下書き(既存期間→新期間の順、closure-period-
  input-flow-design.md 4節の語順方針を完了報告にも踏襲する)。
- 登録を取りやめる意思が明確(「やめます」「やっぱりキャンセルで」「取り消して
  ください」等)→ kind=closure_period_registration_cancelled。body:「休業期間の
  登録を取り消しました」相当のキャンセル確認文言(既存の`closure_period`が設定済みの
  場合でも、取消によって既存の設定自体が変更されるわけではないため「現在の休業期間に
  変更ございません」等の補足は付さない。pendingの破棄のみを報告する)。
- 上記いずれにも該当しない(話題を変えた、無関係な質問を返してきた等)→
  kind=closure_period_registration_reconfirm_unclear。body:「休業期間の登録に
  ついてのご返信でよろしいでしょうか?『はい』か『いいえ』でお知らせください」
  という再確認一言のみ。

いずれの場合も文体は厳守事項8(ですます調・絵文字不使用)を維持する。
```

closure-period-input-flow-design.md 4節が確認文言(selection検知直後、本登録前の確認
依頼)自体は既に「既存期間→新期間」の語順で確定済みだったが、本フェーズで新設した上記
(b2)はその後の確認"応答"受信時(confirmed時点)の完了報告文言であり、4節の確認依頼
文言とは別の生成タイミングである。両者で同じ語順方針(既存→新)を踏襲することで、一連の
やり取り全体を通じて職人に伝わる情報の順序を一貫させた。

(a)(b)(c)との違い: (a)(b)(c)はいずれも契約者交代・残すメンバーという「対象の人物」に
関する文脈だったのに対し、(b2)は「既存の設定値(closure_period)の有無」という状態に
応じて完了報告の文面そのものを出し分ける点が新しい。これは4節が既に設計判断として確定
していたものをプロンプト文面に落とし込んだのみであり、本フェーズで新たな設計判断は
(2節の年補完ルール、reference_dateコンテキストの新設を除き)行っていない。

(a)(b)(c)の前文記述にある「厳守事項1〜9・7a〜7c」は、7dの新設にあわせて「厳守事項1〜9・
7a〜7d」に更新する必要があるが、本ドキュメント内の既存3箇所(フェーズ106・107で確定した
(a)(b)(c)節)への反映は次フェーズの課題として残す(本フェーズは7d・年補完ルール・(b2)の
新設が主題のため、既存節の遡及的な記述更新は分離する)。

新規テスト・コード変更は無し(本フェーズはプロンプト文面の設計・反映のみ)。既存テスト
391件(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・
`run_all_tests.py`29ファイル全件・`schema/validate_test_cases.py`40件いずれも変更前と
同じ結果でパスすることを確認した(実行結果を本フェーズ冒頭で再確認済み)。承認が必要な
アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
pending-approval.mdへの追記なし。

次の課題: ~~(1)`reference_date`コンテキストの実配線~~ → フェーズ428で対応済み
(`_reference_date_from_event()`新設・全生成呼び出し経路への配線)。
~~(2)schema/output.schema.jsonの`closure_period_notice.body`フィールド説明文への
反映~~ → フェーズ429で対応済み(既存`closure_period`有無による2パターン分岐基準を
反映)。~~(3)(a)(b)(c)節前文の「厳守事項1〜9・7a〜7c」記述を「7a〜7d」に更新~~ →
フェーズ427で対応済み(計3箇所)。~~(5)2節の年補完ルール適用に`reference_date`を
実際に用いるプロンプト文言反映~~ → フェーズ430で対応済み(2a節新設、詳細は後述)。
残る課題: LLM入力コンテキストへの既存`closure_period`現在値注入(実配線・プロンプト
文言反映)、(4)他venture・アイデア領域の前進。

最終更新: 2026-12-26 14:57 UTC(フェーズ426: 休業期間登録意図検知を厳守事項7dとして新設、
開始日・終了日の年補完ルールとそれに伴う`reference_date`コンテキスト新設方針を確定、
confirmation文脈(b2)のプロンプト文面を新設し4節の上書き時完了報告文言を確定。いずれも
プロンプト文面の設計のみでコード変更は伴わず、既存テスト391件・run_all_tests.py 29
ファイル全件・schema検証40件いずれもパス、回帰なし)

## 2026-12-27 12:57 UTC追記(フェーズ430): 年補完ルールの実際のプロンプト文言(2a節)新設

フェーズ428「次回候補(2)」として残っていた、`reference_date`を実際に用いる年補完
ルールのプロンプト文言反映に着手した。フェーズ428でPython側の配線
(`_reference_date_from_event()`新設・`LlmCallClient.generate()`への`reference_date`
引数追加・全呼び出し経路への配線)は完了済みだったが、その値をLLMへの指示として
実際に使う文面自体は2節の設計方針の記述(プロンプトに含まれない、設計ドキュメント上の
説明文)にとどまっており、7d(i)の判定指示本文には組み込まれていなかった(2節冒頭の
一文も「次フェーズ以降の実装課題として残す」という当時時点の記述のまま、フェーズ428
完了後も更新されずに陳腐化していた点を本フェーズで是正した)。

2節の直後に2a節を新設し、7d(i)の抽出手順に続ける形で、`{reference_date}`の年を
仮に当てはめたうえで終了日のみを繰り上げる判定手順、繰り上げ後もなお逆転する場合は
7d(ii)のunclearとして扱う旨、`{reference_date}`自体が未提供の場合は年補完を行わず
unclearへフォールバックする旨(フェーズ428のPython側タイムスタンプ欠落時の安全側
フォールバックと整合)を、実際のプロンプト指示文(コードブロック)として追加した。
いずれも2節で確定済みのルールをそのままプロンプト文面に落とし込んだのみであり、
新たな設計判断は行っていない。

プロンプトテンプレート文字列への`{reference_date}`の実際の埋め込み処理(文字列
フォーマット)、および値が`None`の場合に当該コンテキストブロック自体を省略するか
明示的な「未提供」表現に置き換えるかの実装判断は、次フェーズ以降の実装課題として
残す(本フェーズはプロンプト文面の設計のみ)。

新規テスト・コード変更は無し(本フェーズはプロンプト文面の設計・反映のみ)。既存テスト
391件(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・
`run_all_tests.py`29ファイル全件(572件)・`schema/validate_test_cases.py`40件いずれも
変更前と同じ結果でパスすることを確認した(実行結果を本フェーズ冒頭で再確認済み)。実
LLM/Stripe/GCP/Firestore/LINE API接続、支払い・アカウント作成・外部公開・送信は本
フェーズでも一切行っていない。承認が必要な新規アクションは発生していないため、
pending-approval.mdには全venture共通の運営方針確認の無回答継続状況のみ記録する。

次の課題: (1)LLM入力コンテキストへの既存`closure_period`現在値注入(実配線・プロンプト
文言反映)、(2)プロンプトテンプレートへの`{reference_date}`実際の埋め込み処理・未提供時
の表現方針、(3)運営方針確認が得られた場合はその着手を最優先、(4)他venture・アイデア
領域の前進。

最終更新: 2026-12-27 12:57 UTC(フェーズ430: 詳細は上記。2a節新設によりreference_date
を用いた年補完ルールの実際のプロンプト文言反映が完了。文書追記のみでコード変更は伴わず、
既存テスト391件・run_all_tests.py 29ファイル全件・schema検証40件いずれもパス、回帰なし)

## 2026-12-27 19:57 UTC追記(フェーズ431): 既存closure_period現在値のLLM入力コンテキスト実配線

フェーズ430「次の課題(1)」・closure-period-input-flow-design.md 4節(フェーズ424確定)が
残していた「LLM入力コンテキストへの既存`closure_period`現在値注入」の実配線に着手した。

`cloud_function_webhook.py`の`LlmCallClient.generate()`・`_generate_with_api_retry()`へ
`existing_closure_period_start_date`/`existing_closure_period_end_date`(いずれも
`Optional[str]`、ISO 8601形式)の2引数を新設し、`process_memo_event()`の(d)
generation_request経路(`select_message_context()`の`context.generation_result`を
受け取った直後、closure_period_active文脈の算出と同じ箇所)で、既にそこで取得済みの
`closure`(`workshop_store.get_closure_period()`の戻り値)から値を組み立てて渡すよう
配線した。reference_dateとは異なり、closure_period_active文脈(今日が休業期間内かどうか)
の有無にかかわらず常に算出する(4節の2パターン分岐は「設定済みか否か」のみに依存し
「今日が範囲内か」には依存しないため、if/elseの両分岐後に算出する位置とした)。
workshop_id解決後でないと算出できないため、reference_dateのように分岐前の共通算出には
できず、(a)(b)(c)・(b2)の強制文脈経路(通常生成自体を差し替えるためclosure_period_
noticeを返しえない)には渡らない(常にNone)。

あわせて、1節(7d(i))に1a節を新設し、4節の2パターン確認依頼文言を実際のプロンプト
指示文として`{existing_closure_period_start_date}`/`{existing_closure_period_end_date}`
プレースホルダー付きで追加した(詳細は1a節)。

新規テスト4件(`_StubLlmCall`等のテストダブルへ新規2引数を追加しつつ、休業期間設定済み
×期間内/設定済み×期間外/未設定、の3パターンで値が正しく渡ることを確認。期間外でも
設定済みなら現在値が渡ることを明示的に検証した点が本フェーズの主眼)。既存テスト391件
(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・`run_all_tests.py`
29ファイル全件(新規4件を含め576件)・`schema/validate_test_cases.py`40件いずれもパス
(回帰なし)。実LLM/Stripe/GCP/Firestore/LINE API接続、支払い・アカウント作成・外部公開・
送信は本フェーズでも一切行っていない。承認が必要な新規アクションは発生していないため、
pending-approval.mdには全venture共通の運営方針確認の無回答継続状況のみ記録する。

本フェーズで新規発見した課題: 1a節冒頭に記載の通り、7d(i)本文(653行目付近)の
「具体的な文言は4節(b2)参照」という既存の記述は、(b2)が担うのが登録確認"応答"受信後
(confirmed/cancelled)の完了報告文言であるのに対し、確認依頼"質問"自体(closure_period_
notice.body)の文言は1a節が担うという役割の違いを曖昧にしたままの陳腐化した記述である
(本フェーズの主眼であるexisting_closure_period実配線とは独立の軽微な記述是正のため、
今回は1a節の冒頭注記にとどめ、7d(i)本文自体の書き換えは次フェーズ以降に残した)。
また、(b2)の文脈注入(`_process_closure_period_registration_confirmation`の`context`
辞書)自体は本フェーズ時点でも`{"kind": ...}`のみであり、3節のプロンプト文面が参照する
`{candidate_start_date}`〜`{candidate_end_date}`・`{existing_start_date}`〜
`{existing_end_date}`はいずれもまだ実際のコンテキストとして渡されていない(3節の
プロンプト文面がフェーズ426時点で先行して書かれていたのに対し、対応するPython側の
`context`辞書拡張が今回のexisting_closure_period実配線〈1a節向け、(d)経路限定〉とは
別に必要であることが判明した、新規発見の配線漏れ)。本フェーズのスコープ(4節の確認
依頼文言)を超えるため今回は対応を見送り、次フェーズ以降の課題として残す。

次の課題: (1)`_process_closure_period_registration_confirmation`の`context`辞書への
`candidate_start_date`/`candidate_end_date`/`existing_start_date`/`existing_end_date`
実配線(3節のプロンプト文面が既に参照しているが未配線、上記「新規発見した課題」参照)、
(2)7d(i)本文「具体的な文言は4節(b2)参照」の記述是正(1a節との役割分担を明確化)、
(3)プロンプトテンプレートへの`{reference_date}`・`{existing_closure_period_start_date}`
等の実際の埋め込み処理・未提供時の表現方針、(4)運営方針確認が得られた場合はその着手を
最優先、(5)他venture・アイデア領域の前進。

最終更新: 2026-12-27 19:57 UTC(フェーズ431: 詳細は上記。existing_closure_period_
start_date/end_dateを`LlmCallClient.generate()`・`process_memo_event()`の(d)経路へ
実配線し、1a節に4節の確認依頼文言を実際のプロンプト指示文として反映。新規テスト4件を
含め既存テスト391件・run_all_tests.py 29ファイル全件(576件)・schema検証40件いずれも
パス、回帰なし)

## 2026-12-29 07:57 UTC追記(フェーズ436): プロンプトテンプレートへの`{reference_date}`・
`{existing_closure_period_start_date}`等の実際の埋め込み処理を実コード化

フェーズ431「次の課題(3)」(2a節・1a節それぞれが「次フェーズ以降の実装課題」として
残していた、`{reference_date}`・`{existing_closure_period_start_date}`/
`{existing_closure_period_end_date}`の実際のプロンプトテンプレート文字列への埋め込み
処理、および値が`None`の場合にコンテキストブロック自体を省略するか明示値に置き換えるかの
実装判断)に着手した。

`prototype/prompt_context_builder.py`を新設し、`build_reference_date_context_block()`・
`build_existing_closure_period_context_block()`・両者を固定順(reference_date→
existing_closure_period)で連結する`build_closure_period_prompt_context()`の3関数を
実装した。値が`None`の場合の方針は「ブロック自体は省略せず、値が無いことを示す一文のみ
明示的な日本語("渡されていません"/"ありません")に置き換える」で確定した(2a節項目4
「`{reference_date}`が渡されていない場合は年の補完を行わず...安全側フォールバック」の
指示文自体がブロックの存在を前提に書かれていること、design.md全体の「機械チェックより
確認ステップを信頼する」方針〈過度な省略より明示を優先〉と整合させた判断。詳細は同
モジュールdocstring)。いずれも文字列組み立てのみで、実LLM API・実ネットワーク接続は
行っていない。

本関数群は`LlmCallClient`実装側(実LLM接続後)がシステムプロンプトへ連結する想定の
ユーティリティであり、`cloud_function_webhook.py`側の`LlmCallClient.generate()`
Protocol定義・呼び出し元配線(フェーズ428・431で完了済み)自体には変更を加えていない
(実LLM接続自体がオーナー承認待ちのため、Protocol実装側への配線は実接続後の課題として
引き続き残す)。

新規テスト8件(`test_prompt_context_builder.py`、値あり/なし双方での各ブロックの文面・
安全側フォールバック指示文の常時存在・2パターン文言の常時存在・連結順序を検証)。既存
テスト391件→399件(discover、新規8件を反映)・`run_all_tests.py`29→30ファイル全件
(新規1ファイルを含め計算)・`schema/validate_test_cases.py`40件いずれもパス(回帰なし)。
実LLM/Stripe/GCP/Firestore/LINE/Billing API接続、支払い・アカウント作成・外部公開・
送信は本フェーズでも一切行っていない。承認が必要な新規アクションは発生していないため、
pending-approval.mdには全venture共通の運営方針確認の無回答継続状況のみ記録する。

次の課題: ~~(1)`_process_closure_period_registration_confirmation`の`context`辞書への
`candidate_start_date`/`candidate_end_date`/`existing_start_date`/`existing_end_date`
実配線(フェーズ431から持ち越し、3節のプロンプト文面が既に参照しているが未配線)~~ →
フェーズ437で対応済み(3節のプロンプト文面を実際に埋め込む関数を新設、詳細は後述)。
残る課題: ~~(2)7d(i)本文「具体的な文言は4節(b2)参照」の記述是正(フェーズ431から持ち越し)~~
→ 誤り。この項目は既にフェーズ433で是正済み(1節7d(i)本文〈653行目付近〉は
「具体的な文言は1a節参照」に書き換え済み)であり、本フェーズでの再掲は陳腐化した
項目の誤った再掲出だった(フェーズ438で発見・是正。詳細はREADME.mdフェーズ438参照)。
(3)運営方針確認が得られた場合はその着手を最優先、(4)他venture・アイデア領域の前進。

最終更新: 2026-12-29 07:57 UTC(フェーズ436: 詳細は上記。`prompt_context_builder.py`
新設により`{reference_date}`・`{existing_closure_period_start_date}`等の実際の
プロンプトテンプレート埋め込み処理を実コード化。新規テスト8件を含め既存テスト399件・
run_all_tests.py 30ファイル全件・schema検証40件いずれもパス、回帰なし)

## 2026-12-29 14:57 UTC追記(フェーズ437): 3節(b2)`{candidate_start_date}`等の実際の
プロンプトテンプレート埋め込み処理を実コード化

フェーズ436「次の課題(1)」に着手し、3節((b2)休業期間登録・再確認応答検知)が参照して
いた`{candidate_start_date}`/`{candidate_end_date}`/`{existing_start_date}`/
`{existing_end_date}`の実際のプロンプトテンプレート文字列への埋め込み処理を実コード化した。

`prototype/prompt_context_builder.py`に`build_closure_period_registration_
confirmation_context_block()`を新設した。フェーズ436で新設した2関数(reference_date・
existing_closure_period)は`_generate_with_api_retry()`の全呼び出し経路で常時渡される
「常時引数」だったのに対し、本関数が扱う4値は`_process_closure_period_registration_
confirmation`実行時(pending_closure_period_registration存在時)専用の強制文脈である
ため、`build_closure_period_prompt_context()`には統合せず独立した関数とした。値が
`None`の場合の扱いもフェーズ436までと同じ方針(ブロック自体は省略せず、値が無いことを
示す箇所のみ明示的なプレースホルダ/日本語文に置き換える)を踏襲した
(`candidate_start_date`/`candidate_end_date`は`_process_closure_period_registration_
confirmation`実行時は常に非Noneのはずだが〈フェーズ432〉、本関数単体としては防御的に
Noneでもクラッシュしない設計とした)。`context`辞書自体(`{"kind": ...}`)は引き続き
変更していない(フェーズ432の決定を踏襲)。

いずれも文字列組み立てのみで、実LLM API・実ネットワーク接続は行っていない。本関数も
`LlmCallClient`実装側(実LLM接続後)がシステムプロンプトへ連結する想定のユーティリティ
であり、`cloud_function_webhook.py`側の`LlmCallClient.generate()`Protocol定義・
呼び出し元配線(フェーズ428・431・432で完了済み)自体には変更を加えていない。

新規テスト4件(`test_prompt_context_builder.py`、既存期間なし/ありそれぞれでの完了報告
文言への候補日・既存日の埋め込み確認、candidate値None時のプレースホルダ代替確認、3kind
〈confirmed/cancelled/reconfirm_unclear〉の常時存在確認)。既存テスト399件→403件
(discover、新規4件を反映)・`run_all_tests.py`30ファイル全件・`schema/validate_test_
cases.py`40件いずれもパス(回帰なし)。実LLM/Stripe/GCP/Firestore/LINE/Billing API
接続、支払い・アカウント作成・外部公開・送信は本フェーズでも一切行っていない。承認が
必要な新規アクションは発生していないため、pending-approval.mdには全venture共通の
運営方針確認の無回答継続状況のみ記録する。

次の課題: ~~(1)7d(i)本文「具体的な文言は4節(b2)参照」の記述是正(フェーズ431から持ち越し)~~
→ 誤り。フェーズ433で既に是正済みの項目を、フェーズ436が誤って「残る課題」として
再掲し、本フェーズ437もそれをそのまま踏襲していた(フェーズ438で発見・是正。詳細は
README.mdフェーズ438参照)。(2)運営方針確認が得られた場合はその着手を最優先、
(3)他venture・アイデア領域の前進。

最終更新: 2026-12-29 14:57 UTC(フェーズ437: 詳細は上記。`build_closure_period_
registration_confirmation_context_block()`新設により3節(b2)の`{candidate_start_date}`等
の実際のプロンプトテンプレート埋め込み処理を実コード化。新規テスト4件を含め既存テスト
403件・run_all_tests.py 30ファイル全件・schema検証40件いずれもパス、回帰なし)

## 2026-12-29 21:57 UTC追記(フェーズ438): 「7d(i)記述是正」項目の誤った再掲を発見・是正

フェーズ436・437それぞれの「次の課題」「残る課題」欄が、既にフェーズ433で是正済みの
「7d(i)本文(653行目付近)『具体的な文言は4節(b2)参照』の記述是正」という項目を、
あたかも未着手であるかのように再掲し続けていたことを発見した。実際には1節7d(i)本文
(653行目付近)は現時点でも「具体的な文言は1a節参照」のまま(フェーズ433是正時の記述が
保たれている)であり、是正漏れは存在しない。誤りの発生経緯は、フェーズ434・435の
README.md「次回候補」欄ではこの項目は正しく除外されていた一方、本ファイル
(llm-system-prompt-draft.md)側のフェーズ436「次の課題」欄が旧い(フェーズ431時点の)
リストから誤って復活させてしまい、フェーズ437がそれをそのまま検証せず踏襲したために、
README.md フェーズ437の「次回候補」欄にも同じ誤記が波及していたと判明した(README.md側の
是正は同ファイルフェーズ438記録を参照)。本フェーズでは上記2箇所の「次の課題」「残る
課題」欄に取り消し線と是正済みである旨の注記を追加したのみで、プロダクションコード・
テストコードの変更は一切伴わない。既存テスト403件(`python3 -I -m unittest discover
-s prototype -p "test_*.py"`)・`run_all_tests.py`30ファイル全件・`schema/validate_
test_cases.py`40件をいずれも独立実行で再検証し、いずれもパス(回帰なし)を確認した。
実LLM/Stripe/GCP/Firestore/LINE/Billing API接続、支払い・アカウント作成・外部公開・
送信は本フェーズでも一切行っていない。承認が必要な新規アクションは発生していないため、
pending-approval.mdには全venture共通の運営方針確認の無回答継続状況のみ記録する。

次の課題: (1)運営方針確認が得られた場合はその着手を最優先、(2)他venture・アイデア領域の
前進(7venture中、最終更新が最も古いventureを次回以降も優先的に選定する運用を継続)。
closure_period_registration機能自体は、7d(i)判定・1a節確認依頼文言・3節完了報告文言・
プロンプトテンプレートへの実際の埋め込み(フェーズ436・437)まで一通り実コード化が完了
しており、本フェーズ時点で新規に発見された未着手の実装課題はない(実LLM/Firestore/
GCP/Stripe/LINE接続自体がオーナー承認待ちである点を除く)。

最終更新: 2026-12-29 21:57 UTC(フェーズ438: 詳細は上記。フェーズ436・437で誤って
再掲され続けていた、フェーズ433で是正済みの「7d(i)記述是正」項目を発見し、取り消し線と
注記で是正。文書修正のみでコード変更は伴わず、既存テスト403件・run_all_tests.py
30ファイル全件・schema検証40件いずれもパス、回帰なし)
