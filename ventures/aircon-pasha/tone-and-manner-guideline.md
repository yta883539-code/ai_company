# メッセージ統一トーン&マナーガイドライン(フェーズ103)

character-limit-fallback-design.md「残課題」1点目(フォールバック通知文言の最終確定は
tone-and-manner-guideline.md相当のドキュメントが本ventureにまだ無いため別途整理する)に対応し、
line-reservation-ai/tone-and-manner-guideline.mdの構成(基本方針→用途別メッセージ文言→
未検証の仮説→次のステップ候補)を踏襲しつつ、本venture固有の事情を反映した文書を新設する。

## line-reservation-aiとの前提の違い

line-reservation-aiは「店舗↔顧客」の双方向会話で、送信先は常に顧客(エンドカスタマー)
1種類だった。本ventureはLINE公式アカウントの相手方が常に業者本人(依頼者と直接LINEで
やり取りしない単方向バッチ処理、README.md参照)であり、かつ`completion_report.body`・
`care_guide.body`の2つは業者がそのまま依頼者へ転送する運用が正規ルート
(first-generation-self-check-design.md、character-limit-fallback-design.md)という
line-reservation-aiには無い構造を持つ。そのため本ガイドラインは、対象読者が異なる
2種類の文面を明確に区別することを最優先の基本方針とする。

## 基本方針

1. **文面の宛先を「依頼者向け」と「業者向け」の2種類に明確に区別し、絶対に混在させない**
   - 依頼者向け: `completion_report.body`(作業完了報告)・`care_guide.body`
     (お手入れ案内)。業者が精査せずそのまま転送する前提(first-generation-self-check-design.md)
     のため、業者向けの案内文言(接続テスト確認案内・入力不足の再送依頼等)を一切混入させない。
   - 業者向け: 上記2つ以外の全て(接続テスト確認案内、入力不足時の再送依頼、上限超過時の
     フォールバック通知、対象外案内(厳守事項6)、解約・プラン変更案内(厳守事項6a)、
     意思確認応答(厳守事項6a(iv)))。依頼者へ転送されることを想定しない、業者本人向けの
     操作案内という位置づけを明示する。
   - 2種類が同一LINE応答内で共存しうる場合(例: 上限超過フォールバック通知は業者向けのみ、
     通常生成時の接続テスト確認案内は業者向け文言が末尾に付記される)は、
     first-generation-self-check-design.mdの方針(依頼者向けフィールド自体は変更せず、
     応答組み立て側で末尾に別メッセージとして付記する)を全ての業者向け文言に共通のルールとする。

2. **依頼者向け文面は「ですます調・絵文字不使用」を厳格に維持する(厳守事項8)**
   course-set-pashaのSNS投稿文とは異なり、依頼者への実務連絡文としての性質上、絵文字は
   使用しない(sns-blog-example-observation.mdフェーズ100で確認した独立系業者自身のSNS
   発信スタイル(絵文字を積極使用する傾向)とは別に、本サービスの出力はあくまで実務連絡文
   としての体裁を優先する既定方針を維持する)。断定的な効果・効能の記述をしない
   (厳守事項2)、専門的判断に踏み込まない(厳守事項1)という既存ルールも「トーン」の一部として
   ここに集約する。

3. **業者向け文面も同じくですます調・絵文字不使用で統一する**
   これまで個別に設計してきた業者向け文言(下記「用途別文言一覧」参照)を確認したところ、
   いずれも絵文字を使わないですます調で統一されており、依頼者向けと業者向けで文体の
   トーン自体に差は無かった(差があるのは宛先の区別と、業者向け文言に許容される
   「操作案内」としての事務的な言い回しの度合いのみ)。この既存の実態を本ガイドラインで
   明文化し、今後新規に業者向け文言を追加する際の既定ルールとする。

4. **見出し記法を統一する**
   業者向け文言のうち、依頼者へ転送してはならないことを強調する必要がある注記には
   「【ご確認のお願い】」(first-generation-self-check-design.md)のような【】見出しを用いる。
   フォールバック通知・対象外案内・意思確認応答のように、それ自体が独立した1つの返信として
   完結する文言には見出しを付けない(見出しは「本来の生成物に付記される注記」であることを
   示す記号として使う、という役割分担をここで明確化する)。

5. **謝罪表現の使いどころ**
   業者側の入力に起因しない失敗(上限超過によるフォールバック、想定外エラー)では
   「恐れ入りますが」程度の軽い謝意を1回のみ添える(line-reservation-aiの
   「謝罪はしつこくしすぎない」方針を踏襲)。業者側の操作(入力不足の再送依頼)を促す
   文言では過度な謝罪は不要とする。

## 用途別文言一覧(既存文言の集約・確認)

| 用途 | 宛先 | 既存文言の出典 | 見出し使用 |
|---|---|---|---|
| 接続テスト/初回生成確認案内 | 業者向け | first-generation-self-check-design.md | 【ご確認のお願い】 |
| 入力不足時の再送依頼(厳守事項7) | 業者向け | llm-system-prompt-draft.md厳守事項7 | なし |
| 対象外案内(会員管理等、厳守事項6) | 業者向け | llm-system-prompt-draft.md厳守事項6 | なし |
| 上限超過時のフォールバック通知 | 業者向け | character-limit-fallback-design.md | 検討要(下記参照) |
| 解約意図案内(厳守事項6a(i)) | 業者向け | subscription-cancellation-flow-design.md | なし |
| プラン変更案内(厳守事項6a(ii)) | 業者向け | subscription-cancellation-flow-design.md | なし |
| 意思確認応答(厳守事項6a(iv)) | 業者向け | llm-system-prompt-draft.md厳守事項6a(iv) | なし |
| 作業完了報告(出力1) | 依頼者向け | llm-system-prompt-draft.md厳守事項3 | (該当なし、本文そのもの) |
| お手入れ案内(出力2) | 依頼者向け | llm-system-prompt-draft.md厳守事項4 | (該当なし、本文そのもの) |
| 連携コード解決成功案内(`LINKING_SUCCESS_MESSAGE`) | 業者向け | user-account-linking-design.md 3節 | 検討要(下記参照) |
| 連携コード送信依頼(`LINKING_REQUIRED_MESSAGE`) | 業者向け | user-account-linking-design.md 3節 | 検討要(下記参照) |
| トライアル終了/生成回数上限によるブロック中の返信(`GENERATION_PAUSED_MESSAGE`) | 業者向け | `cloud_function_webhook.py`(trial-end-notification-design.md 4節) | なし(2026-12-22追記) |
| 決済失敗によるブロック中の返信(`PAYMENT_SUSPENDED_MESSAGE`) | 業者向け | `cloud_function_webhook.py`(payment-failure-dunning-design.md 3節・6節) | なし(2026-12-22追記) |
| 解約確定によるブロック中の返信(`SUBSCRIPTION_CANCELED_MESSAGE`) | 業者向け | `cloud_function_webhook.py`(subscription-canceled-immediate-block-design.md) | なし(2026-12-22追記) |

いずれも確認した範囲で絵文字は使用されておらず、方針2・3と矛盾しない。上記の一覧化により、
今後新設する業者向け文言(例: llm-quality-verification-plan.md実施後に判明する未対応
ケース向けの文言)がどちらの宛先に属し見出しが必要かを判断しやすくする。

(2026-12-22追記: kura-pashaフェーズ402が発見した「プロアクティブ送信通知」と「生成
ブロック中の即時返信」の混同・一覧漏れの横並び点検(同フェーズ次回候補(3))を本venture
向けに実施した結果、上記3行(`GENERATION_PAUSED_MESSAGE`・`PAYMENT_SUSPENDED_MESSAGE`・
`SUBSCRIPTION_CANCELED_MESSAGE`、いずれも`process_message_event()`が生成ブロック中に
業者へその場で返す即時応答で、`test_cloud_function_webhook.py`の`reply_text`アサーションで
固定文言と確認済み)が本表から漏れていたことを発見し追加した。kura-pashaと異なり、本venture
は`trial_end_scheduler.py`・`payment_recovery_notification.py`・
`subscription_cancellation_notification.py`等のプロアクティブ送信通知自体がそもそも本表に
一度も載っていなかったため、「同名の2種類の文言が混同される」形の不整合ではなく、ブロック中
即時返信3件が単純に抜けていた形の不整合だった。プロアクティブ送信通知群(上記3ファイル・
`blocked_but_billing_owner_notification.py`・`payment_suspension_owner_notification.py`・
`enqueue_fallback_owner_notification.py`・`deletion_candidate_final_confirmation.py`)は
運営(オーナー)向けまたは業者向けの別カテゴリとして本表の対象外のまま据え置き、本表には含め
ない方針とする(いずれも「生成1回ごとの応答」ではなくscheduler等からの定期送信であり、
本表の「用途別文言一覧」が対象とする生成フロー内の応答とは性質が異なるため)。この区別は
kura-pashaのtone-and-manner-guideline.mdに倣い明記した。詳細は
cross-venture-tone-manner-guideline-audit-aircon-pasha.md(kura-pasha配下)参照。本追記は
ドキュメントのみでコード変更は伴わない。)

## フォールバック通知文言の最終確定

character-limit-fallback-design.mdの例文
「生成結果が長くなりすぎたため、報告文を作成できませんでした。恐れ入りますが、入力
メモを少し短くして再度お送りください。」を、本ガイドラインの方針4・5に照らして検証する。

- 宛先は業者向けであり、依頼者へ転送されることを想定しない文言である旨は
  character-limit-fallback-design.md本文で既に明記済み。
- 見出し要否: 本文言は「フォールバック通知そのものが1件の独立した返信」であり、
  通常の生成物(completion_report等)に付記される注記ではないため、方針4に従い
  【】見出しは付けない方針を採用する(現行の例文どおりで確定)。
- 謝罪の度合い: 「恐れ入りますが」1回のみで方針5と整合。過度な謝罪(「大変申し訳
  ございません」等)への変更は不要と判断する。
- 以上により、character-limit-fallback-design.mdの例文はトーン&マナーガイドラインとの
  整合確認が完了し、確定文言として扱ってよいと結論する。同ファイルの「残課題」1点目は
  本ドキュメントの新設をもって解消済みとする。

## 連携コード関連文言の最終確定

user-account-linking-design.md 3節「未検証・残課題」に残っていた、`process_message_event()`
(`prototype/cloud_function_webhook.py`、フェーズ113実装)の`LINKING_SUCCESS_MESSAGE`
(「連携が完了しました。テスト送信をお試しください。」)・`LINKING_REQUIRED_MESSAGE`
(「先に連携コードの送信が必要です。お申込みフォーム送信完了画面またはメール記載の6文字の
連携コードを、このトークにそのまま送信してください。」)を、本ガイドラインの方針に照らして
検証する。

- 宛先: いずれも業者向け(依頼者に転送されることを想定しない操作案内)であり、design 3節
  本文の記載と一致する。
- 見出し要否: いずれも「それ自体が独立した1件の返信として完結する」文言であり、
  completion_report等の生成物に付記される注記ではないため、方針4に従い【】見出しは
  付けない方針を採用する(現行の実装どおりで確定)。
- ですます調・絵文字不使用: 両文言とも該当し、方針2・3と矛盾しない。
- 謝罪表現: `LINKING_REQUIRED_MESSAGE`は業者側の操作(コード未送信・再送信)を促す文言で
  あり、方針5「業者側の操作を促す文言では過度な謝罪は不要」に従い謝罪表現を含めない現行の
  文言で確定する(誤入力・期限切れ・施工メモの先送り送信のいずれであっても業者側の追加操作
  一つで解決するため、謝意を挟む必要はないと判断する)。`LINKING_SUCCESS_MESSAGE`も同様に
  完了報告であり謝罪表現は不要。
- design 3節が「連携コード自体が見つからない(未連携・期限切れ・入力ミス等)」と「未連携の
  まま施工メモを送った」を区別しない設計とした点(この時点では技術的に区別する手段がない
  ため)は、`LINKING_REQUIRED_MESSAGE`が原因を問わず同一の次アクション(6文字コードの
  送信)を促す内容になっており、トーン上も矛盾しないことを確認した。
- 以上により、`LINKING_SUCCESS_MESSAGE`・`LINKING_REQUIRED_MESSAGE`はトーン&マナー
  ガイドラインとの整合確認が完了し、確定文言として扱ってよいと結論する。
  user-account-linking-design.md 3節・「未検証・残課題」の該当項目は本ドキュメントの
  更新をもって解消済みとする。

## 未検証の仮説(要検証)

- 業者向け文言(特にフォールバック通知・対象外案内)が実際に業者から見て「事務的すぎて
  冷たい」と感じられないか、それとも操作案内としては簡潔な方が好まれるかは、実LLM・
  実LINE API接続後の運用、またはcustomer-interview-design.mdのヒアリングで確認する
  必要がある未検証事項として残る。
- sns-blog-example-observation.mdフェーズ100で確認した「独立系業者自身のSNS発信は
  絵文字を積極的に使う傾向がある」という観察が、本サービスの出力(絵文字不使用)への
  評価にどう影響するか(「実務連絡としては絵文字なしが望ましい」と感じるか、逆に
  「素っ気ない」と感じるか)は、フェーズ104でcustomer-interview-design.md「C. 内容・
  体験の検証」に質問11として反映済み(全13問→全14問に変更)。実際の回答傾向の確認は
  実ヒアリング実施(オーナー承認待ち)まで引き続き未検証のまま残る。

## 次のステップ候補

- 上記「未検証の仮説」2点目を、customer-interview-design.mdのヒアリング項目
  (C. 内容・体験の検証、質問8〜10)に追加する形で反映する。
- ~~`check_message_length_within_line_limit()`のprototype/post_generation_checks.pyへの
  実装・配線(character-limit-fallback-design.md「残課題」3点目、実LLM・実LINE API接続
  待ちのため引き続き未着手)。~~ → (陳腐化記載・2026-11-30 21:00 UTC是正、フェーズ431:
  本項目は本ドキュメント作成〈フェーズ104〉より後のフェーズ105で既に実装・配線済み
  (character-limit-fallback-design.md「残課題」参照、純粋なテキスト処理・分岐ロジックの
  ため実LLM・実LINE API接続を待たずに着手できたと判明)であり、さらにフェーズ359・360で
  対象フィールドを4件追加・呼び出し元ガードも拡張済みだった。実装自体は実API接続を
  必要としなかったにもかかわらず「実LLM・実LINE API接続待ちのため未着手」という誤った
  前提のまま本節が長期間更新されずに残っていた、本venture内で繰り返し見つかっている
  横展開先ファイルの残課題節が追いつかないまま放置される同種のパターン(unfollow-billing-
  faq.md等と同型)。コード変更なし、ドキュメント整理のみ。
- 候補12関連(フランチャイズ加盟候補2・13・14の連絡チャネル確認要否整理)、またはオーナーの
  初回コンタクト承認可否を待つ間の他領域の前進。
