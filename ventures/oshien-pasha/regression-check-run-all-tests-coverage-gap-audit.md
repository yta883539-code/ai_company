# 回帰確認ルーチンのrun_all_tests.py欠落監査

## 背景

フェーズ103で、本venture(oshien-pasha)の`prototype/`配下にcheck()/PASS/FAIL形式の
独自スクリプト(kura-pasha・forklift-pashaと同種)が複数存在し、
`python3 -m unittest discover -s prototype -p "test_*.py"`では収集されない
discover非互換があることが判明し、`prototype/run_all_tests.py`を新設して対応した
(cross-venture-discover-compatibility-review.md追記〈kura-pasha配下〉参照)。

ところが、README.mdのフェーズログを通読したところ、フェーズ224で初めて回帰確認の
記述が「`prototype/run_all_tests.py`相当(unittest discover、66件)」という表現に変わり、
フェーズ225以降は「相当」の留保すら落ちて単に「unittest discover(66件パス)」とだけ
記録されるようになっていた(直近ではフェーズ231・232も同様)。実際に
`python3 -I prototype/run_all_tests.py`を呼び出している記述は、確認できた範囲では
フェーズ224以前が最後であり、それ以降は一度も実行されていない可能性が高い。

## 確認結果(本フェーズで実施)

`prototype/test_*.py`各ファイルの`unittest.TestCase`使用有無を確認したところ、
以下の通り10ファイル中6ファイルが`unittest.TestCase`を一切使わないcheck()/PASS/FAIL
形式であることを確認した(`grep -c "unittest.TestCase" prototype/test_*.py`)。

- discoverで収集される側(TestCaseあり、計5ファイル): test_access_url_resend_handler.py・
  test_budget_cap_auto_disable.py・test_checkout_result_page_handler.py・
  test_generation_request_handler.py・test_post_generation_checks.py
- discoverで**収集されない**側(TestCaseなし、計6ファイル): test_fan_pass_store.py・
  test_itinerary_draft_postprocessor.py・test_one_time_pass_store.py・
  test_stripe_webhook.py・test_usage_counter.py・**test_venue_matcher.py**

`python3 -m unittest discover -s prototype -p "test_*.py"`を実際に実行すると
`Ran 66 tests ... OK`(上記TestCaseあり5ファイル分のみ)で、フェーズ224以降の
「unittest discover(66件パス)」という記述自体は現時点でも成立する(66件という数字は
変わっていない)。一方、`python3 -I prototype/run_all_tests.py`を実行すると、上記11
test_*.pyファイル全件+`schema/check_venue_master_parity.py`の計12ファイルが実行され
(`12 files run, 12 passed, 0 failed`)、いずれも現時点ではパスしている。

重要な点は、**フェーズ225〜232の間、`test_venue_matcher.py`を含む6ファイルが
回帰確認で一度も実行されていなかった可能性が高いにもかかわらず、その間
venue_matcher関連の会場マスタ更新(alias追加・alias_verified_date付与等)が
継続的に行われていた**ことである。本監査時点では実際に`run_all_tests.py`を
実行して12ファイル全件パスを確認できたため、結果的に回帰は発生していなかったが、
「unittest discover(66件)」のみを根拠に「回帰なし」と記録する運用は、
test_venue_matcher.py等6ファイル分の検証を欠いたまま「回帰なし」と断定している点で
正確性を欠いていた。

## 結論・推奨事項

- 現時点(本フェーズ)ではrun_all_tests.py経由で12ファイル全件パスを確認済みであり、
  実害(実際のバグの見逃し)は確認されていない。
- 今後の定例フェーズでは、回帰確認の際に`python3 -I prototype/run_all_tests.py`を
  直接呼び出すことを再開し、「unittest discover(66件)」単独では
  test_venue_matcher.py等6ファイルを検証できていない旨を認識した上で記録する
  (「discover 66件」と「run_all_tests.py 12ファイル」は別物であり、前者は後者の
  部分集合に過ぎない)。
- cross-venture-discover-compatibility-review.md(kura-pasha配下)のフェーズ103追記は
  「oshien-pashaはrun_all_tests.pyで対応済み」とクローズしているが、本監査により
  「対応済みのスクリプトが直近数十フェーズ実行されていなかった」という運用上の
  退行が新たに判明したため、同ファイルにも参照を追記する。

本監査はドキュメント作成・既存テストの再実行確認のみであり、コード変更・
外部サービス接続・支払い・アカウント作成・公開・送信は一切行っていない。
