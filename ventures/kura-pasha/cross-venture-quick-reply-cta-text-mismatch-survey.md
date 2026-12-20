# cross-venture-quick-reply-cta-text-mismatch-survey.md

## 目的

フェーズ続き392(push-delivery-quick-reply-cta-text-mismatch-design.md)で発見し
フェーズ続き393で是正した、本venture(kura-pasha)固有のバグ――
「`PushBackedReplyClient`/`daily_scheduler.py`経由のLINE Push送信では`quick_reply`
(postbackボタン)が実際には添付されない・添付できないにもかかわらず、通知本文が
『下のボタンから有料プランをお選びください』等、ボタンの存在を前提とした文言のままに
なっていた」という不整合パターンが、他の6venture(course-set-pasha・forklift-pasha・
oshien-pasha・aircon-pasha・event-komiguai-pasha・line-reservation-ai)にも存在するかを
横展開で確認する(cross-venture-third-party-leak-check-survey.md等、既存の横断サーベイと
同じ方針)。

## 調査方法

各venture配下の`prototype/*.py`を対象に、(1) `quick_reply`という語の有無、
(2) `ReplyClient`系プロトコル・`PushBackedReplyClient`相当のPush経由アダプタの有無、
(3) 「下のボタンから」「下記ボタン」「ボタンから」等ボタンの存在を前提とした通知文言の有無、
をgrepで突合した。

## 結果

- **aircon-pasha: 該当なし(構造的に影響を受けない設計)。**
  本venture同様`PushBackedReplyClient`クラスが存在する(`cloud_function_webhook.py`)が、
  実装が異なる。`reply()`内部で`_build_push_reply_flex_message(message_text, quick_reply)`
  を呼び出し、`quick_reply`をプレーンテキストのPushではなくFlex Messageの実ボタンへ
  変換してから`push_client.send_flex_message()`で送信している。トライアル終了通知
  (`trial_end_scheduler.py`)も同じく`send_flex_message()`を使っており、「下のボタンから」
  という文言の前提(実際にボタンが添付されること)と実装が一致している。
  本venture(kura-pasha)が今回是正した「plain textのみでquick_replyを黙殺する」設計上の
  弱点をaircon-pashaは元から持っていなかった。

- **course-set-pasha: 該当なし(quick_reply概念自体が存在しない)。**
  `PushBackedReplyClient.reply()`のシグネチャが`(self, reply_token, message_text)`のみで
  `quick_reply`引数を持たず、`cloud_function_webhook.py`全体に`quick_reply`・
  「下のボタン」等ボタン前提の文言も一切存在しない(grep 0件)。本venture自体がLINEの
  postbackボタンによるCTA導線を採用していないため、今回のバグの前提条件(「ボタンを
  前提とした文言」と「ボタンを実際には送れない経路」の組み合わせ)自体が存在しない。

- **forklift-pasha・line-reservation-ai: 該当なし(別チャネル/別UI機構)。**
  grepでヒットした「ボタンから」はいずれもLINEのquick_replyとは無関係で、forklift-pasha
  は`plan-selection.html`というWebフォームのHTMLボタン、line-reservation-aiも
  `[プランを見る・登録する]ボタン`というWebフォーム/LPのボタンへの言及であり、
  LINE Push配信時にのみ欠落しうるquick_replyの話ではない。forklift-pashaの該当通知は
  `trial_end_email_scheduler.py`からも分かる通りメール配信が主経路であり、同じ機構の
  不整合は構造的に発生しない。

- **oshien-pasha・event-komiguai-pasha: 該当なし(quick_reply未使用)。**
  両venture配下に`quick_reply`という語自体が存在せず(grep 0件)、LINE Push配信で
  ボタン添付を前提とする通知文言も確認できなかった。

## 結論

今回kura-pashaで発見・是正したバグは、「LINE Push経由でのプレーンテキスト送信に
quick_replyを渡しても黙殺される」という共通のLINE Messaging API上の制約と、
「本文でボタンの存在を前提とした文言を使う」設計判断の**両方**が揃って初めて顕在化する。
aircon-pashaは前者の制約自体をFlex Message化で回避済み、残り5ventureは後者の設計判断
(ボタン前提の文言+quick_reply)自体を採用していないため、いずれも本バグの対象外である。
横展開での追加是正は不要と判断し、本サーベイをクローズする。

## 実施区分・承認事項

本サーベイは既存コードの横断調査・文書化のみであり、各venture側のコード変更は
一切行っていない(aircon-pashaのFlex Message実装・course-set-pashaのquick_reply
不使用はいずれも既存設計の確認にとどまる)。実LLM/Stripe/GCP/Firestore/LINE/Billing
API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
新規アクションは発生していない。
