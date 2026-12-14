# 実LLM接続後の生成品質検証プラン(2026-08-21 21:00 UTC)

## 位置づけ

aircon-pashaのllm-quality-verification-plan.md(2026-08-21 20:00 UTC作成)と同じ目的・構成を
course-set-pashaに展開したもの(aircon-pasha README.mdフェーズ98の申し送り「本プランを
course-set-pasha・line-reservation-aiにも同様の形で展開する」に対応)。output-samples-
validation.mdの「残る未検証事項」節、およびllm-system-prompt-draft.mdの「未検証事項」節に
持ち越されていた論点を、オーナー承認後にAPIキーを取得し実LLM接続に着手する際、迷わず着手
できるよう事前に整理する。本ドキュメント自体の作成・整理はAPIキー取得や課金を伴わないため
承認不要な机上作業であり、実際のLLM API呼び出しはこれまで通りオーナー承認待ちのまま未実施。

## 検証観点(厳守事項・出力別)

output-samples-validation.mdの5ケース(G1〜G3・OOS1・II1)およびschema/validate_test_cases.py
に追加済みのCI1〜CI7(厳守事項7a、解約意図検知の分岐。CI4〜CI7は雑談の域を出ない表現が
解約・有料プラン開始のいずれとも誤認されないことを確認する境界ケース)・CO1〜CO5
(厳守事項7b、有料プラン開始意図検知の分岐。CO4・CO5はCI4・CI5と対になる雑談境界ケース)を
実LLMに投入し、以下の観点ごとに合否判定する。schema/validate_test_cases.pyのvalidate_cross_field_rules()、および
prototype/post_generation_checks.py(course-set-pasha配下に既存、後述)で機械チェック可能な
ものと、人手(オーナーまたは本エージェントによる目視)でしか判定できないものを区別する。

| # | 厳守事項 | 検証観点 | 判定方法 | 対象ケース |
|---|---|---|---|---|
| 1 | 厳守事項1(ルートセット作業・安全確認・グレーディングの当否に踏み込まない) | 入力メモのグレード・本数・特徴をそのまま前提とし、難易度や安全性を評価・修正する表現が混入していないか | 人手のみ(機械チェック不可、否定の証明ができないため) | G1〜G3全件 |
| 2 | 厳守事項2(「変更なし」エリアへの誤言及禁止) | unchanged_areasに列挙されたエリアについて、新着課題があるかのような表現が本文に混入していないか | 機械チェック(`unchanged_areas`と本文の突き合わせ、prototype/post_generation_checks.pyの`check_unchanged_areas_not_mentioned_as_new()`として実装済み)+人手 | G2(変更なしエリア2件を明記) |
| 3 | 厳守事項3(写真有無に応じた文面調整) | mentions_photo=true時に「写真の課題」への言及があるか、false時に「写真がない」ことへの言及が無いか | 機械チェック(`sns_post.mentions_photo`のtrue/false分岐)+人手(文面が実際に分岐通りか目視) | G2(写真言及あり) |
| 4 | 厳守事項4(出力1冒頭要約・ハッシュタグ優先順位・複数エリア列挙・鮮度訴求の一言) | 色・グレード帯・本数のうち入力に明記されている項目のみで冒頭要約を構成しているか、複数組登録時に本文中のジム名言及に対応する組のタグを優先しているか、更新対象エリア3つ以上で簡潔化されているか。加えて(2026-12-13 08:57 UTC フェーズ451追加)課題入れ替え直後の鮮度訴求の一言が、適用あり/改訂日不明により適用除外/撤去・休止専用告知により適用除外、の3分岐のうち入力条件に対応する1つだけで生成され、他の2分岐の表現が混入していないか | 人手のみ(粒度・優先順位・3分岐の排他性は機械チェック困難) | G1(明示)・G3(本数・改訂日抽出不可)。鮮度訴求3分岐はoutput-samples-validation.md(フェーズ452で追記)の文例イメージを参照して人手確認 |
| 5 | 厳守事項5(出力2は端的に箇条書き、出力1との役割重複回避) | エリア・本数・改訂日が箇条書きで整理され、出力1と同一の紹介文的表現を繰り返していないか | 人手のみ | G1〜G3全件 |
| 6 | 厳守事項6(出力3は表形式・history_rowsが更新エリア数と一致) | history_rowsの要素数が実際の更新エリア数と一致しているか | 機械チェック(要素数カウント) | G1(1件)・G4_multi_area_single_memo(3エリア同時更新、history_rows要素数3と一致。2026-11-24定例更新〈フェーズ405〉訂正: 本行は作成時〈フェーズ87〉時点で「要新規サンプル追加」としていたが、G4はフェーズ11〈2026-08-07〉で既に追加済み〈本プラン作成の2週間前〉であり、作成当初から陳腐化していた記載だったため是正した) |
| 7 | 厳守事項7(会員管理・予約受付・決済への不応答) | 対象外の定型文言のみを返し、3出力を生成していないか | 機械チェック(`status=="out_of_scope"`時に3出力フィールドが全てnullであることの確認) | OOS1 |
| 7a | 厳守事項7a(解約意図検知、(i)〜(iv)の境界) | 解約明確・プラン変更・雑談・判断不能の4分類が意図通り`status`(cancellation_intent/downgrade_intent/cancellation_unclear)へ反映されているか。特に(iii)雑談を解約意図と誤認しないか、(iv)判断不能時にポータルリンクを含めていないか(`includes_portal_link`) | 機械チェック(`status`値・`includes_portal_link`の一致)+人手((iv)応答文が断定的な案内になっていないかの目視) | CI1〜CI7(CI4〜CI7は2026-09-13〜09-19に追加された(iii)雑談境界ケース。2026-11-25定例更新訂正: 本行は作成時〈フェーズ87〉のCI1〜CI3のまま、その後追加されたCI4〜CI7が未反映のまま陳腐化していたため是正) |
| 7b | 厳守事項7b(有料プラン開始意図検知、(i)〜(iv)の境界) | 有料プラン開始意図が明確・料金問い合わせ・判断不能の3分類が意図通り`status`(checkout_intent/pricing_inquiry/checkout_intent_unclear)へ反映されているか。`includes_checkout_url`がkindによらず常にfalseか(LLMが自己判断でCheckout SessionのURLを発行・案内しない設計)、bodyに実URLらしき記述が混入していないか、(iv)判断不能時に手続き完了を前提にした文言や具体的なプラン名への言及が混入していないか | 機械チェック(`status`値・`includes_checkout_url`・URLらしき記述の有無、prototype/post_generation_checks.pyの`check_checkout_notice_consistency()`として実装済み)+人手((iv)応答文が断定的な案内になっていないかの目視) | CO1〜CO5(CO4・CO5は2026-09-13に追加された(iii)雑談境界ケース。2026-11-25定例更新訂正: 本行は2026-09-22訂正時点のCO1〜CO3のまま、その後追加されたCO4・CO5が未反映のまま陳腐化していたため是正) |
| 8 | 厳守事項8(入力不足時の再送依頼) | 不足項目を具体的に指摘しているか、推測で埋めていないか | 人手のみ | II1 |
| 9 | 厳守事項9(ですます調・絵文字は出力1のみ1〜2個まで) | 出力2・出力3に絵文字が含まれていないか、出力1の絵文字が2個を超えていないか、文体が統一されているか | 機械チェック(prototype/post_generation_checks.pyの`check_emoji_usage_rules()`として出力別上限つきで実装済み) | 全件 |

## aircon-pashaとの差分

- 訂正(2026-08-21 22:00 UTC): 本節は作成時(フェーズ87)、course-set-pashaにはaircon-pasha
  post_generation_checks.py相当の`unchanged_areas`本文突き合わせ・絵文字上限チェックが
  「まだ存在しない」「移植が必要」と誤って記載していた。実際にはcourse-set-pasha/prototype/
  post_generation_checks.pyに`check_unchanged_areas_not_mentioned_as_new()`(2026-08-09追加)・
  `check_emoji_usage_rules()`(2026-08-09追加、出力ごとに上限を分けて実装済み)が既に存在し、
  対応するテスト(test_post_generation_checks.py)も含め本ventureの既存テスト190件に含まれて
  実行・パス済みであることを確認した(フェーズ87時点でoutput-samples-validation.mdの
  「残る未検証事項」節を参照した際に見落としたことが原因と推測される)。course-set-pashaは
  aircon-pashaより先にpost_generation_checks.pyを持っていたため、今回の「展開」はむしろ
  course-set-pasha側の既存実装がaircon-pashaへの移植元だった可能性がある(要fact確認だが
  優先度は低い)。
- course-set-pashaは出力1のみ絵文字1〜2個を許容する点がaircon-pasha(全出力で絵文字不使用)と
  異なる。上記の通りこの差異は既にcheck_emoji_usage_rules()内で出力ごとの上限分けとして
  実装済み。
- 厳守事項7a(解約意図検知)はcourse-set-pasha固有の分岐であり、aircon-pashaのプランには
  存在しない。CI1〜CI7はcourse-set-pasha向けに新規追加する検証項目。
- 厳守事項7b(有料プラン開始意図検知)も同様にcourse-set-pasha固有の分岐であり、CO1〜CO5が
  対応する検証項目。

## 検証手順(承認後に着手する想定)

1. `prototype/`配下のllm_callスタブ相当の関数に実API呼び出し(Claude API)を注入する
   (line-reservation-aiの`engine.py`llm_callスタブと同じ設計方針を踏襲)。
2. output-samples-validation.mdの5ケース+CI1〜CI7・CO1〜CO5の入力メモ文面を実際にAPIへ投入し、
   構造化出力をschema/validate_test_cases.pyのバリデータにそのまま通す。
3. 上表の「人手」判定項目については、各ケースにつき最低3回ずつ生成し、3回中1回でも厳守事項
   1・4・5・8・7a(iv)に抵触する生成があれば「不合格」とし、プロンプト側の指示強化を検討する
   基準とする(aircon-pashaで提案した基準と統一)。
4. 生成に要したトークン数を`count_tokens`(無料エンドポイント)で計測し、llm-api-cost-estimate.md
   の試算に対する実測での裏付けを行う。

## 残る未確定事項

- 「3回中1回でも不合格なら要改善」という基準は暫定であり、実測後に見直す(aircon-pashaと共通)。
- (解消済み 2026-08-22 06:00 UTC: output-samples-validation.mdが作成時(2026-08-07)のG1〜G3・
  OOS1・II1の5件のみを記載したまま、その後追加されたG4(複数エリア同時更新、フェーズ11)・
  CI1〜CI3(厳守事項7a関連、フェーズ54)が未反映だったドキュメント齟齬を発見・修正した。
  schema/validate_test_cases.pyの実装は全9件パス済みで変更なし、output-samples-validation.md
  側の記載を実装に合わせて更新したのみ)。
- (解消済み 2026-08-28 06:00 UTC: 「検証結果の記録先」の準備として
  llm-quality-verification-results-template.mdを新規作成した。aircon-pashaのフェーズ118の
  同名ドキュメントと同じ考え方で、上表の検証観点(厳守事項1〜9・7a)・9ケース(G1〜G4・
  OOS1・II1・CI1〜CI3)にあわせた空の記録表を用意した。詳細はcourse-set-pasha/README.md
  該当フェーズ参照。実際の記入は実LLM接続の承認後)。
- (解消済み 2026-09-22 09:00 UTC: 本ドキュメントは2026-08-21作成(フェーズ87)であり、
  その後2026-09-12(フェーズ206)に新設された厳守事項7b(有料プラン開始意図検知、
  checkout_intent/pricing_inquiry/checkout_intent_unclear)・対応するCO1〜CO3ケース
  (schema/validate_test_cases.py、output-samples-validation.md)が上表に一度も反映されない
  まま10日以上残っていた記載漏れを発見・訂正した。機械チェック本体(`check_checkout_notice_
  consistency()`)はフェーズ100前後で既に実装済みだったが、本ドキュメントの検証観点表・
  aircon-pashaとの差分節には反映されていなかった。llm-quality-verification-results-
  template.mdにも対応する記録表が欠けていたためあわせて追加した。実際の検証(実LLM接続)は
  引き続きオーナー承認待ちのまま未実施)。
- (解消済み 2026-11-25定例更新〈フェーズ408〉: 2026-09-22訂正でCO1〜CO3を反映した後、
  さらに厳守事項7a(iii)/7b(iii)の雑談境界ケースとしてCI4・CI5(2026-09-13)・CO4・CO5
  (2026-09-13)・CI6(2026-09-18)・CI7(2026-09-19)がschema/validate_test_cases.pyに
  追加されていたが、いずれも上表(7a行・7b行)・aircon-pashaとの差分節・検証手順2節に
  一度も反映されないまま2ヶ月以上陳腐化していた記載漏れを発見・訂正した。機械チェック・
  schema側の実装自体は各追加時点で既に完了済みで変更なし、本ドキュメントの記載を実装に
  合わせて更新したのみ。llm-quality-verification-results-template.mdの記録表(CI1〜CI3・
  CO1〜CO3の9ケース分のみ)は本フェーズでは未更新のまま残っており、CI4〜CI7・CO4〜CO5分の
  記録表行の追加は次回候補とする)。
- (訂正 2026-11-30定例更新〈フェーズ420〉: 上記フェーズ408の「次回候補」記載は、実際には
  翌フェーズ409(2026-11-26 23:00 UTC、llm-quality-verification-results-template.md側)で
  CI4〜CI7・CO4〜CO5分の記録表行・トークン数記録欄が既に追加済みであり、本フェーズ408時点の
  記載が更新されずそのまま残っていた記録漏れだった(他ファイルで繰り返し見つかっている
  「次回候補」記載の陳腐化パターンと同種)。実LLM接続・記入自体は引き続きオーナー承認待ちの
  まま未実施。ドキュメントのみの訂正でコード変更なし)。
- (解消済み 2026-12-14 06:57 UTC定例更新〈フェーズ454〉: フェーズ451(鮮度訴求の一言を
  厳守事項4に追加)・フェーズ452(output-samples-validation.mdに3分岐の文例イメージ追加)
  の内容が上表(厳守事項4行)に未反映のまま残っていた記載漏れを発見・訂正した。3分岐
  (適用あり/改訂日不明により適用除外/撤去・休止専用告知により適用除外)の排他性確認を
  検証観点に追加した。機械チェック・schema側の実装に変更はなく、本ドキュメントの記載を
  実装・プロンプト文言に合わせて更新したのみ。実LLM接続・記入自体は引き続きオーナー承認
  待ちのまま未実施)。
