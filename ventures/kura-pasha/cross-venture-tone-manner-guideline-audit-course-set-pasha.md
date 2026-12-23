# cross-venture-tone-manner-guideline-audit-course-set-pasha.md(フェーズ409)

フェーズ402次回候補(3)「他venture側のtone-and-manner-guideline.md相当ドキュメントに
ついても、本フェーズと同種の『プロアクティブ送信通知』と『生成ブロック中の即時返信』の
混同・一覧漏れが無いか横並びで点検する」の残り対象のうち、フェーズ408でaircon-pashaを、
line-reservation-aiフェーズ続き494で自venture分を実施済みのため、本フェーズでは
course-set-pashaを対象に実施した(これで対象3venture=aircon-pasha・line-reservation-ai・
course-set-pashaの横並び点検が完了)。

## 点検方法

course-set-pasha/prototype配下を`grep -n "_MESSAGE\s*="`で機械的に走査し、メッセージ定数を
洗い出した上で、各定数がcourse-set-pasha/tone-and-manner-guideline.mdの「用途別文言一覧」表に
掲載済みかを突き合わせた。

## 発見内容

`cloud_function_webhook.py`内に、aircon-pashaの`SUBSCRIPTION_CANCELED_MESSAGE`に相当する
「生成ブロック中にセッターへその場で返す即時返信」のうち1件が本表から漏れていたことを
発見した。

| 定数 | 出典設計書 | test_cloud_function_webhook.pyでの確認 | 本表への掲載状況(点検前) |
|---|---|---|---|
| `GENERATION_PAUSED_MESSAGE` | trial-end-notification-design.md 4節 | `reply_text`アサーション(1372・1463行目) | 掲載済み |
| `PAYMENT_SUSPENDED_MESSAGE` | payment-failure-dunning-design.md | `reply_text`アサーション(該当なし、`assertNotEqual`1586行目のみ) | 掲載済み |
| `SUBSCRIPTION_CANCELED_MESSAGE` | subscription-canceled-immediate-block-design.md相当(`_is_subscription_canceled`) | `reply_text`アサーション(1659・1731行目) | **未掲載** |

course-set-pashaの不整合は、aircon-pashaフェーズ408と同型の「単純な掲載漏れ」であり
(kura-pashaフェーズ402のような同名文言の混同型ではない)、`GENERATION_PAUSED_MESSAGE`・
`PAYMENT_SUSPENDED_MESSAGE`の2件は既に掲載済みだった一方、`SUBSCRIPTION_CANCELED_MESSAGE`
1件のみが漏れていた点がaircon-pasha(3件まとめて未掲載)とは異なる。

## 是正内容

course-set-pasha/tone-and-manner-guideline.mdの「用途別文言一覧」表に上記1行を追加し
(見出しは既存の他フォールバック群と同様「なし」)、直下の「解約完了/取り消し通知」
(`subscription_cancellation_notification.py`、プロアクティブ送信)とは送信契機が異なる
別文言である旨を注記として追加した。是正はcourse-set-pasha/tone-and-manner-guideline.mdへの
ドキュメント追記のみで、`prototype/*.py`内のコード・文言は一切変更していない。

回帰確認として`python3 -I -m unittest discover -s prototype -p "test_*.py"`
(course-set-pasha、963件)・`python3 -I schema/validate_test_cases.py`(course-set-pasha、
22件)を実行しいずれもパス(回帰なし)を確認した。

## 残る課題

- フェーズ402次回候補(3)の対象3venture(aircon-pasha・line-reservation-ai・
  course-set-pasha)はいずれも点検完了。event-komiguai-pasha・forklift-pasha・
  oshien-pashaは単発購入モデル・非サブスクモデル等構成が異なるため、まず「生成ブロック中の
  即時返信」という概念自体が各ventureに存在するかの有無確認から要する(本監査群の対象外、
  次回以降の検討課題)。
