# 厳守事項9a「メニュー内容/料金表」の`topic`追加可否決定(2026-09-12 16:00 UTC)

conversation-samples-test-cases.mdのE19「補足」・フェーズ続き218が「次回以降の課題」として
残していた、`faq_segments`の`topic`列挙値(access/parking/payment/hours/other)に
メニュー・料金表専用の項目(menu/pricing)を追加すべきかどうかを検討する。

## 背景

- llm-system-prompt-draft.md厳守事項9aの説明文冒頭は「メニュー内容/料金表」も店舗が
  事前登録した静的情報の例として挙げているが、実装(`faq_segments`のtopic列挙値・
  faq-response-templates.mdのテンプレート)には対応する項目が存在せず、常に`topic: "other"`
  と同じ扱いで6にエスカレーションしていた(E19参照)。
- E19の「補足」では、追加を検討する際の懸念点として「店舗にとって価格変更のたびにFAQ情報欄を
  更新する運用負荷との兼ね合い」を挙げていた。

## 検討: 追加専用の登録欄は必要か

owner-settings-wireframe.md「2. メニュー設定ページ」を確認したところ、店舗は予約受付の
大前提として、メニュー名・料金(任意表示)・所要時間を最初から登録・維持している
(所要時間は予約枠の自動ブロック計算(`resolve_menu_duration()`、
prototype/cloud_function_process_event.py)に使う必須データであり、料金変更時にはメニュー
自体の編集操作で更新される)。

つまり、access/parking/payment/hoursのようにFAQ回答専用に別枠で入力してもらう項目とは異なり、
メニュー・料金は「予約フローのために店舗が既に維持している一次データ」がそのまま存在する。
E19「補足」が懸念していた「FAQ情報欄を別途更新する運用負荷」は、既存のメニュー設定データを
再利用する限り発生しない(店主がメニュー編集画面で料金を直せば、予約フロー・FAQ回答の両方に
同時に反映される)。

## 決定

`faq_segments.topic`に`"menu"`を追加する(`"pricing"`は別トピックとして分けず、メニュー名と
料金を1つのFAQ項目にまとめて扱う。実際の店舗登録データも「メニュー名+料金」がセットで
1レコードのため、分割すると店舗側の入力構造と合わなくなるため)。

回答テンプレートの設計方針は既存の9a項目(登録値をそのまま組み立てるのみ、AIによる言い換え・
推測を行わない)を踏襲する:

- 各メニュー項目の名称をそのまま列挙する。
- 料金は、当該メニュー項目が「任意表示」設定で表示オンになっている場合のみ、登録された金額を
  そのまま添える。表示オフの項目は名称のみを列挙し、金額を推測で補わない・非表示である旨も
  特に説明しない(parking・payment・hoursの既存テンプレートで「未登録項目は言及自体をしない」
  としている方針と同じ)。
- 所要時間はFAQ回答には含めない。所要時間は予約枠計算専用の内部値であり、
  「メニュー内容/料金表」という質問の対象(店舗が案内したい情報)には含まれないため。
- 登録済みメニューが1件も無い店舗(`store_faq_info`に`menu`キーが無い、またはリストが空)は、
  他トピックと同じく安全側で厳守事項6のエスカレーションに倒す。

## 反映箇所

- `prototype/engine.py`: `format_faq_menu_message()`を新設。
- `prototype/cloud_function_process_event.py`: `_render_faq_segment()`に`menu`トピックの
  分岐を追加。
- `schema/booking_output.schema.json`: `faq_segments[].topic`のenumに`"menu"`を追加。
- `prototype/test_cloud_function_process_event.py` / `prototype/test_engine.py`:
  登録済みメニュー(料金表示オン/オフ混在)・未登録の両パターンをテストで固定
  (venture全体776件、うち本フェーズで6件追加)。
- `llm-system-prompt-draft.md`: 厳守事項9aの説明文・スキーマのtopic列挙値・
  faq-response-templates.mdへの参照を更新(「メニュー内容/料金表は常にエスカレーション」という
  従来の注記を「`topic: "menu"`として自動回答対象」に修正)。
- `faq-response-templates.md`: 「メニュー内容・料金表(menu)」節を新設。
- `conversation-samples-test-cases.md` / `schema/validate_test_cases.py`: E20(メニュー・
  料金表FAQ)を新規追加。

## 未解決のまま残す課題

- 所要時間や「◯◯コースの内容」のような、名称・料金以外のメニュー詳細(施術内容の説明文等)を
  尋ねられた場合の扱いは本決定のスコープ外。owner-settings-wireframe.mdのメニュー設定ページに
  詳細説明欄が無いため、現状は登録値が存在せず`other`相当のエスカレーションに自然に落ちる
  (対応する登録欄が無い限りコード変更は不要)。
- (解消済み・character-limit-fallback-design.md参照: メニュー件数が多い店舗で全件列挙が
  LINE Messaging APIの文字数上限(UTF-16コード単位5,000文字)を超える場合、省略・要約は
  行わず、他の未登録FAQ項目と同じ保留文言(`format_faq_unregistered_message()`)へ安全側で
  フォールバックする方針とした。具体的な閾値の妥当性(実運用上もっと手前で気づかせるべきか)は
  実店舗のメニュー件数の実態が見えてから再検討する未解決課題として character-limit-
  fallback-design.md「残る課題」に引き継いだ)
- (解消済み 2026-12-17追記、フェーズ続き467: `store_faq_info["menu"]`自体の組み立ては
  hours-other-faq-topic-resolution.md「次回候補(1)」で`"hours"`キーに対して行ったのと同じ
  考え方で、店舗設定フォームの`menus`生ペイロード〈各要素に料金欄
  `price_raw`/表示トグル`price_displayed`を追加〉のみから計算できることが判明した。
  `store_settings_save_flow.build_store_faq_menu()`を新設し、`normalize_store_faq_info()`
  から呼び出して配線した。所要時間は本決定どおりFAQ回答に含めない。残る既知の限界として、
  `price_raw`の数値抽出は既存の`_extract_positive_int()`(最初の数字の並びのみを抽出)を
  再利用しているため、桁区切りカンマ入り表記(例:「4,000円」)は先頭の「4」のみが
  抽出されて誤った金額になる。他の金額系raw値〈`faq_parking_capacity_raw`等〉と同じ
  既存の制約であり、本フェーズでは据え置くが、実店舗でカンマ区切り入力が多い場合は
  `_extract_positive_int()`自体の桁区切り対応を今後の課題とする)
- (解消済み 2026-12-18追記、フェーズ続き468: 上記の桁区切りカンマの限界を解消した。
  `_DIGITS_PATTERN`を`\d{1,3}(?:,\d{3})+|\d+`に変更し、3桁区切りカンマが成立する
  箇所(例:「4,000円」)ではカンマ込みの数値を、成立しない箇所(例:「12,34」、
  カンマの後が3桁ちょうどでない)では従来どおり素の数字列のみを抽出するようにした。
  `_extract_positive_int()`側は抽出結果からカンマを除去して整数化するのみに変更した。
  `_extract_positive_int()`を再利用する全呼び出し箇所(`build_store_faq_menu()`の
  `price_raw`、`normalize_faq_info()`/`normalize_store_faq_info()`の
  `faq_parking_capacity_raw`、`normalize_repeat_customer_visit_threshold()`、
  `slot_interval_minutes_raw`・`concurrent_capacity_raw`)に同時に適用される
  共通修正であり、本件固有の対応は不要)
