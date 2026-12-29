# INDEX.md ⇔ 実ファイル一覧の整合性点検(フェーズ482)

forklift-pashaのreadme-index-content-consistency-check.md(フェーズ325)と同型の点検を
本venture(course-set-pasha)で初めて実施した。

## 手順

`ls`で取得した実ファイル一覧(`*.md`/`*.json`/`*.rules`)と、INDEX.md本文から
正規表現で抽出したファイル名参照を突き合わせた。

## 結果

- 差分として検出された3件(`README.md`・`README-archive-phase1-300.md`・
  `firestore.indexes.json`)はいずれも偽陽性だった。前2者はINDEX.mdが自己参照しない
  想定の構成ファイルであり問題なし。後者は正規表現が`firestore.indexes.json`のうち
  `indexes.json`部分のみを抽出した結果の表記ゆれで、INDEX.md 88行目に
  `firestore.indexes.json`として実際には記載済みであることを目視確認した。
- 上記3件を除き、ディレクトリ内の全`.md`/`.json`/`.rules`ファイルがINDEX.mdのいずれかの
  節に記載されていることを確認した。**是正対象なし。**

## 回帰確認

コード変更・文書構成変更は伴わないため、念のため独立実行のみ実施。
`python3 -I -m unittest discover -s prototype -p "test_*.py"`(963件)・
`python3 -I schema/validate_test_cases.py`(22件)いずれもパス(回帰なし)。

最終更新: 2026-12-29 00:57 UTC(フェーズ482: 新規作成。是正対象なし、コード変更なし)。
