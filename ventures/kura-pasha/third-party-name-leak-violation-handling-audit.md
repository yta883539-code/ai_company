# 厳守事項9違反検出後のフロー調査(third-party-name-leak-mock-script.md申し送り事項の確認)

## 背景

third-party-name-leak-mock-script.md(フェーズ続き387)は「注記・限界」節で、
「違反検出後の具体的な再生成・職人への注意喚起フローのUI/UX設計自体は
requester-personal-info-inclusion-handling-design.mdの対象外として未設計のまま
残っており、本ドキュメントも新たに設計するものではない(次回以降の課題として
申し送る)」と記載し、本venture側の次回候補としていた。本フェーズはこの申し送り
事項に着手するにあたり、まず現状の実装・設計を再確認した。

## 確認結果: 既に汎用フローで対応済みだった

`cloud_function_webhook.py`の`validate_llm_output()`は、フェーズ続き382で
`post_generation_checks.run_all_checks()`(`check_no_third_party_name_leak_in_
customer_facing_notices()`を含む)を無条件に呼び出すよう配線済みである(上記は
本ドキュメントの直接の前提であり新規確認ではない)。そのうえで、`_process_*`系の
各処理関数(例: `_process_contractor_transfer_expired_notice()`・
`_process_contractor_transfer_confirmation()`等、1行907・922・984・999・1067・
1082・1346・1362にある全`validate_llm_output()`呼び出し箇所で共通)は、
`validate_llm_output()`がエラーを返した場合に以下の汎用フローを既に実装している:

1. 1回だけ、検出したエラー内容を`_summarize_errors_for_retry(errors)`で要約して
   LLMへの再生成コンテキストに含め、再生成を試みる(「再生成」)。
2. 再生成後も`validate_llm_output()`がエラーを返す場合、職人へは
   `VALIDATION_FAILURE_FALLBACK_MESSAGE`(「内容の確認中に問題が発生しました。
   お手数ですが、もう一度メモを送り直してください。」)を返し、違反を含む下書き
   自体は職人の画面にも依頼者向け出力にも一切表示しない(「職人への注意喚起」に
   相当する、ブロック+再送依頼)。
3. `MemoProcessResult.validation_errors`にエラー内容(第三者名漏れの場合は
   `check_no_third_party_name_leak_in_customer_facing_notices()`が返す
   `"delivery_notice.body: 第三者名候補「{name}」がそのまま含まれています"`等の
   文字列)を保持する。

この3段構成は、厳守事項9専用に新設されたものではなく、絵文字混入・見出し括弧
混入・カテゴリ不整合等、`run_all_checks()`配下の全チェック共通の既存フローである
(厳守事項9だけを特別扱いする設計は意図的に採用していない。design.md 4節が
明記する通り、本チェックはあくまで「補助的な網」であり、人名抽出自体の精度に
限界があるため、職人に対しても「第三者名が検出された」という技術的な詳細は
開示せず、他のチェック失敗時と同じ一般化された文言で再送を促す設計の方が、
誤検出時の職人への不要な困惑を避けられるという既存方針(VALIDATION_FAILURE_
FALLBACK_MESSAGEの文言設計時点の考え方)とも整合する)。

## 結論

third-party-name-leak-mock-script.mdが申し送った「違反検出後の具体的な再生成・
職人への注意喚起フローのUI/UX設計」は、独立した新規設計を要する残課題ではなく、
フェーズ続き382時点で既に`validate_llm_output()`の配線完了によって機能として
実現済みであったことを確認した。当時(フェーズ続き387)は配線済みの事実と
「UI/UXとして明文化されていないこと」を混同し、未設計として申し送ってしまった
ものと考えられる。本フェーズはこの認識のずれを是正し、申し送り事項をクローズする。

- 第三者名が実際に検出された場合でも、専用の警告バナーや強調表示等の追加UIは
  存在しない(他の検証失敗と見分けがつかない一般文言のみ)。これは設計上の
  意図的な簡素化であり、本フェーズで新たに追加実装するものではない(必要性が
  高まった場合は改めて独立の検討課題とする)。
- `MemoProcessResult.validation_errors`は関数の戻り値として保持されるのみで、
  呼び出し元(本番運用時のCloud Functionsログ等)への実際の転送・監視設定は
  他の検証エラー種別と同様、実GCP接続自体がオーナー承認待ちのため未検証のまま
  (cloud-monitoring-alert-policy-design.mdの対象範囲、新規の論点ではない)。

コード変更は伴わない(調査・文書追記のみ)。回帰確認として
`python3 run_all_tests.py`(29ファイル・全パス)・`python3 schema/validate_test_cases.py`
(32件・全パス)を再実行し、変更なし・回帰なしを確認した。実LLM/Stripe/GCP/Firestore/
LINE/Billing API接続・支払い・アカウント作成・外部公開・送信は本フェーズでも一切
行っていない。

最終更新: 2026-12-18 07:57 UTC(新規作成)
