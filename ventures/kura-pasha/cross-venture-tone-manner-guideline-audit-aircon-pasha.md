# cross-venture-tone-manner-guideline-audit-aircon-pasha.md(フェーズ408)

フェーズ402次回候補(3)「他venture側のtone-and-manner-guideline.md相当ドキュメントに
ついても、本フェーズと同種の『プロアクティブ送信通知』と『生成ブロック中の即時返信』の
混同・一覧漏れが無いか横並びで点検する」に対応し、aircon-pashaを対象に実施した
(course-set-pasha・line-reservation-aiは次回以降に継続)。

## 点検方法

aircon-pasha/prototype配下を`grep -n "_NOTICE\s*=\|_MESSAGE\s*="`で機械的に走査し、
メッセージ定数を洗い出した上で、各定数がaircon-pasha/tone-and-manner-guideline.mdの
「用途別文言一覧」表に掲載済みかを突き合わせた。

## 発見内容

`cloud_function_webhook.py`内に、kura-pashaの`TRIAL_PERIOD_OVER_NOTICE`・
`PAYMENT_SUSPENDED_NOTICE`・`SUBSCRIPTION_CANCELED_NOTICE`に相当する「生成ブロック中に
業者へその場で返す即時返信」3件が存在するにもかかわらず、本表から漏れていたことを
発見した。

| 定数 | 出典設計書 | test_cloud_function_webhook.pyでの確認 |
|---|---|---|
| `GENERATION_PAUSED_MESSAGE` | trial-end-notification-design.md 4節 | `reply_text`アサーション(886・922・1005・1136行目) |
| `PAYMENT_SUSPENDED_MESSAGE` | payment-failure-dunning-design.md 3節・6節 | `reply_text`アサーション(1075・1097・2686行目) |
| `SUBSCRIPTION_CANCELED_MESSAGE` | subscription-canceled-immediate-block-design.md | `reply_text`アサーション(1168・1192・1230・1258行目) |

kura-pashaフェーズ402の不整合は「プロアクティブ送信文言と生成ブロック中即時返信文言が
同名・類似名で2系統存在し、片方(即時返信側)だけが表から漏れていた」という**混同型**
だったが、aircon-pashaの不整合は性質が異なる。aircon-pashaのtone-and-manner-
guideline.mdには、対応するプロアクティブ送信通知(`trial_end_scheduler.py`・
`payment_recovery_notification.py`・`subscription_cancellation_notification.py`等)
自体がそもそも一度も掲載されていなかったため、「同名文言の混同」ではなく、生成ブロック中
即時返信3件が**単純に未掲載のまま残っていた**形の不整合だった。

## 是正内容

aircon-pasha/tone-and-manner-guideline.mdの「用途別文言一覧」表に上記3行を追加した
(見出しはいずれも既存の他フォールバック群と同様「なし」、方針4と矛盾しないことを確認)。
あわせて、プロアクティブ送信通知群(`trial_end_scheduler.py`・
`payment_recovery_notification.py`・`subscription_cancellation_notification.py`・
`blocked_but_billing_owner_notification.py`・`payment_suspension_owner_notification.py`・
`enqueue_fallback_owner_notification.py`・`deletion_candidate_final_confirmation.py`)は
運営(オーナー)向けまたはscheduler起点の定期送信であり、本表が対象とする「生成フロー内の
即時応答」とは性質が異なるカテゴリとして明示的に対象外のまま据え置く方針を追記し、将来の
棚卸しで「表に無い=見落とし」と誤認されないようにした。

是正はaircon-pasha/tone-and-manner-guideline.mdへのドキュメント追記のみで、
`prototype/*.py`内のコード・文言は一切変更していない。回帰確認として
`python3 -I -m unittest discover -s prototype -p "test_*.py"`(aircon-pasha、890件)を
実行しパス(回帰なし)を確認した。

## 残る課題

- course-set-pasha・line-reservation-aiのtone-and-manner-guideline.md相当ドキュメントの
  同種横並び点検は未実施のまま残る(フェーズ402次回候補(3)、継続)。
- event-komiguai-pasha・forklift-pasha・oshien-pashaは単発購入モデル・非サブスクモデル等
  構成が異なるため、まず「生成ブロック中の即時返信」という概念自体が各ventureに存在するかの
  有無確認から要する(本監査の対象外、次回以降の検討課題)。
