# tone-and-manner-guideline.md 横並び点検(line-reservation-ai向け)

kura-pashaフェーズ402次回候補(3)・フェーズ408次回候補(2)「他venture側のtone-and-manner-
guideline.md相当ドキュメントについても、プロアクティブ送信通知と生成ブロック中の即時返信の
混同・一覧漏れが無いか横並びで点検する」の継続分。aircon-pashaへの適用
(cross-venture-tone-manner-guideline-audit-aircon-pasha.md)に続き、本venture
(line-reservation-ai)自身のtone-and-manner-guideline.mdを対象に実施した。

## 点検方法

`prototype/cloud_function_process_event.py`を`grep`で機械的に走査し、顧客への即時返信
(`self._send(user_id, ..., now)`で送信される`_MESSAGE`定数群)を抽出した上で、
tone-and-manner-guideline.mdの記載内容と突き合わせた。

## 発見事項

aircon-pasha/course-set-pasha/kura-pashaのtone-and-manner-guideline.mdは「用途別文言一覧」
という表形式を持つのに対し、line-reservation-aiのtone-and-manner-guideline.mdはそもそも
表形式を採っておらず、「確定メッセージ」「前日リマインドメッセージ」の2つの新規メッセージ
文例のみをプローズ形式で補足する構成になっている(conversation-flow.md等で個別設計済みの
文言を前提とし、本ガイドラインは追加分のみを扱う設計のため)。

このため他venture同型の「表の行の掲載漏れ」というピンポイントな不整合ではなく、より広い
意味で「`SUSPENDED_NEW_BOOKING_MESSAGE`(新規予約受付停止中の顧客への即時返信、
`suspension_reason`が`trial_unselected`/`payment_suspended`/`cancelled`のいずれかの場合に
送信、aircon-pashaのGENERATION_PAUSED_MESSAGE/PAYMENT_SUSPENDED_MESSAGE/
SUBSCRIPTION_CANCELED_MESSAGEに相当する生成〈予約受付〉ブロック中の即時返信)が、
tone-and-manner-guideline.md自体には一度も記載されていない」ことを確認した。

`SUSPENDED_NEW_BOOKING_MESSAGE`自体はsuspension-reason-new-booking-block-design.md・
owner-settings-wireframe.md・payment-failure-dunning-design.md等、他の設計文書には
既に広く記載・検証済みであり、実装漏れや文言の不整合そのものは無い(new-booking-
suspension-guard-parity-review.mdで複数応答経路への適用範囲も確認済み)。あくまで
「顧客接点メッセージの統一トーン&マナーを一元管理する」はずのtone-and-manner-
guideline.md側に掲載されていなかった、という文書間の一覧漏れである。

BOOKING_CONFLICT_MESSAGE・BOOKING_CONFLICT_RETRY_MESSAGE・REASK_DATE_RANGE_MESSAGE等の
通常会話フロー内の文言は、tone-and-manner-guideline.mdの冒頭が明記する通り
conversation-flow.md側の守備範囲であり本ガイドラインの対象外として扱われているため、
今回の是正対象には含めない(aircon-pasha側の是正がプロアクティブ送信通知群を対象外と
明記したのと同じ考え方で、生成〈予約受付〉ブロック中の即時返信のみを対象とする)。

## 是正内容

tone-and-manner-guideline.mdに新規の節「予約受付停止中の即時返信(新規)」を追加し、
`SUSPENDED_NEW_BOOKING_MESSAGE`の文言・送信条件(`trial_unselected`/`payment_suspended`/
`cancelled`のいずれか)を記載した。確定メッセージ・前日リマインドメッセージと同じ
プローズ形式の節として追加し、表形式への構成変更は行わない(既存の文書構成を尊重)。

## 影響範囲

ドキュメント追記のみ。`prototype/cloud_function_process_event.py`等のコード変更は
一切行っていない。
