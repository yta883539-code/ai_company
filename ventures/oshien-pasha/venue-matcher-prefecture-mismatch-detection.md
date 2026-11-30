# venue_matcher.py 地名表現×実開催都道府県の不一致検知ロジック(フェーズ179)

README.mdフェーズ178「次回候補(1)」venue-matcher側の「地名表現と会場所在都道府県の不一致」
検知ロジックの実装、に対応する。input-form-ui-ux-design.md 6節・llm-system-prompt-draft.md
厳守事項2b(フェーズ177/178)で確認済みの「所在都道府県の事実は常にvenue-master.jsonを一次
情報として扱い、自由記述メモ中の地名表現からは推定し直さない」という方針の、検知ロジック側
(抑制の反対側、実際に不一致を見つけて利用者に注意喚起する側)の本体実装にあたる。

## 1. venue-master.jsonへの`prefecture`フィールド追加

llm-system-prompt-draft.md・input-form-ui-ux-design.mdは既に`prefecture`フィールドの存在を
前提に記述されていたが、実際のschema/venue-master.jsonには未追加のまま(region〈例:
「東京圏」のような広域グルーピング〉のみ)だったことを本フェーズで発見した。これは
7venture共通で繰り返し見つかっている「ドキュメントの記載が実装より先行する陳腐化」の一種
だが、放置すると不一致検知ロジック自体が実装不能になるため、本フェーズで是正した。

一般に公開されている情報を基に、既存57件の会場それぞれに都道府県1件を`prefecture`として
追加した(例: 東京ドーム→東京都、京セラドーム大阪→大阪府、バンテリンドーム ナゴヤ→愛知県)。
既存フィールド(canonical_name・aliases・region等)には変更を加えていない。
schema/check_venue_master_parity.pyは会場名の突き合わせのみを行うスクリプトであり
フィールド構成を検証しないため、本変更による影響はない(既存テスト11ファイルすべてパス
で確認済み)。

## 2. `schema/prefecture-aliases.json`(新規)

自由記述メモ中の地名表現(英語の都市名・日本語の地名)から都道府県を推定するための辞書を
新規作成した。venue-master.jsonの57件が所在する都道府県をカバーする主要都市名
(Tokyo/東京、Osaka/大阪、Nagoya/名古屋、Fukuoka/福岡、Sapporo/札幌、Sendai/仙台等)を
初期収録した。網羅的な地名辞書ではなく、未収録の地名表現は検知対象外になる
(false negativeのみが生じ、収録範囲内でfalse positiveが増えることはない設計を優先した)。

## 3. `detect_prefecture_mismatch()`

`prototype/venue_matcher.py`に新規関数として実装した。

```python
def detect_prefecture_mismatch(free_text, matched_prefecture, prefecture_aliases):
    # free_text: 利用者の自由記述メモ全文
    # matched_prefecture: match_venue()の戻り値matched_prefecture(venue_matched=falseなら
    #                      呼び出し側でNoneを渡す)
    # 戻り値: str(注記) | None
```

判定方針(保守的側に倒す、tone-and-manner-guideline.mdの「断定しない」方針を踏襲):

- `matched_prefecture`がNone、または`free_text`が空の場合は判定しない。
- free_text中で見つかった地名表現が指す都道府県の集合(`mentioned_prefectures`)に
  `matched_prefecture`自体が含まれる場合は判定しない(複数公演「ハシゴ」時に開催地の異なる
  他会場名が同じメモに併記されるケース等での誤検知を避けるため)。
- 地名表現が1件も見つからない場合も判定しない。
- 上記いずれにも該当せず`mentioned_prefectures`が非空の場合のみ、不一致の可能性ありとして
  注記を返す(複数の異なる都道府県が見つかった場合は先頭の1件のみを例示する)。

あわせて`match_venue()`の戻り値に`matched_prefecture`キーを追加した(exact/alias一致時は
venue-master.jsonの`prefecture`値、それ以外の一致パターン〈混同注意リスト・部分一致・
非該当〉ではNone)。`detect_prefecture_mismatch()`の第2引数にそのまま渡せるようにする
ための変更であり、既存の`venue_matched`・`nearest_station_note`等の戻り値には影響しない。

テストは`prototype/test_venue_matcher.py`に5件追加した(matched_prefectureの付与・
不一致検知・ハシゴ時の誤検知回避・地名表現なし時の非検知・matched_prefecture=None時の
非検知)。

## 4. 残課題(次回候補)

- `apply_venue_match_postprocessing()`(itinerary_draft_postprocessor.py)への結線は
  本フェーズでは行っていない。現状の`apply_venue_match_postprocessing()`は
  `itinerary_draft`各要素の`venue_name_input`のみを受け取る設計だが、`detect_prefecture_
  mismatch()`は「イベント名等を含む自由記述メモ全文」を必要とするため、利用者の自由記述
  メモ全文をitinerary_draft生成リクエストの処理経路でどこまで保持・伝播させるか
  (generation_request_handler.py側のデータフロー変更)を伴う。これは単純な追加結線では
  なくデータフロー設計の変更であるため、次回候補として切り出す。
- 不一致検知時に利用者へ返す注記の出力先フィールドは未確定(venue_info_caution_noteへの
  追記〈operational_status_noteと同じ結合方式〉か、新フィールドかは、2節のschema拡張
  見送り方針〈実LLM安定生成未検証〉を踏まえ結線時にあらためて検討する)。
- schema/prefecture-aliases.jsonは主要都市のみの初期版であり、地方都市・別名表記
  (例:道内の地名、旧国名由来のニックネーム等)の拡充は次回以降の課題とする。
- 2026-11-08 08:00 UTC記載の運営方針判断(7venture共通の実アカウント作成承認/当面保留の
  二択)が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)。

実LLM呼び出し・Cloud Functionsへの実配線・APIキー取得は本フェーズでは一切行っていない
(オーナー承認が必要なアクションに該当するため)。コード・データのみの変更であり、承認が
必要なアクション(支払い・アカウント作成・外部公開・送信等)は本フェーズでは発生していない
ためpending-approval.mdへの新規追記は不要(既存の承認待ち事項の範囲内で扱う)。

最終更新: 2026-11-30 17:00 UTC(フェーズ179: venue-master.jsonへの`prefecture`フィールド
追加〈57件〉、schema/prefecture-aliases.json新規作成、detect_prefecture_mismatch()実装・
match_venue()へのmatched_prefecture追加、テスト5件追加)
