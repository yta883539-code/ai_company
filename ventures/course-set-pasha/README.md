# コースセットパシャッと

個人経営のボルダリングジム・クライミングジムのオーナーやフリーランスのルートセッター向けに、
課題(ルート)入れ替え作業後の簡単なメモと写真を送るだけで、AIがSNS(Instagram/X)投稿文・
公式LINE/Web告知文・課題入れ替え履歴の記録下書きをまとめて生成するサービス。

## 概要

- 対象顧客: 個人経営・小規模運営のボルダリングジム・リードクライミングジムのオーナー、
  複数ジムを掛け持ちするフリーランスのルートセッター。
- 入力: 課題入れ替え後のメモ(エリア・テープ色・難易度帯・本数・ムーブの特徴・改訂日など)
  + 任意で課題エリアの写真。
- 出力: (1)SNS投稿文下書き、(2)公式LINE/Web告知文下書き、(3)課題入れ替え履歴の簡易記録。
- 実際のルートセット作業・安全確認・グレーディングの最終判断はセッター本人が行う前提とし、
  本サービスは告知文・記録の下書き作成支援のみを行う(会員管理・決済・予約受付は扱わない)。

## ステータス

- フェーズ1(2026-08-07 10:00 UTC): venture新規作成。ideas.mdの原案(2026-08-07 10:00 UTC)を
  ベースに、市場調査の一次整理(market-research.md)とMVPの入出力フォーマット草案
  (mvp-flow-draft.md)を作成した。
- フェーズ2(2026-08-07 11:00 UTC): mvp-flow-draft.mdの入出力フォーマットをもとに、
  LLM生成エンジンのシステムプロンプト草案(llm-system-prompt-draft.md)を作成した。
  「変更なし」エリアの誤記載防止、写真有無に応じた文面調整、会員管理・予約・決済への
  不応答ルールなど、mvp-flow-draft.md・README.mdの前提を厳守事項として明文化した。
- フェーズ3(2026-08-07 12:00 UTC): llm-system-prompt-draft.mdの「次回以降の検討事項」
  だった構造化出力(JSON化)を具体化し、schema/output.schema.jsonを作成した。
  status(generated/out_of_scope/insufficient_input)で厳守事項7・8の分岐を、
  sns_post.mentions_photoで厳守事項3の分岐結果を、unchanged_areasで厳守事項2の
  検証を、それぞれ機械的に確認できる形にした。
- フェーズ4(2026-08-07 13:00 UTC): 「次にやること」1点目だったボルダリングジムのSNS運用実態の
  WebSearch調査を実施(sns-tone-research.md)。投稿頻度「週2〜3回」の目安と、ハッシュタグは
  「一般タグ+ジム独自のブランドタグ+地域タグ」の組み合わせが定石という知見を得て、
  llm-system-prompt-draft.mdの厳守事項4(ハッシュタグ候補)に反映した。個人経営ジムに
  特化した投稿実例・作成時間の定量データは公開情報からは見つからず、引き続き未検証。

- フェーズ5(2026-08-07 14:00 UTC): 「次にやること」1点目だった料金プラン・無料トライアル条件を
  仮決めした(pricing-plan.md)。line-reservation-aiのpricing-plan.mdの設計方針を踏まえつつ、
  双方向会話・予約状態管理が不要な単方向バッチ処理という特性から「月間生成回数」ベースのシンプルな
  3プラン(ライト/スタンダード/セッター複数)を設計し、sns-tone-research.mdの「投稿頻度週2〜3回」を
  想定利用回数の目安として反映した。課金単位は「1メッセージ送信=1回」と暫定決定。
- フェーズ6(2026-08-07 15:00 UTC): 「次にやること」1点目だったschema/output.schema.jsonの
  allOf条件分岐(if/then)が実際のLLM構造化出力機能でそのまま利用可能かを机上検証した
  (schema-structured-output-compat-check.md新規作成)。Claude Platform Docsの公開情報を
  確認したところ、Claude APIのStructured Outputsは`if`/`then`/`else`・`oneOf`を非対応と
  判明。schema/output.schema.jsonからallOf/if-thenを撤去し、トップレベル全プロパティを
  常時`required`化(該当しない場合は`null`を許容)する設計に改訂した。`status`の値に応じた
  null/非nullの依存関係は、line-reservation-aiのvalidate_test_cases.pyと同様にスキーマ単体
  ではなくコード側検証で担保する方針とした。

- フェーズ7(2026-08-07 16:00 UTC): 「次にやること」1点目だった改訂後のschema/output.schema.json
  に対応する期待JSON出力サンプルを作成し(schema/validate_test_cases.py新規作成)、line-reservation-ai
  のvalidate_test_cases.pyと同じ設計の机上バリデータでstatus⇔null/非nullの依存関係違反が
  ないか検証した(status別5パターン、全件パス。output-samples-validation.md参照)。schema単体
  では表現しない依存関係(status=generatedならsns_post等が非null、等)をコード側検証で
  機械的にチェックできることを確認した。実LLMでの生成安定性・厳守事項遵守率の検証は
  引き続きオーナー承認後のAPI接続時の課題として残る。
- フェーズ8(2026-08-07 17:00 UTC): 「次にやること」1点目だった実在の個人経営ボルダリング
  ジムの公式SNSアカウント・ブログの投稿例をWebSearchで観察した(sns-post-example-observation.md
  新規作成)。冒頭で色・グレード帯範囲+合計本数を要約する型と、「課題入れ替え」「ホールド替え」の
  語が同義に使われている実態を確認し、llm-system-prompt-draft.mdの厳守事項4に反映した。
  個人経営ジム単体の投稿頻度・作成時間等の定量データは引き続き公開情報からは見当たらず、
  sns-tone-research.mdと同じ結論(実ヒアリングでしか検証できない可能性が高い)となった。

- フェーズ9(2026-08-07 18:00 UTC): 「次にやること」1点目だった冒頭要約(色・グレード帯範囲+
  合計本数)指示のエッジケース机上検証を実施した(header-summary-edge-case-review.md新規作成)。
  正常系1件・エッジケース3件(一部エリアのみ更新/本数のみ欠落/全項目欠落)を検証し、
  (1)複数エリア中の一部更新時にエリア名の前置きが指示に無かった点、(2)合計本数・グレード帯の
  「両方欠けたら省略」なのか「片方だけでも省略」なのか曖昧だった点、の2つの改善点を発見。
  llm-system-prompt-draft.mdの厳守事項4を、エリア名前置きの明示と、片方のみ欠落時は
  明記されている項目だけで要約する部分省略ルールに改訂した。

- フェーズ10(2026-08-07 19:00 UTC): 「次にやること」1点目だった3エリア以上・項目の
  有無が混在する複合ケースの机上検証を実施した(multi-area-mixed-case-review.md新規作成)。
  更新対象エリアが2つ以上の場合はエリアごとに区切って列挙し、3つ以上の場合は各エリアの
  記述を「色(またはグレード帯)+本数」程度に簡潔化するルールを厳守事項4に追記した。
  派生課題として、出力3(履歴記録)がmvp-flow-draft.mdの「1メモ=1行」を暗黙の前提に
  しており、1回のメモで複数エリアを同時更新する場合の仕様が未整備な点を発見した。
- フェーズ11(2026-08-07 20:00 UTC): フェーズ10で発見した派生課題(出力3の複数エリア対応)
  に対応し、schema/output.schema.jsonの`history_row`(単一オブジェクト)を`history_rows`
  (配列)に改訂した。1メモ=1エリアの場合は要素数1、複数エリア同時更新の場合は要素数を
  更新エリア数に一致させる仕様とし、status=generatedのとき空配列は不可というルールを
  validate_test_cases.pyのクロスフィールド検証に追加した。3エリア同時更新の期待出力
  サンプル(G4_multi_area_single_memo)を新設し、全6件パスを確認。llm-system-prompt-draft.md
  内の`history_row`表記も`history_rows`に合わせて更新した。

- フェーズ12(2026-08-07 21:00 UTC): ドキュメント間の整合性を点検し、
  header-summary-edge-case-review.md・multi-area-mixed-case-review.mdの2ファイルに
  「次回以降の課題」「未着手」と記載されたまま残っていた、出力3(履歴記録)の複数行対応が
  実際にはフェーズ11(2026-08-07 20:00 UTC)で既にschema/output.schema.json改訂・
  schema/validate_test_cases.py(G4ケース)追加により解消済みだったことを確認し、
  両ファイルの記載を訂正した(実装・スキーマ自体への変更は無し。line-reservation-aiの
  「残課題の記載ミス」訂正と同種のドキュメント整合性メンテナンス)。

- フェーズ13(2026-08-07 22:00 UTC): 「次にやること」1点目だったpricing-plan.mdの価格帯・
  生成回数上限・課金単位の妥当性を検証するための想定顧客ヒアリングを設計した
  (customer-interview-design.md新規作成)。line-reservation-ai/customer-interview-design.mdの
  構成を踏襲し、個人経営ボルダリングジムオーナー3〜4件・複合ジムオーナー1〜2件・複数ジム
  掛け持ちセッター2〜3件を対象に、現状把握・価格感覚・体験内容・導入障壁・スコープ限定の
  受け止めの5カテゴリ全14問を設計した。実際の対象店舗・セッターへの連絡はオーナー許可が
  必要なアクションのため、設計のみにとどめ実施はしていない。

- フェーズ14(2026-08-07 23:00 UTC): 「次にやること」1点目だった対象候補の選定基準を
  line-reservation-ai/interview-candidate-selection-criteria.mdの構成を踏襲して新規作成した
  (interview-candidate-selection-criteria.md)。続けてWebSearchによる公開情報ベースの
  ロングリスト作成に着手し、個人経営ボルダリングジムオーナー区分で候補2件(FRICTION FREAKS・
  AT WALL)を特定した(candidate-longlist-draft.md第一弾)。複合ジムオーナー・複数ジム掛け持ち
  セッターの2区分は未着手として次回に持ち越した。実際の連絡は行っていない。
- フェーズ15(2026-08-08 00:00 UTC): 「次にやること」1点目だった複合ジムオーナー・複数ジム
  掛け持ちフリーランスセッターの2区分のロングリスト作成にWebSearchで着手した
  (candidate-longlist-draft.md第二弾)。いずれの区分も検索上位を大手・著名運営者の施設や
  著名セッターが占め、選定基準を満たす無名〜中堅の個人経営複合ジム・フリーランスセッターの
  新規候補は特定できなかった。複合ジム区分の保留候補として千葉市西千葉の「登攀道場」
  (個人事業主オーナー、SNS運用実績あり)を発見したが、リード壁の有無が公開情報から未確認の
  ため確定は次回に持ち越した。フリーランスセッター区分は、著名人名からの検索ではなく個人
  経営ジムの投稿から「ゲストセッター」等のタグ付けを辿る逆引きアプローチへの切替を申し送った。

- フェーズ16(2026-08-08 02:00 UTC): 「次にやること」1点目だった登攀道場のリード壁有無を
  WebSearchで確認した(candidate-longlist-draft.md第三弾)。CLIMBERS・CLIMBING-net・
  千葉市観光協会公式サイト等いずれも「ボルダリングジム」表記で一貫し、壁高4m(リード壁の
  一般的な高さ10m前後に対し、ボルダリング壁の標準的な高さ)・ロープ/ハーネス設備への
  言及なしと判明したため、複合ジム区分の候補からは除外と判断した。複合ジム区分は選定基準を
  満たす候補が引き続き0件のまま次回に持ち越し。

- フェーズ17(2026-08-08 03:00 UTC): 「次にやること」1点目だった候補1(FRICTION FREAKS)・
  候補2(AT WALL)の除外条件(大手チェーン該当性)・必須条件(課題入れ替え告知を自分で作成
  しているか)への該当有無をWebSearchで確認した(candidate-longlist-draft.md第四弾)。
  候補1は新潟市西区の単独店舗・セッター個人名入りの新課題投稿実績を確認し、個人経営
  ボルダリングジムオーナー区分の有力候補として確定。候補2は「AT WALL/SUN WALL/ESCAPE」
  という福岡市内3店舗展開の系列であることが新たに判明し、営業時間中はスタッフ常駐体制
  である可能性が高いことも判明したため、運営体制(スタッフ数)をヒアリング時に直接確認する
  必要がある留意点として記録した(候補からは除外せず保留条件付きで維持)。

- フェーズ18(2026-08-08 04:00 UTC): 「次にやること」1点目だったフリーランスセッター区分の
  逆引きアプローチ(「ゲストセッター」「セット協力」タグ付け人物を辿る探索)をWebSearchで
  実施した(candidate-longlist-draft.md第五弾)。複数のゲスト出演事例は見つかったが、いずれも
  別ジムの店長・スタッフの単発出演で、複数ジムを常時掛け持ちする個人事業主フリーランス
  セッターは3回連続(第二弾・逆引き含め)で特定できず。ルートセッター業界解説記事から、
  仕事の紹介経路がSNS発信より業界内人脈に依存する可能性が高いとの示唆を得た。個人のSNS
  公開情報探索での限界と判断し、フリーランスセッター区分を当面保留、個人経営ジムオーナー
  区分(候補1 FRICTION FREAKS確定済み)を優先する方針に切替を提案。

- フェーズ19(2026-08-08 05:00 UTC): 「次にやること」2点目だった、候補1(FRICTION FREAKS)を
  想定回答者とするヒアリングリハーサル台本(interview-rehearsal-script.md)をline-reservation-ai
  の構成(想定タイムテーブル→オープニング台本→質問ごとの補足ト書き→クロージング台本→
  確認ポイント)を踏襲して新規作成した。14問(A〜E)を目標13分に配分し、想定時間10〜15分の
  範囲内に収まる見込みであることを机上で確認した。候補1は単独店舗運営のためD.のQ13
  (掛け持ちセッターのアカウント分割)が該当しない可能性が高く、その場合の時間短縮余地も
  記録した。

- フェーズ20(2026-08-08 06:00 UTC): 「次にやること」だった候補2(AT WALL)の運営体制
  確認をWebSearchで追加実施した(candidate-longlist-draft.md第五弾)。運営主体が個人事業
  ではなく法人「株式会社ATWALL」(福岡県行橋市)であり、AT WALL・SUN WALL・ESCAPEの
  3店舗を運営していることが確定した。3店舗合計の従業員数は公開情報からは特定できず、
  必須条件「スタッフ数5名以下、またはオーナー1人でルートセットも兼ねる」を満たすかが
  不確実なため、候補1(FRICTION FREAKS)を主軸としAT WALLは目標件数未達時の予備候補に
  格下げした。これ以上の公開情報での深掘りは費用対効果が低いと判断し、AT WALLの運営体制
  調査はここで打ち切る。

- フェーズ21(2026-08-08 08:00 UTC): これまでschema/output.schema.jsonのフィールド
  説明に「本文中の言及との突き合わせ検証」という意図のみ記述され、実行可能なコードが
  存在しなかった2点(厳守事項2「変更なしエリアへの誤言及防止」・厳守事項3「写真有無に
  応じた文面調整」)を、初めて実行可能なPythonコードに落とし込んだ
  (`prototype/post_generation_checks.py`新規作成)。`check_mentions_photo_consistency()`は
  `sns_post.mentions_photo`の値と本文中の実際の写真言及有無の一致を、
  `check_unchanged_areas_not_mentioned_as_new()`は`unchanged_areas`に含まれるエリア名が
  本文中で「新着」「追加」等の語の近傍(かつ「変更なし」等の語が近傍に無い)に登場して
  いないかを、それぞれキーワード近傍探索のヒューリスティックで検証する。
  schema/validate_test_cases.pyの既存フィクスチャ(G1〜G4・OOS1・II1)全件が両チェックを
  パスすることと、意図的に違反させた入力(mentions_photo不一致・変更なしエリアの誤言及)が
  正しく検出されることを`prototype/test_post_generation_checks.py`(7件)で確認した
  (全件パス)。あくまでキーワード近傍探索であり違反を確実に検出できるわけではない点、
  実LLM接続後に拾いきれない違反パターンの収集・ルール改善が必要な点は今後の課題として残る。
  併せて、llm-system-prompt-draft.mdの「次の課題」一覧に残っていた、フェーズ11で既に
  解消済みだった項目(出力3の複数行対応)の記載漏れを訂正した(line-reservation-aiの
  「残課題の記載ミス」訂正と同種のドキュメント整合性メンテナンス)。

- フェーズ22(2026-08-08 11:00 UTC): mvp-flow-draft.md・schema/output.schema.jsonの
  history_rows説明で「スプレッドシート等へ手動転記する運用」とだけ記述され、実際の変換処理が
  存在しなかった点に対応し、`prototype/history_export.py`を新規作成した。history_rows配列を
  ヘッダー付きCSVテキスト(改訂日/エリア/テープ色・グレード帯/本数/特徴キーワード)に変換する
  `history_rows_to_csv_text()`を実装し、revision_date/countがnull(未抽出)の場合は
  「未記入」「不明」という統一プレースホルダーで表示することで、手動転記時にどの項目が
  未確認かを一目で分かるようにした。schema/validate_test_cases.pyの既存フィクスチャ
  (G1〜G4)をそのまま流用し、`prototype/test_history_export.py`(6件)で単一エリア・
  複数エリア(G4)・null値混在(G3)のいずれでも行数・プレースホルダーが期待通りになることを
  確認した(全件パス、既存のpost_generation_checks.pyのテスト7件・schema検証6件も
  引き続き全件パス)。line-reservation-aiのengine.pyと異なり、本ventureはLLM生成後の
  自然文組み立て(sns_post/line_web_notice本文)自体はLLMが担う設計のため、コード側で
  実装すべき決定的処理はhistory_rowsのCSV変換・post_generation_checksの検証系に限られる
  ことが改めて確認できた。

- フェーズ23(2026-08-08 13:00 UTC): 「次にやること」1点目だった、history_export.pyが
  生成するCSVテキストをオーナーが実際にスプレッドシートへ貼り付ける際の運用手順を
  `history-export-usage-guide.md`として新規文書化した。LINE返信メッセージ本文からの
  コピー範囲、Google スプレッドシート貼り付け時の自動列分割の挙動(Excelとの違い)、
  ヘッダー行重複防止、プレースホルダー(「未記入」「不明」)行の扱いを手順化した。
  併せて、複数エリア同時改訂時に貼り付け先セルを誤ると既存行を上書きするリスクを
  既知の限界として明記した(モバイルアプリ版・Excelでの自動列分割挙動は未検証のため
  今後の確認課題として残る)。本フェーズはドキュメント整備のみでコード変更は無し。

- フェーズ24(2026-08-08 14:00 UTC): 「次にやること」2点目だった、post_generation_checks.pyの
  ヒューリスティックの見直しに着手した。固定文字数の近傍窓(前後15文字)では、対象エリアとは
  無関係な**別エリア**の「変更ありません」が窓内に入り込み、対象エリア自身が新着扱いされている
  本物の違反(厳守事項2違反)を誤って見逃す(false negative)ケースがあることを机上レビューで
  発見した(例:「エリアDは変更ありません。エリアCに新着課題を追加しました。」で
  unchanged_areas=["エリアC"]としても検出漏れになっていた)。`_find_suspicious_area_mentions()`を
  固定文字数窓から「。」区切りの文単位判定に変更し、無関係な別文の言及が混入しないようにした。
  回帰テスト1件を追加し、既存分含め全8件・schema検証6件・history_export関連6件、いずれもパス
  確認済み(post-generation-checks-cross-area-review.md新規作成)。読点区切りで1文にまとまる
  ケース(「エリアDは変更なし、エリアCは新着」等)は文単位判定でも見逃しうる既知の限界として
  残した。実LLM接続後の実際の生成文での検証は引き続き今後の課題。

- フェーズ25(2026-08-08 15:00 UTC): 「次にやること」2点目だった、
  post_generation_checks.pyの読点区切りケース(「エリアDは変更なし、エリアCは新着課題を
  追加」)への対応に着手した。読点そのものでの分割は対象エリア自身の説明文中の読点
  (「エリアCは、新着課題を...」)まで誤って分断するリスクがあるため、代わりに
  `unchanged_areas`∪`history_rows[].area`の「既知のエリア名一覧」を境界として文を
  セグメント分割する方式(`_split_into_area_segments()`)を新規実装した。回帰テスト4件を
  追加し、既存分含め全12件・schema検証6件・history_export関連6件、いずれもパス確認済み
  (post-generation-checks-cross-area-review.md追記)。既知のエリア名一覧に無い第三の
  エリア名が混在するケースは引き続き見逃しうる既知の限界として残した(詳細は同ファイル参照)。

- フェーズ26(2026-08-08 17:00 UTC): 「次にやること」だった、個人経営ボルダリングジムオーナー
  区分の候補が候補1(FRICTION FREAKS)のみで選定プロセスの目安(区分ごとに1.5倍程度、
  個人経営ジム4〜6件)に不足している点に対応し、同区分の新規候補探索をWebSearchで再開した
  (candidate-longlist-draft.md第六弾)。神奈川県横浜市戸塚区の小規模ジム「Speedy」
  (2006年営業開始、公式Instagram運用あり)を候補3(暫定)として発見したが、指導者「田島さん」が
  オーナー本人か雇われインストラクターか、運営が個人事業主か法人かは公開情報からは特定できず、
  保留候補として記録した。新潟市の「8GRADE」は個人経営ジムの候補として挙がったが2022年12月に
  閉業済みと判明し除外。地域・キーワードを変えた複数回の検索でも、無名の個人経営ジムオーナーの
  SNS発信・紹介記事は開業ガイド記事やジム比較ポータルに埋もれて上位に出てきにくい傾向が
  フリーランスセッター区分と同様に見られ、これ以上の同方式での深掘りは費用対効果が下がりつつある。

- フェーズ27(2026-08-08 18:00 UTC): 「次にやること」1点目だった候補3(暫定)Speedy
  (横浜市戸塚区)の運営体制(オーナー本人か個人事業主か法人か)をWebSearchで追加確認した
  (candidate-longlist-draft.md第七弾)。「個人事業主」「運営会社」等のキーワードを変えた
  複数回の検索を試みたが、施設紹介記事以外に運営体制へ言及した情報は見つからず、公式サイトに
  特定商取引法に基づく表記等のページも存在しないことを確認した。候補2(AT WALL)の調査時と
  同様、これ以上の同方式での深掘りは費用対効果が低いと判断し調査を打ち切り、Speedyを候補2と
  同じ「予備候補」の位置づけに確定した。個人経営ボルダリングジムオーナー区分は確度の高い
  候補が候補1(FRICTION FREAKS)の1件のみという状態が3フェーズ連続で変わっておらず、
  同区分のこれ以上の探索はWebSearchでのスニペット調査ではなく、候補1へのヒアリング実施後に
  紹介・口コミ経由で追加候補を探す等、より直接的な手段への切り替えを検討課題とする。

- フェーズ28(2026-08-08 20:00 UTC): 「次にやること」2点目だった、history-export-usage-guide.md
  の手順3(自動列分割)がGoogle スプレッドシートのブラウザ版限定の未検証手順だった点に対応した。
  WebSearchでGoogle スプレッドシートのモバイルアプリ版・Excelでの挙動を調査し、(1)モバイル
  アプリ版はブラウザ版と異なり自動列分割機能・「テキストを列に分割」メニュー自体が存在せず
  `SPLIT`関数での代替が必要、(2)Excelは常時自動分割されるわけではなく、直近で「区切り位置」を
  カンマ区切りで実行した操作履歴がある環境でのみ自動適用される「学習型」の挙動、と判明した。
  手順3をブラウザ版/モバイルアプリ版/Excelの3パターンに具体化し、オーナーが実際に使う環境が
  未確定でもいずれのパターンでも迷わず対応できる案内にした(history-export-usage-guide.md更新)。
  コード変更は無し。

- フェーズ29(2026-08-08 21:00 UTC): line-reservation-aiで導入済みのGitHub Actionsによる
  テスト自動実行(ci-setup.md)が本ventureには未導入だった点に対応し、
  `.github/workflows/course-set-pasha-tests.yml`を新規作成した。
  `ventures/course-set-pasha/`配下への変更をトリガーに、prototype/のunittestスイート2本
  (test_history_export.py・test_post_generation_checks.py、計18件)と
  schema/validate_test_cases.py(6件)を自動実行する構成とし、ローカルで全件パスを確認済み
  (ci-setup.md新規作成)。実際のGitHub Actions上での実行結果(グリーン確認)は次回以降の
  セッションで確認する。アカウント作成・支払い・外部公開のいずれにも該当しないリポジトリ内
  設定のため承認不要と判断した。

- フェーズ30(2026-08-08 22:00 UTC): 「次にやること」1点目だった、フェーズ29で新設した
  course-set-pasha-tests.ymlの実際のGitHub Actions実行結果を、GitHub MCPツール
  (actions_list、method: list_workflow_runs)で確認した。run id 31280800500
  (head_sha: 3305297、フェーズ29のコミット)が`conclusion: success`であることを確認済み
  (line-reservation-aiのci-setup.mdで行った確認と同じ手順)。フェーズ29で新規作成した
  ci-setup.mdに、この確認結果を追記した。コード変更は無し。

- フェーズ31(2026-08-09 01:00 UTC): line-reservation-aiには存在しinitial-contact-message-draft.md
  として結実していた「ヒアリング候補への初回コンタクト依頼文面」の草案が本ventureには未作成
  だった点に対応し、interview-rehearsal-script.mdで想定回答者としていた候補1(FRICTION FREAKS)
  向けに新規作成した(initial-contact-message-draft.md)。メール用(長め)・Instagram DM用
  (短め)・電話用トーク要点の3パターンに加え、候補1が公式Instagramで新着課題を継続発信している
  実績(candidate-longlist-draft.md第四弾)を踏まえInstagram DMを第一候補チャネルとする方針を
  明記した。候補2(AT WALL)の法人・複数店舗展開という留意点も反映済み。実在店舗への実際の送信は
  一切行っておらず、pending-approval.mdに実施の承認可否を新規記録した(2026-08-09 01:00 UTC)。
- フェーズ32(2026-08-09 03:00 UTC): post_generation_checks.pyが厳守事項2・3のみを
  機械チェック化しており、厳守事項9(絵文字は出力1のみ1〜2個程度まで、出力2・3は不使用)が
  方針の記述のみで検証コードが無いまま残っていた点に対応した。`check_emoji_usage_rules()`を
  新規実装し、絵文字が集中する主要Unicodeブロックを対象としたヒューリスティック
  (`EMOJI_PATTERN`)で、sns_post.bodyの絵文字が2個を超える場合・line_web_notice.bodyに
  絵文字が含まれる場合・history_rows[].feature_keywordsに絵文字が含まれる場合を検出する。
  `run_all_checks()`に組み込み、テスト7件を新規追加(既存12件と合わせて19件)。
  schema検証6件・history_export関連6件と合わせて全件パス確認済み
  (post-generation-checks-cross-area-review.md追記)。絵文字の完全網羅ではないヒューリスティック
  である点は既存の厳守事項2・3チェックと同じ限界として残した。

- フェーズ33(2026-08-09 05:00 UTC): post_generation_checks.pyが厳守事項2・3・9のみを
  機械チェック化しており、厳守事項4・5(SNS投稿文・LINE/Web告知文それぞれで本数を明示する
  指示)について、history_rows(構造化データ)側のcountと本文側の記載が食い違っていないかを
  確認するチェックが無いまま残っていた点に対応した。`check_history_row_counts_mentioned_in_text()`
  を新規実装し、history_rows[]の各行のcount(null以外)が、sns_post.body・line_web_notice.body
  のいずれかに数字として登場しているかを確認する(OR判定、G2フィクスチャのように出力1・
  出力2で本数の記載場所が分かれるケースに対応)。`run_all_checks()`に組み込み、テスト6件を
  新規追加(既存19件と合わせて25件)。schema検証6件・history_export関連6件と合わせて
  全件パス確認済み(post-generation-checks-cross-area-review.md追記)。数字の文字列一致による
  緩いヒューリスティックであり、同じcount値を持つ複数エリアの厳密な対応関係までは検証しない
  点は既知の限界として残した。
- フェーズ34(2026-08-09 06:00 UTC): フェーズ32のpost-generation-checks-cross-area-review.md
  「残る既知の限界」に残っていた、`EMOJI_PATTERN`が地域指示記号(国旗絵文字を構成する
  U+1F1E6-U+1F1FF)・囲みCJK文字(🈵🈲等、U+1F200-U+1F2FF)を対象範囲外としていた点に対応した。
  日本語が主要な出力言語である本ventureでは囲みCJK記号の見落としが実害になりやすいと判断し、
  この2ブロックを`EMOJI_PATTERN`に追加した。`prototype/test_post_generation_checks.py`に
  新規テスト2件を追加(既存25件と合わせて27件)。schema検証6件・history_export関連6件と
  合わせて全件パス確認済み(post-generation-checks-cross-area-review.md追記)。Unicode絵文字の
  完全網羅ではない点(囲み英数字補助の一部・将来のUnicode改定分は未対応)は既知の限界として残した。

- フェーズ35(2026-08-09 07:00 UTC): post_generation_checks.pyが厳守事項2・3・4・5・9のみを
  機械チェック化しており、厳守事項7(会員管理・予約受付・決済に関する記述への不応答)に
  ついて、status=out_of_scope分岐そのものの妥当性(schema/validate_test_cases.py)しか
  検証されておらず、status=generatedと判定されたケースの本文自体にこれらの話題が
  紛れ込んでいないかを確認するチェックが無いまま残っていた点に対応した。
  `check_no_out_of_scope_topics_in_generated_output()`を新規実装し、status=generatedの
  ときのみsns_post.body・line_web_notice.bodyを対象に会員・予約・決済等のキーワード出現を
  検出する(status=out_of_scopeのout_of_scope_message自体がこれらの語を含意的に使う
  ケースは対象外として誤検出を回避)。`run_all_checks()`に組み込み、テスト4件を新規追加
  (既存27件と合わせて31件)。schema検証6件・history_export関連6件と合わせて全件パス
  確認済み(post-generation-checks-cross-area-review.md追記)。

- フェーズ36(2026-08-09 09:00 UTC): フェーズ33で追加したcheck_history_row_counts_mentioned_in_text()が
  history_rows[].countと本文の本数記載の整合性のみを検証しており、同じ厳守事項4・5が求める
  「エリア・改訂日の明示」のうち、エリア名自体が本文に一切登場していないケース(本数だけ
  書かれてエリア名の記載が丸ごと抜け落ちている等)を検出するチェックが無いまま残っていた点に
  対応した。`check_updated_areas_mentioned_in_text()`を新規実装し、history_rows[].area
  (null以外)の値がsns_post.body・line_web_notice.bodyのいずれかに登場しているかを確認する
  (既存の本数チェックと対をなす位置づけ)。`run_all_checks()`に組み込み、テスト6件を新規追加
  (既存31件と合わせて37件)。schema検証6件・history_export関連6件と合わせて全件パス
  確認済み(post-generation-checks-cross-area-review.md追記)。エリア名の完全一致のみで
  判定するため、本文側での表記ゆれ(略称化等)は誤検出しうる既知の限界として残した。

- フェーズ37(2026-08-09 18:00 UTC): mvp-flow-draft.md「会話フロー・技術構成に関する方針」で
  「技術構成の具体化は次回以降の課題」とされたまま未着手だった点に対応し、
  line-reservation-ai/tech-stack.mdの構成を踏襲して`tech-stack.md`を新規作成した。
  本ventureは双方向の会話状態管理・予約枠管理が不要な単方向バッチ処理であるため、
  ConversationFlowStateMachine相当の仕組みやFirestoreのような永続データストアは不要とし、
  「LINE Messaging API ⇄ Webhook(GCP Cloud Functions) ⇄ LLM(3出力生成) ⇄ 返信」という
  シンプルな構成を採用する方針を整理した。画像添付は内容解析せず「有無」のみを判定材料とする
  設計方針も明記した。ホスティング基盤(GCP Cloud Functions)・LINE料金体系は
  line-reservation-aiの既存調査結果を流用できる旨も記録した。コード変更は無し。
- フェーズ38(2026-08-09 22:00 UTC): tech-stack.mdの「次のステップ候補」で挙げていた
  Webhook受信〜LLM呼び出し〜返信のバックエンド処理フロー(line-reservation-aiの
  prototype/cloud_function_webhook.py相当)を設計・実装した(webhook-processing-flow-design.md
  新規作成)。line-reservation-aiと異なり会話状態を持たない単発リクエスト/レスポンス型のため、
  Cloud Function A/B分離やCloud Tasksは不要と判断し1フローに統合。`prototype/
  cloud_function_webhook.py`に`process_memo_event()`を新規実装し、
  schema/validate_test_cases.pyのvalidate_against_schema()・validate_cross_field_rules()と
  prototype/post_generation_checks.pyのrun_all_checks()を組み合わせた3段階検証、
  検証失敗時の安全側フォールバック(定型の再送依頼文言)、status別の返信文組み立て
  (generated時は出力1・2・3を1通にまとめる、prototype/history_export.pyのCSV変換を再利用)を
  実装した。テキストのみのメッセージのみを処理対象とし、画像単体イベントは素通り(処理対象外)
  とする設計とした。テスト12件新規追加(全55件パス)。テキスト+画像が別イベントで届く場合の
  束ね方は、tech-stack.mdから引き続き残課題として持ち越した。
- フェーズ39(2026-08-09 23:00 UTC): webhook-processing-flow-design.md「残課題」(2)
  検証失敗時のリトライ機構に対応した。line-reservation-aiのjson-output-retry-fallback.mdの
  「同一入力で1回だけ再生成、無限リトライは避ける」方針を踏襲し、`process_memo_event()`に
  1回のみのリトライを実装した。`LlmCallClient.generate()`に`retry_context`(検証エラー概要、
  実LLM接続後にプロンプトへ添える想定)引数を追加し、1回目の検証エラー後に
  `retry_context`付きで再生成をリクエスト、2回目も検証エラーが残る場合のみ安全側の
  再送依頼フォールバックに倒す。本ventureは`confirmed`・二重予約防止のような確定状態を
  持たないため、line-reservation-ai側にある「フォールバック経路は`confirmed`を常にfalse
  扱いにする」といった分岐は不要と判断し実装しなかった。`MemoProcessResult.retried`を
  追加しリトライ発生を呼び出し側で判別可能にした(json-output-retry-fallback.mdの
  「ログ・監視」方針同様、実運用時にリトライ発生件数を集計する用途を想定)。テスト3件を
  新規追加(既存55件と合わせて58件、全件パス)。矛盾検知(自然文とJSONの内容不一致)は
  本venture出力に確定/未確定のような対立フィールドが無いため対象外とした。
- フェーズ40(2026-08-10 07:00 UTC): webhook-processing-flow-design.md「残課題」だった
  テキスト+画像が別イベントで届く場合の束ね方を設計した(text-image-bundling-design.md
  新規作成)。「同一Webhookリクエスト内で複数イベントが届く場合(ケースA)」と
  「別リクエストに分かれる場合(ケースB)」に分け、ケースAは`prototype/
  cloud_function_webhook.py`に`merge_text_and_photo_events()`として実装(`source.userId`
  単位でグルーピングし、テキスト1件+画像0件以上のグループを`hasPhoto`付き単一メモへ統合、
  誤統合を避けるためテキスト0件・2件以上のグループは統合しない)。ケースBは、本ventureが
  意図的に会話状態マシンを持たない単発リクエスト/レスポンス型を選んだ設計方針
  (tech-stack.md)と衝突するFirestore等の永続化・TTL管理が必要になるため、実LINE接続後の
  実測データで頻度が無視できない水準と分かるまで実装を見送る判断とした。テスト6件新規追加
  (既存58件と合わせて64件、全件パス)。
- フェーズ41(2026-08-10 11:00 UTC): 「次にやること」に残っていたLINE Messaging APIの
  画像メッセージ受信時のコンテンツ取得API仕様確認・複数画像添付時の扱いを
  line-image-content-api-review.mdで整理した。本venture既存実装
  (merge_text_and_photo_events())を確認した結果、画像の有無判定はWebhookイベントの
  `message.type`のみで行っており画像バイナリ自体は使わない設計のため、コンテンツ取得API
  (GET /v2/bot/message/{messageId}/content)自体がMVPスコープでは不要と結論づけた。複数
  画像添付時もLINEアプリの複数枚送信は画像ごとに個別イベントとして届く(WebSearchで確認、
  developers.line.biz一次情報はWebFetchのegressプロキシ制約により未確認)想定と整合しており、
  既存のhasPhoto(有無フラグ)方式で追加実装なしに対応済みと確認した。tech-stack.mdの
  該当項目を解消済みとして更新した。
- フェーズ42(2026-08-10 14:00 UTC): これまで「顧客とのSNS投稿文・告知文生成」の設計が
  中心だったが、line-reservation-aiのlanding-page-copy-draft.mdを参考に「オーナー・セッターが
  本サービスを知って申し込むまで」の導線で使うLPコピー草案を初めて作成した
  (landing-page-copy-draft.md)。market-research.mdのペインポイント・競合仮説とpricing-plan.mdの
  料金プラン・無料トライアル条件をそのまま反映。残課題は特定商取引法に基づく表記・プライバシー
  ポリシー文面(本venture未着手、line-reservation-aiのlegal-notices-draft.md相当)の作成と、
  LPワイヤーフレームの作成。実際のLP実装・公開はオーナー承認待ちの範囲。
- フェーズ43(2026-08-13 18:00 UTC): フェーズ42の残課題1点目だった特定商取引法に基づく表記・
  プライバシーポリシーの文面草案(legal-notices-draft.md)を新規作成した。
  line-reservation-ai/legal-notices-draft.mdの構成(前提・未確定事項→特商法表記→
  プライバシーポリシー→次のステップ候補)を踏襲しつつ、本venture固有の差異(双方向の会話・
  予約枠管理を持たない単方向バッチ処理のため会員個人のLINEユーザーID等は原則取得しない設計、
  SNS投稿文の対外発信という性質からステルスマーケティング規制との関係を独自論点として追加)を
  反映した。決済代行サービスの選定(line-reservation-aiのdeposit-payment-research.md相当)は
  本ventureで未着手のため、支払方法欄は暫定の想定にとどめた。事業者名・所在地等の運営主体情報は
  引き続き【要記入】のまま、実際の文面確定・LP掲載はオーナー承認待ちの範囲とした。
- フェーズ44(2026-08-13 23:59 UTC): フェーズ42の残課題2点目だったLPワイヤーフレーム
  (landing-page-wireframe.md)を新規作成した。aircon-pasha/line-reservation-aiと同様に
  テキストベースのモバイル1カラムワイヤーフレームとし、画像コンセプトは他2ventureと役割が
  重複しないよう「Instagram投稿プレビュー(完成済み投稿を1枚で見せる)」をヒーロー画像に
  採用した(aircon-pashaはメモ→完了報告文のビフォーアフター、line-reservation-aiはLINEトーク
  画面が軸)。セクション構成・CTA文言・料金表記はlanding-page-copy-draft.md・pricing-plan.mdと
  整合させた。実際の画像制作・HTML/CSS実装・公開は未着手のままオーナー承認待ちの範囲とした。
- フェーズ45(2026-08-14 04:00 UTC): legal-notices-draft.mdの残課題だった「決済代行サービスの
  選定(line-reservation-aiのdeposit-payment-research.md相当の調査)は未着手」に対応し、
  line-reservation-ai/subscription-billing-cost-estimate.mdの構成・観点を踏襲した
  月額サブスク決済手数料試算(subscription-billing-cost-estimate.md)を新規作成した。
  本venture固有の料金水準(1,980円/3,480円/5,980円)に当てはめ、クレジットカード継続課金
  (3.6%と仮定)で手数料71〜215円/月・インフラ原価を大きく上回る規模と試算した。本venture
  はデポジット徴収を持たず決済経路が1本のみである点、月間生成回数の上限超過時の挙動が
  未設計である点をline-reservation-aiとの差異として整理し、後者はpricing-plan.mdの
  「未検証の仮説」に追記した。
- フェーズ46(2026-08-14 07:00 UTC): フェーズ45・subscription-billing-cost-estimate.mdで
  優先度の高い未決事項として挙げていた「月間生成回数の上限超過時の挙動」を仮決めした
  (pricing-plan.md「月間生成回数の上限超過時の挙動(仮決め)」節)。aircon-pasha/
  pricing-plan.mdの月固定枠+超過分従量課金の方針を踏襲しつつ、aircon-pashaが前提とする
  構造的な繁忙期需要増とは異なり本ventureは月間利用回数が比較的安定していると見込まれる点を
  踏まえ、超過を「稀なスパイク」として利用制限ではなく従量課金(150円/120円/100円、プランが
  上がるほど単価を下げる)で機会損失なく吸収する設計を採用した。上限接近時の事前通知設計は
  未着手のまま次の課題とし、従量課金には決済代行サービス側の都度課金対応可否確認が必要な点を
  新たな論点としてsubscription-billing-cost-estimate.mdの決済方式選定に紐づけた。
- フェーズ47(2026-08-14 09:00 UTC): フェーズ46の残課題だった上限接近時の事前通知設計に
  着手した(limit-approaching-notification-design.md新規作成)。設計に着手した時点で、
  月間生成回数を積算するにはtech-stack.mdが前提とする「永続データストア不要」という方針を
  一部見直す必要があることに気づき、Firestore等の軽量データストアをユーザー1人=1
  ドキュメント(month・countのみ)という最小構成で新規導入する方針とした。通知は新規の
  プッシュメッセージ課金を避けるため、残り2回に達した生成完了時の通常返信に1文追記する
  方式を採用し、line-reservation-ai/candidates-expired-notification-design.mdの
  「プッシュ通知は課金・体験の両面でコストが高い」という論点を踏襲した。実装
  (`usage_counter`インターフェースの追加、Firestore接続)はオーナー承認待ちの範囲として
  設計のみに留め、tech-stack.md本体・subscription-billing-cost-estimate.mdへの反映
  (Firestore読み書き課金の原価試算追加)は次回以降の課題として残した。
- フェーズ48(2026-08-14 11:00 UTC): フェーズ47の残課題だった、月間生成回数カウント導入に
  伴うtech-stack.md本体への反映とsubscription-billing-cost-estimate.mdへの原価試算追加を
  行った。tech-stack.mdには「永続データストア不要」の例外としてコンポーネント5(月間生成回数
  カウントの保存先)を追記し、MVPスコープにも反映した。subscription-billing-cost-estimate.md
  には、1回の生成あたり読み取り1回・書き込み1回のみという最小操作量を前提に、
  line-reservation-ai/firestore-traffic-cost-estimate.mdと同じ観点で試算を行い、
  書き込み無料枠(20,000回/日)基準で仮に1オーナーあたり上限一杯の20回/日利用でも
  約1,000オーナー分まで無料枠内に収まる見込みであることを確認した。決済手数料
  (71〜215円/月)に比べFirestore原価は無視できる水準という結論を得た。実際のFirestore
  接続・計測は引き続きオーナー承認待ちの範囲として残る。
- フェーズ49(2026-08-14 14:00 UTC): フェーズ46・subscription-billing-cost-estimate.mdで
  新たな論点として残していた「従量課金には決済代行サービス側の都度課金対応可否確認が必要」に
  対応し、WebSearchでStripe Billing・Squareの2社を比較調査した
  (payment-processor-metered-billing-usage-research.md新規作成)。Stripe Billingは
  「Metered billing」「Flat fee with overages」を標準機能として提供しており、本ventureが
  仮決めした「月固定枠+超過分従量課金・プラン別単価」構成をそのまま実現できる可能性が高いと
  判断した。一方Squareは従量課金の自動化に相当する機能が日本語公開情報からは見当たらず、
  超過分の請求には「定期請求書」の都度手動発行に近い運用が必要になる見込みで、本venture
  用途にはStripe Billingを優先候補とした。WebFetchのegressプロキシ制約で一次情報
  (開発者ドキュメント)への直接アクセスができず検索結果の要約ベースの判断にとどまる点は
  既知の限界として明記した。実際の契約・アカウント開設・API接続は引き続きオーナー承認待ち。
- フェーズ50(2026-08-14 15:00 UTC): フェーズ49の「次の課題」だった、国内決済代行サービス
  (GMOペイメントゲートウェイ/fincode byGMO・Univapay)の従量課金対応可否をWebSearchで追加
  調査した(payment-processor-metered-billing-usage-research.md追記)。両社ともサブスクリプション
  (定額継続課金)機能自体は確認できたが、Stripe Billingの「Metered billing」に相当する
  利用量に応じた自動従量課金機能を裏付ける一次情報にはWebSearchの範囲では到達できず、
  「未確認・要精査」にとどめた。暫定結論(Stripe Billing優先)を覆す材料は得られなかった。
  あわせて、フェーズ49で「次の課題」としていたStripe Billing採用時の超過課金分の決済手数料
  試算をsubscription-billing-cost-estimate.mdに追記した(超過単価150円/120円/100円に3.6%を
  仮定適用し、手数料控除後の実質超過単価を算出)。実際の料率・国内2社の従量課金対応の一次情報
  確認は、アカウント開設(オーナー承認待ち)後の課題として残る。
- フェーズ51(2026-08-14 19:00 UTC): ドキュメント間の整合性を点検し、
  payment-processor-metered-billing-usage-research.mdの「次の課題」に「Stripe Billingの
  従量課金採用時の決済手数料試算をsubscription-billing-cost-estimate.mdに追記する」が未着手
  として残っていたが、実際にはフェーズ50(2026-08-14 15:00 UTC)で
  subscription-billing-cost-estimate.md「超過課金分の決済手数料試算」節として既に対応
  済みだったことを確認し、記載を訂正した(実装・試算内容自体への変更は無し。フェーズ12・
  フェーズ22と同種のドキュメント整合性メンテナンス)。
- フェーズ52(2026-08-15 04:00 UTC): これまで未着手だった解約・ダウングレード時のLINE案内
  文言・処理フローを新規設計した(subscription-cancellation-flow-design.md)。
  line-reservation-ai/billing-upgrade-flow-design.mdがトライアル→有料移行(拡大方向)を
  扱っていたのに対し、本フェーズは解約・プラン縮小という逆方向を扱う。Stripeのプロレーション
  (日割り精算)標準機能を前提に、解約意図検知→案内メッセージ→Stripeカスタマーポータルでの
  手続き→Webhook受信→完了メッセージ、という流れを設計した。新規の未確定事項として、
  (1)「解約」インテントの誤検知防止境界の設計、(2)ダウングレード時の当月生成回数上限の
  適用方法(変更前/変更後どちらを適用するか)が残った。
- フェーズ53(2026-08-15 05:00 UTC): フェーズ52の未確定事項(1)だった「解約」インテントの
  誤検知防止境界を、line-reservation-ai/faq-escalation-boundary.mdの「店舗登録済みの
  固定情報かどうか」で線引きする考え方を参考にllm-system-prompt-draft.mdの厳守事項7aとして
  新設した。解約意思が明確な場合(i)・プラン変更の意思表示(ii)・雑談の域を出ない表現
  (iii、解約案内を送らない)・判断がつかない場合(iv、意思確認のみ返し断定案内はしない)の
  4分類とした。schema/output.schema.jsonへの反映(status enum拡張案の設計)は未着手のまま
  次の課題として残した。
- フェーズ54(2026-08-15 08:00 UTC): フェーズ53の残課題だった、厳守事項7a(解約意図検知)の
  schema/output.schema.jsonへの反映を行った。`status`のenumへ`cancellation_intent`
  (i.解約意思明確)・`downgrade_intent`(ii.プラン変更)・`cancellation_unclear`(iv.判断不能)
  の3値を追加し(iii.雑談は新規enum値を設けず既存3値に帰着)、これらのときのみ非nullとなる
  `subscription_procedure_notice`オブジェクト(kind/body/includes_portal_link)を新設した。
  `includes_portal_link`は厳守事項7a(iv)の「ポータルリンク・解約完了前提の文言を含めない」を
  機械的に検証する補助フィールドとして追加した。schema/validate_test_cases.pyにCI1〜CI3
  (解約明確・ダウングレード・判断不能の3ケース)を追加し、既存6ケースへの
  `subscription_procedure_notice: null`追記とあわせ計9件全件パスを確認した。実LLM接続後の
  分類精度検証(厳守事項7a(iii)雑談と(iv)判断不能の切り分けの妥当性含む)は引き続き
  オーナー承認待ちの範囲として残る。
- フェーズ55(2026-08-15 12:00 UTC): 「次にやること」に残っていた、ダウングレード時の
  当月生成回数上限の適用方法(変更前/変更後どちらを適用するか)をWebSearchでStripe公式
  ドキュメント(Prorations・Change the price of existing subscriptions等)を調査し確定した
  (subscription-cancellation-flow-design.md「ダウングレード時の当月生成回数上限の適用方法
  (確定)」節新設)。同一課金間隔のプラン変更では`billing_cycle_anchor`(請求サイクル基準日)が
  リセットされないというStripeの挙動を確認し、当初の仮決め(変更後プランの上限を即時適用し
  `count`はリセットしない)がそのまま成立することを確認した。実装への反映点(`usage_counter`の
  上限値参照先をStripe Webhookの最新プランIDに紐づける必要がある点)を留意点として追記した。
  WebFetchのegressプロキシ制約で一次情報への直接アクセスはできず検索結果の要約ベースの
  判断にとどまる点は既知の限界として残した。
- フェーズ56(2026-08-15 13:00 UTC): post-generation-checks-cross-area-review.mdで
  気づいた、厳守事項7a(iv)「cancellation_unclearのときは手続き完了・Stripeカスタマー
  ポータルへの言及を含めない」が本文の文言レベルでは未チェックだった点に対応し、
  `check_subscription_notice_consistency()`をprototype/post_generation_checks.pyに新規実装した。
  cancellation_unclear時にポータル・手続き完了系キーワードが混入していないか、
  cancellation_intent/downgrade_intent時にincludes_portal_link=trueと本文の言及が
  食い違っていないかの2方向を検証する。test_post_generation_checks.pyに新規テスト6件を
  追加し既存37件と合わせて全43件パス確認済み(schema/validate_test_cases.pyのCI1〜CI3
  フィクスチャを含む)。
- フェーズ57(2026-08-15 20:00 UTC): フェーズ56の残課題だった「『ポータル』を含まない
  別表現でのリンク案内を拾いきれるか」を検証した。line-reservation-aiの
  billing-upgrade-flow-design.mdが実際に「マイページ」「決済ページ」表記を使っている
  ことを確認し、`PORTAL_KEYWORDS`に両語と「手続きページ」を追加。あわせて
  subscription-cancellation-flow-design.mdの文言例(「▼ 解約手続きはこちら
  {Stripeカスタマーポータル URL}」)のようにURLプレースホルダのみでキーワードを含まない
  ケースも拾えるよう、`{...URL}`形式のプレースホルダ・http(s)リンクを検出する
  `LINK_PLACEHOLDER_PATTERN`を新設し`body_mentions_portal`判定に合流させた
  (prototype/post_generation_checks.py)。test_post_generation_checks.pyに新規テスト4件
  (マイページ表記のみでのcancellation_unclear違反検知、URLプレースホルダのみでの
  cancellation_unclear違反検知、マイページ表記のみでのcancellation_intent許容、
  URLプレースホルダのみでのcancellation_intent許容)を追加し、test_post_generation_checks.py
  は既存43件と合わせて全47件パス。prototype/配下の全テストファイル(discover実行)でも
  全74件パス、schema/validate_test_cases.pyも9件中9件パス確認済み。
  残る既知の限界は、キーワード・URLのいずれも含まない「短縮リンクサービス名のみ」
  「こちらまでご連絡ください」等の婉曲表現は依然未検出な点で、実LLM接続後に実際の
  生成文パターンが得られた段階で語彙・パターンを追加していく方針とする。
- フェーズ58(2026-08-15 22:00 UTC): 厳守事項7(会員管理・予約受付・決済への不応答)の
  機械チェック`check_no_out_of_scope_topics_in_generated_output()`が「会員」「決済」
  「予約」等の直接語のみを対象としており、ボルダリングジムで実際によく使われる
  言い回し(「月会費を改定します」のように「会員」を使わない会員管理の話題、
  「当日キャンセルはお電話にて」のように「予約」を使わない予約関連の話題)を取りこぼす
  疑いがあった点に対応した。フェーズ57のPORTAL_KEYWORDS拡張と同じ考え方で
  `OUT_OF_SCOPE_TOPIC_KEYWORDS`に「会費」「キャンセル」を追加した(「月会費」は
  「会費」の部分文字列一致で既に検出可能なため別途追加せず)。
  `prototype/test_post_generation_checks.py`に新規テスト2件を追加し
  (既存47件と合わせて全49件)、`prototype/`配下の全テストファイル(discover実行)でも
  全76件パス、schema/validate_test_cases.pyも9件中9件パス確認済み
  (post-generation-checks-cross-area-review.md追記)。残る既知の限界(「入会金」
  「月謝」等、他に取りこぼしている言い回しが無いかの確認)は実LLM接続後の生成品質
  検証に委ねる。
- フェーズ59(2026-08-16 05:00 UTC): フェーズ57の残課題だった「短縮リンクサービス名のみ」
  (httpスキームなしでbit.ly等のドメイン名のみを本文に貼るケース)の取りこぼしに対応した。
  `LINK_PLACEHOLDER_PATTERN`のhttps?://判定はスキームを省略した短縮URL表記
  (例:「手続きはこちら bit.ly/xxxxx」)を素通りしてしまうため、主要な短縮URLサービス
  (bit.ly・lin.ee・tinyurl.com・t.co・x.gd・is.gd)のドメイン名を検出する
  `SHORT_URL_DOMAIN_PATTERN`を新設し、`body_mentions_portal`判定に合流させた
  (prototype/post_generation_checks.py)。LINE公式のURL短縮サービスであるlin.eeを
  含めたのは、本ventureの配信チャネル(LINE公式アカウント)との親和性を踏まえたもの。
  test_post_generation_checks.pyに新規テスト2件(bit.ly短縮URLのみでの
  cancellation_unclear違反検知、lin.ee短縮URLのみでのcancellation_intent許容)を追加し、
  既存49件と合わせて全51件パス。prototype/配下の全テストファイル(discover実行)でも
  全78件パス、schema/validate_test_cases.pyも9件中9件パス確認済み。
  残る既知の限界は、ドメイン・URLの手がかりを一切伴わない「こちらまでご連絡ください」
  のような純粋な婉曲表現で、本文中に検出可能な文字列が存在しないため機械チェックでは
  原理的に検出できない。実LLM接続後に実際の生成文パターンが得られた段階で、この種の
  表現が実際に出現するか・出現した場合にどう扱うか(許容/システムプロンプト側での
  抑制)を改めて検討する。
- フェーズ60(2026-08-16 08:00 UTC): これまで料金プラン・技術構成・生成ルールは個々に
  設計してきたが、「申込から実際にLINE公式アカウントで課題入れ替え下書きの生成が始まるまで、
  オーナー・セッターは何をどの順番で行うのか」という一連の導入フロー自体は未文書化だった。
  line-reservation-ai/onboarding-guide.mdの構成を踏襲し、本venture固有の単方向バッチ処理・
  最小限の初期設定(ジム名・地域名は任意入力)を反映したonboarding-guide.mdを新規作成した。
  ジム名・地域名の入力を申込フォームに統合するか専用設定ページを持つかは方針未確定のまま
  次の課題として残した。
- フェーズ61(2026-08-16 10:00 UTC): フェーズ60で未確定のまま残した2点を設計した
  (onboarding-settings-and-self-check-design.md新規作成)。(1)ジム名・地域名は専用設定
  ページを持たず申込フォームへ統合する方針で確定。複数ジム掛け持ちセッター向けにカンマ
  区切りの自由記述欄で複数組を許容する案とした。(2)接続テスト(ステップ4)省略時の
  フォールバックは、line-reservation-aiのfirst-booking-self-check-notification-design.mdを
  参考に「そのユーザーにとって最初の生成成功時にのみ確認案内を1回付記する」設計とした。
  本ventureは会話状態機械のようなインメモリの継続インスタンスを持たないため、
  line-reservation-aiと異なりフラグは`usage_counter`ドキュメントへの永続化が必要になる
  という構造的な違いも整理した。実装(`first_generation_notice_sent`フィールド追加・
  webhook処理への配線)は実Firestore/実LINE API接続と合わせてオーナー承認待ちとして残る。
- フェーズ62(2026-08-16 13:00 UTC): フェーズ61・onboarding-settings-and-self-check-design.md
  の残課題だった「ジム名・地域名の複数組入力(カンマ区切り)をLLMシステムプロンプト側で
  どう構造化して優先順位ルールを適用するか」を設計し、llm-system-prompt-draft.mdの
  厳守事項4に反映した。入力メモの本文中にいずれかのジム名への言及があればそのジム名に
  対応する組のブランドタグ・地域タグを優先採用し、言及が無ければ登録順で先頭の組を
  既定値として採用するルールを追記した。残るのは`usage_counter`への
  `first_generation_notice_sent`フィールド追加・実配線(実Firestore/実LINE API接続と
  合わせてオーナー承認待ち)のみとなり、onboarding-settings-and-self-check-design.mdの
  残課題2点はいずれも設計完了した。
- フェーズ63(2026-08-16 16:00 UTC): フェーズ62の残課題だった`usage_counter`への
  `first_generation_notice_sent`フィールド追加・webhook処理への配線について、
  実際のFirestore/LINE API接続とは切り離せる範囲(フィールド定義・書き込みタイミングの
  疑似コード)を設計した(first-generation-notice-implementation-design.md新規作成)。
  `count`が0か否かで初回判定を行い、count増分とフラグ更新を単一ドキュメント更新に
  まとめることで重複送信を防ぐ設計とした。実際のFirestore接続・実装への反映は
  引き続きオーナー承認待ちの範囲として残る。
- フェーズ65(2026-08-17 07:00 UTC): line-reservation-aiのapi-call-failure-handling.mdに
  相当する「LLM API/LINE API呼び出し自体の失敗時(タイムアウト・5xx・429等)のハンドリング」
  設計が本ventureには未着手だった点に対応し、api-call-failure-handling.mdを新規作成した。
  本ventureはCloud Tasksを持たない単発リクエスト/レスポンス型でPush APIではなくReply API
  (トークンは1回限り・短時間で失効)のみを使う点、送信者が顧客ではなく事業者本人であり
  状態変更を一切伴わない点がline-reservation-aiとの本質的な違いであり、これを踏まえ
  「即時1回のみリトライ、2回とも失敗時はフォールバック文言(LLM側)または諦めて
  reply_sent=Falseで返す(Reply側、Push APIによる代替送達は導入しない)」という
  簡素な方針とした。設計に対応するコードも実装し、`prototype/cloud_function_webhook.py`に
  `LlmApiError`/`ReplyApiError`例外・`_generate_with_api_retry()`/`_reply_with_retry()`・
  `API_FAILURE_FALLBACK_MESSAGE`・`MemoProcessResult.api_failure`を追加、
  `prototype/test_cloud_function_webhook.py`に4パターン(LLM/Reply各々のリトライ成功・
  リトライ後も失敗)のテストを追加した(全25件パス、venture全体で82件パス)。
  Reply APIトークンの有効期限・失敗時消費有無の一次情報確認は未検証事項として残る
  (WebFetchのegress制約、実LINE接続後の課題)。
- フェーズ66(2026-08-17 10:00 UTC): フェーズ65の未検証事項だったReply APIトークンの
  有効期限について、WebSearchによる二次情報調査を行った。「Webhook受信から約1分以内・
  1回限りで、失効後または使用済み後は`Invalid reply token`エラーとなる」旨の複数の
  検証記事(Qiita等)を確認し、api-call-failure-handling.mdの「数十秒〜1分程度」という
  概数記載を「約1分以内(2019年頃は約30秒だったが延長された)」に更新した。この値は
  既存方針(即時1回のみリトライ)の妥当性を裏付ける材料になる。一方、失敗レスポンス時に
  トークン自体が消費済み扱いになるかは二次情報でも確認できず、LINE公式ドキュメントへの
  WebFetchは引き続きegress制約でブロックされることを再確認した(line-image-content-api-review.md
  と同様の制約)。実LINE接続後に一次情報での最終確認が必要な点は変わらない。
- フェーズ67(2026-08-17 14:00 UTC): aircon-pashaが2026-08-17 09:00 UTCに新規作成した
  llm-api-cost-estimate.mdと同種の試算が本ventureには未着手だった点に対応し、
  llm-api-cost-estimate.mdを新規作成した。llm-system-prompt-draft.md(18,036文字)・
  schema/output.schema.json(9,854文字)の現行ドラフト規模からトークン数を概算し、
  Claude Sonnet 5・シナリオB・プロンプトキャッシュ利用時で生成1回あたり約3.26円という
  試算結果を得た。pricing-plan.mdの従量単価(100〜150円/回)・基本料実質単価
  (約199〜248円/回)と比較していずれも1.3〜3.3%程度にとどまり、subscription-billing-
  cost-estimate.mdが結論づけた「決済手数料が粗利率を左右する優先コスト項目」という結論を
  補強する形で、LLM API原価も事業性を圧迫する主要因にはならないと確認した。正確な
  トークン数の実測(`count_tokens`)・プロンプトキャッシュの1時間TTL採用可否は、
  実LLM接続後の課題として残る(オーナー承認待ち)。
- フェーズ68(2026-08-17 20:00 UTC): これまでsubscription-billing-cost-estimate.md
  (決済手数料+Firestore原価)とllm-api-cost-estimate.md(LLM API原価)に分かれていた
  原価試算を統合し、unit-economics-estimate.mdを新規作成した。3プランとも「含まれる
  生成回数を使い切る」前提で月次粗利を試算した結果、キャッシュなしでも粗利率91.9〜92.8%、
  プロンプトキャッシュ(1時間TTL)導入時は94.8〜95.1%まで改善する見込みと確認し、
  line-reservation-aiと同様に決済手数料・LLM API原価いずれも単体では事業性を左右しない
  水準であることを合算ベースでも裏付けた。プラン間で粗利率にほぼ差がないことから、
  pricing-plan.mdの従量単価設計(上位プランほど単価を下げる)は粗利率を大きく損なわずに
  成立していることも確認できた。
- フェーズ69(2026-08-17 22:00 UTC): limit-approaching-notification-design.md「6. 今後の課題」
  に残っていた、「残り2回」通知閾値がプラン(ライト/スタンダード/セッター複数)間で固定で
  よいかをnotification-threshold-per-plan-review.mdで机上検討した。ライト・スタンダードは
  想定利用頻度から4〜7.5日の猶予があり妥当だが、セッター複数プランは複数セッターの一斉
  更新により猶予が数時間〜1日に圧縮されるリスクが構造的に高いと判明。実測データが取れる
  までは全プラン「残り2回」を維持しつつ、`usage_counter`実装時に「プラン→閾値」マッピング
  として外だし設計しておき、将来セッター複数プランのみ引き上げが必要と判明した場合も設定
  変更のみで対応できる方針とした。
- フェーズ70(2026-08-18 02:00 UTC): フェーズ69の暫定方針に沿って、月間生成回数カウント・
  上限接近通知(limit-approaching-notification-design.md 5節)を`prototype/cloud_function_webhook.py`
  に実装した。`UsageCounterProtocol`(`get_count`/`increment`)と検証用スタブ
  `InMemoryUsageCounter`、`PLAN_MONTHLY_LIMITS`/`PLAN_OVERAGE_UNIT_PRICE_JPY`/
  `PLAN_NOTICE_THRESHOLDS`という「プラン→値」マッピング3種、通知文言を組み立てる
  `build_usage_notice()`を新規追加し、`process_memo_event()`にキーワード専用引数
  `usage_counter`/`plan`/`month`を追加して統合した(status=="generated"時のみカウント、
  未接続時・userId不明時は従来通りスキップする後方互換設計)。境界値テスト10件を追加し
  既存分含め全95件パス。実Firestore接続は引き続きオーナー承認待ち(pending-approval.md参照)。
- フェーズ71(2026-08-18 05:00 UTC): line-reservation-aiには存在するがcourse-set-pashaには
  未着手だったデプロイ手順書(deployment-runbook.md)を新規作成した。GCPプロジェクト作成〜
  Firestore(usage_counter専用)有効化〜Cloud Functionsデプロイ〜LINE公式アカウント開設〜
  結合テストの手順を、line-reservation-aiのdeployment-runbook.mdを踏襲しつつ本venture固有の
  差分(会話状態を持たない単発リクエスト/レスポンス型のためCloud Tasksへの非同期化・複数
  Function分割が不要、Firestoreはusage_counter専用の最小構成のみでline-reservation-aiのような
  複合インデックスが不要)を反映して整理した。本ドキュメント作成自体は机上整理のみで、
  実際のGCPプロジェクト作成・課金は一切行っていない(引き続きオーナー承認待ち)。
- フェーズ72(2026-08-18 09:00 UTC): subscription-cancellation-flow-design.mdの
  「未検証の仮説・次の課題」に残っていた、schema/output.schema.json(フェーズ54)で
  定義済みだったstatus=cancellation_intent/downgrade_intent/cancellation_unclearが
  `prototype/cloud_function_webhook.py`側では未実装(`format_reply_text()`に分岐が無く
  ValueErrorになる)という実装ギャップに対応した。CI1・CI2のbody文言に含まれる
  `{Stripeカスタマーポータル URL}`プレースホルダを実URLへ置換する
  `PortalLinkProvider`Protocol・`InMemoryPortalLinkProvider`スタブ・
  `render_subscription_procedure_notice()`を新規実装し、`process_memo_event()`に
  キーワード専用引数`portal_link_provider`を追加して統合した(llm_call・reply_client・
  usage_counterと同じ「差し替え可能なスタブ」設計方針を踏襲)。provider未接続・
  provider がNoneを返す・userId不明のいずれの場合も、壊れたプレースホルダ文字列を
  そのまま顧客に見せないよう`PORTAL_LINK_UNAVAILABLE_FALLBACK`(問い合わせ導線への
  差し替え)を返す安全側フォールバックとした。あわせて、デモ関数`_demo()`の
  `StubLlmClient`が`subscription_procedure_notice`フィールド欠落によりスキーマ検証に
  常時失敗し、生成成功パターンのデモが実際には検証失敗フォールバック文言を表示していた
  既存の実装漏れも発見・修正した。テスト7件(SubscriptionProcedureNoticeTest)を追加し
  既存分含め全45件パス(schema/validate_test_cases.pyの9件も引き続き全件パス)。
  実際のStripe Billing Portal Session API呼び出しへの接続(providerの実装差し替え)は
  引き続きオーナー承認待ちの範囲として残る。
- フェーズ73(2026-08-18 13:00 UTC): first-generation-notice-implementation-design.md
  (フェーズ61〜63で設計のみ・実装は残課題としていた「そのユーザーにとって生涯で最初の
  生成成功時のみ1回だけ確認案内を付記する」機能)を、フェーズ72までと同じ「差し替え可能な
  スタブ」方針で`prototype/cloud_function_webhook.py`に実装した。`FirstGenerationNoticeStoreProtocol`
  (`has_sent`/`mark_sent`)・検証用スタブ`InMemoryFirstGenerationNoticeStore`・確認案内本文を
  組み立てる`append_first_generation_notice()`を新規追加し、`process_memo_event()`に
  キーワード専用引数`first_generation_notice_store`/`gym_area_configured`(既定値True)を
  追加して統合した。判定は既存の`usage_counter.get_count()`(月間カウント)がincrement前に
  0かどうかで行い、`first_generation_notice_store`側の送信済みフラグと組み合わせて二重送信を
  防ぐ設計とした(design 2節の疑似コード準拠)。ただし設計3節が求める「count増分と
  notice_sent更新の単一書き込みでの原子性」は、本スタブ実装ではcount取得(判定用)→
  確認案内追記→フラグ更新→(plan指定時のみ)count増分、という複数ステップのままであり、
  実Firestore接続時に単一ドキュメント更新へまとめる作業は引き続き未着手として残る
  (現状はいずれもインメモリスタブのため実運用上の不整合リスクはない)。テスト8件
  (AppendFirstGenerationNoticeTest 2件・ProcessMemoEventFirstGenerationNoticeTest 6件)を
  追加し既存分含め全53件パス(schema/validate_test_cases.pyの9件も引き続き全件パス)。
  `gym_area_configured`は本来ユーザーごとの申込内容(ジム名・地域名設定有無)から
  決まる値だが、その永続化・参照経路(user設定ストア)自体は未設計のため、当面は
  呼び出し側が明示的に渡す前提の引数として残した(実Firestore接続後の課題)。
- フェーズ74(2026-08-18 16:00 UTC): フェーズ73の残課題だった`gym_area_configured`の
  実データ参照経路を、first-generation-notice-implementation-design.md 5節として設計した。
  申込フォーム提出時に書き込まれる`user_profile/{user_id}.gym_area_pairs`(usage_counterとは
  別ドキュメント、書き込み側は申込フォーム提出フロー自体で本venture対象外)の読み取り専用
  Protocol`GymAreaConfigStoreProtocol.is_configured(user_id)`として抽象化し、
  `prototype/cloud_function_webhook.py`に`InMemoryGymAreaConfigStore`(検証用スタブ)を実装した。
  `process_memo_event()`の引数を`gym_area_configured: bool = True`から
  `gym_area_config_store: Optional[GymAreaConfigStoreProtocol] = None`へ差し替え、
  未接続時(None)は従来通り「設定済み」を既定値として扱う安全側の挙動を維持した。
  テスト5件(InMemoryGymAreaConfigStoreTest 3件・ProcessMemoEventFirstGenerationNoticeTest
  2件)を追加し既存分含め全58件パス(schema/validate_test_cases.pyの9件も引き続き全件パス)。
  実際の申込フォーム提出フロー・実Firestore接続への配線自体は引き続きオーナー承認待ち。
- フェーズ75(2026-08-18 19:00 UTC): フェーズ74で残っていた、count増分と
  `first_generation_notice_sent`更新の単一書き込みでの原子性
  (first-generation-notice-implementation-design.md 3節)を実装した。`InMemoryUsageCounter`に
  `has_sent()`/`mark_sent()`(`FirstGenerationNoticeStoreProtocol`互換)と
  `increment_and_mark_notice(user_id, month, mark_notice_sent)`を新規追加し、
  `process_memo_event()`は`usage_counter`と`first_generation_notice_store`に**同一インスタンス**
  (実Firestoreの単一ドキュメントに相当)が渡された場合のみこの原子的経路を使うよう変更した
  (異なる2つのストアを渡す既存の呼び出し方は従来通り2ステップのまま、後方互換を維持)。
  `increment()`/`mark_sent()`が単体(原子的経路を介さず)で呼ばれたら失敗するスパイ
  (`_AtomicOnlyUsageCounter`)を新設し、原子的経路が実際に使われていることをテストで実証した。
  テスト10件新規追加(InMemoryUsageCounterAtomicNoticeTest 3件・
  ProcessMemoEventAtomicNoticeWriteTest 3件、既存分の一部見直し含め)、既存分含め全64件パス
  (schema/validate_test_cases.pyの9件・post_generation_checks/history_export関連も含め全121件パス)。
  実Firestoreでの単一ドキュメント`update()`呼び出しへの最終反映自体は、実Firestore接続
  (オーナー承認待ち)後の課題として引き続き残る。`user_profile/{user_id}.gym_area_pairs`を
  書き込む側(申込フォーム提出フロー自体の実装)も引き続き別課題として残る。
- フェーズ76(2026-08-18 20:00 UTC): フェーズ75で残っていた、`user_profile/{user_id}.gym_area_pairs`
  の書き込み側(申込フォーム提出フロー自体)を`application-form-submission-flow-design.md`として
  設計した。フォームツールはGoogleフォーム+Google Apps Script(GAS)Webhookを第一候補とし
  (無料・追加の有料SaaS契約不要、LP実装着手時にLP自前フォームへの切替を再検討する二段階移行)、
  GAS Webhookペイロードの想定形・正規化ルール(前後空白除去、カンマ区切り各要素の空白除去、
  `,,,`等の実質空入力を空文字列へ落とし込む安全側処理)・書き込み先(`user_profile`ドキュメントの
  `gym_area_pairs`フィールドへの全体上書き、追記ではない)を整理した。`prototype/`に新規モジュール
  `application_form_submission_flow.py`(`UserProfileStoreProtocol`・`InMemoryUserProfileStore`・
  `normalize_gym_area_pairs_raw()`・`handle_form_submission()`)を実装し、既存の
  `GymAreaConfigStoreProtocol`(cloud_function_webhook.py、読み取り専用)への依存を増やさず
  独立したモジュールとした。`InMemoryUserProfileStore`は`is_configured()`も同時に提供し、
  実Firestore接続後は単一の`FirestoreUserProfileStore`が両Protocolを満たす設計を見越した
  作りとした。テスト16件新規追加(`test_application_form_submission_flow.py`)、既存分含め
  prototype配下で全137件パス(schema/validate_test_cases.pyの9件も引き続き全件パス)。
  Googleフォーム自体の作成・GAS配置の実設定はオーナー承認待ちとして残る。
- フェーズ77(2026-08-20 21:00 UTC): フェーズ76で残っていた、LINE友だち追加時のuser_id
  事前紐付け経路を`line-user-id-linking-design.md`として設計した。検討の過程で、フェーズ76が
  暫定採用していた「フォームへのuser_id手入力」は誤入力リスク以前の問題として、一般の
  LINEユーザーがアプリUI上から自分のuser_idを確認する手段を持たず運用として成立しない
  ことが判明した。friend追加(`follow`イベント)時に短い連携コード(6文字・紛らわしい文字を
  除いた英数字・有効期限24時間・使い切り)を発行し、申込フォーム側の入力項目を
  「user_id」から「連携コード」に変更する方式へ切り替えた。`prototype/user_id_linking.py`に
  `issue_linking_code_on_follow()`・`resolve_linking_code()`・
  `handle_form_submission_with_linking_code()`を実装(既存の`handle_form_submission()`
  〈user_id版〉へ委譲する薄いオーケストレーターとし、フェーズ76のモジュールへの変更は
  行わなかった)。テスト11件新規追加、既存分含め全148件パス。実際の`follow`イベント受信・
  ウェルカムメッセージ送信・Googleフォーム項目名変更はいずれも実LINE API接続/フォーム実設定
  自体がオーナー承認待ちのため未着手として残る。
- フェーズ78(2026-08-20 22:00 UTC): フェーズ77の`line-user-id-linking-design.md`残課題で
  「実Firestore接続後の課題」として先送りしていた`pending_links`期限切れドキュメントの定期
  パージについて、掃除ロジック自体を`prototype/user_id_linking.py`に`purge_expired_links()`
  として実装した(有効期限24時間超のエントリを削除し削除件数を返す)。あわせて
  `LinkingCodeStoreProtocol`/`InMemoryLinkingCodeStore`に列挙用の`items()`を追加。Firestore
  ネイティブTTLは削除が最大24〜72時間遅延しうるため、スケジューラ発火型Cloud Functionや
  followイベント便乗でこの関数を明示的に呼ぶ経路も持てる設計とした(line-reservation-aiの
  `release_idle_conversations()`と同じ「実スケジューラ確定前に掃除ロジックだけ検証しておく」
  位置づけ)。`resolve_linking_code()`側の遅延削除と冪等に共存することも含めテスト4件新規追加、
  全152件パス。実Firestore接続・TTLポリシー設定自体はオーナー承認待ちのまま。
- フェーズ79(2026-08-20 23:00 UTC): フェーズ78で未確定だった`purge_expired_links()`の
  実行トリガー(スケジューラ発火型かfollowイベント便乗か)を`linking-code-purge-trigger-design.md`
  として検討した。実GCPスケジューラ設定・follow イベントハンドラ自体はいずれも実LINE API/GCP接続が
  前提でオーナー承認待ちのため今すぐ設定できない一方、本ventureの主要トラフィックである
  `process_memo_event()`(生成依頼Webhook)への便乗であれば既存エントリポイントに引数を足すだけで
  今すぐ実装できると判断し、line-reservation-aiの`maybe_run_idle_cleanup()`と同じ「前回実行から
  一定時間未満はスキップ」方式を採用した。状態を持たない関数群である`user_id_linking.py`に
  間引き状態を保持する小さなクラス`LinkingCodePurgeThrottle`(MIN_INTERVAL=1時間)を新設し、
  `cloud_function_webhook.py`の`process_memo_event()`に`linking_store`・`purge_throttle`・`now`の
  3つをオプション引数として追加、いずれかがNoneの場合(未接続時・既存呼び出し元)は従来通り
  スキップする後方互換設計とした。テスト8件新規追加(LinkingCodePurgeThrottle単体4件・
  process_memo_event配線4件)、course-set-pasha配下計160件パス。実Firestore接続・実follow
  イベントハンドラの実装自体はオーナー承認待ちのまま残る。
- フェーズ80(2026-08-21 01:00 UTC): フェーズ79で残っていた「実follow イベントハンドラの実装」
  のうち、実LINE API接続に依存しない処理ロジック自体(コード発行〜ウェルカムメッセージ組み立て〜
  返信)を`follow-event-welcome-message-design.md`として設計し、`cloud_function_webhook.py`に
  `process_follow_event()`・`format_welcome_message()`・`ApplicationFormLinkProvider`
  (Protocol、`PortalLinkProvider`と同型)として実装した。ウェルカムメッセージは(1)サービス概要、
  (2)連携コード、(3)申込フォームへの入力依頼、(4)有効期限、の4点を伝える固定テンプレートとし、
  実フォームURL確定までは`PORTAL_LINK_PLACEHOLDER`と同じ考え方のプレースホルダ
  (`APPLICATION_FORM_URL_PLACEHOLDER`)で埋める設計とした。linking-code-purge-trigger-design.mdの
  未解決事項だった「案B(followイベント便乗パージ)を実装時に追加するか」は、引数
  (`purge_throttle`)自体は`process_memo_event()`と同型で用意しつつ、MVP初期の呼び出し元では
  渡さず案Cのみ稼働を維持する(将来コード変更なしで有効化できる)形で解消した。テスト7件新規追加
  (正常系・プレースホルダ/実URL切替・非followイベント無視・userId欠落時・返信失敗時のコード
  保持・案B配線)、course-set-pasha配下計167件パス。実LINE API接続・Webhook本体でのイベント種別
  ディスパッチ(現状`event["type"]`によるfollow/message振り分け処理自体が未実装)は
  オーナー承認待ち・別途設計課題として残る。
- フェーズ81(2026-08-21 03:00 UTC): フェーズ80の残課題だった「Webhook本体でのfollow/message
  イベント種別ディスパッチの実装」を`webhook-event-dispatch-design.md`として設計し、
  `cloud_function_webhook.py`に`dispatch_webhook_events()`・`DispatchResult`(dataclass)として
  実装した。`events`配列を`event["type"]`で仕分け、followイベントは`process_follow_event()`へ
  そのまま、messageイベントは`merge_text_and_photo_events()`で束ねてから`process_memo_event()`へ
  渡す(followイベントが束ね処理に混入しないよう事前に絞り込む設計)。未対応種別
  (`unfollow`等)は`ignored_types`に記録するのみに留め、`reply_client`・`linking_store`・
  `llm_call`が未接続の場合は該当種別を処理せず素通りする安全側の挙動とした。テスト5件新規追加
  (follow/message混在時の振り分け、text-image束ねへのfollow混入なし確認、未対応種別の記録、
  未接続時の素通り2パターン)、course-set-pasha配下計172件パス。実HTTPリクエストボディの
  JSONパース〜`verify_line_signature()`との結線・実Cloud Functionsデプロイはいずれも実LINE API
  接続自体がオーナー承認待ちのため未着手のまま残る。
- フェーズ82(2026-08-21 06:00 UTC): フェーズ81の残課題だった「実HTTPリクエストボディの
  JSONパース〜`verify_line_signature()`との結線」を`receive-webhook-http-entry-point-design.md`
  として設計し、`cloud_function_webhook.py`に`receive_webhook()`・`WebhookReceiverResult`
  (dataclass)として実装した。生のリクエストボディ(bytes)を受け取り、署名検証失敗時は
  `dispatch_webhook_events()`を呼ばず401を返す、署名検証通過後に`json.loads()`でパースし
  失敗時は400(`invalid_json`)、`events`キーが配列でない場合も400(`missing_events`)を返す、
  検証・パースに成功した場合のみ`dispatch_webhook_events()`に委譲し200を返す、という
  line-reservation-aiの`webhook_receiver()`と同型の設計とした(違いはJSONパース自体を
  この関数内で行う点)。テスト4件新規追加(署名不正時401・dispatch不実行、不正JSON時400、
  events欠落時400、正常系での200・dispatch結果反映)、course-set-pasha配下計176件パス。
  実`functions_framework`のリクエストオブジェクトからのbody/署名ヘッダ取り出し配線・
  実Cloud Functionsデプロイ自体はオーナー承認待ちのため未着手のまま残る。
- フェーズ83(2026-08-21 09:00 UTC): フェーズ82の残課題だった、実`functions_framework`の
  リクエストオブジェクトからの`body`/署名ヘッダ取り出し配線を`main(request)`として実装した
  (receive-webhook-http-entry-point-design.md「残課題」追記)。`functions_framework`自体は
  インポートせず`request.get_data()`・`request.headers.get(...)`という同じインターフェースにのみ
  依存する設計としたため、実パッケージのインストール・実デプロイなしにローカルで単体テスト可能に
  した(テストは`_StubFlaskRequest`という軽量スタブで代替)。`channel_secret`は環境変数
  `LINE_CHANNEL_SECRET`から取得する設計とした。実LINE/実LLM/実Firestoreクライアントの組み立ては
  `get_runtime_dependencies()`という差し替え可能なファクトリ関数に切り出し、現時点
  (オーナー承認待ち)では空辞書(全依存未接続)を返す実装とした。`dispatch_webhook_events()`側の
  既存の「`reply_client`/`llm_call`が`None`ならイベント処理をスキップする」安全側フォールバックに
  より、未接続のまま呼び出しても例外にはならないことを確認済み。テスト5件新規追加
  (正常系でのbody/署名抽出・200返却、署名不正・ヘッダ欠落・環境変数未設定時の401、
  `get_runtime_dependencies()`の戻り値が`receive_webhook()`にそのまま渡せること)、
  course-set-pasha配下計190件パス。実Cloud Functionsデプロイ自体・`channel_secret`の実際の
  取得/保管方法(Secret Manager等)・`get_runtime_dependencies()`の実クライアントへの差し替えは、
  実GCPプロジェクト作成・実LINE公式アカウント接続を伴うためオーナー承認待ちのまま残る。
- フェーズ84(2026-08-21 15:00 UTC): webhook-event-dispatch-design.md(フェーズ81)の残課題
  だった「`unfollow`イベント受信時の扱い(連携コード・利用状況データの扱いをどうするか)」を
  unfollow-event-handling-design.mdとして決定した。要旨: (1)LINEのブロックとStripe
  サブスクリプション課金は別レイヤーの事象であり、本サービスがunfollowを検知して自動解約
  することはしない(ユーザー本人の明示的操作を要する事項のため)、(2)該当user_id宛の
  未使用連携コード(`pending_links`)は有効期限を待たず即時削除する(実害はないが不要と
  確定した時点で片付ける)、(3)`user_profile`・`usage_counter`・履歴データは一切削除・
  変更しない(再フォロー時に設定し直す手間を省く)。実装として`user_id_linking.py`に
  `delete_pending_links_for_user()`、`cloud_function_webhook.py`に`process_unfollow_event()`・
  `UnfollowProcessResult`を新設し、`dispatch_webhook_events()`の`unfollow`を`ignored_types`
  行きから専用の`unfollow_results`への振り分けに変更した(`postback`・`join`等の真に未対応な
  種別のみ引き続き`ignored_types`に記録)。テスト9件追加(`delete_pending_links_for_user()`3件、
  `process_unfollow_event()`5件、`dispatch_webhook_events()`のunfollow振り分け1件。既存の
  「未対応種別は無視される」テストは例示イベントを`unfollow`から`postback`へ差し替え)、
  course-set-pasha配下計190件パス。「ブロックしたのに課金だけ続く」状態への運用対応
  (オーナー向けFAQ整備等)、`user_profile`等の長期保存期間の上限整理(line-reservation-aiの
  data-retention-policy.mdに相当する文書が本ventureにまだ無い)は次の課題として残る。
- フェーズ85(2026-08-21 16:00 UTC): フェーズ84の残課題だった「`user_profile`・
  `usage_counter`等の長期保存期間の上限整理」をdata-retention-policy.mdとして新規作成した。
  line-reservation-ai/data-retention-policy.mdの構成を踏襲しつつ、本ventureが会話状態・
  履歴を永続化しない単方向バッチ処理である点(tech-stack.md)を踏まえ、対象を`user_profile`・
  `usage_counter`の2コレクションに絞って整理(`pending_links`は既存方針で確定済みのため
  対象外)。Stripeサブスクリプションの解約日を起点に1年保有後を削除候補とする方針、
  削除候補化後の最終確認経路(LINE push主経路・unfollow中は送達不可なため代替経路が必要な
  点)、`user_profile`/`usage_counter`はいずれもトップレベル単独ドキュメントで削除順序の
  論点が生じない点を整理した。残るのは、legal-notices-draft.mdへの反映、Stripe解約webhookを
  起点とする削除候補洗い出しの具体的トリガー設計(実Stripe接続後)、代替連絡経路の実際の
  収集項目確定(application-form-submission-flow-design.md実装確定後)、および
  unfollow-event-handling-design.md由来の「ブロックしたのに課金だけ続く」FAQ整備
  (本文書のスコープ外)で、いずれも次の課題として残る。
- フェーズ86(2026-08-21 18:00 UTC): フェーズ84・85で2回連続スコープ外として持ち越されていた
  「ブロックしたのに課金だけ続く」状態へのオーナー向けFAQ・問い合わせ対応文言整備を
  unfollow-billing-faq.mdとして新規作成した。ブロック中はLINE経由の能動的な案内が
  送達不可(unfollow-event-handling-design.md)であるため、(1)LP掲載用のFAQ文面
  (ブロックのみでは解約にならない旨の事前周知)、(2)ユーザーがメール等の別経路から
  問い合わせてきた場合にオーナー本人がそのまま使える返信テンプレート(subscription-
  cancellation-flow-design.mdの解約案内メッセージの要旨をメール向けに書き換えたもの)の
  2本立てで整理した。(1)は実際にlanding-page-copy-draft.mdのFAQセクションに4問目として
  反映した。残るのは、本サービス側から能動的に「ブロック中かつ契約継続中」のユーザーを
  検知して案内するプロアクティブな通知バッチの要否・設計(実LINE・実Stripe接続後の課題)、
  問い合わせ対応テンプレートの宛先メールアドレス確定(legal-notices-draft.mdの【要記入】
  項目確定後の課題)で、いずれも次の課題として残る。本フェーズはドキュメント作成のみで
  コード変更を伴わないため、既存テストへの影響なし(course-set-pasha配下既存190件は
  フェーズ83時点の確認から変更なしのはずだが、念のため再実行し確認する)。
- フェーズ87(2026-08-21 21:00 UTC): aircon-pasha README.mdフェーズ98の申し送り
  「実LLM接続後の生成品質検証プランをcourse-set-pasha・line-reservation-aiにも同様の形で
  展開する」に対応し、llm-quality-verification-plan.mdを新規作成した。output-samples-
  validation.mdの5ケース(G1〜G3・OOS1・II1)とschema/validate_test_cases.pyの解約意図
  検知ケース(CI1〜CI3)を対象に、厳守事項1〜9・7a別の検証観点・判定方法(機械チェック/
  人手)を整理した。aircon-pashaとの差分として、(1)course-set-pashaにはunchanged_areas
  本文突き合わせ・出力別絵文字上限チェックに相当する機械チェックスクリプト
  (post_generation_checks.py相当)がまだ存在しない点、(2)出力1のみ絵文字1〜2個を許容する
  点がaircon-pasha(全出力絵文字不使用)と異なる点、(3)厳守事項7a(解約意図検知)は
  course-set-pasha固有でCI1〜CI3が新規検証項目である点、を明記した。ドキュメント整理のみで
  APIキー取得・課金を伴わないため承認不要な範囲にとどめ、実際のLLM API呼び出しは引き続き
  オーナー承認待ち。次回はpost_generation_checks.py相当のunchanged_areas突き合わせ・
  絵文字上限チェックスクリプトの移植、または同プランのline-reservation-aiへの展開を検討する。
- フェーズ88(2026-08-21 22:00 UTC): フェーズ87の「次回」候補だった移植作業に着手する前に
  prototype/post_generation_checks.pyの現状を確認したところ、フェーズ87で「まだ存在しない」
  「移植が必要」としていたunchanged_areas本文突き合わせ(`check_unchanged_areas_not_mentioned_
  as_new()`)・出力別絵文字上限チェック(`check_emoji_usage_rules()`)は、実際には2026-08-09
  時点で既に実装・テスト済み(test_post_generation_checks.pyに対応するテストあり)であることが
  判明した。この誤りはフェーズ87作成時にoutput-samples-validation.mdの記述のみを参照し、
  prototype/配下の実装状況を直接確認しなかったことに起因すると考えられる。llm-quality-
  verification-plan.mdの該当箇所(検証観点表の#2・#9、「aircon-pashaとの差分」節、
  「残る未確定事項」節)を実装済みである旨に訂正し、移植不要であることを明記した。
  念のためprototype配下の全テスト(190件)を再実行しパスを確認した(コード変更は伴わないため
  想定通り)。次回はフェーズ87のもう一方の申し送りだった同プランのline-reservation-aiへの
  展開に着手する(その際は今回の教訓を踏まえ、着手前に必ずline-reservation-ai/prototype配下の
  既存実装を確認してから「未実装」判定を行う)。
- フェーズ89(2026-08-22 03:00 UTC): 「次にやること」に残っていたdata-retention-policy.md
  (フェーズ85)の「今後の課題」1点目、legal-notices-draft.mdへの保存期間・削除方針の反映を
  行った。legal-notices-draft.md 2.4節(保存期間・削除)を、data-retention-policy.mdが定めた
  内容(永続保存対象は`user_profile`・`usage_counter`の2種類のみ、Stripe解約日起点で1年保有後に
  削除候補化、削除候補化後はLINE push/申込フォーム収集の連絡先で最終確認、連絡不能時は
  オーナーが個別判断)で具体化した。ドキュメント整理のみでコード変更・外部接続を伴わないため
  承認不要な範囲にとどめた。次回はStripe解約イベント(webhook)起点の削除候補洗い出し
  トリガー設計(実Stripe接続後の課題として残置)以外の未着手領域、または本プランの
  line-reservation-aiへの展開状況の確認を優先する。
- フェーズ90(2026-08-22 06:00 UTC): フェーズ89の「次回」候補のうち、まず
  line-reservation-aiへの本プラン(llm-quality-verification-plan.md)展開状況を確認した。
  line-reservation-ai/llm-quality-verification-plan.md(2026-08-22 00:00 UTC作成済み)が
  既に存在し、会話エンジン型という特性差(自由文の下書き生成ではなく毎ターンの構造化出力
  分類)を踏まえた形で展開済みであることを確認した(追加対応不要)。あわせてoutput-samples-
  validation.mdを見直したところ、作成時(フェーズ7、2026-08-07)のG1〜G3・OOS1・II1の5件
  記載のまま、その後追加されたG4(複数エリア同時更新、フェーズ11)・CI1〜CI3(厳守事項7a、
  フェーズ54)が反映されていないドキュメント齟齬を発見した(llm-quality-verification-plan.md
  「残る未確定事項」でも指摘されていた点)。schema/validate_test_cases.pyを実行し全9件パスを
  再確認した上で、output-samples-validation.mdのサンプルケース一覧・結果を9件分に更新し、
  llm-quality-verification-plan.mdの該当箇所も解消済みとして訂正した。コード変更・外部接続は
  伴わずドキュメント整合性の修正のみのため承認不要な範囲。次回はStripe解約イベント起点の
  削除候補洗い出しトリガー設計(実Stripe接続後の課題として引き続き残置)以外の未着手領域を
  優先する。
- フェーズ91(2026-08-22 11:00 UTC): data-retention-policy.md(フェーズ85)の残課題だった
  Stripe解約webhook起点の削除候補洗い出しトリガー設計を
  stripe-cancellation-deletion-candidate-trigger-design.mdで行った。`customer.subscription.deleted`
  受信時に`user_profile/{user_id}`へ`deletion_candidate_at`(解約日+365日)を書き込む
  `mark_deletion_candidate_on_subscription_deleted()`、再契約時に取り消す
  `clear_deletion_candidate_on_subscription_reactivated()`、月次バッチから呼ぶ読み出し専用の
  `list_deletion_candidates()`の3関数を設計した。data-retention-policy.md時点では未整理
  だった「解約後1年以内に再契約した場合に削除候補フラグを取り消す」経路を新たに整理できた
  点が今回の主な進展。実際のStripe Webhook受信エンドポイント(署名検証・エンドポイント設計)
  自体はcourse-set-pashaにまだ存在せず、これは実Stripeアカウント接続後の課題として残置。
  設計のみでコード実装・外部接続は伴わないため承認不要な範囲にとどめた。
- フェーズ92(2026-08-22 14:00 UTC): フェーズ91・stripe-cancellation-deletion-candidate-
  trigger-design.mdで設計のみだった3関数(`mark_deletion_candidate_on_subscription_deleted()`・
  `clear_deletion_candidate_on_subscription_reactivated()`・`list_deletion_candidates()`)を
  `prototype/deletion_candidate.py`として実装した。`user_id_linking.py`の
  `LinkingCodeStoreProtocol`/`InMemoryLinkingCodeStore`と同じ「Protocol + インメモリ
  スタブ」構成で`ProfileDeletionCandidateStoreProtocol`/
  `InMemoryProfileDeletionCandidateStore`を用意し、実Firestore接続なしで机上検証できる
  形にした。テストは(1)解約日+365日の書き込み、(2)2回目解約時の最新解約日での上書き、
  (3)再契約時の取り消しと冪等性(初回契約時の`created`イベントでも実害がないこと)、
  (4)`list_deletion_candidates()`の境界値(ちょうどnow時点は含む/未来は除外)・複数
  user_id時のuser_id昇順ソート、をカバーした(テスト12件追加、course-set-pasha配下
  計202件パス)。design 4節で明示されていたとおり、実際のStripe Webhook受信エンドポイント
  (署名検証・イベント種別ディスパッチ、`receive-webhook-http-entry-point-design.md`の
  LINE版に相当するもの)はまだ存在せず、次の課題として引き続き残る。
- フェーズ93(2026-08-22 17:00 UTC): フェーズ92「次にやること」候補だった実Stripe
  Webhook受信エンドポイントのうち、実Stripeアカウント接続なしでも先行実装できる
  署名検証部分を`stripe-webhook-signature-verification-design.md`で設計し、
  `prototype/stripe_webhook.py`に`verify_stripe_signature()`として実装した。
  `Stripe-Signature`ヘッダ(`t=<timestamp>,v1=<sig>[,v1=<sig>...],v0=...`)を解析し、
  HMAC-SHA256で計算した期待署名といずれかの`v1`が一致するか(シークレットローテーション
  中の複数`v1`にも対応)、かつタイムスタンプが許容範囲(デフォルト300秒、公式ライブラリの
  既定値を踏襲)内かの両方を確認する。LINE版`verify_line_signature()`との違いとして、
  Stripe側はヘッダにタイムスタンプが埋め込まれておりリプレイ対策の許容範囲チェックが
  必要になる点、シークレットローテーション中は複数`v1`のいずれか一致で検証成功とする点、
  廃止済みの`v0`方式は一切参照しない点を整理した。`cloud_function_webhook.py`(LINE側)
  とは独立した新規ファイルとし、既存コードへの影響はゼロ。テストは
  `prototype/test_stripe_webhook.py`に8件新設(正常系、ヘッダ欠落・不正形式、署名不一致、
  タイムスタンプ許容範囲外(過去・未来)、シークレットローテーション時の後方一致、
  `v0`のみ存在時の拒否をカバー、course-set-pasha配下計210件パス)。設計時にあわせて、
  `follow-event-welcome-message-design.md`と`linking-code-purge-trigger-design.md`の
  残課題に記載が古いまま残っていた「followイベントのディスパッチ振り分け先が未実装」
  という記述が、フェーズ81〜83で既に`dispatch_webhook_events()`→`process_follow_event()`→
  `issue_linking_code_on_follow()`という経路として実装済みであることを確認し、両ファイルの
  記載を解消済みとして訂正した(コード変更なし、ドキュメント整合性の修正のみ)。
- フェーズ94(2026-08-22 20:00 UTC): フェーズ93「次にやること」候補だった実Stripe
  Webhook受信エンドポイントのうち、イベント種別(`customer.subscription.deleted`等)
  ディスパッチ〜`prototype/deletion_candidate.py`の3関数呼び出しを結ぶ部分を
  `stripe-webhook-event-dispatch-design.md`で設計し、`prototype/stripe_webhook.py`に
  `dispatch_stripe_event()`として実装した。Stripeの`customer`(カスタマーID)から内部
  `user_id`への解決は`resolve_user_id`という注入可能な関数として切り出し、実際の
  対応付けストア(未設計、実Stripe接続後の課題)を待たずに振り分けロジック自体を
  検証可能にした。`customer.subscription.deleted`→削除候補化、
  `customer.subscription.created`→常に取り消し(冪等)、`customer.subscription.updated`→
  status が`active`/`trialing`の時のみ取り消し、それ以外のイベント種別は無視、
  という分岐をカバーした。テストは`test_stripe_webhook.py`に`DispatchStripeEventTest`として
  9件追加(正常系3種・不正`created`・未解決customer・対象外status・未対応type、
  course-set-pasha配下計219件パス)。実際のHTTPエントリポイント
  (`verify_stripe_signature()`との結線)・`resolve_user_id`の実装・実Stripe接続は
  次の課題として残る。
- フェーズ95(2026-08-22 23:00 UTC): フェーズ94「次にやること」候補(1)だった、
  `verify_stripe_signature()`と`dispatch_stripe_event()`を結ぶHTTPエントリポイント本体を
  `stripe-webhook-http-entry-point-design.md`で設計し、`prototype/stripe_webhook.py`に
  `receive_stripe_webhook()`として実装した(LINE版`cloud_function_webhook.py`の
  `receive_webhook()`と対称の位置づけ)。署名検証失敗時は401(JSONパース・dispatch自体を
  呼ばない)、JSONパース失敗時は400(`error="invalid_json"`)、パース結果がdict以外の
  場合も400(`error="invalid_event"`)、それ以外は`dispatch_stripe_event()`に委譲し200を
  返す(`resolve_user_id`未解決・対象外イベント種別でもStripe再送ループを避けるため200)。
  テストは`test_stripe_webhook.py`に`ReceiveStripeWebhookTest`として5件追加(署名不正・
  JSON不正・非dictイベント・正常系での削除候補化・customer未解決時も200、course-set-pasha
  配下計224件パス)。実際の`main(request)`相当の配線(`functions_framework`リクエストからの
  `body`・`Stripe-Signature`ヘッダ取り出し)・`resolve_user_id`の実装・`webhook_secret`の
  実際の取得/保管方法は次の課題として残る。
- フェーズ96(2026-08-23 01:00 UTC): フェーズ95「残課題」(1)だった、
  `receive_stripe_webhook()`を実Cloud Functionsのリクエストオブジェクトに接続する
  `main(request)`本体を`stripe-webhook-cloud-function-entry-point-design.md`で設計し、
  `prototype/stripe_webhook.py`に実装した(LINE版`cloud_function_webhook.main()`と
  対称の構成)。`webhook_secret`は環境変数`STRIPE_WEBHOOK_SECRET`から取得。
  `get_stripe_runtime_dependencies()`を新設し、`store`は
  `InMemoryProfileDeletionCandidateStore()`、`resolve_user_id`は
  常に`None`を返す暫定実装とした。テストは`test_stripe_webhook.py`に
  `MainEntryPointTest`として5件追加(正常系・署名不正・ヘッダ欠落・環境変数未設定・
  `get_stripe_runtime_dependencies()`との結線、course-set-pasha配下計229件パス)。
  `resolve_user_id`の実装本体・`store`のFirestore化・`webhook_secret`の実際の
  保管方法は次の課題として残る。
- フェーズ97(2026-08-23 02:00 UTC): フェーズ96「残課題」(1)だった、
  `resolve_user_id`(`stripe_customer_id → user_id`変換)の実装本体を
  `stripe-customer-id-linking-design.md`で設計した。Stripe Checkout Session作成時に
  `client_reference_id`へ内部`user_id`を埋め込む前提で、`checkout.session.completed`
  イベントの`client_reference_id`・`customer`を`user_profile`ストアへ書き込む
  `handle_checkout_session_completed()`を`prototype/stripe_webhook.py`に新設し、
  `receive_stripe_webhook()`にこのイベント種別を`dispatch_stripe_event()`とは別経路で
  振り分ける分岐を追加した(`user_profile_store`引数を新設、未指定時は何もせず200)。
  `application_form_submission_flow.UserProfileStoreProtocol`/
  `InMemoryUserProfileStore`に`set_stripe_customer_id`/
  `get_user_id_by_stripe_customer_id`(逆引き)を追加し、この逆引きをそのまま返す
  `make_resolve_user_id()`ファクトリを新設。`get_stripe_runtime_dependencies()`は
  `InMemoryUserProfileStore()`を1つ生成して`resolve_user_id`・`user_profile_store`
  両方に共有させる構成に更新した。テストは`test_stripe_webhook.py`・
  `test_application_form_submission_flow.py`に計11件追加
  (`checkout.session.completed`の正常系・欠落系、`make_resolve_user_id()`、
  checkout完了後の`customer.subscription.*`解決を通しで確認するテストを含む、
  course-set-pasha配下計240件パス)。Stripe Checkout Session作成時に
  `client_reference_id`を設定する決済導線自体(申込フォーム提出後、どのUIから
  Checkoutを開始するか)は未設計のまま次の課題として残る。
- フェーズ98(2026-08-23 08:00 UTC): フェーズ97の残課題だった、Stripe Checkout Session
  作成時に`client_reference_id`へ内部`user_id`を設定する決済導線を設計した
  (`checkout-initiation-flow-design.md`)。トリガーはpricing-plan.mdの無料トライアル条件
  (カード登録不要・自動課金なし)に基づき「本人が有料プランへ進むボタンを押した時」のみとし、
  なりすまし決済導線を避けるためLINE LIFF経由でLINEのuserIdを取得する方式を採用した(LIFF
  アプリ自体の実登録はオーナー承認待ちとして扱う)。パラメータ組み立て部分を
  `build_checkout_session_params()`(`prototype/checkout_session.py`)として実装し、既存
  `stripe_customer_id`の再利用判定に使う`get_stripe_customer_id()`(順引き)を
  `application_form_submission_flow.py`に追加した。テスト5件新規追加(course-set-pasha配下
  計245件パス)。IDトークン検証・実Stripe API呼び出し・トライアル終了通知メッセージ自体は
  未着手のまま次の課題として残る。
- フェーズ99(2026-08-23 09:00 UTC): フェーズ98の残課題だった、トライアル終了通知メッセージ
  自体を設計した(`trial-end-notification-design.md`新規作成)。pricing-plan.mdの
  トライアル条件(14日間 or 生成5回到達のいずれか早い方)を踏まえ、(A)生成完了時の
  回数到達検知(便乗方式、aircon-pasha/course-set-pashaのlimit-approaching-notification-design.md
  と同じ手法)と(B)日次スケジューラによる期間到達検知の2経路のうちいずれか早い方で1回のみ
  送信する設計とし、通知メッセージ文言案(実績報告+checkout-initiation-flow-design.mdの
  LIFF決済導線へのCTA、自動課金なしの旨を明記)を作成した。「浮いた作業時間の目安」の
  試算値自体が未作成、トライアル開始起点(follow時 or 初回生成時)の確定、期間到達判定用の
  スケジューラ実装・生成一時停止判定の実装はいずれも次回以降の課題として残る。LIFFアプリの
  実登録・Cloud Scheduler実行環境の構築はオーナー承認待ちのため本フェーズでは机上設計のみ。
- フェーズ100(2026-08-23 11:00 UTC): フェーズ99の残課題だった、トライアル開始起点
  (初回follow時 or 初回生成時)を確定した(`trial-start-anchor-decision.md`新規作成)。
  follow時点ではまだ連携コード発行のみでサービス利用不可(申込フォーム提出・連携完了まで
  利用不能)なため、follow起点だと本人のタイミング次第で実質利用可能日数が目減りする不公平が
  生じる点、および生成回数条件(5回到達)が自然に初回生成時点をcount=1とする点を踏まえ、
  「初回生成成功時」を起点に確定した。first-generation-notice-implementation-design.mdが
  既に`usage_counter`に実装済みの`first_generation_notice_sent`判定(`is_first_generation`)に
  `trial_start_at`を便乗させる設計とし、pricing-plan.md「無料トライアル条件(仮)」・
  trial-end-notification-design.md 2節(B)の記述を確定内容に更新した。`trial_start_at`の
  実書き込みロジック(`increment_and_mark_notice()`への引数追加・テスト)、および
  (B)期間到達判定用の日次スケジューラ本体の設計はいずれも次回以降の課題として残る。
- フェーズ101(2026-08-23 12:00 UTC): フェーズ100の残課題だった、`trial_start_at`の実書き込み
  ロジックを実装した。`UsageCounterProtocol`に`set_trial_start_at_if_unset()`・
  `get_trial_start_at()`を追加(2ステップ書き込み経路用)、`AtomicNoticeUsageCounterProtocol.
  increment_and_mark_notice()`に`trial_start_at`引数(既定None)を追加し、trial-start-anchor-
  decision.md 3節の方針通り原子的書き込みに相乗りさせた。`InMemoryUsageCounter`側で両経路とも
  「既に値がある場合は上書きしない」冪等性を実装(初回生成成功時に1回だけ設定、以降不変という
  契約を保証)。`process_memo_event()`は既存の`should_mark_notice_sent`(初回生成成功時のみ真)
  をそのままtrial_start_atの書き込みトリガーとして再利用し、値は既存の`now`引数(JST、未指定時は
  `datetime.now()`)から算出する新規追加イベント・スケジューラなしの構成とした(first-generation-
  notice-implementation-design.mdと同じ「既存の生成完了フローに便乗」方針を踏襲)。テスト10件
  新規追加(`InMemoryUsageCounterTrialStartAtTest`・`ProcessMemoEventTrialStartAtTest`、
  course-set-pasha配下計255件パス)。次の課題である(B)期間到達判定用の日次スケジューラ本体の
  設計(`trial_start_at`から14日経過したユーザーの抽出・プッシュ送信)は未着手のまま残る。
- フェーズ102(2026-08-23 13:00 UTC): フェーズ101の残課題だった(B)期間到達判定用の日次
  スケジューラ本体を設計した(`trial-end-scheduler-design.md`新規作成)。line-reservation-ai/
  reminder-scheduler-design.mdと同じく「全ユーザー共通の単一日次ジョブ+範囲条件による
  抽出」の方式を採用し、`prototype/trial_end_scheduler.py`に選定ロジック
  `select_due_trial_end_notifications()`を実装した(trial_start_at設定済み・
  trial_end_notified_at未設定・upgraded_at未設定・14日以上経過の4条件)。設計の過程で、
  「有料転換済みユーザーを条件(B)の対象から除外する」ために必要な`upgraded_at`
  フィールドがusage_counter側にもstripe_webhook.py側にも存在しない既存ギャップを発見し、
  trial-end-scheduler-design.md 2節に対応方針(フィールドを新設し選定ロジックは先に
  実装、実際の書き込み配線は次回以降の課題とする暫定運用)として明文化した。テスト8件
  新規追加(`SelectDueTrialEndNotificationsTest`、course-set-pasha配下計263件パス)。
  次回はCloud Function D(`send_trial_end_notifications`)本体の実装、または
  `upgraded_at`書き込み配線(stripe_webhook.py `handle_checkout_session_completed()`)
  への着手を優先候補とする。
- フェーズ103(2026-08-23 18:00 UTC): フェーズ102の残課題だった`upgraded_at`書き込み配線
  (stripe_webhook.py `handle_checkout_session_completed()`)を実装した。
  `UsageCounterProtocol`/`InMemoryUsageCounter`(cloud_function_webhook.py)に
  `set_trial_start_at_if_unset()`と対称の`set_upgraded_at_if_unset()`・
  `get_upgraded_at()`を追加し、`handle_checkout_session_completed()`に
  `usage_counter`引数(省略可、デフォルトNoneで従来動作を維持)を追加して、紐付け成功時に
  `upgraded_at`を書き込むよう配線した。stripe_webhook.pyモジュール冒頭の「LINE側コードとは
  独立したファイル」という位置づけを踏まえ、`cloud_function_webhook.py`の具象クラスに
  直接依存させず、構造的部分型付け用の最小限のProtocol(`UpgradedAtWriterProtocol`、
  `set_upgraded_at_if_unset()`のみ要求)を新設して満たす形にした。`receive_stripe_webhook()`
  にも同引数を追加して素通しし、`get_stripe_runtime_dependencies()`のみ
  `InMemoryUsageCounter()`をimportして生成・返却するようにした(store・
  user_profile_storeと同じくプロセス起動ごとの初期化のため、実Firestore接続までは
  LINE側インスタンスと共有されない既知の限界がある点をtrial-end-scheduler-design.md
  2節に明記)。テスト5件新規追加(upgraded_at書き込み・冪等性・未指定時の非書き込み・
  紐付け失敗時の非書き込み・receive_stripe_webhook経由の配線確認、course-set-pasha配下
  計268件パス)。これによりtrial-end-scheduler-design.md 5節の残課題2点のうち1点が解消し、
  残るはCloud Function D(`send_trial_end_notifications`)本体の実装のみとなった。
- フェーズ104(2026-08-23 22:00 UTC): フェーズ103の残課題だったCloud Function D
  (`send_trial_end_notifications`)本体を`prototype/trial_end_scheduler.py`に実装した。
  trial-end-notification-design.md 3節の通知文面を`format_trial_end_notification_message()`
  として実装(line-reservation-aiのcloud_function_process_event.pyに存在しなかったLINE
  Push Message API用クライアント`LinePushClient`/`InMemoryLinePushClient`/
  `LinePushDeliveryError`を本venture向けに新規定義)、`select_due_trial_end_notifications()`
  (フェーズ102)と組み合わせて`send_trial_end_notifications()`として配線した。送信成功時
  のみ`usage_counter.set_trial_end_notified_at()`(本フェーズで新設、
  `UsageCounterProtocol`/`InMemoryUsageCounter`に`set_trial_start_at_if_unset`と対称の
  形で追加)を書き込み、送信失敗時は書き込まずに次回起動時の再試行に委ねる冪等性設計とした
  (line-reservation-ai/cloud_function_send_reminders.pyのsend_reminders()と同じ方式)。
  通知文面中の「投稿文生成: ○回」「浮いた作業時間の目安: 約○分」は、trial-end-
  notification-design.md 5節で試算値自体が未作成と明記されている通り、本フェーズでも
  プレースホルダ文字列のまま残した(実際の値を埋めるには期間集計ロジック・作業時間試算の
  別途設計が必要で、次回以降の課題)。CTAリンクは、checkout-initiation-flow-design.mdの
  LIFF方式決済導線がCheckout Session個別URLではなくLIFFアプリ自体の固定URLである点を
  踏まえ、`cloud_function_webhook.py`の`PORTAL_LINK_PLACEHOLDER`と同じ考え方の
  `LIFF_URL_PLACEHOLDER`とした。テスト9件新規追加(course-set-pasha配下計277件パス)。
  残る課題は3点: (1)通知文面の「○回」「○分」を実際の集計値・試算値に置き換える作業、
  (2)実際のCloud Scheduler新規作成・LIFFアプリ実登録〈いずれもオーナー承認待ち、
  pending-approval.md 2026-08-23 09:00 UTC記載分参照〉、(3)実Firestore接続後にLINE側・
  Stripe側で`usage_counter`インスタンスを共有できるようにする点(フェーズ103から継続)。
- フェーズ105(2026-08-24 01:00 UTC): フェーズ104の残る課題3点のうち(1)
  「通知文面の『○回』を実際の集計値に置き換える」に対応した。trial-end-notification-design.md
  5節が指摘していた「trial_start_atからの期間が月をまたぐため`usage_counter.get_count()`の
  単純な月次集計では正確に求まらない」問題に対し、月次カウンタとは別立ての専用カウンタ
  `trial_generation_count`(`increment_trial_generation_count()`/
  `get_trial_generation_count()`、`UsageCounterProtocol`に追加・`InMemoryUsageCounter`に実装)を
  新設した。`process_memo_event()`内で、生成成功時(status=="generated")かつ
  `plan`指定時の既存カウント処理ブロックに、`get_upgraded_at()`がNone(未アップグレード)の
  ユーザーのみを対象に積み増す1行を追加した(hasattr()判定による後方互換は既存の
  `set_trial_start_at_if_unset`等と同じパターン)。`trial_end_scheduler.py`側は
  `TrialUserState`に`trial_generation_count`フィールドを追加し、
  `format_trial_end_notification_message()`に`generation_count`引数を追加して「○回」を
  実値に置換、`send_trial_end_notifications()`は全ユーザー共通の文面を1回だけ組み立てる
  従来方式から、ユーザーごとに`trial_generation_count`が異なる値を持ちうるため1ユーザーずつ
  文面を組み立てる方式に改めた。テスト11件新規追加(course-set-pasha配下計288件パス)。
  「○分」(浮いた作業時間の目安)は、投稿作成時間の試算値自体が本venture未着手のため
  引き続きプレースホルダのまま残した(trial-end-notification-design.md 5節参照、次回以降の
  課題)。
- フェーズ106(2026-08-24 02:00 UTC): フェーズ105で残った「○分」(浮いた作業時間の目安)の
  試算値作成に対応した。sns-tone-research.mdが既に「個人経営ジムの投稿作成時間の定量データは
  公開情報から見当たらない」と結論づけていたため、追加のWebSearch調査より先に、1回の生成で
  作られる3点セット(SNS投稿文・LINE/Web告知文・課題入れ替え履歴記録、llm-api-cost-
  estimate.md「出力(3件の下書き)」節参照)を手動作成する場合の作業時間を項目別に積み上げる
  仮置き試算(content-generation-time-estimate.md新規作成)を行い、1回あたり平均15分
  (幅12〜18分)という値を採用した。`prototype/trial_end_scheduler.py`に
  `MINUTES_SAVED_PER_GENERATION`定数(=15)を新設し、`format_trial_end_notification_message()`
  に`minutes_per_generation`引数(デフォルト15)を追加して`generation_count × 15分`を
  「浮いた作業時間の目安」欄に埋め込むよう配線した。仮置き値であることを利用者にも透明にする
  ため、文言内に「1回あたり平均15分と仮定」という前提をそのまま残す設計とした。テスト3件
  新規追加(course-set-pasha配下計291件パス)。実ヒアリングによる検証は未実施のまま残る
  (content-generation-time-estimate.md「残課題」参照)。
- フェーズ107(2026-08-24 05:00 UTC): フェーズ106の残課題だった
  content-generation-time-estimate.md「残課題」1点目、「customer-interview-design.mdの
  想定ヒアリング項目に『投稿文作成にかかる時間』を追加する」の要否を確認した。
  customer-interview-design.md「ヒアリング項目」A.現状把握の質問3「告知文の作成に、1回
  あたりどのくらいの時間をかけていますか?」が既にこの検証観点をカバーしており、追加の
  質問新設は不要と判明した。content-generation-time-estimate.md「残課題」1点目に
  (解消済み)注記を追加し、customer-interview-design.md「未検証の仮説」節に、質問3の
  回答をMINUTES_SAVED_PER_GENERATION(=15分、フェーズ106)の妥当性検証にも直結させる旨を
  追記した(実ヒアリング自体はオーナー承認・実連絡待ちの範囲、既存のpending-approval.md
  記載事項の範囲内で変更なし)。ドキュメント整合性確認のみのため新規テスト追加なし
  (course-set-pasha配下は引き続き291件パス)。
- フェーズ108(2026-08-24 07:00 UTC): content-generation-time-estimate.md「残課題」に残って
  いた「15分という値の時給換算訴求軸への展開」(本ドキュメントの範囲外として保留していた項目)
  に対応した。landing-page-copy-draft.mdの料金・トライアル訴求セクション直後に「『時給換算』
  訴求(補足コピー案)」節を新設し、MINUTES_SAVED_PER_GENERATION(=15分、フェーズ106)×
  pricing-plan.mdの各プラン上限生成回数(ライト8回/スタンダード15回/セッター複数30回)から、
  ライト990円/時・スタンダード928円/時・セッター複数797円/時という「浮いた時間の価値」の
  試算コピー案を作成した。15分自体が実ヒアリング未検証の仮置き値である点はコピー内・
  「未検証の仮説」節の両方に明記し、見直し時は本節の金額も再計算が必要と記録した。
  content-generation-time-estimate.mdの当該残課題項目に(解消済み)注記を追加。ドキュメント
  作成のみのため新規テスト追加なし(course-set-pasha配下は引き続き291件パス)。
- フェーズ109(2026-08-24 10:00 UTC): content-generation-time-estimate.md「残課題」に残って
  いた、複数エリア同時更新時の(1)SNS投稿文・(2)LINE/Web告知文・(3)課題入れ替え履歴記録の
  按分方法を設計した。multi-area-mixed-case-review.mdの採用方針(エリアごとに区切って
  列挙・3エリア以上はさらに簡潔化)を踏まえ、(1)(2)は1エリア目が支配的で追加エリアは
  短い差分のみ(追加1エリアあたり仮置き2.5分)、(3)はhistory_rowsの要素数=更新エリア数に
  一致するため線形(1エリアあたり仮置き2.5分)とし、1回の生成イベント(更新対象エリア数n)
  あたり`minutes(n) = 10 + 5n`分という式を導出した(n=1で元のMINUTES_SAVED_PER_GENERATION=
  15と一致)。ただし本フェーズは設計のみにとどめ、prototype/trial_end_scheduler.py・
  cloud_function_webhook.pyへの実装反映(トライアル期間中のエリア更新総数を積み上げる
  専用カウンタ新設が必要)は次の課題として残した。ドキュメント作成のみのため新規テスト
  追加なし(course-set-pasha配下は引き続き291件パス)。
- フェーズ110(2026-08-24 13:00 UTC): フェーズ109の残課題だった按分式`minutes(n) = 10 + 5n`の
  実装反映を行った。cloud_function_webhook.pyのUsageCounterProtocolに
  `increment_trial_area_count(user_id, area_count)`/`get_trial_area_count(user_id)`を
  increment_trial_generation_countと対になる専用カウンタとして新設し(InMemoryUsageCounterにも
  実装)、process_memo_event()内でincrement_trial_generation_countと同じトリガー条件
  (status==generated・plan指定・未有料転換)で`len(instance["history_rows"])`を積み上げる
  よう配線した。trial_end_scheduler.pyはTrialUserStateに`trial_area_count`(既定None、
  未対応usage_counter実装からの後方互換用)を追加し、format_trial_end_notification_message()に
  `area_count`引数を新設。area_count指定時は`10×generation_count + 5×area_count`分・
  「1エリアの更新につき平均15分、複数エリア同時更新時は1エリア追加ごとにさらに約5分と仮定」
  という新文言、area_count未指定(None)時はフェーズ109以前の`15×generation_count`分・
  従来文言のまま、という後方互換のフォールバックにした。テスト14件追加
  (course-set-pasha配下305件パス・schema検証9件パス)。content-generation-time-estimate.md
  「現状の実装との差分・次の課題」に解消済み注記を追加。
- フェーズ111(2026-08-24 16:00 UTC): stripe-webhook-cloud-function-entry-point-design.md
  「残課題」がフェーズ96時点の記述のまま更新されておらず、`resolve_user_id`が「常時Noneを
  返す暫定実装」であるかのように読める状態だった点を点検・訂正した。実際には
  `prototype/stripe_webhook.py`の`get_stripe_runtime_dependencies()`はフェーズ97
  (`make_resolve_user_id()`導入)以降、`InMemoryUserProfileStore()`を1つ生成して
  `resolve_user_id`と共有し、`checkout.session.completed`で書き込んだ紐付けを同一プロセス内の
  `customer.subscription.*`解決で読める設計になっていたため、常時Noneを返す暫定実装ではないこと
  をコードで確認した。回帰防止として`GetStripeRuntimeDependenciesResolutionTest`
  (test_stripe_webhook.py)を新設し、(1)同一の`get_stripe_runtime_dependencies()`結果を使い回した
  場合はcheckout→subscription.deletedでcus_A→U1が解決されmarked_user_ids=["U1"]になること、
  (2)呼び出しごとに別インスタンスを生成した場合は紐付けが共有されずunresolved_customers=["cus_A"]
  になること(同一プロセス限定という既知の限界の明示)の2件を追加した。あわせて既存の
  `test_get_stripe_runtime_dependencies_output_is_accepted_by_receive_stripe_webhook`の
  「resolve_user_idが常にNoneを返す暫定実装のため」というコメントが誤解を生む記述だったため、
  「cus_Aは一度も紐付けられていないため未解決」という正しい説明に訂正した。テスト2件追加
  (course-set-pasha配下307件パス・schema検証9件パス)。design側「残課題」も現状(resolve_user_id
  は解決済み、残るのはFirestore化・webhook_secret保管方法)に更新した。承認不要な
  ドキュメント訂正・テスト追加のみで、外部サービスへの公開・アカウント作成等は今回発生して
  いないためpending-approval.mdへの追記なし。
- フェーズ112(2026-08-24 19:00 UTC): checkout-initiation-flow-design.md(フェーズ98)「残課題」
  3点目、IDトークン検証結果を受け取ってから`build_checkout_session_params()`(フェーズ98)へ
  橋渡しするエントリポイント本体が未設計だった点に対応した。stripe-webhook-http-entry-point-
  design.md(フェーズ95)の`receive_stripe_webhook()`と同じ考え方(検証・解決の実装は呼び出し元
  から注入し、エントリポイント自体は薄い配線とテスト可能な純粋関数にする)で
  `create_checkout_session()`を設計・実装した(checkout-session-endpoint-design.md、
  `prototype/checkout_session.py`)。`verify_id_token`(LIFF IDトークン検証、実LINE Platform
  API呼び出しは実LIFF登録後の課題として引き続き残る)・`user_profile_store`
  (`get_stripe_customer_id`)を注入依存とし、Authorizationヘッダ欠落・非Bearer形式・
  トークン無効の3パターンはいずれも401、成功時は200で`checkout_session_params`を返す設計
  とした。テスト6件追加(course-set-pasha配下313件パス・schema検証9件パス)。承認不要な
  設計・実装・テスト追加のみで、外部サービスへの公開・アカウント作成等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ113(2026-08-24 20:00 UTC): trial-end-notification-design.md「5. 今後の課題」に
  残っていた「(A)生成回数到達側の実装」に対応した。`process_memo_event()`の
  `increment_trial_generation_count()`呼び出し直後に、返り値が`TRIAL_GENERATION_LIMIT`
  (新設、`trial_end_scheduler.py`に`=5`。pricing-plan.md「生成5回到達」と一致)に達し、
  かつ`get_trial_end_notified_at()`が未設定の場合のみ、`format_trial_end_notification_message()`
  で組み立てた通知文を返信本文に便乗追記し`set_trial_end_notified_at()`を書き込む処理を追加した
  (`trial-end-condition-a-implementation-design.md`)。(B)期間到達側の日次スケジューラ
  (`select_due_trial_end_notifications()`)は既に`trial_end_notified_at is not None`を除外する
  設計だったため、どちらが先に発火しても「いずれか早い方で1回のみ」が保たれることを確認した。
  トライアル終了後の「生成一時停止」自体(4節で範囲外とされた部分)は本フェーズでも未実装のまま
  次回以降の課題として残す。テスト5件追加(course-set-pasha配下318件パス・schema検証9件パス)。
  承認不要な実装・テスト追加のみで、外部サービスへの公開・アカウント作成等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ114(2026-08-25 03:00 UTC): フェーズ113で未実装のまま残っていたtrial-end-
  notification-design.md「4. トライアル終了後(未アップグレード)の挙動」の「生成一時停止」を
  実装した。`process_memo_event()`の冒頭(LLM呼び出しより前)に`_is_generation_paused()`を
  追加し、`get_trial_end_notified_at()`が設定済み(条件A/Bいずれかの終了通知が送信済み)かつ
  `get_upgraded_at()`がNone(未アップグレード)の場合のみ、LLM呼び出し・月間カウント・
  トライアル生成回数カウントのいずれも行わず`GENERATION_PAUSED_MESSAGE`(有料プラン登録
  LIFF URLプレースホルダ入り)を即座に返信する分岐を追加した。`MemoProcessResult`に
  `generation_paused`フラグを新設し呼び出し元から一時停止か否かを判別できるようにした。
  usage_counterが該当メソッド未対応の場合(未接続時)は既存の後方互換パターンを踏襲し常に
  Falseとし挙動は変わらない。テスト5件追加(LLM呼び出しが一切行われないことを検証する
  スタブ`_MustNotBeCalledLlmClient`を使用、course-set-pasha配下323件パス・schema検証9件パス)。
  実際の有料プラン登録LIFF URL・Checkout Session実装への差し替え(checkout-initiation-
  flow-design.md参照)は引き続きオーナー承認待ちの範囲として残る。承認不要な実装・テスト
  追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ115(2026-08-25 06:00 UTC): checkout-session-endpoint-design.md(フェーズ112)
  「残課題」2点目だった、`create_checkout_session()`を実Cloud Functionsのリクエスト
  オブジェクトに接続する`main(request)`本体を実装した
  (checkout-session-cloud-function-entry-point-design.md新規作成、stripe_webhook.main()と
  対称の構成)。`verify_id_token`実装本体(LINE Platform API実HTTPリクエスト)自体は
  LIFFアプリ実登録待ちで実装できないため、呼ばれたら`NotImplementedError`を送出する
  プレースホルダ`_verify_id_token_not_implemented()`を用意し、`main()`側で捕捉して
  `status_code=501`・`error="verify_id_token_not_implemented"`を返す設計とした
  (Authorizationヘッダ欠落・不正形式は従来通り401でverify_id_token未呼び出し、未実装は
  501で切り分け)。`get_checkout_runtime_dependencies()`も新設し、
  `user_profile_store`は`InMemoryUserProfileStore()`を使用(stripe側と同様、実運用では
  実Firestore接続後にプロセスをまたいだ引き継ぎが必要になる既知の限界が残る)。テスト4件
  追加(course-set-pasha配下327件パス・schema検証9件パス)。承認不要な設計・実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ116(2026-08-28 06:00 UTC): 直近3日間aircon-pashaへ作業が集中していたため、
  course-set-pashaの棚卸しに戻り、llm-quality-verification-plan.md「残る未確定事項」に
  対応した。aircon-pashaがフェーズ118で先行して作成したllm-quality-verification-results-
  template.mdと同じ考え方をcourse-set-pashaに展開し、同名ドキュメントを新規作成した。
  course-set-pasha固有の検証観点表(厳守事項1〜9・7a、aircon-pashaより1項目多い)・
  9ケース(G1〜G4・OOS1・II1・CI1〜CI3)にあわせて記録表を分割し(G1〜G4共通観点、
  G2固有の厳守事項2・3、複数エリア同時更新ケース固有の厳守事項6、OOS1・II1、
  CI1〜CI3の4グループ)、厳守事項7a(解約意図検知)はaircon-pashaに存在しない
  course-set-pasha固有の分岐であるためaircon-pasha側の記録と直接比較できない旨を
  総合結果サマリ欄に明記した。llm-quality-verification-plan.mdにも解消済みの旨を追記した。
  本ドキュメント自体はAPIキー取得・課金を伴わない空のテンプレートであり承認不要。次回は
  他venture・アイデア領域の前進、または本venture内で実LLM・実Firestore・実LIFF登録待ち
  (オーナー承認待ち)以外の残課題の棚卸しを優先候補とする。
- フェーズ117(2026-08-28 09:00 UTC): aircon-pashaがフェーズ139で指摘した「line-reservation-ai
  にのみ存在し本venture・aircon-pashaには無かった決済失敗(カード継続課金エラー)時の案内」
  設計の欠落に、本venture側でも対応した(payment-failure-dunning-design.md新規作成)。
  aircon-pashaのフェーズ139版を土台に、本venture固有の前提(`UserProfile`ではなく
  `UsageCounterProtocol`への状態管理メソッド追加という設計、postback方式ではなくLIFF経由の
  Checkout Session導線をCTAに使う既存方針、message-tone-variants.md相当の複数トーン切り替えを
  導入していない単一トーン)へ翻案し、業者向け通知文言4種(検知時・終了直前リマインド・
  制限モード移行時・復旧時)を作成した。既存の生成一時停止(`_is_generation_paused()`/
  `GENERATION_PAUSED_MESSAGE`、フェーズ114)と同じ骨格を流用しつつ、支払い方法更新には
  新規Checkout Session発行とは別にStripe Customer Portalが必要になる見込みがある点、
  および本venture自体のStripe Webhookイベント種別ディスパッチ機構がまだ`resolve_user_id`
  止まりで未整備なため決済失敗対応の前提として先にそちらの整備が必要になりうる点を、
  次回以降の検討課題として明記した。設計のみで、`UsageCounterProtocol`へのメソッド追加・
  `stripe_dispatch.py`相当への実装・Webhook配線はいずれも未着手のまま次回以降の課題として
  残した。承認不要な設計・ドキュメント作成のみで、外部サービスへの公開・アカウント作成・
  支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ118(2026-08-28 10:00 UTC): フェーズ117の申し送りだった
  payment-failure-dunning-design.md「残課題」の実装着手として、`UsageCounterProtocol`へ
  `get_payment_failure_detected_at()`/`set_payment_failure_detected_at()`/
  `clear_payment_failure_detected_at()`を追加し`InMemoryUsageCounter`にも実装した。
  制限モード(段階3)の判定は、design 6節が状態管理メソッドを3つしか挙げていなかった
  意図を汲み、別立ての状態フラグを追加せず検知時刻+猶予日数(`PAYMENT_FAILURE_GRACE_
  PERIOD_DAYS`=7日)から都度算出する`_is_payment_suspended()`として新設し(既存の
  `_is_generation_paused()`は変更せず、前提条件が排他的な別関数として追加)、
  `process_memo_event()`に`PAYMENT_SUSPENDED_MESSAGE`を返す分岐として配線した
  (`MemoProcessResult`に`payment_suspended`フィールドを新設)。また申し送りにあった
  「Stripe Webhookイベントディスパッチ機構が`resolve_user_id`止まり」という記述を
  `stripe_webhook.py`で確認したところ、`dispatch_stripe_event()`自体は
  `customer.subscription.*`3種別を既に処理しておりディスパッチ機構は存在するが、
  `invoice.payment_failed`・`invoice.payment_succeeded`の2種別が未対応という結論は
  正しかったと判明したため、payment-failure-dunning-design.md 6節に訂正を反映した。
  テスト7件追加、venture全体334件全件パス・schema検証9件パスを確認した。承認不要な
  設計・実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。
- フェーズ119(2026-08-28 14:00 UTC): フェーズ118の申し送りだった、Stripe Webhook
  イベントディスパッチ機構(`stripe_webhook.py`の`dispatch_stripe_event()`)への
  `invoice.payment_failed`・`invoice.payment_succeeded`ハンドラ追加に対応した。
  `_HANDLED_EVENT_TYPES`に2種別を追加し、aircon-pashaの`stripe_dispatch.py`
  (`payment_store`引数によるオプトイン方式)と同じ設計思想で`usage_counter`引数
  (未指定時は`ignored_types`扱いとする後方互換)を新設した。本ventureは
  `UsageCounterProtocol`に`payment_suspended_at`のような別立てフラグを持たない設計
  (フェーズ118で確定済み)のため、`invoice.payment_failed`受信時は
  `set_payment_failure_detected_at()`を呼ぶのみ、`invoice.payment_succeeded`受信時は
  `get_payment_failure_detected_at()`が非nullの場合のみ`clear_payment_failure_
  detected_at()`を呼ぶ(何も設定されていない場合は`payment_recovered_user_ids`に
  追加しない冪等設計)、という薄い実装にとどめた。`receive_stripe_webhook()`から
  `usage_counter`を`dispatch_stripe_event()`へも渡すよう配線し、
  `PaymentFailureUsageCounterProtocol`という薄いProtocolを新設して既存の
  `UpgradedAtWriterProtocol`と同じ「構造的部分型付けによる独立性」の方針を踏襲した。
  テスト9件新規追加(既存334件と合わせて343件、全件パス)、schema検証9件も引き続き
  パス確認済み。承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ120(2026-08-28 19:00 UTC): フェーズ119の申し送りだった、payment-failure-
  dunning-design.md 6節「猶予期間終了直前リマインドを送信するスケジューラ」の設計・実装に
  対応した(payment-failure-reminder-scheduler-design.md新規作成)。aircon-pashaの
  payment_failure_reminder_scheduler.py(フェーズ143)と同じ全体構成を踏襲しつつ、
  本ventureは`payment_suspended_at`のような別立て状態フラグを持たない設計(フェーズ118)
  のため、`select_due_payment_failure_reminders()`の抽出条件に上限側の条件
  (`経過日数 < 猶予期間7日`)を追加してaircon-pasha版の`payment_suspended_at is None`条件の
  代わりとした。`UsageCounterProtocol`に`payment_failure_reminder_sent_at`の
  get/set/clearを新設(`cloud_function_webhook.py`)し、`stripe_webhook.py`の
  `invoice.payment_succeeded`ハンドラでも決済失敗検知時刻とあわせてクリアするよう拡張した。
  CTAは本venture一貫のLIFF経由プレーンテキストリンク方式とし、Flex Message化は行わなかった。
  `prototype/payment_failure_reminder_scheduler.py`新規作成、テスト16件追加、
  venture全体358件全件パス・schema検証9件パスを確認した。次点は5節のStripe Customer
  Portal要否検討、または制限モード移行自体を能動的にオーナーへ知らせる通知の要否検討。
- フェーズ121(2026-08-29 01:00 UTC): payment-failure-dunning-design.md 4節末尾に先送りして
  いた「猶予期間中に決済が成功した場合の復旧通知の3分岐(制限モードからの復旧/猶予期間中の
  解消/状態リセットのみ)」の詳細設計・実装を行った。aircon-pashaのフェーズ146
  (`payment_recovery_notification.py`)と同じ考え方を移植したが、本ventureは
  `payment_suspended_at`のような保存済みフラグを持たず`_is_payment_suspended()`同様に
  検知時刻からの経過日数を都度算出する設計のため、`classify_payment_recovery()`は
  `payment_suspended_at`ではなく`now`(イベント受信時刻)を引数に取る点がaircon-pasha版
  との相違点。新規`prototype/payment_recovery_notification.py`に`classify_payment_
  recovery()`・`build_payment_recovery_message()`・`handle_payment_succeeded()`を実装、
  「制限モードからの復旧」は既存の「再開しました」文言、「猶予期間中の解消」は新設した
  `PAYMENT_CONFIRMED_IN_GRACE_MESSAGE`(「再開」ではなく「解消されました」と表現)を使用。
  テスト15件追加、venture全体373件全件パス・schema検証9件パスを確認した。承認不要な設計・
  実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していない
  ためpending-approval.mdへの追記なし。`stripe_webhook.py`の`dispatch_stripe_event()`を
  本モジュールへ差し替える実配線、および5節のStripe Customer Portal要否検討は次回以降の
  課題として残る。
- フェーズ122(2026-08-29 03:00 UTC): フェーズ121の申し送りだった、`stripe_webhook.py`の
  `dispatch_stripe_event()`を`payment_recovery_notification.handle_payment_succeeded()`へ
  差し替える実配線を行った。`dispatch_stripe_event()`・`receive_stripe_webhook()`に
  `push_client`引数(省略時は後方互換で通知なし)を新設し、`invoice.payment_succeeded`
  受信時に指定されていれば本モジュールへ委譲する設計とした。aircon-pashaはフェーズ147で
  同種の配線を`invoice.payment_failed`側のみ行い、`payment_failure.py`・
  `payment_recovery_notification.py`が別クラスの`LinePushDeliveryError`を持つ慣習上
  `invoice.payment_succeeded`側は次回以降の課題として残していたが、本ventureは
  `payment_recovery_notification.py`が`trial_end_scheduler.py`の
  `LinePushClient`/`LinePushDeliveryError`をそのまま再利用しているため、この制約なしに
  そのまま配線できた。送信失敗時(`OUTCOME_SEND_FAILED`)は状態を変更せずWebhookリトライに
  委ねる。テスト6件追加、venture全体379件全件パス・schema検証9件パスを確認した。承認不要な
  設計・実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生して
  いないためpending-approval.mdへの追記なし。
- フェーズ123(2026-08-29 06:00 UTC): payment-failure-dunning-design.md「残課題」に
  残っていた、5節「CTAリンクの実装課題」(Stripe Customer Portal(支払い方法更新用URL発行)の
  要否・実装方式の検討)に対応した。aircon-pashaフェーズ142と同じ結論で、既存の
  `PortalLinkProvider`Protocol(`render_subscription_procedure_notice()`が解約・
  ダウングレード案内向けに既に使用)をそのまま再利用でき、新規クライアント種別は不要と
  判明した。`cloud_function_webhook.py`の`PAYMENT_SUSPENDED_MESSAGE`(制限モード移行時の
  応答文言)が従来誤って新規Checkout用の`LIFF_URL_PLACEHOLDER`を埋め込んでいた
  (決済失敗からの復旧に必要なのは既存サブスクリプションのStripeカスタマーポータルであり、
  新規申込用のLIFFリンクとは別物という5節の指摘どおりの不整合)ため、`PORTAL_LINK_
  PLACEHOLDER`へ差し替えた上で、新設した`render_payment_suspended_message(portal_link_
  provider, user_id)`が`render_subscription_procedure_notice()`と同じ契約(未接続・
  user_id不明・URL取得失敗時は`PORTAL_LINK_UNAVAILABLE_FALLBACK`へ全文差し替え)で実URLへ
  置換する設計とした。`process_memo_event()`の制限モード分岐をこの関数経由に差し替えた
  (引数追加なし、既存の`portal_link_provider`引数をそのまま使う)。`PORTAL_LINK_
  PLACEHOLDER`/`PORTAL_LINK_UNAVAILABLE_FALLBACK`の定義位置をファイル前方へ移動し、
  解約案内・制限モード案内の両方から共有する構成に整理した。テスト3件追加(実URL置換/
  provider未接続時フォールバック/URL取得失敗時フォールバック)、venture全体382件全件パス・
  schema検証9件パスを確認した。承認不要な設計・実装・テスト追加のみで、外部サービスへの
  公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ124(2026-08-29 10:00 UTC): フェーズ123末尾に残っていた「決済失敗検知時通知は
  未対応のまま残る」を解消し、`invoice.payment_failed`受信時(段階1)の実送信配線を実装
  した。aircon-pashaフェーズ147の`handle_payment_failure_detected()`と同じ「送信成功時
  のみ状態を書き込む(送信失敗時はWebhookリトライに委ねる)」設計だが、aircon-pashaが
  Flex Message+ボタン形式なのに対し、本ventureは`payment_failure_reminder_scheduler.py`
  と同じプレーンテキスト+LIFF URL差し込み形式(design 4節「決済失敗検知時(猶予期間開始)」の
  文言をそのまま踏襲)を採った。`payment_recovery_notification.py`に`build_payment_
  failure_detected_message()`・`handle_payment_failure_detected()`を追加し、
  `stripe_webhook.py`の`dispatch_stripe_event()`の`invoice.payment_failed`分岐を
  `push_client`指定時はこの関数へ委譲するよう差し替えた(`StripeDispatchResult`に
  `payment_failure_detection_notification_failed_user_ids`を追加)。`push_client`は
  `invoice.payment_succeeded`側(フェーズ122)と共通の引数をそのまま使い回せた。3日前
  リマインド(`payment_failure_reminder_scheduler.py`)は既存対応済みのため、design 4節の
  3種類の通知(段階1検知時・3日前リマインド・制限モード移行時)のうち残るは制限モード
  移行時(段階3)の能動的通知のみとなった(README「残課題」参照)。テスト9件追加
  (`payment_recovery_notification`側4件・`stripe_webhook`側3件・メッセージ整形2件)、
  venture全体391件全件パス・schema検証9件パスを確認した。承認不要な設計・実装・テスト
  追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
  なお`payment_failure_reminder_scheduler.py`の3日前リマインド文言・決済失敗検知時通知は
  同じ`LIFF_URL_PLACEHOLDER`誤用が残ったままで、いずれも全ユーザー共通の1回限りメッセージ
  整形をユーザーごとのポータルURL解決に対応させる改修が必要なため、次回以降の課題として残す。
- フェーズ125(2026-08-29 15:00 UTC): フェーズ124末尾で残った「design 4節の3種類の通知
  のうち残るは制限モード移行時(段階3)の能動的通知のみ」を解消した。これまでの通知は
  すべて顧客(ボルダリングジムオーナー)向けだったが、本フェーズが扱うのは本venture自体を
  営む運営者(オーナー)向けの通知であり、顧客への受動的な`PAYMENT_SUSPENDED_MESSAGE`返信
  (フェーズ118)とは別に、猶予期間超過(制限モード移行)を検知したら運営者へ能動的に
  知らせる仕組みが無いままだった点に対応した。本ventureは`payment_suspended_at`のような
  専用フラグを持たず`_is_payment_suspended()`の都度算出のみで判定しているため
  (フェーズ118)、`payment-suspension-owner-notification-design.md`を新規作成し、
  検知条件(`payment_failure_detected_at`から`grace_period_days`(7日)以上経過かつ
  `payment_suspension_owner_notified_at`未設定)・固定の送信先(`OWNER_LINE_USER_ID_
  PLACEHOLDER`、顧客ごとのuser_idではなく運営者1件固定)・冪等性(送信成功時のみ書き込み)
  ・復旧時のクリアを設計した。`prototype/payment_suspension_owner_notification.py`
  (`select_due_payment_suspension_owner_notifications()`・`send_payment_suspension_
  owner_notifications()`)を新規実装し、`cloud_function_webhook.py`の
  `UsageCounterProtocol`/`InMemoryUsageCounter`に`payment_suspension_owner_notified_at`
  の3メソッド(set/get/clear)を追加、`payment_recovery_notification.py`の
  `handle_payment_succeeded()`の2つの復旧分岐(`OUTCOME_SILENT_RESET`・通知成功時)双方に
  `clear_payment_suspension_owner_notified_at()`を追加して、将来の再決済失敗時にも
  オーナー通知が再度飛ぶようにした。テスト14件追加、venture全体405件全件パス・schema検証
  9件パスを確認した。承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし
  (実際のオーナーLINEユーザーIDの取得・実LINE API接続自体は既存の「実LLM呼び出し・実LINE
  API接続」承認待ち範囲に含まれるため新規追加なし)。
- フェーズ126(2026-08-29 18:00 UTC): payment-failure-dunning-design.md 5節末尾
  (フェーズ123追記分)に残っていた、`payment_failure_reminder_scheduler.py`の3日前
  リマインド文言の`LIFF_URL_PLACEHOLDER`誤用を解消した。詳細は下記「次にやること」の
  フェーズ126項目を参照。
- フェーズ127(2026-08-29 20:00 UTC): フェーズ126の残課題だった
  `payment_recovery_notification.py`の`build_payment_failure_detected_message()`の
  `LIFF_URL_PLACEHOLDER`誤用を解消した。詳細は下記「次にやること」のフェーズ127項目を参照。
- フェーズ128(2026-08-30 00:00 UTC): 各設計docの残課題を棚卸しした結果、
  payment-failure-reminder-scheduler-design.md 7節「今後の課題」に、既に実装済み
  (フェーズ123・125・126)にもかかわらず未対応扱いのまま残っていたドキュメント記載漏れを
  2点発見・解消した。(1)「制限モードへの移行を検知してオーナーへ知らせる能動通知が無い」
  という記載は、フェーズ125の`payment-suspension-owner-notification-design.md`・
  `prototype/payment_suspension_owner_notification.py`で既に実装済みだった。
  (2)「決済失敗リマインドの案内先URLを新規Checkout用LIFFか既存契約の支払い方法更新用
  Customer Portalかまだ未決着で、本ドキュメントは暫定でLIFF_URL_PLACEHOLDERをそのまま
  使う」という記載は、フェーズ123でCustomer Portal採用の決着がつき、フェーズ126で
  `payment_failure_reminder_scheduler.py`が実際に`PORTAL_LINK_PLACEHOLDER`・
  `PortalLinkProvider`ベースへ移行済みだった。コード変更は無し(ドキュメント整理のみ)、
  venture全体413件全件パスを再確認した。承認不要なドキュメント整理のみで、外部サービスへの
  公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ129(2026-08-30 03:00 UTC): payment-failure-dunning-design.mdの棚卸しを続け、
  フェーズ126末尾に残っていたドキュメント記載漏れを発見・解消した。「`payment_recovery_
  notification.py`の`build_payment_failure_detected_message()`も同じ`LIFF_URL_
  PLACEHOLDER`誤用が残っており、次回以降の課題として残す」という記載は、実際には
  フェーズ127で`render_payment_failure_detected_message(portal_link_provider,
  user_id)`への差し替えが既に完了しており(`prototype/payment_recovery_
  notification.py`163行目)、フェーズ128と同種の「実装済みなのに未対応扱いのまま」の
  記載漏れだった。コード変更は無し(ドキュメント整理のみ)、venture全体413件全件パス・
  schema検証9件パスを再確認した。承認不要なドキュメント整理のみで、外部サービスへの
  公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ130(2026-08-30 05:00 UTC): trial-end-scheduler-design.md 2節で「有料転換済み
  ユーザーの除外」用に新設した`upgraded_at`フィールドについて、`stripe_webhook.
  handle_checkout_session_completed()`が書き込む配線(フェーズ103)自体は完了していたが、
  それを`trial_end_scheduler.select_due_trial_end_notifications()`側の抽出条件へ実際に
  反映する経路(`TrialUserState`をusage_counterから読み取って組み立てる関数)が
  存在しなかった配線漏れを発見・解消した。`trial_end_scheduler.py`に
  `build_trial_user_states(usage_counter, user_ids)`を新設し、同一の
  `InMemoryUsageCounter`インスタンスを介して`handle_checkout_session_completed()`の
  書き込みが`select_due_trial_end_notifications()`の除外条件に実際に反映されることを
  確認する結線テスト(`StripeWebhookUpgradedAtToTrialEndSchedulerWiringTest`)を新設した。
  テスト4件追加、venture全体417件全件パス・schema検証9件パスを確認した。承認不要な
  設計・実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。
- フェーズ131(2026-08-30 12:00 UTC): trial-end-notification-design.md・
  limit-approaching-notification-design.mdの棚卸しを続け、既に実装済みにもかかわらず
  未対応扱いのまま残っていたドキュメント記載漏れを2点発見・解消した。
  (1)limit-approaching-notification-design.md 1節「tech-stack.md本体の更新は次回以降の
  課題として残す」という記載は、実際にはtech-stack.md「次のステップ候補」
  2026-08-14 11:00 UTC分で月間生成回数カウント用のコンポーネント5として既に反映済み
  だった。(2)trial-end-notification-design.md 5節「(B)期間到達判定用の日次スケジューラ
  実装、および『生成一時停止』判定の実装は次回以降の課題として残す」という記載は、
  (B)は`prototype/trial_end_scheduler.py`の`select_due_trial_end_notifications()`として、
  「生成一時停止」判定はフェーズ114で`_is_generation_paused()`として、いずれも同ドキュメント
  4節に記載済みの通り既に実装済みだった。コード変更は無し(ドキュメント整理のみ)、
  venture全体419件全件パス・schema検証9件パスを再確認した。承認不要なドキュメント整理のみで、
  外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ132(2026-08-30 15:00 UTC): onboarding-settings-and-self-check-design.mdの
  「残課題」節の棚卸しを行い、既に実装・反映済みにもかかわらず未着手扱いのまま残っていた
  ドキュメント記載漏れを2点発見・解消した。(1)「`usage_counter`への
  `first_generation_notice_sent`フィールド追加・`cloud_function_webhook.py`側での配線は
  実Firestore・実LINE API接続待ちのため未着手」という記載は、実際にはフェーズ73
  (スタブ/InMemory実装)・フェーズ74(`gym_area_configured`実データ参照経路)・フェーズ75
  (count増分とフラグ更新の単一書き込み原子性)で既に実装済みで、first-generation-notice-
  implementation-design.mdには正しく反映されていたが本ドキュメント側が未更新のままだった。
  (2)「ジム名・地域名の複数組入力の優先順位ルールをllm-system-prompt-draft.mdへ反映するのは
  次の課題」という記載は、実際にはフェーズ62で厳守事項4への反映が完了済みだった。いずれも
  コード変更は無し(ドキュメント整理のみ)、venture全体419件全件パス・schema検証9件パスを
  再確認した(フェーズ12・22・51・131と同種のドキュメント整合性メンテナンス)。承認不要な
  ドキュメント整理のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していない
  ためpending-approval.mdへの追記なし。
- フェーズ133(2026-08-30 19:00 UTC): data-retention-policy.mdの「今後の課題」節に残って
  いた「unfollow-event-handling-design.mdが別途今後の課題として残した『ブロックしたのに
  課金だけ続く』状態へのオーナー向けFAQ整備は、本文書のスコープ外として引き続き未着手」
  という記載が、実際にはフェーズ86・unfollow-billing-faq.mdで既に対応済みだった記載漏れを
  発見・解消した(README「次にやること」1708〜1709行目には正しくフェーズ86対応済みと
  記載されていたが、data-retention-policy.md本体側が未更新のままだった)。コード変更は
  無し(ドキュメント整理のみ)、venture全体419件全件パス・schema検証9件パスを再確認した
  (フェーズ12・22・51・128・129・131・132と同種のドキュメント整合性メンテナンス)。
  承認不要なドキュメント整理のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。
- フェーズ134(2026-08-30 22:00 UTC): payment-suspension-owner-notification-design.mdの
  「Cloud Function F」について、`stripe_webhook.dispatch_stripe_event()`が
  `invoice.payment_failed`受信時に書き込む`payment_failure_detected_at`と、
  `select_due_payment_suspension_owner_notifications()`が読む`payment_failure_detected_at`・
  `payment_suspension_owner_notified_at`が、実際に同一の`InMemoryUsageCounter`経由で
  つながることを確認する手段が存在しなかった配線漏れ(フェーズ130の
  `build_trial_user_states()`と同種の観点)を発見・解消した。`payment_suspension_owner_
  notification.py`に`build_payment_suspension_customer_states(usage_counter, user_ids)`を
  新設し、`test_payment_suspension_owner_notification.py`に
  `StripeWebhookPaymentFailureDetectedToOwnerNotificationWiringTest`を追加した
  (猶予期間〈7日〉未経過時は対象外のまま・経過後に対象へ入ること、および
  `send_payment_suspension_owner_notifications()`実行後は`payment_suspension_owner_
  notified_at`書き込みにより次回スキャンの対象から除外される〈二重送信しない〉ことの
  計2件)。テスト2件追加、venture全体421件全件パス・schema検証9件パスを確認した。
  承認不要な実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。
- フェーズ135(2026-08-31 05:00 UTC): payment-failure-reminder-scheduler-design.mdの
  「Cloud Function E」について、フェーズ130(trial_end_scheduler.build_trial_user_states)・
  フェーズ134(payment_suspension_owner_notification.build_payment_suspension_customer_states)
  と同種の配線漏れを発見・解消した。`stripe_webhook.dispatch_stripe_event()`が
  `invoice.payment_failed`受信時に書き込む`payment_failure_detected_at`と、
  `select_due_payment_failure_reminders()`が読む`payment_failure_detected_at`・
  `payment_failure_reminder_sent_at`が、実際に同一の`InMemoryUsageCounter`経由でつながる
  ことを確認する手段が存在しなかった。`payment_failure_reminder_scheduler.py`に
  `build_payment_failure_user_states(usage_counter, user_ids)`を新設し、
  `test_payment_failure_reminder_scheduler.py`に
  `StripeWebhookPaymentFailureDetectedToReminderSchedulerWiringTest`を追加した(検知から
  4日未満はリマインド窓の対象外・4日以上7日未満で対象・7日以上〈制限モード相当、
  payment_suspension_owner_notification側の対象へ切り替わる〉は対象外に戻ること、および
  `send_payment_failure_reminders()`実行後は`payment_failure_reminder_sent_at`書き込みに
  より次回スキャンの対象から除外される〈二重送信しない〉ことの計2件)。テスト2件追加、
  venture全体423件全件パス・schema検証9件パスを確認した。承認不要な実装・テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ136(2026-08-31 09:00 UTC): payment-failure-dunning-design.md 4節末尾に残っていた、
  「`invoice.payment_succeeded`受信時の実際の呼び出し配線(`stripe_webhook.py`の
  `dispatch_stripe_event()`は現状、通知を送らず状態クリアのみを行う実装〈フェーズ119〉の
  ままであり、本モジュールへの差し替えは次回以降の課題として残る)」という記載漏れを発見・
  解消した。実際には同ドキュメント6節・README上記フェーズ122で記載のとおり、
  `dispatch_stripe_event()`への`push_client`引数追加、`invoice.payment_succeeded`受信時に
  `payment_recovery_notification.handle_payment_succeeded()`へ委譲する配線はフェーズ122で
  既に完了しており(`test_stripe_webhook.py`で検証済み)、4節側の記載だけがフェーズ122実施後も
  未訂正のまま取り残されていた(フェーズ127・132・133と同種のドキュメント整合性
  メンテナンス)。コード変更は無し(ドキュメント整理のみ)、venture全体423件全件パス・
  schema検証9件パスを再確認した。承認不要なドキュメント整理のみで、外部サービスへの
  公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ137(2026-08-31 14:00 UTC): trial-end-scheduler-design.md 2節「『有料転換済み
  ユーザーの除外』という残課題への対応方針」の記載を棚卸しした結果、節冒頭・および節内の
  2箇所の注記が、フェーズ102(設計時点)における未解決のギャップをそのまま現在形で
  記述したままで、実際にはフェーズ103(`upgraded_at`書き込み配線)・フェーズ130
  (スケジューラ側読み取り配線・結線テスト)で既に解消済みだった記載漏れ(フェーズ127・
  132・133・136と同種のドキュメント整合性メンテナンス)を発見・解消した。節見出しに
  「(解消済み・フェーズ103/130)」を付記し、冒頭段落を過去形+解消済みの参照に改め、
  節内の2箇所の残存注記にも解消済みである旨の一文を追記した。コード変更は無し
  (ドキュメント整理のみ)、venture全体423件全件パス
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  `schema/validate_test_cases.py`9件全件パスを再確認した。承認不要なドキュメント整理のみで、
  外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または本venture内で
  未着手のまま残っている実LLM・実LINE API・実Stripe接続待ちの残課題(オーナー承認待ち)
  以外の棚卸しを優先候補とする。
- フェーズ138(2026-08-31 19:00 UTC): aircon-pashaには存在する
  `character-limit-fallback-design.md`(LINE Messaging APIのテキストメッセージ文字数上限
  超過時のフォールバック設計)が本ventureには一度も設計されていなかった点を発見し、
  設計・実装した。aircon-pashaは出力2件を別々のメッセージとして送るためフィールド単位で
  上限判定すればよかったが、本ventureはwebhook-processing-flow-design.md(フェーズ38)の
  方針により出力1・2・3を1通のメッセージにまとめて返信するため、組み立て後の全体テキスト
  (見出し・改行・history_rowsのCSV変換を含む)の長さで判定する必要がある点をaircon-pasha
  との構造的な違いとして整理した(character-limit-fallback-design.md新規作成)。
  `prototype/post_generation_checks.py`に`check_message_length_within_line_limit()`を
  新規実装(`_build_combined_reply_text_for_length_check()`で`format_generated_reply()`と
  同じ組み立てロジックを再現、循環import回避のため意図的にロジックを複製)し、
  `run_all_checks()`に組み込んだ。`prototype/cloud_function_webhook.py`には
  `LENGTH_LIMIT_FALLBACK_MESSAGE`(本venture固有の回避策として「更新エリア数を減らす」旨を
  追記)と`_is_length_limit_error()`を新設し、検証エラーがLINE文字数上限超過の場合のみ
  汎用の`VALIDATION_FAILURE_FALLBACK_MESSAGE`ではなく専用文言を返すよう分岐した
  (aircon-pashaのフェーズ103・105と同じ設計・命名パターン)。テスト8件追加
  (post_generation_checks側7件、cloud_function_webhook側1件、UTF-16サロゲートペア文字の
  境界値テストを含む)、venture全体431件全件パス・schema検証9件パスを確認した。実装自体は
  純粋なテキスト処理・分岐ロジックであり実LLM・実LINE API接続を必要としないため、承認待ちの
  ままでも着手可能と判断した(course-set-pashaのStripe署名検証実装等と同じ考え方)。承認不要な
  設計・実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生
  していないためpending-approval.mdへの追記なし。
- フェーズ139(2026-09-01 21:00 UTC): data-retention-policy.md・legal-notices-draft.mdが
  いずれも「削除候補化後の代替連絡経路として使うメールアドレスの収集項目は、
  application-form-submission-flow-design.mdの実装確定後に確認する」として先送りしていた
  課題を棚卸ししたところ、その前提自体が誤りで、onboarding-guide.md 1.が申込フォーム項目
  として当初から明記していた「連絡先メールアドレス」が、実際には`user_profile`のペイロード・
  スキーマ設計(application-form-submission-flow-design.md)にも`prototype/`実装にも一度も
  反映されていなかった記載漏れ(実装の空白)であることを発見した。contact-email-field-
  design.mdとして新規設計し、`user_profile/{user_id}.email`を`gym_area_pairs`と異なり
  必須フィールドとして追加した(`UserProfileStoreProtocol.set_email`/`get_email`、
  `InMemoryUserProfileStore`、`handle_form_submission()`の検証・書き込み)。実際のGoogle
  フォーム提出は連携コード経由の`handle_form_submission_with_linking_code()`
  (user_id_linking.py)が真のエントリポイントであるため、同関数が組み立てる`inner_payload`に
  `email`を素通しする配線漏れも合わせて修正した(この配線漏れを見落としたままだと、
  実フォーム経由の提出ではメールアドレスが一切保存されない状態になっていた)。テスト10件
  追加、venture全体438件全件パス・schema検証9件パスを確認した。data-retention-policy.md・
  legal-notices-draft.md・application-form-submission-flow-design.mdの該当記載も本フェーズで
  解消済みに更新した。承認不要な設計・実装・テスト追加・ドキュメント整理のみで、外部
  サービスへの公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの
  追記なし。
- フェーズ140(2026-09-01 22:00 UTC): stripe-webhook-event-dispatch-design.md(フェーズ94)
  4節「未解決事項・次の課題」とstripe-webhook-http-entry-point-design.md(フェーズ95)
  「残課題」に、いずれも`resolve_user_id`(`stripe_customer_id → user_id`変換)の実装が
  「未設計」のまま残っているという記載が残っていることを発見した。実際にはフェーズ97
  (stripe-customer-id-linking-design.md)・フェーズ98(checkout-initiation-flow-design.md)で
  `checkout.session.completed`受信時に`client_reference_id`・`customer`を`user_profile`へ
  書き込む方式として設計・実装済みで、`prototype/stripe_webhook.py`の
  `handle_checkout_session_completed()`・`make_resolve_user_id()`として現存する
  (stripe-webhook-cloud-function-entry-point-design.md側の同種の記載漏れは既に
  2026-08-24 16:00 UTCに解消済みだったが、本フェーズで確認した2ファイルは見落とされたまま
  残っていた)。両ファイルの該当箇所を解消済みとして訂正した。ドキュメント間の整合確認・
  記載修正のみでコード変更は無し、venture全体438件全件パス・schema検証9件パスを再確認した。
  承認不要なドキュメント整理・アイデア追加のみで、外部サービスへの公開・アカウント作成・
  支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ141(2026-09-02 01:00 UTC): payment-failure-dunning-design.md(フェーズ117作成)
  「背景」節に残っていた記載漏れを発見・解消した。「解約時のデータ削除候補化
  (stripe-cancellation-deletion-candidate-trigger-design.md相当は本venture未着手、別課題)」
  という記述は誤りで、実際にはフェーズ91(2026-08-22)の時点で本venture自身が
  stripe-cancellation-deletion-candidate-trigger-design.mdとして既に設計済みだった
  (フェーズ140で発見・修正した2件の記載漏れと同種、フェーズ117作成時点で既存ドキュメントの
  存在を見落としていたもの)。該当箇所を、フェーズ91で既に設計済みである旨・フェーズ117
  作成時点での誤記であった旨に訂正した。ドキュメント間の整合確認・記載修正のみでコード
  変更は無し、venture全体438件全件パスを再確認した。承認不要なドキュメント整理・アイデア
  追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ142(2026-09-02 04:00 UTC): unfollow-billing-faq.md「今後の課題」に残っていた
  「本サービス側から能動的に『ブロック中かつ契約継続中』のユーザーを検知するプロアクティブな
  通知バッチの要否・設計は未着手」に対応した。着手前に、そもそも本venture側に
  「誰がLINEをブロックしたか」を記録する手段自体が無かった(`process_unfollow_event()`が
  design 2節の通り`pending_links`削除のみを行う実装だったため)ことを発見し、
  aircon-pashaフェーズ167と同種の記載漏れであることを確認した。blocked-but-billing-
  detection-design.mdとして新規設計した(aircon-pashaと異なり本ventureは`current_plan_id`
  フィールドを持たないため、既存の`deletion_candidate_at`(フェーズ91)を再利用する設計とした
  点が差異)。`application_form_submission_flow.UserProfileStoreProtocol`に
  `is_following`/`all_user_ids`を追加、`cloud_function_webhook.process_follow_event()`/
  `process_unfollow_event()`/`dispatch_webhook_events()`にfollow/unfollowイベント受信時の
  `is_following`更新配線を追加し、`prototype/blocked_but_billing_candidates.py`に
  `list_blocked_but_billing_candidates(profile_store, deletion_store)`
  (`is_following=False`かつ`stripe_customer_id`設定済みかつ`deletion_candidate_at`未設定の
  user_idを洗い出す読み出し専用関数)を新規実装した。unfollow-event-handling-design.md
  論点3(user_profileは一切変更しない)には`is_following`のみ例外である旨を注記追加した。
  テスト16件追加(is_following往復2件・all_user_ids2件・follow/unfollowイベント処理4件・
  dispatch結線1件・候補洗い出しロジック6件・既存挙動に影響がないことの確認1件)、
  venture全体454件全件パス・schema検証9件パスを確認した。候補一覧を実際にオーナーへ届ける
  手段(バッチ実行主体・通知チャネル)はaircon-pashaと同様に未設計のまま残る
  (blocked-but-billing-detection-design.md「残る限界・今後の課題」参照)。承認不要な
  設計・実装・テスト追加・アイデア追加のみで、外部サービスへの公開・アカウント作成・
  支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ143(2026-09-02 06:00 UTC): フェーズ142の残課題だった「候補一覧を実際にオーナーへ
  届ける手段(バッチ実行主体・通知チャネル)」の設計・実装を行った。
  payment-suspension-owner-notification-design.md(フェーズ125)が既に確立した「顧客ごとの
  user_idではなく固定のオーナー1件へLINE Push」というチャネル設計をそのまま踏襲し、
  blocked-but-billing-owner-notification-design.mdとして新規設計した。冪等性は
  payment_suspension_owner_notified_atと同型の新規フィールド
  `blocked_but_billing_owner_notified_at`(1候補=1回のみ通知、digest形式は採らない)を
  `user_profile`側に追加する設計とした。`prototype/blocked_but_billing_owner_
  notification.py`に`select_new_blocked_but_billing_candidates_for_notification()`
  (未通知候補の絞り込み)・`send_blocked_but_billing_owner_notifications()`(Cloud
  Function G相当、送信成功時のみ通知済みとして記録)を実装した。フォロー再開・解約確定時の
  `blocked_but_billing_owner_notified_at`クリア配線は設計のみで実装は次回以降の課題として
  残る(design 4節・6節)。テスト10件追加、venture全体464件全件パス・schema検証9件パスを
  確認した。承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ144(2026-09-02 09:00 UTC): フェーズ143の残課題だった、
  blocked-but-billing-owner-notification-design.md 4節「クリア」で設計した
  `blocked_but_billing_owner_notified_at`のクリア配線を実装した(design 6節には実装済みの
  旨を記載していたが、本README側への記載が漏れていたための追記)。
  `application_form_submission_flow.UserProfileStoreProtocol`/`InMemoryUserProfileStore`に
  `set_blocked_but_billing_owner_notified_at`/`get_blocked_but_billing_owner_notified_at`/
  `clear_blocked_but_billing_owner_notified_at`を追加し、
  `cloud_function_webhook.process_follow_event()`の`set_is_following(user_id, True)`実行時、
  および`stripe_webhook.dispatch_stripe_event()`の`customer.subscription.deleted`分岐
  (`mark_deletion_candidate_on_subscription_deleted()`実行時)の両方にクリア呼び出しを配線
  した。`dispatch_stripe_event()`に`user_profile_store`引数を新設し、
  `receive_stripe_webhook()`側で既存の`user_profile_store`(checkout.session.completed経路と
  共有)をそのまま渡すことで新規の依存関係追加なしに実現した。テスト7件追加、venture全体
  471件全件パス・schema検証9件パスを確認した。承認不要な実装・テスト追加のみで、外部
  サービスへの公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの
  追記なし。
- フェーズ145(2026-09-02 14:59 UTC): 各設計docの残課題を棚卸ししたところ、
  character-limit-fallback-design.md冒頭の「実装未着手・動作未検証」、および「残課題」節に
  残っていた「`check_message_length_within_line_limit()`の実装・`cloud_function_webhook.py`
  への配線は本フェーズに続けて着手する」という記載が、実際にはドキュメント自体を新規作成した
  フェーズ138(2026-08-31 19:00 UTC)の中で設計と同時に実装・テスト追加まで完了済み
  だったにもかかわらず更新が漏れていた記載漏れ(aircon-pashaのフェーズ167・172等と同種の
  ドキュメント棚卸し)であることを発見・解消した。コード変更は無し(ドキュメント整理のみ)、
  venture全体471件全件パスを再確認した。承認不要なドキュメント整理のみで、外部サービスへの
  公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ146(2026-09-02 15:59 UTC): pricing-plan.md「未検証の仮説」に残っていた従量単価
  (100〜150円/回)の妥当性検証(要検証のまま)に対応した。これまでllm-api-cost-estimate.md
  (原価側)のみだった検証に加え、WebSearchで「クラウドソーシング SNS投稿文作成 相場」を
  調査し、人手発注の相場(1件あたりおおむね200円〜2,000円程度)と比較する価値側の検証を
  新規にoverage-price-value-validation.mdとして作成した。本ventureの従量単価は人手発注の
  相場よりも安い水準にあり、原価側・価値側の両面から妥当(むしろ保守的)と判断した。ただし
  演者本人の執筆時間削減という本ventureの提供価値は人手外注とは性質が異なる点、検索結果に
  基づく概算である点は留保として明記した。コード変更は無し(調査・ドキュメント作成のみ)、
  venture全体471件全件パスを再確認した。承認不要な調査・ドキュメント作成のみで、外部
  サービスへの公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの
  追記なし。
- フェーズ147(2026-09-02 22:57 UTC): trial-start-anchor-decision.md(フェーズ100作成)
  5節「今後の課題」に残っていた「`trial_start_at`の実書き込みロジックは次回以降の実装
  フェーズで行う」「(B)期間到達判定用の日次スケジューラ本体は...引き続き未着手」という
  2件の記載が、実際にはいずれも直後のフェーズ101(`set_trial_start_at_if_unset()`・
  `get_trial_start_at()`・`increment_and_mark_notice()`への`trial_start_at`引数追加)・
  フェーズ102(`trial-end-scheduler-design.md`新規作成、`prototype/trial_end_scheduler.py`の
  `select_due_trial_end_notifications()`・`send_trial_end_notifications()`実装)で解消
  済みだったにもかかわらず、本ドキュメント側の更新が漏れていた記載漏れ(フェーズ140・141・
  145・aircon-pashaフェーズ167・172・173等と同種のドキュメント棚卸し)であることを発見・
  解消した。コード変更は無し(ドキュメント整理のみ)、venture全体471件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証9件パスを
  再確認した。承認不要なドキュメント整理・アイデア追加のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ148(2026-09-03 00:00 UTC): payment-failure-dunning-design.md 5節に
  「Portalセッション作成エンドポイント自体の設計は次回以降の課題として残す」と記載されていた
  項目に対応した。checkout-session-endpoint-design.md・`prototype/checkout_session.py`
  (Checkout Session=新規契約用)と対称の構成で、Portal Session(既存サブスクリプションの
  支払い方法更新用)側のエンドポイントを
  customer-portal-session-endpoint-design.md(新規)として設計し、
  `prototype/portal_session.py`に`create_portal_session()`・
  `build_portal_session_params()`・`get_portal_runtime_dependencies()`・`main(request)`を
  実装した。Checkout Session版との差分として、既存`stripe_customer_id`を持たない
  user_id(≒未加入者)がポータルリンクを踏んだ場合に不正なセッション作成を試みないよう
  `status_code=404`・`error="no_stripe_customer"`を返す早期リターンを新設した。
  `cloud_function_webhook.py`の`PortalLinkProvider`Protocolの実装本体(実
  `stripe.billing_portal.Session.create()`呼び出し)は、`verify_id_token`の実装本体と
  同じくLIFFアプリ実登録・実Stripe接続(オーナー承認待ち)後の課題として引き続き残す
  (詳細はcustomer-portal-session-endpoint-design.md 6節)。テスト14件追加、venture全体
  485件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証
  9件パスを確認した。承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ149(2026-09-03 03:59 UTC): customer-portal-session-endpoint-design.md(フェーズ148)
  6節「残課題」に残っていた`PortalLinkProvider`(`cloud_function_webhook.py`)実装本体を
  `prototype/portal_session.py`の`StripePortalLinkProvider`として実装した。
  `create_portal_session()`(LIFF IDトークン検証を伴うHTTPエンドポイント側)とは異なり、
  本クラスは`payment_failure_reminder_scheduler.py`等のサーバー起点呼び出しで`user_id`が
  既知の想定のためIDトークン検証は行わず、`user_profile_store.get_stripe_customer_id()`→
  `build_portal_session_params()`→実API呼び出しの3段のみを担う。実
  `stripe.billing_portal.Session.create()`呼び出し自体は`verify_id_token`と同じ
  プレースホルダパターン(`session_creator`引数、既定値
  `_create_billing_portal_session_not_implemented`が`NotImplementedError`を送出)で
  外部から差し替え可能にし、実Stripe接続後は`session_creator`を差し替えるだけで
  `InMemoryPortalLinkProvider`から本実装へ切り替えられる設計とした。呼び出し元
  (`payment_failure_reminder_scheduler.py`等)を実際に差し替える配線自体は、実Stripe接続
  確定後の課題として引き続き残す(詳細は上記design 6節参照)。テスト4件追加、venture全体
  489件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証
  9件パスを確認した。承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ150(2026-09-03 07:01 UTC): 各設計docの残課題を棚卸しした結果、
  sns-tone-research.md(フェーズ4・5、2026-08-07作成)の「未検証事項(次回以降の課題)」に
  「ハッシュタグ3分類方針をllm-system-prompt-draft.md本文・schema/output.schema.jsonに
  反映する作業は未着手」という記載が残ったままになっていた記載漏れを発見した。
  llm-system-prompt-draft.mdの厳守事項4を確認したところ、(1)一般ハッシュタグ・
  (2)ジム独自のブランドタグ・(3)地域タグの3分類方針は既に反映済みであることを確認した
  (反映時期は特定できなかったが、少なくとも現行の厳守事項4に明記されている)。
  出力1(SNS投稿文)は自由記述の文字列フィールドでありハッシュタグも本文の一部として
  生成されるため、schema/output.schema.json側に構造化フィールドを追加する必要はないと
  判断し、その旨をsns-tone-research.mdに追記して解消済みとした。コード変更は無し
  (ドキュメント整理のみ)、venture全体489件全件(`python3 -m unittest discover -s prototype
  -p "test_*.py"`)パス・schema検証9件パスを再確認した。承認不要なドキュメント整理のみで、
  外部サービスへの公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの
  追記なし。
- フェーズ151(2026-09-03 08:01 UTC): stripe-webhook-signature-verification-design.md
  「残課題」に残っていたStripeイベントの重複配信対策(`event.id`によるべき等性チェック)に
  対応した。aircon-pashaがフェーズ177で先行実装した設計(3venture共通の未解決事項だったと
  aircon-pasha側で確認済み)をそのまま本venture向けに横展開した。
  stripe-event-idempotency-design.mdを新規作成し、`prototype/stripe_webhook.py`に
  `StripeEventIdStoreProtocol`・`InMemoryStripeEventIdStore`を新設、
  `receive_stripe_webhook()`に`event_id_store`引数(省略時は従来通りチェックなし)を追加、
  2回目以降の同一`event.id`配信ではハンドラを呼び出さずduplicate=Trueで200を返すように
  した。`get_stripe_runtime_dependencies()`にも配線した。テスト7件追加、venture全体496件
  全件(`python3 -m unittest discover -p "test_*.py"`)パス・schema検証9件パスを確認した。
  line-reservation-aiへの同種対応の横展開は次回以降の課題として残す。承認不要な設計・実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ152(2026-09-03 12:08 UTC): notification-threshold-per-plan-review.md「残課題」の
  棚卸しの過程で、`PLAN_NOTICE_THRESHOLDS`(プラン→閾値マッピング)が実際にどこでユーザーの
  プランと突き合わされているかを追ったところ、より大きな未設計のギャップを発見した。
  `checkout-initiation-flow-design.md`・`checkout-session-endpoint-design.md`はいずれも
  プラン選択について一切触れておらず、`prototype/checkout_session.py`の
  `build_checkout_session_params()`はどのプランを購入するかを表す`line_items`を含めて
  いなかった。結果として`stripe_webhook.handle_checkout_session_completed()`は購入プランを
  どこにも記録しておらず、`cloud_function_webhook.dispatch_webhook_events()`は`plan`を
  呼び出し元がリクエスト全体に一律で注入する引数としてのみ扱っていた(1回のWebhook
  リクエストに複数ユーザーのイベントが混在しうる実運用では、複数プラン混在時に誤った
  上限・単価が適用されるおそれがある構造的なギャップ、line-reservation-aiが
  monthly-booking-limit-notification-design.mdで残した「store_profile_store.pyへの
  プラン保持フィールド追加」と同種)。checkout-session-plan-selection-design.mdを新規作成し、
  以下を実装した。(1)`application_form_submission_flow.py`の`UserProfileStoreProtocol`/
  `InMemoryUserProfileStore`に`set_plan`/`get_plan`を追加。(2)`checkout_session.py`に
  `PLAN_TO_STRIPE_PRICE_ID_PLACEHOLDER`(3プラン分のプレースホルダPrice ID)を新設し、
  `build_checkout_session_params()`が`plan`引数(省略時は従来通り後方互換)から
  `line_items`・`metadata: {"plan": plan}`を組み立てるようにした。`create_checkout_session()`
  に`plan`引数と400エラー分岐(認証成功後に検証、未認証ユーザーにプラン名の有効集合を
  推測させない)、`main()`に`request.args.get("plan")`からの読み取り配線(`args`を持たない
  旧来のリクエストスタブでも`AttributeError`にならないフォールバック付き)を追加した。
  (3)`stripe_webhook.handle_checkout_session_completed()`が`metadata.plan`
  (Checkout Sessionオブジェクトにそのまま含まれるため`line_items`のexpand等の追加API呼び
  出し不要)から既知のプラン値のみ`user_profile_store.set_plan()`へ書き込むようにし、
  `CheckoutSessionLinkResult`に`plan_written`フィールドを追加した。(4)
  `cloud_function_webhook.process_memo_event()`に`profile_store`引数を追加し、
  `profile_store.get_plan(user_id)`が値を持つ場合は引数`plan`(従来の一律値)より優先する
  `resolved_plan`によって上限判定・通知文言生成を行うようにした(`profile_store`未指定・
  未記録時は従来通り引数`plan`にフォールバック、後方互換)。`dispatch_webhook_events()`から
  `process_memo_event()`呼び出しへ`profile_store`を配線した。あわせて
  notification-threshold-per-plan-review.md「残課題」の該当記載も解消済みとして訂正した。
  テスト16件追加(test_checkout_session.py 9件・test_stripe_webhook.py 4件・
  test_cloud_function_webhook.py 3件)、venture全体512件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。実Stripe Price ID確定・
  LIFFフロントエンドのプラン選択UI実装・プラン変更(アップグレード/ダウングレード)時の
  `plan`更新経路は、いずれも実LIFF・実Stripe接続待ち(オーナー承認)の課題として引き続き
  残す(詳細はcheckout-session-plan-selection-design.md「残課題」参照)。承認不要な設計・
  実装・テスト追加・ドキュメント整理のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。
- フェーズ153(2026-09-03 15:00 UTC): checkout-session-plan-selection-design.md(フェーズ152)
  「残課題」に残っていた「ダウングレード・アップグレード時に`user_profile/{user_id}.plan`を
  更新する経路は未設計のまま残る(現状は`checkout.session.completed`、すなわち新規契約時
  のみ書き込む設計)」というギャップに対応した。契約中のユーザーがStripeカスタマーポータル
  経由でプランを変更しても、`user_profile`側の`plan`フィールドが古い値のままになってしまう
  問題である。subscription-plan-change-design.mdを新規作成し、以下を実装した。
  (1)`prototype/checkout_session.py`に`STRIPE_PRICE_ID_TO_PLAN_PLACEHOLDER`
  (`PLAN_TO_STRIPE_PRICE_ID_PLACEHOLDER`の反転辞書、機械的に生成)を新設。
  (2)`prototype/stripe_webhook.py`に`_resolve_plan_from_subscription_updated()`を新設し、
  `customer.subscription.updated`イベントの`items.data[0].price.id`(サブスクリプション
  オブジェクトにそのまま含まれるフィールド、追加API呼び出し不要)から既知のプラン名を
  逆引きするようにした。(3)`dispatch_stripe_event()`の`customer.subscription.updated`
  分岐冒頭で、`user_profile_store`指定時に上記関数でプランを解決できた場合のみ
  `user_profile_store.set_plan()`を呼び出すようにした(ステータス〈active/trialing〉に
  よる既存の削除候補クリア判定より前に、ステータスに関係なく独立して評価する設計とした)。
  `StripeDispatchResult`に`plan_updated_user_ids`フィールドを追加した。
  `receive_stripe_webhook()`・`get_stripe_runtime_dependencies()`は既にフェーズ144以降
  `user_profile_store`を`dispatch_stripe_event()`へ渡す配線が済んでいたため、追加の配線
  変更は不要だった。テスト5件追加(`test_subscription_updated_with_known_price_id_writes_
  plan`等)、venture全体517件全件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)パス・schema検証9件(`python3 schema/validate_test_cases.py`)パスを
  確認した。実Stripe Price ID確定(`PLAN_TO_STRIPE_PRICE_ID_PLACEHOLDER`の実値差し替え)・
  実Stripeカスタマーポータルでのプラン変更操作による実際のイベント形状の検証は、実Stripe
  接続待ち(オーナー承認)の課題として引き続き残す。承認不要な設計・実装・テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い等は今回発生していないためpending-approval.md
  への追記なし。
- フェーズ続き154(2026-09-03 18:00 UTC): subscription-plan-change-design.md
  (フェーズ153)「残課題」に残っていた、`customer.subscription.updated`が「プラン変更を
  伴わない」更新(支払い方法変更・試用期間延長等、Price IDが変わらないケース)で届いた
  場合に`user_profile_store.set_plan()`が無駄に呼ばれてしまう(差分チェック未実装)という
  ギャップに対応した。実害はなかったが、実運用でこのイベントが頻繁に届いた場合の無駄な
  書き込みを避けるための最適化として、`dispatch_stripe_event()`の
  `customer.subscription.updated`分岐で`user_profile_store.get_plan(user_id)`と
  `_resolve_plan_from_subscription_updated()`が解決した`plan`を比較し、値が既存と
  異なる場合のみ`set_plan()`を呼び出すよう変更した(値が同じ場合は`plan_updated_user_ids`
  にも含めない)。`StripeDispatchResult.plan_updated_user_ids`のdocstringコメントも
  この挙動に合わせて更新した。テスト1件追加
  (`test_subscription_updated_with_unchanged_plan_skips_write`、set_plan()の呼び出し
  回数を数える`_CountingSetPlanUserProfileStore`スタブを新設して検証)、venture全体518件
  全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。実Stripe Price ID確定・
  実Stripeカスタマーポータルでの実イベント形状の検証は、引き続き実Stripe接続待ち
  (オーナー承認)の課題として残す。承認不要な設計・実装・テスト追加のみで、外部サービスへの
  公開・アカウント作成・支払い等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ155(2026-09-03 22:00 UTC): 各設計docの残課題を棚卸しした結果、
  subscription-cancellation-flow-design.md(フェーズ55)2節に草案として記載されていた
  「解約確定Webhook受信時の案内メッセージ」が、`stripe_webhook.py`の
  `dispatch_stripe_event()``customer.subscription.deleted`分岐に一度も配線されておらず、
  顧客が解約確定時にLINE通知を一切受け取れない状態のまま約3週間放置されていたギャップを
  発見・対応した(`mark_deletion_candidate_on_subscription_deleted()`と
  `clear_blocked_but_billing_owner_notified_at()`は既存どおり実行されるが、そのどちらも
  顧客向け通知ではなく内部状態の更新のみだった)。subscription-cancelled-notification-
  design.mdを新規作成し、line-reservation-aiフェーズ続き177の
  `render_cancellation_completed_message()`(日付プレースホルダなしの完了案内)を横展開
  する形で翻案した(元の草案文言は「それまでは引き続きご利用いただけます」を含んでいたが、
  これは`customer.subscription.deleted`が実際には契約終了"後"に届くイベントであることと
  矛盾するため、日付プレースホルダを含まない文言に修正した)。`prototype/subscription_
  cancellation_notification.py`を新規作成し、`SUBSCRIPTION_CANCELLED_MESSAGE`・
  `render_subscription_cancelled_message()`・`handle_subscription_cancelled()`を実装、
  `dispatch_stripe_event()`の`customer.subscription.deleted`分岐末尾に`push_client`
  指定時のみ送信する配線を追加した(`StripeDispatchResult`に
  `cancellation_notified_user_ids`・`cancellation_notification_failed_user_ids`を新設)。
  送信の成否にかかわらず削除候補化等の状態変更は独立して常に実行する設計とした(理由は
  design 3節参照、`payment_recovery_notification.py`の「送信失敗時は状態変更をスキップ」
  という既存方針とは意図的に異なる)。テスト8件追加(新規モジュール5件・
  `test_stripe_webhook.py`3件)、venture全体526件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。「解約予約受理時点
  (`cancel_at_period_end`の`false→true`変化)」の即時案内メッセージ配線
  (line-reservation-aiフェーズ続き185相当)は、`previous_attributes`からの前後比較
  ロジックの新規実装を要するため次回以降の課題として残す(詳細はsubscription-cancelled-
  notification-design.md 4節参照)。承認不要な設計・実装・テスト追加のみで、外部サービスへの
  公開・アカウント作成・送信等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ156(2026-09-04 01:00 UTC): フェーズ155「次回以降の課題」に残っていた
  「解約予約受理時点(`cancel_at_period_end`の`false→true`変化)」「解約取り消し時点
  (`true→false`変化)」の顧客向けLINE通知を実装した。line-reservation-aiフェーズ続き185
  (`customer-subscription-updated-event-routing-design.md`、
  `cloud_function_subscription_cancelled_webhook.py`
  `classify_subscription_update()`・`handle_subscription_updated()`)を翻案し、
  subscription-cancellation-scheduled-notification-design.mdを新規作成した。
  `prototype/subscription_cancellation_notification.py`に
  `classify_cancel_at_period_end_change()`・
  `render_subscription_cancellation_scheduled_message()`(期間終了日・Stripeカスタマー
  ポータルURLを差し込み、`payment_recovery_notification.py`と同じ
  `PORTAL_LINK_PLACEHOLDER`+`PORTAL_LINK_UNAVAILABLE_FALLBACK`方式を踏襲)・
  `render_subscription_cancellation_rescheduled_message()`・
  `handle_subscription_cancellation_update()`を追加した。`stripe_webhook.py`の
  `customer.subscription.updated`分岐(プラン変更検知の直後)に、
  `event.data.previous_attributes.cancel_at_period_end`との前後比較による配線を追加した
  (`previous_attributes`に`cancel_at_period_end`キーが無い場合は変化なしとして扱う)。
  `StripeDispatchResult`に`cancellation_scheduled_notified_user_ids`・
  `cancellation_rescheduled_notified_user_ids`・
  `cancellation_update_notification_failed_user_ids`を新設した。本イベントは契約継続中
  (scheduled)または契約継続確定(rescheduled)時のみ発火するため`store`側の状態変更は
  行わない。本ventureは`suspension_reason`相当の別立て状態を持たないため、
  line-reservation-ai版にある「決済失敗による制限モード中は解約予約通知を出さない」
  ガードは移植せず、検証課題として設計docの「次回以降の課題」に残した(design 3節・7節)。
  テスト20件追加(新規モジュール15件・`test_stripe_webhook.py`5件)、venture全体546件
  全件(`python3 -m unittest discover -p "test_*.py"`)パス・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な設計・実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。
- フェーズ157(2026-09-04 07:00 UTC): フェーズ156の実装内容を確認する過程で、
  `render_subscription_cancellation_scheduled_message()`が固定で含む「投稿文の生成に
  制限はありません」という一文が、決済失敗の猶予期間(`PAYMENT_FAILURE_GRACE_PERIOD_DAYS`
  7日、`cloud_function_webhook._is_payment_suspended()`)を超えて既に制限モードへ
  移行済みの顧客が解約予約を行った場合、実際の状態(投稿文の生成は既に停止中)と矛盾した
  まま送信されてしまう記載漏れを発見・対応した(フェーズ156時点では「通知を送るか否かの
  ガード」の観点のみ検証課題として残されており、「送る内容の正確性」は未検討だった)。
  subscription-cancellation-scheduled-message-suspension-consistency-design.mdを
  新規作成し、`prototype/subscription_cancellation_notification.py`に
  `_is_payment_suspended_now()`(`cloud_function_webhook._is_payment_suspended()`と
  同一の判定条件を、Stripe側Cloud Function内で独立に評価。猶予日数の定数のみ
  `cloud_function_webhook.py`から共有インポート)を新設し、
  `render_subscription_cancellation_scheduled_message()`に`is_currently_suspended`
  引数(デフォルト`False`)、`handle_subscription_cancellation_update()`に
  `usage_counter`・`now`引数(いずれもデフォルト`None`)を追加、`OUTCOME_CANCELLATION_
  SCHEDULED`の場合のみ制限モード中かどうかを判定してメッセージ内容を切り替えるよう
  配線した。`stripe_webhook.dispatch_stripe_event()`の`customer.subscription.updated`
  分岐では、既存の`usage_counter`引数と(invoice側分岐と同じ「未指定なら
  `datetime.now(timezone.utc)`」方針で解決した)現在時刻をあわせて渡すよう変更した。
  `OUTCOME_CANCELLATION_RESCHEDULED`(解約取り消し)側の文言は生成可否に触れておらず
  矛盾しないため変更していない。テスト12件追加(新規モジュール10件・
  `test_stripe_webhook.py`1件・既存の後方互換確認1件)、venture全体558件全件
  (`python3 -m unittest discover -p "test_*.py"`)パス・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な設計・実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。
- フェーズ158(2026-09-04 14:00 UTC): 他venture(aircon-pashaフェーズ186)が
  `stripe_webhook.receive_stripe_webhook()`(実HTTPエントリポイント)への
  `cancellation_push_client`/`portal_link_provider`配線漏れを解消していたのを受け、
  本venture側も同種の配線漏れが残っていないか確認したところ、`dispatch_stripe_event()`
  側には`portal_link_provider`引数がフェーズ127時点から存在するにもかかわらず、
  `receive_stripe_webhook()`側のシグネチャに`portal_link_provider`が欠落しており、
  実HTTPエントリポイント経由では常に`None`のまま`dispatch_stripe_event()`へ委譲されて
  いた(決済失敗検知時通知は`get_stripe_runtime_dependencies()`が`push_client`自体を
  意図的に渡していないため実害が顕在化していなかったが、解約予約受理案内の文面へ実際の
  Stripeカスタマーポータルリンクを差し込む経路が実質的に機能しない状態だった)ことを
  発見した。`receive_stripe_webhook()`に`portal_link_provider: Optional[PortalLinkProvider]
  = None`引数を追加し、`dispatch_stripe_event()`呼び出しへそのまま委譲する薄い配線で
  解消した。`get_stripe_runtime_dependencies()`側は、実LINE Push API・実Stripeカスタマー
  ポータル接続がオーナー承認待ちのため`push_client`と同様に引き続き意図的に渡さない
  (配線はできているが実接続はまだ、という既存の区別を保つ)。テスト2件追加
  (`ReceiveStripeWebhookPortalLinkProviderWiringTest`: `portal_link_provider`指定時に
  解約予約受理案内へ実際のポータルURLが差し込まれることの確認・省略時は従来通り
  `PORTAL_LINK_UNAVAILABLE_FALLBACK`が送られることの後方互換確認)、venture全体560件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、実行前558件+新規2件)パス・
  schema検証9件(`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な調査・
  実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回
  発生していないためpending-approval.mdへの追記なし。次回はline-reservation-ai側にも
  同種の配線漏れが残っていないかの確認、または他venture・アイデア領域の前進を優先候補
  とする。
- フェーズ159(2026-09-04 16:00 UTC): フェーズ158で`receive_stripe_webhook()`への
  `portal_link_provider`配線を追加した際、`get_stripe_runtime_dependencies()`の
  docstringには`push_client`・`portal_link_provider`をなぜ意図的に返り値の辞書へ
  含めないか(いずれも実LINE Push API・実Stripeカスタマーポータル接続がオーナー承認待ち)
  の理由が一切明記されないままだったことに気づいた。aircon-pashaが同フェーズ186で
  自身の`get_stripe_runtime_dependencies()`docstringへ同種のbullet(push_client・
  recovery_push_client・cancellation_push_client・portal_link_providerの省略理由)を
  追加していたのに対し、本ventureはフェーズ158時点でREADME側にのみ理由を書き、
  コード本体のdocstringには反映していなかった記載漏れだった(現行の実装・返り値の
  辞書の中身自体は元々フェーズ158時点から正しく、意図通り`push_client`/
  `portal_link_provider`を渡していない)。`prototype/stripe_webhook.py`の
  `get_stripe_runtime_dependencies()`docstringに、aircon-pashaフェーズ186と同内容の
  bulletを2件(push_client・portal_link_provider)追記した。コード動作・返り値は
  無変更のためテスト追加は無し、venture全体560件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)パス・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。承認不要なdocstring整理のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回はline-reservation-ai側の同種配線漏れ確認、
  または他venture・アイデア領域の前進を優先候補とする(フェーズ158からの持ち越し)。
- フェーズ160(2026-09-04 19:00 UTC): フェーズ158・159から持ち越していた「line-reservation-ai
  側に`receive_stripe_webhook()`類似の`portal_link_provider`配線漏れが残っていないか」の
  確認を行った。line-reservation-ai/prototype/stripe_webhook_entry_point.pyを確認した結果、
  同venture自身のフェーズ続き192・193(2026-09-04 15:00・17:00 UTC)で`portal-session-
  provider-design.md`として設計・実装済みであり、`receive_stripe_webhook()`は既に
  `portal_link_provider: Optional[PortalLinkProvider] = None`引数を持ち、
  `EVENT_CHECKOUT_SESSION_COMPLETED`・`EVENT_CUSTOMER_SUBSCRIPTION_UPDATED`の各分岐で
  メッセージ整形直前に`get_portal_url(store_id)`を都度解決する配線が入っていることを
  確認した。`get_stripe_webhook_runtime_dependencies()`のdocstringにも、実LINE Push API・
  実Stripeカスタマーポータル接続がオーナー承認待ちのため`push_client`・
  `portal_link_provider`を意図的に返り値へ含めない理由が既に明記されており(本venture
  フェーズ159で追記したのと同内容のbulletが、line-reservation-ai側はフェーズ続き193の
  実装時点から最初から記載済み)、本venture側にあった記載漏れは発生していなかった。
  結論として配線漏れ・記載漏れのいずれも無く、コード変更は不要と判断した。実装変更は
  無いためテスト実行は行っていない(両venture側とも直前フェーズで全件パス確認済み)。
  承認不要な調査のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回
  発生していないためpending-approval.mdへの追記なし。フェーズ158からの持ち越し課題は
  これで解消。次回はaircon-pasha側にも同種の確認要否がないかの棚卸し、または他venture・
  アイデア領域の前進を優先候補とする。
- フェーズ161(2026-09-04 22:00 UTC): フェーズ160「次にやること」で候補としていた
  「aircon-pasha側にも同種の確認要否がないかの棚卸し」を実施した。
  aircon-pasha/prototype/stripe_webhook.pyの`get_stripe_runtime_dependencies()`・
  stripe_dispatch.py・cloud_function_webhook.pyを確認した結果、フェーズ186で
  `portal_link_provider`が`receive_stripe_webhook()`から`dispatch_stripe_event()`まで
  一貫して配線済みであり、`get_stripe_runtime_dependencies()`のdocstringにも実Stripe
  カスタマーポータル接続がオーナー承認待ちのため意図的に渡さない旨(フェーズ186追加の
  bullet)が既に明記されていることを確認した。line-reservation-ai側の確認(フェーズ160)と
  同様、配線漏れ・記載漏れのいずれも無く、コード変更は不要と判断した。実装変更が無いため
  テスト実行は行っていない(aircon-pasha側は直前フェーズで全件パス確認済み)。承認不要な
  調査のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。これでcourse-set-pasha・line-reservation-ai・
  aircon-pashaの3venture間でのportal_link_provider配線・記載漏れの相互棚卸しは一巡した。
  次回は他venture・アイデア領域の前進、または各設計docの未走査の残課題棚卸しを優先候補
  とする。
- フェーズ162(2026-09-05 03:00 UTC): 未走査の設計docの残課題棚卸しを行った結果、
  checkout-session-plan-selection-design.md(フェーズ152)「残課題」に、フェーズ153・
  フェーズ続き154(subscription-plan-change-design.md)で既に解消済みの項目
  (ダウングレード・アップグレード時の`customer.subscription.updated`受信による
  `user_profile/{user_id}.plan`更新経路)が「次回以降の課題」として未着手のまま残って
  いた記載漏れを発見・訂正した(aircon-pashaフェーズ187・189、本venture以前の同種
  パターンの再発)。実際には`prototype/stripe_webhook.py`の
  `_resolve_plan_from_subscription_updated()`・`STRIPE_PRICE_ID_TO_PLAN_PLACEHOLDER`
  逆引きマップ・既存プランとの差分チェックまで実装・テスト済みであることを確認し、
  同節の該当項目に解消済みである旨と対応内容の要約を追記した。実装変更は無く、venture
  全体560件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証9件(`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な
  設計doc記載の整合性修正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ163(2026-09-05 12:00 UTC): 直近数フェーズが3venture間の相互棚卸し・doc記載
  整合性の修正に偏っていたため、フェーズ152「実Stripe Price ID確定・LIFFプラン選択UI・
  プラン変更時の更新経路は実LIFF・実Stripe接続待ちとして残る」で未着手のまま残っていた
  「LIFFプラン選択UI」の画面設計を新規に具体化した(liff-plan-selection-ui-wireframe.md)。
  pricing-plan.mdの3プラン(ライト/スタンダード/セッター複数)を縦積みカードで提示し、
  「このプランを選ぶ」タップでcheckout-session-plan-selection-design.md(フェーズ152)の
  `create_checkout_session()`へ`plan`クエリパラメータを渡す遷移を定義した。landing-page-
  wireframe.mdと同様テキストベースのワイヤーフレームに留め、実LIFF SDK接続・LIFFチャネル
  登録はオーナー承認後の課題として明示的に残した。実装変更は無く、venture全体560件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した(コード変更なしのため念のための
  確認)。承認不要な設計・ワイヤーフレーム作成のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。次回以降の課題は
  「現在のご利用状況」欄の残回数・残日数取得ロジックとの接続、プラン変更時の起点UI画面の
  要否検討。
- フェーズ164(2026-09-05 15:00 UTC): フェーズ163で「次のステップ候補」として残っていた
  liff-plan-selection-ui-wireframe.md「現在のご利用状況」欄の残回数・残日数取得ロジックとの
  接続を、`prototype/liff_usage_status.py`の`get_current_usage_status()`として新規実装した。
  `checkout_session.UserProfileStoreProtocol`の`get_plan()`が設定済みなら`PaidUsageStatus`
  (現在のプラン名・`cloud_function_webhook.PLAN_MONTHLY_LIMITS`の上限・
  `usage_counter.get_count(user_id, current_month)`による今月の生成回数)を、未設定
  (トライアル中)なら`TrialUsageStatus`(`trial_end_scheduler.TRIAL_GENERATION_LIMIT`から
  `get_trial_generation_count()`を差し引いた残回数、`trial_start_at`未設定〈トライアル
  開始日時決定design.mdの起点=初回生成成功時点にまだ到達していない〉場合は満額の
  `DEFAULT_TRIAL_PERIOD_DAYS`・設定済みなら経過日数を差し引いた残日数、いずれも0未満には
  落ちないようクランプ)を返す。既存のPLAN_MONTHLY_LIMITS・TRIAL_GENERATION_LIMIT・
  DEFAULT_TRIAL_PERIOD_DAYSを単一の正として再利用し値の重複定義は避けた。ワイヤーフレーム
  文言「トライアル残り: ○回 / ○日」「現在のプラン: ○○」への変換用に
  `format_usage_status_line()`も実装した。liff-plan-selection-ui-wireframe.mdの該当節を
  解消済みに更新した。テスト6件追加、venture全体566件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。実LIFF SDK接続・実Firestore
  接続(usage_counter・user_profile_storeの実体)は引き続きオーナー承認後の課題として残る。
  承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。次回以降の課題は、プラン変更時の
  起点UI画面の要否検討、または他venture・アイデア領域の前進。
- フェーズ165(2026-09-05 17:00 UTC): フェーズ164「次回以降の課題」として残っていた
  「プラン変更(アップグレード/ダウングレード)時に本画面を再利用するか、専用の変更画面を
  別途設けるか」の未検討事項に対応した。専用画面は新設せず、liff-plan-selection-ui-
  wireframe.mdの既存画面を再利用する方針とし、各プランカードの「このプランを選ぶ」
  ボタンの遷移先を契約状態で分岐させる設計を`prototype/liff_plan_card_action.py`の
  `resolve_plan_card_action(current_plan, card_plan)`として実装した。未契約(トライアル中)
  は従来通り`create_checkout_session()`、契約中で選択カードが現在のプランと同じ場合は
  「ご利用中」表示でボタン無効化、契約中で異なるプランを選んだ場合は
  `create_portal_session()`(portal_session.py)へ遷移する3分岐とした。`mode="subscription"`
  のCheckout Sessionは常に新規サブスクリプションを作成するため契約中ユーザーには使えず、
  subscription-plan-change-design.mdが既にStripeカスタマーポータル経由のプラン変更を
  前提に`customer.subscription.updated`からの`plan`自動更新を設計済みであることから、
  遷移先をポータルに揃えるのが最小の変更で済むと判断した。liff-plan-selection-ui-
  wireframe.md「未確定・今後の課題」を解消済みに更新した。テスト4件追加、venture全体
  570件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。実LIFF SDK接続後のボタン
  表示・無効化自体の実装(HTML/JS側)は引き続き未着手のまま残る。承認不要な設計・実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または
  引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ166(2026-09-05 20:00 UTC): 未走査の設計docの残課題棚卸しの一環として
  checkout-session-plan-selection-design.md「残課題」を確認したところ、
  `prototype/checkout_session.py`の`main(request)`における`plan`読み取りが現状クエリ
  パラメータ(`request.args`)からのみで、POSTボディでの受け渡しを想定していない点
  (「実際のLIFF実装がどちらの形式でリクエストを送るかは、実LIFFアプリ実装時にあわせて
  確定する」として保留されていた)を解消した。実LIFF接続自体はオーナー承認待ちで着手
  できないが、どちらの形式で送られてきても動作するよう`main()`を両対応にする変更自体は
  実接続を必要としないため、実LIFF実装時の形式確定を待たずに先に済ませられると判断した。
  クエリパラメータを優先(既存の暫定挙動を変えない後方互換)しつつ、`plan`が無い場合は
  `request.get_json(silent=True)`(functions_frameworkのFlask Request相当)の`plan`キーに
  フォールバックする。`get_json`を持たない旧来のリクエストスタブ(既存テスト全て)では
  `getattr(request, "get_json", None)`が`None`となり`callable()`が`False`を返すため
  `AttributeError`にならず従来通り`plan=None`のままとなる(既存の`args`欠落時と同じ
  フォールバックパターン)。テスト3件(POSTボディ経由・`get_json`属性自体が無いスタブでの
  回帰・クエリパラメータとJSONボディ両方存在時のクエリパラメータ優先)を
  `test_checkout_session.py`に追加、venture全体573件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した。
  checkout-session-plan-selection-design.md「残課題」の該当bulletを解消済みに更新した。
  `create_checkout_session()`・`build_checkout_session_params()`自体の分岐は変更していない
  (`main()`のリクエストパラメータ取り出し配線のみの変更)。実LIFF実装がどちらの形式に
  最終的に確定するか、確定後にもう一方の読み取りコードを削るか残すかの判断は、実LIFF
  接続確定後の課題として残る。承認不要な設計doc更新・実装・テスト追加のみで、外部サービス
  への公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。次回は他venture・アイデア領域の前進、または引き続き未走査の設計docの残課題
  棚卸しを優先候補とする。
- フェーズ167(2026-09-05 23:00 UTC): 未走査の設計docの残課題棚卸しの一環として
  checkout-session-plan-selection-design.md「3. 残課題」を確認したところ、本節作成時点
  (フェーズ152)の記載「LIFFフロントエンド側のプラン選択UI自体(3プランのいずれかを
  選ばせるLIFF画面)は未着手」が、実際にはフェーズ163〜165で
  liff-plan-selection-ui-wireframe.md(画面構成・遷移)・
  `prototype/liff_usage_status.py`の`get_current_usage_status()`(残回数・残日数取得
  ロジック接続)・`prototype/liff_plan_card_action.py`の`resolve_plan_card_action()`
  (プラン変更時のボタン遷移先分岐)まで設計・実装が進んでいたにもかかわらず、更新されずに
  古い「未着手」表記のまま残っていた記載漏れだったと判明した。フェーズ191(aircon-pasha)・
  フェーズ194(aircon-pasha)と同じ「同一事実を参照する複数ファイルのうち1ファイルだけが
  未訂正」というパターンで、該当bulletを実際の対応済み範囲(フェーズ163〜165で対応した
  部分)と、引き続き残る部分(実LIFF SDK接続・実LIFFチャネル登録・ボタン表示/無効化の
  HTML/JS側実装は実LIFFアプリ登録〈オーナー承認待ち〉後の課題として残る旨)を明確に
  分けて更新した。コード変更は無く、実装・返り値への影響も無いドキュメント整合性修正の
  みで、venture全体573件全件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証9件(`python3 schema/validate_test_cases.py`)パスを確認した。
  承認不要な設計doc記載の整合性修正のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- 最終更新: 2026-09-08 18:00 UTC(フェーズ200まで反映。フェーズ168〜200の追記は本文
  ステータス欄・「次にやること(候補)」節末尾の該当箇所を参照)

## 次にやること(候補)

- (新規解消・フェーズ215、2026-09-14 22:00 UTC: subscription-billing-cost-estimate.mdが
  「一次情報未確認」の仮定値として抱えていたクレジットカード継続課金手数料「3.6%」について
  WebSearchで調査した。PAY.JP・クラスメソッドDevelopersIO・enhanceit.jpの独立した複数の
  決済業界解説記事が、基本のカード決済手数料3.6%に加えてStripe Billing(サブスクリプション
  管理機能)自体の追加手数料0.7%(2024年に0.5%から引き上げ)が上乗せされ合計約4.3%になると
  一致して記載していることを確認し、subscription-billing-cost-estimate.md・
  unit-economics-estimate.mdの手数料仮定を3.6%から4.3%に改め、粗利率試算表(91.9〜92.8%→
  91.2〜92.1%、キャッシュ利用時94.8〜95.1%→94.1〜94.4%)・超過課金分の手数料試算表を
  再計算した。Stripe公式サイト(stripe.com)は本セッションの実行環境ではegress proxyにより
  直接アクセスがブロックされており公式一次情報そのものへの到達はできなかったため、複数の
  独立した二次情報の記載一致による確認にとどまり、契約前の最終確認は引き続き必要と明記した。
  本venture・line-reservation-ai・aircon-pasha・kura-pashaいずれもStripe Billingでの
  継続課金を前提としているため他ventureにも関連しうる論点だが、今回は本venture分の
  ドキュメント更新のみを実施した(他ventureへの反映は各venture側の次回ローテーション時の
  判断に委ねる)。コード変更は無く、回帰確認としてventure全体583件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証17件(`python3 schema/validate_
  test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント内の
  試算値更新のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし)
- (新規解消・フェーズ214、2026-09-14 18:00 UTC: 「次にやること」冒頭のフェーズ204欄が
  「landing-page-copy-draft.mdのFAQへの前提補足…は次回以降の課題として残る」という
  記載のまま更新されておらず、実際にはフェーズ205(2026-09-11 22:00 UTC)でFAQ「複数店舗を
  運営していますが、店舗ごとに契約が必要ですか?」を新規追加済みだった記載漏れを発見・
  訂正した。詳細は本節末尾のフェーズ214参照。複数店舗事業者への需要ヒアリング〈customer-
  interview-design.md実施後〉は引き続き次回以降の課題として残る)
- (新規解消・フェーズ204、2026-09-11 18:00 UTC: pricing-plan.mdのセッター複数プラン想定
  顧客像「複数店舗を運営する事業者」が、実装(user_profile/{user_id}単位=1 user_id=1契約)
  では複数の異なるLINEアカウントでの共同利用をサポートしていないギャップを発見し、
  multi-setter-shared-usage-design.mdでMVPスコープを「1つのLINEアカウントを店舗内で共有
  運用する」前提に明確化した。詳細は上記フェーズ204参照。landing-page-copy-draft.mdの
  FAQへの前提補足はフェーズ205で対応済み、複数店舗事業者への需要ヒアリングは次回以降の
  課題として残る)
- (新規解消・フェーズ200、2026-09-08 18:00 UTC: landing-page-copy-draft.md「未検証の仮説・
  要検証事項」の「AI利用の開示表示義務」項目について、フェーズ199で自ら加えた「legal-notices-
  draft.mdにこの論点への言及が無い」という記載が誤りだったと判明した(実際にはフェーズ43時点で
  同ドキュメント2.5節に既に記載済み)ため再訂正した。詳細は上記フェーズ200参照。法律専門家に
  よる最終判断は引き続き未解決のまま残る。次は他venture・アイデア領域の前進、または引き続き
  未走査の設計docの残課題棚卸しを候補とする)
- (新規解消・フェーズ199、2026-09-08 08:00 UTC: landing-page-copy-draft.md「次のステップ
  候補」に残っていた「プライバシーポリシー文面草案…本venture未着手」という古い記載漏れを、
  実際にはフェーズ43でlegal-notices-draft.mdとして対応済みだった内容を反映して訂正した。
  詳細は上記フェーズ199参照。次は他venture・アイデア領域の前進、または引き続き未走査の
  設計docの残課題棚卸しを候補とする)
- (新規解消・フェーズ198、2026-09-07 23:00 UTC: overage-price-value-validation.md
  「残課題」に残っていた一次情報(ランサーズ・クラウドワークス公式相場表)での裏付けを
  WebSearchで実施した。詳細は上記フェーズ198参照。単価自体の変更は無し。次は他venture・
  アイデア領域の前進、または引き続き未走査の設計docの残課題棚卸しを候補とする)
- (新規解消・フェーズ167、2026-09-05 23:00 UTC: checkout-session-plan-selection-design.md
  「3. 残課題」に残っていた古い「LIFFフロントエンド側のプラン選択UI自体は未着手」という
  記載漏れを、実際にはフェーズ163〜165で対応済みだった内容を反映して更新した。詳細は
  上記フェーズ167参照。実LIFF SDK接続・実LIFFチャネル登録は実LIFFアプリ登録〈オーナー
  承認待ち〉後の課題として引き続き残る)
- (新規解消・フェーズ166、2026-09-05 20:00 UTC: checkout-session-plan-selection-design.md
  「残課題」に残っていた、`checkout_session.main(request)`の`plan`読み取りがクエリ
  パラメータのみでPOSTボディを想定していなかった点を、両対応にすることで解消した。詳細は
  上記フェーズ166参照。実LIFF実装がどちらの形式に最終的に確定するかは実LIFF接続確定後の
  課題として残る)
- (新規解消・フェーズ165、2026-09-05 17:00 UTC: プラン変更時の起点UI画面の要否を
  検討し、既存のLIFFプラン選択画面を再利用する方針に決定した。詳細は上記フェーズ165参照)
- (新規解消・フェーズ164、2026-09-05 15:00 UTC: liff-plan-selection-ui-wireframe.mdの
  「現在のご利用状況」欄が参照していた残回数・残日数取得ロジックとの接続を
  `prototype/liff_usage_status.py`の`get_current_usage_status()`として実装した。詳細は
  上記フェーズ164参照。プラン変更起点UI画面の要否は引き続き次回以降の課題として残る)
- (新規解消・フェーズ163、2026-09-05 12:00 UTC: LIFFプラン選択UIワイヤーフレームを
  liff-plan-selection-ui-wireframe.mdとして新規作成した。詳細は上記フェーズ163参照。
  残回数・残日数取得ロジックとの接続、プラン変更起点UI画面の要否は次回以降の課題として残る)
- (解消済み 2026-09-04 22:00 UTC・フェーズ161: aircon-pasha側に`portal_link_provider`の
  配線漏れ・記載漏れが残っていないかを確認した結果、フェーズ186で既に配線・docstring記載とも
  完了済みであることを確認した。詳細は上記フェーズ161参照。これでcourse-set-pasha・
  line-reservation-ai・aircon-pashaの3venture間の相互棚卸しは一巡したため、次は他venture・
  アイデア領域の前進、または各設計docの未走査の残課題棚卸しを候補とする)
- (解消済み 2026-09-04 19:00 UTC・フェーズ160: line-reservation-ai側に
  `receive_stripe_webhook()`類似の`portal_link_provider`配線漏れが残っていないかを確認した
  結果、同venture自身のフェーズ続き192・193で既に設計・実装済みで配線漏れ・記載漏れとも
  無いことを確認した。詳細は上記フェーズ160参照。次はaircon-pasha側の同種確認要否の棚卸しを
  候補とする)
- (新規解消・フェーズ159、2026-09-04 16:00 UTC: `get_stripe_runtime_dependencies()`の
  docstringに`push_client`・`portal_link_provider`を意図的に返り値へ含めない理由が
  未記載だった記載漏れを、aircon-pashaフェーズ186のdocstring bulletを参考に解消した。
  詳細は上記フェーズ159参照。実装・テストへの影響は無し。line-reservation-ai側に
  `receive_stripe_webhook()`類似の配線漏れが残っていないかの確認は、フェーズ160で
  解消済み)
- (新規解消・フェーズ158、2026-09-04 14:00 UTC: `stripe_webhook.receive_stripe_webhook()`
  (実HTTPエントリポイント)に`portal_link_provider`引数が欠落しており、
  `dispatch_stripe_event()`側の同引数(フェーズ127)へ常に`None`のまま委譲されていた
  配線漏れを解消した。詳細は上記フェーズ158参照。line-reservation-ai側に同種の配線漏れが
  残っていないかの確認は次回以降の課題として残る)
- (新規解消・フェーズ157、2026-09-04 07:00 UTC: フェーズ156の解約予約受理案内メッセージが
  決済失敗による制限モード中の顧客に対して「投稿文の生成に制限はありません」という矛盾した
  文言を送ってしまう記載漏れを発見・対応した。詳細は上記フェーズ157・
  subscription-cancellation-scheduled-message-suspension-consistency-design.md参照。
  メッセージ文言自体の実顧客での妥当性検証、line-reservation-ai・aircon-pashaが将来
  解約予約受理通知を実装する際の同判定ロジックの横展開は次回以降の課題として残る)
- (新規解消・フェーズ156、2026-09-04 01:00 UTC: フェーズ155「次回以降の課題」に残っていた
  「解約予約受理時点(`cancel_at_period_end`変化)」の即時案内配線
  〈line-reservation-aiフェーズ続き185相当〉を実装した。詳細は上記フェーズ156・
  subscription-cancellation-scheduled-notification-design.md参照。決済失敗による制限
  モード中の解約予約通知の扱いは検証課題として残る)
- (新規解消・フェーズ155、2026-09-03 22:00 UTC: subscription-cancellation-flow-design.md
  2節に草案のみ存在し配線されていなかった解約確定(`customer.subscription.deleted`)時の
  顧客向けLINE通知を実装した。詳細は上記フェーズ155・subscription-cancelled-notification-
  design.md参照。「解約予約受理時点(`cancel_at_period_end`変化)」の即時案内配線
  〈line-reservation-aiフェーズ続き185相当〉は次回以降の課題として残る)
- (新規解消・フェーズ続き154、2026-09-03 18:00 UTC: subscription-plan-change-design.md
  「残課題」に残っていた`customer.subscription.updated`の無駄な書き込みを避ける差分
  チェックを実装した。詳細は上記フェーズ続き154参照。実Stripe接続後の実イベント検証は
  引き続き残る)
- (新規解消・フェーズ153、2026-09-03 15:00 UTC: checkout-session-plan-selection-design.md
  「残課題」に残っていた、プラン変更〈アップグレード/ダウングレード〉時に
  `user_profile/{user_id}.plan`を更新する経路〈`customer.subscription.updated`
  イベント対応〉が未設計だったギャップに対応した。詳細は上記フェーズ153参照。実Stripe
  Price ID確定・実Stripeカスタマーポータルでの実イベント検証は実Stripe接続待ちとして残る)
- (新規解消・フェーズ152、2026-09-03 12:08 UTC: Checkout Sessionが購入プランを一切
  記録していなかった未設計のギャップ〈checkout-session-plan-selection-design.md〉を
  発見・設計・実装した。`user_profile/{user_id}.plan`保持フィールド追加、
  `checkout_session.py`の`line_items`/`metadata.plan`組み立て、
  `stripe_webhook.handle_checkout_session_completed()`の書き込み配線、
  `cloud_function_webhook.process_memo_event()`のユーザーごとのプラン優先解決まで対応。
  詳細は上記フェーズ152参照。実Stripe Price ID確定・LIFFプラン選択UI・プラン変更時の
  更新経路は実LIFF・実Stripe接続待ちとして残る)
- (解消済み 2026-09-03 08:01 UTC・フェーズ151: stripe-webhook-signature-verification-
  design.md「残課題」に残っていたStripeイベントのべき等性チェック〈`event.id`による
  重複配信対策〉を実装した。aircon-pashaフェーズ177版を横展開。詳細は上記フェーズ151参照。
  line-reservation-aiへの横展開は引き続き次回以降の課題)
- (解消済み 2026-09-03 07:01 UTC・フェーズ150: sns-tone-research.mdに残っていた
  「ハッシュタグ3分類方針の反映は未着手」という記載漏れ(実際はllm-system-prompt-draft.md
  厳守事項4に反映済み)を解消した。詳細は上記フェーズ150参照)
- (解消済み 2026-09-03 03:59 UTC・フェーズ149: customer-portal-session-endpoint-design.md
  6節に残っていた`PortalLinkProvider`実装本体を`StripePortalLinkProvider`として実装した。
  詳細は上記フェーズ149参照。呼び出し元の実配線・実`session_creator`実装は実Stripe接続後の
  課題として残る)
- (解消済み 2026-09-03 00:00 UTC・フェーズ148: payment-failure-dunning-design.md 5節に
  残っていたPortalセッション作成エンドポイント自体の設計を
  customer-portal-session-endpoint-design.mdとして行った。詳細は上記フェーズ148参照。
  `PortalLinkProvider`の実装本体〈実Stripe接続〉は引き続きオーナー承認待ちの範囲として残る)
- (解消済み 2026-09-02 15:59 UTC・フェーズ146: pricing-plan.md「未検証の仮説」に残っていた
  従量単価(100〜150円/回)の妥当性検証(要検証のまま)について、人手クラウドソーシング発注の
  相場との比較による価値側の検証をoverage-price-value-validation.mdとして実施した。詳細は
  上記フェーズ146参照。決済代行サービス側の都度課金対応可否確認は引き続き要検証・オーナー
  承認待ちの範囲として残る)
- (解消済み 2026-09-02 14:59 UTC・フェーズ145: character-limit-fallback-design.mdに残っていた
  「実装未着手」記載漏れ(実際はフェーズ138で実装済み)を解消した。詳細は上記フェーズ145参照)
- (解消済み 2026-09-02 09:00 UTC・フェーズ144: blocked-but-billing-owner-notification-design.md
  4節「クリア」で設計した、フォロー再開・解約確定時の`blocked_but_billing_owner_notified_at`
  クリア配線(`process_follow_event()`・解約確定処理への呼び出し追加)を実装した。詳細は
  上記フェーズ144参照)

- (解消済み 2026-09-02 04:00 UTC・フェーズ142: unfollow-billing-faq.mdの「プロアクティブな
  通知バッチの要否・設計は未着手」に対応し、blocked-but-billing-detection-design.mdとして
  設計・実装した。詳細は上記フェーズ142参照。候補一覧をオーナーへ届ける手段は
  フェーズ143で対応済み)

- (解消済み 2026-09-02 01:00 UTC・フェーズ141: payment-failure-dunning-design.md「背景」節の
  「解約時のデータ削除候補化は本venture未着手」という誤記を、フェーズ91で既に設計済みだった
  旨に訂正した。詳細は上記フェーズ141参照)

- (解消済み 2026-09-01 21:00 UTC・フェーズ139: data-retention-policy.md・
  legal-notices-draft.mdが先送りしていた「削除候補化の代替連絡経路メールアドレスの収集項目
  確定」は、実際には`user_profile.email`の収集・保存経路自体が未設計だった記載漏れと判明し、
  contact-email-field-design.mdとして実装した。詳細は上記フェーズ139参照)
- (解消済み 2026-08-31 19:00 UTC・フェーズ138: aircon-pashaに存在しaircon-pashaとの機能差分
  として本ventureに欠けていたLINE文字数上限超過時のフォールバック設計・実装
  (character-limit-fallback-design.md)を行った。詳細は上記フェーズ138参照。実運用での
  実際の超過発生頻度・ソフトな事前警告閾値の要否は実LLM接続後の課題として残る)
- (解消済み 2026-08-30 15:00 UTC・フェーズ132: onboarding-settings-and-self-check-design.mdの
  「残課題」節に残っていたドキュメント記載漏れ2点(first_generation_notice_sentフィールド・
  ジム名地域名優先順位ルールの反映状況)を解消した。詳細は上記フェーズ132参照)
- (解消済み 2026-08-30 12:00 UTC・フェーズ131: trial-end-notification-design.md・
  limit-approaching-notification-design.mdに残っていたドキュメント記載漏れ2点を解消した。
  詳細は上記フェーズ131参照)
- (解消済み 2026-08-30 00:00 UTC・フェーズ128: payment-failure-reminder-scheduler-design.md
  7節に残っていた2点のドキュメント記載漏れ(オーナー能動通知・PortalLinkProvider移行の
  未反映)を解消した。詳細は上記フェーズ128参照)
- (解消済み 2026-08-28 23:00 UTC: CI(`.github/workflows/course-set-pasha-tests.yml`)が
  `test_history_export test_post_generation_checks`の2ファイルのみを個別指定する方式のため、
  以降に追加された8本のテストファイル(test_checkout_session.py・test_stripe_webhook.py・
  test_trial_end_scheduler.py・test_user_id_linking.py等、計340件)がCI上で一切実行されて
  いなかった陳腐化バグを発見・修正した。aircon-pashaのCIが採用していた
  `python3 -m unittest discover -p "test_*.py" -v`方式に統一し、prototype/配下10本・
  計358件全件パスをローカルで確認(詳細はci-setup.md追記参照)。line-reservation-aiの
  CIにも同型のバグがあることに気づき、あわせて修正した(同venture側のci-setup.md参照)。
  承認不要なリポジトリ設定・ドキュメント更新のみで、外部サービスへの公開・アカウント作成・
  支払い等は今回発生していないためpending-approval.mdへの追記なし。)
- (解消済み 2026-08-28 19:00 UTC: 猶予期間終了直前リマインドを送信するスケジューラの設計・
  実装はフェーズ120で対応した。詳細は上記フェーズ120参照)
- (解消済み 2026-08-28 14:00 UTC: Stripe Webhookイベントディスパッチ機構への
  `invoice.payment_failed`・`invoice.payment_succeeded`ハンドラ追加はフェーズ119で
  対応した。詳細は上記フェーズ119参照)
- (解消済み 2026-08-29 01:00 UTC・フェーズ121: 猶予期間中に決済が成功した場合の復旧通知
  3分岐の詳細設計・実装は上記フェーズ121で対応した。詳細は上記フェーズ121・
  payment-failure-dunning-design.md 4節参照)
- (解消済み 2026-08-29 03:00 UTC・フェーズ122: `stripe_webhook.py`の`dispatch_stripe_event()`を
  `payment_recovery_notification.handle_payment_succeeded()`へ差し替える実配線は
  上記フェーズ122で対応した。詳細は上記フェーズ122参照)
- (解消済み 2026-08-29 06:00 UTC・フェーズ123: payment-failure-dunning-design.md 5節で
  残っていたStripe Customer Portal(支払い方法更新用URL発行)の要否・実装方式の検討は
  `PAYMENT_SUSPENDED_MESSAGE`(制限モード移行時応答)についてのみ対応した。詳細は上記
  フェーズ123参照。3日前リマインド・決済失敗検知時通知は未対応のまま残る)
- (解消済み 2026-08-29 10:00 UTC・フェーズ124: 決済失敗検知時(段階1)通知の実送信配線は
  上記フェーズ124で対応した。詳細は上記フェーズ124参照。残るのは制限モード移行時(段階3)の
  能動的通知のみ)
- (解消済み 2026-08-29 15:00 UTC・フェーズ125: payment-failure-reminder-scheduler-design.md
  7節で指摘されていた、制限モード移行時にオーナー(運営者、顧客であるジムオーナーとは別)へ
  能動的に知らせる通知の設計・実装は、上記フェーズ125・payment-suspension-owner-
  notification-design.mdで対応した。詳細は上記フェーズ125参照。実際のオーナーLINE
  ユーザーIDの設定・実LINE API接続は既存の承認待ち範囲に含まれるため新規追加なし)
- (解消済み 2026-08-29 18:00 UTC・フェーズ126: payment-failure-dunning-design.md 5節末尾
  (フェーズ123追記分)に残っていた、`payment_failure_reminder_scheduler.py`の3日前
  リマインド文言の`LIFF_URL_PLACEHOLDER`誤用(新規Checkout用リンクを既存サブスクリプション
  の支払い方法更新案内に使ってしまっていた)を解消した。フェーズ123の
  `render_payment_suspended_message()`と同じ`PortalLinkProvider`Protocolを再利用する
  設計とし、新設した`render_payment_failure_reminder_message(portal_link_provider,
  user_id)`はプレースホルダを`PORTAL_LINK_PLACEHOLDER`へ差し替え、未接続・取得失敗時は
  `PORTAL_LINK_UNAVAILABLE_FALLBACK`へ全文差し替える。`send_payment_failure_reminders()`
  は`liff_url`引数を`portal_link_provider`引数へ差し替え、ポータルURLがユーザーごとに
  個別発行される値であるため、メッセージ整形をループ外の1回限りからユーザーごとの
  呼び出しへ変更した(全ユーザー共通固定文言だった旧`format_payment_failure_reminder_
  message()`は削除)。テスト7件追加、venture全体408件全件パス・schema検証9件パスを
  確認した。承認不要な設計・実装・テスト追加のみで、外部サービスへの公開・アカウント
  作成・支払い等は発生していないためpending-approval.mdへの追記なし。なお同種の誤用が
  `payment_recovery_notification.py`の`build_payment_failure_detected_message()`
  (決済失敗検知時〈段階1〉の初回案内)にも残っており、次回以降の課題として残る)
- (解消済み 2026-08-29 20:00 UTC・フェーズ127: 上記フェーズ126末尾の残課題だった
  `payment_recovery_notification.py`の`build_payment_failure_detected_message()`の
  `LIFF_URL_PLACEHOLDER`誤用を解消した。フェーズ126の`render_payment_failure_reminder_
  message()`と同じ`PortalLinkProvider`Protocolを再利用し、`build_payment_failure_
  detected_message(liff_url)`を`render_payment_failure_detected_message(portal_link_
  provider, user_id)`へ差し替え(契約はフェーズ126と同一: 未接続・user_id不明・URL取得
  失敗時は`PORTAL_LINK_UNAVAILABLE_FALLBACK`)、`handle_payment_failure_detected()`・
  `dispatch_stripe_event()`(`stripe_webhook.py`)にも`portal_link_provider`引数を追加して
  実配線した(`portal_link_provider`未指定時は従来通りフォールバック文言、既存呼び出し
  経路への後方互換を維持)。これでdesign 4節の3通知(決済失敗検知時・3日前リマインド・
  制限モード移行時)すべてが同じPortalLinkProviderベースのURL解決に揃った。テスト
  (`test_payment_recovery_notification.py`のBuildPaymentFailureDetectedMessageTestsを
  RenderPaymentFailureDetectedMessageTestsへ差し替え5件・HandlePaymentFailureDetectedTests
  に1件追加、`test_stripe_webhook.py`に2件追加、既存1件を`portal_link_provider`指定へ更新)、
  venture全体413件全件パス・schema検証9件パスを確認した。承認不要な設計・実装・テスト
  追加のみで、外部サービスへの公開・アカウント作成・支払い等は今回発生していないため
  pending-approval.mdへの追記なし。)
- フェーズ110で反映した按分式の実Firestore接続後の検証。実際のトライアルユーザーの
  複数エリア同時更新頻度が仮定(追加1エリアあたり2.5分)と乖離していないか、実ヒアリングでの
  確認が必要(実LLM・実Firestore接続はオーナー承認待ちの範囲)。
- (解消済み 2026-08-24 07:00 UTC: 「時給換算」訴求軸への展開はlanding-page-copy-draft.md・
  フェーズ108で対応した。詳細は上記フェーズ108参照。残るのは15分という前提値自体の実
  ヒアリングによる検証)
- (解消済み 2026-08-24 02:00 UTC: 「浮いた作業時間の目安」(○分)の試算値作成は
  content-generation-time-estimate.md・フェーズ106で対応した。詳細は上記フェーズ106参照。
  残るのは実ヒアリングによる15分という仮置き値の検証)
- (解消済み 2026-08-24 01:00 UTC: 通知文面の「○回」の実値化は`trial_generation_count`
  (フェーズ105)で対応した。詳細は上記フェーズ105参照)
- (解消済み 2026-08-23 22:00 UTC: Cloud Function D本体の実装は`prototype/
  trial_end_scheduler.py`の`send_trial_end_notifications()`(フェーズ104)で対応した。
  詳細は上記フェーズ104参照。残るのは通知文面の「○回」「○分」の実値化・実際のCloud
  Scheduler作成〈オーナー承認待ち〉)
- (解消済み 2026-08-23 13:00 UTC: 期間到達判定用の日次スケジューラ本体の設計は
  `trial-end-scheduler-design.md`(フェーズ102)で対応した。詳細は上記フェーズ102参照。
  残るのはCloud Function D本体の実装・`upgraded_at`書き込み配線・実際のCloud Scheduler
  作成〈オーナー承認待ち〉)
- (解消済み 2026-08-23 18:00 UTC: `upgraded_at`書き込み配線はフェーズ103で対応した。
  詳細は上記フェーズ103参照。残るのはCloud Function D本体の実装・実際のCloud Scheduler
  作成〈オーナー承認待ち〉)

- (解消済み 2026-08-23 11:00 UTC: トライアル開始起点〈初回follow時 or 初回生成時〉の確定は
  `trial-start-anchor-decision.md`(フェーズ100)で対応した。詳細は上記フェーズ100参照。
  残るのは`trial_start_at`の実書き込みロジック実装〈フェーズ101で対応済み〉・期間到達判定用の
  日次スケジューラ設計〈フェーズ102で対応済み〉)

- (解消済み 2026-08-23 09:00 UTC: トライアル終了通知メッセージ自体の設計は
  `trial-end-notification-design.md`(フェーズ99)で対応した。詳細は上記フェーズ99参照。
  残るのは「浮いた作業時間の目安」試算・トライアル開始起点の確定・期間到達判定スケジューラ
  実装・生成一時停止判定の実装)
- (解消済み 2026-08-23 08:00 UTC: `client_reference_id`を設定する決済導線の設計は
  `checkout-initiation-flow-design.md`(フェーズ98)で対応した。詳細は上記フェーズ98参照。
  IDトークン検証結果を橋渡しするエントリポイント本体はフェーズ112・
  checkout-session-endpoint-design.mdで対応済み。残るのはLIFFアプリの実登録〈オーナー承認待ち〉・
  `verify_id_token`実装本体〈実LIFF登録後〉)
- (解消済み 2026-08-23 02:00 UTC: `resolve_user_id`〈`stripe_customer_id → user_id`変換〉の
  実装本体を、フェーズ97・`stripe-customer-id-linking-design.md`/
  `handle_checkout_session_completed()`/`make_resolve_user_id()`で行った
  (フェーズ96の残課題(2)。詳細は上記フェーズ97参照)。また`main(request)`本体の実装は
  フェーズ96・`stripe-webhook-cloud-function-entry-point-design.md`で行った
  (フェーズ95の残課題(1)。詳細は上記フェーズ96参照)。残るのは(1)Stripe Checkout
  Session作成時に`client_reference_id`へ内部`user_id`を設定する決済導線自体
  (申込フォーム提出後、どのUIからCheckoutを開始するか未設計)、(2)`store`・
  `user_profile_store`のFirestore化(実GCPプロジェクト作成、オーナー承認待ち)、
  (3)`webhook_secret`の実際の値の取得・保管方法(Secret Manager等、実Stripeアカウント
  接続後)。(1)は接続前でも設計できるため次回の優先候補とする)
- (解消済み 2026-08-22 23:00 UTC: `verify_stripe_signature()`と`dispatch_stripe_event()`を
  結ぶHTTPエントリポイント本体をフェーズ95・`stripe-webhook-http-entry-point-design.md`/
  `receive_stripe_webhook()`で実装した。詳細は上記フェーズ95参照。残るのは(1)実
  `functions_framework`リクエストからの`body`/`Stripe-Signature`ヘッダ取り出し配線
  (`main(request)`のStripe版に相当)、(2)`resolve_user_id`
  (`stripe_customer_id → user_id`)の実装(申込フォーム提出フローのどこで
  `stripe_customer_id`を`user_profile`に書き込むかの設計も必要)、(3)`webhook_secret`の
  実際の値の取得・保管方法(Secret Manager等)。(1)は接続前でも設計・実装できるため
  次回の優先候補とする)
- (解消済み 2026-08-22 20:00 UTC: イベント種別ディスパッチ〜
  `mark_deletion_candidate_on_subscription_deleted()`等の呼び出しを結ぶ部分を
  フェーズ94・`stripe-webhook-event-dispatch-design.md`/`dispatch_stripe_event()`で
  実装した。詳細は上記フェーズ94参照。残るのは(1)`verify_stripe_signature()`と
  `dispatch_stripe_event()`を結ぶHTTPエントリポイント本体(`receive_webhook()`の
  Stripe版に相当、JSONパース・署名検証失敗時の早期リターンを含む)、(2)`resolve_user_id`
  (`stripe_customer_id → user_id`)の実装(申込フォーム提出フローのどこで
  `stripe_customer_id`を`user_profile`に書き込むかの設計も必要)、(3)`webhook_secret`の
  実際の値の取得・保管方法(Secret Manager等)。いずれも実Stripeアカウント接続
  (オーナー承認待ち)後、または接続前でも設計可能な(1)から先に着手できる)
- (解消済み 2026-08-22 17:00 UTC: 実Stripe Webhook受信エンドポイントのうち署名検証部分を
  フェーズ93・`stripe-webhook-signature-verification-design.md`/
  `prototype/stripe_webhook.py`で先行実装した。詳細は上記フェーズ93参照)
- (解消済み 2026-08-22 14:00 UTC: フェーズ91で設計のみだった3関数の実装を
  フェーズ92・`prototype/deletion_candidate.py`で行った。詳細は上記フェーズ92参照。
  残るのは実際のStripe Webhook受信エンドポイント(署名検証・イベント種別ディスパッチ)の
  設計自体で、これはcourse-set-pashaのLINE版`receive-webhook-http-entry-point-design.md`
  と同様、実Stripeアカウント接続なしでも署名検証方式(HMAC-SHA256、`Stripe-Signature`
  ヘッダのタイムスタンプ許容範囲チェックを含む)自体は机上設計・実装できるため、次回の
  優先候補とする)

- (解消済み 2026-08-22 11:00 UTC: 上記(2)Stripe解約webhookを起点とする削除候補洗い出しの
  トリガー設計をフェーズ91・stripe-cancellation-deletion-candidate-trigger-design.mdで
  行った。詳細は上記フェーズ91参照。残るのは実Stripe Webhook受信エンドポイント自体の設計・
  (3)代替連絡経路の収集項目確定(application-form-submission-flow-design.md実装確定後)で、
  いずれも実接続確定後の課題として残る)
- (解消済み 2026-08-22 03:00 UTC: フェーズ85「今後の課題」1点目のlegal-notices-draft.mdへの
  本方針の反映をフェーズ89で行った。詳細は上記フェーズ89参照。残る(2)Stripe解約webhookを
  起点とする削除候補洗い出しのトリガー設計(実Stripe接続後)、(3)代替連絡経路の収集項目確定
  (application-form-submission-flow-design.md実装確定後)は引き続き次の課題として残る)
- (解消済み 2026-08-21 18:00 UTC: フェーズ84・85で2回持ち越されていた「ブロックしたのに
  課金だけ続く」状態へのオーナー向けFAQ・問い合わせ対応文言整備をフェーズ86・
  unfollow-billing-faq.mdで行った。詳細は上記フェーズ86参照。残るのはプロアクティブな
  検知・通知バッチの要否検討(実接続後)と、問い合わせ対応テンプレートの宛先メール
  アドレス確定(legal-notices-draft.md【要記入】確定後)のみ)
- (解消済み 2026-08-21 16:00 UTC: フェーズ84の残課題だった`user_profile`・`usage_counter`の
  長期保存期間上限整理をフェーズ85・data-retention-policy.mdで行った。詳細は上記フェーズ85
  参照。「ブロックしたのに課金だけ続く」状態へのオーナー向けFAQ整備は引き続き未着手のまま
  次の課題として残る)
- (解消済み 2026-08-21 09:00 UTC: フェーズ82の残課題だった、実`functions_framework`の
  リクエストオブジェクトからのbody/署名ヘッダ取り出し配線を`main(request)`として実装した。
  詳細は上記フェーズ83参照。残るのは実Cloud Functionsデプロイ自体・`channel_secret`の実際の
  取得/保管方法・`get_runtime_dependencies()`の実クライアントへの差し替え〈いずれもオーナー
  承認待ち〉、実フォームURL確定後の`ApplicationFormLinkProvider`実装のみ)
- (解消済み 2026-08-21 06:00 UTC: 実HTTPリクエストボディのJSONパース〜
  `verify_line_signature()`との結線をフェーズ82・receive-webhook-http-entry-point-design.mdで
  設計し、`receive_webhook()`として実装した。詳細は上記フェーズ82参照。残るのは実
  `functions_framework`のリクエストオブジェクトからのbody/署名ヘッダ取り出し配線、
  実LINE API接続・実Cloud Functionsデプロイ〈いずれもオーナー承認待ち〉、
  実フォームURL確定後の`ApplicationFormLinkProvider`実装のみ)

- (解消済み 2026-08-21 03:00 UTC: Webhook本体でのfollow/messageイベント種別ディスパッチを
  フェーズ81・webhook-event-dispatch-design.mdで設計し、`dispatch_webhook_events()`として
  実装した。詳細は上記フェーズ81参照。残るのは実HTTPリクエストのJSONパース〜
  `verify_line_signature()`との結線、実LINE API接続〈オーナー承認待ち〉、
  実フォームURL確定後の`ApplicationFormLinkProvider`実装のみ)

- (解消済み 2026-08-21 01:00 UTC: follow イベント受信時のウェルカムメッセージ組み立て・
  連携コード発行〜返信の処理ロジックをフェーズ80・follow-event-welcome-message-design.mdで
  設計し、`process_follow_event()`として実装した。詳細は上記フェーズ80参照。残るのは実LINE API
  接続〈オーナー承認待ち〉、Webhook本体でのfollow/messageイベント種別ディスパッチの実装、
  実フォームURL確定後の`ApplicationFormLinkProvider`実装のみ)

- (解消済み 2026-08-20 23:00 UTC: `purge_expired_links()`の実行トリガーをフェーズ79・
  `linking-code-purge-trigger-design.md`で検討し、`process_memo_event()`便乗(1時間間引き、
  `LinkingCodePurgeThrottle`)として設計・実装した。詳細は上記フェーズ79参照。残るのは実Firestore
  接続・実follow イベントハンドラの実装〈いずれもオーナー承認待ち〉のみ)

- (解消済み 2026-08-20 22:00 UTC: `pending_links`期限切れドキュメントの定期パージの掃除ロジックを
  フェーズ78・`purge_expired_links()`として実装・検証した。詳細は上記フェーズ78参照。残るのは
  実Firestore接続・TTLポリシー設定/スケジューラ配線〈いずれもオーナー承認待ち〉のみ)

- (解消済み 2026-08-20 21:00 UTC: LINE友だち追加時のuser_id事前紐付け経路をフェーズ77・
  line-user-id-linking-design.mdで設計・prototype/user_id_linking.pyとして実装した。詳細は
  上記フェーズ77参照。残るのはGoogleフォーム・GAS Webhookの実設定〈オーナー承認待ち〉、
  実Firestore接続〈オーナー承認待ち〉、実LINE API接続によるfollowイベント受信・
  ウェルカムメッセージ送信〈オーナー承認待ち〉のみ)
- (解消済み 2026-08-18 20:00 UTC: 申込フォーム提出フロー自体〈`user_profile.gym_area_pairs`の
  書き込み側〉をフェーズ76・application-form-submission-flow-design.mdで設計・
  prototype/application_form_submission_flow.pyとして実装した。残るのはGoogleフォーム・GAS
  Webhookの実設定〈オーナー承認待ち〉、実Firestore接続〈オーナー承認待ち〉、LINE友だち追加時の
  user_id事前紐付け経路の未設計〈フォーム側user_id手入力運用の是非〉のみ)
- (解消済み 2026-08-18 19:00 UTC: count増分と`first_generation_notice_sent`更新の単一書き込みでの
  原子性をフェーズ75で実装した。詳細は上記フェーズ75・first-generation-notice-implementation-design.md
  参照。残るのは実Firestore接続〈オーナー承認待ち〉と、申込フォーム提出フロー自体
  〈`user_profile.gym_area_pairs`の書き込み側〉の設計のみ)
- (解消済み 2026-08-18 16:00 UTC: `gym_area_configured`の実データ参照経路
  (`GymAreaConfigStoreProtocol`・`InMemoryGymAreaConfigStore`)をフェーズ74で設計・実装した。
  詳細は上記フェーズ74・first-generation-notice-implementation-design.md 5節参照。残るのは
  実Firestore接続〈オーナー承認待ち〉、count増分とnotice_sent更新の単一書き込みでの原子性の
  実装反映、申込フォーム提出フロー自体(`user_profile.gym_area_pairs`の書き込み側)の設計のみ)
- (解消済み 2026-08-18 13:00 UTC: `first_generation_notice_sent`の実装ギャップを
  フェーズ73で解消した。詳細は上記フェーズ73参照)
- (解消済み 2026-08-18 02:00 UTC: 月間生成回数カウント・上限接近通知のコード実装を
  フェーズ70で行った。詳細は上記フェーズ70参照。残るのは実Firestore接続〈オーナー承認待ち〉と、
  接続後のセッター複数プランの実際の一斉更新パターンの実測のみ)
- (解消(暫定方針決定) 2026-08-17 22:00 UTC: 「残り2回」通知閾値のプラン間固定可否を
  フェーズ69・notification-threshold-per-plan-review.mdで検討した。詳細は上記フェーズ69参照。
  残るのはセッター複数プランの実際の一斉更新パターンの実測〈実LLM接続後の課題、オーナー
  承認待ち〉のみ)
- (2026-08-17 20:00 UTC: 決済手数料・Firestore原価・LLM API原価を統合したユニット
  エコノミクス試算をフェーズ68・unit-economics-estimate.mdで実施した。最も保守的な
  ケースでも粗利率91.9%以上を確保できる見込み。残るのは実際の利用分布〈上限未満で
  終わるオーナー vs 超過が常態化するオーナー〉の実測、決済手数料率・キャッシュTTLの
  一次情報確認で、いずれも実LLM・実決済接続後の課題〈オーナー承認待ち〉)
- (2026-08-17 14:00 UTC: LLM API利用コスト試算をフェーズ67・llm-api-cost-estimate.mdで
  行った。生成1回あたり原価はpricing-plan.mdの従量単価・基本料実質単価に対し1.3〜3.3%
  程度と十分な粗利が残る見込み。残るのは`count_tokens`エンドポイントでの正確なトークン数
  実測とプロンプトキャッシュのTTL方針確定で、いずれも実LLM接続後の課題〈オーナー承認待ち〉)
- (一部解消 2026-08-17 10:00 UTC: Reply APIトークンの有効期限についてWebSearchで
  二次情報を確認した。詳細は上記フェーズ66参照。残るのはトークン失効時の消費有無の
  一次情報確認〈実LINE接続後の課題、WebFetchのegress制約により本エージェントからは
  取得不可〉のみ)
- (解消済み 2026-08-17 07:00 UTC: LLM API/LINE Reply API呼び出し自体の失敗時
  〈タイムアウト・5xx・429等〉のハンドリング設計・実装をフェーズ65・
  api-call-failure-handling.mdで行った。詳細は上記フェーズ65参照。残るのは
  Reply APIトークンの一次情報確認〈実LINE接続後の課題〉のみ)
- (解消済み 2026-08-16 16:00 UTC: `usage_counter`への`first_generation_notice_sent`
  フィールド追加・webhook配線について、フェーズ63・
  first-generation-notice-implementation-design.mdでフィールド定義・書き込みタイミングの
  疑似コードを設計した。詳細は上記フェーズ63参照。残るのは実Firestore/実LINE API接続後の
  実装反映のみ〈オーナー承認待ち〉)
- (解消済み 2026-08-16 13:00 UTC: onboarding-settings-and-self-check-design.mdの残課題だった
  「ジム名・地域名の複数組入力をllm-system-prompt-draft.mdへ反映する作業」をフェーズ62で
  行った。詳細は上記フェーズ62参照。残るのは`usage_counter`への
  `first_generation_notice_sent`フィールド追加・実配線〈実Firestore/実LINE API接続と
  合わせてオーナー承認待ち〉のみ)
- (解消済み 2026-08-16 10:00 UTC: onboarding-guide.mdの残課題だった「申込フォーム統合か
  専用設定ページか」の方針確定と、ステップ4省略時のフォールバック設計をフェーズ61で行った。
  詳細は上記フェーズ61・onboarding-settings-and-self-check-design.md参照。残るのは
  `usage_counter`への`first_generation_notice_sent`フィールド追加・実配線〈オーナー承認待ち〉と、
  ジム名・地域名の複数組入力をllm-system-prompt-draft.mdへ反映する作業のみ)
- (2026-08-16 08:00 UTC: onboarding-guide.mdをフェーズ60で新規作成した。残課題は
  「ジム名・地域名入力を申込フォームに統合するか専用設定ページを持つか」の方針確定、
  ステップ4〈接続テスト〉省略時のフォールバック設計の要否検討)
- (解消済み 2026-08-16 05:00 UTC: 厳守事項7a(iv)の本文文言チェックについて、「短縮リンク
  サービス名のみ」〈bit.ly・lin.ee等〉のケースをフェーズ59で追加検出できるようにした。
  残るのはドメイン・URLの手がかりを一切伴わない純粋な婉曲表現〈「こちらまでご連絡ください」等〉
  で、本文中に検出可能な文字列が存在しないため機械チェックでは原理的に検出できない既知の限界
  として残る。実LLM接続後に実際の生成文パターンが得られた段階で改めて検討する)
- (解消済み 2026-08-15 20:00 UTC: 厳守事項7a(iv)の本文文言チェックについて、「ポータル」を
  含まない別表現〈マイページ・決済ページ・手続きページ表記、URLプレースホルダのみのケース〉
  をフェーズ57で追加検出できるようにした。残るのは短縮リンクサービス名のみ等のさらに
  婉曲的な表現への対応で、実LLM接続後の生成文実例を待って次の課題とする)
- (解消済み 2026-08-15 13:00 UTC: 厳守事項7a(iv)の本文文言チェック
  〈check_subscription_notice_consistency()〉をフェーズ56で実装した。「ポータル」を
  含まない別表現でのリンク案内等、実LLM接続後に拾いきれない違反パターンが無いか
  改めて確認する必要は次の課題として残る)
- (解消済み 2026-08-15 05:00 UTC: 解約意図検知の誤検知防止境界をフェーズ53・
  llm-system-prompt-draft.md厳守事項7aで設計した。schema/output.schema.jsonへの反映
  〈status enum拡張案〉、実LLM接続後の判定精度検証は次の課題として残る)
- (解消済み 2026-08-15 08:00 UTC: schema/output.schema.jsonへの厳守事項7a反映をフェーズ54で
  実施した。`status`enum拡張・`subscription_procedure_notice`フィールド新設・
  validate_test_cases.pyへのテストケース追加まで完了。実LLM接続後の判定精度検証は
  引き続き次の課題として残る)
- (解消済み 2026-08-15 12:00 UTC: ダウングレード時の当月生成回数上限の適用方法を
  フェーズ55・subscription-cancellation-flow-design.mdで確定した。Stripeの請求サイクルが
  ダウングレード操作で途切れないことを確認し、`count`維持・上限即時差し替え方式で
  確定。実装時の`usage_counter`上限参照先の紐づけ方法、実Stripe接続後のテスト環境での
  最終検証は次の課題として残る)
- (解消済み 2026-08-14 15:00 UTC: 国内他社(GMOペイメントゲートウェイ・Univapay等)の従量課金
  対応可否比較、超過課金導入後の決済手数料試算をフェーズ50で行った。国内2社はいずれも
  「未確認・要精査」にとどまり暫定結論は変わらず。残るのは一次情報(開発者ドキュメント)での
  最終確認で、アカウント開設(オーナー承認待ち)後の課題として残る)
- (解消済み 2026-08-14 14:00 UTC: 従量課金の決済代行サービス都度課金対応可否をフェーズ49・
  payment-processor-metered-billing-usage-research.mdで調査した。Stripe Billingを優先候補と
  したが、超過課金導入後の決済手数料試算(subscription-billing-cost-estimate.mdへの反映)、
  国内他社(GMOペイメントゲートウェイ・Univapay等)との比較は次の課題として残る)
- (解消済み 2026-08-14 09:00 UTC→2026-08-14 11:00 UTC: 上限接近時の事前通知設計をフェーズ47・
  limit-approaching-notification-design.mdで行った。tech-stack.md本体への
  「永続データストア不要」方針の見直し反映、subscription-billing-cost-estimate.mdへの
  Firestore読み書き課金の原価試算追加はフェーズ48で完了。実際のFirestore接続実装は
  オーナー承認待ちの範囲として残る)
- (解消済み 2026-08-13 18:00 UTC: 特定商取引法に基づく表記・プライバシーポリシーの文面草案を
  フェーズ43・legal-notices-draft.mdで作成した。事業者名・所在地等の【要記入】項目確定、
  決済代行サービス選定、法律専門家への確認要否は引き続き未確定事項として残る)
- (解消済み 2026-08-13 23:59 UTC: LPワイヤーフレームをフェーズ44・landing-page-wireframe.mdで
  作成した。ビフォーアフター画像・Instagram投稿プレビュー画像そのものの制作、実際のLP実装・
  公開はオーナー承認待ちの範囲として残る)
- post_generation_checks.pyは厳守事項2・3・4・5・7・9を機械チェック化済み(フェーズ36時点)。
  厳守事項6(履歴記録の表形式・1行生成、schemaのhistory_rows構造で担保)・厳守事項8
  (入力不足時の再送依頼、schema/validate_test_cases.pyのstatus分岐で担保)は既存の仕組みで
  カバーされていると判断し、厳守事項1(実際の安全確認・グレーディングへの不介入)は
  「AIが何かを追加で判断・評価しないこと」の確認であり生成文からの機械的な違反検出になじまない
  ため、現時点で新規の機械チェック候補は見当たらない。実LLM接続後に生成文の実例が得られた
  段階で、ここで拾いきれない違反パターンが無いか改めて確認する。
- 個人経営ボルダリングジムオーナー区分の追加候補探索は、WebSearchのスニペット調査では
  頭打ちになりつつあるため、候補1(FRICTION FREAKS)へのヒアリング実施後に紹介・口コミ
  経由で追加候補を探す方針への切り替えを検討する(具体的なヒアリング実施自体は本ventureの
  設計・下書き作成の範囲を超えるため、実施要否・時期はオーナーと相談)。
- (解消済み 2026-08-08 20:00 UTC: history-export-usage-guide.mdの手順3をブラウザ版/モバイル
  アプリ版/Excelの3パターンに具体化した。オーナーが実際に使うツール・環境が判明した際は、
  該当パターンの手順のみを案内すればよい状態になった)
- post_generation_checks.pyの読点区切りケースはフェーズ25で対応済み。厳守事項9(絵文字ルール)の
  機械チェックはフェーズ32で対応済み、対象ブロックの拡張(地域指示記号・囲みCJK記号)は
  フェーズ34で対応済み。残る既知の限界(既知のエリア名一覧に無い第三のエリア名が混在する
  ケース、絵文字パターンの完全網羅性、post-generation-checks-cross-area-review.md
  「残る既知の限界」参照)は実LLM接続後の生成品質検証に委ねる。
- フリーランスセッター区分は当面保留(3回連続で公開情報から候補特定に至らず)。複合ジム
  オーナー区分も候補0件のままのため、いずれも優先度を下げる。
- interview-rehearsal-script.mdのチェックリストに沿った社内リハーサル(時間計測)は
  オーナー内部で完結する作業のため、実施結果が得られた場合は台本の時間配分修正に反映する。
- 候補2(AT WALL)の運営体制調査は法人格の確認までで打ち切り、候補1のみで目標件数に
  届かない場合の予備候補としてのみ扱う(連絡要否は別途オーナーに確認)。
- 実LLM呼び出し・SNS API連携等、外部サービスとの実接続はオーナー承認が必要なため、
  設計・下書き作成の範囲に留める。
- (解消済み 2026-08-09 22:00 UTC: Webhook受信〜LLM呼び出し〜返信のバックエンド処理フロー
  設計・試作をフェーズ38で実装した。詳細は上記フェーズ38・webhook-processing-flow-design.md参照)
  (解消済み 2026-08-09 23:00 UTC: 検証失敗時のリトライ機構をフェーズ39で実装した。
  詳細は上記フェーズ39・webhook-processing-flow-design.md参照)
  (解消済み 2026-08-10 07:00 UTC: テキスト+画像の束ね方(ケースA)をフェーズ40で
  実装した。詳細は上記フェーズ40・text-image-bundling-design.md参照。ケースB
  (別リクエストに分かれる場合)の永続化要否は実LINE接続後の実測データ待ちとして
  引き続き残る)
- (解消済み 2026-08-10 11:00 UTC: LINE Messaging APIの画像メッセージ受信時のコンテンツ取得
  API仕様確認・複数画像添付時の扱いをフェーズ41・line-image-content-api-review.mdで整理した。
  本ventureはコンテンツ取得API自体が不要、複数画像添付も既存のhasPhoto方式で対応済みと
  結論。LINE公式ドキュメントの一次情報での最終確認のみ実LINE接続後の課題として残る)
- 実LLM呼び出し・実LINE API接続は、line-reservation-aiと同様にAPIキー取得・アカウント作成が
  必要でありオーナー承認待ちの範囲。
- (解消済み 2026-08-14 04:00 UTC: 決済代行サービス選定の前段として、月額サブスク決済手数料
  試算をフェーズ45・subscription-billing-cost-estimate.mdで実施した。実際の決済代行サービス
  との契約・アカウント開設はオーナー承認待ちの範囲として残る)
- (解消済み 2026-08-14 07:00 UTC: 月間生成回数の上限超過時の挙動をフェーズ46・pricing-plan.mdで
  従量課金方式に仮決めした。従量単価の妥当性検証、上限接近時の事前通知設計、決済代行サービス側の
  都度課金対応可否確認は引き続き未確定事項として残る)
- フェーズ64(2026-08-16 20:58 UTC): 個人経営ボルダリングジムオーナー区分の新規候補探索を、
  第六弾・第七弾とは異なるキーワード(「note.com 開業 個人経営 売上」「一人 運営 個人事業主
  ブログ 開業」)でWebSearchにより再試行した(candidate-longlist-draft.md第八弾)。候補1
  (FRICTION FREAKS)関連の情報のみが上位に返り、4回連続で新規候補ゼロという結果となった。
  WebSearchのスニペット調査による同区分の候補探索は実質的に頭打ちと判断し一旦打ち切り、
  次の一手は候補1へのヒアリング実施(実施自体はオーナー承認・実連絡が必要、pending-approval.md
  記載の承認待ち事項の範囲内)後に紹介・口コミ経由で追加候補を探す方針への切替を改めて
  提案する形で記録した。
- フェーズ195(2026-09-06 08:00 UTC): llm-api-cost-estimate.md・unit-economics-estimate.mdが
  提起していた「プロンプトキャッシュ(1時間TTL)導入」の実装方針をprompt-caching-design.mdで
  整理した。claude-apiスキルの最新仕様を確認し、`cache_control: {"type": "ephemeral", "ttl":
  "1h"}`をシステムプロンプト+スキーマ末尾ブロックに付与する実装方法(ベータヘッダー不要)を
  明文化した。あわせて、従来の試算が「1オーナー単独の週2〜3回という利用間隔」を根拠に1時間
  TTLの有効性を結論づけていた点を訂正し、システムプロンプトが全オーナー共通である以上、
  効果を左右するのは契約オーナー数を合算したサービス全体のリクエスト間隔であることを指摘、
  契約オーナー数別(10/50/100/200)の平均リクエスト間隔試算を追加した。実LLM接続・実測は
  引き続きオーナー承認待ちの範囲。
- フェーズ196(2026-09-06 20:00 UTC): フェーズ195で新規作成したprompt-caching-design.mdの
  本文・「残課題」に「構造化出力スキーマ(`schema/output.schema.json`)は本venture未作成」
  という誤記があることを発見した。実際には同ファイルはフェーズ54(2026-08-15)時点で
  厳守事項7a対応のため既に作成・改訂済みであり(`schema/`ディレクトリに実体が存在することを
  確認済み)、aircon-pashaのフェーズ196版が同じ位置で「本ventureは既に実体が存在する点が
  course-set-pashaと異なる」と誤って前提していたのと対になる、本venture側の記載ミスだった。
  本文の「未作成なら実装時にsystem末尾に含める」という条件付き記述を「フェーズ54時点で
  既に実体が存在する」に、残課題の「本venture未作成」bulletを削除する形で訂正し、位置づけ
  節に訂正の経緯を追記した。コード変更は無く、venture全体573件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した(いずれも変更前と同じ結果)。
  承認不要な設計doc記載の整合性修正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。なお本venture側の誤記の
  発生源であるaircon-pasha側prompt-caching-design.mdの同一bullet(「本ventureは既に実体が
  存在する点がcourse-set-pasha〈作成時点で未作成〉と異なる」)の訂正はaircon-pasha自身の
  次回以降の課題として残る(本ventureからの越境編集は範囲外のため見送り)。次回は他venture・
  アイデア領域の前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ197(2026-09-07 18:58 UTC): 未走査の設計docの残課題棚卸しの一環として
  subscription-cancelled-notification-design.md(フェーズ155)「4. 次回以降の課題」を
  確認したところ、1点目の「解約予約受理時点(`cancel_at_period_end`の`false→true`変化)」の
  即時案内メッセージ配線が「次回以降の課題として残る」と書かれたままになっていたが、
  実際にはフェーズ156(subscription-cancellation-scheduled-notification-design.md新規作成、
  `prototype/subscription_cancellation_notification.py`の`classify_cancel_at_period_end_
  change()`・`render_subscription_cancellation_scheduled_message()`・
  `render_subscription_cancellation_rescheduled_message()`・
  `handle_subscription_cancellation_update()`実装、`stripe_webhook.py`への配線)・
  フェーズ157(制限モード中の案内文言矛盾の追加対応)で既に解消済みだったにもかかわらず
  未訂正のまま残っていた記載漏れだったと判明した(フェーズ196で発見したaircon-pasha側の
  同種の記載漏れと同じパターン)。該当bulletを「解消済み」として書き換え、関連する2設計docへの
  参照を追記した。コード変更は無く、venture全体573件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した(いずれも変更前と同じ結果)。
  承認不要な設計doc記載の整合性修正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は他venture・
  アイデア領域の前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ198(2026-09-07 23:00 UTC): overage-price-value-validation.md(フェーズ146)
  「残課題」1点目に残っていた「一次情報(ランサーズ・クラウドワークス公式の相場表)での
  裏付けは未実施」に対応した。WebSearchでランサーズの「SNSライティングの外注・制作依頼」
  公式カテゴリページ(SNS投稿代行は記事文字数×3円〜)、クラウドワークスの公式発注ガイド
  ページ(記事作成は専門知識不要なら1円/字〜、専門性ありなら2〜5円/字、目安2,000円以上)を
  確認し、本ventureの出力想定文字数(100〜300字程度)に当てはめると1件あたり100〜900円と
  なり、現行の従量単価100〜150円/回は公式の相場情報でも「妥当、保守的(安すぎる可能性)側」
  という従来評価の裏付けが取れることを確認した。結論・単価自体は変更なし。コード変更は無く、
  venture全体573件全件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証9件(`python3 schema/validate_test_cases.py`)パスを確認した(変更前と同じ結果)。
  承認不要なWebSearch調査・設計doc記載の追記のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ199(2026-09-08 08:00 UTC): 未走査の設計docの残課題棚卸しの一環として
  landing-page-copy-draft.md(フェーズ42)「次のステップ候補」1点目に残っていた
  「特定商取引法に基づく表記・プライバシーポリシーの文面草案の作成…本venture未着手」という
  記載が、実際にはフェーズ43でlegal-notices-draft.mdとして既に作成済み(特商法表記・
  プライバシーポリシーの両方を含む)であるにもかかわらず更新されずに古い「未着手」表記の
  まま残っていた記載漏れだと判明した(フェーズ167・197等と同じ「対応済みなのに参照元の
  記載が更新されないまま残る」パターンの再発)。該当bulletを取り消し線付きで解消済みに
  更新し、対応内容(legal-notices-draft.md)への参照を追記した。あわせて同ドキュメント
  「未検証の仮説・要検証事項」の「AI利用の開示表示義務」項目にあった同種の古い記載
  (「本ventureはまだlegal-notices-draft.mdに相当する文書を作成していない」)も、
  文書自体は存在するがこの論点への言及が無く未解決のまま残っている旨に訂正した。コード
  変更は無く、venture全体573件全件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証9件(`python3 schema/validate_test_cases.py`)パスを確認した
  (変更前と同じ結果)。承認不要な設計doc記載の整合性修正のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回は他venture・アイデア領域の前進、または引き続き未走査の設計docの残課題棚卸しを
  優先候補とする。
- フェーズ200(2026-09-08 18:00 UTC): 未走査の設計docの残課題棚卸しの一環として
  landing-page-copy-draft.md「未検証の仮説・要検証事項」のうち、フェーズ199で自ら
  追記した「AI利用の開示表示義務」項目の記載(「本venture向けのlegal-notices-draft.mdは
  フェーズ43で作成済みだが、この論点自体への言及は同ドキュメントにも無く、未解決のまま
  残っている」)自体に誤りがあることを発見した。legal-notices-draft.md 2.5節を確認した
  ところ、実際にはフェーズ43(legal-notices-draft.md新規作成)の時点で既に「AIが下書き
  生成に関与していることの開示要否」として、line-reservation-aiのweb調査結果(日本法上は
  一般的な義務なし、ステマ規制・EU AI法は直接適用対象になりにくい)を踏まえつつ、本venture
  固有のSNS投稿文(対外発信)特有のステルスマーケティング規制論点を独自に追加する形で
  明記されていた(フェーズ43本文にも「ステルスマーケティング規制との関係を独自論点として
  追加」と明記されている)。つまりフェーズ199は「対応済みなのに参照元の記載が古いまま
  更新されていない」パターン(フェーズ167・196・197・199自身の1点目等)の再発を疑って
  調査した結果、実際には論点自体は最初から反映済みだったにもかかわらず、確認不足により
  逆に「言及が無い」という誤った訂正を加えてしまっていたと判明した。該当箇所を、
  legal-notices-draft.md 2.5節に実際に記載されている内容(ステマ規制との関係の独自
  再整理を含む)を正しく反映する形に再訂正した。法律専門家による最終判断が未了である点
  自体は変わらず未解決のまま残る。コード変更は無く、venture全体573件全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証9件
  (`python3 schema/validate_test_cases.py`)パスを確認した(変更前と同じ結果)。承認不要な
  設計doc記載の整合性修正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする(なお、この種の
  「記載の食い違いを疑って調査したが実際には食い違いが無かった」誤り自体の再発防止のため、
  今後は参照先ドキュメントの該当節を実際に開いて内容を確認してから訂正を加える、という
  手順の徹底を教訓として残す)。
- フェーズ201(2026-09-09 11:00 UTC): 未走査の設計docの残課題棚卸しの一環として
  checkout-initiation-flow-design.md(フェーズ98)「残課題」を確認したところ、
  「トライアル終了通知メッセージ自体(1(a))は本venture未設計。次の課題として残す」という
  記載が残ったままになっていた。しかしtrial-end-notification-design.md(フェーズ99)を
  実際に開いて確認したところ、この課題はフェーズ99で通知メッセージ本文・トリガー条件
  (生成回数5回到達/期間14日到達のいずれか早い方)として既に設計され、その後フェーズ100
  (トライアル起点確定)・フェーズ105(trial_generation_count実装)・フェーズ106(所要時間
  試算配線)・フェーズ114(`_is_generation_paused()`による生成一時停止実装)まで一貫して
  対応済みであることを確認した(フェーズ200の教訓を踏まえ、参照先を実際に開いて内容を
  確認してから訂正した)。実LIFF登録・実Cloud Scheduler実行環境の構築のみオーナー承認待ちの
  範囲として引き続き残ることを明記し、checkout-initiation-flow-design.mdの該当bulletを
  解消済みに更新した。コード変更は無く、venture全体573件全件(`python3 -m unittest discover
  -s prototype -p "test_*.py"`)・schema検証9件(`python3 schema/validate_test_cases.py`)
  いずれもパスを確認した(変更前と同じ結果)。承認不要な設計doc記載の整合性修正のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または引き続き
  未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ202(2026-09-11 09:00 UTC): 記載整合性の棚卸しに偏っていた直近数フェーズ
  (195〜201)から方針を変え、post-generation-checks-cross-area-review.md
  (2026-08-09 06:00 UTC追記)「残る既知の限界」で保留していた、EMOJI_PATTERNの
  囲み英数字補助(Enclosed Alphanumeric Supplement、U+1F100-U+1F1FF)対応に着手した。
  地域指示記号(U+1F1E6-U+1F1FF)と重複しない範囲(U+1F100-U+1F1E5、🅰🅱🅾🆚等の
  血液型記号・対決記号を含む)のみを`prototype/post_generation_checks.py`の
  EMOJI_PATTERNに追加し、`test_post_generation_checks.py`に新規テスト2件を追加した。
  詳細はpost-generation-checks-cross-area-review.md追記(2026-09-11 09:00 UTC)参照。
  venture全体573件→575件全件・schema検証9件いずれもパスを確認した。承認不要な
  プロトタイプコード改修・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ203(2026-09-11 14:00 UTC): 他venture
  (aircon-pasha・line-reservation-ai)には既にあるが本venture未着手だった
  tone-and-manner-guideline.mdというcross-venture parityのギャップに対応し、新規作成した。
  本ventureは顧客向け(出力1・2)・内部記録(出力3)・セッター本人向け運用メッセージという
  3種類の宛先が存在する点をaircon-pasha版(2種類)との前提の違いとして整理したうえで、
  `prototype/*.py`内の運用メッセージ定数を全数確認したところ、見出し行の括弧記法が
  全角「【】」(`subscription_cancellation_notification.py`)と半角「[...] 」
  (`payment_recovery_notification.py`・`payment_failure_reminder_scheduler.py`・
  `trial_end_scheduler.py`、計5箇所)の2種類に分裂していたことを発見した。半角側は
  aircon-pashaのFlex Message alt_text専用の記法をそのまま転用したものと推測されるが、
  本ventureはFlex Message・alt_textを実装しておらず常にプレーンテキスト本文を送信する
  設計(kura-pashaと同じ)であるため、先行していた全角「【】」表記に5箇所を統一する修正を
  行った。いずれの文言も括弧を含めて厳密一致検証するテストは無く(該当テストは
  `assertIn("コースセットパシャッと", sent_text)`という部分文字列検証のみ)、既存テストへの
  影響は無いことを確認済み。venture全体573件→575件(件数変更なし、テキスト定数の文言修正
  のみ)全件・schema検証9件いずれも変更前と同じ結果でパスすることを確認した。承認不要な
  設計文書作成・既存コードの文言統一修正のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ204(2026-09-11 18:00 UTC): pricing-plan.mdのセッター複数プラン想定顧客像
  「複数ジムを掛け持ちするフリーランスセッター、複数店舗を運営する事業者」を精査したところ、
  前者(1人のセッターが複数ジムを掛け持ち)はline-user-id-linking-design.mdのgym_area_pairs
  設計で既に実現済みだが、後者(複数店舗を運営する事業者)は文言上「複数の異なるスタッフが
  それぞれ自分のLINEアカウントから送信し1契約の利用枠を共有する」ケースを連想させる一方、
  実装は`user_profile/{user_id}`単位(1 user_id = 1契約)が前提で、複数の異なるuser_idが
  1契約を共有する仕組みが存在しない未対応のギャップを発見した。multi-setter-shared-usage-
  design.mdとして検討した結果、本ventureは単方向バッチ処理で送信者個人を区別する業務要件が
  無く、kura-pasha型のworkshop・契約者概念を横展開するのは実需要未確認の段階ではオーバー
  エンジニアリングと判断し、MVPでは「複数店舗を運営する事業者」を「1つのLINEアカウントを
  店舗内で複数スタッフが共有運用する」前提と明確化するスコープ決定を行った(コード変更は
  不要)。pricing-plan.mdの想定顧客像欄にこの前提を追記する訂正を行った。venture全体575件
  全件・schema検証9件いずれもパス(変更前と同じ結果)を確認した。承認不要な設計文書作成・
  既存ドキュメントの記載明確化のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進、またはlanding-page-copy-draft.mdのFAQ文言追加(次回以降の課題として残した部分)を
  優先候補とする。
- フェーズ205(2026-09-11 22:00 UTC): フェーズ204のmulti-setter-shared-usage-design.md
  「残る課題」に残っていた「landing-page-copy-draft.mdのFAQに『複数店舗を運営する事業者が
  1アカウントを共有する』前提の補足が無い」という課題に対応した。FAQセクションに
  「複数店舗を運営していますが、店舗ごとに契約が必要ですか?」の問答を新規追加し、
  フェーズ204の結論(1つのLINEアカウントを店舗内で複数スタッフが共有運用する前提、複数の
  異なるLINEアカウントで共有したい場合は店舗ごとに個別契約が必要)を顧客向けの言葉に翻訳
  した。multi-setter-shared-usage-design.md側の「残る課題」も解消済みに更新した。コード
  変更は無く、venture全体575件全件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証9件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要な設計文書・LPコピー草案の追記のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないためpending-
  approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または引き続き未走査の
  設計docの残課題棚卸しを優先候補とする。
- フェーズ206(2026-09-12 02:00 UTC): kura-pashaがフェーズ57〜58で新設した厳守事項7b
  (有料プラン開始意図検知)が、line-reservation-ai・aircon-pasha・本ventureのいずれにも
  横展開されていないcross-venture parityのギャップだったことを発見した。厳守事項7a
  (解約意図検知)は本ventureも既にフェーズ54で対応済みだったが、対になる開始意図検知が
  未着手のまま残っていた。kura-pashaの設計(プロンプト文面・schema拡張・テストケース)を
  本venture向けに翻案し、llm-system-prompt-draft.mdへ厳守事項7bを新設、schema/
  output.schema.jsonのstatus enumへcheckout_intent/pricing_inquiry/checkout_intent_unclear
  の3値と`checkout_notice`フィールドを追加した。schema/validate_test_cases.pyに新規
  テストケース3件(CO1〜CO3)とネガティブテスト1件を追加し、schema検証9件→13件全件
  パスを確認した。venture全体の既存テスト(575件、`python3 -m unittest discover -s
  prototype -p "test_*.py"`)は本フェーズで変更しておらず、変更前と同じ575件パスを
  確認した。承認不要な設計文書作成・schema/テストコード変更のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。実際のCheckout Session作成エンドポイントとの配線・実LLMでの動作検証は
  引き続きLIFF実登録・APIキー取得オーナー承認待ち。line-reservation-ai・aircon-pashaへの
  同種横展開は次の課題として残す。
- フェーズ207(2026-09-12 10:00 UTC): フェーズ206「実LLMでの動作検証は引き続き…オーナー
  承認待ち」の残課題のうち、承認不要な範囲で前進できる部分として、aircon-pasha側で
  同日先行実装された`check_checkout_notice_consistency()`(厳守事項6b・aircon-pasha
  命名)を確認したところ、本venture側にはフェーズ206でschema/validate_test_cases.pyの
  クロスフィールド検証(status別のnull制約)のみ実装済みで、check_subscription_notice_
  consistency()と対になる本文レベルの後処理チェック(post_generation_checks.py)が
  厳守事項7b分だけ未実装のまま残っていたことを発見した(check_mentions_photo_consistency
  等の既存チェック群と同じ「構造化フィールドと本文の突き合わせ」という位置づけの
  抜け)。aircon-pasha実装を本venture向けに翻案し、`check_checkout_notice_consistency()`
  をprototype/post_generation_checks.pyに新設した。checkout_notice.includes_checkout_url
  がkindによらず常にfalseである設計(厳守事項7b(i))を本文中の実URL・短縮URLドメインの
  記述と突き合わせるチェックに加え、kind=checkout_intent_unclearのとき本文に手続き完了
  文言(厳守事項7b(iv)違反疑い)や、pricing_inquiry向けの案内であるはずの具体的な
  プラン名(CHECKOUT_PLAN_NAME_KEYWORDS = ライトプラン/スタンダードプラン/セッター複数
  プラン、pricing-plan.md記載の3プラン名をそのまま列挙)が混入していないかを確認する。
  run_all_checks()にも組み込み、test_post_generation_checks.pyへ新規テスト8件
  (CheckoutNoticeConsistencyTest、aircon-pasha版と同じ観点を本venture向けプラン名で
  検証)を追加した。venture全体575件→583件全件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`)・schema検証13件(`python3 schema/validate_test_cases.py`、
  既存のCO1〜CO3・NEG1フィクスチャがいずれも新チェックにも違反しないことを確認)いずれも
  パスした。承認不要なプロトタイプコード改修・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  line-reservation-aiへの同種横展開(aircon-pashaは対応済み、本venture対応済み、
  line-reservation-aiは未着手のまま残る)は次の課題として残す。
- フェーズ208(2026-09-12 14:00 UTC): フェーズ207が「次の課題」としていた
  line-reservation-aiへの同種横展開(厳守事項7b「有料プラン開始意図検知」/
  checkout_notice整合性チェック)について、line-reservation-ai側で既に
  フェーズ続き217(2026-09-12 11:00 UTC)がこの要否を検討済みだったことを発見した
  (ventures/line-reservation-ai/checkout-intent-detection-parity-review.md)。
  同venture固有の理由(課金対象者=店舗オーナーとLLM会話の相手=お客様が別人物であり、
  オーナー向けの有料プラン案内・決済導線はbilling-upgrade-flow-design.md/
  checkout-initiation-flow-design.mdのプッシュ通知+LIFF決済リンクの経路のみで完結して
  おり、LLM構造化出力に課金意図検知フィールドを追加しても発火対象〈お客様〉が契約主体
  ではないため7b/6bと同じ機能を果たせない)により、そのままの形での横展開は不要と
  結論済みだった。aircon-pashaは既にフェーズ207時点でこの結論を反映済み(「既に対応
  不要と判明しているため残課題としない」)だったが、本ventureのREADMEはこの結論を
  未反映のまま「未着手のまま残る」という古い記載が取り残されていたため、本フェーズで
  上記のとおり訂正した。コード変更は無く、venture全体583件全件・schema検証13件
  いずれもパス(変更前と同じ結果)を確認した。承認不要な設計文書(README)の記載整合性
  修正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進を優先候補
  とする。
- フェーズ209(2026-09-13 02:00 UTC): llm-system-prompt-draft.mdの「次の課題」に
  2026-08-15 05:00 UTCから残っていた「厳守事項7aの境界(特に(iii)雑談と(iv)判断不能の
  切り分け)は机上での言い回し例に基づく仮の線引きであり、実LLM接続後に実際の入力文で
  どちらに判定されるかの検証が必要」のうち、実LLM接続(オーナー承認待ち)を要しない範囲、
  すなわち「(iii)雑談と判定された場合にstatus enumのどの値へ帰着させるか」を机上で
  確定させた(subscription-intent-iii-chitchat-status-mapping-review.md新規作成)。
  schema/output.schema.jsonの`status`フィールド説明には既に「(iii)はgenerated/
  out_of_scope/insufficient_inputのいずれかに帰着」と記載済みだったが、実際にどれに
  帰着するかを示すテストケースが存在しなかったギャップを解消し、雑談のみで課題入れ替え
  情報を含まない場合は`insufficient_input`、雑談に加えて課題入れ替え情報も含む場合は
  雑談部分を無視して`generated`に帰着させる方針を確定した。schema/validate_test_cases.py
  にCI4(insufficient_input帰着)・CI5(generated帰着)を追加し(schema検証13件→15件
  全件パス)、llm-system-prompt-draft.mdの厳守事項7a(iii)本文・「次の課題」一覧にも
  この決定を反映した。venture全体583件(コード変更無しのため変更前と同じ結果)いずれも
  パスを確認した。「実際の入力文が(iii)雑談と(iv)判断不能のどちらに分類されるか」自体の
  分類精度検証は引き続き実LLM接続後(オーナー承認待ち)の課題として残る。承認不要な
  設計文書作成・schema/テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ210(2026-09-13 18:00 UTC): subscription-cancellation-scheduled-message-
  suspension-consistency-design.md(フェーズ157)5節の残課題「制限モード中の解約予約
  案内メッセージの具体的な文言は初期案として妥当性を検証する必要がある」について、
  aircon-pashaが本venture発の課題をフェーズ195で翻案・先行レビュー済み
  (restricted-mode-cancellation-message-copy-review.md)だったにもかかわらず、起点で
  ある本venture自身には同種のレビュー文書が存在しないcross-venture parityの抜けが
  あったことを発見した。aircon-pasha版のレビュー観点(状況の理解しやすさ・次の行動の
  明確さ・不安を煽らない言い回し・トーン一貫性)・代替候補案(案A現行/案B行動起点/
  案C列挙)をそのまま本venture実装(`render_subscription_cancellation_scheduled_message()`
  の「投稿文の生成」版文言)向けに翻案し、restricted-mode-cancellation-message-copy-
  review.mdを新規作成した。結論は現行の案A維持を推奨(aircon-pasha版と同一理由)。
  コード変更は無く、venture全体583件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証15件(`python3 schema/validate_test_cases.py`)いずれも
  パス(変更前と同じ結果)を確認した。承認不要な設計文書作成のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.md
  への追記なし。line-reservation-aiの同種通知が制限モードとの整合性を考慮済みかの
  確認は次の課題として残す。
- フェーズ211(2026-09-13 22:00 UTC): llm-system-prompt-draft.mdの厳守事項7b(有料プラン
  開始意図検知、フェーズ206新設)(iii)本文に、厳守事項番号の誤り(「厳守事項7(入力不足時の
  再送依頼)」となっていたが、厳守事項7は「会員管理・予約受付・決済への不応答」であり
  「入力不足時の再送依頼」は厳守事項8が正しい。厳守事項7a(iii)の同種記述では厳守事項8と
  正しく参照されており、7bを新設したフェーズ206での書き間違いと判明)があり、かつ
  フェーズ209でstatus enumへの帰着先を確定した厳守事項7a(iii)(subscription-intent-iii-
  chitchat-status-mapping-review.md)と対になるべき厳守事項7b(iii)には対応する机上検証・
  テストケースが存在しないcross-item parityの抜けがあることを発見した。厳守事項番号を
  7→8に訂正のうえ、7a(iii)と同様に「同一メモ内に課題入れ替え内容(エリア名・本数等)が
  含まれなければinsufficient_input、含まれればgenerated」への帰着基準を本文に明記し、
  checkout-intent-iii-chitchat-status-mapping-review.mdを新規作成して検討過程を記録した。
  schema/output.schema.jsonの`status`フィールド説明にも厳守事項7b(iii)の帰着方針を追記し、
  schema/validate_test_cases.pyにCO4(insufficient_input帰着)・CO5(generated帰着)を
  追加した(CI4・CI5と対になるcheckout版)。venture全体583件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`、コード変更が無いため変更前と同じ結果)・
  schema検証17件(`python3 schema/validate_test_cases.py`、15件→17件、既存のG1〜G4・
  OOS1・II1・CI1〜CI5・CO1〜CO3・NEG1がいずれも新規CO4・CO5追加後も違反しないことを確認)
  いずれもパスした。承認不要な設計文書の訂正・新規作成、schema/テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。「実際の入力文が7b(iii)雑談と7b(iv)判断不能の
  どちらに分類されるか」自体の分類精度検証は、7a(iii)/(iv)と同様に引き続き実LLM接続後
  (オーナー承認待ち)の課題として残る。
- フェーズ212(2026-09-14 07:00 UTC): mvp-flow-draft.md(本venture最初期の初回メモ)
  「次の課題」節に、既に後続フェーズで対応済みの3項目(システムプロンプト草案の作成→
  llm-system-prompt-draft.mdで対応済み、料金プラン・無料トライアル条件の仮決め→
  pricing-plan.md・trial-start-anchor-decision.mdで対応済み、実在ジムのSNS投稿例観察→
  sns-tone-research.md・sns-post-example-observation.mdで対応済み)および「会話フロー・
  技術構成に関する方針」節の「技術構成の具体化は次回以降の課題」(→tech-stack.mdで対応済み)
  が、いずれも未着手のまま取り残されていた記載漏れを発見・訂正した。フェーズ208・210・211
  と同種のREADME/設計docの記載整合性修正パターンだが、今回はvphase進行ログではなく
  mvp-flow-draft.md本体(初回メモゆえ他ドキュメントから参照されるだけで自身は更新され
  ないまま古い記載が残っていた)が対象だった。コード変更は無く、回帰確認としてventure
  全体583件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証
  17件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を
  確認した。承認不要なドキュメント整合性修正のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ213(2026-09-14 12:00 UTC): candidate-longlist-draft.md「次回以降の課題」に
  2026-08-08 04:00 UTCの第五弾から残っていた「フリーランスセッター区分候補の探索は未着手
  のまま持ち越し」という記載漏れを発見・訂正した。実際には第二弾(通常探索)・第五弾
  (逆引きアプローチ)の計3ラウンドで既にWebSearch探索済みであり、3回連続で新規候補0件
  だったことを受けて第五弾時点で「当面保留、個人経営ジムオーナー区分を優先」という方針が
  確定していた(README.mdフェーズ18で反映済み)。フェーズ208・210・211・212と同種の
  cross-document記載整合性修正パターンだが、今回は候補探索ドキュメント自身の「次回以降の
  課題」節(他ドキュメントから参照されるだけで自身は更新されないまま古い記載が残っていた)
  が対象だった。コード変更は無く、回帰確認としてventure全体583件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証17件(`python3 schema/validate_
  test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント
  整合性修正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進を
  優先候補とする。
- フェーズ214(2026-09-14 18:00 UTC): 「次にやること(候補)」節冒頭のフェーズ204欄に
  「landing-page-copy-draft.mdのFAQへの前提補足…は次回以降の課題として残る」という
  記載が残ったままだったが、実際にはフェーズ205(2026-09-11 22:00 UTC)でFAQ「複数店舗を
  運営していますが、店舗ごとに契約が必要ですか?」を新規追加し既に解消済みだった記載漏れを
  発見・訂正した。フェーズ208・210・211・212・213と同種のcross-document記載整合性修正
  パターンだが、今回は「次にやること」節そのもの(フェーズ進行ログ本体とは別に一覧として
  参照されるだけで、後続フェーズで前提が解消されても自身は更新されないまま古い記載が
  残っていた)が対象だった。フェーズ204欄の該当記載を「FAQへの前提補足はフェーズ205で
  対応済み」に更新し、節冒頭にフェーズ214の解消記録を追加した。複数店舗事業者への実際の
  需要ヒアリング(customer-interview-design.md実施後の課題)は引き続き未解決のまま残る。
  コード変更は無く、回帰確認としてventure全体583件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`)・schema検証17件(`python3 schema/validate_test_cases.py`)
  いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント整合性修正のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ215(2026-09-14 22:00 UTC): subscription-billing-cost-estimate.mdが「一次情報
  未確認」の仮定値として複数箇所に残していたクレジットカード継続課金手数料「3.6%」を
  WebSearchで調査した。PAY.JP・クラスメソッドDevelopersIO・enhanceit.jpの独立した複数の
  決済業界解説記事が、基本のカード決済手数料3.6%に加えてStripe Billing(サブスクリプション
  管理機能)自体の追加手数料0.7%(2024年に0.5%から引き上げ)が上乗せされ合計約4.3%になると
  一致して記載していることを確認した。Stripe公式サイト(stripe.com)への直接WebFetchは
  本セッションの実行環境ではegress proxyによりブロックされアクセスできなかったため、公式
  一次情報そのものへの到達はできず、複数の独立した二次情報の記載一致による確認にとどまる。
  この結果を受け、subscription-billing-cost-estimate.mdの「粗利率への影響試算」表・
  「超過課金分の決済手数料試算」表、およびunit-economics-estimate.mdの前提・1オーナー
  あたりの月次粗利試算表をいずれも3.6%仮定から4.3%仮定に更新し再計算した(月次粗利率:
  キャッシュなし91.9〜92.8%→91.2〜92.1%、キャッシュ利用時94.8〜95.1%→94.1〜94.4%)。
  超過課金分の料率が定額分と本当に同一かどうか自体は今回のWebSearchでも定額・従量の別を
  明示した情報には到達できず、処理金額への定率上乗せという性質から同一料率を推定適用する
  にとどめ、契約前の一次情報での最終確認課題として明記した。本venture・line-reservation-ai・
  aircon-pasha・kura-pashaのいずれもStripe Billingでの継続課金を前提としており他venture
  にも関連しうる論点だが、今回は本venture分のドキュメント更新のみを実施し、他ventureへの
  反映は各ventureの次回ローテーション時の判断に委ねた。コード変更は無く、回帰確認として
  venture全体583件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema
  検証17件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を
  確認した。承認不要なドキュメント内の試算値更新のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-14 22:00 UTC(フェーズ215: subscription-billing-cost-estimate.md・
  unit-economics-estimate.mdの決済手数料仮定をWebSearch調査に基づき3.6%→4.3%に更新し
  粗利率試算を再計算。コード変更は無し)
- フェーズ216(2026-09-15 04:00 UTC): unit-economics-estimate.md「残課題(新規)」が
  「原価試算の範囲外(人件費)のため別途整理が必要」として未着手のまま残していた将来的な
  人的サポートコスト(オンボーディング・問い合わせ対応)について、support-cost-
  estimate.mdを新規作成し初回の粗い試算を行った。運営者自身が対応窓口を兼ねる前提で、
  オンボーディング15〜30分/件・継続対応月5〜20分/件(いずれも実測データのない仮定)、
  時給3,000円(根拠なし・未検証の仮置き)換算で1顧客あたり初月30分・2ヶ月目以降月10分
  程度(月500〜1,500円相当)と試算した。これは現金支出コストではなく運営者の機会費用の
  ため既存の粗利率試算自体は変更しないが、運営者1人あたりの対応可能顧客数の粗い目安
  (約120顧客)を新たに示した。unit-economics-estimate.md「残課題(新規)」に本ドキュメント
  への参照を追記した。他venture(aircon-pasha・kura-pasha・line-reservation-ai)は顧客
  対応特性が異なるため本試算をそのまま流用せず、各venture固有の試算を別途行う必要がある
  旨をsupport-cost-estimate.md「残課題」に明記した(cross-venture展開は次回以降の課題)。
  コード変更は無く、回帰確認としてventure全体583件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`)・schema検証17件(`python3 schema/validate_test_cases.py`)
  いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント新規作成・記載追記
  のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- 最終更新: 2026-09-15 04:00 UTC(フェーズ216: 人的サポートコスト〈オンボーディング・
  問い合わせ対応〉の初回粗試算をsupport-cost-estimate.mdとして新規作成し、unit-
  economics-estimate.mdの残課題に参照を追記。コード変更は無し)
- フェーズ217(2026-09-15 09:00 UTC): support-cost-estimate.md(フェーズ216)「残課題」が
  「他venture(aircon-pasha・kura-pasha・line-reservation-ai)への展開は次回以降の課題
  として残す」という記載のまま残っていたが、実際にはフェーズ216後にaircon-pasha
  (フェーズ222、2026-09-15 06:00 UTC)・kura-pasha(フェーズ121、2026-09-15 07:00 UTC)・
  line-reservation-ai(フェーズ続き230、2026-09-15 08:00 UTC)が本ventureのsupport-
  cost-estimate.mdを出発点にそれぞれ自venture固有の人的サポートコスト試算を新規作成し、
  4venture全てで初回試算が完了済みだったと判明した記載漏れを発見・訂正した。フェーズ208・
  210・211・212・213・214と同種の「後続venture側の対応で前提が解消されたにもかかわらず、
  起点となった本venture側のドキュメントが未更新のまま残る」cross-venture parityの
  記載漏れパターンである。support-cost-estimate.md「残課題」該当bulletに、他3ventureの
  試算結果の要旨(aircon-pasha: 月次対応コスト500〜1,250円・対応可能顧客数目安約48件、
  kura-pasha: 単一プラン500円/複数職人プラン500〜1,250円・対応可能workshop数目安約
  60〜120件、line-reservation-ai: 月次対応コスト1,500円・対応可能顧客数目安約40件)を
  追記し、cross-venture展開自体は完了、今後は4venture間の比較検討・実運用データ取得後の
  再検証が課題として残る旨に更新した。unit-economics-estimate.md側の残課題記載は
  support-cost-estimate.mdへの参照のみで誤りは無かったため変更していない。コード変更は
  無く、回帰確認としてventure全体583件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証17件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要なドキュメント記載漏れの訂正のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または引き続き
  未走査の設計docの残課題棚卸しを優先候補とする。
- フェーズ218(2026-09-15 17:00 UTC): line-reservation-ai/owner-operation-self-service-faq.md
  (フェーズ続き232)末尾「次のステップ候補」に、他venture(course-set-pasha・aircon-pasha・
  kura-pasha)でも同種のオーナー向けセルフサービスFAQが未整備であれば横展開を検討する旨の
  記載があり、本ventureには未整備だったため対応した。owner-operation-self-service-faq.mdを
  新規作成し、line-reservation-aiとの構造差(本ventureには来店客に相当する層がおらず、
  ジムオーナー・セッター自身が契約者=利用者であるため「エスカレーション挙動」項目は存在
  しない)を明記したうえで、Q1プラン変更・Q2トライアル条件・Q3解約/再開・Q4セッター複数プラン
  (multi-setter-shared-usage-design.md、フェーズ204)・Q5月間生成回数上限超過時の従量課金
  (pricing-plan.md)・Q6生成結果の精度調整、の6項目を既存設計docを参照根拠に整理した。
  本FAQへの導線実装(オンボーディング完了メッセージへのリンク等)は未着手のまま次回以降の
  課題とし、line-reservation-aiのowner-faq-routing-design.md(フェーズ続き233、トークルーム
  コマンド方式)を本venture向けにも横展開できないか候補として明記した。コード変更は無く、
  回帰確認としてventure全体583件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証17件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要なドキュメント新規作成のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。次回はaircon-pasha・kura-pashaへの同種FAQ横展開、または本FAQへの導線実装を
  優先候補とする。
- 最終更新: 2026-09-15 17:00 UTC(フェーズ218: line-reservation-aiのオーナー向け
  セルフサービスFAQをcross-venture展開する形で、owner-operation-self-service-faq.mdを
  新規作成。コード変更は無し)
- フェーズ219(2026-09-15 定例更新): フェーズ218「次のステップ候補」だった本FAQへの
  導線実装に着手した。line-reservation-ai(フェーズ続き233)・kura-pasha(フェーズ126)に
  続く3venture目の横展開として、owner-faq-routing-design.md新規作成・
  `prototype/owner_faq_router.py`新規実装(LLM呼び出し・LINE送信・状態参照を持たない
  純粋関数)を行った。本venture固有の事情として来店客に相当する層が存在せず、メッセージ
  送信者は常に契約者(ジムオーナー・セッター)本人であるため、line-reservation-ai・
  kura-pashaにあった`owner_user_id`との一致判定は不要と判断し、`process_memo_event()`に
  届いたテキスト全件を対象にFAQトリガー判定を行う設計とした。また、Q2(トライアル条件)・
  Q3(解約/再開)の内容が一時停止・制限モード中の契約者にこそ有用であること、FAQコマンド
  自体が副作用を持たないことを踏まえ、`_is_generation_paused()`・`_is_payment_suspended()`
  の判定よりも先にFAQコマンド判定を行う設計とした(line-reservation-ai・kura-pashaには
  無かった本venture固有の優先順位の論点、詳細はowner-faq-routing-design.md 2節参照)。
  `cloud_function_webhook.py`の`process_memo_event()`冒頭に分岐を追加し、
  `MemoProcessResult`に`owner_faq_action`フィールドを新設した。テストは
  `prototype/test_owner_faq_router.py`新規作成(純粋関数の単体テスト17件)、
  `prototype/test_cloud_function_webhook.py`に`ProcessMemoEventOwnerFaqCommandTest`
  (6件、一時停止判定への優先の検証含む)を追加し、回帰確認としてventure全体600件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証17件
  (`python3 schema/validate_test_cases.py`)いずれもパス(新規追加分以外は変更前と同じ
  結果)を確認した。実LINE公式アカウント接続前でも机上実装・テストまで完結できるため
  外部サービスへの公開・アカウント作成等は発生しておらずpending-approval.mdへの追記は
  なし。次回はaircon-pashaへの同種導線の横展開、または他venture・アイデア領域の前進を
  優先候補とする。
- 最終更新: 2026-09-15 定例更新(フェーズ219: オーナー向けセルフサービスFAQへの導線
  〈owner-faq-routing-design.md・prototype/owner_faq_router.py〉を新規実装し、
  line-reservation-ai・kura-pashaに続き3venture目の横展開を完了)
- フェーズ220(2026-09-17 19:00 UTC、コミットd040375にて実施済みだった内容をREADMEへ
  事後反映): フェーズ219・owner-faq-routing-design.md 5節・follow-event-welcome-message-
  design.md残課題が共通して残していた「『FAQ』という単語自体を契約者が思いつかない可能性が
  あり、コマンドの存在をどう周知するか」に対応した。aircon-pashaがフェーズ226でSELF_CHECK_
  NOTICE_TEXT末尾に追記した方式と同じ考え方で、本venture固有の唯一確実な初回導線である
  ウェルカムメッセージ(`format_welcome_message()`)の末尾に「トークルームで『FAQ』と送信
  すればいつでもご案内します」の一文を追記した。既存のコード発行・申込フォーム案内部分の
  文言・処理は変更していない。`test_cloud_function_webhook.py`に、ウェルカムメッセージ
  本文が実際に`owner_faq_router.is_owner_faq_menu_trigger()`のトリガーキーワード「FAQ」と
  一致することを検証するテストを1件追加し、venture全体601件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証17件(`python3
  schema/validate_test_cases.py`)いずれもパスを確認した。当時のコミット(d040375)では
  この作業内容がowner-faq-routing-design.md・follow-event-welcome-message-design.mdには
  反映されていたが、本README「最終更新」マーカーへの追記が漏れていた(kura-pasha
  フェーズ127→128・aircon-pashaフェーズ225→226等、他ventureでも過去に発生した同種の
  記載漏れパターン)。2026-09-18定例更新でこれを発見し、本フェーズ220として事後反映した。
  あわせてowner-faq-routing-design.md 5節に残っていた「aircon-pashaへの同種導線の横展開は
  未着手のまま残る」という古い記載(実際にはaircon-pasha・kura-pasha・line-reservation-ai
  いずれも2026-09-17中に対応済みで、2026-09-18時点で4venture全ての周知対応が完了して
  いる)も訂正した。コード変更は無く、回帰確認としてventure全体601件・schema検証17件
  いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント記載漏れの訂正のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-18 定例更新(フェーズ220: フェーズ219直後の2026-09-17 19:00 UTC
  〈コミットd040375〉で実施済みだったウェルカムメッセージへのFAQ周知文言追記の
  README記載漏れを事後反映。あわせてowner-faq-routing-design.md 5節の古い記載も訂正。
  コード変更は無く回帰確認のみ)
- フェーズ221(2026-09-18 定例更新): オーナー向けFAQコマンド(`prototype/owner_faq_router.py`、
  フェーズ219)のトリガー判定「FAQ」・項目コード判定「Q1」〜「Q6」が、当初は半角英数字の
  入力のみを想定しており、日本語入力の携帯端末で既定になりやすい全角入力「ＦＡＱ」
  「Ｑ１」では一致せず既存のメモ処理フロー(LLM呼び出し)にそのまま進んでしまう
  未対応の入力パターンを発見した。line-reservation-ai・kura-pasha・aircon-pashaの
  owner_faq_router.py同等実装を確認したところ、いずれも同様に半角入力のみを前提と
  しておりcross-venture共通の想定漏れだったが、本venture固有の不整合ではないため今回は
  本venture分のみ対応し、他3ventureへの横展開は各ventureの次回ローテーション時の課題と
  した。`unicodedata.normalize("NFKC", text)`による正規化を`strip().upper()`の前段に
  追加する`_normalize_command_text()`を新設し、`is_owner_faq_menu_trigger()`・
  `match_owner_faq_item_code()`から呼び出すよう変更した。代替案として全角→半角の
  変換テーブルを自前実装する方法も検討したが、トリガー・コードが英数字のみのため
  標準ライブラリのNFKC正規化で十分と判断し採用を見送った。owner-faq-routing-design.md
  に6節を新設し検討過程を記録した。`prototype/test_owner_faq_router.py`に全角入力
  (「ＦＡＱ」「ｆａｑ」「　ＦＡＱ　」「Ｑ１」「ｑ３」)のテストを4件追加し、
  venture全体603件(`python3 -m unittest discover -s prototype -p "test_*.py"`、
  601件→603件)・schema検証17件(`python3 schema/validate_test_cases.py`、既存17件が
  いずれも変更後も違反しないことを確認)いずれもパスした。今回のコード変更は入力の
  正規化のみで外部サービスへの公開・アカウント作成・支払い・送信等は発生していないため
  pending-approval.mdへの追記なし。実際に契約者が全角入力を行う頻度自体は実運用データ
  (LINE公式アカウント接続後)が無いと検証できず引き続き未検証のまま残る。次回は
  line-reservation-ai・kura-pasha・aircon-pashaへの同種NFKC正規化の横展開、または
  他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-18 定例更新(フェーズ221: オーナー向けFAQコマンドのトリガー・項目
  コード判定に全角入力対応〈NFKC正規化〉を追加。テスト4件新規追加、venture全体603件・
  schema検証17件いずれもパス)
- フェーズ222(2026-09-18 18:00 UTC定例更新): unfollow-event-handling-design.md
  (フェーズ84、2026-08-21作成)が「今後の課題」に「`user_profile`・`usage_counter`等の
  長期保存期間の上限は、line-reservation-aiのdata-retention-policy.mdに相当する文書が
  本ventureにまだ無いため未整理」と記載したまま残っていたが、実際には同日中の後続
  フェーズ85で`data-retention-policy.md`が新規作成され、`user_profile`・
  `usage_counter`・`pending_links`を含む3種類の永続データの保存期間・削除方針が
  既に整理済みだったと判明した記載漏れを発見・訂正した。フェーズ217・220等、他venture・
  過去フェーズでも繰り返し発生している「後続ドキュメントで前提が解消されたにもかかわらず
  起点側の記載が未更新のまま残る」cross-document parityの記載漏れパターンである。
  該当2箇所(論点3の指摘・「今後の課題」の該当bullet)に解消記録を追記した。コード変更は
  無く、回帰確認としてventure全体603件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証17件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要なドキュメント記載漏れの訂正のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-18 18:00 UTC(フェーズ222: unfollow-event-handling-design.mdに
  残っていた「data-retention-policy.md未作成」という古い記載〈同日中の後続フェーズ85で
  既に作成済み〉の記載漏れを訂正。コード変更は無く回帰確認のみ)
- フェーズ223(2026-09-19 03:00 UTC定例更新): フェーズ221でowner-faq-routing-design.md
  6節・`prototype/owner_faq_router.py`に追加した全角入力対応(NFKC正規化)が、本venture内の
  もう一つのユーザー手入力窓口である連携コード解決(`prototype/user_id_linking.py`の
  `resolve_linking_code()`)には反映されていなかった未対応論点を発見した。
  line-user-id-linking-design.md 3節は連携コードのアルファベットを視認性の低い文字
  (`0`/`O`、`1`/`I`/`L`)を除いた31種に制限した理由として明示的に「スマートフォンでの
  手入力ミスを減らすため」と述べており、Googleフォームへの連携コード入力も日本語入力の
  携帯端末で既定になりやすい全角IMEの影響を受けうる点でフェーズ221のFAQコマンド入力と
  同種のリスクを抱えていたが、`resolve_linking_code()`は`code.strip().upper()`のみで
  全角入力(例:「７Ｋ９ＸＰＱ」)には非対応のままだった。フェーズ221は「本venture固有の
  不整合ではないため他3ventureへの横展開は各ventureの次回ローテーション時の課題」と
  明記していたが、同一venture内の別モジュールへの横展開漏れは別種の見落としであり、
  今回新たに発見・対応した。フェーズ221と同じ`unicodedata.normalize("NFKC", code)`による
  正規化を`strip().upper()`の前段に追加し(専用ヘルパーへの切り出しはせず該当1箇所への
  インライン適用にとどめた)、line-user-id-linking-design.mdに6節を新設して検討過程を
  記録した。`prototype/test_user_id_linking.py`に全角入力(全角英数字+全角スペース、
  全角小文字)のテストを2件追加し、venture全体605件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`、603件→605件)・schema検証18件(`python3
  schema/validate_test_cases.py`、既存18件がいずれも変更後も違反しないことを確認)
  いずれもパスした。今回のコード変更は入力の正規化のみで外部サービスへの公開・
  アカウント作成・支払い・送信等は発生していないためpending-approval.mdへの追記なし。
  実際に契約者が全角入力を行う頻度自体は実運用データ(LINE公式アカウント・Googleフォーム
  接続後)が無いと検証できず引き続き未検証のまま残る。次回はline-reservation-ai・
  kura-pasha・aircon-pashaの同種入力窓口(あれば)への横展開、または他venture・
  アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-19 03:00 UTC(フェーズ223: 連携コード解決`resolve_linking_code()`に
  フェーズ221と同種の全角入力対応〈NFKC正規化〉を追加。テスト2件新規追加、venture全体
  605件・schema検証18件いずれもパス)
- フェーズ224(2026-09-19 05:00 UTC定例更新): kura-pashaフェーズ136が「次回はcourse-set-
  pasha側にも同種7b(iii)境界(checkout intent版)の横展開が未着手か確認する」と残していた
  課題に対応した。CI6_busy_season_grumble_not_cancellation(厳守事項7a(iii)、解約意図との
  混同防止側)には既に「セッター側の多忙・繁忙を愚痴る表現」境界ケースが存在したが、その対
  になる厳守事項7b(iii)(有料プラン開始意図との混同防止側)には、CO4・CO5(「値段が気に
  なる」系の一般的な雑談)とは異なる「プランの語を含む繁忙の愚痴」方向の境界ケースが未着手
  のまま残っていたcross-venture parityのギャップだった。kura-pashaのC5_busy_grumble_not_
  checkout_intent(フェーズ136)・aircon-pashaのG9_busy_grumble_not_checkout_intent
  (フェーズ231)と対になる境界ケースを、CI7_busy_grumble_not_checkout_intentとして
  schema/validate_test_cases.pyに新規追加し、checkout-intent-iii-chitchat-status-mapping-
  review.md「残る未検証事項」・output-samples-validation.mdの一覧表と件数表記(18件→19件)
  を更新した。判定ロジック自体(checkout-intent-iii-chitchat-status-mapping-review.mdの
  帰着ルール)に変更は無く、既存ルールを具体的な入出力サンプルとして固定しただけである。
  schema検証19件(18件→19件)・venture全体605件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`)いずれもパス(605件は変更前と同じ結果、schema検証のみ1件
  増加)。承認不要なドキュメント・テストフィクスチャ追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回は他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-19 05:00 UTC(フェーズ224: kura-pasha C5・aircon-pasha G9と対になる
  厳守事項7b(iii)版の境界ケースをCI7として新規追加。schema検証19件〈18件→19件〉・
  venture全体605件いずれもパス。コード実装は無くテストフィクスチャ・ドキュメント更新のみ)
- フェーズ225(2026-09-19 10:00 UTC定例更新): 今回はコード・設計docの残課題を一通り
  棚卸ししたが、owner_faq_router.py・user_id_linking.pyのNFKC全角入力対応は他の
  prototype/*.py全モジュール(application_form_submission_flow.py等)を確認しても
  固定コマンドキーワード比較を行う箇所は他に存在せず未反映漏れは無く、subscription-
  billing-cost-estimate.md等の決済手数料4.3%改訂も本venture側は2026-09-14時点で既に
  反映済み(line-reservation-ai・aircon-pashaが本日追随した側であり、本venture発の
  cross-venture parityギャップは無し)であることを確認した。そこでschema/
  validate_test_cases.pyを棚卸ししたところ、validate_cross_field_rules()が実装済みの
  `subscription_procedure_notice.includes_portal_link`不一致検出ロジック(厳守事項
  7a(iv)、フェーズ54から存在)について、これを実際に検証するネガティブテストが
  NEG1(checkout_notice.includes_checkout_url不一致版)しか存在せず、対になるはずの
  portal_link版が未着手のまま残っていたことを発見した。kura-pasha/schema/
  validate_test_cases.pyのNEGATIVE_CASE_PORTAL_LINK_MISMATCH(NEG2)と同じ設計思想を
  踏襲し、status=cancellation_unclear(CI3、includes_portal_link=falseが期待値)なのに
  誤ってtrueを出力してしまうケースを想定したNEGATIVE_CASE_PORTAL_LINK_MISMATCHを新設し、
  NEG2として実行するようschema/validate_test_cases.pyのmain()に追加した(aircon-pasha・
  line-reservation-aiには本稿時点で同種のネガティブテストが無く、本venture発見の
  cross-venture parityギャップとして次回以降に残る)。あわせてoutput-samples-
  validation.mdの件数表記(19件→20件、フェーズ・日時表記も更新)を訂正した。判定ロジック
  自体(validate_cross_field_rulesのexpected_link判定)に変更は無く、既存ロジックが
  実際に違反を検出できることを固定するテストを追加しただけである。schema検証20件
  (`python3 schema/validate_test_cases.py`、19件→20件、NEG2追加分もエラー検出が
  想定通り機能することを確認)・venture全体605件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`、コード変更が無いため605件のまま変化なし)いずれもパスした。
  承認不要な設計文書棚卸し・schema/テストフィクスチャ追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回はaircon-pasha・line-reservation-aiへの同種NEG2横展開、または他venture・アイデア
  領域の前進を優先候補とする。
- 最終更新: 2026-09-19 10:00 UTC(フェーズ225: subscription_procedure_notice.
  includes_portal_link不一致検出のネガティブテストNEG2を新規追加〈kura-pashaの
  NEGATIVE_CASE_PORTAL_LINK_MISMATCHと同型〉。schema検証20件〈19件→20件〉・venture
  全体605件いずれもパス。コード実装(判定ロジック)は無くテストフィクスチャ・ドキュメント
  更新のみ)
- フェーズ226(2026-09-19 14:00 UTC定例更新): schema/validate_test_cases.pyの
  validate_cross_field_rules()棚卸しを行い、`history_rows`空配列禁止ルール(status=
  generatedのとき`history_rows`は1件以上必要、実装はフェーズ54から存在)を実際に検証する
  ネガティブテストが、NEG1(checkout_notice.includes_checkout_url不一致版)・
  NEG2(subscription_procedure_notice.includes_portal_link不一致版、フェーズ225)いずれとも
  異なる第3のルールでありながら未着手のまま残っていたことを発見した。NEG1・NEG2と同じ
  設計思想を踏襲し、status=generatedなのに対象エリアの課題入れ替えが実際には0件だった
  (本来unchanged_areasで表現すべき状況)ケースをAIが誤ってhistory_rows=[]のまま出力して
  しまう状況を想定したNEGATIVE_CASE_EMPTY_HISTORY_ROWSを新設し、NEG3としてmain()に
  追加した。あわせてoutput-samples-validation.mdの件数表記(20件→21件、フェーズ・日時
  表記も更新)を訂正した。判定ロジック自体(validate_cross_field_rulesの空配列チェック)に
  変更は無く、既存ロジックが実際に違反を検出できることを固定するテストを追加しただけで
  ある。schema検証21件(`python3 schema/validate_test_cases.py`、20件→21件、NEG3追加分も
  エラー検出が想定通り機能することを確認)・venture全体605件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`、コード変更が無いため605件のまま変化なし)いずれも
  パスした。承認不要な設計文書棚卸し・schema/テストフィクスチャ追加のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。次回はaircon-pasha・line-reservation-ai・kura-pashaへの同種NEG3横展開(未確認)、
  または他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-19 14:00 UTC(フェーズ226: history_rows空配列禁止ルールを検証する
  ネガティブテストNEG3を新規追加〈NEG1・NEG2とは異なる第3のルール〉。schema検証21件
  〈20件→21件〉・venture全体605件いずれもパス。コード実装(判定ロジック)は無くテスト
  フィクスチャ・ドキュメント更新のみ)
- フェーズ227(2026-09-19 21:00 UTC定例更新): ci-setup.mdの棚卸しを行い、「実施内容」
  「追記(2026-08-08 22:00 UTC)」節がCI導入当初(フェーズ29)のテスト件数(prototype 18件・
  schema検証6件)のまま更新されずに残っていた記載漏れを発見した。
  `.github/workflows/course-set-pasha-tests.yml`自体は`unittest discover`・
  `validate_test_cases.py`を呼び出すのみで新規テストファイルも自動的に対象へ含まれる
  構成のため、ワークフロー自体の修正は不要と確認した。ローカルで
  `python3 -m unittest discover -p "test_*.py" -v`(prototype/)・
  `python3 validate_test_cases.py`(schema/)を実行し、prototype全605件・schema検証21件
  いずれもパス(既存ロジックへの変更は無く件数の実態確認のみ)であることを確認し、
  ci-setup.mdに追記した。あわせて、今後は同ファイル本体の件数を都度更新する運用とはせず
  最新件数はREADME.mdの最終更新記載を参照する方針である旨も明記した。判定ロジック・
  実装への変更は無い。承認不要なドキュメント記載訂正のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記
  なし。次回は他venture・アイデア領域の前進、または引き続き未走査の設計docの残課題
  棚卸しを優先候補とする。
- 最終更新: 2026-09-19 21:00 UTC(フェーズ227: ci-setup.mdのテスト件数表記がCI導入当初
  〈phase29〉のまま更新されていなかった記載漏れを発見・訂正。ワークフロー自体は
  discover方式のため修正不要と確認。prototype全605件・schema検証21件いずれもパス)
- フェーズ228(2026-09-20 00:00 UTC定例更新): フェーズ226が「次回」に挙げていた
  NEGATIVE_CASE_EMPTY_HISTORY_ROWS(NEG3、status=generatedのときhistory_rows空配列を
  禁止するルールの検証)の他venture横展開状況(未確認)を確認した。aircon-pashaは
  2026-09-19 15:00 UTC追加分で既に同型ルールを`NEGATIVE_CASE_EMPTY_HISTORY_ROWS`
  (内部呼称NEG4、同venture既存のNEG1〜3に次ぐ4件目)として実装済みであることを
  `ventures/aircon-pasha/schema/validate_test_cases.py`で確認した。一方kura-pasha・
  line-reservation-aiの両ventureはスキーマ構造自体が異なり(kura-pashaの`status=
  generated`時の必須フィールドは`order_summary`/`delivery_notice`/`care_notice`という
  非null必須のオブジェクトであり空配列を取りうる`history_rows`相当のリスト型フィールドが
  存在しない。line-reservation-aiは`faq_segments`等の配列を持つが空配列自体を禁止する
  設計ルールが無く、そもそも`history_rows`という概念自体が存在しない)、両ventureの
  `schema/validate_test_cases.py`のcross-field検証関数を確認してもcourse-set-pasha・
  aircon-pashaと同型の`history_rows`関連ルールは無いことを確認した。したがって本横展開は
  「aircon-pashaは対応済み、kura-pasha・line-reservation-aiはスキーマ非該当につき対象外」
  として本項目を解消済みとする。判定ロジック・実装への変更は無く、回帰確認として
  course-set-pasha自身のprototype全605件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証21件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要なドキュメント記載・cross-venture調査のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-20 00:00 UTC(フェーズ228: フェーズ226の「次回」候補だったNEG3
  〈history_rows空配列禁止ルール〉の他venture横展開状況を確認。aircon-pashaは対応済み
  〈NEG4として2026-09-19 15:00 UTC実装済み〉、kura-pasha・line-reservation-aiは
  history_rows相当のフィールド自体がスキーマに存在せず対象外と判断し、本項目を解消済みと
  した。コード変更は無く回帰確認のみ、prototype全605件・schema検証21件いずれもパス)
- フェーズ229(2026-09-20 04:00 UTC定例更新): output-samples-validation.mdのフェーズ226
  時点の記載が「全件の棚卸し・表の全面更新は別フェーズの課題として残し、本フェーズでは
  新規追加分(NEG3)の反映のみに留めた」と明記して積み残していた課題(一覧表がG1〜G4・
  OOS1・II1・CI1〜CI3・CI6・CI7の9件分しか記載しておらず、`schema/validate_test_cases.py`
  に実在するCI4・CI5・CO1〜CO5・NEG1〜NEG3の計10件が表から欠落していた)に対応した。
  `schema/validate_test_cases.py`のTEST_CASES(18件)+ネガティブテスト3件の計21件全件を
  ソースから棚卸しし、各ケースのstatus・想定シナリオ(入力メモの要旨・帰着ルール・追加
  フェーズ)を一覧表に全面反映、「結果」節の件数表記(9件→21件)も更新した。判定ロジック・
  テストフィクスチャ自体への変更は無くドキュメントの反映漏れ解消のみである。回帰確認として
  `python3 schema/validate_test_cases.py`(21件中21件パス)・`python3 -m unittest discover
  -s prototype -p "test_*.py"`(605件、変更前と同じ結果)をいずれも実行しパスを確認した。
  承認不要なドキュメント更新のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回はaircon-pasha・kura-pasha・
  line-reservation-aiのoutput-samples-validation.md(またはそれに相当するドキュメント)にも
  同種の一覧表反映漏れが無いかの横展開確認、または他venture・アイデア領域の前進を優先候補
  とする。
- 最終更新: 2026-09-20 04:00 UTC(フェーズ229: output-samples-validation.mdの一覧表が
  CI4・CI5・CO1〜CO5・NEG1〜NEG3の計10件を欠落したまま9件分しか記載していなかった反映
  漏れを解消。schema/validate_test_cases.py全21件をソースから棚卸しし表を全面更新。コード
  変更は無く回帰確認のみ、prototype全605件・schema検証21件いずれもパス)
- フェーズ230(2026-09-20 06:00 UTC定例更新): pricing-plan.mdの「月間生成回数の上限超過時の
  挙動(仮決め)」節が未確定事項として残していた「従量課金には決済代行サービス側での都度
  課金・請求締め処理への対応可否確認が必要」という論点をWebSearchで調査した。Stripe
  Billingには従量課金用の「Meters(メーター)」機能があり、課金対象イベントをMeter
  オブジェクトとして定義し、そのMeterに紐づくmetered priceをサブスクリプションに設定した
  上で利用の都度Meter Eventを送信すると、Stripeが請求サイクル終了時に自動集計・請求書
  反映する仕組みが用意されていること、旧来のUsage Records APIは2025-03-31.basil以降廃止
  されMetersベースへの移行が案内されていることを確認した。結論として、決済代行サービス
  (Stripe Billing)側は都度課金に技術的に対応しており、本venture・aircon-pasha・
  kura-pashaが仮決めした「月額基本料+超過分従量課金」の料金設計は実装可能であることが
  判明し、対応可否そのものへの懸念は解消された。詳細はpricing-plan.md「決済代行サービス
  側の都度課金対応可否確認」節、関連するoverage-price-value-validation.mdの記載更新を
  参照。実際のMeter定義・価格設定の実装、Stripeアカウントの開設・契約はオーナー承認が
  必要なアクションのため未着手のままであり、pending-approval.mdへの新規追記も発生して
  いない(既存の決済代行サービス選定に関する承認待ち事項の範囲内)。コード変更は無く、
  回帰確認としてprototype全605件・schema検証21件いずれもパス(変更前と同じ結果)を確認
  した。次回はaircon-pasha・kura-pashaの同種「未確定事項」記載への本確認結果の横展開、
  または他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-20 06:00 UTC(フェーズ230: pricing-plan.mdの未確定事項だった決済代行
  サービス側の都度課金対応可否をWebSearchで調査し、Stripe BillingのMetersベースの従量
  課金機能により技術的に対応可能であることを確認。overage-price-value-validation.mdの
  関連記載も更新。コード変更は無く回帰確認のみ、prototype全605件・schema検証21件いずれも
  パス)
- フェーズ231(2026-09-20 08:00 UTC定例更新): フェーズ230のpricing-plan.md「決済代行
  サービス側の都度課金対応可否確認」節で「次回以降の横展開候補」としていたaircon-pasha・
  kura-pashaへの反映を実施した。kura-pasha/pricing-plan.mdの「未確定事項」、
  aircon-pasha/pricing-plan.mdの「未検証の仮説」にそれぞれ本venture側の調査結論への参照を
  追記し、両venture側の記載を解消済みへ更新した。あわせてline-reservation-aiは月額固定+
  予約件数上限方式で従量課金を採用しておらず本論点の対象外であることも確認した。本venture
  自体のドキュメント・コード変更は「本確認結果の横展開は完了した」旨の追記1件のみで、
  回帰確認としてprototype全605件・schema検証21件いずれもパス(変更前と同じ結果)を確認
  した。承認不要なドキュメント記載更新のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-20 08:00 UTC(フェーズ231: フェーズ230の都度課金対応可否調査結果を
  aircon-pasha・kura-pashaへ横展開・反映完了。line-reservation-aiは従量課金非採用のため
  対象外と確認。コード変更は無く回帰確認のみ、prototype全605件・schema検証21件いずれも
  パス)
- フェーズ232(2026-09-20 18:00 UTC定例更新): フェーズ229が「次回」候補としていた
  「aircon-pasha・kura-pasha・line-reservation-aiのoutput-samples-validation.md(または
  それに相当するドキュメント)にも同種の一覧表反映漏れが無いかの横展開確認」に着手した。
  aircon-pasha/output-samples-validation.mdは`schema/validate_test_cases.py`の全21件
  (G1〜G9・OOS1・II1・CI1〜CI3・CO1〜CO3・NEG1〜NEG4)を一覧表・結果節とも漏れなく反映済み
  であることを確認した(反映漏れなし)。kura-pashaは同種の一覧表形式ドキュメント自体が
  存在しないため対象外とした。line-reservation-aiは相当するドキュメントとして
  schema-validation-report.mdが存在するが、同ドキュメントは2026-08-03 08:00 UTCの追記
  (E17追加、23件)を最後に更新が止まっており、実際の`schema/validate_test_cases.py`は
  その後E18(2026-08-04)・E19(2026-09-12)・E20(2026-09-12)・E21(2026-09-19)の4件、
  および分岐ケースE13a/E13b・E14_faq/E14_escalationを含む計28件まで積み上がっている
  ことをスクリプト実行(`python3 schema/validate_test_cases.py`、28件中28件パス)で確認し、
  本ventureのフェーズ229・course-set-pashaのoutput-samples-validation.md反映漏れと同種の
  ギャップを発見した。本venture自体のコード・ドキュメント変更は無く、回帰確認として
  prototype全605件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証21件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を
  確認した。承認不要なドキュメント調査のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。発見したline-reservation-ai
  側のギャップの実際の解消は、同venture自身の次回フェーズとして実施する。
- フェーズ233(2026-09-20 21:00 UTC定例更新): support-cost-estimate.md(フェーズ216)
  「残課題」に「サポート対応の外部委託・セルフサービス化(FAQ整備等)によるコスト削減余地は
  本フェーズでは検討していない」として未着手のまま残っていた論点に着手した。既存の
  landing-page-copy-draft.mdのFAQ・onboarding-guide.md・unfollow-billing-faq.mdを棚卸し
  したところ、support-cost-estimate.mdのオンボーディング工数試算(15〜30分/件)のうち
  「料金プラン・トライアル条件の説明」分(5〜10分)は既存資産で大部分カバー可能なはずが、
  そのまま丸ごと工数計上されていた齟齬を発見した。support-cost-selfservice-reduction.mdを
  新規作成し、既存資産の整備を前提にオンボーディング工数は15〜30分→10〜20分程度(約1/3
  削減)、継続対応工数は5〜20分→4〜16分程度(2割弱削減)、対応可能顧客数の目安は約120顧客→
  約140〜150顧客程度に緩やかに拡大しうるとの机上試算を行った(いずれも実測データのない
  仮定であり、実運用データでの再検証が必須)。support-cost-estimate.md「残課題」に本
  ドキュメントへの参照を追記した。コード変更は無く、回帰確認としてventure全体605件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証21件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要なドキュメント新規作成・記載追記のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。チャットボット
  による一次受付自動化の検討、他venture固有のFAQ・案内資産の棚卸しは次回以降の課題として
  残す。
- 最終更新: 2026-09-20 21:00 UTC(フェーズ233: support-cost-estimate.mdの残課題だった
  セルフサービス化コスト削減余地の検討にsupport-cost-selfservice-reduction.mdとして着手し、
  既存FAQ・案内資産の棚卸しに基づく粗い削減余地〈オンボーディング約1/3・継続対応2割弱〉を
  試算。コード変更は無し)
- フェーズ234(2026-09-21 01:00 UTC定例更新): フェーズ233(support-cost-selfservice-
  reduction.md)の残課題だった「チャットボットによる一次受付の自動化(FAQ該当質問への
  自動応答)は本フェーズでは検討していない(次回以降の課題)」に着手した。
  chatbot-first-response-feasibility.mdを新規作成し、既存のtech-stack.md構成(LINE公式
  アカウント⇄GCP Cloud Functions⇄LLM API)を前提に、(1)キーワードマッチ方式、
  (2)LLMによる意図分類+定型回答方式、(3)LLMによる自由回答方式、の3つの技術構成選択肢を
  比較した。表記揺れへの弱さ(方式1)、ハルシネーションによる誤回答リスク(方式3)を
  踏まえ、FAQ原文をそのまま返す方式2(意図分類+定型回答)が主要顧客層(LINE操作に不慣れな
  場合がある個人事業主)向けの第一候補として現実的と結論づけた。あわせて、意図分類を誤って
  本来の投稿文生成依頼をFAQ回答に振り分けてしまうリスク(本サービスの中核機能への悪影響)、
  エスカレーション導線(人的対応が必要な場合の運営者通知方法)が未設計であることをリスク・
  残課題として整理した。実装・実LLM呼び出し・実LINE接続は行わない机上の技術構成検討に
  とどめた。コード変更は無く、回帰確認としてventure全体605件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証21件(`python3 schema/
  validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認不要な設計
  文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。次回は意図分類プロンプトの具体設計・
  エスカレーション導線の設計、または他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-21 01:00 UTC(フェーズ234: チャットボットによる一次受付自動化の技術
  構成をchatbot-first-response-feasibility.mdとして検討。LLMによる意図分類+定型回答方式を
  第一候補と結論。コード変更は無く回帰確認のみ、prototype全605件・schema検証21件いずれも
  パス)
- フェーズ235(2026-09-21 06:00 UTC定例更新): フェーズ234(chatbot-first-response-
  feasibility.md)が次回以降の課題として残していた2点、(1)意図分類プロンプトの具体的
  設計、(2)FAQ非該当〈`other_needs_human`〉判定時のエスカレーション導線(運営者通知
  方法)に着手した。chatbot-intent-classification-escalation-design.mdを新規作成し、
  分類カテゴリ(`post_generation_request`/`faq_pricing`/`faq_howto`/`faq_cancel_change`/
  `other_needs_human`)を定義するとともに、「投稿文生成依頼らしき内容を最優先」「FAQか
  エスカレーションか迷った場合はエスカレーション側へ倒す」というフェイルセーフの優先順位
  を明文化した。エスカレーション通知は、payment-suspension-owner-notification-design.md
  が確立した`OWNER_LINE_USER_ID_PLACEHOLDER`宛の固定送信先・通知文言パターンを踏襲しつつ、
  日次バッチ的な冪等性フラグではなくメッセージ受信時点での即時・都度通知とする設計とした。
  実装・実LLM呼び出し・実LINE接続は行わない机上設計にとどめた。コード変更は無く、回帰
  確認としてventure全体605件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証21件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を
  確認した。承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は
  `faq_intent_to_code()`マッピング層・エスカレーション通知送信ヘルパーの実装、または
  他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-21 06:00 UTC(フェーズ235: チャットボット一次受付の意図分類カテゴリ・
  フェイルセーフ優先順位・エスカレーション通知〈運営者宛、即時・都度通知〉をchatbot-
  intent-classification-escalation-design.mdとして設計。コード変更は無く回帰確認のみ、
  prototype全605件・schema検証21件いずれもパス)
- フェーズ236(2026-09-21 10:00 UTC定例更新): フェーズ235(chatbot-intent-classification-
  escalation-design.md)が次回以降の課題として残していた「faq_intent_to_code()マッピング層・
  エスカレーション通知送信ヘルパーの実装」に着手した。prototype/chatbot_intent_router.pyを
  新規作成し、(1)faq_intent_to_code(): FAQ系分類値のうちfaq_pricing→Q2・
  faq_cancel_change→Q3の1対1マッピングを実装(design 1節どおり、複数項目にまたがる
  faq_howtoは対象外としNoneを返す)、(2)render_chatbot_faq_response_message(): faq_howtoは
  単一項目を推測せずrender_owner_faq_menu_message()でメニュー全体を提示する設計とした、
  (3)send_chatbot_escalation_notification(): design 3節の通知文言・固定送信先
  (OWNER_LINE_USER_ID_PLACEHOLDER、payment_suspension_owner_notification.pyのものを再利用)・
  送信済みフラグを持たない都度通知方式をそのまま実装、の3点をコード化した。実際の自由入力
  テキストを5分類へ振り分けるLLM呼び出し自体は設計時点の方針どおり対象外のままとし、
  分類結果(文字列)が既に得られている前提のマッピング層のみを実装した。
  test_chatbot_intent_router.pyとしてテスト14件を新規追加し、chatbot-intent-
  classification-escalation-design.md 4節の残課題該当箇所を解消済みへ訂正した。回帰確認
  としてventure全体619件(`python3 -m unittest discover -s prototype -p "test_*.py"`、
  605件→619件)・schema検証21件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)
  いずれもパスを確認した。承認不要なコード追加・テスト追加・ドキュメント記載更新のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。他venture(aircon-pasha・kura-pasha)への同種チャット
  ボット一次受付検討の横展開は引き続き未着手として残す。
- 最終更新: 2026-09-21 10:00 UTC(フェーズ236: chatbot-intent-classification-escalation-
  design.mdの残課題だったfaq_intent_to_code()マッピング層・エスカレーション通知送信
  ヘルパーをprototype/chatbot_intent_router.pyとして実装。faq_howtoは単一項目を推測せず
  メニュー全体を返す設計。テスト14件追加(605件→619件)、schema検証21件は変更なしで
  いずれもパス)
- フェーズ237(2026-09-21 14:00 UTC定例更新): フェーズ235(chatbot-intent-
  classification-escalation-design.md)の残課題に残っていた「自由入力テキストを実際に
  5分類へ振り分けるLLM呼び出し自体は未実装」に着手した。
  chatbot-intent-classification-llm-prompt-draft.mdを新規作成し、design.md 1節の分類
  カテゴリ定義・2節のフェイルセーフ判定順位(post_generation_request最優先、FAQと
  other_needs_humanの判別に迷えばother_needs_human側へ倒す)をそのままLLMシステム
  プロンプトの【判定順位】として逐語反映した。出力はcategoryフィールドのみの単純な
  JSON構造化出力とし、返答文の生成自体はフェーズ236実装済みの
  `chatbot_intent_router.py`側の役割として分離を維持した。あわせて「複合入力(投稿文
  生成依頼とFAQ質問が同時に含まれる場合)ではFAQ部分への回答が欠落する」という未検証の
  誤判定パターンをリスクとして明記した。design.md 4節の該当残課題箇所に対応済みの
  取り消し線を付けた。実装・実LLM呼び出し・実LINE接続は行わない机上のプロンプト文面
  設計にとどめ、コード変更は無く、回帰確認としてventure全体619件(`python3 -m
  unittest discover -s prototype -p "test_*.py"`)・schema検証21件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認
  不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は複合入力時のFAQ回答
  欠落への運用回避の検討、実LLM検証、または他venture・アイデア領域の前進を優先候補と
  する。
- 最終更新: 2026-09-21 14:00 UTC(フェーズ237: チャットボット一次受付の意図分類LLM
  システムプロンプトをchatbot-intent-classification-llm-prompt-draft.mdとして設計。
  design.md 2節の判定順位を逐語反映、出力はcategoryフィールドのみのJSON構造化出力。
  コード変更は無く回帰確認のみ、prototype全619件・schema検証21件いずれもパス)
- フェーズ238(2026-09-21 18:00 UTC定例更新): フェーズ237(chatbot-intent-
  classification-llm-prompt-draft.md)「想定される誤判定パターン」節・残課題に
  残っていた「複合入力(投稿文生成依頼+FAQ質問が同時に含まれる場合)でFAQ部分への
  回答が欠落する」問題への運用回避を実装した。prototype/chatbot_intent_router.pyに
  `append_faq_followup_hint()`を追加し、post_generation_request判定時の返答文
  末尾へ「他にご質問がありましたら、続けてメッセージをお送りください」という一言を
  常に付加する設計とした。どの入力がFAQ相当を含んでいたかを個別判定する方式は
  検討したが、判定順位1(post_generation_request最優先)というフェイルセーフの
  単純さが崩れるため採用せず、常時付与する方式を採った。
  chatbot-intent-classification-llm-prompt-draft.mdの該当残課題箇所に対応済みの
  取り消し線を付け、本関数はまだ実際の投稿文生成結果の返答文組み立て処理(実LLM
  接続待ちのため未実装)からは呼び出されていない旨を残課題として明記した。
  test_chatbot_intent_router.pyにテスト2件を追加(619件→621件)、回帰確認として
  venture全体621件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証21件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した。
  承認不要なコード追加・テスト追加・ドキュメント記載更新のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.md
  への追記なし。次回は実LLM検証(llm-quality-verification-plan.md準拠)、または
  他venture・アイデア領域の前進を優先候補とする。
- フェーズ239(2026-09-21 21:00 UTC): aircon-pasha/support-cost-selfservice-
  reduction.mdが「course-set-pashaの執筆時点の前提が実装状況と食い違っていた」として
  次回以降の課題に残していた指摘を検証した。本venture自身のsupport-cost-selfservice-
  reduction.md(フェーズ233作成)「現行のセルフサービス関連資産の棚卸し」節が、
  同ドキュメント作成より前(フェーズ219)に実装済みだったFAQコマンド導線
  (owner-faq-routing-design.md、`prototype/owner_faq_router.py`、「FAQ」→「Q1」〜
  「Q6」でプラン変更・トライアル条件・解約・複数セッター利用・月間生成回数上限・
  生成精度向上のコツの6項目を契約者がLINE上で即座に自己解決できる)を棚卸しから
  見落としていたことを確認・訂正した。これに伴い、継続的な問い合わせ対応の削減率試算を
  「使い方の再質問」分の削減率半分程度→大部分(3/4程度)に上方修正し(全体では約2割弱→
  約3割の削減)、支援可能顧客数の目安も約140〜150顧客→約170顧客程度に上方修正した。
  コード変更は無くドキュメント訂正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。回帰確認として
  venture全体621件・schema検証21件(コード変更なしのため件数据え置き)いずれもパスを
  確認した。残る2venture(kura-pasha・line-reservation-ai)の同種見直しは次回以降の
  課題として残す。
- 最終更新: 2026-09-21 21:00 UTC(フェーズ239: support-cost-selfservice-reduction.mdの
  セルフサービス資産棚卸しがFAQコマンド導線〈フェーズ219実装済み〉を見落としていた点を
  発見・訂正し、継続対応削減率試算を上方修正。コード変更は無く回帰確認のみ、venture全体
  621件・schema検証21件いずれもパス)
- フェーズ240(2026-09-22 01:00 UTC定例更新): chatbot-intent-classification-escalation-
  design.md 3節「顧客への応答との関係」・4節残課題に残っていた、分類結果(intent)を
  受け取って`faq_intent_to_code()`・`render_chatbot_faq_response_message()`・
  `append_faq_followup_hint()`・`send_chatbot_escalation_notification()`という
  個別検証済みの4ヘルパーを実際に振り分ける入口の関数が未実装だった点に対応した。
  prototype/chatbot_intent_router.pyに`route_chatbot_intent()`を新規実装し、
  `post_generation_request`(generation_reply_text必須、append_faq_followup_hint()を
  適用)・FAQ系3分類(render_chatbot_faq_response_message()をそのまま返す)・
  `other_needs_human`(send_chatbot_escalation_notification()で運営者へ即時通知した上で、
  3節が定める顧客向け定型応答を返す)の分岐を実装した。3節で文言化されていなかった
  顧客向け定型応答(「担当者が内容を確認しご連絡します」旨)を
  `OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT`として新規に文言化した。運営者への通知が
  失敗した場合でも顧客への無応答は避ける(3節の趣旨)ため、通知の送信成否に関わらず
  同じ定型応答を返す設計とした。いずれのヘルパーの内部ロジックも変更していない。
  test_chatbot_intent_router.pyにテスト9件を新規追加(621件→630件)、chatbot-intent-
  classification-escalation-design.md 4節の該当残課題箇所に対応済みの取り消し線を付けた。
  実LLMによる意図分類自体、および本関数を実際のWebhookハンドラから呼び出す結線は
  引き続き実LLM接続(オーナー承認待ち)後の課題として残る。回帰確認としてventure全体
  630件(`python3 -m unittest discover -s prototype -p "test_*.py"`、621件→630件)・
  schema検証21件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれも
  パスを確認した。承認不要なコード追加・テスト追加・ドキュメント記載更新のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- 最終更新: 2026-09-22 01:00 UTC(フェーズ240: chatbot-intent-classification-escalation-
  design.mdの残課題だった分類後の振り分け入口をprototype/chatbot_intent_router.pyの
  `route_chatbot_intent()`として実装。other_needs_human時の顧客向け定型応答も新規に
  文言化。テスト9件追加(621件→630件)、schema検証21件は変更なしでいずれもパス)
- フェーズ241(2026-09-22 05:00 UTC定例更新): chatbot_intent_routerをcloud_function_webhook.py
  へ実際に結線する前提調査として、既存のstatus別返信文組み立て`format_reply_text()`を
  棚卸ししたところ、フェーズ206(2026-09-12)でschema/output.schema.json・schema/
  validate_test_cases.pyへ追加したcheckout_intent/pricing_inquiry/checkout_intent_unclear
  の3status(厳守事項7b、checkout_notice)が、`format_reply_text()`の分岐に一度も
  追加されないまま10日以上(フェーズ206〜240)残っていたバグを発見した。追加当時
  (checkout-initiation-flow-design.md「残課題」)は実Checkout Session作成エンドポイントとの
  配線がLIFF実登録待ちである旨は記載されていたが、それとは別に`checkout_notice.body`を
  そのまま返信するだけの本分岐自体が漏れており、test_cloud_function_webhook.pyにも
  CO1〜CO3フィクスチャを使った検証が一件も無かった(cancellation系の
  `SubscriptionProcedureNoticeTest`に対応するテストクラスが存在しなかった)ため、実LLM未接続の
  現状では顕在化せずに見過ごされていた。実際にstatus=checkout_intent等が返された場合、
  `raise ValueError(f"unexpected status: {status!r}")`に落ちて契約者への返信が失敗する
  状態だったため、cloud_function_webhook.pyに
  `if status in ("checkout_intent", "pricing_inquiry", "checkout_intent_unclear"):
  return instance["checkout_notice"]["body"]`を追加して修正した(`includes_checkout_url`は
  常にfalseのため、subscription_procedure_noticeと異なりURLプレースホルダ置換は不要で
  bodyをそのまま返せばよい)。`CheckoutNoticeReplyTest`としてテスト4件を新規追加
  (630件→634件)。回帰確認としてventure全体634件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`)・schema検証21件(`python3 schema/validate_test_cases.py`、
  変更前と同じ結果)いずれもパスを確認した。承認不要なバグ修正・テスト追加のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。chatbot_intent_router自体のWebhookハンドラへの結線
  (実LLM接続待ち)は引き続き次回以降の課題として残る。他venture(kura-pasha・
  line-reservation-ai・aircon-pasha)にも同種のcheckout_notice類似フィールドと
  返信文組み立て漏れが無いか横断確認することも次回以降の課題としたい。
- 最終更新: 2026-09-22 05:00 UTC(フェーズ241: フェーズ206で追加されたまま
  format_reply_text()に配線されていなかったcheckout_intent/pricing_inquiry/
  checkout_intent_unclearの3status対応漏れ〈ValueErrorになるバグ〉を発見・修正。
  checkout_notice.bodyをそのまま返す分岐を追加。テスト4件追加(630件→634件)、
  schema検証21件は変更なしでいずれもパス)
- フェーズ242(2026-09-22 09:00 UTC定例更新): llm-quality-verification-plan.md(フェーズ87、
  2026-08-21作成)が、その後2026-09-12(フェーズ206)に新設された厳守事項7b(有料プラン
  開始意図検知、checkout_intent/pricing_inquiry/checkout_intent_unclear)を検証観点表に
  一度も反映しないまま10日以上残っていた記載漏れを発見した。機械チェック本体
  (`prototype/post_generation_checks.py`の`check_checkout_notice_consistency()`)は既に
  実装済みで、対応するCO1〜CO3ケースもschema/validate_test_cases.py・output-samples-
  validation.mdには存在していたが、本ドキュメントの検証観点表・aircon-pashaとの差分節
  だけが更新されずに取り残されていた。厳守事項7bの行(status/includes_checkout_url一致・
  URL非混入・(iv)時の手続き完了前提文言/プラン名混同チェック)を追加し、対応するCO1〜CO3を
  対象ケースとして明記した。あわせてllm-quality-verification-results-template.md
  (フェーズ134作成)にも同じ理由でCO1〜CO3の記録表・トークン数記録欄の行が欠けていた
  ことを発見し、CI1〜CI3の記録表と同形式で新設した。実際の検証(実LLM接続)は引き続き
  オーナー承認待ちのまま未実施で、コード変更は無い。回帰確認としてventure全体634件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証21件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要なドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回はchatbot_intent_
  router自体のWebhookハンドラへの結線(実LLM接続待ち)、または他venture・アイデア領域の
  前進を優先候補とする。
- 最終更新: 2026-09-22 09:00 UTC(フェーズ242: llm-quality-verification-plan.md・
  llm-quality-verification-results-template.mdの両方に、フェーズ206で新設された厳守事項7b
  (有料プラン開始意図検知)・CO1〜CO3ケースが一度も反映されていなかった記載漏れを発見・
  訂正。機械チェック本体は実装済みで、ドキュメント記載の追いつきのみ。コード変更は無く
  回帰確認のみ、venture全体634件・schema検証21件いずれもパス)
- フェーズ243(2026-09-22 13:00 UTC定例更新): フェーズ242が次回候補とした
  「chatbot_intent_router自体のWebhookハンドラへの結線」について、
  chatbot-intent-router-webhook-wiring-design.mdとして設計に着手した。
  `process_memo_event()`が既存で徹底している「Protocolを`Optional[...] = None`で
  受け取り、未接続時は該当ロジックを丸ごとスキップし既存呼び出し元・既存テストへの
  影響をゼロにする」というパターンをそのまま踏襲し、新規`intent_classifier`
  (`ChatbotIntentClassifierProtocol`)・`escalation_push_client`
  (`LinePushClient`)の2引数を追加する設計とした。挿入位置は既存9ステップの
  うち「LLM呼び出し結果を検証」の直前(明示FAQコマンド・生成一時停止・決済失敗
  制限モードの各早期リターンより後、`_generate_with_api_retry()`呼び出しより前)
  とし、`post_generation_request`分類時は既存フローへフォールスルーしつつ
  `format_reply_text()`直後に`append_faq_followup_hint()`を適用する結線方法を
  整理した。`escalation_push_client`未接続時に`other_needs_human`が来た場合の
  安全側フォールバック(通知は送らず顧客への定型応答のみ返す)、意図分類自体が
  例外を送出した場合のフォールバック未設計である旨も残課題として明記した。
  設計のみで実装・テスト追加は次回以降とする(実LLM接続自体は引き続きオーナー
  承認待りで変わらないが、`intent_classifier`未指定時に既存動作を一切変えない
  設計のため、コード追加自体は承認を要さずに先行して着手できる)。コード変更は
  無く、回帰確認としてventure全体634件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`、変更前と同数)・schema検証21件
  (`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを
  確認した。承認不要な設計ドキュメント新規作成のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。
- 最終更新: 2026-09-22 13:00 UTC(フェーズ243: chatbot_intent_router.pyの
  Webhookハンドラへの結線について、chatbot-intent-router-webhook-wiring-design.md
  として設計。既存Protocolパターン踏襲、挿入位置・分岐ロジック・安全側
  フォールバックを整理。設計のみでコード変更は無く回帰確認のみ、venture全体
  634件・schema検証21件いずれもパス)
- フェーズ244(2026-09-22 14:00 UTC定例更新): フェーズ243が設計した
  chatbot-intent-router-webhook-wiring-design.mdに基づき、実際に
  `prototype/cloud_function_webhook.py`の`process_memo_event()`へ`intent_classifier`
  (`ChatbotIntentClassifierProtocol`、新規追加)・`escalation_push_client`
  (`LinePushClient`)の2引数を実装した。設計通り「LLM呼び出し結果を検証」の直前
  (`_generate_with_api_retry()`呼び出し直前)に意図分類の分岐を挿入し、
  `post_generation_request`以外(FAQ 3分類・`other_needs_human`)は
  `route_chatbot_intent()`に委譲して即座に処理を終え、`post_generation_request`は
  既存フローへフォールスルーして`format_reply_text()`直後・
  `status=="generated"`時のみ`append_faq_followup_hint()`を適用する結線とした。
  設計5節が挙げていた安全側フォールバック(`escalation_push_client`未接続時に
  `other_needs_human`が来た場合、`route_chatbot_intent()`を呼ばずに
  `OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT`を直接返す)も明示的に実装した。
  `MemoProcessResult`に`chatbot_intent: Optional[str] = None`フィールドを追加。
  `test_cloud_function_webhook.py`に`ChatbotIntentRouterWiringTest`として9ケース
  (設計5節の観点(a)〜(d)をすべてカバー: intent_classifier未指定時の既存挙動不変、
  FAQ 3分類でllm_call不呼び出し、other_needs_humanでの運営者通知と定型返信、
  push_client未接続時の安全側フォールバック、post_generation_requestのフォール
  スルーとFAQ折り返し文言付与、status!=generated時は付与しないこと)を新規追加した。
  `intent_classifier`未指定時(既存呼び出し元)は本結線の判定自体を一切行わず既存
  動作を変えない設計のため、実LLM・実LINE Push接続(オーナー承認待ち)前でも
  コード追加自体は承認不要のまま先行して着手できた。design docに「6. 実装状況」節を
  追記し、対応状況・未解決点(意図分類自体の例外時フォールバック未設計、
  `dispatch_webhook_events()`からの受け渡しは本フェーズのスコープ外)を記録した。
  回帰確認としてventure全体643件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`、634件→643件)・schema検証21件(`python3 schema/validate_test_cases.py`、
  変更前と同じ結果)いずれもパスを確認した。承認不要なコード追加・テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: `dispatch_webhook_events()`側への
  `intent_classifier`・`escalation_push_client`の受け渡し配線、または他venture・
  アイデア領域の前進。
- 最終更新: 2026-09-22 14:00 UTC(フェーズ244: chatbot-intent-router-webhook-wiring-
  design.mdの設計に基づき、process_memo_event()へintent_classifier・
  escalation_push_clientを実装。分岐ロジック・安全側フォールバック・
  append_faq_followup_hint()結線・MemoProcessResult.chatbot_intentフィールドを
  すべて設計通り実装し、新規テスト9件追加。venture全体643件(634件→643件)・
  schema検証21件いずれもパス)
- フェーズ245(2026-09-22 18:00 UTC定例更新): フェーズ244「次回候補」に残っていた
  `dispatch_webhook_events()`側への`intent_classifier`・`escalation_push_client`の
  受け渡し配線に対応した。`dispatch_webhook_events()`・`receive_webhook()`双方に
  同2引数をOptionalで追加し、message分岐の`process_memo_event()`呼び出しへそのまま
  受け渡すのみの薄い配線とした(分岐ロジック自体はprocess_memo_event()側に閉じたまま
  変更なし)。`get_runtime_dependencies()`は引き続き空の辞書を返すため`main()`の実際の
  挙動は今回変わらないが、承認・実クレデンシャル取得後は同関数の戻り値に実クライアント
  を追加するだけで結線が完了する設計とした。chatbot-intent-router-webhook-wiring-
  design.mdに「7. dispatch_webhook_events()・receive_webhook()への配線」節を追記し、
  対応内容を記録した。test_cloud_function_webhook.pyに`DispatchWebhookEventsTest`2件・
  `ReceiveWebhookTest`1件を追加し、dispatch層・HTTPエントリポイント層それぞれで
  intent_classifier/escalation_push_clientが正しく受け渡されること、および未指定時に
  既存挙動が変わらないことを検証した。回帰確認としてventure全体646件(`python3 -m
  unittest discover -s prototype -p "test_*.py"`、643件→646件)・schema検証21件
  (`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。
  承認不要なコード追加・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。これにより
  intent_classifier・escalation_push_clientの配線設計・実装はprocess_memo_event()
  単体からmain()エントリポイントまで一貫して完了し、残るのは実クレデンシャル取得後の
  get_runtime_dependencies()差し替えのみ(既存のpending-approval.md記載の範囲内で
  追加の承認依頼は不要)。
- 最終更新: 2026-09-22 18:00 UTC(フェーズ245: フェーズ244の次回候補だった
  dispatch_webhook_events()・receive_webhook()へのintent_classifier・
  escalation_push_client受け渡し配線を実装。分岐ロジックはprocess_memo_event()側に
  閉じたまま、薄い配線のみ追加。新規テスト3件追加。venture全体646件(643件→646件)・
  schema検証21件いずれもパス)
- フェーズ246(2026-09-22 22:00 UTC定例更新): chatbot-intent-router-webhook-wiring-
  design.md 5節が「次回以降の課題」として残していた、意図分類自体(`intent_classifier.
  classify()`)がLlmApiErrorを送出した場合のフォールバックを実装した。
  `_generate_with_api_retry()`と同じ「即時1回のみリトライ」方針を適用する
  `_classify_intent_with_retry()`を新設し、process_memo_event()の呼び出しを置き換えた。
  2回ともLlmApiErrorの場合は例外を伝播させず、`chatbot_intent`を`None`のまま
  intent_classifier未指定時と同じ既存の生成フロー(post_generation_request相当)へ
  フォールスルーする設計とした(API_FAILURE_FALLBACK_MESSAGEで無応答同然にするより、
  通常の投稿文生成を試みる方を安全側とする、design 3節・5節と同じ考え方)。
  chatbot-intent-router-webhook-wiring-design.mdに「8. 意図分類自体の失敗時の
  フォールバック実装」節を追記し、採用理由・`chatbot_intent`フィールドが分類失敗時と
  intent_classifier未指定時を区別できない旨(既存の不変条件を壊さないための意図的な
  選択)を記録した。test_cloud_function_webhook.pyに`_FlakyOnceIntentClassifier`・
  `_AlwaysFailingIntentClassifier`の2スタブと新規テスト2件(リトライ成功パターン、
  リトライ後も失敗しフォールスルーするパターン)を追加した(646件→648件)。回帰確認
  としてventure全体648件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証21件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれも
  パスを確認した。承認不要なコード追加・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。これによりchatbot-intent-router-webhook-wiring-design.md 5節が残していた
  未解決点はすべて設計・実装が完了した。次回候補: 他venture(kura-pasha・
  line-reservation-ai・aircon-pasha)への同種フォールバックパターンの横断確認、
  または他venture・アイデア領域の前進。
- 最終更新: 2026-09-22 22:00 UTC(フェーズ246: intent_classifier.classify()自体が
  LlmApiErrorを送出した場合のフォールバック(即時1回リトライ後、失敗すれば
  chatbot_intent=Noneのまま既存の生成フローへフォールスルー)を実装。design.mdに
  8節を追記。新規テスト2件追加。venture全体648件(646件→648件)・schema検証21件
  いずれもパス)
- フェーズ247(2026-09-22 23:00 UTC定例更新): フェーズ246「次回候補」に残っていた、
  他venture(kura-pasha・line-reservation-ai・aircon-pasha)への同種フォールバック
  パターン(LLMによる意図分類自体がLlmApiErrorを送出した場合の未防御呼び出し)の
  横断確認を実施した。kura-pasha・aircon-pashaの`prototype/cloud_function_webhook.py`を
  それぞれ確認したところ、いずれもLLM呼び出し箇所は本文生成の1段のみで、既存の
  `except LlmApiError:`によるリトライ・フォールバックが全呼び出し箇所に既に
  掛かっており、本ventureのように「本文生成とは別に、LLMによる意図分類を独立した
  2段目の呼び出しとして持つ」構成自体が存在しないことを確認した(両venture内で
  `_classifier`・`classify`にマッチする関数はStripe課金状態の変化を判定する純粋な
  決定的関数`classify_payment_recovery()`・`classify_cancel_at_period_end_change()`
  のみで、LLM呼び出しを伴わないため本パターンの対象外)。line-reservation-aiは
  そもそも`LlmApiError`という例外クラス自体が存在せず、`engine.py`の意図判定は
  キーワード・状態ベースのルールエンジン(実LLM API接続は
  pending-approval.md記載の通り未承認・未接続)であるため、同様に本パターンは
  当てはまらない。以上により、フェーズ246で発見・修正したバグ(LLM意図分類の
  未防御呼び出し)は本venture固有の構成(本文生成と意図分類の2段LLM呼び出し)に
  起因するものであり、他3ventureには同型のリスクが存在しないことを確認した。
  コード変更は無く、回帰確認として本venture全体648件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証21件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を
  確認した。承認不要な既存コードの監査・確認のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: 他venture・アイデア領域の前進、または仮設テント設営業者向け
  「せつえいパシャッと」(本フェーズと同時にideas.mdへ追加)のventure化検討。
- 最終更新: 2026-09-22 23:00 UTC(フェーズ247: フェーズ246の次回候補だった、
  意図分類のLlmApiErrorフォールバックパターンの他3venture〈kura-pasha・
  line-reservation-ai・aircon-pasha〉への横断確認を実施。kura-pasha・aircon-pashaは
  2段目のLLM意図分類呼び出し自体を持たず、line-reservation-aiはLLM非接続の
  ルールベース設計のため、いずれも同型リスクは存在しないことを確認。コード変更は
  無く回帰確認のみ、venture全体648件・schema検証21件いずれもパス)
- フェーズ248(2026-09-23 04:00 UTC定例更新): chatbot-first-response-feasibility.md
  (フェーズ234作成)「残課題」に残っていた、他venture(aircon-pasha・kura-pasha・
  line-reservation-ai)へのチャットボット一次受付自動化検討の横展開が未着手のまま
  古い記載として残っていた点に対応した。aircon-pasha・kura-pashaのtech-stack.mdを
  確認し、両venture共に本ventureと同一の「LINE公式アカウント⇄Webhookサーバー⇄
  LLM(3出力生成)⇄返信メッセージ」という単方向バッチ処理構成であることを確認、
  本ドキュメントの一次受付自動化の設計思想(対象範囲の切り分け・意図分類+定型回答
  方式)は両venture固有のFAQ内容に置き換えるだけで横展開できる可能性が高いと判断した
  (実際の設計移植・実装は各venture側の次回以降のフェーズとして申し送り、本フェーズ
  では着手せず)。line-reservation-aiは既にLLMによる会話応答・意図判定が中核機能
  として存在し双方向の会話状態管理を前提とする設計のため、本ドキュメントが想定する
  「単方向バッチ処理への一次受付分岐追加」という構成自体が当てはまらないことを確認し、
  同venture固有の検討は別軸の課題として申し送った。あわせて、フェーズ235
  (意図分類プロンプト・エスカレーション導線設計)、フェーズ244〜247
  (webhookエントリポイントまでの実装完了)によって既に解消済みだった「意図分類
  プロンプト設計は次回以降の課題」「エスカレーション導線設計は未着手」という2項目が
  本ドキュメントの「残課題」節で古い記載のまま更新されずに残っていた記載漏れを発見し、
  解消済みである旨と対応フェーズへの参照を追記して訂正した。コード変更は無く、
  回帰確認として本venture全体648件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証21件(`python3 schema/validate_test_cases.py`)いずれも
  パス(変更前と同じ結果)を確認した。承認不要な既存ドキュメントの監査・訂正のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: aircon-pasha・kura-pasha側での
  チャットボット一次受付自動化設計の実移植着手、line-reservation-ai向けの別軸検討
  (既存の意図判定へのFAQ系インテント追加)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-23 04:00 UTC(フェーズ248: chatbot-first-response-feasibility.mdの
  「残課題」に残っていた他venture横展開の検討を実施。aircon-pasha・kura-pashaは
  同一アーキテクチャのため横展開可能性が高いと判断(実移植は各venture側へ申し送り)、
  line-reservation-aiは会話状態管理を前提とする別構成のため対象外と判断。あわせて
  同ドキュメントの古い「未着手」記載2件(既にフェーズ235・244〜247で解消済み)を
  発見・訂正。コード変更は無く回帰確認のみ、venture全体648件・schema検証21件
  いずれもパス)
- フェーズ249(2026-09-23 12:00 UTC定例更新): chatbot-intent-router-webhook-wiring-
  design.md 8節(フェーズ246)が「分類失敗の発生自体を運用上検知したい場合は、本venture
  共通のログ基盤(未整備)の整備が前提」として次回以降の課題に残していた点に対応した。
  tech-stack.mdを確認したところ専用ログ基盤の記載は無いが、想定コンポーネント2のGCP
  Cloud Functionsは標準`logging`モジュールの出力を追加設定なしにCloud Loggingへ自動
  転送するため、新規のログ基盤整備は不要と判断し、intent-classification-failure-
  observability-design.mdとして最小構成の設計をまとめた。設計に基づき、
  `_classify_intent_with_retry()`が即時リトライ後も2回ともLlmApiErrorとなり`None`を
  返す直前に`logging.getLogger(__name__).warning()`でWARNINGログを1件出力する実装を
  `prototype/cloud_function_webhook.py`に追加した。ログにはイベント種別
  (`chatbot_intent_classification_failed`)とメモ文字数(`memo_length`)のみを含め、
  顧客の自由入力本文自体はログに残さない設計とした(post_generation_requestへの
  フォールスルー自体は本文を使い続けるため生成フローには影響しない)。
  `test_cloud_function_webhook.py`に`assertLogs`を用いた検証テスト
  (`test_intent_classification_failure_emits_warning_log`)を1件追加し、ログが1件のみ
  出力されること・`event`/`memo_length`の値・本文が含まれないことを確認した
  (648件→649件)。Cloud Monitoringのログベース指標・アラートポリシー作成は実際の
  GCPプロジェクト上での設定作業でありコード変更では完結しないため、GCPプロジェクト
  作成(既存のオーナー承認待ち事項)後の課題として設計doc 3節に申し送った。回帰確認
  として本venture全体649件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証21件(`python3 schema/validate_test_cases.py`)いずれも
  パス(schema側は変更前と同じ結果)を確認した。承認不要なコード追加・テスト追加・
  ドキュメント作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: aircon-pasha・
  kura-pasha側での同種ログ出力の横展開検討、line-reservation-ai向けの別軸検討
  (既存の意図判定へのFAQ系インテント追加)、またはCloud Monitoringアラート設計の
  事前検討(実GCPプロジェクト作成前でも設計自体は可能)。
- 最終更新: 2026-09-23 12:00 UTC(フェーズ249: 意図分類失敗時の最小構成ログ出力を設計・
  実装。GCP Cloud Functionsの標準logging連携を利用し新規ログ基盤は不要と判断、
  `_classify_intent_with_retry()`にWARNINGログ(イベント種別・メモ文字数のみ、本文は
  含めない)を追加。新規テスト1件追加、venture全体649件(648件→649件)・schema検証
  21件いずれもパス)
- フェーズ250(2026-09-24 21:00 UTC定例更新): フェーズ249「次回候補」に残っていた
  Cloud Monitoringアラート設計の事前検討を実施した(cloud-monitoring-alert-policy-
  design.md新規作成)。フェーズ249で実装済みのWARNINGログ(`event=chatbot_intent_
  classification_failed`)を対象に、ログベース指標(名前案`chatbot_intent_
  classification_failure_count`、カウンタ型、`memo_length`はカーディナリティが高く
  ラベルには不向きなため含めない設計)、アラートポリシー(直近60分間で合計1件以上の
  発生で発火、意図分類失敗は既存の生成フローへのフォールスルーで顧客影響は軽微だが
  LLM API障害の前兆を早期検知する目的でしきい値を低めに設定)、通知チャネル
  (payment-suspension-owner-notification-design.mdのLINE Push通知とは経路が異なる
  技術的な運用監視目的のため、既存のLINE通知導線は流用せずCloud Monitoring標準の
  メール通知チャネルを`OWNER_ALERT_EMAIL_PLACEHOLDER`として素直に設計)を確定した。
  Cloud Functionsのランタイム世代(1st gen/2nd gen)未確定によりログフィルタの
  `resource.type`のみ実プロジェクト作成後の要確認事項として残した。実際のログベース
  指標・アラートポリシーの作成はGCPプロジェクト作成後の操作でありコード変更では
  完結しないため、設計文書の作成のみに留めた。コード変更は無く、回帰確認として本
  venture全体649件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証21件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と
  同じ結果)を確認した。承認不要な設計文書作成のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし
  (GCPプロジェクト作成自体は既存の承認待ち事項の範囲内であり新規追加は不要と判断)。
  次回候補: aircon-pasha・kura-pasha側での同種ログ出力・アラート設計の横展開検討、
  line-reservation-ai向けの別軸検討(既存の意図判定へのFAQ系インテント追加)、または
  他venture・アイデア領域の前進。
- 最終更新: 2026-09-24 21:00 UTC(フェーズ250: Cloud Monitoringのログベース指標・
  アラートポリシー・通知チャネルの設計を事前に確定(cloud-monitoring-alert-policy-
  design.md新規作成)。実際の作成はGCPプロジェクト作成後の課題として据え置き。
  コード変更は無く回帰確認のみ、venture全体649件・schema検証21件いずれもパス)
- フェーズ251(2026-09-25 05:00 UTC定例更新): フェーズ249・250「次回候補」に残っていた
  「aircon-pasha・kura-pasha側での同種ログ出力・アラート設計の横展開検討」の進捗を
  棚卸しした。aircon-pashaフェーズ261(2026-09-25 03:00 UTC)のcloud-monitoring-
  alert-policy-design.mdで本ventureのフェーズ250設計がaircon-pasha向けに横展開済みで
  あることを確認した。さらにkura-pasha側を確認したところ、既にkura-pasha自身の
  intent-classification-failure-observability-design.md・cloud-monitoring-alert-
  policy-design.mdの2ファイルが作成済みで、`prototype/cloud_function_webhook.py`に
  `event: chatbot_intent_classification_failed`のWARNINGログ実装(フェーズ174関連)も
  済んでおり、ログベース指標名`kura_pasha_chatbot_intent_classification_failure_count`
  までaircon-pasha・course-set-pasha・line-reservation-aiの既存指標名との重複を避ける
  形で確定済みであることを確認した。したがって本ventureが発案した横展開候補は
  aircon-pasha・kura-pasha双方で既に完了しており、追加対応は不要と判断した。本venture
  側のコード変更は無く、回帰確認としてventure全体649件(`python3 -m unittest discover
  -s prototype -p "test_*.py"`、変更前と同数)・schema検証21件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: line-reservation-ai向けの別軸検討(既存の
  意図判定へのFAQ系インテント追加)、またはCloud Monitoringアラート実設定(GCPプロジェクト
  作成後)の着手可否確認、他venture・アイデア領域の前進。
- 最終更新: 2026-09-25 05:00 UTC(フェーズ251: フェーズ249・250「次回候補」の
  aircon-pasha・kura-pasha向け横展開検討について、両venture側で既に完了済みで
  あることを確認し、次回候補リストから除去。コード変更は無く回帰確認のみ、
  venture全体649件・schema検証21件いずれもパス)
- フェーズ252(2026-09-25 11:00 UTC定例更新): cloud-monitoring-alert-policy-design.md
  4節に残っていた「Cloud Functions採用世代(1st gen / 2nd gen)確定後にresource.type
  要調整」という保留事項をWebSearchで調査し確定した。Googleは新規プロジェクトからの
  Cloud Functions (1st gen)新規作成を停止済み(製品名もCloud Run functionsに改称、
  2nd genのみが新規関数の選択肢)であることを確認し、本venture・aircon-pasha・
  kura-pasha・line-reservation-aiはいずれもGCPプロジェクト未作成(オーナー承認待ち)
  のため、実際に作成する時点で1st genは選べない。したがって採用世代を2nd gen
  (Cloud Run functions)に確定し、cloud-functions-generation-decision.mdを新規作成した。
  この決定を反映し、cloud-monitoring-alert-policy-design.mdの`resource.type`要確認
  事項を解消(`cloud_run_revision`に確定、残るのは`service_name`等の具体的ラベル値の
  実プロジェクト作成後の確認のみ)し、同種の保留事項を抱えていたaircon-pasha・
  kura-pasha側のcloud-monitoring-alert-policy-design.mdにも同じ決定を横展開した
  (line-reservation-aiは同種のCloud Monitoringアラート設計自体が未着手のため対象外、
  tech-stack.md等への反映は次回候補として残す)。コード変更は無くドキュメント作成・
  更新のみのため回帰確認として本venture全体649件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`)・schema検証21件(`python3 schema/validate_test_cases.py`)
  いずれもパス(変更前と同じ結果)を確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: line-reservation-aiのtech-stack.md・hosting-platform-
  selection.mdへの2nd gen決定の反映、他venture・アイデア領域の前進。
- フェーズ253(2026-09-25 21:00 UTC定例更新): フェーズ252で確定したcloud-functions-
  generation-decision.mdの決定(採用世代を2nd gen〈Cloud Run functions〉に確定)が、
  line-reservation-aiのtech-stack.mdには既に反映済み(フェーズ続き271)である一方、
  決定の発信元である本venture自身のtech-stack.md「想定コンポーネント2」には未反映の
  ままだったことに気づき、同じ表現で反映した(「line-reservation-aiで選定済みのGCP
  Cloud Functions (Python)」の記載に続けて、採用世代を2nd gen〈Cloud Run functions〉に
  確定した旨とその理由を追記)。あわせてaircon-pasha・kura-pashaの各tech-stack.mdにも
  同種のCloud Run functions言及が存在しないことを確認し、次回候補として残した。コード
  変更は無くドキュメント更新のみのため回帰確認として本venture全体649件(`python3 -m
  unittest discover -s prototype -p "test_*.py"`)・schema検証21件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: aircon-pasha・kura-pashaの各tech-stack.md
  への同決定の反映、他venture・アイデア領域の前進。
- 最終更新: 2026-09-25 21:00 UTC(フェーズ253: 本venture自身のtech-stack.mdに未反映
  だったCloud Run functions〈2nd gen〉確定の記載を追記。コード変更は無く回帰確認のみ、
  venture全体649件・schema検証21件いずれもパス)
- フェーズ254(2026-09-25 18:00 UTC定例更新): kura-pasha/line-price-revision-2026-
  check.md(フェーズ179)・aircon-pasha/line-price-revision-2026-check.md(フェーズ265)
  がいずれも「次回候補」として残していた「course-set-pashaへの同種確認の横展開」に
  対応し、本venture固有の影響評価を新規作成した(line-price-revision-2026-check.md)。
  2026年10月1日実施予定のLINE公式アカウント追加メッセージ料金改定(無料枠30,000通/月超で
  20万通まで1通3円・20万通超2.5円の2段階体系に一本化)について、本ventureは1回の生成に
  つき出力1〜3を1通のメッセージにまとめて返信する設計(webhook-processing-flow-design.md)
  のため、最大想定(セッター複数プラン月30回上限の10倍規模のスパイクを仮定しても月300通)
  でも無料枠の1%程度にとどまり、pricing-plan.mdの料金プラン設計見直しは不要と判断した。
  一次情報(lycbiz.com)は他venture同様egressポリシーによりこの実行環境からは確認できず、
  二次情報源のクロスチェックにとどまる点も明記した。これで4venture全てで本改定の個別影響
  評価が完了した。コード変更は無く、回帰確認としてventure全体649件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`、変更前と同数)・schema検証21件(`python3
  schema/validate_test_cases.py`、変更前と同じ結果)いずれもパスを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: 他venture・アイデア領域の前進(本改定関連の
  横展開候補は本フェーズで解消済み)。
- 最終更新: 2026-09-25 18:00 UTC(フェーズ254: line-price-revision-2026-check.md新規
  作成。2026年10月LINE料金改定について本venture固有の影響評価を実施、料金プラン見直しは
  不要と判断。コード変更なし、venture全体649件・schema検証21件いずれもパス)
- フェーズ255(2026-09-26 10:00 UTC定例更新): 他venture(aircon-pasha・kura-pasha)より
  前進が手薄になっていた本ventureを今回選んだ。kura-pashaがフェーズ181〜184で実装し
  aircon-pashaがフェーズ268〜271で横展開した、依頼者(受け手)以外の第三者の氏名等が
  対外発信文へ誤って転記されるリスクへの対応方針を、本venture固有の入出力構造に
  照らして棚卸しし、third-party-personal-info-inclusion-handling-design.mdを新規作成
  した。本venture固有の整理として、出力1(SNS投稿文)・出力2(公式LINE/Web告知文)は
  他venture(一対一の納品案内・完了報告)と異なりいずれも不特定多数または会員全体への
  公開・一斉配信メディアである点を明記し、出力3(課題入れ替え履歴)は定型項目のみで
  自由記述の本文欄を持たないため対象外と整理した。legal-notices-draft.md 2.1節の
  記載を踏まえ、新規小節2.6として本論点と対応方針を追記した。本フェーズは方針設計と
  ドキュメント更新のみで、llm-system-prompt-draft.md(厳守事項10案)・
  schema/output.schema.json・prototype/post_generation_checks.pyへの実装は次回以降の
  課題とする。コード変更は無く、回帰確認としてventure全体649件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証21件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同数・同じ結果)を確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生して
  いないためpending-approval.mdへの追記なし。次回候補: 厳守事項10のllm-system-
  prompt-draft.mdへの反映、schema/output.schema.json・post_generation_checks.pyへの
  third_party_names相当フィールド・チェック関数追加、または他venture・アイデア領域の
  前進。
- 最終更新: 2026-09-26 10:00 UTC(フェーズ255: kura-pasha・aircon-pashaの第三者個人情報
  対応の横展開棚卸しとして、third-party-personal-info-inclusion-handling-design.md
  新規作成。legal-notices-draft.mdに2.6節を追記。コード変更は無くドキュメント作成のみ、
  venture全体649件・schema検証21件いずれもパス)
- フェーズ256(2026-09-26 14:00 UTC定例更新): kura-pashaフェーズ187が「次回以降の課題」
  として残していた、本ventureへの`customer.subscription.deleted`受信時の決済失敗系
  状態クリア横展開を実装した。`stripe_webhook.dispatch_stripe_event()`の
  `customer.subscription.deleted`分岐は、削除候補化・`user_profile_store`指定時の
  `blocked_but_billing_owner_notified_at`クリア(フェーズ144)・`push_client`指定時の
  解約完了案内送信(フェーズ155)は行っていたが、`usage_counter`指定時に決済失敗系
  フィールドをクリアする配線が欠落しており、猶予期間中に契約が終了した場合、解約完了
  案内済みの顧客へ後日日次バッチ経由で矛盾したリマインド・制限モード移行通知が届いて
  しまう理論上のバグが存在した(aircon-pashaフェーズ272・kura-pashaフェーズ187と同種)。
  本ventureは別立ての`payment_suspended_at`を持たないため、クリア対象は
  `payment_failure_detected_at`・`payment_failure_reminder_sent_at`・
  `payment_suspension_owner_notified_at`の3フィールドとした。新規のクリア関数は追加せず
  既存メソッドを呼び出す形とし、`PaymentFailureUsageCounterProtocol`に
  `clear_payment_suspension_owner_notified_at()`を追加、`StripeDispatchResult`に
  `payment_failure_cleared_on_deletion_user_ids`フィールドを追加した。詳細はpayment-
  failure-state-clear-on-subscription-deleted-design.md参照。テスト3件追加、venture
  全体652件(`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前649件+
  新規3件)・schema検証21件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)
  いずれもパスを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  design.md 4節で触れた`invoice.payment_succeeded`後方互換パスの
  `payment_suspension_owner_notified_at`クリア漏れの調査、または他venture・アイデア
  領域の前進。
- 最終更新: 2026-09-26 14:00 UTC(フェーズ256: kura-pashaフェーズ187の横展開として、
  `customer.subscription.deleted`受信時の決済失敗系3フィールドクリア配線漏れを修正。
  テスト3件追加、venture全体652件・schema検証21件いずれもパス)
- フェーズ257(2026-09-26 17:00 UTC定例更新): フェーズ256が「次回候補」として残していた
  `invoice.payment_succeeded`後方互換パス(`push_client`未指定時)の
  `payment_suspension_owner_notified_at`クリア漏れを調査・対応した。`push_client`指定時は
  `payment_recovery_notification.handle_payment_succeeded()`が決済失敗系3フィールドを
  クリアしていたのに対し、`push_client`未指定の後方互換経路(`dispatch_stripe_event()`
  後半)は`payment_failure_detected_at`・`payment_failure_reminder_sent_at`の2フィールド
  しかクリアしておらず、制限モード移行オーナー通知済みの利用者が決済成功で復旧後に
  再度決済失敗した場合、オーナーへの再通知が「既に通知済み」判定で抑止されてしまう
  理論上のバグが存在した。`usage_counter.clear_payment_suspension_owner_notified_at()`
  呼び出しを追加して3フィールドとも揃えた(Protocolはフェーズ256時点で宣言済みのため
  変更不要)。詳細はpayment-failure-state-clear-on-subscription-deleted-design.md 7節参照。
  テスト1件追加(`test_clears_payment_suspension_owner_notified_at_when_push_client_not_
  provided`、test_stripe_webhook.py)、venture全体653件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前652件+新規1件)・
  schema検証21件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれも
  パスを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: 実Stripeアカウント
  接続(オーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 17:00 UTC(フェーズ257: `invoice.payment_succeeded`後方互換パスの
  `payment_suspension_owner_notified_at`クリア漏れを修正。テスト1件追加、venture全体653件・
  schema検証21件いずれもパス)
- フェーズ258(2026-09-26 21:00 UTC定例更新): kura-pashaフェーズ188(`subscription_status
  == "canceled"`が専用分岐を持たずローカルのトライアル終了判定に紛れて扱われ、解約済み
  workshopが最大30日間生成を使い続けられてしまう欠落の修正)の横展開確認として、
  course-set-pasha側に同種の欠落が無いかを実コードで確認した。本ventureはkura-pashaのような
  `subscription_status`列挙型ではなく個別タイムスタンプの組み合わせで生成可否を判定する設計
  (`_is_generation_paused()`=トライアル終了通知済みかつ未アップグレード、
  `_is_payment_suspended()`=決済失敗検知から7日超過)であり、`customer.subscription.deleted`
  受信時にはどちらのフィールドも書き込まれていなかった。そのため、既に有料転換済み
  (`upgraded_at`設定済み)のユーザーが解約した場合、解約後も**無期限に**生成を使い続けられて
  しまう欠落(kura-pashaの「最大30日間」よりも広い、期間の上限が無いケース)が実際に存在する
  ことを確認した。`UsageCounterProtocol`に`subscription_canceled_at`の3メソッド
  (`set`/`get`/`clear`)を追加し、`_is_subscription_canceled()`判定関数と
  `SUBSCRIPTION_CANCELED_MESSAGE`を新設。`process_memo_event()`内で既存の2判定より先に
  (トライアル進捗・決済失敗猶予期間の状態によらず)解約確定を判定するようにした。
  `stripe_webhook.py`の`customer.subscription.deleted`ハンドラで(決済失敗検知の有無に
  よらず)常に`subscription_canceled_at`を書き込み、`customer.subscription.created`
  (再契約)ハンドラでクリアするよう配線した。詳細はsubscription-canceled-immediate-
  block-design.md参照。テスト10件追加(cloud_function_webhook側6件・stripe_webhook側4件)、
  venture全体663件(`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前
  653件+新規10件)・schema検証21件(`python3 schema/validate_test_cases.py`、変更前と
  同じ結果)いずれもパスを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  同じ横展開確認を他venture(aircon-pasha・line-reservation-ai)にも適用する、実Stripe
  アカウント接続(オーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 21:00 UTC(フェーズ258: kura-pashaフェーズ188の横展開確認。
  course-set-pashaでは既存の2判定(トライアル終了・決済失敗)のみでは有料転換済みユーザーの
  解約後に無期限に生成を使い続けられてしまう欠落を発見し、`subscription_canceled_at`による
  専用判定を追加して修正。テスト10件追加、venture全体663件・schema検証21件いずれもパス)
- フェーズ259(2026-09-27 03:00 UTC定例更新): フェーズ258が「次回候補」として残していた
  2点のうち、1点目(同じ横展開確認をaircon-pasha・line-reservation-aiにも適用する)は
  aircon-pashaフェーズ275・line-reservation-aiフェーズ続き278として既に他venture側で
  実施済み(前者は同型の欠落を発見・修正、後者は構造的に欠落が存在しないことを確認)で
  あることをコミット履歴で確認したため、本フェーズでは着手不要と判断した。2点目
  (実Stripeアカウント接続)について、checkout-session-endpoint-design.md(フェーズ112)・
  checkout-session-cloud-function-entry-point-design.md(フェーズ115)の時点から一貫して
  「LIFF実登録・オーナー承認待ち」「実Stripeアカウント接続待ち」と設計doc内に記載され、
  フェーズ256〜258の「次回候補」にも繰り返し挙がっていたにもかかわらず、実際には
  pending-approval.mdへの記録が一度も行われていなかった記載漏れであることを確認した。
  本フェーズでpending-approval.mdへ新規エントリ(実Stripeアカウント開設・本番APIキー/
  Webhook署名シークレット取得・Webhookエンドポイント登録)を追記した。コード変更は無く
  ドキュメント・承認キューの整備のみであり、venture全体663件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更なし)・schema検証21件
  (`python3 schema/validate_test_cases.py`、変更なし)いずれもパスを確認した。次回候補:
  LIFFアプリ登録案件(別エントリ)と合わせたStripe/LINE結合構成の整理、または他venture・
  アイデア領域の前進。
- 最終更新: 2026-09-27 03:00 UTC(フェーズ259: フェーズ258「次回候補」の棚卸し。
  他venture横展開確認は既に実施済みと確認、実Stripeアカウント接続については承認依頼
  自体がpending-approval.mdに記録されていなかった記載漏れを発見し新規記録。コード変更
  なし、venture全体663件・schema検証21件いずれもパス)
- フェーズ260(2026-09-27 07:00 UTC定例更新): フェーズ259が「次回候補」として残した
  「LIFFアプリ登録案件と合わせたStripe/LINE結合構成の整理」に対応した。未着手の外部
  サービス接続案件(LINE公式アカウント開設・LIFFアプリ登録・Googleフォーム+GAS
  Webhook・Stripeアカウント開設・Webhookエンドポイント登録)の依存関係を棚卸しし、
  「LINE公式アカウント開設が最初の前提」「Stripe側はLINE側と並行して進められるが
  Webhookエンドポイント登録はCloud FunctionのデプロイURL確定後」という着手順序を
  stripe-liff-integration-sequence-design.mdとして整理した。棚卸しの過程で、LIFFアプリ
  登録自体がフェーズ98から一貫して「オーナー承認待ち」と設計docに記述されていたにも
  かかわらずpending-approval.mdへの記録が一度も行われていなかった記載漏れ(フェーズ259
  で発見した実Stripeアカウント接続の記載漏れと同種)を発見し、新規に記録した。コード
  変更は無くドキュメント・承認キューの整備のみであり、venture全体663件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更なし)・schema検証
  21件(`python3 schema/validate_test_cases.py`、変更なし)いずれもパスを確認した。
  次回候補: LINE公式アカウント開設(オーナー承認待ち、他の外部サービス接続すべての
  前提)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-27 07:00 UTC(フェーズ260: Stripe/LINE LIFF結合構成の依存関係整理。
  LIFFアプリ登録がpending-approval.mdに記載漏れだったことを発見し新規記録。コード変更
  なし、venture全体663件・schema検証21件いずれもパス)
- フェーズ261(2026-09-27 20:00 UTC定例更新): フェーズ260の「次回候補」(LINE公式
  アカウント開設はオーナー承認待ちで着手不可)を踏まえ、他venture・アイデア領域の前進の
  一環としてStripe Webhook周りを見直した。subscription-canceled-immediate-block-
  design.md(フェーズ258)が追加した`subscription_canceled_at`(解約確定時に生成を即時
  ブロックするフラグ)の`dispatch_stripe_event()`実装が、Stripe公式ドキュメントの明記する
  「Webhookイベントは発生順に届くとは限らず、再送により大幅に遅延することもある」という
  前提を考慮しておらず、`customer.subscription.deleted`/`customer.subscription.created`の
  どちらのイベントも届いた時点のものを無条件に最新の真実として適用していたことを発見した。
  この結果、(1)解約直後に別プランで即再契約した際、配信順序が入れ替わりdeletedが
  createdより後に届くと、既に新契約で有効なユーザーを誤ってブロックしてしまう、
  (2)初回契約イベント(created)の配信がリトライで大幅に遅延し、その間に本当に解約
  (deleted)された場合、遅れて届いたcreatedが解約確定フラグを誤って消去し、フェーズ258
  自身が防ごうとした「解約後も生成を無期限に使い続けられる」欠落が別経路で再発する、の
  両方向のバグが理論上存在することを確認した。`UsageCounterProtocol`に
  `set_subscription_state_event_time()`/`get_subscription_state_event_time()`を追加し、
  `subscription_canceled_at`の設定・消去のどちらか最後に反映したイベントの発生時刻を
  記録、新たに届いたイベントがそれ以前(stale)であれば反映をスキップするガードを
  `dispatch_stripe_event()`に実装した(`event.created`が取得できない場合は判定不能として
  従来通り適用する後方互換を維持)。詳細はsubscription-event-out-of-order-guard-
  design.md参照。テスト3件追加(ケースA・ケースBそれぞれの再現、および`event.created`
  なしcreatedイベントが従来通り適用されることの回帰確認)、venture全体666件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前663件+新規3件)・
  schema検証21件(`python3 schema/validate_test_cases.py`、変更なし)いずれもパスを
  確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補: 本ガードは
  `deletion_candidate.py`(365日後データ削除用の削除候補化)や解約確定案内通知には
  意図的に適用していない(design 4節「残課題」参照)ため、その要否の検討、または同種の
  配信順序入れ替わりガードが必要なパターンがaircon-pasha・kura-pasha・
  line-reservation-aiにも存在するかの横断確認、あるいは他venture・アイデア領域の前進。
- フェーズ262(2026-09-27 21:00 UTC): フェーズ261が「次回候補」として残した2点のうち、
  `deletion_candidate.py`への配信順序入れ替わりガード適用の要否を検討し、実装コストが
  小さく既存パターン(hasattr判定によるオプトイン・後方互換)をそのまま踏襲できることから
  実装した。`ProfileDeletionCandidateStoreProtocol`に
  `get_deletion_candidate_state_event_time()`/`set_deletion_candidate_state_event_time()`
  を追加し、`mark_deletion_candidate_on_subscription_deleted()`/
  `clear_deletion_candidate_on_subscription_reactivated()`が、より新しい反映済み
  イベントより古いイベントの適用をスキップするようにした
  (`clear_deletion_candidate_on_subscription_reactivated()`は`event_time`引数を新設、
  省略時は従来通り無条件クリアの後方互換を維持)。詳細は
  deletion-candidate-stale-event-guard-design.md参照。テスト4件追加(ケースA・ケースBの
  再現、正常順序の回帰確認、event_time省略時の後方互換確認)、venture全体670件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前666件+新規4件)・
  schema検証21件(`python3 schema/validate_test_cases.py`、変更なし)いずれもパスを
  確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。もう1点の「次回候補」
  (同種ガードがaircon-pasha・kura-pasha・line-reservation-aiにも必要なパターンが
  存在するかの横断確認)は、各venture独立のコピーであり共有モジュールではないため
  影響範囲の精査が必要と判断し、次回以降に持ち越す。次回候補: 上記の他venture横断確認、
  または他venture・アイデア領域の前進。
- 最終更新: 2026-09-27 21:00 UTC(フェーズ262: `deletion_candidate.py`にもStripe Webhook
  配信順序入れ替わりガードを追加。ケースA・ケースBいずれも誤反映しないことを確認。
  テスト4件追加、venture全体670件・schema検証21件いずれもパス)
- フェーズ263(2026-09-28 05:00 UTC定例更新): フェーズ262が「次回候補」として残していた
  aircon-pasha・kura-pasha・line-reservation-aiへの横断確認を実施した。確認の結果、
  3venture全てがcourse-set-pashaフェーズ261・262とは独立に、各自の状態表現に合わせた
  同種のStripe Webhook配信順序入れ替わりガードを既に実装済みであること(aircon-pasha
  フェーズ280、kura-pashaフェーズ194、line-reservation-aiフェーズ続き282〜285)を確認した。
  横断確認の過程で、kura-pasha・line-reservation-aiの両venture共に、staleと判定した
  場合は状態更新だけでなく付随する通知・関連フィールドの変更もまとめてスキップする
  「stale全体スキップ」方針を採用している一方、course-set-pashaのフェーズ261・262時点の
  実装は`subscription_canceled_at`の設定・消去のみをガード対象とし、解約確定案内通知
  (`push_client`経由)と決済失敗3フィールドクリア(`payment_failure_cleared_on_deletion_
  user_ids`)はdeleted判定がstaleであっても従来通り無条件に実行される非対称な状態
  だったことに気づいた(subscription-event-out-of-order-guard-design.md 4節が「実運用上
  稀・実害軽微」として意図的に対象外としていた箇所)。既に2venture共がより安全な方針を
  採用済みであることから、course-set-pashaもこれに合わせて統一した。`stripe_webhook.py`
  の`customer.subscription.deleted`分岐で、stale判定を決済失敗フィールドクリア・
  `subscription_canceled_at`設定・解約確定案内通知の3箇所共通の変数として先頭でまとめて
  評価するよう変更し、stale時はいずれの副作用もスキップするようにした
  (`usage_counter`未指定時は従来通り無条件適用する後方互換を維持)。詳細は
  subscription-event-out-of-order-guard-design.md 6節参照。テスト2件追加
  (`test_stale_subscription_deleted_sends_no_cancellation_notice`・
  `test_stale_subscription_deleted_does_not_clear_payment_failure_state`)、venture全体
  `python3 -m unittest discover -s prototype -p "test_*.py"`672件(670→672)・schema検証
  21件(`python3 schema/validate_test_cases.py`、変更なし)いずれもパスを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: 他venture・アイデア領域の前進。
- 最終更新: 2026-09-28 05:00 UTC(フェーズ263: aircon-pasha・kura-pasha・
  line-reservation-aiへの横断確認を完了(3venture共に対応済みと確認)。course-set-pashaの
  解約確定案内通知・決済失敗フィールドクリアもstale全体スキップ方針へ統一。テスト2件追加、
  venture全体672件・schema検証21件いずれもパス)
- フェーズ264(2026-09-28 08:00 UTC定例更新): aircon-pashaフェーズ281(payment-failure-
  event-order-guard-design.md)の「スコープ外」節の棚卸しで、kura-pasha・
  line-reservation-aiは同種ガード対応済みと言及される一方、course-set-pasha自身が
  `invoice.payment_failed`/`invoice.payment_succeeded`(dunning側)の配信順序入れ替わり
  ガードを未対応のまま残していたことが判明したため、フェーズ263と同じ「専用フィールドの
  新旧比較」パターンを横展開した。`UsageCounterProtocol`/`PaymentFailureUsageCounter
  Protocol`に`get/set_payment_failure_state_event_time()`を追加(`subscription_state_
  event_time`とは独立した別系列の基準線)、`stripe_webhook.py`に`_is_stale_payment_
  failure_event()`/`_record_payment_failure_event_time()`を新設し、`invoice.payment_
  failed`(ケースB: 決済失敗確定後の遅延成功復旧を誤って上書きしない)・`invoice.payment_
  succeeded`(ケースA: 決済失敗直後の遅延失敗通知が既に決済済みの状態を誤ってdunning化
  しない、従来`event.created`を読んでいなかったため新規に算出)の両分岐にstale全体
  スキップのガードを配線した。詳細はpayment-failure-event-order-guard-design.md参照。
  テスト5件追加(`PaymentFailureEventOrderGuardTest`)、venture全体`python3 -m unittest
  discover -s prototype -p "test_*.py"`677件(672→677)・schema検証21件(`python3
  schema/validate_test_cases.py`)いずれもパスを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: 他venture・アイデア領域の前進。
- 最終更新: 2026-09-28 08:00 UTC(フェーズ264: `invoice.payment_failed`/`invoice.
  payment_succeeded`〈dunning側〉にStripe Webhook配信順序入れ替わりガードを追加。
  `payment_failure_state_event_time`新設、両イベント種別にstale全体スキップ方針で配線。
  テスト5件追加、venture全体677件・schema検証21件いずれもパス)
- フェーズ265(2026-09-28 13:00 UTC定例更新): line-reservation-aiフェーズ続き285
  (checkout-session-completed-event-order-guard-design.md)が、その元となった
  course-set-pasha自身の`stripe_webhook.handle_checkout_session_completed()`と
  同じ考え方として横展開した`checkout.session.completed`のStripe Webhook配信順序
  入れ替わりガードが、course-set-pasha自身には未反映のまま残っていたことが判明したため
  是正した。`UserProfileStoreProtocol`(application_form_submission_flow.py)に
  `get/set_checkout_session_completed_event_time()`を追加、`handle_checkout_session_
  completed()`に`event_time`引数を追加し記録済み時刻以下の場合はstripe_customer_id・
  planいずれの書き込みもスキップする「丸ごとスキップ」方針で配線した(upgraded_at書き込みは
  stale時もそのまま行う、既存値があれば上書きしない設計のため実害なし)。
  `receive_stripe_webhook()`の`checkout.session.completed`分岐で`event.created`から
  event_timeを算出し渡す配線も追加した。詳細はcheckout-session-completed-event-order-
  guard-design.md参照。テスト5件追加(`HandleCheckoutSessionCompletedEventOrderGuardTest`)、
  venture全体`python3 -m unittest discover -s prototype -p "test_*.py"`682件
  (677→682)・schema検証21件(`python3 schema/validate_test_cases.py`、変更なし)いずれも
  パスを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: 他venture・
  アイデア領域の前進。
- 最終更新: 2026-09-28 13:00 UTC(フェーズ265: `handle_checkout_session_completed()`
  〈checkout.session.completed〉にStripe Webhook配信順序入れ替わりガードを追加。
  `checkout_session_completed_event_time`新設、stale全体スキップ方針で配線。
  テスト5件追加、venture全体682件・schema検証21件いずれもパス)
- フェーズ266(2026-09-28 20:00 UTC定例更新): フェーズ265の「次回候補」(他venture・
  アイデア領域の前進)を受け、launch-readiness-checklist.md(本フェーズで新規作成、
  kura-pasha・aircon-pasha・line-reservation-aiの同形式チェックリストに倣い承認待ち
  事項5件を依存順に集約)とpending-approval.mdの記載齟齬を棚卸しした結果、承認待ち
  事項1点目「LINE公式アカウント開設」自体が、2026-08-18 20:00 UTC記載の申込フォーム
  案件の中で前提として言及されるにとどまり、独立した承認依頼としてpending-approval.md
  に一度も記録されていなかった記載漏れを発見した。さらに、aircon-pashaフェーズ278
  (2026-09-27 10:00 UTC記載)が「course-set-pashaは2026-09-11 04:00 UTC記載分で
  既に同種の承認依頼を個別に記録済み」としていた参照が誤りで、当該日時のエントリは
  実際にはkura-pashaの顧客ヒアリング案件であったことも判明した(kura-pasha・
  aircon-pashaそれぞれ自身の2026-09-15 03:00 UTC・2026-09-27 10:00 UTC記載分自体は
  正しく、誤りは参照先の取り違えのみ)。pending-approval.mdに本venture向け
  LINE公式アカウント開設の独立エントリ(2026-09-28 20:00 UTC付)を新規に追記し、
  launch-readiness-checklist.mdの該当項目にも反映した。コード変更は無く、venture全体
  682件・schema検証21件いずれも変更なしでパスを確認した(棚卸しのみのため未実行、
  前回フェーズ265時点の結果を維持)。承認が必要なアクション自体は本フェーズの主題
  (LINE公式アカウント開設の記載漏れ是正)としてpending-approval.mdへ追記済み。
  次回候補: 上記チェックリスト1〜5のいずれかがオーナーから承認された場合はその着手を
  最優先とし、それまでは他venture・アイデア領域の前進を行う。
- 最終更新: 2026-09-28 20:00 UTC(フェーズ266: launch-readiness-checklist.mdを新規
  作成し承認待ち事項5件を集約する過程で、LINE公式アカウント開設の承認依頼自体が
  pending-approval.mdに未記録だった記載漏れ、およびaircon-pashaフェーズ278の参照
  誤りを発見・是正。pending-approval.mdに新規エントリを追記。コード変更なし)
- フェーズ267(2026-09-28 21:00 UTC台定例更新): kura-pashaフェーズ198
  (subscription-updated-event-order-guard-design.md)が発見した「`customer.
  subscription.updated`だけがevent_timeベースの配信順序入れ替わりガードを持たない」
  ギャップの横断確認を、次回候補どおりcourse-set-pasha自身について行ったところ、
  同じギャップが残っていることを確認したため是正した。`dispatch_stripe_event()`の
  `customer.subscription.updated`分岐(プラン更新・解約予約受理/取り消し通知・
  reactivated状態クリア)に、`PaymentFailureUsageCounterProtocol`へ新設した
  `get/set_subscription_updated_event_time()`を基準線とする「丸ごとスキップ」方針の
  ガードを追加した(`customer.subscription.deleted`/`created`用の既存
  `subscription_state_event_time`とは独立した専用フィールド)。詳細は
  subscription-updated-event-order-guard-design.md参照。テスト3件追加
  (`DispatchStripeEventTest`)、venture全体`python3 -m unittest discover -s
  prototype -p "test_*.py"`(685件、682→685)・schema検証`python3 schema/
  validate_test_cases.py`(21件、変更なし)いずれもパスを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: aircon-pasha・line-reservation-aiの
  `customer.subscription.updated`相当ハンドラに同種のガード欠落が残っていないかの
  横断確認、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-28 21:00 UTC(フェーズ267: `customer.subscription.updated`の
  プラン更新・解約予約通知・reactivated状態クリアにStripe Webhook配信順序入れ替わり
  ガードを追加。`subscription_updated_event_time`新設、stale時は丸ごとスキップする
  方針で配線。テスト3件追加、venture全体685件・schema検証21件いずれもパス)
- フェーズ268(2026-09-29 11:00 UTC定例更新): launch-readiness-checklist.mdと
  pending-approval.mdの記載齟齬の定期棚卸しを実施した。承認待ち事項1〜5の日時を
  pending-approval.md記載の各エントリと突き合わせたところ、5件とも1対1で対応しており
  記載漏れ・日時不一致は見つからなかった。あわせて、チェックリストの「現状」節が
  フェーズ267で追加した`customer.subscription.updated`分岐のStripe Webhook配信順序
  ガードを反映しておらず、フェーズ263〜265の既存ガードの説明のみで止まっていた記載
  漏れを発見・是正した(コード変更は不要)。回帰確認として`python3 -m unittest
  discover -s prototype -p "test_*.py"`(690件)・`python3 schema/validate_test_cases.py`
  (21件)を再実行し、いずれもパスすることを確認した(690件のうち685→690の増分は
  フェーズ267以降の別フェーズ〈第三者氏名漏えい防止チェックの実装〉によるものであり、
  本フェーズ自体にコード変更は伴わない)。承認が必要なアクション(支払い・アカウント
  作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: 上記1〜5のいずれかがオーナーから承認された場合はその着手を最優先とし、
  それまでは他venture・アイデア領域の前進を行う。
- 最終更新: 2026-09-29 11:00 UTC(フェーズ268: launch-readiness-checklist.mdと
  pending-approval.mdの記載齟齬を棚卸しし、齟齬なしを確認。チェックリスト「現状」節の
  フェーズ267反映漏れを是正。コード変更なし、テスト690件・schema検証21件いずれもパス)
- フェーズ269(2026-10-02 04:00 UTC定例更新): 2026-10-02 01:00 UTC(前回定例更新)に
  aircon-pasha・line-reservation-ai対比で欠けていたLP実装ドラフト(landing-page/
  index.html)を新規作成し、launch-readiness-checklist.md・landing-page-wireframe.mdの
  「未確定・今後の課題」節には実装状況を反映済みだったが、本README(フェーズログ)への
  記録自体が漏れていたことを今回発見・是正した。index.htmlの内容(landing-page-wireframe.
  md・landing-page-copy-draft.mdのHTML/CSS実装、ローカル静的ファイルのみでドメイン取得・
  ホスティング・公開は未着手、CTAボタンはhref="#"の非活性プレースホルダー)自体に変更は
  無く、ドキュメント記載の棚卸し・是正のみ。回帰確認として`python3 -m unittest discover
  -s prototype -p "test_*.py"`(690件)・`python3 schema/validate_test_cases.py`(21件)を
  再実行し、いずれもパスすることを確認した(件数に変更なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: launch-readiness-checklist.md記載の承認待ち事項1〜5のいずれかが
  オーナーから承認された場合はその着手を最優先とし、それまでは他venture・アイデア領域の
  前進、またはビフォーアフター画像等のLP素材そのものの制作(ツール未決定、他venture共通の
  課題)を行う。
- 最終更新: 2026-10-02 04:00 UTC(フェーズ269: 2026-10-02 01:00 UTC作成のLP実装ドラフト
  〈landing-page/index.html〉がREADMEフェーズログに未記録だった漏れを発見・是正。
  index.html自体への変更なし、テスト690件・schema検証21件いずれもパス)
- フェーズ270(2026-10-02 06:00 UTC定例更新): aircon-pashaフェーズ290(ヒーローの
  ビフォーアフターをテキストプレースホルダーからCSSのみのモックアップへ差し替え)の
  横展開検討として、本ventureのヒーロー画像プレースホルダー(Instagram投稿プレビュー内の
  壁面写真枠)もCSSのみのモックアップに差し替えた。ただしlanding-page-wireframe.mdの
  設計方針(aircon-pashaの「メモ→完了報告文のビフォーアフター」とは画像コンセプトを
  分け、「投稿として公開される最終形」のみを見せる)との整合を確認したうえで、
  aircon-pasha同様の入力メモカードは追加せず、テープ色(赤〜黄)をイメージした円形
  ホールドのCSSモックアップのみを追加する設計とした(before/afterを機械的に複製すると
  既存の差別化方針と矛盾するため)。landing-page-wireframe.mdに経緯と不採用理由を
  追記し、Playwright(chromium)でレンダリング結果を確認した。新規の外部依存・
  アカウント作成は発生していない。コード(prototype/)の変更はないため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(690件)・
  `python3 schema/validate_test_cases.py`(21件)を再実行し、いずれもパスすることを
  確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補: 同様のCSSのみの
  ヒーロー画像モックアップをkura-pasha・line-reservation-aiへ横展開できるか検討する
  (いずれも既にLP実装ドラフトは存在するため、各venture固有の差別化方針との整合を
  個別に確認したうえで着手する)。
- フェーズ271(2026-10-02 13:00 UTC定例更新): kura-pashaフェーズ204(2026-10-02 12:00 UTC)が
  発見・是正した「legal-notices-draft.mdに決済代行サービス選定が未着手との記載が残っている」
  記載漏れについて、「次回候補」で指示された横展開確認を本ventureでも実施した。本venture
  にも同種の記載漏れが実在することを確認し(「前提・未確定事項」節・支払方法欄・1節の
  加盟店契約に関する注記・「次のステップ候補」の計4箇所)、月額サブスク課金の決済代行
  サービスは実際にはcheckout-initiation-flow-design.md(フェーズ98)・
  `prototype/checkout_session.py`・`prototype/stripe_webhook.py`の通りStripeに確定済みで
  あり、未着手なのは実Stripeアカウントの開設(2026-08-23 09:00 UTC記載でpending-approval.md
  に承認待ちとして記録済み)のみである旨に是正した。コード(prototype/)の変更はないため
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(690件)・
  `python3 schema/validate_test_cases.py`(21件)を再実行し、いずれもパスすることを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: aircon-pasha・line-reservation-aiにも同種の
  横展開確認を行う(本フェーズと同時に実施済み)。
- 最終更新: 2026-10-02 13:00 UTC(フェーズ271: legal-notices-draft.mdの決済代行サービス
  選定に関する記載漏れ〈実際はStripeに確定済み〉をkura-pashaフェーズ204の指摘を受けて
  是正。コード変更なし、テスト690件・schema検証21件いずれもパス)
- フェーズ272(2026-10-02 19:00 UTC定例更新): launch-readiness-checklist.mdと
  pending-approval.mdの定期棚卸し(承認待ち事項1〜5の日時・内容を再突き合わせ)を実施し、
  記載漏れ・齟齬がないことを確認した。その過程でlanding-page-wireframe.mdを読み直した
  ところ、フェーズ270(2026-10-02 06:00 UTC、ヒーロー画像のCSSモックアップ化)の内容が
  追記された後も、ファイル末尾の「最終更新」表記がフェーズ269時点の「2026-10-02 01:00 UTC」
  のまま更新されていなかった記載漏れを発見した。aircon-pasha・line-reservation-aiの
  同ファイルは横展開時に「最終更新」を都度更新できていたが、本ventureのみ更新が漏れていた
  ため、「2026-10-02 06:00 UTC」に是正した。なお、同種の調査でkura-pashaの
  landing-page-wireframe.mdにも「最終更新: 2026-09-11 20:00 UTC」のまま2026-10-02時点の
  CSSタブ化(フェーズ203)が未反映の同種の記載漏れが残っていることを確認したが、本フェーズは
  本venture分の是正に限定し、kura-pasha側の是正はkura-pasha自身の次回定例更新に申し送る。
  コード(prototype/)の変更はないため回帰確認として`python3 -m unittest discover
  -s prototype -p "test_*.py"`(690件)・`python3 schema/validate_test_cases.py`
  (21件)を再実行し、いずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: 承認待ち事項1〜5のいずれかがオーナーから承認された場合はその着手を
  最優先とし、それまでは他venture・アイデア領域の前進、またはkura-pashaのlanding-page-
  wireframe.md「最終更新」記載漏れの是正(申し送り分)を行う。
- 最終更新: 2026-10-02 19:00 UTC(フェーズ272: launch-readiness-checklist.mdと
  pending-approval.mdの定期棚卸しで齟齬なしを確認。landing-page-wireframe.mdの
  「最終更新」表記がフェーズ270の内容追記後も未更新だった記載漏れを発見・是正。
  コード変更なし、テスト690件・schema検証21件いずれもパス)
- フェーズ273(2026-10-07 10:00 UTC定例更新): aircon-pashaフェーズ291(2026-10-02 07:00 UTC)が
  発見・是正した「landing-page-copy-draft.mdのFAQ追加分がテキストワイヤーフレーム・
  LP実装ドラフトに反映漏れ」という同種の記載漏れが本ventureにも残っていないか確認した
  ところ、`landing-page/index.html`自体にはFAQ5問(フェーズ84・86で追加された4問目
  「LINEブロックと解約の別手続き」・フェーズ205で追加された5問目「複数店舗の契約単位」を
  含む)が`<details>`要素として既に実装済みだったが、landing-page-wireframe.mdの画面構成図
  (テキストワイヤーフレーム)は最初の3問のみを反映した古い状態のまま残っていた記載漏れを
  発見した。landing-page-copy-draft.md本文の既存の文言をそのまま転記する形で残り2問を
  ワイヤーフレームに追記して是正し(新規の文言作成・料金プラン等の設計変更は行っていない)、
  同ファイルの「最終更新」表記も2026-10-07 10:00 UTCに更新した。
  コード(prototype/)の変更はないため回帰確認として`python3 -m unittest discover
  -s prototype -p "test_*.py"`(690件)・`python3 schema/validate_test_cases.py`
  (21件)を再実行し、いずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: 承認待ち事項1〜5のいずれかがオーナーから承認された場合はその着手を
  最優先とし、それまでは他venture・アイデア領域の前進、またはkura-pasha・
  line-reservation-aiのテキストワイヤーフレームにも同種のFAQ反映漏れが残っていないか
  横展開確認を行う。
- 最終更新: 2026-10-07 10:00 UTC(フェーズ273: landing-page-wireframe.mdのFAQ節が
  copy-draft.md追加分〈4・5問目〉を反映していなかった記載漏れを発見・是正
  〈index.html自体は実装済みだった〉。コード変更なし、テスト690件・schema検証21件
  いずれもパス)
- フェーズ274(2026-10-07 16:00 UTC定例更新): aircon-pashaフェーズ294(2026-10-07
  11:00 UTC)がkura-pasha・line-reservation-aiの先行設計を横展開して作成した
  `firestore-provider-adapter-design.md`(`LinkingCodeStoreProtocol`の実Firestore
  接続アダプタ設計)について、本venture自身(line-user-id-linking-design.mdの連携
  コード方式の発案元)には同名ドキュメントがまだ存在していなかった記載漏れを発見した。
  本venture自身の`LinkingCodeStoreProtocol`(`user_id_linking.py`41〜55行目、
  `save(code, user_id, issued_at)`でuser_idを文字列のまま直接受け取るシンプルな
  シグネチャ)に合わせて`firestore-provider-adapter-design.md`を新規作成し、
  `FirestorePendingLinkStore`具象クラスの設計(`pending_links/{code}`の
  読み書き、`get()`は取得失敗・フィールド欠損時いずれも「未発見」に倒す方針、
  `items()`は`purge_expired_links()`用の全件`stream()`)を詰めた。コード変更・
  外部アカウント作成のいずれも行っていない。回帰確認として`python3 -m unittest
  discover -s prototype -p "test_*.py"`(690件)・`python3 schema/
  validate_test_cases.py`(21件)を再実行し、いずれもパスすること(件数に変更なし)を
  確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: 本venture自身の
  `UserProfileStoreProtocol`(application_form_submission_flow.py・
  checkout_session.py・portal_session.py等に個別定義され1モジュールに閉じていない)の
  実Firestore接続アダプタ設計、または承認待ち事項1〜5がオーナーから承認された場合は
  その着手を最優先とする。
- 最終更新: 2026-10-07 16:00 UTC(フェーズ274: aircon-pasha・kura-pasha・
  line-reservation-aiには存在していた`firestore-provider-adapter-design.md`
  〈LinkingCodeStoreProtocolの実Firestore接続アダプタ設計〉が、発案元である本venture
  自身には未作成だった記載漏れを発見・新規作成。コード変更なし、テスト690件・
  schema検証21件いずれもパス)

- フェーズ275(2026-10-08 02:00 UTC定例更新): フェーズ274の次回候補だった
  `UserProfileStoreProtocol`(application_form_submission_flow.py 27〜135行目、
  14メソッド)の実Firestore接続アダプタ設計に、aircon-pashaフェーズ294・
  kura-pashaフェーズ209と同じ「最小の関連グループから着手する」方針で着手した。
  本venture自身は`UserProfile`データクラスを持たずフィールドごとに個別の
  `set_*`/`get_*`が定義されている設計のため、aircon-pashaのような基盤3メソッド
  (save/get/exists)ではなく、申込フォーム提出フロー(発案元)が直接書き込む
  `gym_area_pairs`・`email`の2フィールドグループから着手し、
  firestore-provider-adapter-design.md 5節に`FirestoreUserProfileStore`
  (gym_area_pairs・emailの2フィールドのみ)を追加した。両`set_*`メソッドは
  `user_profile/{user_id}`ドキュメントを他のフィールドグループ(stripe_customer_id・
  is_following等)と共有するため`merge=True`の部分更新とした。残りのグループ
  (Stripe顧客IDグループ・is_following+all_user_ids・
  blocked_but_billing_owner_notified_at系3メソッド・plan・
  checkout_session_completed_event_time)は次回候補として6節に残した。コード変更なし、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (690件)・`python3 schema/validate_test_cases.py`(21件)を再実行し、いずれも
  パスすること(件数に変更なし)を確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: 残りのUserProfileStoreProtocolフィールドグループ、特にStripe
  顧客IDグループ(aircon-pashaフェーズ294の逆引き専用コレクション方式を横展開)への
  着手、または承認待ち事項1〜5がオーナーから承認された場合はその着手を最優先とする。
- フェーズ276(2026-10-08 07:00 UTC定例更新): フェーズ275の次回候補だったStripe顧客ID
  グループ(`set_stripe_customer_id`/`get_stripe_customer_id`/
  `get_user_id_by_stripe_customer_id`)の実Firestore接続アダプタ設計に着手し、
  aircon-pashaフェーズ294の5節(逆引き専用コレクション`stripe_customer_index`への
  `WriteBatch`同時書き込み方式)を横展開してfirestore-provider-adapter-design.md 6節に
  追加した。設計の過程で、line-reservation-aiフェーズ続き301が行ったのと同種の契約整合性
  チェック(InMemory実装が旧`stripe_customer_id`からの付け替え時に旧逆引きインデックスを
  削除しているかどうか)を実施し、本venture自身の`InMemoryUserProfileStore.
  set_stripe_customer_id`(application_form_submission_flow.py 178〜180行目)は
  line-reservation-aiとは異なり旧エントリを削除しておらず、aircon-pashaの元の設計
  (5.3節、旧インデックス削除を次回候補とした簡潔版)と契約が一致していることを確認した。
  そのためFirestoreアダプタ設計もaircon-pashaの元設計をそのまま横展開し、旧インデックス
  削除は引き続き次回候補として残した。あわせて、本venture自身は`UserProfile`データクラスを
  持たないため`get_stripe_customer_id`は5節の`get_email`と同様に`user_profile/{user_id}`の
  個別フィールドを直接読む実装とした(aircon-pashaが`UserProfile`全体を取得してから
  `.stripe_customer_id`を参照するのとは異なる)。コード変更なし、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(690件)・`python3
  schema/validate_test_cases.py`(21件)を再実行し、いずれもパスすること(件数に変更なし)を
  確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生
  していないためpending-approval.mdへの追記なし。次回候補: 残りのUserProfileStoreProtocol
  フィールドグループ(`is_following`+`all_user_ids`・
  `blocked_but_billing_owner_notified_at`系3メソッド・`plan`・
  `checkout_session_completed_event_time`)、または承認待ち事項1〜5がオーナーから
  承認された場合はその着手を最優先とする。
- 最終更新: 2026-10-08 07:00 UTC(フェーズ276: UserProfileStoreProtocolのStripe顧客ID
  グループの実Firestore接続アダプタ設計をfirestore-provider-adapter-design.md 6節に追加。
  契約整合性チェックの結果、本ventureのInMemory実装はaircon-pashaの元設計(旧インデックス
  削除なし)と一致することを確認。コード変更なし、テスト690件・schema検証21件いずれもパス)

- フェーズ277(2026-10-08 12:00 UTC定例更新): フェーズ276の次回候補だった`is_following`+
  `all_user_ids`グループの実Firestore接続アダプタ設計に着手し、firestore-provider-
  adapter-design.md 7節に追加した。`set_is_following`/`get_is_following`は5節・6節と同じ
  `merge=True`の単一フィールド部分更新で実装できたが、`all_user_ids()`は
  `InMemoryUserProfileStore.all_user_ids()`(application_form_submission_flow.py
  196〜205行目)が5つの辞書の和集合を返す設計であるのに対し、Firestoreでは`user_profile`
  コレクション全体の`stream()`でドキュメントIDを列挙するだけで同じ集合が得られることに着目し、
  設計を単純化した。この単純化が安全であることを、和集合から意図的に除外されている
  `blocked_but_billing_owner_notified_at`・`checkout_session_completed_event_time`の2
  フィールドの書き込み順序を`stripe_webhook.py`・`blocked_but_billing_owner_notification.py`
  の呼び出し元コードを辿って確認し、いずれも必ず基盤フィールド(stripe_customer_id等)より
  後に書き込まれるため和集合との乖離が生じないことを7.3節に記録した。コード変更なし、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(690件)・
  `python3 schema/validate_test_cases.py`(21件)を再実行し、いずれもパスすること
  (件数に変更なし)を確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補: 残りの
  UserProfileStoreProtocolフィールドグループ(`blocked_but_billing_owner_notified_at`系3
  メソッド・`plan`・`checkout_session_completed_event_time`)、または承認待ち事項1〜5が
  オーナーから承認された場合はその着手を最優先とする。
- フェーズ278(2026-10-09 03:00 UTC定例更新): フェーズ277の次回候補だった
  `blocked_but_billing_owner_notified_at`グループ(`set_*`/`get_*`/`clear_*`の3メソッド)の
  実Firestore接続アダプタ設計に着手し、firestore-provider-adapter-design.md 9節に追加した。
  本フィールドはInMemory実装では専用の`clear_*`(`dict.pop`)でキーを削除するが、Firestore側は
  sister venture aircon-pasha(11節)と同じく`merge=True`の`set({"...": None})`で`null`書き込みに
  よるクリアを表現する設計とした。`get_*`が`null`も未設定もいずれも`None`として返す限り、
  InMemory版の`clear_*`(pop)と観測可能な挙動が一致することを9.3節で確認した。コード変更なし、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(690件)・
  `python3 schema/validate_test_cases.py`(21件)を再実行し、いずれもパスすること(件数に
  変更なし)を確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: 残りのグループ(`plan`・
  `checkout_session_completed_event_time`)、または承認待ち事項1〜5がオーナーから承認された
  場合はその着手を最優先とする。
- フェーズ279(2026-10-09 08:00 UTC定例更新): フェーズ278の次回候補だった`plan`グループ
  (`set_plan`/`get_plan`の2メソッド)の実Firestore接続アダプタ設計に着手し、
  firestore-provider-adapter-design.md 11節に追加した。5節・6節・7節・9節と同じ
  `merge=True`の単純な部分更新・単純読み取りで実装できたが、`get_plan`が例外時に返す`None`の
  安全性の根拠は9節(「未通知」として再通知される)とは異なり、呼び出し元
  `cloud_function_webhook.py`1478〜1489行目が`None`時に従来の一律`plan`引数へ
  フォールバックする設計であるためと確認した。コード変更なし、テスト690件・schema検証21件
  いずれもパス(件数に変更なし)。承認が必要なアクションは今回発生していないため
  pending-approval.mdへの追記なし。次回候補: 残り1グループ(`checkout_session_completed_
  event_time`)。
  ※本エントリは2026-10-09 14:00 UTC(フェーズ280)着手時点で、当時README進捗ログへの反映が
  漏れていたことを発見したため遡って記録した(設計ファイル自体はfirestore-provider-
  adapter-design.md 11節に当時から正しく存在する)。
- 最終更新: 2026-10-09 08:00 UTC(フェーズ279: UserProfileStoreProtocolのplanグループ
  〈set_plan/get_plan〉の実Firestore接続アダプタ設計をfirestore-provider-adapter-design.md
  11節に追加。コード変更なし、テスト690件・schema検証21件いずれもパス)

- フェーズ280(2026-10-09 14:00 UTC定例更新): 着手にあたりフェーズ279のREADME記載漏れを
  発見・是正した上で、その次回候補だった残り1グループ`checkout_session_completed_event_time`
  (`set_*`/`get_*`の2メソッド)の実Firestore接続アダプタ設計に着手し、
  firestore-provider-adapter-design.md 13節に追加した。これで`UserProfileStoreProtocol`の
  全7グループの実Firestore接続アダプタ設計が完了した。本フィールドは
  `stripe_webhook.handle_checkout_session_completed()`の配信順序ガードの基準線としてのみ
  使われ、`get_*`が接続エラーで`None`を返すとガード自体が「記録済み時刻未設定」と同じ
  無条件適用に倒れる点が9節・11節(処理を止めない方向の安全性)とは逆方向(ガードを素通り
  させる方向)の安全性であることを13.3節で検討し、既存docstringが元々許容する「記録済み
  時刻が未設定の場合は無条件適用」という挙動の範囲内に収まることを確認した。また
  `DatetimeWithNanoseconds`(Firestore読み取り値)とtz-aware `datetime`
  (`event_time`、Stripe `event.created`由来)がいずれもtz-aware同士の比較として問題なく
  成立することも確認した。コード変更なし、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(690件)・`python3 schema/validate_test_cases.py`(21件)を
  再実行し、いずれもパスすること(件数に変更なし)を確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項1〜5がオーナーから承認された場合はその着手を最優先、
  (2)本designでは未対象の他Protocol(`GymAreaConfigStoreProtocol`等)の実Firestore接続
  アダプタ設計、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-09 14:00 UTC(フェーズ280: UserProfileStoreProtocolの
  checkout_session_completed_event_timeグループ〈2メソッド〉の実Firestore接続アダプタ設計を
  firestore-provider-adapter-design.md 13節に追加し、全7グループの設計が完了。着手時に
  フェーズ279のREADME記載漏れを発見・是正。コード変更なし、テスト690件・schema検証21件
  いずれもパス)

- フェーズ281(2026-10-09 18:00 UTC定例更新): フェーズ280の次回候補を受け、
  `UserProfileStoreProtocol`とは別クラスの`GymAreaConfigStoreProtocol`
  (`cloud_function_webhook.py`、読み取り専用`is_configured(user_id) -> bool`の1メソッド)の
  実Firestore接続アダプタ設計に着手し、firestore-provider-adapter-design.md 15節に追加した。
  `is_configured()`は5節で設計済みの`get_gym_area_pairs()`の非空判定に委譲するだけで実装でき、
  `InMemoryUserProfileStore.is_configured()`(application_form_submission_flow.py
  175〜176行目)と同じ構成であることを確認した。これにより`FirestoreUserProfileStore`が
  `UserProfileStoreProtocol`と`GymAreaConfigStoreProtocol`の両方を1クラス・1ドキュメント
  アクセスで満たすという、application-form-submission-flow-design.md 4節が見越していた構成が
  成立することを確認し、同ドキュメント残課題の「最終確認」を解消した。これで本venture
  (course-set-pasha)で把握している全Protocolの実Firestore接続アダプタ設計が完了した。
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (690件)・`python3 schema/validate_test_cases.py`(21件)を再実行し、いずれもパスすること
  (件数に変更なし)を確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち
  事項がオーナーから承認された場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-10-09 18:00 UTC(フェーズ281: GymAreaConfigStoreProtocolの
  実Firestore接続アダプタ設計をfirestore-provider-adapter-design.md 15節に追加し、
  本venture内の全Protocolの設計が完了。コード変更なし、テスト690件・schema検証21件
  いずれもパス)
- フェーズ282(2026-10-10 01:00 UTC定例更新): フェーズ281で全Protocol設計が完了したため、
  次回候補(2)「他venture・アイデア領域の前進」として、フェーズ218の次回候補に残っていた
  「本FAQへの導線実装(オンボーディング完了メッセージへのリンク等)は未着手」を解消した。
  `prototype/cloud_function_webhook.py`の`FIRST_GENERATION_NOTICE_BODY`(契約者が最初の
  投稿文生成時に受け取る確認案内。本ventureにはLINEの「友だち追加」直後の専用ウェルカム
  メッセージが無く、この初回生成時確認案内が実質的な最初の案内メッセージであるため、
  オンボーディング完了メッセージの役割を担っている)の末尾に「料金プランや解約方法などよくある
  ご質問は、トークルームで「FAQ」と送信するとご確認いただけます」という一文を追加し、
  owner_faq_router.pyの`_MENU_TRIGGER_KEYWORD`("FAQ")と文言を一致させた。詳細は
  first-generation-notice-implementation-design.md「残課題」節に追記した。既存テストは
  いずれも`assertIn`/`assertNotIn`による部分一致判定のため変更不要だった。回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(690件)・`python3
  schema/validate_test_cases.py`(21件)を再実行し、いずれもパスすること(件数に変更なし)を
  確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生して
  いないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認
  された場合はその着手を最優先、(2)aircon-pasha・kura-pasha・line-reservation-aiの同等の
  初回案内メッセージにも同種のFAQ導線が未整備であれば横展開を検討、(3)他venture・アイデア
  領域の前進。
- フェーズ283(2026-10-10 06:00 UTC定例更新): フェーズ282の次回候補(3)を受け、
  aircon-pashaがフェーズ303で発見・是正した`ProfileDeletionCandidateStoreProtocol`の
  「Protocol宣言漏れ」(kura-pashaフェーズ217で発見された同種パターン)が、本venture
  (course-set-pasha)の`prototype/deletion_candidate.py`にも存在するかのcross-venture
  parity確認を実施した。`deletion-candidate-stale-event-guard-design.md`3節は
  「`ProfileDeletionCandidateStoreProtocol`に`get_deletion_candidate_state_event_time()`/
  `set_deletion_candidate_state_event_time()`を追加」すると明記していたにもかかわらず、
  実際の`ProfileDeletionCandidateStoreProtocol`クラス定義には`get_deletion_candidate_at`/
  `set_deletion_candidate_at`/`all_user_ids`の3メソッドしか宣言されておらず、
  `InMemoryProfileDeletionCandidateStore`が実装している上記2メソッドがProtocol宣言から
  漏れていたことを確認した(aircon-pashaの対応するProtocolには既に両メソッドが宣言済み)。
  `_is_stale_deletion_candidate_event()`/`_record_deletion_candidate_state_event_time()`
  は`getattr(store, "...", None)`による動的検出で両メソッドを呼んでいるため実行時の
  動作に影響はなかったが、Protocol宣言が実装意図(design 3節)を反映していない状態だった
  ため、`prototype/deletion_candidate.py`の`ProfileDeletionCandidateStoreProtocol`に
  両メソッドのシグネチャをaircon-pasha版と同一の文言で追加し是正した。コード変更あり
  (Protocol宣言の追加のみ、`InMemoryProfileDeletionCandidateStore`・各関数の実装は無変更)、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(690件、
  変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)を再実行し、
  いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)kura-pasha・
  line-reservation-aiの同種Protocol(存在する場合)にも同じ宣言漏れがないかの
  cross-venture parity確認、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-10 06:00 UTC(フェーズ283: aircon-pashaフェーズ303を受けた
  cross-venture parity確認により、`ProfileDeletionCandidateStoreProtocol`の
  `get_deletion_candidate_state_event_time`/`set_deletion_candidate_state_event_time`
  宣言漏れ〈design記載はあったが実装が反映されていなかった〉を発見・是正。
  テスト690件・schema検証21件いずれもパス)
- フェーズ284(2026-10-10 13:00 UTC定例更新): フェーズ283の次回候補(2)を受け、
  kura-pasha・line-reservation-aiに本venture(course-set-pasha)の
  `ProfileDeletionCandidateStoreProtocol`に相当するクラス・ファイルが存在するかを
  `find ventures/kura-pasha ventures/line-reservation-ai -iname "*deletion*"`および
  各venture `prototype/`配下の`class .*Protocol`一覧(kura-pasha 22件・
  line-reservation-ai 24件)で確認した。両venture共に`deletion_candidate`に
  相当するファイル・Protocolクラスが1件も存在せず、ユーザー/プロフィール単位の
  退会候補判定・削除フロー自体がまだ実装されていないことを確認した。したがって
  フェーズ283で発見した「design記載はあるがProtocol宣言に反映されていない」という
  種類の横展開是正は、対象の機能が存在しないため両venture共に不要と結論した
  (「存在する場合」の前提を満たさない)。コード変更なし、文書確認のみ。回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(690件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)を再実行し、いずれもパス
  することを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)kura-pasha・
  line-reservation-aiが将来的に退会候補判定・削除フロー自体を実装する際は、
  本venture・aircon-pashaのProtocol宣言(design記載との整合)を参考実装として
  踏襲するよう設計時に申し添える、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-10 13:00 UTC(フェーズ284: kura-pasha・line-reservation-aiには
  `ProfileDeletionCandidateStoreProtocol`相当の機能自体が存在しないことを確認し、
  フェーズ283の横展開是正候補は対象機能がないため不要と結論。テスト690件・
  schema検証21件いずれもパス)
- フェーズ285(2026-10-10 20:00 UTC定例更新): フェーズ282の次回候補(2)「aircon-pasha・
  kura-pasha・line-reservation-aiの同等の初回案内メッセージにも同種のFAQ導線が未整備で
  あれば横展開を検討」を受け、3venture全ての初回案内メッセージ(ウェルカムメッセージ/
  初回確認案内)を確認した。aircon-pashaは`cloud_function_webhook.py`の
  ウェルカムメッセージ本文に既に「ご利用方法や料金プラン変更・解約などのご質問は、
  トークルームで「FAQ」と送信すると」という一文が含まれており(同ファイル内コメントに
  よれば自身のフェーズ226で追記済み)、kura-pashaも同ファイルのウェルカムメッセージ本文に
  「ご利用方法などのご質問は、トークルームで「FAQ」と送信するといつでもご案内します。」
  という同種の一文が含まれており(同ファイル内コメントによれば自身のowner-faq-routing-
  design.md 6節是正で追記済み)、いずれも既に導線整備済みで追加対応不要であることを
  確認した。line-reservation-aiのみ、`cloud_function_process_event.py`の
  `FOLLOW_WELCOME_MESSAGE_BODY`に「FAQ」という単語自体の案内文言が含まれていなかったが、
  これは未整備ではなく意図した設計差異であることをコード確認で突き止めた。同ファイル
  388〜389行目のコメントが明記する通り、line-reservation-aiのフォロー時ウェルカム
  メッセージは「フォロー時点ではオーナー/顧客の判別ができないため、どちらが読んでも
  違和感のない共通の固定文言を送る」設計であり、同一アカウントをオーナーと顧客が
  共用する唯一のventureである(他3ventureはオーナー専用アカウントのため初回メッセージの
  読者が常にオーナーに確定する)。一方`owner_faq_router.py`の「FAQ」コマンドは
  `cloud_function_process_event.py` 875〜876行目で`user_id == self._owner_user_id`の
  場合のみ分岐する設計(owner-faq-routing-design.md準拠)であり、顧客が「FAQ」と送信しても
  このオーナー専用メニューには到達しない。したがって、オーナー・顧客共用のウェルカム
  メッセージでオーナー専用コマンドである「FAQ」を案内することは、顧客に誤った操作を
  促すことになりかねず、むしろ現状の「営業日・アクセス・お支払い方法などのご質問も
  こちらでお答えします」という、顧客のFAQ質問はLLMによる通常の意図解釈フローで応答する
  設計の方が適切である。以上により、フェーズ282の次回候補(2)は3venture全てについて
  対応完了(2件は既存、1件は対応不要と判明)として解消したと結論した。コード変更なし、
  調査・結論の記録のみ。回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(690件、変更なし)・`python3 schema/validate_test_cases.py`(21件、
  変更なし)を再実行し、いずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)他venture・アイデア領域の前進。
- 最終更新: 2026-10-10 20:00 UTC(フェーズ285: フェーズ282の次回候補〈FAQ導線の横展開
  検討〉を3venture全てについて調査し解消。aircon-pasha・kura-pashaは既に対応済み、
  line-reservation-aiはオーナー/顧客共用ウェルカムメッセージという設計上の理由で
  あえて「FAQ」単語を案内しないことが適切と判明し対応不要と結論。コード変更なし、
  テスト690件・schema検証21件いずれもパス)
- フェーズ286(2026-10-11 01:00 UTC定例更新): firestore-provider-adapter-design.md 6.3節が
  次回候補として残していた、`InMemoryUserProfileStore.set_stripe_customer_id`
  (`application_form_submission_flow.py`)における同一user_idへの別stripe_customer_id
  再紐付け時の旧逆引きエントリ(`_user_ids_by_stripe_customer_id`)未削除を実装で解消した。
  kura-pashaフェーズ224・line-reservation-aiの`stripe-customer-id-reverse-lookup-design.md`
  2節と同じ方針(再紐付け検出時に旧エントリを`pop`してから新エントリを書き込む)を踏襲し、
  旧customer_id宛のWebhookイベントが誤って本user_idに解決され続けるリスクを防いだ。
  実Firestoreアダプタのコード例(6.2節)にも対称の`WriteBatch.delete()`を反映した
  (詳細は同ドキュメント新設17節)。テスト2件追加(692件、+2)・schema検証21件(変更なし)
  いずれもパス。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから
  承認された場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-10-11 01:00 UTC(フェーズ286: 同一user_idへの別stripe_customer_id再紐付け時に
  旧逆引きエントリが残る既知の次回候補をkura-pasha/line-reservation-aiと同じ方針で解消。
  本venture全Protocolに関する既知の次回候補はこれで解消し、新たな次回候補は無い。コード変更
  〈InMemoryUserProfileStore.set_stripe_customer_id〉・テスト2件追加692件・schema検証21件
  いずれもパス)
- フェーズ287(2026-10-11 06:00 UTC定例更新): 本venture自身に新規の次回候補が無かったため、
  subscription-updated-event-order-guard-design.md「次回候補」(他venture〈aircon-pasha・
  line-reservation-ai〉の`customer.subscription.updated`ハンドラに同種のガード欠落がないかの
  横断確認)と、subscription-canceled-immediate-block-design.md 5節の残課題(他venture〈aircon-
  pasha・line-reservation-ai〉が解約確定を専用のタイムスタンプ/状態として持っているかの確認)の
  2件を棚卸しした。(1)`customer.subscription.updated`の配信順序ガード: aircon-pashaは
  `stripe_dispatch.py`の`_is_stale_subscription_updated_event()`/`_record_subscription_
  updated_event_time()`(フェーズ286で対応済み、本ventureと同じ`subscription_updated_event_time`
  専用フィールド方式)、line-reservation-aiは`stripe_webhook_entry_point.py`の
  `is_stale_updated_event`判定(`last_subscription_updated_event_time`専用フィールド方式)で、
  いずれも既に実装済みであることをコード確認で突き止めた。(2)解約確定の専用状態: aircon-pashaは
  `user_profile.subscription_canceled_at`(`customer.subscription.deleted`受信時に設定、本venture
  と同型)、line-reservation-aiは`suspension_reason == "cancelled"`(本venture・aircon-pashaの
  タイムスタンプ方式とは異なる設計だが、`classify_subscription_deleted()`が解約確定を他の
  状態〈`payment_failed`等〉と排他的に区別する専用ロジックを持つ点で同等の役割を満たす)で、
  いずれも対応済みであることを確認した。以上により、本ドキュメントが残していた2件の横展開確認は
  いずれも対象venture側で既に解消済みと判明し、新たな是正は不要と結論した。コード変更なし、
  調査・結論の記録のみ。回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(692件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)を
  再実行し、いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)他venture・アイデア領域の
  前進。
- 最終更新: 2026-10-11 06:00 UTC(フェーズ287: subscription-updated-event-order-guard-design.md・
  subscription-canceled-immediate-block-design.mdが残していた2件の横展開確認〈aircon-pasha・
  line-reservation-aiの配信順序ガード・解約確定専用状態〉を棚卸しし、いずれも対象venture側で
  既に対応済みと判明。コード変更なし、テスト692件・schema検証21件いずれもパス)
- フェーズ288(2026-10-11 16:00 UTC定例更新): launch-readiness-checklist.mdの承認待ち事項
  1〜5を、pending-approval.mdの該当エントリ(LINE公式アカウント開設・Googleフォーム+GAS
  Webhook・LIFFアプリ登録+Cloud Scheduler・Stripeアカウント開設・顧客ヒアリング)と再度
  1対1で突き合わせ、5件とも記載漏れ・日時不一致なしを確認した。内容・件数に変更はなく、
  新たな是正対象も発見しなかった。コード変更なし、文書確認のみ。回帰確認として`python3
  -m unittest discover -s prototype -p "test_*.py"`(692件、変更なし)・`python3
  schema/validate_test_cases.py`(21件、変更なし)を再実行し、いずれもパスすることを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項1〜5がオーナーから承認された
  場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-10-11 16:00 UTC(フェーズ288: launch-readiness-checklist.mdの承認待ち事項
  1〜5をpending-approval.mdと再度突き合わせ、記載漏れ・日時不一致なしを確認。コード変更なし、
  テスト692件・schema検証21件いずれもパス)
- フェーズ289(2026-10-12 01:00 UTC定例更新): フェーズ288の次回候補(2)「他venture・
  アイデア領域の前進」を受け、aircon-pashaフェーズ309の次回候補(2)「他venture(本venture・
  kura-pasha・line-reservation-ai・forklift-pasha)に同種の『薄いCloud Functions
  エントリポイント未実装のスケジューラ本体』が残っていないかの横断点検」を本venture向けに
  実施した。`payment_failure_reminder_scheduler.select_due_payment_failure_reminders()`・
  `payment_suspension_owner_notification.select_due_payment_suspension_owner_notifications()`・
  `trial_end_scheduler.select_due_trial_end_notifications()`の3スケジューラがいずれも
  「渡されたusers一覧を絞り込んで送る」部分のみを提供し、(1)`usage_counter`から全ユーザー
  一覧を取得する手段(aircon-pasha/kura-pashaの`all_user_ids()`相当)、(2)全ユーザー列挙→
  状態組み立て→送信を1回のCloud Scheduler起動でつなぐ`run_due_*()`相当の関数、
  (3)`functions_framework`の薄いエントリポイント、のいずれも存在しないという、他venture
  (aircon-pasha・kura-pasha・line-reservation-ai)では既に解消済みの欠落が3つとも残っていた
  ことを確認した。3件のうち`trial_end_scheduler.py`を今回対応し、
  (1)`cloud_function_webhook.InMemoryUsageCounter`に`_all_user_ids`集合と
  `all_user_ids()`を新設(`increment()`・`set_trial_start_at_if_unset()`呼び出し時に
  登録、aircon-pashaの`InMemoryUserProfileStore.all_user_ids()`と対称)、
  (2)`trial_end_scheduler.py`に`TrialEndNotificationsStore`Protocolと
  `run_due_trial_end_notifications(store, now, push_client, ...)`を新設
  (`store.all_user_ids()`→`build_trial_user_states()`→`send_trial_end_notifications()`の
  配線)、(3)`prototype/cloud_function_send_trial_end_notifications.py`を新規作成し、
  aircon-pashaの`cloud_function_send_deletion_candidate_final_confirmations.py`と同じ
  「本体は依存注入でテスト可能、`main(request)`だけが実`functions_framework`リクエスト
  オブジェクトを扱う薄い配線」構成で実装した。テスト12件追加(InMemoryUsageCounter.
  all_user_ids()単体5件、run_due_trial_end_notifications()2件、Cloud Functionsエントリ
  ポイント5件)、全704件パス(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証21件(`python3 schema/validate_test_cases.py`)いずれもパス。残り2件
  (`payment_failure_reminder_scheduler.py`・`payment_suspension_owner_notification.py`)は
  同型の欠落のため次回候補とする。実Cloud Scheduler作成・実Firestore/LINE接続自体は
  既存の承認待ち事項(pending-approval.md参照)の範囲内であり、新たな承認待ち事項ではない。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合は
  その着手を最優先、(2)同型の欠落が残る`payment_failure_reminder_scheduler.py`・
  `payment_suspension_owner_notification.py`への同種対応、(3)他venture・アイデア領域の
  前進。
- 最終更新: 2026-10-12 01:00 UTC(フェーズ289: `trial_end_scheduler.py`に薄いCloud
  Functionsエントリポイント〈`cloud_function_send_trial_end_notifications.py`〉と
  `run_due_trial_end_notifications()`・`InMemoryUsageCounter.all_user_ids()`を新設。
  テスト12件追加、全704件パス・schema検証21件パス)
- フェーズ290(2026-10-12 02:00 UTC定例更新): フェーズ289の次回候補(2)で残っていた2件
  (`payment_failure_reminder_scheduler.py`・`payment_suspension_owner_notification.py`)の
  うち1件目、`payment_failure_reminder_scheduler.py`に同型の欠落を解消した。
  `InMemoryUsageCounter.all_user_ids()`はフェーズ289で既に新設済みのため変更不要と判断し、
  (1)`PaymentFailureRemindersStore`Protocol(`PaymentFailureUserStateReader`・
  `PaymentFailureReminderSentAtWriter`に`all_user_ids()`を加えた構造的Protocol、
  `TrialEndNotificationsStore`と対称)、(2)`run_due_payment_failure_reminders(store, now,
  push_client, portal_link_provider=None, ...)`(`store.all_user_ids()`→
  `build_payment_failure_user_states()`→`send_payment_failure_reminders()`の配線、
  `run_due_trial_end_notifications()`と対称)、(3)
  `prototype/cloud_function_send_payment_failure_reminders.py`を新規作成し、
  `cloud_function_send_trial_end_notifications.py`と同じ「本体は依存注入でテスト可能、
  `main(request)`だけが実`functions_framework`リクエストオブジェクトを扱う薄い配線」構成で
  実装した。テスト7件追加(`run_due_payment_failure_reminders()`2件、Cloud Functions
  エントリポイント5件)、全711件パス(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証21件(`python3 schema/validate_test_cases.py`)いずれもパス。
  なお調査中、`InMemoryUsageCounter.set_payment_failure_detected_at()`自体は
  `_all_user_ids`への登録を行わない(`increment()`・`set_trial_start_at_if_unset()`のみが
  登録する)ことを確認したが、決済失敗は既存の有料利用者(既に`increment()`経由で登録済み)
  にのみ発生しうるため、実運用上の欠落には当たらないと判断し見送った。残り1件
  (`payment_suspension_owner_notification.py`)は同型の欠落のため次回候補とする。
  実Cloud Scheduler作成・実Firestore/LINE/Stripe接続自体は既存の承認待ち事項
  (pending-approval.md参照)の範囲内であり、新たな承認待ち事項ではない。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合は
  その着手を最優先、(2)同型の欠落が残る`payment_suspension_owner_notification.py`への
  同種対応、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-12 02:00 UTC(フェーズ290: `payment_failure_reminder_scheduler.py`に
  薄いCloud Functionsエントリポイント〈`cloud_function_send_payment_failure_reminders.py`〉と
  `run_due_payment_failure_reminders()`・`PaymentFailureRemindersStore`を新設。
  テスト7件追加、全711件パス・schema検証21件パス)
- フェーズ291(2026-10-12 04:00 UTC定例更新): フェーズ290の次回候補(2)で残っていた、
  `payment_suspension_owner_notification.py`の同型の欠落(薄いCloud Functionsエントリ
  ポイント未実装)を解消した。`InMemoryUsageCounter`は`get_payment_suspension_owner_
  notified_at()`・`set_payment_suspension_owner_notified_at()`・`all_user_ids()`を
  いずれも既存のまま流用可能であることを確認し、(1)`PaymentSuspensionOwnerNotificationsStore`
  Protocol(`PaymentSuspensionCustomerStateReader`・`PaymentSuspensionOwnerNotifiedAtWriter`に
  `all_user_ids()`を加えた構造的Protocol、`PaymentFailureRemindersStore`と対称)、(2)
  `run_due_payment_suspension_owner_notifications(store, now, push_client,
  owner_line_user_id=..., ...)`(`store.all_user_ids()`→`build_payment_suspension_
  customer_states()`→`send_payment_suspension_owner_notifications()`の配線、
  `run_due_payment_failure_reminders()`と対称)、(3)
  `prototype/cloud_function_send_payment_suspension_owner_notifications.py`を新規作成し、
  `cloud_function_send_payment_failure_reminders.py`と同じ「本体は依存注入でテスト可能、
  `main(request)`だけが実`functions_framework`リクエストオブジェクトを扱う薄い配線」構成で
  実装した。テスト7件追加(`run_due_payment_suspension_owner_notifications()`2件、Cloud
  Functionsエントリポイント5件)、全718件パス(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証21件(`python3 schema/validate_test_cases.py`)いずれもパス。
  これにより、フェーズ289の次回候補(2)「他venture(本venture・aircon-pasha・kura-pasha・
  line-reservation-ai・forklift-pasha)に同種の『薄いCloud Functionsエントリポイント未実装の
  スケジューラ本体』が残っていないかの横断点検」で発見された本venture固有の2件は
  いずれも解消済みとなった。実Cloud Scheduler作成・実Firestore/LINE接続自体は既存の
  承認待ち事項(pending-approval.md参照)の範囲内であり、新たな承認待ち事項ではない。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合は
  その着手を最優先、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-10-12 04:00 UTC(フェーズ291: `payment_suspension_owner_notification.py`に
  薄いCloud Functionsエントリポイント〈`cloud_function_send_payment_suspension_owner_
  notifications.py`〉と`run_due_payment_suspension_owner_notifications()`・
  `PaymentSuspensionOwnerNotificationsStore`を新設。テスト7件追加、全718件パス・
  schema検証21件パス)
- フェーズ292(2026-10-12 18:00 UTC定例更新): data-retention-policy.md「削除候補化後の
  最終確認」節が「主経路: LINE push、代替経路: メール送信(送信用サービスのアカウント作成が
  必要でオーナー承認待ち)」と方針のみ整理していた、削除候補(`deletion_candidate.
  list_deletion_candidates()`)に対する最終確認の実送信配線を実装した(aircon-pashaの
  `deletion_candidate_final_confirmation.py`・`cloud_function_send_deletion_candidate_
  final_confirmations.py`の横展開)。本venture固有の点として、本venture(course-set-pasha)は
  Stripe Webhookディスパッチ上、削除候補の状態(`deletion_candidate_at`等)と`is_following`を
  別々のstoreオブジェクト(`store`/`user_profile_store`)で扱う構成(aircon-pashaが単一の
  `UserProfile`に統合しているのとは異なる)のため、新設した
  `run_due_deletion_candidate_final_confirmations(deletion_store, profile_store, now,
  push_client)`は2store構成をそのまま引数に取る適応を行った。(1)
  `deletion_candidate.InMemoryProfileDeletionCandidateStore`に`deletion_confirmation_
  sent_at`・`deletion_confirmation_unreachable_at`の読み書き4メソッドを追加(既存の
  `deletion_candidate_at`等と同じ`user_profile/{user_id}`ドキュメントに属する想定のため
  別クラスを新設せず追加)、(2)新設`deletion_candidate_final_confirmation.py`に
  `route_deletion_candidate_confirmation()`(is_following判定)・
  `build_deletion_candidate_confirmation_states()`(2store読み取りの組み立て)・
  `send_deletion_candidate_final_confirmations()`(LINE pushプレーンテキスト送信、本venture
  既存の`payment_suspension_owner_notification.py`等と同じくFlex Messageは使わない)・
  `run_due_deletion_candidate_final_confirmations()`を実装、(3)
  `prototype/cloud_function_send_deletion_candidate_final_confirmations.py`を新規作成し、
  他スケジューラと同じ「本体は依存注入でテスト可能、`main(request)`だけが実
  `functions_framework`リクエストオブジェクトを扱う薄い配線」構成で実装した。テスト15件
  追加(`deletion_candidate_final_confirmation.py`本体10件、Cloud Functionsエントリ
  ポイント5件)、全733件パス(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証21件(`python3 schema/validate_test_cases.py`)いずれもパス。
  実Cloud Scheduler作成・実Firestore/LINE接続自体は既存の承認待ち事項
  (pending-approval.md参照)の範囲内であり、新たな承認待ち事項ではない。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-10-12 18:00 UTC(フェーズ292: 削除候補化後の最終確認の実送信配線
  〈`deletion_candidate_final_confirmation.py`・薄いCloud Functionsエントリポイント
  〈`cloud_function_send_deletion_candidate_final_confirmations.py`〉〉を新設。本venture
  固有の2store構成〈削除候補状態/is_following〉にあわせて`run_due_deletion_candidate_
  final_confirmations(deletion_store, profile_store, now, push_client)`を実装。
  テスト15件追加、全733件パス・schema検証21件パス)
- フェーズ293(2026-10-13 06:00 UTC定例更新): aircon-pashaフェーズ311
  (deletion-candidate-unreachable-owner-review-design.md)の次回候補(2)「course-set-pasha
  の`deletion_candidate_final_confirmation.py`にも同種の機能を展開」を受け、削除候補化後の
  最終確認が送達できなかった「連絡不能」ケース(`deletion_confirmation_unreachable_at`が
  設定済みの状態)について、オーナーが対話セッションで一覧を参照し個別に削除可否を判断する
  ための読み取り専用レポート生成機能をaircon-pasha版からそのまま横展開した。本venture固有の
  点として、`deletion_store`(`InMemoryProfileDeletionCandidateStore`)が元々
  `all_user_ids()`・`get_deletion_confirmation_unreachable_at()`の両方を既存メソッドで
  満たしていたため(フェーズ292で既に追加済み)、`deletion_candidate_final_confirmation.py`
  に`UnreachableDeletionCandidate`データクラス・`UnreachableDeletionCandidateReader`
  Protocol・`list_unreachable_deletion_candidates()`・
  `render_unreachable_deletion_candidates_report()`を追加するだけで済み、`deletion_
  candidate.py`側の変更は不要だった(aircon-pasha・line-reservation-aiはいずれも新規フィールド
  追加が必要だった点と異なる)。選定ロジック・レポート文言はaircon-pasha版と同一の方針を踏襲
  (user_id昇順、0件時は定型文、末尾に「自動削除の対象ではない」旨の注記)。テスト6件追加
  (`ListUnreachableDeletionCandidatesTest`4件・`RenderUnreachableDeletionCandidatesReportTest`
  2件)、全739件パス(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証
  21件(`python3 schema/validate_test_cases.py`)いずれもパス。本機能は読み取り専用ロジックの
  みのため新たな承認待ち事項は発生していない。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)
  承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)これで4venture
  (aircon-pasha・course-set-pasha・line-reservation-ai)の「連絡不能オーナーレビュー用
  レポート」横展開が完了(kura-pashaは対象外と確認済み)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-13 06:00 UTC(フェーズ293: aircon-pashaフェーズ311の次回候補を受け、
  「連絡不能」削除候補のオーナーレビュー用レポート生成機能
  〈`list_unreachable_deletion_candidates()`・`render_unreachable_deletion_candidates_
  report()`〉を横展開。既存の2store構成に新規フィールド追加は不要だった。テスト6件追加、
  全739件パス・schema検証21件パス)
- フェーズ295(2026-10-13 23:00 UTC定例更新): launch-readiness-checklist.mdの定期棚卸し
  (次回候補(3))の一環でapplication-form-submission-flow-design.md(フェーズ76)を再読し、
  同ドキュメントの「残課題」が「フォーム項目をuser_id直接入力から連携コードへ変更する」と
  記載したままフェーズ76時点で止まっていた一方、line-user-id-linking-design.md(フェーズ77)
  で実装済みの`user_id_linking.handle_form_submission_with_linking_code()`は既にこの変更を
  反映済みであることを確認した(ドキュメント記載の古さのみで、ロジック自体に欠落は
  無かった)。ただしその先の欠落として、本venture含む全Cloud Function
  (`cloud_function_webhook.py`等)が備える「実`functions_framework`リクエストオブジェクトを
  受け取る薄い`main(request)`配線」が申込フォーム提出経路にだけ存在せず、
  `handle_form_submission_with_linking_code()`を実際のGAS Webhook POSTリクエストから
  呼び出す経路自体が未設計のまま放置されていたことを発見した。
  application-form-submission-http-entry-point-design.mdを新規文書化し、(1)GASの
  `UrlFetchApp`にはLINE/Stripeのような標準署名方式が無いため、共有シークレット
  (環境変数`FORM_WEBHOOK_SHARED_SECRET`とGAS側`PropertiesService`の値を`hmac.
  compare_digest()`で定数時間比較、ヘッダ`X-Form-Webhook-Secret`)による認証方式を設計、
  (2)`prototype/application_form_submission_http_entry.py`
  (`receive_application_form_submission()`、認証→JSONパース→委譲の順で処理する本体)・
  `prototype/cloud_function_application_form_submission.py`(薄い`main(request)`配線、
  他Cloud Functionと同じ構成)を新規実装した。あわせてGAS側`onFormSubmit`トリガー関数の
  コード草案(`gas-script-draft.md`、実行・デプロイは伴わないテキストのみ)も記録した。
  テスト21件追加(`test_application_form_submission_http_entry.py`15件・
  `test_cloud_function_application_form_submission.py`6件)、全756件パス(`python3 -m
  unittest discover -s prototype -p "test_*.py"`)・schema検証21件(`python3
  schema/validate_test_cases.py`)いずれもパスすることを確認した。本機能はロジック・
  コード草案の実装のみ(実シークレット値の生成・環境変数設定・GASへの実デプロイはいずれも
  Googleフォーム作成+GAS Webhook設定という既存の承認待ち事項2〈pending-approval.md
  2026-08-18 20:00 UTC記載〉の範囲内)のため、新たな承認待ち事項は発生していない。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項1〜5がオーナーから承認
  された場合はその着手を最優先、(2)同種のCloud Functions HTTPエントリポイント欠落が
  他venture(aircon-pasha・kura-pasha・line-reservation-ai、いずれもGoogleフォーム以外の
  申込経路のため本件がそのまま当てはまるかは未確認)にも無いかの横展開調査、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-13 23:00 UTC(フェーズ295: 申込フォーム提出フローのCloud Functions
  HTTPエントリポイント欠落〈GAS Webhookから実際に呼び出す経路が未設計のまま放置されて
  いた〉を発見・是正。共有シークレット認証方式を設計し、`application_form_submission_
  http_entry.py`・`cloud_function_application_form_submission.py`を新規実装、GAS側
  コード草案も記録。テスト21件追加、全756件パス・schema検証21件パス)

- フェーズ294(2026-10-13 14:00 UTC定例更新): aircon-pashaフェーズ313の次回候補(2)
  「同種の理由コード横展開をcourse-set-pasha・kura-pashaにも展開」を受け着手した。
  なお同フェーズ313の記載は「course-set-pasha・kura-pashaはいずれもpush送信失敗時に
  即時連絡不能化する経路を持つため2種類の理由コードが必要になる見込み」としていたが、
  実際に本venture`deletion_candidate_final_confirmation.py`の`route_deletion_candidate_
  confirmation()`を確認した結果、aircon-pashaと同じく判定が`is_following`のみに基づき
  (push送信失敗時は`failed`に積んで次回再試行するだけで即時には連絡不能化しない)、連絡
  不能経路は「ブロック中」の1種類のみであることを確認した(フェーズ313の見込みは本venture
  には当てはまらず、理由コードは1件で足りた)。`deletion_candidate.py`の
  `InMemoryProfileDeletionCandidateStore`に`get/set_deletion_confirmation_unreachable_
  reason()`を追加し、`deletion_candidate_final_confirmation.py`に理由コード定数
  `UNREACHABLE_REASON_NOT_FOLLOWING`を新設、`send_deletion_candidate_final_
  confirmations()`がMARK_UNREACHABLE時に理由コードも書き込むよう配線した。
  `UnreachableDeletionCandidate`に`unreachable_reason`フィールド・
  `unreachable_reason_label`プロパティ(本フィールド追加前の既存候補はNoneのまま「不明」
  表示にフォールバックし後方互換を保つ、aircon-pasha版と同じ方針)を追加し、
  `render_unreachable_deletion_candidates_report()`の各行に理由ラベルを追記した。
  テスト2件追加(`ListUnreachableDeletionCandidatesTest`に`test_includes_unreachable_
  reason_when_recorded`・`test_unreachable_reason_is_none_for_candidates_recorded_
  before_the_field_existed`)、全741件パス(`python3 -m unittest discover -s prototype
  -p "test_*.py"`)・schema検証21件(`python3 schema/validate_test_cases.py`)いずれも
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち
  事項がオーナーから承認された場合はその着手を最優先、(2)同種の理由コード区分を
  kura-pashaにも横展開(kura-pashaも本venture・aircon-pashaと同じ単一経路である可能性が
  高いが未確認)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-13 14:00 UTC(フェーズ294: aircon-pashaフェーズ313の次回候補を受け、
  連絡不能の理由区分〈`UNREACHABLE_REASON_NOT_FOLLOWING`〉を追加。フェーズ313の「2種類の
  理由コードが必要」という見込みは本ventureには当てはまらず1件で足りることを確認。
  テスト2件追加、全741件パス・schema検証21件パス)
- フェーズ296(2026-10-15 20:00 UTC定例更新): kura-pashaフェーズ237の次回候補(3)「他venture
  内の同種ドキュメント間(README.mdと個別設計ファイル)の記載整合性について、更新のたびに
  いずれか一方のみに記録される記載漏れが起きていないか棚卸しの余地がある」を受け、本venture
  に横展開して棚卸しを実施した。各設計ファイル内の「解消済み・フェーズNN」形式の注記を
  grepで抽出した結果(フェーズ164・165・91・85・84・82・73・75・114・105・106・100の
  重複除き12件)、該当する全フェーズ番号がREADME.md側にも記載済みであることを確認した。
  forklift-pashaフェーズ151で発見されたような「設計ファイル側にのみ記録され、README.mdへの
  記録が一度も行われていない」記載漏れは本ventureには見つからなかった。コード変更なし、
  棚卸し結果の記録のみのため回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(756件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)
  を実行し、いずれも変更なしでパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記
  なし。次回候補: (1)承認待ち事項1〜5がオーナーから承認された場合はその着手を最優先、
  (2)同種の記載整合性棚卸しを未実施の他venture(aircon-pasha・line-reservation-ai)への
  横展開、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-15 20:00 UTC(フェーズ296: kura-pashaフェーズ237の次回候補を受け、
  README.md/個別設計ファイル間の記載整合性棚卸しを本ventureに横展開。「解消済み・
  フェーズNN」注記12件全てがREADME.mdに反映済みであることを確認。記載漏れは発見されず、
  コード変更なし)
- フェーズ297(2026-10-16 10:00 UTC定例更新): aircon-pashaフェーズ319の次回候補「残る
  横展開先(course-set-pasha・line-reservation-ai・forklift-pasha)」を受け、本venture
  (course-set-pasha)に横展開した。本ventureには`get_.*_runtime_dependencies()`系の
  関数が8つ存在すること(aircon-pashaの5つより多いのは、Stripe定期購入のライフサイクル
  通知系がトライアル終了・支払い失敗・支払い停止オーナー通知で個別のCloud Functionに
  分かれているため)を棚卸しし、`COURSE_SET_PASHA_FIRESTORE_ENABLED`命名規則での
  切り替え設計をruntime-dependency-switching-design.mdに文書化した。
  `get_runtime_dependencies()`(空dictパターン)・`get_checkout/portal_runtime_
  dependencies()`(user_profile_storeのみ対象)・`get_stripe_runtime_dependencies()`
  (複数必須キー)・ライフサイクル通知系5関数(対称構成のため1パターンで足りる)の
  それぞれの適用方針を整理した。コード変更なし、テスト756件・schema検証21件いずれも
  変更なしでパス。承認が必要なアクションは発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)残る横展開先(line-reservation-ai・forklift-pasha)への同種設計の適用、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-16 10:00 UTC(フェーズ297: aircon-pashaフェーズ319の次回候補を受け、
  `COURSE_SET_PASHA_FIRESTORE_ENABLED`命名規則での切り替え設計を本ventureの8つの
  runtime_dependencies関数に適用。コード変更なし、テスト756件・schema検証21件パス)
- フェーズ298(2026-10-16 16:00 UTC定例更新): llm-api-cost-estimate.md(2026-08-17作成、
  Claude Haiku 4.5・Sonnet 5・Opus 5前提)が、claude-apiスキルで確認できる最新モデル表
  (Claude Haiku 5.5・Sonnet 5.5・Opus 5.5が各ティアの後継として提供されており、いずれも
  旧世代と同額以下の料金)を反映していない記載漏れであることに着手した。更新後の料金
  (Haiku 5.5: $0.10/$0.50、Sonnet 5.5: $2.00/$10.00〈Sonnet 5の標準料金$3.00/$15.00より
  安い〉、Opus 5.5: $4.00/$20.00)で、既存のシナリオA/B前提を再利用したコスト再試算を
  追記した(例: Sonnet 5.5・シナリオBは約5.94円で旧Sonnet 5試算の約8.91円から低下)。
  Haiku 5.5はHaiku 4.5の約1/10の料金になりコスト面の優位性が従来より大きくなったが、
  品質(post_generation_checks.pyの厳守事項通過率)はコストと独立した論点のため、本フェーズ
  ではモデル選定(Sonnet 5.5を本採用候補とする結論)自体は変更せず、実LLM接続後の
  Haiku 5.5・Sonnet 5.5比較検証を次回候補に追加するにとどめた。あわせて、Sonnet 5.5は
  Sonnet 5から`thinking: {type: "disabled"}`廃止・強制tool_choice廃止等の破壊的変更が
  あることを確認し、本ventureの構造化出力(JSON)設計(`output_config.format`または
  `strict: true`)であればこの変更の影響を受けないことを記録した。コード変更なし、
  `python3 -m unittest discover -s prototype -p "test_*.py"`(756件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)いずれもパスすることを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)実LLM接続後のHaiku 5.5・Sonnet 5.5比較検証、(3)同種のモデル
  世代更新の記載漏れを他venture(aircon-pasha・kura-pasha・line-reservation-ai・
  forklift-pasha)のllm-api-cost-estimate.md相当ドキュメントへ横展開確認、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-16 16:00 UTC(フェーズ298: llm-api-cost-estimate.mdをClaude 5.5世代
  モデル〈Haiku 5.5・Sonnet 5.5・Opus 5.5〉の料金に対応させて再試算。いずれも旧世代より
  低コスト。モデル選定自体はSonnet 5.5を本採用候補とする結論を維持。コード変更なし、
  テスト756件・schema検証21件パス)
- フェーズ299(2026-10-16 20:00 UTC定例更新): kura-pashaフェーズ239の次回候補(2)
  「InMemoryでは2段階だが実クエリでは1段に統合可能な構成が他venture(aircon-pasha・
  course-set-pasha・forklift-pasha・line-reservation-ai)にも存在するかの横展開検討」を受け、
  本ventureを棚卸しした(aircon-pashaはフェーズ320で既に自ventureへの適用を確認済み)。
  `deletion_candidate.list_deletion_candidates()`(`deletion_candidate_at <= now`)と
  `deletion_candidate_final_confirmation.build_deletion_candidate_confirmation_states()`
  (`deletion_confirmation_sent_at is None`のインメモリフィルタ)がkura-pashaと全く同型の
  2段階構成であることを確認し、同じ理由(送信済み件数の増加に比例して読み取り件数が単調
  増加する問題)で実Firestore接続後に複合インデックス
  (`deletion_confirmation_sent_at` ASC, `deletion_candidate_at` ASC)を使う1クエリへ統合する
  方針を決定した(deletion-candidate-query-consolidation-decision.md新設)。棚卸しの過程で
  deployment-runbook.mdステップ2に「line-reservation-aiのような複合インデックスを要する
  クエリは無いため追加設定は不要」という記載が残っていることを発見し、本決定により誤りと
  判明したため、複合インデックス1件が結合実装フェーズで必要になる旨に修正した。InMemory
  実装・既存テストの変更は行わない方針(Protocolのシグネチャ変更が不要なため)。実コード化
  自体は他の実Firestore接続作業と同様、オーナー承認後の結合実装フェーズに持ち越す。コード
  変更なし、文書修正のみのため回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(756件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)
  を実行し、いずれも変更なしでパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記
  なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)残る
  横展開先(forklift-pasha・line-reservation-ai)への同種の棚卸しの適用、(3)他venture・
  アイデア領域の前進。
- フェーズ300(2026-10-16 22:00 UTC定例更新): aircon-pashaフェーズ321(`MARK_
  UNREACHABLE`候補が統合後の単一クエリに永久に残り続ける問題の解消)の横展開(フェーズ299
  次回候補(2))に着手した。本ventureにも同じ問題(ブロック中で最終確認が送達できなかった
  候補が`deletion_confirmation_sent_at`を設定されないため、統合後の単一クエリに残り続ける)
  が存在することを確認し、同じ「クリア配線」を適用して解消した。`deletion_candidate_final_
  confirmation.py`に`clear_deletion_confirmation_unreachable_at()`を新設し、
  `cloud_function_webhook.process_follow_event()`の再フォロー時(既存の`clear_blocked_but_
  billing_owner_notified_at`呼び出しと並ぶ位置)に配線した。本venture固有の2store構成
  (`deletion_candidate_final_confirmation.py`モジュールdocstring参照、削除候補状態用の
  `deletion_store`とis_following用の`profile_store`を分離するアーキテクチャ、aircon-pasha
  は単一storeのため引数1つで済むのに対し本ventureは2引数が必要)のため、
  `process_follow_event()`・`dispatch_webhook_events()`の両方に新規の`deletion_store`引数
  (未指定時は従来通りクリアを行わない安全側デフォルト)を追加した。本venture固有の実装差分
  であり機能差はない。InMemory実装は`test_deletion_candidate_final_confirmation.py`に
  `ClearDeletionConfirmationUnreachableAtTest`3件、`test_cloud_function_webhook.py`に
  `test_refollow_clears_deletion_confirmation_unreachable_at`・`test_deletion_confirmation_
  unreachable_at_untouched_when_deletion_store_not_given`の2件を追加して検証した(全761件・
  schema検証21件パス)。本venture側にはaircon-pasha等が持つ`firestore-composite-index-
  plan.md`・`firestore.indexes.json`がまだ存在しないため、複合インデックスの更新は対象外
  (実Firestore接続時のインデックス設計自体が今後の課題として残る)。実Firestore接続自体は
  引き続きオーナー承認後の結合実装フェーズに持ち越す。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記
  なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)残る
  横展開先(forklift-pasha・line-reservation-ai)への同種の棚卸し・クリア配線の適用、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-16 22:00 UTC(フェーズ300: aircon-pashaフェーズ321の`MARK_UNREACHABLE`
  候補クリア配線を本ventureにも横展開。本venture固有の2store構成に合わせ`deletion_store`
  引数を新設して配線。テスト5件追加、全761件・schema検証21件パス)
- フェーズ301(2026-10-17 03:00 UTC定例更新): kura-pashaフェーズ240・forklift-pashaフェーズ163
  の次回候補を受け、本ventureにまだ無かった`firestore-composite-index-plan.md`・
  `firestore.indexes.json`を新設した。本venture固有の「`user_profile`(is_following・
  deletion_candidate_at等)と`usage_counter`(trial_start_at・payment_failure_detected_at等)
  の2コレクション構成」であることを、既存コード(`deletion_candidate.py`27行目・
  `cloud_function_webhook.py`305行目のdocstring)から確認した上で、トライアル終了通知・
  決済失敗リマインド・支払い停止オーナー通知(`usage_counter`コレクション、各2フィールドの
  複合インデックス)と、削除候補最終確認(`user_profile`コレクション、フェーズ299・300の
  統合方針を反映した3フィールドの複合インデックス)の計4索引を集約した。あわせて
  deployment-runbook.mdステップ2の記載をフェーズ300時点の3フィールド構成に合わせて修正した。
  コード変更なし、`python3 -m unittest discover -s prototype -p "test_*.py"`(761件)・
  schema検証(21件)いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合は
  その着手を最優先、(2)本venture固有の`UsageCounterProtocol`(`usage_counter`コレクション)の
  実Firestore接続アダプタ設計への着手(`UserProfileStoreProtocol`は5〜18節まで進んでいるが
  本Protocolはまだ未着手)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-17 03:00 UTC(フェーズ301: firestore-composite-index-plan.md・
  firestore.indexes.jsonを新設。本venture固有の`user_profile`/`usage_counter`の2コレクション
  構成を確認した上で複合インデックス4件を集約し、deployment-runbook.mdを更新。コード変更なし、
  テスト761件・schema検証21件パス)
- フェーズ302(2026-10-17 06:00 UTC定例更新): フェーズ301の次回候補(2)を受け、
  `UsageCounterProtocol`(`cloud_function_webhook.py`、`UserProfileStoreProtocol`とは
  別モジュール定義のため16節の「全Protocol完了」宣言から漏れていた)の実Firestore接続
  アダプタ設計に着手した。最小の`get_count`/`increment`ペアのみを対象とし、
  `usage_counter/{user_id}`ドキュメント(month・countの2フィールド)への読み書きを設計した
  (firestore-provider-adapter-design.md 19節)。`increment()`はkura-pashaフェーズ212と
  同種のread-modify-write競合(閾値通知判定に使う戻り値の不正確化リスク)があるため、
  `@firestore.transactional`で読み取り→計算→書き込みを1トランザクションに閉じ込める設計
  とした。コード変更なし、`python3 -m unittest discover -s prototype -p "test_*.py"`
  (761件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記
  なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)`increment_and_mark_notice`等の残りメソッド群の実Firestore接続アダプタ設計、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-17 06:00 UTC(フェーズ302: `UsageCounterProtocol`の`get_count`/
  `increment`ペアの実Firestore接続アダプタ設計に着手。`@firestore.transactional`による
  read-modify-write競合対応を設計。コード変更なし、テスト761件・schema検証21件パス)
- フェーズ303(2026-10-17 07:00 UTC定例更新): フェーズ302の次回候補(2)を受け、
  `AtomicNoticeUsageCounterProtocol.increment_and_mark_notice`(count増分・
  first_generation_notice_sent更新・trial_start_at設定を単一書き込みに相乗りさせる原子的
  メソッド)の実Firestore接続アダプタ設計に着手した(firestore-provider-adapter-design.md
  20節)。`InMemoryUsageCounter`が内部で`increment()`・`set_trial_start_at_if_unset()`への
  委譲で実装している点について、Firestoreでは`@firestore.transactional`のネストが扱えない
  ため委譲ではなく3フィールド(`count`・`first_generation_notice_sent`・`trial_start_at`)の
  更新をすべて展開した単一トランザクションとして設計し直す必要があることを明記した。
  `trial_start_at`の「未設定時のみ」判定をトランザクション内の読み取り結果に対して行うことで
  原子性と冪等性を両立させ、既存フィールドを消さないよう`merge=True`を使う設計とした。
  コード変更なし、文書追加のみのため回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(761件、変更なし)・`python3 schema/validate_test_cases.py`
  (21件、変更なし)を実行し、いずれも変更なしでパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合は
  その着手を最優先、(2)`FirstGenerationNoticeStoreProtocol`単体(`has_sent`/`mark_sent`)の
  実Firestore接続アダプタ設計、(3)`set_trial_start_at_if_unset`以降の残り全メソッド群
  (upgraded_at・trial_end_notified_at・trial_generation_count・trial_area_count・
  payment_failure系・subscription系)の実Firestore接続アダプタ設計、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-17 07:00 UTC(フェーズ303: `increment_and_mark_notice`の実Firestore
  接続アダプタ設計に着手。Firestoreではトランザクションのネストが扱えないため、委譲実装
  ではなく3フィールドの更新を展開した単一トランザクションとして設計。コード変更なし、
  テスト761件・schema検証21件パス)
- フェーズ304(2026-10-17 09:00 UTC定例更新): フェーズ303の次回候補(2)を受け、
  `FirstGenerationNoticeStoreProtocol`単体(`has_sent`/`mark_sent`の2メソッドのみ)の実
  Firestore接続アダプタ設計に着手した(firestore-provider-adapter-design.md 21節)。
  19節で確立した`usage_counter/{user_id}`ドキュメントに同居する`first_generation_
  notice_sent`フィールドを読み書きする薄いクラスとして設計し、`mark_sent`は`count_before+1`
  のような読み取り依存の計算を行わないため20節の`increment_and_mark_notice`と異なり
  トランザクションは不要だが、他フィールドを消さないよう`merge=True`は必要であることを
  明記した。あわせて、本venture本番コードの想定配線(`usage_counter`と`first_generation_
  notice_store`に同一インスタンスを渡す)では本クラスは実際には呼ばれず常に
  `increment_and_mark_notice`に一本化されることをcloud_function_webhook.pyの呼び出し箇所
  (1519〜1541行目・1580〜1581行目)から確認し、本節は完全性のための設計である旨を記録した。
  ついでに20節末尾の次回候補リストに残っていた「他venture・アイデア領域の前進。」の2行
  重複記載を発見し1行に修正した。コード変更なし、文書追加のみのため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(761件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパス
  することを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)`set_trial_start_
  at_if_unset`以降の残り全メソッド群(upgraded_at・trial_end_notified_at・trial_
  generation_count・trial_area_count・payment_failure系・subscription系)の実Firestore
  接続アダプタ設計、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-17 09:00 UTC(フェーズ304: `FirstGenerationNoticeStoreProtocol`単体
  〈has_sent/mark_sent〉の実Firestore接続アダプタ設計に着手。usage_counter/{user_id}の
  first_generation_notice_sentフィールドを読み書きする薄いクラスとして設計し、本番コードの
  想定配線では実際にはincrement_and_mark_noticeに一本化され呼ばれないことを確認。20節の
  次回候補リスト重複記載も修正。コード変更なし、テスト761件・schema検証21件パス)
- フェーズ305(2026-10-17 10:00 UTC定例更新): フェーズ304の次回候補(2)を受け、
  `UsageCounterProtocol`の`upgraded_at`・`trial_end_notified_at`グループ(計4メソッド)の
  実Firestore接続アダプタ設計に着手した(firestore-provider-adapter-design.md 22節)。
  19.2節で確立した`FirestoreUsageCounter`クラスへのメソッド追加として設計し、
  `set_upgraded_at_if_unset`は`set_trial_start_at_if_unset`と同じ「1回だけ設定」契約だが
  Stripe Webhookのat-least-once配信による重複呼び出しのrace conditionを避けるため
  トランザクション化、`set_trial_end_notified_at`は呼び出し元側(`select_due_trial_end_
  notifications()`)の絞り込みに依存できるため単純な上書きとした。コード変更なし、
  文書追加のみのため回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(761件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)
  を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)残る`trial_generation_count`・`trial_area_count`(increment系、原子性課題への対応が
  必要)の実Firestore接続アダプタ設計、(3)`payment_failure`系・`subscription`系(計10
  メソッド超)の実Firestore接続アダプタ設計、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-17 10:00 UTC(フェーズ305: `UsageCounterProtocol`の`upgraded_at`・
  `trial_end_notified_at`グループ〈計4メソッド〉の実Firestore接続アダプタ設計に着手。
  19.2節のFirestoreUsageCounterクラスへのメソッド追加として設計し、set_upgraded_at_if_
  unsetはWebhook重複配信のrace conditionを避けるためトランザクション化、set_trial_end_
  notified_atは単純な上書きとした。コード変更なし、テスト761件・schema検証21件パス)
- フェーズ306(2026-10-17 14:00 UTC定例更新): フェーズ305の次回候補(2)を受け、
  `UsageCounterProtocol`の`trial_generation_count`・`trial_area_count`グループ
  (計4メソッド)の実Firestore接続アダプタ設計に着手した(firestore-provider-adapter-
  design.md 23節)。19.2節で確立した`FirestoreUsageCounter`クラスへのメソッド追加として
  設計し、両方とも19.3節と同種のread-modify-write競合(短時間の連投による1回分の
  カウント消失。`trial_generation_count`は通知文言に直接使われるため影響大)を避けるため
  トランザクション化した。`increment_trial_area_count`は他の`increment_*`系と異なり
  固定`+1`ではなく可変の引数`area_count`を加算する点のみ設計上の差異があるが、排他制御
  自体は同型で対応できることを確認した。コード変更なし、文書追加のみのため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(761件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)`payment_failure`系・
  `subscription`系(計10メソッド超)の実Firestore接続アダプタ設計、(3)トライアル再開
  (2回目以降)時の両カウンタの扱い(リセットか累計維持か)の検討、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-17 14:00 UTC(フェーズ306: `UsageCounterProtocol`の
  `trial_generation_count`・`trial_area_count`グループ〈計4メソッド〉の実Firestore接続
  アダプタ設計に着手。19.2節のFirestoreUsageCounterクラスへのメソッド追加として設計し、
  両方とも19.3節と同種のrace conditionを避けるためトランザクション化
  (increment_trial_area_countは可変のarea_countを加算)。コード変更なし、
  テスト761件・schema検証21件パス)
- フェーズ307(2026-10-17 16:00 UTC定例更新): フェーズ306の次回候補(2)を受け、
  `UsageCounterProtocol`の`payment_failure_detected_at`・`payment_failure_reminder_
  sent_at`グループ(計6メソッド)の実Firestore接続アダプタ設計に着手した
  (firestore-provider-adapter-design.md 24節)。19.2節のFirestoreUsageCounterクラスへの
  メソッド追加として設計し、両フィールドとも読み取った現在値に基づく書き戻し計算を
  伴わないためトランザクション不要と判断、`clear_*`は9節(aircon-pasha 11節)と同じ
  `None`書き込みで表現する方針を踏襲した。残る`payment_suspension_owner_notified_at`
  グループ・`subscription_canceled_at`グループ・3種の`*_event_time`(順序ガード用)は
  次回候補に持ち越した。コード変更なし、文書追加のみのため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(761件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)残る
  `payment_suspension_owner_notified_at`グループの実Firestore接続アダプタ設計、
  (3)`subscription_canceled_at`グループ・3種の`*_event_time`の実Firestore接続アダプタ
  設計、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-17 16:00 UTC(フェーズ307: `UsageCounterProtocol`の
  `payment_failure_detected_at`・`payment_failure_reminder_sent_at`グループ〈計6メソッド〉
  の実Firestore接続アダプタ設計に着手。両フィールドともトランザクション不要と判断し、
  `clear_*`はNone書き込みで表現。コード変更なし、テスト761件・schema検証21件パス)
- フェーズ308(2026-10-17 23:00 UTC定例更新): フェーズ307の次回候補(2)を受け、
  `UsageCounterProtocol`の`payment_suspension_owner_notified_at`グループ(計3メソッド)の
  実Firestore接続アダプタ設計に着手した(firestore-provider-adapter-design.md 25節)。
  19.2節のFirestoreUsageCounterクラスへのメソッド追加として設計し、本フィールドは
  `cloud_function_webhook.py`401〜406行目docstringで「単純な上書きでよい、
  set_payment_failure_reminder_sent_atと同じ考え方」と明記されている通り、読み取った
  現在値に基づく書き戻し計算を伴わないためトランザクション不要と判断し、`clear_*`は
  9節・24節と同じ`None`書き込みで表現する方針を踏襲した。本フィールドは
  `payment_failure_detected_at`/`payment_failure_reminder_sent_at`(24節)のような対になる
  相方フィールドを持たない単独のフラグであるため、3メソッドのみで1節とした。残る
  `subscription_canceled_at`グループ・3種の`*_event_time`(順序ガード用)は次回候補に
  持ち越した。コード変更なし、文書追加のみのため回帰確認として`python3 -m unittest
  discover -s prototype -p "test_*.py"`(761件、変更なし)・`python3 schema/
  validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項が
  オーナーから承認された場合はその着手を最優先、(2)`subscription_canceled_at`グループ・
  3種の`*_event_time`の実Firestore接続アダプタ設計、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-17 23:00 UTC(フェーズ308: `UsageCounterProtocol`の
  `payment_suspension_owner_notified_at`グループ〈計3メソッド〉の実Firestore接続アダプタ
  設計に着手。単純上書き+None clearで設計し、対になる相方フィールドを持たないため3メソッド
  のみで1節とした。コード変更なし、テスト761件・schema検証21件パス)
- フェーズ309(2026-10-18 05:00 UTC定例更新): kura-pashaフェーズ244
  (workshop-store-firestore-adapter-design.md 31節)の次回候補「Firestoreセキュリティ
  ルール草案の他venture横展開(course-set-pasha・forklift-pasha・line-reservation-ai)」
  を受け、本venture分のfirestore-security-rules-draft.mdを新規作成した。
  firestore-provider-adapter-design.md・firestore.indexes.jsonで確定済みの4コレクション
  (`usage_counter`・`user_profile`・`stripe_customer_index`・`pending_links`、
  kura-pashaの6コレクションと異なり`craftsman_workshop`相当の独立コレクションは持たない)
  について、kura-pasha版と同じdeny-all方針のルール草案を作成した(本venture全体が
  Cloud Functions経由のサーバーサイド処理のみでLIFF・申込フォーム等のクライアントから
  Firestoreへ直接読み書きする経路を持たないことを確認済み)。実Firestoreプロジェクトの
  作成自体はオーナー承認待ち(pending-approval.md 2026-09-27 03:00 UTC等参照)のため、
  本ドキュメントは草案作成のみで実デプロイは行わない。コード変更なし、文書新設のみの
  ため回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (761件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)`subscription_canceled_at`グループ・3種の`*_event_time`の実Firestore接続アダプタ
  設計(フェーズ308の次回候補(2)から継続)、(3)forklift-pasha・line-reservation-aiへの
  Firestoreセキュリティルール草案の横展開(kura-pashaフェーズ244の次回候補、残り2件)、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-18 05:00 UTC(フェーズ309: kura-pashaフェーズ244の次回候補を受け、
  firestore-security-rules-draft.mdを新規作成。4コレクションのdeny-allルール草案を
  kura-pasha版と同方針で設計。コード変更なし、テスト761件・schema検証21件パス)
- フェーズ310(2026-10-18 10:00 UTC定例更新): フェーズ309の次回候補(2)を受け、
  `UsageCounterProtocol`の`subscription_canceled_at`グループ(3メソッド)・3種の
  `*_event_time`(配信順序ガード用、`clear_*`を持たない)の実Firestore接続アダプタ設計に
  着手し、firestore-provider-adapter-design.md 26節として設計した。これにより19節
  (2026-10-13頃着手)から続けてきた`UsageCounterProtocol`全メソッドの実Firestore接続
  アダプタ設計が完了した(`grep -n "def "`による突き合わせで設計漏れなしを確認)。
  コード変更なし、文書追加のみのため回帰確認として`python3 -m unittest discover
  -s prototype -p "test_*.py"`(761件、変更なし)・`python3 schema/
  validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項が
  オーナーから承認された場合はその着手を最優先、(2)他venture側での同種のProtocol全
  メソッド設計完了確認(横展開)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-18 10:00 UTC(フェーズ310: `UsageCounterProtocol`の
  `subscription_canceled_at`グループ・3種の`*_event_time`の実Firestore接続アダプタ設計を
  完了し、同Protocol全メソッドの設計が完了。コード変更なし、テスト761件・schema検証21件
  パス)
- フェーズ311(2026-10-18 12:00 UTC定例更新): line-reservation-aiフェーズ続き330
  (2026-10-18 01:00 UTC)が次回候補として申し送った「course-set-pashaフェーズ248記載の
  陳腐化是正」を受け、chatbot-first-response-feasibility.md「残課題」節(79〜91行目)を
  改めて確認した。同節は既にフェーズ248時点で、line-reservation-aiが2026-09-29
  10:00 UTCのchatbot-first-response-architecture-comparison.mdで検証した結果として
  「本ドキュメントが2026-09-23に検討を始めるより約2ヶ月前から、同venture既存の
  intent-to-flow-mapping.md・faq-escalation-boundary.md・faq-response-templates.md
  (いずれも2026-07-30作成)により同等のFAQ/エスカレーション機能を備えていた」ことを
  明記済みであり、line-reservation-aiフェーズ続き330が厳守事項9(faq-escalation-
  boundary.md、2026-07-30 18:58 UTC)を根拠に辿り着いた結論(約2ヶ月前〈2026-07-30〉に
  既に解消済み)と日付・結論ともに完全に一致することを確認した。README内の「次回候補」
  欄に同項目が繰り返し記載されていたフェーズ249〜250時点(本ファイル3872・3905・3933・
  3956行目)は、フェーズ248の時点ではまだ横展開「可能性の確認のみ」(実際の解消確認は
  line-reservation-ai側の2026-09-29調査が必要)だったために残っていた記載であり、
  2026-09-29の調査完了後はフェーズ251以降の「次回候補」から自然に外れている(除去を
  明記したフェーズ251の記述はCloud Monitoringアラート関連の別項目のみを指しており、
  本項目については明示的な除去ログが無かったため、line-reservation-ai側がその点を
  「記載漏れ」と誤認したものと判断した)。したがって本ventureのドキュメントに実質的な
  陳腐化・誤りは無く、追加の修正は不要と結論し、line-reservation-aiフェーズ続き330から
  申し送られた本項目をクローズした。コード変更は無く、文書内容の確認のみのため回帰確認
  として`python3 -m unittest discover -s prototype -p "test_*.py"`(761件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-18 12:00 UTC(フェーズ311: line-reservation-aiフェーズ続き330が
  申し送った「course-set-pashaフェーズ248記載の陳腐化是正」を調査した結果、
  フェーズ248時点の記載〈2026-09-29調査に基づく約2ヶ月前〈2026-07-30〉解消〉と
  line-reservation-ai側の独自調査結果が日付・結論ともに一致しており、実質的な陳腐化は
  無いと判断。追加修正不要と結論しクローズ。コード変更なし、テスト761件・schema検証21件
  パス)
- フェーズ312(2026-10-18 17:00 UTC定例更新): firestore-provider-adapter-design.md
  19.2節のコード例(`FirestoreUsageCounter`、get_count/incrementの基本2メソッド)は
  これまで本venture・他venture(kura-pasha・aircon-pasha・forklift-pasha・
  line-reservation-ai)のいずれでも設計文書内の例示コードのままで、実コードとして
  起こされたことが無い状態だった(`grep -rl "class Firestore" */prototype/*.py`で
  全venture確認、ヒットなし)ことを発見したため、本フェーズは本venture分として
  これを実コード化した。`prototype/firestore_usage_counter_adapter.py`に
  `FirestoreUsageCounter`クラスを新規作成し、19.2節の設計をそのまま実装しつつ、
  19.3節で指摘されたread-modify-write競合への対応を、設計例の`@firestore.
  transactional`デコレータ(google-cloud-firestore SDK依存)の代わりに、本クラス
  独自の`TransactionConflict`例外捕捉によるコミット失敗時の有限回(5回)リトライ
  ループとして実装した(実Firestoreプロジェクトへの接続自体は引き続きオーナー承認待ち
  のため、SDKは直接importせず、コンストラクタに渡す`firestore_client`は
  collection/document/get/set・transaction().get/set/commitの最小インターフェース
  を満たせばよい設計とした)。あわせて`prototype/test_firestore_usage_counter_
  adapter.py`を新規作成し、19.2節の最小インターフェースのみを満たす軽量フェイク
  (`_FakeFirestoreClient`等、楽観的並行性制御によるコミット時競合検出を実装)を
  用いて、(1)未知ユーザーのget_countが0、(2)increment後のget_countの整合性、
  (3)月が変わるとカウントが実質0に戻る(`InMemoryUsageCounter`と観測可能な振る舞いが
  等価)、(4)ユーザーごとにカウントが独立、(5)2つのトランザクションが同じ
  count_before=0を読んでから一方が先にコミットした場合でも、`increment()`の内部
  リトライにより2回分とも記録され取り落とされない、の5件を検証した。回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(766件、新規5件含めて
  全件パス)・`python3 schema/validate_test_cases.py`(21件、変更なし)を実行し、
  いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)同様の実コード化を
  `increment_and_mark_notice`等、19.4節に残る他メソッド群について行う、(3)同種の
  「設計文書止まり」の実コード化を他venture(kura-pasha・aircon-pasha・forklift-pasha・
  line-reservation-ai)側でも横展開する価値がある、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-18 17:00 UTC(フェーズ312: firestore-provider-adapter-design.md
  19.2節の設計例が全venture通じて実コード化されていなかったことを発見し、
  `FirestoreUsageCounter`クラスとテスト(軽量フェイクFirestoreクライアント、
  トランザクション競合検出+リトライの検証含む5件)を新規作成。コード変更あり
  〈新規2ファイル〉、テスト766件〈新規5件〉・schema検証21件パス)
- フェーズ313(2026-10-18 21:00 UTC定例更新): フェーズ312の次回候補(2)を受け、
  `AtomicNoticeUsageCounterProtocol.increment_and_mark_notice`
  (firestore-provider-adapter-design.md 20節)の実Firestore接続アダプタを
  `firestore_usage_counter_adapter.py`に追加実装した。20.3節の指摘通り、
  `increment()`側の`@firestore.transactional`相当のトランザクションへ委譲すると
  入れ子トランザクションになるため、count・first_generation_notice_sent・
  trial_start_atの3フィールド更新を1つのトランザクションに展開する独立実装とした
  (既存フィールドを消さないよう、読み取った`data`をベースに更新する`merge=True`相当の
  書き込み)。テストを6件新規追加し、(1)countのみ増分、(2)mark_notice_sent=Falseでは
  フィールドを立てない、(3)mark_notice_sent=Trueで`first_generation_notice_sent`を
  立てる、(4)`trial_start_at`が未設定時のみ設定される、(5)設定済みなら上書きしない、
  (6)既存フィールドを後続呼び出しで消さない、(7)19節と同型のトランザクション競合時の
  取り落とし防止、を確認した。回帰確認として`python3 -m unittest discover -s prototype
  -p "test_*.py"`(773件、新規7件含めて全件パス)・`python3 schema/validate_test_
  cases.py`(21件、変更なし)を実行しいずれもパスすることを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)`set_trial_start_at_if_unset`以降の残り全メソッド群
  (upgraded_at・trial_end_notified_at・trial_generation_count・trial_area_count・
  payment_failure系・subscription系、計10メソッド超)の実Firestore接続アダプタ実コード化
  (19.4節(2)・20.4節(2)から継続)、(3)`FirstGenerationNoticeStoreProtocol`単体
  (increment_and_mark_noticeを経由しない呼び出し経路向け)の実Firestore接続アダプタ設計
  (20.4節(1))、(4)同種の実コード化を他venture(kura-pasha・aircon-pasha・
  forklift-pasha・line-reservation-ai)側でも横展開する価値がある、(5)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-18 21:00 UTC(フェーズ313: firestore-provider-adapter-design.md
  20節の設計を実コード化。`FirestoreUsageCounter.increment_and_mark_notice()`を
  新規実装〈count・first_generation_notice_sent・trial_start_atの3フィールドを単一
  トランザクションで更新〉。コード変更あり、テスト773件〈新規7件〉・schema検証21件パス)
- フェーズ314(2026-10-19 00:00 UTC定例更新): kura-pashaフェーズ249「次回候補(2)」
  (course-set-pasha・aircon-pashaへのFirestoreエミュレータ検証の横展開)を受け、本
  venture分として着手した。firestore-security-rules-draft.md 4節が「未検証・残課題」
  としていたFirebase Local Emulator Suiteでの検証を、forklift-pashaフェーズ174・
  kura-pashaフェーズ249・line-reservation-aiフェーズ続き332と同じ手法(デモプロジェクト
  ID`demo-course-set-pasha`指定、実GCPプロジェクト・課金設定・Firebaseログインいずれも
  不要)で実施した。本venture配下に`firebase.json`・`firestore.rules`(firestore-
  security-rules-draft.md 2節のルール草案をそのまま配置)・`emulator-test/run_rules_
  check.sh`を新設し、`npx firebase-tools@13 emulators:exec --project demo-course-
  set-pasha --only firestore`経由で、対象4コレクション(`usage_counter`・
  `user_profile`・`stripe_customer_index`・`pending_links`)への未認証直接書き込み
  4件・`usage_counter`への読み取り1件・想定外トップレベルコレクションへの書き込み1件
  (`{document=**}` catch-allの検証)、計6件が全て`403 PERMISSION_DENIED`になることを
  確認した(firestore-security-rules-emulator-verification.md新規作成)。firestore-
  security-rules-draft.md 4節の該当記載も解消済みに更新した。本検証は支払い・アカウント
  作成を伴わないためオーナー承認を待たずに実施した。コード変更なし(prototype配下は無
  変更)、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (773件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)kura-pashaフェーズ249「次回候補(2)」の残り(aircon-pashaへの同種のFirestore
  エミュレータ検証の横展開)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-19 00:00 UTC(フェーズ314: kura-pashaフェーズ249の次回候補(2)を
  受け、Firestoreセキュリティルールのエミュレータ検証〈デモプロジェクトID〉を実施。
  firestore-security-rules-emulator-verification.md新規作成、検証6件PASS。コード変更
  なし、773件・schema検証21件パス)
- フェーズ315(2026-10-20 07:00 UTC定例更新): フェーズ313の次回候補(2)「`set_trial_
  start_at_if_unset`以降の残り全メソッド群の実Firestore接続アダプタ実コード化」を受け、
  firestore-provider-adapter-design.md 22節(`upgraded_at`・`trial_end_notified_at`
  グループ、計4メソッド)を対象として着手した。同節は設計検討時点では実SDKの
  `@firestore.transactional`デコレータ構文で記述されていたため、既存の
  `FirestoreUsageCounter`クラス(19〜20節)が採用するフェイク最小インターフェース
  (`self._client.transaction()`が返すオブジェクトの`get`/`set`/`commit`、
  `TransactionConflict`捕捉によるリトライループ)の作法に合わせて翻案し、
  `set_upgraded_at_if_unset`・`get_upgraded_at`・`set_trial_end_notified_at`・
  `get_trial_end_notified_at`を`firestore_usage_counter_adapter.py`に実コード化した。
  `set_upgraded_at_if_unset`は22.3節の指摘通り重複Webhook配信によるrace conditionを
  避けるためincrement()と同型のトランザクション+リトライとし、`set_trial_end_
  notified_at`は呼び出し元側の絞り込みに依存する単純な上書き(既存フィールドを
  消さないよう読み取った`data`をベースにマージ)とした。テストを8件新規追加し、
  (1)未設定時はNoneを返す、(2)初回設定、(3)設定済みは上書きしない、(4)count等の
  既存フィールドを消さない、(5)重複Webhook配信の競合でも先勝ちを保持、(6)
  trial_end_notified_atの未設定時Noneと設定、(7)他フィールドを消さない、を確認した。
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (781件、新規8件含めて全件パス)・`python3 schema/validate_test_cases.py`
  (21件、変更なし)を実行しいずれもパスすることを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-
  approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合は
  その着手を最優先、(2)残る`trial_generation_count`・`trial_area_count`(23節)・
  `payment_failure`系(24節)・`payment_suspension_owner_notified_at`(25節)・
  `subscription_canceled_at`グループ・3種の`*_event_time`(26節)の実Firestore接続
  アダプタ実コード化(計10メソッド超、持ち越し)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-20 07:00 UTC(フェーズ315: firestore-provider-adapter-design.md
  22節(upgraded_at・trial_end_notified_atグループ)を実コード化。
  `FirestoreUsageCounter`に4メソッド追加。コード変更あり、テスト781件〈新規8件〉・
  schema検証21件パス)
- フェーズ316(2026-10-20 14:00 UTC定例更新): フェーズ315の次回候補(2)「残る
  `trial_generation_count`・`trial_area_count`(23節)…の実Firestore接続アダプタ
  実コード化」を受け、firestore-provider-adapter-design.md 23.2節の設計を実コード化した。
  `increment_trial_generation_count`・`get_trial_generation_count`・
  `increment_trial_area_count`・`get_trial_area_count`の計4メソッドを
  `firestore_usage_counter_adapter.py`に新規実装した。19.3節と同種のread-modify-write
  競合対策として、既存の`increment()`と同じ「`transaction.get`→現在値に加算→
  `transaction.set`で全フィールドを書き戻す→`commit()`失敗時は`TransactionConflict`を
  捕捉してリトライ」というループを踏襲し、`trial_generation_count`は固定+1、
  `trial_area_count`は引数`area_count`を加算する点のみ異なる実装とした。いずれも
  トランザクション内で読み取った既存ドキュメントの全フィールドをベースに対象フィールドだけ
  更新してから書き戻すことで、23.3節が指摘した「他フィールド(`count`・
  `first_generation_notice_sent`等)を消さない」設計(design.md側の`merge=True`相当)を
  実コード側でも満たしている。テストを10件新規追加し、(1)未知ユーザーは0、
  (2)インクリメント後の値取得、(3)月次カウンタ(`count`)とは異なり月を越えても積み上がる
  (23.1節の契約)、(4)user_idごとに独立、(5)既存フィールド(`count`・
  `first_generation_notice_sent`)を消さない、(6)重複Webhook配信相当の競合でも
  内部リトライで取り落とさない(trial_generation_count側)、(7)`trial_area_count`の
  可変加算、(8)user_idごとに独立、(9)`trial_generation_count`と`trial_area_count`が
  互いを消さない、を確認した。回帰確認として`python3 -m unittest discover -s prototype
  -p "test_*.py"`(791件、新規10件含めて全件パス)・`python3 schema/validate_test_
  cases.py`(21件、変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)残る`payment_failure`系(24節)・
  `payment_suspension_owner_notified_at`グループ(25節)・`subscription_canceled_at`
  グループ・3種の`*_event_time`(26節、計10メソッド超)の実Firestore接続アダプタ
  実コード化、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-20 14:00 UTC(フェーズ316: firestore-provider-adapter-design.md
  23節(trial_generation_count・trial_area_countグループ)を実コード化。
  `FirestoreUsageCounter`に4メソッド追加。コード変更あり、テスト791件〈新規10件〉・
  schema検証21件パス)
- フェーズ317(2026-10-20 22:00 UTC定例更新): フェーズ316の次回候補(2)を受け、
  firestore-provider-adapter-design.md 24節(payment_failure_detected_at・
  payment_failure_reminder_sent_atグループ)を実コード化した。
  `set_payment_failure_detected_at`/`get_payment_failure_detected_at`/
  `clear_payment_failure_detected_at`・`set_payment_failure_reminder_sent_at`/
  `get_payment_failure_reminder_sent_at`/`clear_payment_failure_reminder_sent_at`の
  計6メソッドを`firestore_usage_counter_adapter.py`に新規実装した。24.2節の設計は
  `set(merge=True)`一発を想定していたが、本モジュール内の既存メソッド(例:
  `set_trial_end_notified_at`)が前提とする最小インターフェース(フェイクの
  `document.set(data)`はmerge引数を取らない)と揃えるため、「読んでから全フィールドを
  ベースに書き戻す」既存パターンで同じ契約(他フィールドを消さない)を満たす実装とした。
  `clear_*`は9節・22節と同じ`None`書き込みで表現した。テストを9件新規追加し、
  (1)未知ユーザーはNone、(2)設定後の取得、(3)複数回検知時は最新の検知時刻へ上書き
  (24.3節の契約、set_upgraded_at_if_unsetの「1回だけ」とは異なる)、(4)(5)clear後は
  None、(6)未知ユーザーのreminder_sent_atはNone、(7)復旧処理相当で両フィールドを
  同時clearしてもcount等の既存フィールドを消さない、(8)user_idごとに独立、を確認した。
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(800件、
  新規9件含めて全件パス)・`python3 schema/validate_test_cases.py`(21件、変更なし)を
  実行しいずれもパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)残る`payment_suspension_owner_notified_at`グループ(25節)・
  `subscription_canceled_at`グループ・3種の`*_event_time`(26節、計10メソッド超)の
  実Firestore接続アダプタ実コード化、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-20 22:00 UTC(フェーズ317: firestore-provider-adapter-design.md
  24節(payment_failure_detected_at・payment_failure_reminder_sent_atグループ)を
  実コード化。`FirestoreUsageCounter`に6メソッド追加。コード変更あり、テスト800件
  〈新規9件〉・schema検証21件パス)
- フェーズ318(2026-10-21 05:00 UTC定例更新): フェーズ317の次回候補(2)を受け、
  firestore-provider-adapter-design.md 25節(`payment_suspension_owner_notified_at`
  グループ)を実コード化した。`set_payment_suspension_owner_notified_at`/
  `get_payment_suspension_owner_notified_at`/`clear_payment_suspension_owner_
  notified_at`の計3メソッドを`firestore_usage_counter_adapter.py`に新規実装した。
  25.2節の設計コード例は`set(data, merge=True)`一発を想定していたが、24節と同じ
  理由(フェイクの`document.set(data)`がmerge引数を取らない)で、24節の各メソッドと
  揃えて「読んでから全フィールドをベースに書き戻す」既存パターンで同じ契約(他
  フィールドを消さない)を満たす実装とした。`clear_*`は9節・24節と同じ`None`書き込み
  で表現した。テストを6件新規追加し、(1)未知ユーザーはNone、(2)設定後の取得、
  (3)複数回通知時は最新の通知時刻へ上書き(25.3節の契約、payment_failure_reminder_
  sent_atと同様に重複Webhook配信を想定)、(4)clear後はNone、(5)復旧処理(invoice.
  payment_succeeded)相当でclearしてもpayment_failure_detected_at・count等の
  既存フィールドを消さない、(6)user_idごとに独立、を確認した。回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(806件、新規6件含めて
  全件パス)・`python3 schema/validate_test_cases.py`(21件、変更なし)を実行し
  いずれもパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)残る`subscription_canceled_at`グループ・3種の`*_event_time`(26節、設計はフェーズ
  310時点で完了済みだが実コード化は未着手)の実Firestore接続アダプタ実コード化、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-21 05:00 UTC(フェーズ318: firestore-provider-adapter-design.md
  25節(payment_suspension_owner_notified_atグループ)を実コード化。
  `FirestoreUsageCounter`に3メソッド追加。コード変更あり、テスト806件〈新規6件〉・
  schema検証21件パス)
- フェーズ319(2026-10-21 10:00 UTC定例更新): フェーズ318の次回候補(2)を受け、
  firestore-provider-adapter-design.md 26節(`subscription_canceled_at`グループ・
  3種の`*_event_time`)を実コード化した。`set_subscription_canceled_at`/
  `get_subscription_canceled_at`/`clear_subscription_canceled_at`(計3メソッド)・
  `set_subscription_state_event_time`/`get_subscription_state_event_time`・
  `set_payment_failure_state_event_time`/`get_payment_failure_state_event_time`・
  `set_subscription_updated_event_time`/`get_subscription_updated_event_time`
  (いずれも`clear_*`なし、計6メソッド)の計9メソッドを`firestore_usage_counter_
  adapter.py`に新規実装した。26.2節の設計コード例は`set(data, merge=True)`一発を
  想定していたが、24・25節と同じ理由(フェイクの`document.set(data)`がmerge引数を
  取らない)で、既存パターンと揃えて「読んでから全フィールドをベースに書き戻す」
  方式で同じ契約(他フィールドを消さない)を満たす実装とした。`clear_subscription_
  canceled_at`は9・24・25節と同じ`None`書き込みで表現し、3種の`*_event_time`は
  26.1節・26.3節の通り(stale判定はdispatch_stripe_event()側の責務で単調増加の
  比較にのみ使うため)Protocol定義自体に`clear_*`が存在せず、本アダプタも追加して
  いない。テストを11件新規追加し、`subscription_canceled_at`について(1)未知
  ユーザーはNone、(2)設定後の取得、(3)再契約後の再解約時は最新時刻へ上書き、
  (4)clear後はNone、(5)再契約によるclearでもcount・payment_suspension_owner_
  notified_at等の既存フィールドを消さない、(6)user_idごとに独立、を確認し、
  3種の`*_event_time`について(7)(8)(9)それぞれset→getの一致、(10)未知ユーザーは
  None、(11)3種が同一ドキュメント内で互いに独立したフィールドであることを確認した。
  これにより19〜26節で`cloud_function_webhook.py`内`UsageCounterProtocol`定義の
  全メソッド(26.3節で設計完了を確認済み)の実コード化が完了した。回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(817件、新規11件含めて
  全件パス)・`python3 schema/validate_test_cases.py`(21件、変更なし)を実行し
  いずれもパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)実Firestoreプロジェクト接続自体は引き続きオーナー承認待ちのため着手不可だが、
  `UsageCounterProtocol`以外の残Protocol(`FirstGenerationNoticeStoreProtocol`・
  `UserProfileStoreProtocol`等)の実コード化状況の棚卸し、(3)他venture・アイデア
  領域の前進。
- 最終更新: 2026-10-21 10:00 UTC(フェーズ319: firestore-provider-adapter-design.md
  26節(subscription_canceled_atグループ・3種の*_event_time、計9メソッド)を実コード化。
  これにより`UsageCounterProtocol`全メソッドの実コード化が完了。コード変更あり、
  テスト817件〈新規11件〉・schema検証21件パス)
- フェーズ320(2026-10-22 20:00 UTC定例更新、firestore-provider-adapter-design.md
  27節): 26節次回候補(2)を受け、kura-pasha・aircon-pasha・forklift-pasha・
  line-reservation-ai側の`UsageCounterProtocol`相当分の設計完了状況をcross-venture
  parity確認した。対象ギャップなしを確認。forklift-pashaの
  `fleet-operator-store-upgraded-canceled-firestore-adapter-design.md`の内容精査は
  簡易チェックに留まったため次回候補として残した。コード変更なし、テスト817件・
  schema検証21件いずれも変更なしでパス。
- 最終更新: 2026-10-23 10:00 UTC(フェーズ321: firestore-provider-adapter-design.md
  28節。フェーズ320で簡易チェックに留まっていたforklift-pashaの
  `fleet-operator-store-upgraded-canceled-firestore-adapter-design.md`の内容を実際に
  読み精査し、`upgraded_at`・`canceled_at`・`all_internal_ids`グループの設計が
  コード例付きで完了済みで横展開すべきギャップが見当たらないことを確認、フェーズ320の
  保留事項を解消した。コード変更なし、文書追加のみのため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(817件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)
  `UsageCounterProtocol`以外の残Protocol(`FirstGenerationNoticeStoreProtocol`・
  `UserProfileStoreProtocol`等)の実コード化状況の棚卸し、(3)他venture・アイデア
  領域の前進)
- フェーズ322(2026-10-23 20:00 UTC定例更新): フェーズ321の次回候補(2)を受け、
  `UsageCounterProtocol`以外の残Protocol(firestore-provider-adapter-design.md
  5〜16節・21節で設計済みの`UserProfileStoreProtocol`6グループ・
  `GymAreaConfigStoreProtocol`・`FirstGenerationNoticeStoreProtocol`)の
  実コード化状況を棚卸しした。`prototype/`内で`firestore`を参照するモジュールは
  `firestore_usage_counter_adapter.py`(および対応テスト)のみであることを
  `grep -rl firestore prototype/*.py`で確認し、`UsageCounterProtocol`
  (19・20・22〜28節、フェーズ319で完了)以外の8節分はいずれも設計のみで実アダプタ
  コードが0件という棚卸し結果を得た。単なる棚卸しに留めず、最も基盤的な5節
  (`UserProfileStoreProtocol`のgym_area_pairs・emailグループ、申込フォーム提出フロー
  が直接書き込む2フィールド)を実コード化した。`prototype/firestore_user_profile_
  adapter.py`に`FirestoreUserProfileStore`(`set_gym_area_pairs`/`get_gym_area_pairs`/
  `set_email`/`get_email`の4メソッド)を新規実装した。5.2節の設計コード例は
  `set(data, merge=True)`一発を想定していたが、19節以降で確立した理由(フェイクの
  `document.set(data)`がmerge引数を取らない)により、既存パターン(24〜28節)と揃えて
  「読んでから全フィールドをベースに書き戻す」方式で同じ契約(`user_profile/{user_id}`
  を共有する他グループのフィールドを消さない)を満たす実装とした。テストを8件新規
  作成し(`test_firestore_user_profile_adapter.py`)、(1)未知ユーザーの
  `get_gym_area_pairs`は`""`、(2)未知ユーザーの`get_email`は`None`
  (5.3節が設計した2メソッド間の型・デフォルト値の非対称性をそのまま確認)、(3)
  set→getの一致、(4)emailのset→getの一致、(5)再提出時は`gym_area_pairs`が全体
  上書きされる(3節の契約)、(6)`email`の書き込みが`gym_area_pairs`を消さない、(7)
  (merge安全性の直接検証)別グループが先に書き込んだ`stripe_customer_id`を
  `gym_area_pairs`の書き込みが消さない、(8)`user_id`ごとに独立、を確認した。回帰
  確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(825件、
  新規8件含めて全件パス)・`python3 schema/validate_test_cases.py`(21件、変更なし)を
  実行しいずれもパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)残る`UserProfileStoreProtocol`5グループ(Stripe顧客IDグループ・is_following+
  all_user_ids・blocked_but_billing_owner_notified_at系・plan・checkout_session_
  completed_event_time、6節・7節・9節・11節・13節)および`GymAreaConfigStoreProtocol`
  (15節)・`FirstGenerationNoticeStoreProtocol`(21節)の実コード化、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-23 20:00 UTC(フェーズ322: `UsageCounterProtocol`以外の残Protocol
  〈8節分〉の実コード化状況を棚卸しし、全節未着手であることを確認。その上で最も基盤的な
  5節(`UserProfileStoreProtocol`のgym_area_pairs・emailグループ)を実コード化。
  `FirestoreUserProfileStore`を新規実装。コード変更あり、テスト825件〈新規8件〉・
  schema検証21件パス)
- フェーズ323(2026-10-24 01:00 UTC定例更新): フェーズ322の次回候補(2)を受け、
  `UserProfileStoreProtocol`の次グループである6節(Stripe顧客IDグループ:
  `set_stripe_customer_id`/`get_stripe_customer_id`/`get_user_id_by_stripe_customer_id`
  の3メソッド)を実コード化した。`prototype/firestore_user_profile_adapter.py`の
  `FirestoreUserProfileStore`に当該3メソッドを追加し、`stripe_customer_index`
  コレクションへの逆引きドキュメント書き込みを新規実装した。6.3節の検討事項通り、
  `set_stripe_customer_id`実行時に旧`stripe_customer_id`を読み出し、付け替え(再紐付け)
  が起きた場合は`stripe_customer_index`側の旧エントリを削除してから新エントリを
  書き込む処理(`InMemoryUserProfileStore.set_stripe_customer_id`、フェーズ286追記の
  21節と対称)を実装した。設計6.2節のコード例は`WriteBatch`による一括コミットを
  想定していたが、本venture側の既存実装(5節の`FirestoreUserProfileStore`自体、
  および`firestore_usage_counter_adapter.py`)が一貫してバッチを使わない個別
  読み書き方式を採っているため、既存スタイルと揃えて`doc_ref.set()`・
  `self._stripe_index.document(...).set()`/`.delete()`の個別呼び出しで同じ契約
  (旧エントリの削除漏れがないこと)を満たす実装とした。テストを7件新規追加し、
  (1)未知ユーザーの`get_stripe_customer_id`は`None`、(2)未知`stripe_customer_id`の
  `get_user_id_by_stripe_customer_id`も`None`、(3)set→getの一致、(4)set時に逆引き
  エントリが作られること、(5)再紐付け時に旧エントリが削除され新エントリのみ有効に
  なること、(6)Stripe顧客ID書き込みが`gym_area_pairs`等の既存フィールドを消さない
  こと(5節とのmerge安全性)、(7)同一`stripe_customer_id`を2回書き込んでも冪等である
  こと、を確認した。回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(832件、新規7件含めて全件パス)・`python3 schema/validate_test_cases.py`
  (21件、変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)残る`UserProfileStoreProtocol`4グループ(is_following+
  all_user_ids・blocked_but_billing_owner_notified_at系・plan・checkout_session_
  completed_event_time、7節・9節・11節・13節)および`GymAreaConfigStoreProtocol`
  (15節)・`FirstGenerationNoticeStoreProtocol`(21節)の実コード化、(3)他venture・
  アイデア領域の前進。
- フェーズ324(2026-10-24 06:00 UTC定例更新): フェーズ323の次回候補(2)を受け、
  `UserProfileStoreProtocol`の次グループである7節(is_following+all_user_idsグループ:
  `set_is_following`/`get_is_following`/`all_user_ids`の3メソッド)を実コード化した。
  `prototype/firestore_user_profile_adapter.py`の`FirestoreUserProfileStore`に当該
  3メソッドを追加した。`set_is_following`/`get_is_following`は5節・6節と同じ既存実装
  スタイル(読んでから全フィールドをベースに書き戻す方式)で実装し、`all_user_ids`は
  設計7.2節・7.3節が確認した通り`user_profile`コレクション全件を`stream()`してドキュメント
  IDを列挙するだけでInMemory版の5辞書和集合と同じ集合になることを根拠に、単純な
  ジェネレータとして実装した。設計7.2節のコード例は接続エラー時にデフォルト値・空集合を
  返す`try/except`を想定していたが、本venture側の既存実装(5節・6節の`get_gym_area_pairs`
  等)が一貫して`try/except`を持たないスタイルを採っているため、既存スタイルと揃えて
  例外処理を追加しない実装とした(設計ドキュメントとの意図的な差分であり、次回以降に
  同種の既存実装スタイルとの差分が見つかった場合も同じ判断基準〈既存ファイル内の
  確立済みスタイルを優先〉で揃えること)。テストを6件新規追加し、(1)未知ユーザーの
  `get_is_following`は`True`(安全側デフォルト)、(2)set→getの一致、(3)
  `set_is_following`書き込みが`gym_area_pairs`等の既存フィールドを消さないこと、(4)
  空ストアの`all_user_ids`は空集合、(5)`gym_area_pairs`・`email`・`stripe_customer_id`・
  `is_following`のいずれか1つでも書き込まれたuser_idは全て`all_user_ids`に現れること
  (複数フィールドグループからの和集合であることの確認)、(6)同一user_idが複数フィールド
  グループに書き込まれても重複しないこと、を確認した。テスト用フェイク
  (`test_firestore_user_profile_adapter.py`の`_FakeCollection`)にも`stream()`メソッドと
  `_FakeSnapshot.id`属性を追加した。回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(838件、新規6件含めて全件パス)・`python3 schema/validate_
  test_cases.py`(21件、変更なし)を実行しいずれもパスすることを確認した(回帰なし)。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)残る`UserProfileStoreProtocol`3グループ(blocked_but_
  billing_owner_notified_at系・plan・checkout_session_completed_event_time、9節・11節・
  13節)および`GymAreaConfigStoreProtocol`(15節)・`FirstGenerationNoticeStoreProtocol`
  (21節)の実コード化、(3)他venture・アイデア領域の前進。
- フェーズ325(2026-10-24 07:00 UTC定例更新): フェーズ324の次回候補(2)を受け、
  `UserProfileStoreProtocol`の次グループである9節(blocked_but_billing_owner_notified_at
  グループ: `set_blocked_but_billing_owner_notified_at`/
  `get_blocked_but_billing_owner_notified_at`/
  `clear_blocked_but_billing_owner_notified_at`の3メソッド)を実コード化した。
  `prototype/firestore_user_profile_adapter.py`の`FirestoreUserProfileStore`に当該
  3メソッドを追加した。`set_*`/`get_*`は5節・6節・7節と同じ既存実装スタイル(読んでから
  全フィールドをベースに書き戻す方式、try/exceptを持たない)で実装し、`clear_*`は設計9.2節・
  9.3節の通り`None`を書き込むことで表現した(InMemory版の`pop`とget側の観測結果が一致する
  ことを9.3節で確認済み)。設計9.2節のコード例は接続エラー時に`None`を返す`try/except`を
  想定していたが、フェーズ324までに確立した「既存ファイル内の確立済みスタイルを優先する」
  判断基準に揃え、本フェーズでも例外処理を追加しない実装とした。テストを7件新規追加し、
  (1)未知ユーザーの`get_*`は`None`、(2)set→getの一致、(3)`clear_*`後は`None`に戻ること、
  (4)未知ユーザーへの`clear_*`はエラーにならずno-op相当であること、(5)
  `set_blocked_but_billing_owner_notified_at`書き込みが`gym_area_pairs`等の既存フィールドを
  消さないこと、(6)`clear_*`後も`email`等の既存フィールドが残ること、(7)本グループのみを
  書き込んだユーザーも`all_user_ids()`の和集合に現れること、を確認した。
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(845件、新規7件
  含めて全件パス)・`python3 schema/validate_test_cases.py`(21件、変更なし)を実行し
  いずれもパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント
  作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)残る
  `UserProfileStoreProtocol`2グループ(plan・checkout_session_completed_event_time、
  11節・13節)および`GymAreaConfigStoreProtocol`(15節)・`FirstGenerationNoticeStoreProtocol`
  (21節)の実コード化、(3)他venture・アイデア領域の前進。
- フェーズ326(2026-10-24 09:00 UTC定例更新): kura-pashaフェーズ261(2026-10-23 19:00 UTC)の
  申し送り(「course-set-pasha・forklift-pashaについても同種の記載漏れがないかは未確認」、
  forklift-pasha側は2026-10-24 07:00 UTCに是正済み)を受け、本venture側を棚卸しした。
  firestore-provider-adapter-design.md(18〜22行目「1. 背景」・98〜99行目「4. 残課題・
  次回候補」)が「実Firestoreプロジェクト・GCPアカウントの開設自体はpending-approval.md
  記載の承認待ち」と一貫して記述していたが、実際にはこの承認依頼自体がpending-approval.md
  に一度も独立したエントリとして記録されていなかった記載漏れであることが判明したため、
  新規に記録し(2026-10-24 09:00 UTC)、firestore-provider-adapter-design.mdにも是正の
  追記を行った。コード変更なし、回帰確認として`python3 -m unittest discover -s prototype
  -p "test_*.py"`(845件、変更なし)・`python3 schema/validate_test_cases.py`(21件、
  変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は本件自体がpending-approval.mdへの記録対象
  であり、記録済み。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を
  最優先、(2)残る`UserProfileStoreProtocol`2グループ(plan・checkout_session_completed_
  event_time、11節・13節)および`GymAreaConfigStoreProtocol`(15節)・
  `FirstGenerationNoticeStoreProtocol`(21節)の実コード化、(3)他venture・アイデア領域の前進。
- フェーズ327(2026-10-24 12:00 UTC定例更新): フェーズ326の次回候補(2)を受け、
  `UserProfileStoreProtocol`の残り2グループのうち設計11節(planグループ:
  `set_plan`/`get_plan`の2メソッド)を実コード化した。`prototype/
  firestore_user_profile_adapter.py`の`FirestoreUserProfileStore`に当該2メソッドを
  追加した。設計11.2節のコード例は`set({...}, merge=True)`一発を想定していたが、本
  アダプタのクラスdocstring(9行目)が既に明記している通りフェイクの`document.set(data)`
  がmerge引数を取らないため、5節・6節・7節・9節と同じ既存実装スタイル(読んでから全
  フィールドをベースに書き戻す方式、try/exceptを持たない)で実装した。設計11.3節が
  検討した「例外時に`None`を返す安全性」(呼び出し元`cloud_function_webhook.py`が`None`
  時に従来の一律`plan`引数へフォールバックする設計)は、本実装がそもそも例外を握り込まない
  既存スタイルのため直接の懸念にはならないが、Firestore接続エラー自体は`get()`呼び出しで
  例外として伝播する点は他グループと同一であることを確認した。テストを5件新規追加し、
  (1)未知ユーザーの`get_plan`は`None`、(2)set→getの一致、(3)再送信時に`plan`が完全に
  上書きされること、(4)`set_plan`書き込みが`gym_area_pairs`等の既存フィールドを消さない
  こと、(5)本グループのみを書き込んだユーザーも`all_user_ids()`の和集合に現れること、を
  確認した。回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (845→850件、新規5件含めて全件パス)・`python3 schema/validate_test_cases.py`(21件、
  変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)残る`UserProfileStoreProtocol`1グループ(checkout_session_completed_event_time、
  13節)および`GymAreaConfigStoreProtocol`(15節)・`FirstGenerationNoticeStoreProtocol`
  (21節)の実コード化、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-24 12:00 UTC(フェーズ327: `UserProfileStoreProtocol`planグループ
  〈`set_plan`/`get_plan`の2メソッド、設計11節〉を実コード化。既存スタイル(読んでから
  全フィールドをベースに書き戻す方式)で実装。テスト5件追加(845→850件)・schema検証
  21件〈変更なし〉いずれもパス)
- フェーズ328(2026-10-24 14:00 UTC定例更新): フェーズ327の次回候補(2)を受け、残る
  `UserProfileStoreProtocol`最後の1グループ(`checkout_session_completed_event_time`、
  設計13節)を実コード化した。`prototype/firestore_user_profile_adapter.py`の
  `FirestoreUserProfileStore`に`set_checkout_session_completed_event_time`/
  `get_checkout_session_completed_event_time`の2メソッドを、5節・6節・7節・9節・11節と
  同じ既存実装スタイル(読んでから全フィールドをベースに書き戻す方式)で追加した。これで
  `UserProfileStoreProtocol`全7グループ(基盤2フィールド・Stripe顧客IDグループ・
  is_following+all_user_idsグループ・blocked_but_billing_owner_notified_atグループ・
  planグループ・checkout_session_completed_event_timeグループ)の実コード化が完了した。
  テストを5件新規追加し、(1)未知ユーザーの`get_*`は`None`、(2)set→getの一致、
  (3)再送信時に完全に上書きされること、(4)本グループの書き込みが`plan`等の既存フィールドを
  消さないこと、(5)本グループのみを書き込んだユーザーも`all_user_ids()`の和集合に現れること、
  を確認した。firestore-provider-adapter-design.md 14節にも実コード化完了を反映して追記した。
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (850→855件、新規5件含めて全件パス)・`python3 schema/validate_test_cases.py`(21件、
  変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手(実Firestore
  プロジェクト接続・結合テスト)を最優先、(2)`GymAreaConfigStoreProtocol`(15節)・
  `FirstGenerationNoticeStoreProtocol`(21節)の実コード化、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-24 14:00 UTC(フェーズ328: `UserProfileStoreProtocol`
  checkout_session_completed_event_timeグループ〈2メソッド、設計13節〉を実コード化。
  これで同Protocol全7グループの実コード化が完了。テスト5件追加(850→855件)・schema検証
  21件〈変更なし〉いずれもパス)
- フェーズ329(2026-10-24 19:00 UTC定例更新): フェーズ328の次回候補(3)「他venture・
  アイデア領域の前進」に対応した。kura-pashaフェーズ262(2026-10-24 10:00 UTC)が
  Studio株式会社の不正アクセス事案(外部連携APIキー・復号鍵も漏えい対象)を踏まえて
  先行設計した「外部ベンダー侵害時の自社キー緊急ローテーション手順」の横展開先として
  申し送っていた本venture分に対応し、vendor-breach-key-rotation-runbook.mdを新規作成した。
  本venture固有の依存先キー一覧(LINEチャネルアクセストークン/シークレット・LINE
  Developers側LIFFアプリID〈checkout-initiation-flow-design.mdフェーズ98で採用したIDトークン
  検証方式に依存、aircon-pasha・forklift-pashaとは異なりLIFF依存である点を明記〉・Stripe
  シークレットキー/Webhook署名シークレット・LLM APIキー・GCPサービスアカウント鍵)と、
  検知→一次切断(LIFFアプリの予防的失効を含む)→再配線→不正利用痕跡確認→個人情報保護法
  対応との並走、という5段階の緊急対応手順ドラフトを整理した。実アカウント開設自体は
  引き続きオーナー承認待ち(pending-approval.md参照)のため、コード変更・実際のキー発行/
  失効は行っていない。回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(855件、変更なし)・`python3 schema/validate_test_cases.py`(21件、
  変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)残る`GymAreaConfigStoreProtocol`(15節)・`FirstGenerationNoticeStoreProtocol`
  (21節)の実コード化、(3)残る横展開対象(aircon-pasha・forklift-pasha・
  event-komiguai-pasha)への同種ランブック整理。
- 最終更新: 2026-10-24 19:00 UTC(フェーズ329: kura-pashaフェーズ262の横展開として
  外部ベンダー侵害時キー緊急ローテーション手順runbookを新規作成〈LIFFアプリID依存を
  明記〉。コード変更なし、テスト855件・schema検証21件いずれも変更なしでパス)
- フェーズ330(2026-10-25 01:00 UTC定例更新): フェーズ329の次回候補(2)「残る
  `GymAreaConfigStoreProtocol`(15節)・`FirstGenerationNoticeStoreProtocol`(21節)の
  実コード化」に着手した。まず`GymAreaConfigStoreProtocol`(15節、読み取り専用の
  `is_configured(user_id) -> bool`1メソッドのみ)を実コード化した。設計15.2節の方針通り、
  専用のドキュメント読み取りを別途行わず既存の`get_gym_area_pairs()`への委譲とすることで、
  `prototype/firestore_user_profile_adapter.py`の`FirestoreUserProfileStore`クラスに
  `is_configured()`を追加した(同一クラス・同一`user_profile/{user_id}`ドキュメントで
  `UserProfileStoreProtocol`と`GymAreaConfigStoreProtocol`の両方を満たす設計がそのまま
  成立することを実コードでも確認)。テスト3件を追加(unknown userは`False`、
  `set_gym_area_pairs()`後は`True`、`gym_area_pairs`以外のフィールドのみ設定時は
  `False`のままであることを検証)。firestore-provider-adapter-design.md 16節に
  実コード化済みである旨を追記した。残る`FirstGenerationNoticeStoreProtocol`(21節)の
  実コード化は次回候補とする。回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(855→858件、新規3件含めて全件パス)・`python3 schema/
  validate_test_cases.py`(21件、変更なし)を実行しいずれもパスすることを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)残る`FirstGenerationNoticeStoreProtocol`(21節)の実コード化、(3)残る横展開対象
  (aircon-pasha・forklift-pasha・event-komiguai-pasha)への同種ランブック整理、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-25 01:00 UTC(フェーズ330: `GymAreaConfigStoreProtocol.is_configured()`
  を`prototype/firestore_user_profile_adapter.py`に実コード化(get_gym_area_pairs()への
  委譲)。テスト3件追加(855→858件)、schema検証21件変更なしでいずれもパス)
- フェーズ331(2026-10-25 07:00 UTC定例更新): フェーズ330の次回候補(2)「残る
  `FirstGenerationNoticeStoreProtocol`(21節)の実コード化」に着手した。
  firestore-provider-adapter-design.md 21.2節の設計通り、`prototype/firestore_usage_
  counter_adapter.py`に`FirestoreFirstGenerationNoticeStore`クラス(`has_sent`/
  `mark_sent`の2メソッドのみ)を新規実装した。同ファイル内の既存`FirestoreUsageCounter`
  とは別クラスとしつつ、同じ`usage_counter/{user_id}`ドキュメントの
  `first_generation_notice_sent`フィールドを読み書きする薄いアダプタとし、21.1節の通り
  本venture本番コードの想定配線(`usage_counter`と`first_generation_notice_store`に
  同一インスタンスを渡す)では実際には`increment_and_mark_notice`に一本化され本クラスは
  呼ばれないことを踏まえつつ、両者に別インスタンスを渡す呼び出し経路・テストコードに備えた
  完全性のための実コード化として位置づけた。設計コード例は`set(..., merge=True)`を使う
  記述だったが、本モジュールの他メソッド群(24〜26節)と同じく、テスト用フェイク
  `_FakeDocumentRef.set()`がmerge引数を取らないため「読んでから全フィールドを書き戻す」
  方式に実装を合わせた(観測可能な振る舞いは設計と等価)。テスト5件を追加(unknown user→
  False、mark_sent後→True、他user_idへの非影響、`FirestoreUsageCounter`側が書き込んだ
  count等の既存フィールドを消さないこと、mark_sentの冪等性)。
  firestore-provider-adapter-design.md 21.4節に実コード化済みである旨を追記した。回帰確認
  として`python3 -m unittest discover -s prototype -p "test_*.py"`(858→863件、新規5件
  含めて全件パス)・`python3 schema/validate_test_cases.py`(21件、変更なし)を実行し
  いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部
  公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)`set_trial_start_at_if_unset`以降の残り全メソッド群(upgraded_at・trial_end_
  notified_at・trial_generation_count・trial_area_count・payment_failure系・
  subscription系、計10メソッド超)の実Firestore接続アダプタ設計(19.4節(2)・20.4節(2)・
  21.4節(1)から継続)、(3)残る横展開対象(aircon-pasha・forklift-pasha・
  event-komiguai-pasha)への同種ランブック整理、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-25 07:00 UTC(フェーズ331: `FirstGenerationNoticeStoreProtocol`
  〈has_sent/mark_sent〉を`prototype/firestore_usage_counter_adapter.py`の
  `FirestoreFirstGenerationNoticeStore`クラスとして実コード化。テスト5件追加
  (858→863件)、schema検証21件変更なしでいずれもパス)
- フェーズ332(2026-10-25 13:00 UTC定例更新): フェーズ331の次回候補(2)「`set_trial_
  start_at_if_unset`以降の残り全メソッド群(upgraded_at・trial_end_notified_at・
  trial_generation_count・trial_area_count・payment_failure系・subscription系、計10
  メソッド超)の実Firestore接続アダプタ設計」に着手しようとしたところ、実際には
  `prototype/firestore_usage_counter_adapter.py`を`grep -n "def "`で直接確認した結果、
  この6グループすべて(`set_upgraded_at_if_unset`/`get_upgraded_at`・
  `set_trial_end_notified_at`/`get_trial_end_notified_at`・
  `increment_trial_generation_count`/`get_trial_generation_count`・
  `increment_trial_area_count`/`get_trial_area_count`・`payment_failure_detected_at`系
  3メソッド・`payment_failure_reminder_sent_at`系3メソッド・
  `payment_suspension_owner_notified_at`系3メソッド・`subscription_canceled_at`系3
  メソッド・3種の`*_event_time`系、計24メソッド)が既に実コード化済みであり、フェーズ331
  時点の次回候補記載が古い状態を指していた(設計自体は firestore-provider-adapter-
  design.md 22〜26節でフェーズ305〜310にかけて完了済みであり、その後の実コード化作業の
  進捗がフェーズ331の次回候補欄に反映されていなかった)ことを発見した。これにより
  `UsageCounterProtocol`・`FirstGenerationNoticeStoreProtocol`に加え、同じ`grep`手法で
  `prototype/firestore_user_profile_adapter.py`も確認したところ`UserProfileStoreProtocol`
  (5〜16節、`set_gym_area_pairs`から`all_user_ids`まで計17メソッド)も既に全メソッド
  実コード化済みであることを確認した。すなわち本venture全3 Protocol(`UserProfileStore
  Protocol`・`UsageCounterProtocol`・`FirstGenerationNoticeStoreProtocol`)の実コード化
  (テスト用フェイクFirestoreクライアントに対する実装)は全メソッドで完了しており、残るのは
  実際のGCP Firestoreプロジェクトへの接続自体(pending-approval.md 2026-09-27 03:00 UTC
  で記録済み、オーナー承認待ちのため引き続き着手不可)のみであることが確定した。コード変更
  なし(ドキュメント訂正のみ)。回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(863件、変更なし)・`python3 schema/validate_test_cases.py`(21件、
  変更なし)を実行しいずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項(実Firestoreプロジェクト接続)がオーナーから承認された場合は
  その着手を最優先、(2)全Protocol実コード化完了を踏まえ、kura-pasha・aircon-pasha・
  forklift-pasha・line-reservation-ai側で同種Protocol全メソッドの実コード化(設計だけで
  なく実コードの存在)が完了しているかの横断grep確認(本フェーズと同じ手法)、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-25 13:00 UTC(フェーズ332: フェーズ331次回候補が指していた
  `UsageCounterProtocol`残りメソッド群の実コード化は、grep確認により既に完了済みだった
  古い記載であることを発見・是正。`UserProfileStoreProtocol`も含め本venture全Protocolの
  実コード化が完了済みであることを確定。コード変更なし、テスト863件・schema検証21件
  いずれも変更なしでパス)
- フェーズ333(2026-10-25 18:00 UTC定例更新): kura-pashaフェーズ263
  (runtime-dependency-switching-design.md 6節)・aircon-pashaフェーズ343(同5節)の
  次回候補「残る2venture(course-set-pasha・forklift-pasha・line-reservation-ai)側の
  同ファイル4節への横展開」を受け、本venture(course-set-pasha)に適用した。
  runtime-dependency-switching-design.md 5節として新規追記し、`_firestore_enabled()`が
  真であるにもかかわらず実Firestoreクライアント構築(`firestore_sdk.Client()`・各
  Firestoreアダプタの初期化)が失敗するケースについて、ログ出力の上で例外を再raiseする
  (InMemoryへの自動フォールバックは禁止)という既出2venture共通の方針を本venture固有の
  8エントリポイント(webhook・checkout・portal・Stripe webhook・申込フォーム・ライフ
  サイクル通知系5つ)向けに具体化した。本venture固有の補足として、checkout側・portal側が
  別プロセスでFirestoreコレクションを共有する構成(3.2節)であるため、片方だけが
  InMemoryへ自動フォールバックするとstripe_customer_id引き継ぎの既知の限界(1節)が
  「解消されたはず」の後で静かに再発するリスクを明記した。コード変更なし(設計文書追記
  のみ)、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (863件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)を
  実行しいずれもパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項(実Firestoreプロジェクト接続)がオーナーから承認された場合は
  その着手を最優先、(2)本方針の残る横展開先(forklift-pasha・line-reservation-ai)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-25 18:00 UTC(フェーズ333: runtime-dependency-switching-design.md
  5節として、kura-pasha・aircon-pasha共通の「ログ+re-raise、InMemory自動フォールバック
  禁止」方針を本venture固有の8エントリポイント向けに具体化。コード変更なし、テスト863件・
  schema検証21件いずれも変更なしでパス)
- フェーズ334(2026-10-26 11:00 UTC定例更新): フェーズ333の次回候補(2)「本方針の
  残る横展開先(forklift-pasha・line-reservation-ai)」は本venture側の作業範囲外
  (他venture側ファイルへの追記)のため対象外とし、代わりにcloud-monitoring-alert-
  policy-design.md 4節が「スコープ外・次回以降の課題」として残していた「aircon-pasha・
  kura-pasha側で同種の意図分類機能を実装する場合の本設計の横展開検討」の棚卸しを行った。
  `grep`でaircon-pasha(フェーズ261、2026-09-25)・kura-pashaの両`cloud-monitoring-
  alert-policy-design.md`を確認した結果、両venture側で既に`chatbot_intent_
  classification_failure_count`系の指標・アラートポリシー設計が完了済みであることを
  確認し、本venture側ファイルの該当bullet を「解消」に更新した。棚卸しの過程で、
  kura-pasha側ファイル(15〜19行目)が「aircon-pasha・course-set-pasha・
  line-reservation-aiの既存指標名を確認したところ、いずれも同一名を使っており」と
  記述している一方、line-reservation-ai自身の同名ファイル(15〜17行目・100〜101行目)
  は「本ventureにはそれに相当する意図分類の仕組みがなく...新設するかどうかは未検討」と
  明記しており、line-reservation-aiが同名指標を既に使っているとするkura-pasha側の記述が
  事実と異なることを発見した。この是正はkura-pasha側ファイルの修正であり本venture側の
  作業範囲外のため、コード・他venture側ファイルへの変更は行わず、次回以降のkura-pasha側
  棚卸し候補として申し送るのみとした。コード変更なし、回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(863件、変更なし)・`python3
  schema/validate_test_cases.py`(21件、変更なし)を実行しいずれもパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実Firestoreプロジェクト接続)がオーナーから承認された場合は
  その着手を最優先、(2)kura-pasha側cloud-monitoring-alert-policy-design.md 15〜19行目の
  line-reservation-aiに関する記述の是正(本フェーズで発見、kura-pasha側の作業)、
  (3)本方針(runtime-dependency-switching-design.md 5節)の残る横展開先
  (forklift-pasha・line-reservation-ai)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-26 11:00 UTC(フェーズ334: cloud-monitoring-alert-policy-design.md
  4節の「aircon-pasha・kura-pasha側への横展開検討」を棚卸しし、両venture側で既に対応
  済みであることを確認して「解消」に更新。棚卸し中にkura-pasha側ファイルのline-
  reservation-aiに関する記述誤り(未実装の指標を実装済みと誤記)を発見し、次回候補として
  申し送り。コード変更なし、テスト863件・schema検証21件いずれも変更なしでパス)
- フェーズ335(2026-10-26 14:00 UTC定例更新): aircon-pashaフェーズ344
  (2026-10-26 06:00 UTC)が「forklift-pashaフェーズ192の『kura-pasha・aircon-pasha・
  course-set-pasha・forklift-pashaの4venture全てに揃った』という記載は、本venture
  (course-set-pasha)分について不正確だった」と指摘していた件を確認した。実際に本venture
  側のcloud-monitoring-alert-policy-design.mdを確認したところ、1〜4節(意図分類失敗
  アラート)のみが存在し、Firestoreランタイム依存構築失敗アラート(kura-pashaフェーズ
  265・aircon-pashaフェーズ344・forklift-pashaフェーズ192と同型)は未定義であることを
  確認し、aircon-pasha側の指摘が正確であったことを裏付けた。runtime-dependency-
  switching-design.md 5節(フェーズ333)で既に確定済みの「ログ+re-raise、InMemory自動
  フォールバック禁止」方針を検知するためのログベース指標(`course_set_pasha_firestore_
  runtime_dependency_construction_failure_count`)・アラートポリシーを5節として新規
  設計し、ギャップを解消した。これにより5venture(kura-pasha・aircon-pasha・
  course-set-pasha・forklift-pasha・line-reservation-ai)全てにFirestoreランタイム
  依存構築失敗アラート設計が揃った。コード変更なし、回帰確認として`python3 -m unittest
  discover -s prototype -p "test_*.py"`(863件、変更なし)・`python3 schema/validate_
  test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパスすることを確認した
  (回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実Firestoreプロジェクト接続)がオーナーから承認された場合は
  その着手を最優先、(2)5.1節のログ出力側`.py`実装への`event`フィールド構造化反映
  (実`google-cloud-firestore`導入とセットの結合実装フェーズに持ち越し)、(3)kura-pasha側
  cloud-monitoring-alert-policy-design.md 15〜19行目のline-reservation-aiに関する記述誤り
  の是正(フェーズ334で発見、kura-pasha側の作業として申し送り継続)、(4)他venture・
  アイデア領域の前進。
- フェーズ336(2026-10-27 06:00 UTC定例更新): フェーズ335の次回候補(3)を棚卸しした。
  kura-pasha/cloud-monitoring-alert-policy-design.md 1節を確認したところ、
  kura-pashaフェーズ267(2026-10-26 12:05 UTC、本venture側フェーズ335の14:06 UTCより
  前)で既に「line-reservation-aiが同一指標名を使用済み」という誤記が是正され、比較対象が
  aircon-pasha・course-set-pashaの2ventureに訂正済みであることを確認した。つまり次回候補(3)
  は、フェーズ335作成時点で既に解消済みだった事項を未解消として申し送ってしまっていた
  陳腐化記載であったと判明したため、本行で解消済みに訂正する(kura-pasha側ファイルへの
  直接書き込みは越権のため行わず、本venture側の記載のみ是正)。コード変更なし、回帰確認
  として`python3 -m unittest discover -s prototype -p "test_*.py"`(863件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実Firestoreプロジェクト接続)がオーナーから承認された場合は
  その着手を最優先、(2)5.1節のログ出力側`.py`実装への`event`フィールド構造化反映
  (実`google-cloud-firestore`導入とセットの結合実装フェーズに持ち越し)、(3)本方針
  (runtime-dependency-switching-design.md 5節)の残る横展開先の確認、(4)他venture・
  アイデア領域の前進。
- フェーズ337(2026-10-27 12:00 UTC定例更新): フェーズ336の次回候補(3)「本方針
  (runtime-dependency-switching-design.md 5節)の残る横展開先の確認」を棚卸しした。
  line-reservation-ai/runtime-dependency-switching-design.md(フェーズ続き347、
  2026-10-25 22:00 UTC)を確認したところ、同venture側で本venture固有の3エントリ
  ポイント(checkout_session・conversation_event_processor_assembly・stripe_
  webhook_entry_point)向けに5節が既に新規設計され、「これで5venture(kura-pasha・
  aircon-pasha・course-set-pasha・forklift-pasha・line-reservation-ai)全てへの
  『ログ+re-raise、InMemory自動フォールバック禁止』方針の横展開が完了した」と明記
  されていることを確認した。forklift-pasha側(フェーズ191、同ファイル5節)も確認し、
  同様に横展開済みであることを確認した。したがって次回候補(3)は本フェーズ時点で
  既に全venture完了済みであり、本venture側からの追加対応は不要と結論し、残課題から
  クローズする。他venture側ファイルへの変更は行っていない(確認のみ)。コード変更
  なし、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (863件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)を
  実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-
  approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実Firestoreプロジェクト接続)がオーナーから承認された
  場合はその着手を最優先、(2)5.1節のログ出力側`.py`実装への`event`フィールド構造化
  反映(実`google-cloud-firestore`導入とセットの結合実装フェーズに持ち越し、残る唯一
  の机上対応可能な残課題)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-27 12:00 UTC(フェーズ337: runtime-dependency-switching-design.md
  5節の横展開先確認を棚卸しし、line-reservation-ai・forklift-pasha双方で既に完了
  済みであることを確認してクローズ。コード変更なし、テスト863件・schema検証21件
  いずれも変更なしでパス)
- フェーズ338(2026-10-27 14:00 UTC定例更新、本節は本来この時点で追記されるべき
  だったが、README.md側への反映が漏れていたためフェーズ339で遅れて追記): aircon-
  pashaフェーズ347が次回候補として残した「course-set-pasha側にも同種の欠落(依存
  構築失敗時のmain()側レスポンス未設計)が無いかの確認」に対応し、application-
  form-submission-http-entry-point-design.mdが`get_application_form_submission_
  runtime_dependencies()`自体の失敗時レスポンスを未定義のままにしていた同種の欠落を
  確認した。firestore-runtime-dependency-failure-form-submission-response-design.md
  として新規設計し(既存401/400と同じ`{"ok", "error"}`の2キーJSON形状で503を返す
  方針、GAS側`UrlFetchApp.fetch()`に自動リトライが無いことを踏まえた指数バックオフ
  リトライを対応方針とした)、同ファイル6節に対応済みの注記を追記した。コード変更
  なし(設計文書のみ)、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(863件、変更なし)・`python3 schema/validate_test_cases.py`(21件、
  変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実Firestoreプロジェクト接続)がオーナーから承認された
  場合、本設計の`.py`実装への反映・GAS側リトライループのgas-script-draft.mdへの
  追記から着手、(2)5.1節のログ出力側`.py`実装への`event`フィールド構造化反映(実
  `google-cloud-firestore`導入とセットの結合実装フェーズに持ち越し)、(3)他venture・
  アイデア領域の前進。
- フェーズ339(2026-10-27 18:00 UTC定例更新): フェーズ338完了時点でのREADME.md
  未反映を発見し、上記エントリとして遅れて追記した(本フェーズ自身の発見)。他の
  ファイルへの変更は行っていない。コード変更なし、回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(863件、変更なし)・`python3
  schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパス
  することを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実Firestoreプロジェクト接続)がオーナーから承認された
  場合はその着手を最優先、(2)5.1節のログ出力側`.py`実装への`event`フィールド構造化
  反映(実`google-cloud-firestore`導入とセットの結合実装フェーズに持ち越し)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-27 18:00 UTC(フェーズ339: フェーズ338のREADME.md反映漏れを
  是正。コード変更なし、全863件・schema検証21件いずれも変更なしでパス)
- フェーズ340(2026-10-28 03:00 UTC定例更新): line-reservation-aiフェーズ続き357
  (2026-10-28 02:00 UTC)からの申し送り「course-set-pasha・forklift-pasha側での
  同種のretry_config横断確認」(申し送り元: aircon-pashaフェーズ349〜350)に対応した。
  本ventureのCloud Schedulerジョブを棚卸しした結果、`trial_end_scheduler`・
  `payment_failure_reminder_scheduler`はいずれも日次1回で自然に再試行される冪等設計
  のため対応不要(kura-pasha・line-reservation-aiと同じ結論)だが、
  data-retention-policy.md「削除の実行方法(MVP)」節が定める削除候補の最終確認〜
  削除実行の月次バッチは、aircon-pashaのdeletion-candidate-final-confirmation-
  scheduler-design.mdと同種・同頻度のジョブであり`retry_config`の設定価値がある
  と判断した。aircon-pashaの確定値(`retry_count: 5`、指数バックオフ300秒〜3600秒、
  `max_doublings: 3`)をそのまま採用する方針を
  stripe-cancellation-deletion-candidate-trigger-design.md 5節として新規追記した。
  本バッチ自体の実装(Cloud Scheduler構築)は実Firestore/実Stripe接続後の課題として
  既に保留中のため、本フェーズは設計文書の追記のみでコード変更は行っていない。
  forklift-pasha側への同種確認は本venture側からは申し送るに留め、直接の書き込みは
  行っていない。回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(863件、変更なし)・`python3 schema/validate_test_cases.py`
  (21件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生して
  いないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実Firestoreプロジェクト接続)がオーナーから承認された
  場合はその着手を最優先、(2)5.1節のログ出力側`.py`実装への`event`フィールド構造化
  反映(実`google-cloud-firestore`導入とセットの結合実装フェーズに持ち越し)、
  (3)forklift-pasha側でのretry_config横断確認の着手状況の確認(未着手なら申し送り
  を維持)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-28 03:00 UTC(フェーズ340: 詳細は上記。削除候補最終確認〜削除
  実行の月次バッチにretry_config設定の価値があると判断し、aircon-pashaの確定値を
  採用する方針をstripe-cancellation-deletion-candidate-trigger-design.md 5節に
  新規追記。コード変更なし、全863件・schema検証21件いずれも変更なしでパス)
- フェーズ341(2026-10-30 01:00 UTC定例更新): フェーズ338(firestore-runtime-
  dependency-failure-form-submission-response-design.md)が残課題6節で「GAS側
  リトライループの`gas-script-draft.md`への追記は、実Firestore導入・Googleフォーム+
  GAS Webhook自体の結合実装フェーズ(承認後)とセットで着手する」としていた点を
  見直した。本リトライループはApps Scriptの**コードテキスト草案**(本リポジトリ内で
  実行・デプロイを一切伴わない)への追記であり、実Firestore接続や実Googleフォーム
  作成とは独立して机上で前倒し可能と判断し、`gas-script-draft.md`の`onFormSubmit`
  コード草案に503(Firestoreランタイム依存構築失敗)専用のリトライループ
  (最大3回、`Utilities.sleep()`による指数バックオフ1秒→2秒→4秒)を追記した。
  401(シークレット不一致)・400(入力検証エラー)はリトライしても結果が変わらない
  ため明示的にリトライ対象から除外し、503のみを対象とする条件分岐とした。
  firestore-runtime-dependency-failure-form-submission-response-design.md 6節にも
  前倒し実施済みであることを追記した。コード変更なし(GASテキスト草案・設計文書の
  更新のみ、`prototype/`配下の`.py`には変更なし)、回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(863件、変更なし)・`python3
  schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパス
  することを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし
  (実Googleフォーム作成・GASデプロイ自体は既存の承認待ち事項の範囲内で変更なし)。
  次回候補: (1)承認待ち事項(実Firestoreプロジェクト・Googleフォーム+GAS Webhook
  自体の承認)がオーナーから承認された場合はその着手を最優先、(2)5.1節のログ出力側
  `.py`実装への`event`フィールド構造化反映(実`google-cloud-firestore`導入とセットの
  結合実装フェーズに持ち越し)、(3)質問文の部分一致マッピングが脆弱な点(gas-script-
  draft.md残課題1点目)の実デプロイ時最終確定、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-30 01:00 UTC(フェーズ341: 詳細は上記。gas-script-draft.mdの
  `onFormSubmit`コード草案に503専用の最大3回・指数バックオフリトライループを追記し、
  firestore-runtime-dependency-failure-form-submission-response-design.md 6節の
  残課題を前倒し解消。コード変更なし、全863件・schema検証21件いずれも変更なしでパス)
- フェーズ342(2026-10-30 20:00 UTC定例更新): フェーズ341の次回候補(3)「質問文の
  部分一致マッピングが脆弱な点(gas-script-draft.md残課題1点目)」について、マッピング
  文字列自体の確定(実デプロイ時にフォーム項目の文言を最終確定させる必要がある)は
  承認後の着手事項のままだが、取りこぼしに気付ける検知だけは実デプロイ・実Firestore
  導入と独立して机上で前倒し可能と判断した。`gas-script-draft.md`の`onFormSubmit`
  コード草案に、3つのキーワード(「ジム名」「メールアドレス」「連携コード」)のいずれ
  にも一致しない設問があった場合に`console.warn()`でその質問文をログへ出力する検知
  コードを追記した。これにより実デプロイ後にフォーム側の質問文言が変更された場合も、
  Apps Script実行ログ上で取りこぼしに気付けるようになる(マッピング文字列自体の自動
  修正は行わず、検知のみ。取りこぼした場合は手動でマッピング文字列を更新する運用を
  想定)。gas-script-draft.md残課題にも前倒し実施済みであることを追記した。コード
  変更なし(GASテキスト草案・設計文書の更新のみ、`prototype/`配下の`.py`には変更
  なし)、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (863件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)を
  実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-
  approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実Firestoreプロジェクト・Googleフォーム+GAS Webhook
  自体の承認)がオーナーから承認された場合はその着手を最優先、(2)5.1節のログ出力側
  `.py`実装への`event`フィールド構造化反映(実`google-cloud-firestore`導入とセットの
  結合実装フェーズに持ち越し)、(3)GAS実行失敗(401/400等)をオーナーへ能動的に通知
  する経路(`MailApp.sendEmail()`等)の検討、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-30 20:00 UTC(フェーズ342: 詳細は上記。gas-script-draft.mdの
  `onFormSubmit`コード草案に、3キーワードいずれにも一致しない設問を検知する
  `console.warn()`ログを追記し、質問文言変更時の取りこぼしに気付けるようにした。
  コード変更なし、全863件・schema検証21件いずれも変更なしでパス)
- フェーズ343(2026-10-31 10:00 UTC定例更新): aircon-pasha/line-price-revision-2026-
  check.md(フェーズ352)が発見し、kura-pasha(フェーズ273)に横展開済みの訂正
  「LINE Reply API(応答メッセージ)は課金・無料メッセージ通数カウントのいずれも対象外」
  について、本venture側でもPush API呼び出しの有無を個別確認した。
  `prototype/cloud_function_webhook.py`を確認し、生成完了報告を含むユーザーからの
  Webhookイベントへの返信はすべて`_reply_with_retry()`(Reply API)のみで送信されて
  いることを確認し、line-price-revision-2026-check.mdの既存見積もり(月30〜300通)の
  最大構成要素が通数カウント対象外であることを明らかにした。加えて本venture固有のPush
  API呼び出し経路として、サブスク解約通知・決済復旧通知(各2箇所)・決済失敗リマインド
  (日次バッチ)・トライアル終了通知(日次バッチ)・決済停止運営者通知・利用制限中決済
  継続異常検知運営者通知・削除候補最終確認(月次バッチ)・チャットボットエスカレーション
  通知の9箇所(8ファイル)を洗い出し、いずれも低頻度バッチまたは個別イベント通知に限られ
  無料枠(30,000通/月)に対し無視できる規模であることを確認した(line-price-revision-
  2026-check.mdに追記)。既存の影響評価結論(料金プラン設計の前提を見直す必要なし)自体
  に変更はないが、根拠を強化した。design変更・コード変更なし、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(863件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)line-reservation-aiへの同種確認の横展開(aircon-pasha・kura-pasha側次回候補にも
  同一内容が残るため、着手前に重複対応を避けること)、(3)フェーズ342次回候補(3)
  「GAS実行失敗をオーナーへ能動的に通知する経路の検討」、(4)他venture・アイデア領域の
  前進。
- 最終更新: 2026-10-31 10:00 UTC(フェーズ343: 詳細は上記。line-price-revision-2026-
  check.mdに追記し、生成完了報告の返信がReply APIのみで送信され通数カウント対象外である
  ことを確認、本venture固有のPush API経路9箇所を洗い出し無視できる規模であることを確認。
  コード変更なし、全863件・schema検証21件いずれも変更なしでパス)
- フェーズ344(2026-10-31 23:00 UTC定例更新): フェーズ342の残課題(3)「GAS実行失敗
  (401/400等)をオーナーへ能動的に通知する経路の検討」に対応し、gas-script-draft.mdに
  `MailApp.sendEmail()`によるオーナー通知のテキスト草案を追記した。Cloud Functions側の
  障害時にフォーム送信が短時間に連続失敗しても同内容メールが乱発しないよう、スクリプト
  プロパティに前回送信時刻を記録する30分クールダウンを設け、メール本文には`statusCode`・
  `responseBody`・送信時刻のみを含め申込者の個人情報は含めない設計とした
  (third-party-personal-info-inclusion-handling-design.mdの既存方針を踏襲)。送信先は
  `OWNER_NOTIFICATION_EMAIL`をスクリプト プロパティとして新設しハードコードしない方針。
  本コードもGoogleフォーム・GASプロジェクトのデプロイ(承認待ち事項2)が承認されて初めて
  貼り付け・設定できるテキスト草案であり、本フェーズでは実行・デプロイ・実際のメール送信は
  一切行っていない。コード変更なし(本リポジトリ内のPython実装には影響しない)、回帰確認
  として`python3 -m unittest discover -s prototype -p "test_*.py"`(863件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし(既存の承認
  待ち事項2の範囲内で扱う)。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)フェーズ343次回候補(2)「line-reservation-aiへの同種確認の横展開」は、line-
  reservation-ai側フェーズ続き360(2026-10-31 16:00 UTC)で既に対応済み(本venture
  とは異なり全件push API方式のため当該訂正の対象外と結論)であることを確認したため、
  完了として扱う、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-31 23:00 UTC(フェーズ344: 詳細は上記。gas-script-draft.mdに
  GAS実行失敗時のオーナー通知〈MailApp.sendEmail()、30分クールダウン付き〉のテキスト
  草案を追記。コード変更なし、全863件・schema検証21件いずれも変更なしでパス)
- フェーズ345(2026-11-01 14:00 UTC定例更新): forklift-pashaフェーズ200が発見した
  「tone-and-manner-guideline.mdの謝罪表現方針記述と実装の不一致」(kura-pashaの
  `PAYMENT_RECOVERED_MESSAGE`相当文言が、方針上「決済関連の通知は謝罪表現を含めない」
  としながら実際には謝意を含んでいた事例)の横展開確認を本venture側でも実施した。
  `prototype/payment_recovery_notification.py`を確認したところ、本ventureの
  `PAYMENT_RECOVERED_MESSAGE`(猶予期間明けの一時停止状態から実際に復旧した場合の通知)
  にも同様に「ご不便をおかけしました。」という軽い謝意が含まれており、tone-and-manner-
  guideline.mdの当初記述(「決済関連の通知は謝罪表現を含めない」という一律の表現)は
  不正確であったことを確認した。一方、forklift-pashaが整理した精緻化基準(謝罪の要否を
  決済失敗の原因ではなく、生成機能が実際に一時停止していた期間が生じたか否かで判断する)
  を本venture固有の実装に当てはめると、生成が実際には止まっていなかった猶予期間中の
  通知(`PAYMENT_CONFIRMED_IN_GRACE_MESSAGE`)は謝罪を含まず、実際に止まっていた
  期間を経て復旧した通知(`PAYMENT_RECOVERED_MESSAGE`)のみ謝罪を含むという既存の
  分岐設計が、まさにこの精緻化基準どおりであることを確認した。よって実装の変更は不要
  と判断し、tone-and-manner-guideline.md「謝罪表現の使いどころ」節の記述のみを
  精緻化基準に合わせて訂正した。コード変更なし、回帰確認として`python3 -m unittest
  discover -s prototype -p "test_*.py"`(863件、変更なし)・`python3
  schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパスする
  ことを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)同種の謝罪表現方針記述と実装の不一致がaircon-pasha・event-komiguai-pasha・
  oshien-pasha・line-reservation-ai側にも残っていないかの横展開確認(未着手)、
  (3)他venture・アイデア領域の前進。
- フェーズ346(2026-11-01 19:00 UTC定例更新): フェーズ345の次回候補(2)に対応し、
  aircon-pasha・event-komiguai-pasha・oshien-pasha・line-reservation-aiの4venture
  について謝罪表現方針記述と実装の不一致の横展開確認を実施した
  (apology-tone-horizontal-check-result.md新規作成)。aircon-pashaは両文言とも
  謝罪語を含まず(本venture基準よりさらに厳格)是正不要、event-komiguai-pashaは
  サブスク決済失敗→制限モード→復旧という本検証対象の構造自体を持たないため対象外、
  oshien-pashaはtone-and-manner-guideline.md自体が未作成で方針記述と実装の不一致を
  検出できる状態になく別種のギャップとして申し送りのみ、line-reservation-aiは
  `_MESSAGE_PAYMENT_CONFIRMED_IN_GRACE`(予約受付が止まっていない猶予期間中の決済確認
  文言)に「お手数をおかけし、誠に申し訳ございませんでした」等の謝罪語が残っている
  不一致を発見したが、決済の手間自体への軽い謝意である可能性もあり本venture側からの
  一方的な修正は行わず、line-reservation-ai自身の次回フェーズでの判断に委ねることとして
  申し送り事項として記録した。本venture自身のコード・設計文書の変更は発生していない。
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(863件、変更なし)・`python3 schema/validate_test_cases.py`
  (21件、変更なし)いずれもパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)line-reservation-ai自身の今後のフェーズでの`_MESSAGE_PAYMENT_CONFIRMED_IN_GRACE`
  謝罪語要否の判断・是正(申し送り済み、本venture側では未着手のまま)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-01 19:00 UTC(フェーズ346: 詳細は上記。aircon-pasha・
  event-komiguai-pasha・oshien-pasha・line-reservation-aiへの謝罪表現方針横展開確認を
  実施し、line-reservation-aiに不一致を発見して申し送り、他3ventureは是正不要/対象外と
  判断。コード変更なし。テスト863件・schema検証21件いずれも変更なしでパス)
- フェーズ347(2026-11-01 20:00 UTC定例更新): フェーズ346次回候補(2)の棚卸しを実施した。
  line-reservation-ai側を確認したところ、申し送り済みの`_MESSAGE_PAYMENT_CONFIRMED_IN_GRACE`
  謝罪語要否の判断・是正は同venture側で既に対応済み(フェーズ続き363、
  grace-period-apology-intensity-fix.md)であり、formal文言を実害の小さい場面向けに
  軽量化のうえテストで固定されていることを確認した。よって本venture側の次回候補(2)は
  完了として扱い、次回候補から除去する。本venture自身のコード・設計文書の変更は
  発生していない。回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(863件、変更なし)・`python3 schema/validate_test_cases.py`(21件、
  変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)他venture・アイデア領域の前進。
- 最終更新: 2026-11-01 20:00 UTC(フェーズ347: 詳細は上記。line-reservation-aiが
  `_MESSAGE_PAYMENT_CONFIRMED_IN_GRACE`謝罪語是正を既に完了済みであることを確認し、
  次回候補から除去。コード変更なし。テスト863件・schema検証21件いずれも変更なしでパス)
- フェーズ348(2026-11-03 01:00 UTC定例更新): subscription-updated-event-order-guard-design.md
  が次回候補として残した「launch-readiness-checklist.mdとpending-approval.mdの記載齟齬の
  定期棚卸し」に対応し、launch-readiness-checklist.mdの承認待ち事項1〜5をpending-approval.md
  全体(本venture名での再検索)と突き合わせた。2026-10-24 09:00 UTC記載の「GCPプロジェクト
  作成+Firestoreデータベース新規作成」(line-reservation-ai・kura-pasha・aircon-pasha・
  forklift-pashaで発見された同種の記載漏れの棚卸しを受けて同日中に記録済み)が、承認待ち
  事項リストに反映されないまま同チェックリストから漏れていたことを発見し、承認待ち事項6
  として追加・是正した。本venture自身のコード・設計文書(firestore-provider-adapter-design.md
  等)の変更は発生していない(既存設計への追記ではなくチェックリスト側の反映漏れの是正)。
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (863件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし
  (既存エントリの反映漏れの是正のみ)。
  次回候補: (1)承認待ち事項1〜6がオーナーから承認された場合はその着手を最優先、
  (2)他venture・アイデア領域の前進。
- 最終更新: 2026-11-03 01:00 UTC(フェーズ348: 詳細は上記。launch-readiness-checklist.mdに
  承認待ち事項6〈GCPプロジェクト作成+Firestoreデータベース新規作成〉の記載漏れを発見・
  是正。コード変更なし。テスト863件・schema検証21件いずれも変更なしでパス)
- フェーズ349(2026-11-03 10:00 UTC定例更新): runtime-dependency-switching-design.md
  5.4節が次回候補として残していた「残る2venture(forklift-pasha・line-reservation-ai)
  側の同ファイル4節への横展開」について、両venture自身のruntime-dependency-switching-
  design.mdを確認した。forklift-pashaは本venture側フェーズ333と同日(2026-10-25、同
  ファイル5節)に、line-reservation-aiは同日22:00 UTC(フェーズ続き347、同ファイル5節)
  にそれぞれ「ログ+re-raise、InMemory自動フォールバック禁止」方針を自venture固有の
  エントリポイント向けに既に設計済みであり、line-reservation-ai側の記録に「これで
  5venture(kura-pasha・aircon-pasha・course-set-pasha・forklift-pasha・
  line-reservation-ai)全てへの...横展開が完了した」との明記があることを確認した。
  よって本venture側が次回候補として保持していた本項目は完了として扱い、
  runtime-dependency-switching-design.md側に追記のうえ次回候補から除去した。
  本venture自身の設計・コードの変更は発生していない(他venture側の既存記録の確認のみ)。
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(863件、変更なし)・`python3 schema/validate_test_cases.py`
  (21件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項1〜6がオーナーから承認された場合はその着手を最優先、
  (2)他venture・アイデア領域の前進。
- 最終更新: 2026-11-03 10:00 UTC(フェーズ349: 詳細は上記。runtime-dependency-switching-
  design.md 5.4節の残課題「残る2venture」がforklift-pasha・line-reservation-ai自身により
  既に解消済みであることを確認し、次回候補から除去。コード変更なし。テスト863件・
  schema検証21件いずれも変更なしでパス)
- フェーズ350(2026-11-03 20:00 UTC定例更新): フェーズ349次回候補(2)「他venture・アイデア
  領域の前進」、およびinterview-candidate-selection-criteria.md選定プロセス ステップ3・
  candidate-longlist-draft.md「次回以降の一歩」が共通して残していた「line-reservation-aiの
  interview-request-package.mdに相当するパッケージを作成する」に対応し、
  interview-request-package.mdを新規作成した。candidate-longlist-draft.md第一弾〜第八弾
  (2026-09-29)で確定した候補1(FRICTION FREAKS)・予備候補2〜4(AT WALL・Speedy・
  Rockmania)の優先順位と、initial-contact-message-draft.mdの文面草案を1つのオーナー提示用
  パッケージに統合し、依頼順序の案・未確定事項・推奨案(謝礼なし等、line-reservation-aiと
  同種の非金銭的提案)をまとめた。本ドキュメントは既存ファイルの内容の編集・統合のみで、
  新たなWebSearch調査・実在店舗への実際の連絡は一切行っていない。コード変更なし、回帰確認
  として`python3 -m unittest discover -s prototype -p "test_*.py"`(863件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパス
  することを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし(本パッケージ自体は
  オーナー提示用ドラフトであり、連絡の実施はオーナーの直接指示後にのみ行う)。
  次回候補: (1)承認待ち事項1〜6、または本パッケージ・候補1への連絡可否がオーナーから
  承認された場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-11-03 20:00 UTC(フェーズ350: 詳細は上記。interview-request-package.mdを
  新規作成し、候補1(FRICTION FREAKS)への依頼を軸にしたオーナー提示用パッケージを整備。
  コード変更なし。テスト863件・schema検証21件いずれも変更なしでパス)
- フェーズ351(2026-11-04 17:00 UTC定例更新): 7venture中最も更新が止まっていた本ventureを
  前進。interview-rehearsal-script.md「次のステップ候補」が残していた「候補2(AT WALL)は
  複数店舗展開特有の質問(Q13の仮定形をそのまま本問として使える想定)への調整要否を検討する」
  に対応し、候補2(法人「株式会社ATWALL」・3店舗展開)向けのQ13本問化文言・Q1前置きの拡張・
  想定タイムテーブルへの影響(13分→13.5〜14分、許容範囲10〜15分内)を追記した。候補2への
  実際の連絡要否はinterview-request-package.md 4節の未確定事項(候補1の結果待ち)のまま
  未確定であり、本フェーズは連絡要否が決まった際に台本修正から始めずに済むよう机上の文言
  差分のみを先行整備したもので、実在候補への連絡・ヒアリング実施・運営体制(1店舗あたりの
  スタッフ数等)の確認は一切行っていない。本venture自身のコード変更なし、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(863件、変更なし)・
  `python3 schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパス
  することを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項1〜6、または本パッケージ・候補1への連絡可否がオーナーから
  承認された場合はその着手を最優先、(2)候補1の社内リハーサル実施後、Q13以外の設問にも
  候補2固有の差分が必要かを再点検する、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-04 17:00 UTC(フェーズ351: 詳細は上記。interview-rehearsal-script.mdに
  候補2〈AT WALL、複数店舗運営〉向けのQ13本問化・Q1前置き拡張の台本差分を追記。コード変更
  なし。テスト863件・schema検証21件いずれも変更なしでパス)
- フェーズ352(2026-11-05 01:00 UTC定例更新): 7venture中最も更新が止まっていた本ventureを
  前進。フェーズ351の次回候補(2)「候補1の社内リハーサル実施後、Q13以外の設問にも候補2固有の
  差分が必要かを再点検する」について、社内リハーサル自体の実施時期が未定(オーナー内部完結の
  作業で着手待ち)のため、先に机上レベルでQ1・Q13以外の12問を棚卸しした。Q2(作成者が
  店舗ごとに異なり得る点)・Q5〜Q7(Q13のアカウント分割回答次第で金額感の前提範囲が1店舗
  単位か3店舗合計かが変わる点、聞く順序の入れ替えが必要)・Q11(法人・複数店舗特有の障壁
  選択肢「本部・店舗間の合意形成」の追加)の4問に候補2固有の差分が必要と判断し、Q3・Q4・
  Q8・Q9・Q10・Q12・Q14の7問は単独店舗・複数店舗で論点が変わらないため差分不要と判断した
  (interview-rehearsal-script.md追記、実在候補への連絡・ヒアリング実施は行っていない)。
  Q13先出し構成への組み替え後の時間配分再設計自体は、社内リハーサル実施または候補2への
  連絡要否確定を待って着手する方が手戻りが少ないため本フェーズでは見送った。本venture自身の
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (863件、変更なし)・`python3 schema/validate_test_cases.py`(21件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項1〜6、または本パッケージ・候補1・候補2への連絡可否がオーナーから
  承認された場合はその着手を最優先、(2)候補2への連絡が決まった場合に備え、Q13先出し構成での
  候補2向け台本全体(オープニング台本・想定タイムテーブル含む)の組み替え版を作成する、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-05 01:00 UTC(フェーズ352: 詳細は上記。interview-rehearsal-script.mdに
  候補2向けQ2・Q5〜Q7・Q11の差分要否棚卸しを追記(4問に差分必要、7問は不要と判断)。コード
  変更なし。テスト863件・schema検証21件いずれも変更なしでパス)
- フェーズ353(2026-11-05 07:00 UTC定例更新): aircon-pashaフェーズ360の次回候補(2)
  「同種の『チェック関数自体は拡張したが呼び出し元のstatus分岐ガードが更新されずdead
  codeになる』パターンが他venture(course-set-pasha・kura-pasha等)のstatus分岐構造にも
  潜んでいないかの横展開確認」のうち本venture分を実施し、実際に同種の不具合を発見・是正した。
  `cloud_function_webhook.py`の`validate_llm_output()`が`if instance.get("status") ==
  "generated": errors += run_all_checks(instance)`という分岐のままだったため、`post_
  generation_checks.py`の`check_subscription_notice_consistency()`・`check_checkout_
  notice_consistency()`(対象フィールドsubscription_procedure_notice・checkout_notice
  はいずれもstatus!="generated"のときのみ非null、mutually exclusive)の実行条件
  (status=="generated"かつ当該フィールドが非null)が両立せず、一度も実行されないdead
  codeになっていたことに気づいた。実際にstatus=cancellation_unclearの`subscription_
  procedure_notice.body`へカスタマーポータル言及・手続き完了前提の文言を混入させた
  インスタンス、およびstatus=checkout_intent_unclearの`checkout_notice.body`へ具体的な
  プラン名・手続き完了前提の文言を混入させたインスタンスをそれぞれ`validate_llm_output()`
  に通して、いずれも検証エラー0件であることを再現確認した上で、`run_all_checks(instance)`
  の呼び出しをstatus分岐の外に移し無条件実行に変更した(run_all_checks内の他の既存チェック
  はいずれも対象フィールドがNoneの場合を安全にスキップする設計であることをコードで確認済み
  のため、非generatedステータスで新たな例外・誤検知は発生しない)。character-limit-
  fallback-design.md「残課題」に本件を追記し、同じ再現手順を固定する回帰テスト3件
  (`ValidateLlmOutputNonGeneratedChecksTest`)を`test_cloud_function_webhook.py`に追加
  した。修正後は同インスタンスでそれぞれ想定エラーが検出されること、既存フィクスチャ
  (CI3・CO1・CO2・CO3)が変更なしでパスし続けることを確認した。回帰確認として`python3 -I
  -m unittest discover -s prototype -p "test_*.py"`(既存863件+新規3件=866件、全件パス)・
  `python3 -I schema/validate_test_cases.py`(21件、変更なし)を実行しいずれもパスする
  ことを確認した(回帰なし)。kura-pasha側の同種パターンの横展開確認は未着手のまま残る。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項1〜6、または本パッケージ・候補1・候補2への連絡可否がオーナーから
  承認された場合はその着手を最優先、(2)kura-pashaについても同種の「呼び出し元のstatus
  分岐ガードが更新されずdead codeになる」パターンの横展開確認(本フェーズでは
  course-set-pasha単体の確認・是正に限定したため未着手)、(3)他venture・アイデア領域の
  前進。
- 最終更新: 2026-11-05 07:00 UTC(フェーズ353: 詳細は上記。validate_llm_output()の
  run_all_checks呼び出しをstatus=="generated"限定から無条件実行に変更し、check_
  subscription_notice_consistency()・check_checkout_notice_consistency()が実行されない
  dead codeだった不具合を解消。回帰テスト3件追加〈866件〉・schema検証21件いずれもパス)
- フェーズ354(2026-11-06 00:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回自身の更新は2026-11-05 07:00 UTCのフェーズ353)を前進。フェーズ353の次回候補(2)
  「kura-pashaについても同種のdead codeパターンの横展開確認」は、aircon-pashaフェーズ361
  (2026-11-05 18:00 UTC)が既にkura-pasha・forklift-pasha・event-komiguai-pasha・
  line-reservation-aiを横断確認済み(kura-pashaは「対象外または問題なし」)であることを
  確認したため着手不要と判断し、フェーズ352の次回候補(2)「候補2への連絡が決まった場合に
  備え、Q13先出し構成での候補2向け台本全体の組み替え版を作成する」に対応した。
  interview-rehearsal-script.mdに、候補2(AT WALL、法人・3店舗展開)向けにQ13(アカウント
  分割)をB(価格感覚)より前の独立パートへ移動した新しい質問順序(対応表)・組み替え後の
  想定タイムテーブル(14.5分、許容範囲10〜15分内だが上限に近づくことが新たに判明)・
  オープニング台本/Q1・Q2/Q5/Q11の読み上げ文言差分を追記した。実在候補(AT WALL)への
  連絡・ヒアリング実施は行っていない(机上の台本組み替えのみ)。本venture自身のコード変更
  なし、回帰確認として`python3 -I -m unittest discover -s prototype -p "test_*.py"`
  (866件、変更なし)・`python3 -I schema/validate_test_cases.py`(21件、変更なし)を
  実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。
  次回候補: (1)承認待ち事項、または候補1・候補2への連絡可否がオーナーから承認された場合は
  その着手を最優先、(2)組み替え後の想定タイムテーブル(14.5分)が許容範囲上限に近いため、
  社内リハーサル実施(候補1向け原台本)の結果を踏まえ、C.(体験・内容)の短縮運用が候補2向け
  台本でも機能するかを机上検証する、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-06 00:00 UTC(フェーズ354: 詳細は上記。interview-rehearsal-script.mdに
  候補2〈AT WALL〉向けQ13先出し構成の台本全体組み替え版(質問順序対応表・想定タイムテーブル
  14.5分・読み上げ文言差分)を追記。コード変更なし。テスト866件・schema検証21件いずれも
  変更なしでパス)
- フェーズ355(2026-11-06 07:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回自身の更新は2026-11-06 00:00 UTCのフェーズ354)を前進。フェーズ354の次回候補(2)
  「組み替え後の想定タイムテーブル(14.5分)が許容範囲上限に近いため、社内リハーラル実施
  (候補1向け原台本)の結果を踏まえ、C.(体験・内容)の短縮運用が候補2向け台本でも機能するか
  を机上検証する」について、社内リハーサル自体の実施時期がまだ未定(オーナー内部完結の作業で
  着手待ち)のため、先に「短縮運用」の内容自体を具体化する机上検証を行った。現行のQ8ト書き
  (「変更なしエリアに触れない」「本数・グレード帯不明時は書かない」の2例で回答の広がりを
  抑える)は、回答が実際に広がった後の時間管理までは規定していなかった点を踏まえ、「1往復
  ルール」(2例のいずれかに具体的懸念が出たら深掘りを1往復に限定し、「他に気になる点は後日
  改めて」と伝えてQ9へ進む)を新たに定義し、Q8のト書きに明文化した。候補2(法人・3店舗)では
  店舗間のAI生成ルール運用差により懸念の種類が候補1より増える可能性があるが、1往復ルールは
  懸念の個数ではなく1懸念あたりの深掘り回数を制限する運用のため変更不要と判断し、Q8の目的
  (llm-system-prompt-draft.mdの厳守事項策定への一次情報収集)との整合も確認した上で、候補2
  向け台本でも機上レベルでは機能すると結論した(interview-rehearsal-script.md末尾に新節として
  追記)。実際の時間短縮効果・回答の十分性は社内リハーサル実施後でなければ実測できないため、
  想定タイムテーブルの数値(候補1向け13分・候補2向け14.5分)自体は保守的に変更せず据え置いた。
  実在候補(FRICTION FREAKS・AT WALL)への連絡・ヒアリング実施は行っていない。本venture自身の
  コード変更なし、回帰確認として`python3 -I -m unittest discover -s prototype -p "test_*.py"`
  (866件、変更なし)・`python3 -I schema/validate_test_cases.py`(21件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項、または候補1・候補2への連絡可否がオーナーから承認された場合は
  その着手を最優先、(2)社内リハーサル実施後、1往復ルールの実際の時間短縮効果・回答の十分性を
  検証し、想定タイムテーブルの数値を見直す、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-06 07:00 UTC(フェーズ355: 詳細は上記。interview-rehearsal-script.mdに
  Q8短縮運用「1往復ルール」を新規定義し、候補2向け台本でも機上レベルで機能することを確認。
  コード変更なし。テスト866件・schema検証21件いずれも変更なしでパス)
- フェーズ356(2026-11-06 17:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回自身の更新は2026-11-06 07:00 UTCのフェーズ355)を前進。フェーズ355の次回候補(2)
  「社内リハーサル実施後、1往復ルールの実際の時間短縮効果・回答の十分性を検証する」は、
  社内リハーサル自体が引き続き未実施(オーナー内部完結の作業で着手待ち)のため今回も着手を
  見送った。代わりに、前フェーズで定義した「1往復ルール」(Q8の2具体例それぞれについて
  深掘りを1往復に限定する運用)自体を机上で一歩検証し、同ルールが「1つの懸念あたりの深掘り
  往復数」は制限するが懸念の個数自体は制限していない点に気づいた。回答者が2具体例の両方、
  さらに事前に想定していない第三の懸念まで述べた場合、1往復×3懸念=3往復分の時間を要し、
  候補1向け原台本が見込んでいた超過吸収幅(1往復分、30〜60秒程度)を超えてしまう抜けが
  あったため、「Q8全体で深掘りは最大2懸念分まで、3つ目以降は深掘りせず後日アンケートへ
  回す」という上限を新たに定義し、interview-rehearsal-script.mdのQ8ト書き・候補2向け
  机上検証節にそれぞれ反映した。上限を2懸念分とした根拠(現行台本が最初から提示する具体例が
  2つであり、聞き手が深掘りの想定問答を用意しやすい範囲である点)、Q8の目的(厳守事項策定の
  ための一次情報収集)との整合(3つ目以降を深掘りなしで引き取っても論点自体は聞き取れるため
  必要最低限の情報収集は損なわれない)も合わせて整理した。実在候補(FRICTION FREAKS・
  AT WALL)への連絡・ヒアリング実施、社内リハーサルの実施自体は行っていない(机上の台本
  整備のみ)。本venture自身のコード変更なし、回帰確認として`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`(866件、変更なし)・`python3 -I schema/
  validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパスすることを確認した
  (回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項、または候補1・候補2への連絡可否がオーナーから承認された場合は
  その着手を最優先、(2)社内リハーサル実施後、1往復ルール・2懸念分上限の実際の時間短縮効果・
  回答の十分性を検証し、想定タイムテーブルの数値を見直す、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-06 17:00 UTC(フェーズ356: 詳細は上記。interview-rehearsal-script.mdに
  Q8深掘り上限「2懸念分まで」を新規定義し、1往復ルールが懸念の個数自体を制限しない抜けを
  解消。コード変更なし。テスト866件・schema検証21件いずれも変更なしでパス)
- フェーズ357(2026-11-06 23:00 UTC定例更新): フェーズ355・356の次回候補(2)「社内
  リハーサル実施後、1往復ルール・2懸念分上限の実際の時間短縮効果・回答の十分性を検証する」
  は、社内リハーサル自体が引き続き未実施(オーナー内部完結の作業で着手待ち)のため今回も
  着手を見送った。一方、オープニング・クロージング・Q13(候補2独立パート)等の「読み上げ
  台本」として文言が固定されている部分は、実際に人が読み上げなくても文字数から読み上げ
  所要時間を機械的に見積もれることに気づき、interview-rehearsal-script.mdにその範囲に
  限定した机上検証を追記した(実在候補〈FRICTION FREAKS・AT WALL〉への連絡・ヒアリング
  実施は行っていない)。WebSearchでナレーション解説記事を確認し、落ち着いた口調の読み上げ
  速度の目安(おおむね250〜300字/分)を把握した上で、候補1向けオープニング(198字)・
  クロージング(81字、両候補共通)・候補2向けオープニング(当初案260字)・Q13独立パート
  (163字)・Q5/Q11候補2向け文言を試算した。この過程で候補2向けオープニング原案(260字)が
  遅めの読み上げ速度(250字/分)では1分枠を2秒超過する計算になることを発見し、店舗差分の
  前置き文を約62字から約27字に短縮して236字版に差し替えた(枠内に収まることを確認)。他の
  箇所はいずれも想定時間枠に収まることを確認した。本検証は読み上げ台本として文言が固定
  されている部分に限られ、各パートの想定時間の大部分を占める回答者側の回答時間・深掘りの
  実測は引き続き社内リハーサルが必要であることを限界として明記した。本venture自身のコード
  変更なし、回帰確認として`python3 -I -m unittest discover -s prototype -p "test_*.py"`
  (866件、変更なし)・`python3 -I schema/validate_test_cases.py`(21件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記
  なし。
  次回候補: (1)承認待ち事項、または候補1・候補2への連絡可否がオーナーから承認された場合は
  その着手を最優先、(2)社内リハーサル実施後、本検証で見積もった固定文言の読み上げ時間と
  実測値を突き合わせ、誤差の大きさを確認する、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-06 23:00 UTC(フェーズ357: 詳細は上記。interview-rehearsal-script.mdに
  読み上げ台本の固定文言について文字数ベースの時間検証を追加。候補2向けオープニング原案が
  1分枠を2秒超過することを発見し236字版に短縮修正。コード変更なし。テスト866件・schema
  検証21件いずれも変更なしでパス)
- フェーズ358(2026-11-07 07:00 UTC定例更新): フェーズ357では読み上げ台本の固定文言のうち
  オープニング・クロージング・Q13(独立パート)・Q5・Q11の5箇所のみを文字数ベースで検証して
  おり、候補2向け台本に新規追加された残りの固定ト書き・移行文言(Q1・Q2の店舗差分前置き、
  Q13独立パートからB.への移行の一言、Q8の1往復ルール案内文・2懸念上限案内文)が未検証の
  まま残っていたため、同じ方法(250〜300字/分)で残り全箇所を機械的に検証した(実在候補への
  連絡・ヒアリング実施は行っていない)。いずれも最大でも13秒程度であり、候補2向け
  オープニング(260字版)が1分枠に対し2秒超過していたような枠そのものの圧迫は生じていない
  ことを確認した。本フェーズでは台本・タイムテーブルの修正は行わず、「固定文言の読み上げ
  時間検証」の対象範囲をフェーズ357から完全に拡張し、未検証箇所がない状態にしたことのみを
  本節の成果とした。本venture自身のコード変更なし、回帰確認として`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`(866件、変更なし)・`python3 -I schema/
  validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパスすることを確認した
  (回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項、または候補1・候補2への連絡可否がオーナーから承認された場合は
  その着手を最優先、(2)社内リハーサル実施後、本検証(フェーズ357・358)で見積もった固定
  文言の読み上げ時間と実測値を突き合わせ、誤差の大きさを確認する、(3)他venture・アイデア
  領域の前進。
- 最終更新: 2026-11-07 07:00 UTC(フェーズ358: 詳細は上記。interview-rehearsal-script.mdの
  文字数ベース読み上げ時間検証をQ1/Q2前置き・Q13→B.移行文言・Q8案内文2件まで拡張し、未検証
  箇所がない状態にした。コード変更なし。テスト866件・schema検証21件いずれも変更なしでパス)
- フェーズ359(2026-11-07 09:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (README.md記載の前回最終更新は2026-11-06 17:00 UTCのフェーズ356)を前進しようとした際、
  実際にはinterview-rehearsal-script.md側でフェーズ357(2026-11-06 23:00 UTC)・フェーズ358
  (2026-11-07 07:00 UTC)の作業が既に行われ同ファイルに記録済みであるにもかかわらず、本
  README.mdのステータス log(最終更新欄・フェーズ番号)には一度も反映されておらず、本
  venture他ドキュメント間に新たなcross-document parity不整合(README.mdの進捗記録が実際の
  作業より2フェーズ分遅れていた)が生じていたことを発見した。これはaircon-pashaフェーズ365
  等で確認されてきた「陳腐化記載」とは逆方向の不整合(記載が追いついていなかったケース)
  であり、放置するとオーナーがREADME.mdのみを確認した場合に本venture側の最新の検証結果
  (候補2向けオープニングの1分枠超過の発見・修正等)を見落とすリスクがあるため、本フェーズで
  最優先に是正した(上記フェーズ357・358のログ追記)。回帰確認として`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`(866件、変更なし)・`python3 -I schema/
  validate_test_cases.py`(21件、変更なし)を実行しいずれも変更なしでパスすることを確認した
  (回帰なし、本フェーズもコード変更なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項、または候補1・候補2への連絡可否がオーナーから承認された場合は
  その着手を最優先、(2)社内リハーサル実施後、フェーズ357・358で見積もった固定文言の読み
  上げ時間と実測値を突き合わせ、誤差の大きさを確認する、(3)他venture・アイデア領域の前進、
  (4)今回発見した「sub-file側の作業がREADME.mdログに反映されるまでのタイムラグ」が他
  venture・他sub-fileでも発生していないかの横断確認(本venture固有の一過性の記載漏れか、
  複数venture共通の構造的な課題かを見極める)。
- 最終更新: 2026-11-07 09:00 UTC(フェーズ359: 詳細は上記。README.mdのステータスlogが
  interview-rehearsal-script.md側の実作業〈フェーズ357・358〉より2フェーズ分遅れていた
  cross-document parity不整合を発見・是正。コード変更なし。テスト866件・schema検証21件
  いずれも変更なしでパス)
- フェーズ360(2026-11-07 16:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新はフェーズ359、2026-11-07 09:00 UTC)を前進。mvp-flow-draft.md・厳守事項4が
  「入れ替え=新規課題が追加される」ことを暗黙の前提にしており、改修・ホールドクリーニング等で
  エリアの課題を撤去するのみで新規セットの予定が無い告知を想定していないという未検証の
  設計ギャップを発見した(removal-only-notice-edge-case-review.md参照)。既存の
  `insufficient_input`(入力不足)・`unchanged_areas`(変更なしエリア)のいずれにも当てはまらない
  第三の類型として、厳守事項4・5・6に「撤去・休止のみの告知」の扱い(冒頭要約・見どころ紹介の
  省略、理由・次回見通しへの差し替え、history_rows.countを`0`とする規約等)を追記した。
  新規status値・schemaフィールドの追加は不要と判断し(`generated`の範囲内で対応可能なため)、
  schema/output.schema.jsonの変更は行っていない。本フェーズは机上設計・ドキュメント追記のみで
  あり、実LLM呼び出し・schema/validate_test_cases.pyへのテストケース追加は次回以降の課題として
  残す。回帰確認として`python3 -I -m unittest discover -s prototype -p "test_*.py"`(866件、
  変更なし)・`python3 -I schema/validate_test_cases.py`(21件、変更なし)を実行しいずれも
  パスすることを確認した(コード・schema変更を伴わないため回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)removal-only-notice-edge-case-review.mdの未検証事項(実在ジムでの撤去告知の
  実例確認)、(2)本エッジケースに対応するconversation-samples-test-cases.md相当の机上テスト
  ケースをschema/validate_test_cases.pyへ追加する設計、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-07 16:00 UTC(フェーズ360: 詳細は上記。removal-only-notice-edge-case-
  review.mdを新規作成し、「撤去・休止のみの告知」エッジケースに対応する厳守事項4・5・6の
  追記をllm-system-prompt-draft.mdに反映。コード・schema変更なし。テスト866件・schema検証
  21件いずれも変更なしでパス)
- フェーズ361(2026-11-07 定例更新): フェーズ360の次回候補(2)だった「撤去・休止のみの
  告知」エッジケースの机上テストケースをschema/validate_test_cases.pyへ追加する作業に
  着手し、G5_removal_only_notice(入力メモ想定「Aエリアの課題をすべて撤去しました。壁面の
  張り替え工事のため、次回更新は未定です。」)を新設した(schema検証21件→22件)。追加した
  ところprototype側の回帰テストで2件失敗し、check_history_row_counts_mentioned_in_text()
  (prototype/post_generation_checks.py)が「history_rows[].countが非null(0を含む)なら
  本文に数字として登場するはず」という前提のまま実装されており、count=0(新規本数ゼロ、
  removal-only-notice-edge-case-review.md対応方針4で新設した「新規追加なし」を表す値)の
  ケースを考慮していなかった未検出のバグを発見した。本フェーズで同関数のcountチェックを
  `count is None or count == 0`のとき判定をスキップするよう修正し(count=0は意図的に本文へ
  数字を出さない設計のため、不一致として検出すべきでない)、docstringにも理由を追記した。
  回帰確認として`python3 -I -m unittest discover -s prototype -p "test_*.py"`(866件、全件
  パス)・`python3 -I schema/validate_test_cases.py`(22件、全件パス)を実行し、修正後は
  G5を含め全件パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項、または候補1・候補2への連絡可否がオーナーから承認された場合は
  その着手を最優先、(2)removal-only-notice-edge-case-review.mdの未検証事項(実在ジムでの
  撤去告知の実例確認)、(3)count=0の設計(null=抽出不可、0=実在する値としてのゼロ、という
  使い分け)が他venture(line-reservation-ai等)のスキーマ設計方針と整合するかの横展開検討、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-07 定例更新(フェーズ361: 詳細は上記。schema/validate_test_cases.pyに
  G5_removal_only_noticeを追加、prototype/post_generation_checks.pyの
  check_history_row_counts_mentioned_in_text()のcount=0未考慮バグを修正。テスト866件
  (全件パス)・schema検証22件(全件パス))
- フェーズ362(2026-11-08 07:00 UTC定例更新): フェーズ361の次回候補(3)だった、
  `history_rows[].count`の「null=抽出不可/0=意図的な実在のゼロ」という使い分け設計が
  他venture(line-reservation-ai等)の類似スキーマ設計方針と整合するか、同種の見落としが
  他ventureにも存在しないかを横展開検討した(count-null-vs-zero-cross-venture-review.md
  新規作成)。6venture(aircon-pasha・forklift-pasha・event-komiguai-pasha・kura-pasha・
  oshien-pasha・line-reservation-ai)全てのschema・post_generation_checks.pyを確認した
  結果、「null許容の整数型フィールドの値が本文中に数字として登場することを機械的に要求する」
  という本venture同型の組み合わせ自体がどのventureにも存在せず、同種のバグは発見されな
  かった。oshien-pashaのcost_estimate配下(transport_yen等)は型こそ同じ`["integer",
  "null"]`だが本文言及を要求するチェック関数がなく、event-komiguai-pashaの
  check_dispersed_exit_block_count_consistency()は本文中の言及どうしの突き合わせであり
  schemaの値そのものを前提にしないため、いずれも対象外と判断した。結論として、フェーズ361の
  バグはcourse-set-pasha固有の設計(本数という「新規追加ゼロ」が意味を持つ値)に起因する
  一過性の見落としであり、他ventureへの追加対応は不要と判断した。本フェーズはコード・schema
  変更を伴わない机上レビューのみ。回帰確認として`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`(866件、変更なし)・`python3 -I schema/
  validate_test_cases.py`(22件、変更なし)を実行しいずれも変更なしでパスすることを確認した
  (回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項、または候補1・候補2への連絡可否がオーナーから承認された場合は
  その着手を最優先、(2)removal-only-notice-edge-case-review.mdの未検証事項(実在ジムでの
  撤去告知の実例確認)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-08 07:00 UTC(フェーズ362: 詳細は上記。count-null-vs-zero-cross-
  venture-review.mdを新規作成し、フェーズ361のcount=0バグが他6venture共通の構造的課題では
  ないことを確認・是正不要と結論。コード・schema変更なし。テスト866件・schema検証22件
  いずれも変更なしでパス)
- フェーズ363(2026-11-08 定例更新): フェーズ362の次回候補(2)だった、removal-only-
  notice-edge-case-review.mdの未検証事項(実在ジムでの「撤去のみ・次回未定」告知の実例
  確認)についてWebSearchで再調査した。「ボルダリングジム ホールド撤去 課題 クリーニング
  次回更新 未定」等で検索したが、本venture想定の核心である「次回更新が未定」という
  開示パターンそのものの実例は今回も見つからなかった。一方、東京ドームシティ
  「スポドリ!」のホールド替え告知(対象壁・閉鎖期間・利用再開予定日時を明示する形式)
  という部分的に関連する実例を確認し、本検証が前提とする「対象エリア+見通しを要約する」
  という出力方針の骨格が実在ジムの告知慣習と矛盾しないという傍証を得た。ただし同事例は
  再開日が確定している通常のメンテナンス告知であり、「次回未定」パターンの直接実例では
  ないため、未検証事項としては解消済みとはせず、removal-only-notice-edge-case-review.md
  に追記のみ行った(一部補強、解消済みとはしない)。コード・schema変更なし。回帰確認として
  `python3 -I -m unittest discover -s prototype -p "test_*.py"`(866件、変更なし)・
  `python3 -I schema/validate_test_cases.py`(22件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項、または候補1・候補2への連絡可否がオーナーから承認された場合は
  その着手を最優先、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-11-08 定例更新(フェーズ363: 詳細は上記。removal-only-notice-edge-case-
  review.mdの未検証事項にWebSearch再調査結果(東京ドームシティのホールド替え告知例)を
  追記、「次回未定」パターンの直接実例は未発見のため未検証のまま維持。コード・schema
  変更なし。テスト866件・schema検証22件いずれも変更なしでパス)
- フェーズ364(2026-11-08 21:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。kura-pashaのstripe-event-id-store-firestore-adapter-design.md(フェーズ290)
  次回候補「aircon-pasha・course-set-pasha・forklift-pasha・event-komiguai-pashaへの
  Stripe event.idべき等性Firestoreアダプタの横展開」に対応した。
  stripe-event-idempotency-design.md(フェーズ151)5節が「実Firestore接続は実Stripe/実
  GCPプロジェクト接続後(オーナー承認待ち)の課題」としていた記載は、kura-pashaフェーズ290
  が確立した「アダプタの机上実装と結合実装フェーズは区別できる」という方針に照らすと
  陳腐化していたため是正した。新規`stripe-event-id-store-firestore-adapter-design.md`
  としてkura-pasha版と同型の設計を記録し、`prototype/firestore_stripe_event_id_
  adapter.py`に`FirestoreStripeEventIdStore`(`has_processed`/`mark_processed`、
  読み取り失敗時は安全側で`False`にフォールバック)を実コード化した。新規コレクション
  `processed_stripe_events`の追加に伴い、`firestore.rules`にdeny-allルールを追加
  (4→5コレクション)、firestore-composite-index-plan.mdのコレクション数記載・複合
  インデックス対象外である旨の注記も合わせて更新した。TTL付き自動削除は見送り(kura-pasha
  フェーズ続き291がWebSearchで裏取りした「Stripeイベントの再送は通常72時間前後で収まる」
  という前提を踏襲、一次情報での確認は本セッションでも未達のまま)。新規テスト6件追加
  (`test_firestore_stripe_event_id_adapter.py`新規作成、prototype全体866件→872件)、
  既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`872件・
  `python3 -I schema/validate_test_cases.py`22件)いずれも変更なしでパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし(実Firestoreプロジェクト・GCP
  アカウント開設自体は既に承認待ちとして記録済みのため重複記録せず)。
  次回候補: (1)aircon-pasha・forklift-pasha・event-komiguai-pashaへの同型Firestoreアダプタ
  横展開(それぞれが「7venture中最も更新が止まっていたventure」として選ばれた回に対応)、
  (2)承認待ち事項、または「実在ジムでの撤去告知の実例確認」への着手が承認された場合は
  その着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-08 21:00 UTC(フェーズ364: 詳細は上記。kura-pasha版を横展開し、
  Stripe event.idべき等性Storeの実Firestoreアダプタ〈`FirestoreStripeEventIdStore`〉を
  新規設計・実装。`firestore.rules`を5コレクション構成に更新。新規テスト6件追加、既存
  テストいずれも変更なしでパス)
- フェーズ365(2026-11-09 05:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。kura-pashaフェーズ続き292(2026-11-09 01:00 UTC)が「他venture(aircon-pasha・
  course-set-pasha・event-komiguai-pasha等)にも同様のINDEX.md整理を順次展開」と
  申し送っていた対応として、本venture配下の約140件のMarkdown設計文書をテーマ別
  (事業・市場/LLM・チャットボット・生成品質/課金・Stripe・サブスク状態管理/LINE連携・
  申込フォーム/インフラ・運用/顧客向け文面・法務)に索引化したINDEX.mdを新規作成した。
  内容の要約・ステータス追跡は行わず一覧整理のみ。コード変更なし、既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"` 872件・
  `python3 -I schema/validate_test_cases.py` 22件)いずれも変更なしでパス(回帰なし)。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)event-komiguai-pasha・forklift-pashaにも同様のINDEX.md整理を展開
  (それぞれが「7venture中最も更新が止まっていたventure」として選ばれた回に対応)、
  (2)承認待ち事項、または「実在ジムでの撤去告知の実例確認」への着手が承認された場合は
  その着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-09 05:00 UTC(フェーズ365: 詳細は上記。配下約140件のMarkdown設計
  文書をテーマ別に索引化したINDEX.mdを新規作成。コード変更なし、既存テスト872件・
  schema検証22件いずれも変更なしでパス)
- フェーズ366(2026-11-09 11:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ365の次回候補(2)に関連し、removal-only-notice-edge-case-review.mdの
  未検証事項(実在ジムでの「撤去のみ・次回未定」告知の実例確認)について、検索語を変えて
  3回目のWebSearchを実施したが、フェーズ363と同様に直接の実例は発見できなかった
  (東京ドームシティの同一事例が再度上位に出るのみ)。個人経営ジムのInstagram投稿は
  検索エンジンに十分インデックスされていない可能性が高く、同じアプローチ(キーワード検索)
  をこれ以上繰り返しても新たな実例が見つかる見込みは低いと判断し、本未検証事項への
  WebSearchでの確認は打ち切ることにした(removal-only-notice-edge-case-review.mdに
  追記)。実例確認が必要な場合は顧客ヒアリング(オーナー承認後)に委ね、現時点では東京
  ドームシティの事例から得た傍証を根拠に現行の対応方針をそのまま採用する前提で進める。
  本フェーズはコード・schema変更を伴わない机上調査・ドキュメント追記のみ。回帰確認として
  `python3 -I -m unittest discover -s prototype -p "test_*.py"`(872件、変更なし)・
  `python3 -I schema/validate_test_cases.py`(22件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)event-komiguai-pasha・forklift-pashaにも同様のINDEX.md整理を展開
  (それぞれが「7venture中最も更新が止まっていたventure」として選ばれた回に対応)、
  (2)2026-11-08 08:00 UTC記載の運営方針判断(7venture共通、実GCP/Firestore/Stripe
  アカウント作成の承認可否)がオーナーから得られた場合はその着手を最優先、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-09 11:00 UTC(フェーズ366: 詳細は上記。removal-only-notice-edge-
  case-review.mdの未検証事項について3回目のWebSearchを実施し新たな実例は発見できず、
  WebSearchでの確認を打ち切る方針に変更。コード・schema変更なし。テスト872件・schema
  検証22件いずれも変更なしでパス)
- フェーズ367(2026-11-09 19:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ366の次回候補(1)「event-komiguai-pasha・forklift-pashaにも同様の
  INDEX.md整理を展開」について確認したところ、全7venture配下に既にINDEX.mdが存在する
  (oshien-pashaフェーズ105で全件整備完了済み、2026-11-09 18:00 UTCコミット時点)ことを
  確認し、本次回候補は既に解消済みであることが判明した(記載の更新漏れ、是正不要・
  追記のみ)。あわせて本venture自身のINDEX.md(フェーズ365作成)についても、配下の
  `*.md`ファイル(README.md・INDEX.md自身を除く124件)を`find`で網羅的に突き合わせた
  結果、索引から漏れているファイルは無いことを確認した(ドリフトなし)。
  runtime-dependency-switching-design.md 5.4節の「`.py`ファイルへの実装反映は実
  `google-cloud-firestore`ライブラリ導入とセットで行う結合実装フェーズに持ち越す」
  という既存方針を確認し、GCPプロジェクト未承認の現時点では妥当な先送りであり着手
  不要と判断した。landing-page-copy-draft.md「次のステップ候補」のワイヤーフレーム
  作成も既にlanding-page-wireframe.mdとして完了済み(記載漏れなし)であることを確認
  した。本venture自身に新たに着手可能な未着手事項は本フェーズでは発見できなかった
  (残る次回候補はいずれもオーナー承認待ち、または他venture自身の次回フェーズに
  委ねた申し送り事項)。コード・schema変更なし。回帰確認として`python3 -I -m
  unittest discover -s prototype -p "test_*.py"`(872件、変更なし)・`python3 -I
  schema/validate_test_cases.py`(22件、変更なし)を実行しいずれも変更なしでパス
  することを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断(7venture共通、実GCP/
  Firestore/Stripeアカウント作成の承認可否)がオーナーから得られた場合はその着手を
  最優先、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-11-09 19:00 UTC(フェーズ367: 詳細は上記。次回候補(1)のINDEX.md
  横展開は全venture既に完了済みであることを確認、本venture自身のINDEX.mdドリフトも
  無しを確認。新たな未着手事項は発見できず、コード変更なし。テスト872件・schema
  検証22件いずれも変更なしでパス)
- フェーズ368(2026-11-10 03:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。kura-pashaフェーズ286・287(2026-11-07)が発見した「本venture・aircon-pasha・
  kura-pashaの3ventureはいずれもStripe Webhook側(stripe-event-idempotency-design.md)の
  べき等性対策は済んでいるが、LINE Messaging API Webhook側には一度もイベント単位の
  べき等性チェックが実装されていない」というギャップについて、kura-pasha版design doc
  「4節 aircon-pasha・course-set-pashaへの横展開」に残っていた本venture向けの次回候補に
  対応した。line-webhook-event-id-idempotency-design.mdを新規作成し、kura-pasha版
  (TTL設計含む、フェーズ287時点)をそのまま本venture固有の関数名(`process_follow_
  event()`/`process_memo_event()`/`process_unfollow_event()`/`dispatch_webhook_events()`/
  `receive_webhook()`)に翻案した。実コード(`prototype/cloud_function_webhook.py`)に
  `LineWebhookEventIdStoreProtocol`/`InMemoryLineWebhookEventIdStore`
  (`DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS`=7日のTTL判定付き)を新規追加し、
  `dispatch_webhook_events()`のエントリポイント層で`webhookEventId`の処理済みチェックを
  行い(follow/message/unfollowいずれの種別にも一律適用)、重複時はハンドラを呼ばず
  `DispatchResult.duplicate_webhook_event_ids`に記録するのみとした。`receive_webhook()`
  にも`webhook_event_id_store`引数を追加し素通しする配線を行った。deployment-runbook.md
  ステップ4の「応答時間の見込み(LLM呼び出し1回分)がLINE Webhookのタイムアウト内に
  収まる想定のため、現時点では不要と判断」という既存記述がkura-pashaフェーズ286の調査
  (LINE公式Webhookタイムアウトは実際には2秒)により誤った前提だったことが判明していた
  ため、同ステップに訂正の注記を追記した。新規テスト10件追加(872件→882件、
  `InMemoryLineWebhookEventIdStoreTest`4件・`DispatchWebhookEventsWebhookEventIdIdempotencyTest`
  6件)、既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`872件・
  `python3 -I schema/validate_test_cases.py`22件)いずれも変更なしでパスし、回帰がない
  ことを確認した。残課題はaircon-pashaへの横展開(本フェーズでkura-pasha・course-set-
  pashaの2件が対応済みとなり、aircon-pashaのみ残る)とFirestoreアダプタへの実装差し替え
  (実GCPプロジェクト作成後、オーナー承認待ち)。承認が必要なアクションは今回発生して
  いないためpending-approval.mdへの追記なし。
  次回候補: (1)aircon-pashaが選ばれた回にline-webhook-event-id-idempotency-design.mdの
  横展開、(2)2026-11-08 08:00 UTC記載の運営方針判断(7venture共通、実GCP/Firestore/
  Stripeアカウント作成の承認可否)がオーナーから得られた場合はその着手を最優先、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-10 03:00 UTC(フェーズ368: 詳細は上記。line-webhook-event-id-
  idempotency-design.mdを新規作成し、`webhookEventId`べき等性チェック〈TTL付き〉を
  `cloud_function_webhook.py`に実装。deployment-runbook.mdステップ4の誤った前提記述を
  訂正。新規テスト10件追加〈872件→882件〉、既存テスト・schema検証22件いずれも変更なしで
  パス)
- フェーズ369(2026-11-10 09:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ368のline-webhook-event-id-idempotency-design.md「4節 残課題」に残って
  いた「根本対策(2秒タイムアウトに収まるよう処理自体を非同期化する、line-reservation-ai
  のCloud Tasksパターンへの移行)の費用対効果検討」に着手し、webhook-sync-reply-timeout-
  root-cause-review.mdを新規作成した。べき等性チェック(フェーズ368)はLLM呼び出し・
  usage_counter加算の重複実行は防ぐが、`replyToken`の短い有効期限切れによって
  「LLM呼び出し自体は成功したのに返信が送れずオーナーに生成結果が届かない」という
  利用者が直接体験する機能不全は未解消のままであることを指摘し、line-reservation-ai/
  webhook-async-processing-design.mdのWebhook即時ACK+Cloud Tasks非同期処理+push API
  応答パターンへの移行を「実施すべき」と結論づけた。実装・デプロイは実GCPプロジェクト
  作成(オーナー承認待ち)後の課題として残し、本フェーズでは費用対効果の検討・結論の
  記録のみとした(process_memo_event()のFAQ固定応答・意図分類分岐・3点セット生成という
  3経路の切り分け設計は次回候補)。コード変更なし、既存テスト(`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`882件・`python3 -I schema/validate_test_cases.py`
  22件)いずれも変更なしでパスし、回帰がないことを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-
  approval.mdへの追記なし。
  次回候補: (1)process_memo_event()をline-reservation-ai準拠の2関数構成(A: 署名検証・
  idempotency・enqueue・即時200、B: LLM呼び出し・返信)に翻案する設計ドキュメントの
  新規作成(FAQ固定応答・意図分類分岐の経路振り分けを含む)、(2)設計確定後、Cloud Tasks
  部分をInMemoryスタブで机上検証する実コード反映(実GCPプロジェクト作成の承認を待たずに
  着手可能)、(3)aircon-pasha・kura-pashaも同じ同期reply構成であるため、本venture側の
  設計が固まった段階での横展開、(4)2026-11-08 08:00 UTC記載の運営方針判断(7venture
  共通、実GCP/Firestore/Stripeアカウント作成の承認可否)がオーナーから得られた場合は
  その着手を最優先。
- 最終更新: 2026-11-10 09:00 UTC(フェーズ369: 詳細は上記。webhook-sync-reply-timeout-
  root-cause-review.mdを新規作成し、reply token失効による生成結果未達リスクを指摘して
  Cloud Tasks非同期化〈根本対策〉の実施を結論づけた。コード変更なし、既存テスト882件・
  schema検証22件いずれも変更なしでパス)
- フェーズ370(2026-11-10 17:00 UTC定例更新): フェーズ369「次回候補(1)」に対応し、
  process-memo-event-async-split-design.mdを新規作成した。`process_memo_event()`の
  既存4分岐(非text対象外/FAQ固定応答/意図分類/投稿文生成本体)のうち、LLM呼び出しを
  含まない経路2(FAQ固定応答)のみ同期reply、`classify()`自体がLLM呼び出しである
  経路3(意図分類)と経路4(投稿文生成)はまとめて非同期push、という2分岐でFunction A
  (`receive_webhook`)/Function B(`process_memo_event_async`新設)を設計した。
  line-reservation-ai/webhook-async-processing-design.mdのCloud Tasks重複排除方式を
  流用し、`process_memo_event()`本体のロジック変更は不要(呼び出され方のみ変更)と
  結論づけた。コード変更なし、既存テスト(`python3 -I -m unittest discover -s prototype
  -p "test_*.py"`882件・`python3 -I schema/validate_test_cases.py`22件)いずれも
  変更なしでパスし、回帰がないことを確認した。INDEX.mdに新規ファイルを追記した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生して
  いないためpending-approval.mdへの追記なし。
  次回候補: (1)Function B(`process_memo_event_async`)の実装自体(InMemoryスタブでの
  机上検証、実GCPプロジェクト作成の承認を待たずに着手可能)、(2)`dispatch_webhook_
  events()`へのFAQ/非FAQ振り分け前処理の実コード反映、(3)2026-11-08 08:00 UTC記載の
  運営方針判断(7venture共通、実GCP/Firestore/Stripeアカウント作成の承認可否)が
  オーナーから得られた場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ371(2026-11-11 00:00 UTC定例更新): フェーズ370「次回候補(1)」のFunction B
  (`process_memo_event_async`)を実装した(コミットf4fc809c、本README.mdへの記載漏れを
  本フェーズで是正)。`PushBackedReplyClient`(`push_client`経由で`ReplyClient`プロトコルを
  満たすアダプタ、`reply_token`は無視し固定user_idへ常に`push_client.send_message()`で
  送信)を新設し、`process_memo_event()`本体を無変更のまま`reply_client`の差し替えのみで
  流用できることを確認した。Cloud Tasks経由では`replyToken`が伝播されない前提のため、
  `event`にそのキーが無くても空文字列を補って動作することも確認済み。新規テスト4件追加
  (push送信への差し替え・replyTokenキー欠落時の動作・push失敗時の1回リトライ・FAQ固定
  応答経路の動作)、既存882件と合わせ全886件パス(回帰なし)。承認が必要なアクションは
  今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)`dispatch_webhook_events()`へのFAQ/非FAQ振り分け前処理の実コード反映、
  (2)2026-11-08 08:00 UTC記載の運営方針判断がオーナーから得られた場合はその着手を最優先、
  (3)他venture・アイデア領域の前進。
- フェーズ372(2026-11-12 19:00 UTC定例更新): フェーズ370「次回候補(2)」・フェーズ371
  「次回候補(1)」に対応し、`dispatch_webhook_events()`へのFAQ/非FAQ振り分け前処理を
  実コード反映した。`is_sync_faq_memo_event()`(`merge_text_and_photo_events()`適用後の
  イベントが経路2〈FAQ固定応答〉かどうかを、本文のFAQ一致とhasPhoto=Falseで判定)、
  `TaskQueueClient`/`InMemoryTaskQueueClient`/`make_memo_task_name()`
  (line-reservation-ai/prototype/cloud_function_webhook.pyの同名クラス・関数と同じ構造を
  タスク名プレフィックス`course-set-pasha-event-`で踏襲)を新設し、`dispatch_webhook_
  events()`に新規オプション引数`task_queue_client`を追加した。指定時のみ経路2を同期
  reply・経路3/4をenqueueのみ(`process_memo_event()`を呼ばない)に振り分け、未指定時は
  従来通り全件同期処理する後方互換を維持した。`webhookEventId`欠落・非文字列でタスク名を
  導出できないイベントは安全側として従来通り同期処理するフォールバックとした。
  process-memo-event-async-split-design.md・INDEX.mdへ反映した。新規テスト13件追加、
  既存886件と合わせ全899件パス、schema検証22件も変更なしでパス(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)実Cloud Tasksキュー・Function Bのデプロイ(実GCPプロジェクト作成、オーナー
  承認待ち)、(2)aircon-pashaの同種部分(process_memo_event相当の同期実装)への横展開は、
  aircon-pashaがpostbackアクション中心でFAQキーワード一致方式を採用していない可能性が
  あるため横展開前に経路構造を個別確認する、(3)2026-11-08 08:00 UTC記載の運営方針判断
  (7venture共通、実GCP/Firestore/Stripeアカウント作成の承認可否)がオーナーから得られた
  場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ373(2026-11-13 06:00 UTC定例更新): フェーズ372実装のコードを読み直し、
  `dispatch_webhook_events()`の`task_queue_client.create_task()`呼び出しが
  `TaskAlreadyExistsError`以外の例外(Cloud Tasks側のクォータ超過・一時的な
  ネットワーク障害等)を一切捕捉していないギャップを発見した。この場合、同一バッチ内で
  既に経路2(FAQ同期reply)を処理済みの先行イベントが`_mark_processed()`未到達のまま
  LINE側のWebhook再送対象になり、FAQ固定応答が重複送信されるおそれ、および後続イベントが
  一切処理されないおそれがあった。enqueue-failure-partial-processing-safety-design.mdを
  新規作成し、`TaskAlreadyExistsError`以外の例外発生時はその場で同期処理へフォールバック
  する方式を設計・実装した(フォールバックした`webhookEventId`は新設の
  `DispatchResult.enqueue_fallback_webhook_event_ids`に記録)。新規テスト2件追加
  (enqueue失敗時の同期フォールバック・同一バッチ内の他イベント処理継続の確認)、既存899件
  と合わせ全901件・schema検証22件いずれもパス(回帰なし)。コード変更は
  `prototype/cloud_function_webhook.py`の例外処理分岐追加のみで、実GCP/Cloud Tasksへの
  接続・デプロイは行っていない。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)`enqueue_fallback_webhook_event_ids`が実運用で非ゼロ時のオーナー通知設計
  (blocked-but-billing-owner-notification-design.mdと同種の仕組みの横展開)、(2)本フェーズ
  で発見した例外処理パターンの他venture(aircon-pasha等、同種のTaskQueueClient構成を持つ
  venture)への横展開確認、(3)2026-11-08 08:00 UTC記載の運営方針判断がオーナーから得られた
  場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ374(2026-11-13 15:00 UTC定例更新): フェーズ373「次回候補(1)」に対応し、
  enqueue-fallback-owner-notification-design.mdを新規作成した。blocked-but-billing・
  payment-suspensionの両オーナー通知と異なり、`enqueue_fallback_webhook_event_ids`は
  顧客状態ではなく1回のバッチ内の運用インシデント信号であるため、日次バッチ・永続通知済み
  フラグの方式ではなく、`dispatch_webhook_events()`呼び出し直後にその場で1回だけdigest通知
  (先頭5件まで列挙・残りは件数要約)を送る方式として設計した。設計に基づき
  `enqueue_fallback_owner_notification.py`(`format_enqueue_fallback_owner_notification_
  message()`・`send_enqueue_fallback_owner_notification()`)を新規実装し、`receive_webhook()`
  へ新規オプション引数`enqueue_fallback_owner_push_client`を追加して配線した。配線の過程で、
  `receive_webhook()`が`task_queue_client`を`dispatch_webhook_events()`へそもそも委譲して
  いなかった既存のギャップ(フェーズ372/373のenqueue関連実装がdispatch_webhook_events()
  レベルのテストのみで、HTTP入口からの結線テストを欠いていたため見過ごされていた)も本フェーズ
  で併せて解消した。新規テスト11件追加(新モジュール8件・receive_webhook()配線2件・
  既存ギャップのカバレッジ1件相当)、既存901件と合わせ全909件・schema検証22件いずれもパス
  (回帰なし)。実LINE Push Message APIでの送信・実オーナーLINEユーザーIDの設定は既存の
  「実LINE API接続はオーナー承認待ちの範囲」に含まれるため、新規の承認待ち事項としては扱わ
  ない(pending-approval.mdへの追記なし)。
  次回候補: (1)フェーズ373「次回候補(2)」(本例外処理パターンのaircon-pasha等への横展開
  確認)、(2)2026-11-08 08:00 UTC記載の運営方針判断がオーナーから得られた場合はその着手を
  最優先、(3)他venture・アイデア領域の前進。
- フェーズ375(2026-11-13 22:00 UTC定例更新): line-reservation-ai/kura-pasha/aircon-pasha/
  oshien-pashaが積み上げてきたBilling Budget安全策(月間予算上限+閾値到達時の自動課金停止)
  横展開の残る対象の1つとして、billing-budget-cap-safeguard-design.mdを本venture向けに
  新規作成した(本venture固有のunit-economics-estimate.md試算を反映し、月間500円の暫定
  予算額・2オーナー超で引き上げ検討の基準を設定)。残る横展開先はforklift-pashaの1件のみ。
  コード変更なし(設計文書のみ)、実行(GCPプロジェクト作成・課金設定・Budget作成)は一切
  行っていない。承認が必要なアクションは今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)残る横展開先forklift-pashaへの同種Billing Budget安全策設計の横展開、
  (2)フェーズ373「次回候補(2)」(例外処理パターンのaircon-pasha等への横展開確認)、
  (3)2026-11-08 08:00 UTC記載の運営方針判断がオーナーから得られた場合はその着手を最優先、
  (4)他venture・アイデア領域の前進。
- フェーズ376(2026-11-14 14:00 UTC定例更新): enqueue-failure-partial-processing-
  safety-design.md(フェーズ373)「対象外・今後の課題」が残していた「enqueue
  フォールバックの監視指標」設計に対応し、cloud-monitoring-alert-policy-design.mdに
  6節「Enqueueフォールバック発生率アラート」を新規作成した。設計の前提として、
  `dispatch_webhook_events()`のenqueue失敗フォールバック処理(フェーズ373実装)が
  `result.enqueue_fallback_webhook_event_ids`へ記録するのみでログ出力自体を欠いていた
  ギャップに気づき、`_logger.warning(..., extra={"event": "enqueue_fallback_occurred",
  "webhook_event_id": ...})`を`prototype/cloud_function_webhook.py`に追加した
  (2節の意図分類失敗ログと同じ構造化ログパターンを踏襲、severityはWARNING。
  enqueue-fallback-owner-notification-design.md通知文言が明記する「顧客への応答自体は
  正常に行われています」という前提に基づき顧客影響なしの水準と判断)。新規テスト1件
  (`test_enqueue_transient_error_emits_warning_log`)を追加し、既存909件と合わせ全
  910件・schema検証22件いずれもパス(回帰なし)。実GCPプロジェクト・Cloud Monitoring
  への接続・ログベース指標/アラートポリシーの実作成は行っていない(既存の「実GCP
  プロジェクト作成はオーナー承認待ち」の範囲内)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)残る横展開先forklift-pashaへの同種Billing Budget安全策設計の横展開、
  (2)enqueue-fallback-owner-notification-design.md 6節が残すkura-pashaへの横展開、
  (3)2026-11-08 08:00 UTC記載の運営方針判断がオーナーから得られた場合はその着手を
  最優先、(4)他venture・アイデア領域の前進。
- フェーズ377(2026-11-15 10:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (直前の更新は2026-11-15 01:00 UTC)を前進。market-research.md「未検証事項」が
  「実際の個人経営ボルダリングジムへのヒアリングは未実施、ヒアリング設計は今後の課題」と
  記述したまま残っていたが、実際にはcustomer-interview-design.md(質問14問)・
  interview-candidate-selection-criteria.md・candidate-longlist-draft.md(第一弾〜
  第八弾)・interview-request-package.mdとしてヒアリング設計自体は既に完了済みであり、
  記述が実態と食い違う記載漏れだったことに気づいたため是正した。残る実際の連絡実施は
  interview-request-package.md「4. 連絡開始前にオーナー判断が必要な未確定事項」として
  既にpending-approval.mdの範囲に含まれているため、新規のpending-approval追記は行って
  いない。コード変更なし(ドキュメント修正のみ)、既存テスト910件・schema検証22件を再実行し
  いずれも変更なしでパス(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)残る横展開先forklift-pashaへの同種Billing Budget安全策設計の横展開、
  (2)enqueue-fallback-owner-notification-design.md 6節が残すkura-pashaへの横展開の
  実施状況の最終確認、(3)2026-11-08 08:00 UTC記載の運営方針判断がオーナーから得られた
  場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ378(2026-11-15 17:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (直前の更新は2026-11-15 10:00 UTC)を前進。enqueue-failure-partial-processing-safety-
  design.md(フェーズ373)「対象外・今後の課題」3点目が「enqueue_fallback_webhook_event_ids
  が非ゼロになり続ける場合のオーナー通知設計は未着手(次回候補)」と記載したまま残っていたが、
  実際にはフェーズ374でenqueue-fallback-owner-notification-design.mdとして設計・実装済み
  (`receive_webhook()`の`enqueue_fallback_owner_push_client`引数、
  `prototype/enqueue_fallback_owner_notification.py`)であり、記述が実態と食い違う記載漏れ
  だった(フェーズ377のmarket-research.md是正と同種のパターン)。該当箇所を打ち消し線にし、
  解消済みである旨と参照先を追記して是正した。コード変更なし(ドキュメント修正のみ)、既存
  テスト910件・schema検証22件を再実行しいずれも変更なしでパス(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)残る横展開先forklift-pashaへの同種Billing Budget安全策設計の横展開、
  (2)enqueue-fallback-owner-notification-design.md 6節が残すkura-pashaへの横展開の
  実施状況の最終確認、(3)2026-11-08 08:00 UTC記載の運営方針判断がオーナーから得られた
  場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ379(2026-11-16 00:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (直前の更新は2026-11-15 17:00 UTC)を前進。フェーズ378の次回候補(1)(2)を順に確認した
  結果、いずれも既に解消済みの陳腐化記載だったことが判明した。(1)Billing Budget安全策の
  forklift-pashaへの横展開は、全7venture(line-reservation-ai・course-set-pasha・
  aircon-pasha・kura-pasha・oshien-pasha・event-komiguai-pasha・forklift-pasha)に
  billing-budget-cap-safeguard-design.mdが存在することを確認し、完了済みと判断した
  (aircon-pashaフェーズ388の確認と同じ結論)。(2)enqueue-fallback-owner-notification-
  design.mdのkura-pashaへの横展開も、kura-pasha側が独自にwebhook-async-two-function-
  design.mdの`dispatch_webhook_events()`の挙動を確認した上で同型の設計文書を作成済みで
  あることを確認したため、本venture側のenqueue-fallback-owner-notification-design.md
  6節の該当記載を打ち消し線にし、解消済みである旨と参照先を追記して是正した。コード変更
  なし(ドキュメント修正のみ)、既存テスト910件・schema検証22件を再実行しいずれも変更なし
  でパス(回帰なし)。実GCP/Stripe/LINE API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要なアクションは今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)Billing Budget安全策・enqueue-fallback-owner-notification設計の2大横展開
  がいずれも全対象venture完了済みとなったため、次回以降は新たな横展開候補の棚卸しから
  始める必要がある、(2)2026-11-08 08:00 UTC記載の運営方針判断(7venture共通、約3ヶ月半
  超保留中)がオーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の
  前進。

- フェーズ380(2026-11-16 04:00 UTC定例更新): ideas.mdに新規アイデア2件追加(詳細は
  ideas.md参照)。7venture中最も更新が止まっていたのはaircon-pasha(2026-11-15 21:00
  UTC)だったが、同venture側のlaunch-readiness-checklist.mdフェーズ293時点の方針
  (「承認待ち事項1〜4が外部サービス設定に完全依存しており、本venture側が自律的に
  前進できる余地は使い切っている。コード/設計docの実質的な変更を伴わない横展開確認を
  目的化した棚卸しフェーズは追加しない」)を踏まえ、同venture自身のフェーズ388が明示的に
  推奨した不承認不要・即時実施可能な作業「件数ベースのBilling Budget予算見直し運用手順を
  course-set-pasha・kura-pashaそれぞれの自venture側launch-readiness-checklist.mdへ反映する
  (本venture側は数値閾値=セッター複数プラン利用オーナー2件超が設計済みで反映可能)」を
  本venture側で実施した。launch-readiness-checklist.mdに新規「運用手順(オーナー数に応じた
  Billing Budget予算見直し)」節を追加し、billing-budget-cap-safeguard-design.md側にも
  当該項目が反映済みである旨の参照を追記した(aircon-pashaフェーズ387・388と同型)。コード
  変更なし(運用手順doc+相互参照の追記のみ)、既存テスト910件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証22件(`python3
  schema/validate_test_cases.py`)いずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP
  API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)kura-pashaの次回実行回で、本venture・aircon-pasha同様の件数ベース予算
  見直し運用手順をkura-pasha自身のlaunch-readiness-checklist.mdへ反映することを推奨、
  (2)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ383(2026-11-16 17:00 UTC定例更新): 7venture中event-komiguai-pashaは
  launch-readiness-checklist.mdの方針(承認待ち事項1〜3が外部サービス設定に完全依存し、
  承認が得られるまで他venture・アイデア領域の前進を優先する方針)により見送り、次点で
  最も更新が止まっていた本ventureを前進。aircon-pashaフェーズ390が発見した「course-set-
  pasha側のfirestore-security-rules-draft.md・firestore-security-rules-emulator-
  verification.mdが『残るaircon-pashaへの横展開は未実施のまま』という陳腐化記載を
  残していた」という指摘を受け、本venture側の該当2ファイルを是正した。実際には
  aircon-pasha側で同種のFirestoreルール草案の作成(フェーズ390)が完了済みであり、
  kura-pasha(フェーズ231原本)・aircon-pasha・course-set-pasha・forklift-pasha・
  line-reservation-aiの5venture全てで本ルール草案の横展開が完了済みであることを
  確認した(横展開作業としての残課題はない)。コード変更なし(ドキュメント修正のみ)、
  既存テスト910件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証22件(`python3 schema/validate_test_cases.py`)いずれも変更なしでパス
  (回帰なし)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要なアクションは今回発生していないためpending-approval.md
  への追記なし。
  次回候補: (1)kura-pashaの次回実行回で、本venture・aircon-pasha同様の件数ベース予算
  見直し運用手順をkura-pasha自身のlaunch-readiness-checklist.mdへ反映することを推奨、
  (2)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ384(2026-11-17 01:00 UTC定例更新): 7venture中最も更新が止まっていた
  line-reservation-aiは自身のフェーズ続き392で承認待ち以外の新規前進余地が無いことを
  確認済みのため見送り、次点で最も更新が止まっていた本ventureを前進。フェーズ383の
  次回候補(1)「kura-pashaの次回実行回で件数ベース予算見直し運用手順を反映することを推奨」
  が陳腐化していることを発見した。aircon-pasha/billing-budget-review-step-rollout-
  status.mdの2026-11-16 09:00 UTC追記(フェーズ389)を確認したところ、kura-pashaは
  フェーズ続き309(2026-11-16 05:00 UTC)で既にlaunch-readiness-checklist.mdへ当該運用
  手順(「運用手順(工房数に応じたBilling Budget予算見直し、フェーズ続き309時点)」節)を
  反映済みであり(`grep -n "予算見直し\|運用手順"
  ventures/kura-pasha/launch-readiness-checklist.md`で該当節の存在を確認)、7venture
  横展開自体がフェーズ389時点(本venture側フェーズ383より前)で既に全完了・トラッキング
  終了済みだったことを確認した。本フェーズ384の次回候補欄を上記の通り是正する。他venture
  側ファイルの変更は行っていない。コード変更なし(本README.mdの記載是正のみ)、既存テスト
  910件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証22件
  (`python3 schema/validate_test_cases.py`)いずれも変更なしでパス(回帰なし)。実LINE/
  Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が
  必要なアクションは今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)件数ベース予算見直し運用手順の7venture横展開は既に全完了・トラッキング
  終了済みのため、本件に関する追加の横展開確認は不要、(2)2026-11-08 08:00 UTC記載の
  運営方針判断が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(3)他
  venture・アイデア領域の前進。
- フェーズ385(2026-11-17 08:00 UTC定例更新): 7venture中最も更新が止まっていた
  line-reservation-aiは自身のフェーズ続き392で承認待ち以外の新規前進余地が無いことを
  再確認済みのため見送り、次点で最も更新が止まっていた本ventureを前進。
  subscription-updated-event-order-guard-design.mdが次回候補として残していた
  「launch-readiness-checklist.mdとpending-approval.mdの記載齟齬の定期棚卸し」に対応し、
  フェーズ348(2026-11-03 01:00 UTC)以来初めての再棚卸しを実施した。承認待ち事項1〜6
  (LINE公式アカウント開設・Googleフォーム+GAS Webhook・LIFFアプリ登録+Cloud Scheduler
  作成・Stripeアカウント開設・顧客ヒアリング・GCPプロジェクト作成+Firestoreデータベース
  新規作成)をpending-approval.mdの該当エントリと1対1で再突き合わせし、6件とも記載漏れ・
  日時不一致なしを確認した。pending-approval.mdを「course-set-pasha」で再検索した結果も
  該当8エントリ(上記6件+補足2件)のみで、フェーズ348以降に新規追加された本venture個別の
  承認待ち事項は無いことを確認した(詳細はlaunch-readiness-checklist.md参照)。コード変更
  なし、既存テスト910件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証22件(`python3 schema/validate_test_cases.py`)いずれも変更なしでパス
  (回帰なし)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切
  行っていない。承認が必要なアクションは今回発生していないためpending-approval.mdへの
  追記なし(齟齬なしの確認のみ)。
  次回候補: (1)承認待ち事項1〜6がオーナーから承認された場合はその着手を最優先、
  (2)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(3)他venture・アイデア領域の前進、(4)本棚卸しは次回以降1〜2週間間隔
  での実施で十分と考えられる。
- フェーズ386(2026-11-17 12:00 UTC定例更新): フェーズ385の棚卸しにより本venture個別の
  承認待ち事項には記載漏れ・齟齬が無いことを確認済みであり、承認待ち事項1〜6(LINE公式
  アカウント開設・Googleフォーム+GAS Webhook・LIFFアプリ登録+Cloud Scheduler作成・
  Stripeアカウント開設・顧客ヒアリング・GCPプロジェクト作成+Firestoreデータベース新規
  作成)が解消しない限り机上設計のみでの新規前進余地が無い状態が継続しているため、新たな
  未承認前提を積み増す設計追加は見送り、既存実装の健全性確認のみに限定した。
  `python3 -m unittest discover -s prototype -p "test_*.py"`(910件)・
  `python3 schema/validate_test_cases.py`(22件)をいずれも再実行し、変更なしでパス
  (回帰なし)したことを確認した。コード・ドキュメントの変更は無し。実LINE/Stripe/GCP API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは
  今回発生していないためpending-approval.mdへの追記なし(健全性確認のみ)。
  次回候補: (1)承認待ち事項1〜6がオーナーから承認された場合はその着手を最優先、
  (2)2026-11-08 08:00 UTC記載の運営方針判断(1venture承認/当面保留の明示)が引き続き
  未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)
  ため、オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ387(2026-11-17 18:00 UTC定例更新): 7venture中最も更新が止まっていた
  line-reservation-aiは承認待ち以外の前進余地が無いため見送り、次点で最も更新が
  止まっていた本ventureを前進。follow-event-welcome-message-design.md残課題「ウェルカム
  メッセージの文面は最終的な日本語表現の推敲(オーナーレビュー)を経ていない」に対応する
  過程で、有効期限切れ案内文「もう一度このトークを開くと新しいコードが届きます」が実装と
  食い違っていることを発見した。`issue_linking_code_on_follow()`は`follow`イベント
  (line-user-id-linking-design.md 4節の再フォロー含む)でのみ呼び出される実装のため、
  通常のメッセージ送信やトーク画面の再表示だけでは新しいコードは発行されない。実際に
  新しいコードを得るにはアカウントを一度ブロックしてから再度「友だち追加」する操作が
  必要であり、この事実誤認を`prototype/cloud_function_webhook.py`の
  `format_welcome_message()`・follow-event-welcome-message-design.md 1節・
  line-user-id-linking-design.md 3節の3箇所で実装に合わせて是正した。この誤記載は
  フェーズ80(2026-08-21、本doc新設時)から存在し、実LINE API未接続のため実際の利用者に
  送信されたことは無い。コード変更あり(文言修正のみ、新規機能追加・ロジック変更なし)、
  既存テスト910件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証22件(`python3 schema/validate_test_cases.py`)いずれも変更なしでパス
  (回帰なし、既存アサーションは当該文言の完全一致を見ていないため影響なし)。実LINE/
  Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が
  必要なアクションは今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)ウェルカムメッセージ全体の最終的な丁寧さ・トーンの推敲(オーナーレビュー)は
  依然未了のため、オーナーレビューの機会があれば対応、(2)「ブロック→再追加」というコード
  再取得手順はユーザーにとって手間が大きいため、将来的にはテキストコマンド(例:「コード
  再発行」)での再発行機能の追加も選択肢となりうるが、新規ロジック追加は本フェーズの
  スコープ外としここでは見送った、(3)2026-11-08 08:00 UTC記載の運営方針判断が引き続き
  未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)
  ため、オーナーから得られた場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ388(2026-11-18 00:00 UTC定例更新): 7venture中最も更新が止まっていた
  line-reservation-aiは承認待ち以外の前進余地が無いため見送り、次点で最も更新が止まっていた
  本ventureを前進。フェーズ387次回候補(2)「ブロック→再追加」の手間を解消するテキストコマンド
  (「コード再発行」)での再発行機能を具体化した(linking-code-reissue-command-design.md新規作成)。
  検討の過程で、`issue_linking_code_on_follow()`という関数名が示す前提(コード発行には`follow`
  イベントが必要)は実は誤りで、通常の`message`イベントのペイロードにも送信者の`user_id`は
  含まれているため、`follow`イベントの再発火(ブロック→再追加)自体が不要だったことが判明した。
  prototype/user_id_linking.pyに`is_linking_code_reissue_trigger()`(owner_faq_router.pyと
  同じNFKC正規化+完全一致判定)・`reissue_linking_code()`(既存の`delete_pending_links_for_user()`
  ・`issue_linking_code_on_follow()`を再利用し1人1コードを保ったまま再発行)・
  `render_linking_code_reissue_message()`を新規追加し、test_user_id_linking.pyに9件のテストを
  追加した(新規ロジック・外部API接続は無く、既存の純粋関数を組み合わせただけ)。
  line-user-id-linking-design.md 3節に本フェーズの発見への参照を追記(文言差し替え自体は
  配線完了後に見送り)。process_memo_event()への実配線(FAQコマンドと同じ経路での追加)は
  既存2000行超のwebhookハンドラへの影響範囲確認が必要なため、本フェーズのスコープ外として
  次回候補に持ち越した。既存テスト910件+新規9件=919件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`)・schema検証22件(`python3 schema/validate_test_cases.py`)いずれも
  パス(回帰なし)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要なアクションは今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)process_memo_event()への実配線(本節4節参照)、(2)配線完了後、
  line-user-id-linking-design.md 3節・Googleフォームのエラーメッセージ文言(フォーム自体は
  未作成)を「コード再発行」案内に差し替え、(3)2026-11-08 08:00 UTC記載の運営方針判断が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている(pending-approval.md
  参照)ため、オーナーから得られた場合はその着手を最優先、(4)他venture・アイデア領域の前進。
- フェーズ389(2026-11-19 23:00 UTC定例更新): 7venture中最も更新が止まっていた本ventureを
  前進。フェーズ388次回候補(1)「process_memo_event()への実配線」に対応し、
  linking-code-reissue-command-design.md 4節で未着手としていた配線を実装した。
  cloud_function_webhook.pyのprocess_memo_event()に、2.5節(FAQコマンド判定)より手前の
  「2.45節」として「コード再発行」コマンド判定を追加し、`linking_store`接続時かつ
  `source.userId`取得時のみ`reissue_linking_code()`で新コードを発行して
  `render_linking_code_reissue_message()`の案内文を返信する経路を配線した(未接続時・
  userId欠落時は既存の呼び出し元の挙動を一切変えず素通りする安全側フォールバック)。
  `process_follow_event()`と同じ`resolved_rng = rng if rng is not None else random.Random()`
  パターンに合わせ、process_memo_event()に`rng`引数を新規追加し、`MemoProcessResult`に
  `reissued_linking_code`フィールドを追加した。あわせて、次回候補(2)だった
  line-user-id-linking-design.md 3節・follow-event-welcome-message-design.mdのウェルカム
  メッセージ案内文言を、配線完了に合わせて「一度ブロックのうえ再度『友だち追加』」から
  「このトーク画面で『コード再発行』と送信してください」に差し替えた(フォーム側の実際の
  エラーメッセージ文言反映自体はフォーム未作成のため次回候補として残した)。
  `ProcessMemoEventLinkingCodeReissueCommandTest`として8件のテスト(通常発行・NFKC正規化・
  古いコードの削除・`linking_store`未接続時のフォールスルー・userId欠落時のフォールスルー・
  無関係テキストのフォールスルー・月間カウント非増分・生成一時停止判定への優先)を追加し、
  既存テスト910件+新規9件(フェーズ388のuser_id_linking.py分)+新規8件=927件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証22件
  (`python3 schema/validate_test_cases.py`)いずれもパス(回帰なし)。実LINE/Stripe/GCP
  API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし(2026-11-08
  08:00 UTC記載の運営方針確認は前回直接通知2026-11-17 12:00 UTCから約59時間・状況不変
  のため再通知は見送り、状況記録のみ追記)。
  次回候補: (1)Googleフォームのエラーメッセージ文言(フォーム自体は未作成)を「コード
  再発行」案内に差し替え(フォーム実設定自体はオーナー承認待ち)、(2)2026-11-08 08:00 UTC
  記載の運営方針判断が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、(3)他
  venture・アイデア領域の前進。
- フェーズ390(2026-11-20 05:00 UTC定例更新): 7venture中event-komiguai-pashaは承認待ち
  以外の前進余地が無いため見送り、次点で最も更新が止まっていた本ventureを前進。フェーズ389
  次回候補(1)「Googleフォームのエラーメッセージ文言を『コード再発行』案内に差し替え」に
  着手する過程で、この前提自体がapplication-form-submission-http-entry-point-design.md
  3節(フェーズ295)の既存設計と矛盾する事実誤認であることを発見した。同節はGAS側が
  フォーム回答者への追加のエラー表示を行わず(Googleフォーム標準完了画面のまま、400応答は
  オーナーがGAS実行ログを手動確認する運用)と明記しており、そもそも回答者向けの「フォーム
  提出エラーメッセージ」という表示経路がMVP設計上存在しない。これにより、期限切れ・使用済み
  コードでフォームを提出した利用者は見た目上成功したかのような完了画面を見るだけで、LINEトーク
  画面に戻って「コード再発行」を送るべきことに気づく手段を持たない、という新たなUXギャップを
  発見した。line-user-id-linking-design.md 3節・残課題、linking-code-reissue-command-
  design.md 残課題の3箇所を、この訂正と代替対応候補(ウェルカムメッセージ・再発行メッセージ
  自体に事前案内を含める案が有力候補)を反映して是正した。コード変更なし(ドキュメントのみ)、
  既存テスト927件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証
  22件(`python3 schema/validate_test_cases.py`)いずれも変更なしでパス(回帰なし)。実LINE/
  Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし(2026-11-08 08:00 UTC
  記載の運営方針確認は前回直接通知2026-11-19 19:00 UTCから約10時間・状況不変のため再通知は
  見送り、状況記録のみ追記)。
  次回候補: (1)ウェルカムメッセージ・コード再発行メッセージへの事前案内文言の具体化・反映、
  (2)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
  その着手を最優先、(3)他venture・アイデア領域の前進。
- フェーズ391(2026-11-20 10:00 UTC定例更新): 7venture中最も更新が止まっていた本ventureを
  前進。フェーズ390次回候補(1)「ウェルカムメッセージ・コード再発行メッセージへの事前案内
  文言の具体化・反映」に着手し、`render_linking_code_reissue_message()`
  (`prototype/user_id_linking.py`)を確認したところ、ウェルカムメッセージ
  (`format_welcome_message()`)側には既に「コードの有効期限が切れた場合は...『コード再発行』と
  送信してください」という事前案内があるのに対し、再発行コマンドへの返信文側にはこの案内が
  含まれておらず、再発行後のコードが再度期限切れになった場合に利用者が気づく手段を欠いていた
  (line-user-id-linking-design.md フェーズ390追記の(a)案が、ウェルカムメッセージ側のみ反映
  されて再発行メッセージ側で反映漏れになっていた状態)。`render_linking_code_reissue_message()`
  の末尾にウェルカムメッセージと同文言の事前案内を追記し、line-user-id-linking-design.md 3節・
  残課題とlinking-code-reissue-command-design.md 残課題にこの対応を反映した。新規テスト追加は
  不要(`test_user_id_linking.py`の`RenderLinkingCodeReissueMessageTest`は`assertIn`方式、
  `test_cloud_function_webhook.py`側は関数呼び出し結果との`assertEqual`のため、いずれも文言
  追加の影響を受けない)。既存テスト927件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証22件(`python3 schema/validate_test_cases.py`)いずれも変更なしで
  パス(回帰なし)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切
  行っていない。承認が必要なアクションは今回発生していないためpending-approval.mdへの追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-19 19:00 UTCから約15時間・
  状況不変のため再通知は見送り、状況記録のみ追記)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- フェーズ392(2026-11-20 19:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ391・2026-11-19 19:00 UTC、約24時間)を前進させる想定で着手したが、
  フェーズ391次回候補(1)は同フェーズで対応済み、(2)は承認待ちのため着手不可であり、
  新規の未承認前提を積み増す机上設計の追加候補が見つからなかった。line-reservation-aiの
  フェーズ続き395(2026-11-20 18:00 UTC)と同様の判断として、新規ドキュメント追加は見送り、
  既存テスト(`python3 -m unittest discover -s prototype -p "test_*.py"`全927件)・schema検証
  (`python3 schema/validate_test_cases.py`22件)の健全性再確認のみに限定した(いずれもパス、
  回帰なし)。コード変更なし。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要なアクションは今回発生していないためpending-approval.md
  への追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-19 19:00 UTCから
  約24時間が経過し状況不変、次回以降のいずれかの定例更新で改めて直接通知〈プッシュ通知・
  メール〉の再送を検討する)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- フェーズ393(2026-11-21 02:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ392・2026-11-20 19:00 UTC、約7時間)を選定。フェーズ392次回候補は
  (1)運営方針判断待ち(2)他venture・アイデア領域の前進のみであり、本venture単独での新規の
  未承認前提を積み増す机上設計の追加候補は今回も見つからなかったため、本venture前回フェーズ392
  と同様の判断として、新規ドキュメント追加は見送り、既存テスト
  (`python3 -m unittest discover -s prototype -p "test_*.py"`全927件)・schema検証
  (`python3 schema/validate_test_cases.py`22件)の健全性再確認のみに限定した(いずれもパス、
  回帰なし)。コード変更なし。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要なアクションは今回発生していないためpending-approval.md
  への追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-20 19:00 UTCから
  約7時間・24時間未満かつ状況不変のため再送は見送り、pending-approval.mdに状況記録のみ追記)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- フェーズ394(2026-11-21 13:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ393・2026-11-21 02:00 UTC、約11時間)を選定。残課題を持つ設計文書
  (character-limit-fallback-design.md・chatbot-intent-classification-escalation-design.md・
  enqueue-fallback-owner-notification-design.md・
  firestore-runtime-dependency-failure-form-submission-response-design.md)、「未対応」記載を
  持つ文書(post-generation-checks-cross-area-review.md・
  subscription-cancellation-scheduled-message-suspension-consistency-design.md・
  owner-faq-routing-design.md・line-user-id-linking-design.md・
  unfollow-event-handling-design.md)、cross-venture横展開レビュー2件
  (cross-venture-inquiry-collection-naming-parity-review.md・
  count-null-vs-zero-cross-venture-review.md)を棚卸ししたが、いずれも(a)実LLM/LINE/Stripe
  API接続後でないと検証できない事項、(b)本venture側では既に対応済み(フェーズ221のNFKC
  正規化・フェーズ391のメッセージ事前案内統一等)、(c)cross-venture展開不要と結論済み、
  のいずれかに該当し、新規の未承認前提を積み増さない範囲での追加候補は見つからなかった。
  フェーズ392・393と同様の判断として、新規ドキュメント追加は見送り、既存テスト
  (`python3 -m unittest discover -s prototype -p "test_*.py"`全927件)・schema検証
  (`python3 schema/validate_test_cases.py`22件)の健全性再確認のみに限定した(いずれもパス、
  回帰なし)。コード変更なし。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要なアクションは今回発生していないためpending-approval.md
  への追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-20 19:00 UTCから
  約18時間・24時間未満かつ状況不変のため再送は見送り、pending-approval.mdに状況記録のみ
  追記)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- フェーズ395(2026-11-21 21:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ394・2026-11-21 13:00 UTC、約8時間)を選定。フェーズ394未レビュー
  だった個別design.mdファイルのうち、webhook-sync-reply-timeout-root-cause-review.md
  (フェーズ369)の「5. 残課題・次回候補」を棚卸ししたところ、記載されていた3項目
  (a. 2関数構成への翻案設計ドキュメント新規作成、b. 実コード〈prototype/〉への反映、
  c. aircon-pasha・kura-pashaへの横展開)がいずれも既に解消済み(a・bはフェーズ370〜372の
  process-memo-event-async-split-design.md新規作成・`process_memo_event_async()`・
  `PushBackedReplyClient`・`dispatch_webhook_events()`振り分け実装で対応済み、cは
  kura-pashaのwebhook-async-two-function-design.md、aircon-pashaのフェーズ380〜382独自
  実装〈aircon-pasha/prototype/cloud_function_webhook.py内に`process_memo_event_async`/
  `PushBackedReplyClient`関連シンボル9件を確認〉で対応済み)であるにもかかわらず、同ファイル
  自体の記載が未対応のまま陳腐化して残っていたことを発見し、取り消し線付きの解消済み注記に
  是正した(aircon-pasha・kura-pasha側のコード変更は行っていない、本venture側ドキュメント
  のみの修正)。コード変更なし、既存テスト927件(`python3 -m unittest discover -s prototype
  -p "test_*.py"`)・schema検証22件(`python3 schema/validate_test_cases.py`)いずれも
  パス(回帰なし)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要なアクションは今回発生していないためpending-approval.md
  への追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-21 19:00 UTCから
  約2時間・24時間未満かつ状況不変のため再通知は見送り、状況記録のみpending-approval.mdに
  追記)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進。
- フェーズ396(2026-11-22 04:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ395・2026-11-21 21:00 UTC、約7時間)を選定。フェーズ395と同様の
  個別design.mdファイルの「次回候補・残課題」陳腐化棚卸しを継続し、
  linking-code-reissue-command-design.md 5節「line-user-id-linking-design.md 3節の
  案内文言差し替えは次回候補とした」という記載が、実際には同ファイル3節のフェーズ389追記
  (「期限切れ・使用済みの場合は『コード再発行』と送信するだけで新しいコードが発行される。
  旧稿で想定していた『ブロック→再追加』の案内は配線完了により不要になったため削除した」)
  により既に完了済みであるにもかかわらず未対応のまま陳腐化して残っていたことを発見し、
  取り消し線付きの解消済み注記に是正した(line-user-id-linking-design.md側のコード・文言
  変更は行っていない、本ファイルの記載のみの是正)。コード変更なし、既存テスト927件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証22件
  (`python3 schema/validate_test_cases.py`)いずれもパス(回帰なし)。実LINE/Stripe/GCP
  API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは
  今回発生していないためpending-approval.mdへの追記なし(2026-11-08 08:00 UTC記載の運営方針
  確認は前回直接通知2026-11-21 19:00 UTCから約9時間・24時間未満かつ状況不変のため再通知は
  見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(残り約65件の個別design.mdファイル
  の「次回候補・残課題」棚卸しは未完了のため継続候補)。
- フェーズ397(2026-11-22 09:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ396・2026-11-22 04:00 UTC、約5時間)を選定(kura-pasha・
  event-komiguai-pashaの2ventureは直近フェーズの「次回候補」記載で他venture優先が明示されて
  いたため見送り)。フェーズ394〜396と同様の個別design.mdファイル陳腐化棚卸しを継続し、
  apology-tone-horizontal-check-result.md(フェーズ346)の「次回候補」2件を確認した。(2)
  line-reservation-ai向け申し送り(`_MESSAGE_PAYMENT_CONFIRMED_IN_GRACE`の謝罪強度是正)は
  line-reservation-aiフェーズ続き363(grace-period-apology-intensity-fix.md、formal文言軽量化
  +固定テスト追加済み)で既に解消済み、(3)oshien-pasha向け申し送り(tone-and-manner-
  guideline.md新規作成時の基準反映)はoshien-pashaフェーズ60で同ガイドラインが作成済みである
  一方、同ventureがサブスク決済・ドニング構造自体を持たない単発Webフォーム課金のため当該基準が
  適用される場面がそもそも存在しないことを確認し、いずれも取り消し線付きの解消済み注記に是正
  した(line-reservation-ai・oshien-pasha側のコード・文言変更は行っていない、本ファイルの記載
  のみの是正)。コード変更なし、既存テスト927件(`python3 -I -m unittest discover -s prototype
  -p "test_*.py"`)・schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれもパス
  (回帰なし)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行って
  いない。承認が必要な新規アクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針
  確認は前回直接通知2026-11-21 19:00 UTCから約14時間・24時間未満かつ状況不変のため再通知は
  見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(残り約64件の個別design.mdファイル
  の「次回候補・残課題」棚卸しは未完了のため継続候補)。
- フェーズ398(2026-11-22 13:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ397・2026-11-22 09:00 UTC、約4時間。kura-pasha・event-komiguai-pasha
  の2ventureは直近フェーズの「次回候補」記載で他venture優先が明示されていたため見送り)を
  選定。フェーズ394〜397と同様の個別design.mdファイル陳腐化棚卸しを継続する過程で、
  firestore-composite-index-plan.md(フェーズ301)「残る課題」の「`UsageCounterProtocol`の
  実Firestore接続アダプタ設計はまだ着手されていない」という記載自体はフェーズ332(26.5節)の
  実コード化完了確認で解消済みのはずだったが、その26.5節自身の「全メソッド(計24メソッド超)が
  既に実コード化済み」という確認が`grep -n "def "`によるメソッド数の概算確認に留まり
  Protocol定義との1件ずつの突き合わせを行っていなかったため、実際には`set_trial_start_at_if_unset`・
  `get_trial_start_at`の2メソッドが`prototype/firestore_usage_counter_adapter.py`の
  `FirestoreUsageCounter`に欠落したまま「完了済み」と誤記載されていたことを発見した。
  `set_upgraded_at_if_unset`と同型(未設定の場合のみ設定・TransactionConflict捕捉による
  リトライ)の実装を追加し、対応するテスト5件(`FirestoreUsageCounterTrialStartAtTest`)を
  追加した。firestore-provider-adapter-design.md 26.5節に訂正を追記した(詳細は同節参照)。
  既存テスト927件+新規5件(計932件、`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれも
  パス(回帰なし)。実LLM/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.md
  への追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-21 19:00 UTCから
  約18時間・24時間未満かつ状況不変のため再通知は見送り、状況記録のみpending-approval.mdに
  追記)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(残り約64件の個別design.mdファイル
  の「次回候補・残課題」棚卸しは未完了のため継続候補、特に本フェーズで判明したように
  「完了済み」と記載されたメソッド数の確認もProtocol定義との1件ずつの突き合わせまで
  行うこと)。
- フェーズ399(2026-11-22 18:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ398・2026-11-22 13:00 UTC、約5時間。kura-pasha・event-komiguai-pasha
  の2ventureは直近フェーズの「次回候補」記載で他venture優先が明示されていたため見送り)を
  選定。フェーズ398の次回候補(2)に沿い、firestore-provider-adapter-design.md 26.5節
  (フェーズ332)に残っていたもう一つの未検証claim「`UserProfileStoreProtocol`(5〜16節)の
  全メソッドが実コード化済み」を、`grep -n "def "`の概算確認ではなくProtocol側で設計した
  計17メソッドを1件ずつ名前で突き合わせて検証した。結果、17メソッド全てが
  `prototype/firestore_user_profile_adapter.py`に実装済みであることを確認し、フェーズ398
  (`UsageCounterProtocol`側の2メソッド欠落)のような見落としは本Protocolには無かったことが
  確定した(範囲表記「5〜16節」はGymAreaConfigStoreProtocol〈15節〉・次回候補節〈16節〉を
  含むため不正確だったが、17メソッドという数自体は5・6・7・9・11・13節の合計と一致し正しい
  ことも確認)。firestore-provider-adapter-design.md 26.5節に確認結果を追記した。コード変更
  なし(ドキュメント確認のみ)。既存テスト932件(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)・schema検証22件(`python3 -I schema/validate_test_cases.py`)
  いずれもパス(回帰なし)。実LLM/Stripe/GCP API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションは今回発生していないためpending-
  approval.mdへの追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知
  2026-11-21 19:00 UTCから約23時間・24時間未満かつ状況不変のため再通知は見送り、状況記録
  のみpending-approval.mdに追記)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(残り約63件の個別design.mdファイル
  の「次回候補・残課題」棚卸しは未完了のため継続候補)。
- フェーズ400(2026-11-23 01:00 UTC定例更新): 7venture中event-komiguai-pashaは承認待ち
  事項1〜3の解消待ちで実質的な前進余地が無いため見送り、次に更新が止まっていた本venture
  (前回最終更新フェーズ399・2026-11-22 18:00 UTC、約7時間)を選定。フェーズ399の次回候補(2)
  に沿い、個別design.mdファイル陳腐化棚卸しを継続し、limit-approaching-notification-design.md
  6節「今後の課題」の未解消項目2件(「Firestore読み書き課金をsubscription-billing-cost-
  estimate.mdの原価試算に反映する更新が必要」「tech-stack.mdの『永続データストア不要』記述の
  見直しが必要」)が、いずれも2026-08-14時点で該当ファイル側(subscription-billing-cost-
  estimate.md「Firestore読み書き課金の原価試算」節、tech-stack.mdコンポーネント5追記)に
  既に反映済みであるにもかかわらず、本ファイル側の記載だけが未対応のまま陳腐化して残っていた
  記録不整合を発見・是正した(取り消し線付きの解消済み注記化、2件とも対象ファイル側のコード・
  文言変更は行っていない、本ファイルの記載の是正のみ)。既存テスト932件
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・schema検証22件
  (`python3 -I schema/validate_test_cases.py`)いずれもパス(回帰なし)を確認した。実LLM/
  LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。新たに
  承認が必要なアクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-22 23:00 UTC〉から約2時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみとする)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(残り約61件の個別design.mdファイル
  の「次回候補・残課題」棚卸しは未完了のため継続候補)。
- フェーズ401(2026-11-23 08:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ400・2026-11-23 01:00 UTC、約7時間)を選定。フェーズ400の次回候補(2)
  に沿い、個別design.mdファイル陳腐化棚卸しを継続し、webhook-event-dispatch-design.mdの
  「残課題」節に残っていた「実HTTPリクエストボディ(JSON)のパース・`verify_line_signature()`
  との結線は実Cloud Functions環境確定後の課題として残る」という記載が、実際にはフェーズ82・
  receive-webhook-http-entry-point-design.mdで既に設計・`prototype/cloud_function_webhook.py`
  の`receive_webhook()`として実装済み(2026-08-21 06:00 UTC解消済み、本README上記フェーズ82
  欄にも解消済みと記録済み)であるにもかかわらず、本ファイル側の記載だけが未対応のまま陳腐化
  して残っていた記録不整合を発見・是正した(取り消し線に相当する解消済み注記化、コード変更
  なし、webhook-event-dispatch-design.md本文の是正のみ)。既存テスト932件
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・schema検証22件
  (`python3 -I schema/validate_test_cases.py`)いずれもパス(回帰なし)を確認した。実LLM/
  LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。新たに
  承認が必要なアクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-22 23:00 UTC〉から約9時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみとする)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(残り約60件の個別design.mdファイル
  の「次回候補・残課題」棚卸しは未完了のため継続候補)。
- フェーズ402(2026-11-23 15:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ401・2026-11-23 08:00 UTC、約7時間)を選定。フェーズ401の次回候補(2)
  に沿い、個別design.mdファイル陳腐化棚卸しを継続し、stripe-event-idempotency-design.md
  「5. 残課題」の「line-reservation-aiへの同種対応の横展開は、本ドキュメントの範囲外」という
  記載が、実際にはline-reservation-ai側で2026-09-03(フェーズ続き179)の時点で既に
  stripe-event-idempotency-design.mdとして横展開済み(aircon-pashaフェーズ177・本venture
  フェーズ151の設計をそのまま適用)であったにもかかわらず、本venture側の記載だけが
  「未着手・範囲外」のまま陳腐化して残っていた記録不整合を発見・是正した(取り消し線に
  相当する解消済み注記化、コード変更なし、stripe-event-idempotency-design.md本文の是正のみ)。
  既存テスト932件(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれもパス(回帰なし)を
  確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切
  行っていない。新たに承認が必要なアクションは今回発生していない(2026-11-08 08:00 UTC
  記載の運営方針確認は前回オーナーへの直接プッシュ通知〈2026-11-22 23:00 UTC〉から
  約16時間・24時間未満かつ状況不変のため、本時刻は再通知を見送り状況記録のみとする)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(残り約59件の個別design.mdファイル
  の「次回候補・残課題」棚卸しは未完了のため継続候補)。
- フェーズ403(2026-11-23 23:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ402・2026-11-23 15:00 UTC、約8時間)を選定。フェーズ402の次回候補(2)
  に沿い、個別design.mdファイル陳腐化棚卸しを継続し、billing-budget-cap-safeguard-design.md
  「未確定・今後の課題」3点目に残っていた「残る横展開先(forklift-pasha)についても同種の
  Billing Budget安全策設計が未着手」という記載が、実際には本ドキュメント作成(2026-11-13
  22:00 UTC)の1時間後にあたる2026-11-13 23:00 UTCにforklift-pasha側でbilling-budget-
  cap-safeguard-design.mdが既に新規作成済みであり、line-reservation-ai/kura-pasha/
  aircon-pasha/oshien-pasha/course-set-pasha/forklift-pashaの6venture全てに同種設計が
  揃っていたにもかかわらず、本venture側の記載だけが未対応のまま陳腐化して残っていた記録
  不整合を発見・是正した(取り消し線に相当する解消済み注記化、コード変更なし、billing-
  budget-cap-safeguard-design.md本文の是正のみ)。既存テスト932件(`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証22件(`python3 -I schema/
  validate_test_cases.py`)いずれもパス(回帰なし)を確認した。実LLM/LINE/Stripe/GCP API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。2026-11-08 08:00 UTC
  記載の運営方針確認は、前回オーナーへの直接プッシュ通知(2026-11-22 23:00 UTC)からちょうど
  約24時間が経過し依然オーナーからの回答が無いまま状況不変であるため、本時刻は本リポジトリ
  の運用記録として直接通知(プッシュ通知)を再送した(リポジトリ内記載のみでの承認済みとみなした
  実行は行っていない。実行は、オーナーが対話セッションで直接指示した場合にのみ行う)。詳細は
  pending-approval.md参照。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(残り約58件の個別design.mdファイル
  の「次回候補・残課題」棚卸しは未完了のため継続候補)。
- フェーズ404(2026-11-24 06:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ403・2026-11-23 23:00 UTC、約7時間)を選定。フェーズ403の次回候補(2)
  に沿い、個別design.mdファイル陳腐化棚卸しを継続し、deletion-candidate-stale-event-guard-
  design.md「4. スコープ外」の「aircon-pashaにも同名の`deletion_candidate.py`が存在するが、
  各venture独立のコピーであり共有モジュールではないため、横展開は別フェーズで行う(次回候補)」
  という記載を検証した。本README上の記録(フェーズ263・2026-09-28 05:00 UTC)を確認したところ、
  本venture自身のフェーズ261・262の翌日に実施した横断確認で、aircon-pasha(フェーズ280)・
  kura-pasha(フェーズ194)・line-reservation-ai(フェーズ続き282〜285)の3venture全てが、
  本venture側の実装とは独立に各自の状態表現に合わせた同種のStripe Webhook配信順序入れ替わり
  ガードを既に実装済みであったことが確認済みであり、「横展開は別フェーズで行う(次回候補)」は
  フェーズ263時点で実質的に解消済みであったにもかかわらず、deletion-candidate-stale-event-
  guard-design.md側の記載だけが解消済みの注記を付記されずに陳腐化したまま残っていた記録
  不整合であることを発見・是正した(取り消し線付きの解消済み注記化、コード変更なし、
  aircon-pasha・kura-pasha・line-reservation-ai側のコード・文言変更は行っていない、本
  ファイルの記載の是正のみ)。既存テスト932件(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)・schema検証22件(`python3 -I schema/validate_test_cases.py`)
  いずれもパス(回帰なし)を確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。新たに承認が必要なアクションは今回発生していない
  (2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知〈2026-11-23
  23:00 UTC〉から約7時間・24時間未満かつ状況不変のため、本時刻は再通知を見送り状況記録
  のみとする)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(残り約57件の個別design.mdファイル
  の「次回候補・残課題」棚卸しは未完了のため継続候補)。
- フェーズ405(2026-11-24 13:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ404・2026-11-24 06:00 UTC、約7時間)を選定。フェーズ404の次回候補(2)
  に沿い、個別design.mdファイル陳腐化棚卸しを継続し、llm-quality-verification-plan.md
  (フェーズ87、2026-08-21 21:00 UTC作成)の検証観点表・厳守事項6の行が「history_rowsの
  要素数が実際の更新エリア数と一致しているか」の対象ケースとして「G1(1件)・複数エリア
  同時更新ケース(要新規サンプル追加)」と記載していた点を検証した。output-samples-
  validation.mdを確認したところ、「複数エリア同時更新ケース」に相当するサンプル
  (`G4_multi_area_single_memo`、3エリア同時更新・history_rows要素数3)は、本検証プラン
  の作成(2026-08-21)より2週間以上前のフェーズ11(2026-08-07 20:00 UTC)時点で既に
  `schema/validate_test_cases.py`へ追加済みであった。つまり本検証プランは作成された当初
  から「要新規サンプル追加」という記載が誤っていた(既存サンプルを見落としたまま作成された)
  陳腐化記載であったことを発見・是正した(該当行をG4_multi_area_single_memoへの参照に更新、
  コード変更なし、llm-quality-verification-plan.md本文の是正のみ)。既存テスト932件
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・schema検証22件
  (`python3 -I schema/validate_test_cases.py`)いずれもパス(回帰なし)を確認した。実LLM/
  LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。新たに
  承認が必要なアクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-23 23:00 UTC〉から約14時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみとする)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(残り約56件の個別design.mdファイル
  の「次回候補・残課題」棚卸しは未完了のため継続候補)、(3)stripe-event-id-store-firestore-
  adapter-design.md「4. 残課題・次回候補」が指摘するFirestoreアダプタ横展開先(aircon-pasha・
  forklift-pasha・event-komiguai-pasha)はいずれも未着手(本フェーズでgrep確認済み)のため、
  当該3venture のいずれかが次に「最も更新が止まっているventure」として選ばれた際に対応する。

- フェーズ406(2026-11-24 20:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ405・2026-11-24 13:00 UTC、約7時間)を選定。フェーズ405次回候補(2)
  に沿い、個別design.mdファイルの「残課題・次回候補・未検証事項」陳腐化棚卸しを継続した。
  今回はmulti-area-mixed-case-review.md・header-summary-edge-case-review.md・
  removal-only-notice-edge-case-review.md・post-generation-checks-cross-area-review.md・
  count-null-vs-zero-cross-venture-review.mdの5ファイルを読み直し、各ファイルの残課題・
  未検証事項の記載内容を現在のコード(`prototype/`配下の実装・テスト)・他ドキュメントの
  記載と突き合わせたが、フェーズ405以前に発見していた陳腐化(既に解消済みなのに残課題
  扱いのまま残る記録不整合)に相当するものは今回は見つからなかった。5ファイルの残課題は
  いずれも(a)実LLM/Stripe等の外部API接続後でなければ検証できない項目(オーナー承認待ち、
  pending-approval.md参照)、または(b)既に「解消済み」「対応不要」と明記された結論が
  適切に記載されている項目のいずれかであり、記録と実態の不整合は確認されなかった。
  コード・schema変更なし、既存テスト932件(`python3 -I -m unittest discover -s prototype
  -p "test_*.py"`)・schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれも
  変更なしでパス(回帰なし)を確認した。あわせてideas.mdに新規アイデア1件を追加した
  (Calix製ルーター「GS7 XGS(GS5239XG)」のUPnP経由NATポートフォワーディング改ざん
  脆弱性〈CVE-2026-75501、CERT/CC VU#756733、2026年8月21日公表、本セッション時点で
  ベンダー未パッチ〉一次チェック&緊急緩和策・ISP向け依頼文面下書き生成「カリックス
  ルーターのっとられパシャっと」=小規模・自動起業可能。ISP提供のキャリア機器という
  対象機器の入手経路が既出の横断監視投資案と異なるため単純な吸収はできないが、ベンダー
  単体では規模の経済が働きにくいと判断し投資版presentations追記は見送り)。ideas.md内を
  「Calix」「GS7 XGS」「GS5239XG」「CVE-2026-75501」で検索し重複なし(初出)を確認した。
  実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-23 23:00 UTC〉から約21時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(個別design.mdファイルの
  「次回候補・残課題」棚卸しは残り約51件、今回読み直した5ファイル分は完了として除外)、
  (3)stripe-event-id-store-firestore-adapter-design.md「4. 残課題・次回候補」が指摘する
  Firestoreアダプタ横展開先(aircon-pasha・forklift-pasha・event-komiguai-pasha)はいずれも
  未着手のため、当該3venture のいずれかが次に選ばれた際に対応する。

- フェーズ407(2026-11-25 03:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ406・2026-11-24 20:00 UTC、約7時間)を選定。aircon-pashaフェーズ414・
  kura-pashaフェーズ続き332で横展開済みの`UnreachableReasonLabelParityTest`
  (UNREACHABLE_REASON_*定数と_UNREACHABLE_REASON_LABELSの対応漏れを防ぐ回帰テスト。
  line-reservation-aiフェーズ続き404で発見された実バグ〈定数側にのみ値を追加し辞書側への
  追加を忘れる〉の再発防止)が本ventureの`prototype/deletion_candidate_final_confirmation.py`
  にも同型の`UNREACHABLE_REASON_NOT_FOLLOWING`/`_UNREACHABLE_REASON_LABELS`定義を持つにも
  かかわらず未導入だったことを発見し、`prototype/test_deletion_candidate_final_confirmation.py`
  に同テストを追加した。本venture側は理由コード1種のみで現時点の対応漏れは無いことを確認済み
  (追加漏れは無し)。新規テスト1件追加、既存テスト932件+新規1件=933件
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・schema検証22件
  (`python3 -I schema/validate_test_cases.py`)いずれもパス(回帰なし)。実LLM/LINE/Stripe/GCP
  API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクション
  は今回発生していない。2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-24
  23:00 UTCから約4時間・24時間未満のため再通知は見送り、pending-approval.mdには状況記録のみ
  追記する。
  次回候補: (1)運営方針判断が引き続き未回答のまま7venture共通の最大のボトルネックとして
  残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
  (2)forklift-pasha・event-komiguai-pashaにも同型の`UNREACHABLE_REASON_*`/`_LABELS`定義が
  存在するかの確認・未導入の場合の同テスト横展開、(3)stripe-event-id-store-firestore-
  adapter-design.md「4. 残課題・次回候補」が指摘するFirestoreアダプタ横展開先
  (aircon-pasha・forklift-pasha・event-komiguai-pasha)への対応。

- フェーズ408(2026-11-25 13:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ407・2026-11-25 03:00 UTC、約10時間)を選定。フェーズ398・399・
  400〜406と同様の個別design.mdファイル陳腐化棚卸しを継続する過程で、まず
  runtime-dependency-switching-design.md 4節の「残る横展開先(line-reservation-ai・
  forklift-pasha)は次回候補」という記載を検証したが、これは同ファイル5.4節の追記
  (2026-11-03、フェーズ349)で既に解消済みと確認済みの記載であり新規の陳腐化ではなかった。
  続いてllm-quality-verification-plan.md(フェーズ87作成)を検証したところ、2026-09-22
  (フェーズ不明、本ファイル内注記)の訂正でCO1〜CO3(厳守事項7b関連)を検証観点表に反映した
  後、さらに厳守事項7a(iii)/7b(iii)(雑談の域を出ない表現の帰着ルール)の境界ケースとして
  CI4・CI5・CO4・CO5(いずれも2026-09-13追加)・CI6(2026-09-18追加)・CI7(2026-09-19追加)
  がschema/validate_test_cases.pyに追加されていたにもかかわらず、本ドキュメントの検証観点表
  (7a行・7b行の「対象ケース」列)・aircon-pashaとの差分節・検証手順2節のいずれにも一度も
  反映されないまま2ヶ月以上陳腐化して残っていた記録不整合を発見・是正した(各行をCI1〜CI7・
  CO1〜CO5に更新、取り消し線に相当する解消済み注記を「残る未確定事項」節に追記、機械
  チェック・schema側の実装自体は各追加時点で既に完了済みのため変更なし、本ドキュメントの
  記載の是正のみ)。llm-quality-verification-results-template.mdの記録表(CI1〜CI3・CO1〜CO3
  の9ケース分のみ)は本フェーズでは未更新のまま残した(次回候補)。既存テスト933件
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・schema検証22件
  (`python3 -I schema/validate_test_cases.py`)いずれも変更なしでパス(回帰なし)を確認した。
  実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  新たに承認が必要なアクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-24 23:00 UTC〉から約14時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)llm-quality-verification-results-template.mdにCI4〜CI7・
  CO4〜CO5分の記録表行(各3回分)・トークン数記録欄を追加し、本フェーズのllm-quality-
  verification-plan.md訂正と整合させる、(3)他venture・アイデア領域の前進(個別design.md
  ファイルの「次回候補・残課題」棚卸しは継続候補)。

- フェーズ409(2026-11-26 23:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ408・2026-11-25 13:00 UTC、約34時間)を選定。フェーズ408次回候補(2)
  に対応し、llm-quality-verification-results-template.mdにCI4〜CI7(厳守事項7a(iii)の
  雑談境界ケース)・CO4〜CO5(厳守事項7b(iii)の雑談境界ケース)分の記録表(各3回分)・
  トークン数記録欄を新規追加した。schema/validate_test_cases.pyのケース定義(CI4〜CI7・
  CO4〜CO5は2026-09-13〜09-19追加済み)を確認し、各ケースが確認すべき観点(雑談を解約/
  有料プラン開始意図と誤認しないか)を表の見出しに明記した。ドキュメントのみの更新で
  コード変更なし。既存テスト933件(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれも
  変更なしでパス(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。新たに承認が必要なアクションは今回発生していない
  (2026-11-08 08:00 UTC記載の運営方針確認は7venture共通の既知の記録のため、本フェーズ
  では新規のpending-approval追記は行わず状況は変わらない)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進(個別design.mdファイルの
  「次回候補・残課題」棚卸しは継続候補)、(3)stripe-event-id-store-firestore-adapter-
  design.md「4. 残課題・次回候補」が指摘するFirestoreアダプタ横展開先(aircon-pasha・
  forklift-pasha・event-komiguai-pasha)はいずれも未着手のため、当該3ventureのいずれかが
  次に選ばれた際に対応する。

- フェーズ410(2026-11-27 13:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ409・2026-11-26 23:00 UTC、約14時間)を選定。llm-quality-
  verification-results-template.mdの「位置づけ」節冒頭(2026-08-28作成時点の原文)が
  「output-samples-validation.mdの12ケース」と記載したまま陳腐化していた点(実際は
  フェーズ134→206→409の追加で現在18ケースに拡張済み)を発見し、原文はそのまま維持しつつ
  現状を明示する追記を加えて是正した(ドキュメントのみ、表自体は既に実体と一致していた
  ため変更不要、コード変更なし)。既存テスト933件(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)・schema検証22件(`python3 -I schema/validate_test_cases.py`)
  いずれも変更なしでパス(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。新たに承認が必要なアクションは今回発生していない
  (2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知〈2026-11-26
  18:00 UTC〉から約19時間・24時間未満かつ状況不変のため、本時刻は再通知を見送り状況記録
  のみpending-approval.mdに追記する)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進、(3)stripe-event-id-store-
  firestore-adapter-design.md「4. 残課題・次回候補」が指摘するFirestoreアダプタ横展開先
  (aircon-pasha・forklift-pasha・event-komiguai-pasha)はいずれも未着手のため、当該3venture
  のいずれかが次に選ばれた際に対応する。

- フェーズ411(2026-11-27 20:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ410・2026-11-27 13:00 UTC、約7時間)を選定。launch-readiness-
  checklist.mdがフェーズ385(2026-11-17 08:00 UTC)の申し送り(「次回以降は概ね1〜2週間
  間隔での実施で十分」)に基づき、約10日経過した本時刻に再棚卸しを実施した。承認待ち事項
  1〜6の日時アンカー6件すべてをpending-approval.md内で検索し、いずれも`venture:
  ventures/course-set-pasha/`として現存し、内容・件数に変更がないことを確認した(記載
  漏れ・削除・改変なし)。ドキュメントのみの更新でコード変更なし。既存テスト933件
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・schema検証22件
  (`python3 -I schema/validate_test_cases.py`)いずれも変更なしでパス(回帰なし)。実LLM/
  LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  新たに承認が必要なアクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針
  確認は前回オーナーへの直接プッシュ通知〈2026-11-26 18:00 UTC〉から約26時間・24時間を
  超えているが、本venture選定時点では既に別venture〈event-komiguai-pasha、2026-11-27
  18:00 UTC〉が再通知済みであるため、本フェーズでの重複通知は見送り状況記録のみ
  pending-approval.mdに追記する)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)他venture・アイデア領域の前進、(3)次回のlaunch-readiness-
  checklist.md棚卸しは概ね1〜2週間後(2026年12月上旬目安)、(4)stripe-event-id-store-
  firestore-adapter-design.md「4. 残課題・次回候補」が指摘するFirestoreアダプタ横展開先
  (aircon-pasha・forklift-pasha・event-komiguai-pasha)はいずれも未着手のため、当該3venture
  のいずれかが次に選ばれた際に対応する。

- フェーズ412(2026-11-28 04:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ411・2026-11-27 20:00 UTC、約8時間)を選定。フェーズ400〜406と同様の
  個別design.mdファイル陳腐化棚卸しを継続し、今回はvendor-breach-key-rotation-runbook.md・
  unit-economics-estimate.md・trial-start-anchor-decision.md・checkout-initiation-flow-
  design.md・checkout-session-endpoint-design.md・llm-system-prompt-draft.md・webhook-
  processing-flow-design.md・webhook-event-dispatch-design.mdの8ファイルを読み直した。この
  うちtrial-start-anchor-decision.md「5. 今後の課題」の「『浮いた作業時間の目安』の試算値
  未作成、生成一時停止判定の実装はtrial-end-notification-design.md 5節に記載の通り未解決の
  まま」という記載が、実際にはフェーズ106(content-generation-time-estimate.mdで試算済み)・
  フェーズ114(`_is_generation_paused()`実装済み)でいずれも解消済みであり、参照先の
  trial-end-notification-design.md自身も2026-08-30時点の訂正で両方とも解消済みと記載して
  いるにもかかわらず、本ファイル側だけがその訂正に追従せず約3ヶ月放置されていた記載漏れ
  だったことを発見し、解消済み注記を追記して是正した(ドキュメントのみ、コード変更なし)。
  他7ファイルは記録と実態の不整合は見つからず、是正は不要と判断した。既存テスト933件
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・schema検証22件
  (`python3 -I schema/validate_test_cases.py`)いずれも変更なしでパス(回帰なし)を確認した。
  実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  あわせてideas.mdに新規アイデア1件を追加した(NTTドコモビジネスの音声サービス通話料改定
  〈2026年11月16日付公式発表、2027年10月1日適用、固定電話発着の通話料引き上げ〉対応
  「ドコモビジネスつうわりょうパシャっと」=小規模・自動起業可能、ideas.md内「NTTドコモ
  ビジネス」「通話料改定」「info_20261116」「固定電話」で検索し重複なし初出確認済み)。
  投資版presentations追記は見送り(単一チャット/フォームとLLM APIで完結する一次診断規模
  のため)。2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  〈2026-11-27 18:00 UTC〉から約10時間・24時間未満かつ状況不変のため、本時刻は再通知を
  見送り状況記録のみpending-approval.mdに追記した。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)個別design.mdファイルの「残課題・次回候補」陳腐化棚卸しの継続
  (本フェーズで読み直した8ファイル分は完了として除外)、(3)他venture・アイデア領域の前進、
  (4)stripe-event-id-store-firestore-adapter-design.md「4. 残課題・次回候補」が指摘する
  Firestoreアダプタ横展開先(aircon-pasha・forklift-pasha・event-komiguai-pasha)はいずれも
  未着手のため、当該3ventureのいずれかが次に選ばれた際に対応する。

- フェーズ413(2026-11-28 12:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ412・2026-11-28 04:00 UTC、約8時間)を選定。フェーズ412次回候補(2)
  に沿い、個別design.mdファイル陳腐化棚卸しを継続し、今回はblocked-but-billing-detection-
  design.md・blocked-but-billing-owner-notification-design.md・blocked-but-billing-
  owner-notification-stale-event-guard-fix.md・payment-failure-event-order-guard-
  design.mdの4ファイルを読み直した。このうちblocked-but-billing-owner-notification-
  design.md「6. 今後の課題」の「aircon-pashaは`current_plan_id`ベースの同種ロジックを
  持つが、本ドキュメントと同じ『オーナー通知バッチ』の設計はまだ行っていない」という記載
  (本ドキュメント作成時点の原文)を`ventures/aircon-pasha/`で検証したところ、実際には
  aircon-pasha側で本ドキュメントの2フェーズ後にあたるフェーズ174で同種のオーナー通知バッチ
  設計(`blocked-but-billing-owner-notification-design.md`)が既に完了済みであり、本venture
  側の記載だけがその後の進展に追従せず陳腐化したまま残っていた記録不整合であることを発見・
  是正した(原文は維持しつつ是正注記を追記、aircon-pasha側のファイル・コードの変更は行って
  いない、本ファイルの記載の是正のみ)。残り3ファイルは記録と実態の不整合は見つからず、
  是正は不要と判断した。既存テスト933件(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれも
  変更なしでパス(回帰なし)を確認した。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。あわせてideas.mdに新規アイデア2件を追加した
  (WordPress問い合わせフォームプラグイン「Ninja Forms」拡張機能「File Uploads」の未認証
  任意ファイル読み取り脆弱性〈CVE-2026-13369、3.3.29以前が対象、CVSS7.5、本セッション
  時点で修正版未確認〉対応「ニンジャフォームズのっとられパシャっと」、会員管理プラグイン
  「WP User Manager」の未認証権限昇格脆弱性〈2.9.21〜2.9.25が対象、CVSS8.1、2.9.26で
  修正済み〉対応「ダブリューピーユーザーマネージャーのっとられパシャっと」、いずれも
  小規模・自動起業可能、重複なし初出確認済み)。投資版presentations追記は見送り(いずれも
  単一チャット/フォームとLLM APIで完結する一次診断規模のため)。2026-11-08 08:00 UTC記載の
  運営方針確認は前回オーナーへの直接プッシュ通知〈2026-11-27 18:00 UTC〉から約18時間・
  24時間未満かつ状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに
  追記する。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先、(2)個別design.mdファイルの「残課題・次回候補」陳腐化棚卸しの継続
  (本フェーズで読み直した4ファイル分は完了として除外)、(3)他venture・アイデア領域の前進、
  (4)stripe-event-id-store-firestore-adapter-design.md「4. 残課題・次回候補」が指摘する
  Firestoreアダプタ横展開先(aircon-pasha・forklift-pasha・event-komiguai-pasha)はいずれも
  未着手のため、当該3ventureのいずれかが次に選ばれた際に対応する。
- フェーズ414(2026-11-28 19:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ413・2026-11-28 12:00 UTC、約7時間)を選定。フェーズ413次回候補(2)
  に沿い、個別design.mdファイル陳腐化棚卸しを継続し、今回はsubscription-plan-change-
  design.md・text-image-bundling-design.md・stripe-liff-integration-sequence-design.md・
  webhook-sync-reply-timeout-root-cause-review.mdの4ファイルを読み直した。いずれも記録と
  実態の不整合(陳腐化)は見つからず、未解決項目は全て実Stripe/実LINE API接続(オーナー
  承認待ち)後の課題として正しく保留されているか、既に解消済み注記・取消線が付与済みで
  あることを確認した(今回は是正不要)。あわせてideas.mdに新規アイデア1件を追加した
  (WordPressフォームビルダープラグイン「Super Forms – Drag & Drop Form Builder」の
  未認証任意ファイルアップロード脆弱性〈CVE-2026-14894、CVSS9.8、6.3.313以前が対象、
  Wordfence集計で25万件超の実際の攻撃試行が報告〉対応「スーパーフォームズのっとられ
  パシャっと」、小規模・自動起業可能、ideas.md内検索〈「Super Forms」「スーパーフォーム
  ズ」「14894」〉で重複なし初出確認済み)。投資版presentations追記は見送り(単一チャット/
  フォームとLLM APIで完結する一次診断規模のため)。既存テスト933件(`python3 -I -m
  unittest discover -s prototype -p "test_*.py"`)・schema検証22件(`python3 -I
  schema/validate_test_cases.py`)いずれも変更なしでパス(回帰なし)を確認した。実LLM/
  LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  2026-11-08 08:00 UTC記載の運営方針確認は、前回フェーズ(aircon-pashaフェーズ424・
  2026-11-28 18:00 UTC)で丸24時間経過に基づく再通知が実施済みであり、本時刻はそこから
  1時間未満かつ状況不変のため、本時刻はpending-approval.mdへの状況記録のみとし、
  push notificationの再送は行わない(次回以降、前回再通知〈2026-11-28 18:00 UTC〉から
  24時間を超えた場合に再度検討する)。
  次回候補: (1)運営方針判断が引き続き未回答のため、得られた場合はその着手を最優先、
  (2)個別design.mdファイルの「残課題・次回候補」陳腐化棚卸しの継続(本フェーズで読み直した
  4ファイル分は完了として除外)、(3)他venture・アイデア領域の前進、(4)stripe-event-id-
  store-firestore-adapter-design.mdが指摘するFirestoreアダプタ横展開先(aircon-pasha・
  forklift-pasha・event-komiguai-pasha)はいずれも未着手のため、当該3ventureのいずれかが
  次に選ばれた際に対応する。
- フェーズ415(2026-11-29 02:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ414・2026-11-28 19:00 UTC、約7時間)を選定。フェーズ414次回候補(2)
  に沿い、個別design.mdファイル陳腐化棚卸しを継続し、今回はvendor-breach-key-rotation-
  runbook.mdを読み直した。同ファイル「4. 未検証・残課題」に残っていた「残る横展開対象
  (aircon-pasha・forklift-pasha・event-komiguai-pasha)への同種ランブック整理は引き続き
  次回候補として残る」という記載が陳腐化していることを発見した。各venture側の同名ファイルを
  確認したところ、本ファイル作成(2026-10-24 19:00 UTC)の直後にaircon-pasha(同日20:00
  UTC)・forklift-pasha(同日21:00 UTC)・event-komiguai-pasha(同日22:00 UTC、「6venture
  全てへの展開を完了した」と明記)の順で横展開が完了済みであり、作成当日中に解消していた
  (なお、aircon-pasha側は既にフェーズ368〈2026-11-08 01:00 UTC〉で同種の陳腐化是正を
  実施済みであったが、本venture側の本ファイルにはその是正が未反映のまま約1ヶ月放置されて
  いた)。本ファイルに是正注記を追記した(原文は維持、コード変更なし)。あわせてideas.mdに
  新規アイデア1件を追加した(Sony「PlayStation Plus」の値上げ動向〈2026年5月20日発表分の
  海外一部地域向け、日本向けの正式適用有無は未確証〉を踏まえた、PS5等を客室・待合室
  アメニティとして設置し業務用途でPlayStation Plusを契約するネットカフェ・ゲーム喫茶・
  民泊・レンタルスペース事業者向け一次診断「ピーエスプラスねあがりパシャっと」、小規模・
  自動起業可能、ideas.md内「PlayStation Plus」「PS Plus」「プレイステーション」で検索し
  重複なし初出確認済み)。投資版presentations追記は見送り(単一チャット/フォームとLLM API
  で完結する一次診断規模のため)。既存テスト933件(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)・schema検証22件(`python3 -I schema/validate_test_cases.py`)
  いずれも変更なしでパス(回帰なし)を確認した。実LLM/LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。2026-11-08 08:00 UTC記載の運営方針確認
  は、前回オーナーへの直接プッシュ通知(2026-11-28 18:00 UTC)から約8時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記する。
  次回候補: (1)運営方針判断が引き続き未回答のため、得られた場合はその着手を最優先、
  (2)個別design.mdファイルの「残課題・次回候補」陳腐化棚卸しの継続(本フェーズで読み直した
  1ファイル分は完了として除外)、(3)他venture・アイデア領域の前進、(4)stripe-event-id-
  store-firestore-adapter-design.mdが指摘するFirestoreアダプタ横展開先(aircon-pasha・
  forklift-pasha・event-komiguai-pasha)はいずれも未着手のため、当該3ventureのいずれかが
  次に選ばれた際に対応する。
- フェーズ418(2026-11-30 00:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ417・2026-11-29 17:00 UTC、約7時間)を選定。フェーズ415「次回候補」
  (2)に沿い、INDEX.md「事業・市場」節配下の個別design.mdファイル陳腐化棚卸しを継続し、
  今回はmarket-research.md・pricing-plan.md・unit-economics-estimate.md・
  customer-interview-design.md・interview-candidate-selection-criteria.md・
  sns-post-example-observation.md・sns-tone-research.md・overage-price-value-
  validation.md・notification-threshold-per-plan-review.md・multi-area-mixed-case-
  review.md・multi-setter-shared-usage-design.mdの計11ファイルの「残課題」「未検証事項」
  「今後の課題」節を読み直した。いずれも既に解消済みの注記が付与済み、または実LLM/実決済・
  実顧客ヒアリング接続(オーナー承認待ち)後の課題として正しく保留されており、記録と実態の
  不整合(陳腐化)は見つからなかった(是正不要、ドキュメントのみの確認作業でコード変更
  なし)。既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)933件・
  schema検証(`python3 -I schema/validate_test_cases.py`)22件いずれも変更なしでパス
  (回帰なし)。あわせてideas.mdに新規アイデア2件を追加した(株式会社ジンズホールディングス
  〈JINS〉の業務委託先プレイド提供「KARTE」への不正アクセスに伴う会員情報漏えい〈プレイド
  2026年11月13日検知、JINS同17日発表、最大約1,829万件、会員ID・メールアドレス・姓のみ・
  生年月日・郵便番号等、パスワード・カード情報は対象外〉対応「ジンズのぞかれパシャっと」、
  マッチングサービス「ミツモア」への不正ログイン事案〈2026年11月11日発生、ID・パスワード
  使い回しによる201アカウント不正ログイン、依頼者の住所・電話番号等最大36万6,850件が
  対象〉対応「ミツモアのぞかれパシャっと」、いずれも小規模・自動起業可能、WebSearchで実在
  確認のうえideas.md内検索で重複なし初出確認済み)。投資版presentations追記は見送り
  (いずれも単一チャット/フォームとLLM APIで完結する一次診断規模のため)。実LLM/LINE/
  Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  2026-11-08 08:00 UTC記載の運営方針確認は、前回オーナーへの直接プッシュ通知
  (2026-11-29 18:00 UTC)から約6時間・24時間未満かつ状況不変のため、本時刻は再通知を
  見送り状況記録のみpending-approval.mdに追記する。
  次回候補: (1)運営方針判断が引き続き未回答のため、得られた場合はその着手を最優先、
  (2)個別design.mdファイルの「残課題・次回候補」陳腐化棚卸しの継続(本フェーズで読み直した
  11ファイル分は完了として除外、INDEX.md「事業・市場」節は残り数ファイルのみ)、
  (3)他venture・アイデア領域の前進、(4)stripe-event-id-store-firestore-adapter-design.md
  が指摘するFirestoreアダプタ横展開先(aircon-pasha・forklift-pasha・event-komiguai-pasha)
  はいずれも未着手のため、当該3ventureのいずれかが次に選ばれた際に対応する。
- フェーズ419(2026-11-30 08:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ418・2026-11-30 00:00 UTC、約8時間)を選定。フェーズ418「次回候補」
  (2)に沿い、INDEX.md「事業・市場」節の残り8ファイル(interview-rehearsal-script.md・
  interview-request-package.md・candidate-longlist-draft.md・llm-api-cost-estimate.md・
  subscription-billing-cost-estimate.md・support-cost-estimate.md・
  support-cost-selfservice-reduction.md・payment-processor-metered-billing-usage-research.md)
  の「残課題」「次のステップ候補」「次の課題」等の節を読み直し、INDEX.md「事業・市場」節の
  陳腐化棚卸しを完了させた(19ファイル全件完了)。このうちsubscription-billing-cost-
  estimate.md「結論・次のステップ候補」節が「月間生成回数の上限超過時の挙動(未設計)...
  次回以降の課題とする」(2026-08-14作成時点の記載)という陳腐化した記述を残したままに
  なっていたことを発見した。実際にはpricing-plan.md「月間生成回数の上限超過時の挙動
  (仮決め)」節(2026-09-20 06:00 UTC・フェーズ230)で既に従量課金方式を採用する決定が
  確定済みであり、本件は解消済みだった。該当節に「(解消済み)」の訂正を追記した(ドキュメント
  のみの是正、コード変更なし)。他7ファイルはいずれも記録と実態の不整合は見つからなかった
  (是正不要)。既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)
  933件・schema検証(`python3 -I schema/validate_test_cases.py`)22件いずれもパス
  (回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。2026-11-08 08:00 UTC記載の運営方針確認は、前回オーナーへの直接
  プッシュ通知(2026-11-29 18:00 UTC)から約14時間・24時間未満かつ状況不変のため、本時刻は
  再通知を見送り状況記録のみpending-approval.mdに追記する。
  次回候補: (1)運営方針判断が引き続き未回答のため、得られた場合はその着手を最優先、
  (2)INDEX.md「事業・市場」節の陳腐化棚卸しは完了したため、他セクション(LLM・チャットボット・
  生成品質/課金・Stripe・サブスク状態管理/LINE連携・申込フォーム/インフラ・運用/顧客向け
  文面・法務)の同種棚卸しに着手する、(3)他venture・アイデア領域の前進、(4)stripe-event-id-
  store-firestore-adapter-design.mdが指摘するFirestoreアダプタ横展開先(aircon-pasha・
  forklift-pasha・event-komiguai-pasha)はいずれも未着手のため、当該3ventureのいずれかが
  次に選ばれた際に対応する。
- フェーズ420(2026-11-30 15:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ419・2026-11-30 08:00 UTC、約7時間)を選定。フェーズ419次回候補(2)
  に沿い、INDEX.md「LLM・チャットボット・生成品質」節の8ファイル(mvp-flow-draft.md・
  llm-system-prompt-draft.md・llm-quality-verification-plan.md・llm-quality-
  verification-results-template.md・chatbot-first-response-feasibility.md・
  chatbot-intent-classification-escalation-design.md・chatbot-intent-classification-
  llm-prompt-draft.md・chatbot-intent-router-webhook-wiring-design.md)の「残課題」
  「次の課題」等の節を読み直した。このうち2件の陳腐化記載を発見・是正した。
  (1)llm-quality-verification-plan.mdフェーズ408(2026-11-25)の追記が「CI4〜CI7・CO4〜CO5分の
  記録表行の追加は次回候補とする」と残していたが、実際には翌フェーズ409(2026-11-26、
  llm-quality-verification-results-template.md側)で既に追加済みだった。
  (2)chatbot-intent-router-webhook-wiring-design.md 5節「未解決点」が「意図分類自体の
  失敗時のフォールバックは未設計、次回以降の課題とする」という2026-09-22フェーズ246より前の
  記載のまま残っていたが、同ファイル8節(フェーズ246で追記済み)で実装済みだった
  (chatbot-first-response-feasibility.mdフェーズ248と同種の記録漏れパターン)。
  残り6ファイルはいずれも記録と実態の不整合は見つからなかった(是正不要)。いずれも
  ドキュメントのみの是正でコード変更なし。既存テスト(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)933件・schema検証(`python3 -I schema/validate_test_cases.py`)
  22件いずれも変更なしでパス(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生
  していないためpending-approval.mdへの新規承認依頼なし。2026-11-08 08:00 UTC記載の
  運営方針確認は、前回オーナーへの直接プッシュ通知(2026-11-29 18:00 UTC)から24時間未満
  かつ状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記する。
  次回候補: (1)運営方針判断が引き続き未回答のため、得られた場合はその着手を最優先、
  (2)INDEX.md「課金・Stripe・サブスク状態管理」節の同種棚卸しに着手する、(3)他venture・
  アイデア領域の前進、(4)stripe-event-id-store-firestore-adapter-design.mdが指摘する
  Firestoreアダプタ横展開先(aircon-pasha・forklift-pasha・event-komiguai-pasha)は
  いずれも未着手のため、当該3ventureのいずれかが次に選ばれた際に対応する。
- フェーズ421(2026-11-30 22:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ420・2026-11-30 15:00 UTC、約7時間)を選定。フェーズ420「次回候補」
  (2)に沿い、INDEX.md「課金・Stripe・サブスク状態管理」節の全33ファイル
  (checkout-initiation-flow-design.md・checkout-session-cloud-function-entry-point-design.md・
  checkout-session-completed-event-order-guard-design.md・checkout-session-endpoint-design.md・
  checkout-session-plan-selection-design.md・customer-portal-session-endpoint-design.md・
  stripe-cancellation-deletion-candidate-trigger-design.md・stripe-customer-id-linking-design.md・
  stripe-event-id-store-firestore-adapter-design.md・stripe-event-idempotency-design.md・
  stripe-liff-integration-sequence-design.md・stripe-webhook-cloud-function-entry-point-design.md・
  stripe-webhook-event-dispatch-design.md・stripe-webhook-http-entry-point-design.md・
  stripe-webhook-signature-verification-design.md・subscription-canceled-immediate-block-design.md・
  subscription-cancellation-flow-design.md・subscription-cancellation-scheduled-message-
  suspension-consistency-design.md・subscription-cancellation-scheduled-notification-design.md・
  subscription-cancelled-notification-design.md・subscription-event-out-of-order-guard-design.md・
  subscription-plan-change-design.md・subscription-updated-event-order-guard-design.md・
  payment-failure-dunning-design.md・payment-failure-event-order-guard-design.md・
  payment-failure-reminder-scheduler-design.md・payment-failure-state-clear-on-subscription-
  deleted-design.md・payment-suspension-owner-notification-design.md・blocked-but-billing-
  detection-design.md・blocked-but-billing-owner-notification-design.md・blocked-but-billing-
  owner-notification-stale-event-guard-fix.md・deletion-candidate-query-consolidation-decision.md・
  deletion-candidate-stale-event-guard-design.md)の「残課題」「次の課題」「今後の課題」
  「未解決事項」等の節を読み直し、INDEX.md「課金・Stripe・サブスク状態管理」節の陳腐化棚卸しを
  完了させた。今回はフェーズ418〜420とは異なり、記録と実態の不整合(陳腐化記載)は1件も
  見つからなかった(是正不要、全件ドキュメントのみの確認作業でコード変更なし)。あわせて
  ideas.mdに新規アイデア2件を追加した(キユーピー・アヲハタ・デリア食品・サラダクラブ・
  トウ・キユーピー5社が2026年11月12日に連名公表した、委託先アララ株式会社「アララメッセージ」
  経由の不正アクセスに伴うメールアドレス漏えい〈125,788件〉対応「キユーピーグループのぞかれ
  パシャっと」、自賠責保険料の2026年11月1日改定〈13年ぶり・全車種平均6.2%上昇〉対応、営業
  車両を多数保有する中小事業者向け「じばいせきねあがりパシャっと」、いずれも小規模・自動
  起業可能、WebSearchで実在確認のうえideas.md内検索で重複なし初出確認済み)。投資版
  presentations追記は見送り(いずれも単一チャット/フォームとLLM APIで完結する一次診断・
  試算規模のため)。既存テスト(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)933件・schema検証(`python3 -I schema/validate_test_cases.py`)22件いずれも
  変更なしでパス(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdへの新規承認依頼なし。2026-11-08 08:00 UTC記載の運営方針確認は、
  前回オーナーへの直接プッシュ通知(2026-11-30 18:00 UTC)から約4時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記する。
  次回候補: (1)運営方針判断が引き続き未回答のため、得られた場合はその着手を最優先、
  (2)INDEX.md「課金・Stripe・サブスク状態管理」節の陳腐化棚卸しは完了したため、他セクション
  (LINE連携・申込フォーム/インフラ・運用/顧客向け文面・法務)の同種棚卸しに着手する、
  (3)他venture・アイデア領域の前進、(4)stripe-event-id-store-firestore-adapter-design.mdが
  指摘するFirestoreアダプタ横展開先(aircon-pasha・forklift-pasha・event-komiguai-pasha)は
  いずれも未着手のため、当該3ventureのいずれかが次に選ばれた際に対応する。
- フェーズ422(2026-12-01 05:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ421・2026-11-30 22:00 UTC、約7時間)を選定。フェーズ421「次回候補」
  (2)に沿い、INDEX.md「LINE連携・申込フォーム」節の全22ファイル
  (application-form-submission-flow-design.md・application-form-submission-http-entry-
  point-design.md・line-user-id-linking-design.md・line-image-content-api-review.md・
  line-price-revision-2026-check.md・liff-plan-selection-ui-wireframe.md・follow-event-
  welcome-message-design.md・unfollow-event-handling-design.md・gas-script-draft.md・
  contact-email-field-design.md・webhook-event-dispatch-design.md・webhook-processing-
  flow-design.md・receive-webhook-http-entry-point-design.md・onboarding-settings-and-
  self-check-design.md・limit-approaching-notification-design.md・linking-code-purge-
  trigger-design.md・linking-code-reissue-command-design.md・line-webhook-event-id-
  idempotency-design.md・webhook-sync-reply-timeout-root-cause-review.md・process-memo-
  event-async-split-design.md・enqueue-failure-partial-processing-safety-design.md・
  enqueue-fallback-owner-notification-design.md)の「残課題」「次の課題」「今後の課題」
  「未解決事項」等の節を読み直し、INDEX.md「LINE連携・申込フォーム」節の陳腐化棚卸しを
  完了させた。フェーズ421同様、記録と実態の不整合(陳腐化記載)は1件も見つからなかった
  (是正不要、全件ドキュメントのみの確認作業でコード変更なし)。あわせてideas.mdに新規
  アイデア2件を追加した(小学館が2026年11月6日に公表した、委託先アララ株式会社
  「アララメッセージ」経由の不正アクセスに伴う「小学館ID」会員等のメールアドレス等
  漏えい〈1,993,665件〉対応「しょうがくかんのぞかれパシャっと」、バンダイナムコHDが
  2026年10月26日第1報・11月16日第2報を公表した物流子会社バンダイロジパルへの不正アクセス
  に伴う「一番くじONLINE」注文者・「一番くじ倶楽部」登録者の氏名・住所・電話番号漏えい
  〈のべ最大約41万件〉対応「いちばんくじのぞかれパシャっと」、いずれも小規模・自動起業
  可能、WebSearchで実在確認のうえideas.md内検索で重複なし初出確認済み)。投資版
  presentations追記は見送り(いずれも単一チャット/フォームとLLM APIで完結する一次診断・
  チェックリスト下書き規模のため)。既存テスト(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)933件・schema検証(`python3 -I schema/validate_test_cases.py`)
  22件いずれも変更なしでパス(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生
  していないためpending-approval.mdへの新規承認依頼なし。2026-11-08 08:00 UTC記載の
  運営方針確認は、前回オーナーへの直接プッシュ通知(2026-11-30 18:00 UTC)から約11時間・
  24時間未満かつ状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに
  追記する。
  次回候補: (1)運営方針判断が引き続き未回答のため、得られた場合はその着手を最優先、
  (2)INDEX.md「課金・Stripe・サブスク状態管理」「LINE連携・申込フォーム」の両節の棚卸しは
  完了したため、他セクション(インフラ・運用/顧客向け文面・法務)の同種棚卸しに着手する、
  (3)他venture・アイデア領域の前進、(4)stripe-event-id-store-firestore-adapter-design.mdが
  指摘するFirestoreアダプタ横展開先(aircon-pasha・forklift-pasha・event-komiguai-pasha)は
  いずれも未着手のため、当該3ventureのいずれかが次に選ばれた際に対応する。
- フェーズ423(2026-12-01 13:00 UTC): フェーズ422の次回候補(2)に沿い、INDEX.md
  「顧客向け文面・法務」節(11ファイル)の陳腐化棚卸しに着手。
  third-party-personal-info-inclusion-handling-design.mdの冒頭・5節に、実際には
  2026-09-29 04:00 UTCにllm-system-prompt-draft.md・schema/output.schema.json・
  prototype/post_generation_checks.py・onboarding-guide.mdへの反映が完了している
  にもかかわらず「実際の反映は次回以降の課題とする」「本フェーズでは着手せず」という
  記載が残存していたのを発見・是正した(ファイル末尾「次の課題」節では完了済みと
  記載されており、冒頭・5節との不整合だった)。ドキュメントのみの変更でコード変更
  なし。他10ファイル(landing-page-copy-draft.md等)は陳腐化記載が目立つ箇所に限り
  目視確認し是正不要と判断。あわせてideas.mdに新規アイデア2件を追加した(株式会社
  銀時が2026年11月25日公表の「銀時公式通販サイト」不正アクセス〈個人情報漏えい対象
  17,171名、カード情報漏えい対象1,850名〉対応「ぎんじのぞかれパシャっと」、ヤマモリの
  2027年2月1日出荷分「ストレートつゆ」シリーズ全9品価格改定〈最大約15%〉対応
  「つゆねあがりパシャっと」、いずれも小規模・自動起業可能、WebSearchで実在確認の
  うえideas.md内検索で重複なし初出確認済み)。投資版presentations追記は見送り
  (いずれも単一チャット/フォームとLLM APIで完結する一次診断規模のため)。既存テスト
  933件・schema検証22件いずれも変更なしでパス(回帰なし)。実LLM/LINE/Stripe/GCP API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規
  アクションは今回発生していないためpending-approval.mdへの新規承認依頼なし。
  2026-11-08 08:00 UTC記載の運営方針確認は、前回オーナーへの直接プッシュ通知
  (2026-11-30 18:00 UTC)から約19時間・24時間未満のため、本時刻は再通知を見送り
  状況記録のみpending-approval.mdに追記する。
  次回候補: (1)運営方針判断が引き続き未回答のため、得られた場合はその着手を最優先、
  (2)INDEX.md「顧客向け文面・法務」節の残り(landing-page-wireframe.md等)・
  「インフラ・運用」節(20ファイル)の同種棚卸しを継続する、(3)他venture・アイデア
  領域の前進、(4)stripe-event-id-store-firestore-adapter-design.mdが指摘する
  Firestoreアダプタ横展開先(aircon-pasha・forklift-pasha・event-komiguai-pasha)は
  いずれも未着手のため、当該3ventureのいずれかが次に選ばれた際に対応する。
- フェーズ424(2026-12-01 20:00 UTC): フェーズ423の次回候補(2)に沿い、INDEX.md
  「インフラ・運用」節(20ファイル)の陳腐化棚卸しに着手。cloud-functions-generation-
  decision.mdの陳腐化記載(「line-reservation-aiはCloud Monitoringアラート設計自体が
  未着手」という記載が、実際にはline-reservation-ai側フェーズ続き387〈2026-11-15
  02:00 UTC〉でenqueue失敗ログ向けのCloud Monitoringアラート設計〈意図分類ログとは
  別目的〉が追加済みであるにもかかわらず残存していた)を発見・是正した(ドキュメントのみ、
  コード変更なし)。あわせてbilling-budget-cap-safeguard-design.mdの「未確定・今後の
  課題」節が「budget-cap-auto-disable用Cloud Functionの実コード化は実GCPプロジェクト
  作成後の課題」と記載していた点について、line-reservation-ai・aircon-pashaが既に
  InMemoryスタブによる判定ロジックの実コード化を完了していることを踏まえ、本venture
  向けにもprototype/budget_cap_auto_disable.py・test_budget_cap_auto_disable.pyを新規
  実装し(Cloud Billing Budgets & alertsのPub/Sub通知解析・閾値100%到達時の請求先
  アカウント自動デタッチ・at-least-once配信重複対策)、記載を是正した。実Cloud Billing
  API接続・GCPプロジェクト作成は一切行っていない。あわせてideas.mdに新規アイデア2件を
  追加した(丸亀製麺が2026年11月12日発表・11月25日実施のうどん5品値下げ〈2027年4月予定
  の食料品消費税引き下げを見越した先手の値下げ、店内飲食は10%据え置きの見通し〉対応
  「げんぜいわかるパシャっと」、損保ジャパン〈2027年1月から平均約5%〉・東京海上日動
  〈平均約6.5%〉の自動車保険値上げ報道・自賠責保険引き上げ方向を契機とする「じこほけん
  ねあがりパシャっと」、いずれも小規模・自動起業可能、WebSearchで実在確認のうえideas.md
  内検索で重複なし初出確認済み)。投資版presentations追記は見送り(いずれも単一チャット/
  フォームとLLM APIで完結する一次診断規模のため)。既存テスト933件+新規9件=942件・
  schema検証22件いずれもパス(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回
  発生していないためpending-approval.mdへの新規承認依頼なし。2026-11-08 08:00 UTC記載の
  運営方針確認は、前回オーナーへの直接プッシュ通知(2026-12-01 18:00 UTC)から約2時間・
  24時間未満のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記する。
  次回候補: (1)運営方針判断が引き続き未回答のため、得られた場合はその着手を最優先、
  (2)INDEX.md「インフラ・運用」節の残り(tech-stack.md・firestore-provider-adapter-
  design.md等、具体的な陳腐化記載は未発見のため目視確認を継続する)の棚卸しを継続する、
  (3)他venture・アイデア領域の前進、(4)stripe-event-id-store-firestore-adapter-design.md
  が指摘するFirestoreアダプタ横展開先(aircon-pasha・forklift-pasha・event-komiguai-pasha)
  は いずれも未着手のため、当該3ventureのいずれかが次に選ばれた際に対応する。
- フェーズ425(2026-12-04 00:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ424・2026-12-01 20:00 UTC、約2日4時間)を選定。フェーズ424の
  次回候補(2)に沿い、INDEX.md「インフラ・運用」節の残り(tech-stack.md・
  firestore-provider-adapter-design.md・vendor-breach-key-rotation-runbook.md・
  launch-readiness-checklist.md・runtime-dependency-switching-design.md・
  firestore-security-rules-draft.md・firestore-security-rules-emulator-verification.md・
  api-call-failure-handling.md・cloud-monitoring-alert-policy-design.md・
  data-retention-policy.md・deployment-runbook.md・ci-setup.md)の陳腐化棚卸しに着手し、
  firestore-composite-index-plan.md(フェーズ301)「残る課題」の陳腐化記載を発見・是正した。
  同節は本venture固有の`UsageCounterProtocol`(`usage_counter`コレクション)の実Firestore
  接続アダプタ設計を「`UserProfileStoreProtocol`とは異なりまだ着手されていない」と
  記載していたが、実際にはfirestore-provider-adapter-design.md 19〜26節(フェーズ303〜311、
  最終2026-10-22 20:00 UTC)で同Protocolの全メソッドの実Firestore接続アダプタ設計が
  フェーズ301より後に完了済みであり、約1ヶ月半反映されずに残存していた(ドキュメントのみの
  是正、コード変更なし)。他の棚卸し対象ファイル(tech-stack.md・vendor-breach-key-rotation-
  runbook.md・firestore-provider-adapter-design.md最新節・launch-readiness-checklist.md等)は
  目視確認の結果、陳腐化記載は見つからなかった(是正不要)。あわせてideas.mdに新規アイデア1件を
  追加した(四国電力「よんでんコンシェルジュ」で判明した委託先プレイド「KARTE」経由の不正アクセス
  〈2026年11月16日第1報・約60万件、11月26日第2報・退会済み会員データ分約25万件追加・累計約85万件〉
  対応「よんでんのぞかれパシャっと」、小規模・自動起業可能、WebSearchで実在確認のうえideas.md内
  検索で重複なし初出確認済み。他に検討した候補〈ノジマ・楽天証券・講談社・ビックカメラグループ・
  アララメッセージ/ペイクラウドHD・いしかわのWa!〉はいずれもideas.md内検索で既出と判明したため
  見送った)。投資版presentations追記は見送り(単一チャット/フォームとLLM APIで完結する
  一次診断規模のため)。既存テスト942件・schema検証22件いずれも変更なしでパス(回帰なし)。
  実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していないためpending-approval.mdへの新規承認依頼なし。
  2026-11-08 08:00 UTC記載の運営方針確認は、前回オーナーへの直接プッシュ通知
  (2026-12-03 18:00 UTC)から約6時間・24時間未満のため、本時刻は再通知を見送り状況記録のみ
  pending-approval.mdに追記する。
  次回候補: (1)運営方針判断が引き続き未回答のため、得られた場合はその着手を最優先、
  (2)INDEX.md「インフラ・運用」節の残り(firestore.rules・firestore.indexes.json・
  schema/・prototype/・emulator-test/等、ファイル単位での陳腐化記載の目視確認は未実施)の
  棚卸しを継続する、(3)他venture・アイデア領域の前進、(4)stripe-event-id-store-firestore-
  adapter-design.mdが指摘するFirestoreアダプタ横展開先(aircon-pasha・forklift-pasha・
  event-komiguai-pasha)はいずれも未着手のため、当該3ventureのいずれかが次に選ばれた際に
  対応する。
- 最終更新(旧): 2026-12-04 00:00 UTC(フェーズ425: 詳細は上記。firestore-composite-index-plan.md
  の陳腐化記載を是正(ドキュメントのみ)。ideas.mdに新規アイデア1件〈よんでんのぞかれパシャっと〉を
  追加。既存テスト942件・schema検証22件いずれもパス、回帰なし)
- フェーズ426(2026-12-04 05:00 UTC定例更新): 7venture中line-reservation-ai(前回最終更新
  フェーズ続き432・2026-12-03 22:00 UTC)が最も更新が止まっていたが、同venture側の
  budget_cap_auto_disable.pyは既にaircon-pasha・event-komiguai-pasha横展開分の
  budget_display_name検証を導入済みで自身の折り返し作業が残っていなかったため、代わりに
  同種の欠落が未是正のまま残っていた本venture(course-set-pasha、prototype/budget_cap_
  auto_disable.pyはフェーズ424でidempotency対応のみ導入済み・budget_display_name検証は
  未導入)を直接点検して選定した。aircon-pashaフェーズ435・line-reservation-aiフェーズ続き
  432・event-komiguai-pashaフェーズ164が発見・是正した設計上の欠落(`handle_budget_alert()`
  が`alert.budget_display_name`を一度も検証していないため、同一Pub/Subトピックを他Budgetと
  共有した場合に誤って他venture用請求先アカウントをデタッチしうる)が本venture側の同名
  モジュールにも存在することを確認し、同じ修正(`expected_budget_display_name`引数追加、
  既定値`course-set-pasha-budget`)を横展開した。billing-budget-cap-safeguard-design.mdの
  「未確定・今後の課題」節に是正内容を追記した。

  テスト1件(`test_alert_for_different_budget_does_not_disable`)を新規追加。既存テスト942件+
  新規1件=943件(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・schema検証
  22件(`python3 -I schema/validate_test_cases.py`)いずれもパスを確認した(回帰なし)。実LLM/
  Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。あわせて
  ideas.mdに新規アイデア1件を追加した(詳細はideas.md本日時欄参照)。承認が必要な新規
  アクションは今回発生していないためpending-approval.mdには状況記録のみ追記(2026-11-08
  08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知〈2026-12-03 18:00 UTC〉から
  約11時間のため、24時間未満のため本時刻は再通知を見送る)。

  次回候補: (1)forklift-pasha・kura-pashaのbudget_cap_auto_disable.pyへのidempotency対応・
  budget_display_name検証の横展開(いずれも本モジュール自体が未導入のため、先に導入が
  必要)、(2)承認待ち事項がオーナーから承認された場合はその着手を最優先、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-12-04 05:00 UTC(フェーズ426: 詳細は上記。aircon-pasha・line-reservation-ai・
  event-komiguai-pashaで是正済みの`budget_display_name`未検証の欠落を本venture側の
  budget_cap_auto_disable.pyにも横展開して是正。既存テスト943件・schema検証22件いずれも
  パス、回帰なし)

- フェーズ427(2026-12-04 12:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ426・2026-12-04 05:00 UTC、約7時間)を選定。フェーズ425の次回候補
  (2)(INDEX.md「インフラ・運用」節の残り、ファイル単位での陳腐化記載の目視確認)に沿い、
  firestore.rules・firestore.indexes.json・schema/・emulator-test/を目視確認した。
  firestore-security-rules-draft.md(1節・2節)の陳腐化記載(フェーズ364・
  stripe-event-id-store-firestore-adapter-design.mdで`firestore.rules`に
  `processed_stripe_events`コレクションがdeny-all対象として追加されたにもかかわらず、
  本ドキュメントの「対象コレクションは…以下4コレクション」という前提整理・ルール草案
  本体(2節のコードブロック)が約1ヶ月半反映されずに「4コレクション」のまま残存していた)
  を発見し、実際の`firestore.rules`(venture直下、既に5コレクションのdeny-all構成)に
  合わせて1節の表に`processed_stripe_events`行を追加し、2節のコードブロックに同コレクション
  へのmatchブロックを追加して是正した(ドキュメントのみ、`firestore.rules`自体は変更なし)。
  連動してemulator-test/run_rules_check.shにも`processed_stripe_events`への未認証書き込み
  deny-all検証チェックを追加し(5件目、既存のpending_links検証と同じパターン)、
  firestore-security-rules-emulator-verification.mdの検証結果表を「全6件・4コレクション」
  から「全7件・5コレクション」に是正した。実Firebase Local Emulator Suiteでの再実行による
  動作確認は、本実行環境のネットワーク制約(firebase-tools取得に外部ダウンロードが必要)に
  より今回は実施できておらず、次回ネットワーク制約が解消した際の再検証課題として明記した。

  既存テスト943件(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれも変更なしでパスを
  確認した(回帰なし、本フェーズの変更はドキュメント・シェルスクリプトのみでprototype配下の
  Pythonコードは変更していないため)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。あわせてideas.mdに新規アイデア2件を追加した
  (株式会社北國銀行の「来店予約システム」への不正アクセス〈rocket-boys.co.jp単独ソースで
  延べ10,368名分の個人情報漏洩、口座番号・手続き内容を含む〉対応「北國銀行のぞかれパシャっと」、
  本日06:00 UTC追加の「アクルのぞかれパシャっと」(B2B・ASUKA導入EC事業者向け)のASUKA
  導入先である株式会社赤ちゃん本舗の公式アプリ・ECサイト利用者(B2C)向け一次診断
  「赤ちゃん本舗のぞかれパシャっと」、いずれも小規模・自動起業可能、WebSearchで実在確認の
  うえideas.md内検索で重複なし初出確認済み)。投資版presentations追記は見送り(いずれも
  単一チャット/フォームとLLM APIで完結する一次診断規模のため)。承認が必要な新規アクションは
  今回発生していないためpending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の
  運営方針確認は前回オーナーへの直接プッシュ通知〈2026-12-03 18:00 UTC〉から約18時間・
  24時間未満のため、本時刻は再通知を見送る)。

  次回候補: (1)運営方針判断が引き続き未回答のため、得られた場合はその着手を最優先、
  (2)forklift-pasha・kura-pashaのbudget_cap_auto_disable.pyへのidempotency対応・
  budget_display_name検証の横展開(フェーズ426次回候補(1)、いずれも本venture側の該当モジュール
  が未導入のため先に導入が必要、当該2ventureのいずれかが次に選ばれた際に対応)、
  (3)INDEX.md「インフラ・運用」節のうちschema/output.schema.json・prototype/配下の
  個別ファイル単位の陳腐化棚卸しは本フェーズでは未着手のため継続候補として残す、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-04 12:00 UTC(フェーズ427: 詳細は上記。firestore-security-rules-draft.md・
  firestore-security-rules-emulator-verification.md・emulator-test/run_rules_check.shの
  `processed_stripe_events`コレクション陳腐化記載を是正。既存テスト943件・schema検証22件
  いずれもパス、回帰なし)
- フェーズ428(2026-12-04 19:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ427・2026-12-04 12:00 UTC、約7時間)を選定。フェーズ427次回候補(3)
  に沿い、INDEX.md「インフラ・運用」節のうちschema/output.schema.json・prototype/配下の
  個別ファイル単位の陳腐化棚卸しに着手した。schema/output.schema.jsonの`status`enum
  9値(generated/out_of_scope/insufficient_input/cancellation_intent/downgrade_intent/
  cancellation_unclear/checkout_intent/pricing_inquiry/checkout_intent_unclear)それぞれに
  対応するクロスフィールド検証(各状態でどのフィールドが非nullとなるべきか)が、
  prototype/post_generation_checks.pyの`check_subscription_notice_consistency`
  (status∈{cancellation_intent,downgrade_intent,cancellation_unclear}側)・
  `check_checkout_notice_consistency`(status∈{checkout_intent,pricing_inquiry,
  checkout_intent_unclear}側)・`check_no_third_party_name_leak_in_public_posts`
  (2026-09-29追加の`third_party_names`補助フィールド側)としてそれぞれ個別に実装されて
  おり、schemaの記述(各フィールドのdescription欄)と実装側の分岐が一致していることを
  目視で確認した(新規の陳腐化記載なし)。あわせてschema/validate_test_cases.pyの
  期待値22件(G1〜G4・OOS1・II1に加えCI1〜CI7・CO1〜CO5・NEG1〜NEG3)についても、
  schemaのrequired/enum定義との不整合が無いことを確認した。
  既存テスト943件(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれも実行し変更なしで
  パスを確認した(回帰なし、本フェーズはドキュメント・コードいずれも変更なしの棚卸し
  確認のみ)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。あわせてideas.mdに新規アイデア2件を追加した(個人〜小規模で活動する
  ひな人形専門店・人形職人向け受注・修理対応文案生成「ひなパシャっと」、個人〜小規模で
  活動するしめ縄職人・正月飾り職人向け年末受注対応文案生成「しめ縄パシャっと」、いずれも
  小規模・自動起業可能。2026-12-04 17:00 UTC記載のpending-approval.md所見〈実在企業名を
  冠した「のぞかれパシャっと」型アイデアの大量生成に関する商標・なりすまし誤認リスクの
  懸念、オーナー方針確認待ち〉を踏まえ、本フェーズでも同型アイデアの新規追加は見送り、
  季節性のある職人向けB2B文案生成という既出7venture群と同系統の領域から選定した。
  ideas.md内を「ひな人形」「しめ縄職人」で検索した結果いずれも0件で初出であることを確認
  した)。投資版presentations追記は見送り(いずれも単一チャット/フォームとLLM APIで完結
  する一次診断規模のため)。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdには状況記録のみ追記する。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)forklift-pasha・kura-pashaのbudget_cap_auto_disable.pyへの
  idempotency対応・budget_display_name検証の横展開(フェーズ426次回候補(1)、継続候補)、
  (3)本フェーズで着手したschema/output.schema.json・prototype/の棚卸しはpost_generation_
  checks.py側のみ確認したため、次回はprototype/配下の他ファイル(stripe_webhook.py・
  cloud_function_webhook.py等)側の陳腐化棚卸しに範囲を広げる、(4)他venture・アイデア
  領域の前進。
- 最終更新: 2026-12-04 19:00 UTC(フェーズ428: 詳細は上記。schema/output.schema.jsonと
  prototype/post_generation_checks.pyのクロスフィールド検証整合性を棚卸し、新規の陳腐化
  記載なし。既存テスト943件・schema検証22件いずれもパス、回帰なし)
- フェーズ429(2026-12-05 02:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ428・2026-12-04 19:00 UTC、約7時間)を選定。フェーズ428次回候補(3)
  に沿い、prototype/配下の他ファイル(stripe_webhook.py・cloud_function_webhook.py等)側の
  陳腐化棚卸しに着手した。stripe-webhook-event-dispatch-design.md(フェーズ94作成)は
  「対象は`customer.subscription.deleted`等3種のみ」と記載しているが、同ドキュメント自身が
  「本ファイル自体はフェーズ94時点の設計記録として残す」と明記する点在時点スナップショットで
  あり、実際に`invoice.payment_failed`等を追加した後続フェーズ(payment-failure-dunning-
  design.md等)側で別途記録されているため、これは陳腐化記載ではなく想定どおりの設計と判断した
  (是正不要)。一方、deployment-runbook.md(GCPアカウント作成承認後の実行手順書)の
  「line-reservation-aiとの構成上の違い」節・ステップ4が、作成時点(フェーズ94前後、本venture
  には当時cloud_function_webhook.py以外のCloud Function相当コードが存在しなかった時期)の
  前提のまま「デプロイするCloud Functionsは1関数のみ」と記載し続けていたが、その後Stripe
  決済・申込フォーム・トライアル終了/決済失敗/支払い停止/削除候補確定通知の各機能が追加され、
  runtime-dependency-switching-design.md 5.3節で実際には合計9関数(HTTPトリガー5関数:
  `cloud_function_webhook.py`・`stripe_webhook.py`・`checkout_session.py`・
  `portal_session.py`・`cloud_function_application_form_submission.py`、Cloud Scheduler
  経由4関数: `cloud_function_send_trial_end_notifications.py`・`cloud_function_send_
  payment_failure_reminders.py`・`cloud_function_send_payment_suspension_owner_
  notifications.py`・`cloud_function_send_deletion_candidate_final_confirmations.py`)を
  デプロイする構成が既に確定していることを確認し、この陳腐化記載(オーナー承認後に実際の
  デプロイ作業を誤った前提〈1関数のみ〉で進めてしまうリスクがある重要な記載)を発見・是正
  した。deployment-runbook.mdの該当2節を実態(9関数・HTTPトリガー/Cloud Scheduler別の
  一覧)に合わせて書き直した(ドキュメントのみの是正、コード変更なし)。
  既存テスト943件(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれも実行し変更なしで
  パスを確認した(回帰なし、本フェーズの変更はdeployment-runbook.mdのみでprototype/配下の
  Pythonコードは変更していないため)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。あわせてideas.mdに新規アイデア1件を追加した
  (個人経営の商店・飲食店向け年末年始ごみ収集日程変更案内文案生成「ごみパシャっと」、
  小規模・自動起業可能、ideas.md内を「ごみ収集」「ゴミ収集」で検索した結果いずれも0件で
  初出であることを確認済み)。投資版presentations追記は見送り(単一チャット/フォームと
  LLM APIで完結する一次診断規模のため)。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdには状況記録のみ追記する(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-12-04 18:00 UTC〉から約8時間・24時間未満のため、
  本時刻は再通知を見送る)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)forklift-pasha・kura-pashaのbudget_cap_auto_disable.pyへの
  idempotency対応・budget_display_name検証の横展開(フェーズ426次回候補(1)、継続候補、
  いずれも本venture側は既に導入済みのため対象外)、(3)本フェーズのprototype/棚卸しは
  stripe_webhook.py・deployment-runbook.mdのみ確認したため、次回はcloud_function_
  webhook.py・checkout_session.py・portal_session.py側の陳腐化棚卸しに範囲を広げる、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-05 02:00 UTC(フェーズ429: 詳細は上記。deployment-runbook.mdの
  Cloud Functionsデプロイ対象が「1関数のみ」という陳腐化記載だったのを実態〈9関数〉に
  是正。既存テスト943件・schema検証22件いずれもパス、回帰なし)
- フェーズ430(2026-12-05 09:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ429・2026-12-05 02:00 UTC、約7時間)を選定。フェーズ429次回候補(3)
  に沿い、prototype/棚卸しの対象をcheckout_session.py・portal_session.pyに広げて確認した。
  checkout_session.pyはcheckout-session-endpoint-design.md・checkout-session-plan-
  selection-design.md・subscription-plan-change-design.mdの各設計(plan引数のクエリ/POST
  両対応、PLAN_TO_STRIPE_PRICE_ID_PLACEHOLDER/STRIPE_PRICE_ID_TO_PLAN_PLACEHOLDERの
  同期、verify_id_tokenの未実装プレースホルダ方針)と実コードが一致していることを確認した。
  portal_session.pyもcustomer-portal-session-endpoint-design.mdの処理順序(認証チェック→
  stripe_customer_id有無による404分岐→パラメータ組み立て)・StripePortalLinkProvider
  (session_creator差し替え方針)と一致しており、deployment-runbook.md(フェーズ429是正済み)
  の9関数一覧ともファイル名が整合していることを確認した。新規の陳腐化記載は発見しなかった
  (本フェーズは棚卸し確認のみでドキュメント・コードいずれも変更なし)。
  既存テスト943件(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれも実行し変更なしで
  パスを確認した(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。あわせてideas.mdに新規アイデア1件を追加した(詳細は
  ideas.md本日時欄参照)。投資版presentations追記は見送り(単一チャット/フォームとLLM API
  で完結する一次診断規模のため)。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdには状況記録のみ追記する(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-12-04 18:00 UTC〉から約15時間・24時間未満のため、
  本時刻は再通知を見送る)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)forklift-pasha・kura-pashaのbudget_cap_auto_disable.pyへの
  idempotency対応・budget_display_name検証の横展開(継続候補、本venture側は既に導入済み
  のため対象外)、(3)prototype/棚卸しはcloud_function_webhook.pyのうち本フェーズで未確認の
  部分(stripe_webhook.py以外の各cloud_function_send_*.py)が残るため次回継続、(4)他
  venture・アイデア領域の前進。
- 最終更新: 2026-12-05 09:00 UTC(フェーズ430: 詳細は上記。checkout_session.py・
  portal_session.pyの設計文書との整合性を棚卸し、新規の陳腐化記載なし。既存テスト943件・
  schema検証22件いずれもパス、回帰なし)
- フェーズ431(2026-12-05 16:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ430・2026-12-05 09:00 UTC、約7時間)を選定。フェーズ430次回候補(3)
  に沿い、prototype/棚卸しの対象をcloud_function_webhook.py以外の各cloud_function_send_
  *.py(send_trial_end_notifications.py・send_payment_failure_reminders.py・
  send_deletion_candidate_final_confirmations.py・send_payment_suspension_owner_
  notifications.pyの4ファイル)に広げて確認した。いずれも「本体は依存注入でテスト可能、
  main(request)だけが実functions_frameworkリクエストオブジェクトを扱う薄い配線」構成を
  踏襲しており、対応する設計文書(trial-end-scheduler-design.md・payment-failure-
  reminder-scheduler-design.md・deletion-candidate-stale-event-guard-design.md・
  stripe-cancellation-deletion-candidate-trigger-design.md・payment-suspension-owner-
  notification-design.md)の「今後の課題」節を確認したところ、いずれも解消済みの記録が
  正しく反映されているか、または実Stripe/GCP/LINEアカウント接続待ち(オーナー承認待ち、
  pending-approval.md参照)という実際に未接続のままの項目として正しく記載されており、
  新規の陳腐化記載(解消済みなのに未解消のまま残っている記載漏れ等)は発見しなかった
  (本フェーズは棚卸し確認のみで、ドキュメント・コードいずれも変更なし)。
  既存テスト943件(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれも実行し変更なしで
  パスを確認した(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。あわせてideas.mdに新規アイデア1件を追加した(詳細は
  ideas.md本日時欄参照)。投資版presentations追記は見送り(単一チャット/フォームとLLM API
  で完結する一次診断規模のため)。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdには状況記録のみ追記する(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-12-04 18:00 UTC〉から約22時間・24時間未満のため、
  本時刻は再通知を見送る)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)本フェーズでcloud_function_webhook.py以外のsend_*.py 4ファイル
  全てを棚卸し済みのため、次回はcloud_function_webhook.py自身(Stripe/LINE Webhook受信
  エントリポイント本体)の設計文書との整合性棚卸しに範囲を広げる、(3)他venture・アイデア
  領域の前進。
- 最終更新: 2026-12-05 16:00 UTC(フェーズ431: 詳細は上記。cloud_function_send_*.py
  4ファイルの設計文書との整合性を棚卸し、新規の陳腐化記載なし。既存テスト943件・
  schema検証22件いずれもパス、回帰なし)
- フェーズ432(2026-12-05 23:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ431・2026-12-05 16:00 UTC、約7時間)を選定。フェーズ431次回候補(2)
  に沿い、cloud_function_webhook.py自身の設計文書との整合性棚卸しに着手した過程で、
  `FIRST_GENERATION_NOTICE_BODY`(初回生成成功時にのみ付記される確認案内)の文言
  「設定を直したい場合は申込内容の変更フォームからどうぞ」が、専用の変更フォームが別に
  存在するかのような表現である一方、本venture申込フォームは1つしか存在せず(onboarding-
  settings-and-self-check-design.md 1.)、かつ初回提出時の連携コードは`resolve_linking_
  code()`が解決と同時に即時削除する一度限りの仕組み(line-user-id-linking-design.md 3節)
  であるため、この文言のまま案内すると利用者は既に使用済みのコードしか持たない状態になる
  陳腐化を発見した。line-user-id-linking-design.md「残課題」フェーズ390追記・391が同種の
  UXギャップ(期限切れ・使用済みコードでの提出への気づきにくさ)をウェルカムメッセージ
  (`format_welcome_message()`)・コード再発行メッセージ(`render_linking_code_reissue_
  message()`)の2つには既に反映済みだったが、本確認案内という3つ目のメッセージには当時の
  横展開対象から漏れていたことが判明したため、同じ「コード再発行」の事前案内を追加し、
  onboarding-settings-and-self-check-design.md・line-user-id-linking-design.mdの記載も
  合わせて是正した(詳細は両ドキュメント参照)。コード変更あり(文言修正のみ、新規機能追加・
  ロジック変更なし)、既存テスト943件(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`、文言アサーションは定数参照のため変更不要)・schema検証22件
  (`python3 -I schema/validate_test_cases.py`)いずれも変更なしでパス(回帰なし)を確認した。
  実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)cloud_function_webhook.py自身の棚卸しは本フェーズで発見した
  1件の是正にとどまったため、残り(署名検証・返信組み立て等の各セクション)の棚卸しを次回
  継続、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-12-05 23:00 UTC(フェーズ432: 詳細は上記。FIRST_GENERATION_NOTICE_BODYの
  「コード再発行」事前案内欠落を発見・是正。既存テスト943件・schema検証22件いずれもパス、
  回帰なし)
- フェーズ433(2026-12-06 07:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ432・2026-12-05 23:00 UTC、約8時間)を選定。unfollow-event-
  handling-design.md「今後の課題」1点目「『ブロックしたのに課金だけ続く』状態への対応
  (オーナー向けFAQ・問い合わせ対応文言の整備、あるいはunfollow検知をトリガーにしたオーナー
  向け内部通知の要否)は本フェーズ(84)のスコープ外の運用設計課題として残る」という記載が、
  実際には本フェーズ(84)の直後のフェーズ86で前段(オーナー向けFAQ・問い合わせ対応文言)が
  `unfollow-billing-faq.md`として新規作成・landing-page-copy-draft.mdへの反映まで完了済み、
  後段(オーナー向け内部通知の要否)もフェーズ142の`blocked-but-billing-detection-design.md`
  (`is_following`フラグ新設)・フェーズ144配線・`blocked-but-billing-owner-notification-
  design.md`の通知バッチ設計・`prototype/blocked_but_billing_owner_notification.py`の実コード化
  (`select_new_blocked_but_billing_candidates_for_notification()`・`send_blocked_but_billing_
  owner_notifications()`)とテスト追加により既に対応済みであるにもかかわらず、未着手のまま
  陳腐化して残っていた記載漏れであることを発見し、取り消し線付きの解消済み注記に是正した。
  ドキュメントのみの是正でコード変更・新規テストはなし。既存テスト943件(`python3 -I -m
  unittest discover -s prototype -p "test_*.py"`)・schema検証22件(`python3 -I schema/
  validate_test_cases.py`)いずれも変更なしでパス(回帰なし)を確認した。実LLM/LINE/Stripe/
  GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。あわせてideas.mdに
  新規アイデア1件を追加した(改正公益通報者保護法〈2026年12月1日施行〉の「通報体制の周知
  義務」対応・周知文書下書き生成「つうほうしゅうちパシャっと」、小規模・自動起業可能、詳細は
  ideas.md本日時欄参照)。投資版presentations追記は見送り(単一チャット/フォームとLLM APIで
  完結する一次診断規模のため)。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdには状況記録のみ追記する(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-12-05 18:00 UTC〉から約13時間・24時間未満のため、
  本時刻は再通知を見送る)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)フェーズ432次回候補(2)のとおりcloud_function_webhook.py
  自身(署名検証・返信組み立て等の各セクション)の設計文書との整合性棚卸しを次回継続、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-12-06 07:00 UTC(フェーズ433: 詳細は上記。unfollow-event-handling-
  design.md「今後の課題」1点目の解消済み未反映(陳腐化)記載を発見・是正。既存テスト943件・
  schema検証22件いずれもパス、回帰なし)
- フェーズ434(2026-12-06 14:00 UTC定例更新): フェーズ433次回候補(2)に対応し、
  cloud_function_webhook.pyの署名検証(verify_line_signature)・返信本文組み立て
  (format_reply_text/render_subscription_procedure_notice)の各セクションを設計文書
  (receive-webhook-http-entry-point-design.md・character-limit-fallback-design.md・
  checkout-initiation-flow-design.md・pricing-plan.md等)と棚卸ししたところ、記載自体の
  陳腐化は見つからなかったが、その過程で`receive_webhook()`(`main()`からの唯一の実行
  経路)が`profile_store`(blocked-but-billing-detection-design.md)・`deletion_store`
  (deletion-candidate-query-consolidation-decision.md)を宣言・転送しておらず、
  `dispatch_webhook_events()`には以前から存在するこの2引数が、`get_runtime_dependencies()`
  を将来実クライアントに差し替えても本関数経由では一切渡せない欠落配線になっていることを
  発見した(`dispatch_webhook_events()`を直接呼ぶ既存テストはいずれもカバーしており、
  `receive_webhook()`経由のテストのみこの欠落を素通りしていたため、これまで未発見だった)。
  `receive_webhook()`に両引数を追加し`dispatch_webhook_events()`へ転送するよう修正、
  followイベントで`profile_store.set_is_following()`・`deletion_store`側の
  `deletion_confirmation_unreachable_at`クリアが実際に呼ばれることを確認する回帰テストを
  `ReceiveWebhookTest`に追加した(既存テスト943件+新規1件=944件・schema検証22件いずれも
  パス、回帰なし)。あわせてideas.mdに新規アイデア1件を追加した(詳細はideas.md本日時欄
  参照)。投資版presentations追記は見送り(単一チャット/フォームとLLM APIで完結する
  一次診断規模のため)。実LLM/LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdには状況記録のみ追記する(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-12-05 18:00 UTC〉から約20時間・24時間未満のため、
  本時刻は再通知を見送る)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)cloud_function_webhook.pyの他セクション(intent分類・
  dispatch振り分け等)の設計文書との整合性棚卸しを次回継続、(3)他venture・アイデア領域の
  前進。
- フェーズ435(2026-12-06 22:00 UTC定例更新): aircon-pashaフェーズ444(「他venture側の
  budget_cap_auto_disable.pyにも同様のPub/Subエントリポイントラッパーが未着手のまま
  残っていないか横展開確認する」)で forklift-pasha・event-komiguai-pashaの2venture分のみ
  確認済みだった横展開確認を本venture側でも実施したところ、`prototype/budget_cap_auto_
  disable.py`にPub/Subトリガー用`main(cloud_event, *, runtime_dependencies=None)`
  エントリポイント(functions_framework.cloud_event想定)が未実装のまま残っており、
  判定ロジック本体(`handle_budget_alert()`)止まりだったことを発見した。forklift-pasha版
  と同型のラッパー(`get_budget_cap_auto_disable_runtime_dependencies()`・環境変数
  `BILLING_ACCOUNT_NAME`からの請求先アカウント名取得・`.data`属性有無の両対応・不正形式
  メッセージの再配信ループ防止等)を追加し、billing-budget-cap-safeguard-design.mdの
  「最終更新」履歴行にも反映した。テスト5件追加(既存944件+新規5件=949件・schema検証22件
  いずれもパス、回帰なし)。あわせてideas.mdに新規アイデア2件を追加した(銀行員を装う
  法人口座ボイスフィッシング対応の経理担当者向け一次見分けチェック&注意喚起文下書き生成
  「ぎんこういんなりすましパシャっと」〈小規模・自動起業可能〉、およびその投資版
  「なりすまし電話シールドネット」〈投資・大規模につき要相談、presentations.mdにも
  簡易プレゼン追記〉。詳細はideas.md本日22:00 UTC欄参照)。実LLM/LINE/Stripe/GCP/
  Firestore/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していないためpending-approval.mdには状況記録のみ
  追記する(2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  〈2026-12-06 18:00 UTC〉から約4時間・24時間未満のため、本時刻は再通知を見送る)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)kura-pasha・oshien-pasha・line-reservation-aiのbudget_cap_
  auto_disable.pyについても同種のPub/Subエントリポイントラッパー欠落が残っていないかの
  横展開確認、(3)他venture・アイデア領域の前進。
- フェーズ436(2026-12-07 06:00 UTC定例更新): 次回候補(2)の横展開確認を実施したところ、
  kura-pasha・line-reservation-ai・forklift-pasha・event-komiguai-pasha・oshien-pashaの
  いずれもbudget_cap_auto_disable.pyに`main(cloud_event, ...)`エントリポイントが既に
  実装済み(aircon-pasha版は複数行にわたる定義のため前回05:00 UTC確認時のgrep一致漏れが
  あった可能性があるが、実体として7venture全てで実装済み)であることを確認した。ラッパー
  欠落は残っていないため追加対応は不要と判断した。代わりに本venture自身のcharacter-limit-
  fallback-design.md「残課題」(ソフト閾値)に着手し、aircon-pashaフェーズ439・
  line-reservation-aiフェーズ436で先行実装済みのソフト閾値監視(ハード上限5,000文字未満
  でも「通常想定を大きく超える長さ」を暫定値1,000文字で検知する、観測ログのみでブロッキング
  しない仕組み)を本venture側にも横展開した。本ventureは出力を1通に組み立てて送信する構成
  (check_message_length_within_line_limit()と同じ_build_combined_reply_text_for_
  length_check()を使用)のため、`check_soft_length_threshold_for_monitoring()`は
  (field_name, length)のタプルリストではなく、組み立て後の全体長がしきい値超過なら
  その長さ(int)、以下ならNoneを返す形に適応させ、cloud_function_webhook.pyの
  `validate_llm_output()`から非ブロッキングなログ記録のみを呼び出す配線を追加した。
  character-limit-fallback-design.md「残課題」にも解消済みの旨を追記した。テスト4件
  追加(既存949件+新規4件=953件・54 subtestsいずれもパス、回帰なし)。実LLM/LINE/Stripe/
  GCP/Firestore/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  あわせてideas.mdに新規アイデア2件を追加した(NHK報道〈2026年12月4日、セキュリティー
  会社マクニカまとめ〉による2026年の不正アクセス由来個人情報漏えいが11月末時点で延べ
  5億8000万件余りに達し、7月以降のAI悪用型サイバー攻撃の増加が一因と疑われるとの報道を
  踏まえた、専任の情報システム担当者を置かない中小企業向けAI悪用型フィッシング対応力
  一次自己点検&社内注意喚起文・初動対応メモ下書き生成「AIフィッシングそなえパシャっと」
  〈小規模・自動起業可能〉、およびその投資版〈投資・大規模につき要相談、presentations.md
  にも簡易プレゼン追記〉。詳細はideas.md本日06:00 UTC欄参照)。承認が必要な新規アクションは
  今回発生していないためpending-approval.mdには状況記録のみ追記する(2026-11-08 08:00 UTC
  記載の運営方針確認は前回オーナーへの直接プッシュ通知〈2026-12-06 18:00 UTC〉から
  約12時間・24時間未満のため、本時刻は再通知を見送る)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)ソフト閾値1,000文字という暫定値自体の妥当性を実LLM接続後の
  実測データで見直す(llm-quality-verification-plan.md)、(3)他venture・アイデア領域の
  前進。
- フェーズ437(2026-12-07 12:00 UTC、aircon-pashaフェーズ447の横展開確認〈deployment-
  runbook.md側のPub/Subエントリポイント記載が各venture側の実装と一致しているかの7venture
  全体点検〉を受けた是正): aircon-pasha側がフェーズ447で実施した7venture横展開確認により、
  本venture自身のdeployment-runbook.mdステップ4「Cloud Functions デプロイ(実際には合計9
  関数)」の関数列挙(HTTPトリガー5関数・Cloud Scheduler経由4関数)から、`prototype/
  budget_cap_auto_disable.py`のPub/Subトリガー関数(予算上限自動停止、`main(cloud_event,
  *, runtime_dependencies=None)`、2nd gen、expected_budget_display_name既定値
  `course-set-pasha-budget`)が丸ごと漏れている陳腐化を発見した(billing-budget-cap-
  safeguard-design.mdには実装済みと記載されている一方、deployment-runbook.md側の関数一覧
  には一度も反映されていなかった)。コード自体〈handle_budget_alert()`・`main()`〉は
  フェーズ436以前から実装済みで変更不要なため、deployment-runbook.mdステップ4の見出しを
  「合計9関数」から「合計10関数」に是正し、「Pub/Subトリガー(1関数)」として10番目の
  関数(予算上限自動停止)の説明を新規追記した(forklift-pasha・kura-pasha版と同型の記載
  形式に合わせた)。ドキュメントのみの追記でコード変更なし。既存テスト953件・54 subtests・
  schema検証22件いずれもパス(回帰なし、pytest・schema/validate_test_cases.py実行で確認)。
  実LLM/LINE/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションなし(pending-approval.mdに状況記録
  のみ追記)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)ソフト閾値1,000文字という暫定値自体の妥当性を実LLM接続後の
  実測データで見直す(llm-quality-verification-plan.md)、(3)他venture・アイデア領域の
  前進。
- フェーズ438(2026-12-07 13:00 UTC定例更新): 前回フェーズ437でaircon-pashaフェーズ447の
  横展開確認を受けてdeployment-runbook.mdステップ4の関数一覧を「合計9関数→10関数」に
  是正した件について、ドキュメント訂正が実体(prototype/配下の実装)と正しく一致している
  かを本フェーズで直接検証した。prototype/配下の`.py`ファイルのうち`main(`で始まる
  エントリポイント関数を持つものを機械的に列挙(grep)したところ、
  `budget_cap_auto_disable.py`・`checkout_session.py`・
  `cloud_function_application_form_submission.py`・
  `cloud_function_send_deletion_candidate_final_confirmations.py`・
  `cloud_function_send_payment_failure_reminders.py`・
  `cloud_function_send_payment_suspension_owner_notifications.py`・
  `cloud_function_send_trial_end_notifications.py`・`cloud_function_webhook.py`・
  `portal_session.py`・`stripe_webhook.py`の10ファイルがちょうど一致し、
  deployment-runbook.mdステップ4が列挙する10関数(HTTPトリガー5+Cloud Scheduler経由4+
  Pub/Subトリガー1)と1対1で対応することを確認した(過不足なし、新たな陳腐化・是正事項
  なし)。あわせてINDEX.mdが列挙する全ファイル名と実際のディレクトリ内`*.md`ファイル
  一覧の突き合わせも実施し、完全一致していることを確認した(索引漏れ・陳腐化記載いずれも
  0件)。いずれもドキュメント・コードいずれも変更なし(確認のみ)。既存テスト953件・
  54 subtests・schema検証22件いずれもパス(回帰なし、pytest・schema/validate_test_cases.py
  実行で確認)。実LLM/LINE/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。あわせてideas.mdに新規アイデア1件を追加した
  (ビジネスエンジニアリング〈B-EN-G〉が2026年12月3日に公表した会計・販売管理クラウド・
  SCMハウジングサービスへのランサムウェア攻撃〈顧客企業4社のデータが暗号化・サービス
  利用不能、情報漏えい有無は調査中〉を踏まえた、委託先クラウドベンダー被害時の業務継続
  影響一次診断&取引先・監督官庁向け状況報告文下書き生成「ベンダーとまったパシャっと」、
  小規模・自動起業可能、sbbit.jp等複数の独立ソースで実在確認・ideas.md内「ビジネス
  エンジニアリング」「B-EN-G」「SCMハウジング」検索いずれも0件で初出確認済み)。投資・
  大規模版は今回起案していないためpresentations.mdへの追記はなし。承認が必要な新規
  アクションなし(pending-approval.mdに状況記録のみ追記、運営方針確認の再通知は前回
  〈2026-12-06 18:00 UTC〉から約19時間・24時間未満のため見送り)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)ソフト閾値1,000文字という暫定値自体の妥当性を実LLM接続後の
  実測データで見直す(llm-quality-verification-plan.md)、(3)他venture・アイデア領域の
  前進。
- フェーズ439(2026-12-07 20:00 UTC定例更新): market-research.md「未検証事項(次回以降の
  課題)」に残っていた「複数ジムの公式SNSアカウントの実例を観察して入力テンプレートの
  汎用性を検証する」に対応するため、WebSearchを複数パターン(新着課題投稿頻度・テープ色と
  グレード表記の投稿実例)で試行した。結果、個別ジムのInstagram投稿頻度・文面の実例は
  2026-11-15の追記調査時と同様に取得できず、WebSearchツールが検索エンジン経由のWeb記事に
  限定され、Instagram投稿本文を直接クロールする手段ではないという構造的な限界を再確認した。
  一般的なジム業態向けSNS運用解説記事からは投稿頻度の目安(ストーリー1日1回以上・フィード
  2〜3日に1回程度)を参考情報として確認したが、ボルダリングジム特化の数値ではないため
  参考情報の位置づけに留めた。本未検証事項は「WebSearch経由では検証不能、オンボーディング
  後に実顧客のSNS運用実態をヒアリングで確認する」という位置づけに更新し、残課題として
  持ち越した(テンプレート設計自体の結論〈施設ごとの色・グレード表記ルールを最初に登録して
  もらうオンボーディング手順を前提とする〉に変更なし)。ドキュメントのみの追記でコード
  変更なし、既存テスト953件・54 subtests・schema検証22件いずれもパス(回帰なし)。あわせて
  ideas.mdに新規アイデア1件を追加した(株式会社パルが2026年12月2日に公表した通販サイト
  「PAL CLOSET」への不正アクセス第一報〈対象情報・範囲は専門機関と調査中で第一報時点では
  未確定〉を踏まえた、利用者向け対象範囲一次整理&注意喚起文下書き生成「パルクローゼット
  のぞかれパシャっと」、小規模・自動起業可能、ideas.md内「パル」「PAL CLOSET」
  「パルクローゼット」検索いずれも0件で初出確認済み)。投資・大規模版は今回起案していない
  ためpresentations.mdへの追記はなし。実LLM/LINE/Stripe/GCP/Firestore/Billing API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションなし
  (pending-approval.mdに状況記録のみ追記、運営方針確認の再通知は前回〈2026-12-07
  18:00 UTC〉から約2時間・24時間未満のため見送り)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)ソフト閾値1,000文字という暫定値自体の妥当性を実LLM接続後の
  実測データで見直す(llm-quality-verification-plan.md)、(3)他venture・アイデア領域の
  前進。
- フェーズ440(2026-12-08 03:00 UTC定例更新): 7venture中最も更新が止まっていた
  course-set-pasha(前回最終更新フェーズ439・2026-12-07 20:00 UTC)を選定し、INDEX.md
  に列挙された全.mdファイル名と実際のディレクトリ内容(.mdファイル一覧)を突き合わせる
  棚卸しを実施した。結果、記載漏れ・存在しないファイルへの参照のいずれも見つからず、
  INDEX.mdは現状のファイル構成と完全に一致していることを確認した(是正なし、確認のみ)。
  あわせて既存テストを再実行し、prototype配下953件・54 subtests・schema/validate_test_
  cases.py 22件いずれもパス(回帰なし)であることを確認した。ドキュメント・コードいずれも
  変更なし。実LLM/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント作成・外部
  公開・送信は一切行っていない。承認が必要な新規アクションなし(pending-approval.mdに
  状況記録のみ追記、運営方針確認の再通知は前回〈2026-12-08 00:00 UTC〉から約3時間・
  24時間未満のため見送り)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)ソフト閾値1,000文字という暫定値自体の妥当性を実LLM接続後の
  実測データで見直す(llm-quality-verification-plan.md)、(3)他venture・アイデア領域の
  前進。
- フェーズ441(2026-12-08 10:00 UTC定例更新): firestore-provider-adapter-design.md 23.4節に
  残っていた次回候補「トライアル再開(2回目以降のトライアル)時の`trial_generation_count`・
  `trial_area_count`の扱い(リセットすべきか、累計を維持すべきか)」を検討した(同節29.参照)。
  trial-start-anchor-decision.md(フェーズ100)が確定済みの「`trial_start_at`は初回生成成功時
  に1回だけ設定、以降不変」という既存仕様、および`UsageCounterProtocol`に`trial_start_at`を
  書き換える経路が存在しないことを確認し、再トライアルは提供せず既存仕様(不変・単調増加)を
  維持する方針を確定した。これにより23.4節の次回候補は解消した。あわせてINDEX.md
  「インフラ・運用」節(事業・市場/LLM・チャットボット・生成品質/課金・Stripe・サブスク状態
  管理/LINE連携・申込フォームの各節は既に陳腐化棚卸し済みだったが、本節は未着手だった)の
  各ファイルの「残課題」節を読み直す棚卸しを行い、いずれも実Firestore/実GCP接続のオーナー
  承認待ちである旨の既知事項の反復か解消済み記載のみで、新たな陳腐化は見つからなかった。
  ドキュメント追加のみでコード変更なし。既存テスト953件・54 subtests・schema検証22件いずれも
  再実行しパス(回帰なし)。実LLM/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。承認が必要な新規アクションなし(pending-approval.md
  に状況記録のみ追記、運営方針確認の再通知は前回〈2026-12-08 00:00 UTC〉から約10時間・
  24時間未満のため見送り)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)ソフト閾値1,000文字という暫定値自体の妥当性を実LLM接続後の
  実測データで見直す(llm-quality-verification-plan.md)、(3)INDEX.md「顧客向け文面・法務」
  節(インフラ・運用に続き、まだ着手していない最後の未着手カテゴリ)の陳腐化棚卸し、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-08 10:00 UTC(フェーズ441: 詳細は上記。firestore-provider-adapter-
  design.md 29節で「トライアル再開時の扱い」を確定し23.4節の次回候補を解消。INDEX.md
  「インフラ・運用」節の陳腐化棚卸しを実施し新たな陳腐化なしを確認。既存テスト953件・
  54 subtests・schema検証22件いずれもパス、回帰なし。ドキュメントのみの変更でコード変更なし)
- フェーズ442(2026-12-08 17:00 UTC定例更新): フェーズ441の次回候補(3)「INDEX.md『顧客向け
  文面・法務』節(インフラ・運用に続き、まだ着手していない最後の未着手カテゴリ)の陳腐化棚卸し」
  に対応した。同節が列挙する全ファイル(landing-page/・landing-page-copy-draft.md・
  landing-page-wireframe.md・initial-contact-message-draft.md・onboarding-guide.md・
  owner-faq-routing-design.md・owner-operation-self-service-faq.md・tone-and-manner-
  guideline.md・legal-notices-draft.md・restricted-mode-cancellation-message-copy-
  review.md・third-party-personal-info-inclusion-handling-design.md)の存在を確認し
  (記載漏れ・存在しないファイルへの参照いずれもなし)、各ファイルの「残課題」記載を
  読み直した。landing-page-copy-draft.mdの「時給換算」訴求コピー案が参照する
  `MINUTES_SAVED_PER_GENERATION`(=15分、prototype/trial_end_scheduler.py)・
  pricing-plan.mdの各プラン上限生成回数(ライト8回/スタンダード15回/セッター複数30回)・
  料金(1,980円/3,480円/5,980円)を実ファイルと1件ずつ突き合わせたところ、いずれも一致し
  陳腐化は見つからなかった。owner-faq-routing-design.md6節の全角入力対応
  (`unicodedata.normalize("NFKC", ...)`)も本venture(`prototype/owner_faq_router.py`)
  に適用済みであることを確認した(line-reservation-ai・kura-pasha・aircon-pashaへの
  横展開は各ventureの次回ローテーション時の課題として記載済みのまま、本venture側の対応は
  完了)。restricted-mode-cancellation-message-copy-review.md5節・third-party-personal-
  info-inclusion-handling-design.md・legal-notices-draft.md等の残課題もいずれも「実LINE/
  Stripeアカウント接続後でなければ検証不能」という既知の記載の反復のみで、新たな陳腐化は
  見つからなかった。これにより「事業・市場」「LLM・チャットボット・生成品質」「課金・
  Stripe・サブスク状態管理」「LINE連携・申込フォーム」「インフラ・運用」「顧客向け文面・
  法務」の全6節のcross-document parity確認が一巡した。ドキュメント・コードいずれも変更なし
  (確認のみ)。既存テスト953件・54 subtests・schema検証22件いずれも再実行しパス(回帰なし)。
  実LLM/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要な新規アクションなし(pending-approval.mdに状況記録のみ追記、
  運営方針確認の再通知は前回〈2026-12-08 00:00 UTC〉から約17時間・24時間未満のため見送り)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)ソフト閾値1,000文字という暫定値自体の妥当性を実LLM接続後の
  実測データで見直す(llm-quality-verification-plan.md)、(3)全6節の一巡確認が完了したため、
  次回以降は頻度を下げ、他venture(line-reservation-ai・kura-pasha・aircon-pasha)への
  NFKC正規化横展開等、持ち越し中のcross-venture課題を優先的に確認する、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-12-08 17:00 UTC(フェーズ442: 詳細は上記。INDEX.md「顧客向け文面・法務」節
  〈全11ファイル〉の陳腐化棚卸しを実施し新たな陳腐化なしを確認。これにより全6節のparity確認が
  一巡。既存テスト953件・54 subtests・schema検証22件いずれもパス、回帰なし。ドキュメントの
  みの変更でコード変更なし)
- フェーズ443(2026-12-10 23:58 UTC定例更新): kura-pasha/cross-venture-llm-cost-estimate-
  staleness-survey.md(フェーズ続き369)が指摘した陳腐化を是正した。llm-api-cost-estimate.md
  自身は2026-10-16追記でClaude Sonnet 5.5(現行料金$2.00/$10.00)へ既に更新済みだったが、
  unit-economics-estimate.mdの月次粗利試算表はSonnet 5時点の数値(キャッシュなし約8.91円・
  キャッシュ利用約3.26円)のまま参照しており、cross-document parityが崩れていたのを発見・
  解消した。Sonnet 5.5の数値(キャッシュなし約5.94円・キャッシュ利用約2.17円、計算方法は
  llm-api-cost-estimate.mdを踏襲)で3プランの月次粗利・粗利率を再計算し追記するとともに、
  結論節の粗利率範囲(キャッシュなし91.2〜92.1%→92.7〜93.3%、キャッシュ利用94.1〜94.4%→
  94.6〜94.8%)を更新した(事業性に関する結論自体は不変)。aircon-pasha・line-reservation-ai
  の2venture分の同種是正は未着手のまま残課題として記録した(各venture自身の次回選定フェーズ
  に委ねる)。ドキュメントのみの変更でコード変更なし。既存テスト953件・54 subtests・
  schema検証22件いずれも再実行しパス(回帰なし)。実LLM/Stripe/GCP/Firestore/Billing API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクション
  なし。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた場合
  はその着手を最優先、(2)ソフト閾値1,000文字という暫定値自体の妥当性を実LLM接続後の実測
  データで見直す(llm-quality-verification-plan.md)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-12-10 23:58 UTC(フェーズ443: 詳細は上記。unit-economics-estimate.mdの
  LLM API原価をSonnet 5からSonnet 5.5の数値に更新し、cross-venture陳腐化棚卸しで指摘された
  本venture分の陳腐化を解消。既存テスト953件・54 subtests・schema検証22件いずれもパス、
  回帰なし。ドキュメントのみの変更でコード変更なし)
- フェーズ444(2026-12-11 07:00 UTC定例更新): 7venture中最も更新が止まっていた
  course-set-pasha(前回最終更新フェーズ443・2026-12-10 23:58 UTC)を今回も選定した。
  次回候補(1)(2)はいずれも運営方針承認・実LLM接続待ちで着手不可のため、(3)「他venture・
  アイデア領域の前進」の一環として、定例の既存テスト再実行(`python3
  schema/validate_test_cases.py`)を行ったところ、結果が output-samples-validation.md
  記載の「21件」ではなく実際には「22件」であることに気付いた。調査の結果、
  removal-only-notice-edge-case-review.md(2026-11-07 16:00 UTC)で追加された
  `G5_removal_only_notice`(schema/validate_test_cases.pyのTEST_CASESには実装済み)が、
  output-samples-validation.mdの一覧表・件数表記への反映が漏れたまま残っていた
  cross-document parityの陳腐化だったことが判明した。同ファイルの一覧表・件数表記
  (TEST_CASES 18件→19件、合計21件→22件)を実装に合わせて修正し解消した。
  schema検証自体のコード(schema/validate_test_cases.py)は変更していない
  (ドキュメントのみの修正)。既存テスト953件・54 subtests・schema検証22件いずれも
  再実行しパス(回帰なし)。実LLM/Stripe/GCP/Firestore/Billing API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションなし
  (pending-approval.mdに状況記録のみ追記、運営方針確認の再通知は前回
  〈2026-12-10 23:00 UTC〉から約8時間・24時間未満のため見送り)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)ソフト閾値1,000文字という暫定値自体の妥当性を実LLM接続後の
  実測データで見直す(llm-quality-verification-plan.md)、(3)他venture・アイデア領域の前進
  (特にkura-pasha/cross-venture-llm-cost-estimate-staleness-survey.mdが指摘した
  aircon-pasha・line-reservation-aiのllm-api-cost-estimate.md陳腐化是正は、各venture自身の
  次回選定フェーズに持ち越し中)。
- 最終更新: 2026-12-11 07:00 UTC(フェーズ444: 詳細は上記。output-samples-validation.mdの
  テストケース一覧表・件数表記がTEST_CASES実装(19件、G5_removal_only_notice分の反映漏れ)
  に追随できていなかったcross-document parityの陳腐化を発見・解消。既存テスト953件・
  54 subtests・schema検証22件いずれもパス、回帰なし。ドキュメントのみの変更でコード変更なし)
- フェーズ445(2026-12-11 14:00 UTC定例更新): 7venture中最も更新が止まっていた
  course-set-pasha(前回最終更新フェーズ444・2026-12-11 07:00 UTC)を今回も選定した。
  本フェーズ開始時、リポジトリルートで`git status`がHEAD detached状態(2026-11-20・
  2026-12-11 10:00 UTC・12:00 UTCに続く4回目の再発、直前フェーズ〈13:00 UTC、コミット
  7553a72〉がdetached HEAD上で作成されローカル`main`に反映されていなかった)であることを
  検知したため、`git fetch origin main`で最新のorigin/mainを確認(7553a72と一致、データ
  損失なし)した上で`git update-ref refs/heads/main origin/main`・`git checkout main`に
  よりローカル`main`を追従させ、detached HEADのまま作業を続けるリスクを本フェーズ開始前に
  解消した(pending-approval.mdに記録、支払い・アカウント作成・公開・送信のいずれにも
  該当しないため承認不要の状況記録のみ)。
  次回候補(1)(2)はいずれも運営方針承認・実LLM接続待ちで着手不可のため、(3)「他venture・
  アイデア領域の前進」の一環として、まず回帰確認として既存テスト(`python3 -m unittest
  discover -s prototype -p "test_*.py"`953件・`python3 schema/validate_test_cases.py`
  22件)を再実行しいずれもパス(回帰なし)を確認した。続けてllm-api-cost-estimate.mdを
  cross-document parityの観点で点検したが、phase444で発見されたoutput-samples-
  validation.mdの陳腐化とは異なり、同ファイルは既にClaude Haiku 5.5・Sonnet 5.5・
  Opus 5.5の最新料金表への更新(2026-11-xx頃追記分)が反映済みであり、今回は新たな陳腐化は
  見つからなかった。あわせてINDEX.mdと実ファイル一覧(`ls *.md`)を突き合わせ、README.md
  以外の全ファイルがINDEX.mdに記載済みであることを確認した(欠落なし)。ideas.mdに新規
  アイデア2件(年末年始の海外渡航前に電子渡航認証〈ESTA/eTA/K-ETA等〉申請サイトの正規性を
  セルフチェックする「わたこうパシャっと」〈小規模・自動起業可能〉・その投資版「わたこう
  ガード」〈投資・大規模、presentations.mdにも追記〉)を追加した(詳細はリポジトリルートの
  コミットメッセージ参照)。実LLM/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。承認が必要な新規アクションなし(pending-
  approval.mdに状況記録のみ追記、運営方針確認の再通知は前回〈2026-12-10 23:00 UTC〉から
  約15時間・24時間未満のため見送り)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)ソフト閾値1,000文字という暫定値自体の妥当性を実LLM接続後の
  実測データで見直す(llm-quality-verification-plan.md)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-12-11 14:00 UTC(フェーズ445: 詳細は上記。本フェーズ開始時に検知した
  detached HEAD〈4回目の再発〉をローカルmain追従により解消。既存テスト953件・schema検証
  22件いずれもパス、回帰なし。llm-api-cost-estimate.md・INDEX.mdはいずれも陳腐化・欠落なし
  を確認〈ドキュメント変更なし〉。ideas.mdに新規アイデア2件を追加)
- 最終更新: 2026-12-11 21:00 UTC(フェーズ446: 7venture中最も更新が止まっていたため本フェーズ
  で選定。`python3 schema/validate_test_cases.py`〈22件〉と`python3 -m pytest prototype/`
  〈953件・subtests54件〉を再実行し、いずれもパス・回帰なしを再確認した(ドキュメント・
  コード変更なし、検証のみ)。本フェーズ開始時にdetached HEAD〈9回目の再発〉を検知し、
  origin/mainへのcheckoutで復旧(データ損失なし)。ideas.mdに新規アイデア2件を追加
  (年末調整還付金詐欺メール/SMS一次セルフチェック「げんせんパシャっと」〈小規模・自動起業
  可能〉・その投資版〈投資・大規模、presentations.mdにも追記〉)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)detached HEAD再発がここ数時間ほぼ毎時間発生している点の
  根本原因(セッションコンテナ再起動時のローカルmainブランチ更新漏れ)をオーナーに報告済み
  〈2026-12-11運営方針プッシュ通知〉、(3)README.md等の各venture・ideas.md自体の肥大化
  〈本venture README単体で900KB超〉への対処方針。)
- 最終更新: 2026-12-12 04:00 UTC(フェーズ447: 7venture中最も更新が止まっていたため本フェーズ
  で選定。`python3 -m pytest prototype/`〈953件・subtests54件〉と`python3 schema/
  validate_test_cases.py`〈22件〉を再実行し、いずれもパス・回帰なしを再確認した(ドキュメント・
  コード変更なし、検証のみ)。フェーズ446次回候補(3)のREADME.md肥大化〈本venture README単体
  で900KB超・8,700行超〉について、## ステータス節が2026-08-07のフェーズ1から現在まで単一
  ファイルに連続記録されている構造(フェーズ境界を跨いで他節〈## 次にやること(候補)〉が
  中間に挿入されている箇所がある)を確認した。古いフェーズ範囲を別ファイルへ分割・アーカイブ
  する案自体は有効と考えるが、8,700行規模のファイルを安全に分割するには全文の読み込み・
  構造確認が必要であり、1回の定例実行の範囲を超える作業量と判断し、本フェーズでは実施を
  見送った(次回以降、READMEがさらに肥大化する前に専用フェーズを割いて着手することを次回
  候補として記録する)。本フェーズ開始時にもHEADがdetached状態であることを検知した(直前
  フェーズ・2026-12-12 03:00 UTCコミット685298eそのものを指す状態)。`git fetch origin main`
  で分岐なし(origin/main=685298eと同一コミット)であることを確認した上で`git checkout -B
  main origin/main`によりデータ損失なく解消した(pushは不要)。ideas.mdに新規アイデア2件を
  追加(法人向けEC「ASKUL」のランサムウェア攻撃関連システム障害〈2026年10月中旬発生・第13報
  まで継続中〉を踏まえた代替調達・社内報告支援「しいれたすかるパシャっと」〈小規模・自動
  起業可能〉・その投資版〈投資・大規模、presentations.mdにも追記〉、いずれもideas.md内
  「アスクル」「ASKUL」検索で重複なし初出確認済み)。実LLM/Stripe/GCP/Firestore/Billing API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクション
  なし(pending-approval.mdに状況記録のみ追記、運営方針確認の再通知は前回〈2026-12-11 23:00
  UTC〉から約5時間・24時間未満のため見送り)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)README.md肥大化対処として、過去フェーズ(例: フェーズ1〜300
  程度)を`README-archive-phase1-300.md`等へ安全に分割・移動する専用フェーズを設ける(全文
  読み込み・構造確認のための作業時間を確保した上で着手)、(3)他venture・アイデア領域の前進。)
- 最終更新: 2026-12-12 11:00 UTC(フェーズ448: 7venture中最も更新が止まっていたため本フェーズ
  で選定(前回フェーズ447・04:00 UTC。line-reservation-aiの05:00 UTCよりも更新が古いことを
  確認した上で選定)。フェーズ447次回候補(2)のREADME.md肥大化対処〈過去フェーズのアーカイブ
  分割〉は、全文読み込み・構造確認を要し1回の定例実行の範囲を超えるとフェーズ447自身が判断
  した通りであり、本フェーズでも同じ理由で見送った。代わりに次回候補(3)「他venture・アイデア
  領域の前進」の一環として、`firestore-composite-index-plan.md`(フェーズ301、最終更新
  2026-12-04 00:00 UTC)の記載内容と実際の`firestore.indexes.json`・`prototype/*.py`の
  実装を突き合わせる検証を行った。(a)同docの複合インデックス一覧(4件)と`firestore.
  indexes.json`の4エントリ(フィールド名・順序・queryScope)が完全に一致することを確認した、
  (b)同docが「複合インデックス対象外」と整理している`stripe_customer_index`・
  `pending_links`コレクションについて、`prototype/*.py`全体を`grep`し、これら2コレクション
  に対する範囲クエリ・ソート付きクエリが実際に存在しない(ドキュメントID直接アクセスのみ)
  ことを確認した、(c)`stripe-event-id-store-firestore-adapter-design.md`(フェーズ364、
  `processed_stripe_events`コレクション)側の記載も「複合インデックス対象外」である旨が同doc
  と整合していることを確認した。いずれも新たな陳腐化・不整合は見つからなかった(文書・検証
  のみ、コード変更なし、既存テスト953件・schema検証22件は変更対象がないため本フェーズでは
  再実行していないが前フェーズ447で既に回帰なしを確認済み)。本フェーズ開始時にHEADが
  detached状態であることを検知した(直前フェーズ・2026-12-12 10:00 UTCコミット846dce1b
  そのものを指す状態)。`git fetch`相当でorigin/mainと分岐なし(origin/main=846dce1bと同一
  コミット)であることを確認した上で`git checkout -B main origin/main`によりデータ損失なく
  解消した(pushは必要、後続コミットで実施)。ideas.mdに新規アイデア2件を追加(NTTデータが
  京都銀行等に提供する個人ローン申込サイト基盤「ローンデジタルプラットフォーム」不正アクセス
  〈2026年12月2日公表、京都銀行向けローン申込者約10,638件対象、うち26名分は本人確認書類
  画像も対象〉対応一次診断「きょうとぎんこうローンのぞかれパシャっと」〈小規模・自動起業
  可能〉・その投資版〈投資・大規模、presentations.mdにも追記〉、いずれもideas.md内
  「NTTデータ」「京都銀行」「ローンデジタルプラットフォーム」検索で初出確認済み。本事案は
  2026-12-04 16:00 UTC記載の別アイデアの分類理由欄で当時は裏付け不足のため見送られていたが、
  今回複数独立ソースで実在確認が取れたため新規に起案)。実LLM/Stripe/GCP/Firestore/
  Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  新規アクションなし(pending-approval.mdに状況記録のみ追記、運営方針確認の再通知は前回
  〈2026-12-11 23:00 UTC〉から約12時間・24時間未満のため見送り)。
  次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が引き続き未回答のため、得られた
  場合はその着手を最優先、(2)README.md肥大化対処として、過去フェーズ(例: フェーズ1〜300
  程度)を`README-archive-phase1-300.md`等へ安全に分割・移動する専用フェーズを設ける(全文
  読み込み・構造確認のための作業時間を確保した上で着手、フェーズ447・448と2回連続で見送って
  いるため優先度を上げる)、(3)他venture・アイデア領域の前進。)
