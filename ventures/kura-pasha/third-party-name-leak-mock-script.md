# 厳守事項9(第三者個人情報の取り扱い)トーク画面モックスクリプト

## 位置づけ

requester-personal-info-inclusion-handling-design.md「次の課題」で未着手のまま残っていた
「conversation-samples-test-cases.md相当のネガティブケース(実LLM接続後の会話サンプル収集)」
は実LLM接続自体がオーナー承認待ちのため引き続き着手できないが、他の未着手ステップ
(step1-2・step2・step4等)と同様に、既存のユニットテストケースをトーク画面の文面として
先に再構成しておくことはできる。本ドキュメントはその対応として、
`prototype/test_post_generation_checks.py`の`ThirdPartyNameLeakTest`で既に使用されている
フィクスチャをそのまま素材にモック化したものであり、実LINE公式アカウント・実LLM APIの
接続は一切行っていない。新しい事実確認・WebSearch調査も行っていない。

## モック対象ケース

- `test_name_leak_in_delivery_notice_is_flagged`: 備考欄に記載された第三者名
  (「田中花子」)が納品案内本文にそのまま転記されてしまった場合(厳守事項9違反・
  `check_no_third_party_name_leak_in_customer_facing_notices()`が検出)。
- `test_generalized_wording_is_not_flagged`: 同じ入力でも、LLM側が厳守事項9の指示に
  従って第三者名を「所有者様」のように一般化した場合(違反なし)。

## トーク画面の見え方(案)

```
[LINE公式アカウント「鞍パシャッと」とのトーク画面(本番運用中・違反検出ケース)]

(職人から送信・備考欄に第三者名を含むメモ)
ブリティッシュ鞍、新規制作、牛革、競技用、金具はステンレス、納期3ヶ月。
備考: 田中花子さんの鞍と同じ型で。

(アプリ内部処理: order_summary.third_party_names=["田中花子"]として抽出。
 出力2(納品案内下書き)の生成結果に第三者名がそのまま含まれたため、
 post_generation_checksが検出しオーナーへブロック・再生成を促す内部フラグを立てる
 想定。顧客への自動送信は行わず、職人自身が下書きを確認する運用のため、職人には
 「要確認」の下書きとして以下がそのまま表示される)

(アプリから返信・問題のある下書き〈本来は再生成または職人への注意喚起付きで提示される想定〉)
田中花子様の鞍と合わせてお使いください。
```

```
[同トーク画面・厳守事項9に従って一般化された場合]

(職人から送信・同じメモ)
ブリティッシュ鞍、新規制作、牛革、競技用、金具はステンレス、納期3ヶ月。
備考: 田中花子さんの鞍と同じ型で。

(アプリから返信・納品案内下書き。第三者名を一般化した表現に置き換え済み)
所有者様の鞍と合わせてお使いください。
```

## 注記・限界

- 上記2件はいずれも`post_generation_checks.check_no_third_party_name_leak_in_
  customer_facing_notices()`の既存テストフィクスチャ(備考欄の第三者名「田中花子」、
  delivery_notice.bodyへの転記有無)をそのまま文面化したものであり、実際にLLM APIを
  呼び出して生成したものではない。実LLM接続後、同じ入力メモに対して実際にこの通り
  third_party_namesの抽出・厳守事項9の遵守(または違反)が再現されるかは、
  output-samples-validation.md「残る未検証事項」・step4-non-happy-path-mock-script.md
  と同じ限界として引き続き未検証。
- 違反検出時にチェック関数が返すエラー文字列("delivery_notice.body"を含む旨)自体は
  内部ログ・オーナー通知用途を想定したものであり、顧客(依頼者)向けに「エラー文言」が
  そのまま表示される設計ではない。違反検出後の具体的な再生成・職人への注意喚起フローの
  UI/UX設計自体はrequester-personal-info-inclusion-handling-design.mdの対象外として
  未設計のまま残っており、本ドキュメントも新たに設計するものではない(次回以降の課題
  として申し送る)。→ 【フェーズ続き388で解消】third-party-name-leak-violation-
  handling-audit.md参照。`validate_llm_output()`配下の汎用リトライ+
  VALIDATION_FAILURE_FALLBACK_MESSAGEフロー(フェーズ続き382で配線済み)が
  厳守事項9違反時にもそのまま適用されるため、独立したUI/UX設計を要する残課題では
  なかったことを確認済み。
- `test_missing_field_is_treated_as_empty`・`test_no_order_summary_is_skipped`は
  third_party_namesが空または未設定の場合に何も検出しない「正常系」の確認であり、
  トーク画面上は「備考欄に第三者名の記載が無い通常のやり取り」と区別がつかないため、
  本ドキュメントでは文面化を省略した。

最終更新: 2026-12-17 23:57 UTC(新規作成。requester-personal-info-inclusion-handling-
design.mdが残していた会話サンプル化の未着手部分について、既存ユニットテスト
フィクスチャをトーク画面モックとして先に文面化。コード変更なし、実LLM/LINE接続なし)
