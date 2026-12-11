# venue_matcher.py 地名表現×実開催都道府県の不一致検知ロジック(フェーズ179・180)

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

- ~~`apply_venue_match_postprocessing()`(itinerary_draft_postprocessor.py)への結線~~
  → フェーズ180で対応済み。`apply_venue_match_postprocessing()`に`free_text`(利用者の
  自由記述メモ全文)・`prefecture_aliases`の2引数を省略可能な形で追加し、両方指定時のみ
  `detect_prefecture_mismatch()`を呼ぶ結線を行った(詳細は5節参照)。
- ~~不一致検知時に利用者へ返す注記の出力先フィールドは未確定~~ → フェーズ180で
  venue_info_caution_noteへの追記(`_operational_status_note()`をnearest_station_noteへ
  追記する既存方式と同じ結合方式)に確定した。
- generation_request_handler.py側で、利用者の自由記述メモ全文(raw_input中のどのキーに
  相当するか自体、入力フォームの実データ構造がまだ確定していない)と
  schema/prefecture-aliases.jsonの読み込みを、どの処理経路で
  `apply_venue_match_postprocessing()`の新規引数へ渡すかのデータフロー配線は、本venture
  がCloud Functions本番配線自体をオーナー承認待ちとして保留している範囲のため、依然
  次回以降の課題とする(itinerary_draft_postprocessor.py単体の結線・出力先決定は完了済み
  なので、実配線時に追加作業として扱えばよい状態まで進めた)。
- ~~schema/prefecture-aliases.jsonは主要都市のみの初期版であり、地方都市・別名表記
  (例:道内の地名、旧国名由来のニックネーム等)の拡充は次回以降の課題とする。~~ →
  フェーズ181で、既収録の都道府県の範囲内で使用頻度が高いと考えられる地区ニックネーム
  (幕張・海浜幕張→千葉県、みなとみらい・新横浜→神奈川県、博多・天神→福岡県)を
  追加した(詳細は6節参照)。新規都道府県の追加・網羅的な拡充ではなく、既存カバー範囲内
  の追加であるため、さらなる地方都市・別名表記の拡充(他地域の地区ニックネーム等)は
  依然次回以降の課題とする。~~ → フェーズ182で、大阪府(梅田・難波)・愛知県(金山)の
  地区ニックネームを追加した(詳細は7節参照)。他地域(北海道・広島県等)の地区
  ニックネームのさらなる拡充は依然次回以降の課題とする。
- 2026-11-08 08:00 UTC記載の運営方針判断(7venture共通の実アカウント作成承認/当面保留の
  二択)が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)。

実LLM呼び出し・Cloud Functionsへの実配線・APIキー取得は本フェーズ・フェーズ180いずれでも
一切行っていない(オーナー承認が必要なアクションに該当するため)。コード・データのみの
変更であり、承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は発生して
いないためpending-approval.mdへの新規承認依頼追記は不要(既存の承認待ち事項の範囲内で
扱う)。

## 5. フェーズ180: `apply_venue_match_postprocessing()`への結線・出力先確定

`prototype/itinerary_draft_postprocessor.py`の`apply_venue_match_postprocessing()`に
`free_text=None, prefecture_aliases=None`を追加した。両方が指定された場合のみ、各item
について`match["matched_prefecture"]`を使って`detect_prefecture_mismatch()`を呼び、
戻り値が非Noneならvenue_info_caution_noteへ追記する(既にネーミングライツ注記・鮮度注記が
入っている場合は末尾にスペース区切りで結合し、両方の注記を保持する)。省略時(既存呼び出し
元)は挙動が変わらないことをテストで確認済み。

テストは`prototype/test_itinerary_draft_postprocessor.py`に4件追加した(不一致検知時の
追記・ネーミングライツ注記との結合・ハシゴ時の誤検知回避・free_text省略時の後方互換性)。

最終更新: 2026-12-01 00:00 UTC(フェーズ180: apply_venue_match_postprocessing()への
detect_prefecture_mismatch()結線、出力先をvenue_info_caution_noteへの追記方式に確定、
テスト4件追加)

## 6. フェーズ181: schema/prefecture-aliases.jsonの地区ニックネーム拡充

フェーズ180次回候補(2)に対応し、schema/prefecture-aliases.jsonへ既存カバー対象の
都道府県内にある地区ニックネームを6件追加した。

- 千葉県: `幕張`・`海浜幕張`(幕張メッセの最寄りエリア名。自由記述メモで「幕張で
  前乗りします」等、会場正式名称ではなく地区名のみで言及されるケースを想定)
- 神奈川県: `みなとみらい`(Kアリーナ横浜・ぴあアリーナMMの最寄りエリア名)・
  `新横浜`(横浜アリーナの最寄り駅名でもあるが、エリア名として言及されるケースを想定)
- 福岡県: `博多`・`天神`(福岡市内の代表的な地区名。「博多でグッズ買います」等、
  「福岡」という都道府県・市名そのものではなく地区名で言及されるケースを想定)

英語表記(Makuhari・Minato Mirai・Shin-Yokohama・Hakata・Tenjin等)は今回追加していない。
`_normalize()`(venue_matcher.py)が大文字小文字の正規化を行わない現仕様では、
スペース・ハイフンを含む複合語(Minato Mirai・Shin-Yokohama)は表記ゆれ(大文字小文字・
スペース数・ハイフン有無)に弱く、既定の「false positiveを避けることを優先する」保守的な
設計方針とは相性が悪いと判断し、単純な1単語の英語表記(Hakata・Tenjin等)についても
本フェーズでは日本語表記のみに絞って追加を見送った(次回以降、英語表記の追加が必要に
なった場合は`_normalize()`側の大文字小文字正規化の検討と合わせて再検討する)。

既存57件の会場名・エイリアスとの衝突(同一パターンが既に別の都道府県に紐づいていないか)
をPythonスクリプトで確認し、衝突なしを確認済み。`prototype/test_venue_matcher.py`に
新規テスト3件(`test_prefecture_mismatch_detects_makuhari_district_nickname`・
`test_prefecture_mismatch_detects_minatomirai_and_shin_yokohama`・
`test_prefecture_mismatch_detects_hakata_and_tenjin`)を追加し、新規6パターンすべての
検知動作とハシゴ時の誤検知回避(matched_prefecture自体も言及されている場合)を確認した。

最終更新: 2026-12-01 07:00 UTC(フェーズ181: schema/prefecture-aliases.jsonへ地区
ニックネーム6件〈幕張・海浜幕張・みなとみらい・新横浜・博多・天神〉追加、テスト3件追加)

## 7. フェーズ182: schema/prefecture-aliases.jsonの地区ニックネーム拡充(大阪府・愛知県)

4節の次回候補に対応し、schema/prefecture-aliases.jsonへ既存カバー対象の都道府県内にある
地区ニックネームを3件追加した。

- 大阪府: `梅田`・`難波`(大阪市内の代表的な繁華街・ターミナル駅周辺の地区名。「梅田の
  ホテルを予約しました」等、「大阪」という府・市名そのものではなく地区名で言及される
  ケースを想定)
- 愛知県: `金山`(名古屋市内のターミナル駅周辺の地区名。名古屋駅・栄と並ぶ主要な乗換
  拠点)

1文字のニックネーム(例:愛知県の繁華街「栄」)は、`detect_prefecture_mismatch()`が
部分文字列マッチである現仕様では一般語・人名(「栄える」「繁栄」等)との誤検知
リスクが高く、既定の「false positiveを避けることを優先する」保守的な設計方針に
合わないと判断し、本フェーズでは2文字以上の表記のみに絞って追加した(1文字表記の
扱いは、将来的に`_normalize()`側で文脈判定〈前後の文字種・助詞等〉を導入する場合に
再検討する次回以降の課題とする)。英語表記(Umeda・Namba・Kanayama等)は、フェーズ181と
同じ理由(大文字小文字・表記ゆれへの弱さ)で今回も見送った。

既存106件(フェーズ181時点)の会場名・エイリアスとの衝突(同一パターンが既に別の
都道府県に紐づいていないか)を確認し、衝突なしを確認済み。`prototype/test_venue_matcher.py`に
新規テスト2件(`test_prefecture_mismatch_detects_umeda_and_namba`・
`test_prefecture_mismatch_detects_kanayama`)を追加し、新規3パターンすべての検知動作を
確認した。既存テスト12ファイル・schema検証いずれもパス、回帰なし。実LLM・実API接続は
行っていない。

最終更新: 2026-12-11 03:00 UTC(フェーズ182: schema/prefecture-aliases.jsonへ地区
ニックネーム3件〈梅田・難波・金山〉追加、テスト2件追加。1文字ニックネームは誤検知
リスクを理由に見送り)

## 8. フェーズ183(README.mdフェーズ207): schema/prefecture-aliases.jsonの地区ニックネーム拡充(北海道・広島県)

README.mdフェーズ206次回候補(1)「他地域(北海道・広島県等)の地区ニックネームの
さらなる拡充」に対応し、schema/prefecture-aliases.jsonへ既存カバー対象の都道府県内に
ある地区ニックネームを2件追加した。

- 北海道: `すすきの`(札幌市内の繁華街・歓楽街として最も知名度が高い地区名。「すすきのの
  会場を予約しました」等、「札幌」「北海道」という市・道名そのものではなく地区名で
  言及されるケースを想定)
- 広島県: `紙屋町`(広島市内の中心部、路面電車の主要乗換拠点かつ百貨店・商業施設が
  集積する地区名。本通と並ぶ広島市の繁華街の代表例)

いずれもフェーズ181・182と同じ方針(2文字以上かつ一般語・人名との部分文字列衝突が
起きにくい固有の地名を優先)で選定した。候補として検討した広島市のもう一つの繁華街
「本通」は、「通」が一般語(大通り・表通り等)の構成要素として頻出し部分文字列マッチの
誤検知リスクが高いと判断し、本フェーズでは見送った(将来`_normalize()`側で前後の文字種・
助詞等による文脈判定を導入する場合の再検討課題とする)。英語表記(Susukino・Kamiyacho等)は
フェーズ181・182と同じ理由(大文字小文字・表記ゆれへの弱さ)で今回も見送った。

既存108件(フェーズ182時点)の会場名・エイリアスとの衝突(同一パターンが既に別の
都道府県に紐づいていないか)を確認し、衝突なしを確認済み。`prototype/test_venue_matcher.py`に
新規テスト1件(`test_prefecture_mismatch_detects_susukino_and_kamiyacho`、すすきの・
紙屋町の2パターンをまとめて検証)を追加し、新規2パターンすべての検知動作を確認した。
既存テスト12ファイル・schema検証66件いずれもパス、回帰なし。実LLM・実API接続は
行っていない。

最終更新: 2026-12-11 10:00 UTC(フェーズ183/README.mdフェーズ207: schema/prefecture-aliases.jsonへ
地区ニックネーム2件〈すすきの・紙屋町〉追加、テスト1件追加。「本通」は一般語との
誤検知リスクを理由に見送り)

## 9. フェーズ184(README.mdフェーズ208): schema/prefecture-aliases.jsonの地区ニックネーム拡充(宮城県・鹿児島県)

README.mdフェーズ207次回候補(1)「他地域(東北・九州等、未着手の都道府県)の地区
ニックネームのさらなる拡充」に対応し、schema/prefecture-aliases.jsonへ既存カバー対象の
都道府県内にある地区ニックネームを2件追加した。これまでのフェーズ181〜183はいずれも
既にニックネームを収録済みの都道府県(大阪府・愛知県・北海道・広島県)への追加だったため、
本フェーズでは東北・九州の中でまだニックネームが1件も無かった都道府県を優先選定した。

- 宮城県: `国分町`(仙台市内で最も知名度の高い繁華街・歓楽街の地区名。「仙台」という
  市名そのものではなく地区名で言及されるケースを想定)
- 鹿児島県: `天文館`(鹿児島市内の中心部にある代表的な繁華街・アーケード街の地区名)

いずれもフェーズ181〜183と同じ方針(2文字以上かつ一般語・人名との部分文字列衝突が
起きにくい固有の地名を優先)で選定した。「国分町」「天文館」はいずれも3文字の固有
地名であり、一般語の構成要素として頻出する字(例:フェーズ183で見送った「通」)を
含まないため、誤検知リスクは低いと判断した。英語表記(Kokubuncho・Tenmonkanなど)は
フェーズ181〜183と同じ理由(大文字小文字・表記ゆれへの弱さ)で今回も見送った。

既存105件(本フェーズ着手時点)の会場名・エイリアスとの衝突(同一パターンが既に別の
都道府県に紐づいていないか)をPythonスクリプトで確認し、衝突なしを確認済み。
`prototype/test_venue_matcher.py`に新規テスト1件
(`test_prefecture_mismatch_detects_kokubuncho_and_tenmonkan`、国分町・天文館の2パターンを
まとめて検証)を追加し、新規2パターンすべての検知動作を確認した。既存テスト12ファイル・
schema検証66件いずれもパス、回帰なし。実LLM・実API接続は行っていない。

次回候補: (1)他地域(東北の残り〈岩手・青森・秋田・福島・山形〉・九州の残り〈熊本・
長崎・佐賀・宮崎・大分〉等、未着手の都道府県)の地区ニックネームのさらなる拡充、
(2)高知県新体育館の第12回以降の検討会開催状況・所在地の最終確定を次回以降もWebSearchで
追跡(引き続き持ち越し)、(3)岡山県総合グラウンド体育館の命名権更新有無を岡山県公式
サイトで確認(本実行環境のネットワーク許可外のため、許可が得られた場合に再試行)、
(4)2026-11-08 08:00 UTC記載の運営方針確認が7venture共通の最大のボトルネックとして
残っている件、オーナーから得られた場合はその着手を最優先、(5)他venture・アイデア
領域の前進。

最終更新: 2026-12-11 17:00 UTC(フェーズ184/README.mdフェーズ208: schema/prefecture-aliases.jsonへ
地区ニックネーム2件〈国分町・天文館〉追加、テスト1件追加。いずれも東北・九州で
ニックネーム未収録だった都道府県を優先選定)
