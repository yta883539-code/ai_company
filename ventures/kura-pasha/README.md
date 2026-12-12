# 鞍パシャッと

個人〜小規模で活動する鞍職人(馬具師、乗馬用の鞍・轡・手綱・鐙革等の馬具を新規制作・修理・
調整する職人)向けに、依頼内容の簡単なメモを送るだけで、AIが(1)受注内容整理メモ、
(2)納品案内下書き、(3)お手入れ案内下書き、の3つをまとめて生成するサービス。

## 概要

- 対象顧客: 乗馬クラブ・牧場からオーダーメイド馬具の制作・修理依頼を受ける個人〜小規模の
  鞍職人(馬具師)、個人の馬主向けに直接販売する独立系の馬具作家。
- 入力: 職人が入力する簡単なメモ(例:「ブリティッシュ鞍、牛革、競技用、納期3ヶ月」等)。
- 出力: (1)受注内容整理メモ(馬体のサイズ・鞍の型・革の種類・金具仕様・用途・納期の
  聞き取り内容を整理したメモ)、(2)納品案内下書き(装着時の皮革のなじませ方、初期の
  締め具合調整の必要性、雨天時の取り扱い注意)、(3)お手入れ案内下書き(オイル・クリームでの
  定期的な革の保湿、カビ・ひび割れ防止のための保管環境、金具のさび防止手入れ)。
- 実際の採寸・型紙作成・革選定・縫製・仕上げ等の専門的な制作作業・判断は職人本人が行う
  前提とし、本サービスは事務作業(整理・下書き作成)の支援のみを行う。会員管理・予約受付・
  決済に関する高度な機能はMVPの範囲外とする(course-set-pasha/aircon-pashaと同型の
  「パシャッと」シリーズの方針を踏襲)。

## 原案

- ideas.md 2026-09-06 02:00 UTCの原案(名前:「鞍パシャッと」)を踏襲。

## ステータス

- フェーズ1(2026-09-06 03:00 UTC): venture新規作成。WebSearchで国内の鞍・馬具修理/
  オーダーメイド業者の実在確認(market-research.md)と、MVPの入出力フォーマット草案
  (mvp-flow-draft.md)を作成した。承認不要な調査・下書き作成のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。
- フェーズ2(2026-09-06 04:00 UTC): llm-system-prompt-draft.mdを新規作成した。
  course-set-pasha・aircon-pashaの既存草案の構成(できること/厳守事項/構造化出力)を
  参考にしつつ、本ventureには継続課金・解約フローが存在しないため解約意図検知
  (course-set-pashaの厳守事項7a相当)は設けず単純化した。区分(新規制作/修理)に応じた
  出力2(納品案内)の分岐、修理可否判断への不介入(mvp-flow-draft.mdの方針を踏襲)を
  厳守事項として明文化した。実装・実LLM検証は未着手。承認不要な設計文書作成のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

- フェーズ3(2026-09-06 05:00 UTC): schema/output.schema.jsonを新規作成した。
  aircon-pasha/course-set-pashaのstatus分岐パターン(generated/out_of_scope/
  insufficient_input)を踏襲し、category(new/repair)整合性検証用フィールドを
  order_summary・delivery_notice双方に持たせた。実LLMでの動作検証は未実施。
- フェーズ4(2026-09-06 06:00 UTC): schema/validate_test_cases.pyを新規作成した。
  course-set-pashaのvalidate_test_cases.pyと同じ簡易バリデータ方式(pure stdlib、
  draft-07のサブセットのみ解釈)を踏襲し、G1(新規制作)・G2(修理、備考欄の症状転記)・
  OOS1(会員管理等への不応答)・II1(区分欠落)・II2(鞍の型欠落)の5ケースに加え、
  厳守事項4(order_summary.categoryとdelivery_notice.categoryの一致)違反を意図的に
  仕込んだネガティブケースを1件作成し、バリデータがその不整合を実際に検出できることを
  確認した。全6件パス。実LLM呼び出しは行っていない(APIキー取得はオーナー承認待ち、
  pending-approval.md参照)。

- フェーズ5(2026-09-06 07:00 UTC): 「次にやること」1点目だった料金プラン・無料トライアル
  条件の仮決めを行った(pricing-plan.md新規作成)。course-set-pasha/pricing-plan.mdの
  月間生成回数ベースの設計方針を踏襲しつつ、本venture固有の受注特性(納期数ヶ月に及ぶ
  オーダーメイドが中心で受注件数自体が少ない)に合わせ、生成回数枠を大幅に下げ従量単価を
  高めに設定した3プラン(ライト/スタンダード/複数職人)とした。トライアル条件も
  「回数基準(生成5回等)だと受注頻度の低さゆえに実質無期限化しうる」と判断し、
  期間上限(30日)を優先する設計に変更した。実LLM呼び出し・実際の受注頻度検証は
  引き続き未実施。承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

- フェーズ6(2026-09-06 09:00 UTC): 「次にやること」1点目だったLLM API利用コスト試算を
  行った(llm-api-cost-estimate.md新規作成)。course-set-pasha/aircon-pashaの試算構成を
  踏襲し、本venture固有のプロンプト・スキーマ規模(合計約13,894文字)に基づきシナリオA/B
  で試算した結果、最も保守的な組み合わせ(Opus 5・シナリオB・キャッシュなし)でも
  最安従量単価(150円)の約5.7%にとどまり、pricing-plan.mdの単価設計を圧迫しないとの
  結論を得た。また本venture固有の低頻度利用特性(受注件数の少なさ)ゆえにプロンプト
  キャッシュの効果が薄い可能性が高いことも確認した(キャッシュなし前提でも粗利は
  十分に残るため、実装優先度は他ventureより下げてよいと判断)。実LLM呼び出しは未実施。
  承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。

- フェーズ7(2026-09-06 10:00 UTC): 「次にやること」1点目だった対象候補(実在の鞍職人・
  馬具師)のロングリスト作成にWebSearchで着手した(candidate-longlist-draft.md新規作成)。
  ライディングショップ池上(千葉県の名工・池上豊氏)、LEVOL、Apion-leather craft lab、
  エクウスワールド、馬具職人工房(Creema/Instagram)の5件を候補として記録し、大手メーカー
  (ソメスサドル)は個人〜小規模という対象顧客像に合わないため除外条件とした。実際の連絡・
  ヒアリング依頼は行っておらず、着手する場合は別途pending-approval.mdへの記録・オーナー
  承認が必要である旨をドキュメント内に明記した。承認不要な公開情報調査・記録のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

- フェーズ8(2026-09-06 13:00 UTC): 「次にやること」1点目だった選定基準ドキュメントを
  新規作成した(interview-candidate-selection-criteria.md)。aircon-pasha/course-set-pasha/
  line-reservation-aiの既存選定基準の構成(必須条件・望ましい条件・除外条件・情報源・
  選定プロセス)を踏襲しつつ、本venture固有の除外条件(馬具の販売・仲介のみを行い自ら
  制作・修理を行わない小売・卸業者、乗馬クラブ専属スタッフとしてのみ修理を担当し独立した
  受注を行っていない者)を追加した。候補が5件と他ventureの目標合計(8〜10件)より少ない
  ため、選定プロセスに3〜5件の追加探索によるロングリスト拡充を組み込んだ。実際の連絡・
  ヒアリング依頼は行っておらず、着手する場合は別途pending-approval.mdへの記録・オーナー
  承認が必要である旨を明記した。承認不要な設計文書作成のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

- フェーズ9(2026-09-06 14:00 UTC): 「次にやること」1点目だった候補拡充のための追加探索
  (3〜5件)をWebSearchで実施し、candidate-longlist-draft.mdを更新した。「馬具 修理 個人
  工房」「サドラー 鞍職人 独立 開業」等複数のキーワードで探索したが、上位に再表示されたのは
  既存5候補とソメスサドル(除外済み)がほとんどで、新規に発見できた個人〜小規模候補は
  ジャパンギャロップスインポーター有限会社(輸入代理店・小売が事業の中心と見られ除外条件に
  該当する可能性が高いため保留)1件のみだった。この結果から、本venture固有の候補母数が
  構造的に少ないことを確認し、目標合計を他venture(8〜10件)水準ではなく現実的な5〜6件程度
  (保留候補を含めて最大6件)に見直す方針とした。実際の連絡・ヒアリング依頼は行っておらず、
  着手する場合は別途pending-approval.mdへの記録・オーナー承認が必要である旨を明記した。
  承認不要な公開情報調査・記録のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。

- フェーズ10(2026-09-06 15:00 UTC): 「次にやること」1点目だった第一弾5候補の優先順位付け
  を、interview-candidate-selection-criteria.mdの選定プロセスに沿ってWebSearchによる追加
  確認とともに実施した(candidate-longlist-draft.md「第三弾」)。ライディングショップ池上
  (所在地・個人事業である旨を公式サイトで確認)を最優先候補と確定し、馬具職人工房・
  Apion-leather craft labは望ましい条件を満たすが留保事項付きで候補継続、エクウスワールド
  (運営:トライ企画、代表・伊藤政男氏)は通販サイトとしての性格が強く除外条件該当の有無を
  次回追加確認する保留寄りの扱いとし、LEVOLは検索結果に無関係な同名の別会社(埼玉県川口市の
  美容サロン系「株式会社レボル」)が混在したため誤結合を避けて運営者情報の確定を次回に持ち
  越した。実際の連絡・ヒアリング依頼は行っておらず、着手する場合は別途pending-approval.mdへの
  記録・オーナー承認が必要である旨を明記した。承認不要な公開情報調査・記録のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.md
  への追記なし。

- フェーズ11(2026-09-06 16:00 UTC): 「次にやること」1点目だったLEVOLの運営体制の追加確認を
  WebSearchで行った(candidate-longlist-draft.md「第四弾」)。levol.co.jp/?page_id=40への
  直接アクセスはWebFetchツールがネットワークegressポリシーによりlevol.co.jpドメインを
  ブロックしたため今回も一次情報への到達はできなかったが、検索スニペット経由で(1)LEVOLの
  本業が乗馬靴(履物)のフルオーダー・修理専門店であり、鞍等の馬具修理は対応可能な範囲での
  付随サービスと見られること(本venture対象外の職種が事業の中心である可能性が高い新事実)、
  (2)前回懸念していた「株式会社レボル」(revol.co.jp、埼玉の美容サロン運営会社)との誤結合
  リスクは、revol.co.jpが自社ブランドとして「LEVOL」ブランドを展開する別事業のページを
  持っていたことに起因する表示上の混在であり、levol.co.jp(馬具・乗馬靴修理店)とは無関係な
  別事業者であることが明確になった点、の2点を確認した。LEVOLの優先順位を「保留」から
  「除外方向で次回最終判断」に見直した。実際の連絡・ヒアリング依頼は行っておらず、着手する
  場合は別途pending-approval.mdへの記録・オーナー承認が必要である旨を明記した。承認不要な
  公開情報調査・記録のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生
  していないためpending-approval.mdへの追記なし。

- フェーズ12(2026-09-06 17:00 UTC): 「次にやること」1点目・2点目だったLEVOLの最終判断と
  エクウスワールドの自社修理有無の確認をWebSearchで行った(candidate-longlist-draft.md
  「第五弾」)。LEVOLは本業が乗馬靴(履物)専門店であり馬具修理は付随サービスと再確認できた
  ため除外条件に該当すると判断し正式に除外した。エクウスワールド(トライ企画・伊藤政男氏)は
  頭絡縫い目修理・鞍の託革修理等の具体的な修理メニューを自社サービスとして掲げ、問い合わせも
  代表個人への直通連絡であることから自ら修理を行っていると判断でき、除外条件に該当しないため
  優先順位2に格上げした。実際の連絡・ヒアリング依頼は行っておらず、着手する場合は別途
  pending-approval.mdへの記録・オーナー承認が必要である旨を明記した。承認不要な公開情報
  調査・記録のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。

- フェーズ13(2026-09-06 18:00 UTC): 「次にやること」2点目だった初回コンタクト文面の草案
  作成に着手した(initial-contact-message-draft.md新規作成)。course-set-pasha・
  line-reservation-aiの既存文面草案の構成(チャネル使い分け・文面草案A/B・候補ごとの
  留意点・未確定事項)を踏襲し、優先順位1(ライディングショップ池上、公式サイト問い合わせ
  想定)には長め文面(草案A)、優先順位2(エクウスワールド、代表個人への直通電話想定)には
  電話トーク要点(草案B)を割り当てた。実際の送信・連絡は一切行っていない。承認不要な
  設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。

- フェーズ14(2026-09-06 19:00 UTC): 「次にやること」2点目だったcustomer-interview-design.md
  相当の質問項目リストを新規作成した。course-set-pasha/customer-interview-design.mdの構成
  (目的→対象→質問項目→実施方法→留意点)を踏襲しつつ、本venture固有の論点(受注頻度の
  低さ・pricing-plan.mdの課金単位(区分問わず一律1回)への納得感・llm-system-prompt-draft.md
  厳守事項2(修理可否判断への不介入)の実務感覚との整合)を反映した全13問を設計した。
  対象はcandidate-longlist-draft.md第五弾の優先順位1・2を中心に2〜3件(他venture(7〜10件)
  より少ない、フェーズ9で見直した現実的な目標合計5〜6件を踏まえた設定)とした。実際の
  連絡・ヒアリング依頼は行っておらず、着手する場合は別途pending-approval.mdへの記録・
  オーナー承認が必要である旨を明記した。承認不要な設計文書作成のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。

- フェーズ15(2026-09-06 22:00 UTC): 「次にやること」1点目だったジャパンギャロップス
  インポーターの自社修理有無について、WebSearch(3クエリ)で追加確認した
  (candidate-longlist-draft.md第六弾)。公式サイト(j-g-i.com)へのWebFetchはLEVOLの時と
  同様にegressポリシーでブロックされ一次情報には到達できず、検索スニペットからも修理を
  自社職人が行うか外部委託かを示す記述は得られなかった。主力商品と修理対象が同一カテゴリ
  (馬具)である点でLEVOLほど除外条件に明確に該当するとは言えないため「保留」を維持しつつ、
  公開情報のみでの追加探索は費用対効果が低いと判断し、最終判断は優先順位1・2候補への
  ヒアリング実施(承認後)時に持ち越す方針とした。実際の問い合わせ・連絡は行っていない。
  承認不要な公開情報調査のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。

- フェーズ16(2026-09-06 23:00 UTC): 「次にやること」1点目だったcustomer-interview-design.md
  の質問数13問が10〜15分に収まるか検証するリハーサル台本を新規作成した
  (interview-rehearsal-script.md)。aircon-pasha・course-set-pashaの既存台本の構成
  (想定タイムテーブル→オープニング台本→質問ごとの補足ト書き→クロージング台本→
  確認ポイント)を踏襲し、優先順位1(ライディングショップ池上、代表・池上豊氏)を
  想定回答者として全13問・目標13分のタイムテーブルを設計した。候補1が新規制作・修理の
  両方に対応する点を活かし、Q7(課金単位の納得感)・Q10(納品案内下書き内容)を区分ごとに
  確認できるト書きを追加した。候補2(エクウスワールド)向けの差分(通販事業との切り分け・
  電話冒頭の一言)も申し送り事項として付した。実際のリハーサル実施・候補への連絡は
  行っていない。承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

- フェーズ17(2026-09-07 00:00 UTC): aircon-pasha/course-set-pashaには既にあるが本venture
  未着手だったlanding-page-copy-draft.mdを新規作成した。両venture既存草案の構成
  (ヒーロー→課題提起→機能紹介→差別化→料金→FAQ)を踏襲しつつ、本venture固有の
  「区分(新規制作/修理)に応じて納品案内下書きの内容が分岐する」「受注頻度が低く
  トライアル期間を30日間とやや長めに設定している」特性をヒーロー・機能紹介・料金・FAQの
  各セクションに反映した。content-generation-time-estimate.md相当の作業時間試算が
  本venture未実施のため「時給換算」訴求セクションは見送り、次のステップ候補として
  明記した。実際のLP実装・公開は行っていない。承認不要な設計文書作成のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

- フェーズ18(2026-09-07 01:00 UTC): 「次にやること」1点目だったcontent-generation-
  time-estimate.md相当の作業時間試算を新規作成した。course-set-pashaの試算構成
  (前提→試算表→結論・採用値→残課題)を踏襲しつつ、本venture固有の3点セット
  (受注内容整理メモ・納品案内下書き・お手入れ案内下書き)と聞き取り項目数の多さ
  (馬体サイズ・型・革種類・金具仕様・用途・納期の6項目)を反映し、1回あたり20分
  (幅16〜25分)を仮置き採用値とした。この値を用いてpricing-plan.mdの3プラン別
  「時給換算」(ライト約980円/時・スタンダード約743円/時・複数職人約597円/時)を
  試算し、landing-page-copy-draft.mdの「時給換算」訴求セクションを新規追加した
  (これまで「未着手」としていた同セクションを解消)。実LLM呼び出し・実ヒアリングでの
  検証は引き続き未実施。承認不要な設計文書作成のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。

- フェーズ19(2026-09-07 02:00 UTC): 「次にやること」1点目だったlegal-notices-draft.md
  相当の特定商取引法・プライバシーポリシー文面草案を新規作成した。aircon-pasha/
  course-set-pashaの既存草案の構成(1.特商法表記→2.プライバシーポリシー→次のステップ候補)を
  踏襲しつつ、本venture固有の特性(受注内容整理メモ・納品案内・お手入れ案内の3点セット、
  鞍・馬具という1件あたり高単価・低頻度のオーダーメイド)を反映した。本venture固有の
  data-retention-policy.mdが未作成であるため、2.4節の保存期間は他venture(1年)の暫定値を
  準用する形にとどめ、data-retention-policy.md新規作成を次のステップ候補として明記した。
  実際のLP公開・外部への表示は行っていない。承認不要な設計文書作成のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。

- フェーズ20(2026-09-07 03:00 UTC): 「次にやること」1点目だった本venture固有の
  data-retention-policy.mdを新規作成した。course-set-pasha/data-retention-policy.mdの
  構成(前提整理→保存期間ポリシー→削除候補化後の最終確認→開示・削除請求対応)を
  踏襲しつつ、legal-notices-draft.md 2.4節が残していた固有論点(依頼頻度の低さ・
  単価の高さゆえに保有期間を延ばすべきか)を検討した。結論として、`user_profile`が
  保持するのは屋号・メールアドレス・決済ID等の登録情報のみで発注内容自体は保存
  しない設計のため、依頼頻度の低さは保有期間延長の積極的根拠にならないと判断し、
  他venture(aircon-pasha・course-set-pasha)と同じ1年をそのまま採用した。
  legal-notices-draft.md 2.4節の暫定準用記載を正式内容へ差し替える作業は次のステップ
  候補として残した。実際のデータ削除・通知実装は行っていない。承認不要な設計文書
  作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。

- フェーズ21(2026-09-07 04:00 UTC): 「次にやること」1点目だったlegal-notices-draft.md
  2.4節の「暫定準用」記載を、フェーズ20で新規作成したdata-retention-policy.mdの内容
  (1年保有・解約起点、`user_profile`・`usage_counter`の2種類のみ保有)に基づいて
  正式な記載へ差し替えた。2.4節本文に「本venture固有の受注特性を踏まえても他venture
  (aircon-pasha・course-set-pasha)と異なる保有期間を設定する積極的な根拠はない」という
  data-retention-policy.mdの結論をそのまま反映し、「前提・未確定事項」節および
  「残課題」節に残っていた暫定準用の記述も併せて更新した。data-retention-policy.md側の
  残課題節も対応する記述に更新した。実際のLP公開・外部への表示は行っていない。承認不要な
  設計文書の整合性更新のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。

- フェーズ22(2026-09-07 05:00 UTC): llm-system-prompt-draft.md作成時(04:00 UTC)の前提
  「本ventureは継続課金(サブスクリプション)を伴わない単発の下書き生成サービスである」が、
  3時間後に作成されたpricing-plan.md(07:00 UTC、月額サブスク+月間生成回数上限という設計)
  および data-retention-policy.md(`user_profile`が決済ID等を保持)と矛盾していることを
  発見した。本venture固有の受注特性(低頻度・高単価)ゆえに価格体系こそ他venture
  (course-set-pasha等)と異なるが、「月額サブスクリプションである」点自体は同じである
  ことが後に確定したにもかかわらず、先行して書かれたllm-system-prompt-draft.mdの前提が
  未更新のままだったギャップである。course-set-pasha/llm-system-prompt-draft.mdの
  厳守事項7a(解約意図検知、2026-08-15追記分)を参考に、本ventureにも同種の厳守事項7aを
  新設して前提を訂正した。ただし本venture固有の解約フロー設計文書(course-set-pasha/
  subscription-cancellation-flow-design.md相当)・Stripe連携設計は未着手のため、案内先の
  具体的な導線確定やschema/output.schema.jsonのstatus enum拡張(cancellation_intent等の
  追加)は、course-set-pashaが7a新設から5時間後にschema拡張(フェーズ54)を行った前例に
  倣い、次の課題として段階的に進める方針とした。実際のStripe連携・LINE公式アカウント
  接続は行っていない。承認不要な設計文書間の整合性修正のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

- フェーズ23(2026-09-07 06:00 UTC): フェーズ22で先送りとした、本venture固有の解約フロー
  設計文書を新規作成した(subscription-cancellation-flow-design.md)。
  course-set-pasha/subscription-cancellation-flow-design.mdの構成(背景→前提→解約フロー→
  案内メッセージ→ダウングレードフロー→未検証の仮説)を踏襲しつつ、本venture固有の
  pricing-plan.md「複数職人プラン」(複数の職人が共同で1契約を利用する形態)に特有の
  「誰が解約操作を行える権限を持つか」という論点を新設節として追加し、契約者本人のみが
  解約・ダウングレード操作を行える権限モデルを仮決めした。ダウングレード時の当月生成回数
  上限の適用方法は、course-set-pashaがStripe公式ドキュメント調査済みの確定方式
  (`usage_counter`のcountは維持し上限のみ新プラン値へ差し替え)をそのまま踏襲できると
  判断し独自の再調査は行わなかった。schema/output.schema.jsonのstatus enum拡張
  (cancellation_intent等の追加)・validate_test_cases.pyへの対応テストケース追加、
  および複数職人プランの「契約者本人」判定の仕組み自体は未着手のため次の課題として残した。
  実際のStripe接続・Webhook実装・LINE公式アカウント接続は行っていない。承認不要な設計
  文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。

- フェーズ24(2026-09-07 07:00 UTC): 「次にやること」1点目だった、フェーズ23
  (subscription-cancellation-flow-design.md)で先送りとしたschema拡張を行った。
  course-set-pasha/schema/output.schema.jsonのフェーズ54改訂を踏襲し、
  schema/output.schema.jsonの`status` enumへ`cancellation_intent`/`downgrade_intent`/
  `cancellation_unclear`の3値と、これらのときのみ非nullとなる`subscription_procedure_notice`
  フィールド(kind/body/includes_portal_link)を追加した。schema/validate_test_cases.pyにも
  対応するcross-field検証ロジックと3件の期待出力テストケース(C1解約意図/C2ダウングレード
  意図/C3解約意図不明瞭)、およびincludes_portal_link不一致を検出できるかのネガティブ
  テストケースを追加し、全10件(既存7件+新規3件)パス・ネガティブ2件とも想定通りエラー
  検出を確認した(`python3 schema/validate_test_cases.py`)。実LLM呼び出しは未実施。
  複数職人プランの「契約者本人」判定の仕組み自体は引き続き未着手で次の課題として残した。
  承認不要な設計文書・検証スクリプトの作成のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

- フェーズ25(2026-09-07 08:00 UTC): 「次にやること」1点目だった複数職人プランの
  「契約者本人」判定の仕組みを設計した(craftsman-account-linking-design.md新規作成)。
  着手にあたり、本ventureには単一契約向けのLINE user_id紐付け基本設計自体が
  存在しないことが判明したため、course-set-pasha/line-user-id-linking-design.mdの
  連携コード方式(友だち追加時にコード発行)をまず踏襲した上で、複数の職人が1契約を
  共有する単位として`craftsman_workshop/{workshop_id}`を新設し、
  「workshopを最初に作成したuser_id=契約者本人(`contractor_user_id`)」という
  機械的に判定可能なルールを確定した。単一契約(ライト/スタンダード)もメンバー1名の
  workshopとして統一的に扱う設計とし、複数職人プランへのアップグレード時に招待コード
  (`pending_workshop_invites`)で職人を追加できる導線も設計した。これにより
  subscription-cancellation-flow-design.mdの未確定事項(契約者本人の判定方法)を解消
  した。一方で、本設計により`usage_counter`のキーがuser_idからworkshop_idへ読み替え
  られる必要があることが新たに判明し、schema/output.schema.json・
  validate_test_cases.pyへの反映は次の課題として残した。ダウングレード時の余剰
  メンバーの扱い・契約者の譲渡機能もMVP範囲外として次の課題とした。実際のLINE公式
  アカウント接続・Stripe接続・招待コード発行の実装は未着手。承認不要な設計文書作成の
  みで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

- フェーズ26(2026-09-07 09:59 UTC): 「次にやること」1点目だった`usage_counter`の
  キーをuser_idからworkshop_idへ読み替える対応を検討した
  (usage-counter-workshop-key-design.md新規作成)。検討の結果、`usage_counter`は
  LLM構造化出力(schema/output.schema.json)には元々登場しないFirestore側の
  カウンタであることを確認したため、両ファイルへの直接編集ではなく、複数職人プランの
  月間生成回数上限が「工房(workshop)単位」であることを明確化する設計文書を作成する形で
  対応した。生成リクエスト受信時のカウント処理手順(user_id→workshop_id→
  usage_counter参照の3ステップ)とダウングレード時の`count`維持方針を確定した。
  これによりcraftsman-account-linking-design.md(フェーズ25)の残課題1点目を解消した。
  実装(プロトタイプコード)は本venture未着手のため次の課題として残した。実際の
  Stripe接続・LINE公式アカウント接続は行っていない。承認不要な設計文書作成のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

- フェーズ27(2026-09-07 11:02 UTC): 「次にやること」1点目だった生成リクエスト処理の
  プロトタイプコード(course-set-pasha/prototype相当)を新規作成した
  (prototype/usage_counter_workshop.py・test_usage_counter_workshop.py)。
  usage-counter-workshop-key-design.md(フェーズ26)2節で確定した「user_id→
  workshop_id→usage_counter参照」の3ステップと、pricing-plan.mdのプラン別上限
  (ライト3回/スタンダード8回/複数職人20回)・従量単価を実行可能なコードに落とし込んだ。
  同設計書末尾の残課題だった「`user_profile.workshop_id`が未設定(workshop未作成)の
  エッジケース」は`WorkshopNotLinkedError`として明示的に例外処理する形で解消した。
  複数職人プランで異なるuser_idが同一workshopのカウンタを共有し合算される(抜け穴が
  塞がれている)こと、月替わりでcountがリセットされることをテストケースで検証し、
  全12件パスを確認した(`python3 test_usage_counter_workshop.py`)。実Firestore接続・
  実LINE Messaging API接続は行っていない。承認不要なプロトタイプコード作成のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

- フェーズ28(2026-09-07 12:02 UTC): 「次にやること」1点目だった、複数職人プランから
  ライト/スタンダードプランへのダウングレード時の余剰メンバーの扱いを設計した
  (downgrade-excess-member-handling-design.md新規作成)。course-set-pasha・
  aircon-pashaには複数人契約の概念自体が存在せず参照できる既存踏襲元がなかったため、
  即時強制解除・猶予期間付き解除・契約者による選択制の3案を比較検討し、次回請求
  サイクル開始まで猶予したうえで契約者(`contractor_user_id`)のみを残すデフォルト
  ルールで機械的に縮小する方式(猶予期間付き解除)を採用した。これにより
  craftsman-account-linking-design.md(フェーズ25)・subscription-cancellation-
  flow-design.md(フェーズ23)双方に残っていた同一の残課題を解消した。猶予期間中の
  「残すメンバー」連絡導線の具体的な文言・schema拡張、`pending_member_reduction_
  effective_at`の都度チェック実装(prototype拡張)は机上設計にとどまり、次の課題として
  残した。実際のStripe接続・LINE公式アカウント接続は行っていない。承認不要な設計
  文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生
  していないためpending-approval.mdへの追記なし。

- フェーズ29(2026-09-07 13:02 UTC): 「次にやること」1点目だった、猶予期間中に契約者が
  「残すメンバー」を連絡する導線のLINE上での意図検知文言・schema拡張を行った
  (member-retention-notice-design.md新規作成)。course-set-pashaの解約意図検知
  パターン(フェーズ24)を踏襲し、`status`のenumへ`member_retention_selection`
  (明確な指定)/`member_retention_unclear`(不明確)の2値と、非nullとなる
  `member_retention_notice`(kind・specified_member_name・body)フィールドを
  output.schema.jsonへ追加した。validate_test_cases.pyへ対応するクロスフィールド
  検証ロジックと新規2テストケース(M1・M2)・ネガティブテストケース(kind不一致検出)を
  追加し、全13件パスを確認した(`python3 schema/validate_test_cases.py`)。
  `specified_member_name`と`member_user_ids`の突き合わせロジック、
  `pending_member_reduction_effective_at`の都度チェック処理自体の実装は本フェーズでは
  扱わず次の課題として残した。実際のStripe接続・LINE公式アカウント接続は行っていない。
  承認不要な設計文書作成・schema拡張・検証スクリプト更新のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。

- フェーズ30(2026-09-07 14:02 UTC): 「次にやること」1点目だった
  `pending_member_reduction_effective_at`の都度チェック処理をprototype/
  usage_counter_workshop.pyへ実装した(`check_and_apply_pending_member_reduction`)。
  downgrade-excess-member-handling-design.md「3. 確定する設計」の通り、猶予期間
  未到達時は何もせず、到達後は`member_user_ids`を契約者のみに縮小し
  `pending_member_reduction_effective_at`をクリアする。あわせて
  member-retention-notice-design.md「4. 未検証・残課題」1点目だった
  `specified_member_name`と表示名の突き合わせロジックも実装し、契約者本人の表示名と
  一致する場合のみ「一致」として扱い、契約者以外を指した指定は契約者譲渡機能が
  MVP範囲外のため反映できない旨をnoteに記録したうえでデフォルトルール(契約者のみ
  残す)を適用する設計とした。縮小後に除外されたメンバーからの生成リクエストを
  検知する`MemberRemovedError`・`ensure_member_is_active`も
  `WorkshopNotLinkedError`の既存例外設計を踏襲して追加し、
  test_usage_counter_workshop.pyに新規7テストケースを追加して全30件パスを確認した
  (`python3 prototype/test_usage_counter_workshop.py`)。縮小処理・除外検知・
  usage_counter加算(`check_and_increment_usage`)の呼び出し順序の統合自体は
  本モジュール未着手のため次の課題として残した。実際のStripe接続・LINE公式
  アカウント接続は行っていない。承認不要なプロトタイプコード実装・テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

- フェーズ31(2026-09-07 15:02 UTC): 「次にやること」1点目だった、
  `check_and_apply_pending_member_reduction`→`ensure_member_is_active`→
  `check_and_increment_usage`の呼び出し順序を実際の生成リクエスト処理フローとして
  統合する`process_generation_request`をprototype/usage_counter_workshop.pyに
  追加した。縮小猶予期間到達後の最初の生成リクエストで(1)縮小適用→(2)除外
  チェック→(3)カウント加算が同一呼び出し内で正しい順序で行われること、除外
  対象メンバーからのリクエストは(2)で`MemberRemovedError`を送出しカウント
  加算(課金対象化)に到達しないこと、を新規4テストケースで検証し全39件パスを
  確認した(`python3 prototype/test_usage_counter_workshop.py`)。実Firestore接続・
  実LINE Messaging API接続は行っていない。承認不要なプロトタイプコード実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。

- フェーズ32(2026-09-07 16:02 UTC): usage-counter-workshop-key-design.md
  「未検証・残課題」2点目だった、複数職人プランの請求サイクル境界とworkshop
  作成タイミングがずれるケース(月の途中でworkshopが新規作成された場合の当月
  上限の按分要否)を検討し、按分不要(月の途中で作成されたworkshopにもその月の
  残り期間について満額の月間上限をそのまま適用する)と結論づけて同ファイル4節に
  追記した。上限がそもそも日割りの性質を持たない固定枠であること、Stripe側の
  料金プロレーションと生成回数枠は独立した別軸であり単一契約venture(course-set-pasha・
  aircon-pasha)にも既に内在していた前提であることを根拠とした。あわせて同ファイル
  「未検証・残課題」1点目(workshop_id未設定エッジケース)がフェーズ29の
  `WorkshopNotLinkedError`実装により既に解消済みであることを確認・明記し、
  同ファイルの残課題を全て解消済みとした。設計文書の追記のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。

- フェーズ33(2026-09-07 16:58 UTC): 「次にやること」で挙げていた契約者譲渡機能の
  要否検討に着手した(contractor-transfer-design.md新規作成)。伝統工芸の工房は
  師弟制・家族経営による事業承継が本venture固有に発生しやすく、`contractor_user_id`
  が解約・ダウングレード操作権限の判定基準そのものになっている(craftsman-account-linking-design.md
  4節)ため、契約者引退時に後継者が解約操作すら行えなくなるリスクがあると判断し、
  「必要な機能」と結論づけた。MVPスコープは既存workshopメンバーへの譲渡のみに限定し
  (第三者への直接譲渡は本人確認の新課題を生むため対象外)、契約者本人からの譲渡意図
  検知→対象メンバーの名指し一致判定(member-retention-notice-design.mdの
  `specified_member_name`ロジックを再利用)→契約者の再確認応答を経た2段階確定、
  という設計を確定した。status enumへの`contractor_transfer_selection`/
  `contractor_transfer_unclear`追加、schema/validate_test_cases.pyへの反映、
  prototypeコード化はいずれも次の課題として残した。設計文書作成のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。

- フェーズ34(2026-09-07 17:58 UTC): 「次にやること」4点目だった、契約者譲渡機能
  (contractor-transfer-design.md、フェーズ33)のschema拡張に着手した。`status`のenumへ
  `contractor_transfer_selection`/`contractor_transfer_unclear`の2値と、これらのときのみ
  非nullとなる`contractor_transfer_notice`フィールド(`kind`/`specified_member_name`/`body`、
  member_retention_noticeと同じ設計思想)をschema/output.schema.jsonへ追加し、
  validate_test_cases.pyにクロスフィールド検証ロジック(status⇔kind一致・
  specified_member_nameの非null制約)と新規2テストケース(CT1/CT2)・ネガティブテスト
  ケース(kind不一致検出)を追加、既存テストケース(M1・M2・NEG1・NEG2・NEG3)へも
  新フィールド追加漏れが無いことを確認し全16件パスを確認した
  (`python3 schema/validate_test_cases.py`)。あわせてprototype側の既存39件のテスト
  (`python3 prototype/test_usage_counter_workshop.py`)が本改修の影響を受けず全件パス
  することを確認した。`craftsman_workshop`データ構造のprototypeコード化・
  `contractor_user_id`更新処理の実装、契約者からの再確認応答の検知プロンプト設計は
  次の課題として残した。承認不要なschema拡張・テスト追加のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。

- フェーズ35(2026-09-07 20:02 UTC): 「次にやること」4点目だった、契約者譲渡機能
  (contractor-transfer-design.md、フェーズ33/schema拡張はフェーズ34)の
  `prototype/usage_counter_workshop.py`側への`contractor_user_id`更新処理の実装に着手
  した。`WorkshopStoreProtocol`に`set_contractor_user_id`を追加し(InMemory実装含む)、
  契約者のメッセージ中で名指しされた相手が既存メンバー(契約者自身を除く)の表示名と
  一致するかを判定する`resolve_contractor_transfer_target`(一致しなければNoneを返し
  呼び出し側でcontractor_transfer_unclearの案内に切り替える想定)、契約者からの
  再確認応答後に呼び出す確定処理`apply_contractor_transfer`(既存メンバー外への
  呼び出しは`ContractorTransferTargetNotFoundError`で防御、旧契約者は
  `member_user_ids`から自動的には外さない)を実装した。新規5テストケース
  (名指し一致・契約者自身を除外・未加入者はNone・確定処理での更新と旧契約者の残留・
  既存メンバー外への防御)を追加し、`python3 test_usage_counter_workshop.py`で全49件
  パスを確認した。他venture(aircon-pasha・course-set-pasha・line-reservation-ai)の
  prototypeテスト(474件・573件・760件)・4venture合計のschema検証(9+9+16+25件)も
  あわせて実行し、いずれも変更前と同じ結果でパスすることを確認した。契約者からの
  再確認応答自体の検知プロンプト設計は引き続き次の課題として残した。承認不要な
  プロトタイプコード実装のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。

- フェーズ36(2026-09-08 01:00 UTC): 「次にやること」4点目だった、契約者譲渡機能
  (contractor-transfer-design.md、フェーズ33)の残課題「契約者からの再確認応答
  (『はい』等の自由記述)をどう検知するか」の具体的なプロンプト設計に着手した
  (contractor-transfer-confirmation-detection-design.md新規作成)。member-retention-
  notice-design.md等の既存の一時状態管理パターンを踏襲し、`craftsman_workshop/
  {workshop_id}.pending_contractor_transfer`(候補user_id・候補メンバー名・申請日時・
  期限〈24時間〉)をアプリケーション側で保持し、送信者が契約者本人かつこの一時状態が
  期限内である場合のみLLM呼び出し時にその文脈を注入する設計とした。契約者の返信を
  肯定(`contractor_transfer_confirmed`)・否定(`contractor_transfer_cancelled`)・
  不明瞭(`contractor_transfer_reconfirm_unclear`)の3パターンに分類する`status`
  enum拡張と`contractor_transfer_confirmation`フィールド(`kind`/`body`)を設計し、
  肯定時のみアプリケーション側がフェーズ35実装済みの`apply_contractor_transfer`を
  呼び出す(LLMは文言生成のみを担い更新処理には関与しない)役割分担を明確化した。
  期限切れ後の扱いは、line-reservation-aiのcandidates-expired-notification-design.md
  (能動プッシュ通知は課金・実測データ不在を理由に見送り)と同種の判断で、本venture
  でも能動通知は行わず次回メッセージ受信時の受動的な案内に留める方針とした。
  schema/output.schema.jsonへの実反映、prototype側の`pending_contractor_transfer`
  読み書き実装、期限切れ後の案内文言自体のschema設計はいずれも次の課題として残した。
  コード変更は無く、venture全体49件(`python3 prototype/test_usage_counter_workshop.py`)・
  schema検証16件(`python3 schema/validate_test_cases.py`)パスを確認した(変更前と
  同じ結果)。承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- フェーズ37(2026-09-08 02:00 UTC): 「次にやること」4点目だった、契約者譲渡機能の
  再確認応答検知(contractor-transfer-confirmation-detection-design.md、フェーズ36)の
  schema/output.schema.json・validate_test_cases.pyへの反映を実施した。`status`のenumへ
  `contractor_transfer_confirmed`/`contractor_transfer_cancelled`/
  `contractor_transfer_reconfirm_unclear`の3値と、これらのときのみ非nullとなる
  `contractor_transfer_confirmation`フィールド(`kind`/`body`)を追加し、既存の
  `contractor_transfer_notice`と同型のクロスフィールド検証ロジック(status不一致時の
  他フィールドnull制約、kind一致検証)をvalidate_cross_field_rulesに追加した。新規
  期待出力テストケース3件(肯定/否定/不明瞭それぞれ)、kind不一致を検出するネガティブ
  テストケース1件を追加し、schema検証は全20件パスを確認した。prototype/usage_counter_
  workshop.py側の`pending_contractor_transfer`一時状態の読み書き実装(design.md1節、
  `WorkshopStoreProtocol`への追加・`apply_contractor_transfer`呼び出し時/キャンセル時/
  期限切れ時の削除処理)は未着手のため次の課題として残した。venture全体49件
  (`python3 prototype/test_usage_counter_workshop.py`)パスも確認した(コード変更が
  無いため変更前と同じ結果)。承認不要なschema拡張・テスト追加のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。

- フェーズ38(2026-09-08 03:00 UTC): 「次にやること」4点目だった、
  contractor-transfer-confirmation-detection-design.md(フェーズ36)1節の
  `pending_contractor_transfer`一時状態の読み書きをprototype/usage_counter_workshop.py側に
  実装した。`PendingContractorTransfer`データクラス(candidate_user_id/
  candidate_member_name/requested_at/expires_at)、`WorkshopStoreProtocol`への
  `get_pending_contractor_transfer`/`set_pending_contractor_transfer`/
  `clear_pending_contractor_transfer`追加に加え、(1)`start_pending_contractor_transfer`
  (status=contractor_transfer_selection生成と同時にexpires_at=requested_at+24時間で
  書き込む)、(2)`is_contractor_transfer_confirmation_context`(2節のLLM呼び出し前
  コンテキスト注入条件: 送信者が契約者本人かつpending存在かつ期限内)、(3)
  `cancel_pending_contractor_transfer`(3節kind=contractor_transfer_cancelledの
  削除のみの処理)、(4)`check_and_expire_pending_contractor_transfer`(4節の期限切れ
  削除、能動通知は行わず戻り値を受動案内判定に使う想定)を実装し、`apply_contractor_
  transfer`確定処理からも同状態を削除するよう変更した。新規テストケース10件を追加し
  venture全体59件→64件(`python3 prototype/test_usage_counter_workshop.py`)・schema
  検証20件(変更なし、コード変更のみのため)いずれもパスを確認した。4節末尾の「期限切れ
  後の案内文言自体のschema・プロンプト設計」は本フェーズでは扱わず引き続き次の課題として
  残した。承認不要なコード実装・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

- フェーズ39(2026-09-08 04:00 UTC): 「次にやること」4点目だった、期限切れ後の案内
  文言自体のschema・プロンプト設計をcontractor-transfer-expired-notice-design.mdとして
  新規作成した。`check_and_expire_pending_contractor_transfer`(フェーズ38実装済み)が
  非Noneを返した(=直前に期限切れを検出した)場合に限り新設の文脈を注入し、受信メッセージ
  の内容によらずstatusを`contractor_transfer_expired_notice`に強制する設計とした。新規
  フィールド`contractor_transfer_expired_notice`(kind/candidate_member_name/body)は
  既存のcontractor_transfer_notice等と同じ設計思想(kindはstatusと冗長だがbody生成分岐
  用)を踏襲した。schema/output.schema.json・validate_test_cases.py・prototypeへの反映
  は次の課題として残した。コード変更は無く、venture全体64件(`python3 prototype/
  test_usage_counter_workshop.py`)・schema検証20件(変更なし)いずれもパスを確認した
  (変更前と同じ結果)。承認不要な設計文書作成のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

- フェーズ40(2026-09-08 06:00 UTC): フェーズ39の残課題だった、contractor-transfer-
  expired-notice-design.mdのschema/output.schema.json・validate_test_cases.py・
  prototypeへの反映を行った。schema側は`status`のenumへ`contractor_transfer_expired_
  notice`の1値、これに対応する`contractor_transfer_expired_notice`(kind/candidate_
  member_name/body)フィールドを追加し、既存のcontractor_transfer_confirmation等と
  同じ設計思想(kindはstatusと冗長だがbody生成分岐用、candidate_member_nameは常に
  非null)を踏襲した。validate_test_cases.pyには期待出力テストケース1件(CTE1)に加え、
  ネガティブテストケース2件(statusが別値なのにフィールドが非nullのまま残る排他性違反
  〈NEG6〉、design.md3節「常に非null」に違反するcandidate_member_name null制約違反
  〈NEG7〉)を追加した(design.md4節が挙げていた1件に、排他性違反の1件を追加した)。
  prototype側は`check_and_expire_pending_contractor_transfer`の呼び出し元配線・
  文脈注入条件として`get_contractor_transfer_expired_notice_context`を新設した。
  design.md1節は`is_contractor_transfer_confirmation_context`と対になる関数名として
  `is_`接頭辞の例を挙げていたが、本関数はbool単体ではなくLLMへ転記するcandidate_
  member_nameを含むPendingContractorTransfer自体を返す必要があるため`get_`接頭辞と
  した(design.md4節に命名差分として記録済み)。テスト3件追加、venture全体70件全件
  (`python3 prototype/test_usage_counter_workshop.py`)・schema検証23件全件
  (`python3 schema/validate_test_cases.py`)パスを確認した。承認不要な設計・実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生
  していないためpending-approval.mdへの追記なし。

- フェーズ41(2026-09-08 07:00 UTC): 「次にやること」4点目だった、契約者以外(譲渡候補
  本人や第三者)が`pending_contractor_transfer`存在中・期限切れ後に何かメッセージを
  送ってきた場合の扱いを検討し、contractor-transfer-non-contractor-message-design.mdと
  して結論を記録した。既存のcontractor-transfer-confirmation-detection-design.md2節の
  条件式(送信者=`contractor_user_id`のときのみ文脈注入)が既に「契約者以外は通常メッセージ
  処理にフォールスルー」という設計になっており、候補者が「はい、お願いします」等と発言
  しても送信者不一致のため`apply_contractor_transfer`が誤って呼ばれることはないと確認
  した。進行中の交代手続きの状態を契約者以外に開示する個別案内も検討したが、契約者以外
  への途中経過の開示は意図しない状況漏洩リスクを伴うためMVPでは見送り、追加のschema
  拡張・prototype変更は行わないことを確定した。コード変更は無く、venture全体70件
  (`python3 prototype/test_usage_counter_workshop.py`)・schema検証23件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な検討・設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。

- フェーズ42(2026-09-08 11:00 UTC): ドキュメント整合性の記載漏れを訂正した。
  subscription-cancellation-flow-design.md(フェーズ23)「未検証の仮説・次の課題」に
  残っていた「schema/output.schema.jsonのstatus enum拡張・validate_test_cases.pyへの
  テストケース追加は未着手」という記載が、実際にはフェーズ24(本ファイル作成の1時間後)で
  既に対応済みだったにもかかわらず訂正されないまま持ち越されていた記載漏れであることを
  発見し、同ファイル内に訂正の追記を行った(`python3 schema/validate_test_cases.py`実行、
  23件全件パスを確認)。本README.mdのステータス欄がフェーズ41止まりで本フェーズの記録が
  漏れていたため、本フェーズ42のエントリとして追記する(記載漏れの発見自体の記載漏れという
  形になっていたための遡及記録)。承認不要なドキュメント整合性修正のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。

- フェーズ43(2026-09-08 13:00 UTC): 「次にやること」で挙げていなかったが、
  prototype/usage_counter_workshop.pyのコードを見直す中で新たに気付いた設計上の未整理点に
  対応した(message-context-selection-design.md新規作成)。これまで(1)member-retention-
  notice-design.md(フェーズ29、猶予期間中の「残すメンバー」連絡検知)、(2)contractor-
  transfer-confirmation-detection-design.md(フェーズ36、契約者譲渡の再確認応答検知)、
  (3)contractor-transfer-expired-notice-design.md(フェーズ39、譲渡申請の期限切れ案内)、
  という3つの「一時状態に応じてLLM呼び出し前のプロンプト文脈を切り替える」設計がそれぞれ
  個別に確定していたが、1つのworkshopに複数の一時状態が同時に存在しうる場合(例:譲渡
  申請中〈pending_contractor_transfer〉かつメンバー縮小の猶予期間中
  〈pending_member_reduction_effective_at〉)に、どちらの文脈を優先して注入すべきかという
  優先順位が一度も明文化されていないことに気付いた。本ファイルで、(a)期限切れ検知
  (`check_and_expire_pending_contractor_transfer`)を最優先(送信者に依らず強制的に案内を
  返す必要があるため)、(b)契約者本人かつ`pending_contractor_transfer`が期限内なら契約者
  譲渡の再確認応答文脈、(c)契約者本人かつ`pending_member_reduction_effective_at`が
  設定済みなら残すメンバー連絡文脈、(d)いずれにも該当しなければ通常の生成リクエスト文脈
  (`process_generation_request`)、という4段階の優先順位を確定した。優先順位の根拠
  (期限切れ通知は受動案内である以上取りこぼすと機会を失う一方、契約者譲渡は工房の統治
  そのものに関わるため縮小猶予の連絡より優先させる、という2点)を明記した。schema側の
  クロスフィールド制約(status enum同士は排他的に設計済みのため優先順位を人為的に決めて
  も既存schemaと矛盾しない)を確認したが、prototype側に上記4段階を1つの関数へ統合する
  実装(`select_message_context`相当)はまだ無く、次の課題として残した。設計文書作成の
  みで、コード変更は無くventure全体70件(`python3 prototype/test_usage_counter_workshop.py`)・
  schema検証23件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ
  結果)を確認した。承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

- フェーズ44(2026-09-08 14:00 UTC): 「次にやること」1点目だった、
  message-context-selection-design.md(フェーズ43)1節の4段階の優先順位を
  prototype/usage_counter_workshop.pyに`select_message_context`として統合実装した。
  (a)は設計通り送信者を問わず`check_and_expire_pending_contractor_transfer`を直接
  呼び出す形にし(契約者限定の`get_contractor_transfer_expired_notice_context`は
  使わない)、(d)のみ内部で既存の`process_generation_request`をそのまま呼び出すことで
  既存関数のシグネチャ・挙動を変更しなかった。design.md3節が明示的に求めていた
  「(a)(b)が同時に真になりうる状態で(a)が優先されることを検証するケース」を含め、
  (a)〜(d)それぞれの分岐・契約者以外へのフォールスルー・workshop未連携時の例外の
  計8件の新規テストケースを追加し、venture全体70件→83件
  (`python3 prototype/test_usage_counter_workshop.py`)・schema検証23件(コード変更の
  みのため変更なし、`python3 schema/validate_test_cases.py`)いずれもパスを確認した。
  他venture(aircon-pasha 9件・course-set-pasha 9件・line-reservation-ai 25件)の
  schema検証、および各prototypeディレクトリの既存テストスイートもあわせて実行し、
  いずれも変更前と同じ結果でパスすることを確認した(本venture以外への影響なし)。
  実際のLINE公式アカウント接続・実LLM検証は引き続きオーナー承認待ちの範囲
  (pending-approval.md参照)。承認不要なプロトタイプコード実装・テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

- フェーズ45(2026-09-08 15:00 UTC): aircon-pasha(フェーズ165)・course-set-pasha
  (フェーズ86)・line-reservation-aiの3ventureが既に整備済みだった「ブロックしたのに
  課金だけ続く」問い合わせ対応FAQ・返信テンプレートが、本ventureにはまだ無いという
  cross-venture parityのギャップに気付き、unfollow-billing-faq.mdとして新規作成した。
  data-retention-policy.md「削除候補化後の最終確認」節が既にunfollow時のLINE送達不能
  ケースに言及していたにもかかわらず、問い合わせ対応の文面自体は未整備だった。LP掲載用
  FAQ文面(予防)・メール問い合わせ対応テンプレート(事後対応)の2点を他venture3件と
  同一方針で用意し、あわせて本venture固有の複数職人プランの契約者権限モデル
  (subscription-cancellation-flow-design.md「複数職人プラン固有の論点」)を踏まえた
  追加考慮事項(共同利用者からの問い合わせ時は契約者本人のみ手続き可能である旨の案内)を
  盛り込んだ。本ventureはStripe Webhook受信・PortalLinkProvider相当の実装がまだ無い
  段階のため、Stripeカスタマーポータルのプレースホルダ・「ブロック中かつ契約継続中」
  契約者の検知バッチ(他venture3件のblocked-but-billing-detection-design.md相当)は
  今後の課題として明記するにとどめた。コード変更は無く、venture全体83件全件
  (`python3 prototype/test_usage_counter_workshop.py`)・schema検証23件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。

- フェーズ46(2026-09-08 17:00 UTC): 本ventureにはこれまでStripe課金関連の
  データモデルが一度も設計されていなかったことに気付き、
  subscription-billing-data-model-design.mdを新規作成した。他3venture
  (aircon-pasha等)は「1事業者=1LINEアカウント=1契約者」構造のため
  `user_profile`に`stripe_customer_id`等を直接持たせるが、本ventureは複数職人プランで
  複数のuser_idが1つの`craftsman_workshop/{workshop_id}`を共同利用し支払い名義人は
  `contractor_user_id`一人に限定される構造(subscription-cancellation-flow-design.md
  「複数職人プラン固有の論点」)であるため、`stripe_customer_id`・
  `subscription_status`・`trial_start_at`・`current_period_end`はworkshop側の
  フィールドとして持たせる設計とした。この配置により、契約者交代
  (contractor-transfer-design.md)発生時もStripe側の顧客・サブスクリプション情報を
  何も変更する必要がなくなり、aircon-pashaフェーズ199・200で発見・横断確認された
  「再連携時にUserProfileを丸ごと上書きし決済関連フィールドが消える」バグと同種の
  問題を構造的に発生させない設計上の利点があることも整理した。`resolve_user_id`の
  解決先が他venture(`stripe_customer_id → user_id`)と異なり
  `stripe_customer_id → workshop_id`になる点も明記した。コード変更は無く、venture全体
  83件全件(`python3 prototype/test_usage_counter_workshop.py`)・schema検証23件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。
- フェーズ47(2026-09-08 19:00 UTC): subscription-billing-data-model-design.md
  (フェーズ46)「未検証・残課題」に残っていたpricing-plan.md「無料トライアル条件(仮)」の
  判定関数設計(他venture`trial-end-condition-a-*-design.md`相当)にtrial-end-condition-
  design.mdとして対応した。他venture(起点=初回生成成功時)をそのまま踏襲せず、
  pricing-plan.mdが期間上限を設けた理由(回数基準だけだと受注が数ヶ月無い場合にトライアル
  無期限化する懸念)に照らし、`trial_start_at`の起点を「workshop作成時」に確定した(初回
  生成成功時を起点にすると期間条件が回数条件と同じ弱点を持ち期間上限の意味が失われるため)。
  月次リセットされる`usage_counter`とは独立な一度切りフラグ`trial_generation_used`を新設し、
  `is_trial_period_over(workshop_id, now, workshop_store)`として「生成1回使用済み」または
  「30日経過」いずれか早い方でトライアル終了と判定する関数をprototype/usage_counter_
  workshop.pyに実装した。pricing-plan.md「無料トライアル条件(仮)」の文言もこの起点確定を
  反映して更新した。トライアル終了後の生成一時停止・通知・`trial_generation_used`書き込み
  処理自体は次の課題として残した。新規テスト4件追加、venture全体83件→87件全件
  (`python3 prototype/test_usage_counter_workshop.py`)・schema検証23件
  (`python3 schema/validate_test_cases.py`)いずれもパスを確認した。承認不要な設計文書
  作成・プロトタイプコード実装のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。

- フェーズ48(2026-09-08 20:00 UTC): trial-end-condition-design.md(フェーズ47)
  「6. 今後の課題」1点目のうち、`trial_generation_used`を生成成功時にTrueへ更新する
  書き込み処理を実装した。`WorkshopStoreProtocol`に`set_trial_generation_used`を追加し、
  `process_generation_request`が`check_and_increment_usage`成功後、未設定であれば1回だけ
  Trueへ更新するようにした(`MemberRemovedError`等でusage加算まで到達しなかった場合は
  更新されないことを新規テストで確認)。同課題のもう一方(`is_trial_period_over`を
  トライアル終了後の生成一時停止に組み込む配線)は意図的に見送った。`WorkshopStoreProtocol`
  にはまだ有償契約状態(`subscription_status`相当)を判定する手段が無く(subscription-
  billing-data-model-design.mdフェーズ46「未検証・残課題」1点目が未着手のため)、この状態で
  `is_trial_period_over`の結果だけを使って生成を止めると、30日経過後に正規に有償契約した
  利用者まで永久に生成できなくなる(トライアル終了判定と有償契約済み判定を混同する)バグを
  自ら作り込むことになるため、有償契約判定手段の実装後にまとめて対応する方針とし
  trial-end-condition-design.md「6. 今後の課題」を更新して明記した。新規テスト3件追加、
  venture全体87件→92件全件(`python3 prototype/test_usage_counter_workshop.py`)・
  schema検証23件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した。
  承認不要なプロトタイプコード実装・テスト追加・設計doc記載更新のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。
- フェーズ49(2026-09-08 21:00 UTC): subscription-billing-data-model-design.md
  (フェーズ46)「4. 未検証・残課題」1点目のうち、`WorkshopStoreProtocol`への
  `get_stripe_customer_id`/`set_stripe_customer_id`/`get_subscription_status`/
  `set_subscription_status`メソッド追加を実装した(`InMemoryWorkshopStore`にも対応する
  実装を追加)。`subscription_status`は未契約(トライアル中)workshopの初期値を
  `"trialing"`とし、design.md1節が列挙した4値("trialing"/"active"/"past_due"/
  "canceled")以外を設定しようとした場合は新設の`InvalidSubscriptionStatusError`を
  送出してデータ不整合を早期検知するようにした。Checkout Session発行フロー・Stripe
  Webhookの署名検証・イベントディスパッチの実装、およびフェーズ48で見送った
  `is_trial_period_over`の生成一時停止への配線は、引き続き次の課題として残す
  (`current_period_end`フィールドの読み書きも未着手)。新規テスト4件追加、venture全体
  92件→101件全件(`python3 prototype/test_usage_counter_workshop.py`)・schema検証
  23件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した。承認不要な
  プロトタイプコード実装・テスト追加・設計doc記載更新のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

- フェーズ50(2026-09-08 22:00 UTC): subscription-billing-data-model-design.md
  (フェーズ46・49)「次にやること」1点目のうち、Checkout Session発行フロー(有料プラン
  開始時の申込側導線)をcheckout-initiation-flow-design.mdとして設計した。course-set-pasha/
  checkout-initiation-flow-design.md(フェーズ98)はLIFFアプリ経由のIDトークン検証を
  採用していたが、本ventureはsubscription-cancellation-flow-design.md(フェーズ23)が
  既に確立していた「LINEトーク内の意図検知」方式を有料プラン開始導線にも踏襲することで、
  LINE Platform Webhook受信時点で検証済みの`event.source.userId`をそのまま使え、LIFF
  アプリの新規登録(オーナー承認待ち事項)自体を不要にできる設計とした。契約者
  (`contractor_user_id`)本人のみが開始できる権限チェック、既存`stripe_customer_id`の
  再利用、フェーズ49実装済みの`get_subscription_status`による重複契約防止も設計に含めた。
  Checkout Session作成APIへ渡すパラメータ組み立てを純粋関数として
  `prototype/checkout_session.py`の`build_checkout_session_params(workshop_id, plan_id,
  existing_stripe_customer_id=None)`に実装し(plan_id→Stripe Price ID対応表・
  success_url/cancel_urlは実Stripe接続前の仮プレースホルダ)、新規テスト14件
  (`test_checkout_session.py`)を追加した。Stripe Webhook受信・署名検証・イベント
  ディスパッチ自体、およびフェーズ48で見送った`is_trial_period_over`の生成一時停止配線は
  引き続き次の課題として残す。venture全体101件(usage_counter_workshop)+14件
  (checkout_session)=115件全件・schema検証23件いずれもパスを確認した。承認不要な設計
  文書作成・プロトタイプコード実装・テスト追加のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

- フェーズ51(2026-09-08 23:00 UTC): checkout-initiation-flow-design.md(フェーズ50)の
  残課題だった、Stripe Webhook(`checkout.session.completed`)の受信・署名検証・
  イベントディスパッチをstripe-webhook-checkout-completed-design.mdとして設計した。
  `verify_stripe_signature()`はcourse-set-pashaフェーズ93・aircon-pashaフェーズ125と
  同一アルゴリズム(HMAC-SHA256・タイムスタンプ許容誤差300秒)をそのまま踏襲し、
  `handle_checkout_session_completed()`はcheckout-initiation-flow-design.mdが
  `client_reference_id`にworkshop_idを直接設定する設計のため、course-set-pashaの
  連携コード方式ではなくaircon-pashaの直接方式と同じ扱いにできることを整理した。
  フェーズ49実装済みの`set_stripe_customer_id`(未設定時のみ書き込み)・
  `set_subscription_status(workshop_id, "active")`を実際に配線し、`receive_stripe_
  webhook()`エントリポイントとして`prototype/stripe_webhook.py`に実装した(未対応
  イベント種別は200で無視、Stripe側の無限リトライを回避)。新規テスト31件
  (`test_stripe_webhook.py`)を追加、venture全体101件(usage_counter_workshop)+
  14件(checkout_session)+31件(stripe_webhook)=146件全件・schema検証23件いずれも
  パスを確認した。`customer.subscription.deleted`・決済失敗ダニング等の他イベント
  種別対応、および本フェーズ完了により着手可能になった`is_trial_period_over`の
  生成一時停止配線は引き続き次の課題として残す。承認不要な設計文書作成・プロトタイプ
  コード実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。

- フェーズ52(2026-09-09 00:00 UTC): stripe-webhook-checkout-completed-design.md
  (フェーズ51)の残課題だった、フェーズ48で見送った`is_trial_period_over`の
  トライアル終了時生成一時停止への配線を実装した(trial-end-condition-design.md更新)。
  `process_generation_request`(`prototype/usage_counter_workshop.py`)に、
  `ensure_member_is_active`成功後・`check_and_increment_usage`実行前の段階で
  `is_trial_period_over(...)`が真かつ`get_subscription_status(workshop_id) != "active"`
  の場合に新設の`TrialPeriodOverError`を送出する判定を追加した(呼び出し側は
  `TRIAL_PERIOD_OVER_NOTICE`の文言に変換して返す想定、`WorkshopNotLinkedError`・
  `MemberRemovedError`と同じ扱い)。`"past_due"`(決済失敗)もこの時点では`"active"`
  ではない値として一律ブロック対象とし、ダニング固有の猶予期間つき扱いは
  `invoice.payment_failed`イベント対応(次の課題2点目)に委ねると明記した。ブロック時は
  `check_and_increment_usage`・`trial_generation_used`の更新いずれにも到達しないため、
  月間カウントもトライアル消費フラグも変化しないことを新規テストで確認した。新規テスト
  5件追加、venture全体101件→106件全件(`python3 prototype/test_usage_counter_workshop.py`)・
  schema検証23件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した。
  承認不要なプロトタイプコード実装・テスト追加・設計doc記載更新のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。

- フェーズ53(2026-09-09 01:00 UTC): stripe-webhook-checkout-completed-design.md
  (フェーズ51)「未検証・残課題」に残っていた`customer.subscription.deleted`
  (解約確定)へのイベント種別対応を、course-set-pasha/aircon-pashaの既存設計を横展開する
  形でsubscription-canceled-webhook-design.mdとして設計・実装した(`invoice.payment_
  failed`/`invoice.payment_succeeded`のダニング対応は本フェーズの対象外)。
  `client_reference_id`を持たないこのイベント種別のためにworkshop_idを`customer`
  (Stripe顧客ID)から逆引きする必要があり、`WorkshopStoreProtocol`に
  `get_workshop_id_by_stripe_customer_id()`を新設、`InMemoryWorkshopStore`が
  `set_stripe_customer_id()`実行時に逆引き用辞書も同時更新するようにした。
  `handle_customer_subscription_deleted(data_object, workshop_store)`を
  `prototype/stripe_webhook.py`に実装し、`receive_stripe_webhook()`が
  `checkout.session.completed`と並べてディスパッチできるよう配線した(customer欠落は
  400、逆引き失敗〈unresolved〉はStripe側の再送を避けるため200のまま無視、成功時は
  `subscription_status`を`"canceled"`へ更新)。新規テスト16件
  (usage_counter_workshop 3件・stripe_webhook 13件)追加、venture全体146件→167件全件
  (`python3 -m unittest`相当の各`test_*.py`個別実行)・schema検証23件いずれもパスを
  確認した。承認不要な設計文書作成・プロトタイプコード実装・テスト追加のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

## 次にやること(候補)

(2026-09-11 07:00 UTC、フェーズ82で更新。blocked-but-billing系はフェーズ80・81で
候補検知〜オーナー通知設計まで一通り完了したため、残る項目を整理し直した。)

- (解消済み 2026-09-11 05:00 UTC・フェーズ80: unfollow-billing-faq.md(フェーズ45)
  「今後の課題」だった「ブロック中かつ契約継続中」契約者の検知バッチは
  blocked-but-billing-detection-design.mdとして設計・実装した)
- (解消済み 2026-09-11 06:00 UTC・フェーズ81: 上記の候補一覧を実際にオーナーへ届ける
  通知手段は、本venture一貫のプレーンテキスト送信へ翻案しblocked-but-billing-owner-
  notification-design.mdとして設計・実装した。残るのは実Firestoreフィールド追加・実際の
  Cloud Scheduler作成・実LINE API接続のみで、いずれもオーナー承認待ちの範囲〈下記〉)
- trial-end-condition-design.md(フェーズ76の発見)の残課題: 「生涯最初の1回のみ
  無料」というトライアル条件により、limit-approaching-notification-design.mdの
  is_trial=True分岐(残り1回/上限超過通知)が実際のオンボーディング経路では
  到達不能となっている。コード自体の削除・トライアル条件の再設計は
  pricing-plan.mdに関わる製品判断のため、引き続きオーナー判断待ち。
- 想定顧客ヒアリング(ライディングショップ池上・エクウスワールド)の実施は
  2026-09-11 04:00 UTC付でpending-approval.mdに新規記録済み。オーナー承認待ち。
  承認後は本エージェントに電話発信・LINE送信機能が無いため、電話・フォーム送信の
  実連絡はオーナー自身が行うか、Gmail連携接続後の送信直前確認を経てのみ行う。
- ジャパンギャロップスインポーターの正式化・除外の最終判断は、上記ヒアリングが
  承認・実施された際に併せて確認する(公開情報のみでの追加探索は費用対効果が
  低いため見送り済み)。
- `receive_stripe_webhook()`実HTTPエントリポイントでの`push_client`配線・
  実LINE公式アカウント接続・実LLM API検証はいずれもオーナー承認待ち
  (pending-approval.md参照、外部サービスの新規接続・アカウント作成を伴うため)。

- フェーズ54(2026-09-09 02:00 UTC): subscription-canceled-webhook-design.md
  (フェーズ53)「4. 未検証・残課題」に残っていた、`customer.subscription.deleted`
  受信時の契約者向け解約完了案内(LINEトーク送信)をsubscription-cancellation-
  notification-design.mdとして設計・実装した。着手にあたり、
  subscription-cancellation-flow-design.md(フェーズ23)2節が草案していた案内文言
  「それまでは引き続きご利用いただけます」が、`customer.subscription.deleted`が
  契約完全終了後に届くイベントであるという事実と矛盾していることを発見し
  (course-set-pashaフェーズ155が発見したのと同種の誤り)、course-set-pasha/
  aircon-pashaが確定した「契約終了のご案内」パターンに合わせて文言を訂正した
  (同ファイルにも訂正を反映)。本venture固有の契約構造(`craftsman_workshop/
  {workshop_id}`単位、支払い名義人は`contractor_user_id`一人)を踏まえ、
  course-set-pashaの`handle_subscription_cancelled(user_id, push_client)`をそのまま
  踏襲せず`handle_subscription_cancelled(workshop_id, workshop_store, push_client)`
  とし、関数内部で`get_contractor_user_id()`により送信先を契約者本人に限定する設計とした
  (共同利用者には送らない)。新規モジュールprototype/subscription_cancellation_
  notification.pyを作成し、`handle_customer_subscription_deleted()`・
  `receive_stripe_webhook()`双方に`push_client`引数(省略時None、後方互換)を追加して
  配線した。状態更新(`set_subscription_status`)は通知の送信成否と独立して常に行う
  設計とした(course-set-pashaフェーズ155と同じ判断)。新規テスト13件
  (test_subscription_cancellation_notification.py 9件・test_stripe_webhook.py
  追加分4件)、venture全体167件→184件全件・schema検証23件いずれもパスを確認した。
  `customer.subscription.updated`のcancel_at_period_end前後比較(解約予約受理・取消)
  対応は本venture未着手のため次の課題として残した。承認不要な設計文書作成・記載訂正・
  プロトタイプコード実装・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 02:00 UTC(フェーズ54: `customer.subscription.deleted`受信時の
契約者向け解約完了案内をsubscription-cancellation-notification-design.mdとして設計・
実装、あわせてsubscription-cancellation-flow-design.md 2節の案内文言の事実矛盾を訂正。
`customer.subscription.updated`のcancel_at_period_end対応・`invoice.payment_failed`/
`invoice.payment_succeeded`のダニング対応は次の課題として残る)

- フェーズ55(2026-09-09 03:00 UTC): フェーズ54「5. 残課題」に残っていた
  `customer.subscription.updated`のcancel_at_period_end前後比較による「解約予約受理・
  解約取り消し」案内を、subscription-cancellation-scheduled-notification-design.mdとして
  設計・実装した。course-set-pashaフェーズ156の設計(`classify_cancel_at_period_end_
  change()`・`render_subscription_cancellation_scheduled_message()`・
  `render_subscription_cancellation_rescheduled_message()`・`handle_subscription_
  cancellation_update()`)を本venture固有のworkshop単位契約構造へ翻案し、通知先を
  契約者本人(`contractor_user_id`)に限定した。本venture側にはPortalLinkProvider相当の
  抽象化がまだ無いため、course-set-pasha版と異なり案内メッセージへのURL差し込みは行わない
  簡略化を採用し、design.mdに理由を明記した。`stripe_webhook.py`に
  `handle_customer_subscription_updated()`を新規追加し、`receive_stripe_webhook()`が
  受理するイベント種別に`customer.subscription.updated`を加えて配線した(本イベントは
  `set_subscription_status`等の状態変更を一切伴わない)。新規テスト37件
  (test_subscription_cancellation_notification.py 19件・test_stripe_webhook.py
  追加分18件)、venture全体184件→221件全件・schema検証23件いずれもパスを確認した。
  承認不要な設計文書作成・プロトタイプコード実装・テスト追加のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。

最終更新: 2026-09-09 03:00 UTC(フェーズ55: `customer.subscription.updated`の
cancel_at_period_end前後比較による解約予約受理・解約取り消し通知を
subscription-cancellation-scheduled-notification-design.mdとして設計・実装。
`invoice.payment_failed`/`invoice.payment_succeeded`のダニング対応、実際の解約取り消し
メッセージ受信時の処理(LINEトーク内での取り消し意図検知)は次の課題として残る)

- フェーズ56(2026-09-09 05:00 UTC): フェーズ55「残課題」に残っていた
  `invoice.payment_failed`/`invoice.payment_succeeded`のダニング対応を、
  payment-failure-dunning-design.md(新規)として設計・実装した。course-set-pasha・
  aircon-pasha・line-reservation-aiのpayment-failure-dunning-design.mdを本venture固有の
  前提(workshop単位契約・契約者1名限定・PortalLinkProvider相当の抽象化が未実装)へ
  翻案する過程で、usage_counter_workshop.mdフェーズ52が意図的に見送っていた既知の制約
  (`subscription_status="past_due"`になった瞬間に猶予期間なく生成が即座に止まっていた)を
  発見し、本フェーズで解消した。`WorkshopStoreProtocol`へ`get_payment_failure_detected_at`/
  `set_payment_failure_detected_at`/`clear_payment_failure_detected_at`を追加し、
  `is_payment_suspended()`(検知時刻から7日間の猶予、is_trial_period_overと同じ都度算出
  方式)を新設したうえで、`process_generation_request()`の`"past_due"`判定を
  `is_trial_period_over`分岐から独立した専用分岐に切り出した。新規モジュール
  `prototype/payment_failure_notification.py`(`render_payment_failure_detected_message()`・
  `classify_payment_recovery()`・`handle_payment_failure_detected()`・
  `handle_payment_succeeded()`)を作成し、`stripe_webhook.py`に
  `handle_invoice_payment_failed()`・`handle_invoice_payment_succeeded()`を追加、
  `receive_stripe_webhook()`が受理するイベント種別に`invoice.payment_failed`/
  `invoice.payment_succeeded`を加えて配線した。本venture固有の簡略化として、(1)
  PortalLinkProvider相当が未実装のため通知本文へURLを差し込まない(design 1節)、
  (2)3日前リマインド送信インフラが本フェーズの対象外のため、決済成功時の分類を他
  venture3件の3〜4分岐ではなく2分岐(制限モードからの復旧/猶予期間中の解消〈通知なし・
  状態リセットのみ〉)に簡略化した(design 4節)、という2点を明記した。新規テスト62件
  (test_usage_counter_workshop.py 3件差し替え〈旧`past_due`即時ブロックのテストは
  猶予期間ありの正しい挙動へ更新〉、test_payment_failure_notification.py新規22件、
  test_stripe_webhook.py新規17件)、venture全体221件→283件全件・schema検証23件いずれも
  パスを確認した。承認不要な設計文書作成・記載訂正・プロトタイプコード実装・テスト
  追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 05:00 UTC(フェーズ56: `invoice.payment_failed`/
`invoice.payment_succeeded`のダニング対応をpayment-failure-dunning-design.mdとして
設計・実装。あわせてフェーズ52が意図的に見送っていた「`past_due`即時ブロック(猶予期間
なし)」という既知の制約を解消した。3日前リマインド送信・運営者向け通知は、本venture側の
定期実行基盤(Cloud Scheduler等)の設計自体がまだ無いため次の課題として残る)

- フェーズ57(2026-09-09 06:00 UTC): checkout-initiation-flow-design.md(フェーズ50)
  「残課題」に残っていた「意図検知(「有料プランを始めたい」等)のllm-system-prompt-
  draft.mdへの厳守事項追加(解約意図検知の厳守事項7aと対になる新規項目)」に対応し、
  厳守事項7b(有料プラン開始意図検知)を新設した。7aの(iv)「解約完了・ポータルリンクを
  含む文言は自己判断で返さない」と同じ設計思想を踏襲し、7bも「開始手続きの案内(Checkout
  SessionのURL等)を自己判断で返さない」構成とした。理由は、実際のURL発行は
  checkout-initiation-flow-design.md 3節の`handle_checkout_intent`(契約者本人確認・
  重複契約確認を経る)が担う前提であり、LLM側が意図判定の段階でURLまで生成すると契約者
  以外や既契約中のケースでも誤って開始案内を返しかねないためである。対応するschema拡張
  (status enumへのcheckout_intent/pricing_inquiry相当の追加)は、
  checkout-initiation-flow-design.md自体が実LINE Messaging API・実Stripe API接続を
  オーナー承認待ちとして見送っている段階であるため、7aのときのような即時追随の必要性は
  無いと判断し次の課題として残した。プロンプト文面の設計のみでコード変更は無く、
  venture全体283件(test_checkout_session.py 14件・test_payment_failure_
  notification.py 22件・test_stripe_webhook.py 107件・test_subscription_
  cancellation_notification.py 28件・test_usage_counter_workshop.py 112件)・
  schema検証23件いずれも変更前と同じ結果でパスすることを確認した。承認不要な設計文書
  作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 06:00 UTC(フェーズ57: 厳守事項7b〈有料プラン開始意図検知〉を
llm-system-prompt-draft.mdに新設。対応するschema拡張は実API接続オーナー承認待ちのため
次の課題として残る)

- フェーズ58(2026-09-09 07:00 UTC): フェーズ57で次の課題としていた厳守事項7b
  (有料プラン開始意図検知)対応のschema拡張を行った。`status` enumへ
  `checkout_intent`/`pricing_inquiry`/`checkout_intent_unclear`の3値、非nullフィールド
  `checkout_notice`を新設し、`includes_checkout_url`は`kind`によらず常にfalse(実際の
  Checkout Session URL発行はcheckout-initiation-flow-design.md 3節の
  `handle_checkout_intent`に委ね、LLM側の自己判断では返さない設計)であることを
  `validate_test_cases.py`側のクロスフィールド検証で担保した。新規期待出力テスト
  ケース3件(有料プラン開始意図/料金問い合わせ/意図不明瞭それぞれ)、
  `includes_checkout_url`不一致を検出するネガティブテストケース1件を追加し、schema検証
  23件→27件全件・venture全体283件いずれもパスを確認した。承認不要な設計文書更新・
  schema/テストコード変更のみで、外部サービスへの公開・アカウント作成・支払い等は
  今回発生していないためpending-approval.mdへの追記なし。
  (本エントリは2026-09-09 08:00 UTC・フェーズ59作業時に、README.mdへの記録が漏れて
  いたことを発見し遡及記録したもの。実際の作業自体はフェーズ58〈07:00 UTCコミット〉で
  完了済み。)

最終更新: 2026-09-09 07:00 UTC(フェーズ58: 厳守事項7b対応のschema拡張。
`status` enumへcheckout_intent/pricing_inquiry/checkout_intent_unclearの3値追加、
includes_checkout_urlが常にfalseであることをテストで担保)

- フェーズ59(2026-09-09 08:00 UTC): checkout-initiation-flow-design.md(フェーズ50)
  「残課題」節を確認したところ、(1)Stripe Webhook(`checkout.session.completed`)受信・
  署名検証・実装が未着手と記載されていたが実際にはフェーズ51で対応済み、(2)
  `is_trial_period_over`の生成一時停止への配線が未着手と記載されていたが実際には
  フェーズ52で対応済み、という2件の記載漏れ(いずれも作成当時〈フェーズ50〉時点では
  正しかったが、後続フェーズでの対応後に訂正されないまま残っていたもの)を発見し、
  該当箇所にコード確認結果とあわせて訂正を追記した。残っていた真の未着手項目
  「トライアル終了通知メッセージ自体は本venture未設計」に対応し、
  trial-end-notification-design.mdを新規作成した。aircon-pasha/trial-end-notification-
  design.md(フェーズ129)の構成(トリガー条件→通知メッセージ→終了後の挙動→実装への
  影響メモ→今後の課題)を踏襲しつつ、本venture固有の無料トライアル条件(「生涯最初の
  生成1回まで無料」という一度切りフラグ+「workshop作成から30日」の二重条件、
  trial-end-condition-design.mdフェーズ47で確定)に合わせ、(A)生涯最初の生成完了時
  (返信に便乗)・(B)30日経過時(日次スケジューラ、本venture未着手のため次の課題)の
  2経路と二重送信防止方針を設計した。通知文言にはcontent-generation-time-estimate.md
  (フェーズ18)の1回20分試算を用いた「浮いた事務作業時間の目安」を含めた。実コード
  実装・(B)経路用の日次スケジューラ本体・通知メッセージからの直接ボタン起動配線は
  いずれも次の課題として残した。コード変更は無く、venture全体283件
  (`python3 prototype/test_usage_counter_workshop.py`)・schema検証27件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な設計文書作成・記載漏れ訂正のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 08:00 UTC(フェーズ59: checkout-initiation-flow-design.mdの記載漏れ
2件〈Stripe Webhook実装・トライアル終了時生成一時停止配線、いずれも既に対応済みだった
のに残課題のまま放置されていた〉を訂正。残っていた真の未着手項目だったトライアル終了
通知メッセージをtrial-end-notification-design.mdとして新規設計。実コード実装・日次
スケジューラ本体は次の課題として残る)

- フェーズ60(2026-09-09 09:00 UTC): trial-end-notification-design.md(フェーズ59)
  「5. 実装への影響メモ」に残っていた(A)生涯最初の生成完了経路の通知要否判定を
  `prototype/usage_counter_workshop.py`に実装した。`WorkshopStoreProtocol`へ
  `get_trial_end_notified_at`/`set_trial_end_notified_at`を追加(命名は既存の
  `get_payment_failure_detected_at`と同スタイル)し、`process_generation_request()`で
  `trial_generation_used`が今回の呼び出しで初めてFalse→Trueになった、かつ
  `trial_end_notified_at`未設定の場合に限り`GenerationRequestResult.
  trial_end_notification_due`をTrueにして返しつつ`trial_end_notified_at`を書き込む
  (二重送信防止、design.md 2節)処理を追加した。2回目以降の生成では再判定しないこと、
  (B)経路相当で既に通知済みの場合は(A)経路条件を満たしても再通知しないことをテストで
  確認した。新規テスト3件追加、venture全体283件→291件全件
  (`test_checkout_session.py`14件・`test_payment_failure_notification.py`22件・
  `test_stripe_webhook.py`107件・`test_subscription_cancellation_notification.py`28件・
  `test_usage_counter_workshop.py`120件)・schema検証27件いずれもパスを確認した。
  (A)経路の実LINEプッシュ送信配線・(B)経路の日次スケジューラ本体・3節の通知メッセージ
  からの直接ボタン起動配線はいずれも次の課題として残る。承認不要な設計文書更新・
  プロトタイプコード実装・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 09:00 UTC(フェーズ60: トライアル終了通知(A)経路〈生涯最初の生成
完了〉の通知要否判定を実装。`trial_end_notified_at`による二重送信防止フラグを追加し、
`process_generation_request`が`trial_end_notification_due`を返すようにした。実LINE
プッシュ送信配線・(B)経路の日次スケジューラ本体は次の課題として残る)

- フェーズ61(2026-09-09 10:00 UTC): trial-end-notification-design.md(フェーズ59)6節に
  残っていた課題のうち、3節の通知メッセージ「▼ 有料プランへ進む」ボタンのpostback_data
  形式を設計・実装した。aircon-pashaのtrial-end-condition-a-cta-design.md(フェーズ137)が
  確立した`"action=start_checkout"`(プラン未指定時はDEFAULT_CHECKOUT_PLAN=standardを既定)/
  `"action=start_checkout&plan=<plan_id>"`形式をそのまま踏襲し、`prototype/checkout_session.py`に
  `build_start_checkout_postback_data(plan_id)`・`parse_start_checkout_postback_data(data)`を
  実装した(design.md 3.1節)。未知のplan_idは`build_checkout_session_params()`と同じ安全側
  方針でValueError(build)・None(parse)とした。新規テスト9件追加、venture全体291件→300件全件
  (`test_checkout_session.py`14件→23件・他4ファイルは変更なし)・schema検証27件いずれも
  パスを確認した。実際にLINE返信・プッシュメッセージへボタンを添付して送る配線
  (aircon-pashaの`ReplyClient.reply()`quick_reply引数・`process_postback_event()`相当)は、
  本venture自体にLINE Webhook層(`cloud_function_webhook.py`相当)がまだ存在しないため
  引き続き次の課題として残す。承認不要な設計文書更新・プロトタイプコード実装・テスト追加
  のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

最終更新: 2026-09-09 10:00 UTC(フェーズ61: トライアル終了通知の「▼ 有料プランへ進む」
ボタンのpostback_data形式をaircon-pashaフェーズ137と同じ形式で確定し、組み立て・解釈用の
純粋関数2つを実装。新規テスト9件追加、venture全体300件・schema検証27件いずれもパス。
実LINE返信への添付配線は本venture未着手のWebhook層を要するため次の課題として残る)

- フェーズ62(2026-09-09 12:00 UTC): trial-end-notification-design.md(フェーズ59)6節に
  繰り返し残っていた「本venture自体にLINE Webhook層(`cloud_function_webhook.py`相当)が
  まだ存在しない」というギャップに対応する最初の一歩として、`prototype/cloud_function_
  webhook.py`を新規作成した。aircon-pashaのwebhook-http-entry-point-design.md(フェーズ115)・
  trial-end-condition-a-cta-design.md(フェーズ137)と同じ構成要素のうち、(1)`verify_line_
  signature()`(HMAC-SHA256署名検証、line-reservation-ai/course-set-pasha/aircon-pashaと同じ
  実装)、(2)`QuickReplyButton`/`ReplyClient`(Protocol)/`InMemoryReplyClient`(返信へ
  postbackボタンを添付するための抽象化)、(3)`format_trial_end_notification_message()`
  (trial-end-notification-design.md 3節の通知文言。経路(A)生成1回完了時は「浮いた事務作業
  時間の目安」を含め、経路(B)相当の生成0回時は当該行を省略する分岐を実装)の3点のみを
  今回のスコープとした。schema/output.schema.jsonの17通りのstatus分岐をテキスト返信へ
  変換する`process_memo_event()`本体・`receive_webhook()`(HTTPエントリポイント)・
  `dispatch_webhook_events()`は本venture側にまだ存在しないため対象外とし、次の課題として
  残す。新規テスト12件追加、venture全体300件→320件全件(`test_checkout_session.py`23件・
  `test_cloud_function_webhook.py`12件〈新設〉・`test_payment_failure_notification.py`22件・
  `test_stripe_webhook.py`107件・`test_subscription_cancellation_notification.py`28件・
  `test_usage_counter_workshop.py`120件)・schema検証27件いずれもパスを確認した。承認不要な
  プロトタイプコード実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 12:00 UTC(フェーズ62: LINE Webhook層の基盤部品(署名検証・quick_reply
添付用ReplyClient抽象化・トライアル終了通知文言の組み立て)を`prototype/cloud_function_
webhook.py`として新規実装。新規テスト12件追加、venture全体320件・schema検証27件いずれも
パス。process_memo_event()本体・HTTPエントリポイント・dispatch層は次の課題として残る)

- フェーズ63(2026-09-09 13:00 UTC): フェーズ62で次の課題として残した3項目のうち、
  process_memo_event()本体(LLM出力の17通りのstatus分岐をテキスト返信へ変換する処理)に
  着手した。aircon-pasha/prototype/cloud_function_webhook.pyのprocess_memo_event()と
  同じ骨格(LLM呼び出し即時1回リトライ→schema/validate_test_cases.pyのvalidate_against_
  schema()・validate_cross_field_rules()で検証→エラーがあれば同一入力で1回だけ再生成→
  それでも検証エラーが残る場合は定型フォールバック文言)を踏襲し、`format_reply_text()`が
  schema/output.schema.jsonの全17通りのstatus値(generated/out_of_scope/insufficient_input/
  cancellation_intent/downgrade_intent/cancellation_unclear/member_retention_selection/
  member_retention_unclear/contractor_transfer_selection/contractor_transfer_unclear/
  contractor_transfer_confirmed/contractor_transfer_cancelled/contractor_transfer_
  reconfirm_unclear/contractor_transfer_expired_notice/checkout_intent/pricing_inquiry/
  checkout_intent_unclear)を返信文へ振り分ける。cancellation_intent/downgrade_intent/
  cancellation_unclearについては、aircon-pashaと同じ`PortalLinkProvider`Protocol・
  `render_subscription_procedure_notice()`(StripeカスタマーポータルURLプレースホルダの
  置換、未接続時は安全側フォールバック文言)も新規実装した。

  本venture側にはaircon-pasha/course-set-pashaが持つusage_counter・profile_store
  (トライアル生成回数カウント・生成一時停止・決済失敗制限モード・初回生成セルフチェック
  案内)に相当するストア・スケジューラがまだ実装されていないため、それらの配線は今回
  スコープ外とし引き続き次の課題として残した(receive_webhook()〈HTTPエントリポイント〉・
  dispatch_webhook_events()・follow/unfollowイベント処理も同様に未着手のまま)。

  新規テスト12件追加(非テキストメッセージの無視、generated時の3出力見出し、out_of_scope/
  insufficient_inputのメッセージそのまま転記、cancellation_intentのポータルURL置換〈provider
  接続時・未接続時双方〉、cancellation_unclearのプレースホルダ無し文面、checkout_intent・
  contractor_transfer_expired_noticeの単純転記、検証エラー1回リトライ成功、2回とも失敗時の
  フォールバック、LLM API呼び出し失敗時のフォールバック)。venture全体320件→346件全件
  (`python3 test_*.py`を各ファイルで直接実行、`python3 -m unittest discover`ではなく
  この形式が実際の実行方法である点は本フェーズで確認した。README過去記載の「unittest
  discover」表記は実態と異なるため今後の記載では留意する)・schema検証27件いずれもパスを
  確認した。承認不要なプロトタイプコード実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 13:00 UTC(フェーズ63: process_memo_event()本体を実装し、schema/
output.schema.jsonの17通りのstatus分岐すべてを返信文へ変換できるようにした。
cancellation_intent系のStripeカスタマーポータルURL置換〈PortalLinkProvider〉も実装。
新規テスト12件追加、venture全体346件・schema検証27件いずれもパス。usage_counter・
profile_store連携〈トライアル/生成一時停止/決済失敗制限モード〉・HTTPエントリポイント・
dispatch層は次の課題として残る)

- フェーズ64(2026-09-09 14:00 UTC): フェーズ63で次の課題として残した項目のうち、
  usage_counter・profile_store連携(トライアル生成回数カウント・生成一時停止・決済失敗
  制限モード)に着手した。本venture固有の`usage_counter_workshop.py`が既に持つ統合
  エントリポイント`process_generation_request()`(workshop単位、フェーズ30〜60で実装・
  テスト済み)を`process_memo_event()`からLLM呼び出し前に呼び出すよう配線した。
  `user_profile_store`・`workshop_store`・`usage_counter_store`の3引数を新設し
  (いずれも省略可、未接続時は従来通りストア連携なしで動作する後方互換設計)、
  `TrialPeriodOverError`・`PaymentSuspendedError`送出時はLLM呼び出しを行わずそれぞれ
  `TRIAL_PERIOD_OVER_NOTICE`(本フェーズ新規の文言)・`PAYMENT_SUSPENDED_NOTICE`
  (payment-failure-dunning-design.md 4節「制限モード移行時(段階3)」の文言をそのまま
  `prototype/payment_failure_notification.py`に実装)を返す。いずれもtrial-end-condition-
  design.md(フェーズ52)・payment-failure-dunning-design.md(フェーズ56)が呼び出し側の
  変換先として既に名指ししていた定数名をそのまま採用した。`process_generation_request()`が
  返す`trial_end_notification_due=True`(経路(A)、生涯最初の生成成功)の場合は、
  最終的な返信本文の末尾に`format_trial_end_notification_message(1)`(フェーズ62実装済み)
  を付記し`TRIAL_END_QUICK_REPLY`を添付する(aircon-pashaフェーズ137相当)。
  `WorkshopNotLinkedError`・`MemberRemovedError`は、本venture側にまだdispatch層(連携状態に
  応じたルーティング振り分け、aircon-pashaのdispatch_webhook_events()相当)が存在せず
  「process_memo_eventへ到達するのは常に連携済みuser_idのみ」という前提が確立していない
  ため、あえて捕捉せず伝播させる設計とし、次の課題として明記した。また、
  `process_generation_request()`のLLM呼び出し前実行という設計上、`trial_end_notified_at`が
  ブロック判定・カウント成功の時点で書き込まれるため、その後LLM呼び出し自体が失敗する・
  検証エラーが解消しない場合に通知が「送信済み扱いのまま実際には届かない」既知の制約が
  あることをdocstringに明記した(発生頻度は低いと見込むが未解消)。新規テスト7件追加
  (トライアル終了ブロック・active時の継続生成・決済制限モードブロック・猶予期間内の
  継続生成・初回成功時の通知便乗・2回目以降の非重複・ストア未接続時の後方互換動作)、
  venture全体346件→371件全件(`test_checkout_session.py`23件・`test_cloud_function_
  webhook.py`46件→71件・`test_payment_failure_notification.py`22件・
  `test_stripe_webhook.py`107件・`test_subscription_cancellation_notification.py`28件・
  `test_usage_counter_workshop.py`120件)・schema検証27件いずれもパスを確認した。
  `receive_webhook()`(HTTPエントリポイント)・`dispatch_webhook_events()`・初回生成
  セルフチェック案内(aircon-pasha相当)はいずれも本venture未着手のため引き続き次の課題
  として残る。承認不要なプロトタイプコード実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 14:00 UTC(フェーズ64: process_generation_request()をprocess_memo_
event()のLLM呼び出し前に配線し、トライアル終了・決済失敗制限モード時のブロック応答
(TRIAL_PERIOD_OVER_NOTICE/PAYMENT_SUSPENDED_NOTICE)と、生涯最初の生成成功時のトライアル
終了通知便乗を実装した。新規テスト7件追加、venture全体371件・schema検証27件いずれも
パス。receive_webhook()・dispatch_webhook_events()・初回生成セルフチェック案内は次の課題
として残る)

- フェーズ65(2026-09-09 14:01 UTC): フェーズ64で次の課題として残した3項目のうち、
  dispatch_webhook_events()とreceive_webhook()(HTTPエントリポイント)を実装した
  (prototype/cloud_function_webhook.py)。aircon-pashaのwebhook-http-entry-point-design.md
  (フェーズ115)・dispatch_webhook_events()(フェーズ111〜114)と同じ構成を踏襲するが、
  本ventureはfollow/unfollow/postbackイベントの処理関数(process_follow_event()等)が
  まだ存在しないため、本フェーズはmessageイベントのprocess_memo_event()への振り分けのみを
  スコープとし、それ以外の種別(follow/unfollow/postback等)は全て`ignored_types`に記録して
  素通りする設計とした(次の課題として明記)。`dispatch_webhook_events()`は`llm_call`・
  `reply_client`のいずれかが未接続(None)の場合は該当イベントを一切処理しない安全側
  フォールバックを持ち、`user_profile_store`等の3つはprocess_memo_event()自体が省略可能な
  設計(フェーズ64)のため未接続でもmessageイベント処理自体は行う。`receive_webhook()`は
  aircon-pasha/course-set-pashaと同じ4段階(署名検証→JSON parse→"events"キー形式検証→
  dispatch_webhook_events()への委譲)の薄いエントリポイントとし、`get_runtime_dependencies()`
  (現時点では空の辞書、実LINE公式アカウント開設・実GCPプロジェクト作成はオーナー承認待ち)・
  `main()`(Cloud FunctionsのHTTPエントリポイント、`functions_framework`想定)もあわせて
  実装した。テスト作成時、テストヘルパー`_make_event()`に実際のLINE webhookイベントが持つ
  `"type": "message"`キーが欠落していたことが判明し(process_memo_event()単体テストでは
  event["type"]を参照しないため問題化していなかった潜在的な不整合)、本フェーズであわせて
  修正した。新規テスト11件追加、venture全体371件→393件全件(`python3 test_*.py`を各ファイル
  で直接実行)・schema検証27件いずれもパスを確認した。実LINE Messaging API接続・実LINE公式
  アカウント開設・実GCPプロジェクト作成はいずれもオーナー承認待ち(pending-approval.md参照)
  のため未接続のまま。follow/unfollow/postbackイベントの処理関数自体、初回生成セルフチェック
  案内(aircon-pasha相当)は本venture未着手のため引き続き次の課題として残る。承認不要な
  プロトタイプコード実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 14:01 UTC(フェーズ65: dispatch_webhook_events()・receive_webhook()
〈HTTPエントリポイント〉・get_runtime_dependencies()・main()を実装し、messageイベントを
process_memo_event()へ振り分けられるようにした(follow/unfollow/postbackは次の課題として
ignored_types記録のみ)。新規テスト11件追加、venture全体393件・schema検証27件いずれも
パス。follow/unfollow/postback処理関数・初回生成セルフチェック案内は次の課題として残る)

- フェーズ66(2026-09-09 17:00 UTC): フェーズ65で次の課題として残した「follow/unfollow/
  postback処理関数自体は本venture未着手」に着手する第一歩として、followイベント処理の
  前提となる連携コード発行・解決・workshop新規作成ロジックをprototype/workshop_linking.py
  として新規実装した(craftsman-account-linking-design.md フェーズ25の2〜3節)。
  course-set-pasha/prototype/user_id_linking.pyのコード発行(`issue_linking_code_on_
  follow`)・パージ(`purge_expired_links`/`delete_pending_links_for_user`)ロジックを
  ほぼそのまま踏襲しつつ、解決先を(申込フォームが存在しない本venture固有の事情により)
  フォーム送信ではなく`craftsman_workshop`の新規作成(`create_workshop_from_linking_code`)
  へ差し替えた。実装の過程で、既存のcheck_and_increment_usage()がトライアル中の生成
  リクエストでもworkshop_store.get_plan_id()を必ず参照するため、workshop新規作成時に
  plan_id未設定のままだと生涯最初の無料生成がKeyErrorで失敗するという既存の抜け穴が
  判明し、craftsman-account-linking-design.mdに7節を追記して「workshop作成時は最安
  プラン`"light"`で仮設定し、Checkout完了時に実際に選ばれたプランで上書きする」という
  暫定対応を決定した(上書き処理自体は本ファイル未着手で次の課題)。あわせて
  `UserProfileStoreProtocol`へ`link(user_id, workshop_id)`を追加した
  (`InMemoryUserProfileStore.link()`自体はフェーズ26から既存)。新規テスト23件追加、
  venture全体393件→416件全件・schema検証27件いずれもパスを確認した。
  `process_follow_event()`自体(本モジュールをcloud_function_webhook.pyへ配線する処理)・
  unfollow/postback処理関数・5節の招待コード(`pending_workshop_invites`)・4節のStripe
  Checkout連携(`client_reference_id`=workshop_id)・初回生成セルフチェック案内は
  いずれも未着手のため引き続き次の課題として残る。承認不要なプロトタイプコード実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。

- フェーズ67(2026-09-09 17:02 UTC、遡及記録): フェーズ66追記7節で次の課題としていた
  Checkout完了時のplan_id上書き配線を実装した(craftsman-account-linking-design.md 8節)。
  `checkout_session.build_checkout_session_params()`がCheckout Session作成時に
  `metadata.plan_id`を埋め込み、`stripe_webhook.handle_checkout_session_completed()`が
  既知のplan_idの場合のみ`workshop_store.set_plan()`で上書きするようにした
  (course-set-pashaの`metadata.plan`方式を踏襲)。`WorkshopStoreProtocol`に`set_plan()`の
  宣言が漏れていたため追加した。新規テスト3件+既存テストへのアサーション1件追加、
  venture全体416件→423件全件・schema検証27件いずれもパスを確認した。承認不要な
  プロトタイプコード実装・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  (本エントリはコミット7a55808時点でREADME.mdへの記載自体が漏れていたため、フェーズ68で
  遡及記録した。)

- フェーズ68(2026-09-09 UTC): フェーズ66「process_follow_event()自体(workshop_linking.py
  をcloud_function_webhook.pyへ配線する処理)は未着手」に着手した。
  craftsman-account-linking-design.md 2節の通り、友だち追加(`follow`イベント)時に
  `workshop_linking.issue_linking_code_on_follow()`で連携コードを発行し、
  `format_follow_welcome_message()`で組み立てたウェルカムメッセージ(コード埋め込み、
  本ventureには申込フォームが無いためcourse-set-pashaと異なりフォームURLの差し込みは
  行わない)を返信する`process_follow_event()`を新規実装した。あわせて
  `dispatch_webhook_events()`・`receive_webhook()`に`linking_store`・`rng`引数を追加し、
  `"follow"`種別のイベントも(`reply_client`・`linking_store`双方が接続済みの場合のみ)
  `process_follow_event()`へ振り分けるようにした(`DispatchResult`に`follow_results`を
  新設)。未接続時・`unfollow`/`postback`は従来通り`ignored_types`に記録して素通りする
  安全側フォールバックを維持した。友だち追加後にユーザーがコードをトーク上に送り返した
  際の解決(message event側でコード形式のテキストを`create_workshop_from_linking_code()`
  へルーティングする処理)は本フェーズの対象外とし、引き続き次の課題として残す。
  新規テスト12件追加、venture全体423件→444件全件・schema検証27件いずれもパスを確認した。
  承認不要なプロトタイプコード実装・テスト追加のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 UTC(フェーズ68: 友だち追加時に連携コードを発行しウェルカムメッセージを
返信するprocess_follow_event()を新規実装し、dispatch_webhook_events()のfollow種別振り分けに
配線した。新規テスト12件追加、venture全体444件・schema検証27件いずれもパス。トーク上で
送り返されたコードのworkshop作成への解決(message event側のルーティング)・unfollow/
postback処理関数は次の課題として残る)

- フェーズ69(2026-09-09 UTC): フェーズ68で次の課題として残した「友だち追加後にユーザーが
  コードをトーク上に送り返した際の解決(message event側でコード形式のテキストを
  `create_workshop_from_linking_code()`へルーティングする処理)」を実装した
  (craftsman-account-linking-design.md 10節)。`cloud_function_webhook.
  process_message_event()`を新設し、`dispatch_webhook_events()`のmessageイベント委譲先を
  `process_memo_event()`から本関数へ差し替えた(aircon-pashaのprocess_message_event()と
  同じ骨格)。`user_profile_store`・`workshop_store`・`linking_store`の3つ全てが渡された
  場合のみ、(1)連携済みuser_idはそのまま`process_memo_event()`へ委譲、(2)未連携の場合は
  受信テキストを`workshop_linking.create_workshop_from_linking_code()`へ渡し、成功時は
  新設の`LINKING_SUCCESS_MESSAGE`を返してLLM呼び出しには進まず、失敗時(コード不一致・
  期限切れ・依頼メモの先送り送信のいずれも区別しない)・user_id欠落時は新設の
  `LINKING_REQUIRED_MESSAGE`を返す、という順で分岐する。3ストアのいずれかが未接続の場合は
  連携判定自体を行わずフェーズ68以前と同じく`process_memo_event()`へ直接委譲する後方互換を
  維持した。新規テスト18件追加、venture全体444件→462件全件・schema検証27件いずれもパスを
  確認した。承認不要なプロトタイプコード実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-09 UTC(フェーズ69: message event側でコード形式のテキストを
create_workshop_from_linking_code()へルーティングするprocess_message_event()を新規実装し、
dispatch_webhook_events()のmessage委譲先を差し替えた。新規テスト18件追加、venture全体462件・
schema検証27件いずれもパス。unfollow/postback処理関数は次の課題として残る)

- フェーズ70(2026-09-10 UTC): フェーズ69で次の課題として残した「unfollow/postback処理
  関数」のうちunfollowに着手した。unfollow-billing-faq.md「前提の整理」節の通りブロック中は
  LINEへの返信自体が送達不可であるため返信は行わない`process_unfollow_event()`を新規実装
  した。aircon-pasha等の同名関数と異なり、本ventureのWorkshopStoreProtocol/
  UserProfileStoreProtocolにはis_following相当のフラグ自体が存在せず(blocked-but-billing
  検知〈他venture相当〉の設計もまだ無い、unfollow-billing-faq.md「今後の課題」参照)、
  契約情報(plan_id・subscription_status等)を変更する対象も無いため、本関数はイベント種別
  判定とhandled=Trueを返すのみの受け皿とした(契約情報不変という設計判断自体は他venture3件
  と揃っている)。`dispatch_webhook_events()`に`unfollow_results`を新設し、"unfollow"種別は
  返信・外部ストア依存が無いためmessage/followと異なり依存関係の有無を問わず常に処理する
  ようにした(従来の`ignored_types`記録対象から除外)。新規テスト7件追加、venture全体462件
  →469件全件・schema検証27件いずれもパスを確認した。postback(有料プラン開始ボタン押下の
  処理関数)は未着手のため引き続き次の課題として残す。承認不要なプロトタイプコード実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。

最終更新: 2026-09-10 UTC(フェーズ70: ブロック時のLINE送達不可を踏まえhandled=Trueを返す
のみの受け皿としてprocess_unfollow_event()を新規実装し、dispatch_webhook_events()に
unfollow_results経路を新設した(依存ストア無しで常に処理)。新規テスト7件追加、
venture全体469件・schema検証27件いずれもパス。postback処理関数は次の課題として残る)

- フェーズ71(2026-09-10 UTC): フェーズ70で次の課題として残した「postback(有料プラン開始
  ボタン押下の処理関数)」に着手した。trial-end-notification-design.md(フェーズ59・61・62)が
  確定・実装済みの「▼ 有料プランへ進む」ボタン(postback_data=`START_CHECKOUT_POSTBACK_DATA`)
  がタップされた際の入口として`process_postback_event()`を新規実装した
  (checkout-initiation-flow-design.md 5節、フェーズ50・3節「Checkout Session作成
  エンドポイント(設計)」手順2〜7の実装、aircon-pashaの同名関数と同じ骨格)。
  `event["postback"]["data"]`を既存の`parse_start_checkout_postback_data()`(フェーズ61)で
  解釈し、start_checkout系以外はhandled=Falseで素通り、未連携user_idはLINKING_REQUIRED_
  MESSAGE、契約者本人以外はCONTRACTOR_ONLY_CHECKOUT_NOTICE(本フェーズ新設)、既に
  `subscription_status="active"`の場合はALREADY_SUBSCRIBED_NOTICE(本フェーズ新設)を
  それぞれ返し打ち切る。いずれにも該当しない場合のみ、既存の`build_checkout_session_params()`
  (フェーズ50)と新設の`CheckoutSessionClient`Protocol・`InMemoryCheckoutSessionClient`
  (aircon-pashaと同じ抽象化)でCheckout SessionのURLを取得し返信する。
  `dispatch_webhook_events()`に`postback_results`を新設し、"postback"種別は`reply_client`・
  `user_profile_store`・`workshop_store`・`checkout_session_client`の4つ全てが接続されている
  場合のみ処理し、いずれか未接続時は他の種別(message/follow)と同じく`ignored_types`に
  記録する安全側フォールバックとした。aircon-pashaが持つ`action=update_payment_method`
  (Stripe Billing Portal起動用の別postbackアクション)は、本ventureにはPortalLinkProviderが
  通知本文へURLを差し込まない設計(payment-failure-dunning-design.md「1. 前提」)ゆえ対応する
  ボタン自体の設計が存在しないため対象外とし、次の課題にも含めなかった(unfollow-billing-
  faq.mdにも同種の記述なし)。意図検知(LINEメッセージで「有料プランを始めたい」と伝える経路、
  checkout-initiation-flow-design.md 2節(b)・厳守事項7b)側からの実際のCheckout Session発行
  (`handle_checkout_intent`のmessage event側配線)は本フェーズの対象外とし、引き続き次の
  課題として残す。新規テスト38件追加(process_postback_event()単体8件・dispatch_webhook_
  events()の振り分け/フォールバック5件・receive_webhook()の疎通確認1件、計14関数)、
  venture全体469件→507件全件(`test_checkout_session.py`24件・`test_cloud_function_
  webhook.py`139件→177件・`test_payment_failure_notification.py`22件・
  `test_stripe_webhook.py`113件・`test_subscription_cancellation_notification.py`28件・
  `test_usage_counter_workshop.py`120件・`test_workshop_linking.py`23件)・schema検証27件
  (変更なし、schema/output.schema.jsonへの変更は本フェーズに含まれないため)いずれもパスを
  確認した。承認不要なプロトタイプコード実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-10 UTC(フェーズ71: トライアル終了通知の「▼ 有料プランへ進む」ボタンが
タップされた際の入口process_postback_event()を新規実装し、dispatch_webhook_events()に
postback_results経路を新設した(4依存すべて接続時のみ処理、未接続時はignored_types)。
契約者本人確認・重複契約防止(CONTRACTOR_ONLY_CHECKOUT_NOTICE/ALREADY_SUBSCRIBED_NOTICE)も
実装。新規テスト38件追加、venture全体507件・schema検証27件いずれもパス。update_payment_
method相当のpostback(本venture未設計のため対象外)・LINEメッセージ意図検知からの
Checkout Session発行配線(handle_checkout_intent)は次の課題として残る)

- フェーズ72(2026-09-10 20:00 UTC): フェーズ71で次の課題として残した「LINEメッセージ意図
  検知からの実際のCheckout Session発行(handle_checkout_intentのmessage event側配線)」に
  着手した(checkout-initiation-flow-design.md 6節)。process_postback_event()が実装して
  いたCheckout Session作成エンドポイント(design 3節手順2〜7)を`resolve_checkout_intent()`
  という共通関数に切り出し、process_postback_event()・process_memo_event()の両方から
  呼び出す構成にリファクタリングした(5節末尾で予告していた通り)。process_memo_event()に
  `checkout_session_client`引数を追加し、LLM出力のstatusが`checkout_intent`(厳守事項7bで
  明確な意図と判定された場合のみ、`pricing_inquiry`・`checkout_intent_unclear`は対象外)
  かつ`checkout_session_client`・`user_profile_store`・`workshop_store`の3つ全てが接続
  されている場合のみ、resolve_checkout_intent()の結果(未連携→LINKING_REQUIRED_MESSAGE、
  非契約者→CONTRACTOR_ONLY_CHECKOUT_NOTICE、重複契約防止→ALREADY_SUBSCRIBED_NOTICE、
  それ以外→実Checkout SessionのURL案内)でLLMの一次応答(checkout_notice.body)を置き換える
  ようにした。3依存いずれか未接続時は従来通りcheckout_notice.bodyをそのまま返す後方互換
  フォールバックとし、process_message_event()・dispatch_webhook_events()にも
  checkout_session_clientの貫通配線を追加した(必須依存には加えず後方互換維持)。新規
  テスト13件追加、venture全体507件→520件全件・schema検証27件いずれもパスを確認した。
  トライアル終了が近づいた際の通知メッセージ内の案内文からの起動(design 2節(a))は本
  venture未設計のまま次の課題として残る。承認不要なプロトタイプコード実装・テスト追加
  のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

最終更新: 2026-09-10 20:00 UTC(フェーズ72: process_postback_event()のCheckout Session
発行ロジックをresolve_checkout_intent()として共通化し、process_memo_event()のstatus=
checkout_intent分岐からも呼び出せるようにした(handle_checkout_intentのmessage event側
配線)。3依存〈checkout_session_client・user_profile_store・workshop_store〉未接続時は
従来通りcheckout_notice.bodyのみを返す後方互換。新規テスト13件追加、venture全体520件・
schema検証27件いずれもパス。トライアル終了接近通知からの起動(design 2節(a))は次の課題
として残る)

- フェーズ73(2026-09-10 21:00 UTC): pricing-plan.md「月間生成回数の上限超過時の挙動」・
  checkout-initiation-flow-design.md 2節(a)にそれぞれ残っていた、月間生成回数の上限接近時
  通知が未設計という課題に着手した。aircon-pasha/limit-approaching-notification-design.md
  (月60〜100回、閾値「残り5回」)をそのまま流用すると本ventureのライトプラン(月3回)には
  閾値自体が成立しないため、本venture固有の低頻度利用(pricing-plan.mdより月3回/8回/20回)
  に合わせて独自にlimit-approaching-notification-design.mdとして再設計した(3プラン共通
  閾値「残り1回」を採用)。`prototype/usage_counter_workshop.py`の
  `check_and_increment_usage()`が既に返す`UsageCheckResult`(count_after_increment・
  monthly_limit・overage_price_jpy)をそのまま入力とする純粋関数
  `format_limit_approaching_notice()`を`prototype/cloud_function_webhook.py`に新設し
  (`format_trial_end_notification_message()`と同じ配置方針)、`process_memo_event()`の
  usage_counter_store連携ブロック(フェーズ64)内で`generation_result.usage`を渡し、
  最終的な返信文の末尾にトライアル終了通知と同様の位置で付記するようにした
  (両者は判定条件が独立しており現行3プランでは同一回で重複しない)。新規テスト15件
  (format_limit_approaching_notice()単体5関数・process_memo_event統合1関数〈4回連続生成で
  2回目=残り1回・4回目=超過を確認〉、check()単位で計15件)追加、venture全体520件→535件
  全件・schema検証27件いずれもパスを確認した。トライアル
  期間中の仮plan_idに基づく本通知の文言精度(design 5節)は次の課題として残る。承認不要な
  設計文書作成・プロトタイプコード実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-10 21:00 UTC(フェーズ73: 月間生成回数の上限接近時通知を
limit-approaching-notification-design.mdとして設計〈3プラン共通閾値「残り1回」〉、
format_limit_approaching_notice()を新設しprocess_memo_event()の返信文末尾に配線した。
新規テスト15件追加、venture全体535件・schema検証27件いずれもパス。トライアル期間中の
文言精度は次の課題として残る)

- フェーズ74(2026-09-10 22:00 UTC): フェーズ73がlimit-approaching-notification-design.md 5節に
  残していた「トライアル期間中(有償契約が未確定な状態)でも「残り1回」通知が届くケースが
  あり、文言中の「上限到達後は追加料金」という表現がトライアル中のユーザーには正確でない」
  という課題に着手した。トライアル中かどうかの判定には新しい状態フラグを追加せず、
  `process_generation_request()`が`TrialPeriodOverError`送出可否の判定に既に使っている
  `workshop_store.get_subscription_status(workshop_id) != "active"`という既存の判定式を
  そのまま流用した(craftsman-account-linking-design.md 7節「workshop作成時は最安プラン
  `"light"`で仮設定」の通り、`subscription_status`はCheckout完了までデフォルト値
  `"trialing"`のままである)。`format_limit_approaching_notice()`に`is_trial: bool`引数を
  新設し、`is_trial=True`の場合は単価(`overage_price_jpy`)に一切触れず「トライアル終了後は
  有料プランへのお申し込みが必要です」という文言に差し替え、`is_trial=False`
  (`subscription_status=="active"`)の場合は従来通り「上限到達後は追加料金[単価]円」の
  文言を返す2分岐とした(design.md 6節として追記、5節の該当課題は取り消し線で完了扱いに
  更新)。`process_memo_event()`側は`generation_result.usage.workshop_id`から
  `workshop_store.get_subscription_status()`を呼んで`is_trial`を求め、
  `format_limit_approaching_notice()`へ渡すよう配線した(追加の外部呼び出しは発生しない、
  同一リクエスト内で`process_generation_request()`が既にworkshop_storeへアクセス済みの
  ため)。トライアル終了通知(`TRIAL_END_QUICK_REPLY`)を本通知にも添付する(「▼ 有料プラン
  へ進む」ボタンを本通知からも押せるようにする)ことは、`process_memo_event()`の
  quick_reply選択ロジック自体の拡張が必要になり本フェーズ(文言の出し分けのみ)のスコープを
  超えるため対象外とし、次の課題として残した。新規テスト17件(`format_limit_approaching_
  notice()`のトライアル文言単体4関数・`process_memo_event()`統合1関数〈ライトプランで
  4回連続生成し、`subscription_status`をactiveへ更新せず既定値`"trialing"`のまま2回目
  =残り1回・4回目=上限超過いずれもトライアル文言になることを確認〉、check()単位で計17件)
  追加、venture全体535件→552件全件(`test_checkout_session.py`24件・
  `test_cloud_function_webhook.py`205件→222件・`test_payment_failure_notification.py`
  22件・`test_stripe_webhook.py`113件・`test_subscription_cancellation_notification.py`
  28件・`test_usage_counter_workshop.py`120件・`test_workshop_linking.py`23件)・
  schema検証27件(変更なし、schema/output.schema.jsonへの変更は本フェーズに含まれないため)
  いずれもパスを確認した。承認不要な設計文書更新・プロトタイプコード実装・テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

最終更新: 2026-09-10 22:00 UTC(フェーズ74: limit-approaching-notification-design.md 5節の
課題だったトライアル中の文言不正確さに対応し6節として追記。format_limit_approaching_
notice()にis_trial引数を新設し、workshop_store.get_subscription_status()!="active"を
判定式に流用して「上限到達後は追加料金」ではなく「トライアル終了後は有料プランへの
お申し込みが必要」という文言に差し替えた(process_memo_event()側の配線も追加)。
新規テスト17件追加、venture全体552件・schema検証27件いずれもパス。トライアル終了通知
ボタンの本通知への添付は次の課題として残る)

- フェーズ75(2026-09-11 00:00 UTC): フェーズ74がlimit-approaching-notification-design.md
  6節末尾に残していた「トライアル終了通知ボタン(TRIAL_END_QUICK_REPLY)を本通知(「残り1回」
  /上限超過)にも添付する」課題に着手した。`process_memo_event()`が`limit_notice`を
  `is_trial=True`で組み立てた場合(トライアル期間中、有償契約未確定)のみ、5.のトライアル
  終了通知(生涯最初の生成1回目)と同じ`TRIAL_END_QUICK_REPLY`を返信のquick_replyとして
  併せて添付するようにした。`is_trial=False`(既に有償契約済みで従量課金が発生するケース)は
  「有料プランへ進む」ボタンが文脈上不自然(既に契約済み)なため対象外とした
  (design.md 7節)。両条件(生涯最初の生成1回目/「残り1回」到達時)は判定タイミングが
  独立しており現行3プランでは同一回で重複しないため、単純なor条件で足りる。
  `MemoProcessResult`に新規フィールド`limit_notice_cta_attached`を追加し、本条件による
  ボタン添付の有無を`trial_end_notification_sent`と独立して追跡できるようにした。
  新規テスト2件(トライアル中の「残り1回」/上限超過時にボタンが添付されることを確認する
  統合テスト1件〈既存のtest_process_memo_event_appends_trial_wording_when_subscription_
  not_activeへのアサーション追加を含む〉、既に有償契約済みの場合はボタンを添付しない
  ことを確認する統合テスト1件)追加、venture全体552件→563件全件
  (`test_checkout_session.py`24件・`test_cloud_function_webhook.py`222件→233件・
  `test_payment_failure_notification.py`22件・`test_stripe_webhook.py`113件・
  `test_subscription_cancellation_notification.py`28件・`test_usage_counter_workshop.py`
  120件・`test_workshop_linking.py`23件)・schema検証27件(変更なし)いずれもパスを
  確認した。トライアル中の仮plan_idに基づく通知文言・ボタン導線と、実際にCheckout完了後に
  選ばれたプランとの整合性(design.md 7節「範囲外」)は次の課題として残る。承認不要な
  設計文書更新・プロトタイプコード実装・テスト追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-11 00:00 UTC(フェーズ75: limit-approaching-notification-design.md 6節末尾の
課題だったトライアル中の本通知へのCTAボタン添付に対応。is_trial=Trueの場合のみ
TRIAL_END_QUICK_REPLYを添付するようにし、MemoProcessResult.limit_notice_cta_attachedを
新設した〈7節〉。新規テスト追加、venture全体563件・schema検証27件いずれもパス。トライアル中の
仮plan_idと実際の契約プランとの整合性は次の課題として残る)

- フェーズ76(2026-09-11 01:00 UTC): フェーズ75が7節に残していた「トライアル期間中の仮plan_id
  に基づく通知文言・ボタン導線と実際の契約プランとの整合性」を調査した結果、それ以前に
  6〜7節の`is_trial=True`分岐(「残り1回」/上限超過の文言・CTAボタン添付)自体が、実際に
  オンボーディングされたworkshopでは到達不能であることを発見した。`pricing-plan.md`の
  無料トライアルは「生涯最初の1回無料」であり、`is_trial_period_over()`は
  `trial_generation_used`が真になった時点(=1回目の生成成功直後)で即座に`True`を返す。
  `process_generation_request()`はこの判定を`check_and_increment_usage()`(6節の
  「残り1回」判定の入力元)より先に行うため、2回目の生成リクエストは常に
  `TrialPeriodOverError`(→`TRIAL_PERIOD_OVER_NOTICE`)で遮断され、6〜7節が想定した
  「2回目=残り1回・4回目=上限超過」という状態には至らない。フェーズ74・75のテストが
  この矛盾に気付かなかったのは、テストが`workshop_store.set_trial_start_at()`を呼ばずに
  workshopを用意していたため(`is_trial_period_over()`が恒久的に`False`のまま)であることも
  特定した。実際のオンボーディング経路(`workshop_linking.create_workshop_from_linking_
  code()`)を通した場合に2回目で遮断されることを実証する新規テスト1件
  (`test_process_memo_event_trial_limit_notice_is_unreachable_for_real_onboarded_
  workshop`)を追加し、design.mdに8節として発見内容を記録した。6〜7節のコード自体の削除・
  トライアル条件(生涯1回無料)の再設計はどちらもpricing-plan.mdに関わる製品判断のため
  本フェーズでは行わず、オーナー判断待ちの次の課題として残した(到達不能なだけで誤った
  文言が実際に送信されるわけではないため緊急度は低いと判断)。新規テスト6件(check()単位)
  追加、venture全体563件→569件全件(test_checkout_session.py 24件・
  test_cloud_function_webhook.py 233件→239件・test_payment_failure_notification.py
  22件・test_stripe_webhook.py 113件・test_subscription_cancellation_notification.py
  28件・test_usage_counter_workshop.py 120件・test_workshop_linking.py 23件)・
  schema検証27件いずれもパスを確認した。承認不要な設計文書更新・テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

最終更新: 2026-09-11 01:00 UTC(フェーズ76: limit-approaching-notification-design.md 6〜7節の
is_trial=True分岐〈「残り1回」/上限超過通知・CTAボタン〉が、実際のオンボーディング経路では
生涯最初の1回の生成後に必ずTrialPeriodOverErrorで遮断されるため到達不能であることを発見し、
実際の経路を通した新規テストで実証した〈8節〉。コード自体の削除・トライアル条件の再設計は
製品判断のためオーナー判断待ちの次の課題として残す。新規テスト追加、venture全体569件・
schema検証27件いずれもパス)

- フェーズ77(2026-09-11 02:00 UTC): stripe-webhook-checkout-completed-design.md
  「4. 未検証・残課題」最後の項目に残っていた「イベントID(`event.id`)による
  べき等性チェックは、本ventureでは`checkout.session.completed`が複数回届いても実害が
  無いため当面省略した。将来`invoice.payment_failed`等の非べき等な通知処理を追加する際に
  改めて必要性を検討する」に着手した。`invoice.payment_failed`(フェーズ56)・
  `customer.subscription.deleted`(フェーズ53)・`customer.subscription.updated`
  (フェーズ55)がいずれも実装済みとなった現時点で条件が揃ったと判断し、まず
  各ハンドラの現状を棚卸しした結果、`handle_invoice_payment_failed()`が同一イベントの
  再配信のたびに`payment_failure_detected_at`を新しいタイムスタンプで上書きし
  (猶予期間の起算点が際限なく後ろへずれる)、かつ決済失敗検知のLINE通知を毎回再送する
  という、他の3ハンドラより実害の大きい非べき等性を持つことを確認した(`customer.
  subscription.deleted`の解約完了通知・`customer.subscription.updated`の解約予約
  受理/取り消し通知も同様に再送されるが、状態変更を一切伴わないため実害の性質は同じ)。
  aircon-pashaのstripe-event-idempotency-design.md(フェーズ177)の設計・実装
  (`StripeEventIdStoreProtocol`・`InMemoryStripeEventIdStore`、エントリポイント層
  〈`receive_stripe_webhook()`〉での一括判定)を本ventureへ翻案し、新設した
  stripe-event-idempotency-design.mdとして記録した。翻案にあたり、本venture固有の
  追加判断として「ハンドラ結果が`invalid`(400、`customer`欠落等の不正なイベント)の
  場合は処理済みとして記録しない」ルールを設けた(処理済みにしてしまうとStripe側の
  本物の不具合が2回目以降400を返さなくなり、Stripeダッシュボード上のエラー可視性が
  失われるため)。`unresolved`(逆引き失敗、200)はアプリケーション側では正常な結果
  であるため処理済みとして記録する。`event.id`が欠落・非文字列の場合は従来通り
  チェックをスキップする(安全側)。`event_id_store`は新規キーワード引数(既定`None`)
  とし省略時は従来通りべき等性チェックを行わない(既存呼び出し経路への後方互換)。
  新規テスト12関数・check()単位で19件(`invoice.payment_failed`の重複配信で
  `payment_failure_detected_at`が上書きされず通知も再送されないことを確認する
  回帰テストを含む)追加、venture全体569件→588件全件(test_checkout_session.py 24件・
  test_cloud_function_webhook.py 239件・test_payment_failure_notification.py 22件・
  test_stripe_webhook.py 113件→132件・test_subscription_cancellation_notification.py
  28件・test_usage_counter_workshop.py 120件・test_workshop_linking.py 23件)・
  schema検証27件(変更なし、schema/output.schema.jsonへの変更は本フェーズに含まれない
  ため)いずれもパスを確認した。承認不要な設計文書作成・プロトタイプコード実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。

最終更新: 2026-09-11 02:00 UTC(フェーズ77: stripe-webhook-checkout-completed-design.md
「4. 未検証・残課題」に残っていたevent.idべき等性チェックを実装。aircon-pashaフェーズ177の
設計を翻案し`StripeEventIdStoreProtocol`・`InMemoryStripeEventIdStore`を新設、
`receive_stripe_webhook()`のエントリポイント層で一括判定する方式とした(新設
stripe-event-idempotency-design.md)。特に`invoice.payment_failed`の再配信時に猶予期間の
起算点が後ろへずれ続け通知も二重送信される実害を解消した。新規テスト19件追加、
venture全体569件→588件全件・schema検証27件いずれもパス)

- フェーズ78(2026-09-11 03:00 UTC): checkout-initiation-flow-design.md(フェーズ50)2節(a)・
  「残る課題」に残っていた「トライアル終了が近づいた際の通知メッセージ内の案内文からの
  起動(aircon-pasha/limit-approaching-notification-design.md相当)は本venture未設計」と
  いう記載が、実際にはtrial-end-notification-design.md(フェーズ61・62)・
  limit-approaching-notification-design.md(フェーズ73・75)でいずれも設計・実装済みだった
  にもかかわらず訂正されていなかった記載漏れを発見した。`TRIAL_END_QUICK_REPLY`
  (postback_data=`START_CHECKOUT_POSTBACK_DATA`)が両通知に添付され、押下時は
  `resolve_checkout_intent()`(フェーズ72で共通化)へ配線済みであることをコードで確認した
  うえで、両箇所を解消済みとして訂正した。あわせて、limit-approaching側はフェーズ76の
  調査で「生涯最初の1回のみ無料」というトライアル条件により実際のオンボーディング経路
  では到達不能であることが判明済みである旨も参照として書き添えた(コード削除・トライアル
  条件の再設計はpricing-plan.mdに関わる製品判断のため、引き続きオーナー判断待ちの別課題)。
  コード変更は無く、venture全体588件全件(test_checkout_session.py 24件・
  test_cloud_function_webhook.py 239件・test_payment_failure_notification.py 22件・
  test_stripe_webhook.py 132件・test_subscription_cancellation_notification.py 28件・
  test_usage_counter_workshop.py 120件・test_workshop_linking.py 23件)・schema検証27件
  いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント整合性修正のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

最終更新: 2026-09-11 03:00 UTC(フェーズ78: checkout-initiation-flow-design.md 2節(a)・
「残る課題」に残っていた「トライアル終了通知からの決済導線起動は本venture未設計」という
記載漏れを発見・訂正した。実際にはフェーズ61・62・73・75でいずれも実装済みであることを
コードで確認した。コード変更なし、venture全体588件・schema検証27件いずれもパス
〈変更前と同じ〉)

- フェーズ79(2026-09-11 04:00 UTC): 「次にやること(候補)」節(フェーズ54時点で
  作成、以後未更新のまま放置されていた)を棚卸しした結果、記載されていた8項目の
  うち5項目(`invoice.payment_failed`/`payment_succeeded`対応〈フェーズ56〉、
  `customer.subscription.updated`のcancel_at_period_end対応〈フェーズ55〉、
  有料プラン開始の意図検知〈フェーズ72〉、`trial_start_at`のworkshop作成時書き込み
  〈craftsman-account-linking-design.md実装時に対応済み〉)が既に解消済みで
  記載が古いままだったことを確認し、同節を現時点の残課題(blocked-but-billing検知の
  未設計〈フェーズ70で判明〉・実LINE公式アカウント接続/実LLM検証/実Push配線は
  オーナー承認待ち・トライアル条件の再設計はpricing-plan.mdに関わる製品判断のため
  オーナー判断待ち〈フェーズ76〉)に更新した。あわせて棚卸しの過程で、
  interview-candidate-selection-criteria.md・interview-rehearsal-script.md・
  initial-contact-message-draft.md(フェーズ7〜16、2026-09-06 10:00〜23:00 UTC)で
  想定顧客ヒアリング(ライディングショップ池上・エクウスワールド)の候補選定・文面草案
  作成まで完了させていたにもかかわらず、他venture(line-reservation-ai・course-set-pasha・
  aircon-pasha)では毎回行っていた「実際の連絡はオーナー許可が必要なためpending-approval.md
  に記録する」という手順自体が本ventureでは一度も実行されていなかった記載漏れを発見した。
  各フェーズの文面には「着手する場合は別途pending-approval.mdへの記録・オーナー承認が
  必要」との記載こそあったが、実際にpending-approval.mdへ記録する作業が漏れていたもの。
  本フェーズでpending-approval.mdに新規エントリを追加して解消した。コード変更は無く、
  venture全体588件(test_checkout_session.py 24件・test_cloud_function_webhook.py 239件・
  test_payment_failure_notification.py 22件・test_stripe_webhook.py 132件・
  test_subscription_cancellation_notification.py 28件・test_usage_counter_workshop.py 120件・
  test_workshop_linking.py 23件)・schema検証27件いずれもパス(変更前と同じ結果)を確認した。
  承認不要なドキュメント整合性修正・pending-approval.md記載のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないため、これ以外のpending-approval.mdへの
  追記なし。

最終更新: 2026-09-11 04:00 UTC(フェーズ79: フェーズ54作成のまま未更新だった
「次にやること(候補)」節を現状に合わせて更新〈5項目が既に解消済みと判明〉。
あわせて、フェーズ7〜16で完了させていた想定顧客ヒアリング候補選定・文面草案について
pending-approval.mdへの記録が一度も行われていなかった記載漏れを発見・解消した。
コード変更なし、venture全体588件・schema検証27件いずれもパス〈変更前と同じ〉)

- フェーズ80(2026-09-11 05:00 UTC): unfollow-billing-faq.md「今後の課題」に残っていた
  「『ブロック中かつ契約継続中』契約者の検知手段(他venture3件のblocked-but-billing-
  detection-design.md相当)は本venture未着手」に対応した。前提だったStripe Webhook受信は
  既に実装済みだったため、残る前提の`user_profile.is_following`フィールド追加とあわせて
  着手し、blocked-but-billing-detection-design.mdとして設計・実装した。本venture固有の
  workshop(工房)構造(契約単位=workshop、フォロー状態はuser_id単位)を踏まえ、課金関連
  通知が一貫して契約者(`contractor_user_id`)のみを宛先とする既存方針(design 1節)から、
  検知対象も契約者本人の`is_following`に限定する設計とした。「契約継続中」の判定は、
  本ventureの`plan_id`が解約後もクリアされない(aircon-pasha等の`current_plan_id`とは
  異なる)ため`subscription_status != "canceled"`を用いる翻案を行った(design 3節)。
  `prototype/blocked_but_billing_candidates.py`(`list_blocked_but_billing_candidates()`)を
  新規実装し、`process_follow_event()`/`process_unfollow_event()`への`is_following`
  更新配線・`dispatch_webhook_events()`からの`user_profile_store`結線もあわせて行った。
  新規テスト15件(候補洗い出しロジック7件・follow/unfollow配線8件)を追加し、
  venture全体588件→603件全件(`python3 test_*.py`を各ファイルで直接実行)・schema検証
  27件いずれもパスを確認した。あわせてunfollow-billing-faq.md該当箇所を解消済みに更新した。
  承認不要な設計・コード追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。オーナーへ実際に候補一覧を届ける
  通知手段(aircon-pasha/blocked-but-billing-owner-notification-design.md相当)は次回以降の
  課題として残る。

最終更新: 2026-09-11 05:00 UTC(フェーズ80: unfollow-billing-faq.md「今後の課題」に
残っていた「ブロック中かつ契約継続中」契約者の検知手段の未着手をblocked-but-billing-
detection-design.mdとして解消。`user_profile.is_following`追加・
`prototype/blocked_but_billing_candidates.py`新規実装・follow/unfollowイベントへの配線を
行った。新規テスト15件追加、venture全体588件→603件・schema検証27件いずれもパス)

- フェーズ81(2026-09-11 06:00 UTC): blocked-but-billing-detection-design.md(フェーズ80)
  「5. 未着手のまま残る課題」に残っていた「候補一覧を実際にオーナーへ届ける手段
  (aircon-pasha/blocked-but-billing-owner-notification-design.md相当)は本フェーズの対象外」
  に対応した。aircon-pasha版はFlex Message専用クライアント向けの設計だったが、本ventureの
  `LinePushClient`(subscription_cancellation_notification.py)はcourse-set-pasha方式と同じ
  プレーンテキストの`send_message()`のみを提供するため、blocked-but-billing-owner-
  notification-design.mdとして本venture向けに翻案した設計書を新規作成した。候補一覧は
  workshop_id単位(aircon-pasha等のuser_id単位とは異なる)のため、通知フィールド
  `blocked_but_billing_owner_notified_at`は`user_profile`ではなく`craftsman_workshop`
  (`WorkshopStoreProtocol`)側に新設し、送信文言には`get_contractor_user_id()`で解決した
  契約者user_idを差し込む設計とした。`prototype/blocked_but_billing_owner_notification.py`
  (新規)に`select_new_blocked_but_billing_candidates_for_notification()`・
  `build_blocked_but_billing_owner_notification_message()`・
  `send_blocked_but_billing_owner_notifications()`・
  `clear_blocked_but_billing_owner_notified_at()`を実装し、`cloud_function_webhook.
  process_follow_event()`(新規引数`workshop_store`、再フォロー時のクリア)・
  `stripe_webhook.handle_customer_subscription_deleted()`(解約確定時のクリア、
  `set_subscription_status`成功時に常時呼び出し)の両方に配線した(aircon-pashaがフェーズ
  174→175の2段階で行ったクリア配線を本venture側は1フェーズにまとめて実装)。
  `dispatch_webhook_events()`のfollowイベント処理からも`workshop_store`を新たに配線した。
  新規テスト21件(新規ファイルtest_blocked_but_billing_owner_notification.py 14件・
  process_follow_event経由のクリア2件・dispatch_webhook_events経由のクリア配線1件・
  handle_customer_subscription_deleted経由のクリア2件、うち一部は既存分類に計上)を追加し、
  venture全体603件→624件全件・schema検証27件いずれもパスを確認した。あわせて
  blocked-but-billing-detection-design.md「5. 未着手のまま残る課題」・
  unfollow-billing-faq.md「今後の課題」の該当箇所を解消済みに更新した。承認不要な設計文書
  作成・プロトタイプコード実装・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-11 06:00 UTC(フェーズ81: blocked-but-billing-detection-design.mdに
残っていた「オーナーへの候補通知手段は未設計」をblocked-but-billing-owner-notification-
design.mdとして解消。本venture一貫のプレーンテキスト送信へ翻案し、
`prototype/blocked_but_billing_owner_notification.py`新規実装・再フォロー/解約確定時の
クリア配線まで実装した。新規テスト21件追加、venture全体603件→624件・schema検証27件
いずれもパス)

- フェーズ82(2026-09-11 07:00 UTC): subscription-cancellation-notification-design.md
  (フェーズ54)「5. 残課題」に残っていた「`customer.subscription.updated`の
  `cancel_at_period_end`前後比較による解約予約受理・解約取り消し案内は本venture未着手」
  という記載が、実際には直後のフェーズ55(subscription-cancellation-scheduled-
  notification-design.md、`handle_customer_subscription_updated()`実装・
  `receive_stripe_webhook()`へのディスパッチ配線)で既に解消されていたにもかかわらず
  訂正されていなかった記載漏れであることを発見した。`prototype/stripe_webhook.py`に
  `handle_customer_subscription_updated()`が実装済みで`receive_stripe_webhook()`が
  `"customer.subscription.updated"`を受理・ディスパッチしていることをコードで確認した
  うえで、該当箇所を解消済みに訂正した。あわせて「次にやること(候補)」節の
  blocked-but-billing系2項目(フェーズ80・81で完了済み)を解消済みとして整理した。
  コード変更は無く、venture全体624件・schema検証27件いずれもパス(変更前と同じ結果)を
  確認した。承認不要なドキュメント整合性修正のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-11 07:00 UTC(フェーズ82: subscription-cancellation-notification-
design.md「5. 残課題」に残っていた`customer.subscription.updated`対応の記載漏れ
〈フェーズ55で解消済みだったが訂正されていなかった〉を訂正。あわせて「次にやること
(候補)」節のblocked-but-billing系2項目を解消済みに整理した。コード変更なし、
venture全体624件・schema検証27件いずれもパス〈変更前と同じ〉)

- フェーズ83(2026-09-11 08:00 UTC): aircon-pasha/character-limit-fallback-design.md
  (フェーズ102)相当の設計が本ventureに存在しないcross-venture parityのギャップに気付き、
  character-limit-fallback-design.mdとして本venture向けに翻案・実装した。本ventureは
  出力1(受注内容整理メモ)・出力2(納品案内下書き)・出力3(お手入れ案内下書き)を
  `format_generated_reply()`で1通のテキストメッセージに連結して返信する設計
  (aircon-pashaが`completion_report`/`care_guide`をそれぞれ独立に文字数チェックするのとは
  異なる)であるため、チェック対象を連結後の1本のテキスト全体とする翻案を行った。
  `count_utf16_code_units()`(LINE Messaging APIの文字数上限がUTF-16コード単位でカウント
  される点に対応)・`check_message_length_within_line_limit()`
  (`LINE_TEXT_MESSAGE_MAX_LENGTH = 5000`)を新設し、`process_memo_event()`の
  `status == "generated"`かつ連結後テキストが上限超過の場合、`limit_notice`・
  トライアル終了通知の付記を行わず(既存の`LlmApiError`・検証エラー時フォールバックと
  同じ扱い)`CHARACTER_LIMIT_FALLBACK_MESSAGE`を職人向けに返す分岐を追加した。切り詰めは
  行わず送信失敗(生成失敗)として扱う方針もaircon-pasha版を踏襲した。`MemoProcessResult`に
  `character_limit_exceeded`フィールドを新設した。新規テスト4件(UTF-16コード単位カウント・
  境界値・上限超過時フォールバック・limit_notice/トライアル終了通知の非付記)を追加し、
  venture全体624件→638件全件・schema検証27件いずれもパスを確認した。承認不要な設計文書
  作成・プロトタイプコード実装・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-11 08:00 UTC(フェーズ83: aircon-pasha/character-limit-fallback-
design.md相当の設計が本ventureに無かったcross-venture parityのギャップに対応し、
character-limit-fallback-design.mdとして新規作成・実装した。3出力を1通に連結する本venture
固有の構造に合わせ、連結後テキスト全体をUTF-16コード単位でチェックする設計とした。
新規テスト4件追加、venture全体624件→638件・schema検証27件いずれもパス)

- フェーズ84(2026-09-11 10:00 UTC): 他venture(line-reservation-ai・course-set-pasha・
  aircon-pasha)には既にあるが本venture未着手だったunit-economics-estimate.md
  (決済手数料・Firestore原価・LLM API原価を統合した1工房あたり月次粗利試算)という
  cross-venture parityのギャップに対応し、新規作成した。決済手数料3.6%・Firestore原価
  0円(他venture以上に低頻度のため無料枠内と判断)の前提を他ventureから踏襲し、
  llm-api-cost-estimate.md(フェーズ6)のSonnet 5・シナリオB試算(キャッシュなし
  5.09円/回・キャッシュ利用2.27円/回)と組み合わせて3プランの粗利率を試算した結果、
  93.8〜95.7%(含まれる回数を使い切った場合)と他venture以上の水準であることを確認した。
  pricing-plan.mdが従量単価・基本料を原価積み上げでなく顧客の受注単価との比較で
  高めに仮決めしたことが主因である点、含まれる回数を使い切らない月が多いほど実際には
  粗利率がさらに高くなる方向に働く可能性がある点(aircon-pashaの季節変動シミュレーション
  と同じ方向性)を結論として記録した。コード変更は無く、venture全体638件・schema検証
  27件いずれもパス(変更前と同じ結果)を確認した。承認不要な設計文書作成のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

最終更新: 2026-09-11 10:00 UTC(フェーズ84: 他venture〈line-reservation-ai・
course-set-pasha・aircon-pasha〉には既にあるが本venture未着手だったunit-economics-
estimate.mdを新規作成し、決済手数料・Firestore原価・LLM API原価を統合した1工房あたり
月次粗利試算〈93.8〜95.7%〉を行った。コード変更なし、venture全体638件・schema検証
27件いずれもパス〈変更前と同じ〉)

- フェーズ85(2026-09-11 11:00 UTC): 他venture(aircon-pasha・course-set-pasha)には
  既にあるが本venture未着手だったapi-call-failure-handling.mdというcross-venture
  parityのギャップに気付き調査したところ、`LlmApiError`・`ReplyApiError`・
  `_generate_with_api_retry()`・`_reply_with_retry()`・`API_FAILURE_FALLBACK_MESSAGE`・
  `MemoProcessResult.api_failure`はいずれも`prototype/cloud_function_webhook.py`に
  既に実装済みだったにもかかわらず、これを文書化した設計書が存在しない記載漏れで
  あることが判明した。api-call-failure-handling.mdとして本venture向けに新規文書化する
  とともに、テストカバレッジを点検した結果、他venture相当の4パターン(LLM API失敗→
  リトライ成功/リトライも失敗、Reply API失敗→リトライ成功/リトライも失敗)のうち
  「LLM API連続失敗→フォールバック」の1パターンしか検証されておらず、残り3パターンが
  未検証だったことを発見した。`_FlakyOnceLlmCall`・`_FlakyOnceReplyClient`・
  `_AlwaysFailingReplyClient`スタブを新規追加し、残り3パターン(LLM APIリトライ成功、
  Reply APIリトライ成功、Reply API連続失敗時にreply_sent=Falseで例外を投げず諦める)を
  検証する新規テスト11件(check()呼び出し単位)を追加した。`test_cloud_function_
  webhook.py`は265件→276件全件・venture全体638件→649件・schema検証27件いずれも
  パスを確認した。コード自体の変更は無く(既存実装の文書化・テスト追加のみ)、承認
  不要な設計文書作成・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-11 11:00 UTC(フェーズ85: 他venture〈aircon-pasha・course-set-pasha〉
には既にあるが本venture未着手だったapi-call-failure-handling.mdの記載漏れに対応。
実装は既に完了済みだったことを確認したうえで新規文書化し、未検証だった3パターン
(LLM API/Reply APIのリトライ成功・Reply API連続失敗時のフォールバック)を検証する
新規テスト11件を追加した。venture全体638件→649件・schema検証27件いずれもパス)

- フェーズ86(2026-09-11 16:00 UTC): 他venture(aircon-pasha・course-set-pasha・
  line-reservation-ai)には既にあるが本venture未着手だったtone-and-manner-
  guideline.mdというcross-venture parityのギャップに対応し、新規作成した。作成の過程で
  `prototype/*.py`内の運用メッセージ見出しを全数確認したところ、course-set-pashaフェーズ
  203が発見したのと同種の不整合が1箇所見つかった。`cloud_function_webhook.
  format_trial_end_notification_message()`のみ半角「[鞍パシャッと] 」を使用しており、
  他の全メッセージ(`payment_failure_notification.py`・`subscription_cancellation_
  notification.py`・`blocked_but_billing_owner_notification.py`)が使う全角
  「【鞍パシャッと】」と表記が分裂していたため、全角に統一する修正を行った。あわせて
  `blocked_but_billing_owner_notification.py`の見出し「【鞍パシャッと運営】」は職人向けと
  運営(オーナー)向けを区別する意図的な設計(design.md 3節で確認)であり修正対象では
  ないことをガイドラインに明記した。この文言をハードコードで検証するテストは無く、
  `prototype/`配下の単体テスト9ファイル合計649件全件・schema検証27件いずれも変更前と
  同じ結果でパスすることを確認した。承認不要な設計文書作成・既存コードの表記統一修正の
  みで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。

最終更新: 2026-09-11 16:00 UTC(フェーズ86: 他venture〈aircon-pasha・course-set-pasha・
line-reservation-ai〉には既にあるが本venture未着手だったtone-and-manner-guideline.mdを
新規作成。作成過程で発見した見出し表記の不整合(トライアル終了通知のみ半角「[鞍パシャッと]」)
を全角「【鞍パシャッと】」に統一する修正を行った。venture全体649件・schema検証27件いずれも
パス〈変更前と同じ〉)

- フェーズ87(2026-09-11 20:00 UTC): 他venture(aircon-pasha・course-set-pasha・
  line-reservation-ai)には既にあるが本venture未着手だったlanding-page-wireframe.mdという
  cross-venture parityのギャップに対応し、新規作成した。landing-page-copy-draft.mdの
  セクション順・CTA文言(30日間無料で試してみる)をそのまま踏襲しつつ、本venture固有の
  「区分(新規制作/修理)によって納品案内下書きの内容が分岐する」という特性を可視化する
  ため、ヒーローセクションのビフォーアフター画像をaircon-pasha(1パターンのみ)とは異なり
  新規制作用・修理用の2パターン(タブ/カルーセル切替)併記する構成とした。実装(HTML/CSS)・
  画像そのものの制作・公開は行わず、テキストベースの画面構成案のみに留めた(他venture
  同様)。コード変更は無く、venture全体(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証(`python3 schema/validate_test_cases.py`)27件いずれもパス
  (変更前と同じ結果)を確認した。承認不要な設計文書作成のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回は他venture・アイデア領域の前進、または引き続き未走査の設計docの残課題棚卸しを
  優先候補とする。

- フェーズ88(2026-09-12 00:00 UTC): 他venture(aircon-pasha・course-set-pasha・
  line-reservation-ai)には既にあるが本venture未着手だったtech-stack.mdという
  cross-venture parityのギャップに対応し、新規作成した。aircon-pasha/tech-stack.mdの
  構成(全体構成イメージ→想定コンポーネント→MVPスコープ→初期投資・ランニングコストの
  目安→次のステップ候補)を踏襲しつつ、本venture固有の構造(craftsman-account-linking-
  design.md・subscription-billing-data-model-design.md・usage-counter-workshop-key-
  design.mdで確定済みの、課金・回数上限管理が`user_id`単位ではなく
  `craftsman_workshop/{workshop_id}`単位である点、Stripe Webhookの解決先が
  `stripe_customer_id → workshop_id`になる点)を他3ventureとの構造的差異として明記した。
  既存設計文書の内容を集約しただけで新たな設計判断は発生していない。コード変更は無く、
  venture全体649件(`prototype/`配下の単体テスト9ファイルをそれぞれ個別実行、
  test_blocked_but_billing_candidates.py 7件・test_blocked_but_billing_owner_
  notification.py 14件・test_checkout_session.py 24件・test_cloud_function_webhook.py
  276件・test_payment_failure_notification.py 22件・test_stripe_webhook.py 135件・
  test_subscription_cancellation_notification.py 28件・test_usage_counter_workshop.py
  120件・test_workshop_linking.py 23件)・schema検証27件(`python3 schema/
  validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。なお
  `python3 -m unittest discover -s prototype -p "test_*.py"`はモジュールの一部
  (test_blocked_but_billing_candidates・test_blocked_but_billing_owner_notification・
  test_workshop_linkingの3ファイル、計44件)しか収集せず649件との差異があることに
  気付いたが、原因調査(各テストファイルが個別実行前提のスクリプト形式で書かれており
  discover互換のテストランナー統一がされていないためと推測)は本フェーズの範囲外のため
  次の課題として残し、今回の検証は他venture同様「各ファイル個別実行」の方法で行った。
  承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進、または本フェーズで見つけたdiscover非互換の原因調査を優先候補とする。

- フェーズ89(2026-09-12 04:00 UTC): フェーズ88で見つけた`python3 -m unittest discover`
  非互換の原因調査を行った。`grep -l "unittest.TestCase" test_*.py`で切り分けた結果、
  discoverが収集した3ファイル(test_blocked_but_billing_candidates.py・
  test_blocked_but_billing_owner_notification.py・test_workshop_linking.py)のみが
  `unittest.TestCase`ベースで書かれており、残り6ファイル(test_checkout_session.py・
  test_cloud_function_webhook.py・test_payment_failure_notification.py・
  test_stripe_webhook.py・test_subscription_cancellation_notification.py・
  test_usage_counter_workshop.py)は独自のcheck()/PASS/FAIL関数と
  `if __name__ == "__main__":`直接呼び出しのスクリプト形式であり、TestCaseクラスが
  存在しないためdiscoverの収集対象にならないことを確定した(フェーズ88時点の推測どおり)。
  6ファイルをTestCaseベースへ書き直すのはテスト内容そのものに手を入れる大きな変更に
  なり本フェーズの範囲を超えると判断し、既存ファイルは変更せず、
  `prototype/run_all_tests.py`を新規作成した。各test_*.pyを`python3 <file>`として
  個別プロセス実行し終了コードで合否判定・集約表示する薄いラッパーで、
  discover非互換を回避しつつ9ファイル・649件を一括実行できることを確認した
  (`python3 run_all_tests.py`で9 files run, 9 passed, 0 failed)。
  schema検証(`python3 schema/validate_test_cases.py`)27件も変更前と同じ結果でパス。
  他venture(aircon-pasha・course-set-pasha・line-reservation-ai)にも同じ
  discover非互換が存在する可能性があるため、横展開は次の課題として残す。承認不要な
  調査・新規スクリプト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。

- フェーズ90(2026-09-12 08:00 UTC): フェーズ89で「次の課題」として残していた、
  discover非互換が他venture(aircon-pasha・course-set-pasha・line-reservation-ai)にも
  存在するかの横展開確認を行った。3venture全てで`python3 -m unittest discover -s
  prototype -p "test_*.py"`を実行した結果、line-reservation-ai(771件)・
  aircon-pasha(475件)・course-set-pasha(575件)いずれもdiscoverが全テストファイルを
  収集し、従来コミット履歴で報告されてきたテスト総数と一致することを確認した。各venture内の
  全test_*.pyファイルが`unittest.TestCase`を継承していることも`grep`で確認し、
  kura-pashaの6ファイルのような独自check()/PASS/FAIL形式のスクリプトは存在しないことを
  確認した。確認結果をcross-venture-discover-compatibility-review.mdとして新規記録し、
  discover非互換はkura-pasha固有の問題(フェーズ89のrun_all_tests.py新設で対応済み)であり
  他ventureへの横展開は不要と結論した。コード変更は無く、確認のみのため各venture既存の
  テスト・schema検証結果への影響もない。承認不要な調査・設計docレビューのみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないためpending-
  approval.mdへの追記なし。

- フェーズ91(2026-09-12 12:00 UTC): tech-stack.md(フェーズ88)を見直す過程で、同ファイルが
  要約元としていたsubscription-billing-data-model-design.md「4. 未検証・残課題」の
  「Checkout Session発行フロー・Stripe Webhookの署名検証・イベントディスパッチの実装は
  未着手」という記載が、実際にはフェーズ50(checkout-initiation-flow-design.md)・
  フェーズ51(stripe-webhook-checkout-completed-design.md、2026-09-06)で実装済み
  (`prototype/checkout_session.py`・`prototype/stripe_webhook.py`の`verify_stripe_
  signature()`・`receive_stripe_webhook()`)であるにもかかわらず訂正されずに残っていた
  記載漏れであることを発見した。同じ理由で「トライアル条件判定関数は未着手」という記載も
  trial-end-condition-design.md(フェーズ52、`is_trial_period_over`)で既に対応済みだった。
  一方「`current_period_end`フィールドの読み書きメソッド」は実際に`prototype/stripe_
  webhook.py`を確認したところ、Stripeイベントの値をその場で解約予約通知の文面生成に渡す
  のみで永続化用のget/setメソッドは存在せず、こちらは記載どおり引き続き未着手と確認した。
  subscription-billing-data-model-design.md「4.未検証・残課題」・tech-stack.md
  「未検証・残課題」双方を実態に合わせて訂正した。コード変更は無く、venture全体649件
  (`python3 prototype/run_all_tests.py`)・schema検証27件(`python3 schema/
  validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認不要な設計
  文書の記載漏れ訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は`current_period_end`の
  読み書きメソッド実装、または他venture・アイデア領域の前進を優先候補とする。

- フェーズ92(2026-09-12 12:58 UTC): フェーズ91で「次にやること」1点目だった
  `current_period_end`フィールドの読み書きメソッド(subscription-billing-data-model-
  design.md「4. 未検証・残課題」)を実装した。`WorkshopStoreProtocol`へ
  `get_current_period_end`/`set_current_period_end`を追加し(`InMemoryWorkshopStore`に
  実装、未設定workshopは他の日時系フィールド〈`trial_start_at`等〉と同じくNoneを返す)、
  `prototype/stripe_webhook.py`の`handle_customer_subscription_updated`を、
  `data_object.get("current_period_end")`(Unixタイムスタンプ)が数値であればUTCの
  `datetime`へ変換して`set_current_period_end`で永続化するよう配線した。従来この値は
  `handle_subscription_cancellation_update`へその場で渡され解約予約通知の文面生成
  (`_format_period_end_date_jst`)に使われるのみで永続化されていなかった(フェーズ91で
  確認済みの記載漏れ)ため、今回で解消した。永続化と解約予約通知の要否判定は独立した
  処理とし、`push_client`未指定(通知を送らない)経路でも永続化自体は行われるよう
  `push_client is None`の早期returnより前に配線した。schema/output.schema.jsonへの
  影響は無い(`current_period_end`はLLM構造化出力にはそもそも登場しないフィールドで
  あることをフェーズ26で確認済み)。新規テスト: test_usage_counter_workshop.pyへ2件
  (デフォルトNone・set/再設定の読み書き)、test_stripe_webhook.pyへ3件相当
  (push_client未指定時の永続化確認1件の既存テスト拡張+新規2件: push_client指定時の
  永続化・current_period_end欠落時は書き込まれないことの確認)を追加し、venture全体
  652件(`python3 prototype/run_all_tests.py`、9 files run, 9 passed)・schema検証27件
  (`python3 schema/validate_test_cases.py`)いずれもパスを確認した。
  subscription-billing-data-model-design.md・tech-stack.mdの該当する残課題記載も
  対応済みへ更新した。実際のStripeアカウント接続・Webhookエンドポイントのデプロイは
  引き続きオーナー承認待ちの範囲(pending-approval.md参照)で、本フェーズでは行って
  いない。承認不要なコード実装・テスト追加・設計文書更新のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記
  なし。次回は他venture・アイデア領域の前進、または本venture未着手のcross-venture
  parityギャップ(他venture既存で本venture未確認のドキュメント種別)の棚卸しを優先
  候補とする。

- フェーズ93(2026-09-12 17:00 UTC): aircon-pashaフェーズ208(course-set-pashaの
  subscription-plan-change-design.mdフェーズ続き154で解消済みの「プラン変更を伴わない
  `customer.subscription.updated`イベントでの無駄な書き込み」と同種のギャップが
  `subscription_plan_sync.py`に残っていた件を解消)が「kura-pasha・line-reservation-ai
  への横展開要否は次回以降の棚卸し候補」と申し送っていたのを受け、本venture側を確認した。
  その結果、aircon-pasha側の対応(差分チェックの追加)より手前の段階、すなわち
  `customer.subscription.updated`受信時にworkshopの`plan_id`を同期する処理自体が
  一度も実装されていない、より根本的な配線漏れだったと判明した(`plan_id`は
  `checkout.session.completed`受信時のみ書き込まれ、Stripeカスタマーポータル経由の
  プラン変更後の`当月上限へ即時適用する`という設計上の確定事項(subscription-
  cancellation-flow-design.md「ダウングレード(プラン変更)フロー」)が実現手段を
  持たないまま残っていた)。aircon-pasha/prototype/subscription_plan_sync.pyの設計を
  翻案し`prototype/subscription_plan_sync.py`を新設(差分チェックはaircon-pashaフェーズ
  208の教訓を踏まえ最初から組み込んだ)、`handle_customer_subscription_updated()`
  (stripe_webhook.py)へ`current_period_end`永続化と同じ位置で配線した。詳細は
  subscription-plan-sync-design.md参照。新規テスト: test_subscription_plan_sync.py
  (新設、14件)、test_stripe_webhook.pyへ3件追加。venture全体673件(`python3
  prototype/run_all_tests.py`、10 files run, 10 passed、既存652件→673件)・schema検証
  27件(`python3 schema/validate_test_cases.py`)いずれもパス(schema/output.schema.json
  への影響は無し、`plan_id`はLLM構造化出力に登場しないフィールド)を確認した。
  承認不要なコード実装・テスト追加・設計文書作成のみで、実Stripeアカウントの接続・
  Price作成(lookup_key設定)自体は引き続きオーナー承認待ちの範囲(pending-approval.md
  参照)であり本フェーズでは行っていない。外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は
  line-reservation-aiへの同種ギャップの横展開要否(店舗単位契約で複数プランを持つか自体の
  確認が必要)、または他venture・アイデア領域の前進を優先候補とする。

- フェーズ94(2026-09-12 19:00 UTC): 他venture・アイデア領域の前進の一環として、
  aircon-pasha/course-set-pashaには既に存在する「実LLM接続後の生成品質検証プラン」
  (llm-quality-verification-plan.md)が本ventureにはまだ作成されていなかったことに
  気づき、新規作成した。llm-system-prompt-draft.mdの厳守事項1〜8・7a・7bと、
  schema/validate_test_cases.pyの19正常系テストケース(G1・G2・OOS1・II1・II2・
  C1〜C3・M1〜M2・CT1〜CT2・CTC1〜CTC3・CTE1・CO1〜CO3)を突き合わせ、各厳守事項の
  検証観点・機械チェック可否・人手判定基準を一覧表にまとめた。aircon-pashaの
  「3回中1回でも不合格なら要改善」という基準を踏襲しつつ、member-retention-notice-
  design.md・contractor-transfer-design.md系のケース(M/CT/CTC/CTE)は専用設計文書側で
  既に判定基準が詳細に定義済みのため本表には重複掲載せず参照にとどめた。コード変更は
  無く、venture全体673件(`python3 prototype/run_all_tests.py`)・schema検証27件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な設計文書の新規作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。実際のAPIキー取得・
  課金の承認が下りるまで、本プランに基づく実LLM検証自体は引き続き未実施。次回は
  llm-quality-verification-results-template.md(記録表の様式)の作成、または他venture・
  アイデア領域の前進を優先候補とする。

- フェーズ95(2026-09-12 20:00 UTC): フェーズ94が次回候補としていた
  llm-quality-verification-results-template.mdを新規作成した。aircon-pasha/
  course-set-pashaの同名ファイルと同じ位置づけ・記入方法を踏襲しつつ、本ventureの
  ケース構成(schema/validate_test_cases.pyの19正常系: G1・G2・OOS1・II1・II2・
  C1〜C3・M1・M2・CT1・CT2・CTC1〜CTC3・CTE1・CO1〜CO3)にあわせて表を分割した
  (G1・G2表、OOS1・II1・II2表、C1〜C3表、CO1〜CO3表、トークン数・コスト実測表)。
  llm-quality-verification-plan.mdの方針どおり、M1・M2・CT1・CT2・CTC1〜CTC3・CTE1は
  member-retention-notice-design.md・contractor-transfer-design.md系の各設計文書側で
  結果を記録する対象外ケースとして一覧のみ残し、本表には重複掲載しなかった。コード変更は
  無く、venture全体673件(`python3 prototype/run_all_tests.py`)・schema検証27件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な設計文書の新規作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。実際の記入自体は
  引き続き実LLM接続の承認待ち。次回は他venture・アイデア領域の前進を優先候補とする。

- フェーズ96(2026-09-12 21:00 UTC): 他venture(aircon-pasha・course-set-pasha)には
  既にあるが本venture未着手だったonboarding-guide.md自体のcross-venture parityギャップに
  対応し新規作成した。aircon-pasha/onboarding-guide.mdの構成を踏襲しつつ、本venture固有の
  craftsman-account-linking-design.md(フェーズ25)で確定済みの「LINE友だち追加が先→
  フォームで連携コード入力」という順序(aircon-pashaの申込フォーム主導方式とは逆順、
  course-set-pashaと同じ)、workshop単位の複数職人プランの存在、trial-end-condition-
  design.mdの30日期間上限(低頻度受注特性のため生成回数到達より期間経過でトライアル
  終了を迎える職人が多いと見込まれる点)を反映した。あわせて、craftsman-account-linking-
  design.mdには「代表者以外の職人を同一workshopへ追加登録する具体的な手順」が未確定の
  まま残っていることを本フェーズで確認し、次のステップ候補として明記した。コード変更は
  無く、venture全体673件・schema検証27件いずれもパス(変更前と同じ結果)を確認した。
  承認不要な設計文書の新規作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は上記「代表者以外の
  職人の追加登録手順」の設計、または他venture・アイデア領域の前進を優先候補とする。

- フェーズ97(2026-09-12 22:00 UTC): フェーズ96が次のステップ候補としていた「代表者以外の
  職人を同一workshopへ追加登録する具体的な手順」に対応した。craftsman-account-linking-
  design.md 5節の概念設計(招待コード`pending_workshop_invites`)を11節として詳細化し、
  発行条件(契約者本人からの発行であること・`multi_craftsman`プランであること、いずれか
  欠く場合は`not_contractor`/`upgrade_required`エラー)、解決・メンバー追加手順(招待コード
  解決→送信元の所属状況で分岐: 同一workshop既加入なら冪等成功、別workshop加入済みなら
  「1人1工房のみ」というMVP前提〈3節〉に反するため追加を拒否、未所属なら追加)を確定した。
  `workshop_linking.py`に`issue_invite_code_for_workshop`・`resolve_invite_code`・
  `add_member_from_invite_code`を新設し、`WorkshopStoreProtocol`へ`add_member_user_id`を
  追加した(`set_members`は初期作成時の一括設定用のため1名追加には使えず新設)。招待コードの
  期限切れパージ・unfollow時の即時削除は2節の連携コードと同じ`LinkingCodeStoreProtocol`
  形状を共有するため、既存の`purge_expired_links`等を別インスタンスのストアでそのまま
  再利用でき専用関数の新設は不要と判断した。発行契機となる「職人を追加したい」という意図の
  LINEメッセージ検知・message event側のルーティング配線は本フェーズ未着手で次の課題として
  残した(詳細はdesign 11.3節)。新規テスト10件追加、venture全体673件→683件全件
  (`python3 prototype/run_all_tests.py`)・schema検証27件(`python3 schema/validate_test_cases.py`)
  いずれもパスを確認した。承認不要な設計文書追記・コード実装・テスト追加のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないためpending-
  approval.mdへの追記なし。次回は上記「意図検知・ルーティング配線」、または他venture・
  アイデア領域の前進を優先候補とする。

- フェーズ98(2026-09-12 23:00 UTC): フェーズ97が次のステップ候補としていた「招待コード
  解決のmessage event側ルーティング配線」・「ウェルカムメッセージ」の2点に対応した
  (発行契機のLLM意図検知・複数職人プランの人数上限は引き続き次の課題)。
  `cloud_function_webhook.process_message_event()`に`invite_store`引数を追加し、未連携
  ユーザーが送ったテキストを、まず連携コード(`pending_links`、workshop新規作成)、失敗
  した場合のみ招待コード(`pending_workshop_invites`、既存workshopへの追加)の順で解決を
  試みる2段構成とした。両者は11.1節で別名前空間に保存する設計のため、順に試しても事故は
  起きない。`invite_store`は完全省略可能パラメータとし、未指定時はフェーズ69までと同じ
  挙動を保つ後方互換設計とした。`dispatch_webhook_events()`にも同引数を追加し配線した。
  招待コード解決成功時の返信文言として`INVITE_JOIN_SUCCESS_MESSAGE`(「工房への参加が
  完了しました。...」)を新設し、11.3節が未設計としていたウェルカムメッセージを確定した
  (詳細はcraftsman-account-linking-design.md 11.4節)。新規テスト3件(check()呼び出し
  13件分)追加、venture全体`python3 prototype/run_all_tests.py`(10ファイル全件)・
  schema検証27件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した。
  承認不要なコード・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は11.3節に残る
  「発行契機の意図検知・LLM構造化出力へのkind追加」「人数上限の検討」、または他venture・
  アイデア領域の前進を優先候補とする。

- フェーズ99(2026-09-13 00:00 UTC): フェーズ98が次のステップ候補としていた「発行契機の
  意図検知・LLM構造化出力へのkind追加」に着手し、llm-system-prompt-draft.mdに厳守事項7c
  (職人追加・招待コード発行意図検知)を新設した。厳守事項7a(解約意図検知)・7b(有料プラン
  開始意図検知)と対になる構成で、(i)契約者本人からの明確な追加意思表示→招待コード発行
  意図として扱い一次応答文言のみ返す(実際の発行主体チェック・コード発行自体は11.1節
  `issue_invite_code_for_workshop`側の責務)、(ii)非契約者からの同種表明→既存の「契約者様
  にご確認ください」パターンを踏襲、(iii)一般的な相談→通常の受注メモ判定、(iv)判断不能→
  意思確認の一言のみ、の4分岐とした。7bと同様、招待コード自体を自己判断で本文に含めない
  設計とし(コードらしき文字列の生成・引用を避ける)、実際のコード差し込みはPython側に
  委ねる方針を明記した。craftsman-account-linking-design.md 11.3節の該当課題を本フェーズ
  対応済みに更新した。本フェーズはプロンプト文面の設計のみで、対応するschema拡張
  (status enumへの`workshop_invite_request`/`workshop_invite_request_unclear`追加、
  `workshop_invite_notice`フィールド新設)・message-context-selection-design.mdの優先
  順位への組み込みは次の課題として残す(7a・7bと同様、設計→schema拡張を分ける既存の
  進め方を踏襲)。新規テスト・コード変更は無し、venture全体683件
  (`python3 prototype/run_all_tests.py`)・schema検証27件
  (`python3 schema/validate_test_cases.py`)いずれも変更前と同じ結果でパスすることを
  確認した。承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は上記schema拡張・
  優先順位組み込み、または他venture・アイデア領域の前進を優先候補とする。

- フェーズ100(2026-09-13 01:00 UTC): フェーズ99が次のステップ候補としていたschema拡張に
  着手し、schema/output.schema.jsonの`status`enumへ`workshop_invite_request`/
  `workshop_invite_request_unclear`の2値と、これらのときのみ非nullとなる
  `workshop_invite_notice`フィールド(`kind`・`body`・`includes_invite_code`)を新設した
  (checkout_notice〈厳守事項7b、フェーズ58〉と同じ設計思想、`includes_invite_code`は
  kindによらず常にfalse)。厳守事項7c(ii)相当(契約者以外からの表明)は6節の既存パターンに
  帰着させる設計のため専用status・フィールドは追加していない。schema/validate_test_cases.py
  に正例2件(WIR1・WIR2)・ネガティブテスト1件(NEG9、includes_invite_code不一致検出)を
  追加し、既存フィクスチャ全27件にも`workshop_invite_notice: null`を追記した
  (craftsman-account-linking-design.md 11.5節参照)。schema検証27件→30件全件・venture
  全体683件(コード変更無しのため変更前と同じ結果)いずれもパスを確認した。承認不要な
  schema・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回
  発生していないためpending-approval.mdへの追記なし。次回は11.3節に残る
  message-context-selection-design.mdへの優先順位組み込み、または「`member_user_ids`
  上限数の検討」、他venture・アイデア領域の前進を優先候補とする。

- フェーズ101(2026-09-13 03:00 UTC): フェーズ100が次のステップ候補としていた
  message-context-selection-design.mdへの優先順位組み込みに対応した。厳守事項7a
  (解約意図検知)・7b(有料プラン開始意図検知)・7c(職人追加・招待コード発行意図検知)は
  いずれも、message-context-selection-design.mdが定める(a)〜(c)のような呼び出し前の
  pre-injection文脈ではなく、(d)「通常の生成リクエスト文脈」1回のLLM呼び出しが返す
  構造化出力(`status`enum値)の一部にすぎないため、(a)〜(d)の4段階優先順位自体への
  変更は不要と結論した(message-context-selection-design.md 5節・craftsman-account-
  linking-design.md 11.6節)。あわせて、(a)(b)(c)に該当したメッセージでは7a/7b/7cの
  意図検知が行われず次回メッセージへ持ち越されるという意図的な挙動を明文化した。本
  フェーズはドキュメント間の整合性確定のみでコード変更は無く、venture全体683件
  (`python3 prototype/run_all_tests.py`)・schema検証30件
  (`python3 schema/validate_test_cases.py`)いずれも変更前と同じ結果でパスすることを
  確認した。承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は11.3節に残る
  「`member_user_ids`上限数の検討」、または3節`select_message_context`統合関数自体の
  実装、他venture・アイデア領域の前進を優先候補とする。

- フェーズ102(2026-09-13 04:00 UTC): 11.3節に残っていた「複数職人プランの
  `member_user_ids`上限数(何名まで許容するか)」の検討・実装に対応した
  (craftsman-account-linking-design.md 11.7節参照)。market-research.mdが確認した
  実在事業者(個人〜小規模の職人が複数在籍する工房)を想定顧客像とし、契約者本人を
  含めて5名を暫定上限に決定した(pricing-plan.mdにも追記)。5名を超える規模の工房は
  本プランの機械的な値上げ・上限緩和では対応せず、README「投資・大規模につき要相談」
  領域の個別カスタム対応として扱う方針とした。`prototype/workshop_linking.py`に
  `MAX_MEMBER_COUNT`定数を新設し、(1)`issue_invite_code_for_workshop()`で招待コード
  発行時点で上限到達なら`member_limit_reached`エラーとして発行しない、(2)並行して
  発行された別の招待コード経由で上限に達した後にもう片方が使われる事故に備え、
  `add_member_from_invite_code()`側でもメンバー追加直前に同じ上限チェックを行う、
  という2箇所での多重防御構成とした。新規テスト3件追加、venture全体686件
  (683件→686件、`python3 prototype/run_all_tests.py`)・schema検証30件
  (`python3 schema/validate_test_cases.py`、schema・フィクスチャへの変更なしのため
  変更前と同じ結果)いずれもパスを確認した。承認不要な設計文書・コード・テスト追加
  のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は上限到達時の案内文言の設計、または3節
  `select_message_context`統合関数自体の実装、他venture・アイデア領域の前進を優先
  候補とする。

- フェーズ103(2026-09-13 05:00 UTC): フェーズ102が次のステップ候補としていた
  「上限到達時の案内文言の設計(LLM構造化出力への反映要否含む)」に対応した
  (craftsman-account-linking-design.md 11.8節参照)。LLM構造化出力への反映は不要と
  結論した(`member_limit_reached`はPython側が人数を数えて機械的に判定する決定論的な
  分岐であり、LLMによる意図検知を必要としないため)。設計を進める過程で、
  `add_member_from_invite_code()`自体はフェーズ102で`member_limit_reached`エラーを
  返すよう実装済みだったにもかかわらず、呼び出し側の`process_message_event()`
  (フェーズ98)が`membership.ok`のみを見て失敗時は常に`LINKING_REQUIRED_MESSAGE`
  (「先に連携コードの送信が必要です」)を返す実装のままだったため、有効な招待コードを
  送っても工房満員時にはコードが無効であるかのように誤解させる実装漏れを発見・修正した。
  `MEMBER_LIMIT_REACHED_MESSAGE`を新設し、上限到達時はこちらを返すよう修正した
  (`prototype/cloud_function_webhook.py`)。あわせて`already_in_another_workshop`
  エラーにも同様の専用文言を用意しようとしたが、`process_message_event()`の冒頭分岐に
  より`add_member_from_invite_code()`へ到達する時点で送信元は必ず未連携であることが
  保証されているため、同エラー分岐は現在の呼び出し経路では到達不可能であることが判明し、
  対応を見送った(将来workshop移籍機能が追加された場合の課題として11.8節に記録)。
  新規テスト1件追加(発行時点では上限未満だったが解決までの間に別経路で上限に達した
  ケースを再現)、venture全体687件(686件→687件、`python3 prototype/run_all_tests.py`)・
  schema検証30件(`python3 schema/validate_test_cases.py`、schema・フィクスチャへの
  変更なしのため変更前と同じ結果)いずれもパスを確認した。承認不要なコード・テスト
  追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は3節`select_message_context`統合関数
  自体の実装、または他venture・アイデア領域の前進を優先候補とする。

- フェーズ104(2026-09-13 06:00 UTC): フェーズ102・103(craftsman-account-linking-
  design.md 11.6〜11.8節)が「次回候補」として引き継ぎ続けていた「3節`select_message_
  context`統合関数自体の実装」に着手しようとしたところ、実際にはフェーズ44
  (2026-09-08 14:00 UTC)の時点で既に`prototype/usage_counter_workshop.py`へ実装・
  テスト8件追加済みであることが判明した。message-context-selection-design.md 3・4節が
  作成当初(フェーズ43)のまま「未実装」と記載され続け、少なくとも3フェーズにわたり
  解消済みの課題を誤って引き継いでいた記載漏れを訂正した。あわせて調査を進めた結果、
  より本質的なギャップとして、`select_message_context`が実装・単体テストとも存在する
  にもかかわらず、実際のLINEメッセージ受信の入口である`process_message_event()`/
  `process_memo_event()`のどちらからも一度も呼び出されていないこと、および
  `llm-system-prompt-draft.md`に契約者譲渡期限切れ案内・再確認・残すメンバー連絡の
  3状態(a)(b)(c)を扱う記述が一切無いことを発見した。既存テスト(`test_process_memo_
  event_contractor_transfer_expired_notice_returns_body()`等)はLLM呼び出し自体を
  スタブ化し「LLMが該当statusを返した前提」で整形ロジックのみを検証しており、実運用で
  この3状態が実際に到達可能かは検証していなかった。すなわち(a)(b)(c)の3つの通知系統は
  設計文書・schema・整形ロジックが揃っていながら現時点の実装では到達不可能という配線漏れ
  である。配線の修正自体は返信文面生成方針の決定(LLM呼び出し無しの定型文言化か、
  プロンプト文脈新設によるLLM出力への委任か)を要する規模のため本フェーズでは着手せず、
  message-context-selection-design.md 6節・craftsman-account-linking-design.md 11.9節に
  次の課題として記録するにとどめた。コード変更は無く、venture全体687件
  (`python3 prototype/run_all_tests.py`)・schema検証30件(`python3 schema/
  validate_test_cases.py`)いずれも変更前と同じ結果でパスすることを確認した。承認不要な
  調査・設計文書修正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回
  発生していないためpending-approval.mdへの追記なし。次回はmessage-context-selection-
  design.md 6節の次の課題(1. (a)(b)(c)の返信文面生成方針の決定)、または他venture・
  アイデア領域の前進を優先候補とする。

最終更新: 2026-09-13 06:00 UTC(フェーズ104: select_message_context「未実装」記載の
誤りを訂正、および実装済みだが呼び出し元に配線されていない・LLMプロンプトにも対応する
記述が無いという、より本質的な配線漏れを発見・記録)

- フェーズ105(2026-09-13 07:00 UTC): フェーズ104が次のステップ候補としていた
  message-context-selection-design.md 6節の次の課題(1. (a)(b)(c)の返信文面生成方針の
  決定)に対応した(craftsman-account-linking-design.md 11.10節参照)。(a)(b)(c)いずれも
  既存方針(LLM構造化出力への委任)を維持し、`member_limit_reached`のようなPython側
  決定論的テンプレートには切り替えないと結論した((b)(c)は自由記述の自然文からの意図
  解釈が必須、(a)はtone-and-manner-guideline.mdが定める文体一貫性を他のLLM生成文言と
  揃えるため)。あわせて、3つのうち最も設計が確定している(a)契約者交代確認・期限切れ
  案内のプロンプト文面をllm-system-prompt-draft.mdへ新設した(7a〜7cとは別区分の
  「文脈注入時の追加指示」として、通常の依頼メモ生成・7a〜7cの意図判定すべてに優先する
  旨を明記)。(b)(c)のプロンプト文面新設、および`LlmCallClient.generate()`への文脈注入
  経路の実装・`process_message_event()`/`process_memo_event()`の`select_message_
  context()`経由への配線は、渡すべき情報の整理がまだ必要なため次の課題として残した。
  コード変更は無く、venture全体687件(`python3 prototype/run_all_tests.py`)・
  schema検証30件(`python3 schema/validate_test_cases.py`)いずれも変更前と同じ結果で
  パスすることを確認した。承認不要な設計文書作成のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記
  なし。次回は(b)(c)のプロンプト文面新設、または他venture・アイデア領域の前進を優先
  候補とする。

最終更新: 2026-09-13 07:00 UTC(フェーズ105: (a)(b)(c)返信文面生成方針を決定〈LLM
構造化出力への委任を維持〉、(a)契約者交代確認・期限切れ案内のプロンプト文面を新設)

- フェーズ106(2026-09-13 10:00 UTC): フェーズ105が次のステップ候補としていた
  (b)契約者交代・再確認応答検知のプロンプト文面新設に対応した(message-context-
  selection-design.md 8節参照)。contractor-transfer-confirmation-detection-design.md
  3節で既に確定していた判定パターン(送信者〈現契約者本人〉からの自由記述の返信を
  肯定/否定/不明瞭の3分類に判定するルール)・schema設計(status 3値・`contractor_
  transfer_confirmation`フィールド)をもとに、llm-system-prompt-draft.mdへ「文脈注入
  時の追加指示: 契約者交代・再確認応答検知」のプロンプト文面を新設した。(a)が「受信
  内容を問わず常に同じ一言を返す」構造だったのに対し、(b)は厳守事項7a〜7cと同種の
  自然文からの意図解釈による3分岐判定である点が異なる(ただし7a〜7cの番号体系には
  含めず、(a)と同じ別区分として扱う)。着手にあたり確認したところ、schema/output.
  schema.json・schema/validate_test_cases.pyへの反映(status enum3値・`contractor_
  transfer_confirmation`フィールド追加)はフェーズ37(2026-09-08 02:00 UTC)の時点で
  既に完了済みであり、本フェーズで新規に必要だったのはプロンプト文面のみだった。
  コード変更は無く、venture全体687件(`python3 prototype/run_all_tests.py`)・
  schema検証30件(`python3 schema/validate_test_cases.py`)いずれも変更前と同じ結果で
  パスすることを確認した。承認不要な設計文書作成のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記
  なし。次回は(c)「残すメンバー」連絡検知のプロンプト文面新設(前提となるメンバー
  一覧のプロンプトへの渡し方の設計判断を含む)、または他venture・アイデア領域の前進を
  優先候補とする。

最終更新: 2026-09-13 10:00 UTC(フェーズ106: (b)契約者交代・再確認応答検知のプロンプト
文面を新設。(c)・schema反映・実配線は次の課題)

- フェーズ107(2026-09-13 12:00 UTC): フェーズ106が次のステップ候補としていた
  (c)「残すメンバー」連絡検知のプロンプト文面新設に対応した(message-context-
  selection-design.md 9節・llm-system-prompt-draft.md参照)。着手の前提としていた
  「メンバー一覧(`member_user_ids`)をどうプロンプトへ渡すか」を検討した結果、
  member-retention-notice-design.md 3節が既に「LLMによる本人確認・workshop内
  メンバーとの突き合わせは行わない」と定めていたことから、メンバー一覧・名前は
  プロンプトへ一切渡さず、LLMは受信メッセージ本文からの自由な名前・呼称抽出のみを
  担当する方針で確定した(「どう渡すか」ではなく「渡さない」が答えだったと判明)。
  この結論をもとにllm-system-prompt-draft.mdへ(c)のプロンプト文面(kind=
  member_retention_selection/member_retention_unclearの2分岐)を新設した。
  schema(`member_retention_notice`のstatus enum・専用フィールド)は2026-09-07
  13:02 UTC改訂で既に反映済みのため追加反映は不要だった。これにより(a)(b)(c)いずれも
  プロンプト文面の設計が完了した。コード変更は無く、venture全体687件
  (`python3 prototype/run_all_tests.py`)・schema検証30件(`python3 schema/
  validate_test_cases.py`)いずれも変更前と同じ結果でパスすることを確認した。承認不要な
  設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回
  発生していないためpending-approval.mdへの追記なし。次回は6節で整理した実配線
  (`LlmCallClient.generate()`への文脈注入経路の実装、`process_message_event()`/
  `process_memo_event()`の`select_message_context()`経由への配線、統合テストの追加)、
  または他venture・アイデア領域の前進を優先候補とする。

最終更新: 2026-09-13 12:00 UTC(フェーズ107: (c)「残すメンバー」連絡検知のプロンプト
文面を新設。メンバー一覧はプロンプトへ渡さない方針を確定。(a)(b)(c)すべてプロンプト
文面完了、次は実配線)

- フェーズ108(2026-09-13 14:00 UTC): フェーズ107が次の課題としていた実配線に
  着手した。6節(message-context-selection-design.md)が挙げていた3項目
  (`LlmCallClient.generate()`への文脈注入経路の実装・`process_message_event()`/
  `process_memo_event()`の制御フロー変更・統合テスト追加)を一度に配線するのは
  「1フェーズの作業量を超える」としていた見立て通りだったため、(a)契約者譲渡・期限切れ
  案内1系統のみに絞って配線した。`LlmCallClient.generate()`(Protocol)・
  `_generate_with_api_retry()`へ`context`引数を新設し、`process_memo_event()`が
  `process_generation_request()`を呼び出す直前で`check_and_expire_pending_
  contractor_transfer()`(`select_message_context()`の(a)判定と同じ関数)を直接
  呼び出す分岐を追加、非None検出時は新設の`_process_contractor_transfer_expired_
  notice()`(文脈注入付きLLM呼び出し・既存`format_reply_text()`での返信)へ委譲する
  ようにした。`select_message_context()`統合関数自体はまだ呼び出さず、(a)専用の判定
  関数を直接呼ぶ最小限の変更にとどめた((b)(c)の条件が同時に真の場合のフォールスルーを
  避けるため)。統合テスト2件(期限切れpending検出時の実際のLLM呼び出し・文脈注入・
  usage_counter非加算の確認、期限内pendingでは誤発火しないことの回帰確認)を追加した。
  詳細はmessage-context-selection-design.md 10節参照。(b)契約者交代・再確認応答検知・
  (c)「残すメンバー」連絡検知は同様の配線を次の課題として残した。
  `prototype/test_cloud_function_webhook.py`のcheck()件数292件→301件(統合テスト2件
  追加分)、`python3 prototype/run_all_tests.py`(全10ファイル)・`python3 schema/
  validate_test_cases.py`(30件)いずれもパスすることを確認した。承認不要なコード実装・
  テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。次回は(b)(c)への同様の配線、または他
  venture・アイデア領域の前進を優先候補とする。

最終更新: 2026-09-13 14:00 UTC(フェーズ108: (a)契約者譲渡・期限切れ案内のみ実配線
〈LlmCallClient.generate()のcontext引数新設・process_memo_event()への分岐追加・
統合テスト2件追加〉。(b)(c)・select_message_context()への一本化は次の課題)

- フェーズ109(2026-09-13 15:00 UTC): フェーズ108が次の課題としていた(b)契約者交代・
  再確認応答検知の実配線に対応した(message-context-selection-design.md 11節参照)。
  `process_memo_event()`で(a)がNoneを返した場合に続けて`is_contractor_transfer_
  confirmation_context()`を呼び出す分岐を追加し、真の場合は新設した`_process_
  contractor_transfer_confirmation()`(文脈注入付きLLM呼び出し)へ委譲する。(a)と異なり
  (b)はLLMが返したstatusに応じてアプリケーション側の状態更新(`apply_contractor_
  transfer()`によるcontractor_user_id更新、または`cancel_pending_contractor_
  transfer()`によるpending削除のみ)を行う必要があり、3分岐(確定/取消/不明瞭)の
  呼び分けを実装した。統合テスト追加時、既存の期限内pending回帰テストが送信者を
  契約者本人としていたため図らずも(b)の条件も満たしてしまい、テスト側の前提を
  修正する必要が生じたことも判明した(詳細は同design.md 11節)。統合テスト4件を
  新設し、`test_cloud_function_webhook.py`のcheck()件数301件→318件・venture全体
  10ファイル・schema検証30件いずれもパスを確認した。承認不要なコード実装・テスト
  追加・既存テストの前提修正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は(c)「残す
  メンバー」連絡検知への同様の配線、または他venture・アイデア領域の前進を優先候補
  とする。

最終更新: 2026-09-13 15:00 UTC(フェーズ109: (b)契約者交代・再確認応答検知を実配線
〈status別のapply_contractor_transfer()/cancel_pending_contractor_transfer()呼び分け〉。
既存回帰テストの送信者設定を(a)(b)分離のため修正。(c)は次の課題)

- フェーズ110(2026-09-13 16:00 UTC): フェーズ109が次の課題としていた(c)「残すメンバー」
  連絡検知の実配線に対応した(message-context-selection-design.md 12節参照)。
  `process_memo_event()`で(a)(b)いずれも該当しない場合に続けて、送信者が契約者本人かつ
  `workshop_store.get_pending_reduction_effective_at()`が設定済みか(select_message_
  context()の(c)判定と同じ条件)を直接評価する分岐を追加し、真の場合は新設した
  `_process_member_retention_notice()`(文脈注入付きのLLM呼び出し)へ委譲する。(a)(b)と
  異なり(c)はこの時点ではまだ`member_user_ids`を縮小せず、`status=member_retention_
  selection`のときのみ`workshop_store.set_specified_retention_member_name()`で
  `specified_member_name`を記録するにとどめる(member-retention-notice-design.md 3節の
  通り、実際の縮小反映は次回生成リクエスト受信時の`check_and_apply_pending_member_
  reduction()`都度チェックで行う)。`status=member_retention_unclear`のときは何もしない。
  (c)は9節で確定した通りメンバー一覧・名前をプロンプトへ渡さないため、注入する
  contextは`{"kind": "member_retention_notice"}`のみとした((a)(b)のような
  `candidate_member_name`は含まない)。統合テスト3件(明確な指定時の記録確認・不明確時の
  未記録確認・契約者以外からのメッセージでは発火しない回帰確認)を新設し、
  `test_cloud_function_webhook.py`のcheck()件数318件→331件、`python3 prototype/
  run_all_tests.py`(全10ファイル)・`python3 schema/validate_test_cases.py`(30件)
  いずれもパスを確認した(schema側の変更は無く既存の`member_retention_notice`
  フィールドをそのまま利用)。これにより(a)(b)(c)すべての実配線が完了した。承認不要な
  コード実装・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は(a)(b)(c)個別分岐の
  積み上げを`select_message_context()`統合関数への一本化に置き換えるかどうかの検討
  (12節「次の課題」参照)、または他venture・アイデア領域の前進を優先候補とする。

最終更新: 2026-09-13 16:00 UTC(フェーズ110: (c)「残すメンバー」連絡検知を実配線。
(a)(b)(c)すべて配線完了。次は`select_message_context()`への一本化検討)

- フェーズ111(2026-09-13 20:00 UTC): フェーズ110が次の課題としていた
  `select_message_context()`統合関数への一本化(message-context-selection-design.md
  12節)を実施した。`process_memo_event()`内で(a)(b)(c)それぞれ専用の判定条件を
  個別に直接評価していた積み上げ方式(フェーズ108〜110)と、それに続く
  `process_generation_request()`の直接呼び出しを、`select_message_context()`の
  単一呼び出し1つに置き換え、返ってきた`MessageContext.kind`で(a)(b)(c)(d)を
  分岐する形にした。12節が懸念していた「(d)経路で二重呼び出しになる」という論点は、
  実際には二重呼び出しではなく単純な置き換えの問題であり、`select_message_context()`が
  返す`MessageContext.generation_result`をそのまま使えば
  `process_generation_request()`の呼び出し回数は変わらないことを確認した。
  `TrialPeriodOverError`・`PaymentSuspendedError`は(d)経路(select_message_context()
  内部のprocess_generation_request呼び出し)でのみ送出されるため、
  `select_message_context()`呼び出し全体を1つのtry/exceptで囲むだけで従来と同じ捕捉が
  できた。`check_and_expire_pending_contractor_transfer`・
  `is_contractor_transfer_confirmation_context`・`process_generation_request`の
  3関数はcloud_function_webhook.py側で直接使わなくなったためimportから削除した。
  `test_cloud_function_webhook.py`単体でPASS=331(フェーズ110時点と同じ件数、挙動に
  変化なし)、`python3 prototype/run_all_tests.py`(全10ファイル)・`python3 schema/
  validate_test_cases.py`(30件)いずれもパスを確認した。承認不要なリファクタリング
  のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。

最終更新: 2026-09-13 20:00 UTC(フェーズ111: (a)(b)(c)(d)の分岐を
`select_message_context()`統合関数への単一呼び出しに一本化。挙動・テスト件数に
変化なしを確認。次は他venture・アイデア領域の前進を優先候補とする)

- フェーズ112(2026-09-14 00:10 UTC): trial-end-notification-design.md 6節・
  payment-failure-dunning-design.md 6節がそれぞれ独立に残していた「本venture側に
  まだ存在しない日次スケジューラ本体」という同一の未着手事項に対応した。
  daily-scheduler-design.mdを新規作成し、(B)トライアル30日到達報告・決済失敗3日前
  リマインドの選定ロジック(`is_trial_end_report_due()`/`select_due_trial_end_
  reports()`・`is_payment_failure_reminder_due()`/`select_due_payment_failure_
  reminders()`、いずれも純粋関数)を`prototype/daily_scheduler.py`(新設)に実装した。
  `WorkshopStoreProtocol`へ`get_payment_failure_reminder_sent_at`/`set_payment_
  failure_reminder_sent_at`を新設し、`clear_payment_failure_detected_at()`実行時
  (決済成功による復旧)にあわせて`payment_failure_reminder_sent_at`もクリアするよう
  拡張した(aircon-pasha版と同じ理由: リマインド送信済みworkshopが復旧後に再度決済
  失敗した際、二度とリマインドが送信されなくなることを防ぐ)。実際のCloud Function
  本体・LINE Push送信配線・全workshop走査ロジックは、実LINE公式アカウント接続・
  Cloud Scheduler実行環境の構築がオーナー承認待ちのため次の課題として残した(詳細は
  daily-scheduler-design.md 6節)。新規テスト12件追加(`test_daily_scheduler.py`
  新設)、venture全体11ファイル(`python3 prototype/run_all_tests.py`)・schema検証
  30件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した。承認不要な
  設計文書作成・コード実装・テスト追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-14 00:10 UTC(フェーズ112: trial-end-notification-design.md 6節・
payment-failure-dunning-design.md 6節が残していた日次スケジューラ本体の机上設計に
着手。(B)トライアル30日到達報告・決済失敗3日前リマインドの選定ロジックを
`prototype/daily_scheduler.py`として実装、`payment_failure_reminder_sent_at`
フィールドを新設。実際のCloud Function配線・Push送信は引き続き次の課題)

- フェーズ113(2026-09-14 03:00 UTC): aircon-pasha・course-set-pasha・line-reservation-aiには
  既にGitHub Actionsによるテスト自動実行(各venture配下のci-setup.md参照)が導入済みだったが、
  本ventureにはCIワークフロー自体が未導入だったcross-venture parityのギャップに対応した。
  `.github/workflows/kura-pasha-tests.yml`を新規作成し、`ventures/kura-pasha/`配下への変更を
  トリガーに`prototype/run_all_tests.py`(単体テスト)・`schema/validate_test_cases.py`
  (期待出力検証)を自動実行する構成とした。他3ventureのワークフローがそのまま採用している
  `python3 -m unittest discover -p "test_*.py" -v`は、本ventureのprototype/test_*.py
  11ファイルのうち8ファイルが`unittest.TestCase`ベースではなく独自のcheck()/PASS/FAIL形式の
  スクリプトであるため(フェーズ88〜90・cross-venture-discover-compatibility-review.md参照)
  そのまま流用するとテストの大半が実行されずCIが見かけ上「成功」してしまう重大な問題がある
  ことに気付き、discoverコマンドは使わず既存の`run_all_tests.py`(全test_*.pyを個別プロセスで
  実行し終了コードを集約するラッパー)をワークフロー側でも採用した。経緯・判断理由を
  ci-setup.md(新規作成)に記録した。ローカルで`python3 prototype/run_all_tests.py`
  (11ファイル全件パス)・`python3 schema/validate_test_cases.py`(30件全件パス、いずれも
  変更前と同じ結果)を確認した。リポジトリ設定ファイルの追加のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回はコミット後のCI実行結果(status: completed / conclusion: success)の確認、または
  他venture・アイデア領域の前進を優先候補とする。

最終更新: 2026-09-14 03:00 UTC(フェーズ113: GitHub ActionsによるCI自動実行を新規導入
〈discover非互換のため既存run_all_tests.pyを採用〉。他3ventureとのcross-venture parity
ギャップを解消)

- フェーズ114(2026-09-14 04:00 UTC): 他venture・アイデア領域の前進候補を探す過程で
  本README.mdの変更履歴を精査したところ、直前2フェーズの記録に不整合があることを
  発見した。(1) daily-scheduler-design.md・`prototype/daily_scheduler.py`・
  `prototype/test_daily_scheduler.py`の新設(コミット`86424da`、2026-09-14 00:10 UTC、
  trial-end-notification-design.md・payment-failure-dunning-design.md各6節にも
  「フェーズ112で対応済み」という参照あり)は設計文書・コード・テストとも実施済み
  だったにもかかわらず、本README.mdの変更履歴には該当フェーズのエントリが一件も
  追記されていなかった。(2) その欠落に気付かないまま後続でCI自動実行を追加した作業
  (コミット`b99aafe`、同日03:04 UTC)が「フェーズ111の次は112」と判断して自らを
  フェーズ112と記録したため、日次スケジューラのフェーズ番号(本来の112)とCI自動実行の
  フェーズ番号が重複するという整合性の欠落も生じていた。原因はいずれも同じで、
  本ventureの変更(prototype/design doc)を扱うコミットとREADME.md変更履歴への
  追記が同一コミット内で保証される仕組みになっていないことにある。実装自体に手を
  入れる必要は無かったため、上記フェーズ112(daily-scheduler-design.md・コミット
  ログの内容から再構成)を本来の時系列位置(フェーズ111の直後)へ追記し、CI自動実行の
  記録をフェーズ112からフェーズ113へ改番することで整合性を回復した(ヘッダー行・
  「最終更新」行の両方を修正)。あわせてventure全体11ファイル(`python3 prototype/
  run_all_tests.py`)・schema検証30件(`python3 schema/validate_test_cases.py`)を
  再実行し、`test_daily_scheduler.py`12件・他既存テストいずれも変更前と同じ結果で
  パスすることを確認した(コード変更は無いため非該当)。承認不要な変更履歴の記載漏れ・
  番号重複の訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回
  発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進、またはフェーズ113「今後の課題」(コミット後のCI実行結果確認)を優先候補とする。

最終更新: 2026-09-14 04:00 UTC(フェーズ114: 変更履歴の記載漏れ〈フェーズ112:
日次スケジューラ〉と番号重複〈CI自動実行が誤ってフェーズ112を再利用〉を発見・訂正。
日次スケジューラのエントリを本来の時系列位置へ追記し、CI自動実行の記録をフェーズ113へ
改番。コード変更は無し)

- フェーズ115(2026-09-14 04:00 UTC): フェーズ113「今後の課題」としていた、フェーズ113
  (コミット`b99aafe`)・フェーズ114(コミット`f6d4bc0`)それぞれのpush後にGitHub Actions
  `.github/workflows/kura-pasha-tests.yml`が実際に実行され成功したかをGitHub API
  (`actions_list`/`list_workflow_runs`、`resource_id=kura-pasha-tests.yml`)で確認した。
  2件のワークフロー実行(run_number 1: head_sha `b99aafe`、run_number 2: head_sha
  `f6d4bc0`)がいずれも`status: completed`・`conclusion: success`であることを確認し、
  discover非互換のためrun_all_tests.pyラッパーを採用したフェーズ113の設計判断が実際の
  CI環境でも問題なく機能していることを検証できた。コード変更は無く、ローカルでの
  回帰確認として`python3 prototype/run_all_tests.py`(11ファイル全件パス)・`python3
  schema/validate_test_cases.py`(30件全件パス、いずれも変更前と同じ結果)もあわせて
  実行した。承認不要な状態確認のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は他venture・
  アイデア領域の前進、または引き続き未走査の設計docの残課題棚卸しを優先候補とする。

最終更新: 2026-09-14 04:00 UTC(フェーズ115: フェーズ113・114push後のGitHub Actions
CI実行結果〈2件とも成功〉をGitHub APIで確認。コード変更は無し)

- フェーズ116(2026-09-14 10:00 UTC): payment-failure-dunning-design.md「6. 残課題」に
  残っていた「運営者向け通知(course-set-pasha/payment-suspension-owner-notification-
  design.md相当)は本venture側に運営者向け通知の送信先・仕組み自体がまだ無いため次の課題」
  に対応した。course-set-pasha版の設計・blocked-but-billing-owner-notification-
  design.md(フェーズ81、本venture既存の同種翻案)を踏まえ、payment-suspension-owner-
  notification-design.mdを新規作成した。本venture固有の差分として、判定に必要な情報
  (payment_failure_detected_at・猶予日数・通知済み時刻)が`WorkshopStoreProtocol`1つに
  揃っているため、blocked-but-billingのような候補一覧専用ファイルを新設せず
  `select_due_payment_suspension_owner_notifications()`一本で完結させた点、および
  `clear_payment_failure_detected_at()`が新規フィールド`payment_suspension_owner_
  notified_at`もあわせてクリアするようにしたことで(payment_failure_reminder_sent_atを
  既に同じ関数内でクリアしている既存方針の踏襲)、course-set-pasha版のような呼び出し側
  でのクリア個別呼び出しが不要になった点が異なる。`usage_counter_workshop.py`へ
  `get_payment_suspension_owner_notified_at`/`set_payment_suspension_owner_notified_at`
  (WorkshopStoreProtocol・InMemoryWorkshopStore両方)を追加し、`prototype/payment_
  suspension_owner_notification.py`(新規)・`prototype/test_payment_suspension_owner_
  notification.py`(新規11件)を実装した。payment-failure-dunning-design.md「6. 残課題」
  の該当記載も解消済みとして更新した。venture全体12ファイル(`python3 prototype/
  run_all_tests.py`、11ファイル→12ファイル)・schema検証30件(`python3 schema/
  validate_test_cases.py`、コード変更が新規モジュール追加のみでスキーマ自体は不変のため
  30件のまま)いずれもパスを確認した。実際のオーナーLINEユーザーID取得・LINE Push送信
  配線、3日前リマインド専用スケジューラへの実送信配線はいずれも引き続き次の課題として
  残る(実LINE公式アカウント接続自体がオーナー承認待ちのため)。承認不要な設計文書作成・
  コード追加・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。

最終更新: 2026-09-14 10:00 UTC(フェーズ116: 決済失敗ダニングの残課題だった運営者向け
制限モード移行通知〈payment-suspension-owner-notification-design.md〉を新規設計・実装。
`WorkshopStoreProtocol`へ`payment_suspension_owner_notified_at`追加、新規テスト11件)

- フェーズ117(2026-09-14 14:00 UTC): フェーズ116で新設した`payment_suspension_owner_
  notification.py`(制限モード移行時のオーナー向けLINE通知)が、daily-scheduler-design.md
  (フェーズ112)のCloud Function G構成図(2節)に一切記載されておらず、日次バッチの
  どこで呼ばれるのか設計上未定義のまま残っていた欠落を解消した。同構成図に「4)
  send_payment_suspension_owner_notifications()を呼び出す」ステップを追記し、
  選定ロジック・送信配線とも当該モジュール側で完結済みのため`daily_scheduler.py`への
  ロジック複製は不要である旨も明記した。あわせてpayment-suspension-owner-notification-
  design.md「8. 今後の課題」に残っていた「3日前リマインド送信専用スケジューラは
  daily-scheduler-design.mdへの統合を次回の課題とする」という記載が、実際には
  同スケジューラ(3.2節`select_due_payment_failure_reminders()`)がフェーズ116より
  前のフェーズ112時点で既に実装済みだった(本ドキュメントの対象である制限モード移行時の
  オーナー通知とは別物の契約者向け3日前リマインドを混同した記載誤り)ことに気付き、
  取り消し線付きで訂正した。コード変更は無く、venture全体12ファイル(`python3
  prototype/run_all_tests.py`)・schema検証30件(`python3 schema/validate_test_cases.py`)
  いずれもパス(変更前と同じ結果)を確認した。承認不要な設計doc記載の欠落・誤りの
  訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、または
  引き続き未走査の設計docの残課題棚卸しを優先候補とする。

最終更新: 2026-09-14 14:00 UTC(フェーズ117: daily-scheduler-design.md 2節の構成図に
オーナー制限モード通知〈フェーズ116〉の呼び出しステップを追記。あわせて
payment-suspension-owner-notification-design.md「8. 今後の課題」の3日前リマインド
スケジューラに関する記載誤り〈既にフェーズ112で実装済み〉を訂正。コード変更は無し)

- フェーズ118(2026-09-14 19:00 UTC): trial-end-condition-design.md「6. 今後の課題」が
  フェーズ52時点の記載のまま更新されておらず、実際にはフェーズ54(`customer.subscription.
  deleted`受信時の解約完了案内)・フェーズ56(`invoice.payment_failed`/`payment_succeeded`
  ダニング対応、`"past_due"`一律ブロックを`is_payment_suspended()`猶予期間判定へ見直し)で
  既に解消済みだった2項目が「未着手」のまま残っていた記載漏れを発見・訂正した。あわせて
  同セクションが挙げていた`trial_start_at`のworkshop作成時書き込み(`workshop_linking.py`の
  `create_workshop_from_linking_code()`で実装済み、README.mdフェーズ79の「次にやること」
  棚卸しでは解消済みと記録されていたが本設計文書側には未反映のままだった)についても
  同様に記載を訂正した。本セクションに残る未解消項目は実Stripe接続・Checkout Session発行
  フロー自体(オーナー承認待ち)のみであることを明記した。コード変更は無く、回帰確認として
  venture全体12ファイル(`python3 prototype/run_all_tests.py`)・schema検証30件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認不要な
  設計doc記載の欠落訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進、または想定顧客ヒアリング実施承認(pending-approval.md記載)を待つ間の他残課題棚卸し
  を優先候補とする。

最終更新: 2026-09-14 19:00 UTC(フェーズ118: trial-end-condition-design.md「6. 今後の
課題」がフェーズ52時点のまま放置され、フェーズ54・56で解消済みのWebhook対応2項目と
`trial_start_at`書き込みが「未着手」表記のまま残っていた記載漏れを発見・訂正。コード
変更は無し)

- フェーズ119(2026-09-14 23:00 UTC): course-set-pashaが本日22:00 UTCの定例更新で
  WebSearchにより確認したクレジットカード継続課金手数料の仮定値改訂(3.6%→4.3%、
  Stripe Billing自体の追加手数料0.7%が上乗せされるとの複数の独立した二次情報での
  記載一致を確認)は、course-set-pasha/subscription-billing-cost-estimate.md「Stripe
  Billing手数料率の一次情報確認」節が本venture(kura-pasha)を含む全4venture共通の
  前提(継続課金をStripe Billingで実現する設計)に影響すると明記していたにもかかわらず、
  本venture固有のunit-economics-estimate.mdには未反映のまま3.6%仮定が残っていた
  cross-venture parityのギャップを解消した。決済手数料の前提記述・月次粗利試算表
  (3プラン×キャッシュ有無)・従量課金(超過分)の粗利試算表・結論・残課題を4.3%仮定で
  再計算・更新した(粗利率はキャッシュなしで93.1〜94.1%〈改訂前93.8〜94.8%〉、キャッシュ
  利用時で94.6〜95.0%〈改訂前95.3〜95.7%〉に低下)。あわせて比較対象のcourse-set-pasha側
  粗利率も同venture側の改訂後数値(91.2〜94.4%)に更新し、aircon-pasha・
  line-reservation-aiのunit-economics-estimate.mdは本フェーズ時点でまだ3.6%仮定のまま
  未反映である旨を残課題として明記した。コード変更は無く、回帰確認としてventure全体
  12ファイル(`python3 prototype/run_all_tests.py`)・schema検証30件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認不要な
  ドキュメント内試算値の更新のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進、aircon-pasha・line-reservation-ai側への同様の改訂反映、または想定顧客ヒアリング
  実施承認(pending-approval.md記載)を待つ間の他残課題棚卸しを優先候補とする。

最終更新: 2026-09-14 23:00 UTC(フェーズ119: course-set-pashaで確認済みの決済手数料
仮定改訂〈3.6%→4.3%〉を本venture固有のunit-economics-estimate.mdに反映し、粗利率
試算表・結論・残課題を再計算・更新した。コード変更は無し)

- フェーズ120(2026-09-15 03:00 UTC): daily-scheduler-design.md 6節が「実LINE公式
  アカウント接続・Cloud Scheduler実行環境の構築がオーナー承認待ち」を理由に次回以降の
  課題としていたCloud Function G本体(送信配線)の実装に着手したところ、その理由自体が
  一部誤りだったことが判明した。`prototype/cloud_function_webhook.py`(フェーズ62)で
  `format_trial_end_notification_message()`が既に実装済みであり、`daily_scheduler.py`
  冒頭コメントの「本venture側でまだ実装していないため対象外」という記載が誤りだった
  (payment_suspension_owner_notification.py〈フェーズ116〉と同じくProtocol経由の
  依存注入・InMemoryStub検証で実クラウド接続なしにCloud Function本体自体は実装・テスト
  可能だった)。`prototype/daily_scheduler.py`に`send_trial_end_reports()`・
  `send_payment_failure_reminders()`・`run_daily_workshop_checks()`(2節のCloud
  Function G本体、3系統の送信を順に実行)を実装し、テスト8件を追加した。実際のCloud
  Scheduler設定・実LINE公式アカウント接続のみ引き続きオーナー承認待ちとして残る。詳細は
  daily-scheduler-design.md 6〜7節参照。venture全体12ファイル(`python3 prototype/
  run_all_tests.py`)・schema検証30件(`python3 schema/validate_test_cases.py`)いずれも
  パスを確認した。承認不要なコード実装・テスト追加・design doc記載訂正のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないためpending-
  approval.mdへの追記なし。

最終更新: 2026-09-15 03:00 UTC(フェーズ120: daily-scheduler-design.md 6節の記載誤りを
発見し、Cloud Function G本体の送信配線〈send_trial_end_reports()・
send_payment_failure_reminders()・run_daily_workshop_checks()〉を実装。テスト8件追加。
実クラウド接続〈Cloud Scheduler・LINE公式アカウント〉のみ引き続きオーナー承認待ち)

- フェーズ121(2026-09-15 07:00 UTC): aircon-pashaがフェーズ222(support-cost-
  estimate.md)で「cross-venture展開の第一弾」として着手した人的サポートコスト
  (オンボーディング・問い合わせ対応)試算の第二弾として、本venture固有の
  support-cost-estimate.mdを新規作成した。course-set-pasha版と同じ時給3,000円
  (未検証の仮置き)を採用しつつ、本venture固有の複数職人プラン(workshop共有)・
  契約者(contractor)譲渡フローに伴う追加対応工数を織り込み、2ヶ月目以降の月次対応
  コストを単一プラン相当500円・複数職人プラン相当500〜1,250円、運営者1人あたりの
  対応可能workshop数の目安を約60〜120workshopと試算した。あわせてunit-economics-
  estimate.mdの残課題1点目が「aircon-pasha・line-reservation-aiへの決済手数料4.3%
  改訂の反映待ち」としていたが、両venture側で既にフェーズ221・フェーズ相当時点で
  改訂済みだったにもかかわらず記載が同期更新されていなかった記載漏れを発見・訂正した。
  現金支出コストではなく機会費用のため既存の粗利率試算自体は変更していない。コード
  変更は無く、回帰確認としてventure全体12ファイル(`python3 prototype/
  run_all_tests.py`)・schema検証30件(`python3 schema/validate_test_cases.py`)
  いずれもパス(変更前と同じ結果)を確認した。承認不要なアイデア追加・ドキュメント
  新規作成・記載漏れ訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回はline-reservation-ai
  へのcross-venture展開(残り1件)、または他venture・アイデア領域の前進を優先候補と
  する。
- 最終更新: 2026-09-15 07:00 UTC

- フェーズ122(2026-09-15 10:00 UTC): craftsman-account-linking-design.md(フェーズ25)
  「未検証・残課題」節が、フェーズ25作成時点の3項目(usage_counterのworkshop_idキー
  読み替え・ダウングレード時の余剰メンバー扱い・契約者譲渡機能)をいずれも「未着手・
  次の課題」のまま記載し続けていたが、実際にはその後のフェーズ26(usage-counter-
  workshop-key-design.md)・フェーズ28(downgrade-excess-member-handling-design.md)・
  フェーズ33(contractor-transfer-design.md、以後contractor-transfer-*系ドキュメントに
  発展)でいずれも専用ドキュメントとして解消済みであり、データ構造まとめの表
  (`usage_counter/{workshop_id}`行)にも同様の古い記載が残っていた記載漏れを発見・
  訂正した。各項目に解消先ドキュメントへの参照を追記し、引き続き未着手のまま残るのは
  実LINE公式アカウント接続・Stripe接続・招待コード発行の実装(オーナー承認待ち)のみで
  あることを明記した。コード変更は無く、回帰確認としてventure全体12ファイル
  (`python3 prototype/run_all_tests.py`)・schema検証30件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認不要な
  ドキュメント記載漏れ訂正・アイデア追加のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。次回は他venture・
  アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-15 10:00 UTC

- フェーズ123(2026-09-15 11:00 UTC): line-reservation-aiフェーズ続き230「今後は
  4venture間の比較検討・実運用データ取得後の再検証が次の課題」を受け、course-set-pasha
  (フェーズ216)・aircon-pasha(フェーズ222)・kura-pasha(フェーズ121)・
  line-reservation-ai(フェーズ続き230)の4venture分のsupport-cost-estimate.mdを横断
  比較するcross-venture-support-cost-comparison.mdを新規作成した(kura-pashaフェーズ89の
  cross-venture-discover-compatibility-review.mdと同じ横断レビュー形式を踏襲)。2ヶ月目
  以降の月次対応コスト・月次粗利額に対する比率・運営者1人あたり対応可能上限を表形式で
  整理し、(1)対応コストの粗利額比率は4venture間で約24.5〜28%とばらつきが小さいこと、
  (2)運営者1人あたり対応可能上限はcourse-set-pasha(約120顧客)からline-reservation-ai
  (約40顧客)まで約3倍の開きがあること、(3)line-reservation-aiが「対応コスト絶対額
  最高」かつ「対応可能上限最少」の両方に該当する唯一のventureであり、サポート負荷軽減策
  (FAQ整備・セルフサービス化等)を優先検討すべき最有力候補と暫定的に順位付けできること、
  を示唆として整理した。あわせてcourse-set-pasha/support-cost-estimate.md「残課題」に
  本ドキュメントへの参照を追記した。いずれも4venture共通の未検証仮定(時給3,000円・月
  20時間上限)に基づく机上の比較であり、実運用データによる再検証が引き続き最優先の課題
  である旨を明記した。コード変更は無く、回帰確認としてventure全体12ファイル(`python3
  prototype/run_all_tests.py`)・schema検証30件(`python3 schema/validate_test_cases.py`)
  いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント新規作成・アイデア
  追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回はサポート負荷軽減策(FAQ整備等)の具体的検討、
  他venture・アイデア領域の前進を優先候補とする。
- フェーズ124(2026-09-15 14:00 UTC): 未走査の設計docの残課題棚卸しを継続し、
  payment-failure-dunning-design.md 6節「残課題」の記載が、フェーズ120
  (daily-scheduler-design.md 7節)で実際には対応済みだった「3日前リマインド専用
  スケジューラへの実送信配線」を、依然「次の課題」のまま記載し続けていた記載漏れ
  (フェーズ113・118・119・122等と同種のパターン)を発見・訂正した。
  `prototype/daily_scheduler.py`の`send_payment_failure_reminders()`が
  `run_daily_workshop_checks()`(Cloud Function G本体)から呼び出されるところまで
  実装・テスト済みであることを確認したうえで、該当箇所を打ち消し線化し、残るのは
  実LINE公式アカウント接続・実Cloud Scheduler構築・実オーナーLINEユーザーID設定という
  外部サービスへのアカウント作成・接続を伴う部分のみ(pending-approval.md 2026-09-15
  03:00 UTC記載の通りオーナー承認待ち)である旨を明記した。コード変更は無く、回帰確認
  としてventure全体12ファイル(`python3 prototype/run_all_tests.py`)・schema検証30件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な設計doc記載漏れの訂正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回はサポート負荷
  軽減策(FAQ整備等)の具体的検討、他venture・アイデア領域の前進を優先候補とする。
- フェーズ125(2026-09-15 23:00 UTC): フェーズ124の「サポート負荷軽減策(FAQ整備等)の
  具体的検討」に対応した。course-set-pasha・aircon-pasha・line-reservation-aiには既に
  ある契約者向けセルフサービスFAQ(owner-operation-self-service-faq.md)が本venture
  には未整備だったこと(aircon-pashaフェーズ224「次のステップ候補」でも指摘済み)を
  受け、本venture版を新規作成した。他3ventureには無い本venture固有の機能(複数職人
  プランの共同利用・解約権限、ダウングレード時の余剰メンバー扱い、契約者(工房主)
  譲渡)を中心にQ1〜Q8の8項目を既存設計docを参照根拠に整理した。これで4venture全ての
  契約者向けセルフサービスFAQ初回整理が完了した。コード変更は無く、回帰確認として
  venture全体12ファイル(`python3 prototype/run_all_tests.py`)・schema検証30件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要なドキュメント新規作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は本FAQへの導線
  設計(line-reservation-aiのowner-faq-routing-design.md相当の横展開)、または他venture・
  アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-15 23:00 UTC(フェーズ125: 契約者向けセルフサービスFAQ
  〈owner-operation-self-service-faq.md〉を新規作成し、4venture全ての横展開を完了。
  コード変更は無し)
- フェーズ126(2026-09-15 20:00 UTC): フェーズ125「次のステップ候補」だった本FAQへの
  導線実装に着手した。line-reservation-aiのowner-faq-routing-design.md(トークルームで
  「FAQ」→「Q1」〜「Q8」送信によりその場で内容を返信するコマンド方式)を本venture向けに
  横展開し、owner-faq-routing-design.md新規作成・`prototype/owner_faq_router.py`新規実装
  (LLM呼び出し・LINE送信を持たない純粋関数)を行った。本venture固有の複数職人プラン構造
  を踏まえ、判定対象は`workshop_store.get_contractor_user_id(workshop_id)`と一致する
  契約者本人のみに絞り、共同利用者(メンバー)からの同一文言送信は影響を受けず従来通り
  依頼メモとして処理される設計とした。`cloud_function_webhook.py`の
  `process_message_event()`に`_maybe_handle_owner_faq_command()`を新設して配線した
  (連携済み分岐で`process_memo_event()`へ委譲する前に判定)。テストは
  `prototype/test_owner_faq_router.py`新規作成(純粋関数の単体テスト)、
  `prototype/test_cloud_function_webhook.py`に3件追加(契約者のFAQトリガー・Q7照会・
  契約者以外からのFAQ送信が通常の生成フローにフォールバックすること)し、回帰確認として
  venture全体13ファイル(`python3 prototype/run_all_tests.py`)・schema検証30件
  (`python3 schema/validate_test_cases.py`)いずれもパス(新規追加分以外は変更前と同じ
  結果)を確認した。実LINE公式アカウント接続前でも机上実装・テストまで完結できるため
  外部サービスへの公開・アカウント作成等は発生しておらずpending-approval.mdへの追記は
  なし。次回はcourse-set-pasha・aircon-pashaへの同種導線の横展開、または他venture・
  アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-15 20:00 UTC(フェーズ126: 契約者向けセルフサービスFAQへの導線
  〈owner-faq-routing-design.md・prototype/owner_faq_router.py〉を新規実装し、
  line-reservation-aiに続き2venture目の横展開を完了)
- フェーズ127(2026-09-17 20:00 UTC): フェーズ126・owner-faq-routing-design.md 6節が
  残課題として挙げていた「『FAQ』という単語自体を契約者が思いつかない可能性があり、
  コマンドの存在をどう周知するか」に対応した。course-set-pasha・aircon-pashaと同じ
  考え方で、本venture固有の唯一確実な初回導線であるウェルカムメッセージ
  (`format_follow_welcome_message()`)の末尾に「トークルームで『FAQ』と送信すると
  いつでもご案内します。」の一文を追記した。既存の連携コード案内部分の文言・処理は
  変更していない。`test_cloud_function_webhook.py`に、ウェルカムメッセージ本文が
  実際に`owner_faq_router.is_owner_faq_menu_trigger()`のトリガーキーワード「FAQ」と
  一致することを検証するテストを1件追加し、venture全体98件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証30件
  (`python3 schema/validate_test_cases.py`)いずれもパスを確認した(このフェーズは
  コード・設計doc更新時に本README「最終更新」マーカーの追記漏れがあったため、
  本フェーズ128にて事後反映した)。承認不要なドキュメント更新・コード実装のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は発生しておらず
  pending-approval.mdへの追記なし。
- 最終更新: 2026-09-17 20:00 UTC(フェーズ127: ウェルカムメッセージ末尾へのFAQコマンド
  周知文言追記により、line-reservation-ai・course-set-pashaに続き3venture目の周知対応を
  完了)
- フェーズ128(2026-09-17 22:00 UTC): 他3venture(aircon-pasha・course-set-pasha・
  line-reservation-ai)には既にあるが本venture未着手だったdeployment-runbook.md自体の
  cross-venture parityギャップに対応した。aircon-pasha/deployment-runbook.mdの構成を
  踏襲しつつ、本venture固有の(1)課金・生成回数上限管理がworkshop単位である点
  (tech-stack.md・subscription-billing-data-model-design.md・usage-counter-workshop-
  key-design.md)、(2)複数職人プランの共同利用・ダウングレード時の余剰メンバー扱い
  (craftsman-account-linking-design.md・downgrade-excess-member-handling-design.md)、
  (3)Webhook受信用+日次スケジューラ用の2 Cloud Function構成(daily-scheduler-design.md・
  payment-failure-dunning-design.md、line-reservation-aiのFunction Cと同種で
  course-set-pasha・aircon-pashaの単一関数構成とは異なる)を反映した手順書を新規作成した。
  GCPプロジェクト作成・LINE公式アカウント開設・Stripeアカウント接続はいずれも
  アカウント作成・支払いを伴うためオーナー承認待ちの範囲であり、本フェーズは実行手順の
  机上整理のみに留めた(いずれのステップも未実行)。コード変更は無く、回帰確認として
  venture全体13ファイル(`python3 prototype/run_all_tests.py`)・schema検証30件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要なドキュメント新規作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は
  line-reservation-aiへの同種FAQ導線周知の横展開の要否確認、または他venture・
  アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-17 22:00 UTC(フェーズ128: deployment-runbook.mdを新規作成し、
  4venture全てでデプロイ手順書のcross-venture parityを達成。コード変更は無し)
- フェーズ129(2026-09-18 00:00 UTC): 他3venture(aircon-pasha・course-set-pasha・
  line-reservation-ai)には既にあるが本venture未着手だった`PortalLinkProvider`
  (Stripe Customer Portalリンク発行)の実装本体のcross-venture parityギャップに対応した。
  `prototype/cloud_function_webhook.py`のPortalLinkProvider Protocol自体は既存だったが、
  実装本体(`InMemoryPortalLinkProvider`スタブ以外)が無く、payment-failure-dunning-
  design.md・subscription-cancellation-scheduled-notification-design.mdが「未実装のため
  URLを差し込まない」前提としていた。本venture固有の事情として、`stripe_customer_id`が
  `user_id`ではなく`craftsman_workshop/{workshop_id}`側のフィールドであるため
  `user_id→workshop_id→stripe_customer_id`の2ホップ解決が必要な点、Billing Portalは
  checkout-initiation-flow-design.mdのCheckout Session開始と同じ「契約者本人限定」の
  権限モデルを適用すべき点(共同利用メンバーは対象外)が他venture3件との構造的な違いで
  あり、portal-session-provider-design.md(新規)に設計した上で`prototype/portal_session.py`
  に`StripePortalLinkProvider`を新規実装した。`prototype/test_portal_session.py`を新規
  作成(17件、契約者一致/不一致・workshop未紐付け・stripe_customer_id未登録・デフォルト
  session_creator未実装の各ケースを検証)し、payment-failure-dunning-design.md 6節の該当
  残課題を解消済みへ更新した。実`stripe.billing_portal.Session.create()`呼び出しへの
  差し替え・通知文言へのURL差し込み自体は、引き続き実Stripeアカウント接続(オーナー承認待ち、
  pending-approval.md参照)後の課題として残る(portal-session-provider-design.md 5節)。
  回帰確認としてventure全体14ファイル(`python3 prototype/run_all_tests.py`)・schema検証
  30件(`python3 schema/validate_test_cases.py`)いずれもパス(新規追加分以外は変更前と
  同じ結果)を確認した。承認不要なドキュメント新規作成・コード実装のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。次回は実Stripe接続後のURL差し込み配線、または他venture・アイデア領域の前進を
  優先候補とする。
- 最終更新: 2026-09-18 00:00 UTC(フェーズ129: PortalLinkProviderの実装本体
  〈portal-session-provider-design.md・prototype/portal_session.py〉を新規実装し、
  4venture全てでBilling Portalリンク発行実装のcross-venture parityを達成)
- フェーズ130(2026-09-18 定例更新): cross-venture-support-cost-comparison.md(フェーズ123)
  「結論・示唆」が「次の課題」として残していたFAQ整備等のサポート負荷軽減策について、
  2026-09-15〜18の定例更新で4venture全て(course-set-pasha・kura-pasha・aircon-pasha・
  line-reservation-ai)へのowner-faq-routing-design.md実装が既に完了していることを確認し、
  「FAQ自己解決導線の横展開完了と対応コストへの示唆」節を新設した。各ventureのFAQ項目数
  (course-set-pasha 6件・aircon-pasha 7件・line-reservation-ai 7件・kura-pasha 8件)を
  整理した上で、FAQがカバーする範囲(通常の使い方・料金プラン・解約方法の再質問)と
  カバーしない範囲(契約者譲渡・複数職人メンバー整理等、本人確認や個別状況判断を要する
  問い合わせ)を切り分け、「通常の使い方の再質問」区分の3〜5割程度が自己解決に置き換わる
  と仮定しても比較表の月次対応コスト全体を大きく動かす水準ではないという粗い見立てを
  記録した(根拠のない仮定値であることを明記)。比較表・順位付け自体は実測データが無いため
  据え置いた。コード変更は無く、回帰確認としてventure全体98件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証30件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認不要な
  ドキュメント更新のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回
  発生していないためpending-approval.mdへの追記なし。次回は実測データが得られるまでの間、
  他venture・アイデア領域の前進を優先候補とする。
- フェーズ131(2026-09-18 定例更新): course-set-pashaフェーズ221が発見した「オーナー向け
  FAQコマンドのトリガー『FAQ』・項目コード『Q1』〜の判定が半角英数字の入力のみを想定して
  おり、全角入力(『ＦＡＱ』『Ｑ１』)では一致しない」という想定漏れについて、
  line-reservation-aiフェーズ続き240に続き、本venture分の横展開を実施した。
  `_normalize_command_text()`(`unicodedata.normalize("NFKC", text)`を`strip().upper()`
  の前段に追加)を新設し、`is_owner_faq_menu_trigger()`・`match_owner_faq_item_code()`
  から呼び出すよう変更した。`prototype/test_owner_faq_router.py`に全角入力のテストを
  2件追加し、owner-faq-routing-design.md 7節に記録した。回帰確認としてventure全体100件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、98件→100件)・schema検証
  30件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した。承認不要な
  コード実装・ドキュメント更新のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。残るaircon-pashaへの
  同種横展開は次回ローテーション時の課題とした。
- 最終更新: 2026-09-18 定例更新(フェーズ131: オーナー向けFAQコマンドのトリガー・項目
  コード判定に全角入力対応〈NFKC正規化〉を追加。course-set-pashaフェーズ221の
  cross-venture横展開。テスト2件新規追加、venture全体100件・schema検証30件いずれも
  パス)
- フェーズ132(2026-09-18 16:00 UTC定例更新): 2件の記載漏れ(古い記載の訂正)を解消
  した。(1)owner-operation-self-service-faq.md「未検証の仮説」節が、フェーズ126で
  owner-faq-routing-design.mdとして実装済みのFAQ導線(トークルームで「FAQ」送信→
  Q1〜Q8返信)を「未設計」のままと記載していた(フェーズ125作成時点の記載が
  フェーズ126実装後も更新されていなかった)ため、導線実装済みである旨と、真に未検証
  なのは支援コスト削減効果の実測データである旨に訂正した。(2)owner-faq-routing-
  design.md 7節が、全角入力(NFKC正規化)対応の横展開について「残るaircon-pashaへの
  同種横展開のみが未対応」と記載していたが、aircon-pashaフェーズ229(2026-09-18
  13:00 UTC)で既に対応済みであることを確認し、4venture全ての対応完了へ訂正した。
  いずれもコード変更は無く、回帰確認としてventure全体100件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証30件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要なドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は他venture・
  アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-18 16:00 UTC(フェーズ132: owner-operation-self-service-faq.md・
  owner-faq-routing-design.mdに残っていた2件の記載漏れ〈FAQ導線実装済みの記載漏れ、
  aircon-pashaの全角入力対応完了の記載漏れ〉を訂正。コード変更は無く回帰確認のみ)
- フェーズ133(2026-09-18 20:00 UTC定例更新): pricing-plan.md「次のステップ候補」筆頭が
  「llm-api-cost-estimate.md相当の原価試算(本venture未実施)」としていたのを受け、
  本venture分を新規作成しようと着手したところ、`ventures/kura-pasha/llm-api-cost-
  estimate.md`が2026-09-06時点で既に作成済みであることを発見した(pricing-plan.mdの
  当該記載がフェーズ106前後の作成後に更新されず古いままだった、フェーズ84/85等と同種の
  記載漏れ)。既存のllm-api-cost-estimate.mdの内容を確認したところ、本venture固有の
  試算(シナリオA/B、Sonnet 5・Opus 5・Haiku 4.5別、最も保守的な組み合わせでも最安の
  従量単価150円に対し約5.7%にとどまるとの結論)・低頻度利用ゆえプロンプトキャッシュの
  効果が限定的との留意事項まで既に網羅済みで、内容自体に不足は無いことを確認した。
  pricing-plan.md「未検証の仮説」「次のステップ候補」の該当記載を、既に作成済みである
  旨へ訂正した。ファイルの新規作成は行わず(誤って重複作成しかけたが、既存ファイルを
  上書きする前に発見し原状復帰した)、コード変更も無く、回帰確認としてventure全体100件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証30件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要なドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回は対象候補
  (実在の鞍職人・馬具師)のロングリスト作成、または他venture・アイデア領域の前進を
  優先候補とする。
- 最終更新: 2026-09-18 20:00 UTC(フェーズ133: pricing-plan.mdが「本venture未実施」と
  古いまま記載していたllm-api-cost-estimate.mdが実際は2026-09-06作成済みだったことを
  発見し記載を訂正。ファイル内容自体は既に十分だったため新規作成はせず、コード変更も
  無く回帰確認のみ)
- 最終更新: 2026-09-18 22:00 UTC(フェーズ134: aircon-pashaのG8_busy_season_grumble_not_
  cancellation(フェーズ230)・course-set-pashaのCI6_busy_season_grumble_not_cancellation
  (フェーズ続き)と対になる、本venture厳守事項7a(iii)版の境界ケース(契約継続・解約の
  いずれにも触れない、修理依頼の立て込みを愚痴る表現がstatus=generatedに帰着することを
  固定するサンプル)をschema/validate_test_cases.pyにC4として新規追加し、cross-venture
  横展開した。schema検証31件(30件→31件)・venture全体100件いずれもパス。承認不要な
  ドキュメント・サンプル追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等
  は今回発生していないためpending-approval.mdへの追記なし。)
- フェーズ135(2026-09-18 23:00 UTC定例更新): initial-contact-message-draft.md
  (2026-09-06 18:00 UTC作成)の「次にやること(候補)」に残っていた2項目の記載漏れを
  発見・訂正した。(1)「customer-interview-design.md相当の質問項目リストを作成する」は
  同日後続フェーズ(19:00 UTC)で既にcustomer-interview-design.md(全13問)として作成
  済みだったにもかかわらず未反映のまま残っていた。(2)「ジャパンギャロップスインポーター
  の追加確認」も、candidate-longlist-draft.md第六弾(22:00 UTC)で既に追加確認済み
  (公開情報のみでは判断できず、優先順位1・2へのヒアリング実施後に改めて判断する方針で
  保留を維持)だったにもかかわらず、あたかも未着手であるかのような書きぶりが残っていた。
  いずれもフェーズ133と同種の「後続ドキュメントで前提が解消されたにもかかわらず起点側の
  記載が未更新のまま残る」cross-document parityの記載漏れパターン。文面草案・未確定事項
  本体の内容変更は無く、コード変更も無いため、回帰確認としてventure全体100件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証31件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要なドキュメント記載漏れの訂正のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。次回は
  ヒアリング実施の承認状況(2026-09-11 04:00 UTC記録分)の確認、または他venture・
  アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-18 23:00 UTC(フェーズ135: initial-contact-message-draft.mdの
  「次にやること」に残っていた2件の記載漏れ〈質問項目リスト作成・JGI追加確認、いずれも
  他ファイルで解消済み〉を訂正。コード変更は無く回帰確認のみ)
- フェーズ136(2026-09-19 04:00 UTC定例更新): aircon-pashaのG9_busy_grumble_not_
  checkout_intent(フェーズ231、2026-09-19 01:00 UTC)と対になる、本venture厳守事項
  7b(iii)版の境界ケースをschema/validate_test_cases.pyにC5_busy_grumble_not_checkout_
  intentとして新規追加し、cross-venture横展開した。フェーズ134で追加したC4が7a(iii)
  (解約意図との混同防止)側を固定したのに対し、本ケースは7b(iii)側で、有料プラン
  (複数職人プラン等)の申込・開始のいずれにも触れず「プラン」の語を含む繁忙の愚痴
  (例:「最近注文が多くてプランのことなんて考える暇もない」)が続いても、status=
  generatedとして通常どおり受注メモの出力を行い、checkout_noticeはNoneのままとなる
  ことを固定した。実LLMがこの区別を実際に守れるかは、他の厳守事項7b境界の検証と同様に
  実LLM接続後(オーナー承認待ち)の検証課題として引き続き残る。schema検証32件
  (31件→32件)・venture全体100件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)いずれもパス。承認不要なドキュメント・サンプル追加のみで、外部サービス
  への公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.md
  への追記なし。次回はcourse-set-pasha側にも同種7b(iii)境界(checkout intent版)の
  横展開が未着手か確認する、または他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-19 04:00 UTC(フェーズ136: aircon-pashaのG9_busy_grumble_not_
  checkout_intentと対になる、本venture厳守事項7b(iii)版の境界ケースをC5として新規
  追加。schema検証32件〈31件→32件〉・venture全体100件いずれもパス。コード実装は
  テストフィクスチャ追加のみ)
- フェーズ137(2026-09-19 08:00 UTC定例更新): 直前フェーズ(aircon-pashaフェーズ232、
  2026-09-19 07:00 UTC)で「本venture(prototype/workshop_linking.py)にも同型で
  未対応のまま残っている」と確認・記録されていた、連携コード・招待コードのNFKC全角
  入力対応を本venture側で実装した。course-set-pasha/aircon-pashaのuser_id_linking.py
  で先行実装済みのパターン(`unicodedata.normalize("NFKC", ...)`を`strip().upper()`の
  前段に適用)を、`resolve_linking_code()`(design 2節、workshop新規作成用)・
  `resolve_invite_code()`(design 11.2節、既存workshopへのメンバー追加用)の2箇所に
  同様に適用した。両コードともLINEトーク上での手入力を前提とし、コードのアルファベットが
  英数字のみ(`_CODE_ALPHABET`)である点も共通のため、正規化の妥当性は先行実装と同一の
  理由による。テスト2件追加(全角入力を受理することを確認、それぞれ1件ずつ)、venture
  全体101件→103件(`python3 -m unittest discover -s prototype -p "test_*.py"`
  および`python3 prototype/run_all_tests.py`、14ファイルいずれもOK)・schema検証32件
  いずれもパス(schema側は本修正の対象外のため件数変化なし)を確認した。承認不要な
  コード修正・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回はline-reservation-ai
  (LIFF方式のため今回のNFKC対応は非該当と既に確認済み)以外に本パターンの横展開漏れが
  残っていないか、または他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-19 08:00 UTC(フェーズ137: aircon-pashaフェーズ232が発見した
  未対応箇所〈workshop_linking.pyのresolve_linking_code()・resolve_invite_code()〉に
  NFKC全角入力対応を横展開。テスト2件追加〈101件→103件〉・schema検証32件いずれもパス)
- フェーズ138(2026-09-19 12:00 UTC定例更新): mvp-flow-draft.mdの棚卸しを行い、
  同ドキュメントの「残課題」節がフェーズ2〜4(2026-09-06)で既に解消済みの3項目
  (llm-system-prompt-draft.mdへの落とし込み、出力の構造化JSONフォーマット設計、
  区分ごとの出力2分岐ロジック)を未着手のまま記載し続けていたREADME記載漏れパターン
  (course-set-pashaフェーズ208・210・211等と同種)であることを発見し、各項目に
  解消済みフェーズ番号を追記して訂正した。判定ロジック・実装への変更は無く、回帰確認
  としてventure全体103件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証32件いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント
  記載漏れ訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生
  していないためpending-approval.mdへの追記なし。次回は他venture・アイデア領域の
  前進を優先候補とする。
- 最終更新: 2026-09-19 12:00 UTC(フェーズ138: mvp-flow-draft.mdの「残課題」節に
  残っていたフェーズ2〜4解消済み3項目の記載漏れを訂正。venture全体103件・schema検証
  32件いずれもパス、変更前と同じ結果)
- フェーズ139(2026-09-19 16:00 UTC定例更新): unfollow-billing-faq.md(フェーズ45、
  2026-09-08作成)の棚卸しを行い、3件の記載漏れ・事実誤りを発見・訂正した。(1)「前提の
  整理」節が「本venture自体、Stripe Webhook受信・PortalLinkProvider相当の実装がまだ
  無い段階であるため、検知バッチの設計はさらにその前提となるWebhook実装自体が整うまで
  着手できない」と記載していたが、Stripe Webhook受信(stripe-webhook-checkout-completed-
  design.md、フェーズ51、本節作成と同日中)・PortalLinkProvider相当の実装
  (portal-session-provider-design.md・`prototype/portal_session.py`のStripe
  PortalLinkProvider、フェーズ129)とも既に完了しており、フェーズ80・81の検知バッチ・
  オーナー通知実装ともあわせて前提が解消済みだった(フェーズ133・135・138と同種の
  cross-document parity記載漏れパターン)。(2)「文面の補足」節のFAQ返信テンプレート内
  「{Stripeカスタマーポータル URL}」プレースホルダの説明が同じくPortalLinkProvider未実装・
  Stripe Webhook未着手を理由としていたが、プレースホルダのまま残る理由は実装の有無では
  なく実Stripeアカウント接続待ち(オーナー承認待ち、pending-approval.md参照)のみである
  点に訂正した。(3)「今後の課題」がFAQ文面のlanding-page-copy-draft.mdへの反映について
  「同ファイル自体が本venture未作成のため」と記載していたが、確認したところ
  landing-page-copy-draft.mdは本ファイル作成(フェーズ45)より前のフェーズ17
  (2026-09-07 00:00 UTC)時点で既に新規作成済みであり、本ファイル作成時点からの事実
  誤りだったことが判明した(同ファイルのFAQセクションに本FAQ内容が未反映であること自体は
  現在も事実のため、反映自体は引き続き未対応の課題として残した)。いずれもコード変更は
  無く、回帰確認としてventure全体103件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`および`python3 prototype/run_all_tests.py`、14ファイルいずれもOK)・
  schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ
  結果)を確認した。承認不要なドキュメント記載訂正のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記
  なし。次回は同ファイル「未確定事項」3点目(craftsman-account-linking-design.mdの
  複数職人プラン共同利用者向け本人確認手段)の要確認状況の見直し、または他venture・
  アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-19 16:00 UTC(フェーズ139: unfollow-billing-faq.mdに残っていた
  3件の記載漏れ・事実誤り〈Stripe Webhook/PortalLinkProvider未実装記載〈フェーズ51・
  129で解消済み〉、landing-page-copy-draft.md未作成記載〈フェーズ17時点で既に作成済み〉〉
  を訂正。コード変更は無く回帰確認のみ、venture全体103件・schema検証32件いずれもパス)
- フェーズ140(2026-09-19 17:00 UTC、コミット69eeb29): フェーズ139「次回」で挙げた
  unfollow-billing-faq.md「未確定事項」3点目(複数職人プラン共同利用者向け本人確認手段)
  を見直した。旧文は「craftsman-account-linking-design.mdの契約者本人判定の仕組み自体が
  本venture未着手」としていたが、これは事実誤りだった。同ファイルの契約者本人判定
  (`contractor_user_id`と一致するuser_idのみに契約・解約操作権限を機械的に紐付ける仕組み)
  はフェーズ25〜26で既に設計・実装済みであり、共同利用者(`member_user_ids`)自身は
  そもそもStripe顧客・登録メールアドレスを持たず解約・請求操作の権限も一切持たない
  ことを確認した。これにより、(1)共同利用者からの問い合わせは常に契約者本人への
  取次ぎ案内で足り、共同利用者本人の身元確認は不要、(2)契約者本人を名乗る場合の確認は
  他venture3件と同水準の「登録メールアドレスの一致確認」で足りる、との結論に至り、
  「複数職人プラン固有の論点」節・「未確定事項」節の双方に反映してunfollow-billing-faq.md
  の未確定事項を解消した。判定ロジック・実装への変更は無く、回帰確認としてventure全体
  103件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証32件
  いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント記載訂正のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。なお本フェーズの作業自体はコミット69eeb29
  (2026-09-19 17:05 UTC)で実施済みだったが、README反映が漏れていたため本エントリとして
  事後反映した(course-set-pashaフェーズ220等と同種のREADME記載漏れパターン)。次回は
  他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-19 17:00 UTC(フェーズ140: unfollow-billing-faq.mdの「未確定事項」
  3点目〈複数職人プラン共同利用者向け本人確認手段〉を解消。共同利用者は解約権限を持たず
  常に契約者への取次ぎで足りる、契約者本人確認は他venture同水準のメール一致確認で足りると
  結論。コード変更は無く回帰確認のみ、venture全体103件・schema検証32件いずれもパス。
  作業自体はコミット69eeb29で実施済みだったREADME記載漏れの事後反映)
- フェーズ141(2026-09-20 02:00 UTC定例更新): landing-page-copy-draft.md(フェーズ17、
  2026-09-07作成)の「次のステップ候補」を棚卸ししたところ、2点が既に対応済みのまま
  未着手として記載され続けていたcross-document parityの記載漏れを発見・訂正した。
  (1)「legal-notices-draft.md相当の作成」はフェーズ19(2026-09-07 02:00 UTC)で
  legal-notices-draft.mdとして既に作成済み。(2)「LPコピーに対応するワイヤーフレームの
  作成」も2026-09-11 20:00 UTCでlanding-page-wireframe.mdとして既に作成済み(他venture
  同様cross-venture parityのギャップに対応する形で新規作成されていた)。3点目の
  「customer-interview-design.mdのヒアリング結果を踏まえた課題提起セクションの見直し」は
  ヒアリング実施自体が2026-09-11 04:00 UTC記録分のオーナー承認待ちのままのため、引き続き
  未着手として残した。コピー文言本体の内容変更は無く、コード変更も無いため、回帰確認として
  venture全体103件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を
  確認した。承認不要なドキュメント記載漏れの訂正のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。次回は
  他venture・アイデア領域の前進、または本ventureの他ドキュメントの棚卸しを優先候補とする。
- 最終更新: 2026-09-20 02:00 UTC(フェーズ141: landing-page-copy-draft.mdの「次のステップ
  候補」に残っていた2件〈legal-notices-draft.md作成・LPワイヤーフレーム作成〉が、実際には
  それぞれフェーズ19・2026-09-11 20:00 UTCで作成済みだった記載漏れを発見・訂正。コード
  変更は無く回帰確認のみ、venture全体103件・schema検証32件いずれもパス)
- フェーズ142(2026-09-20 08:00 UTC定例更新): course-set-pashaフェーズ230(2026-09-20
  06:00 UTC)が「本venture・aircon-pasha・kura-pasha共通の未確定事項」として横展開候補に
  挙げていた、決済代行サービス側の都度課金(従量課金)対応可否の調査結果を本ventureへ
  反映した。pricing-plan.mdの「未確定事項」(従量課金には決済代行サービス側での都度課金
  対応可否確認が必要)を、course-set-pashaが調査したStripe BillingのMeters機能(利用の
  都度Meter Eventを送信すると請求サイクル終了時に自動集計・請求書反映する仕組み)により
  技術的に対応可能であることを確認した結論を根拠に解消済みへ更新した。コード変更は無く、
  回帰確認としてventure全体103件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要なドキュメント記載更新のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。次回は他venture・アイデア領域の前進を優先候補とする。
- 最終更新: 2026-09-20 08:00 UTC(フェーズ142: course-set-pashaが調査したStripe Billing
  Meters機能による都度課金対応可否の結論をpricing-plan.mdの「未確定事項」に反映し解消済みへ
  更新。コード変更は無く回帰確認のみ、venture全体103件・schema検証32件いずれもパス)
- フェーズ143(2026-09-20 09:00 UTC定例更新): market-research.md「残課題」に残っていた
  「対象候補のロングリスト作成」に着手した。WebSearchで実在の鞍職人・馬具職人を再検索し、
  新規候補として日野純一さん・菜月さん(北海道、2014年開業の個人〜夫婦経営の馬具職人、
  修理・カスタマイズ対応)を追加確認した。あわせてグレイズブラン(革製品修理専業店、
  馬具クリーニングも扱うが新規制作は対象外の見込み)を革研究所と同種の参考情報として、
  株式会社日本馬事普及・CAVALLOを既製品販売中心と見受けられるためソメスサドルと同様に
  直接のターゲット候補から除外する暫定判断を記録した。実際の連絡先(電話・メール
  アドレス等)の収集・記録、候補への連絡・ヒアリング依頼はオーナー承認が必要なアクション
  のため、本フェーズでは事業者名・業態の確認までにとどめ、連絡先情報は記載していない
  (新規のpending-approval.md追記も無し、既存の2026-09-11 04:00 UTC記録分の範囲内)。
  ロングリスト自体は候補を発見次第拡充していく継続課題として残す。コード変更は無く、
  回帰確認としてventure全体103件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要な市場調査・ドキュメント追記のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回は他venture・アイデア領域の前進、またはロング
  リストの他候補発見を優先候補とする。
- 最終更新: 2026-09-20 09:00 UTC(フェーズ143: market-research.mdの「対象候補のロング
  リスト作成」に着手し、WebSearchで新規候補(日野純一さん・菜月さん)を追加確認、参考
  情報・除外候補も整理。コード変更は無く回帰確認のみ、venture全体103件・schema検証32件
  いずれもパス)
- フェーズ144(2026-09-20 10:00 UTC定例更新): market-research.mdのロングリスト作成を継続し、
  前回(2026-09-13 08:00 UTC)「職人による個別修理受注か完成品販売中心かスニペットのみ
  では未判別」として残していた株式会社渡辺馬具をWebSearchで再確認した。公式サイトに
  「競馬用・競技用馬具販売 通販 馬具修理専門店」と明記されており、通販主軸としつつ独立
  した修理専用ページも持つ、既製品販売中心の事業者と個人職人の中間的な業態と判断し、
  直接のターゲット候補にはせず革研究所・グレイズブランと同種の参考事業者として整理した。
  あわせて新たに発見した「馬具職人工房」(Instagram・楽天/Yahoo!出店)は、出品商品が
  スマートフォンケース等の革小物中心で鞍・馬具本体の受注制作・修理を手掛けている確証が
  得られなかったため、ロングリストには加えず要再確認の参考情報にとどめた。実際の連絡先
  収集・候補への連絡はオーナー承認が必要なアクションのため未着手のまま。コード変更は
  無く、回帰確認としてventure全体103件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要な市場調査・ドキュメント追記のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回も他venture・アイデア領域の前進、またはロング
  リストの他候補発見を優先候補とする。
- 最終更新: 2026-09-20 10:00 UTC(フェーズ144: market-research.mdのロングリスト作成を
  継続。未判別だった渡辺馬具を通販主軸の参考事業者として整理、新規発見の「馬具職人工房」
  は要再確認にとどめた。コード変更は無く回帰確認のみ、venture全体103件・schema検証32件
  いずれもパス)

- フェーズ145(2026-09-20 11:00 UTC定例更新): market-research.mdのロングリスト作成を
  さらに継続し、WebSearchで「馬具店 鞍 修理 承ります 個人 職人 ブログ 乗馬クラブ」を
  再検索した。新規候補として、主業務は乗馬靴修理だが鞍のベルト部分の個別修理も手掛ける
  ベテラン職人「乗馬靴修理ヒロさん」(アメブロ)を発見し、既存候補(鞍・馬具の修理を
  主軸とする事業者)とは区別した「鞍付随部品・周辺用品を含む乗馬用品修理職人」の参考例
  としてロングリストに追加した。あわせて発見した「馬の鞍話」ブログは運営者が職人か
  乗馬愛好家個人かスニペットのみでは未判別のため要再確認にとどめた。実際の連絡先収集・
  候補への連絡はオーナー承認が必要なアクションのため引き続き未着手のまま。コード変更は
  無く、回帰確認としてventure全体103件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要な市場調査・ドキュメント追記のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回も他venture・アイデア領域の前進、またはロング
  リストの他候補発見を優先候補とする。
- フェーズ146(2026-09-20 12:00 UTC定例更新): market-research.mdの残課題だった
  「要再確認」候補の再調査に着手し、前回(フェーズ144)要再確認にとどめていた
  「馬具職人工房」をWebSearchで「馬具職人工房 Creema 鞍 馬装品 オーダーメイド」と
  再検索した。楽天・メルカリでの出品は従来どおり革小物中心だったが、Creemaの
  ギャラリー自己紹介文で「乗馬用・競馬用の馬具、馬装品、馬車道具…等を手掛け、
  オーダーメイドのご要望に対応」との記載を新たに確認した。実際の鞍本体の制作・
  修理実例(写真付き納品事例等)はスニペットからは依然確認できないため、既存の
  主軸候補(ライディングショップ池上等)と同列には扱わず、「鞍・馬装品のオーダー
  メイド対応を謳う副次候補」としてロングリストに参考記載するに格上げした。実際の
  連絡先収集・候補への連絡はオーナー承認が必要なアクションのため引き続き未着手の
  まま。コード変更は無く、回帰確認としてventure全体103件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証32件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な市場調査・ドキュメント追記のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回も他venture・アイデア領域の前進、またはロングリストの他候補発見を優先候補と
  する。
- 最終更新: 2026-09-20 12:00 UTC(フェーズ146: market-research.mdの「要再確認」
  候補だった「馬具職人工房」を再調査し、Creema自己紹介文で馬装品・オーダーメイド
  対応の記載を確認、「副次候補」としてロングリストに格上げ記載。コード変更は無く
  回帰確認のみ、venture全体103件・schema検証32件いずれもパス)
- フェーズ147(2026-09-20 13:00 UTC定例更新): market-research.mdのロングリスト
  作成をさらに継続し、WebSearchで「鞍職人 馬具修理 個人 承ります オーダーメイド
  ブログ 乗馬」を再検索した。既存候補(乗馬靴修理ヒロさん、馬の鞍話、ライディング
  ショップ池上、グレイズブラン、エクウスワールド)は状況の変化なし。新たに発見
  した「JODHPURS(ジョッパーズ)」(株式会社ワールドマーケット運営)・「ボロ
  ライディングショップ(BORO)」(有限会社、東京都練馬区)はいずれも輸入・通販
  中心の法人であり、個人職人による受注制作・修理という本venture対象の業態とは
  異なると判断したため、ソメスサドル・CAVALLO等と同種の除外候補(参考事業者)
  として整理した。実際の連絡先収集・候補への連絡はオーナー承認が必要なアクション
  のため引き続き未着手のまま。コード変更は無く、回帰確認としてventure全体103件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を
  確認した。承認不要な市場調査・ドキュメント追記のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。次回も他venture・アイデア領域の前進、またはロングリストの他候補発見を
  優先候補とする。
- 最終更新: 2026-09-20 13:00 UTC(フェーズ147: market-research.mdのロングリスト
  作成を継続。新規発見の「JODHPURS」「ボロライディングショップ」はいずれも輸入・
  通販中心の法人と判明したため除外候補として整理。コード変更は無く回帰確認のみ、
  venture全体103件・schema検証32件いずれもパス)
- フェーズ148(2026-09-20 15:00 UTC定例更新): market-research.mdのロングリスト
  作成をさらに継続し、WebSearchで「鞍 修理 承ります 個人 職人 手縫い 馬具
  ブログ」「馬具 鞍 修理 個人事業主 工房 ホームページ 見積もり 依頼」を再検索
  した。既存候補(ソメスサドル・Apion・ライディングショップ池上・グレイズ
  ブラン・馬の鞍話・levol等)は状況の変化なし。新たに発見した「FREEWILL
  WORKS」(皮革衣料・皮革製品全般のサイズ直し・修理工房、馬具修理は取扱
  カテゴリの一つ)は、既出のグレイズブランと同種の「皮革製品修理業者が馬具
  修理も付随的に手掛けるパターン」に該当すると判断し、鞍・馬具の受注制作・
  修理を主軸とする既存候補とは区別した参考事業者としてロングリストに整理した。
  個人〜小規模の鞍・馬具専業職人の新規発見には至らなかった。コード変更は無く、
  回帰確認としてventure全体103件(`python3 -m unittest discover -s prototype
  -p "test_*.py"`)・schema検証32件(`python3 schema/validate_test_cases.py`)
  いずれもパス(変更前と同じ結果)を確認した。承認不要な市場調査・ドキュメント
  追記のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生
  していないためpending-approval.mdへの追記なし。次回も他venture・アイデア
  領域の前進、またはロングリストの他候補発見を優先候補とする。
- 最終更新: 2026-09-20 15:00 UTC(フェーズ148: market-research.mdのロングリスト
  作成を継続。新規発見の「FREEWILL WORKS」は皮革製品修理業者が馬具修理も
  付随的に手掛けるパターンと判断し参考事業者として整理。コード変更は無く回帰
  確認のみ、venture全体103件・schema検証32件いずれもパス)
- フェーズ149(2026-09-20 16:00 UTC定例更新): market-research.mdが「要再確認」
  候補として残していた「馬の鞍話」(l-phoenix.sblo.jp)の運営者をWebSearchで
  再確認した。同ブログの記事副題から、運営元が「レザークラフト・フェニックス」
  (1926年創業・大阪なんばのレザークラフト材料店、革・金具・工具・教則本の
  販売が主軸)であることを確認し、既出のFREEWILL WORKS・グレイズブランと同種の
  「レザークラフト材料店・皮革製品修理業者が馬具修理の問い合わせに付随的に対応
  するパターン」の参考事業者として整理し直した(運営者不明という理由での要
  再確認は解消)。鞍・馬具の受注制作・修理を主軸とする既存の最優先候補(ライディング
  ショップ池上・Apion等)とは事業の重心が異なるため、ロングリストの最優先候補には
  加えない。個人〜小規模の鞍・馬具専業職人の新規発見には至らなかった。実際の連絡先
  収集・候補への連絡はオーナー承認が必要なアクションのため引き続き未着手のまま。
  コード変更は無く、回帰確認としてventure全体103件(`python3 -m unittest discover
  -s prototype -p "test_*.py"`)・schema検証32件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な市場調査・ドキュメント追記のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回も他venture・アイデア領域の前進、またはロングリストの他候補発見を優先候補と
  する。
- 最終更新: 2026-09-20 16:00 UTC(フェーズ149: market-research.mdの「要再確認」
  候補だった「馬の鞍話」の運営者を再確認し、レザークラフト材料店「フェニックス」
  運営と判明。FREEWILL WORKS等と同種の参考事業者として整理し直した。コード変更は
  無く回帰確認のみ、venture全体103件・schema検証32件いずれもパス)
- フェーズ150(2026-09-20 19:00 UTC定例更新): 第144〜149弾でmarket-research.mdに
  分散していた「ロングリスト作成の継続」の探索結果(乗馬靴修理ヒロさん・馬具職人
  工房の格上げ・FREEWILL WORKS・馬の鞍話/フェニックス・JODHPURS・ボロライディング
  ショップの計5件)が、本来の正式な優先順位付け記録場所であるcandidate-longlist-
  draft.mdに統合されないまま2026-09-06 22:00 UTC(第六弾)以降更新が止まっていた
  cross-document parityのずれを発見し、candidate-longlist-draft.md第七弾として
  統合・反映した(優先順位自体〈1: ライディングショップ池上、2: エクウスワールド、
  候補継続: 馬具職人工房・Apion-leather craft lab、保留: ジャパンギャロップス
  インポーター、除外: LEVOL〉に変更は無し)。あわせてinterview-candidate-selection-
  criteria.md「未検討事項」に残っていた3項目(初回コンタクト文面草案作成、候補数
  拡充、ヒアリング対象目標合計の検討)が、実際にはいずれも他ドキュメントで対応済み・
  方針確定済みだった記載漏れを発見・訂正した。市場調査の方向性としては、個人〜小規模
  の鞍・馬具専業職人の新規発見が6フェーズ連続で得られていないため、次回以降は同種の
  WebSearchによるロングリスト拡充よりも他venture・アイデア領域の前進を優先候補とする。
  コード変更は無く、回帰確認としてventure全体103件(`python3 -m unittest discover -s
  prototype -p "test_*.py"`)・schema検証32件(`python3 schema/validate_test_cases.py`)
  いずれもパス(変更前と同じ結果)を確認した。承認不要なドキュメント整理・記載漏れ
  訂正のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生して
  いないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-20 19:00 UTC(フェーズ150: market-research.mdに分散していた
  ロングリスト探索結果をcandidate-longlist-draft.md第七弾に統合、interview-
  candidate-selection-criteria.mdの「未検討事項」3項目の記載漏れを訂正。優先順位・
  選定基準本体の変更は無し。コード変更は無く回帰確認のみ、venture全体103件・
  schema検証32件いずれもパス)
- フェーズ151(2026-09-20 23:00 UTC定例更新): フェーズ150の記録が「次回以降は
  ロングリスト拡充よりも他venture・アイデア領域の前進を優先候補とする」としていた
  ことを踏まえ、market-research.mdの追加探索ではなく、aircon-pasha/output-samples-
  validation.md・course-set-pasha/output-samples-validation.mdに相当する文書が
  本ventureにまだ存在していなかったcross-venture parityのギャップに着手した。
  schema/validate_test_cases.pyの正常系23件・ネガティブ9件(計32件)を1文書に
  まとめたoutput-samples-validation.mdを新規作成し、各ケースの想定シナリオ・
  検証結果・残る未検証事項(実LLM接続後の検証課題であるプロンプト遵守率・
  厳守事項7a(iii)/7b(iii)の境界誤検知防止等)を整理した。既存のllm-quality-
  verification-plan.md・llm-quality-verification-results-template.mdとの役割分担
  (本文書はスキーマ/cross-fieldレベルの机上検証結果、両文書は実LLM接続後の判定基準・
  記録先)も明記した。コード変更は無く、回帰確認としてventure全体103件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認
  した。承認不要な新規ドキュメント作成のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-20 23:00 UTC(フェーズ151: schema/validate_test_cases.pyの
  正常系23件・ネガティブ9件を1文書にまとめたoutput-samples-validation.mdを新規
  作成し、cross-venture parityのギャップを解消。コード変更は無く回帰確認のみ、
  venture全体103件・schema検証32件いずれもパス)
- フェーズ152(2026-09-21 03:00 UTC定例更新): support-cost-estimate.md(フェーズ121)
  「残課題」に残っていた「サポート対応の外部委託・セルフサービス化によるコスト削減
  余地は未検討」に、course-set-pashaフェーズ233の横展開として着手した。
  support-cost-selfservice-reduction.mdを新規作成し、既存資産(owner-operation-
  self-service-faq.mdの8問、onboarding-guide.md、landing-page-copy-draft.mdの
  FAQ4問)を棚卸しした。本venture固有の点として、契約者譲渡はcontractor-transfer-
  design.md等によりLINE公式アカウント上の申請〜確認〜完了/期限切れフロー自体が
  既に自動化されている点を踏まえ、フロー自動化+FAQ(Q7)の両輪で他項目より
  セルフサービス化効果が相対的に大きいと整理した。一方、landing-page-copy-draft.md
  のFAQに「単一プランかworkshop共有プランか」の選び方を案内する項目が無いギャップ、
  workshopメンバー招待手順の契約者向け平易な案内が未整備である点を新たに発見し
  残課題とした。コード変更は無く、回帰確認としてventure全体103件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認
  した。承認不要な新規ドキュメント作成のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 03:00 UTC(フェーズ152: support-cost-selfservice-
  reduction.mdを新規作成し、course-set-pashaフェーズ233の横展開としてサポート対応
  セルフサービス化の削減余地を検討。契約者譲渡フローの自動化+FAQの両輪という
  本venture固有の強みを整理する一方、プラン選択案内・招待手順案内の未整備という
  新規ギャップを発見。コード変更は無く回帰確認のみ、venture全体103件・schema検証
  32件いずれもパス)
- フェーズ153(2026-09-21 04:00 UTC定例更新): フェーズ152が残課題として残した
  「landing-page-copy-draft.mdのFAQに単一プランとworkshop共有プランの選び方の
  案内が無い」ギャップに対応した。pricing-plan.mdのプラン比較表(想定顧客像列・
  月間生成回数上限)を顧客向けの平易な文章に言い換え、FAQセクションに5問目
  (「ライト・スタンダード・複数職人プラン、どれを選べばよいですか?」)として
  追加した。あわせてsupport-cost-selfservice-reduction.md(フェーズ152)の残課題
  該当箇所に対応済みの取り消し線を付けた。もう一方の残課題(workshopメンバー招待
  手順の契約者向け案内)は本フェーズの範囲では未着手のまま残る。コード変更は無く、
  回帰確認としてventure全体103件(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)・schema検証32件(`python3 schema/validate_test_cases.py`)いずれも
  パス(変更前と同じ結果)を確認した。承認不要な既存ドキュメントの追記のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 04:00 UTC(フェーズ153: landing-page-copy-draft.mdのFAQに
  プラン選択案内〈5問目〉を追加し、フェーズ152が発見したギャップの1点を解消。
  コード変更は無く回帰確認のみ、venture全体103件・schema検証32件いずれもパス)
- フェーズ154(2026-09-21 08:00 UTC定例更新): フェーズ153が「本フェーズの範囲では
  未着手のまま残る」としていたもう一方の残課題(workshopメンバー招待手順の契約者向け
  平易な案内が未整備)に対応した。craftsman-account-linking-design.md 5節・11節の
  招待コード発行〜転送〜解決フローの設計内容を顧客向けの平易な文章に言い換え、
  owner-operation-self-service-faq.mdにQ9(「複数職人プランで仲間の職人を招待したい
  (招待手順)」)として追加した。既存のQ4(共同利用時の解約権限)は招待後の運用
  ルールを扱うのに対し、Q9は「職人を追加したい」と送ってから招待コードを転送し
  相手が参加するまでの初回手順そのものを扱う点で役割を分担する。あわせて
  support-cost-selfservice-reduction.md「残課題」の該当箇所に対応済みの取り消し線を
  付けた。コード変更は無く、回帰確認としてventure全体103件(`python3 -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証32件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な既存ドキュメントへの追記のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 08:00 UTC(フェーズ154: craftsman-account-linking-design.md
  5節・11節の招待コードフローを顧客向けに言い換え、owner-operation-self-service-
  faq.mdにQ9として追加。support-cost-selfservice-reduction.mdの残課題1点を解消。
  コード変更は無く回帰確認のみ、venture全体103件・schema検証32件いずれもパス)
- フェーズ155(2026-09-21 12:00 UTC定例更新): 4venture全て(course-set-pasha
  フェーズ233・kura-pashaフェーズ152・aircon-pashaフェーズ244・line-reservation-ai
  フェーズ続き255〜256)でsupport-cost-selfservice-reduction.mdの削減率試算が出揃った
  ものの、cross-venture-support-cost-comparison.md(フェーズ123、初回サポートコスト
  試算の横断比較)に相当する専用の比較ドキュメントがまだ無く、line-reservation-ai
  フェーズ続き256の4venture比較コメントが自ドキュメント内の追記に留まっていた
  cross-document parityのギャップを発見した。cross-venture-support-selfservice-
  reduction-comparison.mdを新規作成し、4venture分の継続対応削減率(course-set-pasha
  2割弱・kura-pasha契約者譲渡1/3程度/複数職人招待3〜4割・aircon-pasha約3割・
  line-reservation-ai約半減)を1つの比較表に集約した。削減率の楽観度合いに約2倍の
  開きがあること、kura-pashaのみ「フロー自体の自動化」(FAQでなく)を削減手段の
  主軸に据えている点が他3venture(FAQ・案内文書中心)と質的に異なることを観察として
  整理した。各venture固有の試算の前提・計算根拠自体は変更していない。コード変更は
  無く、回帰確認としてventure全体103件(`python3 -m unittest discover -s prototype
  -p "test_*.py"`)・schema検証32件(`python3 schema/validate_test_cases.py`)いずれも
  パス(変更前と同じ結果)を確認した。承認不要な新規ドキュメント作成のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 12:00 UTC(フェーズ155: cross-venture-support-selfservice-
  reduction-comparison.mdを新規作成し、4venture分のセルフサービス化削減率試算を
  1つの比較表に集約。削減率の楽観度合いの開き・kura-pasha固有の「フロー自動化」
  主軸の違いを観察として整理。コード変更は無く回帰確認のみ、venture全体103件・
  schema検証32件いずれもパス)
- フェーズ156(2026-09-21 16:00 UTC定例更新): unit-economics-estimate.md(フェーズ121)
  「残課題」1点目に残っていた「決済手数料4.3%〈基本手数料3.6%+Stripe Billing追加
  手数料0.7%〉はStripe公式の一次情報での確認が未実施」に再度着手した。WebSearchで
  「Stripe Japan 決済手数料」を検索し、PAY.JP・note.com(SaaS飯)・クラスメソッド
  DevelopersIO・enhanceit.jpの4件の独立した二次情報で「国内発行クレジットカード
  決済3.6%、Stripe Billing追加0.7%」の一致を再確認した。あわせてstripe.com/pricing・
  stripe.com/billing/pricingへのWebFetchによる一次情報直接確認を試みたが、本実行
  環境のネットワークegressポリシーでstripe.comドメイン自体がブロックされており
  取得不能(EGRESS_BLOCKED)だった。したがって一次情報確認は本フェーズでも未達成の
  まま残り、実装着手時に決済代行サービス選定と併せて本環境以外での確認が必要という
  結論に変更はない。コード変更は無く、回帰確認としてventure全体103件(`python3 -m
  unittest discover -s prototype -p "test_*.py"`)・schema検証32件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認
  不要な調査・既存ドキュメントへの追記のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 16:00 UTC(フェーズ156: 決済手数料4.3%について独立した二次
  情報4件の一致を再確認したが、stripe.com自体へのアクセスが本実行環境でブロックされ
  ており一次情報での確認は引き続き未達成であることを確認。コード変更は無く回帰確認
  のみ、venture全体103件・schema検証32件いずれもパス)
- フェーズ157(2026-09-21 20:00 UTC定例更新): llm-quality-verification-plan.md
  (フェーズ135)の判定基準表8行目(厳守事項8)が「post_generation_checks.py相当の
  絵文字パターン検出、本venture未実装分は本検証時に流用可否を確認」として残していた
  未実装項目に対応した。course-set-pasha/aircon-pashaのprototype/post_generation_
  checks.pyはsns_post/line_web_notice等その2venture固有のスキーマに紐づく実装のため
  単純な流用はできないと判断し、kura-pasha自身のschema/output.schema.jsonに合わせて
  prototype/post_generation_checks.pyを新規実装した。course-set-pashaのSNS投稿文向け
  絵文字ルール(1〜2個まで許容)とは異なり、本ventureは厳守事項8(絵文字は終始不使用)
  に合わせ全10種の出力本文(order_summary.body〜workshop_invite_notice.body)で
  絵文字ゼロを求めるcheck_no_emoji_anywhere()とした。あわせて、既存のvalidate_
  cross_field_rules()がstatus値に応じたフィールドのnull/非null依存関係(構造)のみを
  検証し本文テキストの内容自体は未検証だった間隙を埋める形で、(1)厳守事項6(会員管理
  等への不応答)の機械チェック化(check_no_out_of_scope_topics_in_generated_output）、
  (2)厳守事項4のcategory一致がフィールド値だけでなく本文の実際の記述(「修理」の
  言及有無)とも整合しているかの検証(check_delivery_notice_category_text_
  consistency、新規発見の追加チェック)、(3)厳守事項7a(iv)のポータルリンク・手続き
  完了文言の本文整合性検証(check_subscription_notice_consistency、course-set-pasha
  のPORTAL_KEYWORDSに本venture固有の実際の文言「リンク」を追加)、(4)(5)厳守事項
  7b(i)・7c(i)のincludes_checkout_url/includes_invite_codeが常にfalseである設計の
  本文側裏付け(実URL・招待コードらしき6文字トークンの不在確認、招待コードは
  craftsman-account-linking-design.md 2節・11.1節と同じ31種アルファベットの6文字
  仕様に合わせた正規表現とした)、をあわせて実装した。schema/validate_test_cases.pyの
  TEST_CASES(G1・G2・OOS1・C1〜C5・M1・M2・CT1・CT2・CTC1〜CTC3・CTE1・CO1〜CO3・
  WIR1・WIR2の21件)がいずれも新チェックに違反しないことを確認したうえで、各チェック
  関数の意図的な違反ケース(ネガティブテスト)をあわせてtest_post_generation_checks.py
  として新規作成した(24件)。llm-quality-verification-plan.mdの該当行も実装済みの
  状態に更新した。新規テスト24件追加、回帰確認としてventure全体127件(`python3
  prototype/run_all_tests.py`、103件→127件)・schema検証32件(`python3
  schema/validate_test_cases.py`)いずれもパスを確認した。実LLM呼び出しは行っておらず
  (APIキー取得はオーナー承認待ち、pending-approval.md参照)、機械チェック自体がLLMの
  厳守事項違反を確実に検出できるわけではないヒューリスティックである点はcourse-set-
  pasha/aircon-pashaの既存実装と同じ限界として残る。承認不要なコード実装・テスト
  追加・既存ドキュメントへの記載更新のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-21 20:00 UTC(フェーズ157: llm-quality-verification-plan.mdが
  未実装のまま残していたprototype/post_generation_checks.pyを本venture固有のschemaに
  合わせて新規実装〈絵文字ゼロ・会員等キーワード不在・category本文整合性・ポータル
  リンク整合性・checkout URL/招待コード不在の6チェック〉。新規テスト24件追加、
  回帰確認としてventure全体127件・schema検証32件いずれもパス)
- フェーズ158(2026-09-22 00:00 UTC定例更新): craftsman-account-linking-design.md
  11.3節「未検証・残課題」が「複数職人プランのmember_user_ids上限数は未確定、無制限の
  まま運用してよいか要検討、次の課題とする」として残したままだった記載が、実際には
  同ファイル11.7節(フェーズ102)で契約者含め5名を暫定上限として決定し
  `prototype/workshop_linking.py`の`MAX_MEMBER_COUNT`として実装済み(pricing-plan.mdにも
  反映済み)であることを発見・訂正した。あわせて11.4節(フェーズ98)の「人数上限は未着手
  のまま残す」という記載も、11.7節が後続フェーズで対応済みである旨を明記する形に訂正
  した。コード変更は無く、回帰確認としてventure全体127件(`python3 prototype/run_all_
  tests.py`)・schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパス
  (変更前と同じ結果)を確認した。承認不要な既存ドキュメントの記載訂正のみで、外部
  サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。
- 最終更新: 2026-09-22 00:00 UTC(フェーズ158: craftsman-account-linking-design.md
  11.3節・11.4節に残っていた「member_user_ids上限数は未着手」という記載が、実際には
  11.7節〈フェーズ102〉で5名上限として決定・実装済みだった記載漏れを発見・訂正。
  コード変更は無く回帰確認のみ、venture全体127件・schema検証32件いずれもパス)
- フェーズ159(2026-09-22 04:00 UTC定例更新): support-cost-selfservice-reduction.md
  (フェーズ152)「残課題」に残っていた「他venture(aircon-pasha・line-reservation-ai)
  については両ventureでの同種の検討は未着手のまま残る」という記載が、実際には
  aircon-pashaフェーズ244(2026-09-21 09:00 UTC)・line-reservation-aiフェーズ続き
  255〜256(同日10:00〜11:00 UTC)で両venture固有のsupport-cost-selfservice-
  reduction.mdが既に作成済みであり、さらにフェーズ155(同日12:00 UTC)でcross-
  venture-support-selfservice-reduction-comparison.mdとして4venture分の横断比較
  まで完了済みだった記載漏れを発見・訂正した。本項目はフェーズ152作成時点では
  正しかったが、その後の他venture側の前進(フェーズ152より後)に記載更新が追いついて
  いなかったもの。コード変更は無く、回帰確認としてventure全体127件(`python3
  -m unittest discover -s prototype -p "test_*.py"`)・schema検証32件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な既存ドキュメントの記載訂正のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-22 04:00 UTC(フェーズ159: support-cost-selfservice-
  reduction.mdの残課題に残っていた「aircon-pasha・line-reservation-aiは両venture
  未着手」という記載が、実際にはフェーズ152より後の両venture側の前進(フェーズ244・
  続き255〜256)とフェーズ155の横断比較により既に解消済みだった記載漏れを発見・
  訂正。コード変更は無く回帰確認のみ、venture全体127件・schema検証32件いずれも
  パス)
- フェーズ160(2026-09-22 07:00 UTC定例更新): course-set-pashaフェーズ241
  (2026-09-22 05:00 UTC)が発見した「schema statusにフィールドを追加したまま返信文
  組み立て関数〈format_reply_text()〉への配線を忘れる」バグ(該当status受信時に
  `ValueError`で契約者への返信が失敗する)について、同フェーズが申し送っていた他
  venture横断確認のうち本venture分を実施した。craftsman-account-linking-design.md
  11.5節(フェーズ100)でschema拡張した`workshop_invite_request`/
  `workshop_invite_request_unclear`の2statusが、`cloud_function_webhook.py`の
  `format_reply_text()`に一度も分岐追加されないまま60フェーズ(フェーズ100〜159)
  残っていた同型のバグを発見した。`format_reply_text()`に
  `workshop_invite_notice.body`をそのまま返す分岐を追加して修正し、
  `test_cloud_function_webhook.py`に`test_process_memo_event_workshop_invite_
  request_returns_notice_body`・同`_unclear_`版の2件を新規追加した。詳細は
  craftsman-account-linking-design.md 11.11節参照。回帰確認としてventure全体
  (`python3 prototype/run_all_tests.py`、15ファイル全件)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(test_cloud_function_
  webhook.py単体はcheck()呼び出し343件、修正前比+2件)を確認した。承認不要な
  バグ修正・テスト追加のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。line-reservation-ai・
  aircon-pashaについては未確認のまま残っており、次回以降の課題とする。
- 最終更新: 2026-09-22 07:00 UTC(フェーズ160: course-set-pashaフェーズ241の
  申し送りを受け、format_reply_text()未配線バグの横断確認〈本venture分〉を実施。
  workshop_invite_request/workshop_invite_request_unclearの2statusが
  フェーズ100からformat_reply_text()に配線されないまま残っていたバグを発見・修正、
  テスト2件追加。venture全体15ファイル・schema検証32件いずれもパス。
  line-reservation-ai・aircon-pashaは未確認のまま次回以降の課題)
- フェーズ161(2026-09-22 11:00 UTC定例更新): フェーズ160が「line-reservation-ai・
  aircon-pashaについては未確認のまま残っており、次回以降の課題とする」としていた
  横断確認を実施した。aircon-pasha・course-set-pashaはいずれも本venture同様
  「LLM出力のstatus値1つを中央の`format_reply_text()`で分岐する」設計を採用しており、
  両venture共通のschema/output.schema.json status enum(generated/out_of_scope/
  insufficient_input/cancellation_intent/downgrade_intent/cancellation_unclear/
  checkout_intent/pricing_inquiry/checkout_intent_unclearの9種)を実際の
  `prototype/cloud_function_webhook.py`の`format_reply_text()`分岐と1件ずつ突き合わせた
  結果、両venture共9種全てが分岐済みで新たな未配線は発見されなかった(course-set-pasha
  フェーズ241・aircon-pashaフェーズ249でそれぞれ既に修正済みのため)。line-reservation-ai
  は他3venture(本venture・course-set-pasha・aircon-pasha)と異なり、単一の中央関数で
  status値を分岐する設計自体を採用しておらず、`engine.py`内で5種のintent
  (new_booking/cancel/change/faq/escalation)ごとに専用の`format_*_message()`系関数
  (`format_confirmation_message()`・`format_cancel_confirmed_message()`・
  `format_change_started_message()`・faq_segments処理・escalation処理等)を呼び出し元が
  直接呼び分ける構成のため、「schemaにフィールドを追加したのに中央分岐への配線を忘れる」
  という今回発見された不具合パターンはそのままの形では当てはまらないことを確認した。
  同種のリスクがあるとすれば5種のintentいずれかに対応する専用ハンドラ自体の未実装という
  より粗い粒度の欠落になるはずだが、5種いずれも対応する実装(`cancel_booking()`・
  `change_booking()`・faq_segments処理・escalation処理・通常予約確定フロー)が既に
  揃っていることを確認し、粗い粒度の欠落も見当たらなかった。以上によりフェーズ160の
  申し送り事項は解消済みとする。コード変更は無く、回帰確認として本venture全体
  (`python3 prototype/run_all_tests.py`、15ファイル)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な既存コードの監査・確認のみで、外部サービスへの公開・アカウント作成・
  支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-22 11:00 UTC(フェーズ161: フェーズ160が申し送った
  line-reservation-ai・aircon-pashaの横断確認を実施。aircon-pasha・course-set-pashaは
  status enum9種が`format_reply_text()`に漏れなく配線済みで新たな不具合は無し。
  line-reservation-aiは中央分岐方式を採用しておらずintentごとの専用関数呼び分け方式の
  ため同型のバグパターンはそのまま当てはまらないが、5種intent全てに対応実装済みで
  粗い粒度の欠落も無いことを確認。コード変更は無く回帰確認のみ、venture全体15ファイル・
  schema検証32件いずれもパス)
- フェーズ162(2026-09-22 16:00 UTC定例更新): 4venture(aircon-pasha・course-set-pasha・
  kura-pasha・line-reservation-ai)のventuresフォルダ内ファイル名を横断比較し、他3venture
  には存在するが本venture(kura-pasha)には同名ファイルが無い候補8件
  (checkout-session-plan-selection-design・prompt-caching-design・
  stripe-webhook-event-dispatch-design・stripe-webhook-http-entry-point-design・
  stripe-webhook-signature-verification-design・subscription-billing-cost-estimate・
  trial-end-scheduler-design・trial-start-anchor-decision)を抽出し、いずれも本venture
  固有の未着手課題(実装漏れ)ではなく、既存の別ファイルに統合済みの内容であることを
  1件ずつ確認した。具体的には、(a)署名検証・イベント種別ディスパッチ・HTTPエントリ
  ポイントの3ファイルは他venture(course-set-pasha・aircon-pasha)がフェーズ93〜95・
  125〜127で個別ファイルに分けて設計したのに対し、本ventureはフェーズ51作成の
  stripe-webhook-checkout-completed-design.mdで同じ範囲を1本化して設計しており、実装も
  `prototype/stripe_webhook.py`の`verify_stripe_signature()`・`receive_stripe_webhook()`
  (署名検証・イベントディスパッチ・HTTPエントリポイントを1関数に集約)として既に完了
  している、(b)trial-start-anchor-decisionはtrial-end-condition-design.md(フェーズ47)
  2節で本venture固有の結論(起点は「initial生成成功時」ではなく「workshop作成時」、
  他venture2件とは異なる結論に至った理由も含む)として既に確定済み、(c)prompt-caching-
  designはllm-api-cost-estimate.md・tech-stack.mdに、(d)trial-end-scheduler-designは
  daily-scheduler-design.mdに、(e)checkout-session-plan-selection-designは
  subscription-plan-sync-design.mdに、(f)subscription-billing-cost-estimateは
  unit-economics-estimate.mdに、それぞれ相当する内容が既に存在することを確認した。
  以上により、ファイル名の一致のみで判定するcross-venture parity監査は本venture
  ではfalse positiveを生みやすい(本ventureは低頻度受注特性〈月次課金より一括契約に
  近い運用〉のため他3venture〈course-set-pasha・aircon-pasha・line-reservation-ai〉と
  ファイル構成の切り方自体が異なる)ことが判明したため、今後の同種監査ではファイル名
  比較だけで「未着手」と即断せず、本フェーズで確認した対応関係表(上記(a)〜(f))を
  参照した上で実際の内容を確認することとする。コード変更は無く、回帰確認として
  venture全体127件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と
  同じ結果)を確認した。承認不要な既存ドキュメントの棚卸し・確認のみで、外部サービス
  への公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.md
  への追記なし。
- 最終更新: 2026-09-22 16:00 UTC(フェーズ162: 4venture間のファイル名比較で
  本ventureに無いように見えた8件を1件ずつ確認し、いずれも別ファイルへの統合済み
  内容・本venture固有の設計判断であり実装漏れではないことを確認。ファイル名比較の
  false positiveリスクを記録し、今後の監査手順に対応関係表を残した。コード変更は
  無く回帰確認のみ、venture全体127件・schema検証32件いずれもパス)
- フェーズ163(2026-09-22 20:00 UTC定例更新): onboarding-guide.md(フェーズ96作成)
  手順2・「次のステップ候補」に残っていた「代表者以外の職人を同一workshopに追加登録する
  具体的な手順(2人目以降の連携コード発行・workshopへの合流方法)はcraftsman-
  account-linking-design.md未確定のまま」という記載が、実際にはその後のフェーズ97〜104
  (craftsman-account-linking-design.md 5節・11.1〜11.4節、招待コード〈
  pending_workshop_invites〉の発行・解決・workshop合流のロジック)で設計・実装・
  テストとも解消済みであるにもかかわらず7日以上未反映のまま取り残されていた
  cross-document parityの記載漏れを発見した。onboarding-guide.md手順2に、代表者による
  招待コード発行(「職人を追加したい」の意思表示→招待コード発行→転送)、追加される
  職人がLINE友だち追加後に招待コードを送ると既存workshopへ合流する流れ、契約者含め
  5名の暫定上限(フェーズ102)を実装済みの内容として追記し、「次のステップ候補」から
  当該項目を削除した。実装コード自体への変更は無く、回帰確認としてventure全体687件
  (`python3 prototype/run_all_tests.py`、15ファイル全件)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要なドキュメント記載訂正のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-22 20:00 UTC(フェーズ163: onboarding-guide.mdの「次のステップ候補」に
  7日以上残っていた「代表者以外の職人の追加登録手順は未確定」という記載が、実際には
  フェーズ97〜104(招待コード方式)で解消済みだったcross-document parityの記載漏れを
  発見・訂正。実装済みの招待コードフローを手順2に反映し、該当の次のステップ候補項目を
  削除。コード変更は無く回帰確認のみ、venture全体687件・schema検証32件いずれもパス)
- フェーズ164(2026-09-23 00:00 UTC定例更新): onboarding-guide.md「次のステップ候補」に
  残っていた「本ガイドの各ステップを、想定顧客ヒアリング(customer-interview-design.md)の
  設問に『導入のどのステップで最も不安・手間を感じるか』『複数職人プランの場合、代表者以外の
  職人が自分で送信する運用を実際に望むか』を確認する項目として反映できないか検討する」に
  対応した。customer-interview-design.mdの問11(導入障壁の確認)に、onboarding-guide.mdの
  4ステップ(①LINE友だち追加、②フォームでの連携コード入力、③接続テスト・試験生成、
  ④本番運用開始)のうちどのステップに最も不安・手間を感じるかを問う小問を追記し、複数職人
  プラン検討者向けの条件付き新設問13(代表者以外の職人が自分のLINEアカウントから直接送信する
  運用を望むか、代表者による代行送信の方が実態に合うか)を新設した(全13問→全14問、旧問13
  〈E区分〉は問14に繰り下げ)。onboarding-guide.mdの当該「次のステップ候補」項目は対応済みの
  旨を明記する形に更新した。実際のヒアリング実施(職人・工房への連絡)はオーナー許可が必要な
  アクションのため引き続き未実施。コード変更は無く、回帰確認としてventure全体687件
  (`python3 prototype/run_all_tests.py`、15ファイル全件)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な既存ドキュメントの拡充のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-23 00:00 UTC(フェーズ164: onboarding-guide.mdが残していた
  「ヒアリング設問への導入障壁・複数職人プラン運用実態の反映検討」という次のステップ候補に
  対応。customer-interview-design.mdの問11に導入ステップ別の不安確認を追記し、複数職人プラン
  検討者向けの条件付き新設問13を追加(全13問→全14問)。ヒアリング実施自体は未実施。
  コード変更は無く回帰確認のみ、venture全体687件・schema検証32件いずれもパス)
- フェーズ165(2026-09-23 05:00 UTC定例更新): customer-interview-design.mdフェーズ164の
  「次のステップ候補」に残っていた「line-reservation-aiのinterview-rehearsal-script.mdに
  相当するリハーサル台本を作成し、質問数14問(条件付き設問1問含む)が想定時間に収まるか
  机上で検証する」に対応した。既存のinterview-rehearsal-script.md(フェーズ63作成、全13問
  当時の版のまま7日以上未更新でcross-document parityのずれが生じていた)を、フェーズ164の
  改訂内容(問11へのonboarding-guide.md 4ステップ別不安確認の追記、複数職人プラン検討者向け
  条件付き新設問13、旧問13〈スコープ限定〉の問14への繰り下げ)に合わせて改訂した。想定
  タイムテーブルをD(導入障壁、Q11〜12)2分→2.5分に、新設のD'(条件付きQ13)0.5分を追加し、
  目標時間を13分→14分(Q13が対象外の場合は13.5分)に机上で見積もった。Q11のト書きに
  onboarding 4ステップの読み上げ手順を追加し、新Q13のト書き(候補1・候補2いずれも代表個人が
  主回答者と想定されるため、事前に複数職人の有無を確認してから設問要否を判断する運用)を
  新設、旧Q13(スコープ限定)をQ14に繰り下げた。リハーサル確認ポイントのチェックリストにも
  Q11追加小問・Q13スキップ判定の2項目を追加した。実際のリハーサル実施・候補への連絡は
  オーナー許可が必要なアクションのため引き続き未実施。コード変更は無く、回帰確認として
  venture全体687件(`python3 prototype/run_all_tests.py`、15ファイル全件)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な既存ドキュメントの改訂のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-23 05:00 UTC(フェーズ165: customer-interview-design.mdフェーズ164の
  改訂〈問11への4ステップ別不安確認、条件付き新設問13、旧問13の問14への繰り下げ〉を
  interview-rehearsal-script.mdに反映し、cross-document parityのずれを解消。タイムテーブル・
  Q11ト書き・新Q13ト書き・チェックリストを更新。リハーサル実施自体は未実施。コード変更は
  無く回帰確認のみ、venture全体687件・schema検証32件いずれもパス)
- フェーズ166(2026-09-23 09:00 UTC定例更新): course-set-pashaのchatbot-first-response-
  feasibility.md(フェーズ234)・そのフェーズ248(2026-09-23 04:00 UTC)が「aircon-pasha・
  kura-pashaは同一アーキテクチャのため横展開可能性が高い、実移植は各venture側へ申し送り」と
  していた申し送りに対応し、本venture(鞍パシャッと)固有のFAQ・業務特性を踏まえたチャット
  ボット一次受付自動化の技術的検討をchatbot-first-response-feasibility.mdとして新規作成した。
  tech-stack.mdの単方向バッチ処理構成がcourse-set-pasha・aircon-pashaと同一であることを
  確認し、line-reservation-aiとは異なり選択肢2(LLMによる意図分類+定型回答方式)を適用
  できる前提が揃っていることを確認した。本venture固有の論点として、(1)契約者譲渡が
  静的FAQ(owner-operation-self-service-faq.md Q7)だけでなく専用の自動化フロー
  (contractor-transfer-design.md等)を既に持つため、意図分類のカテゴリ設計では「制度説明」
  と「実際の操作(専用フロー側)」を分離する必要があること、(2)「修理可否の判断」に関する
  質問はFAQ的な表現と専門的判断(mvp-flow-draft.mdの厳守事項により不介入と定める領域)の
  境界が曖昧になりやすく、意図分類のフェイルセーフ方針をcourse-set-pasha以上に明確化する
  必要があること、の2点を整理した。実装・実LLM呼び出し・実LINE接続は行っていない。回帰
  確認としてventure全体687件(`python3 prototype/run_all_tests.py`、15ファイル全件、
  変更前と同数)・schema検証32件(`python3 schema/validate_test_cases.py`、変更前と同じ
  結果)いずれもパスを確認した(ドキュメント新規作成のみでコード変更は無い)。承認不要な
  ドキュメント新規作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回
  発生していないためpending-approval.mdへの追記なし。次回候補: 意図分類プロンプト・
  エスカレーション導線の具体設計、またはaircon-pasha側での同種検討の実施。
- 最終更新: 2026-09-23 09:00 UTC(フェーズ166: course-set-pashaの申し送りに対応し、
  chatbot-first-response-feasibility.mdを本venture向けに新規作成。契約者譲渡の専用フローと
  FAQ回答の役割分離、修理可否判断の境界ケースをフェイルセーフで人的対応に倒す必要性の
  2点を本venture固有の論点として整理。コード変更は無く回帰確認のみ、venture全体687件・
  schema検証32件いずれもパス)
- フェーズ167(2026-09-23 11:00 UTC定例更新): フェーズ166の残課題だった意図分類プロンプト・
  エスカレーション導線の具体設計に着手し、chatbot-intent-classification-design.mdを新規
  作成した。course-set-pashaのchatbot-intent-classification-escalation-design.md
  (フェーズ235)を土台に、本venture固有の設計として、(1)既存の解約意図検知・契約者
  譲渡意図検知(contractor-transfer-design.md)を新設の意図分類レイヤーより常に手前で
  実行する分岐順序を明記し、契約者譲渡の「操作」と「制度概要説明(faq_contractor_
  transfer_overview)」の誤分類を構造的に回避する設計とした、(2)owner-operation-
  self-service-faq.mdのQ1〜Q9を6分類(memo_processing_request/faq_plan/faq_howto/
  faq_cancel/faq_contractor_transfer_overview/other_needs_human)に整理した、
  (3)「修理可否の判断」の境界ケースを「特定の個体・状態への言及が含まれるか」という
  具体的な判定基準で`other_needs_human`側へ倒すフェイルセーフ方針を明文化した、
  (4)エスカレーション通知文言に「修理可否等の専門的判断への言及を含む可能性があります」
  という本venture固有の補足を追加した。実装・実LLM呼び出し・実LINE接続は行っていない。
  回帰確認としてventure全体687件(`python3 prototype/run_all_tests.py`、15ファイル
  全件、変更前と同数)・schema検証32件(`python3 schema/validate_test_cases.py`、
  変更前と同じ結果)いずれもパスを確認した(ドキュメント新規作成のみでコード変更は無い)。
  承認不要なドキュメント新規作成のみで、外部サービスへの公開・アカウント作成・支払い・
  送信等は今回発生していないためpending-approval.mdへの追記なし。次回候補: 意図分類
  プロンプトの具体的な文面(LLM呼び出し部分)の設計、`prototype/`へのマッピング層・
  エスカレーション通知ヘルパーの実装、またはaircon-pasha側での同種検討の実施。
- 最終更新: 2026-09-23 11:00 UTC(フェーズ167: chatbot-intent-classification-design.mdを
  新規作成。意図分類の6分類・既存フローとの分岐順序・修理可否境界ケースのフェイルセーフ・
  エスカレーション通知文言を設計。コード変更は無く回帰確認のみ、venture全体687件・
  schema検証32件いずれもパス)
- フェーズ168(2026-09-23 14:00 UTC定例更新): フェーズ167の残課題だった意図分類プロンプトの
  具体的な文面設計に着手し、chatbot-intent-classification-llm-prompt-draft.mdを新規作成
  した。aircon-pashaのchatbot-intent-classification-llm-prompt-draft.md(フェーズ257)を
  土台に、本venture固有の6分類(memo_processing_request/faq_plan/faq_howto/faq_cancel/
  faq_contractor_transfer_overview/other_needs_human)向けのシステムプロンプト草案を
  作成した。design.md 0節の分岐順序(解約意図検知・契約者譲渡意図検知は本プロンプトより
  手前で実行)をプロンプト自体には含めずコード側の呼び出し順序で担保する設計、design.md
  2節のフェイルセーフ方針(修理可否の境界判定)を判定順位の2番目(中核機能の次、FAQ4分類
  より前)に独立配置してfaq_howtoとの誤分類リスクを構造的に下げる設計、の2点を本venture
  固有の要点として整理した。実装・実LLM呼び出し・実LINE接続は行っていない。回帰確認として
  venture全体687件(`python3 prototype/run_all_tests.py`、15ファイル全件、変更前と同数)・
  schema検証32件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれもパス
  を確認した(ドキュメント新規作成のみでコード変更は無い)。承認不要なドキュメント新規
  作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: `faq_intent_to_code()`相当のマッピング層・
  エスカレーション通知送信ヘルパーの`prototype/`配下への実装、またはaircon-pasha側での
  同種検討の実施。
- 最終更新: 2026-09-23 14:00 UTC(フェーズ168: chatbot-intent-classification-llm-prompt-
  draft.mdを新規作成。本venture固有6分類向けのシステムプロンプト草案、分岐順序の
  コード側担保、修理可否境界判定の判定順位2番目への独立配置を設計。コード変更は無く
  回帰確認のみ、venture全体687件・schema検証32件いずれもパス)
- フェーズ169(2026-09-23 15:00 UTC定例更新): フェーズ167・168が進めていた意図分類の
  設計作業とは別に、owner_faq_router.py(フェーズ126作成、契約者向け「FAQ」→
  「Q1」〜「Q8」コマンド応答)がowner-operation-self-service-faq.mdのQ9(複数職人プラン
  への招待手順、フェーズ154で追加)に対応しておらず、`test_owner_faq_router.py`が
  `match_owner_faq_item_code("Q9")`をわざわざ「範囲外」としてテストしていた
  cross-document parityの記載漏れ(実装漏れ)を発見した。owner-operation-self-service-
  faq.mdのQ9本文を基に、`_FAQ_HEADINGS`・`_FAQ_ANSWERS`にQ9を追加し、
  `render_owner_faq_menu_message()`・`render_owner_faq_answer_message()`が対応する
  よう実装した(LLM呼び出し・LINE送信・通知ログ記録を行わない純粋関数という既存設計は
  変更していない)。あわせてtest_owner_faq_router.pyの「Q1〜Q8」前提のテスト
  (全件ループ範囲、メニュー見出し一覧、範囲外コード判定)をQ1〜Q9前提に更新し、
  Q9の回答本文が招待コードに言及することを確認する新規テストを1件追加した。
  回帰確認として`python3 prototype/run_all_tests.py`で15ファイル全件[OK]、
  test_owner_faq_router.py単体では`python3 -m unittest`で18件→19件(Q9追加分1件増)が
  いずれもパス、`python3 schema/validate_test_cases.py`は32件中32件パス(変更前と
  同じ結果、本フェーズはowner_faq_router.py側のみの変更でLLM出力スキーマには影響しない)
  であることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  chatbot-intent-classification-design.md「残課題」の`faq_intent_to_code()`相当の
  マッピング層(新設の意図分類カテゴリ→本モジュールのQ番号への変換)の実装、または
  aircon-pasha・line-reservation-ai・course-set-pasha側で同種のFAQ追加とコマンド
  応答実装の間にずれが無いかの横断確認。
- 最終更新: 2026-09-23 15:00 UTC(フェーズ169: owner_faq_router.pyがowner-operation-
  self-service-faq.mdのQ9(招待手順、フェーズ154追加)に未対応だったcross-document
  parityの記載漏れ(実装漏れ)を発見・解消。`_FAQ_HEADINGS`・`_FAQ_ANSWERS`にQ9を追加し、
  test_owner_faq_router.pyのQ1〜Q8前提テストをQ1〜Q9に更新・新規テスト1件追加。
  run_all_tests.py 15ファイル全件[OK]、schema検証32件いずれもパス)
- フェーズ170(2026-09-23 16:00 UTC定例更新): フェーズ167・168の残課題だった
  (1) `faq_intent_to_code()`相当のマッピング層、(2) エスカレーション通知送信ヘルパー、
  (3) memo_processing_request判定時への一言追加、の3点を実装し、
  `prototype/chatbot_intent_router.py`を新規作成した。course-set-pashaの
  prototype/chatbot_intent_router.py(フェーズ236)を土台に、本venture固有の6分類
  (course-set-pashaは5分類)に合わせ、(a)`faq_cancel`→Q3・`faq_contractor_transfer_
  overview`→Q7の1対1マッピングと、Q1/Q5/Q6にまたがる`faq_plan`・Q2/Q4/Q8/Q9にまたがる
  `faq_howto`はメニュー全体(`render_owner_faq_menu_message()`)を返す設計、
  (b)chatbot-intent-classification-design.md 3節の通知文言(本venture固有の「修理可否等の
  専門的判断への言及を含む可能性があります」の一文を含む)をそのまま実装した
  `send_chatbot_escalation_notification()`、(c)chatbot-intent-classification-llm-
  prompt-draft.md「設計上の要点4」が課題としていた複合入力(受注メモ+FAQ質問)対策の
  `append_faq_followup_hint()`、を実装した。送信基盤は新規追加せず、既存の
  subscription_cancellation_notification.pyのLinePushClient/LinePushDeliveryErrorと
  payment_suspension_owner_notification.pyのOWNER_LINE_USER_ID_PLACEHOLDERをそのまま
  再利用した(本venture内で運営者宛送信先を複数箇所で個別定義しない方針を踏襲)。
  実LLMによる意図分類自体(自由入力→6分類への分類)は引き続き対象外(オーナー承認待ちの
  実LLM接続領域)で、分類結果が既に得られている前提での配線のみを実装した。
  `test_chatbot_intent_router.py`を新規作成し29件のテストケースを追加した。回帰確認
  として`python3 prototype/run_all_tests.py`で16ファイル全件[OK](15→16ファイル、
  新規ファイル追加分)、`python3 schema/validate_test_cases.py`は32件中32件パス
  (変更前と同じ結果、本フェーズはLLM出力スキーマに影響しないprototype/配下のみの
  変更)であることを確認した。承認が必要なアクション(支払い・アカウント作成・外部
  公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  上記3関数を実際のLINEメッセージ受信ハンドラ(`cloud_function_webhook.py`)へ配線する
  設計(現時点では意図分類結果を受け取る前提の`route_chatbot_intent()`単体のみで、
  webhook側からの呼び出しは未接続)、またはaircon-pasha側での同種検討の実施
  (course-set-pashaフェーズ248・本ventureフェーズ167の申し送り事項として引き続き残る)。
- 最終更新: 2026-09-23 16:00 UTC(フェーズ170: `prototype/chatbot_intent_router.py`を
  新規作成し、faq_intent_to_code()マッピング層・エスカレーション通知送信ヘルパー・
  memo_processing_request判定時への一言追加を実装。新規テスト29件追加。
  run_all_tests.py 16ファイル全件[OK]、schema検証32件いずれもパス)
- フェーズ171(2026-09-24 定例更新): フェーズ170の「次回候補」だった
  `chatbot_intent_router.py`3関数の`cloud_function_webhook.py`への配線設計に
  着手し、chatbot-intent-classification-wiring-design.mdを新規作成した。配線設計
  そのものより先に、chatbot-intent-classification-design.md(フェーズ167)0節の
  前提(「解約意図検知(厳守事項7a)・契約者譲渡意図検知(contractor-transfer-
  design.md 3節)は新設の意図分類より手前で実行される既存の独立ロジックである」)を
  実装コードで検証したところ、この2つはいずれも独立した事前チェックではなく、
  `process_generation_request()`が呼ぶ受注メモ生成LLMコール単体
  (schema/output.schema.jsonの19-status enumの一部として出力される)の内部でのみ
  判定されることを発見した。この結果、「解約したい」等メモらしき内容を含まない
  解約意図表明が、新設の意図分類レイヤー配線後は`faq_cancel`(Q3の制度説明のみで
  実ポータルURLを含まない回答)に誤誘導され、既存の解約フロー(実URL付き案内)に
  到達できなくなるという実害を具体的に特定した。修正方針として、フェイルセーフ
  方針2節ルール1(メモらしき内容の優先)の適用範囲を「解約・ダウングレード・
  契約者交代の意思表示そのもの」にも拡張し、当該メッセージは`memo_processing_
  request`側へ振り分けて既存の受注メモ生成LLMコールへ一本化させる方針を確定した。
  この方針を前提に、新設Protocol`ChatbotIntentClassificationClient`(分類失敗時は
  memo_processing_requestへフェイルセーフ)を導入し、`process_message_event()`の
  `_maybe_handle_owner_faq_command()`(既存の明示コマンド判定、変更なし)の後段・
  `process_memo_event()`委譲の前段に意図分類コールを挿入する配線案を設計した。
  クライアント未接続時(実LLM接続がオーナー承認待ちの間)はこのステップ自体を
  丸ごとスキップし、フェーズ170時点までと同じ挙動を維持する後方互換設計とした。
  実装・実LLM呼び出しは行っていない、机上の設計・既存設計文書の前提検証のみ。
  回帰確認としてventure全体16ファイル全件(`python3 prototype/run_all_tests.py`)・
  schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と
  同じ結果、ドキュメント新規作成のみでコード変更は無い)を確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: `faq_contractor_transfer_overview`
  側の同種実害シナリオの再検証、および本フェーズの方針をchatbot-intent-
  classification-design.md 2節・chatbot-intent-classification-llm-prompt-draft.md
  本体へ正式反映すること。
- 最終更新: 2026-09-24(フェーズ171: chatbot-intent-classification-wiring-design.md
  を新規作成。配線設計に先立ち、既存の解約意図検知・契約者譲渡意図検知が独立した
  事前チェックではなく受注メモ生成LLMコール内部の判定であることを発見し、
  「解約したい」等が新設意図分類レイヤーで`faq_cancel`に誤誘導され実ポータルURLを
  含む既存フローに届かなくなる実害を特定。フェイルセーフ方針の拡張と配線案を設計。
  コード変更は無く回帰確認のみ、venture全体16ファイル全件・schema検証32件いずれも
  パス)
- フェーズ172(2026-09-24 20:00 UTC定例更新): フェーズ171の次回候補だった、
  「解約・ダウングレード・契約者交代の意思表示そのものをmemo_processing_request
  優先の対象に含める」方針をchatbot-intent-classification-design.md・
  chatbot-intent-classification-llm-prompt-draft.mdへ正式反映した。design.mdは
  0節(当初の「呼び出し順序による分岐」設計を、フェーズ171で判明した実装上の制約と
  「2節ルール1の分類ルール拡張による代替担保」への訂正として書き換え)・1節
  (`faq_cancel`の定義に`faq_contractor_transfer_overview`と同様「制度理解目的の
  質問のみ」の限定を追加)・2節ルール1(解約・ダウングレード・契約者交代の意思表示
  そのものを対象に含める拡張を追記)・4節残課題を更新した。llm-prompt-draft.mdは
  判定順位1に同趣旨の拡張を追記し、faq_cancel/faq_contractor_transfer_overviewの
  カテゴリ説明にも同じ限定を明示した。あわせてchatbot-intent-classification-
  wiring-design.md 6節の該当申し送りに取り消し線で対応済みの旨を追記した。
  コード変更は無くドキュメント3件の記述訂正のみのため、回帰確認として本venture
  全体16ファイル全件(`python3 prototype/run_all_tests.py`)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を
  確認した。承認不要なドキュメント訂正のみで、外部サービスへの公開・アカウント
  作成・支払い・送信等は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: `faq_contractor_transfer_overview`側の同種実害シナリオ(名指しを含む
  具体的な譲渡依頼の誤分類)の再検証(フェーズ171・172でいずれも申し送りのみで
  未着手)、`faq_intent_to_code()`相当のマッピング層・エスカレーション通知送信
  ヘルパーの実装、またはaircon-pasha側での同種の前提(既存の意図検知が独立した
  事前チェックか単一LLMコール内部の判定か)の横展開検証。
- 最終更新: 2026-09-24 20:00 UTC(フェーズ172: フェーズ171で確定した「解約・
  ダウングレード・契約者交代の意思表示をmemo_processing_request優先に含める」
  方針を、chatbot-intent-classification-design.md・chatbot-intent-classification-
  llm-prompt-draft.md本体へ正式反映。コード変更は無く回帰確認のみ、venture全体
  16ファイル全件・schema検証32件いずれもパス)
- フェーズ173(2026-09-24定例更新): 2点対応した。(1)フェーズ172でdesign.md 0節
  のみ「呼び出し順序ではなく判定順位1の分類ルールで担保する」方式へ訂正されたが、
  chatbot-intent-classification-llm-prompt-draft.mdの「位置づけ」節・「設計上の
  要点」1が旧来の「呼び出し順序(コード側)で担保する」記述のまま取り残されて
  いた不整合を発見し、design.mdの訂正内容に合わせて訂正した。(2)chatbot-intent-
  classification-wiring-design.mdフェーズ171の申し送り事項(「契約者を交代したい、
  田中さんにお願いします」のような名指しを含む具体的な譲渡依頼がfaq_contractor_
  transfer_overviewに誤分類されないかの再検証)に着手し、contractor-transfer-
  design.md 3節の検知語彙(「契約者を交代したい」「後継ぎに変更したい」)と
  llm-prompt-draft.md判定順位1の例示文言を突き合わせた結果、判定順位1の例示文言
  自体が既に名指しを含む例(「後継ぎに変更したい、田中さんにお願いします」)を
  カバーしており、構造的リスクは現在の文言上既に回避されていると判断した(実LLMでの
  挙動確認は残課題として継続)。design.md 4節・llm-prompt-draft.md残課題の該当項目を
  対応済みとして更新した。コード変更は無くドキュメント訂正のみのため、回帰確認として
  venture全体16ファイル全件(`python3 prototype/run_all_tests.py`)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: aircon-pasha側での同種の前提(既存の
  意図検知が独立した事前チェックか単一LLMコール内部の判定か)の横展開検証、
  `faq_intent_to_code()`相当のマッピング層・エスカレーション通知送信ヘルパーの実装。
- 最終更新: 2026-09-24(フェーズ173: chatbot-intent-classification-llm-prompt-
  draft.mdの「位置づけ」節・「設計上の要点」1をフェーズ172のdesign.md訂正に合わせて
  修正〈ドキュメント間の不整合を発見・修正〉。あわせてフェーズ171の申し送り事項
  〈名指しを含む具体的な譲渡依頼の誤分類リスクの再検証〉に対応し、判定順位1の既存の
  例示文言で構造的リスクが回避されていることを確認。コード変更は無く回帰確認のみ、
  venture全体16ファイル全件・schema検証32件いずれもパス)
- フェーズ174(2026-09-25定例更新): フェーズ173の次回候補
  「`faq_intent_to_code()`相当のマッピング層・エスカレーション通知送信ヘルパーの実装」を
  確認したところ、両者は既にフェーズ170で`prototype/chatbot_intent_router.py`へ実装
  済みであり(フェーズ173の申し送り自体がcross-document parityの記載漏れ、本フェーズで
  発見)、実際に未着手のまま残っていたのはフェーズ171
  (chatbot-intent-classification-wiring-design.md)4節が設計した「3関数を
  `cloud_function_webhook.py`(実際のLINEメッセージ受信ハンドラ)へ配線する」実装
  そのものだった。この配線を実装した: 新設Protocol
  `ChatbotIntentClassificationClient`(wiring-design.md 5節)・
  `_classify_chatbot_intent_with_retry()`(即時1回のみリトライ、2回とも失敗時は
  `memo_processing_request`扱いへフェイルセーフ)を追加し、`process_message_event()`の
  `_maybe_handle_owner_faq_command()`不一致後・`process_memo_event()`委譲前に意図分類
  ステップを挿入した(4節3.の設計通り)。FAQ系4分類・`other_needs_human`は
  `route_chatbot_intent()`委譲でその場返信、`memo_processing_request`
  (分類失敗によるフォールバックを含む)は新設引数`apply_chatbot_followup_hint=True`を
  添えて`process_memo_event()`へ委譲し、同関数側でstatus=="generated"時のみ
  `append_faq_followup_hint()`を返信文末尾に適用する。`chatbot_intent_classifier`・
  `escalation_push_client`はいずれも`dispatch_webhook_events()`・`receive_webhook()`
  含め後方互換の追加引数(未接続時はNone、既定動作は本フェーズ以前と不変)とした。
  新規テスト12件追加、回帰確認としてventure全体16ファイル全件
  (`python3 prototype/run_all_tests.py`)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし(実LLMによる意図分類コール自体の接続は既存の
  「実LLM API接続はオーナー承認待ちの範囲」に含まれるため新規追加は不要と判断)。
  次回候補: `ChatbotIntentClassificationClient`実クライアント接続(実LLM接続、オーナー
  承認待ち)、aircon-pasha/course-set-pashaが実装済みの
  intent-classification-failure-observability-design.md相当(分類失敗時のCloud
  Monitoringログベース指標・アラートポリシー)の本venture向け横展開検討。
- 最終更新: 2026-09-25 01:00 UTC(フェーズ174: chatbot-intent-classification-
  wiring-design.md 4節が設計していた意図分類レイヤーの`cloud_function_webhook.py`
  への配線を実装。`ChatbotIntentClassificationClient`Protocol新設・
  `_classify_chatbot_intent_with_retry()`追加・`process_message_event()`への
  分類ステップ挿入・`process_memo_event()`へのFAQ折り返し文言付記引数追加。
  新規テスト12件追加、venture全体16ファイル全件・schema検証32件いずれもパス)
- フェーズ175(2026-09-25 04:00 UTC定例更新): フェーズ174「次回候補」・
  course-set-pashaフェーズ249「次回候補」で申し送られていた「aircon-pasha/
  course-set-pashaが実装済みのintent-classification-failure-observability-
  design.md相当(分類失敗時のCloud Monitoringログベース指標・アラートポリシー)の
  本venture向け横展開検討」に対応した。確認したところ、ログ出力自体
  (`_classify_chatbot_intent_with_retry()`のWARNINGログ、`event`・`memo_length`の
  2フィールド)はフェーズ174で既に実装済みで、course-set-pasha/aircon-pashaと
  同一構造だったため新規コード変更は不要と判断した。intent-classification-
  failure-observability-design.md(新規作成)にその前提確認を記録し、
  cloud-monitoring-alert-policy-design.md(新規作成)でログベース指標(名前案
  `kura_pasha_chatbot_intent_classification_failure_count`、venture間の指標名
  衝突を避けるため接頭辞を付与)・アラートポリシー(直近60分で合計1件以上、
  course-set-pashaと同一のしきい値)・通知チャネル(契約者向けLINE Push通知とは
  別経路のCloud Monitoring標準メール通知`OWNER_ALERT_EMAIL_PLACEHOLDER`)を
  確定した。実際のログベース指標・アラートポリシーの作成はGCPプロジェクト作成
  (既存のオーナー承認待ち事項)後の課題として据え置き。コード変更は無く、回帰確認
  として本venture全体16ファイル全件(`python3 prototype/run_all_tests.py`)・
  schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と
  同じ結果)を確認した。承認不要な設計文書作成のみで、外部サービスへの公開・
  アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: `ChatbotIntentClassificationClient`実クライアント接続
  (実LLM接続、オーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-25 04:00 UTC(フェーズ175: aircon-pasha/course-set-pasha
  実装済みのCloud Monitoringログベース指標・アラートポリシー設計を本venture向けに
  横展開。intent-classification-failure-observability-design.md・
  cloud-monitoring-alert-policy-design.mdを新規作成。ログ出力自体はフェーズ174で
  実装済みのため既存構造の確認のみ。コード変更は無く回帰確認のみ、venture全体
  16ファイル全件・schema検証32件いずれもパス)
- フェーズ176(2026-09-25 08:00 UTC定例更新): line-reservation-ai/line-price-
  revision-2026-check.mdで調査済みの「2026年10月1日実施予定のLINE公式アカウント
  追加メッセージ料金改定」について、本venture固有の影響評価が未作成だったため
  web調査による再確認とcross-venture水平展開を行った。line-price-revision-2026-
  check.md(新規作成)に、改定内容(スタンダードプラン無料枠超過分が「20万通/月まで
  1通3円、20万通超2.5円」の2段階体系に一本化)の再確認と、pricing-plan.mdの
  複数職人プラン上限(月20回・5名共同利用)から見た本venture固有の影響評価(想定
  送信ボリュームは影響が生じる月5万通超の水準から3桁近く少なく、料金プラン設計の
  見直しは不要)を記録した。一次情報(LINEヤフー for Business公式ページ)は
  line-reservation-ai側と同じくegressポリシーによりこの実行環境からは確認できず、
  二次情報源のクロスチェックにとどまる点も明記した。コード変更は無く、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.md
  への追記なし。次回候補: aircon-pasha・course-set-pashaへの同種確認の横展開、または
  `ChatbotIntentClassificationClient`実クライアント接続(実LLM接続、オーナー承認待ち)。
- 最終更新: 2026-09-25 08:00 UTC(フェーズ176: line-price-revision-2026-check.md
  新規作成。line-reservation-ai調査済みの2026年10月LINE料金改定について本venture
  固有の影響評価を実施、料金プラン見直しは不要と判断。コード変更なし)
- フェーズ177(2026-09-25 10:00 UTC定例更新): payment-suspension-owner-notification-
  design.md(フェーズ116)8節が「次回以降の検討課題」として残していた「契約者識別子として
  contractor_user_idをそのまま通知に載せる案で暫定としたが、実運用では工房名等に変換した
  方がオーナーにとって分かりやすい可能性がある」に対応した。aircon-pashaの同種対応
  (フェーズ262・263、business-name-owner-notification-display-design.md)が次回候補として
  残していた「kura-pasha側の同種オーナー通知モジュールが同じ課題を抱えているかの確認」にも
  対応する形。onboarding-guide.md 2節で申込フォームの入力項目として「屋号(または工房名)」が
  既に定義済みだった一方、データモデル(`usage_counter_workshop.WorkshopStoreProtocol`)には
  この値を保持するフィールドが無かった(cross-document parityギャップ)ため、
  workshop-name-owner-notification-display-design.mdを新規作成し、`get_workshop_name`/
  `set_workshop_name`を追加したうえで、`payment_suspension_owner_notification.py`・
  `blocked_but_billing_owner_notification.py`の両方に「屋号: {workshop_name}(契約者ID:
  {contractor_user_id})」併記表示(workshop_name未設定時は従来通り契約者IDのみ)を実装した。
  新規テスト8件追加(各モジュールのbuild_関数でworkshop_name設定時・None時・空文字列時の
  3件+send_関数がstore/resolver経由で反映することを確認する1件、計4件×2モジュール)、
  venture全体165件(`python3 -m unittest discover -s prototype -p "test_*.py"`、既存157件+
  新規8件)・schema検証32件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)
  いずれもパスを確認した。申込フォーム送信〜`set_workshop_name()`呼び出しの実結線
  (Googleフォーム・Firestore接続)はオーナー承認待ちの範囲のため未実装(次回候補として
  design.md 6節に記載)。承認不要なコード変更・ドキュメント作成のみで、外部サービスへの
  公開・アカウント作成・支払い・送信等は今回発生していないためpending-approval.mdへの
  追記なし。
- 最終更新: 2026-09-25 10:00 UTC(フェーズ177: workshop-name-owner-notification-
  display-design.md新規作成。payment_suspension_owner_notification.py・blocked_but_
  billing_owner_notification.pyの両方にworkshop_name〈屋号〉併記表示を実装。
  `WorkshopStoreProtocol`へ`get_workshop_name`/`set_workshop_name`追加。新規テスト8件、
  venture全体165件・schema検証32件いずれもパス)
- フェーズ178(2026-09-25 15:00 UTC定例更新): onboarding-guide.md「未検証の仮説」1点目・
  末尾「次のステップ候補」に残っていた、course-set-pasha/onboarding-settings-and-
  self-check-design.md相当の「初回生成時セルフチェック案内」フォールバック設計の要否検討に
  対応した。first-generation-self-check-notification-design.md(新規作成)にて、本venture
  固有の構造(契約単位が`workshop_id`で最大5名が枠を共有)を踏まえ、判定基準を
  「ユーザー単位の初回」ではなく「workshop単位の初回生成成功時」とする方針、
  `craftsman_workshop/{workshop_id}`へ`first_generation_notice_sent`フィールドを永続化する
  方針、確認案内文面案を確定した。course-set-pashaが持つ「ジム名・地域名未設定時の追加一文」
  相当の分岐は、本ventureのworkshop_nameがLLM生成品質に影響しない(オーナー通知表示専用)
  項目であるため不要と判断した。設計のみでコード変更は無く、回帰確認として本venture全体
  165件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。
  承認不要な設計文書作成のみで、外部サービスへの公開・アカウント作成・支払い・送信等は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: 本設計の実装
  (`WorkshopStoreProtocol`へのメソッド追加・`process_memo_event()`側の配線・統合テスト)、
  または他venture・アイデア領域の前進。
- 最終更新: 2026-09-25 15:00 UTC(フェーズ178: first-generation-self-check-notification-
  design.md新規作成。「workshop単位の初回生成」を判定基準とする方針・永続化フィールド・
  確認案内文面を確定。設計のみでコード変更は無し、venture全体165件・schema検証32件
  いずれもパス)
- フェーズ179(2026-09-25 16:00 UTC定例更新): フェーズ178のfirst-generation-self-check-
  notification-design.mdが「次回課題」として残していた実装(`WorkshopStoreProtocol`への
  メソッド追加・`process_memo_event()`側の配線・統合テスト)に対応した。
  `usage_counter_workshop.py`の`WorkshopStoreProtocol`へ
  `get_first_generation_notice_sent(workshop_id) -> bool`/
  `set_first_generation_notice_sent(workshop_id) -> None`を追加し(命名・「未設定=False」
  デフォルト方式は`get_trial_generation_used`と同スタイル)、`InMemoryWorkshopStore`にも
  対応する実装(`_first_generation_notice_sent_by_workshop`辞書)を追加した。
  `cloud_function_webhook.py`の`process_memo_event()`docstring9.として配線内容を明記し、
  `FIRST_GENERATION_NOTICE_MESSAGE`定数(design.md 4節の文面案をそのまま採用)を新設、
  8.の(d)`generation_request`経路で`generation_result.usage.workshop_id`を取得できた
  場合に限り、LLM出力の最終的な`status`が`"generated"`かつ`get_first_generation_notice_
  sent()`が`False`(そのworkshopにとって最初の`status="generated"`成功)のときのみ、
  limit_notice・トライアル終了通知の付記(6.7.)の後・`_reply_with_retry`直前で返信本文
  末尾へ確認案内を付記するようにした。character-limit-fallback-design.md該当時(文字数
  上限超過で早期returnする既存分岐)には到達しないため、limit_notice・トライアル終了通知
  と同じく自然に付記対象から除外される。`trial_end_notified_at`(`process_generation_
  request()`内で呼び出し前に書き込む既存方式)とは異なり、本フラグは`_reply_with_retry`
  の戻り値`reply_sent`が`True`だった場合にのみ`set_first_generation_notice_sent()`を
  呼び出す設計とした(LINE API呼び出し自体が失敗した場合まで「案内送信済み」として記録
  してしまわないための意図的な差、design.mdが明記していなかった実装判断)。`MemoProcess
  Result`へ`first_generation_notice_sent`フィールドを追加した。
  新規テストとして、`test_usage_counter_workshop.py`へストア層の単純な読み書き往復
  テスト1件(3 check)、`test_cloud_function_webhook.py`へ統合テスト4件
  (workshop初回generated成功時に付記される/2回目のgenerated成功では付記されない/
  契約者の初回生成後に別メンバーが初送信しても〈workshop単位判定のため〉付記されない/
  status="generated"以外〈out_of_scope〉は「最初の成功」を消費せずその後の最初の
  generated成功で改めて付記される、計12 check)を追加し、既存の文字数上限超過テスト
  (`test_process_memo_event_generated_over_limit_omits_limit_notice_and_trial_end_
  notification`)にも本フラグが便乗しないことの確認(2 check)を追加した。
  `python3 test_usage_counter_workshop.py`123→126(+3 check)、`python3 test_cloud_
  function_webhook.py`343→355(+12 check)、いずれもFAIL=0。venture全体は
  `python3 prototype/run_all_tests.py`で16ファイル全件パス(変更前と同数)、schema検証
  (`python3 schema/validate_test_cases.py`)32件パス(変更前と同じ結果)を確認した。
  なお`python3 -m unittest discover -s prototype -p "test_*.py"`は本フェーズ変更後も
  165件のまま(変更前と同数)だった。これは新規テストを追加した2ファイルがいずれも
  `check()`/PASS/FAIL方式のスクリプト形式であり、discoverが収集するのは
  `unittest.TestCase`ベースの3ファイルのみという既知の非互換(run_all_tests.py
  docstring記載、フェーズ88・89で発見)によるもので、テストの追加漏れではないことを
  `run_all_tests.py`・各ファイル直接実行の両方で確認済み。
  申込フォーム送信〜Firestore実接続(`craftsman_workshop/{workshop_id}.first_generation_
  notice_sent`フィールドの実書き込み)は既存のオーナー承認待ち事項(GCPプロジェクト作成・
  実Firestore接続)の範囲内のため引き続き未着手。承認不要なコード変更・テスト追加のみで、
  外部サービスへの公開・アカウント作成・支払い・送信等は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: 実Firestore・実LINE Messaging API接続
  (いずれもオーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-25 16:00 UTC(フェーズ179: first-generation-self-check-notification-
  design.md〈フェーズ178〉の実装。`WorkshopStoreProtocol`へ`get_first_generation_notice_
  sent`/`set_first_generation_notice_sent`追加、`process_memo_event()`へworkshop単位の
  初回`status="generated"`成功時の確認案内付記を配線。新規テスト
  test_usage_counter_workshop.py+3 check・test_cloud_function_webhook.py+12 check、
  run_all_tests.py 16ファイル全件・schema検証32件いずれもパス)
- フェーズ180(2026-09-25 20:00 UTC定例更新): aircon-pashaフェーズ266の「次回候補」
  として残っていた、course-set-pashaフェーズ253で確定したCloud Functions採用世代
  (2nd gen〈Cloud Run functions〉)決定のtech-stack.mdへの反映を、本venture分として
  実施した。本venture自身のcloud-monitoring-alert-policy-design.md(フェーズ178)では
  既にこの確定を前提に`resource.type: cloud_run_revision`を採用していたにもかかわらず、
  決定の一次情報であるtech-stack.md側への反映が漏れていたcross-document parityの記載
  漏れであり、aircon-pasha・course-set-pasha版tech-stack.mdと同じ書きぶりで
  「想定コンポーネント2」に追記した。コード変更は無くドキュメント更新のみのため、
  回帰確認としてventure全体16ファイル全件(`python3 prototype/run_all_tests.py`、
  変更前と同数)・schema検証32件(`python3 schema/validate_test_cases.py`、変更前と
  同じ結果)いずれもパスを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。これで
  aircon-pasha・course-set-pasha・kura-pashaの3venture(Cloud Functionsをホスティング
  候補とする4venture中、Cloud Monitoringアラート設計に本決定の反映余地があった3つ)
  全てでtech-stack.md側への反映が完了した。次回候補: 実Firestore・実LINE Messaging
  API接続(いずれもオーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-25 20:00 UTC(フェーズ180: aircon-pashaフェーズ266が残していた
  Cloud Functions 2nd gen確定のtech-stack.mdへの反映のうち、本venture分に対応。
  「想定コンポーネント2」に採用世代確定の経緯を追記。コード変更は無く回帰確認のみ、
  venture全体16ファイル全件・schema検証32件いずれもパス)
- フェーズ181(2026-09-25 22:00 UTC定例更新): legal-notices-draft.md 2.5節が「新たな
  検討課題」として残していた、納品案内・お手入れ案内文に依頼者本人以外の第三者の氏名・
  住所等の個人情報を職人が誤ってメモへ記載してしまうケースへの対応方針を設計した
  (requester-personal-info-inclusion-handling-design.md新規作成)。mvp-flow-draft.mdの
  宛先整理(出力1は職人本人の備忘用、出力2・3は依頼者への転送を前提)に基づき、リスクを
  「依頼者本人以外の第三者情報が出力2・3経由で依頼者へ開示されること」に限定した上で、
  正規表現等による自動マスキングは日本語人名の表記多様性・過検出(依頼者本人の宛名を
  誤って削除する等)のリスクから不採用と判断し、プロンプト側の明示的指示(既存の
  厳守事項1〜8・7a〜7cに続く厳守事項9案として、第三者の氏名・連絡先等を出力2・3に
  転記せず一般化した表現に置き換える指示)+限定的な機械チェック(post_generation_
  checks.py拡張案、あくまで補助的な網)の組み合わせを採用方針とした。legal-notices-
  draft.md 2.5節を本設計への参照に更新した。本フェーズは方針設計のみで、
  llm-system-prompt-draft.md・schema/output.schema.json・prototype/post_generation_
  checks.pyへの実際の反映(厳守事項9の文面確定、対応するチェック関数・テストケース
  追加)は次回以降の実装フェーズとする。コード変更は無く、回帰確認としてventure全体
  16ファイル全件(`python3 prototype/run_all_tests.py`)・schema検証32件(`python3
  schema/validate_test_cases.py`)いずれもパス(変更前と同じ結果)を確認した。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: 厳守事項9のllm-system-prompt-draft.md
  への実際の反映、または他venture・アイデア領域の前進。
- フェーズ182(2026-09-25 23:00 UTC定例更新): フェーズ181のrequester-personal-info-
  inclusion-handling-design.mdが「次の課題」1点目として残していた、厳守事項9(依頼者
  本人以外の第三者個人情報を出力2・3に転記しない)のllm-system-prompt-draft.mdへの
  実際の反映を行った。同design.md 3節の文面案をそのまま採用し新設、文脈注入時の追加
  指示(a)(b)(c)の前文記述も「厳守事項1〜8・7a〜7c」から「厳守事項1〜9・7a〜7c」へ
  更新した。schema/output.schema.json・prototype/post_generation_checks.pyへの反映・
  onboarding-guide.mdの文言追加は次の課題として残す。コード変更は無くドキュメント
  更新のみ、venture全体16ファイル全件・schema検証32件いずれもパス。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし。
- フェーズ183(2026-09-26 00:00 UTC定例更新): フェーズ182が次の課題として残していた
  2点のうち、design.md 4節の限定的な人名突き合わせ方式をschema/output.schema.json・
  prototype/post_generation_checks.pyへ実装した。order_summaryへ`third_party_names`
  (第三者の氏名らしき文字列のリスト、design.mdの位置づけ通りrequiredには含めない
  補助フィールド)を追加、`check_no_third_party_name_leak_in_customer_facing_notices()`
  を新設してdelivery_notice.body・care_noticeへの名前の紛れ込みを検出できるようにした
  (出力1は厳守事項9の対象外のため突き合わせ先から除外)。新規テスト6件を追加、venture
  全体16ファイル全件・schema検証32件いずれもパス(既存フィクスチャへの変更は不要)。
  onboarding-guide.mdへの入力時留意事項の文言追加は次の課題として残す。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし。
- 最終更新: 2026-09-26 00:00 UTC(フェーズ183: 厳守事項9の機械チェック補助フィールド
  〈third_party_names〉・チェック関数を実装。新規テスト6件追加、venture全体16ファイル
  全件・schema検証32件いずれもパス。onboarding-guide.md更新は次の課題)
  venture全体16ファイル全件・schema検証32件いずれもパス)
- フェーズ184(2026-09-26 01:00 UTC定例更新): requester-personal-info-inclusion-
  handling-design.md 5節・フェーズ183が次の課題として残していたonboarding-guide.mdへの
  入力時留意事項の文言追加を実施した。手順4(本番運用開始)に、依頼者以外の第三者
  (他の馬主・関係者等)の氏名・連絡先等はメモへの記載を避けるか、必要な場合は
  本人を特定できない表現(「所有者様」等)に置き換えて記載するよう案内する一言を
  追加し(厳守事項9・requester-personal-info-inclusion-handling-design.md参照)、
  同design.md「次の課題」・onboarding-guide.md「次のステップ候補」双方を実施済みに
  更新した。コード変更は無くドキュメント更新のみのため、回帰確認としてventure全体
  16ファイル全件(`python3 prototype/run_all_tests.py`)・schema検証32件
  (`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同数・同じ結果)を
  確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。これでrequester-personal-info-
  inclusion-handling-design.mdが挙げていた3つの次の課題(プロンプト反映・機械チェック
  実装・案内文言追加)全てが完了した。次回候補: 実Firestore・実LINE Messaging API接続
  (いずれもオーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 01:00 UTC(フェーズ184: requester-personal-info-inclusion-
  handling-design.mdが残していたonboarding-guide.mdへの入力時留意事項〈第三者の氏名・
  連絡先の記載回避案内〉の文言追加を実施。同design.mdの次の課題3点が全て完了。
  コード変更は無くドキュメント更新のみ、venture全体16ファイル全件・schema検証32件
  いずれもパス)
- フェーズ185(2026-09-26 02:00 UTC定例更新): subscription-plan-sync-design.md
  「6. 次の課題」が「line-reservation-aiへの同種ギャップの横展開要否は次回以降の
  棚卸し候補として残す」と申し送っていた件を棚卸しした。line-reservation-ai/README.md
  フェーズ続き220(2026-09-12 18:00 UTC)を確認したところ、この棚卸しは既に実施済みで、
  同venture側も店舗単位で複数プランを持つ横展開前提が成立すること・同種ギャップ
  (`customer.subscription.updated`受信時にplan未同期)を確認した上で本venture同様の
  `subscription_plan_sync.py`を移植済み(line-reservation-ai/subscription-plan-sync-
  design.md参照)であることを確認した。本venture側の次の課題欄がこの解消を反映しない
  まま古い記載として取り残されていたcross-document parityの記載漏れであったため、
  解消済みである旨と参照先を追記した。これでaircon-pasha/course-set-pasha/kura-pasha/
  line-reservation-ai全4ventureで本ギャップの解消が完了していることが本venture側の
  ドキュメントからも確認できるようになった。コード変更は無くドキュメント更新のみの
  ため、回帰確認としてventure全体16ファイル全件(`python3 prototype/run_all_tests.py`)・
  schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパス(変更前と同数・
  同じ結果)を確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補: 実
  Firestore・実LINE Messaging API接続(いずれもオーナー承認待ち)、または他venture・
  アイデア領域の前進。
- 最終更新: 2026-09-26 02:00 UTC(フェーズ185: subscription-plan-sync-design.mdの
  「次の課題」に残っていたline-reservation-aiへの横展開要否確認が、line-reservation-ai
  フェーズ続き220で既に解消済みだったことを確認し、記載を実態に合わせて更新。コード
  変更は無くドキュメント更新のみ、venture全体16ファイル全件・schema検証32件いずれも
  パス)
- フェーズ186(2026-09-26 11:00 UTC定例更新): contractor-transfer-confirmation-
  detection-design.md「5. 未検証・残課題」が残していた2点(schema/output.schema.json・
  validate_test_cases.pyへの新規enum値3つ・`contractor_transfer_confirmation`フィールド
  反映、およびprototype/usage_counter_workshop.py側の`pending_contractor_transfer`
  一時状態の読み書き実装)を棚卸しした。実際にはいずれもフェーズ37(schema反映、
  `CTC1`〜`CTC3`の正例テストケース・`NEG5_contractor_transfer_confirmation_kind_
  mismatch_is_detected`のネガティブテストケースを含む)・フェーズ38
  (`start_pending_contractor_transfer`等のプロトタイプコード化)で既に対応済みで
  あったが、同design.md5節の記載が更新されないまま「次の課題」として取り残されて
  いた記載漏れであったため、解消済みである旨と対応フェーズを追記した。コード変更は
  無くドキュメント更新のみのため、回帰確認としてventure全体16ファイル全件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、171件)・schema検証
  (`python3 schema/validate_test_cases.py`、32件)いずれもパス(変更前と同数・同じ
  結果)を確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。次回候補: 実Firestore・
  実LINE Messaging API接続(いずれもオーナー承認待ち)、または他venture・アイデア
  領域の前進。
- 最終更新: 2026-09-26 11:00 UTC(フェーズ186: contractor-transfer-confirmation-
  detection-design.mdの「次の課題」に残っていた2点が、フェーズ37・38で既に解消済み
  だったことを確認し、記載を実態に合わせて更新。コード変更は無くドキュメント更新
  のみ、venture全体16ファイル全件・schema検証32件いずれもパス)
- フェーズ187(2026-09-26 13:00 UTC定例更新): aircon-pashaのフェーズ272
  (payment-failure-state-clear-on-subscription-deleted-design.md、line-reservation-ai
  フェーズ続き273の横断確認を受けた対応)が「次回候補」として残していた本ventureへの
  横展開可否を点検し、実際に同種のギャップが存在したため対応した。
  `stripe_webhook.handle_customer_subscription_deleted()`は`set_subscription_status`
  成功時に`clear_blocked_but_billing_owner_notified_at()`は呼ぶ一方、
  `payment_failure_detected_at`(猶予期間中・制限モード移行後に設定)をクリアする配線が
  欠落しており、猶予期間中に`customer.subscription.deleted`で契約が終了した場合、
  解約完了案内済みの契約者へ後日daily_scheduler.py経由でリマインド・制限モード移行の
  矛盾した通知が届いてしまう理論上のバグが存在した。`workshop_store.clear_payment_
  failure_detected_at()`(既存の3フィールド一括クリアメソッド)を設定済みの場合のみ
  呼ぶ形で対応した。詳細はpayment-failure-state-clear-on-subscription-deleted-
  design.md参照。あわせて他2venture(course-set-pasha・line-reservation-ai)への
  横展開可否も点検し、course-set-pashaには同種ギャップが**未対応のまま残っている**
  (次回以降の課題)、line-reservation-aiは該当する統合ハンドラ自体が未実装のため対象
  外、という状況を確認した(design.md5節参照)。テスト2件追加
  (`test_deleted_clears_payment_failure_detected_at`・
  `test_deleted_clear_payment_failure_is_no_op_when_unset`)、venture全体173件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更前171件+新規2件)・
  schema検証32件(`python3 schema/validate_test_cases.py`、変更前と同じ結果)いずれも
  パスを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: course-set-pasha
  への同種修正の実装、または実Firestore・実LINE Messaging API接続(オーナー承認待ち)、
  または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 13:00 UTC(フェーズ187: aircon-pashaフェーズ272の横断確認により
  発見した`customer.subscription.deleted`受信時の`payment_failure_detected_at`クリア
  漏れを修正。course-set-pashaに同種ギャップが未対応のまま残っていることも確認
  〈次回以降の課題〉。テスト2件追加、venture全体173件・schema検証32件いずれもパス)
- フェーズ188(2026-09-26 19:00 UTC定例更新): `process_generation_request()`の生成可否
  判定に残っていた別系統の欠落を発見・修正した(subscription-canceled-immediate-
  block-design.md新規作成)。フェーズ52時点の判定は`subscription_status == "canceled"`
  (解約確定済み)を専用分岐なしに「トライアル終了判定」経由の分岐に委ねていたため、
  workshop作成直後に有償プランへcheckoutし初回生成を一度も使わないまま即日解約した
  場合、`is_trial_period_over()`が依然Falseとなり生成がブロックされず、ローカルトライアル
  の残り期間(最大30日)いっぱい解約済みworkshopが生成を使い続けられてしまう理論上の
  バグが存在した。`past_due`(フェーズ56)と同様に`canceled`を専用分岐へ切り出し、
  新設した`SubscriptionCanceledError`でトライアル進捗に関わらず無条件にブロックする
  よう変更した(`SUBSCRIPTION_CANCELED_NOTICE`文言も新設)。テスト2件追加
  (`test_process_generation_request_raises_subscription_canceled_within_trial_window`・
  `test_process_generation_request_raises_subscription_canceled_after_trial_period_over`)、
  `test_usage_counter_workshop.py`単体PASS=129・FAIL=0(変更前127+新規2)、
  `run_all_tests.py`でventure全16ファイルすべてOK、`schema/validate_test_cases.py`
  32件パス(変更前と同じ結果)いずれも確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: 他venture(aircon-pasha・course-set-pasha・line-reservation-ai)の
  生成可否判定に同種の「解約という終端イベントが専用分岐を持たない既存判定に紛れて
  扱われない」パターンが無いかの横断確認、または実Firestore・実LINE Messaging API接続
  (オーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-26 19:00 UTC(フェーズ188: `subscription_status == "canceled"`が
  専用分岐を持たずローカルトライアル終了判定に委ねられていたため、解約済みworkshopが
  最大30日間生成を使い続けられてしまう欠落を修正。`SubscriptionCanceledError`新設。
  テスト2件追加、venture全体〈test_usage_counter_workshop.py単体〉129件・schema検証
  32件いずれもパス)
- フェーズ189(2026-09-27 02:00 UTC定例更新): course-set-pasha(フェーズ120)・
  aircon-pasha(フェーズ143)がそれぞれ持つ`payment-failure-reminder-scheduler-
  design.md`が本ventureに存在しないという命名上のパリティギャップを横断確認した。
  他venture2件の同ドキュメント・対応プロトタイプコード(`payment_failure_reminder_
  scheduler.py`相当)を読み、選定ロジック・送信配線・冪等性の設計内容を確認した上で
  本venture側を照合したところ、**機能自体はフェーズ112(選定ロジック)・フェーズ120
  (送信配線)で既に実装済み**であり、本venture固有の事情(低頻度受注特性・着手時点で
  LINE公式アカウント接続前の日次バッチ基盤自体が未設計だったこと、daily-scheduler-
  design.md 1節)により、トライアル30日到達報告((B)経路)と同一ドキュメント・同一
  モジュール(`daily-scheduler-design.md`3.2/4/5節、`prototype/daily_scheduler.py`の
  `is_payment_failure_reminder_due()`/`select_due_payment_failure_reminders()`/
  `send_payment_failure_reminders()`)へ統合されていたために同名ファイルが生まれて
  いなかったことが判明した(機能欠落ではなく命名・ファイル分割粒度の違いのみ)。
  上限側条件(既に制限モード相当まで進んでいないかの判定)は本ventureが`payment_
  suspended_at`のような別立てフラグを持たず経過日数の都度算出方式で統一している点で
  aircon-pashaと異なり、course-set-pashaの計算方式と同型であることも確認した。
  他venture2件と同じファイル名の参照ドキュメント(payment-failure-reminder-
  scheduler-design.md、新規作成)に、実装済みの対応関係を整理した対応表・今後の横断
  棚卸しで本venture側の実装が見落とされないようにする位置づけを明記した。
  `prototype/daily_scheduler.py`冒頭の「設計の参照元」コメント・daily-scheduler-
  design.md末尾へ相互参照を追記した(いずれもコメント・ドキュメントのみ)。機能的な
  ギャップが無かったため新規のプロトタイプコード・テストは追加していない。回帰確認
  として`python3 -m unittest discover -s prototype -p "test_*.py"`171件(変更前と
  同数)・`python3 prototype/run_all_tests.py`16ファイル全件・`python3 schema/
  validate_test_cases.py`32件、いずれもパス(変更前と同じ結果)を確認した。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: 実Firestore・実LINE Messaging API
  接続(いずれもオーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-27 02:00 UTC(フェーズ189: course-set-pasha/aircon-pashaが持つ
  payment-failure-reminder-scheduler-design.mdが本ventureに存在しない命名上のギャップを
  横断確認し、機能自体はフェーズ112・120で既にdaily-scheduler-design.md/daily_
  scheduler.pyへ統合実装済みであることを確認。他venture2件と同名の参照ドキュメントを
  新規作成し対応関係を整理。コード変更は無く相互参照コメント追記のみ、venture全体
  171件・schema検証32件いずれもパス)
- フェーズ190(2026-09-27 04:00 UTC定例更新): subscription-canceled-immediate-block-
  design.mdが「次の課題」として残していた他venture3件(course-set-pasha・aircon-pasha・
  line-reservation-ai)への横展開確認の申し送りを棚卸しした。course-set-pasha(フェーズ258)
  ・aircon-pasha(フェーズ275)はいずれも同型の欠落(有料転換済み・決済失敗未経験のまま
  解約したユーザーが生成を使い続けられる)を発見・修正済み、line-reservation-ai
  (フェーズ続き278)は`suspension_reason`という単一enum方式のため同型の欠落は構造的に
  存在しないと確認済みであることを確認し、申し送りを解消した。詳細は同ドキュメント末尾の
  追記参照。コード変更は無く他venture側ドキュメントの確認のみ、venture全体171件・
  schema検証32件いずれもパス。承認が必要なアクションは今回発生していないため
  pending-approval.mdへの追記なし。次回候補: 実Firestore・実LINE Messaging API接続
  (いずれもオーナー承認待ち)、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-27 04:00 UTC(フェーズ190: subscription-canceled-immediate-block-
  design.mdの他venture3件への横展開確認が全て完了済みであることを確認し申し送りを解消。
  コード変更なし、venture全体171件・schema検証32件いずれもパス)
- フェーズ191(2026-09-27 08:00 UTC定例更新): course-set-pashaフェーズ259・260で発見された
  「実Stripeアカウント接続・LIFFアプリ登録がオーナー承認待ちと設計docに繰り返し記述されて
  いたにもかかわらずpending-approval.mdへの記録が漏れていた」という記載漏れが、本venture
  にも同型で存在するかを監査した。checkout-initiation-flow-design.md(フェーズ50)・
  stripe-webhook-checkout-completed-design.md(フェーズ51)を確認したところ、実Stripe
  アカウント開設・本番APIキー/Webhook署名シークレット取得・Webhookエンドポイント登録が
  フェーズ50〜51時点から一貫して「オーナー承認待ち」と記述されていたにもかかわらず、
  pending-approval.mdには一度も専用エントリとして記録されていなかったことを発見した
  (既存の2件〈2026-09-11顧客ヒアリング・2026-09-15 LINE公式アカウント開設+Cloud
  Scheduler〉はいずれも別件で、Stripe接続を対象としていない)。pending-approval.mdへ
  新規エントリを追記し、checkout-initiation-flow-design.mdにも監査結果の追記を行った。
  なお本ventureはcheckout-initiation-flow-design.md 3節の設計判断によりLIFFアプリ登録
  自体を必要としない構成(LINE Platform Webhook受信時点で検証済みの`event.source.userId`
  をそのまま使う方式)であることも確認したため、LIFF関連の記載漏れは該当しない。コード
  変更は無くドキュメント・承認キューの整備のみであり、venture全体171件
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、変更なし)・schema検証
  32件(`python3 schema/validate_test_cases.py`、変更なし)いずれもパスを確認した。
  次回候補: 実Stripeアカウント接続・実LINE Messaging API接続(いずれもオーナー承認待ち)、
  または他venture・アイデア領域の前進。
- 最終更新: 2026-09-27 08:00 UTC(フェーズ191: course-set-pasha型の「Stripe接続オーナー
  承認待ちのpending-approval.md記録漏れ」が本ventureにも存在することを発見し新規記録。
  LIFF登録は本venture設計上不要と確認。コード変更なし、venture全体171件・schema検証
  32件いずれもパス)
- フェーズ192(2026-09-27 11:00 UTC定例更新): craftsman-account-linking-design.md 11.3節が
  「発行契機の意図検知・招待コード解決側ルーティングはいずれも別フェーズで解消済み」と
  記していた棚卸しを深掘りしたところ、意図検知(status=workshop_invite_request)を受け
  取った「後」に実際に`issue_invite_code_for_workshop()`を呼び出すcall site自体が
  `cloud_function_webhook.py`に一度も実装されていなかった(`resolve_checkout_intent()`との
  非対称な抜け)ことを発見した。これにより契約者が「職人を追加したい」と送っても、
  一次応答文言(workshop_invite_notice.body)だけが返り実際の招待コードが一度も発行され
  ない状態が続いていた。`resolve_checkout_intent()`と同じ骨格で`resolve_workshop_invite_
  request()`を新設し、`process_memo_event()`のstatus分岐に組み込んだ。あわせて調査中に、
  実HTTPエントリポイント`receive_webhook()`が`invite_store`引数自体を持たず
  `dispatch_webhook_events()`へ渡していなかった(招待コード解決機能がフェーズ98時点の
  実装以降、実運用経路からは一度も有効化され得ない状態だった)別バグも発見し、
  合わせて修正した。詳細はcraftsman-account-linking-design.md 11.13節参照。テストを
  `test_cloud_function_webhook.py`に7件追加(発行成功・未連携・非契約者・プラン不足・
  人数上限到達・unclear時の非発行・receive_webhook()経由の配線再発防止)。回帰確認として
  venture全体171件(`python3 -m unittest discover -s prototype -p "test_*.py"`)・
  schema検証32件(`python3 schema/validate_test_cases.py`)いずれもパスを確認した
  (test_cloud_function_webhook.py単体はcheck()呼び出し355件、修正前比+7件)。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: 他venture(line-reservation-ai・
  course-set-pasha・aircon-pasha)にresolve_checkout_intent()相当の「意図検知後に実際の
  外部リソース発行を呼び出すcall site」を持つ発行系フロー(招待コード等)が存在する場合の
  同種の非対称な抜けの横断確認、または他venture・アイデア領域の前進。
- 最終更新: 2026-09-27 11:00 UTC(フェーズ192: 招待コード発行側のcall site欠落・
  receive_webhook()のinvite_store配線漏れを発見・修正。テスト7件追加、venture全体171件・
  schema検証32件いずれもパス)
- フェーズ193(2026-09-27 19:00 UTC定例更新): フェーズ192が「次回候補」として残した、
  line-reservation-ai・course-set-pasha・aircon-pashaに`resolve_checkout_intent()`相当の
  「LLM意図検知後に実際の外部リソース発行を呼び出すcall site」が招待コード等の発行系
  フローで欠落していないかの横断確認を行った。course-set-pasha・aircon-pashaの連携コード
  発行関数はいずれも単一利用者向けで既にcall site実装済み、line-reservation-aiは
  連携コード・招待コードという概念自体を持たないことを確認し、kura-pasha固有の「1契約に
  複数職人を招待できる」多人数構造に起因するバグパターンが他3ventureには構造上発生し得
  ないと判断した。詳細はcraftsman-account-linking-design.md 11.14節参照。コード変更は
  無く確認・文書化のみ、venture全体171件・schema検証32件いずれもパス。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし。次回候補:
  他venture・アイデア領域の前進。
- 最終更新: 2026-09-27 19:00 UTC(フェーズ193: 招待コード発行call site欠落パターンの他
  venture3件への横断確認。いずれも該当構造なしと判断。コード変更なし、venture全体171件・
  schema検証32件いずれもパス)
- フェーズ194(2026-09-28 00:00 UTC定例更新): aircon-pashaフェーズ280が「次回候補」として
  残していた、`subscription_status`列挙型方式(kura-pasha・line-reservation-ai共通)における
  Stripe Webhook配信順序入れ替わり(stale event)の影響検討・対応を行った。`checkout.
  session.completed`(→active)・`customer.subscription.deleted`(→canceled)・`invoice.
  payment_failed`(→past_due)・`invoice.payment_succeeded`(→active)の4ハンドラがいずれも
  `subscription_status`を無条件に上書きしていたため、解約直後の即再契約でdeletedが遅延
  配信されると有効な契約者を誤ってcanceledへ、決済失敗直後の即時回復でpayment_failedが
  遅延配信されると決済済みの契約者を誤ってpast_dueへ書き換えてしまう欠落を発見した。
  `WorkshopStoreProtocol`に`get/set_subscription_status_event_time()`を追加し、`event.
  created`(Stripeイベントのトップレベルタイムスタンプ)による新旧比較で、stale判定時は
  状態更新に加え付随する通知・関連フィールドのクリアもまとめてスキップするガードを
  4ハンドラへ追加した(hasattr判定によるオプトイン・`event_time`省略時は従来通り無条件
  適用する後方互換、course-set-pasha/aircon-pashaと同じ方針)。詳細はsubscription-
  status-event-order-guard-design.md参照。テスト7件追加(`test_stripe_webhook.py`単体の
  check()呼び出しは142件→159件)、venture全体は`python3 prototype/run_all_tests.py`
  (全16ファイルOK)・schema検証32件いずれもパス。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: line-reservation-aiへの同種ガードの横展開、または他venture・
  アイデア領域の前進。
- 最終更新: 2026-09-28 00:00 UTC(フェーズ194: `subscription_status`enum方式への
  Stripe Webhook配信順序入れ替わりガードを追加。テスト7件追加、venture全体
  `run_all_tests.py`全16ファイルOK・schema検証32件いずれもパス)
- フェーズ195(2026-09-28 06:00 UTC定例更新): Stripe Webhook配信順序入れ替わりガードの
  横断確認チェーン(フェーズ192〜194、aircon-pasha・course-set-pasha・line-reservation-ai
  も含め2026-09-28 05:00 UTC時点で4venture全て対応済みと確認済み)が一巡したため、
  candidate-longlist-draft.md第六弾(フェーズ15)以来「保留」のまま残っていたジャパン
  ギャロップスインポーター(茨城県美浦村)の自社修理有無について、WebSearchで再確認した
  (candidate-longlist-draft.md第八弾)。公式サイトに「修理・クリーニング・刺繍について」
  という専用ページの存在は新たに確認できたが、本文内容(自社職人による修理か外部委託かの
  明示)自体はegressポリシーによりWebFetchが同ドメインへ到達できず、検索スニペット経由でも
  判断材料は得られなかった。フェーズ15の「保留」判断を維持しつつ、公開情報のみでの追加
  探索は費用対効果が低下していると判断し、最終判断は優先順位1・2候補(ライディングショップ
  池上・エクウスワールド)へのヒアリング実施(オーナー承認後)時に、間接的な情報収集を
  試みる方針に切り替えた。実際の問い合わせ・連絡は行っていない。コード変更は無く、
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: 他venture・アイデア領域の前進。
- 最終更新: 2026-09-28 06:00 UTC(フェーズ195: 保留候補ジャパンギャロップスインポーター
  の自社修理有無をWebSearchで再確認したが一次情報未到達のため「保留」を維持。最終判断は
  優先順位1・2候補へのヒアリング実施時に持ち越す方針に変更。コード変更なし)
- フェーズ196(2026-09-28 12:00 UTC定例更新): 設計・実装・テスト(コード面)は
  Stripe Webhook配信順序入れ替わりガードの横展開(フェーズ192〜195)完了をもって
  一巡し、他venture(aircon-pasha・course-set-pasha・line-reservation-ai)も含め
  「次回候補: 他venture・アイデア領域の前進」の記載が並ぶ状態になっていた。本venture
  固有の未対応事項を棚卸しした結果、コード側に残課題はなく、残りはpending-approval.md
  記載の3件(Stripeアカウント開設〈2026-09-27 08:00 UTC〉・LINE公式アカウント開設+
  Cloud Scheduler作成〈2026-09-15 03:00 UTC〉・顧客ヒアリング実施〈2026-09-11
  04:00 UTC〉、いずれもオーナー承認待ち)のみであることを確認した。オーナーが
  pending-approval.mdを確認する際に依存順・着手内容が一目でわかるよう、
  launch-readiness-checklist.mdを新規作成し、上記3件を依存順(Stripe→LINE公式
  アカウント/Scheduler→顧客ヒアリング)に整理した。コード変更・pending-approval.md
  への新規記載はなし(いずれも記載済みの内容を集約したのみ)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: 上記3件のいずれかがオーナーから承認された場合はその着手を
  最優先とし、それまでは他venture・アイデア領域の前進、または本チェックリストと
  pending-approval.mdの記載齟齬の定期棚卸しを行う。
- フェーズ197(2026-09-28 16:00 UTC定例更新): course-set-pashaフェーズ265
  (checkout-session-completed-event-order-guard-design.md、元はline-reservation-ai
  フェーズ続き285からの横展開)が`handle_checkout_session_completed()`の
  `stripe_customer_id`・`plan`双方にStripe Webhook配信順序入れ替わりガードを追加した
  一方、kura-pasha自身にはこの横展開が未反映のまま残っていたことが判明したため是正した。
  `stripe_customer_id`は既存の「未設定時のみ書き込み」方式で既に保護済みのため対象外とし、
  無条件上書きが残っていた`plan`の書き込みのみを対象に、`WorkshopStoreProtocol`へ
  `get/set_checkout_session_completed_event_time()`を追加、`stripe_webhook.py`に
  `_is_stale_checkout_session_completed_event()`を新設して「丸ごとスキップ」方針の
  ガードを配線した。詳細はcheckout-session-completed-plan-event-order-guard-design.md
  参照。テスト6件追加(`test_stripe_webhook.py`単体は166→172件)、venture全体
  `python3 prototype/run_all_tests.py`(16ファイルOK)・schema検証`python3
  schema/validate_test_cases.py`(32件、変更なし)いずれもパスを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: 他venture・アイデア領域の前進、または
  本チェックリストとpending-approval.mdの記載齟齬の定期棚卸し。
- 最終更新: 2026-09-28 16:00 UTC(フェーズ197: `handle_checkout_session_completed()`の
  `plan`書き込みにStripe Webhook配信順序入れ替わりガードを追加。
  `checkout_session_completed_event_time`新設、stale時はplanのみスキップする方針で配線。
  テスト6件追加、venture全体16ファイルOK・schema検証32件いずれもパス)
- フェーズ198(2026-09-28 21:00 UTC定例更新): フェーズ197の横展開確認の過程で、
  `stripe_webhook.py`の他イベントハンドラ(`handle_checkout_session_completed()`・
  `handle_customer_subscription_deleted()`・`handle_invoice_payment_failed()`・
  `handle_invoice_payment_succeeded()`)がいずれも`event_time`ベースの配信順序入れ替わり
  ガードを持つ一方、`handle_customer_subscription_updated()`だけはevent_time引数自体を
  持たず、`current_period_end`書き込み・`plan_id`同期
  (`subscription_plan_sync.sync_plan_on_subscription_event()`)・解約予約受理/取り消し
  通知のいずれも無条件で行われたまま残っていたことが判明したため是正した。
  `WorkshopStoreProtocol`へ`get/set_subscription_updated_event_time()`を新設(
  `subscription_status`自体は本イベントで変更されないため既存の
  `subscription_status_event_time`とは独立した専用フィールドとした)、`stripe_webhook.py`
  に`_is_stale_subscription_updated_event()`/`_record_subscription_updated_event_time()`
  を追加して、`current_period_end`・`plan_id`・通知いずれも対象に含む「丸ごとスキップ」
  方針のガードを配線した。`receive_stripe_webhook()`から`handle_customer_subscription_
  updated()`への`event_time`受け渡し配線も新設した(従来は渡す経路自体が存在しなかった)。
  詳細はsubscription-updated-event-order-guard-design.md参照。テスト4件追加
  (`test_stripe_webhook.py`単体は178→182件)、venture全体`python3
  prototype/run_all_tests.py`(16ファイルOK)・schema検証`python3
  schema/validate_test_cases.py`(32件、変更なし)いずれもパスを確認した。他venture
  (aircon-pasha・course-set-pasha・line-reservation-ai)の`customer.subscription.updated`
  相当ハンドラに同種のガード欠落が残っていないかの横断確認は次回以降の棚卸し候補として
  申し送る。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補: 上記の他venture横断確認、
  またはlaunch-readiness-checklist.mdとpending-approval.mdの記載齟齬の定期棚卸し。
- 最終更新: 2026-09-28 21:00 UTC(フェーズ198: `handle_customer_subscription_updated()`に
  Stripe Webhook配信順序入れ替わりガードを新設。`subscription_updated_event_time`新設、
  `current_period_end`・`plan_id`同期・解約予約通知を丸ごとスキップする方針で配線。
  テスト4件追加、venture全体16ファイルOK・schema検証32件いずれもパス)
- フェーズ199(2026-09-29 03:00 UTC定例更新): フェーズ198が申し送った他venture
  (aircon-pasha・course-set-pasha・line-reservation-ai)の`customer.subscription.updated`
  横断確認について、各ventureのREADME.mdを確認したところ、course-set-pashaフェーズ267
  (2026-09-28 21:00 UTC)・aircon-pashaフェーズ286(2026-09-28 23:00 UTC)・
  line-reservation-aiフェーズ続き287(2026-09-28 23:00 UTC)で、いずれも本ventureと
  同種のStripe Webhook配信順序入れ替わりガードが`customer.subscription.updated`
  ハンドラに追加済みであることを確認した。4venture全てで本件ガードが出そろったため、
  フェーズ198発の横断確認事項はここで完了とする。本フェーズはREADME棚卸しのみで
  コード変更は無く、venture全体`python3 prototype/run_all_tests.py`(16ファイルOK)・
  schema検証`python3 schema/validate_test_cases.py`(32件、変更なし)いずれも
  変更なしでパスを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  他venture・アイデア領域の前進、またはlaunch-readiness-checklist.mdと
  pending-approval.mdの記載齟齬の定期棚卸し。
- 最終更新: 2026-09-29 03:00 UTC(フェーズ199: フェーズ198発の他venture横断確認
  〈`customer.subscription.updated`ガード〉が4venture全てで完了済みであることを確認し
  クローズ。README棚卸しのみでコード変更なし)
- フェーズ200(2026-09-29 09:00 UTC定例更新): chatbot-intent-classification-design.md・
  chatbot-intent-classification-llm-prompt-draft.mdの「残課題」節を棚卸ししたところ、
  両ドキュメントとも実際にはフェーズ170で`prototype/chatbot_intent_router.py`として
  実装済みの`faq_intent_to_code()`相当のマッピング層・エスカレーション通知送信
  ヘルパー・memo_processing_request判定時への一言追加(`append_faq_followup_hint()`)
  を「次回以降の課題」「未着手」のまま記載が取り残していたことが判明した(フェーズ171・
  174で`cloud_function_webhook.py`への配線まで完了済みであることもあわせて未反映
  だった)。同様に、aircon-pashaへの横展開(実際にはフェーズ258〜260・2026-09-25で
  `prototype/chatbot_intent_router.py`・`route_chatbot_intent()`実装まで完了済み)も
  「未着手のまま残る」という古い記載のままだった。フェーズ173の「次回候補」でこの
  記載漏れの兆候(`faq_intent_to_code()`実装をフェーズ170完了後も候補として再掲)が
  一度生じ、フェーズ174のREADME側では発見・言及されていたものの、両設計ドキュメント
  本体の「残課題」節自体は当時訂正されないまま残っていた。両ドキュメントの該当箇所を
  取り消し線+実績(対応フェーズ・実装関数名)付きで訂正した。コード変更は無く
  ドキュメント訂正のみのため、回帰確認としてventure全体`python3
  prototype/run_all_tests.py`(16ファイルOK、変更なし)・schema検証`python3
  schema/validate_test_cases.py`(32件、変更なし)いずれもパスを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: line-reservation-aiに同種のチャットボット
  一次受付・意図分類モジュールが存在するかの確認(存在しない場合は横展開候補として
  検討)、他venture・アイデア領域の前進、またはlaunch-readiness-checklist.mdと
  pending-approval.mdの記載齟齬の定期棚卸し。
- 最終更新: 2026-09-29 09:00 UTC(フェーズ200: chatbot-intent-classification-design.md
  4節・chatbot-intent-classification-llm-prompt-draft.md「残課題」節の記載漏れ
  〈フェーズ170で実装済みのfaq_intent_to_code()マッピング層・エスカレーション通知
  ヘルパー・FAQ一言追加、フェーズ258〜260で完了済みのaircon-pasha横展開が、いずれも
  「未着手」のまま取り残されていた〉を発見・訂正。コード変更なし、テスト16ファイルOK・
  schema検証32件いずれもパス)
- フェーズ201(2026-09-29 10:00 UTC定例更新): フェーズ200が次回候補として残していた
  「line-reservation-aiに同種のチャットボット一次受付・意図分類モジュールが存在するかの
  確認」をline-reservation-ai側で実施してもらった結果を確認した。line-reservation-aiの
  intent-to-flow-mapping.mdには既に`intent: escalation`/`faq`が予約フロー外の既存
  カテゴリとして明記されており、faq-escalation-boundary.md・faq-response-templates.md
  (いずれも2026-07-30作成)により、本venture・course-set-pasha・aircon-pashaが
  2026-09-23以降に追加検討した「メモ生成コール手前の軽量意図分類レイヤー」とは異なる
  方式(予約処理そのものを行う単一の構造化出力LLMコールのintent列にfaq/escalationを
  含める方式)で、約2ヶ月前の時点から同等の機能を備えていたことが判明した。詳細は
  line-reservation-ai/chatbot-first-response-architecture-comparison.md参照。本venture
  側のコード変更は発生しないため横展開作業は不要と判断し、本件はクローズとする。
  回帰確認としてventure全体`python3 prototype/run_all_tests.py`(16ファイルOK、
  変更なし)・schema検証`python3 schema/validate_test_cases.py`(32件、変更なし)
  いずれもパスを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  他venture・アイデア領域の前進、またはlaunch-readiness-checklist.mdと
  pending-approval.mdの記載齟齬の定期棚卸し。
- 最終更新: 2026-09-29 10:00 UTC(フェーズ201: フェーズ200発の
  line-reservation-ai横断確認〈チャットボット一次受付・意図分類モジュールの有無〉が
  完了し、既に同等機能を備えていることを確認してクローズ。コード変更なし、
  テスト16ファイルOK・schema検証32件いずれもパス)
- フェーズ202(2026-10-02 02:00 UTC定例更新): 他3venture(aircon-pasha・
  course-set-pasha・line-reservation-ai、いずれも2026-10-01付)には既に存在するが
  本ventureには無かったcross-venture parityのギャップ(LPのHTML/CSS実装ドラフト未着手)
  に対応した。landing-page-wireframe.md・landing-page-copy-draft.mdの内容を踏まえ、
  landing-page/index.htmlを新規作成した。他venture同様、ローカルの静的ファイルのみで
  ドメイン取得・ホスティング・公開は行わず、CTAボタンはhref="#"の非活性プレースホルダー
  とした。本venture固有の「区分(新規制作/修理)によって納品案内の内容が分岐する」特性を
  表現するため、ビフォーアフターのモックアップ枠をJSを使わずradio+labelのCSSタブで
  新規制作/修理の2パターン切替にした点が他venture(1パターンのみ)との違い。
  landing-page-wireframe.mdの「未確定・今後の課題」節に実装状況を追記した。
  コード(prototype/)の変更はないため回帰確認として`python3 prototype/run_all_tests.py`
  (16ファイルOK、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)
  を再実行し、いずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: ビフォーアフター画像そのものの制作(ツール未決定、他venture共通の
  課題)、または他venture・アイデア領域の前進、launch-readiness-checklist.mdと
  pending-approval.mdの記載齟齬の定期棚卸し。
- 最終更新: 2026-10-02 02:00 UTC(フェーズ202: 他3venture対比で欠けていたLPの
  HTML/CSS実装ドラフトをlanding-page/index.htmlとして新規作成。区分〈新規制作/修理〉の
  ビフォーアフター切替をCSSタブで表現。ローカル静的ファイルのみ、公開は未実施。
  コード変更なし、テスト16ファイルOK・schema検証32件いずれもパス)
- フェーズ203(2026-10-02 09:00 UTC定例更新): aircon-pashaがフェーズ290
  (2026-10-02 05:00 UTC)で解消した「ビフォーアフター画像制作のツール・素材が未検討」
  の課題(本ventureのREADMEでも共通課題として言及していた論点)について、同じ方針を
  横展開した。Canva等の外部デザインツールはアカウント連携が発生しうるため不採用のまま、
  landing-page/index.html自身のCSSのみで「聞き取りメモ(手書き風・セリフ体・わずかな
  傾き)」→「納品案内(整形済み文書の行を模した横線書式)」のモックアップを実装し、
  新規制作・修理の両タブパネルにあったテキストのみのプレースホルダー枠を置き換えた。
  実際の生成文面は引用せず、レイアウトを表現する抽象的な線で代替している。新規の外部
  依存・アカウント作成は発生していない。landing-page-wireframe.mdの「未確定・今後の
  課題」節に経緯を追記した。コード(prototype/)の変更はないため回帰確認として
  `python3 prototype/run_all_tests.py`(16ファイルOK、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれも
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  course-set-pasha(SNS投稿プレビュー)・line-reservation-ai(LINEトーク画面)への
  同種CSSモックアップ方針の横展開、または他venture・アイデア領域の前進。
- 最終更新: 2026-10-02 09:00 UTC(フェーズ203: aircon-pasha発のCSSのみ
  ビフォーアフターモックアップ方針〈手書き風メモ→整形済み文書〉を横展開し、
  画像制作ツール未決定の課題を解消。外部依存・アカウント作成なし。コード変更なし、
  テスト16ファイルOK・schema検証32件いずれもパス)
- フェーズ204(2026-10-02 12:00 UTC定例更新): legal-notices-draft.mdの「前提・未確定
  事項」節・特商法表記表(支払方法欄)・「次のステップ候補」節に残っていた「決済代行
  サービスの選定は本venture未着手」という記載漏れを発見・是正した。実際には月額サブスク
  課金の決済代行サービスはStripeに確定済みで、checkout-initiation-flow-design.md・
  `prototype/checkout_session.py`・`prototype/stripe_webhook.py`として実装・テスト済み
  (他venture共通、pending-approval.md 2026-09-27 08:00 UTC記載分で実アカウント開設のみ
  承認待ち)。従来の記載は、line-reservation-aiのdeposit-payment-research.md(予約の
  無断キャンセル対策用デポジット機能という本ventureには存在しない別用途の調査)を誤って
  本venture未着手事項として参照していたことが原因と判明した。支払方法欄をStripe前提の
  記載に更新し、「次のステップ候補」も「決済処理方式の選定」から「実アカウント開設後の
  plan_id→Price ID対応表確定・従量課金の都度課金対応方法の具体化」に差し替えた。コード
  (prototype/)の変更はないため回帰確認として`python3 -m unittest discover -s prototype
  -p "test_*.py"`(171件)・`python3 schema/validate_test_cases.py`(32件)を再実行し、
  いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  course-set-pasha・aircon-pasha・line-reservation-aiのlegal-notices-draft.mdにも同種の
  「決済代行サービス選定未着手」という記載漏れが残っていないか棚卸しする。
- 最終更新: 2026-10-02 12:00 UTC(フェーズ204: legal-notices-draft.mdの決済代行サービス
  選定に関する記載漏れ〈実際はStripeに確定済み〉を発見・是正。コード変更なし、
  テスト171件・schema検証32件いずれもパス)
- フェーズ205(2026-10-02 15:00 UTC定例更新): llm-quality-verification-plan.mdの
  「記録先」節・「残る未確定事項」節に残っていた記載の古さを発見・是正した。「記録先」
  節は「本ventureは検証未着手のため、実際に着手する段階で…判断する」と未決のまま
  だったが、実際には同日(2026-09-12 20:00 UTC)にllm-quality-verification-results-
  template.mdが既に別ファイルとして作成済みであり、別ファイル切り出しの方針は確定して
  いた。同様に「残る未確定事項」3点目(member-retention-notice-design.md・
  contractor-transfer-design.md系ケースの一覧化方針)も、llm-quality-verification-
  results-template.mdの「記入方法」節で「各設計文書の判定基準節を参照し本表には対象外欄
  に一覧のみ残す」と既に確定済みであることを確認し、解消済みとして記載を更新した。
  両節とも、先に作成した結果記録テンプレート側の決定が計画書側に反映されていなかった
  という横展開漏れであり、legal-notices-draft.md系の記載漏れ是正(フェーズ204等)と
  同種の棚卸し作業にあたる。コード(prototype/)の変更はないため回帰確認として`python3
  prototype/run_all_tests.py`(16ファイルOK)・`python3 schema/validate_test_cases.py`
  (32件)を再実行し、いずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: 他venture・アイデア領域の前進、またはオーナーからの承認・回答を
  待つ。
- 最終更新: 2026-10-02 15:00 UTC(フェーズ205: llm-quality-verification-plan.mdの
  「記録先」「残る未確定事項」節に残っていた、結果記録テンプレート側で既に確定済みの
  決定が反映されていなかった記載の古さを是正。コード変更なし、テスト16ファイルOK・
  schema検証32件いずれもパス)
- フェーズ206(2026-10-02 21:00 UTC定例更新): aircon-pashaに存在するが本ventureには
  無かったcandidate-readiness-summary.md(ヒアリング候補の準備状況サマリ)を同形式で
  新規作成した。candidate-longlist-draft.md第一弾〜第八弾に分散していた優先順位1
  (ライディングショップ池上)・2(エクウスワールド)・候補継続2件(馬具職人工房・
  Apion-leather craft lab)・保留1件(ジャパンギャロップスインポーター)・除外1件
  (LEVOL)の判断根拠を優先順位順の一覧に整理した。優先順位1・2は連絡チャネル・
  依頼文面(initial-contact-message-draft.mdの草案A・B)が確定済みで、オーナーの
  初回コンタクト実施承認が下り次第着手できる状態にあることを明記した。新規のWebSearch
  調査・実際の連絡は行っていない。コード(prototype/)の変更はないため回帰確認として
  `python3 prototype/run_all_tests.py`(16ファイルOK、変更なし)を再実行しパスを確認
  した(schema検証は対象外のドキュメント作業のため未実行、32件から変更なしの想定)。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: 候補継続2件(馬具職人工房・
  Apion-leather craft lab)の連絡チャネルのWebSearch確認、または他venture・アイデア
  領域の前進。
- 最終更新: 2026-10-02 21:00 UTC(フェーズ206: aircon-pasha発のcandidate-readiness-
  summary.md形式を横展開し、ヒアリング候補8件〈優先順位1・2、候補継続2件、保留1件、
  除外1件〉の準備状況を一覧化。新規調査・実際の連絡なし。コード変更なし、テスト
  16ファイルOK)
- フェーズ207(2026-10-03 02:00 UTC定例更新): course-set-pashaフェーズ272
  (2026-10-02 19:00 UTC)が発見し本venture側への申し送りとした、landing-page-
  wireframe.mdの「最終更新」表記の記載漏れを是正した。フェーズ203
  (2026-10-02 09:00 UTC、CSSタブ化によるビフォーアフターモックアップ実装・
  HTML/CSS実装ドラフト作成)の内容が追記された後も、ファイル末尾の「最終更新」が
  フェーズ203以前の「2026-09-11 20:00 UTC」のまま更新されていなかった。コード
  (prototype/)の変更はないため回帰確認として`python3 prototype/run_all_tests.py`
  (16ファイルOK、変更なし)を再実行しパスを確認した(schema検証は対象外の
  ドキュメント作業のため未実行)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: 候補継続2件(馬具職人工房・Apion-leather craft lab)の連絡チャネルの
  WebSearch確認、または他venture・アイデア領域の前進。
- 最終更新: 2026-10-03 02:00 UTC(フェーズ207: course-set-pasha発の申し送りを受けて
  landing-page-wireframe.mdの「最終更新」記載漏れ(フェーズ203の内容追記後も
  2026-09-11 20:00 UTCのまま未更新だった点)を是正。コード変更なし、テスト
  16ファイルOK)
- フェーズ208(2026-10-07 00:00 UTC定例更新): フェーズ207の「次回候補」だった
  候補継続2件(馬具職人工房・Apion-leather craft lab)の連絡チャネル確認を
  candidate-longlist-draft.md第九弾として実施した。Apion-leather craft labの
  修理価格表ページ(apion.crayonsite.info/p/8/)はWebFetchツールのegressポリシーに
  より直接アクセスがブロックされ(j-g-i.com・フェーズ195と同種)、問い合わせ先の
  確認には至らなかった。馬具職人工房はWebSearchで再調査した結果、既存候補
  (個人の乗馬用馬具工房)とは別に、高松市(香川県)で1912年創業・現4代目という
  同一屋号の法人(犬用革製品メーカー、楽天市場店goto-tomorrow運営)の存在を新たに
  確認し、第一弾で既に指摘していた屋号の一般名詞性リスク(法人・個人の区別が
  公開情報から断定しづらい)を裏付ける結果となった。両候補とも具体的な連絡先
  (フォームURL・メールアドレス等)の特定には至らず、優先順位1・2候補のように
  連絡チャネルが確定済みの状態とは異なることを明記した。実際の問い合わせ・連絡は
  行っていない。コード(prototype/)の変更はないため回帰確認として`python3
  prototype/run_all_tests.py`(16ファイルOK、変更なし)を再実行しパスを確認した
  (schema検証は対象外のドキュメント作業のため未実行)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: 優先順位1・2候補(ライディング
  ショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認された場合は
  その着手を最優先とし、それまでは他venture・アイデア領域の前進。
- 最終更新: 2026-10-07 00:00 UTC(フェーズ208: 候補継続2件の連絡チャネルを
  WebSearch/WebFetchで確認。Apionはegressポリシーにより直接アクセス不可、
  馬具職人工房は同一屋号の別事業者〈高松市・犬用革製品メーカー〉の存在を確認し
  屋号の一般名詞性リスクを裏付け。具体的な連絡先特定には至らず、実際の連絡は
  行っていない。コード変更なし、テスト16ファイルOK)
- フェーズ209(2026-10-07 09:00 UTC定例更新): フェーズ208の次回候補(優先順位1・2候補への
  ヒアリング実施)はオーナー承認待ちのままのため、承認不要な範囲でline-reservation-aiが
  フェーズ続き297で行った「実Firestore接続アダプタの先行設計」と同種の前進を本ventureにも
  横展開した。`usage_counter_workshop.py`の4つのProtocol
  (`UserProfileStoreProtocol`・`WorkshopStoreProtocol`・`UsageCounterStoreProtocol`・
  `LinkingCodeStoreProtocol`)のうち、本venture側には実Firestore接続アダプタの設計が
  一件も存在していなかったことを確認し、メソッド数が少なく対象ドキュメントも単一
  (`user_profile/{user_id}`)の`UserProfileStoreProtocol`に限定して具象クラス
  `FirestoreUserProfileProvider`を設計した
  (firestore-provider-adapter-design.md新規作成)。`get_workshop_id`/`get_is_following`の
  読み取り失敗時フォールバック(InMemoryUserProfileStoreの既定値と一致させる)・
  `link`/`set_is_following`の`merge=True`部分更新方針を整理した。残り3つのProtocol
  (craftsman_workshop・usage_counter・pending_workshop_invites、合計30件超のメソッド)は
  一度に設計すると検討が発散するため対象外とし、次回候補として個別に残した。コード変更は
  なく、回帰確認として`python3 prototype/run_all_tests.py`(16ファイルOK、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれもパスする
  ことを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認
  された場合はその着手を最優先、(2)`WorkshopStoreProtocol`等の残り3つのProtocolの
  実Firestore接続アダプタ設計、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-07 09:00 UTC(フェーズ209: `UserProfileStoreProtocol`の実Firestore
  接続アダプタ`FirestoreUserProfileProvider`をfirestore-provider-adapter-design.mdに
  新規設計。コード変更なし、テスト16ファイル・schema検証32件いずれもパス)
- フェーズ210(2026-10-07 14:00 UTC定例更新): course-set-pashaフェーズ273
  (2026-10-07 10:00 UTC)が発見・是正した「landing-page-copy-draft.mdのFAQ追加分が
  テキストワイヤーフレームに反映漏れ」という同種の記載漏れが本ventureにも残っていないか
  横展開確認した。landing-page-copy-draft.mdフェーズ153(2026-09-21 04:00 UTC)で追加
  された5問目「ライト・スタンダード・複数職人プラン、どれを選べばよいですか?」が、
  landing-page-wireframe.mdのFAQセクション(テキストワイヤーフレーム図)には反映されて
  いなかった記載漏れを発見した。landing-page/index.html自体には`<details>`要素として
  5問目が既に実装済みであることを確認したうえで(実装側に変更は不要)、ワイヤーフレーム
  側のテキスト図に5問目を追記し、同ファイルの「最終更新」表記も2026-10-07 14:00 UTCに
  更新した。コード(prototype/)の変更はないため回帰確認として`python3
  prototype/run_all_tests.py`(16ファイルOK、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれもパスすることを
  確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認
  された場合はその着手を最優先、(2)`WorkshopStoreProtocol`等の残り3つのProtocolの
  実Firestore接続アダプタ設計、(3)line-reservation-aiのテキストワイヤーフレームにも
  同種のFAQ反映漏れが残っていないかの横展開確認、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-07 14:00 UTC(フェーズ210: course-set-pashaフェーズ273の指摘を受け、
  landing-page-wireframe.mdのFAQテキスト図に欠けていた5問目〈プラン選択案内〉を追記・
  是正。index.html自体は実装済みだったため変更なし。コード変更なし、テスト16ファイル・
  schema検証32件いずれもパス)
- フェーズ211(2026-10-07 19:00 UTC定例更新): フェーズ210の次回候補(2)に沿い、残り3つの
  Protocolのうちメソッド数最少・対象ドキュメント単一の`UsageCounterStoreProtocol`
  (`usage_counter/{workshop_id}`、`get`/`set`の2メソッド)の実Firestore接続アダプタ
  `FirestoreUsageCounterProvider`を設計した(firestore-usage-counter-provider-adapter-
  design.md新規作成)。設計の過程で、呼び出し元`check_and_increment_usage()`が
  `get`→(Python上でのcount+1計算)→`set`を2回の別々のProtocol呼び出しとして実行している
  ため、実Firestore環境では同一workshop_idへの並行リクエスト(複数職人プランでの同時利用等)
  でread-modify-write競合が起き、加算が1件取り落とされる可能性がある未解消のリスクを発見
  した。対応にはProtocol自体に単一の原子的メソッド(`increment_or_reset`)を追加する設計
  変更が必要なため、本フェーズでは方向性の記録に留め、実装は次回候補とした。コード変更は
  なく、回帰確認として`python3 prototype/run_all_tests.py`(16ファイルOK、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれもパスする
  ことを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認
  された場合はその着手を最優先、(2)`increment_or_reset`統合案の具体的なシグネチャ・
  既存テストへの影響整理、(3)`WorkshopStoreProtocol`・`LinkingCodeStoreProtocol`の実
  Firestore接続アダプタ設計、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-07 19:00 UTC(フェーズ211: `UsageCounterStoreProtocol`の実Firestore
  接続アダプタ`FirestoreUsageCounterProvider`を新規設計。設計過程で呼び出し元のread-
  modify-write競合リスクを発見し、対応方針〈Protocolへの原子的メソッド追加〉を記録。
  コード変更なし、テスト16ファイル・schema検証32件いずれもパス)
- フェーズ212(2026-10-07 20:00 UTC定例更新): フェーズ211の次回候補(2)に沿い、
  `increment_or_reset`統合案を実装した。`UsageCounterStoreProtocol`へ
  `increment_or_reset(workshop_id, current_month) -> int`(保存済みmonthが
  current_monthと不一致ならcount=0から、一致すれば現在のcountから+1し、書き込んだ
  countを返す単一の原子的メソッド)を追加し、`check_and_increment_usage()`を
  `get()`→ローカル変数での+1計算→`set()`という2メソッド呼び出しから本メソッド1回の
  呼び出しへ変更した(usage_counter_workshop.py)。`InMemoryUsageCounterStore`にも
  素朴な実装を追加し、既存の`get`/`set`はテスト側のブロック時未書き込み検証用途で
  引き続き使うためProtocolから削除していない。`test_usage_counter_workshop.py`へ
  `increment_or_reset`単体の積み上げ・月替わりリセット挙動を検証するテスト2件
  (`test_increment_or_reset_accumulates_within_same_month`・
  `test_increment_or_reset_resets_on_month_change`)を追加した。
  firestore-usage-counter-provider-adapter-design.md 3節・4節を実装済みの内容へ
  更新した(Firestore実装では`increment_or_reset`を`@firestore.transactional`で
  実装する必要がある旨を明記)。回帰確認として`python3 prototype/run_all_tests.py`
  (16ファイルOK、test_usage_counter_workshop.pyは新規2件を含め全件パス)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれも
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)優先順位1・2候補(ライディングショップ池上・エクウスワールド)へのヒアリング
  実施がオーナーから承認された場合はその着手を最優先、(2)残り2つのProtocol
  (`WorkshopStoreProtocol`・`LinkingCodeStoreProtocol`)の実Firestore接続アダプタ設計、
  (3)本フェーズで解消した競合リスクの他venture(line-reservation-ai・course-set-pasha・
  aircon-pasha・forklift-pasha)の同種カウンタ系Protocolへの横展開確認、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-07 20:00 UTC(フェーズ212: `UsageCounterStoreProtocol`へ原子的な
  `increment_or_reset`を追加し、`check_and_increment_usage()`のread-modify-write競合
  リスクを解消。`InMemoryUsageCounterStore`実装・テスト2件追加・design.md更新を含む。
  テスト16ファイル(新規2件含む)・schema検証32件いずれもパス)
- フェーズ213(2026-10-08 00:00 UTC定例更新): フェーズ212の次回候補(2)「残り2つの
  Protocol(`WorkshopStoreProtocol`・`LinkingCodeStoreProtocol`)の実Firestore接続
  アダプタ設計」のうち、メソッド数が少なく対象ドキュメントも単一の`pending_links/{code}`
  (follow時の新規workshop作成用連携コード、`LinkingCodeStoreProtocol`、workshop_linking.py
  66〜80行目)を先行して設計し、`linking-code-store-firestore-adapter-design.md`を新規
  作成した。course-set-pasha自身の`LinkingCodeStoreProtocol`向け設計(シグネチャ・
  ドキュメント構造が完全に一致)を本venture向けに適用し、`FirestorePendingLinkStore`
  (`save`/`get`/`delete`/`items`)の設計を詰めた。`get()`はドキュメント取得失敗・
  フィールド欠損のいずれも`None`に倒す安全側フォールバックとし、`items()`は
  `purge_expired_links()`用の全件`stream()`とした。対象外とした`pending_workshop_invites`
  向け招待コードStore(craftsman-account-linking-design.md 11節、ドキュメント構造が
  異なる別Protocol)は次回候補として残した。コード変更・外部アカウント作成のいずれも
  行っていない。回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (171件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、
  いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)優先順位1・2候補(ライディングショップ池上・エクウスワールド)へのヒアリング実施が
  オーナーから承認された場合はその着手を最優先、(2)`WorkshopStoreProtocol`(30件超の
  メソッド)の実Firestore接続アダプタ設計、(3)`pending_workshop_invites`向け招待コード
  Storeの実Firestore接続アダプタ設計、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-08 00:00 UTC(フェーズ213: `LinkingCodeStoreProtocol`
  〈pending_links/{code}向け〉の実Firestore接続アダプタ`FirestorePendingLinkStore`を
  新規設計〈linking-code-store-firestore-adapter-design.md〉。コード変更なし、
  テスト171件・schema検証32件いずれもパス)
- フェーズ214(2026-10-08 05:00 UTC定例更新): フェーズ213の次回候補(3)
  「`pending_workshop_invites`向け招待コードStoreの実Firestore接続アダプタ設計」に沿い、
  `invite-code-store-firestore-adapter-design.md`を新規作成した。`issue_invite_code_for_
  workshop`・`resolve_invite_code`・`add_member_from_invite_code`(workshop_linking.py
  251〜394行目)が読み書きする`pending_workshop_invites`向けの`FirestoreWorkshopInviteStore`
  を設計し、フェーズ213の`FirestorePendingLinkStore`(`pending_links`向け)と同じ
  save/get/delete/items構造を踏襲しつつ、保存フィールド名を`user_id`から`workshop_id`に
  差し替えた。2つのコレクションを同じ`LinkingCodeStoreProtocol`の別クラス実装として
  分離する方針(将来のフィールド追加等での構造分岐に備える)を3節に記録した。これにより、
  本venture自身の個別Protocol設計(`UsageCounterStoreProtocol`〈フェーズ211〉・
  `LinkingCodeStoreProtocol`のpending_links向け〈フェーズ213〉・pending_workshop_invites
  向け〈本フェーズ〉)は、残る`WorkshopStoreProtocol`(30件超のメソッド)を除き一通り完了した。
  コード変更・外部アカウント作成のいずれも行っていない。回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(171件、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれもパスする
  ことを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認された
  場合はその着手を最優先、(2)`WorkshopStoreProtocol`(30件超のメソッド)の実Firestore
  接続アダプタ設計、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-08 05:00 UTC(フェーズ214: `LinkingCodeStoreProtocol`
  〈pending_workshop_invites向け〉の実Firestore接続アダプタ`FirestoreWorkshopInviteStore`を
  新規設計〈invite-code-store-firestore-adapter-design.md〉。コード変更なし、
  テスト171件・schema検証32件いずれもパス)
- フェーズ215(2026-10-08 10:00 UTC定例更新): フェーズ214の次回候補(2)
  「`WorkshopStoreProtocol`(30件超のメソッド)の実Firestore接続アダプタ設計」に着手した。
  着手前の確認で、`workshop_linking.resolve_linking_code()`(workshop_linking.py 196行目)が
  引数`workshop_store`を`WorkshopStoreProtocol`型として宣言しているにもかかわらず、同関数が
  実際に呼び出す`set_members`(233行目、新規workshop作成時の1回限りの呼び出し)が同Protocolに
  宣言されておらず`InMemoryWorkshopStore`のみの独自実装に留まっていた設計ミスを発見し、
  本フェーズの前提作業として`WorkshopStoreProtocol`へ`set_members`を正式に追加し是正した
  (usage_counter_workshop.py、動作変更なし)。その上で、本venture他ventureの
  `UserProfileStoreProtocol`設計と同じ「最小の関連グループから着手する」方針に沿い、
  workshop新規作成時に書き込まれるフィールド群(`set_members`/`get_contractor_user_id`/
  `set_contractor_user_id`/`get_member_user_ids`/`add_member_user_id`/
  `get_member_display_name`/`get_plan_id`/`set_plan`/`get_workshop_name`/
  `set_workshop_name`/`get_first_generation_notice_sent`/`set_first_generation_notice_sent`/
  `all_workshop_ids`、計13メソッド)を「基盤グループ」として`FirestoreWorkshopStore`の設計を
  `workshop-store-firestore-adapter-design.md`に新規作成した。`add_member_user_id`は
  Firestoreの`ArrayUnion`センチネルにより、フェーズ212で解消した`UsageCounterStoreProtocol`
  と同種のread-modify-write競合を最初から回避できる設計とした。コード変更は
  `set_members`のProtocol宣言追加のみ(新規アダプタクラス自体は設計止まりで未実装)。
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(171件、
  変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれも
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認された
  場合はその着手を最優先、(2)`WorkshopStoreProtocol`の残りのグループ(メンバー削減系・
  契約者引き継ぎ系・trial系・stripe_customer_id順引き逆引き系・subscription_status+
  event_time系・payment_failure系・trial_end_notified_at・owner_notified_at系2種)の実
  Firestore接続アダプタ設計、(3)一時的な接続エラー時の安全側フォールバック方針の本venture
  全体を通じた統一的な整理、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-08 10:00 UTC(フェーズ215: `WorkshopStoreProtocol`に宣言漏れだった
  `set_members`を追加是正した上で、同Protocolの「基盤グループ」(workshop新規作成時の
  書き込みフィールド群、計13メソッド)の実Firestore接続アダプタ`FirestoreWorkshopStore`を
  新規設計〈workshop-store-firestore-adapter-design.md〉。コード変更は`set_members`の
  Protocol宣言追加のみ、テスト171件・schema検証32件いずれもパス)
- フェーズ216(2026-10-09 11:00 UTC定例更新): 着手時点でworkshop-store-firestore-adapter-
  design.mdには既に5節「メンバー削減系グループ」(`get_pending_reduction_effective_at`等
  5メソッド)が追加済みだったが、対応するREADME記載が本フェーズ開始時点まで漏れていたこと
  を確認した(当該節自体の設計内容は妥当で変更不要のため、本フェーズでは内容の追記・修正は
  行わずこの事実のみ記録する)。その上で、6節3点目の次回候補のうち**契約者引き継ぎ系**に
  着手し、`pending_contractor_transfer`フィールドの3メソッド(`get_pending_contractor_
  transfer`/`set_pending_contractor_transfer`/`clear_pending_contractor_transfer`、
  usage_counter_workshop.py 401〜412行目)の実Firestore接続アダプタ設計を7節に追加した
  (`get_contractor_user_id`/`set_contractor_user_id`自体は2節基盤グループで設計済みのため
  対象外)。`PendingContractorTransfer`dataclass(4フィールド)を、本venture初のケースと
  なる単一map型フィールドとして`craftsman_workshop/{workshop_id}`ドキュメント内にネスト
  保存する設計とし、独立コレクションに分離しない理由(常にworkshop_id経由でのみ参照される
  値である点)を7.1節に記録した。クリアは5節の`apply_member_reduction`と同じNone書き込み
  方式を踏襲。コード変更・外部アカウント作成のいずれも行っていない。回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(171件、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれもパスする
  ことを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認された
  場合はその着手を最優先、(2)`WorkshopStoreProtocol`の残りのグループ(trial系2フィールド・
  stripe_customer_id順引き逆引き系・subscription_status+各種event_time系・
  payment_failure系・trial_end_notified_at・owner_notified_at系2種)の実Firestore接続
  アダプタ設計、(3)一時的な接続エラー時の安全側フォールバック方針の統一的整理、(4)他
  venture・アイデア領域の前進。
- 最終更新: 2026-10-09 11:00 UTC(フェーズ216: `WorkshopStoreProtocol`の「契約者引き継ぎ系」
  グループ〈`pending_contractor_transfer`の3メソッド〉の実Firestore接続アダプタ設計を
  `workshop-store-firestore-adapter-design.md`7節に追加。コード変更なし、
  テスト171件・schema検証32件いずれもパス)
- フェーズ217(2026-10-09 15:00 UTC定例更新): フェーズ216の次回候補(2)に従い、
  `WorkshopStoreProtocol`の残りグループのうち**trial系2フィールド**
  (`trial_start_at`・`trial_generation_used`、計4メソッド)の実Firestore接続アダプタ設計に
  着手した。着手時点で`usage_counter_workshop.py`の`WorkshopStoreProtocol`を確認したところ、
  `InMemoryWorkshopStore.set_trial_start_at`(751行目)が実装されているにもかかわらず
  Protocol側(414行目`get_trial_start_at`の近傍)に宣言されていないことを発見した。1節
  1.1節で是正した`set_members`のProtocol宣言漏れと同種の不整合であるため、本フェーズの
  前提作業としてProtocol宣言を追加して是正した上で、`workshop-store-firestore-adapter-
  design.md`9節に4メソッドの実Firestore接続アダプタ設計(トップレベルのスカラー値、
  2節の基盤グループと同型の単純な読み書き)を追加した。`get_trial_start_at`が`None`を
  返すケースを、既存の`is_trial_period_over()`の安全側分岐(データ不整合時はトライアル
  未終了扱い)を活かすため独自デフォルト値で隠蔽しない方針とした点、`set_trial_generation_
  used`のデフォルト引数(`used: bool = True`)をProtocol適合性のためアダプタ側にも
  引き継いだ点を9.1節に記録した。コード変更あり(usage_counter_workshop.pyのProtocol
  宣言追加のみ、実装クラス・呼び出し元の挙動に変更なし)、回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(171件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれもパスすることを確認
  した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生して
  いないためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認された
  場合はその着手を最優先、(2)`WorkshopStoreProtocol`の残りのグループ(stripe_customer_id
  順引き逆引き系・subscription_status+各種event_time系・payment_failure系・
  trial_end_notified_at・owner_notified_at系2種)の実Firestore接続アダプタ設計、
  (3)一時的な接続エラー時の安全側フォールバック方針の統一的整理、(4)他venture・アイデア
  領域の前進。
- 最終更新: 2026-10-09 15:00 UTC(フェーズ217: `usage_counter_workshop.py`の
  `WorkshopStoreProtocol`に`set_trial_start_at`の宣言漏れを発見・是正。trial系2フィールド
  〈4メソッド〉の実Firestore接続アダプタ設計を`workshop-store-firestore-adapter-
  design.md`9節に追加。テスト171件・schema検証32件いずれもパス)
- フェーズ218(2026-10-09 19:00 UTC定例更新): フェーズ217の次回候補(1)のうち
  **stripe_customer_id順引き逆引き系**(`get_stripe_customer_id`/`set_stripe_customer_id`/
  `get_workshop_id_by_stripe_customer_id`、計3メソッド)の実Firestore接続アダプタ設計を
  `workshop-store-firestore-adapter-design.md`11節に追加した。順引きは2節の基盤グループと
  同じトップレベルのスカラー値、逆引きはaircon-pasha firestore-provider-adapter-design.md
  5節と同じ専用逆引きコレクション`stripe_customer_index/{stripe_customer_id}`への
  バッチ書き込み方式を踏襲した。付け替え時の旧インデックスエントリ削除は、
  line-reservation-aiが既により完成度の高い設計(stripe-customer-id-reverse-lookup-
  design.md)を確立済みであることを確認した上で、aircon-pasha側の簡潔な設計(新規設定
  ケースのみ)を本venture初版としては踏襲し、改善の次回候補として残した(11.1節・12節)。
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (171件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、
  いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部
  公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)優先順位1・2候補(ライディングショップ池上・エクウスワールド)へのヒアリング実施が
  オーナーから承認された場合はその着手を最優先、(2)`WorkshopStoreProtocol`の残りの
  グループ(subscription_status+各種event_time系・payment_failure系・
  trial_end_notified_at・owner_notified_at系2種)の実Firestore接続アダプタ設計、
  (3)付け替え時の旧インデックスエントリ削除(line-reservation-aiの設計を参考に改善)、
  (4)一時的な接続エラー時の安全側フォールバック方針の統一的整理、(5)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-09 19:00 UTC(フェーズ218: `WorkshopStoreProtocol`の
  「stripe_customer_id順引き逆引き系」グループ〈3メソッド〉の実Firestore接続アダプタ設計を
  `workshop-store-firestore-adapter-design.md`11節に追加。テスト171件・schema検証32件
  いずれもパス)
- フェーズ219(2026-10-09 20:00 UTC定例更新): フェーズ218の次回候補(2)に従い、
  `WorkshopStoreProtocol`の残りグループのうち**subscription_status+各種event_time系**
  (`get_subscription_status`/`set_subscription_status`・
  `get_subscription_status_event_time`/`set_subscription_status_event_time`・
  `get_checkout_session_completed_event_time`/`set_checkout_session_completed_event_time`・
  `get_subscription_updated_event_time`/`set_subscription_updated_event_time`・
  `get_current_period_end`/`set_current_period_end`、5フィールド・計10メソッド、
  usage_counter_workshop.py 454〜526行目)の実Firestore接続アダプタ設計を
  `workshop-store-firestore-adapter-design.md`13節に追加した。event_time系4フィールドは
  aircon-pasha firestore-provider-adapter-design.md 17節が確立した「Stripe Webhook配信
  順序ガード用の基準線としてのみ使う単純な読み書き」という設計方針を踏襲しつつ、
  dataclassを介さない本venture側の構造に合わせ2節・9節・11節と同じ`self._doc_ref(
  workshop_id).get()`からの直接参照方式を採用した。`subscription_status`は
  event_time系と異なり`InMemoryWorkshopStore.get_subscription_status`に合わせ
  未設定時のデフォルトを`None`ではなく`"trialing"`とし、`set_subscription_status`の
  `InvalidSubscriptionStatusError`バリデーションをFirestore書き込み前にPython側で
  完結させる設計とした点を13.3節に記録した。コード変更なし、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(171件、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれもパスする
  ことを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認された
  場合はその着手を最優先、(2)`WorkshopStoreProtocol`の残りのグループ(payment_failure系・
  trial_end_notified_at・owner_notified_at系2種)の実Firestore接続アダプタ設計、
  (3)付け替え時の旧`stripe_customer_index`エントリ削除(line-reservation-aiの設計を参考に
  改善)、(4)一時的な接続エラー時の安全側フォールバック方針の統一的整理、(5)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-09 20:00 UTC(フェーズ219: `WorkshopStoreProtocol`の
  「subscription_status+各種event_time系」グループ〈5フィールド・10メソッド〉の実
  Firestore接続アダプタ設計を`workshop-store-firestore-adapter-design.md`13節に追加。
  テスト171件・schema検証32件いずれもパス)
- フェーズ220(2026-10-09 22:00 UTC定例更新): フェーズ219の次回候補(2)に従い、
  `WorkshopStoreProtocol`の残りグループのうち**payment_failure系**
  (`get_payment_failure_detected_at`/`set_payment_failure_detected_at`/
  `clear_payment_failure_detected_at`・`get_payment_failure_reminder_sent_at`/
  `set_payment_failure_reminder_sent_at`、2フィールド・計5メソッド、
  usage_counter_workshop.py 528〜554行目)の実Firestore接続アダプタ設計を
  `workshop-store-firestore-adapter-design.md`15節に追加した。aircon-pashaの同名
  フィールドが`set_*`にOptional値を渡す1メソッド方式でクリアを表現するのに対し、
  本ventureはdocstringが明記する通り`set_payment_failure_detected_at`/
  `clear_payment_failure_detected_at`を2メソッドに分ける点が異なり、
  `InMemoryWorkshopStore.clear_payment_failure_detected_at`が
  `payment_failure_detected_at`・`payment_failure_reminder_sent_at`・
  `payment_suspension_owner_notified_at`(owner_notified_at系2種のうち未設計の
  1フィールド)の計3フィールドを同時にクリアする仕様であることを確認し、同一ドキュメント
  への1回の`set(merge=True)`呼び出しで3フィールドを同時に`None`書き込みする設計とした
  (15.3節)。`payment_suspension_owner_notified_at`自体のget/set設計は次回候補の
  owner_notified_at系2種の節に残した。コード変更なし、回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(171件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれもパスすることを
  確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認された
  場合はその着手を最優先、(2)`WorkshopStoreProtocol`の残りのグループ
  (trial_end_notified_at・owner_notified_at系2種)の実Firestore接続アダプタ設計、
  (3)付け替え時の旧`stripe_customer_index`エントリ削除(line-reservation-aiの設計を参考に
  改善)、(4)一時的な接続エラー時の安全側フォールバック方針の統一的整理、(5)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-09 22:00 UTC(フェーズ220: `WorkshopStoreProtocol`の
  「payment_failure系」グループ〈2フィールド・5メソッド〉の実Firestore接続アダプタ設計を
  `workshop-store-firestore-adapter-design.md`15節に追加。テスト171件・schema検証32件
  いずれもパス)
- フェーズ221(2026-10-10 02:00 UTC定例更新): フェーズ220の次回候補(2)に従い、
  `WorkshopStoreProtocol`の残りグループ**trial_end_notified_at・owner_notified_at系2種**
  (`get_trial_end_notified_at`/`set_trial_end_notified_at`・
  `get_blocked_but_billing_owner_notified_at`/`set_blocked_but_billing_owner_notified_at`・
  `get_payment_suspension_owner_notified_at`/`set_payment_suspension_owner_notified_at`、
  3フィールド・計6メソッド、usage_counter_workshop.py 556〜601行目)の実Firestore接続
  アダプタ設計を`workshop-store-firestore-adapter-design.md`17節に追加した。
  `trial_end_notified_at`は`set_*`がOptionalを受けずクリア経路を持たない1方向フラグ、
  他2フィールドは`None`書き込みでクリアを表現する1メソッド方式という違いをInMemory実装
  (839〜862行目)通りに反映した。さらに15.1節で未確認のまま残っていた課題(本節の
  `set_payment_suspension_owner_notified_at`と15節`clear_payment_failure_detected_at`が
  同じフィールド名に書き込む経路の整合性)を確認し、両者とも同一ドキュメントへの
  `set(merge=True)`による後勝ち上書きで競合しないことを17.3節に記録した。これにより
  `WorkshopStoreProtocol`の実Firestore接続アダプタ設計が全グループ完了し、本venture内の
  4Protocol(`UserProfileStoreProtocol`・`WorkshopStoreProtocol`・
  `UsageCounterStoreProtocol`・`LinkingCodeStoreProtocol`)すべての設計が完了したことを
  18節に記録した。コード変更なし、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(171件、変更なし)・`python3 schema/validate_test_cases.py`
  (32件、変更なし)を再実行し、いずれもパスすることを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし。次回候補: (1)優先順位1・2候補(ライディングショップ池上・
  エクウスワールド)へのヒアリング実施がオーナーから承認された場合はその着手を最優先、
  (2)4つの設計ドキュメントの`merge=True`部分更新方針・安全側フォールバック方針の横断
  レビュー、(3)付け替え時の旧`stripe_customer_index`エントリ削除(line-reservation-aiの
  設計を参考に改善)、(4)一時的な接続エラー時の安全側フォールバック方針の統一的整理、
  (5)他venture・アイデア領域の前進。
- 最終更新: 2026-10-10 02:00 UTC(フェーズ221: `WorkshopStoreProtocol`の
  「trial_end_notified_at・owner_notified_at系2種」グループ〈3フィールド・6メソッド〉の
  実Firestore接続アダプタ設計を`workshop-store-firestore-adapter-design.md`17節に追加し、
  本Protocol・本venture内全4Protocolの実Firestore接続アダプタ設計を完了。テスト171件・
  schema検証32件いずれもパス)
- フェーズ222(2026-10-10 08:00 UTC定例更新): 他venture(course-set-pasha・aircon-pasha)
  で繰り返し発見されてきた「設計ドキュメントは記述済みだがProtocol宣言に反映されていない」
  パターン(course-set-pashaフェーズ283、aircon-pashaフェーズ303、本venture自身の
  フェーズ215〈`set_members`〉・217)が本venture内の他グループにも残っていないかの
  横断監査を実施した。各`*StoreProtocol`クラスの宣言メソッドと対応する`InMemory*Store`
  実装クラスの実装メソッドを機械的に突き合わせたところ、`WorkshopStoreProtocol`の
  メンバー削減系グループ(`get_pending_reduction_effective_at`/
  `get_specified_retention_member_name`は宣言済みだが、対となる
  `set_pending_reduction_effective_at`/`set_specified_retention_member_name`が宣言から
  漏れていたことを発見した。`workshop-store-firestore-adapter-design.md`5節は両setterを
  含む5メソッドを一体のグループとして設計済みで、`cloud_function_webhook.py`959行目は
  `workshop_store: WorkshopStoreProtocol`型引数越しに`set_specified_retention_member_name`
  を直接呼び出しており(hasattr等のガードなし)、型契約上の実際の抜け穴だったことを確認した。
  `usage_counter_workshop.py`の`WorkshopStoreProtocol`に両メソッドの宣言を追加して是正した
  (`InMemoryWorkshopStore`側の実装・挙動は無変更)。なお、同じ機械チェックで
  course-set-pasha・line-reservation-aiにも候補が出たが、精査の結果いずれも既存の意図的な
  設計(1クラスが複数Protocolを満たす多重実装〈`is_configured`等〉、テスト専用セットアップ
  メソッド〈`set_configured`〉、継承元Protocolからの引き継ぎ〈`StoreSettingsStoreProtocol`
  が`StoreProfileStoreProtocol`のgetter群を継承〉)であり誤検知と判断し、変更は行っていない。
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(171件、変更
  なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれも
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認された
  場合はその着手を最優先、(2)5.1節に残る「`apply_member_reduction`が
  `specified_retention_member_name`をクリアしない」という挙動上の疑問点(設計ドキュメントの
  スコープ外として先送りされていた点)の仕様確認、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-10 08:00 UTC(フェーズ222: 他venture〈course-set-pasha・aircon-pasha〉
  で発見済みの「Protocol宣言漏れ」パターンの横断監査を実施し、`WorkshopStoreProtocol`の
  `set_pending_reduction_effective_at`/`set_specified_retention_member_name`の宣言漏れ
  〈design記載はあったが実装が反映されていなかった〉を発見・是正。他venture分は精査の上
  誤検知と判断し変更なし。テスト171件・schema検証32件いずれもパス)
- フェーズ223(2026-10-10 14:00 UTC定例更新): フェーズ222「次回候補(2)」に残っていた、
  `apply_member_reduction`が`specified_retention_member_name`をクリアしない点
  (workshop-store-firestore-adapter-design.md 5.1節・6節1点目で意図的設計か見落としかを
  断定できず先送りしていた論点)の仕様を確定した。`specified_retention_member_name`を
  member_retention_selection受信から該当縮小サイクルの`apply_member_reduction`実行までの
  「サイクル1回限りの入力」と位置づけ、クリアせず残すと次回の縮小サイクルで指定名が
  再送信されなかった場合に前回サイクルの指定名が誤って再利用されるデータ不整合が生じうる
  ことを根拠に、`apply_member_reduction`実行時に`pending_member_reduction_effective_at`と
  同様クリアする仕様に確定した。`InMemoryWorkshopStore.apply_member_reduction`
  (usage_counter_workshop.py)に`_specified_retention_name_by_workshop.pop(workshop_id,
  None)`を追加し、`WorkshopStoreProtocol`のdocstringにも明記。既存テスト
  `test_pending_reduction_specified_name_matches_contractor`にクリア確認を追加し、
  新規`test_pending_reduction_does_not_reuse_stale_specified_name_across_cycles`
  (1回目サイクルで指定名消費後、2回目サイクルで再指定しなければ`specified_member_matched`
  がFalseに戻ることを検証)を追加した。workshop-store-firestore-adapter-design.mdに
  19節(確定事項の記録)・20節(次回候補更新)を追加し、5.1節の該当箇所にも解消済みである
  旨を追記した。`python3 prototype/run_all_tests.py`(16ファイル、test_usage_counter_
  workshop.py 136件〈新規1件含む〉)・`python3 schema/validate_test_cases.py`(32件、
  変更なし)をいずれも再実行しパスを確認した。承認が必要なアクション(支払い・アカウント
  作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)優先順位1・2候補(ライディングショップ池上・エクウスワールド)への
  ヒアリング実施がオーナーから承認された場合はその着手を最優先、(2)4つの設計ドキュメントが
  前提とする`merge=True`の部分更新方針・安全側フォールバック方針の横断レビュー、
  (3)付け替え時の旧`stripe_customer_index`エントリ削除、(4)他venture・アイデア領域の前進。
- フェーズ224(2026-10-10 21:00 UTC定例更新): フェーズ223の次回候補(3)「付け替え時の旧
  `stripe_customer_index`エントリ削除」(11.1節・12節1点目から継続していた残課題、
  line-reservation-aiの`stripe-customer-id-reverse-lookup-design.md`を参考にした改善)を
  実装した。`InMemoryWorkshopStore.set_stripe_customer_id`(usage_counter_workshop.py)に、
  同一`workshop_id`に別の`stripe_customer_id`が再紐付けされた場合、古い`stripe_customer_id`
  の逆引きエントリ(`_workshop_id_by_stripe_customer_id`)を除去してから新しいエントリを
  書き込む処理を追加し、line-reservation-aiの`InMemoryStoreProfileStore.
  set_stripe_customer_id`と同じ方針に揃えた。通常は`resolve_existing_stripe_customer_id()`
  相当の処理が既存customerを再利用するため再紐付け自体は起こらない想定だが、防御的対応として
  実装し、古い`stripe_customer_id`宛のWebhookイベント(Stripe側の遅延配送等)が別workshopに
  誤って解決されるリスクを防いだ。実Firestore接続アダプタ側(11節)も対称の対応が必要である
  旨をworkshop-store-firestore-adapter-design.md 11.1節に追記し、21節に本フェーズの詳細・
  22節に次回候補を記録した。`test_usage_counter_workshop.py`に新規テスト1件
  (`test_set_stripe_customer_id_removes_stale_reverse_index_entry_on_relink`)を追加し、
  `python3 prototype/run_all_tests.py`(16ファイル、test_usage_counter_workshop.py 72件
  〈新規1件含む〉)・`python3 schema/validate_test_cases.py`(32件、変更なし)をいずれも
  再実行しパスを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認された
  場合はその着手を最優先、(2)4つの設計ドキュメントが前提とする`merge=True`の部分更新方針・
  安全側フォールバック方針の横断レビュー、(3)一時的な接続エラー時の安全側フォールバック方針の
  統一的整理、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-10 14:00 UTC(フェーズ223: `specified_retention_member_name`の縮小実行時
  クリア方針を確定し、`apply_member_reduction`実行時にクリアするよう修正。テスト1件追加、
  計136件・schema検証32件いずれもパス)
- 最終更新: 2026-10-10 21:00 UTC(フェーズ224: `InMemoryWorkshopStore.
  set_stripe_customer_id`に、同一workshop_idへの再紐付け時に旧stripe_customer_idの逆引き
  エントリを除去する処理を追加〈line-reservation-aiの設計を参考に改善〉。テスト1件追加、
  schema検証32件いずれもパス)
- フェーズ225(2026-10-11 02:00 UTC定例更新): フェーズ224の次回候補(2)「一時的な接続
  エラー時の安全側フォールバック方針の統一的整理」(workshop-store-firestore-adapter-
  design.md 3節・9.1節・11.1節・13.3節・15.3節・17.3節で繰り返し先送りしてきた論点)を
  解消した。他venture(aircon-pasha・course-set-pasha・line-reservation-ai)が既に確立
  済みの原則(`.get()`自体の例外はtry/exceptで捕捉し、各フィールドの既存の「未設定」
  デフォルト値に合流させる〈fail-open〉。ただし値が認可・決済ゲートの判定に直接使われ、
  デフォルト値が「拒否」を意味する場合のみ例外を伝播させる〈fail-closed〉)を本venture
  全体に適用した。cloud_function_webhook.py 1722行目・usage_counter_workshop.py 960行目
  の調査により、基盤グループの`get_contractor_user_id`(契約者本人確認による決済認可
  ゲート)・`get_plan_id`(利用上限プラン決定)の2メソッドがline-reservation-aiの
  `owner_user_id`と同型のfail-closed例外に該当することを確認し、両メソッドは例外を
  捕捉せず伝播させる方針として確定した(コード変更なし、元々例外を捕捉していない実装の
  まま)。それ以外の全グループ(メンバー削減系・契約者引き継ぎ系・trial系・
  stripe_customer_id順引き逆引き系・subscription_status+event_time系・payment_failure系・
  trial_end_notified_at・owner_notified_at系2種、計14メソッド)はfail-open方針に確定し、
  各コード例に`try/except Exception: return <既存デフォルト値>`を追加した。
  workshop-store-firestore-adapter-design.mdに23節(確定事項の記録)・24節(次回候補更新)
  を追加し、3節・9.1節・11.1節・13.3節・15.3節・17.3節の該当箇所にも解消済みである旨を
  追記した。本フェーズは設計ドキュメントのみの変更(実Firestore接続アダプタ自体は実装
  未着手、オーナー承認待ち)のため、`InMemoryWorkshopStore`への変更は発生していない。
  `python3 prototype/run_all_tests.py`(16ファイル、変更なし)・`python3 schema/
  validate_test_cases.py`(32件、変更なし)をいずれも再実行しパスすることを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補(ライディングショップ
  池上・エクウスワールド)へのヒアリング実施がオーナーから承認された場合はその着手を
  最優先、(2)4つの設計ドキュメントが前提とする`merge=True`の部分更新方針・安全側
  フォールバック方針(本節で確定した例外方針含む)の横断レビュー、(3)付け替え時の旧
  `stripe_customer_index`エントリ削除の実Firestore接続アダプタ側対称対応(実装自体は
  オーナー承認待ち)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-11 02:00 UTC(フェーズ225: 一時的な接続エラー時の安全側フォールバック
  方針を本venture全体で統一的に確定〈原則fail-open、契約者・プラン判定の2メソッドのみ
  fail-closed〉。設計ドキュメントのみの変更、テスト16ファイル・schema検証32件いずれも
  変更なしでパス)
- フェーズ226(2026-10-11 09:00 UTC定例更新): フェーズ225の次回候補(2)「4つの設計
  ドキュメントが前提とするmerge=Trueの部分更新方針・安全側フォールバック方針の横断
  レビュー」を実施した。firestore-provider-adapter-design.md・firestore-usage-counter-
  provider-adapter-design.md・linking-code-store-firestore-adapter-design.md・
  invite-code-store-firestore-adapter-design.mdの4ドキュメントを23節のfail-open/
  fail-closed基準に照らして見直した結果、3ドキュメント(UserProfileStoreProtocol・
  LinkingCodeStoreProtocol×2)は既存の読み取り系フォールバック設計がそのまま整合しており
  変更不要と確認した一方、firestore-usage-counter-provider-adapter-design.mdの本流メソッド
  `increment_or_reset`についてはFirestore実装例自体が未記載(素朴な`get`/`set`のみ)で
  エラー時の方針が未確定であることを発見した。`increment_or_reset`は認可・決済ゲートでは
  なく利用回数の計測目的であり、Firestore接続エラー・トランザクション競合は本venture側の
  データ不整合ではなく一時的な基盤側の問題であることから、23節の趣旨(一時的エラーで
  サービスを使えなくなる事故を避ける)に合致するfail-open(エラー時は当月初回利用として
  1を返し取り漏れを許容する)と確定し、`@firestore.transactional`を用いたFirestore実装
  サンプルを同ドキュメント5節に追加した。あわせて、書き込み系メソッド(`set`/`save`/
  `delete`/`link`等)が例外を捕捉せず伝播させる設計は4ドキュメント共通の意図的な方針
  (23節が対象とした「読み取り系の`.get()`」の範囲外)であることを明文化した。
  いずれも設計ドキュメントのみの変更(実Firestore接続アダプタ自体は実装未着手、オーナー
  承認待ち)のため、`InMemoryUsageCounterStore`等への変更は発生していない。
  `python3 prototype/run_all_tests.py`(16ファイル、変更なし)・`python3 schema/
  validate_test_cases.py`(32件、変更なし)をいずれも再実行しパスすることを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。次回候補: (1)優先順位1・2候補(ライディングショップ
  池上・エクウスワールド)へのヒアリング実施がオーナーから承認された場合はその着手を
  最優先、(2)付け替え時の旧`stripe_customer_index`エントリ削除の実Firestore接続アダプタ
  側対称対応(実装自体はオーナー承認待ち)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-11 09:00 UTC(フェーズ226: 4つのFirestoreアダプタ設計ドキュメントを
  横断レビューし、3ドキュメントは既存設計のまま整合することを確認、`increment_or_reset`
  のみfail-open方針とFirestore実装例が未確定だったため確定・追記。設計ドキュメントのみの
  変更、テスト16ファイル・schema検証32件いずれも変更なしでパス)
- フェーズ227(2026-10-11 18:00 UTC定例更新): フェーズ226の次回候補(2)「付け替え時の旧
  `stripe_customer_index`エントリ削除の実Firestore接続アダプタ側対称対応」に着手した。
  workshop-store-firestore-adapter-design.md 11節`set_stripe_customer_id`のコード例を、
  line-reservation-ai store-profile-store-firestore-adapter-design.md 2節の
  `FirestoreStoreProfileStore.set_stripe_customer_id`と同じ型式(付け替え前の値を
  `get_stripe_customer_id`で取得→`WriteBatch`組み立て→旧値が存在し新値と異なる場合のみ
  `stripe_customer_index`の旧ドキュメントを`batch.delete()`)に更新し、21節で実装済みの
  `InMemoryWorkshopStore.set_stripe_customer_id`の付け替え時挙動と設計上の契約を一致させた
  (25節)。あわせて、23節の統一方針により`get_stripe_customer_id`が接続エラー時に`None`を
  返すケースでも、新たに追加した付け替え前値取得の呼び出しが削除処理を安全にスキップする
  (無関係なインデックスを誤って削除する事故が起きない)ことを確認した。コード変更は行わず
  設計doc更新のみのため、回帰確認として`python3 prototype/run_all_tests.py`(16ファイル、
  変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、いずれも
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)4つの設計ドキュメント
  の`merge=True`の部分更新方針・安全側フォールバック方針の横断レビュー、(2)優先順位1・2候補
  (ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認された
  場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-11 18:00 UTC(フェーズ227: workshop-store-firestore-adapter-design.md
  11節`set_stripe_customer_id`に付け替え時の旧`stripe_customer_index`エントリ削除を追加し、
  21節のInMemory実装との契約を一致させた。設計ドキュメントのみの変更、テスト16ファイル・
  schema検証32件いずれも変更なしでパス)
- フェーズ228(2026-10-11 21:00 UTC定例更新): フェーズ227の次回候補(1)「4つの設計
  ドキュメントの`merge=True`の部分更新方針・安全側フォールバック方針の横断レビュー」の
  うち、フェーズ226で既に完了していた「接続エラー時の安全側フォールバック方針」とは別の
  観点である`merge=True`部分更新方針について、4ドキュメント(firestore-provider-adapter-
  design.md・firestore-usage-counter-provider-adapter-design.md・linking-code-store-
  firestore-adapter-design.md・invite-code-store-firestore-adapter-design.md)を
  workshop-store-firestore-adapter-design.md 2〜25節と横断的に確認した(同ファイル27節に
  記録)。「対象ドキュメントが独立フィールドの集合か、一体不可分なフィールド組か」という
  単一の基準でいずれも一貫しており、矛盾は見つからなかった(確認のみで設計変更は発生せず)。
  これによりフェーズ226の次回候補1点目はフェーズ226・228の2回に分けて完了した。設計
  ドキュメントのみの変更、テスト16ファイル・schema検証32件いずれも変更なしでパス。承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)結合実装フェーズに備えた準備作業
  (Firestoreセキュリティルール草案、テストダブル切り替え方式の設計等)、(2)優先順位1・2
  候補(ライディングショップ池上・エクウスワールド)へのヒアリング実施がオーナーから承認
  された場合はその着手を最優先、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-11 21:00 UTC(フェーズ228: 4つのFirestoreアダプタ設計ドキュメントの
  `merge=True`部分更新方針を横断レビューし、矛盾なく一貫していることを確認〈確認のみ、
  設計変更なし〉。テスト16ファイル・schema検証32件いずれも変更なしでパス)
- フェーズ229(2026-10-11 23:00 UTC定例更新): aircon-pashaフェーズ309「次回候補(2)」の
  横断点検(他venture〈course-set-pasha・kura-pasha・line-reservation-ai・forklift-pasha〉に
  同種の「薄いCloud Functionsエントリポイント未実装のスケジューラ本体」が残っていないか)
  の対象として本venture自身を確認した結果、daily_scheduler.pyの`run_daily_workshop_checks()`
  (design 2節「Cloud Function G」、フェーズ112で選定ロジック・送信配線本体は実装済み)には、
  aircon-pashaの`cloud_function_send_deletion_candidate_final_confirmations.py`に相当する
  薄いCloud Functionsエントリポイントが未実装のまま残っていたことが判明した(他3venture
  〈course-set-pasha・line-reservation-ai・aircon-pasha自身〉は該当するスケジューラ本体を
  起動するエントリポイントを既に持つ)。`cloud_function_run_daily_workshop_checks.py`を
  新規作成し、aircon-pasha版と同じ「本体は依存注入でテスト可能、main(request)だけが実
  functions_frameworkリクエストオブジェクトを扱う薄い配線」構成で実装した。
  `get_daily_workshop_checks_runtime_dependencies()`は実Firestore接続・実LINE Push
  Message API接続のいずれも実GCPプロジェクト・実LINE公式アカウント開設後でなければ構築
  できないため(オーナー承認待ち、pending-approval.md参照)、検証用の`InMemoryWorkshopStore`・
  `InMemoryLinePushClient`を返す設計とした。本関数はCloud Scheduler(日次・暫定JST 04:00、
  daily-scheduler-design.md参照)がHTTPトリガーとして起動する想定のため、Stripe/LINE
  Webhookと異なりリクエストのbody・署名ヘッダのいずれも参照せず、常に200を返す設計とした
  (失敗〈failed〉が残っても次回起動時に自然に再試行される既存design方針のため)。
  `test_cloud_function_run_daily_workshop_checks.py`を新規作成しテスト5件(依存ファクトリが
  InMemory実装を返すこと・呼び出しごとに新規インスタンスを返すこと・その出力が
  `run_daily_workshop_checks()`にそのまま渡せること、`main()`が常に200/"OK"を返すこと・
  連続呼び出しでも例外が伝播しないこと)を追加、全5件パス。回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(17ファイル・176件、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を実行し、いずれもパスする
  ことを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし(実Cloud Scheduler作成・実
  Firestore/LINE接続自体は既存の承認待ち事項の範囲内であり、新たな承認待ち事項ではない)。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)
  forklift-pashaはトライアル終了通知自体がまだ設計段階(未実装)のため本横断点検の対象外
  であることを確認済み、これにより本横断点検は4venture全ての確認が完了、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-11 23:00 UTC(フェーズ229: `cloud_function_run_daily_workshop_checks.py`
  を新設し、`run_daily_workshop_checks()`を起動する薄いCloud Functionsエントリポイントを
  実装。aircon-pashaフェーズ309の横断点検で発見した本venture固有の欠落を解消。テスト5件
  追加、全176件パス)
- フェーズ230(2026-10-12 16:00 UTC定例更新): フェーズ229の次回候補(3)「他venture・
  アイデア領域の前進」として、candidate-longlist-draft.md第九弾(2026-10-07 00:00 UTC・
  フェーズ208)で確認済みだった「候補1・候補2以外(馬具職人工房、Apion-leather craft lab、
  保留のジャパンギャロップスインポーター)への連絡要否・時期」の判断材料(両候補とも
  公開情報のみでは具体的な連絡チャネルが特定できなかった)が、initial-contact-message-
  draft.mdの「未確定事項」に反映されずに残っていた(他venture・過去フェーズでも繰り返し
  発生しているcross-document parityの記載漏れと同種)ことを発見し解消した。同ファイルの
  該当項目に、連絡チャネル不明により当面「時期未定」のまま据え置き、優先順位1・2候補への
  ヒアリング実施(承認後)の際に間接的な手がかりを確認する方針である旨を追記した。文面
  草案本体・実際の連絡は変更なし(オーナー承認後に実施する前提のまま)。コード変更は無く、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(17ファイル・
  176件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を再実行し、
  いずれもパスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部
  公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)
  承認待ち事項(優先順位1・2候補へのヒアリング実施)がオーナーから承認された場合は
  その着手を最優先、(2)他venture・アイデア領域の前進。
- 最終更新: 2026-10-12 16:00 UTC(フェーズ230: initial-contact-message-draft.mdの
  「未確定事項」に、候補1・候補2以外への連絡チャネルが公開情報のみでは特定できなかった
  旨の記載漏れを解消。設計ドキュメントのみの変更、テスト176件・schema検証32件いずれも
  変更なしでパス)
- フェーズ231(2026-10-13 07:00 UTC定例更新): フェーズ228の次回候補(1)「結合実装フェーズに
  備えた準備作業(Firestoreセキュリティルール草案、テストダブル切り替え方式の設計等)」の
  うち、テストダブル切り替え方式(フェーズ145〜147の`runtime_dependencies`依存注入パターン)
  は既に対応済みだったため、未着手だったFirestoreセキュリティルール草案に着手した。
  firestore-security-rules-draft.mdを新規文書化し、本ventureのFirestoreアクセスが全て
  Cloud Functions(Admin SDK)経由であり、クライアント(LINEミニアプリ・ブラウザ等)からの
  直接アクセス経路が設計上存在しないことを確認した上で、対象5コレクション(craftsman_
  workshop・stripe_customer_index・user_profile・pending_workshop_invites・
  pending_links・usage_counter)全てを明示的にdeny-allとするルール草案、および承認後の
  Firebase Local Emulator Suiteでの検証手順を記載した。実Firestoreプロジェクトが無いため
  本ルール自体の実行検証は今回出来ていない(設計レビューのみ)ことを「4. 未検証・残課題」に
  明記した。コード変更は無く、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(17ファイル・176件、変更なし)・`python3 schema/validate_test_cases.py`
  (32件、変更なし)を再実行し、いずれもパスすることを確認した。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし(実Firestoreプロジェクト作成自体は既存の承認待ち事項の範囲内であり、新たな
  承認待ち事項ではない)。次回候補: (1)承認待ち事項(優先順位1・2候補へのヒアリング実施・
  実Firestoreプロジェクト作成等)がオーナーから承認された場合はその着手を最優先、(2)同じ
  deny-allルール草案パターンを他venture(aircon-pasha・course-set-pasha・line-
  reservation-ai・forklift-pasha)にも横展開できるか個別確認、(3)他venture・アイデア
  領域の前進。
- 最終更新: 2026-10-13 07:00 UTC(フェーズ231: firestore-security-rules-draft.mdを新規
  文書化。本venture全コレクションをdeny-allとするFirestoreセキュリティルール草案・
  承認後の検証手順を記載。設計ドキュメントのみの変更、テスト176件・schema検証32件いずれも
  変更なしでパス)
- フェーズ232(2026-10-13 08:00 UTC定例更新): line-reservation-aiフェーズ319(2026-10-13
  04:00 UTC)の次回候補(2)「他venture(aircon-pasha・course-set-pasha・kura-pasha)の
  `deletion_candidate.py`にも同種機能が欠けていないかの横断点検」を受けて本venture自身を
  確認した結果、aircon-pasha・course-set-pashaには存在するStripe解約起点の削除候補化
  トリガー(`deletion_candidate.py`、stripe-cancellation-deletion-candidate-trigger-
  design.mdフェーズ123・91)自体が本ventureにはまだ一切実装されていないことが判明した
  (data-retention-policy.md「削除候補化後の最終確認」節〈フェーズ20〉は想定のみで、
  実装が追随していなかった)。あわせて、data-retention-policy.mdが記載する永続データの
  コレクション名`user_profile`が、実際に確定した正式名`craftsman_workshop`と異なる
  (data-retention-policy.md自身が当時「残課題」としていた不整合)ことも発見した。
  stripe-cancellation-deletion-candidate-trigger-design.mdを新規文書化し、本venture固有の
  差異(取り消しトリガーは`customer.subscription.updated`ではなく`subscription_status`を
  実際に`"active"`へ書き込む`checkout.session.completed`であること、専用のstaleガードを
  新設せず既存の`_is_stale_subscription_status_event()`ガードに相乗りすること)を整理した
  上で、同フェーズ内で実装まで行った。`usage_counter_workshop.py`の`WorkshopStoreProtocol`/
  `InMemoryWorkshopStore`に`get_deletion_candidate_at`/`set_deletion_candidate_at`/
  `clear_deletion_candidate_at`の3メソッドを追加し、新規`prototype/deletion_candidate.py`に
  `mark_deletion_candidate_on_subscription_deleted()`・`clear_deletion_candidate_on_
  subscription_reactivated()`・`list_deletion_candidates()`(365日後の洗い出し、読み出し
  専用)を実装、`stripe_webhook.py`の`handle_customer_subscription_deleted()`・
  `handle_checkout_session_completed()`それぞれの既存の状態更新分岐内から呼び出す配線を
  追加した。`test_deletion_candidate.py`を新設(9件)、`test_stripe_webhook.py`に3件追加
  (event_time有無での書き込み分岐・再契約時のクリアを確認)し、回帰確認として
  `python3 test_stripe_webhook.py`(185件中185件成功)・`python3 -m unittest discover -s
  prototype -p "test_*.py"`(17→18ファイル、176→184件)・`python3 schema/validate_test_
  cases.py`(32件、変更なし)を実行し、いずれもパスすることを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。日次バッチからの`list_deletion_candidates()`呼び出し
  配線・削除候補化後の最終確認(LINE push/メール代替経路)・data-retention-policy.md本体の
  `user_profile`表記訂正は本フェーズのスコープ外とし、設計文書5節に次回候補として残した。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)
  `list_deletion_candidates()`を日次バッチへ配線し、aircon-pasha・course-set-pasha型の
  削除候補化後の最終確認送信・「連絡不能」オーナーレビュー用レポート(line-reservation-ai
  フェーズ318・319相当)を本ventureにも実装する、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-13 08:00 UTC(フェーズ232: Stripe解約〈`customer.subscription.
  deleted`〉起点の削除候補化トリガーが本ventureに未実装だったcross-venture parityの
  ギャップを解消。stripe-cancellation-deletion-candidate-trigger-design.mdを新規文書化し
  同フェーズ内で実装、`deletion_candidate.py`新設・`WorkshopStoreProtocol`に3メソッド
  追加・`stripe_webhook.py`の2ハンドラへ配線。テスト12件追加、`test_stripe_webhook.py`は
  185件中185件成功、`unittest discover`は176→184件、schema検証32件は変更なしでパス)
- フェーズ233(2026-10-13 09:00 UTC定例更新): フェーズ232の次回候補(2)「
  `list_deletion_candidates()`を日次バッチへ配線し、aircon-pasha・course-set-pasha型の
  削除候補化後の最終確認送信・『連絡不能』オーナーレビュー用レポート(line-reservation-ai
  フェーズ318・319相当)を本ventureにも実装する」に着手し、同フェーズ内で実装まで行った。
  deletion-candidate-final-confirmation-design.mdを新規文書化し、本venture固有の差異
  (契約単位は`craftsman_workshop/{workshop_id}`・送信対象は`contractor_user_id`1名に
  限定、送信形式は既存通知と同じプレーンテキストでFlex Messageは使わない)を整理した。
  `usage_counter_workshop.py`の`WorkshopStoreProtocol`/`InMemoryWorkshopStore`に
  `get/set_deletion_confirmation_sent_at`・`get/set_deletion_confirmation_unreachable_at`
  の4メソッドを追加し、新規`prototype/deletion_candidate_final_confirmation.py`に
  経路判定(`route_deletion_candidate_confirmation`)・送信配線
  (`send_deletion_candidate_final_confirmations`)・store wiring込みの結合関数
  (`run_due_deletion_candidate_final_confirmations`)・「連絡不能」オーナーレビュー用
  レポート(`list_unreachable_deletion_candidates`・
  `render_unreachable_deletion_candidates_report`)を実装した。`daily_scheduler.py`の
  `run_daily_workshop_checks()`に`user_profile_store`引数を追加し、既存3系統に続く
  4番目の処理として本機能の送信配線を呼び出すよう配線、
  `cloud_function_run_daily_workshop_checks.py`の`get_daily_workshop_checks_runtime_
  dependencies()`にも`user_profile_store`(`InMemoryUserProfileStore()`)の既定値を追加
  した。`test_deletion_candidate_final_confirmation.py`を新設(20件)、
  `test_daily_scheduler.py`・`test_cloud_function_run_daily_workshop_checks.py`も配線
  変更に合わせて更新し、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(18→19ファイル、184→205件)・`python3 schema/validate_test_cases.py`
  (32件、変更なし)・`python3 prototype/run_all_tests.py`(19ファイル全てパス)を実行し、
  いずれもパスすることを確認した。実際の削除実行バッチ(自動削除)・代替のメール経路は
  引き続き本設計のスコープ外(line-reservation-ai・aircon-pasha同様)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし(実Firestore・実LINE Messaging API接続自体は既存の
  承認待ち事項の範囲内であり、新たな承認待ち事項ではない)。次回候補: (1)承認待ち事項が
  オーナーから承認された場合はその着手を最優先、(2)forklift-pashaはLINE非依存の
  Webフォーム構成のため本パターン自体の対象外であることを確認済み、他venture側は
  aircon-pasha・course-set-pasha・line-reservation-ai・kura-pashaの4件で揃ったため
  cross-venture parityのこの系統の横断点検は一旦完了とみなす、(3)他venture・アイデア
  領域の前進。
- 最終更新: 2026-10-13 09:00 UTC(フェーズ233: 削除候補化後の最終確認送信・「連絡不能」
  オーナーレビュー用レポートを新規実装。`deletion_candidate_final_confirmation.py`新設・
  `WorkshopStoreProtocol`に4メソッド追加・`daily_scheduler.py`/`cloud_function_run_daily_
  workshop_checks.py`へ配線。テスト21件追加〈新設ファイル20件+既存2ファイル更新〉、
  `unittest discover`は184→205件、schema検証32件・run_all_tests.py19ファイルいずれも
  変更なしでパス)
- フェーズ234(2026-10-13 17:00 UTC定例更新): workshop-store-firestore-adapter-design.md
  28節に残っていた「承認後の結合実装フェーズに備えた準備作業」に着手し、
  forklift-pasha/firestore-composite-index-plan.md(フェーズ150)が確立した方針(venture
  全体に分散している複合インデックス必要箇所を1ドキュメントに集約し、デプロイ可能な
  `firestore.indexes.json`を先行して書き出す)を本ventureに横展開した。
  firestore-composite-index-plan.mdを新規文書化し、`daily_scheduler.py`・
  `payment_suspension_owner_notification.py`・`deletion_candidate_final_confirmation.py`が
  現状`all_workshop_ids()`の全件走査+インメモリ条件分岐で代替している3種の抽出クエリ
  (トライアル30日到達報告・決済失敗3日前リマインド・支払い停止オーナー通知)、および
  `deletion_candidate.list_deletion_candidates()`と`deletion_confirmation_sent_at`判定を
  1クエリに統合する場合に備えた索引の計4件を洗い出し、`firestore.indexes.json`として
  書き出した。あわせて、`blocked_but_billing_candidates.list_blocked_but_billing_
  candidates()`が`craftsman_workshop`(`subscription_status`)と`user_profile`
  (`is_following`)という2つの異なるコレクションをまたぐ条件であるため複合インデックス
  単体では解決できず、既存のインメモリ二段構え(範囲クエリ絞り込み→個別`get()`)を
  実Firestore接続後も維持する想定である旨を明文化した。コード変更なし、文書・JSON作成の
  みのため回帰確認として`python3 prototype/run_all_tests.py`(19ファイル全てパス)・
  `python3 schema/validate_test_cases.py`(32件中32件パス)を実行し、いずれも変更なしで
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項が
  オーナーから承認された場合はその着手を最優先、(2)#4(削除候補最終確認)の2段階構成を
  実Firestore接続後に1クエリへ統合するかどうかの結合実装フェーズでの判断、(3)他venture・
  アイデア領域の前進。
- フェーズ235(2026-10-13 18:00 UTC定例更新): line-reservation-aiフェーズ続き320が
  発見した「連絡不能の理由(なぜ最終確認が送達できなかったか)が記録されていない」という
  既知の限界について、aircon-pashaフェーズ313・course-set-pashaフェーズ294では既に
  横展開済みだったが、本venture(`deletion_candidate_final_confirmation.py`)には未反映の
  まま残っていたことを確認し、同じ理由コード記録・表示機能を実装した。(1)
  `usage_counter_workshop.py`の`WorkshopStoreProtocol`に`set_deletion_confirmation_
  unreachable_reason()`・`get_deletion_confirmation_unreachable_reason()`を追加し、
  `InMemoryWorkshopStore`に対応するdict・getter/setterを実装、(2)
  `deletion_candidate_final_confirmation.py`に理由コード定数
  `UNREACHABLE_REASON_NOT_FOLLOWING`(本ventureは経路判定がis_followingのみに基づくため
  aircon-pasha版と同じく1種のみ)を新設し、`send_deletion_candidate_final_confirmations()`
  がMARK_UNREACHABLEに倒す際に書き込むよう配線、(3)`UnreachableDeletionCandidate`に
  `unreachable_reason`フィールド(本フィールド追加前の既存データはNoneのまま「不明」表示に
  フォールバックし後方互換を保つ)・`unreachable_reason_label`プロパティを追加し、
  `render_unreachable_deletion_candidates_report()`の各行に理由ラベルを追記した。テスト6件
  追加(ブロック時の理由コード書き込み2件、`list_unreachable_deletion_candidates()`の理由
  読み取り・未設定時フォールバック2件、レポート文言への反映1件、既存アサーション更新1件)、
  `python3 -m unittest discover -s prototype -p "test_*.py"`は205→207件全てパス、
  `python3 run_all_tests.py`19ファイル全てパス、`python3 schema/validate_test_cases.py`
  32件中32件パス(いずれも変更なし)を確認した。これにより4venture
  (aircon-pasha・course-set-pasha・kura-pasha・line-reservation-ai)全てで連絡不能理由の
  記録が揃った(forklift-pashaは削除候補機能自体が未実装のため対象外)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された
  場合はその着手を最優先、(2)#4(削除候補最終確認)の2段階構成を実Firestore接続後に
  1クエリへ統合するかどうかの結合実装フェーズでの判断(フェーズ234の次回候補(2)が未着手の
  まま残っている)、(3)他venture・アイデア領域の前進。
- フェーズ236(2026-10-13 20:00 UTC定例更新): firestore-composite-index-plan.md
  (フェーズ234)の集計対象に、フェーズ235で追加された「連絡不能」オーナーレビュー用
  レポート(`list_unreachable_deletion_candidates()`)が含まれていなかったことに気づき、
  索引要否を確認した。同関数は`deletion_confirmation_unreachable_at != null`という
  単一フィールド判定のみでソート条件・他フィールドとの複合条件を持たないため、
  Firestoreの自動単一フィールド索引で足り、追加の複合インデックスは不要であることを
  確認した(firestore-composite-index-plan.mdに追記)。コード変更なし、文書追記のみの
  ため回帰確認として`python3 prototype/run_all_tests.py`(19ファイル全てパス)・
  `python3 schema/validate_test_cases.py`(32件中32件パス)を実行し、いずれも変更なしで
  パスすることを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち
  事項がオーナーから承認された場合はその着手を最優先、(2)#4(削除候補最終確認)の2段階
  構成を実Firestore接続後に1クエリへ統合するかどうかの結合実装フェーズでの判断
  (フェーズ234の次回候補(2)、未着手のまま残っている)、(3)他venture・アイデア領域の前進。
- フェーズ237(2026-10-15 00:00 UTC定例更新): forklift-pashaフェーズ151の次回候補(2)
  「他venture内の同種ドキュメント間(README.mdと個別設計ファイル)の記載整合性について、
  更新のたびにいずれか一方のみに記録される記載漏れが起きていないか棚卸しの余地がある」を
  受け、本ventureに横展開して棚卸しを実施した。各設計ファイル内の「解消済み・フェーズNN」
  形式の注記(mvp-flow-draft.md・contractor-transfer-confirmation-detection-design.md・
  contractor-transfer-expired-notice-design.md・trial-end-condition-design.md・
  subscription-cancellation-notification-design.md・unfollow-billing-faq.md等に出現する
  フェーズ2・3・4・17・37・38・39・40・45・48・54・55・76・80・81・133・140の計17件)を
  grepで抽出し、該当する全フェーズ番号がREADME.md側にも記載済みであることを確認した。
  forklift-pashaで発見されたような「設計ファイル側にのみ記録され、README.mdへの記録が
  一度も行われていない」記載漏れは本ventureには見つからなかった。コード変更なし、
  棚卸し結果の記録のみのため回帰確認として`python3 prototype/run_all_tests.py`
  (19ファイル全てパス)・`python3 schema/validate_test_cases.py`(32件中32件パス)を
  実行し、いずれも変更なしでパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)#4(削除候補最終確認)の2段階構成を実Firestore接続後に1クエリへ統合するかどうかの
  結合実装フェーズでの判断(フェーズ234の次回候補(2)、未着手のまま残っている)、
  (3)同種の記載整合性棚卸しを未実施の他venture(aircon-pasha・course-set-pasha・
  line-reservation-ai)への横展開、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-15 00:00 UTC(フェーズ237: forklift-pashaフェーズ151が提起した
  README.md/個別設計ファイル間の記載整合性棚卸しを本ventureに横展開し、「解消済み・
  フェーズNN」注記17件全てがREADME.mdに反映済みであることを確認。記載漏れは発見されず、
  コード変更なし)
- フェーズ238(2026-10-16 03:00 UTC定例更新): フェーズ228の次回候補(2)「テストダブル
  切り替え方式の設計」(28節、未着手のまま残っていた)に着手した。
  `cloud_function_run_daily_workshop_checks.get_daily_workshop_checks_runtime_
  dependencies()`(常に非NoneのInMemory実装を返す)と`cloud_function_webhook.
  get_runtime_dependencies()`(空dictを返す)の2系統で、呼び出し先のNone許容方針が
  異なることを確認した上で、専用フラグ`KURA_PASHA_FIRESTORE_ENABLED`(値`"1"`で
  有効、未設定時は常にInMemoryへ安全側フォールバック)による切り替え条件を設計し、
  両エントリポイントそれぞれへの適用案(擬似コード)をruntime-dependency-switching-
  design.mdにまとめた。`FirestoreWorkshopStore`等の実クラス自体はworkshop-store-
  firestore-adapter-design.md等で設計済みの擬似コードを参照するのみで、本フェーズ・
  本.pyファイルへの実コード化はいずれも行わない(承認後の結合実装フェーズに持ち越す
  方針を明記)。コード変更なし、文書追加のみのため回帰確認として`python3 -m unittest
  discover -s prototype -p "test_*.py"`(207件)・`python3 schema/validate_test_
  cases.py`(32件中32件パス)を実行し、いずれも変更なしでパスすることを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生して
  いないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから
  承認された場合はその着手を最優先、(2)`KURA_PASHA_FIRESTORE_ENABLED`命名規則の
  他venture(aircon-pasha・course-set-pasha・line-reservation-ai・forklift-pasha)
  への横展開検討、(3)#4(削除候補最終確認)の2段階構成統合判断(フェーズ234の次回候補
  (2)、未着手のまま残っている)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-16 03:00 UTC(フェーズ238: 実Firestore承認後のランタイム依存
  切り替え方式〈専用フラグ`KURA_PASHA_FIRESTORE_ENABLED`による安全側フォールバック
  付き切り替え〉を設計し、runtime-dependency-switching-design.mdを新設。既存2つの
  `get_xxx_runtime_dependencies()`それぞれへの適用案を擬似コードでまとめた。コード
  変更なし)
- フェーズ239(2026-10-16 13:00 UTC定例更新): フェーズ234
  (firestore-composite-index-plan.md)の次回候補として残っていた「`deletion_candidate.
  list_deletion_candidates()`(`deletion_candidate_at <= now`の範囲クエリ)と
  `build_deletion_candidate_confirmation_states()`(インメモリでの
  `deletion_confirmation_sent_at == null`フィルタ)の2段階構成を、実Firestore接続後に
  複合インデックス#4を使う1クエリへ統合するかどうか」(フェーズ234の次回候補(2)、
  フェーズ237・238でも未着手のまま残っていた)に着手した。`list_deletion_candidates()`の
  呼び出し元が`run_due_deletion_candidate_final_confirmations()`の1箇所のみであることを
  確認した上で、統合する方針を決定した(deletion-candidate-query-consolidation-decision.md
  新設)。理由として、現状の2段階構成では`deletion_candidate_at`が解約日+365日で固定される
  一方`deletion_confirmation_sent_at`は送信済みでも消えないため、1段目のクエリが「送信済み
  で今後何もしなくてよい過去の解約者全件」を実運用期間に比例して読み込み続ける(読み取り件数が
  単調増加する)問題を指摘し、複合インデックス#4による単一クエリへの統合でこれを回避できる
  ことを記録した。firestore-composite-index-plan.mdの該当する残課題欄に
  「解消済み・フェーズ239」を注記した。InMemory実装・既存テストの変更は行わない方針とした
  (Protocolのシグネチャ変更が不要なため)。実コード化自体は他の実Firestore接続作業と同様、
  オーナー承認後の結合実装フェーズに持ち越す。コード変更なし、文書追加のみのため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(207件)・`python3 schema/
  validate_test_cases.py`(32件中32件)を実行し、いずれも変更なしでパスすることを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合は
  その着手を最優先、(2)同種の「InMemoryでは2段階だが実クエリでは1段に統合可能」な構成が
  他venture(aircon-pasha・course-set-pasha・forklift-pasha・line-reservation-ai)の削除候補
  ・通知系処理にも存在するかの横展開検討、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-16 13:00 UTC(フェーズ239: フェーズ234の次回候補を受け、
  deletion_candidate_final_confirmationの2段階クエリ構成を実Firestore接続後に1クエリへ
  統合する方針を決定〈deletion-candidate-query-consolidation-decision.md新設〉。読み取り
  件数が送信済み件数の増加に比例して単調増加する問題を解消できることを統合理由として記録。
  コード変更なし)
- フェーズ240(2026-10-17 01:00 UTC定例更新): フェーズ239「残る課題」の次回候補(2)として
  残っていた、同種の「InMemoryでは2段階だが実クエリでは1段に統合可能」な構成が他venture
  (aircon-pasha・course-set-pasha・forklift-pasha・line-reservation-ai)の削除候補・通知系
  処理にも存在するかの横展開調査を実施した(deletion-candidate-query-consolidation-
  horizontal-survey.md新設)。aircon-pasha(`list_deletion_candidates()`→
  `build_deletion_candidate_confirmation_states()`)・course-set-pasha(同型構成だが
  firestore-composite-index-plan.md自体が未着手)・forklift-pasha(`list_deletion_
  candidates()`→`select_due_deletion_candidate_final_confirmations()`、関数名のみ異なる
  同型構成)の3ventureには同じ2段階構成と読み取り件数単調増加の問題が存在することを確認した。
  line-reservation-aiは`is_store_deletion_candidate()`が全条件を単一述語にまとめる設計で、
  そもそも2段階に分かれていないため対象外であることを確認した。コード変更なし、文書追加のみ
  のため回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(207件)・
  `python3 schema/validate_test_cases.py`(32件中32件)を実行し、いずれも変更なしでパスする
  ことを確認した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから
  承認された場合はその着手を最優先、(2)course-set-pasha・forklift-pashaにもaircon-pashaの
  決定doc相当を新設し複合インデックス設計に反映する(course-set-pashaはfirestore-composite-
  index-plan.md自体の新設から)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-17 01:00 UTC(フェーズ240: フェーズ239の次回候補を受け、deletion_
  candidate_final_confirmationの2段階クエリ構成の横展開調査を実施。aircon-pasha・
  course-set-pasha・forklift-pashaには同型構成が存在し統合方針が適用可能、line-reservation
  -aiは単一述語設計のため対象外であることを確認した。コード変更なし)
- フェーズ241(2026-10-17 11:00 UTC定例更新): フェーズ240次回候補(2)「course-set-pasha・
  forklift-pashaへの決定doc横展開」は、course-set-pashaフェーズ301(03:00 UTC)・
  forklift-pashaフェーズ163(02:00 UTC)で既に完了済みであることを確認した(いずれも
  decision doc新設・firestore-composite-index-plan.md/firestore.indexes.json反映済み、
  本venture側の追加作業は不要)。
  あわせてforklift-pashaフェーズ163の決定docが「kura-pashaは連絡不能概念自体を持たない」
  と記録していたのが誤りであることを発見した。実際には本venture
  (`deletion_candidate_final_confirmation.route_deletion_candidate_confirmation()`)も
  aircon-pashaと同じく`is_following=False`で即`MARK_UNREACHABLE`に倒す、LINEブロック
  由来の連絡不能概念を持つ。この誤りが原因で、aircon-pashaフェーズ320〜321で導入された
  「フォロー再開時に`deletion_confirmation_unreachable_at`をクリアする」配線
  (aircon-pashaフェーズ322でcourse-set-pasha・forklift-pasha・line-reservation-aiへの
  横展開確認は行われたが、本ventureは当時の確認対象に含まれていなかった)が本venture
  には未着手のまま残っていたことが判明した。
  `deletion_candidate_final_confirmation.py`に`clear_deletion_confirmation_unreachable_at()`
  (aircon-pasha版と同じ、workshop_id起点の「クリア配線」)を新設し、
  `cloud_function_webhook.process_follow_event()`の再フォロー処理
  (`clear_blocked_but_billing_owner_notified_at()`と同じ箇所)に配線した。テスト1件
  (`test_process_follow_event_of_a_linked_user_clears_deletion_confirmation_unreachable_at`)
  を追加し、`python3 prototype/test_cloud_function_webhook.py`(355件中355件)・
  `python3 prototype/run_all_tests.py`(19ファイル中19件)・
  `python3 schema/validate_test_cases.py`(32件中32件)いずれもパスすることを確認した
  (回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナー
  から承認された場合はその着手を最優先、(2)forklift-pashaの決定doc(フェーズ163)の
  「kura-pashaは連絡不能概念自体を持たない」という誤記自体の訂正、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-17 11:00 UTC(フェーズ241: フェーズ240次回候補(2)の確認過程で
  forklift-pashaフェーズ163決定docの「kura-pashaは連絡不能概念自体を持たない」という誤記を
  発見・訂正。本venture自身にも`clear_deletion_confirmation_unreachable_at()`を新設し
  `process_follow_event()`に配線。テスト1件追加、355件・19ファイル・schema検証32件パス)
- フェーズ242(2026-10-17 12:00 UTC定例更新): フェーズ241の次回候補(2)「forklift-pasha
  の決定doc(フェーズ163)の誤記訂正」に着手しようとしたところ、git log(コミット4c9c950
  の差分)を確認した結果、実際にはフェーズ241自身の作業の中で既にforklift-pasha側の
  deletion-candidate-query-consolidation-decision.mdの該当箇所(「kura-pashaは連絡不能
  概念自体を持たない」との記載)を訂正済みであったことが判明した。フェーズ241のREADME
  記述(本文・次回候補リストの双方)がこの訂正実施を反映しておらず、既に完了していた
  作業を未着手の次回候補として残してしまっていた記述漏れだったため、本フェーズでは
  コード変更・新規設計は行わず、次回候補リストから該当項目を削除して記述を整合させる
  のみとした(なおforklift-pasha側の訂正内容自体に誤りはなく、再修正の必要はない)。
  あわせて、フェーズ241のエントリ末尾に「最終更新」行が記載されていなかった(定例の
  記載漏れ)ため上記で補った。コード変更なし、文書修正のみのため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(207件)・
  `python3 prototype/test_cloud_function_webhook.py`(355件)・
  `python3 schema/validate_test_cases.py`(32件)をいずれも実行し、変更なしでパスする
  ことを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-17 12:00 UTC(フェーズ242: フェーズ241のREADME記述に、同フェーズ内で
  既に完了していたforklift-pasha決定docの誤記訂正が反映されていなかった記述不整合を発見し
  修正。次回候補リストから完了済み項目を削除、フェーズ241の最終更新行の記載漏れも補った。
  コード変更なし)
- フェーズ243(2026-10-17 15:00 UTC定例更新): runtime-dependency-switching-design.md
  (フェーズ238)の次回候補「`KURA_PASHA_FIRESTORE_ENABLED`の命名規則を他venture
  (aircon-pasha・course-set-pasha・forklift-pasha・line-reservation-ai)に横展開」
  に着手するため4venture側の`runtime-dependency-switching-design.md`を確認したところ、
  4venture全てが本venture同時期(2026-10-16)に同種設計を既に完了しており、フラグ名
  (`AIRCON_PASHA_FIRESTORE_ENABLED`等)・値`"1"`判定とも本ventureと一致する命名規則で
  揃っていることが判明した。したがって横展開作業は不要と判断し、runtime-dependency-
  switching-design.mdに5節を追加してフェーズ238の次回候補を解消した(コード変更なし、
  文書修正のみ)。回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(207件)・`python3 prototype/test_cloud_function_webhook.py`
  (355件)・`python3 schema/validate_test_cases.py`(32件)をいずれも実行し、変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-17 15:00 UTC(フェーズ243: Firestore接続フラグの命名規則が全5venture
  間で既に一致していることを確認し、フェーズ238の次回候補(横展開)を解消)
- フェーズ244(2026-10-17 20:01 UTC定例更新、README記載漏れを本フェーズ〈245〉で補完):
  1節執筆時点(フェーズ216前後)のグループ分けを棚卸しし、`deletion_candidate_at`・
  `deletion_confirmation_sent_at`・`deletion_confirmation_unreachable_at`・
  `deletion_confirmation_unreachable_reason`の4フィールド・計8メソッドの実Firestore
  接続アダプタ設計が、stripe-cancellation-deletion-candidate-trigger-design.md
  (フェーズ232)・deletion-candidate-final-confirmation-design.md(フェーズ233)で
  導入されたフィールドにもかかわらずどの設計docにも反映されていなかった記載漏れを
  発見し、workshop-store-firestore-adapter-design.md 29節で設計した(他グループと同じ
  `set(merge=True)`・23節のfail-open方針を踏襲)。これにより`WorkshopStoreProtocol`
  (30件超のメソッド)の実Firestore接続アダプタ設計が全グループ完了したため、同
  ドキュメント30節でfirestore-provider-adapter-design.md・linking-code-store-
  firestore-adapter-design.md・invite-code-store-firestore-adapter-design.mdに残っていた
  「`WorkshopStoreProtocol`は未着手」という記載漏れを是正した。コード変更なし、文書
  新設・修正のみのため回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(207件)・`python3 prototype/test_cloud_function_webhook.py`
  (355件)・`python3 schema/validate_test_cases.py`(32件)をいずれも実行し、変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)結合実装フェーズ
  準備作業(Firestoreセキュリティルール草案の他venture横展開、またはテストダブル
  切り替え方式の設計)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-17 20:01 UTC(フェーズ244: `WorkshopStoreProtocol`の
  deletion_candidate・deletion_confirmation系グループ〈4フィールド・8メソッド〉の実
  Firestore接続アダプタ設計漏れを発見・解消し、同Protocol全グループを完了。他3ドキュメント
  の「未着手」記載も是正。コード変更なし、207件・355件・schema検証32件パス)
- フェーズ245(2026-10-18 05:00 UTC定例更新): フェーズ244のREADME記載漏れ
  (workshop-store-firestore-adapter-design.md 29・30節で完了済みだった作業のフェーズ
  ログがREADMEに追記されていなかった)を発見・補完(上記フェーズ244エントリとして追記)。
  あわせてフェーズ244「次回候補(1)」のFirestoreセキュリティルール草案の他venture横展開
  について、course-set-pashaフェーズ309(2026-10-18 05:00 UTC)でcourse-set-pasha分
  (course-set-pasha/firestore-security-rules-draft.md新規作成)が完了したことを
  workshop-store-firestore-adapter-design.md 31節に追記した(残るforklift-pasha・
  line-reservation-aiへの横展開は未着手のまま次回候補に持ち越す)。コード変更なし、
  文書修正のみのため回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(207件)・`python3 prototype/test_cloud_function_webhook.py`
  (355件)・`python3 schema/validate_test_cases.py`(32件)をいずれも実行し、変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)forklift-pasha・
  line-reservation-aiへのFirestoreセキュリティルール草案の横展開(残り2件)、(3)他venture
  ・アイデア領域の前進。
- 最終更新: 2026-10-18 05:00 UTC(フェーズ245: フェーズ244のREADMEフェーズログ記載漏れを
  補完。course-set-pashaフェーズ309によるFirestoreセキュリティルール草案横展開1件目の完了を
  31節に反映。コード変更なし、207件・355件・schema検証32件パス)
- フェーズ246(2026-10-18 09:00 UTC定例更新): フェーズ245「次回候補(2)」で残っていた
  forklift-pasha・line-reservation-aiへのFirestoreセキュリティルール草案横展開について、
  両venture側を確認した結果、forklift-pashaフェーズ172(2026-10-18 06:00 UTC)・
  line-reservation-aiフェーズ続き331(2026-10-18 07:00 UTC、いずれも本venture フェーズ245
  〈05:00 UTC〉より後)で既に完了済み(いずれも本ventureと同型のdeny-all方針、対象コレク
  ション数はforklift-pasha 3件・line-reservation-ai 5件)であることを確認した。
  firestore-security-rules-draft.md「4. 未検証・残課題」に残っていた「他ventureへの横展開は
  未着手」という記載が陳腐化していたため、5venture全てで完了済みである旨に更新した
  (是正内容の詳細は同ドキュメント参照)。コード変更なし、文書修正のみのため回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(207件)・
  `python3 prototype/test_cloud_function_webhook.py`(355件)・
  `python3 schema/validate_test_cases.py`(32件)をいずれも実行し、変更なしでパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項が
  オーナーから承認された場合はその着手を最優先、(2)Firestoreセキュリティルール草案自体は
  5venture全て完了したため、次の結合実装フェーズ準備作業(フェーズ228で挙げたテストダブル
  切り替え方式の設計)に着手する、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-18 09:00 UTC(フェーズ246: forklift-pasha・line-reservation-aiへの
  Firestoreセキュリティルール草案横展開が既に完了していたことを確認し、firestore-security-
  rules-draft.mdの陳腐化した「未着手」記載を是正。5venture全ての横展開が完了。コード変更
  なし、207件・355件・schema検証32件パス)
- フェーズ247(2026-10-18 14:00 UTC定例更新): forklift-pashaフェーズ173の次回候補(3)
  「他venture(kura-pasha・course-set-pasha・aircon-pasha・line-reservation-ai)でも同種の
  『完了宣言後の追加フィールド反映漏れ』棚卸しを行う価値がある」を受け、本venture分として
  着手した(aircon-pashaフェーズ325では同棚卸しが既に完了済み・反映漏れなしを確認済み)。
  `usage_counter_workshop.py`の`WorkshopStoreProtocol`実装を基準に、決済失敗・通知関連の
  フィールド群(`payment_failure_detected_at`〈get/set/clear〉・
  `payment_failure_reminder_sent_at`〈get/set〉・`trial_end_notified_at`〈get/set〉・
  `blocked_but_billing_owner_notified_at`〈get/set〉・`payment_suspension_owner_notified_at`
  〈get/set〉、計5フィールド・計9メソッド)それぞれについて、
  workshop-store-firestore-adapter-design.mdにFirestore接続アダプタの実装が設計済みかを
  `grep`で突き合わせたところ、5フィールド全て(9メソッド全て)について該当する設計(15節・
  17節)が既に同ドキュメントに反映済みであることを確認した。あわせて、本ventureはaircon-
  pashaと異なり`payment_suspended_at`のような別立ての状態フラグを持たず、決済失敗検知時刻
  (`payment_failure_detected_at`)からの経過日数を都度算出して制限モード判定を行う設計方針
  (payment-failure-dunning-design.md 3節・daily-scheduler-design.md)であることを再確認し、
  aircon-pasha版5フィールドのうち`payment_suspended_at`・`payment_failure_detection_
  notified_at`に相当する独立フィールドは本ventureには存在しない(設計上意図的に無い)ことも
  確認した。結果として本venture分の反映漏れは発見されなかった(他venture〈course-set-pasha・
  line-reservation-ai〉分は未着手、次回以降の候補として残る)。コード変更なし、文書修正も
  発生せず、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (207件、変更なし)・`python3 prototype/test_cloud_function_webhook.py`(355件、変更な
  し)・`python3 schema/validate_test_cases.py`(32件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部
  公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)他venture
  (course-set-pasha・line-reservation-ai)分の同種棚卸しの実施、(3)他venture・アイデア
  領域の前進。
- 最終更新: 2026-10-18 14:00 UTC(フェーズ247: forklift-pashaフェーズ173の次回候補(3)を
  受け、本venture分の「完了宣言後の追加フィールド反映漏れ」棚卸しを実施。決済失敗・通知
  関連5フィールド全てについてworkshop-store-firestore-adapter-design.mdへの反映済みを確認
  し、反映漏れなし。コード変更なし、207件・355件・schema検証32件パス)
- フェーズ248(2026-10-18 19:00 UTC定例更新): course-set-pashaフェーズ312の次回候補(3)
  「同種の『設計文書止まり』の実コード化を他venture(kura-pasha・aircon-pasha・
  forklift-pasha・line-reservation-ai)側でも横展開する価値がある」を受け、本venture分として
  着手した。firestore-usage-counter-provider-adapter-design.md 5節(フェーズ226)で
  fail-open方針まで確定済みだった`UsageCounterStoreProtocol`
  (`get`/`set`/`increment_or_reset`)の実Firestore接続アダプタを、`grep -rl "class
  Firestore" */prototype/*.py`で他venture同様に未着手であることを確認した上で実コード化
  した。`prototype/firestore_usage_counter_adapter.py`に`FirestoreUsageCounterProvider`
  クラスを新規作成し、design.md 2節の`get`/`set`(テスト向け状態検証用の非原子的メソッド)
  に加え、design.md 5節が本流用に指定した`increment_or_reset`を実装した。設計文書の
  コード例は`@firestore.transactional`デコレータ(google-cloud-firestore SDK依存)を前提に
  していたが、SDKを直接importしない既存の横展開パターン(course-set-pashaフェーズ312の
  `FirestoreUsageCounter.increment()`)に合わせ、`TransactionConflict`捕捉による有限回
  (5回)リトライループとして実装し、最大試行回数を超えた場合はdesign.md 5節のfail-open
  方針どおり例外を伝播させず1を返すようにした(design.mdのコード例では`except Exception:
  return 1`で接続エラーも一括フォールバックしていた点も踏襲し、リトライループ全体を
  try/exceptで囲んだ)。あわせて`prototype/test_firestore_usage_counter_adapter.py`を
  新規作成し、course-set-pashaフェーズ312と同型の軽量フェイクFirestoreクライアント
  (`_FakeFirestoreClient`等、楽観的並行性制御によるコミット時競合検出を実装)を用いて、
  (1)未知workshopのgetがNone、(2)set→getの往復、(3)同月内のincrement_or_resetの積み上げ、
  (4)月替わりでのリセット、(5)workshopごとにカウントが独立、(6)2つのトランザクションが
  同じcount_before=0を読んでから一方が先にコミットした場合でも内部リトライにより2回分とも
  記録され取り落とされない、(7)コミットが常に競合する(最大試行回数超過)場合はfail-open
  方針どおり1を返す、の7件を検証した。回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(214件、新規7件含めて全件パス)・`python3 prototype/
  test_cloud_function_webhook.py`(355件、変更なし)・`python3 schema/validate_test_
  cases.py`(32件、変更なし)を実行し、いずれもパスすることを確認した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナーから承認された場合
  はその着手を最優先、(2)同様の実コード化を他venture(aircon-pasha・forklift-pasha・
  line-reservation-aiは対象Protocol自体の有無を要確認)側でも横展開する、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-18 19:00 UTC(フェーズ248: course-set-pashaフェーズ312の次回候補(3)を
  受け、UsageCounterStoreProtocolの実Firestore接続アダプタ〈get/set/increment_or_reset〉を
  実コード化。design.md 5節のfail-open方針に従いTransactionConflict有限リトライ+
  フォールバックとして実装。コード変更あり〈新規2ファイル〉、テスト214件〈新規7件〉・
  355件・schema検証32件パス)
- フェーズ249(2026-10-18 23:00 UTC定例更新): forklift-pashaフェーズ174「次回候補(3)」
  (他venture〈kura-pasha・course-set-pasha・aircon-pasha〉へのFirestoreエミュレータ検証の
  横展開)を受け、本venture分として着手した。firestore-security-rules-draft.md 4節が
  「未検証・残課題」としていたFirebase Local Emulator Suiteでの検証を、forklift-pasha
  フェーズ174・line-reservation-aiフェーズ続き332と同じ手法(デモプロジェクトID
  `demo-kura-pasha`指定、実GCPプロジェクト・課金設定・Firebaseログインいずれも不要)で
  実施した。本venture配下に`firebase.json`・`firestore.rules`(firestore-security-rules-
  draft.md 2節のルール草案をそのまま配置)・`emulator-test/run_rules_check.sh`を新設し、
  `npx firebase-tools@13 emulators:exec --project demo-kura-pasha --only firestore`経由で、
  対象6コレクション(`craftsman_workshop`・`stripe_customer_index`・`user_profile`・
  `pending_workshop_invites`・`pending_links`・`usage_counter`)への未認証直接書き込み
  6件・`craftsman_workshop`への読み取り1件・想定外トップレベルコレクションへの書き込み
  1件(`{document=**}` catch-allの検証)、計8件が全て`403 PERMISSION_DENIED`になることを
  確認した(firestore-security-rules-emulator-verification.md新規作成)。firestore-
  security-rules-draft.md 4節の該当記載も解消済みに更新した。本検証は支払い・アカウント
  作成を伴わないためオーナー承認を待たずに実施した。コード変更なし(prototype配下は無変更)、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(214件、変更
  なし)・`python3 prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を実行しいずれもパスすることを確認した
  (回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回
  発生していないためpending-approval.mdへの追記なし。次回候補: (1)承認待ち事項がオーナー
  から承認された場合はその着手を最優先、(2)forklift-pashaフェーズ174の次回候補(3)の残り
  (course-set-pasha・aircon-pashaへの同種のFirestoreエミュレータ検証の横展開)、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-18 23:00 UTC(フェーズ249: forklift-pashaフェーズ174の次回候補(3)を
  受け、Firestoreセキュリティルールのエミュレータ検証〈デモプロジェクトID〉を実施。
  firestore-security-rules-emulator-verification.md新規作成、検証8件PASS。コード変更
  なし、214件・355件・schema検証32件パス)
- フェーズ250(2026-10-20 00:00 UTC定例更新): フェーズ248(`UsageCounterStoreProtocol`の
  実Firestore接続アダプタの実コード化)の次回候補(2)「同様の実コード化を他venture…側でも
  横展開する」を本venture自身の残り2Protocol分に適用した。linking-code-store-firestore-
  adapter-design.md(フェーズ213、`pending_links`)・invite-code-store-firestore-adapter-
  design.md(フェーズ214、`pending_workshop_invites`)はいずれも設計のみで実コードが
  存在せず、両ドキュメントには「本設計のコードは承認後の結合実装フェーズまでコミットしない」
  という記載が残っていたが、フェーズ248で`UsageCounterStoreProtocol`実装時に実際に採用した
  判断(実SDK・実GCPアカウントへ接続しない純粋なPythonコードはアカウント作成・支払いを
  伴わないため承認不要)と矛盾する陳腐化した記載であることに気づき、両ドキュメントの
  「残課題」節に整理を追記した上で`prototype/firestore_linking_code_adapter.py`に
  `FirestorePendingLinkStore`・`FirestoreWorkshopInviteStore`の2クラスを実コード化した。
  `prototype/test_firestore_linking_code_adapter.py`を新規作成し、各クラスのsave/get/
  delete/itemsの往復・フィールド欠損時のNoneフォールバック・`items()`での不整合
  ドキュメントのスキップに加え、同名の`LinkingCodeStoreProtocol`を実装する2クラスが
  同じcodeを使っても名前空間分離(`pending_links`対`pending_workshop_invites`)により
  互いに影響しないことを検証するテストを含め計11件を追加した。回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(226件、新規11件含めて全件パス)・
  `python3 prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を実行し、いずれもパスすることを確認した
  (回帰なし)。これにより本venture4Protocol(`WorkshopStoreProtocol`・
  `UsageCounterStoreProtocol`・`LinkingCodeStoreProtocol`×2コレクション)のうち、実
  コード化が済んだのは`UsageCounterStoreProtocol`・`LinkingCodeStoreProtocol`(両コレクション)
  の3件となり、残るは最もメソッド数の多い`WorkshopStoreProtocol`(30件超)のみとなった。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし(既存3件の承認待ち事項に変更なし)。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)残る
  `WorkshopStoreProtocol`の実コード化(メソッド数が多いため複数フェーズに分割する必要が
  ある可能性が高い)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-20 00:00 UTC(フェーズ250: linking-code-store-firestore-adapter-
  design.md・invite-code-store-firestore-adapter-design.mdの陳腐化した「コミットしない」
  記載を是正し、`FirestorePendingLinkStore`・`FirestoreWorkshopInviteStore`を実コード化。
  コード変更あり〈新規2ファイル〉、テスト226件〈新規11件〉・355件・schema検証32件パス)
- フェーズ251(2026-10-20 10:00 UTC定例更新): 棚卸しの結果、workshop-store-firestore-
  adapter-design.mdの残課題リスト(31節)が挙げていた「他venture(forklift-pasha・
  line-reservation-ai)へのFirestoreセキュリティルール草案横展開」・「テストダブル切り替え
  方式の設計」はいずれも既に別フェーズ(course-set-pashaフェーズ309以降の横展開・
  runtime-dependency-switching-design.mdフェーズ238/243)で完了済みの陳腐化した記載
  だったことを確認した。そこで残る実作業である`WorkshopStoreProtocol`(design.md 2節
  基盤グループ、`set_members`/`get_contractor_user_id`/`set_contractor_user_id`/
  `get_member_user_ids`/`add_member_user_id`/`get_member_display_name`/`get_plan_id`/
  `set_plan`/`get_workshop_name`/`set_workshop_name`/`get_first_generation_notice_sent`/
  `set_first_generation_notice_sent`/`all_workshop_ids`の13メソッド)の実Firestore接続
  アダプタを`prototype/firestore_workshop_adapter.py`として新規に実コード化した
  (`FirestoreUsageCounterProvider`・`FirestorePendingLinkStore`等と同じ、実SDKを
  importしない最小インターフェース方式)。実コード化の過程で、design.md 2節の
  `get_member_user_ids`・`get_member_display_name`・`get_workshop_name`・
  `get_first_generation_notice_sent`の4getterが、23節で確定した接続エラー時の安全側
  フォールバック(`try/except`)の反映対象列挙から漏れていた記述漏れを発見し、design.md
  2節・23節に是正を追記した上で実コードに正しく反映した(`get_contractor_user_id`・
  `get_plan_id`は23.3節のfail-closed方針通り例外を伝播させるまま変更なし)。
  `prototype/test_firestore_workshop_adapter.py`を新規作成し、基盤グループの往復・
  `add_member_user_id`の冪等性(ArrayUnion相当の重複排除)・未作成workshop_idに対する
  fail-closed動作・`merge=True`による複数フィールドの非破壊共存を検証するテスト14件を
  追加した。回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (240件、新規14件含めて全件パス)・`python3 prototype/test_cloud_function_webhook.py`
  (355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を実行し、
  いずれもパスすることを確認した(回帰なし)。これにより`WorkshopStoreProtocol`
  (30件超)のうち実コード化が完了したのは基盤グループ(13メソッド)のみで、残り7グループ
  (メンバー削減系・契約者引き継ぎ系・trial系・stripe_customer_id順引き逆引き系・
  subscription_status+event_time系・payment_failure系・owner_notified_at系・
  deletion系)は次回候補として残る。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし(既存の
  承認待ち事項に変更なし)。次回候補: (1)承認待ち事項がオーナーから承認された場合は
  その着手を最優先、(2)`WorkshopStoreProtocol`の残り7グループの実コード化(design.md
  の設計順〈5・7・9・11・13・15・17・29節〉に沿って段階的に進める)、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-20 10:00 UTC(フェーズ251: `WorkshopStoreProtocol`基盤グループ
  〈13メソッド〉を`prototype/firestore_workshop_adapter.py`に実コード化。design.md
  2節・23節の記述漏れ〈4getterの接続エラー時フォールバック未反映〉も是正。コード変更
  あり〈新規2ファイル〉、テスト240件〈新規14件〉・355件・schema検証32件パス)
- フェーズ252(2026-10-20 19:00 UTC定例更新): フェーズ251の次回候補(2)を受け、
  design.mdの設計順で基盤グループの次にあたる5節(メンバー削減系グループ、
  `set_pending_reduction_effective_at`/`get_pending_reduction_effective_at`/
  `set_specified_retention_member_name`/`get_specified_retention_member_name`/
  `apply_member_reduction`の5メソッド)の実Firestore接続アダプタを
  `prototype/firestore_workshop_adapter.py`に追加実コード化した。実コード化の過程で、
  design.md 5節のコード例が`apply_member_reduction`時に`pending_member_reduction_
  effective_at`のみをクリアし`specified_retention_member_name`をクリアしない旧版の
  まま残っていたこと(フェーズ223〈19節〉で両方クリアする仕様に確定済みだが、5節の
  コード例自体は未更新だった記述漏れ)を発見し、design.md 5節のコード例・コメントを
  現行仕様〈両フィールドともNoneを書き込む〉に是正した上で、実コードは現行仕様
  (InMemoryWorkshopStore.apply_member_reduction、usage_counter_workshop.py
  821〜824行目)に合わせて実装した。`prototype/test_firestore_workshop_adapter.py`に
  テスト5件(pending_reduction_effective_atの往復・デフォルトNone、specified_retention_
  member_nameの往復・デフォルトNone、apply_member_reductionによるmember_user_ids
  置き換え、両フィールドのクリア、plan_id等無関係フィールドの非破壊確認)を追加した。
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(245件、
  新規5件含めて全件パス)・`python3 prototype/test_cloud_function_webhook.py`
  (355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を実行し、
  いずれもパスすることを確認した(回帰なし)。これにより`WorkshopStoreProtocol`
  (30件超)のうち実コード化が完了したのは基盤グループ(13メソッド)・メンバー削減系
  グループ(5メソッド)の計18メソッドとなり、残り6グループ(契約者引き継ぎ系・trial系・
  stripe_customer_id順引き逆引き系・subscription_status+event_time系・payment_failure系・
  owner_notified_at系2種・deletion系)は次回候補として残る。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし(既存の承認待ち事項に変更なし)。次回候補: (1)承認待ち事項がオーナーから
  承認された場合はその着手を最優先、(2)`WorkshopStoreProtocol`の残り6グループの実
  コード化(design.mdの設計順〈7・9・11・13・15・17・29節〉に沿って段階的に進める、
  次は7節の契約者引き継ぎ系グループ)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-20 19:00 UTC(フェーズ252: `WorkshopStoreProtocol`メンバー削減系
  グループ〈5メソッド〉を実コード化。design.md 5節のコード例に残っていた
  `specified_retention_member_name`クリア漏れ〈フェーズ223の仕様確定が未反映だった
  記述漏れ〉も是正。コード変更あり、テスト245件〈新規5件〉・355件・schema検証32件パス)
- フェーズ253(2026-10-20 21:00 UTC定例更新): フェーズ252の次回候補(2)「`WorkshopStoreProtocol`
  の残り6グループの実コード化、次は7節の契約者引き継ぎ系グループ」に着手した。
  workshop-store-firestore-adapter-design.md 7節の設計をそのまま
  `prototype/firestore_workshop_adapter.py`に実コード化し、`get_pending_contractor_transfer`・
  `set_pending_contractor_transfer`・`clear_pending_contractor_transfer`の3メソッドを
  `FirestoreWorkshopStore`に追加した。`pending_contractor_transfer`は本venture初の
  「1フィールドに複数の値(candidate_user_id・candidate_member_name・requested_at・
  expires_at)をまとめて保存するmap型フィールド」であり、`usage_counter_workshop.py`の
  `PendingContractorTransfer`dataclassをそのままimportして読み書きの往復に使う設計を踏襲した。
  クリアは5節の`apply_member_reduction`と同じNone書き込み方式を採用した。
  `prototype/test_firestore_workshop_adapter.py`に5件のテスト(デフォルトNone、往復、
  クリア後None、set/clear双方でplan_id等の無関係フィールドが消えないことの確認)を追加した。
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(250件、新規5件
  含めて全件パス)・`python3 prototype/test_cloud_function_webhook.py`(355件、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を実行し、いずれもパスすることを
  確認した(回帰なし)。これにより`WorkshopStoreProtocol`(30件超)のうち実コード化が完了した
  のは基盤グループ(13メソッド)・メンバー削減系グループ(5メソッド)・契約者引き継ぎ系グループ
  (3メソッド)の計21メソッドとなり、残り5グループ(trial系・stripe_customer_id順引き逆引き系・
  subscription_status+event_time系・payment_failure系・owner_notified_at系2種・deletion系)は
  次回候補として残る。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし(既存の承認待ち事項に変更なし)。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)
  `WorkshopStoreProtocol`の残り5グループの実コード化(design.mdの設計順〈9・11・13・15・17・
  29節〉に沿って段階的に進める、次は9節のtrial系グループ)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-20 21:00 UTC(フェーズ253: `WorkshopStoreProtocol`契約者引き継ぎ系
  グループ〈3メソッド〉を実コード化。`prototype/firestore_workshop_adapter.py`に
  `get_pending_contractor_transfer`・`set_pending_contractor_transfer`・
  `clear_pending_contractor_transfer`を追加。コード変更あり、テスト250件〈新規5件〉・
  355件・schema検証32件パス)
- フェーズ254(2026-10-21 03:00 UTC定例更新): フェーズ253の次回候補(2)「次は9節の
  trial系グループ」に着手した。workshop-store-firestore-adapter-design.md 9節の設計を
  そのまま`prototype/firestore_workshop_adapter.py`に実コード化し、`get_trial_start_at`・
  `set_trial_start_at`・`get_trial_generation_used`・`set_trial_generation_used`の
  4メソッドを`FirestoreWorkshopStore`に追加した。対象の2フィールド
  (`trial_start_at`・`trial_generation_used`)はいずれも基盤グループ(2節)と同じ
  `craftsman_workshop/{workshop_id}`ドキューメント内のトップレベルスカラー値であり、
  map型フィールド(7節)やArrayUnion(2節)のような特殊操作を必要としないため、
  実装は基盤グループの既存パターン(23節の統一方針に沿い、`get_trial_start_at`は
  接続エラーをNone、`get_trial_generation_used`はFalseへ安全側合流)をそのまま
  踏襲した。`prototype/test_firestore_workshop_adapter.py`に7件のテスト
  (両フィールドのデフォルト値・往復、`set_trial_generation_used`の明示的引数指定、
  plan_id等の無関係フィールドが消えないこと、2フィールドが互いに独立して更新できること)
  を追加した。回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (257件、新規7件含めて全件パス)・`python3 prototype/test_cloud_function_webhook.py`
  (355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を実行し、
  いずれもパスすることを確認した(回帰なし)。これにより`WorkshopStoreProtocol`
  (30件超)のうち実コード化が完了したのは基盤グループ(13メソッド)・メンバー削減系
  グループ(5メソッド)・契約者引き継ぎ系グループ(3メソッド)・trial系グループ
  (4メソッド)の計25メソッドとなり、残り4グループ(stripe_customer_id順引き逆引き系・
  subscription_status+event_time系・payment_failure系・trial_end_notified_at・
  owner_notified_at系2種・deletion系)は次回候補として残る。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし(既存の承認待ち事項に変更なし)。次回候補: (1)承認待ち事項がオーナーから
  承認された場合はその着手を最優先、(2)`WorkshopStoreProtocol`の残り4グループの実
  コード化(design.mdの設計順〈11・13・15・17・29節〉に沿って段階的に進める、次は
  11節のstripe_customer_id順引き逆引き系グループ)、(3)他venture・アイデア領域の前進。
- フェーズ255(2026-10-21 09:00 UTC定例更新): フェーズ254の次回候補(2)「次は11節の
  stripe_customer_id順引き逆引き系グループ」に着手した。workshop-store-firestore-
  adapter-design.md 11節(25節追記を含めて確定済みのコード例)をそのまま
  `prototype/firestore_workshop_adapter.py`に実コード化し、`get_stripe_customer_id`・
  `set_stripe_customer_id`・`get_workshop_id_by_stripe_customer_id`の3メソッドを
  `FirestoreWorkshopStore`に追加した。順引きは基盤グループと同じ
  `craftsman_workshop/{workshop_id}`ドキュメントのトップレベルスカラー値、逆引きは
  専用コレクション`stripe_customer_index/{stripe_customer_id}`への同時書き込みで実現する
  設計(aircon-pasha firestore-provider-adapter-design.md 5節と同型)をそのまま踏襲し、
  `__init__`に`self._client`(WriteBatch発行用)・`self._stripe_index`を追加した。
  `set_stripe_customer_id`は付け替え時(旧`stripe_customer_id`が存在し新値と異なる場合)に
  `WriteBatch`内で旧`stripe_customer_index`ドキュメントも削除する(design.md 21節・25節の
  `InMemoryWorkshopStore`側の挙動と対称)。`prototype/test_firestore_workshop_adapter.py`の
  フェイクFirestoreクライアントを、単一コレクション名の決め打ちから複数コレクション
  (`craftsman_workshop`・`stripe_customer_index`)対応に拡張し、`_FakeBatch`
  (`set`/`delete`/`commit`、aircon-pasha test_firestore_user_profile_adapter.pyの
  `_FakeBatch`に`delete`対応を加えた拡張版)を新規追加した。テスト7件を追加
  (default None・roundtrip・逆引き・逆引き未知値はNone・無関係フィールド非破壊・
  付け替え時の旧インデックス削除・同一値再設定時は旧インデックスを消さないこと)。回帰確認
  として`python3 -m unittest discover -s prototype -p "test_*.py"`(264件、新規7件含めて
  全件パス)・`python3 prototype/test_cloud_function_webhook.py`(355件、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を実行し、いずれもパスすることを
  確認した(回帰なし)。これにより`WorkshopStoreProtocol`(30件超)のうち実コード化が
  完了したのは基盤グループ(13メソッド)・メンバー削減系グループ(5メソッド)・契約者
  引き継ぎ系グループ(3メソッド)・trial系グループ(4メソッド)・stripe_customer_id順引き
  逆引き系グループ(3メソッド)の計28メソッドとなり、残り3グループ
  (subscription_status+各種event_time系・payment_failure系・trial_end_notified_at・
  owner_notified_at系2種・deletion系)は次回候補として残る。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし(既存の承認待ち事項に変更なし)。次回候補: (1)承認待ち事項がオーナーから
  承認された場合はその着手を最優先、(2)`WorkshopStoreProtocol`の残り3グループの実
  コード化(design.mdの設計順〈13・15・17・29節〉に沿って段階的に進める、次は13節の
  subscription_status+各種event_time系グループ)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-21 09:00 UTC(フェーズ255: `WorkshopStoreProtocol`
  stripe_customer_id順引き逆引き系グループ〈3メソッド〉を実コード化。
  `prototype/firestore_workshop_adapter.py`に`get_stripe_customer_id`・
  `set_stripe_customer_id`〈付け替え時の旧逆引きインデックス削除込み〉・
  `get_workshop_id_by_stripe_customer_id`を追加。テスト7件追加、全264件・
  test_cloud_function_webhook.py 355件・schema検証32件パス)
- フェーズ256(2026-10-22 19:00 UTC定例更新): フェーズ255の次回候補(2)「次は13節の
  subscription_status+各種event_time系グループ」に着手した。
  workshop-store-firestore-adapter-design.md 13節の設計(設計自体は確定済みだが実
  コード化は未着手だった節)をそのまま`prototype/firestore_workshop_adapter.py`に
  実コード化し、`get_subscription_status`・`set_subscription_status`・
  `get_subscription_status_event_time`・`set_subscription_status_event_time`・
  `get_checkout_session_completed_event_time`・`set_checkout_session_completed_event_time`・
  `get_subscription_updated_event_time`・`set_subscription_updated_event_time`・
  `get_current_period_end`・`set_current_period_end`の10メソッドを
  `FirestoreWorkshopStore`に追加した。`usage_counter_workshop`から
  `SUBSCRIPTION_STATUSES`・`InvalidSubscriptionStatusError`をimportし、
  `set_subscription_status`は13.3節の方針通りFirestoreへの書き込み前にPython側で
  バリデーションを完結させる。`subscription_status`は未設定時"trialing"にデフォルト
  合流させ、残り4つのevent_time系フィールドは配信順序ガード無効化側のNoneにデフォルト
  合流させる(13.3節・23節の統一方針をそのまま踏襲)。`prototype/
  test_firestore_workshop_adapter.py`に9件のテスト(subscription_statusのデフォルト値・
  往復・不正値拒否時に書き込みが行われないこと、event_time系4フィールドそれぞれの往復・
  デフォルトNone、5フィールドが互いおよびplan_id等の無関係フィールドを消さずに共存できる
  こと)を追加した。回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(273件、新規9件含めて全件パス)・`python3
  prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を実行し、いずれもパスすることを
  確認した(回帰なし)。これにより`WorkshopStoreProtocol`(30件超)のうち実コード化が
  完了したのは基盤グループ(13メソッド)・メンバー削減系グループ(5メソッド)・契約者
  引き継ぎ系グループ(3メソッド)・trial系グループ(4メソッド)・stripe_customer_id
  順引き逆引き系グループ(3メソッド)・subscription_status+各種event_time系グループ
  (10メソッド)の計38メソッドとなり、残り2グループ(payment_failure系・
  trial_end_notified_at・owner_notified_at系2種)は次回候補として残る(deletion系は
  29節で既に実コード化済み)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし(既存の承認待ち事項に
  変更なし)。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)design.md 15節(payment_failure系グループ)の実コード化、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-22 19:00 UTC(フェーズ256: `WorkshopStoreProtocol`
  subscription_status+各種event_time系グループ〈10メソッド〉を実コード化。
  `prototype/firestore_workshop_adapter.py`に`get/set_subscription_status`・
  `get/set_subscription_status_event_time`・`get/set_checkout_session_completed_event_time`・
  `get/set_subscription_updated_event_time`・`get/set_current_period_end`を追加。
  コード変更あり、テスト273件〈新規9件〉・test_cloud_function_webhook.py 355件・
  schema検証32件パス)
- フェーズ257(2026-10-22 23:00 UTC定例更新): design.md 16節1点目の前段として残っていた
  15節(payment_failure系グループ、`get/set_payment_failure_detected_at`・
  `clear_payment_failure_detected_at`・`get/set_payment_failure_reminder_sent_at`の
  計5メソッド)を実コード化した。`clear_payment_failure_detected_at`は15.1節の設計通り、
  `payment_failure_detected_at`・`payment_failure_reminder_sent_at`・
  `payment_suspension_owner_notified_at`(未設計のフィールドだが同clear経路にのみ
  先行して書き込む)の3フィールドを単一の`set(merge=True)`で同時にクリアする。
  テストを6件新規追加し、(1)(2)両フィールドのset→get往復・未知workshopでのNone、
  (3)clearが3フィールド同時にクリアすること、(4)clearが`plan_id`・
  `subscription_status`等の無関係フィールドを消さないこと、(5)workshop_idごとに
  独立していること、を確認した。回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(279件、新規6件含めて全件パス)・`python3
  prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を実行しいずれもパスすることを
  確認した(回帰なし)。これにより`WorkshopStoreProtocol`のうち実コード化が完了したのは
  基盤・メンバー削減系・契約者引き継ぎ系・trial系・stripe_customer_id順引き逆引き系・
  subscription_status+各種event_time系・payment_failure系の計7グループ(43メソッド)
  となり、残りはtrial_end_notified_at・owner_notified_at系2種グループ(design.md 17節で
  設計済み・実コード化は未着手)・deletion系(29節で実コード化済みのため実質完了)のみ。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし(既存の承認待ち事項に変更なし)。次回候補:
  (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)design.md 17節
  (trial_end_notified_at・owner_notified_at系2種グループ)の実コード化、特に15.3節で
  先行実装した`payment_suspension_owner_notified_at`のclear経路との整合性確認、
  (3)他venture・アイデア領域の前進。
- フェーズ258(2026-10-23 01:00 UTC定例更新): フェーズ257の次回候補(2)に対応し、
  design.md 17節(trial_end_notified_at・owner_notified_at系2種グループ、
  `get/set_trial_end_notified_at`・`get/set_blocked_but_billing_owner_notified_at`・
  `get/set_payment_suspension_owner_notified_at`の3フィールド計6メソッド)を
  firestore_workshop_adapter.pyに実コード化した。17.3節の設計通り、
  `trial_end_notified_at`は`set_*`の引数がOptionalでないクリア経路を持たない
  1方向フラグとして実装し、`blocked_but_billing_owner_notified_at`・
  `payment_suspension_owner_notified_at`はいずれも`set_*`に`None`を渡すことで
  クリアを表現する1メソッド方式として実装した(InMemoryWorkshopStoreの対応する
  実装〈usage_counter_workshop.py〉と同じ契約)。あわせて17.3節で課題として残って
  いた「`set_payment_suspension_owner_notified_at`と15節`clear_payment_failure_
  detected_at`の整合性確認」を実コードレベルでも検証し、両者が同一ドキュメントの
  同じフィールドキーへの`set(merge=True)`であり書き込み方式も完全に一致するため、
  どちらの経路から呼ばれても単純な上書き(last-write-wins)になりFirestore側の
  特別な調整が不要であることをテストで確認した。これにより`WorkshopStoreProtocol`の
  全8グループ(基盤・メンバー削減系・契約者引き継ぎ系・trial系・
  stripe_customer_id順引き逆引き系・subscription_status+各種event_time系・
  payment_failure系・trial_end_notified_at/owner_notified_at系2種、deletion系は
  29節で実コード化済み)の実コード化が完了した。テストを6件新規追加し、
  (1)(2)trial_end_notified_atのset→get往復・未知workshopでのNone、
  (3)blocked_but_billing_owner_notified_atのset→get往復・Noneクリア、
  (4)payment_suspension_owner_notified_atのset→get往復・Noneクリア、
  (5)clear_payment_failure_detected_atとset_payment_suspension_owner_notified_atの
  last-write-wins確認、(6)3フィールドいずれの書き込みも`plan_id`等の無関係フィールドを
  消さないこと、を確認した。回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(279→285件、新規6件含めて全件パス)・`python3
  prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を実行しいずれもパスすることを
  確認した(回帰なし)。実際のFirestoreプロジェクト接続・課金設定等は発生しておらず、
  テストは全て軽量フェイク(`_FakeFirestoreClient`)経由であり、承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.md
  への追記なし(既存の承認待ち事項に変更なし)。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)`WorkshopStoreProtocol`の実コード化完了を受け、`UserProfileStoreProtocol`
  (firestore-provider-adapter-design.md)・`UsageCounterStoreProtocol`
  (firestore-usage-counter-provider-adapter-design.md)・`LinkingCodeStoreProtocol`
  (linking-code-store-firestore-adapter-design.md・invite-code-store-firestore-
  adapter-design.md)を含む本venture全4Protocolの実コード化状況の棚卸し
  (design.md 18節1点目で予告していた横断レビュー)、(3)他venture・アイデア領域の
  前進。
- 最終更新: 2026-10-23 01:00 UTC(フェーズ258: design.md 17節
  〈trial_end_notified_at・owner_notified_at系2種グループ〉を実コード化。これにより
  `WorkshopStoreProtocol`全グループの実コード化が完了。コード変更あり、
  テスト285件〈新規6件〉・webhook355件・schema検証32件パス)
- フェーズ259(2026-10-23 02:00 UTC定例更新): フェーズ258の次回候補(2)に対応し、
  本venture全4Protocol(`WorkshopStoreProtocol`・`UsageCounterStoreProtocol`・
  `LinkingCodeStoreProtocol`・`UserProfileStoreProtocol`)の実Firestore接続アダプタの
  実コード化状況を棚卸しした。結果、`UserProfileStoreProtocol`
  (firestore-provider-adapter-design.md)のみが未コード化のまま残っていたことが
  判明した。原因は、同ドキュメント4節の「本設計のコードは承認後の結合実装フェーズまで
  コミットしない」という記述を、他3Protocolの実コード化時に踏襲されていた区別
  (実GCPプロジェクトへの**接続**自体は承認待りだが、`google-cloud-firestore`
  SDKを直接importせず軽量フェイククライアントでテストするコード自体は承認不要)を
  適用せずに字面通り解釈していたため。本フェーズでこの区別を明文化し、
  `prototype/firestore_user_profile_adapter.py`(`FirestoreUserProfileProvider`、
  `get_workshop_id`・`link`・`get_is_following`・`set_is_following`の4メソッド)・
  `prototype/test_firestore_user_profile_adapter.py`(新規10件、set→get往復・
  未知user_idでのデフォルト値・2フィールドの独立性・ユーザー間の独立性・接続エラー時の
  fail-openを検証)を追加し、firestore-provider-adapter-design.md 4節に棚卸しの経緯を
  追記した。これにより本venture全4Protocolの実コード化が完了した。回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(285→295件、新規10件
  含めて全件パス)・`python3 prototype/test_cloud_function_webhook.py`(355件、
  変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を実行し
  いずれもパスすることを確認した(回帰なし)。実際のFirestoreプロジェクト接続・
  GCPアカウント開設等は発生しておらず、テストは全て軽量フェイク経由であり、承認が
  必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし(既存の承認待ち事項に変更なし)。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)本venture4Protocol全ての実コード化完了を受け、結合実装フェーズ準備作業
  (Firestoreセキュリティルール草案の他venture横展開〈残るforklift-pasha・
  line-reservation-aiの2件〉、またはテストダブル切り替え方式の設計、
  firestore-security-rules-draft.mdの本venture分の`user_profile`コレクション分の
  見直し)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-23 02:00 UTC(フェーズ259: `UserProfileStoreProtocol`の
  実Firestore接続アダプタ〈`FirestoreUserProfileProvider`〉を実コード化。これにより
  本venture4Protocol全ての実コード化が完了。コード変更あり、テスト295件〈新規10件〉・
  webhook355件・schema検証32件パス)
- フェーズ260(2026-10-23 06:00 UTC定例更新): フェーズ259の次回候補(2)が「Firestore
  セキュリティルール草案の他venture横展開(残るforklift-pasha・line-reservation-aiの
  2件)」を未完了として挙げていた点を、本venture自身のfirestore-security-rules-draft.md
  4節と照合したところ、実際には既にフェーズ246時点で「course-set-pashaフェーズ309・
  forklift-pashaフェーズ172・line-reservation-aiフェーズ続き331でそれぞれ完了済み
  (2026-10-18 05:00〜07:00 UTC)」と記録済みであり、フェーズ259時点の次回候補(2)の
  当該記載は陳腐化(過去に完了済みの作業を未完了として再掲していた)していたことが
  判明した。forklift-pasha/firestore-security-rules-draft.md冒頭(「course-set-pasha
  は完了済み、本フェーズは残り2件のうち1件目」)・forklift-pasha/firestore-security-
  rules-emulator-verification.md(deny-all検証済み)、line-reservation-ai/firestore-
  security-rules-draft.md冒頭(「course-set-pasha・forklift-pashaは完了済み、本フェーズで
  残り3件のうち最後の1件が完了する」)・line-reservation-ai/firestore-security-rules-
  emulator-verification.md(946件・schema検証28件変更なしでパス確認済み)を直接確認し、
  両venture共に本venture(kura-pasha)と同型のdeny-allルール草案・Firebase Local
  Emulator Suiteでの`PERMISSION_DENIED`検証まで完了済みであることを再確認した。本フェーズ
  でfirestore-security-rules-draft.md4節の記載(こちらは正しい)はそのまま維持し、README.md
  側の次回候補のみを是正する。コード変更なし(確認・ドキュメント訂正のみ)、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(295件、変更なし)・`python3
  prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3 schema/
  validate_test_cases.py`(32件、変更なし)を実行しいずれもパスすることを確認した(回帰
  なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生して
  いないためpending-approval.mdへの追記なし(既存の承認待ち事項に変更なし)。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)本venture
  4Protocol全ての実コード化完了・Firestoreセキュリティルール5venture横展開完了を受けた
  残る結合実装準備作業として、テストダブル切り替え方式(軽量フェイククライアント↔実
  Firestore Admin SDKクライアントの切り替え手順)の設計に着手する、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-23 06:00 UTC(フェーズ260: フェーズ259の次回候補(2)が挙げていた
  「Firestoreセキュリティルール草案の他venture横展開、残るforklift-pasha・
  line-reservation-aiの2件」という記載が、実際には両venture共にフェーズ172・続き331
  (2026-10-18)で完了済みであり陳腐化していたことを、firestore-security-rules-draft.md
  4節および両venture側のドキュメントで確認し是正した。コード変更なし、テスト295件・
  webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ261(2026-10-23 19:00 UTC定例更新): 直前のline-reservation-aiフェーズ続き339
  (実GCPプロジェクト・Firestoreデータベース作成の承認依頼がpending-approval.mdに一度も
  独立記録されていなかった記載漏れを発見)が「他venture(aircon-pasha・course-set-pasha・
  kura-pasha等)についても各venture側で同様の棚卸しが必要」と申し送っていた対応として、
  本venture側を棚卸しした。firestore-provider-adapter-design.md(100〜101行目)・
  firestore-usage-counter-provider-adapter-design.md(109〜110行目)・
  linking-code-store-firestore-adapter-design.md(105〜106行目)・
  invite-code-store-firestore-adapter-design.md(108〜109行目)の4文書全てが「実Firestore
  プロジェクト・GCPアカウントの開設自体はpending-approval.md記載の承認待ち」と記述して
  いたにもかかわらず、pending-approval.md全体を確認した結果、本venture固有の独立した
  エントリは実際には一度も記録されていなかったことを確認した(既存のkura-pasha関連3件は
  顧客ヒアリング〈2026-09-11〉・LINE公式アカウント+Cloud Scheduler〈2026-09-15〉・
  Stripeアカウント〈2026-09-27 08:00〉のみで、いずれもFirestoreデータベース作成を
  対象としていない)。pending-approval.mdに新規エントリ(2026-10-23 19:00 UTC)を記録し、
  上記4文書それぞれに是正済みである旨を追記した。コード変更なし(記載漏れの発見・記録・
  是正のみ)、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (295件、変更なし)・`python3 prototype/test_cloud_function_webhook.py`(355件、
  変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を実行しいずれも
  パスすることを確認した(回帰なし)。承認が必要なアクションは今回新規にpending-approval.md
  へ記録した(上記)。次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を
  最優先、(2)aircon-pasha・course-set-pasha・forklift-pashaについても同種の記載漏れ
  (実GCPプロジェクト・Firestoreデータベース作成の承認依頼の記録有無)がないかの棚卸し、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-23 19:00 UTC(フェーズ261: 実GCPプロジェクト・Firestoreデータベース
  作成の承認依頼が本venture固有のエントリとしてpending-approval.mdに記録されていなかった
  記載漏れを発見し、新規に記録・4設計文書に是正を追記。コード変更なし、テスト295件・
  webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ262(2026-10-24 10:00 UTC定例更新): フェーズ261の次回候補(3)「他venture・
  アイデア領域の前進」に対応した。ideas.md本日分で新規追加したアイデア(Studio株式会社の
  2026年10月不正アクセス事案〈個人情報に加え外部連携APIキー・復号鍵も漏えい対象〉を根拠と
  する「APIキーろうえいパシャっと」)の調査過程で、本venture自身もLINE Messaging API・
  Stripe・LLM API・GCP(Firestore)という複数の外部サービスのAPIキー・シークレットに
  依存していることを確認したため、外部ベンダー側が不正アクセスを受けキーが漏えい対象に
  含まれた場合の緊急ローテーション手順を先行して設計する
  vendor-breach-key-rotation-runbook.mdを新規作成した。本venture固有の依存先キー一覧
  (LINEチャネルアクセストークン/シークレット・Stripeシークレットキー/Webhook署名
  シークレット・LLM APIキー・GCPサービスアカウント鍵)と、検知→一次切断(予防的失効)→
  再配線→不正利用痕跡確認→個人情報保護法対応との並走、という5段階の緊急対応手順ドラフトを
  整理した。実アカウント開設自体は引き続きオーナー承認待ち(pending-approval.md参照)の
  ため、コード変更・実際のキー発行/失効は行っていない。回帰確認として`python3 -m unittest
  discover -s prototype -p "test_*.py"`(295件、変更なし)・`python3
  prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を実行しいずれもパスすることを確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。次回候補: (1)他venture(aircon-pasha・
  course-set-pasha・forklift-pasha・line-reservation-ai・event-komiguai-pasha)への同種
  ランブックの横展開、(2)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-24 10:00 UTC(フェーズ262: Studio社の不正アクセス事案を踏まえ、
  外部ベンダー侵害時の自社APIキー緊急ローテーション手順をvendor-breach-key-rotation-
  runbook.mdとして新規設計。コード変更なし、テスト295件・webhook355件・schema検証32件
  いずれも変更なしでパス)
- フェーズ263(2026-10-25 06:00 UTC定例更新): フェーズ260の次回候補(2)「テストダブル
  切り替え方式の設計」を引き継いだruntime-dependency-switching-design.md 4節の残課題
  「フラグ`KURA_PASHA_FIRESTORE_ENABLED`が`"1"`のまま実クライアント構築
  (`firestore_sdk.Client()`)が例外を投げるケースのハンドリングは未設計」に対応した
  (同ファイル6節として新規追記)。フラグON時の構築失敗をInMemory実装へ自動フォール
  バックすると、永続化されていない状態のまま処理が「成功」したように見え、顧客データ
  消失やwebhookイベント冪等性チェックの前提(stripe-event-idempotency-design.md)との
  不整合を招くリスクがあると判断し、ログ出力の上で例外を再raiseする(自動フォール
  バックしない)方針を採用した。あわせてWebhookエントリポイント(5xx応答→Stripe/LINE側
  の再送に委ねる)・日次スケジューラ(Cloud Loggingへのエラー記録、アラート設計は
  本venture未作成のcloud-monitoring-alert-policy-design.md相当文書〈aircon-pasha・
  course-set-pashaには既存〉への横展開を次回候補として明記)という呼び出し元別の
  例外伝播後の挙動を整理した。他4venture(aircon-pasha・course-set-pasha・
  forklift-pasha・line-reservation-ai)側の同ファイル4節にも同種の残課題が存在する
  ことを確認したが、本フェーズでは横展開は行わず本venture分のみに留めた。コード変更
  なし(設計文書追記のみ)、回帰確認として`python3 -m unittest discover -s prototype
  -p "test_*.py"`(295件、変更なし)・`python3 prototype/test_cloud_function_
  webhook.py`(355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、
  変更なし)を実行しいずれもパスすることを確認した。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)本方針
  (ログ+re-raise、InMemory自動フォールバック禁止)の他4venture側への横展開、
  (3)本venture未作成のcloud-monitoring-alert-policy-design.md相当のアラート設計、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-25 06:00 UTC(フェーズ263: runtime-dependency-switching-design.md
  6節として、フラグON時の実クライアント構築失敗時はInMemoryへ自動フォールバックせず
  ログ出力の上で例外を再raiseする方針を新規設計。他4venture側にも同種の残課題がある
  ことを確認、横展開は次回以降に持ち越し。コード変更なし、テスト295件・webhook355件・
  schema検証32件いずれも変更なしでパス)
- フェーズ264(2026-10-25 12:00 UTC定例更新): フェーズ263次回候補(3)「本venture未作成の
  cloud-monitoring-alert-policy-design.md相当のアラート設計」に着手しようとしたところ、
  同ファイルは実際には2026-10-23 10:00 UTC定例更新時点で既に新規作成済みであり、
  1節(ログベース指標`kura_pasha_chatbot_intent_classification_failure_count`)・
  2節(アラートポリシー、しきい値「直近60分で1件以上」)・3節(スコープ外事項)まで
  内容が確定していることを`cat`コマンドで直接確認した。すなわちフェーズ263次回候補(3)
  自体が「未作成」という陳腐化した前提のまま記載されていた誤りだった(ファイル自体は
  フェーズ263の約2日前から存在)。既存内容を確認した結果、3節で明記済みのスコープ外
  事項(`service_name`/`revision_name`ラベル値は実プロジェクト作成後に確定、意図分類の
  成功率・レイテンシ等の収集はcourse-set-pasha同様スコープ外、実際の指標・ポリシー作成は
  GCPプロジェクト承認後)は現時点でも変更の必要がないことを確認し、追加の設計変更は
  行わなかった。コード変更なし(確認のみ)、回帰確認として`python3 -m unittest discover
  -s prototype -p "test_*.py"`(295件、変更なし)・`python3 prototype/test_cloud_
  function_webhook.py`(355件、変更なし)・`python3 schema/validate_test_cases.py`
  (32件、変更なし)を実行しいずれもパスすることを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)フェーズ263次回候補(2)「ログ+re-raise方針の他4venture側への横展開」(本フェーズ
  では未着手)、(3)他venture側README.mdでも同種の「未作成」陳腐化記載(既に作成済みの
  ファイルを次回候補として再掲している箇所)がないかの棚卸し、(4)他venture・アイデア
  領域の前進。
- 最終更新: 2026-10-25 12:00 UTC(フェーズ264: フェーズ263次回候補(3)「本venture未作成」
  という記載が陳腐化(ファイルは約2日前に作成済み)していたことを発見・是正。3節の
  スコープ外事項に変更不要であることを確認。コード変更なし、テスト295件・webhook355件・
  schema検証32件いずれも変更なしでパス)
- フェーズ265(2026-10-25 23:00 UTC定例更新): フェーズ263次回候補(3)「本venture未作成の
  cloud-monitoring-alert-policy-design.md相当のアラート設計」を再確認した。フェーズ264で
  「ファイルは既に作成済み」と確認済みだったが、本フェーズでファイルの実内容(1節・2節)を
  精査した結果、既存の1節・2節はフェーズ174由来の意図分類失敗(`chatbot_intent_
  classification_failed`)専用のアラートであり、runtime-dependency-switching-design.md
  6節(フェーズ263)がre-raise方針の通知先として参照していたFirestoreランタイム依存構築
  失敗(認証情報未設定・権限不足等)の検知アラートは実際には未定義のままだったことを
  発見した。すなわち「ファイルは作成済み」(フェーズ264の確認)という事実と「6.3節が
  求めるアラートは未定義」という事実は両立しており、フェーズ264は前者のみを確認し
  後者を見落としていた。cloud-monitoring-alert-policy-design.md 4節として、新規ログ
  ベース指標`kura_pasha_firestore_runtime_dependency_construction_failure_count`
  (フィルタ`jsonPayload.event="firestore_runtime_dependency_construction_failed"`,
  `severity="ERROR"`、意図分類失敗〈WARNING〉と重大度・検知対象を区別)・アラート
  ポリシー(直近60分で1件以上、既存の2節と同一のメール通知チャネルを共用)・スコープ外
  事項(ログ出力側へのevent構造化フィールド反映は結合実装フェーズに持ち越し、Webhook
  エントリポイント側への同種可視化は横展開候補として明記)を新規設計した。あわせて
  runtime-dependency-switching-design.md 6.3節・6.4節の「本venture未作成」という
  参照を、新設した4節への参照に更新した。コード変更なし(設計文書の追記・参照更新のみ)、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (295件、変更なし)・`python3 prototype/test_cloud_function_webhook.py`
  (355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を
  実行しいずれもパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)4節のログ出力側(`event`構造化フィールド)への実装反映を結合実装フェーズで
  3節既存項目と合わせて行う、(3)Webhookエントリポイント側への同種可視化(4.3節で
  明記した横展開候補)、(4)フェーズ264次回候補(3)「他venture側README.mdの同種の
  『未作成』陳腐化記載の棚卸し」、(5)他venture・アイデア領域の前進。
- フェーズ266(2026-10-26 10:00 UTC定例更新): フェーズ265の次回候補(3)「Webhook
  エントリポイント側への同種可視化(4.3節で明記した横展開候補)」に対応した。
  runtime-dependency-switching-design.md 3.2節・6.2節を再確認した結果、6.2節で
  示されている`try`/`except`付き疑似コードの関数シグネチャが`get_runtime_
  dependencies()`(3.2節の通りWebhookエントリポイント`cloud_function_webhook.py`
  側の関数)であり、4.1節が「現状メッセージ文字列のみでeventキーを持たない」と
  指摘していたコードは実はWebhook側を指していたことを発見した。また4.1節のログ
  ベース指標フィルタが`resource.labels.service_name`による絞り込みを含まない設計
  のため、日次スケジューラ側にも同じ構造化ログ(同一`event`名)を結合実装フェーズで
  反映すれば、Webhook・日次スケジューラ両方の構築失敗を単一の指標・アラートポリシー
  (4.1節・4.2節)で検知でき、Webhook専用の第2指標を新規作成する必要はないことが
  判明した。cloud-monitoring-alert-policy-design.md 4.4節として新規に整理し、
  4.3節の該当残課題(Webhook側可視化)を解消。残る未確定事項は実デプロイ後の
  `service_name`実値確認(障害調査時の絞り込み用、アラート発火要件ではない)
  のみとして明記した。コード変更なし(設計文書の追記のみ)、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(295件、変更なし)・
  `python3 prototype/test_cloud_function_webhook.py`(355件、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を実行しいずれも
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント
  作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)4節のログ出力側(`event`構造化フィールド)への実装反映を結合実装フェーズで
  3節既存項目と合わせて行う(本フェーズの発見により日次スケジューラ・Webhook
  両方が対象であることが明確化)、(3)フェーズ264次回候補(3)「他venture側
  README.mdの同種の『未作成』陳腐化記載の棚卸し」、(4)他venture・アイデア領域の
  前進。
- 最終更新: 2026-10-26 10:00 UTC(フェーズ266: cloud-monitoring-alert-policy-design.md
  4.4節として、Webhookエントリポイント側への同種可視化を検討し、6.2節の疑似コードが
  実はWebhook側の関数であったこと、4.1節の指標フィルタがservice_nameで絞り込まれて
  いないため両エントリポイントを単一指標で検知できることを明らかにし、Webhook専用の
  第2指標は不要と結論。コード変更なし、テスト295件・webhook355件・schema検証32件
  いずれも変更なしでパス)
- フェーズ267(2026-10-26 12:00 UTC定例更新): course-set-pashaフェーズ334
  (2026-10-26 11:00 UTC)が発見・申し送った、本venture側cloud-monitoring-alert-
  policy-design.md 1節(ログベース指標名の節)の記載誤りを是正した。同節は
  「aircon-pasha・course-set-pasha・line-reservation-aiの既存指標名を確認したところ、
  いずれも`chatbot_intent_classification_failure_count`という同一名を使っており」と
  記述していたが、line-reservation-ai/cloud-monitoring-alert-policy-design.md
  (1節・11節)を実際に確認した結果、同ventureには`chatbot_intent_classification_
  failed`に相当する意図分類の仕組み自体が存在せず(構造化出力のフォーマット崩れ
  リトライ・フォールバックのみでログ出力設計は未着手)、同名指標を使っているという
  記載が事実と異なる誤記であったことを確認した。比較対象をaircon-pasha・
  course-set-pashaの2venture(実際に同一指標名`chatbot_intent_classification_
  failure_count`を使用済み)に訂正し、line-reservation-aiについては誤記の経緯と
  実際の状態への参照を追記した。コード変更なし(設計文書の訂正のみ)、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(295件、変更なし)・
  `python3 prototype/test_cloud_function_webhook.py`(355件、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)フェーズ266次回候補(2)「4節のログ出力側(`event`構造化フィールド)への実装
  反映を結合実装フェーズで行う」(引き続き結合実装フェーズ待ち)、(3)フェーズ264
  次回候補(3)「他venture側README.mdの同種の『未作成』陳腐化記載の棚卸し」、
  (4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-26 12:00 UTC(フェーズ267: cloud-monitoring-alert-policy-design.md
  1節のline-reservation-aiに関する記載誤り〈未実装の指標を実装済みと誤記、
  course-set-pashaフェーズ334で発見〉を是正し、比較対象をaircon-pasha・
  course-set-pashaの2venture〈実際に同一指標名使用済み〉に訂正。コード変更なし、
  テスト295件・webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ268(2026-10-26 20:00 UTC定例更新): フェーズ267次回候補(3)「他venture側
  README.mdの同種の『未作成』陳腐化記載の棚卸し」に対応した。まず全6venture
  (aircon-pasha・course-set-pasha・event-komiguai-pasha・forklift-pasha・kura-pasha・
  line-reservation-ai)のディレクトリを確認し、cloud-monitoring-alert-policy-design.md
  が全venture一致して存在することを確認した(event-komiguai-pashaフェーズ62、
  2026-10-26 19:00 UTCで新規作成済みのため、これで6venture全てが揃った)。続けて
  各venture README.mdを棚卸しした結果、aircon-pashaフェーズ346(18:00 UTC)の次回候補
  (2)「event-komiguai-pasha側のcloud-monitoring-alert-policy-design.md・
  runtime-dependency-switching-design.md相当の設計の新規作成」が、直後の
  event-komiguai-pashaフェーズ62(19:00 UTC、本フェーズの1時間前)で既に対応済みと
  なっており陳腐化していることを発見した。他venture側ファイルへの直接書き込みは
  越権と判断し是正は行わず、aircon-pasha側が次回自身を選択した際に自己修正すべき
  事項として本README側に申し送りのみ記録する。なお本venture自身のcloud-monitoring-
  alert-policy-design.md・runtime-dependency-switching-design.mdについては、
  棚卸しの過程で新たな陳腐化記載は見つからなかった。コード変更なし(棚卸し確認のみ)、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (295件、変更なし)・`python3 prototype/test_cloud_function_webhook.py`
  (355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を
  実行しいずれもパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)フェーズ266次回候補(2)「4節のログ出力側(`event`構造化フィールド)への実装
  反映を結合実装フェーズで行う」(引き続き結合実装フェーズ待ち)、(3)aircon-pasha側
  README.mdフェーズ346次回候補(2)の陳腐化是正(aircon-pasha選択時の自己修正を推奨、
  本venture側からの直接書き込みは行わない)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-10-26 20:00 UTC(フェーズ268: フェーズ267次回候補(3)の棚卸しを実施し、
  全6venture全てにcloud-monitoring-alert-policy-design.mdが揃ったことを確認。
  aircon-pashaフェーズ346の次回候補(2)がevent-komiguai-pashaフェーズ62により既に
  解消済みで陳腐化していることを発見し、aircon-pasha側への申し送りとして記録。
  コード変更なし、テスト295件・webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ269(2026-10-27 09:00 UTC定例更新): launch-readiness-checklist.mdの
  2026-10-20 00:00 UTC記載の次回候補「残る`WorkshopStoreProtocol`の実コード化」が
  陳腐化記載であることを発見した。firestore-provider-adapter-design.md 4節の
  フェーズ244追記により、本venture4Protocol(`WorkshopStoreProtocol`・
  `UsageCounterStoreProtocol`・`LinkingCodeStoreProtocol`・`UserProfileStoreProtocol`)
  全ての実コード化はフェーズ258までに完了済みであることを確認し(`prototype/
  firestore_workshop_adapter.py`等が既に存在)、launch-readiness-checklist.mdに
  棚卸し記録を追記して是正した。コード変更なし(棚卸し確認のみ)、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(295件、変更なし)・
  `python3 prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を再実行しいずれもパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(Stripeアカウント開設・LINE公式アカウント開設+Cloud
  Scheduler作成・顧客ヒアリングの実施)がオーナーから承認された場合はその着手を
  最優先、(2)フェーズ266次回候補(2)「4節のログ出力側(`event`構造化フィールド)への
  実装反映を結合実装フェーズで行う」(引き続き結合実装フェーズ待ち)、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-27 09:00 UTC(フェーズ269: 詳細は上記。
  launch-readiness-checklist.mdの陳腐化記載を是正。コード変更なし、
  テスト295件・webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ270(2026-10-28 00:00 UTC定例更新): aircon-pashaフェーズ350
  (deletion-candidate-final-confirmation-scheduler-design.md 4.4節)からの申し送り
  「他venture4件のCloud Schedulerジョブに`retry_config`設定の価値が当てはまるか」を
  受け、本venture側を横断確認した。本ventureのCloud Schedulerジョブ(`run_daily_
  workshop_checks`)は日次実行のみで、aircon-pashaが`retry_config`に価値ありと判断
  した月次/低頻度バッチに相当するジョブが存在しないため、aircon-pasha自身の判断基準
  (フェーズ349 2.1節)を適用すると対応不要と結論した。daily-scheduler-design.md 8節に
  記録。design変更・コード変更なし、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(295件、変更なし)・`python3 prototype/
  test_cloud_function_webhook.py`(355件、変更なし)・`python3 schema/
  validate_test_cases.py`(32件、変更なし)を実行しいずれも変更なしでパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(Stripeアカウント開設・LINE公式アカウント開設+Cloud
  Scheduler作成・顧客ヒアリングの実施)がオーナーから承認された場合はその着手を
  最優先、(2)フェーズ266次回候補(2)「4節のログ出力側(`event`構造化フィールド)への
  実装反映を結合実装フェーズで行う」(引き続き結合実装フェーズ待ち)、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-28 00:00 UTC(フェーズ270: 詳細は上記。daily-scheduler-design.md
  8節に`retry_config`横断確認結果〈該当ジョブなし、対応不要〉を記録。コード変更なし、
  テスト295件・webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ271(2026-10-28 07:00 UTC定例更新): launch-readiness-checklist.mdの
  「承認待ち事項」節とpending-approval.md本文を突き合わせる棚卸しを実施した。
  pending-approval.mdには本venture宛のエントリが2026-10-23 19:00 UTC(実GCP
  プロジェクト作成・Firestoreデータベース新規作成)を含め4件記録されているのに対し、
  本チェックリスト側には1〜3(Stripeアカウント開設・LINE公式アカウント開設+Cloud
  Scheduler作成・顧客ヒアリングの実施)の3件しか反映されておらず、2026-10-23
  19:00 UTC記載分(他5venture側で発見・是正された「実Firestoreプロジェクト・GCP
  アカウント開設の承認依頼が記録されていない」記載漏れの、本venture自身の対応分)が
  本チェックリストへの反映漏れになっていたことを発見した。pending-approval.md側は
  正しく記録済みであり、実行済みアクションは一切ない。launch-readiness-checklist.md
  に項目4として新規追記し是正した。コード変更なし、回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(295件、変更なし)・`python3
  prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3 schema/
  validate_test_cases.py`(32件、変更なし)を再実行し、いずれもパスすることを確認した
  (回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから
  承認された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合
  実装フェーズ待ち)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-28 07:00 UTC(フェーズ271: 詳細は上記。launch-readiness-
  checklist.mdの承認待ち事項節にFirestore/GCP作成〈2026-10-23 19:00 UTC記載〉の
  反映漏れを発見し是正。コード変更なし、テスト295件・webhook355件・schema検証32件
  いずれも変更なしでパス)
- フェーズ272(2026-10-30 12:00 UTC定例更新): unfollow-billing-faq.md(フェーズ45)
  「今後の課題」節に長期間未対応のまま残っていた「LP掲載用FAQ文面(LINEブロックと
  解約は別手続きである旨)がlanding-page-copy-draft.mdに反映されていない」ギャップに
  対応した。同ファイルのFAQセクションに、unfollow-billing-faq.md 1.の文面をそのまま
  6問目として転記し、両ファイルの「未対応の課題」記載を解消済みへ更新した。文面の
  新規作成・変更は行わず既存文面の転記のみ。コード変更なし、回帰確認として`python3
  -m unittest discover -s prototype -p "test_*.py"`(295件、変更なし)・`python3
  prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3 schema/
  validate_test_cases.py`(32件、変更なし)を再実行し、いずれもパスすることを確認した
  (回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等、本LP
  コピー自体の実際の公開を含む)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから
  承認された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合
  実装フェーズ待ち)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-10-30 12:00 UTC(フェーズ272: 詳細は上記。landing-page-copy-
  draft.md・unfollow-billing-faq.mdの長期未対応ギャップを解消。コード変更なし、
  テスト295件・webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ273(2026-10-31定例更新): aircon-pasha/line-price-revision-2026-check.md
  追記(2026-10-30 UTC定例更新)が「次のステップ候補」として残していたcross-venture
  横展開(course-set-pasha・kura-pasha・line-reservation-aiの各ventureでPush API
  呼び出しの有無を個別確認する)に対応し、本venture(kura-pasha)側line-price-
  revision-2026-check.mdに追記した。prototype/cloud_function_webhook.pyを確認し、
  生成完了報告・トライアル終了通知・上限接近通知等の返信はいずれもReply API
  (`_reply_with_retry()`)のみで送信され、フェーズ64実装コメント(1030行目)にも
  「追加のPush API呼び出し・課金を発生させない方針」と明記されていることを確認した
  (aircon-pasha・line-reservation-aiと同じ訂正が本ventureにも適用できることを
  確認)。加えて、本venture固有の特徴として、subscription_cancellation_notification・
  payment_failure_notification・payment_suspension_owner_notification・
  blocked_but_billing_owner_notification・deletion_candidate_final_confirmation・
  chatbot_intent_routerのエスカレーション通知という6件のPush API経路が存在する
  ことを洗い出した上で、いずれも日次/月次/低頻度バッチまたは例外的エスカレーション
  に限られ、本venture固有の「低頻度受注特性」(daily-scheduler-design.md 1節)を
  踏まえると無料枠(30,000通/月)に対し無視できる規模と判断した。既存の影響評価
  結論(料金プラン設計の前提を見直す必要なし)自体に変更はないが、根拠が強化された。
  design変更・コード変更なし、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(295件、変更なし)・`python3 prototype/
  test_cloud_function_webhook.py`(355件、変更なし)・`python3 schema/
  validate_test_cases.py`(32件、変更なし)を実行しいずれも変更なしでパスすることを
  確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから
  承認された場合はその着手を最優先、(2)course-set-pashaへの同種確認の横展開
  (aircon-pasha側次回候補にも同一内容が残るため、着手前に重複対応を避けること)、
  (3)フェーズ266次回候補(2)「4節のログ出力側(`event`構造化フィールド)への
  実装反映を結合実装フェーズで行う」(引き続き結合実装フェーズ待ち)、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-10-31 UTC(フェーズ273: 詳細は上記。line-price-revision-2026-
  check.mdに「応答メッセージは通数カウント対象外」の確認とPush経路6件の洗い出しを
  追記。コード変更なし、テスト295件・webhook355件・schema検証32件いずれも変更
  なしでパス)
- フェーズ274(2026-11-01 22:00 UTC定例更新): aircon-pasha・course-set-pasha・
  line-reservation-aiはいずれも独立したprompt-caching-design.mdを持つが、本venture
  にはまだ無かった(aircon-pashaフェーズ200がkura-pasha自身の謝罪表現方針について
  指摘したものと同種のcross-venture parityギャップ)ことを発見し、新規作成して
  解消した。llm-api-cost-estimate.md(2026-09-06作成)が既に整理していた
  「キャッシュ適用で約55%削減、ただし本venture固有の低頻度利用特性ゆえに効果が
  限定的な可能性が高い」という結論を前提に、他venture同様`cache_control`の具体的な
  配置方法(systemブロック末尾に1ブレークポイント、依頼メモは対象外)を整理した。
  さらに契約職人数別の月間生成回数合計・平均リクエスト間隔を試算し、1時間TTLが
  有効になる帯(5〜60分間隔)への到達にはaircon-pasha(約8〜96業者)より一桁多い
  約90〜900職人規模が必要になる計算になることを示し、market-research.mdの市場規模
  推測を踏まえるとこの規模への到達可能性は低く、キャッシュ非適用を前提とした既存の
  粗利計算(llm-api-cost-estimate.md結論)を維持するのが妥当と結論した。実装自体は
  キャッシュがミスヒットしても通常料金で処理されるだけで実害が無いことも確認した。
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(295件、変更なし)・`python3 prototype/test_cloud_function_webhook.py`
  (355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を
  実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-
  approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから
  承認された場合はその着手を最優先、(2)course-set-pashaへの同種確認の横展開
  (aircon-pasha側次回候補にも同一内容が残るため、着手前に重複対応を避けること)、
  (3)フェーズ266次回候補(2)「4節のログ出力側(`event`構造化フィールド)への
  実装反映を結合実装フェーズで行う」(引き続き結合実装フェーズ待ち)、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-01 22:00 UTC(フェーズ274: 詳細は上記。prompt-caching-design.md
  を新規作成しcross-venture parityギャップを解消。本venture固有の低頻度利用特性を
  踏まえ1時間TTLでも効果は限定的と結論、既存の粗利計算を維持。コード変更なし、
  テスト295件・webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ275(2026-11-02 08:00 UTC定例更新): フェーズ273・274の次回候補(2)
  「course-set-pashaへの同種確認の横展開」の棚卸しを実施した。course-set-pasha側を
  確認したところ、ventures/course-set-pasha/line-price-revision-2026-check.mdが
  既に新規作成済みであり(冒頭に「kura-pasha/line-price-revision-2026-check.md
  (フェーズ179)・aircon-pasha/line-price-revision-2026-check.md(フェーズ265)が
  次回候補として残していたcourse-set-pashaへの横展開に対応する」旨の記載があり、
  本venture分も含めて両方をそのファイル1つで解消済みと明記されている)、本venture側で
  改めて対応する必要はないことを確認した。よって次回候補(2)は完了として扱い、
  次回候補から除去する。本venture自身のコード・設計文書の変更は発生していない。
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (295件、変更なし)・`python3 prototype/test_cloud_function_webhook.py`
  (355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を
  実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-
  approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから
  承認された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合
  実装フェーズ待ち)、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-02 08:00 UTC(フェーズ275: 詳細は上記。「course-set-pashaへの
  同種確認の横展開」はcourse-set-pasha側で既に解消済みと確認し、次回候補から除去。
  コード変更なし、テスト295件・webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ276(2026-11-03 06:00 UTC定例更新): 7venture中で最も更新が止まっていた
  (最終更新2026-11-02 08:00 UTC)本ventureについて、次回候補(3)「他venture・アイデア
  領域の前進」の一環としてロングリスト(candidate-longlist-draft.md)拡充のための追加
  探索を行った。WebSearchで「鞍 馬具 修理 製作 個人 工房 サドラー 2026」を再検索したが、
  結果はSEO色の強い英語圏の一般記事が中心で、国内の個人〜小規模の鞍職人・馬具師に関する
  具体的な新規候補の発見には至らなかった(前回2026-09-20の追加探索と同様の結果)。
  market-research.mdに追記し、日本語キーワードでの単純な再検索による新規候補発見は限界に
  近づいている可能性が高いこと、次回以降は検索キーワードの変更(地域名指定・乗馬クラブ
  紹介記事経由)か候補拡充自体の優先度引き下げを検討する旨を記録した。
  candidate-longlist-draft.md自体の変更は発生していない(新規候補なしのため)。コード変更
  なし、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (295件、変更なし)・`python3 prototype/test_cloud_function_webhook.py`
  (355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認
  された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(3)ロングリスト拡充の検索キーワード見直し(本フェーズで示した地域名
  指定・乗馬クラブ紹介記事経由等)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-03 06:00 UTC(フェーズ276: 詳細は上記。market-research.mdに
  ロングリスト拡充の追加探索〈新規候補発見なし〉を追記。コード変更なし、テスト295件・
  webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ277(2026-11-03 14:00 UTC定例更新): フェーズ276次回候補(3)「ロングリスト
  拡充の検索キーワード見直し(地域名指定・乗馬クラブ紹介記事経由等)」を実施した。
  WebSearchで「乗馬クラブ 鞍 馬具 修理 職人 紹介 ブログ」「鞍 張り替え 日本 馬具
  リペア 職人 個人工房」の2パターンを試行したが、いずれも日本国内の個人〜小規模の
  鞍・馬具職人を紹介する具体的な情報は得られず、結果はサドル修理サービスを扱う英語圏の
  一般的な転載・まとめサイトが中心で、新規候補の発見には至らなかった。market-research.md
  に追記した。2026-09-20・2026-11-03 06:00 UTC・本フェーズの3回連続で単純なキーワード
  変更による再検索が新規発見ゼロに終わったため、WebSearchの日本語キーワード検索による
  ロングリスト拡充はこの手法では事実上限界に達したと判断し、次回以降は(a)拡充自体を
  一時的に次回候補から外し他の設計課題を優先する、(b)日本馬具協会等の業界団体ページを
  起点とするWebFetchベースの調査に手法を切り替える、のいずれかへの方針転換を申し送る。
  candidate-longlist-draft.md自体の変更は発生していない(新規候補なしのため)。コード変更
  なし、回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`
  (295件、変更なし)・`python3 prototype/test_cloud_function_webhook.py`
  (355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認
  された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(3)ロングリスト拡充手法の方針転換(本フェーズで示した(a)優先度
  引き下げまたは(b)業界団体ページ起点のWebFetch調査への切り替え)、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-03 14:00 UTC(フェーズ277: 詳細は上記。market-research.mdに
  検索キーワード変更での追加探索〈新規候補発見なし、手法の限界を確認〉を追記。
  コード変更なし、テスト295件・webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ278(2026-11-03定例更新): aircon-pashaフェーズ357の次回候補(2)「同種の
  check_no_heading_brackets_anywhere()未実装ギャップがkura-pasha・forklift-pasha・
  course-set-pashaにも残っていないかの横展開確認」のうち、forklift-pashaは別フェーズで
  既に対応済みのため、本venture(kura-pasha)とcourse-set-pashaの2件を確認した。
  本venture: tone-and-manner-guideline.md方針2「残る課題」で「出力1〜3はそもそも見出し
  行を持たない設計」と明記済みであり、`cloud_function_webhook.format_generated_reply()`が
  `order_summary.body`・`delivery_notice.body`・`care_notice`を連結する際に付与する
  「【受注内容整理メモ】」等の見出しは本venture側のラッピング処理であって、LLM構造化出力
  (_collect_all_body_texts対象)自体には含まれないことを確認した(aircon-pashaの
  「【ご確認のお願い】」がcompletion_report等のフィールド外でハードコードされているのと
  同じ構造)。したがって未実装ギャップであると判断し、
  prototype/post_generation_checks.pyにHEADING_BRACKET_PATTERN・
  check_no_heading_brackets_anywhere()を新規実装してrun_all_checks()に追加した。
  prototype/test_post_generation_checks.pyにNoHeadingBracketsAnywhereTestを新規追加
  (受注内容整理メモ・お手入れ案内・申し込み案内それぞれへの【】混入検出、【】なしでの
  パス・フィールド欠落時のスキップの計5ケース)。
  course-set-pasha: 横展開の可否を判断するため、本venture同様に_collect_all_body_texts
  相当のチェックを実装しようとしたところ、schema/validate_test_cases.pyの既存フィクスチャ
  `CO5_chitchat_with_course_content`のsns_post.bodyが「【課題入れ替えのお知らせ】」という
  見出しを本文自体に含んでいることが判明した(実装後の全テスト実行で検出)。
  course-set-pasha/tone-and-manner-guideline.mdの「用途別文言一覧」で出力1(SNS投稿文)の
  見出し欄が「(本文そのもの)」と記載されているのは、本venture・aircon-pashaのように
  「出力に見出しが一切無い」ことを意味するのではなく、SNS投稿文という媒体の性質上、
  本文の一部として【】見出しを含めること自体が許容される意図的な設計差分であると結論した
  (実際のSNS告知文でよく使われる強調見出しの表現であり、aircon-pasha等の業務連絡文書とは
  前提が異なる)。したがってcourse-set-pashaについては「cross-venture parityギャップ」
  ではなく「意図的な設計差分」と判断し、実装した変更は`git checkout`で元に戻し、
  本venture(kura-pasha)のみの解消に限定した。コード変更は本venture側の新規関数・
  テスト追加のみで既存関数の変更なし、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(既存295件+新規5件=300件、全件パス)・`python3
  prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を実行しいずれもパスすることを確認した
  (回帰なし)。course-set-pasha側はコード変更なし(実装後に取消)のため同venture側の
  テストは変更前と同じ863件・schema検証21件がそのままパスすることのみ確認した。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認
  された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(3)ロングリスト拡充手法の方針転換(フェーズ277で示した(a)優先度
  引き下げまたは(b)業界団体ページ起点のWebFetch調査への切り替え)、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-03定例更新(フェーズ278: 詳細は上記。check_no_heading_brackets_
  anywhere()を新規実装しcross-venture parityギャップを解消。course-set-pashaは意図的な
  設計差分と判断し変更なし。テスト5件追加〈300件〉・webhook355件・schema検証32件
  いずれもパス)
- フェーズ279(2026-11-04 00:00 UTC定例更新): 7venture中で最も更新が止まっていた
  (最終更新2026-11-03 14:00 UTC)本ventureについて、フェーズ277次回候補(3)で示した
  ロングリスト拡充手法の方針転換の選択肢(b)「日本馬具協会等の業界団体ページを起点とする
  WebFetchベースの調査」が実際に試行可能か確認した。「日本馬具協会」「馬具師協会」
  「馬具 協同組合」「馬具 工業会」等でWebSearchを行ったが、馬具職人を会員とする業界団体の
  公式サイト自体を発見できず、(b)は起点ページが存在せず試行段階に至らないことが判明した。
  この過程で新規店舗「中江物産」(神戸市、1959年創業)を発見したが、公開情報からは馬具
  販売が事業の中心で自社修理の記載が確認できず、除外条件(販売・仲介のみの小売・卸業者)
  に該当する可能性が高く、かつ規模感も対象顧客像と距離があるため、正式候補化せず保留と
  判断しcandidate-longlist-draft.mdに記録した。market-research.mdに調査結果を追記し、
  (a)キーワード変更での再検索(3回連続で新規発見ゼロ)・(b)業界団体起点のWebFetch調査
  (起点ページ不在)の両方が手詰まりであることを確認した上で、今後はロングリスト拡充自体を
  既存候補(5件+保留2件)を前提として打ち切り、他の設計課題に重心を移す方針を申し送った。
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(300件、変更なし)・`python3 prototype/test_cloud_function_webhook.py`
  (355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認
  された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(3)ロングリスト拡充(新規候補発掘)は手法的に手詰まりのため今後は
  次回候補から除外し、既存候補(5件+保留2件)を前提としたinterview-candidate-selection
  -criteria.mdの選定プロセス確定等、オーナー承認待ちの実連絡そのものを除く範囲での前進を
  検討する、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-04 00:00 UTC(フェーズ279: 詳細は上記。ロングリスト拡充の方針転換
  選択肢(b)を検証し起点ページ不在と判明、新規発見の中江物産は保留。(a)(b)両方手詰まりを
  確認し今後は拡充自体を次回候補から除外する方針に転換。コード変更なし、テスト300件・
  webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ280(2026-11-04定例更新): フェーズ279次回候補(3)「既存候補(5件+保留2件)を
  前提としたinterview-candidate-selection-criteria.mdの選定プロセス確定」に対応した。
  同ドキュメントの「未検討事項」節(フェーズ150時点)では「現実的な母数(5〜6件程度)を
  前提に選定プロセスを進める」方針が既に確定済みと記載されていたにもかかわらず、本体の
  「選定プロセス(案)」ステップ2は「候補全体を8〜10件程度まで拡充する」という旧方針の
  まま取り残されていたcross-document parityの不整合を発見し、ステップ2を取り消し線で
  無効化してフェーズ279で確定したロングリスト拡充打ち切りの方針を反映した訂正注記に
  置き換えた。選定基準・情報源一覧・ステップ1/3/4自体の内容変更はない。コード変更なし、
  回帰確認として`python3 -m unittest discover -s prototype -p "test_*.py"`(300件、
  変更なし)・`python3 prototype/test_cloud_function_webhook.py`(355件、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認
  された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(3)候補継続2件(馬具職人工房・Apion-leather craft lab)の連絡チャネル
  確認を屋号・氏名の表記ゆれを変えて再検索する、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-04定例更新(フェーズ280: 詳細は上記。interview-candidate-selection-
  criteria.mdの選定プロセス(案)ステップ2を、フェーズ150時点で確定済みの5〜6件方針と
  整合するよう訂正。コード変更なし、テスト300件・webhook355件・schema検証32件いずれも
  変更なしでパス)
- フェーズ281(2026-11-05 04:00 UTC定例更新): フェーズ280次回候補(3)「候補継続2件
  (馬具職人工房・Apion-leather craft lab)の連絡チャネル確認を屋号・氏名の表記ゆれを
  変えて再検索する」に対応した。Apion-leather craft labは運営者個人名「靴職人HIRO」を
  絡めた検索語、馬具職人工房はCreemaページを絞り込む検索語で再検索したが、いずれも
  第九弾(フェーズ208)で確認済みの内容(Apionは修理価格表URLのみ、馬具職人工房は
  高松市の別事業者goto-tomorrowの存在)以上の新規情報は得られず、具体的な連絡先
  (メールアドレス・問い合わせフォームURL等)の特定には至らなかった(candidate-longlist
  -draft.md「第十弾」に詳細記録)。表記ゆれを変えた再検索という手法自体が2回連続
  (第九弾・第十弾)で手詰まりに終わったことを踏まえ、ロングリスト拡充(フェーズ279で
  打ち切り済み)と同様に、本手法によるさらなる再検索は次回候補から除外する方針とした。
  実際の問い合わせ・連絡は行っていない。コード変更なし、回帰確認として`python3 -m
  unittest discover -s prototype -p "test_*.py"`(300件、変更なし)・`python3
  prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を実行しいずれも変更なしでパスする
  ことを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認
  された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(3)候補継続2件への表記ゆれ再検索は手詰まりのため除外し、オーナー
  承認待ちの実連絡そのものを除く範囲(他の設計文書のcross-document parity確認等)での
  前進を検討する、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-05 04:00 UTC(フェーズ281: 詳細は上記。候補継続2件の連絡チャネル
  表記ゆれ再検索を実施したが新規情報なし、本手法は次回候補から除外する方針に転換。
  コード変更なし、テスト300件・webhook355件・schema検証32件いずれも変更なしでパス)
- フェーズ282(2026-11-05 21:00 UTC定例更新): フェーズ281次回候補(3)「オーナー承認待ちの
  実連絡そのものを除く範囲(他の設計文書のcross-document parity確認等)での前進」に対応
  した。subscription-updated-event-order-guard-design.md(フェーズ198)「次回候補」が
  申し送っていた「他venture(aircon-pasha・course-set-pasha・line-reservation-ai)の
  `customer.subscription.updated`ハンドラに同種のガード欠落がないかの横断確認」を実施
  した結果、course-set-pasha(`_is_stale_subscription_updated_event`実装済み)・
  aircon-pasha(`stripe_dispatch.py`フェーズ286で横展開済み)・line-reservation-ai
  (`handle_subscription_updated()`にevent_time比較実装済み)はいずれも既に是正済み
  であることを確認した一方、forklift-pashaの`handle_customer_subscription_updated()`
  (フェーズ128、plan_id同期専用)には同種のevent_timeベースの配信順序入れ替わりガードが
  一度も実装されていないことを新たに発見した。本件はkura-pasha自身のコード変更を伴わない
  棚卸し結果であるため、発見した欠落の是正自体はforklift-pasha側
  (subscription-updated-event-order-guard-design.md、同venture側フェーズ212)で行った
  (詳細は同ventureのREADME・design doc参照)。本venture側のコード変更はなし、回帰確認
  として`python3 -m unittest discover -s prototype -p "test_*.py"`(300件、変更なし)・
  `python3 prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を実行しいずれも変更なしでパスする
  ことを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認
  された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(3)event-komiguai-pasha・oshien-pashaの`customer.subscription.updated`
  相当ハンドラに同種のガード欠落がないかの横断確認(forklift-pasha側design doc「4.
  スコープ外」の申し送りを受けて)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-05 21:00 UTC(フェーズ282: 詳細は上記。subscription-updated-event-
  order-guard-design.mdの横断棚卸しを実施し、course-set-pasha・aircon-pasha・
  line-reservation-aiは是正済みを確認、forklift-pashaに同種の欠落を発見し同venture側で
  是正。本venture側のコード変更なし、テスト300件・webhook355件・schema検証32件いずれも
  変更なしでパス)
- フェーズ283(2026-11-06 05:00 UTC定例更新): フェーズ282次回候補(3)「event-komiguai-pasha・
  oshien-pashaの`customer.subscription.updated`相当ハンドラに同種のガード欠落がないかの
  横断確認」に対応した。event-komiguai-pashaは`one-time-checkout-no-account-design.md`の
  設計通り単発決済(`mode=payment`)のみでサブスクリプション概念自体を持たないため対象外
  (ガード欠落自体が発生しない)であることを確認した。oshien-pashaは
  `FanPassStore.update_subscription_status()`自体にevent_timeベースのガードがない一方、
  これを呼び出すStripe Webhookエントリポイント自体がまだ未実装(都度プラン主軸の決済フロー
  設計が先行中)であるため、他5venture(aircon-pasha・course-set-pasha・line-reservation-ai・
  kura-pasha・forklift-pasha)のような「既存ハンドラの欠落是正」は現時点では対象外と判断
  した一方、将来のWebhook実装時に同じ欠落を生まないための先行メモを同venture側フェーズ88
  として記録した(詳細は同ventureのREADME・
  subscription-updated-event-order-guard-preemptive-note.md参照)。これにより
  `customer.subscription.updated`配信順序入れ替わりガードの横断棚卸しは全7venture完了
  した(aircon-pasha・course-set-pasha・line-reservation-ai・kura-pasha自身・
  forklift-pashaは是正済み、event-komiguai-pashaは対象外、oshien-pashaは未実装のため
  先行メモのみ)。本venture側のコード変更なし、回帰確認として`python3 -m unittest
  discover -s prototype -p "test_*.py"`(300件、変更なし)・`python3
  prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を実行しいずれも変更なしでパスする
  ことを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認
  された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(3)`customer.subscription.updated`ガードの横断棚卸しは完了したため、
  他の共通設計パターン(例: 冪等性キー・重複配信耐性)について同様の横断棚卸しが有用か
  検討する、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-06 05:00 UTC(フェーズ283: 詳細は上記。event-komiguai-pasha・
  oshien-pashaへの横断確認を実施し、event-komiguai-pashaは対象外、oshien-pashaは
  Webhook未実装のため先行メモのみ記録〈同venture側フェーズ88〉。これにより全7venture
  の棚卸しが完了。本venture側のコード変更なし、テスト300件・webhook355件・schema検証
  32件いずれも変更なしでパス)
- フェーズ284(2026-11-06定例更新): フェーズ283次回候補(3)「`customer.subscription.
  updated`ガードの横断棚卸しは完了したため、他の共通設計パターン(例: 冪等性キー・
  重複配信耐性)について同様の横断棚卸しが有用か検討する」に対応した。本venture自身の
  `stripe-event-idempotency-design.md`(フェーズ77、`event.id`単位の重複配信対策)が
  他venture側でどこまで横展開されているかを棚卸しした結果、aircon-pasha(フェーズ177、
  本設計の元ネタ)・course-set-pasha・line-reservation-aiの3ventureはいずれも同種の
  `StripeEventIdStoreProtocol`/`InMemoryStripeEventIdStore`を実装済みであることを確認
  した一方、forklift-pashaの`stripe_webhook.py`は`checkout.session.completed`以下6
  イベント種別すべてにハンドラを実装済みにもかかわらず同種の重複配信対策が一度も実装
  されていない欠落を新たに発見した。特に`handle_invoice_payment_failed()`は受信するたびに
  `payment_failure_detected_at`を無条件上書きする設計のため、Stripeのat-least-once配信
  による単純な再配信でも猶予期間の起算点が後ろへずれ続ける実害があることを確認した。
  event-komiguai-pashaは`handle_stripe_webhook`自体が結合実装待ち(`prototype/`未着手)の
  ため対象外、oshien-pashaはStripe Webhookエントリポイント自体が未実装(フェーズ283で
  確認済み)のため対象外と判断した。本件は本venture自身のコード変更を伴わない棚卸し結果
  であるため、発見した欠落の是正自体はforklift-pasha側(stripe-event-idempotency-
  design.md、同venture側フェーズ215)で行った(詳細は同ventureのREADME・design doc
  参照)。本venture側のコード変更なし、回帰確認として`python3 -m unittest discover -s
  prototype -p "test_*.py"`(300件、変更なし)・`python3
  prototype/test_cloud_function_webhook.py`(355件、変更なし)・`python3
  schema/validate_test_cases.py`(32件、変更なし)を実行しいずれも変更なしでパスする
  ことを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・外部公開・
  送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認
  された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(3)`event.id`単位の重複配信対策の横断棚卸しも完了したため、
  他の共通設計パターン(例: 署名検証のタイムスタンプ許容範囲`tolerance_seconds`の
  各venture間の値の揃い)について同様の横断棚卸しが有用か検討する、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-06定例更新(フェーズ284: 詳細は上記。`event.id`単位の重複配信対策の
  横断棚卸しを実施し、aircon-pasha・course-set-pasha・line-reservation-aiは是正済みを
  確認、forklift-pashaに同種の欠落を発見し同venture側フェーズ215で是正。event-komiguai
  -pasha・oshien-pashaは対象外。本venture側のコード変更なし、テスト300件・webhook355件
  ・schema検証32件いずれも変更なしでパス)
- フェーズ285(2026-11-06 20:00 UTC台定例更新): フェーズ284次回候補(3)「署名検証の
  タイムスタンプ許容範囲`tolerance_seconds`の各venture間の値の揃いについて同様の
  横断棚卸しが有用か検討する」に対応した。Stripe Webhook署名検証を実装済みの5venture
  (aircon-pasha・course-set-pasha・forklift-pasha・kura-pasha自身・line-reservation-ai)
  の`prototype/stripe_webhook.py`を横断確認した結果、全venture共通でStripe公式推奨値
  (5分=300秒)をデフォルト値として採用しており、値のズレ・欠落は見つからなかった
  (stripe-webhook-tolerance-seconds-cross-venture-survey.md新規作成)。
  event-komiguai-pashaはWebhook結合実装待ち、oshien-pashaはWebhookエントリポイント
  自体が未実装のためいずれも対象外(フェーズ283で確認済みの状態と同じ)。本venture側の
  コード変更なし、回帰確認として`python3 -m unittest discover -s prototype -p
  "test_*.py"`(300件、変更なし)・`python3 prototype/test_cloud_function_webhook.py`
  (355件、変更なし)・`python3 schema/validate_test_cases.py`(32件、変更なし)を実行し
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認
  された場合はその着手を最優先、(2)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(3)他の共通設計パターン(例: Webhookエンドポイントのレスポンス
  タイムアウト設定、Idempotency-Keyヘッダのクライアント側送信有無)について同様の
  横断棚卸しが有用か検討する、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-06 20:00 UTC台定例更新(フェーズ285: 詳細は上記。`tolerance_seconds`
  の横断棚卸しを実施し、Webhook実装済み5venture全て300秒で一致していることを確認、
  是正対象なし。本venture側のコード変更なし、テスト300件・webhook355件・schema検証
  32件いずれも変更なしでパス)
- フェーズ286(2026-11-07 05:00 UTC定例更新): フェーズ285次回候補(3)「他の共通設計
  パターン(例: Webhookエンドポイントのレスポンスタイムアウト設定、Idempotency-Key
  ヘッダのクライアント側送信有無)について同様の横断棚卸しが有用か検討する」に対応した。
  WebSearchでLINE Messaging API公式ドキュメントを確認した結果、LINE Platformはbot
  サーバーからの応答が**2秒以内**に返らないと`request_timeout`として扱い、チャネル側で
  Webhook再送が有効化されていれば同一`webhookEventId`のイベントが再送されうることを
  確認した。本venture・aircon-pasha・course-set-pashaの3ventureはいずれも「Webhook
  受信→LLM呼び出し→返信」を1 Cloud Function内で同期処理する設計であり、通常数秒以上
  かかるLLM呼び出しを含む限りこの2秒を日常的に超過している可能性が高いにもかかわらず、
  Stripe側では既に横展開済みの`event.id`べき等性対策(stripe-event-idempotency-
  design.md)に相当するものがLINE Webhook受信側には一度も実装されていないという、
  3venture共通の未発見ギャップを特定した(course-set-pasha側deployment-runbook.mdが
  「応答時間がLINE Webhookのタイムアウト内に収まる想定」としていた前提は誤りだった
  ことになる)。本venture自身についてline-webhook-event-id-idempotency-design.mdとして
  設計し、`prototype/cloud_function_webhook.py`に`LineWebhookEventIdStoreProtocol`・
  `InMemoryLineWebhookEventIdStore`を実装、`dispatch_webhook_events()`・
  `receive_webhook()`に`webhook_event_id_store`引数(省略時None、後方互換)を追加して
  種別を問わず一律に重複排除する設計とした。新規テスト7件追加(test_cloud_function_
  webhook.py、check()呼び出し数355件→371件)、既存テスト300件・webhook(旧)355件・
  schema検証32件いずれも変更なしでパス(回帰なし)。aircon-pasha・course-set-pashaへの
  横展開は本フェーズのスコープ外とし(本venture側のみ是正)、design doc 4節に次回以降の
  課題として明記した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)aircon-pasha・course-set-pashaへのwebhookEventIdべき等性対策の横展開
  (それぞれが「7venture中最も更新が止まっていたventure」として選ばれた回に対応)、
  (2)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認された場合は
  その着手を最優先、(3)フェーズ266次回候補(2)「4節のログ出力側(`event`構造化
  フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装フェーズ待ち)、
  (4)`webhookEventId`処理済み記録のTTL設計(design doc4節)、(5)他venture・アイデア
  領域の前進。
- 最終更新: 2026-11-07 05:00 UTC定例更新(フェーズ286: 詳細は上記。LINE Messaging API
  の2秒タイムアウト・再送仕様をWebSearchで確認し、本venture・aircon-pasha・
  course-set-pashaの3venture共通でLINE Webhook側にイベント単位のべき等性対策が
  一度も実装されていなかったギャップを発見。本venture側に`webhookEventId`ベースの
  重複排除を実装、新規テスト7件追加、既存テストいずれも変更なしでパス。aircon-pasha・
  course-set-pashaへの横展開は次回以降の課題として残す)
- フェーズ287(2026-11-07 13:00 UTC定例更新): フェーズ286次回候補(4)
  「`webhookEventId`処理済み記録のTTL設計(design doc4節)」に対応した。
  line-webhook-event-id-idempotency-design.md 4節で残課題としていたTTL設計を解消し、
  `DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS`(7日=604800秒、LINE側に公式な再送期間の
  明記がないため安全マージンを見た暫定値)を新規定義した。`InMemoryLineWebhookEventIdStore`
  の内部表現を`set`から`webhook_event_id→processed_at`の辞書へ変更し、`has_processed()`
  がTTL超過時は「Firestore側でTTLポリシーにより削除済みの状態」と同じ未処理扱いに戻す
  (遅延GC付き)設計とした。実Firestoreアダプタでは`expires_at`フィールド+Firestore
  ネイティブTTLポリシーで同等の挙動を実現する想定(event-komiguai-pashaの
  `one_time_draft`TTL運用と同じパターン)で、design doc 4-1節に詳細を追記した。
  `has_processed()`・`mark_processed()`双方にテスト用`now`引数(省略時は現在時刻)を
  追加(stripe_webhook.pyの`now`注入パターンを踏襲)。data-retention-policy.mdが扱う
  個人情報(user_profile等)の保有期間とは対象が異なる技術的な保持期間であるため、
  両文書の整合確認は不要と判断した。新規テスト5件追加(test_cloud_function_webhook.py、
  371件→376件)、既存テスト(`python3 -m unittest discover -s prototype -p
  "test_*.py"`300件、`python3 schema/validate_test_cases.py`32件)はいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)aircon-pasha・course-set-pashaへのwebhookEventIdべき等性対策(TTL設計
  含む)の横展開(それぞれが「7venture中最も更新が止まっていたventure」として選ばれた
  回に対応)、(2)承認待ち事項(「承認待ち事項」節の4件のいずれか)がオーナーから承認
  された場合はその着手を最優先、(3)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-07 13:00 UTC定例更新(フェーズ287: 詳細は上記。`webhookEventId`
  処理済み記録のTTL設計〈7日〉を解消し、InMemoryストアに失効判定を実装。新規テスト5件
  追加、既存テストいずれも変更なしでパス)
- フェーズ288(2026-11-07 20:00 UTC定例更新): フェーズ287次回候補(4)「他venture・
  アイデア領域の前進」の一環として、line-webhook-event-id-idempotency-design.md 4-1節が
  次回候補として残していた「実Firestoreアダプタ(`expires_at`フィールド+Firestore
  ネイティブTTLポリシー)」を、line-webhook-event-id-store-firestore-adapter-design.mdとして
  新規設計した。linking-code-store-firestore-adapter-design.md(フェーズ213・250)と同じ
  理由(実SDK・実GCPアカウントへ接続しない純粋なPythonコードのため結合実装フェーズを待たずに
  実装可能)により、`prototype/firestore_line_webhook_event_id_adapter.py`に
  `FirestoreLineWebhookEventIdStore`(`has_processed`/`mark_processed`)を実コード化した。
  `InMemoryLineWebhookEventIdStore`と異なり、TTL超過時の能動的な失効判定は実装せず
  (`has_processed()`はドキュメントの`exists`をそのまま返す)、`expires_at`フィールドを
  Firestoreネイティブの「TTLポリシー」機能の対象に設定することで自動削除をFirestore側に
  委譲する設計とした(design.md 2節、実削除までのタイムラグは安全側にしか作用しないため
  許容)。新規コレクション`line_webhook_event_ids`の追加に伴い、`firestore.rules`に
  deny-allルールを追加(6→7コレクション)、firestore-composite-index-plan.mdの
  コレクション数記載・複合インデックス対象外である旨の注記も合わせて更新した。
  新規テスト7件追加(`test_firestore_line_webhook_event_id_adapter.py`新規作成)、
  `python3 prototype/run_all_tests.py`(24ファイル全件OK)・`python3
  schema/validate_test_cases.py`(32件)いずれもパスを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし(実Firestoreプロジェクト・GCPアカウント開設自体は
  2026-10-23 19:00 UTC記載分で既に承認待ちとして記録済みのため重複記録せず)。
  次回候補: (1)aircon-pasha・course-set-pashaへのwebhookEventIdべき等性対策(TTL設計・
  Firestoreアダプタ含む)の横展開(それぞれが「7venture中最も更新が止まっていたventure」
  として選ばれた回に対応)、(2)承認待ち事項がオーナーから承認された場合はその着手を
  最優先、(3)フェーズ266次回候補(2)「4節のログ出力側(`event`構造化フィールド)への
  実装反映を結合実装フェーズで行う」(引き続き結合実装フェーズ待ち)、(4)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-07 20:00 UTC定例更新(フェーズ288: 詳細は上記。`webhookEventId`
  処理済みStoreの実Firestoreアダプタ〈`FirestoreLineWebhookEventIdStore`〉を新規設計・
  実装し、`firestore.rules`・firestore-composite-index-plan.mdを7コレクション構成に
  更新。新規テスト7件追加、既存テストいずれも変更なしでパス)
- フェーズ289(2026-11-08 03:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。workshop-store-firestore-adapter-design.md 31節1点目「Firestoreセキュリティ
  ルール草案の他venture横展開は残るのはforklift-pasha・line-reservation-aiの2件」という
  記載(フェーズ244時点)を棚卸ししたところ、firestore-security-rules-draft.md 4節
  (フェーズ246)で両venture側がそれぞれフェーズ172・続き331で既に横展開完了済みで
  あることが確認されていたにもかかわらず、31節側には反映されていなかった陳腐化記載
  であることを発見した。forklift-pasha/firestore.rules・line-reservation-ai/
  firestore.rulesの実ファイルを直接確認し、両方とも既にdeny-allルール(Cloud Functions
  経由のみ・クライアント直接アクセス無し)を保持済みであることも二重に確認した上で、
  31節に是正の追記を行った(本venture発のdeny-allルール横展開は5venture全てで完了済み、
  実デプロイ〈Firebase Local Emulator Suite検証含む〉のみオーナー承認待ち)。コード変更
  なし、既存テスト(`python3 prototype/run_all_tests.py` 24ファイル全件OK・`python3
  schema/validate_test_cases.py` 32件)いずれも変更なしでパス(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)aircon-pasha・course-set-pashaへのwebhookEventIdべき等性対策(TTL設計・
  Firestoreアダプタ含む)の横展開(それぞれが「7venture中最も更新が止まっていたventure」
  として選ばれた回に対応、フェーズ288より継続)、(2)承認待ち事項がオーナーから承認
  された場合はその着手を最優先、(3)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-08 03:00 UTC定例更新(フェーズ289: 詳細は上記。workshop-store-
  firestore-adapter-design.md 31節の陳腐化記載〈Firestoreセキュリティルール横展開の
  未完了件数〉を発見・是正。コード変更なし、既存テストいずれも変更なしでパス)
- フェーズ290(2026-11-08 11:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。stripe-event-idempotency-design.md(フェーズ77)5節「残課題」に残っていた
  「実Firestore接続(`processed_stripe_events`コレクション実装)は実Stripe/実GCP
  プロジェクト接続後の課題として残る」という記載が、line-webhook-event-id-store-
  firestore-adapter-design.md(フェーズ288)で確立した「本ventureのFirestoreアダプタは
  実GCP接続なしに机上実装できる」という方針に照らすと陳腐化していたことを発見した。
  stripe-event-id-store-firestore-adapter-design.mdを新規作成し、
  `prototype/firestore_stripe_event_id_adapter.py`に`FirestoreStripeEventIdStore`
  (`has_processed`/`mark_processed`)を実コード化した(TTLは`line_webhook_event_ids`と異なり
  本フェーズの対象外のまま、design 2節参照)。新規コレクション`processed_stripe_events`の
  追加に伴い、`firestore.rules`にdeny-allルールを追加(7→8コレクション)、
  firestore-composite-index-plan.mdのコレクション数記載・複合インデックス対象外である旨の
  注記も合わせて更新した。stripe-event-idempotency-design.md 5節自体も実装済みである旨に
  更新した。新規テスト6件追加(`test_firestore_stripe_event_id_adapter.py`新規作成、
  24ファイル→25ファイル)、既存テスト(`python3 prototype/run_all_tests.py` 25ファイル
  全件OK・`python3 schema/validate_test_cases.py` 32件)いずれも変更なしでパス(回帰なし)。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし(実Firestoreプロジェクト・GCPアカウント開設自体は
  2026-10-23 19:00 UTC記載分で既に承認待ちとして記録済みのため重複記録せず)。
  次回候補: (1)aircon-pasha・course-set-pasha・forklift-pasha・event-komiguai-pashaへの
  Stripe event.idべき等性Firestoreアダプタ(本フェーズと同型)の横展開(それぞれが
  「7venture中最も更新が止まっていたventure」として選ばれた回に対応)、(2)承認待ち事項が
  オーナーから承認された場合はその着手を最優先、(3)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-08 11:00 UTC定例更新(フェーズ290: 詳細は上記。Stripe event.id
  べき等性Storeの実Firestoreアダプタ〈`FirestoreStripeEventIdStore`〉を新規設計・実装し、
  `firestore.rules`・firestore-composite-index-plan.mdを8コレクション構成に更新。
  新規テスト6件追加、既存テストいずれも変更なしでパス)
- フェーズ続き291(2026-11-08 18:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。stripe-event-id-store-firestore-adapter-design.md 2節がTTL見送りの根拠として
  挙げていた「Stripeイベントの再送は通常数日以内に収まる(Stripe公式ドキュメント)」という
  前提をWebSearchで裏取りした。本セッションのネットワーク制限により`docs.stripe.com`への
  直接アクセス(WebFetch)はできなかったが、WebSearch経由で複数の独立した技術系解説記事
  (Webhook再送実装を扱う開発者向けガイド等)を確認したところ、いずれもStripeの再送
  スケジュールを「即時→5分→30分→1時間→2時間→4時間→8時間→16時間→24時間→48時間→
  72時間(最大11回)」前後の指数バックオフと一致して説明しており、「数日以内(目安72時間)」
  という既存の前提と整合することを確認した。一次情報での確認が未達である旨を注記として
  残し、TTL見送りの判断自体は変更していない(一部補強、解消済みとはしない。dunning通知
  頻度の裏取り〈フェーズ372のcross-venture survey〉と同種の確認作業)。コード変更なし、
  既存テスト(`python3 prototype/run_all_tests.py` 25ファイル全件OK・`python3
  schema/validate_test_cases.py` 32件)いずれも変更なしでパス(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)aircon-pasha・course-set-pasha・forklift-pasha・event-komiguai-pashaへの
  Stripe event.idべき等性Firestoreアダプタ(フェーズ290と同型)の横展開(それぞれが
  「7venture中最も更新が止まっていたventure」として選ばれた回に対応)、(2)承認待ち事項が
  オーナーから承認された場合はその着手を最優先、(3)フェーズ266次回候補(2)「4節のログ出力側
  (`event`構造化フィールド)への実装反映を結合実装フェーズで行う」(引き続き結合実装
  フェーズ待ち)、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-08 18:00 UTC定例更新(フェーズ続き291: 詳細は上記。
  stripe-event-id-store-firestore-adapter-design.md 2節のTTL見送り前提をWebSearchで裏取り
  し補強。コード変更なし、既存テストいずれも変更なしでパス)
- フェーズ続き292(2026-11-09 01:00 UTC): 7venture中最も更新が止まっていた本ventureを
  前進。Markdown設計文書が90件を超え新規着手前の重複確認コストが増大していたため、
  INDEX.mdを新規作成し全文書をテーマ別(事業・市場/LLM・チャットボット/課金・Stripe/
  LINE連携・会員まわり/インフラ・運用/顧客向け文面・法務)に索引化した
  (pending-approval.md 2026-11-08 08:00 UTC記載の「整理(重複排除・要約インデックス化)」
  提案への対応の一環)。内容の要約・ステータス追跡は行わず一覧整理のみ。コード変更なし、
  既存テスト(`python3 prototype/run_all_tests.py` 25ファイル全件OK・`python3
  schema/validate_test_cases.py` 32件)いずれも変更なしでパス(回帰なし)。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし。なお、実GCP/
  Firestore/Stripe/LINE公式アカウントの作成承認待ち(2026-08-xx〜記録、2026-11-08 08:00
  UTC運営方針確認依頼)は本時点で約17時間経過しても未回答のまま。
  次回候補: (1)他venture(aircon-pasha・course-set-pasha・event-komiguai-pasha等)にも
  同様のINDEX.md整理を順次展開、(2)承認待ち事項がオーナーから承認された場合はその着手を
  最優先、(3)フェーズ291次回候補の横展開、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-11-09 01:00 UTC定例更新(フェーズ続き292: 詳細は上記。
  INDEX.mdを新規作成し全文書をテーマ別に索引化。コード変更なし、既存テストいずれも
  変更なしでパス)
- フェーズ続き293(2026-11-09 12:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ292次回候補(1)「他ventureへのINDEX.md整理の順次展開」に対応し、line-
  reservation-ai(フェーズ続き380、aircon-pasha分)・forklift-pasha(フェーズ224)・
  course-set-pasha(フェーズ365)側で既に対応済みであることを確認した上で、未整備のまま
  残っていたevent-komiguai-pasha・oshien-pashaの2件のうち、配下ファイル数の多い
  event-komiguai-pasha(42件のMarkdown設計文書)を優先し、同venture配下にINDEX.md
  を新規作成した(事業・市場/LLM・出力品質/申込フォーム・UI・LP/決済・Stripe/冪等性・
  重複衝突制御/ドラフト生成・結果配信・TTL/顧客対応・文面・法務・横断レビュー/インフラ・
  運用の8テーマに分類、全42件のMarkdown文書を一覧との差分比較〈comm〉で網羅を確認)。
  残るoshien-pashaは次回候補として持ち越し。kura-pasha自身のコード変更なし、
  event-komiguai-pasha側の既存テスト(`python3 -m unittest discover -s prototype -p
  "test_*.py"` 137件・`schema/validate_test_cases.py` 22件)いずれも変更なしでパス
  (回帰なし)。承認が必要なアクションは今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)oshien-pashaへの同様のINDEX.md整理、(2)承認待ち事項がオーナーから承認
  された場合はその着手を最優先、(3)フェーズ291次回候補(4節のログ出力側実装、結合実装
  フェーズ待ち)、(4)他venture・アイデア領域の前進。
- フェーズ続き294(2026-11-09 20:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ293次回候補(1)「oshien-pashaへの同様のINDEX.md整理」が、line-
  reservation-aiフェーズ続き381(2026-11-09 15:00 UTC)で既に対応済み(これで7venture
  全件のINDEX.md整備が完了)であることを確認した上で、本venture自身の設計文書棚卸しに
  着手した。firestore-security-rules-draft.md(フェーズ228・245)の1節「対象コレクション」
  一覧・2節のルール草案が、line-webhook-event-id-store-firestore-adapter-design.md
  (フェーズ288)・stripe-event-id-store-firestore-adapter-design.md(フェーズ290)で
  実ファイル`firestore.rules`に追加された`line_webhook_event_ids`・
  `processed_stripe_events`の2コレクション分を反映しないまま、6コレクションの記載で
  据え置かれていた陳腐化(両フェーズが`firestore.rules`自体は更新したが、本「草案」
  ドキュメントへの反映漏れがあった)を発見した。実ファイルの現状(8コレクション)に
  合わせて1節の一覧表・2節のルール草案を更新し、4節に是正の経緯と、3節が参照する
  firestore-security-rules-emulator-verification.md(フェーズ249、6コレクション時点の
  検証)が新規2コレクション分の`PERMISSION_DENIED`検証を未実施のまま残っている旨を
  注記した(再検証は次回候補とし、本フェーズでは草案ドキュメントの記載是正に留めた)。
  コード変更なし(ドキュメント是正のみ)、回帰確認として`python3 prototype/
  run_all_tests.py`(25ファイル全件OK)・`python3 schema/validate_test_cases.py`
  (32件)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)firestore-security-rules-emulator-verification.mdの新規2コレクション
  (`line_webhook_event_ids`・`processed_stripe_events`)分の`PERMISSION_DENIED`検証
  追加(Firebase Local Emulator Suite、実GCPプロジェクト不要)、(2)承認待ち事項が
  オーナーから承認された場合はその着手を最優先、(3)フェーズ291次回候補(4節のログ出力側
  実装、結合実装フェーズ待ち)、(4)他venture・アイデア領域の前進。
- フェーズ続き295(2026-11-10 04:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ続き294次回候補(1)に対応し、`emulator-test/run_rules_check.sh`に
  `line_webhook_event_ids`・`processed_stripe_events`(フェーズ288・290で`firestore.rules`
  に追加済みだった2コレクション)分の書き込み検証2件・読み取り検証1件を追加し、
  `npx firebase-tools@13 emulators:exec --project demo-kura-pasha --only firestore
  "bash emulator-test/run_rules_check.sh"`(デモプロジェクトID、実GCPプロジェクト・課金設定・
  `firebase login`いずれも不要)を再実行して全11件PASSを確認した。
  firestore-security-rules-emulator-verification.mdに4節を追補し、
  firestore-security-rules-draft.md 4節が言及していた当該残課題の解消を記録した。
  コード変更なし(検証スクリプト・ドキュメントのみ)、既存テスト
  (`prototype/run_all_tests.py`25ファイル全件OK・`schema/validate_test_cases.py`32件)
  いずれも変更なしでパスすることを確認した(回帰なし)。承認が必要なアクション
  (支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)フェーズ291次回候補(4節のログ出力側実装、結合実装フェーズ待ち)、
  (3)他venture・アイデア領域の前進。
- フェーズ続き296(2026-11-10 10:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ続き295次回候補(1)(2)はいずれも未着手の前提(オーナー承認待ち・結合実装
  フェーズ待ち)に変化がなかったため、本フェーズでは(3)「他venture・アイデア領域の前進」の
  一環として、本venture配下の複数文書に残る「未着手」「次回候補」記載が陳腐化していないかの
  棚卸しを行った。invite-code-store-firestore-adapter-design.md 4節・workshop-store-
  firestore-adapter-design.md 31節・deletion-candidate-query-consolidation-horizontal-
  survey.md・cross-venture-discover-compatibility-review.mdの4件を確認したところ、いずれも
  フェーズ244・250・274等で既に解消済みであり、記載自体も現状に合わせて是正済みであることを
  確認した(新たな陳腐化は発見せず、追加修正は不要と判断)。market-research.md・candidate-
  longlist-draft.md第十弾(フェーズ281)についても、ロングリスト拡充・候補継続2件(馬具職人
  工房・Apion-leather craft lab)の連絡チャネル再検索はいずれも手詰まりと結論済みで、本フェーズ
  時点でも新たな手がかりは確認できなかった(同手法での再検索は次回候補から除外する既存方針を
  維持)。また、course-set-pashaフェーズ369のwebhook-sync-reply-timeout-root-cause-review.md
  が「aircon-pasha・kura-pashaも同じreply API+同期LLM呼び出し構成」と指摘し横展開を次回候補に
  挙げていたが、同ドキュメントは「本venture(course-set-pasha)側の設計・実装が固まった段階」を
  横展開の前提としており、course-set-pasha側はまだ費用対効果の検討(フェーズ369)のみで設計
  ドキュメント自体は未作成の段階だったため、先回りして本venture側に重複・不整合のおそれがある
  設計を作ることは見送り、確定後に着手する次回候補として注記するに留めた。コード変更なし、
  回帰確認として`python3 prototype/run_all_tests.py`(25ファイル全件OK)・`python3
  schema/validate_test_cases.py`(32件)を再実行しいずれも変更なしでパスすることを確認した
  (回帰なし)。INDEX.mdと実ファイル一覧(`ls *.md`)の差分比較(comm)でもドリフトなしを確認
  した。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していない
  ためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)フェーズ291次回候補(4節のログ出力側実装、結合実装フェーズ待ち)、
  (3)course-set-pasha側のWebhook非同期化設計(line-reservation-ai準拠の2関数構成への翻案)が
  確定した段階で、本ventureへの横展開に着手する、(4)他venture・アイデア領域の前進。
- フェーズ続き297(2026-11-10 19:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  を前進。フェーズ続き296次回候補(1)(2)はいずれも未着手の前提(オーナー承認待ち・結合実装
  フェーズ待ち)に変化がなく、(3)はcourse-set-pasha側の設計がフェーズ370
  (process-memo-event-async-split-design.md)時点でもFunction B実装・dispatch振り分け
  実装が未着手の段階にあり依然未確定だったため、本フェーズでは(3)の前提として
  course-set-pasha側の当該ドキュメントが「横展開前に各venture側の経路構造を個別確認する
  必要がある」と明記していた個別確認そのもの(本venture単独で着手可能、course-set-pasha側の
  確定を待たない)に着手した。本venture自身のline-webhook-event-id-idempotency-design.md
  4節に残っていた「根本対策の要否」という未検討課題について、新規に
  webhook-sync-reply-timeout-root-cause-review.mdを作成し、`process_memo_event()`の経路
  構造を確認した結果、course-set-pashaと異なり本ventureには「LLM呼び出しを経ない軽量経路」
  が1つも存在しないこと(文脈注入3経路((a)(b)(c))もいずれもLLM呼び出しを行う)を確認した。
  これにより本ventureはタイムアウトリスクへの露出がcourse-set-pashaより広い一方、根本対策
  導入時のハイブリッド化判断(FAQ経路を同期に残すか等)が不要になる分、構成はむしろ単純になる
  という本venture固有の知見を得た。結論として根本対策(Cloud Tasks非同期処理+ push API応答
  への移行)の実施自体は推奨とし、実際の2関数構成への翻案設計ドキュメント作成は次回候補として
  積み残した(実装・デプロイがオーナー承認待ちである点はこれまでと同様)。コード変更なし、
  回帰確認として`python3 prototype/run_all_tests.py`(25ファイル全件OK)・`python3
  schema/validate_test_cases.py`(32件)を実行しいずれも変更なしでパスすることを確認した
  (回帰なし)。INDEX.mdの「インフラ・運用」節に新規ファイルを追記した。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、
  (2)フェーズ291次回候補(4節のログ出力側実装、結合実装フェーズ待ち)、
  (3)本venture自身のWebhook非同期化(2関数構成)翻案設計ドキュメントの新規作成(本フェーズの
  費用対効果検討を踏まえ、course-set-pasha側の確定を待たずに着手可能)、
  (4)aircon-pashaの経路構造個別確認(本フェーズと同種の確認、aircon-pashaが次回選ばれた回に
  対応)、(5)他venture・アイデア領域の前進。
- フェーズ続き298(2026-11-11 02:00 UTC定例更新): candidate-readiness-summary.md
  フェーズ207の次回候補に沿い、連絡チャネル未確定のまま保留中の候補継続2件
  (「馬具職人工房」「Apion-leather craft lab」)について、屋号・氏名の表記ゆれを変えた
  再検索をWebSearchで試みた。「馬具職人工房」は`"馬具職人工房" 鞍 修理 Creema Instagram
  連絡先`で検索し、革小物メーカーTAPFER(Creema出店・Instagram @tapfer_leather_jp所持だが
  鞍は取扱対象外)・高松市の馬具工房(犬用リード/カラーが主力で鞍ではない、1923年創業)・
  中江物産(神戸、1959年創業の馬具・鞍販売店だが修理工房ではなく小売店)がヒットしたが、
  いずれもcandidate-longlist-draft.md記載の候補本人とは一致しなかった。「Apion-leather
  craft lab」は`"Apion" leather craft 靴 工房 馬具 修理 問い合わせ 公式サイト`で検索し、
  横浜Hudson靴店・土屋鞄の修理窓口・伊藤東京の修理対応店舗一覧がヒットしたが同名の工房は
  見つからなかった。結論はフェーズ207時点と同じく「WebSearchのみでは両候補の連絡チャネルを
  確定できない」まま変化なし。無理に推測の連絡先で次回コンタクト文面を作成することは
  見送り、候補1(ライディングショップ池上)・候補2(エクウスワールド)は連絡チャネル確定済み・
  オーナーの初回コンタクト実施承認待ちのまま変化がない状態を再確認した。コード変更なし、
  回帰確認として`python3 prototype/run_all_tests.py`(25ファイル全件OK)・`python3
  schema/validate_test_cases.py`(32件)を実行しいずれもパスすることを確認した(回帰なし)。
  承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし(既存のcandidate 1/2初回コンタクト承認依頼・GCP/Firestore
  承認依頼は2026-07-30/2026-08-xx以降の既存記録を参照、未変化)。
  次回候補: (1)承認待ち事項(初回コンタクト・GCP/Firestore/Stripeアカウント作成)がオーナーから
  承認された場合はその着手を最優先、(2)フェーズ291次回候補(4節のログ出力側実装、結合実装
  フェーズ待ち)、(3)候補継続2件は今回も連絡チャネル確定に至らなかったため、次回は
  Google Maps・地域の馬具/鞍修理業者ディレクトリ経由の検索を試みるか、他venture・アイデア
  領域の前進を優先するかを都度判断する。
- フェーズ続き299(2026-11-12 21:00 UTC定例更新、コミット4e43f0cで実装済みだが本README
  記載漏れだったため今回是正): webhook-sync-reply-timeout-root-cause-review.md
  フェーズ続き297の次回候補「本ventureのprocess_memo_event()をline-reservation-ai準拠の
  2関数構成(A: 署名検証・idempotency・enqueue・即時200、B: LLM呼び出し・後処理・push)に
  翻案する設計ドキュメント」に対応し、webhook-async-two-function-design.mdを新規作成した。
  root-cause-reviewが「process_memo_event()自身には軽量経路が存在しない」とした指摘を
  呼び出し元process_message_event()まで範囲を広げて確認し、同期reply可能な3経路
  (非テキスト無反応・契約者FAQコマンド・連携コード/招待コード解決)を特定した上で、
  course-set-pasha型の「同期経路と非同期経路の2分岐」をFunction A/Bの境界として採用した。
  root-cause-review 2節が残していた「workshop_store書き込みをA/Bどちらで行うか」という
  論点は、書き込みを分割せずFunction Bへ丸ごと移す設計を採ることで解消し、既存の
  line_webhook_event_id_storeべき等性チェックの記録タイミングをFunction B呼び出し後に
  再配置する設計とした。コード変更なし(設計ドキュメントのみ)、実装・実デプロイは
  次回候補として積み残した。承認が必要なアクションは今回発生していないため
  pending-approval.mdへの追記なし。
- フェーズ続き300(2026-11-13 07:00 UTC定例更新): 7venture中line-reservation-aiが
  最も更新が止まっていたが、残課題が実GCPプロジェクト作成の承認待ちのみで前進不可
  (2026-10-23 12:00 UTC記載から未回答)のため、2番目に止まっていた本ventureを前進。
  フェーズ続き299が残した次回候補(1)に対応し、webhook-async-two-function-design.md
  「残課題・次回候補(1)」(Function Bの実装)を`prototype/cloud_function_webhook.py`へ
  実装した。course-set-pashaフェーズ371の`PushBackedReplyClient`パターンを踏襲しつつ、
  本venture側は`process_memo_event()`ではなく`process_message_event()`の階層で適用する
  形に翻案した(設計書の採用方式: Function Aが1./2a./3.〈非テキスト無反応・契約者FAQ・
  連携コード解決〉を同期処理済みのイベントのみFunction Bへenqueueするため、
  `process_message_event()`自体を無変更のまま呼び出し直しても1./2a./3.へ再度到達することは
  なく、2b./2c./4.のいずれかに到達する)。`PushBackedReplyClient`は`reply_token`を無視して
  コンストラクタで固定したuser_idへ`push_client.send_message()`で送信し、
  `LinePushDeliveryError`を`ReplyApiError`へ変換して`_reply_with_retry()`の既存リトライ
  挙動をそのまま活かす。既知の制約として、本venture側`ReplyClient`プロトコルが持つ
  `quick_reply`(トライアル終了通知のボタン)は`LinePushClient.send_message()`に対応する
  引数が無いため本アダプタ経由では黙って読み捨てられる点を、`LinePushClient`プロトコルの
  拡張は他の呼び出し元への影響確認を要するため本フェーズの対応範囲外と判断し、docstringに
  明記した上で次回候補として残した。新規テスト9件追加(`process_message_event_async()`の
  push送信・replyTokenキー欠落許容・push失敗時リトライ・FAQ経由・quick_reply読み捨ての
  各経路、および`PushBackedReplyClient.reply()`単体のquick_reply読み捨て・
  `LinePushDeliveryError`→`ReplyApiError`変換の各経路)、全376件・schema検証32件いずれも
  パス(回帰なし)。`dispatch_webhook_events()`への実際の振り分け前処理(次回候補(2))は
  未着手のため、Function B自体はまだどこからも呼ばれない状態のまま残る。実GCPプロジェクト・
  Cloud Tasksへの接続・デプロイは行っていない。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項(実GCPプロジェクト・Firestore・Stripeアカウント作成)がオーナー
  から承認された場合はその着手を最優先、(2)webhook-async-two-function-design.md
  「残課題・次回候補(2)」(`dispatch_webhook_events()`への2a./3.相当〈同期〉と
  2b./2c./4.相当〈非同期キュー行き〉の振り分け前処理の実コード反映、
  course-set-pashaフェーズ372の`TaskQueueClient`/`InMemoryTaskQueueClient`/
  `make_memo_task_name()`と同じ構造を`kura-pasha-event-`プレフィックスで流用する想定)、
  (3)候補継続2件(「馬具職人工房」「Apion-leather craft lab」)の連絡チャネル確定、
  (4)他venture・アイデア領域の前進。
- フェーズ続き301(2026-11-13 13:00 UTC定例更新): line-reservation-aiが2026-11-11 04:00 UTC
  (フェーズ続き386)で設計した「実GCPプロジェクト作成の承認ハードルを下げるためのBilling
  Budget安全策」(月間予算上限+閾値到達時の請求先アカウント自動デタッチ)について、同
  フェーズが残した横展開候補(他5venture: aircon-pasha・course-set-pasha・forklift-pasha・
  kura-pasha・oshien-pasha)のうちaircon-pashaは既に対応済みであることを確認した上で、
  本venture向けにbilling-budget-cap-safeguard-design.mdを新規作成した。本venture固有の
  前提(tech-stack.mdのCloud Run functions〈2nd gen〉採用・Cloud Storage不使用・
  unit-economics-estimate.mdの1工房あたり最大LLM API原価約101.8円/月)を確認した上で、
  line-reservation-aiと同じ暫定閾値(月間500円、50%・90%・100%到達時にオーナー宛メール
  通知)を採用する設計とした。実行(GCPプロジェクト作成・課金設定・Budget作成)は一切
  行っていない。pending-approval.md既存エントリ(2026-10-23 19:00 UTC記載)の文面は履行
  記録としてそのまま保持し、新規の承認依頼エントリは追加していない(承認を求めるアクション
  の実体自体は変わらないため)。コード変更なし、回帰確認として既存テストスイート
  (`python3 -m unittest discover -s prototype -p "test_*.py"`、313件)・schema検証
  (`python3 schema/validate_test_cases.py`、32件)を実行し変更なしでパスすることを確認した
  (回帰なし)。承認が必要な
  アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
  pending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実GCPプロジェクト・Firestore・Stripeアカウント作成、Billing
  Budget安全策を添えた上での再提示)がオーナーから承認された場合はその着手を最優先、
  (2)残る横展開先(course-set-pasha・forklift-pasha・oshien-pasha)への同種Billing Budget
  安全策設計の横展開、(3)webhook-async-two-function-design.md「残課題・次回候補(2)」
  (`dispatch_webhook_events()`への振り分け前処理の実コード反映)、(4)他venture・アイデア
  領域の前進。
- フェーズ続き302(2026-11-13 23:58 UTC定例更新): 7venture中line-reservation-aiは実GCP
  承認待ちのみで前進不可のため、本venture(フェーズ続き301が最終更新、2番目に停滞)を
  前進。フェーズ続き301が残した次回候補(3)=webhook-async-two-function-design.md
  「残課題・次回候補(2)」(`dispatch_webhook_events()`への2a./3.相当〈同期〉と
  2b./2c./4.相当〈非同期キュー行き〉の振り分け前処理の実コード反映)に対応した。
  course-set-pashaフェーズ372の`TaskQueueClient`/`InMemoryTaskQueueClient`/
  `make_memo_task_name()`と同じ構造を`kura-pasha-event-`プレフィックスの
  `make_kura_message_task_name()`として流用し、振り分け判定自体は
  `process_message_event()`冒頭の分岐(非テキスト無反応・契約者FAQコマンド一致・
  連携コード/招待コード解決の3経路のみ同期)を副作用なしの純粋な判定として切り出した
  `is_sync_kura_message_event()`として新設した(`user_profile_store`・`workshop_store`
  読み取りのみでLLM呼び出しを含まない)。べき等性記録のタイミングはdesign「べき等性の
  再配置」節通り、enqueue成功イベントはFunction A内では`mark_processed()`を呼ばない
  設計とした(Function Bからの呼び出し成功後に呼ぶ想定は変更なし)。
  `task_queue_client.create_task()`が`TaskAlreadyExistsError`以外の例外を送出した場合は
  同期処理へフォールバックする(course-set-pashaフェーズ373のenqueue-failure-partial-
  processing-safety-design.mdと同じ考え方)。新規テスト17件追加
  (`make_kura_message_task_name()`のタスク名検証・`is_sync_kura_message_event()`の
  各経路判定・`dispatch_webhook_events()`のFAQ同期/非FAQ非同期振り分け・enqueue重複
  スキップ・webhookEventId欠落時の同期フォールバック・task_queue_client未指定時の
  後方互換・enqueue一時的エラー時の同期フォールバックの各経路)、全405件・schema検証
  32件いずれもパス(回帰なし)。実GCPプロジェクト・Cloud Tasksへの接続・デプロイは
  行っていない。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)は
  今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実GCPプロジェクト・Firestore・Stripeアカウント作成、Billing
  Budget安全策を添えた上での再提示)がオーナーから承認された場合はその着手を最優先、
  (2)webhook-async-two-function-design.md「残課題・次回候補(4)」(Cloud Tasksキュー・
  Function Bの実デプロイ、`mark_processed()`のFunction B成功後呼び出しの実結線。
  いずれも実GCPプロジェクト作成の承認待ち)、(3)Billing Budget安全策設計の横展開は
  forklift-pashaフェーズ234(2026-11-13 23:00 UTC)完了をもって当初対象7venture全てで
  完了済みのため、本件は次回候補から除外する、(4)他venture・アイデア領域の前進。

- フェーズ続き303(2026-11-14 02:00 UTC定例更新): webhook-async-two-function-design.md
  「残課題・次回候補(3)」(aircon-pashaへの横展開要否の個別確認)に対応した。
  aircon-pasha側を確認したところ、本venture・course-set-pashaとの横展開を待たず
  process-memo-event-async-split-design.mdフェーズ380〜382で既に独自に同種の
  Function A/B分割(`process_memo_event_async()`・`PushBackedReplyClient`・
  `is_sync_faq_memo_event()`によるFAQ/非FAQ振り分け)を完了済みであることが判明した。
  本項目が懸念していた「aircon-pashaはpostbackアクション中心でFAQキーワード一致方式を
  採用していない可能性がある」という前提は実際には当たらず、aircon-pashaも本venture・
  course-set-pashaと同様にFAQキーワード一致(「FAQ」/「Q1」〜「Q7」)による同期/非同期
  振り分けを採用していたことを確認した(follow/unfollow/postback自体はLLM呼び出しを
  含まないためいずれのventureでも非対象という整理も共通)。これにより本venture設計の
  aircon-pashaへの個別横展開作業は不要と判明したため、design文書の該当項目を解消済みと
  して是正した(他venture側の既存設計が独立に先行完了していたことを発見・記録する、
  event-komiguai-pashaフェーズ117等と同種の棚卸し)。コード変更なし、回帰確認として
  `python3 -m unittest discover -s prototype -p "test_*.py"`(313件、変更なし)・
  `python3 schema/validate_test_cases.py`(32件、変更なし)を実行しいずれも変更なしで
  パスすることを確認した(回帰なし)。承認が必要なアクション(支払い・アカウント作成・
  外部公開・送信等)は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実GCPプロジェクト・Firestore・Stripeアカウント作成、Billing
  Budget安全策を添えた上での再提示)がオーナーから承認された場合はその着手を最優先、
  (2)webhook-async-two-function-design.md「残課題・次回候補(4)」(Cloud Tasksキュー・
  Function Bの実デプロイ、`mark_processed()`のFunction B成功後呼び出しの実結線。
  実GCPプロジェクト作成の承認待ち)、(3)他venture・アイデア領域の前進。
- フェーズ続き304(2026-11-14 12:00 UTC定例更新): webhook-async-two-function-design.md
  「残課題・次回候補(4)」(Cloud Tasksキュー・Function Bの実デプロイ)のうち、見込んで
  いた「Cloud Tasks自体はスタブ(InMemoryキュー相当)で机上検証可能」な部分に着手した。
  `prototype/cloud_function_webhook.py`へ`deliver_enqueued_kura_message_task()`を
  新規実装し、`InMemoryTaskQueueClient.create_task()`に記録されたpayload(Function A
  〈`dispatch_webhook_events()`〉がenqueueした生のLINE event dict)をそのまま
  `process_message_event_async()`(Function B本体)へ配信し、呼び出しが例外を送出せず
  終えた場合のみ`webhook_event_id_store.mark_processed()`を呼ぶ経路を実装した
  (design「べき等性の再配置」節のタイミングをコードへ反映)。LLM API呼び出し自体の
  失敗(LlmApiError)は`process_memo_event()`内で既に捕捉されフォールバック応答
  (`api_failure=True`)に変換されるため例外は伝播しないことを確認した上で、ストア
  アダプタ側の未捕捉例外(Firestore接続障害等を模した`_FailingWorkshopStore`スタブ)は
  そのまま再送出され`mark_processed()`が呼ばれないこと(Cloud Tasks側の自動リトライに
  委ねられる設計であること)をテストで確認した。新規テスト3件(check()呼び出し8件)
  追加、test_cloud_function_webhook.py単体413件(旧405件)・run_all_tests.py全25
  ファイルパス・schema検証32件いずれも変更なしでパス(回帰なし)。実GCPプロジェクト・
  Cloud Tasksへの接続・デプロイは行っていない。承認が必要なアクション(支払い・
  アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
  追記なし。
  次回候補: (1)承認待ち事項(実GCPプロジェクト・Firestore・Stripeアカウント作成、Billing
  Budget安全策を添えた上での再提示)がオーナーから承認された場合はその着手を最優先、
  (2)残るのは実Cloud Tasksキュー作成・Function BのHTTPエンドポイントとしてのデプロイ・
  IAM結線のみであり、これは実GCPプロジェクト作成の承認後に着手する、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-14 12:00 UTC(フェーズ続き304: 詳細は上記。
  `deliver_enqueued_kura_message_task()`を新規実装し、webhook-async-two-function-
  design.md「残課題・次回候補(4)」のうち机上検証可能な部分に着手。新規テスト3件
  〈check()呼び出し8件〉追加、test_cloud_function_webhook.py単体413件・run_all_tests.py
  全25ファイル・schema検証32件いずれもパス、回帰なし)
- フェーズ続き305(2026-11-14 21:00 UTC定例更新): aircon-pashaフェーズ384
  (2026-11-14 09:00 UTC)で横展開されたcourse-set-pasha発の
  enqueue-fallback-owner-notification-design.mdのうち「kura-pashaへの横展開は未着手の
  まま残す」とされていた項目に対応した。本venture独自のwebhook-async-two-function-
  design.mdを確認した結果、`dispatch_webhook_events()`のCloud Tasks `create_task()`が
  `TaskAlreadyExistsError`以外の例外で失敗した場合に同期処理へフォールバックし
  `result.enqueue_fallback_webhook_event_ids`に記録する挙動が既にcourse-set-pashaと
  同型で実装済みであり(line-reservation-ai版の「enqueue断念+オーナー通知」とは異なる
  設計)、本パターンがそのまま適用できると判断した。あわせて`receive_webhook()`が
  `dispatch_webhook_events()`へ`task_queue_client`を橋渡ししていなかった追加ギャップ
  (aircon-pashaフェーズ384で発見されたものと同種)を発見し、本venture側でも同時に解消
  した。`prototype/enqueue_fallback_owner_notification.py`(course-set-pasha版の横展開、
  `format_enqueue_fallback_owner_notification_message()`・`send_enqueue_fallback_owner_
  notification()`)を新規実装し、`receive_webhook()`に`task_queue_client`・
  `enqueue_fallback_owner_push_client`(いずれも省略時`None`で後方互換)を新設して
  `dispatch_webhook_events()`への橋渡しと、enqueueフォールバック発生時のオーナー
  digest通知送信を配線した。新規テスト9件(`test_enqueue_fallback_owner_notification.py`
  単体6件・`test_cloud_function_webhook.py`へ`receive_webhook()`の`task_queue_client`
  橋渡し確認・enqueueフォールバック時の通知送信確認・通知クライアント未指定時の後方互換
  確認の3件)を追加し、test_cloud_function_webhook.py単体419件(旧413件)・
  run_all_tests.py全26ファイル(新規test_enqueue_fallback_owner_notification.pyを含む)・
  schema検証32件いずれもパス(回帰なし)。実LINE Push Message APIでの送信・実Cloud Tasks
  デプロイは行っていない。承認が必要なアクション(支払い・アカウント作成・外部公開・送信等)
  は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実GCPプロジェクト・Firestore・Stripeアカウント作成、Billing
  Budget安全策を添えた上での再提示)がオーナーから承認された場合はその着手を最優先、
  (2)forklift-pasha・event-komiguai-pasha・oshien-pashaについてもenqueue失敗時の挙動
  (同期フォールバックか、enqueue断念+通知か、本パターン自体が適用可能かどうか)の個別
  確認が未着手のまま残る、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-14 21:00 UTC(フェーズ続き305: 詳細は上記。course-set-pasha発の
  enqueueフォールバック時オーナー通知を本ventureへ横展開し、`enqueue_fallback_owner_
  notification.py`を新規実装。併せて`receive_webhook()`が`task_queue_client`を
  橋渡ししていなかった既存ギャップも解消。新規テスト9件追加、test_cloud_function_
  webhook.py単体419件・run_all_tests.py全26ファイル・schema検証32件いずれもパス、
  回帰なし。)
- フェーズ続き306(2026-11-15 04:00 UTC定例更新): 7venture中最も更新が止まっていた
  本ventureを前進。フェーズ305で実装したenqueueフォールバック(`dispatch_webhook_
  events()`の`result.enqueue_fallback_webhook_event_ids`)について、course-set-pasha
  フェーズ376・aircon-pashaフェーズ385が設計済みのCloud Monitoringログベース指標・
  アラートポリシー設計をcloud-monitoring-alert-policy-design.md 5節として横展開した。
  他venture側と同様、ログ出力側の構造化`event`フィールド自体が未実装だったギャップを
  発見し、`prototype/cloud_function_webhook.py`の該当`except`節へ`_logger.warning(...,
  extra={"event": "enqueue_fallback_occurred", "webhook_event_id": ...})`を追加、
  severityはWARNING(同期フォールバックで顧客応答自体は吸収されるため、顧客影響を伴う
  4節のERRORとは重大度が異なる)とした。新規テスト1件(`test_dispatch_webhook_events_
  logs_enqueue_fallback_occurred`、ログハンドラでの出力確認)を追加、test_cloud_
  function_webhook.py単体423件(旧419件)・run_all_tests.py全26ファイル・schema検証
  32件いずれもパス(回帰なし)。実GCP/Cloud Monitoring接続は行っていない。承認が必要な
  アクションは今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実GCPプロジェクト・Firestore・Stripeアカウント作成、Billing
  Budget安全策を添えた上での再提示)がオーナーから承認された場合はその着手を最優先、
  (2)forklift-pasha・event-komiguai-pasha・oshien-pashaについてもenqueue失敗時の挙動・
  本節相当の監視指標設計が適用できるかの個別確認は依然未着手のまま残る、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-15 04:00 UTC(フェーズ続き306: 詳細は上記。enqueueフォールバック
  監視指標設計をcloud-monitoring-alert-policy-design.md 5節として横展開し、構造化ログ
  出力の未実装ギャップを解消。新規テスト1件追加、test_cloud_function_webhook.py単体
  423件・run_all_tests.py全26ファイル・schema検証32件いずれもパス、回帰なし。)
- フェーズ続き307(2026-11-15 16:00 UTC定例更新): 7venture中最も更新が止まっていた
  本ventureを前進。フェーズ続き305・306の次回候補(2)で残っていた「forklift-pasha・
  event-komiguai-pasha・oshien-pashaについてもenqueue失敗時の挙動・監視指標設計が
  適用できるかの個別確認」に対応した。3venture配下の全Markdownを`grep -lE "Cloud
  Tasks|enqueue"`で確認した結果、forklift-pasha・oshien-pashaは該当0件(Stripe
  Webhookのみでそもそも非同期キュー構成を持たない)、event-komiguai-pashaは1件
  (`deployment-runbook.md`)のみでその内容も「会話状態マシンが無く1フォーム送信=
  1イベントで同期完結するためCloud Tasks経由の非同期処理は不要」という設計上の除外
  理由の説明だった。3venture共通で、kura-pasha・course-set-pasha・aircon-pasha・
  line-reservation-aiが持つ「LINE Webhook受信→Cloud Tasksへenqueue→非同期本処理」
  の2段構成自体を採用していないため、enqueue-fallback-owner-notification-design.md・
  cloud-monitoring-alert-policy-design.md 5節のパターンはいずれも「該当なし」と結論し、
  cross-venture-enqueue-fallback-applicability-review.mdとして記録した。コード変更
  なし(横展開不要という結論の記録のみ)、既存テスト423件・run_all_tests.py全26
  ファイル・schema検証32件はいずれも変更なしでパス(回帰なし)。承認が必要なアクション
  は今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)承認待ち事項(実GCPプロジェクト・Firestore・Stripeアカウント作成、
  Billing Budget安全策を添えた上での再提示)がオーナーから承認された場合はその着手を
  最優先、(2)webhook-async-two-function-design.mdで残る実デプロイ(Cloud Tasksキュー・
  Function Bの結線)は承認待ち事項と同様オーナー承認待ち、(3)他venture・アイデア領域
  の前進。
- 最終更新: 2026-11-15 16:00 UTC(フェーズ続き307: 詳細は上記。forklift-pasha・
  event-komiguai-pasha・oshien-pashaの3ventureはCloud Tasks非同期キュー構成を
  採用していないため、enqueueフォールバック関連パターンは「該当なし」と結論し
  cross-venture-enqueue-fallback-applicability-review.mdとして記録。コード変更
  なし、既存テスト423件・schema検証32件いずれも変更なしでパス、回帰なし。)

- フェーズ続き308(2026-11-15 23:00 UTC定例更新): 7venture中最も更新が止まっていた
  本ventureを前進。フェーズ続き305〜307で積み上げた次回候補(1)(2)はいずれもオーナー
  承認待ち(実GCPプロジェクト/Firestore/Stripeアカウント作成、webhook-async-two-
  function-design.mdの実デプロイ)のまま状況に変化がなく、本フェーズでは新たな未承認
  前提を積み増す机上設計の追加は見送った(pending-approval.md記載の7venture共通の
  承認待ち事項は2026-11-08 08:00 UTC初出から本時刻で約7日間、個別の最古依頼
  〈2026-09-11〉からは約2.5ヶ月間オーナーからの回答が無いまま継続している状況を確認)。
  代わりに既存実装の健全性確認に限定し、run_all_tests.py全26ファイル・schema/
  validate_test_cases.py32件を再実行していずれも変更なしでパスすることを確認した
  (回帰なし、コード変更なし)。承認が必要なアクションは今回発生していないため
  pending-approval.mdへの新規追記はないが、7venture共通の運営方針確認依頼(2026-11-08
  08:00 UTC)に追記(2026-11-15 23:00 UTC)を行い、オーナーへの直接の通知を別途実施した。
  次回候補: (1)承認待ち事項(実GCPプロジェクト・Firestore・Stripeアカウント作成、
  webhook-async-two-function-design.mdの実デプロイ含む)がオーナーから承認された場合は
  その着手を最優先、(2)それ以外の場合はオーナーの方針確認(全保留の明示、または整理・
  重複排除への作業時間の再配分の指示)を待つ。
- 最終更新: 2026-11-15 23:00 UTC(フェーズ続き308: 詳細は上記。新規の未承認前提を伴う
  設計追加は見送り、既存テスト(run_all_tests.py全26ファイル・schema検証32件)の
  再実行による健全性確認のみを実施、回帰なし。pending-approval.mdの7venture共通
  運営方針確認依頼に追記し、オーナーへ直接通知した。)
- フェーズ続き309(2026-11-16 05:00 UTC定例更新): ideas.mdに新規アイデア2件追加
  (WordPress REST API〈`wp-json/wp/v2/users`〉および`?author=N`パラメータによる
  ユーザー名列挙放置の一次チェック「のぞけるユーザーパシャっと」、CI/CDパイプラインで
  `ssh -o StrictHostKeyChecking=no`を設定しSSH接続時のホスト鍵検証を無効化したまま
  運用してしまう一次チェック「だまってつなぐパシャっと」、いずれも小規模・自動起業
  可能、既出アイデアとの重複なしをgrep確認済み)。7venture中最も更新が止まっていたのは
  aircon-pashaだったが、同venture自身のフェーズ388の次回候補(1)(「件数ベースBilling
  Budget予算見直し運用手順のcourse-set-pasha/kura-pashaへの反映」)のうちcourse-set-pasha
  分はcourse-set-pashaフェーズ380で既に実施済みで、本venture(kura-pasha)分が残っていた
  ことを確認し、本フェーズでその残り分を実施した。launch-readiness-checklist.mdに
  「運用手順(工房数に応じたBilling Budget予算見直し)」節を新規追加し、複数職人プラン
  利用工房のうち月間生成回数上限(月20回)に達した工房数が5件を超えた時点での予算見直し
  提案の算出式・適用条件(実Billing Budget作成後にのみ適用、本エージェント単独では
  予算額を変更しない)を明記した。billing-budget-cap-safeguard-design.md側にも
  当該運用手順への相互参照を追記した。本リポジトリの運用慣習(venture内の変更はその
  venture自身の実行回で行う)に沿い、他venture側ファイルの変更は行っていない。コード
  変更なし(運用手順docのみ)、既存テスト(run_all_tests.py全26ファイル)・schema検証
  32件を再実行しいずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは今回発生
  していないためpending-approval.mdへの追記なし。
  次回候補: (1)残る横展開先(forklift-pasha・oshien-pasha)は複数職人/契約業者数の
  数値閾値が未確定のため、閾値確定後に同種の運用手順反映が必要、(2)2026-11-08
  08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の最大のボトルネックとして
  残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-11-16 05:00 UTC(フェーズ続き309: 詳細は上記。aircon-pashaフェーズ388・
  course-set-pashaフェーズ380発の件数ベースBilling Budget予算見直し運用手順を本venture
  〈kura-pasha〉のlaunch-readiness-checklist.mdへ反映。コード変更なし、既存テスト26ファイル・
  schema検証32件いずれもパス、回帰なし。)
- フェーズ続き310(2026-11-16 13:00 UTC定例更新): 7venture中最も更新が止まっていたのは
  event-komiguai-pashaだったが、同venture自身のlaunch-readiness-checklist.mdの方針
  (承認待ちの間は他venture優先)により見送り、次点の本venture(kura-pasha)を前進。
  enqueue-fallback-owner-notification-design.md 6節「残課題」が、forklift-pasha・
  event-komiguai-pasha・oshien-pashaの3ventureについて「enqueue失敗時の挙動の個別確認が
  まだ行われていない」と記載していたが、この棚卸しは同じ本venture配下のcross-venture-
  enqueue-fallback-applicability-review.md(フェーズ続き305・306)で既に完了済み(3venture
  全てCloud Tasks非同期キューを採用していないため「該当なし」と結論・クローズ済み)で
  あることを確認し、6節の陳腐化した記載を是正した(取り消し線+解消済みの注記に変更)。
  コード変更なし(設計docの記載修正のみ)、既存テスト(run_all_tests.py全26ファイル)・
  schema検証32件を再実行しいずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは
  今回発生していないためpending-approval.mdへの追記なし。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断(7venture共通)が引き続き未回答の
  まま最大のボトルネックとして残っている(pending-approval.md参照、オーナーから得られた
  場合はその着手を最優先)、(2)残る横展開先(forklift-pasha・oshien-pasha)への件数ベース
  Billing Budget予算見直し運用手順反映は数値閾値未確定のため保留継続、(3)他venture・
  アイデア領域の前進。
- 最終更新: 2026-11-16 13:00 UTC(フェーズ続き310: 詳細は上記。enqueue-fallback-owner-
  notification-design.md 6節の陳腐化記載〈解消済み棚卸し項目〉を是正。コード変更なし、
  既存テスト26ファイル・schema検証32件いずれもパス、回帰なし。)
- フェーズ続き311(2026-11-16 20:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(kura-pasha)を前進。フェーズ続き310の次回候補(2)「残る横展開先
  (forklift-pasha・oshien-pasha)は複数職人/契約業者数の数値閾値が未確定のため保留継続」
  を確認するためforklift-pasha側のlaunch-readiness-checklist.mdを確認したところ、同venture
  自身のフェーズ241で既に契約事業者数の数値閾値(4件)を確定し運用手順を反映済み
  (forklift-pasha側の記載でも「残る横展開先はoshien-pashaのみ」と明記)であることが
  判明し、本venture側の次回候補の記載が陳腐化していたことを確認した。あわせて
  billing-budget-cap-safeguard-design.md「未確定・今後の課題」節の「残る横展開先
  (course-set-pasha・forklift-pasha・oshien-pasha)についても同種のBilling Budget安全策
  設計が未着手」という記載も、course-set-pasha・forklift-pasha・oshien-pashaの3venture
  いずれも各venture自身のbilling-budget-cap-safeguard-design.mdが既に作成済みであることを
  `ls ventures/*/billing-budget-cap-safeguard-design.md`で確認し、陳腐化していたと判明した
  ため取り消し線付きで是正した(本リポジトリの運用慣習〈venture内の変更はそのventure
  自身の実行回で行う〉に沿い、oshien-pasha・forklift-pasha・course-set-pasha側ファイルの
  変更は行っていない)。コード変更なし(設計docの記載修正のみ)、既存テスト
  (run_all_tests.py全26ファイル)・schema検証32件を再実行しいずれも変更なしでパス
  (回帰なし)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要なアクションは今回発生していないためpending-approval.md
  への追記なし。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま最大の
  ボトルネックとして残っている(pending-approval.md参照、オーナーから得られた場合は
  その着手を最優先)、(2)残る横展開先はoshien-pashaのみ(同venture側で複数会場はしご
  プラン等の契約数に相当する数値閾値が確定した時点で、同venture自身の実行回での反映が
  必要。forklift-pashaは既に反映済みのため対象から除外)、(3)他venture・アイデア領域の
  前進。
- 最終更新: 2026-11-16 20:00 UTC(フェーズ続き311: 詳細は上記。「残る横展開先」の対象を
  forklift-pasha・oshien-pashaの2件からoshien-pasha1件に是正。コード変更なし、既存
  テスト26ファイル・schema検証32件いずれもパス、回帰なし。)
- フェーズ続き312(2026-11-17 02:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(kura-pasha)を前進。line-reservation-aiのenqueue-notification-source-
  decision-cross-venture-status.md(フェーズ続き388発)が本venture分の「送信元(a)/(b)
  確定・横展開」を引き継ぎ事項として残していたため確認した結果、本venture
  (course-set-pasha・aircon-pashaも同型)はline-reservation-ai版と異なり
  `dispatch_webhook_events()`がenqueue失敗時に同期処理へ自動フォールバックする設計
  であり、5節の実装で`receive_webhook()`呼び出し内(=実質的に(a)HTTPハンドラ経由と
  同タイミング)で既に即座にdigest通知を送る配線が完了済みのため、line-reservation-ai版
  が前提とする「断念後にどこから送信するか」という(a)/(b)の選択自体がそもそも発生しない
  ことが判明した。enqueue-fallback-owner-notification-design.md 6節に判断根拠を追記し、
  本venture分の引き継ぎ事項をクローズした(aircon-pasha・course-set-pashaについては
  本リポジトリの運用慣習〈venture内の変更はそのventure自身の実行回で行う〉に沿い、
  各venture自身の確認事項として残し、他venture側ファイルの変更は行っていない)。
  コード変更なし(設計docの記載追記のみ)、既存テスト(run_all_tests.py全26ファイル)・
  schema検証32件を再実行しいずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは
  今回発生していないためpending-approval.mdへの追記なし(2026-11-08 08:00 UTC記載の
  運営方針確認は前回直接通知2026-11-16 23:00 UTCから1時間未満・状況不変のため今回は
  追記・再通知とも見送り)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま最大の
  ボトルネックとして残っている(pending-approval.md参照、オーナーから得られた場合は
  その着手を最優先)、(2)aircon-pasha・course-set-pashaが次回ローテーションで前進する際、
  本venture側の今回の確認結果(送信元(a)/(b)の選択自体が発生しない同期フォールバック
  設計である旨)を踏まえ、自身の設計でも同様に該当なしと結論できるか確認する、
  (3)他venture・アイデア領域の前進を継続する。
- 最終更新: 2026-11-17 02:00 UTC(フェーズ続き312: 詳細は上記。line-reservation-ai発の
  送信元(a)/(b)確定・横展開の引き継ぎ事項について、本venture側は同期フォールバック設計
  のため該当なしと結論しクローズ。コード変更なし、既存テスト26ファイル・schema検証32件
  いずれもパス、回帰なし。)
- フェーズ続き313(2026-11-17 11:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(kura-pasha、line-reservation-aiは承認待ち以外の前進余地なしのため除外)を
  前進。aircon-pashaフェーズ393が作成したstep3-trial-generation-mock-script.md
  (onboarding-guide.md手順3の試験生成を題材にしたトーク画面モックスクリプト)が
  本ventureにはまだ横展開されていなかったcross-venture parityギャップであることを
  確認し、本venture版を新規作成した。output-samples-validation.md記載の`G1_new_basic`
  (schema/validate_test_cases.py、32件中パス済み)の`order_summary`・`delivery_notice`・
  `care_notice`の出力内容をそのまま文面化し、onboarding-guide.md手順3が既に挙げている
  入力メモ例(「テスト、区分: 新規制作、ブリティッシュ鞍、牛革、競技用、納期3ヶ月」)と
  対応させた。INDEX.mdにも同ファイルを追加。実LINE API・実LLM API接続・画像生成は
  一切行っていない。コード変更なし(設計docの新規作成のみ)、既存テスト(`python3
  prototype/run_all_tests.py`全26ファイル)・`python3 schema/validate_test_cases.py`32件を
  再実行しいずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要なアクションは今回発生
  していないためpending-approval.mdへの新規追記なし(2026-11-08 08:00 UTC記載の運営
  方針確認は前回直接通知2026-11-16 23:00 UTCから約12時間・状況不変のため今回も追記・
  再通知とも見送り、24時間以上無応答が続いた場合に次回送付)。
  次回候補: (1)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま最大の
  ボトルネックとして残っている(pending-approval.md参照、オーナーから得られた場合は
  その着手を最優先)、(2)ステップ1(申込フォーム入力)・ステップ4(本番運用時のメモ
  送信)についても同様のモックスクリプトを作成しonboarding-guide.mdから参照できる形に
  まとめる、(3)他venture・アイデア領域の前進を継続する。
- 最終更新: 2026-11-17 11:00 UTC(フェーズ続き313: 詳細は上記。step3-trial-generation-
  mock-script.mdを新規作成〈aircon-pashaフェーズ393版の横展開〉。コード変更なし、
  既存テスト26ファイル・schema検証32件いずれもパス、回帰なし。)
- フェーズ続き314(2026-11-17 16:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(kura-pasha、line-reservation-aiは承認待ち以外の前進余地なし・
  event-komiguai-pashaは棚卸し済みで承認待ち以外の余地なしのためいずれも除外)を前進。
  フェーズ313の次回候補(2)「ステップ1(申込フォーム入力)の同種モックスクリプト作成」に
  着手しようとした過程で、onboarding-guide.md 2節が「職人がLPの申込フォームに入力する」と
  記述している一方、craftsman-account-linking-design.md 1節(「本venture固有の差分:
  申込フォーム自体がまだ存在しない」)・`format_follow_welcome_message()`のdocstring
  (「本ventureには申込フォームが存在せず連携コードはこのままLINEトーク上に送り返して
  もらう想定」)・実装(`prototype/workshop_linking.py`冒頭コメント)のいずれとも矛盾する
  誤記載だったことを発見した。調査の結果、この誤りはフェーズ96のonboarding-guide.md新規
  作成時点から存在し、フェーズ177(workshop-name-owner-notification-display-design.md)・
  フェーズ178(first-generation-self-check-notification-design.md)が誤った前提のまま
  参照・積み上げを行っており、特にフェーズ179で実装された`FIRST_GENERATION_NOTICE_MESSAGE`
  (`prototype/cloud_function_webhook.py`)が、存在しない「申込内容の変更フォーム」への
  案内文を実際に職人へ送信する文面として含んでいたことを確認した(course-set-pashaの
  同種文面を、本venture固有の事情を確認せずそのまま転用したことが原因)。
  本フェーズでは、(1)onboarding-guide.md 2節を「連携コードの送り返し・工房登録」
  (LINEトーク上で完結)に是正し、屋号・連絡先メール・想定利用形態の収集方法は未確定の
  まま残る旨を明記、(2)first-generation-self-check-notification-design.md 3節・4節の
  該当箇所を是正、(3)`FIRST_GENERATION_NOTICE_MESSAGE`の文面を「このままこのトークに
  メッセージでお知らせください」(本venture唯一の導線であるLINEトークへの誘導)に修正した。
  ステップ1モックスクリプトの新規作成自体は、収集方法が未確定の状態では画面像を確定
  できないため本フェーズでは見送り、上記是正を次回候補の筆頭とした。新規テスト追加は
  行っていない(文面定数の変更のみで、既存テストは定数参照のため影響なし)。既存テスト
  (`python3 prototype/run_all_tests.py`)全26ファイル・schema検証
  (`python3 schema/validate_test_cases.py`)32件を再実行しいずれもパス(回帰なし)を確認した。
  実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの新規追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-16 23:00 UTCから約17時間・
  状況不変のため今回も追記・再通知とも見送り、24時間以上無応答が続いた場合に次回送付)。
  次回候補: (1)workshop-name-owner-notification-display-design.md「1. 前提条件の確認」等、
  他に同じ誤り(存在しない申込フォームへの言及)が残っていないかの棚卸し、(2)屋号・
  連絡先メール・想定利用形態の実際の収集経路の設計(LINEトーク上での追加質問応答か、
  別途フォーム新設か)、(3)上記決定後のステップ1(申込フォーム相当)モックスクリプト
  作成・ステップ4(本番運用時のメモ送信)モックスクリプト作成、(4)他venture・アイデア
  領域の前進を継続する。
- 最終更新: 2026-11-17 16:00 UTC(フェーズ続き314: 詳細は上記。onboarding-guide.md 2節・
  first-generation-self-check-notification-design.md・`FIRST_GENERATION_NOTICE_MESSAGE`
  〈cloud_function_webhook.py〉の「存在しない申込フォームへの言及」誤りを是正。既存テスト
  26ファイル・schema検証32件いずれもパス、回帰なし。)
- フェーズ続き315(2026-11-17 22:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (line-reservation-aiは承認待ち以外の前進余地なしのため除外)を前進。フェーズ続き314の
  次回候補(1)「他に同じ誤り(存在しない申込フォームへの言及)が残っていないかの棚卸し」に
  着手し、workshop-name-owner-notification-display-design.md(フェーズ177、2026-09-25作成、
  フェーズ続き314以前の記載)を確認した結果、1節「onboarding-guide.md 2節(申込フォームでの
  連携コード入力・工房登録)によれば、申込フォームの入力項目には『屋号』が既に含まれている。
  したがって本ventureはaircon-pashaと同じく...取得済みの値をそのまま使える状況にある」・
  4節「申込フォーム入力〈屋号〉と工房作成は別ステップ」・6節「申込フォーム送信〜
  `set_workshop_name()`呼び出しの実結線はGoogleフォーム作成等のオーナー承認待ちの範囲」の
  3箇所が、フェーズ続き314で是正済みのonboarding-guide.md 2節(申込フォーム自体が存在せず、
  屋号の収集経路はLINEトーク上の追加質問応答か別途フォーム新設か未確定)と矛盾する誤記載の
  まま残っていたことを発見し、是正した(結論を「aircon-pashaと同じく取得済みの値をそのまま
  使える」から「データモデル上にフィールドは存在するが、収集経路確定まで実運用上は未設定
  〈None〉のままとなる見込み、3節のフォールバック表示設計自体は破綻しないため変更不要」に
  修正、6節の「今後の課題」も「オーナー承認待ち」から「収集経路の設計判断自体が未了」に
  修正)。あわせて`prototype/usage_counter_workshop.py`の`get_workshop_name()`docstring
  (「申込フォームで職人が入力する屋号」)も同種の誤記載だったため是正した(ロジック変更なし、
  コメント・docstringのみ)。他の索引済みファイル(craftsman-account-linking-design.md・
  first-generation-self-check-notification-design.md等)は既にフェーズ続き314または元から
  正しい記載であることを確認済み。新規テスト追加は行っていない。既存テスト
  (`python3 prototype/run_all_tests.py`)全26ファイル・schema検証
  (`python3 schema/validate_test_cases.py`)32件を再実行しいずれもパス(回帰なし)を確認した。
  実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの新規追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-17 12:00 UTCから約10時間・
  状況不変のため今回も追記・再通知とも見送り、24時間以上無応答が続いた場合に次回送付)。
  次回候補: (1)屋号・連絡先メール・想定利用形態の実際の収集経路の設計(LINEトーク上での
  追加質問応答か、別途フォーム新設か)の決定、(2)上記決定後のステップ1(申込フォーム相当)
  モックスクリプト作成・ステップ4(本番運用時のメモ送信)モックスクリプト作成、(3)他
  venture・アイデア領域の前進を継続する。
- 最終更新: 2026-11-17 22:00 UTC(フェーズ続き315: 詳細は上記。
  workshop-name-owner-notification-display-design.md・usage_counter_workshop.pyの
  「存在しない申込フォームへの言及」誤りを是正。既存テスト26ファイル・schema検証32件
  いずれもパス、回帰なし。)
- フェーズ続き316(2026-11-19 21:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (line-reservation-aiは承認待ち以外の前進余地なしのため除外)を前進。フェーズ続き315の
  次回候補(1)「屋号・連絡先メール・想定利用形態の実際の収集経路の設計(LINEトーク上での
  追加質問応答か、別途フォーム新設か)の決定」に対応し、
  craftsman-profile-collection-design.mdを新規作成した。craftsman-account-linking-
  design.md 1節が「LINE友だち追加が先」方式を採った理由(低頻度・高単価の受注特性では
  フォーム入力よりLINE上で完結する導線の方が手数が少ない)が屋号等の収集にも等しく
  当てはまること、別途Webフォーム新設は本venture唯一の顧客接点であるLINEトークに加えて
  新たな導線分岐を生み、フェーズ続き314で是正した「存在しない申込フォームへの言及」の
  再発リスクがあることを整理し、workshop新規作成直後にLINEトーク上で3問(屋号・連絡先
  メールアドレス・想定利用形態)を順に尋ねる追加質問応答方式を決定した。進行管理用の
  新規フィールド`profile_collection_step`(LLMを介さない固定3問の決定的な状態機械であり、
  tech-stack.mdが明記する中核機能〈メモ生成〉の「会話状態を持たない単方向バッチ処理」
  とはスコープが異なる独立した状態であることを明記)・`contact_email`・
  `expected_usage_type`を`WorkshopStoreProtocol`に追加する設計としたが、
  `WorkshopStoreProtocol`・`InMemoryWorkshopStore`・firestore_workshop_adapter.py・
  Webhookハンドラへの実装・配線自体は次フェーズ以降の課題として残した(設計のみ)。
  onboarding-guide.md 2節の「収集方法は未確定」としていた記載を本決定に基づき更新し、
  INDEX.mdにも新規ファイルを追加した。コード変更なし、既存テスト
  (`python3 prototype/run_all_tests.py`)全26ファイル・schema検証
  (`python3 schema/validate_test_cases.py`)32件を再実行しいずれもパス(回帰なし)を確認した。
  実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの新規追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-19 19:00 UTCから約2時間・
  状況不変のため今回も追記・再通知とも見送り、24時間以上無応答が続いた場合に次回送付)。
  次回候補: (1)`profile_collection_step`・`contact_email`・`expected_usage_type`の
  `WorkshopStoreProtocol`・`InMemoryWorkshopStore`・firestore_workshop_adapter.pyへの
  実装、(2)Webhookハンドラ(cloud_function_webhook.py)への分岐配線の設計・実装、
  (3)上記実装後、ステップ1・ステップ4のモックスクリプト作成、(4)他venture・アイデア
  領域の前進を継続する。
- 最終更新: 2026-11-19 21:00 UTC(フェーズ続き316: 詳細は上記。
  craftsman-profile-collection-design.mdを新規作成し、屋号・連絡先メール・想定利用形態の
  収集経路をLINEトーク上の追加質問応答3問に決定(実装は未着手)。onboarding-guide.md 2節・
  INDEX.mdを更新。コード変更なし、既存テスト26ファイル・schema検証32件いずれもパス、
  回帰なし。)
- フェーズ続き317(2026-11-20 01:00 UTC定例更新): 7venture中最も更新が止まっていた
  event-komiguai-pashaはlaunch-readiness-checklist.md記載の承認待ち事項1〜3以外に前進
  余地がなく(同checklist「次回候補」の記載どおり他venture前進を優先する方針)、次点の
  本ventureを前進。フェーズ続き316で設計のみに留めていたcraftsman-profile-collection-
  design.md 4節の残課題のうち1点目(`profile_collection_step`・`contact_email`・
  `expected_usage_type`の`WorkshopStoreProtocol`・`InMemoryWorkshopStore`・
  firestore_workshop_adapter.pyへの実装)を実装した。`WorkshopStoreProtocol`
  (usage_counter_workshop.py)に3フィールド6メソッドを追加し、`get_workshop_name`の
  docstringも「収集経路未確定」から本決定(フェーズ続き316)を踏まえた記述に更新した。
  `set_members`(workshop新規作成の唯一の呼び出し地点、フェーズ215で確認済みの前提)が
  `profile_collection_step`を`"awaiting_name"`で初期化する設計(design.md 3節)を
  `InMemoryWorkshopStore.set_members`・`FirestoreWorkshopStore.set_members`の両方に
  反映した。`get_profile_collection_step`は`get_contractor_user_id`・`get_plan_id`と
  同じ基盤グループのfail-closed方針(未作成workshop_idはKeyError)を踏襲し、
  `get_contact_email`・`get_expected_usage_type`は他の「未設定=None」系フィールドと同じ
  安全側デフォルト方針を踏襲した。`test_firestore_workshop_adapter.py`に新規テスト8件
  (ロールバック2件・自由記述受理1件・初期化1件・状態遷移1件・fail-closed1件・既存の
  merge非衝突テスト1件への追加反映)を追加し、既存テスト
  (`python3 -m unittest discover -s prototype -p "test_*.py"`)全317件+新規8件=325件・
  schema検証(`python3 schema/validate_test_cases.py`)32件いずれもパス(回帰なし)を確認
  した。Webhookハンドラ(cloud_function_webhook.py)への分岐配線・「なし」回答時の文面
  確定・モックスクリプト作成はdesign.md 4節に明記の通り未着手のまま次フェーズ以降の課題
  として残した。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要なアクションは今回発生していないためpending-approval.md
  への新規追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-19
  19:00 UTCから約6時間・状況不変のため今回も追記・再通知とも見送り)。
  次回候補: (1)Webhookハンドラ(cloud_function_webhook.py)への分岐配線(受信メッセージ
  が通常の受注メモか進行中のプロフィール収集への回答かを`profile_collection_step`で判定)
  の設計・実装、(2)連絡先メールアドレスを「なし」で回答された場合の文面確定、(3)上記
  実装後、ステップ1・ステップ4のモックスクリプト作成、(4)他venture・アイデア領域の
  前進を継続する。
- 最終更新: 2026-11-20 01:00 UTC(フェーズ続き317: 詳細は上記。
  `profile_collection_step`・`contact_email`・`expected_usage_type`を
  `WorkshopStoreProtocol`・`InMemoryWorkshopStore`・firestore_workshop_adapter.pyに実装。
  新規テスト8件追加、既存317件+新規8件=325件・schema検証32件いずれもパス、回帰なし。
  Webhookハンドラへの分岐配線は次フェーズ以降の課題として残した。)
- フェーズ続き318(2026-11-20 07:00 UTC定例更新): 7venture中最も更新が止まっていた
  event-komiguai-pashaは承認待ち以外の前進余地がなく、次点の本ventureを前進。フェーズ
  続き317次回候補(1)(cloud_function_webhook.pyへの分岐配線)を実装した。
  `process_memo_event()`冒頭に、`user_profile_store`・`workshop_store`の両方が渡され
  かつ`user_id`が既存workshopへ連携済みの場合、`profile_collection_step`を確認し
  `"completed"`以外であれば新設の`_process_profile_collection_reply()`(LLM呼び出しなし
  の決定的な状態機械)へ即座に委譲する分岐を追加した(design.md 3節)。あわせて次回候補(2)
  (連絡先メールアドレス「なし」回答時の文面確定)も本フェーズで解決し、「なし」との完全
  一致時は`contact_email`を書き込まずそのまま次の質問へ進める(design.md 4節)。
  利用形態の2択(「個人のみ」/「複数人で利用予定」)も完全一致で`"solo"`/`"multiple"`へ
  正規化し、それ以外は自由記述のまま保存する(design.md 2節・3節)。
  `PROFILE_COLLECTION_STEP_*`の4定数をusage_counter_workshop.pyに新設し、
  `InMemoryWorkshopStore.set_members`・firestore_workshop_adapter.pyの初期化処理の
  リテラル文字列をこの定数参照に是正した(動作は変更なし)。
  実装の過程で、`set_members`が新規workshop作成時に`profile_collection_step`を
  `"awaiting_name"`で初期化する既存の仕様(フェーズ続き317)により、process_memo_event()に
  `user_profile_store`・`workshop_store`の両方を渡す既存テスト(test_cloud_function_webhook.py
  内56箇所、実オンボーディング経路〈create_workshop_from_linking_code()〉を使う1テストを
  含む)が「3問シーケンス完了済み」という暗黙の前提に依拠していたことが判明したため、
  各テストに`workshops.set_profile_collection_step(workshop_id, "completed")`を追加して
  前提を明示化した(本venture・本フェーズの変更が直接の原因であり、是正は本フェーズの
  スコープ内と判断した)。新規テスト8件(3問シーケンス各ステップの正常遷移・「なし」回答・
  自由記述保存・completed後の通常フロー復帰・未連携user_idでの分岐スキップ)を追加し、
  上記の既存テスト是正と合わせてtest_cloud_function_webhook.py内446件・プロジェクト全体
  (`python3 run_all_tests.py`)26ファイル・schema検証(`python3 schema/validate_test_cases.py`)
  32件いずれもパス(回帰なし)を確認した。craftsman-profile-collection-design.md「4. 残課題」・
  onboarding-guide.md 2節・INDEX.mdを本決定に基づき更新した。
  実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの新規追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-19 19:00 UTCから約12時間・
  状況不変のため今回も追記・再通知とも見送り)。
  次回候補: (1)ステップ1(本設計に基づく収集フロー)・ステップ4(本番運用時のメモ送信)の
  モックスクリプト作成(onboarding-guide.mdフェーズ続き314以来の次回候補(3))、
  (2)他venture・アイデア領域の前進を継続する。
- 最終更新: 2026-11-20 07:00 UTC(フェーズ続き318: 詳細は上記。
  cloud_function_webhook.pyのprocess_memo_event()へプロフィール収集3問シーケンスの
  分岐配線を実装し、「なし」回答・利用形態2択の文面も確定。既存テスト56箇所を是正、
  新規テスト8件追加。test_cloud_function_webhook.py内446件・プロジェクト全体26ファイル・
  schema検証32件いずれもパス、回帰なし。モックスクリプト作成は次フェーズ以降の課題
  として残した。)
- フェーズ続き319(2026-11-20 12:00 UTC定例更新): 7venture中event-komiguai-pasha・
  line-reservation-aiは承認待ち以外の前進余地がなく、次点で最も更新が止まっていた
  本ventureを前進。フェーズ続き318実装時のレビューで、craftsman-profile-collection-
  design.md 2節手順1が「`create_workshop_from_linking_code()`成功時、ウェルカムメッセージ
  (=LINKING_SUCCESS_MESSAGE)に続けて『工房名(屋号)を教えてください。個人で活動されている
  場合はお名前で構いません』という質問メッセージを送る」と明記していたにもかかわらず、
  実装されたLINKING_SUCCESS_MESSAGEの文言が旧来の「連携が完了しました。依頼内容の簡単な
  メモを送ってください。」のまま更新されておらず、設計と実装が食い違っていたことを発見した。
  この食い違いの実害は、職人が連携直後に送るテキストが実際には`workshop_name`として
  保存される(`_process_profile_collection_reply()`のPROFILE_COLLECTION_STEP_AWAITING_NAME
  分岐)にもかかわらず、案内文言が「依頼内容の簡単なメモを送ってください」のままだと、
  職人が屋号を尋ねられていることに気づけず、本当の受注メモ(依頼内容)を最初に送って
  しまい、それが誤って屋号として保存されてしまう(かつLLMは呼ばれないため、依頼内容の
  整理メモ自体も生成されない)という実利用上のリスクである。cloud_function_webhook.pyに
  新設の`PROFILE_COLLECTION_ASK_NAME_MESSAGE`定数(design.md 2節手順1の質問文言をそのまま
  採用)を追加し、`LINKING_SUCCESS_MESSAGE`を「連携が完了しました。」と
  `PROFILE_COLLECTION_ASK_NAME_MESSAGE`の連結に変更した(招待コード経由で既存workshopに
  参加する`INVITE_JOIN_SUCCESS_MESSAGE`は、既にプロフィール収集済みのworkshopへの合流
  であり本design.mdの対象外のため変更していない)。既存テストはいずれも文字列リテラルでは
  なく`LINKING_SUCCESS_MESSAGE`定数への参照で比較していたため追加修正は不要だった。
  既存テスト(`python3 prototype/run_all_tests.py`)全26ファイル・schema検証
  (`python3 schema/validate_test_cases.py`)32件いずれもパス(回帰なし)を確認した。
  実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの新規追記なし。
  次回候補: (1)ステップ1(本設計に基づく収集フロー)・ステップ4(本番運用時のメモ送信)の
  モックスクリプト作成(onboarding-guide.mdフェーズ続き314以来の次回候補(3)、今回の
  文言修正を踏まえて素材を更新する必要がある)、(2)他venture・アイデア領域の前進を継続する。
- 最終更新: 2026-11-20 12:00 UTC(フェーズ続き319: 詳細は上記。設計(craftsman-profile-
  collection-design.md 2節手順1)と実装(LINKING_SUCCESS_MESSAGE)の食い違いを発見・是正。
  `PROFILE_COLLECTION_ASK_NAME_MESSAGE`定数を新設し、連携成功メッセージに屋号を尋ねる
  質問文言を連結。既存テスト全26ファイル・schema検証32件いずれもパス、回帰なし。)
- フェーズ続き320(2026-11-20 17:00 UTC定例更新): フェーズ続き319次回候補(1)
  (craftsman-profile-collection-design.md「4. 残課題」が持ち越していたステップ1・ステップ4の
  モックスクリプト作成)に対応した。aircon-pasha・course-set-pashaと同様、既存の実装済み
  文言・既存サンプルケースのみを素材とし、新しい事実確認・WebSearch調査は行っていない。
  - `step1-2-linking-and-profile-collection-mock-script.md`(新規作成): 友だち追加時の
    ウェルカムメッセージ(`format_follow_welcome_message()`)、連携コード送り返し、
    フェーズ続き316〜319で設計・実装済みの3問追加質問応答(屋号→連絡先メール→想定利用
    形態)の一連のやり取りを、各メッセージ定数(`PROFILE_COLLECTION_ASK_NAME_MESSAGE`等)
    の実際の文言通りに再現した。連絡先メールアドレスを「なし」と回答する分岐
    (`PROFILE_COLLECTION_EMAIL_NONE_ANSWER`との完全一致判定)も合わせて示した。
  - `step4-production-usage-mock-script.md`(新規作成): step3-trial-generation-mock-
    script.mdが既に`G1_new_basic`(新規制作)を使用しているため、本番運用の多様さを示す
    ため別のサンプルケース`G2_repair_with_remarks`(修理、`schema/validate_test_cases.py`)
    を素材に、本番運用中のメモ送信から3つの下書きが返るまでの一連のやり取りを再現した。
  - craftsman-profile-collection-design.md「4. 残課題」の該当項目を「対応済み」に更新した
    (詳細は同ドキュメント参照)。
  コード変更なし、既存テスト(`python3 prototype/run_all_tests.py`)全26ファイル・schema検証
  (`python3 schema/validate_test_cases.py`)32件いずれも変更なしでパス(回帰なし)を確認した。
  実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの新規追記なし。
  次回候補: (1)利用形態を自由記述で回答するケース・連絡先メールアドレスを実際に入力する
  ケースのバリエーション追加、(2)複数職人プラン(招待コードでの参加)のオンボーディング
  部分のモックスクリプト化、(3)2026-11-08 08:00 UTC記載の運営方針確認(pending-approval.md)
  が未回答のため、回答があるまでは机上設計の積み増しより既存実装の健全性確認・他venture・
  アイデア領域の前進を優先する。
- 最終更新: 2026-11-20 17:00 UTC(フェーズ続き320: 詳細は上記。ステップ1・2
  〈友だち追加・連携コード交換・3問の追加質問応答〉とステップ4〈本番運用時のメモ送信〉の
  トーク画面モックスクリプトを新規作成。コード変更なし、既存テスト全26ファイル・schema検証
  32件いずれもパス、回帰なし。)
- フェーズ続き321(2026-11-21 00:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(前回最終更新17:00 UTC、約7時間)を前進させ、フェーズ続き320次回候補(2)
  (複数職人プラン〈招待コードでの参加〉のオンボーディング部分のモックスクリプト化)に
  対応した。`step2-invite-code-join-mock-script.md`(新規作成): 契約者が「職人を追加
  したい」と送信して`resolve_workshop_invite_request()`経由で招待コードの発行を受け、
  追加したい職人がそのコードをLINEトークへ送信して`add_member_from_invite_code()`経由で
  既存workshopへ合流する一連の流れを、`format_workshop_invite_reply_message()`・
  `INVITE_JOIN_SUCCESS_MESSAGE`の実際の文言通りに再現した。招待コード参加者は
  `profile_collection_step`のプロフィール収集3問シーケンスを経由しない(契約者が工房作成時
  に既に回答済みのため)設計上の挙動も注記として明示した。1人用プランでの発行試行時の
  `UPGRADE_REQUIRED_FOR_INVITE_NOTICE`・人数上限(`MAX_MEMBER_COUNT`=5名)到達時の
  `INVITE_ISSUANCE_MEMBER_LIMIT_REACHED_NOTICE`/`MEMBER_LIMIT_REACHED_MESSAGE`・非契約者
  発行試行時の`CONTRACTOR_ONLY_INVITE_NOTICE`はいずれも単発の案内文言でトーク画面としての
  新規性がないため全文脈の再現は対象外とし注記のみとした。新しい事実確認・WebSearch調査は
  行わず、既存実装(`prototype/workshop_linking.py`・`prototype/cloud_function_webhook.py`)
  の文言・分岐のみを素材とした。コード変更なし、既存テスト(`python3 prototype/
  run_all_tests.py`)全26ファイル・schema検証(`python3 schema/validate_test_cases.py`)
  32件いずれも変更なしでパス(回帰なし)を確認した。INDEX.mdを本決定に基づき更新した。
  実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの新規追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-20 19:00 UTCから約5時間・
  状況不変のため今回も追記・再通知とも見送り)。
  次回候補: (1)利用形態を自由記述で回答するケース・連絡先メールアドレスを実際に入力する
  ケースのバリエーション追加(step1-2側の次回候補(1)、未着手のまま持ち越し)、(2)他venture・
  アイデア領域の前進を継続する。

- フェーズ続き322(2026-11-21 05:00 UTC定例更新): フェーズ続き321次回候補(1)
  (利用形態を自由記述で回答するケース・連絡先メールアドレスを実際に入力するケースの
  バリエーション追加)に対応した。`step1-2-free-text-variations-mock-script.md`
  (新規作成): `_process_profile_collection_reply()`の既存分岐(コード変更なし)に基づき、
  (A)連絡先メールアドレスを実際に入力した場合に`set_contact_email()`で回答文字列が
  そのまま保存される様子、(B)利用形態を2択の定型回答以外の自由記述で回答した場合に
  `resolved_usage_type = answer_text`としてそのまま`expected_usage_type`に保存される
  様子、の2トーク画面例を再現した。いずれも形式チェック・要約処理が実装されていない
  「無加工でそのまま保存する」現行仕様の確認が目的である旨を注記した。
  step1-2-linking-and-profile-collection-mock-script.md「次のステップ候補」2件
  (本件・招待コード参加のモックスクリプト化)はいずれも対応済みとして取り消し線で
  更新し、INDEX.mdにも新規ファイルを追記した。新しい事実確認・WebSearch調査は行わず、
  既存実装の文言・分岐のみを素材とした。コード変更なし、既存テスト(`python3
  prototype/run_all_tests.py`)全26ファイル・schema検証(`python3
  schema/validate_test_cases.py`)32件いずれも変更なしでパス(回帰なし)。実LINE/
  Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要なアクションは今回発生していないためpending-approval.mdへの新規追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回直接通知2026-11-20 19:00 UTCから
  約10時間・24時間未満かつ状況不変のため今回も追記・再通知とも見送り)。
  次回候補: (1)他venture・アイデア領域の前進を継続する(本venture側の机上設計は
  今回でstep1-2側の持ち越し課題を解消し、次の新規着手項目は特に残っていない)。

- フェーズ続き323(2026-11-21 16:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(前回最終更新05:00 UTC、約11時間)を選定した。INDEX.md「既知の運営課題」・
  firestore-provider-adapter-design.md「残課題・次回候補」・candidate-readiness-
  summary.mdの3箇所を棚卸ししたが、いずれも(1)実GCPプロジェクト・Firestore・Stripe
  アカウント・LINE公式アカウント開設が2026-11-08 08:00 UTC記載の運営方針確認待ちで
  未回答、(2)候補継続2件(馬具職人工房・Apion-leather craft lab)の連絡チャネル確認は
  フェーズ続き298の再検索でも特定できず保留、(3)優先順位1・2候補への初回コンタクトは
  オーナー承認待ち、のいずれかに帰着し、承認待ちでない新規の机上前進項目は見つからな
  かった。フェーズ続き322の次回候補の記載どおり、本venture側の新規着手項目は特に残って
  いないことを再確認したため、既存テスト(`python3 prototype/run_all_tests.py`)全26
  ファイル・schema検証(`python3 schema/validate_test_cases.py`)32件の健全性再確認
  のみに限定した(いずれもパス、回帰なし)。実LINE/Stripe/GCP/Firestore API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクション
  は今回発生していないためpending-approval.mdへの新規追記なし(2026-11-08 08:00 UTC
  記載の運営方針確認は前回直接通知2026-11-20 19:00 UTCから約21時間・24時間未満かつ
  状況不変のため今回も追記・再通知とも見送り)。
  次回候補: (1)他venture・アイデア領域の前進を継続する。

- フェーズ続き324(2026-11-22 00:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(前回最終更新フェーズ323・2026-11-21 16:00 UTC、約8時間)を選定した。
  candidate-readiness-summary.md記載の候補継続2件(馬具職人工房・Apion-leather craft
  lab)について、フェーズ207・フェーズ続き298に続く3回目の表記ゆれ変更検索
  (「Apion 革 工房 鞍 馬具 修理 問い合わせ 公式」等)をWebSearchで試みたが、今回も
  候補本人の公式サイト・SNS・問い合わせ先は特定できず、無関係な別工房(革工房ABALLI等)
  のみがヒットした。結論・状態はフェーズ続き298時点から変化なし(連絡チャネル未確定の
  まま保留を継続)。candidate-readiness-summary.mdに本検索結果を追記した。優先順位1・2
  (連絡チャネル確定済み)はオーナーの初回コンタクト実施承認待ちのまま変化なし。
  新規の外部連絡は行っていない。コード変更なし、既存テスト(`python3 prototype/
  run_all_tests.py`)全26ファイル・schema検証(`python3 schema/validate_test_cases.py`)
  32件いずれも変更なしでパス(回帰なし)を確認した。実LINE/Stripe/GCP/Firestore API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規
  アクションは今回発生していないためpending-approval.mdへの新規追記なし(2026-11-08
  08:00 UTC記載の運営方針確認は前回直接通知2026-11-21 19:00 UTCから約5時間・24時間
  未満かつ状況不変のため今回も再通知は見送り、状況記録のみ追記)。
  次回候補: (1)候補継続2件の連絡チャネル確認は表記ゆれ変更検索を3回試みても特定でき
  ておらず、WebSearchのみでの特定は構造的に困難と考えられるため、次回以降は無理な
  再検索よりも他venture・アイデア領域の前進を優先する。

- フェーズ続き325(2026-11-22 20:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(前回最終更新フェーズ324・2026-11-22 00:00 UTC、約20時間)を選定した。
  フェーズ続き324の次回候補どおり候補継続2件の連絡チャネル再検索は見送り、代わりに
  `usage_counter_workshop.py`の`WorkshopStoreProtocol`宣言(64メソッド)と
  `prototype/firestore_workshop_adapter.py`の`FirestoreWorkshopStore`実装を1件ずつ
  突き合わせる棚卸しを実施した(course-set-pashaフェーズ399と同種の手法)。その結果、
  workshop-store-firestore-adapter-design.md 29節(フェーズ244)で設計済みのまま
  実コード化が見送られていたdeletion_candidate・deletion_confirmation系グループ
  (`get/set/clear_deletion_candidate_at`・`get/set_deletion_confirmation_sent_at`・
  `get/set_deletion_confirmation_unreachable_at`・
  `get/set_deletion_confirmation_unreachable_reason`の計9メソッド)のみが唯一の
  未実装項目であることを発見した。design.md 29.2節の設計コードをそのまま
  `prototype/firestore_workshop_adapter.py`へ実装し、`WorkshopStoreProtocol`全8
  グループの実コード化を完了させた。新規テスト7件を
  `prototype/test_firestore_workshop_adapter.py`に追加(既存66件+新規7件=73件)、
  design.md 29節に本棚卸しの経緯を追記した。既存テスト全26ファイル(`python3 -m
  unittest discover`で計333件、新規7件含む)・schema検証32件いずれもパス(回帰なし)。実LINE/Stripe/GCP/Firestore
  API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
  新規アクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針確認は
  前回直接通知2026-11-22 19:00 UTCから約1時間・24時間未満かつ状況不変のため今回は
  再通知を見送り)。
  次回候補: (1)候補継続2件の連絡チャネル確認は構造的に困難なため見送りを継続する。
  (2)本節冒頭の「計8メソッド」という記述が実際は9メソッドである誤記の修正(本フェーズ
  では実装のみに留め見送った)。(3)他venture・アイデア領域の前進。

- フェーズ続き326(2026-11-23 02:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(前回最終更新フェーズ325・2026-11-22 20:00 UTC、約30時間)を選定した。
  フェーズ続き325の次回候補(2)に対応し、workshop-store-firestore-adapter-design.md
  29.1節冒頭の「4フィールド・計8メソッド」という記述(実際には9メソッド)を
  「計9メソッド」に修正した(同節末尾の【フェーズ続き325追記】では既に誤記として
  指摘済みだったが、本文側の修正自体は本フェーズまで見送られていた)。ドキュメントのみ、
  コード変更なし。既存テスト(`python3 -m unittest discover -s prototype -p "test_*.py"`)
  全333件・schema検証(`python3 schema/validate_test_cases.py`)32件いずれもパス
  (回帰なし)。実LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdへの新規追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回
  オーナーへの直接プッシュ通知〈2026-11-22 23:00 UTC〉から約3時間・24時間未満かつ
  状況不変のため今回も再通知は見送り)。
  次回候補: (1)候補継続2件の連絡チャネル確認は構造的に困難なため見送りを継続する。
  (2)他venture・アイデア領域の前進。

- フェーズ続き327(2026-11-23 08:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(前回最終更新フェーズ続き326・2026-11-23 02:00 UTC、約7時間)を選定した。
  launch-readiness-checklist.md項目4「4Protocol全ての実Firestoreアダプタ(フェーズ258
  までに実コード化完了済み)」、およびその根拠となっていたfirestore-provider-adapter-
  design.mdフェーズ259追記の同種の記載が、実際には`WorkshopStoreProtocol`の
  deletion_candidate・deletion_confirmation系9メソッド(フェーズ326で完了)を含んでおらず、
  時期尚早だったという記録不整合を発見し、両ファイルに追記で是正した(ドキュメントのみ、
  コード変更なし)。既存テスト全333件・schema検証32件いずれもパス(回帰なし)。実LINE/
  Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していないためpending-approval.mdへの新規追記なし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  〈2026-11-22 23:00 UTC〉から約9時間・24時間未満かつ状況不変のため今回も再通知は見送り)。
  次回候補: (1)候補継続2件の連絡チャネル確認は構造的に困難なため見送りを継続する。
  (2)他venture・アイデア領域の前進。

- フェーズ続き328(2026-11-23 16:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(前回最終更新フェーズ続き327・2026-11-23 08:00 UTC、約8時間)を選定した。
  step4-production-usage-mock-script.md「次のステップ候補」2点目(insufficient_input・
  out_of_scopeといった正常系以外のケースのモックスクリプト化)に対応した。
  `step4-non-happy-path-mock-script.md`(新規作成): `prototype/test_cloud_function_webhook.py`
  の既存テスト2件(`test_process_memo_event_out_of_scope_returns_message_as_is()`・
  `test_process_memo_event_insufficient_input_returns_missing_fields_request()`)が使用
  している既存テストケース`OOS1_membership_question`・`II1_no_category`の入力文言・出力
  フィールドの内容をそのまま2つのトーク画面例として文面化した(新しい事実確認・WebSearch
  調査は行わず、既存実装・既存テストケースのみを素材とした)。INDEX.mdに新規ファイルを
  追記し、step4-production-usage-mock-script.md「次のステップ候補」2点目を対応済みとして
  更新した。コード変更なし、既存テスト(`python3 -m unittest discover -s prototype -p
  "test_*.py"`)全333件・schema検証(`python3 schema/validate_test_cases.py`)32件いずれも
  変更なしでパス(回帰なし)を確認した。実LINE/Stripe/GCP/Firestore API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回
  発生していないためpending-approval.mdへの新規追記なし(2026-11-08 08:00 UTC記載の運営
  方針確認は前回オーナーへの直接プッシュ通知〈2026-11-22 23:00 UTC〉から約17時間・
  24時間未満かつ状況不変のため今回も再通知は見送り)。
  次回候補: (1)複数職人プランにおいて代表者以外の職人が自分のLINEアカウントから直接
  メモを送信するケースのモックスクリプト化(step4-production-usage-mock-script.md
  「次のステップ候補」1点目、未着手のまま持ち越し)。(2)候補継続2件の連絡チャネル確認は
  構造的に困難なため見送りを継続する。(3)他venture・アイデア領域の前進。

- フェーズ続き329(2026-11-23 22:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(前回最終更新フェーズ続き328・2026-11-23 16:00 UTC、約6時間)を選定した。
  フェーズ続き328の次回候補(1)に対応し、`step4-multi-craftsman-member-usage-mock-
  script.md`(新規作成)で、複数職人プランにおいて代表者(契約者)以外の職人が自分自身の
  LINEアカウントから直接メモを送信するケースをモックスクリプト化した。craftsman-
  account-linking-design.mdの精査により、返信文面は送信者が契約者か非契約者メンバーかで
  分岐しないこと、`usage_counter/{workshop_id}`はworkshop単位の共通カウンタであり
  「誰が何件生成したか」の内訳記録が現行設計には存在しないことを確認・明記した(新しい
  設計変更は行わず、現状の確認・文書化のみ)。本件はonboarding-guide.md「未検証の仮説」
  (非契約者メンバーの実際の利用頻度)の検証対象そのものだが、実運用データが無いため
  仮説自体は本フェーズでも未検証のまま残る。INDEX.md・step4-production-usage-mock-
  script.md「次のステップ候補」を更新した。コード変更なし、既存テスト(`python3 -m
  unittest discover -s prototype -p "test_*.py"`)全333件・schema検証(`python3
  schema/validate_test_cases.py`)32件いずれも変更なしでパス(回帰なし)を確認した。実
  LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は一切
  行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.mdへ
  の新規追記なし(2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ
  通知〈2026-11-22 23:00 UTC〉から約23時間・24時間未満かつ状況不変のため今回も再通知は
  見送り、状況記録のみpending-approval.mdに追記)。
  次回候補: (1)候補継続2件の連絡チャネル確認は構造的に困難なため見送りを継続する。
  (2)usage_counter/workshopの利用者内訳記録は実運用データが無く必要性未確認のため、
  オーナーの運営方針確認が得られ実データが得られた場合に設計candidateとする。
  (3)他venture・アイデア領域の前進。
- フェーズ続き330(2026-11-24 05:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(前回最終更新フェーズ続き329・2026-11-23 22:00 UTC、約7時間)を選定した。
  フェーズ続き329の次回候補(3)に沿い、既存のstep4系モックスクリプト(production-usage・
  non-happy-path・multi-craftsman-member-usage)がいずれも通常の依頼メモ生成ケースのみを
  対象としており、解約・ダウングレード導線のモックスクリプトが未作成だったギャップに対応し、
  `step4-cancellation-downgrade-mock-script.md`を新規作成した。subscription-cancellation-
  flow-design.md・schema/validate_test_cases.pyの`C1_cancellation_intent`/
  `C2_downgrade_intent`/`C3_cancellation_unclear`を素材に、解約意図(ポータルURL置換版・
  provider未接続時のフォールバック版の2パターン)・ダウングレード意図・解約意図判別
  不明ケースの4つのトーク画面例を文面化した。C1・C3の入力文言は
  `prototype/test_cloud_function_webhook.py`の既存テストから引用し、C2(ダウングレード)の
  入力文言「プランを変更したい」は既存テストに直接の使用例が無いため本ドキュメントのための
  例文である旨を明記した。フォールバック版の文面は`cloud_function_webhook.py`の
  `PORTAL_LINK_UNAVAILABLE_FALLBACK`定義を直接確認し、その文字列をそのまま採用した。
  INDEX.mdも更新した。コード変更なし、既存テスト(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)全333件・schema検証(`python3 -I schema/
  validate_test_cases.py`)32件いずれも変更なしでパス(回帰なし)を確認した。実LINE/
  Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-23 23:00 UTC、course-set-pashaフェーズ403〉から
  約6時間・24時間未満かつ状況不変のため、本時刻は再通知を見送り状況記録のみ
  pending-approval.mdに追記した)。
  次回候補: (1)複数職人プランの契約者本人判定の仕組み自体の設計(本venture未着手の
  持ち越し課題)。(2)usage_counter/workshopの利用者内訳記録は実運用データが無く必要性
  未確認のため継続保留。(3)他venture・アイデア領域の前進。

- フェーズ続き331(2026-11-24 12:00 UTC定例更新): 前フェーズ(フェーズ続き330)の
  次回候補(1)「複数職人プランの契約者本人判定の仕組み自体の設計(本venture未着手の
  持ち越し課題)」の着手にあたり、craftsman-account-linking-design.mdを確認したところ、
  この課題は実際には既にフェーズ25(2026-09-07)で着手され、以後フェーズ33・97〜105・
  160・192〜193まで積み重ねられて設計・プロトタイプ実装(`workshop_linking.py`の
  `issue_linking_code_on_follow`・`create_workshop_from_linking_code`・
  `issue_invite_code_for_workshop`・`add_member_from_invite_code`、`cloud_function_
  webhook.py`の`contractor_user_id`判定・`resolve_workshop_invite_request`等)・
  テスト(craftsman-account-linking-design.md 4節の契約者判定ロジック、
  `MAX_MEMBER_COUNT`上限、招待コードのcall site配線まで)がいずれも完了済みであることが
  判明した。未着手なのは実際のLINE公式アカウント接続・Stripe接続等の外部接続実装のみで
  (craftsman-account-linking-design.md「未検証・残課題」最終項目、オーナー承認待ちの
  範囲、pending-approval.md参照)、設計課題そのものは残っていない。
  course-set-pashaフェーズ263(deletion-candidate-stale-event-guard-design.mdの記録不整合)
  と同型の「別フェーズで実質的に解消済みの課題が、次回候補の引き継ぎ時に解消済み注記を
  付記されずに陳腐化したまま残っていた」記録不整合であると判断し、本フェーズで
  次回候補(1)の記載を是正した(craftsman-account-linking-design.mdおよびINDEX.md側は
  既に正しい内容のため変更不要、本README.mdの次回候補の引き継ぎ記載のみの訂正)。
  コード変更なし、既存テスト(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)全333件・schema検証(`python3 -I schema/validate_test_cases.py`)32件
  いずれも変更なしでパス(回帰なし)を確認した。実LINE/Stripe/GCP/Firestore API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは
  今回発生していない(2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ
  通知〈2026-11-23 23:00 UTC〉から約13時間・24時間未満かつ状況不変のため、本時刻は
  再通知を見送り状況記録のみpending-approval.mdに追記した)。
  次回候補: (1)usage_counter/workshopの利用者内訳記録は実運用データが無く必要性未確認の
  ため継続保留。(2)他venture・アイデア領域の前進。(3)2026-11-08 08:00 UTC記載の運営方針
  確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。

- フェーズ続き332(2026-11-24 19:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き331・2026-11-24 12:00 UTC、約7時間)を選定。line-reservation-ai
  フェーズ続き405(2026-11-23 12:00 UTC)の次回候補が、同型の`_UNREACHABLE_REASON_LABELS`
  辞書構造を持つ他venture(aircon-pasha・course-set-pasha・forklift-pasha・kura-pasha)が
  次に選定された際の横展開候補として挙げていた`UnreachableReasonLabelParityTest`
  (UNREACHABLE_REASON_*定数と_UNREACHABLE_REASON_LABELSの対応漏れを防ぐ回帰テスト)を、
  aircon-pashaフェーズ続き405の実装(テスト名・docstring含め同型)を参考に本venture
  (`prototype/test_deletion_candidate_final_confirmation.py`)にも追加した。本venture時点
  ではUNREACHABLE_REASON_NOT_FOLLOWINGの1種類のみで辞書と1対1であり現状の対応漏れは無いが、
  将来理由の種類が追加された際の再発防止を目的とする。新規テスト1件追加、既存テスト333件+
  新規1件=334件(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・schema検証
  32件(`python3 -I schema/validate_test_cases.py`)いずれもパス(回帰なし)を確認した。実
  LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-23 23:00 UTC〉から約20時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記した)。
  次回候補: (1)course-set-pasha・forklift-pashaは同型の`deletion_candidate_final_
  confirmation`モジュール・`_UNREACHABLE_REASON_LABELS`辞書を持つがparityテスト未追加
  (本フェーズでgrep確認済み、event-komiguai-pashaには同モジュール自体が存在しないため対象外)
  のため、いずれかが次に選定された際に横展開を検討する。(2)usage_counter/workshopの利用者
  内訳記録は実運用データが無く必要性未確認のため
  継続保留。(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先。

- フェーズ続き333(2026-11-25 02:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き332・2026-11-24 19:00 UTC、約7時間)を選定。step4-cancellation-
  downgrade-mock-script.md「次のステップ候補」が「複数職人プランの契約者本人判定の仕組み
  自体の設計(本venture未着手の持ち越し課題)」としていた記載が、実際にはフェーズ25
  (craftsman-account-linking-design.md 4節)で「契約者本人 = そのworkshopを最初に作成した
  user_id」と既に確定・設計済み(2026-11-24フェーズ続き331でREADME.md側の同種の陳腐化は
  是正済みだったが、本モックスクリプト側は未修正のまま残っていた)であることを再確認し、
  同ファイルおよびsubscription-cancellation-flow-design.md「未確定事項」の記載を是正した。
  あわせて`prototype/cloud_function_webhook.py`を確認したところ、checkout_intent処理
  (`resolve_checkout_intent()`1950行目)やmember_retention・contractor_transfer処理
  (1534・2255行目)には`user_id != workshop_store.get_contractor_user_id(workshop_id)`に
  よる契約者本人チェックが配線されている一方、cancellation_intent/downgrade_intent処理
  経路(`format_reply_text()`696〜698行目)には同種のチェックが配線されておらず、
  「契約者本人以外からの解約・ダウングレード意図表明」への「契約者様にご確認ください」
  案内(subscription-cancellation-flow-design.mdの仮決め方針)が実装上は未反映のままである
  ことを発見した。この実際に残るギャップを両ファイルの「次のステップ候補」に明記した
  (ドキュメントのみの訂正・コード変更なし)。既存テスト334件(`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`)・schema検証32件(`python3 -I schema/
  validate_test_cases.py`)いずれも変更なしでパス(回帰なし)を確認した。実LINE/Stripe/
  GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-24 23:00 UTC〉から約3時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記した)。
  次回候補: (1)cancellation_intent/downgrade_intent処理経路への契約者本人チェック配線・
  対応するschema拡張(本フェーズで発見した実装ギャップ)。(2)usage_counter/workshopの
  利用者内訳記録は実運用データが無く必要性未確認のため継続保留。(3)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。

- フェーズ続き334(2026-11-25 09:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き333・2026-11-25 02:00 UTC、約7時間)を選定。フェーズ続き333
  次回候補(1)に対応し、`prototype/cloud_function_webhook.py`の`process_memo_event()`へ、
  checkout_intent分岐(`resolve_checkout_intent()`)・member_retention/contractor_transfer
  分岐と同じ`user_id != workshop_store.get_contractor_user_id(workshop_id)`判定を
  cancellation_intent/downgrade_intentにも追加する新規elif分岐を実装し、契約者本人以外
  からの解約・ダウングレード意図表明には新設の`CONTRACTOR_ONLY_CANCELLATION_NOTICE`
  (`CONTRACTOR_ONLY_CHECKOUT_NOTICE`と同型の文言)を返すよう配線した
  (cancellation_unclearは厳守事項7a(iv)の意思確認一言のみの性質を変えないため対象外、
  user_profile_store/workshop_store未接続・未連携user_idの場合は従来通りの挙動を維持する
  後方互換方針もcheckout_intent分岐と同様に踏襲)。output.schema.jsonへの新規status追加は
  行わず、checkout_intent分岐と同じPython側post-processingのみで対応する設計とした
  (LLM出力自体は契約者か否かを判定できないため)。回帰テスト4件
  (`prototype/test_cloud_function_webhook.py`に追加: 契約者以外のcancellation_intent/
  downgrade_intent拒否、契約者本人への既存動作維持、未連携user_idへの既存動作維持)を
  新規追加し、subscription-cancellation-flow-design.md・step4-cancellation-downgrade-
  mock-script.mdの該当箇所を配線完了として更新した。既存テスト(`python3 -I
  prototype/run_all_tests.py`)26ファイル+新規4件・schema検証(`python3 -I
  schema/validate_test_cases.py`)32件いずれもパス(回帰なし)。実LINE/Stripe/GCP/
  Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していない(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-24 23:00 UTC〉から約10時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記した)。
  次回候補: (1)非契約者(複数職人プランの追加メンバー)からの解約・ダウングレード意図
  表明を題材にしたモックケースをstep4-cancellation-downgrade-mock-script.mdに追加し、
  CONTRACTOR_ONLY_CANCELLATION_NOTICEの見え方を可視化する(本フェーズでは実装側のみ
  配線し、モックケース追加は未着手として残した)。(2)usage_counter/workshopの利用者
  内訳記録は実運用データが無く必要性未確認のため継続保留。(3)2026-11-08 08:00 UTC記載の
  運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。

- フェーズ続き335(2026-11-26 18:00 UTC定例更新・前回定例更新2026-11-25 15:00 UTCから
  約27時間の実行間隔あり。スケジュール実行自体が一時的に止まっていたことによる遅延で、
  本venture内の作業上の問題ではない)。7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き334・2026-11-25 09:00 UTC)を選定。フェーズ続き334次回候補(1)に
  対応し、非契約者(職人B、複数職人プランの追加メンバー)から契約者を介さず解約意図
  (`C1_cancellation_intent`相当の入力)が送信されたケースを新規モックケースとして
  step4-cancellation-downgrade-mock-script.mdに追加し、`CONTRACTOR_ONLY_CANCELLATION_
  NOTICE`がトーク画面上でどう見えるかを可視化した(workshop構成はstep4-multi-craftsman-
  member-usage-mock-script.mdと同じ契約者A・職人Bの前提を踏襲。ダウングレード側の非契約者
  ケースは返る文言が解約側と同一のため追加は見送った)。ドキュメントのみの更新で
  コード変更なし。既存テスト(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)334件・schema検証(`python3 -I schema/validate_test_cases.py`)32件
  いずれもパス(回帰なし)。実LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していない
  (2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  〈2026-11-24 23:00 UTC〉から約43時間・24時間を大幅に超過し、かつ上記スケジュール実行停止
  により前回定例更新〈2026-11-25 15:00 UTC〉時点でも次の24時間判定の機会自体が失われていた
  ため、本フェーズ実行時にオーナーへ直接プッシュ通知を再送した。詳細はpending-approval.md
  参照)。
  次回候補: (1)usage_counter/workshopの利用者内訳記録は実運用データが無く必要性未確認の
  ため継続保留。(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture
  共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから
  得られた場合はその着手を最優先。(3)他venture・アイデア領域の前進。

- フェーズ続き336(2026-11-27 01:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き335・2026-11-26 18:00 UTC)を選定。ci-setup.md「今後の課題」1点目
  「実際のコミット後、course-set-pashaと同様GitHub Actions実行結果を確認する」に対応し、
  `mcp__github__actions_list`(list_workflow_runs、read-only)でフェーズ続き335push後の
  `.github/workflows/kura-pasha-tests.yml`実行結果を確認したところ、該当run(run_number 234、
  head_sha `d96e63a`)が`status: completed`・`conclusion: success`であることを確認した。
  コード変更なし、ドキュメントのみの更新(ci-setup.md「今後の課題」節に本確認結果を追記)。
  既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)334件・
  `python3 -I prototype/run_all_tests.py`26ファイル・schema検証(`python3 -I
  schema/validate_test_cases.py`)32件を再実行し、いずれも変更なしでパス(回帰なし)。実
  LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行って
  いない。承認が必要な新規アクションは今回発生していない(2026-11-08 08:00 UTC記載の
  運営方針確認は前回オーナーへの直接プッシュ通知〈2026-11-26 18:00 UTC〉から約7時間・
  24時間未満かつ状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに
  追記する)。
  次回候補: (1)usage_counter/workshopの利用者内訳記録は実運用データが無く必要性未確認の
  ため継続保留。(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture
  共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから
  得られた場合はその着手を最優先。(3)他venture・アイデア領域の前進。

- フェーズ続き337(2026-11-27 09:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き336・2026-11-27 01:00 UTC、約8時間)を選定。フェーズ続き336
  次回候補(1)(2)はいずれも運営方針判断待ち・実運用データ不足で継続保留のままのため、
  新たな未承認前提を積み増す机上設計の追加は見送り、既存実装の健全性確認のみに限定した。
  既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)334件・
  schema検証(`python3 -I schema/validate_test_cases.py`)32件を再実行し、いずれも変更なし
  でパス(回帰なし)。実LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdへの新規承認依頼はなし(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-26 18:00 UTC〉から約15時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)usage_counter/workshopの利用者内訳記録は実運用データが無く必要性未確認の
  ため継続保留。(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture
  共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから
  得られた場合はその着手を最優先。(3)他venture・アイデア領域の前進。


- フェーズ続き338(2026-11-27 16:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き337・2026-11-27 09:00 UTC)を選定。フェーズ続き336・337次回候補(1)(2)
  はいずれも運営方針判断待ち・実運用データ不足で継続保留のままのため、既存ドキュメントの
  陳腐化チェックを行った。data-retention-policy.mdの「前提の整理」節が「tech-stack.md相当の
  設計文書が本venture未作成」「サーバー側に永続保存するコレクションは`user_profile`・
  `usage_counter`の2種類のみ」という前提に基づいていたが、tech-stack.mdはフェーズ91
  (2026-09-12)に新規作成済みで、実際のコレクションは`craftsman_workshop`(契約・課金フィールド
  一式)を含む3種類であることを発見した。data-retention-policy.md自身の「残課題」節もこの
  整合確認を「tech-stack.md新規作成時に行う」次回候補として挙げていたにもかかわらず、作成から
  本訂正まで約2ヶ月半陳腐化したまま放置されていた。「前提の整理」節・保存期間ポリシー表を
  訂正し、`craftsman_workshop`(保存期間ポリシーの判定材料である`subscription_status`自体を
  保持するコレクション)を保存期間ポリシーの対象に追加、残課題節に対応済み注記と新たな次回候補
  (member側固有の削除候補化論点)を追記した。ドキュメントのみの更新でコード変更なし。既存
  テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)334件・schema検証
  (`python3 -I schema/validate_test_cases.py`)32件を再実行し、いずれも変更なしでパス
  (回帰なし)。実LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.mdへの
  新規承認依頼はなし(2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ
  通知〈2026-11-26 18:00 UTC〉から約22時間・24時間未満かつ状況不変のため、本時刻は再通知を
  見送り状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)usage_counter/workshopの利用者内訳記録は実運用データが無く必要性未確認の
  ため継続保留。(2)`craftsman_workshop.member_user_ids`(非契約者メンバー)の削除候補化・
  最終確認フローはdata-retention-policy.md本フェーズ訂正時点でも未検討のまま残っており、
  downgrade-excess-member-handling-design.md・member-retention-notice-design.mdの既存整理
  との関係整理が次回候補。(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま
  7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナー
  から得られた場合はその着手を最優先。(4)他venture・アイデア領域の前進。

- フェーズ続き339(2026-11-28 00:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き338・2026-11-27 16:00 UTC)を選定。フェーズ続き338次回候補(2)
  「`craftsman_workshop.member_user_ids`(非契約者メンバー)の削除候補化・最終確認フロー」
  に対応した。data-retention-policy.mdに新節「非契約者メンバー除外時の保存期間論点」を
  追加し、複数職人プランからのダウングレード時に猶予期間経過後デフォルトルールで解除
  される非契約者メンバーについて、(1)解除は`craftsman_workshop`解約とは独立したイベント
  であり既存の「workshop解約起点1年保有」トリガーでは捕捉できないこと、(2)解除時に
  `user_profile/{user_id}.workshop_id`をクリアする処理が downgrade-excess-member-handling-
  design.md側の都度チェック実装に未定義のまま残っていたこと、を発見し、workshop_idクリアを
  新たな削除候補化起点とする方針を確定した。downgrade-excess-member-handling-design.md
  「4. 未検証・残課題」にも、都度チェック実装時にworkshop_idをnull化すべき旨を追記し
  相互参照とした。いずれもドキュメントのみの更新で実コードは未着手(都度チェック処理
  自体の実装とあわせて行う次回候補)。既存テスト(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)334件・schema検証(`python3 -I schema/validate_test_cases.py`)
  32件を再実行し、いずれも変更なしでパス(回帰なし)。実LINE/Stripe/GCP/Firestore API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規
  アクションは今回発生していないためpending-approval.mdへの新規承認依頼はなし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  〈2026-11-27 18:00 UTC〉から約6時間・24時間未満かつ状況不変のため、本時刻は再通知を
  見送り状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)上記で確定した`user_profile.workshop_id`クリア処理・1年後の削除候補化
  洗い出しロジックの実コード化(`pending_member_reduction_effective_at`都度チェック実装と
  あわせて行う)。(2)usage_counter/workshopの利用者内訳記録は実運用データが無く必要性
  未確認のため継続保留。(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま
  7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナー
  から得られた場合はその着手を最優先。(4)他venture・アイデア領域の前進。

- フェーズ続き340(2026-11-28 08:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き339・2026-11-28 00:00 UTC)を選定。フェーズ続き339次回候補(1)
  「`user_profile.workshop_id`クリア処理・1年後の削除候補化洗い出しロジックの実コード化」
  のうちworkshop_idクリア部分を実装した。`UserProfileStoreProtocol`へ`unlink(user_id)`を
  追加し(`InMemoryUserProfileStore.unlink`・`FirestoreUserProfileProvider.unlink`の両方に
  実装)、`check_and_apply_pending_member_reduction`に任意の`user_profile_store`引数を
  追加して、縮小によって実際に除外されたuser_id全員のworkshop_idをあわせてnull化する
  ようにした。`process_generation_request`からの呼び出しを新引数付きに更新し、
  downgrade-excess-member-handling-design.md「4. 未検証・残課題」・data-retention-policy.md
  「非契約者メンバー除外時の保存期間論点」の両方に対応済み注記を追記した。新規テスト6件
  (prototype/test_usage_counter_workshop.py 2件・prototype/test_firestore_user_profile_
  adapter.py 3件・既存test_process_generation_request_raises_for_member_removed_in_same_
  callへの追加assertion1件)を追加。既存テスト(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)334件→337件(新規3件)・`python3 -I prototype/run_all_tests.py`
  26ファイル・schema検証(`python3 -I schema/validate_test_cases.py`)32件いずれもパス
  (回帰なし)。実LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdへの新規承認依頼はなし(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-27 18:00 UTC〉から約14時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)`workshop_id`がnullになったuser_profileを1年後に削除候補として洗い出す
  バッチ・都度チェックロジックの具体的な実装(data-retention-policy.md「未着手・次回候補」
  参照、既存の解約起点1年保有フローとの共通化可否を含む)。(2)usage_counter/workshopの
  利用者内訳記録は実運用データが無く必要性未確認のため継続保留。(3)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。(4)他venture・
  アイデア領域の前進。

- フェーズ続き341(2026-11-28 15:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き340・2026-11-28 08:00 UTC)を選定。フェーズ続き340次回候補(1)
  「`workshop_id`がnullになったuser_profileを1年後に削除候補として洗い出すロジック」を
  実コード化した。`UserProfileStoreProtocol.unlink`に`unlinked_at`引数を追加して除外時刻を
  記録できるようにし(`InMemoryUserProfileStore`・`FirestoreUserProfileProvider`両方、
  再リンク時は`link()`でクリア)、新規モジュール`member_user_profile_deletion_candidate.
  list_member_deletion_candidates()`(既存`deletion_candidate.py`のworkshop版と対になる
  user_profile版、RETENTION_DAYS定数は共通利用)を追加した。`check_and_apply_pending_
  member_reduction`の`unlink()`呼び出しに`unlinked_at=now`を渡すよう配線し、詳細設計は
  新規作成のmember-user-profile-deletion-candidate-design.mdに記録、data-retention-
  policy.md・downgrade-excess-member-handling-design.md・INDEX.mdの該当箇所へ対応済み
  注記・相互参照を追記した。新規テスト10件(test_usage_counter_workshop.py 2件・
  test_firestore_user_profile_adapter.py 4件・test_member_user_profile_deletion_
  candidate.py新規ファイル6件)を追加。既存テスト(`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`)337件→347件(新規10件)・`python3 -I prototype/run_all_tests.py`
  26→27ファイル(新規モジュールのテストファイル追加分)・schema検証(`python3 -I
  schema/validate_test_cases.py`)32件いずれもパス(回帰なし)。実LINE/Stripe/GCP/Firestore
  API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規
  アクションは今回発生していないためpending-approval.mdへの新規承認依頼はなし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  〈2026-11-27 18:00 UTC〉から約21時間・24時間未満かつ状況不変のため、本時刻は再通知を
  見送り状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)`list_member_deletion_candidates()`を日次バッチ(daily-scheduler-
  design.md)へ配線し、最終確認通知(deletion_candidate_final_confirmation.py相当)へ
  つなげる処理(member-user-profile-deletion-candidate-design.md5節参照)。
  (2)usage_counter/workshopの利用者内訳記録は実運用データが無く必要性未確認のため継続
  保留。(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の
  最大のボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先。(4)他venture・アイデア領域の前進。

- フェーズ続き342(2026-11-28 22:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き341・2026-11-28 15:00 UTC)を選定。フェーズ続き341次回候補(1)
  「`list_member_deletion_candidates()`を日次バッチへ配線し最終確認通知へつなげる処理」を
  実コード化した。新規モジュール`member_deletion_candidate_final_confirmation.py`
  (workshop版`deletion_candidate_final_confirmation.py`の経路判定`route_deletion_
  candidate_confirmation()`・連絡不能理由コードはそのまま再import、削除候補が最初から
  user_id単位のため送信先解決の手順自体が不要という差分のみ)を追加し、
  `UserProfileStoreProtocol`に`get/set_member_deletion_confirmation_sent_at`・
  `get/set_member_deletion_confirmation_unreachable_at`・`_unreachable_reason`を追加
  (`InMemoryUserProfileStore`・`FirestoreUserProfileProvider`両方に実装)。
  `daily_scheduler.run_daily_workshop_checks()`から`run_due_member_deletion_candidate_
  final_confirmations()`を呼び出す配線を追加し(`RunDailyWorkshopChecksResult`に
  フィールド追加)、詳細設計はmember-user-profile-deletion-candidate-design.md5節に
  追記した。作業中、test_usage_counter_workshop.pyの既存テスト3件(フェーズ続き340・341で
  追加済みのunlinked_at関連テスト`test_pending_reduction_records_unlinked_at_for_
  removed_members`等)が`__main__`の呼び出しリストから漏れており、`python3
  test_usage_counter_workshop.py`実行時には一度も実行されていなかった陳腐化(隠れた
  テスト未実行)を発見・是正した(呼び出しリストへの追加のみ、テスト本体に変更なし)。
  新規テストファイル1件(test_member_deletion_candidate_final_confirmation.py)・新規
  テスト追加(test_usage_counter_workshop.py 4件、test_firestore_user_profile_
  adapter.py 2件、test_daily_scheduler.py 1件)。既存テスト(`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`)347件→362件・`python3 -I prototype/
  run_all_tests.py`27→28ファイル・schema検証(`python3 -I schema/validate_test_
  cases.py`)32件いずれもパス(回帰なし、__main__リスト修正後の3件含め全件再確認済み)。
  実LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は一切
  行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.md
  への新規承認依頼はなし(2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接
  プッシュ通知〈2026-11-28 18:00 UTC〉から約4時間・24時間未満かつ状況不変のため、本時刻は
  再通知を見送り状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)代替のメール経路(LINEブロック済みの場合の代替送達手段)は他venture共通の
  未着手課題のため継続保留。(2)実Firestore接続・実データでの`all_unlinked_user_ids`の
  挙動確認はオーナー承認待ちの範囲のため未着手。(3)他ventureの check()/PASS/FAILパターン
  テストファイルについても、本フェーズで見つかった「`__main__`呼び出しリストからの漏れ」
  という陳腐化パターン(終了コード欠落とは別種)がないか横断確認する余地がある(本venture
  分は是正済み)。(4)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま
  7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先。(5)他venture・アイデア領域の前進。

- フェーズ続き343(2026-11-29 05:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き342・2026-11-28 22:00 UTC)を選定。フェーズ続き342次回候補(3)
  「他ventureのcheck()/PASS/FAILパターンテストファイルについても、`__main__`呼び出し
  リストからの漏れという陳腐化パターンがないか横断確認する」に対応するため、7venture
  全181 test_*.pyファイルを対象に、ファイル内で定義された`test_`関数名と`if __name__ ==
  "__main__":`ブロック内で実際に呼び出されている関数名を機械的に比較するスクリプトで
  棚卸しした。結果、本venture(kura-pasha)自身に残存が見つかった
  (`test_cloud_function_webhook.py`22件、`test_stripe_webhook.py`2件、
  `test_usage_counter_workshop.py`2件、計26件の定義済みテストが`python3
  test_*.py`直接実行時には一度も実行されていなかった)ため、本フェーズではこの3ファイルの
  是正を実施した(他venture分、特にoshien-pashaの`test_itinerary_draft_postprocessor.py`
  9件は、本venture選定ターンの範囲外のため是正せず次回候補として記録する)。是正は
  `__main__`ブロックの呼び出しリストを、ファイル内の関数定義順と完全一致する形で再生成する
  方式で行った(手動での抜け漏れ再発を防ぐため)。
  是正後に実行した結果、新たに実行されるようになった`test_cloud_function_webhook.py`内の
  `test_process_message_event_memo_processing_request_falls_through_and_appends_
  followup_hint`が実際にFAILすることを発見した。原因を追跡し、本物の陳腐化バグ(テスト
  フィクスチャ側)であることを特定した: 共有フィクスチャ`_linked_contractor_event()`は
  フェーズ69作成時のコメントで「生涯最初の生成完了時のトライアル終了通知・上限接近通知の
  便乗付記がFAQ折り返し文言判定のテストへ混入しないよう、既にトライアル生成実績ありの
  状態にしておく」という対策(`set_trial_generation_used`)を講じていたが、その後
  first-generation-self-check-notification-design.md(フェーズ178設計・フェーズ179実装)で
  追加された「workshop最初のstatus=generated成功時のみ付記される確認案内」
  (FIRST_GENERATION_NOTICE_MESSAGE、FAQ折り返し文言よりも後に連結される)は当時存在せず
  対策対象外だったため、本フィクスチャを使う全テストで同種の便乗付記が未対応のまま残って
  いた。このため`result.reply_text.endswith(MEMO_PROCESSING_FAQ_FOLLOWUP_HINT)`という
  末尾一致判定が、実際には末尾がFIRST_GENERATION_NOTICE_MESSAGEになるため常にFalseと
  なる欠陥を抱えていたが、フェーズ続き342是正までこのテスト自体が`__main__`から漏れて
  一度も実行されておらず、欠陥は長期間未発覚だった。是正として`_linked_contractor_event()`
  に`workshops.set_first_generation_notice_sent("W_LINKED")`を追加し、既存の
  `set_trial_generation_used`と同じ考え方で本フィクスチャを「既にonboarding済みの
  workshop」として一貫させた(design.md等のコード本体側の変更は不要、テストフィクスチャの
  是正のみ)。既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)
  362件(件数変更なし、unittest discoverは元々`__main__`リストに依存せず全件実行していた
  ため)・`python3 -I prototype/run_all_tests.py`28ファイルいずれもパス(是正前は
  `test_cloud_function_webhook.py`が今回新たに実行されるようになったテストの一部でFAILし、
  是正後に全件OKへ回帰)・schema検証(`python3 -I schema/validate_test_cases.py`)32件
  いずれもパス。実LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdへの新規承認依頼はなし(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-28 18:00 UTC〉から約11時間・24時間未満かつ
  状況不変のため、本時刻は再通知を見送り状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)oshien-pashaの`test_itinerary_draft_postprocessor.py`に残る同種の
  `__main__`呼び出し漏れ9件(本棚卸しで発見、本venture選定ターンの範囲外のため未着手)の
  是正をoshien-pasha選定時に優先対応。(2)代替のメール経路(LINEブロック済みの場合の
  代替送達手段)は他venture共通の未着手課題のため継続保留。(3)実Firestore接続・実データでの
  `all_unlinked_user_ids`の挙動確認はオーナー承認待ちの範囲のため未着手。(4)2026-11-08
  08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして
  残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。
  (5)他venture・アイデア領域の前進。

- フェーズ続き344(2026-11-29 12:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き343・2026-11-29 05:00 UTC)を選定。フェーズ続き343次回候補(1)は
  oshien-pasha選定時に対応すべき項目のため本フェーズの対象外、(2)(3)はオーナー承認・
  実運用データ待ちで継続保留のため、本venture固有の既存ドキュメントの陳腐化点検を実施した。
  INDEX.md「LINE連携・会員/職人まわり」節のcraftsman-profile-collection-design.md注記が
  「モックスクリプトのみ未着手」のままだったが、craftsman-profile-collection-design.md
  4節(残課題)を確認したところ、該当のステップ1・2モックスクリプトはフェーズ続き320で
  `step1-2-linking-and-profile-collection-mock-script.md`として既に対応済み(作成日
  2026-11-20 17:00 UTC)であり、INDEX.mdの注記が陳腐化していたことを発見・是正した
  (INDEX.md側のみの記載修正、design.md・コード本体の変更は不要)。既存テスト
  (`python3 -I prototype/run_all_tests.py`)28ファイル・schema検証
  (`python3 -I schema/validate_test_cases.py`)32件いずれもパス(回帰なし、ドキュメントのみの
  変更のため当然の結果)。実LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdへの新規承認依頼はなし(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-11-28 18:00 UTC〉から約18時間・24時間未満のため、
  本時刻は再通知を見送り状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)oshien-pashaの`test_itinerary_draft_postprocessor.py`に残る
  `__main__`呼び出し漏れ9件(フェーズ続き343発見分、oshien-pasha選定時に優先対応)。
  (2)代替のメール経路(LINEブロック済みの場合の代替送達手段)は他venture共通の未着手課題の
  ため継続保留。(3)実Firestore接続・実データでの`all_unlinked_user_ids`の挙動確認は
  オーナー承認待ちの範囲のため未着手。(4)INDEX.md他節(事業・市場/LLM・チャットボット/
  課金・Stripe/インフラ・運用/顧客向け文面・法務)についても同種の陳腐化記載がないか
  横断点検する余地がある(本フェーズはLINE連携・会員/職人まわり節のみ点検)。(5)2026-11-08
  08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして
  残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。
  (6)他venture・アイデア領域の前進。

- フェーズ続き345(2026-11-29 19:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き344・2026-11-29 12:00 UTC)を選定。フェーズ続き344次回候補(4)
  「INDEX.md他節(事業・市場/LLM・チャットボット/課金・Stripe/インフラ・運用/顧客向け文面・
  法務)の横断点検」のうち、まず「事業・市場」節配下7ファイル(market-research.md・
  mvp-flow-draft.md・pricing-plan.md・unit-economics-estimate.md・support-cost-estimate.md・
  support-cost-selfservice-reduction.md・billing-budget-cap-safeguard-design.md等)と
  「課金・Stripe」節の一部(cross-venture-support-cost-comparison.md・cross-venture-
  support-selfservice-reduction-comparison.md)の「残課題」「今後の課題」「未検討事項」節を
  読み直した。billing-budget-cap-safeguard-design.mdの2026-11-16 20:00 UTC追記
  (フェーズ続き311「残る横展開先はoshien-pashaのみ」)自体が、書かれた時点で既に陳腐化
  していたことを発見した。oshien-pasha/launch-readiness-checklist.mdを確認したところ、
  同venture側の数値閾値付き運用手順反映は「フェーズ133(2026-11-16 08:00 UTC定例更新)」で
  完了済みであり、これは本venture側の追記(2026-11-16 20:00 UTC)より12時間早い。つまり
  当該追記が書かれた瞬間には既に7venture全ての横展開が完了していたにもかかわらず、本
  venture側ではその事実を把握できていなかった。billing-budget-cap-safeguard-design.mdに
  再訂正の追記を加え、是正した(是正不要と判定した他ファイルはドキュメントのみの確認作業
  でコード変更なし)。既存テスト(`python3 -I prototype/run_all_tests.py`)28ファイル・
  schema検証(`python3 -I schema/validate_test_cases.py`)32件いずれもパス(回帰なし、
  ドキュメントのみの変更のため当然の結果)。実LINE/Stripe/GCP/Firestore API接続・支払い・
  アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回
  発生していないためpending-approval.mdへの新規承認依頼はなし(2026-11-08 08:00 UTC記載の
  運営方針確認は前回オーナーへの直接プッシュ通知〈2026-11-28 18:00 UTC〉から約25時間が
  経過したが、直近〈2026-11-29 18:00 UTC〉に再通知済みのため、本時刻の再通知は見送り
  状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)INDEX.md横断点検の残り(LLM・チャットボット/インフラ・運用/顧客向け文面・
  法務の各節、および課金・Stripe節の残り大部分)を継続する。(2)oshien-pashaの
  `test_itinerary_draft_postprocessor.py`の`__main__`呼び出し漏れ9件(フェーズ続き343
  発見分、oshien-pasha選定時に優先対応、本フェーズでは未着手)。(3)代替のメール経路・
  (4)実Firestore接続確認はオーナー承認待ちの範囲のため未着手。(5)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。(6)他venture・
  アイデア領域の前進。

- フェーズ続き346(2026-11-30 02:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き345・2026-11-29 19:00 UTC)を選定。フェーズ続き345次回候補(1)
  「INDEX.md横断点検の残り(LLM・チャットボット/インフラ・運用/顧客向け文面・法務の各節、
  および課金・Stripe節の残り大部分)」のうち、まず「LLM・チャットボット」節配下15ファイルの
  「残課題」「今後の課題」「未検証の仮説」節を読み直した。このうち
  first-generation-self-check-notification-design.md 5節に残っていた「実装自体は本フェーズ
  では行わず、次フェーズ以降の課題とする」という記載が、実際にはフェーズ179で
  `WorkshopStoreProtocol`への2メソッド追加・`process_memo_event()`への配線・統合テスト
  追加まで完了済み(`prototype/cloud_function_webhook.py`・`firestore_workshop_adapter.py`・
  `test_cloud_function_webhook.py`で実装済みを確認)であるにもかかわらず陳腐化したまま
  残っていたことを発見・是正した(他14ファイルは是正不要、ドキュメントのみの変更で
  コード変更なし)。既存テスト(`python3 -I prototype/run_all_tests.py`)28ファイル・
  schema検証(`python3 -I schema/validate_test_cases.py`)32件いずれもパス(回帰なし)。
  あわせてideas.mdに新規アイデア2件を追加した(株式会社ネオウィング運営ECサイト
  「Neowing」への不正アクセスによるクレジットカード情報漏えい〈2026年11月11日公表、
  対象期間2026年11月9日12時〜11月11日17時、最大285件〉対応「ネオウィングのぞかれパシャっと」、
  インテリア雑貨ブランド「KEYUCA」運営元・河淳株式会社の受注システム委託先サーバーへの
  不正アクセスによる個人情報漏えい〈2026年11月11日第2報、最大77,105件、クレジットカード
  情報は対象外〉対応「ケユカのぞかれパシャっと」、いずれも小規模・自動起業可能、WebSearchで
  複数報道を確認のうえideas.md内検索で重複なし初出確認済み)。投資版presentations追記は
  見送り(いずれも単一チャット/フォームとLLM APIで完結する一次診断規模のため)。実LLM/LINE/
  Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  承認が必要な新規アクションは今回発生していないためpending-approval.mdへの新規承認依頼は
  なし(2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  〈2026-11-29 18:00 UTC〉から約8時間・24時間未満かつ状況不変のため、本時刻は再通知を
  見送り状況記録のみpending-approval.mdに追記する)。
  次回候補: (1)INDEX.md横断点検の残り(インフラ・運用/顧客向け文面・法務の各節、および
  課金・Stripe節の残り大部分)を継続する。(2)oshien-pashaの
  `test_itinerary_draft_postprocessor.py`の`__main__`呼び出し漏れ9件(フェーズ続き343
  発見分、oshien-pasha選定時に優先対応、本フェーズでは未着手)。(3)代替のメール経路・
  (4)実Firestore接続確認はオーナー承認待ちの範囲のため未着手。(5)2026-11-08 08:00 UTC
  記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。(6)他venture・
  アイデア領域の前進。

- フェーズ続き347(2026-11-30 10:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き346・2026-11-30 02:00 UTC)を選定。フェーズ続き346次回候補(1)
  「INDEX.md横断点検の残り(インフラ・運用/顧客向け文面・法務の各節、および課金・Stripe節の
  残り大部分)」のうち、まず「課金・Stripe」節の一部(checkout-initiation-flow-design.md・
  stripe-webhook-checkout-completed-design.md・subscription-billing-data-model-design.md・
  subscription-plan-sync-design.md・portal-session-provider-design.mdの5ファイル)の
  「残課題」「未検証・残課題」「今後の課題」節を読み直した。このうち
  stripe-webhook-checkout-completed-design.md 4節に残っていた「`invoice.payment_failed`/
  `invoice.payment_succeeded`(決済失敗ダニング)への対応は...引き続き別途設計する」という
  記載が、実際にはフェーズ56でpayment-failure-dunning-design.mdとして設計済み、かつ
  `prototype/stripe_webhook.py`の`handle_invoice_payment_failed()`/
  `handle_invoice_payment_succeeded()`・`receive_stripe_webhook()`への配線まで
  実装済み(`test_stripe_webhook.py`で検証済み)であるにもかかわらず陳腐化したまま
  残っていたことを発見・是正した(他4ファイルは是正不要、ドキュメントのみの変更で
  コード変更なし)。既存テスト(`python3 -I prototype/run_all_tests.py`)28ファイル・
  schema検証(`python3 -I schema/validate_test_cases.py`)32件いずれもパス(回帰なし)。
  あわせてideas.mdに新規アイデア1件を追加した(KDDIが2026年10月16日に発表した
  「auひかり」の料金改定〈対象プラン月額330円引き上げ、改定日2027年1月1日、年間負担増
  3,960円、解約金免除は2026年11月1日〜2027年1月31日申し出・2027年2月28日までの手続き
  完了が条件〉対応「エーユーひかりねあがりパシャっと」、小規模・自動起業可能、au公式
  お知らせページ・週刊アスキー等複数の独立した情報源で改定内容が一致することを確認した
  うえideas.md内検索で重複なし初出確認済み)。投資版presentations追記は見送り(単一
  チャット/フォームとLLM APIで完結する一次診断規模のため)。実LLM/LINE/Stripe/GCP/
  Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が
  必要な新規アクションは今回発生していないためpending-approval.mdへの新規承認依頼はなし
  (2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知〈2026-11-29
  18:00 UTC〉から約16時間・24時間未満のため、本時刻は再通知を見送り状況記録のみ
  pending-approval.mdに追記する)。
  次回候補: (1)INDEX.md横断点検の残り(課金・Stripe節の残り大部分、インフラ・運用/
  顧客向け文面・法務の各節)を継続する。(2)oshien-pashaの
  `test_itinerary_draft_postprocessor.py`の`__main__`呼び出し漏れ9件(フェーズ続き343
  発見分、本フェーズでも未着手)。(3)代替のメール経路・(4)実Firestore接続確認は
  オーナー承認待ちの範囲のため未着手。(5)2026-11-08 08:00 UTC記載の運営方針確認が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。(6)他venture・
  アイデア領域の前進。

- フェーズ続き348(2026-11-30 18:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き347・2026-11-30 10:00 UTC)を選定。フェーズ続き347次回候補(1)
  「INDEX.md横断点検の残り(課金・Stripe節の残り大部分)」のうち、続く5ファイル
  (stripe-webhook-tolerance-seconds-cross-venture-survey.md・
  stripe-event-idempotency-design.md・stripe-event-id-store-firestore-adapter-design.md・
  checkout-session-completed-plan-event-order-guard-design.md・
  subscription-status-event-order-guard-design.md)、続けてsubscription-updated-event-
  order-guard-design.md・subscription-canceled-webhook-design.md・
  subscription-canceled-immediate-block-design.md・subscription-cancellation-flow-
  design.md・subscription-cancellation-notification-design.mdの「残課題」「未検証・残課題」
  節を読み直した。このうちsubscription-canceled-webhook-design.md(フェーズ53作成)
  4節に残っていた3件の陳腐化記載(a. `invoice.payment_failed`/`invoice.payment_succeeded`
  〈決済失敗ダニング〉対応後の`"past_due"`一律ブロック見直しが未着手との記載
  →実際はフェーズ56〈payment-failure-dunning-design.md〉で猶予期間つき扱いへ見直し済み、
  b. `customer.subscription.deleted`受信時の契約者向け解約完了案内送信が未設計との記載
  →実際は直後のフェーズ54〈subscription-cancellation-notification-design.md〉で設計・
  実装済み、c. イベントID〈event.id〉べき等性チェックを当面省略したとの記載
  →実際はフェーズ77〈stripe-event-idempotency-design.md〉で`customer.subscription.deleted`
  含む全イベント種別についてエントリポイント層での一括判定として実装済み)を発見し、
  いずれも「(解消済み フェーズXX: ...)」形式で訂正した(他9ファイルは是正不要、
  ドキュメントのみの変更でコード変更なし)。既存テスト
  (`python3 -I prototype/run_all_tests.py`)28ファイル・schema検証
  (`python3 -I schema/validate_test_cases.py`)32件いずれもパス(回帰なし)。あわせて
  ideas.mdに新規アイデア1件を追加した(株式会社Shippio運営「Shippio Platform」への
  不正アクセス〈2026年11月4日第一報・11月16日追加公表、不正ダウンロード書類約1,300件・
  不正チームアカウント/API認証情報作成約1,100チーム〉対応、貿易実務担当者向け
  「シッピオのぞかれパシャっと」、小規模・自動起業可能、ideas.md内検索で重複なし初出
  確認済み)。投資版presentations追記は見送り(単一チャット/フォームとLLM APIで完結する
  一次診断規模のため)。実LLM/LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。本時刻は前回オーナーへの直接プッシュ通知
  (2026-11-29 18:00 UTC)からちょうど24時間経過のため、2026-11-08 08:00 UTC記載の
  運営方針確認(7venture共通、実GCPプロジェクト・Firestore・Stripeアカウント・LINE公式
  アカウント等の実アカウント作成が未承認のまま最大のボトルネックとして残っている件)を
  改めてプッシュ通知で再通知した(リポジトリ内記載のみでの承認済みとみなした実行は
  行っていない)。
  次回候補: (1)INDEX.md横断点検の残り(課金・Stripe節の残り大部分〈約13ファイル〉、
  インフラ・運用/顧客向け文面・法務の各節)を継続する。(2)oshien-pashaの
  `test_itinerary_draft_postprocessor.py`の`__main__`呼び出し漏れ9件(フェーズ続き343
  発見分、本フェーズでも未着手)。(3)代替のメール経路・(4)実Firestore接続確認は
  オーナー承認待ちの範囲のため未着手。(5)2026-11-08 08:00 UTC記載の運営方針確認が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。(6)他venture・
  アイデア領域の前進。

- フェーズ続き349(2026-12-01 01:00 UTC定例更新): 7venture中最も更新が止まっていた本venture
  (前回最終更新フェーズ続き348・2026-11-30 18:00 UTC)を選定。フェーズ続き348次回候補(1)
  「INDEX.md横断点検の残り(課金・Stripe節の残り大部分〈約13ファイル〉)」のうち、続く5ファイル
  (subscription-cancellation-scheduled-notification-design.md・payment-failure-dunning-
  design.md・payment-failure-reminder-scheduler-design.md・payment-failure-state-clear-on-
  subscription-deleted-design.md・payment-suspension-owner-notification-design.md)の
  「残課題」「次の課題」節を読み直した。このうちsubscription-cancellation-scheduled-
  notification-design.md(フェーズ55作成)4節・7節に残っていた「本ventureは決済失敗ダニング
  相当の設計自体が無いため、course-set-pashaフェーズ157の`is_currently_suspended`ガードは
  対象外」という記載が、本フェーズ(55)の1フェーズ後にあたるフェーズ56
  (payment-failure-dunning-design.md)で決済失敗ダニング機能(`is_payment_suspended()`等)が
  正式に実装済みであるにもかかわらずドキュメント側が未反映のまま陳腐化して残っていたことを
  発見した。他4ファイルは是正不要(確認済み記載どおり)。本件は単純な記載訂正に留めず、
  course-set-pashaフェーズ157の`is_currently_suspended`ガードを本venture向けに翻案し実装した
  (決済失敗の猶予期間超過で既に生成が制限モード中の契約者が解約予約を行った場合、「引き続き
  ご利用いただけます」という従来の文言が事実と矛盾するため)。
  `subscription_cancellation_notification.py`の`render_subscription_cancellation_scheduled_
  message()`に`is_currently_suspended: bool = False`引数を追加して文言を差し替え、
  `handle_subscription_cancellation_update()`に`now`引数を追加して
  `usage_counter_workshop.is_payment_suspended()`で都度判定して渡す配線とし、
  `stripe_webhook.py`の`handle_customer_subscription_updated()`から既存の`event_time`を
  `now`として渡すよう結線した(新規の状態保存は行わず、既存の`payment_failure_detected_at`を
  都度判定する既存方針を踏襲)。design.md該当箇所は「(解消済み フェーズ続き349: ...)」形式で
  訂正した。テスト8件追加(`render_subscription_cancellation_scheduled_message()`のデフォルト
  /制限モード時の文言切替2件、`handle_subscription_cancellation_update()`の`now`省略時・
  制限モード中・猶予期間内・rescheduled側が制限モードを無視する4件、既存2件分の呼び出し
  互換確認を含む)。既存テスト(`python3 -I prototype/run_all_tests.py`)28ファイル・
  schema検証(`python3 -I schema/validate_test_cases.py`)32件に新規テスト8件を含め全件パス
  (回帰なし)。実LLM/LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。あわせてideas.mdに新規アイデア2件を追加した(三菱UFJフィナンシャル・
  グループ各社〈三菱UFJ銀行・三菱UFJ信託銀行・三菱UFJ eスマート証券・三菱UFJモルガン・
  スタンレー証券・ウェルスナビ〉が2026年11月18日に公表した委託先プレイド「KARTE」経由の
  不正アクセス対応「エムユーエフジーのぞかれパシャっと」、日本郵便が2026年10月9日発表した
  国際郵便料金等改定〈2027年2月1日実施〉対応・越境EC出品者向け発送コスト増加額試算
  「こくさいゆうびんねあがりパシャっと」、いずれも小規模・自動起業可能、WebSearchで実在確認の
  うえideas.md内検索で重複なし初出確認済み。検討したノジマ・アイスタイル・ニトリ・アサヒ
  グループHD・積水ハウスは既出重複または年表示誤認〈2023・2025年の事案〉のため見送った)。
  投資版presentations追記は見送り(いずれも単一チャット/フォームとLLM APIで完結する一次
  診断・試算規模のため)。本時刻は前回オーナーへの直接プッシュ通知(2026-11-30 18:00 UTC)から
  約7時間・24時間未満のため、2026-11-08 08:00 UTC記載の運営方針確認(7venture共通、実GCP
  プロジェクト・Firestore・Stripeアカウント・LINE公式アカウント等の実アカウント作成が未承認の
  まま最大のボトルネックとして残っている件)の再通知は見送り、状況記録のみpending-approval.md
  に追記する(リポジトリ内記載のみでの承認済みとみなした実行は行っていない)。
  次回候補: (1)INDEX.md横断点検の残り(課金・Stripe節の残り大部分〈約8ファイル:
  blocked-but-billing-detection-design.md・blocked-but-billing-owner-notification-design.md・
  downgrade-excess-member-handling-design.md・member-retention-notice-design.md・
  trial-end-condition-design.md・trial-end-notification-design.md・unfollow-billing-faq.md・
  line-price-revision-2026-check.md〉、インフラ・運用/顧客向け文面・法務の各節)を継続する。
  (2)oshien-pashaの`test_itinerary_draft_postprocessor.py`の`__main__`呼び出し漏れ9件
  (フェーズ続き343発見分、本フェーズでも未着手)。(3)代替のメール経路・(4)実Firestore接続
  確認はオーナー承認待ちの範囲のため未着手。(5)2026-11-08 08:00 UTC記載の運営方針確認が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。(6)他venture・
  アイデア領域の前進。

- フェーズ続き350(2026-12-01 08:00 UTC定例更新): フェーズ続き349次回候補(1)の
  「INDEX.md横断点検の残り(課金・Stripe節の残り大部分〈約8ファイル〉)」のうち、
  今回は3ファイル(blocked-but-billing-detection-design.md・blocked-but-billing-owner-
  notification-design.md・trial-end-condition-design.md)を読み直し、フェーズ349で
  発見した「`is_currently_suspended`/`is_payment_suspended()`相当の制限モードと矛盾する
  文言・記載が残っていないか」の観点で再点検した。結果、3ファイルいずれも是正不要
  (blocked-but-billing-detection/owner-notification-design.mdは`subscription_status`
  ベースの解約判定のみを扱い制限モードの文言とは独立。trial-end-condition-design.mdは
  「6. 今後の課題」が既に`is_payment_suspended()`実装〈フェーズ56〉を正しく反映済みで、
  唯一残る未解消項目は実Stripe接続〈オーナー承認待ち〉のみ)であることを確認した。
  あわせてline-price-revision-2026-check.mdも読み直したが、既に本venture分の影響評価が
  完了・次回候補はcourse-set-pasha側への横展開のみであることを再確認した(本フェーズでは
  course-set-pasha側の着手はしない、重複対応回避のため着手前に同venture側の最新状況確認が
  必要という既存の申し送りを踏襲)。コード変更は無し(ドキュメントの訂正も不要と判断)。
  実LLM/LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。あわせてideas.mdに新規アイデア2件を追加した(ポイント交換サービス
  「ネットマイル」「すぐたま」運営のウィルズが2026年11月2日公表した不正アクセス
  〈最大約549万人〉対応「ネットマイルのぞかれパシャっと」、ジュピターショップチャンネルが
  2026年11月19日公表したECサイト不正ログイン〈約15,000件〉対応
  「ショップチャンネルのぞかれパシャっと」、いずれも小規模・自動起業可能、WebSearchで実在
  確認のうえideas.md内検索で重複なし初出確認済み)。投資版presentations追記は見送り
  (いずれも単一チャット/フォームとLLM APIで完結する一次診断規模のため)。
  次回候補: (1)INDEX.md横断点検の残り(downgrade-excess-member-handling-design.md・
  member-retention-notice-design.md・trial-end-notification-design.md・
  unfollow-billing-faq.mdの4ファイル、インフラ・運用/顧客向け文面・法務の各節)を継続する。
  (2)oshien-pashaの`test_itinerary_draft_postprocessor.py`の`__main__`呼び出し漏れ9件
  (未着手のまま残存)。(3)line-price-revision-2026-check.mdのcourse-set-pasha側への
  横展開(着手前に同venture最新状況確認が必要)。(4)実Firestore接続確認はオーナー承認待ちの
  範囲のため未着手。(5)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま
  7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先。(6)他venture・アイデア領域の前進。

- フェーズ続き351(2026-12-01 16:00 UTC定例更新): フェーズ続き350次回候補(1)の
  「INDEX.md横断点検の残り4ファイル(downgrade-excess-member-handling-design.md・
  member-retention-notice-design.md・trial-end-notification-design.md・
  unfollow-billing-faq.md)」を読み直した。downgrade-excess-member-handling-design.md・
  trial-end-notification-design.md・unfollow-billing-faq.mdの3ファイルはいずれも
  是正不要(解消済み事項が正しくstrikethrough・追記で反映済み)だったが、
  member-retention-notice-design.md「4. 未検証・残課題」1・2点目に陳腐化記載を発見・
  是正した。1点目「`specified_member_name`と表示名の突き合わせロジックは本ファイルでは
  扱わず次の課題とする」、2点目「縮小ロジック自体は...側でまとめて扱う」はいずれも
  2026-09-07当時(初版作成時点)の記載のまま残っていたが、実際には同日中のフェーズ30
  (2026-09-07 14:02 UTC)でprototype/usage_counter_workshop.pyへ両方とも実装済み
  (`get_member_display_name`による一致判定・`check_and_apply_pending_member_reduction`)
  であることをREADME.md該当フェーズ記載・プロトタイプコード(usage_counter_workshop.py)
  で確認し、「解消」済みである旨に訂正した。ドキュメントのみの訂正でコード変更なし。
  既存テスト(`python3 -m unittest discover -s prototype -p "test_*.py"`)362件・
  schema検証(`python3 schema/validate_test_cases.py`)32件いずれもパス(回帰なし)。
  実LLM/LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。あわせてideas.mdに新規アイデア1件を追加した(プレイド「KARTE」
  不正アクセスとは別件、EPARKリラク&エステの予約管理・顧客管理プラットフォーム
  「PeakManager」への不正アクセス〈2026年7月27日判明、第一報7月31日・第二報9月24日、
  名寄せ後約2,218万レコード、施術申し送りの備考欄に健康状態等要配慮個人情報を含む〉
  対応「ピークマネージャーのぞかれパシャっと」、小規模・自動起業可能、WebSearchで実在
  確認のうえideas.md内検索で重複なし初出確認済み)。投資版presentations追記は見送り
  (単一チャット/フォームとLLM APIで完結する一次診断規模のため)。運営方針確認は
  前回直接通知(2026-11-30 18:00 UTC)から約22時間・24時間未満のため再通知は見送り、
  pending-approval.mdには状況記録のみ追記。
  次回候補: (1)INDEX.md横断点検は上記4ファイルの点検で「課金・Stripe」節・
  「顧客向け文面・法務」節とも一区切りがついたため、次回は他の未点検領域(LINE連携・
  会員/職人まわり節の個別ファイル)へ対象を広げる。(2)oshien-pashaの
  `test_itinerary_draft_postprocessor.py`の`__main__`呼び出し漏れ9件(未着手のまま残存)。
  (3)line-price-revision-2026-check.mdのcourse-set-pasha側への横展開(着手前に同venture
  最新状況確認が必要)。(4)実Firestore接続確認はオーナー承認待ちの範囲のため未着手。
  (5)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大の
  ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた
  場合はその着手を最優先。(6)他venture・アイデア領域の前進。

- フェーズ続き352(2026-12-03 18:00 UTC定例更新。前回最終更新フェーズ続き351・2026-12-01
  16:00 UTCから約50時間経過しており、7venture中最も更新が止まっていた本ventureを選定した。
  なお本定例更新の自動実行自体も前回2026-12-01 22:00 UTCから約44時間の間隔が空いていた)。
  フェーズ続き351次回候補(1)「INDEX.md横断点検の対象をLINE連携・会員/職人まわり節へ拡大」
  に着手し、contractor-transfer系4ファイル(contractor-transfer-design.md・
  contractor-transfer-confirmation-detection-design.md・contractor-transfer-expired-
  notice-design.md・contractor-transfer-non-contractor-message-design.md)と
  requester-personal-info-inclusion-handling-design.mdを読み直した。このうち
  contractor-transfer-design.md(フェーズ35作成)4節の2点目「『契約者からの再確認応答』を
  どう検知するかの具体的なプロンプト設計は未着手のまま残る」という記載が、1フェーズ後の
  フェーズ36(contractor-transfer-confirmation-detection-design.md)で`pending_contractor_
  transfer`一時状態の設計・再確認応答検知プロンプトとして既に実装済みであるにもかかわらず
  未反映のまま陳腐化して残っていたことを発見し、他ファイルの既存箇所と同じ
  strikethrough+追記形式で是正した(ドキュメントのみの訂正、コード変更なし)。他4ファイルは
  是正不要(残課題の記載は現状も正確)であることを確認した。既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)362件・schema検証
  (`python3 -I schema/validate_test_cases.py`)32件いずれもパス(回帰なし)。実LLM/LINE/
  Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  あわせてideas.mdに新規アイデアを追加した(詳細はideas.md本日時参照)。運営方針確認は
  前回オーナーへの直接プッシュ通知(2026-11-30 18:00 UTC)から約3日経過し、かつ本定例更新
  自体に約44時間の空白があったため、本時刻はオーナーへプッシュ通知で状況を共有する
  (pending-approval.md参照)。
  次回候補: (1)INDEX.md横断点検の継続(usage-counter-workshop-key-design.md・
  firestore-usage-counter-provider-adapter-design.md・limit-approaching-notification-
  design.md・workshop-name-owner-notification-display-design.md・deletion-candidate系
  3ファイル・stripe-cancellation-deletion-candidate-trigger-design.mdの計7ファイルは
  未点検のまま残る)。(2)oshien-pashaの`test_itinerary_draft_postprocessor.py`の
  `__main__`呼び出し漏れ9件(未着手のまま残存)。(3)line-price-revision-2026-check.mdの
  course-set-pasha側への横展開(着手前に同venture最新状況確認が必要)。(4)実Firestore
  接続確認はオーナー承認待ちの範囲のため未着手。(5)2026-11-08 08:00 UTC記載の運営方針
  確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。
  (6)他venture・アイデア領域の前進。
- 最終更新: 2026-12-03 18:00 UTC(フェーズ続き352: 詳細は上記。contractor-transfer-
  design.mdの陳腐化記載〈フェーズ36で解消済みの項目が未着手のまま残存〉を是正。
  既存テスト362件・schema検証32件いずれもパス、回帰なし)

- フェーズ続き353(2026-12-04 02:00 UTC定例更新。前回最終更新フェーズ続き352・
  2026-12-03 18:00 UTCから約8時間経過しており、7venture中最も更新が止まっていた本ventureを
  選定した)。フェーズ続き352次回候補(1)「INDEX.md横断点検の継続(usage-counter-workshop-
  key-design.md・firestore-usage-counter-provider-adapter-design.md・limit-approaching-
  notification-design.md・workshop-name-owner-notification-display-design.md・
  deletion-candidate系3ファイル・stripe-cancellation-deletion-candidate-trigger-design.md・
  member-user-profile-deletion-candidate-design.mdの計9ファイル)」に着手し、全9ファイルを
  読み直した。このうちmember-user-profile-deletion-candidate-design.md 3節の「`list_member_
  deletion_candidates()`自体を日次バッチ〈daily-scheduler-design.md〉へ配線する作業は
  未着手(次回候補、下記参照)」という記載が、同ファイル5節・README.mdフェーズ続き342
  (2026-11-28 22:00 UTC、本記載の1フェーズ後)で`member_deletion_candidate_final_
  confirmation.py`新設・`daily_scheduler.run_daily_workshop_checks()`への配線として
  既に実装済みであるにもかかわらず3節側が未反映のまま陳腐化して残っていたことを発見し、
  他ファイルの既存箇所と同じstrikethrough+追記形式で是正した(ドキュメントのみの訂正、
  コード変更なし)。他8ファイルは是正不要であることを確認した(usage-counter-workshop-
  key-design.md・firestore-usage-counter-provider-adapter-design.mdは残課題いずれも
  解消済みと明記済み。limit-approaching-notification-design.md 8節の`is_trial`分岐が
  到達不能というフェーズ76時点の指摘は、トライアル条件〈生涯1回無料〉自体の見直しを要する
  製品判断としてオーナー判断待ちのまま残すのが正しい状態であり是正対象ではない。
  deletion-candidate系3ファイル・stripe-cancellation-deletion-candidate-trigger-design.md・
  workshop-name-owner-notification-display-design.mdはいずれも残課題の記載が現状と一致)。
  INDEX.md該当節の横断点検はこれで一区切りとなった。既存テスト(`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`)362件・`python3 -I prototype/run_all_tests.py`
  28ファイル・schema検証(`python3 -I schema/validate_test_cases.py`)32件いずれもパス
  (回帰なし)。実LLM/LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。あわせてideas.mdに新規アイデア2件を追加した(詳細はideas.md
  本日時参照)。承認が必要な新規アクションは今回発生していないためpending-approval.mdには
  状況記録のみ追記(2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ
  通知〈2026-12-03 18:00 UTC〉から約8時間・24時間未満のため、本時刻は再通知を見送る)。
  次回候補: (1)INDEX.mdの他節(事業・市場/LLM・チャットボット/インフラ・運用等)の
  横断点検へ対象を広げる。(2)oshien-pashaの`test_itinerary_draft_postprocessor.py`の
  `__main__`呼び出し漏れ9件(フェーズ続き343発見分、未着手のまま残存)。(3)line-price-
  revision-2026-check.mdのcourse-set-pasha側への横展開(着手前に同venture最新状況確認が
  必要)。(4)実Firestore接続確認はオーナー承認待ちの範囲のため未着手。(5)2026-11-08
  08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして
  残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。
  (6)他venture・アイデア領域の前進。
- 最終更新: 2026-12-04 02:00 UTC(フェーズ続き353: 詳細は上記。member-user-profile-
  deletion-candidate-design.md 3節の陳腐化記載〈フェーズ続き342で解消済みの配線作業が
  未着手のまま残存〉を是正。既存テスト362件・schema検証32件いずれもパス、回帰なし)
- フェーズ続き354(2026-12-04 09:00 UTC定例更新): フェーズ続き353次回候補(1)「INDEX.mdの
  他節(事業・市場/LLM・チャットボット/インフラ・運用等)の横断点検へ対象を広げる」に対応し、
  事業・市場節(market-research.md・candidate-longlist-draft.md・candidate-readiness-
  summary.md・interview-candidate-selection-criteria.md)とLLM・チャットボット節
  (chatbot-intent-classification-design.md・chatbot-intent-classification-llm-prompt-
  draft.md・chatbot-intent-classification-wiring-design.md・intent-classification-
  failure-observability-design.md・message-context-selection-design.md)から計9ファイルの
  「次回候補」記載を実際に照合した。このうちchatbot-intent-classification-wiring-design.md
  (フェーズ174)の次回候補「aircon-pasha/course-set-pashaが実装済みのintent_
  classification_failure_observability_design.md相当の本venture向け横展開検討」が、
  実際にはその直後のフェーズ175(2026-09-25 04:00 UTC)で本venture向けに
  `intent-classification-failure-observability-design.md`・`cloud-monitoring-alert-
  policy-design.md`として既に作成済みであり、約175フェーズにわたり解消済みの課題が
  「次回候補」として誤って持ち越され続けていた陳腐化記載であることを発見し、取り消し線
  +追記で是正した。他8ファイルはいずれも次回候補の記載が現状と一致しており是正不要と
  判定した(market-research.md・candidate-longlist-draft.md・candidate-readiness-
  summary.mdの候補拡充系は実際に未解決のまま継続中、interview-candidate-selection-
  criteria.mdの結合実装待ち項目は引き続き未着手、chatbot-intent-classification-design.md・
  chatbot-intent-classification-llm-prompt-draft.md・message-context-selection-design.md
  の記載はいずれも過去の是正済み履歴であり現状と一致、intent-classification-failure-
  observability-design.md自身のスコープ外項目〈実アカウント作成後の課題〉も正しい状態の
  まま)。コード変更・新規テストはなし(ドキュメント棚卸しのみ)。既存テスト362件・
  run_all_tests28ファイル・schema検証32件いずれもパス(回帰なし)。実LLM/LINE/Stripe/GCP/
  Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。あわせて
  ideas.mdに新規アイデア2件を追加した(詳細はideas.md本日時09:00 UTC参照)。承認が必要な
  新規アクションは今回発生していないためpending-approval.mdには状況記録のみ追記
  (2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  〈2026-12-03 18:00 UTC〉から約15時間・24時間未満のため、本時刻は再通知を見送る)。
  次回候補: (1)INDEX.mdの残り節(課金・Stripe/インフラ・運用/顧客向け文面・法務)の
  横断点検へ対象を広げる。(2)oshien-pashaの`test_itinerary_draft_postprocessor.py`の
  `__main__`呼び出し漏れ9件(フェーズ続き343発見分、未着手のまま残存)。(3)line-price-
  revision-2026-check.mdのcourse-set-pasha側への横展開(着手前に同venture最新状況確認が
  必要)。(4)実Firestore接続確認はオーナー承認待ちの範囲のため未着手。(5)2026-11-08
  08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして
  残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。
  (6)他venture・アイデア領域の前進。
- 最終更新: 2026-12-04 09:00 UTC(フェーズ続き354: 詳細は上記。chatbot-intent-
  classification-wiring-design.mdの次回候補記載〈フェーズ175で解消済みの横展開検討が
  約175フェーズにわたり未着手のまま残存〉を是正。既存テスト362件・schema検証32件
  いずれもパス、回帰なし)
- フェーズ続き355(2026-12-04 16:00 UTC定例更新): フェーズ続き354次回候補(1)「INDEX.mdの
  残り節(課金・Stripe/インフラ・運用/顧客向け文面・法務)の横断点検へ対象を広げる」に対応し、
  課金・Stripe節(checkout-initiation-flow-design.md等28ファイル)・インフラ・運用節
  (tech-stack.md等18ファイル)・顧客向け文面・法務節(landing-page-wireframe.md等16ファイル)
  の計62ファイルについて「次回候補」記載の有無・内容を確認した。課金・Stripe節では
  stripe-webhook-tolerance-seconds-cross-venture-survey.md(結合実装フェーズ待ちの横断
  棚卸し候補、継続中で正しい)・subscription-status-event-order-guard-design.md
  (line-reservation-aiへの横展開候補、未着手のまま継続中で正しい)・subscription-updated-
  event-order-guard-design.md(aircon-pasha・course-set-pasha・line-reservation-aiへの
  横断確認候補、未着手のまま継続中で正しい)・line-price-revision-2026-check.md
  (course-set-pashaへの横展開候補、aircon-pasha側次回候補と重複する旨の注記付きで
  継続中、正しい)等、いずれも記載が現状と一致し是正不要と判定した。インフラ・運用節では
  firestore-provider-adapter-design.md 4節(フェーズ226・244・259・続き327の追記により
  4Protocol全ての実コード化完了・記載是正が既に反映済みであることを確認)・
  cross-venture-enqueue-fallback-applicability-review.md(フェーズ続き305・306の次回候補
  (2)はクローズ済みと明記)等を確認し、いずれも是正不要と判定した。顧客向け文面・法務節
  (landing-page-wireframe.md等16ファイル)は「次回候補」形式の記載を持つファイルが
  そもそも存在せず、確認対象外と判定した。新規の陳腐化記載は発見されなかったが、
  本フェーズによりINDEX.md全6節の横断点検が一区切りとなった(フェーズ続き353次回候補(1)を
  クローズ)。コード変更・新規テストはなし(ドキュメント確認のみ)。既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)362件・
  `python3 -I prototype/run_all_tests.py`28ファイル・schema検証
  (`python3 -I schema/validate_test_cases.py`)32件いずれもパス(回帰なし)。実LLM/LINE/
  Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  あわせてideas.mdに新規アイデア1件を追加した(詳細はideas.md本日時16:00 UTC参照、
  日本商工会議所ネット試験管理システムへの不正アクセス事案を受けた「ネット試験のぞかれ
  パシャっと」、小規模・自動起業可能)。承認が必要な新規アクションは今回発生していない
  ためpending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-12-03 18:00 UTC〉から約22時間・24時間未満のため、
  本時刻は再通知を見送る)。
  次回候補: (1)oshien-pashaの`test_itinerary_draft_postprocessor.py`の`__main__`呼び出し
  漏れ9件(フェーズ続き343発見分、未着手のまま残存)。(2)line-price-revision-2026-check.mdの
  course-set-pasha側への横展開(着手前に同venture最新状況確認が必要)。(3)実Firestore接続
  確認はオーナー承認待ちの範囲のため未着手。(4)2026-11-08 08:00 UTC記載の運営方針確認が
  引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。
  (5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-04 16:00 UTC(フェーズ続き355: 詳細は上記。INDEX.md全6節の横断点検が
  一区切り。新規の陳腐化記載なし。既存テスト362件・schema検証32件いずれもパス、回帰なし)
- フェーズ続き356(2026-12-04 23:00 UTC定例更新): フェーズ続き355次回候補(2)
  「line-price-revision-2026-check.mdのcourse-set-pasha側への横展開(着手前に同venture
  最新状況確認が必要)」に対応した。着手前提に従いcourse-set-pasha/
  line-price-revision-2026-check.mdの最新状況を確認したところ、course-set-pasha側では
  既にPush API呼び出し経路9箇所(8ファイル)の洗い出しが完了済みであり、本venture側からの
  横展開を待つ状態ではなかった。さらにcourse-set-pasha側自身の次回候補(line-reservation-ai
  への横展開)についても確認したところ、line-reservation-ai側は2026-10-31時点の追記で
  「本ventureはpush API方式に統一しておりReply APIの経路自体を持たないため対象外」と
  既に結論済みであることが分かった。したがってaircon-pasha(フェーズ352発見)・
  本venture(フェーズ273)・course-set-pasha・line-reservation-ai(フェーズ続き360)の
  4venture全てで本件(Reply/Push課金差分の横展開確認)の対応が完了しており、本venture側に
  残っていた「次回候補」(course-set-pashaへの横展開)は実際には既にクローズ済みであった
  (記載が陳腐化していた)。line-price-revision-2026-check.mdに追記のうえ当該次回候補を
  クローズした。コード変更・新規テストはなし(ドキュメント確認のみ)。既存テスト
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)362件いずれもパス
  (回帰なし)。実LLM/LINE/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。あわせてideas.mdに新規アイデア1件を追加した(詳細はideas.md
  本日時23:00 UTC参照、個人〜小規模の絵馬職人・絵馬屋向け年末〜2月〈初詣・受験合格祈願
  シーズン〉受注対応文案生成「えまパシャっと」、小規模・自動起業可能)。承認が必要な
  新規アクションは今回発生していないためpending-approval.mdには状況記録のみ追記
  (2026-11-08 08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知
  〈2026-12-04 18:00 UTC〉から約5時間・24時間未満のため、本時刻は再通知を見送る)。
  次回候補: (1)oshien-pashaの`test_itinerary_draft_postprocessor.py`の`__main__`呼び出し
  漏れ9件(フェーズ続き343発見分、未着手のまま残存)。(2)実Firestore接続確認はオーナー
  承認待ちの範囲のため未着手。(3)2026-11-08 08:00 UTC記載の運営方針確認が引き続き未回答の
  まま7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
  オーナーから得られた場合はその着手を最優先。(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-04 23:00 UTC(フェーズ続き356: 詳細は上記。line-price-revision-
  2026-check.mdの陳腐化した次回候補〈course-set-pashaへの横展開〉を発見・是正しクローズ。
  既存テスト362件パス、回帰なし)
- フェーズ続き357(2026-12-05 06:00 UTC、oshien-pasha側フェーズ190で対応): 次回候補(1)
  「oshien-pashaの`test_itinerary_draft_postprocessor.py`の`__main__`呼び出し漏れ9件
  (フェーズ続き343発見分)」をoshien-pasha側で確認した結果、同ファイル自体は
  `main()`が13件の`test_*`全てを呼び出しており漏れは無く(フェーズ続き343時点の記載が
  不正確だった可能性がある)、調査の過程で同venture内の別ファイル
  test_venue_matcher.pyの`test_alias_match_bellunadome_old_name()`が`__main__`から
  未呼び出しのまま残っていた実際の漏れ1件を発見・是正したことを確認した(詳細は
  ventures/oshien-pasha/README.md フェーズ190参照)。当該次回候補はoshien-pasha側の
  対応完了によりクローズする。本venture側のコード変更・新規テストはなし(他venture作業の
  記録反映のみ)。既存テスト(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)362件はパス(回帰なし、本venture自体への変更なし)。実LLM/LINE/Stripe/
  GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  次回候補: (1)実Firestore接続確認はオーナー承認待ちの範囲のため未着手。(2)2026-11-08
  08:00 UTC記載の運営方針確認が引き続き未回答のまま7venture共通の最大のボトルネックとして
  残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先。
  (3)他venture・アイデア領域の前進。
- 最終更新: 2026-12-05 06:00 UTC(フェーズ続き357: 詳細は上記。次回候補(1)
  〈oshien-pashaのtest __main__呼び出し漏れ〉をoshien-pasha側フェーズ190の対応完了に
  より確認・クローズ。既存テスト362件パス、回帰なし)
- フェーズ続き358(2026-12-05 11:00 UTC定例更新): aircon-pashaフェーズ440の発見
  (`budget-cap-auto-disable`用Cloud Functionの実コード化が本venture・oshien-pashaの
  2件で未着手のまま残存)を受け、forklift-pashaフェーズ290で先行横展開済みの実装
  パターンを本venture向けに横展開した。billing-budget-cap-safeguard-design.mdが
  「未確定・今後の課題」節で「実GCPプロジェクト作成後の課題」として先送りしていた
  実コード化(予算アラート判定ロジックに限る、実Cloud Billing API接続は含まない)を、
  prototype/budget_cap_auto_disable.pyとして新設した。本venture固有の暫定予算額は
  design記載の月間500円(line-reservation-aiの値を踏襲)のまま、expected_budget_display_name
  の既定値は`kura-pasha-budget`とした(他venture同名パターン`<venture>-budget`に準拠)。
  Pub/Subのat-least-once配信重複対策(デタッチ済み請求先アカウントへの再デタッチ防止)・
  同一トピックを共有する他Budgetのアラートに対するスキップ判定も、forklift-pasha版と
  同一ロジックを採用した。テスト10件追加(prototype/test_budget_cap_auto_disable.py)。
  既存テスト362件+新規10件=372件(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)・run_all_tests.py29ファイル(新設1ファイル含む)・schema検証32件
  いずれもパス(回帰なし)。実LLM/LINE/Stripe/GCP/Firestore API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していない
  ためpending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-12-04 18:00 UTC〉から約17時間・24時間未満の
  ため、本時刻は再通知を見送る)。あわせてideas.mdに新規アイデア1件を追加した(詳細は
  ideas.md本日時11:00 UTC参照、トヨタ「ダイナ」「トヨエース」・日野「デュトロ」等2t系
  トラック〈助手席用エアバッグ不具合、2026年11月25日国土交通省届出・計2657台〉対応、
  個人事業主・小規模事業者向け対象車両一次診断&業務影響整理メモ下書き生成
  「ダイナトヨエースパシャっと」、小規模・自動起業可能)。
  次回候補: (1)oshien-pasha側の同種実コード化(残る最後の1件)への横展開、
  (2)実GCPプロジェクト作成後にRealBillingAccountProvider相当の実クライアント実装・
  deployment-runbook.md相当文書への反映を行う(オーナー承認待ちの範囲)、(3)実Firestore
  接続確認はオーナー承認待ちの範囲のため未着手、(4)2026-11-08 08:00 UTC記載の運営方針
  確認が引き続き未回答のまま7venture共通の最大のボトルネックとして残っている
  (pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
  (5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-05 11:00 UTC(フェーズ続き358: 詳細は上記。`budget-cap-auto-disable`
  をkura-pasha向けに実コード化〈InMemoryBillingAccountProvider・判定ロジック・
  テスト10件〉。既存テスト362件+新規10件=372件・run_all_tests.py29ファイル・
  schema検証32件いずれもパス、回帰なし)
- フェーズ続き358の次回候補(1)〈oshien-pasha側の同種実コード化(残る最後の1件)への
  横展開〉は、oshien-pasha側フェーズ191(2026-12-05 12:00 UTC)でprototype/
  budget_cap_auto_disable.py・test_budget_cap_auto_disable.py(10件)が新設され対応
  完了したことを確認した(詳細はventures/oshien-pasha/README.md フェーズ191参照)。
  これにより7venture全てで本判定ロジックの実コード化が完了した。本venture側のコード
  変更なし、記録反映のみ。
- フェーズ続き359(2026-12-05 18:00 UTC定例更新): oshien-pasha側フェーズ190で発見された
  「test_*.py内で定義済みのtest_関数が__main__から未呼び出しのまま残っていた」事例と同種の
  問題が本venture側にも残っていないか、prototype/配下の全29test_*.pyファイルについて
  機械的に横展開確認した(各ファイルの`def test_*`定義一覧と`test_*()`呼び出し一覧を
  比較)。未呼び出しのテスト関数は0件であり、本venture側には該当する漏れが無いことを
  確認した(ドキュメント・コードいずれも変更なし、確認のみ)。既存テスト372件
  (`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・run_all_tests.py
  29ファイル・schema検証32件いずれもパス(回帰なし)。実LLM/LINE/Stripe/GCP/Firestore
  API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規
  アクションは今回発生していないためpending-approval.mdには状況記録のみ追記(2026-11-08
  08:00 UTC記載の運営方針確認は前回オーナーへの直接プッシュ通知〈2026-12-04 18:00 UTC〉
  から24時間に達したため、本時刻、これまでの運用方針どおりオーナーへ直接プッシュ通知を
  実施した。詳細はpending-approval.md本日時18:00 UTC参照)。あわせてideas.mdに新規
  アイデア1件を追加した(詳細はideas.md本日時18:00 UTC参照、三菱「eK」・日産「デイズ」
  オルタネータ不具合リコール〈2026年12月3日国土交通省届出、計220,075台〉対応、個人事業主・
  小規模事業者向け対象車両一次診断支援「イーケーデイズパシャっと」、小規模・自動起業可能)。
  次回候補: (1)実Firestore接続確認はオーナー承認待ちの範囲のため未着手、(2)実デプロイ
  (Cloud Tasksキュー・Function Bの結線)はオーナー承認待ちの範囲のため未着手、(3)2026-11-08
  08:00 UTC記載の運営方針確認について本時刻にオーナーへ再度プッシュ通知した
  (pending-approval.md参照)、得られた場合はその着手を最優先、(4)他venture・アイデア
  領域の前進。
- フェーズ続き360(2026-12-06 01:00 UTC定例更新): aircon-pasha(フェーズ442)・
  course-set-pasha(フェーズ429)・forklift-pasha(フェーズ292)で発見・是正済みの
  同種の陳腐化記載(`budget-cap-auto-disable`用Cloud Function追加前の「Webhook受信用・
  日次スケジューラ用の2関数のみ」という前提がdeployment-runbook.mdに残存)が本venture
  側にも残っていることを発見し、同様に是正した。prototype/budget_cap_auto_disable.py・
  test_budget_cap_auto_disable.py(フェーズ356〜358付近で実コード化済み)自体は反映済み
  だったが、deployment-runbook.mdのステップ0・ステップ4がいずれも旧「2関数」構成の
  まま更新されていなかった。ステップ4に関数C(予算上限自動停止、Pub/Subトリガー)を
  追記し、(a)Pub/Sub用`main(event, context)`エントリポイントのラッパー、(b)実Google
  Cloud Billing APIを呼ぶ`RealBillingAccountProvider`相当の実装、の2点が実GCPプロジェクト
  未作成(オーナー承認待ち)のため未着手である旨も明記した(ドキュメントのみの是正、
  コード変更なし)。既存テスト372件(`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`)いずれもパス(回帰なし)。ideas.mdに新規アイデア2件を追加した(詳細は
  ideas.md本日01:00 UTC参照、12月決算法人向け保有暗号資産の期末時価評価一次診断
  「あんごうしさんパシャっと」〈小規模・自動起業可能〉、その投資版である税理士・会計
  事務所向け複数クライアント暗号資産期末評価プラットフォーム「あんごうしさんウォッチ」
  〈投資・大規模につき要相談、presentations.mdにも簡易プレゼン追記済み〉、いずれも
  ideas.md内検索で重複なし初出確認済み)。承認が必要な新規アクションは今回発生して
  いないためpending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の運営
  方針確認は前回オーナーへの直接プッシュ通知〈2026-12-05 18:00 UTC〉から24時間未満の
  ため、本時刻は再通知を見送った)。実LLM/LINE/Stripe/GCP/Firestore/Billing API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。
  次回候補: (1)実Firestore接続確認はオーナー承認待ちの範囲のため未着手、(2)実デプロイ
  (Cloud Tasksキュー・関数群の結線)はオーナー承認待ちの範囲のため未着手、(3)他3venture
  (aircon-pasha・course-set-pasha・forklift-pasha)が各自のdeployment-runbook.md
  「他venture構成比較」節を更新しているか未確認のため、クロスベンチャー整合性の次回
  棚卸し対象として残す、(4)他venture・アイデア領域の前進。
- フェーズ続き361(2026-12-06 09:00 UTC定例更新): deployment-runbook.md 19節の見出し
  「他venture(aircon-pasha・course-set-pasha)との構成上の違い」が、位置づけ節および
  同節本文(「他3venture共通の構造」「line-reservation-ai・course-set-pashaと同様」等)
  では既にaircon-pasha・course-set-pasha・line-reservation-aiの3venture体制で記述
  されているにもかかわらず、見出し自体がline-reservation-aiを欠いた旧い2venture表記の
  まま陳腐化していたことを発見・是正した(ドキュメントのみ、コード変更なし)。あわせて
  フェーズ続き360次回候補(3)で保留していたクロスベンチャー整合性棚卸しの一環として
  aircon-pasha・course-set-pasha・forklift-pashaのdeployment-runbook.mdを確認したところ、
  aircon-pasha・course-set-pashaにはそもそも「他venture構成上の違い」節自体が存在せず
  (位置づけ節のみ)、forklift-pashaは「他venture(aircon-pasha等)との構成上の違い」
  という曖昧だが矛盾のない表記であることを確認した(いずれも誤記ではなく節構成自体の差で
  あり、是正は本venture分のみで十分と判断)。既存テスト372件(`python3 -I -m unittest
  discover -s prototype -p "test_*.py"`)いずれもパス(回帰なし)。ideas.mdに新規
  アイデア1件を追加した(詳細はideas.md本日09:00 UTC参照、トヨタ「ダイナ」「トヨエース」・
  日野「デュトロ」2t系エアバッグインフレータ不具合リコール〈2026年11月25日国土交通省
  届出〉対応、事業用小型トラック向け一次診断支援「ダイナトヨエースはいせんパシャっと」、
  小規模・自動起業可能、ideas.md内検索で重複なし初出確認済み)。承認が必要な新規アクション
  は今回発生していないためpending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC
  記載の運営方針確認は前回オーナーへの直接プッシュ通知〈2026-12-05 18:00 UTC〉から約15
  時間・24時間未満のため、本時刻は再通知を見送った)。実LLM/LINE/Stripe/GCP/Firestore/
  Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  次回候補: (1)実Firestore接続確認はオーナー承認待ちの範囲のため未着手、(2)実デプロイ
  (Cloud Tasksキュー・関数群の結線)はオーナー承認待ちの範囲のため未着手、(3)他venture・
  アイデア領域の前進。
- フェーズ続き362(2026-12-06 16:00 UTC定例更新): cloud_function_run_daily_workshop_
  checks.py main()のログ出力文を棚卸ししたところ、`RunDailyWorkshopChecksResult`に
  フェーズ233(deletion_candidate_final_confirmations)・フェーズ続き342
  (member_deletion_candidate_final_confirmations)で追加された2系統のうち、
  deletion_confirmations分はログに反映済みだがmember_deletion_confirmations分が
  ログ出力文に一切現れておらず、実運用(Cloud Logging)でこの系統(除外メンバーuser_
  profile向け削除候補最終確認)のsent/marked_unreachable/failed件数だけ監視できない
  欠落になっていることを発見・是正した(ログ出力のみの修正、送信ロジック自体に変更なし)。
  あわせて`daily_scheduler.RunDailyWorkshopChecksResult`のdocstringが当初(フェーズ112)
  の「3系統」のまま、フェーズ233・続き342で実際には5系統構成になった後も更新されていな
  かった陳腐化記載も是正した。回帰防止として、ログ出力に`member_deletion_confirmations_*`
  キーが含まれることを確認する`assertLogs`テストを1件追加した。既存テスト372件+新規1件=
  373件・run_all_tests29ファイル・schema検証32件いずれもパス(回帰なし)。ideas.mdに
  新規アイデア1件を追加した(詳細はideas.md本日16:00 UTC参照、インボイス登録フリーランス・
  個人事業主向け「2割特例」(令和8年分が適用対象の最終年〈登録時期により異なるが多くの
  事業者は令和5〜8年分が対象〉)の適用可否・申告区分一次診断&必要書類チェックリスト
  生成「にわりとくれいパシャっと」(仮称)、小規模・自動起業可能、ideas.md内「にわりとく
  れいパシャっと」検索で重複なし初出確認済み。なお同名に近い既出アイデア「かくてい
  しんこくパシャっと」はフリマアプリ・せどり個人向けの事業的規模判定が対象であり、本件
  (インボイス登録事業者の2割特例適用可否)とは対象顧客・論点が異なるため別アイデアとして
  追加し、名称も混同を避けて変更した)。承認が必要な新規アクションは今回発生していない
  ためpending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-12-05 18:00 UTC〉から約22時間・24時間未満の
  ため、本時刻は再通知を見送った)。実LLM/LINE/Stripe/GCP/Firestore/Billing API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。
  次回候補: (1)実Firestore接続確認はオーナー承認待ちの範囲のため未着手、(2)実デプロイ
  (Cloud Tasksキュー・関数群の結線)はオーナー承認待ちの範囲のため未着手、(3)他venture・
  アイデア領域の前進。
- フェーズ続き363(2026-12-07 01:00 UTC定例更新): forklift-pasha(フェーズ290)・
  aircon-pasha(フェーズ444)・course-set-pasha(フェーズ435)・event-komiguai-pasha・
  line-reservation-ai(フェーズ442)で横展開済みの、prototype/budget_cap_auto_
  disable.pyへのPub/Subエントリポイント`main(cloud_event, ...)`(2nd gen Cloud
  Functions形式)の実コード化が、本venture・oshien-pashaの2件のみ未着手のまま残って
  いたことを踏まえ、本venture側を対応した。forklift-pasha版と同型の
  `get_budget_cap_auto_disable_runtime_dependencies()`・`main()`ラッパーを追加し、
  本関数自身のdocstring・deployment-runbook.md・billing-budget-cap-safeguard-
  design.mdが示していた「Pub/Sub用`main(event, context)`」という1st gen形式の
  表記も、forklift-pasha版と同じく2nd gen形式に是正した(表記自体の陳腐化で、実装・
  判定ロジックに変更はない)。テスト6件追加(dict/属性型cloud_event両対応・環境変数
  `BILLING_ACCOUNT_NAME`未設定時のplaceholderフォールバック・不正メッセージ時の
  Pub/Sub再配信ループ防止等)、既存テスト373件+新規6件=379件・run_all_tests29ファイル・
  schema検証32件いずれもパス(回帰なし)。ideas.mdへの新規アイデア追加はoshien-pasha側の
  前進(フェーズ続き197・deployment-runbook.md作成)と同一実行枠では今回担当外のため
  本venture側では追記していない(ideas.mdは別途当該実行枠で1〜2件追加済みの前提で分担)。
  承認が必要な新規アクションは今回発生していないためpending-approval.mdには状況記録
  のみ追記。実LLM/LINE/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント作成・
  外部公開・送信は一切行っていない。
  次回候補: (1)実Firestore接続確認はオーナー承認待ちの範囲のため未着手、(2)実デプロイ
  (Cloud Tasksキュー・関数群の結線)はオーナー承認待ちの範囲のため未着手、(3)残る
  oshien-pasha側のbudget_cap_auto_disable.py main()横展開は未確認のため、他venture・
  アイデア領域の前進として今後の候補に残す。
- フェーズ続き364(2026-12-07 08:00 UTC定例更新): character-limit-fallback-design.md
  「未検証事項」の手前に、aircon-pashaフェーズ439・line-reservation-aiフェーズ436・
  course-set-pashaフェーズ続き364で横展開済みのソフト閾値監視(5,000文字のハード上限
  手前で「通常想定を大きく超える長さ」を検知する、暫定値1,000文字・観測ログのみの
  非ブロッキング機能)が本venture側にのみ未着手で残っていたことを発見し、対応した。
  本ventureは`format_reply_text()`で既に組み立て済みの1本のテキスト(`reply_text`)に
  対してハード上限チェックを行う構造のため、`check_soft_length_threshold_for_
  monitoring(text: str) -> Optional[int]`(`LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD = 1000`)
  を`cloud_function_webhook.py`に新設し、`process_memo_event()`内のハード上限チェック
  (早期return)の直後・`limit_notice`付記の前で、`status == "generated"`の場合のみ
  呼び出して`_logger.warning(event="soft_length_threshold_exceeded")`を出力する構成とした
  (course-set-pasha版と異なり、instance全体からの再組み立てロジックの複製は不要だった)。
  テスト関数2件(境界値確認、`logging.Handler`を使った警告ログ出力確認。check()アサーション
  合計9件)を追加、`run_all_tests.py`29ファイル(test_cloud_function_webhook.pyはPASS=515)・
  schema検証32件いずれもパス(回帰なし)。詳細はcharacter-limit-fallback-design.md
  「ソフト閾値監視(横展開)」節参照。ideas.mdに新規アイデア2件を追加した(詳細は
  ideas.md本日08:00 UTC参照)。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdには状況記録のみ追記。実LLM/LINE/Stripe/GCP/Firestore/Billing
  API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  次回候補: (1)実Firestore接続確認はオーナー承認待ちの範囲のため未着手、(2)実デプロイ
  (Cloud Tasksキュー・関数群の結線)はオーナー承認待ちの範囲のため未着手、(3)他venture・
  アイデア領域の前進。
- フェーズ続き365(2026-12-07 15:00 UTC定例更新): firestore-composite-index-plan.md
  (フェーズ234作成、フェーズ236追記)の集計対象棚卸しを行い、フェーズ続き341/342で
  `member_user_profile_deletion_candidate.py`に新設された`list_member_deletion_
  candidates()`が本ドキュメント・`firestore.indexes.json`のいずれにも反映されていない
  抜け漏れを発見した。フェーズ236で`list_unreachable_deletion_candidates()`について
  行ったのと同じ観点(ソート・範囲条件を持つFirestoreクエリかどうか)で確認したところ、
  同関数は`all_unlinked_user_ids()`の全件走査(インメモリ)から`unlinked_at + 365日`を
  満たすものを抽出するのみで、Firestoreへの範囲・ソート付きクエリとしては発行されない
  (member-user-profile-deletion-candidate-design.mdが明示する当面の方針どおり)ため、
  複合インデックスの追加は不要であることを確認し、firestore-composite-index-plan.mdに
  その確認結果を追記した(ドキュメントのみ、コード変更なし)。既存テスト379件
  (`python3 -I run_all_tests.py`、run_all_tests.py29ファイル)・schema検証32件
  いずれもパス(回帰なし、今回いずれも変更なしのため対象外)。ideas.mdに新規アイデア
  2件を追加した(詳細はideas.md本日15:00 UTC参照、個人情報保護委員会からの「報告徴収」
  「指導」通知受領時の中小企業向け初動対応支援「いいんかいパシャっと」〈小規模・自動
  起業可能〉、および同領域の全国弁護士・社労士×中小企業横断マッチング・ベンチマーク
  プラットフォーム「いいんかいウォッチ」〈投資・大規模〉)。投資版は
  presentations.mdにも簡易プレゼンを追記した。承認が必要な新規アクションは今回発生して
  いないためpending-approval.mdには状況記録のみ追記。実LLM/LINE/Stripe/GCP/Firestore/
  Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  次回候補: (1)実Firestore接続確認はオーナー承認待ちの範囲のため未着手、(2)実デプロイ
  (Cloud Tasksキュー・関数群の結線)はオーナー承認待ちの範囲のため未着手、(3)他venture・
  アイデア領域の前進。
- フェーズ続き366(2026-12-07 22:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(kura-pasha)を前進させ、INDEX.md(フェーズ時点のスナップショット)が
  列挙する全ファイル名一覧と、本venture配下の実際の*.mdファイル一覧(115件)を
  突き合わせる索引整合性点検を実施した。機械的な文字列突き合わせでは
  `step4-production-usage-mock-script.md`がINDEX.md側で未検出と出たが、これは
  INDEX.md本文中で当該ファイル名が改行をまたいで折り返されている(`step4-production-
  usage-mock-\nscript.md`)ことによる見かけ上の不一致であり、目視確認の結果実際には
  索引漏れではないことを確認した。これ以外に実際の索引漏れ・陳腐化記載は見つからず、
  INDEX.mdと実ファイル一覧は完全一致していることを確認した(ドキュメントのみ、
  コード変更なし)。あわせて既存テストスイートを再実行し、`python3 -I run_all_tests.py`
  29ファイル・29件パス(0失敗)、`schema/validate_test_cases.py`32件いずれもパス
  (回帰なし、今回いずれも変更なしのため対象外)したことを確認した。ideas.mdに新規
  アイデア1件を追加した(詳細はideas.md本日22:00 UTC参照。京都の化粧品・和装小物
  ブランド「よーじや」の会員情報管理システム外部連携用API不正利用事案〈第一報
  2026年11月9日・第二報12月3日、確認済み131,557名・最大134,344名対象〉を踏まえた
  一次診断&なりすましメール見分け方下書き生成「よーじやのぞかれパシャっと」、
  小規模・自動起業可能、ideas.md内「よーじや」「Yojiya」検索0件で初出確認済み)。
  投資・大規模版は今回起案していないためpresentations.mdへの追記はなし。承認が
  必要な新規アクションは今回発生していないためpending-approval.mdには状況記録のみ
  追記(運営方針確認の再通知は前回〈2026-12-07 18:00 UTC〉から約4時間・24時間未満の
  ため見送り)。実LLM/LINE/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント
  作成・外部公開・送信は一切行っていない。
  次回候補: (1)実Firestore接続確認はオーナー承認待ちの範囲のため未着手、(2)実デプロイ
  (Cloud Tasksキュー・関数群の結線)はオーナー承認待ちの範囲のため未着手、(3)他venture・
  アイデア領域の前進。
- フェーズ続き367(2026-12-08 06:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(kura-pasha)を前進させ、`WorkshopStoreProtocol`・`InMemoryWorkshopStore`・
  `FirestoreWorkshopStore`の3者(いずれも64メソッド)のメソッド一致をASTベースで機械的に
  再確認した(workshop-store-firestore-adapter-design.md 32節新設)。フェーズ続き325/326
  (29節)で一度確認済みの項目だが、その後の変更による新たな齟齬がないかの再点検であり、
  3者完全一致・差分なしを確認した(ドキュメント・コード変更なし)。既存テスト
  `python3 -I run_all_tests.py`29ファイル・29件、`schema/validate_test_cases.py`32件
  いずれも再実行しパス(回帰なし、今回いずれも変更なしのため対象外)。ideas.mdに新規
  アイデアを追加した(詳細はideas.md本日06:00 UTC参照)。承認が必要な新規アクションは
  今回発生していないためpending-approval.mdには状況記録のみ追記。実LLM/LINE/Stripe/GCP/
  Firestore/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。
  次回候補: (1)実Firestore接続確認・実デプロイはオーナー承認待ちの範囲のため未着手、
  (2)31節2点目のヒアリング実施はオーナー承認待ちのため未着手、(3)他venture・アイデア
  領域の前進。
- 最終更新: 2026-12-08 06:00 UTC(フェーズ続き367: 詳細は上記。`WorkshopStoreProtocol`/
  `InMemoryWorkshopStore`/`FirestoreWorkshopStore`のメソッド一致をASTで再確認し3者完全
  一致を確認。文書のみ、コード変更なしのため既存テスト379件〈29ファイル〉・schema検証
  32件いずれも再実行し回帰なしを確認)
- フェーズ続き368(2026-12-08 14:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(kura-pasha、前回最終更新フェーズ続き367・06:00 UTC)を前進させ、
  llm-api-cost-estimate.md(2026-09-06作成)がHaiku 4.5/Sonnet 5/Opus 5の料金表に
  基づく試算のまま放置されていた陳腐化を発見・是正した。claude-apiスキル記載の最新
  料金表(cached: 2026-11-03)を確認したところ、(1)作成時に前提としていた「Sonnet 5の
  導入価格$2.00/$10.00は期間限定で通常料金$3.00/$15.00に戻る」という想定が現在の公式
  料金表(Sonnet 5・Sonnet 5.5いずれも$2.00/$10.00)と整合していないこと、(2)後継モデル
  のOpus 5.5($4.00/$20.00、旧Opus 5より2割安)・Haiku 5.5($0.10/$0.50、旧Haiku 4.5の
  約1/10)が登場していることを確認し、本ドキュメントの料金表・生成1回あたりコスト試算・
  キャッシュ試算・pricing-plan.mdとの比較表をいずれも新世代モデルの料金で再計算した
  (最も保守的な組み合わせがOpus 5約8.48円→Opus 5.5約6.78円に低下、結論〈LLM API原価は
  事業性を圧迫する主要因にならない〉自体は変更なし)。あわせてpricing-plan.md・
  unit-economics-estimate.mdが引いていた旧世代モデルの数値(8.48円・5.09円・2.27円等)
  の参照箇所も新しい数値に是正した。実装・テストコードの変更は伴わないドキュメントのみの
  修正のため、`python3 -I prototype/run_all_tests.py`(29ファイル・29件)・
  `python3 schema/validate_test_cases.py`(32件)を再実行しいずれもパス(回帰なし)を
  確認した。ideas.mdに新規アイデア2件を追加した(詳細はideas.md本日14:00 UTC参照、
  複数媒体の営業時間・定休日表記ズレ検知&統一告知文下書き生成「えいぎょうじかんパシャっと」
  〈小規模・自動起業可能〉、および複数店舗・多媒体向け営業時間・店舗情報自動同期プラット
  フォーム〈投資・大規模〉。投資版はpresentations.mdにも同名プレゼンを追加した)。
  実LLM/LINE/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の運営方針確認は
  前回オーナーへの直接プッシュ通知〈2026-12-08 05:00 UTC〉から約9時間・24時間未満の
  ため今回は再通知を見送り)。
  次回候補: (1)実Firestore接続確認・実デプロイはオーナー承認待ちの範囲のため未着手、
  (2)同様の「claude-apiスキル料金表キャッシュ日付以降のモデル世代陳腐化」パターンが
  他6venture(course-set-pasha・aircon-pasha・event-komiguai-pasha・forklift-pasha・
  line-reservation-ai・oshien-pasha)のコスト試算文書にも存在する可能性があるため、
  次回以降の横展開点検候補として記録する、(3)他venture・アイデア領域の前進。
- 最終更新: 2026-12-08 14:00 UTC(フェーズ続き368: 詳細は上記。llm-api-cost-estimate.md
  の料金表・試算をHaiku 5.5/Sonnet 5.5/Opus 5.5に更新し再計算、pricing-plan.md・
  unit-economics-estimate.mdの参照数値も是正。文書のみ、コード変更なしのため既存
  テスト379件〈29ファイル〉・schema検証32件いずれも再実行し回帰なしを確認)
- フェーズ続き369(2026-12-10 21:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(kura-pasha、前回最終更新フェーズ続き368・2026-12-08 14:00 UTC)を前進させ、
  フェーズ続き368「次回候補(2)」で指摘していた「llm-api-cost-estimate.mdのモデル世代
  陳腐化パターンの他6venture横展開点検」に着手した。他6venture(course-set-pasha・
  aircon-pasha・event-komiguai-pasha・forklift-pasha・line-reservation-ai・
  oshien-pasha)の該当ファイルを目視確認し、course-set-pasha・aircon-pasha・
  line-reservation-aiの3ventureが依然Haiku 4.5/Sonnet 5/Opus 5の旧世代料金表のまま
  陳腐化していること、event-komiguai-pasha・forklift-pashaは是正済み(forklift-pashaは
  見出し表記に軽微な残課題あり)、oshien-pashaは該当ファイル自体が存在しないことを
  確認した(詳細はcross-venture-llm-cost-estimate-staleness-survey.md参照)。本フェーズ
  では発見・記録のみを行い、他venture側ファイルの編集は行っていない(1フェーズ1venture
  前進という既存運用パターンを踏まえ、実際の是正は各venture自身の次回選定フェーズに
  委ねる)。本venture自身のコード・テスト・schemaに変更はないため既存テスト379件
  〈29ファイル〉・schema検証32件の再実行は不要と判断し実施せず(ドキュメントのみの
  横断確認のため)。ideas.mdに新規アイデアを追加した(詳細はideas.md本日21:00 UTC参照)。
  実LLM/LINE/Stripe/GCP/Firestore/Billing API接続・支払い・アカウント作成・外部公開・
  送信は一切行っていない。承認が必要な新規アクションは今回発生していないため
  pending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の運営方針確認に
  ついて、オーナーへの直接プッシュ通知は前回〈2026-12-10 18:00 UTC〉から約3時間・
  24時間未満のため今回は再通知を見送り)。
  次回候補: (1)実Firestore接続確認・実デプロイはオーナー承認待ちの範囲のため未着手、
  (2)course-set-pasha・aircon-pasha・line-reservation-aiの各venture自身の次回選定
  フェーズでllm-api-cost-estimate.mdをHaiku 5.5/Sonnet 5.5/Opus 5.5へ是正する(本survey
  を参照元として使用可能)、(3)forklift-pashaの料金表見出し行の旧世代名残存を同venture
  側で再確認、(4)他venture・アイデア領域の前進。
- 最終更新: 2026-12-10 21:00 UTC(フェーズ続き369: 詳細は上記。cross-venture-llm-cost-
  estimate-staleness-survey.md新設。文書のみ、コード変更なし)
- フェーズ続き370(2026-12-11 04:00 UTC定例更新): 7venture中最も更新が止まっていた
  本venture(kura-pasha、前回最終更新フェーズ続き369・2026-12-10 21:00 UTC)を前進させた。
  フェーズ続き367で`WorkshopStoreProtocol`/`InMemoryWorkshopStore`/`FirestoreWorkshopStore`
  の3者について行ったASTベースのメソッド一致再確認と同種の検証を、未検証のまま残っていた
  `StripeEventIdStoreProtocol`(`prototype/stripe_webhook.py`)/`InMemoryStripeEventIdStore`
  (同ファイル)/`FirestoreStripeEventIdStore`(`prototype/firestore_stripe_event_id_adapter.py`)
  の3者に対して実施し、いずれも`has_processed`・`mark_processed`の2メソッドで完全一致する
  ことを確認した(メソッド欠落・余剰なし)。本件は文書化・検証のみでコード変更は伴わない。
  回帰確認として`python3 -I -m unittest discover -s prototype -p "test_*.py"`(29ファイル・
  379件、変更なし)・`python3 -I schema/validate_test_cases.py`(32件、変更なし)を実行し
  いずれもパス(回帰なし)を確認した。ideas.mdに新規アイデア2件(宿泊施設向けチャネル
  マネージャー「tripla Link」不正アクセス事案〈2026年12月3日公表〉を踏まえた、既出の
  事業者向け「トリプラのぞかれパシャっと」とは異なり宿泊者本人を対象顧客とする一次診断
  「やどのぞかれパシャっと」〈小規模・自動起業可能〉、同テーマの宿泊業界共通ゲスト向け
  通知自動化プラットフォーム〈投資・大規模、presentations.mdにも追記〉、いずれもideas.md
  内検索で重複なし初出確認済み)を追加した。実LLM/Stripe/GCP/Firestore/LINE/Billing API
  接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは
  今回発生していないためpending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の
  運営方針確認について、オーナーへの直接プッシュ通知は前回〈2026-12-10 23:00 UTC〉から
  約5時間・24時間未満のため今回は再通知を見送り)。
  次回候補: (1)実Firestore接続確認・実デプロイはオーナー承認待ちの範囲のため未着手、
  (2)course-set-pasha・aircon-pasha・line-reservation-aiの各venture自身の次回選定
  フェーズでllm-api-cost-estimate.mdをHaiku 5.5/Sonnet 5.5/Opus 5.5へ是正する(フェーズ
  続き369のsurvey参照)、(3)forklift-pashaの料金表見出し行の旧世代名残存を同venture側で
  再確認、(4)本venture内の他Protocol/InMemory/Firestoreトリオ(`BlockedButBillingOwnerNotifiedAtStoreProtocol`等)についても同種のASTメソッド一致検証が未実施であれば次回以降の候補とする、
  (5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-11 04:00 UTC(フェーズ続き370: 詳細は上記。`StripeEventIdStoreProtocol`
  トリオのASTメソッド一致再確認。文書・検証のみ、コード変更なし)
- フェーズ続き371(2026-12-11 11:00 UTC定例更新、フェーズ続き370次回候補(4)「本venture内の
  他Protocol/InMemory/Firestoreトリオ(`BlockedButBillingOwnerNotifiedAtStoreProtocol`等)
  についても同種のASTメソッド一致検証」対応): 7venture中最も更新が止まっていた本venture
  (kura-pasha、前回最終更新フェーズ続き370・2026-12-11 04:00 UTC)を今回も選定した。
  `blocked_but_billing_owner_notification.py`のコメントで「`usage_counter_workshop.
  WorkshopStoreProtocol`(ひいては`InMemoryWorkshopStore`)はこれらのメソッドを既に持つため、
  構造的に(duck typing)本Protocolを満たす」と記載されていた`BlockedButBillingOwnerNotifiedAt
  StoreProtocol`(`get_blocked_but_billing_owner_notified_at`/`set_blocked_but_billing_owner_
  notified_at`の2メソッド)について、フェーズ続き367・369と同種のASTベースのメソッド一致
  検証を実施した。`WorkshopStoreProtocol`(usage_counter_workshop.py)・`InMemoryWorkshopStore`
  (同)・`FirestoreWorkshopStore`(firestore_workshop_adapter.py)の3者いずれも、両メソッドを
  シグネチャ(引数名)完全一致で実装していることをASTで確認し、コメントの「構造的に満たす」
  という主張が実装レベルでも裏付けられていることを検証した(メソッド欠落・余剰なし)。本件は
  検証のみでコード変更は伴わない。回帰確認として`python3 -I -m unittest discover -s prototype
  -p "test_*.py"`(29ファイル・379件、変更なし)・`python3 -I schema/validate_test_cases.py`
  (32件、変更なし)を実行しいずれもパス(回帰なし)を確認した。ideas.mdに新規アイデア2件
  (個別被害企業名を一切冠さない中立ブランドの月次ダイジェスト&自社リスク一次チェック
  「ろうえいウォッチパシャっと」〈小規模・自動起業可能〉、同発展版の月次インテリジェンス
  サブスクリプション基盤〈投資・大規模、presentations.mdにも追記〉、いずれもideas.md内
  検索で重複なし初出確認済み。pending-approval.md2026-12-11 09:00 UTC記載の「実在企業名を
  用いたサービス名称・事案の詳細記述には商標・信用毀損・誤情報のリスクがある」という課題
  認識への対応として、被害企業名に依存しないサービス形態を提案した)を追加した。実LLM/
  Stripe/GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・送信は
  一切行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.md
  には状況記録のみ追記(2026-11-08 08:00 UTC記載の運営方針確認について、オーナーへの直接
  プッシュ通知は前回〈2026-12-11 09:00 UTC〉から約2時間・24時間未満のため今回は再通知を
  見送り)。
  次回候補: (1)実Firestore接続確認・実デプロイはオーナー承認待ちの範囲のため未着手、
  (2)course-set-pasha・aircon-pasha・line-reservation-aiの各venture自身の次回選定フェーズで
  llm-api-cost-estimate.mdをHaiku 5.5/Sonnet 5.5/Opus 5.5へ是正する(フェーズ続き369のsurvey
  参照)、(3)forklift-pashaの料金表見出し行の旧世代名残存を同venture側で再確認、
  (4)本venture内に残る未検証のProtocol/実装トリオ(`LineWebhookEventIdStoreProtocol`
  〈cloud_function_webhook.py〉と`InMemoryLineWebhookEventIdStore`・`firestore_line_webhook_
  event_id_adapter.py`の対応クラス等)についても同種のASTメソッド一致検証を次回以降の候補
  とする、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-11 11:00 UTC(フェーズ続き371: 詳細は上記。`BlockedButBillingOwnerNotifiedAt
  StoreProtocol`トリオのASTメソッド一致検証。文書・検証のみ、コード変更なし)
- フェーズ続き372(2026-12-11 18:00 UTC定例更新、フェーズ続き371次回候補(4)「本venture内に
  残る未検証のProtocol/実装トリオ(`LineWebhookEventIdStoreProtocol`等)についても同種のAST
  メソッド一致検証」対応): 7venture中最も更新が止まっていた本venture(kura-pasha、前回最終
  更新フェーズ続き371・2026-12-11 11:00 UTC)を今回も選定した。`LineWebhookEventIdStore
  Protocol`(`cloud_function_webhook.py`、`has_processed`/`mark_processed`の2メソッド)・
  `InMemoryLineWebhookEventIdStore`(同)・`FirestoreLineWebhookEventIdStore`
  (`firestore_line_webhook_event_id_adapter.py`)の3者に対して、フェーズ続き367・369・371と
  同種のASTベースのメソッド一致検証を実施した。3者いずれも`has_processed`・`mark_processed`
  をシグネチャ(位置引数名・キーワード専用引数名)完全一致で実装していることをASTで確認した
  (メソッド欠落・余剰なし。`__init__`はProtocol側に定義がないため対象外、想定通り)。本件は
  文書化・検証のみでコード変更は伴わない。回帰確認として`python3 -I -m unittest discover -s
  prototype -p "test_*.py"`(29ファイル・379件、変更なし)・`python3 -I schema/validate_test_
  cases.py`(32件、変更なし)を実行しいずれもパス(回帰なし)を確認した。ideas.mdに新規アイデア
  2件(大和総研が内藤証券から運用を受託するネット取引システム「Financial Plate/WB4」への不正
  アクセス〈2026年10月14日発生・15日公表、最大631名〉対応一次診断「ないとうのぞかれパシャっと」
  〈小規模・自動起業可能〉、同テーマの証券会社向け委託先取引システムベンダー横断不正アクセス
  早期警戒プラットフォーム〈投資・大規模、presentations.mdにも追記〉、いずれもideas.md内検索
  で重複なし初出確認済み)を追加した。実LLM/Stripe/GCP/Firestore/LINE/Billing API接続・
  支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回
  発生していないためpending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の運営
  方針確認について、オーナーへの直接プッシュ通知は前回〈2026-12-11 09:00 UTC〉から約9時間・
  24時間未満のため今回は再通知を見送り)。
  次回候補: (1)実Firestore接続確認・実デプロイはオーナー承認待ちの範囲のため未着手、
  (2)course-set-pasha・aircon-pasha・line-reservation-aiの各venture自身の次回選定フェーズで
  llm-api-cost-estimate.mdをHaiku 5.5/Sonnet 5.5/Opus 5.5へ是正する(フェーズ続き369のsurvey
  参照)、(3)forklift-pashaの料金表見出し行の旧世代名残存を同venture側で再確認、(4)本venture
  内の他Protocol/InMemory/Firestoreトリオについてもう棚卸しを行い、未検証のものが残っていれば
  次回以降の候補とする(フェーズ続き367・369・371・372で主要トリオの検証は一巡した可能性が
  高く、次回はまず棚卸し自体を行う)、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-11 18:00 UTC(フェーズ続き372: 詳細は上記。`LineWebhookEventIdStore
  Protocol`トリオのASTメソッド一致検証。文書・検証のみ、コード変更なし)


- フェーズ続き373(2026-12-12 01:00 UTC定例更新、フェーズ続き372次回候補(4)「本venture内の他Protocol/InMemory/Firestoreトリオについてもう棚卸しを行い、未検証のものが残っていれば次回以降の候補とする」対応): 7venture中最も更新が止まっていた本venture(kura-pasha、前回最終更新フェーズ続き372・2026-12-11 18:00 UTC)を今回も選定した。まず`prototype/`配下の全`*.py`から`class .*Protocol`定義を棚卸しし(grep)、InMemory実装・Firestore実装の両方が揃っている完全なトリオのうち、フェーズ続き367・369・371・372で未検証のものとして`StripeEventIdStoreProtocol`(`stripe_webhook.py`)・`InMemoryStripeEventIdStore`(同)・`FirestoreStripeEventIdStore`(`firestore_stripe_event_id_adapter.py`)の3者を特定した。フェーズ続き367・369・371・372と同種のASTベースのメソッド一致検証(位置引数名・キーワード専用引数名のシグネチャ完全一致、`__init__`はProtocol側に定義がないため対象外)を実施し、3者いずれも`has_processed`・`mark_processed`を完全一致で実装していることを確認した(メソッド欠落・余剰なし)。本件は検証のみでコード変更は伴わない。回帰確認として`python3 -I -m unittest discover -s prototype -p "test_*.py"`(29ファイル・379件、変更なし)・`python3 -I schema/validate_test_cases.py`(32件、変更なし)を実行しいずれもパス(回帰なし)を確認した。ideas.mdに新規アイデア2件(偽警告ポップアップ→電話誘導型「サポート詐欺」被害自己診断&直後対応チェックリスト生成「サポート詐欺かもパシャっと」〈小規模・自動起業可能〉、同テーマの通信事業者・端末メーカー・決済事業者向け誘導検知・早期ブロック連携基盤〈投資・大規模、presentations.mdにも追記〉、いずれもideas.md内「サポート詐欺」「ロマンス詐欺」検索で0件、初出確認済み)を追加した。実LLM/Stripe/GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の運営方針確認について、オーナーへの直接プッシュ通知は前回〈2026-12-11 23:00 UTC、dda002b〉から約2時間・24時間未満のため今回は再通知を見送り)。
  次回候補: (1)実Firestore接続確認・実デプロイはオーナー承認待ちの範囲のため未着手、(2)course-set-pasha・aircon-pasha・line-reservation-aiの各venture自身の次回選定フェーズでllm-api-cost-estimate.mdをHaiku 5.5/Sonnet 5.5/Opus 5.5へ是正する(フェーズ続き369のsurvey参照、継続)、(3)forklift-pashaの料金表見出し行の旧世代名残存を同venture側で再確認、(4)本venture内の残るProtocol/InMemory/Firestoreトリオ(`LinkingCodeStoreProtocol`/`InMemoryLinkingCodeStore`/`firestore_linking_code_adapter.py`、`UsageCounterStoreProtocol`/`InMemoryUsageCounterStore`/`firestore_usage_counter_adapter.py`、`UserProfileStoreProtocol`・`WorkshopStoreProtocol`は複数ファイルに同名定義が分散しているため横断的な一致確認も含む)について、同種のASTメソッド一致検証を次回以降の候補とする、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-12 01:00 UTC(フェーズ続き373: 詳細は上記。`StripeEventIdStoreProtocol`トリオのASTメソッド一致検証。文書・検証のみ、コード変更なし)

- フェーズ続き374(2026-12-12 08:00 UTC定例更新、フェーズ続き373次回候補(4)「本venture内の残るProtocol/InMemory/Firestoreトリオ(`LinkingCodeStoreProtocol`/`InMemoryLinkingCodeStore`/`firestore_linking_code_adapter.py`、`UsageCounterStoreProtocol`/`InMemoryUsageCounterStore`/`firestore_usage_counter_adapter.py`)についての同種のASTメソッド一致検証」対応): 7venture中最も更新が止まっていた本venture(kura-pasha、前回最終更新フェーズ続き373・2026-12-12 01:00 UTC)を今回も選定した。`LinkingCodeStoreProtocol`(`workshop_linking.py`、`save`/`get`/`delete`/`items`の4メソッド)については、同Protocol型を2つの異なるコレクション(`pending_links`・`pending_workshop_invites`)に使う設計(linking-code-store-firestore-adapter-design.md・invite-code-store-firestore-adapter-design.md)のため、`InMemoryLinkingCodeStore`(同ファイル)に加え、Firestore側の2実装`FirestorePendingLinkStore`・`FirestoreWorkshopInviteStore`(いずれも`firestore_linking_code_adapter.py`)の両方を対象にASTベースのメソッド一致検証を実施した。検証の結果、`get`/`delete`/`items`は3者(Protocol・InMemory・各Firestore実装)いずれも完全一致したが、`save`の第2引数名が`FirestoreWorkshopInviteStore`のみ`workshop_id`(Protocol・InMemory・`FirestorePendingLinkStore`は`user_id`)と異なっていた。同ファイルの`FirestoreWorkshopInviteStore`docstring(「フィールド名(`user_id`ではなく`workshop_id`)以外はFirestorePendingLinkStoreと設計方針が完全に一致する」)の記載どおり意図的な差分であることをまず確認し、さらに`workshop_linking.py`内の実際の呼び出し箇所(`issue_linking_code_on_follow`内`store.save(code, user_id, now)`・`issue_invite_code_for_workshop`内`invite_store.save(code, workshop_id, now)`)がいずれも位置引数渡しでキーワード引数名に依存していないことを確認し、Protocolの構造的型付け(duck typing)上は非互換を生じない設計上許容された差分であると判断した(バグではなく、次回以降の修正候補にも挙げない)。続いて`UsageCounterStoreProtocol`(`usage_counter_workshop.py`、`get`/`set`/`increment_or_reset`の3メソッド)・`InMemoryUsageCounterStore`(同)・`FirestoreUsageCounterProvider`(`firestore_usage_counter_adapter.py`)の3者についても同種のAST検証を実施し、3メソッドいずれも位置引数名完全一致(欠落・余剰なし)を確認した。本件は検証のみでコード変更は伴わない。回帰確認として`python3 -I -m unittest discover -s prototype -p "test_*.py"`(29ファイル・379件、変更なし)・`python3 -I schema/validate_test_cases.py`(32件、変更なし)を実行しいずれもパス(回帰なし)を確認した。ideas.mdに新規アイデア2件(ジュピターショップチャンネル運営の3通販サイト〈ショップチャンネルECサイト・うちのね、・CanauBi〉不正アクセス〈2026年12月5〜7日発生・12月10日公表、氏名・生年月日漏えい可能性50,770件、氏名・電話番号・メールアドレス漏えい確認641件〉対応一次診断「ブランドまたぎのぞかれパシャっと」〈小規模・自動起業可能〉・その投資版〈投資・大規模、presentations.mdにも追記〉、いずれもideas.md内「うちのね、」「CanauBi」「50,770」検索で0件、初出確認済み。既出の「ショップチャンネルのぞかれパシャっと」〈2026-11-19追加、約15,000件・不正ログイン事案〉とは発生時期・件数・対象サイトが異なる別事案であることを確認した上で追加)を追加した。本フェーズ開始時にもHEADがdetached状態であることを検知した(`git fetch origin main`後に確認した結果、detached HEAD〈515623e〉とorigin/mainは実際には同一コミットを指しており分岐はなかった。ローカルの`main`ブランチ参照のみが古い状態〈17d6d17〉だったため、`git checkout -B main origin/main`でローカルmainをHEADへ付け直して復旧した。データ損失・未反映コミットは発生していない)。実LLM/Stripe/GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の運営方針確認について、オーナーへの直接プッシュ通知は前回〈2026-12-11 23:00 UTC〉から約9時間・24時間未満のため今回は再通知を見送り)。
  次回候補: (1)実Firestore接続確認・実デプロイはオーナー承認待ちの範囲のため未着手、(2)course-set-pasha・aircon-pasha・line-reservation-aiの各venture自身の次回選定フェーズでllm-api-cost-estimate.mdをHaiku 5.5/Sonnet 5.5/Opus 5.5へ是正する(フェーズ続き369のsurvey参照、継続)、(3)forklift-pashaの料金表見出し行の旧世代名残存を同venture側で再確認、(4)`UserProfileStoreProtocol`・`WorkshopStoreProtocol`は複数ファイル(`usage_counter_workshop.py`等)に同名定義が分散しているため、本venture内に残る最後の棚卸し対象として横断的なASTメソッド一致確認を次回以降の候補とする、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-12 08:00 UTC(フェーズ続き374: 詳細は上記。`LinkingCodeStoreProtocol`〈2実装〉・`UsageCounterStoreProtocol`トリオのASTメソッド一致検証、意図的な引数名差分1件を確認・バグなしと判定。文書・検証のみ、コード変更なし)

- フェーズ続き375(2026-12-12 15:00 UTC定例更新、フェーズ続き374次回候補(4)「`UserProfileStoreProtocol`・`WorkshopStoreProtocol`は複数ファイルに同名定義が分散しているため、本venture内に残る最後の棚卸し対象として横断的なASTメソッド一致確認」対応): 7venture中最も更新が止まっていた本venture(kura-pasha、前回最終更新フェーズ続き374・2026-12-12 08:00 UTC)を今回も選定した。本フェーズ開始時に`git status`がHEAD detached状態(直前フェーズ・2026-12-12 14:00 UTCコミットそのものを指す状態)であることを検知したが、`git fetch origin main`でHEADとorigin/mainが同一コミットであり分岐がないことを確認した上で`git checkout -B main origin/main`によりデータ損失なく解消した(push不要)。`UserProfileStoreProtocol`・`WorkshopStoreProtocol`が`portal_session.py`と`usage_counter_workshop.py`の2ファイルに同名で定義されている件についてASTベースのメソッド一致検証を実施した。結果、`portal_session.py`側の2つのProtocolは`usage_counter_workshop.py`側の同名Protocolよりメソッド数が少ない「局所的に絞ったサブセット」であり(`UserProfileStoreProtocol`は`get_workshop_id`の1メソッドのみ、`WorkshopStoreProtocol`は`get_contractor_user_id`・`get_stripe_customer_id`の2メソッドのみ)、`portal_session.py`自身のdocstringに「実体はusage_counter_workshop.UserProfileStoreProtocol/WorkshopStoreProtocolを渡す想定」と明記されている設計であることをまず確認した。続いて、このサブセットの各メソッドのシグネチャ(引数名)が、実際に渡される`InMemoryUserProfileStore`・`InMemoryWorkshopStore`(いずれも`usage_counter_workshop.py`)・`FirestoreWorkshopStore`(`firestore_workshop_adapter.py`)の対応メソッドと完全一致することをASTで確認し、欠落・引数名の差分はいずれもなかった(バグなしと判定。本件はフェーズ続き367・369・371・372・374で検証した他のProtocol/InMemory/Firestoreトリオとは異なり、同名Protocolが複数ファイルに存在する構造そのものの安全性を検証した点が新規)。これにより、フェーズ続き374次回候補(4)で予告していた本venture内の主要なProtocol/実装間の整合性検証は一巡したと判断する。本件は検証のみでコード変更は伴わない。回帰確認として`python3 -I -m unittest discover -s prototype -p "test_*.py"`(29ファイル・379件、変更なし)・`python3 -I schema/validate_test_cases.py`(32件、変更なし)を実行しいずれもパス(回帰なし)を確認した。ideas.mdに新規アイデア2件(個人事業主・フリーランス向け「もしも」の事業用デジタルアカウント引継ぎマニュアル生成「じぎょうひきつぎパシャっと」〈小規模・自動起業可能〉・その発展版〈投資・大規模、presentations.mdにも追記〉、いずれもideas.md内検索で重複なし初出確認済み。既出の「終活・生前整理ヒアリングAI」「デジタル遺品整理士向け」ツールとは、本人が現役で事業を営む段階で事業用デジタル資産に絞って自ら準備する点、対象が私生活ではなく事業継続性である点で前提が異なり重複しないことを確認した)を追加した。実LLM/Stripe/GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していないためpending-approval.mdには状況記録のみ追記(2026-11-08 08:00 UTC記載の運営方針確認について、オーナーへの直接プッシュ通知は前回〈2026-12-11 23:00 UTC〉から約16時間・24時間未満のため今回は再通知を見送り)。
  次回候補: (1)実Firestore接続確認・実デプロイはオーナー承認待ちの範囲のため未着手、(2)course-set-pasha・aircon-pasha・line-reservation-aiの各venture自身の次回選定フェーズでllm-api-cost-estimate.mdをHaiku 5.5/Sonnet 5.5/Opus 5.5へ是正する(フェーズ続き369のsurvey参照、継続)、(3)forklift-pashaの料金表見出し行の旧世代名残存を同venture側で再確認、(4)本venture内の主要Protocol/実装トリオの棚卸しは一巡したため、次回はcourse-set-pashaのREADME.md肥大化対処(フェーズ447・448で2回連続見送り中)等、他venture側の持ち越し課題への横展開を検討する、(5)他venture・アイデア領域の前進。
- 最終更新: 2026-12-12 15:00 UTC(フェーズ続き375: 詳細は上記。`UserProfileStoreProtocol`・`WorkshopStoreProtocol`の複数ファイル間ASTメソッド一致検証、サブセット設計・バグなしと判定。文書・検証のみ、コード変更なし)
