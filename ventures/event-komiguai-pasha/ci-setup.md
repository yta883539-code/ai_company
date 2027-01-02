# CI(GitHub Actions)によるテスト自動実行

## 背景
aircon-pasha・course-set-pasha・forklift-pasha・kura-pasha・line-reservation-aiでは
既にGitHub Actionsによるテスト自動実行(各venture/ci-setup.md参照)が導入済みだったが、
本ventureには未導入だった(cross-venture parityのギャップ)。動作確認が「毎回コミット前に
手動で`python3 -m unittest discover`・`python3 schema/validate_test_cases.py`を実行する」
運用に依存していたため、機械的な実行漏れのリスクがあった。リポジトリ自体の設定変更のみで
完結し、新規のアカウント作成・支払い・外部公開のいずれにも該当しないため、承認を待たずに
着手できると判断した。

## 実施内容
`.github/workflows/event-komiguai-pasha-tests.yml`を新規作成。
`ventures/event-komiguai-pasha/`配下への変更をトリガーに、以下を自動実行する。

1. ~~`prototype/`のunittest discoverスイート(test_customer_email_matching.py・
   test_form_submission_intake.py・test_inquiry_intake.py・test_mock_llm_client.py・
   test_operational_message_templates.py・test_post_generation_checks.py、計63件)~~
   → ワークフロー自体は`unittest discover -p "test_*.py"`方式のため個別ファイル列挙
   ではなく自動検出だが、導入時点(本フェーズ以前)の「計63件・6ファイル」という
   記載はフェーズ67以降に新規追加されたtest_budget_cap_auto_disable.py・
   test_checkout_session_creation.py・test_checkout_session_http_entry.py等
   の増分を反映しておらず陳腐化していたため、フェーズ165で「20ファイル・206件」に
   是正していたが、その後もtest_draft_generation_fn.py・test_firestore_idempotency_
   key_index_adapter.py・test_firestore_inquiry_adapter.py等が追加され続けており、
   フェーズ165時点の数値自体が再び陳腐化していたため、本フェーズ(フェーズ259)で
   再点検・是正した。2027-01-02 17:57 UTC時点の実行件数は252件(23ファイル、
   `python3 -I -m unittest discover -s prototype -p "test_*.py"`で確認)。ワークフロー
   自体は自動検出のため新規テストファイル追加時の追従修正は不要(本節の数値記載こそが
   繰り返し陳腐化する箇所であることが今回も確認された)。
2. `schema/validate_test_cases.py`によるoutput.schema.jsonの期待出力22件の机上検証

本venture配下のprototype/test_*.pyは全て`unittest.TestCase`ベースで記述されており、
kura-pashaのような独自check()/PASS/FAILスクリプト形式(discover非対応)は存在しない
ことを確認済みのため、line-reservation-ai・aircon-pasha等と同じ
`python3 -m unittest discover -p "test_*.py" -v`方式をそのまま採用した。

いずれも標準ライブラリのみで動作するため、追加の依存関係インストールは不要。

## 確認事項
- ローカルで`python3 -m unittest discover -p "test_*.py" -v`(prototype/配下)を実行し
  63件全件パスを確認。
- `python3 schema/validate_test_cases.py`を実行し22/22件パス・終了コード0を確認。
- 実際のGitHub Actions上での実行結果(グリーンの確認)は、2026-11-26 22:00 UTC時点で
  `mcp__github__actions_list`により確認済み。本ワークフロー導入後の直近5回の実行
  (run #55〜#59、2026-11-24 10:00 UTC〜2026-11-25 14:00 UTC)いずれも
  `status: completed` / `conclusion: success`で、導入時に残していた「実際の実行結果は
  次回以降に確認」という留保事項は解消した。

## 今後の課題
- 実LLM/実GCP(Cloud Run functions・Firestore)接続(オーナー承認待ち、
  pending-approval.md 2026-10-28 06:00 UTC記載)が実現した際、結合テスト・デプロイを
  このワークフローに追加するかを検討する。
- line-reservation-ai・course-set-pashaで過去に発生した「テストファイル個別列挙による
  新規ファイル未反映バグ」は、本ventureでは当初から`discover -p "test_*.py"`方式を
  採用しているため発生しない(ただし本文中の件数・ファイル数表記自体は自動更新されない
  ため、今回のように新規テストファイル追加のたびに手動記載が再陳腐化しうる。次回以降も
  INDEX.md棚卸し対象に含め、都度実カウントと突き合わせる)。

最終更新: 2027-01-02 17:57 UTC(フェーズ259: 「実施内容」1.の実行件数・ファイル数表記が
フェーズ165是正時点(206件・20ファイル)から据え置かれたまま、その後追加された
test_draft_generation_fn.py等により再陳腐化していたことを発見し、現況(252件・23ファイル、
`python3 -I -m unittest discover -s prototype -p "test_*.py"`実測)に更新した。ドキュメント
のみの是正でコード変更なし。deployment-runbook.md・billing-budget-cap-safeguard-design.mdの
2件も併せて点検し、こちらは記載内容と実コード(prototype/以下のファイル名・定数・環境変数名)が
一致しており是正対象なし(クリーン)。既存テスト252件・schema検証22件いずれもパス、回帰なし。
実LLM/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。)
