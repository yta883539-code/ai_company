# 横断監査: event-komiguai-pashaの例外処理(フェーズ401型欠落の有無)

## 背景

フェーズ401で本venture(kura-pasha)の`process_memo_event()`に発見した欠落
(`SubscriptionCanceledError`等、深い階層で送出される専用例外が呼び出し階層の
途中で未捕捉のまま伝播し、本来返すべき利用者向けの穏当なエラー応答ではなく
素の例外伝播・500応答になってしまう構造)と同型の欠落が、他venture側にも
存在しないかを横展開で点検する運用(フェーズ401次回候補(2)、フェーズ405で
aircon-pashaを点検済み)の継続として、本フェーズでは残る2venture
(line-reservation-ai・event-komiguai-pasha)のうちevent-komiguai-pashaを対象に
実施した(フェーズ405次回候補(2)の注記どおり、line-reservation-aiは決済Webhook
関連ファイルが6種に分かれ構造差異が大きいため後回しとし、先に構造が近い
event-komiguai-pashaを点検した)。

## 点検対象

- `prototype/cloud_function_handle_stripe_webhook.py`(`main()`)
- `prototype/stripe_webhook.py`(`receive_stripe_webhook()`)
- `prototype/draft_generation_fn.py`(`DraftEventMemoMissingError`の送出元)
- `prototype/generation_retry_and_refund.py`(`GenerationError`階層の捕捉元、
  `retry_and_refund_if_needed()`)

## 確認結果

(a) event-komiguai-pashaはkura-pasha・aircon-pashaのような「LINE公式アカウント
経由のサブスクリプション」モデルではなく、Stripe Checkoutによる単発購入
(一度きりのイベント企画メモ生成)モデルであるため、`SubscriptionCanceledError`・
`MemberRemovedError`・`WorkshopNotLinkedError`に相当する概念(サブスクリプション
解約状態・組織内複数メンバーの脱退)自体が存在しない。

(b) 本venture固有の専用例外階層は`GenerationError`(`generation_retry_and_
refund.py`)とそのサブクラス`DraftEventMemoMissingError`(`draft_generation_fn.py`)
のみであり、送出元を確認したところ`draft_generation_fn.py`内の`generate_fn()`
相当の呼び出しで送出され、呼び出し側の`retry_and_refund_if_needed()`
(`generation_retry_and_refund.py`146行目)の`except GenerationError as exc:`で
最大試行回数まで確実に捕捉される設計になっている(フェーズ401のkura-pasha側欠落は
「専用例外が複数の中間呼び出し階層を素通りして最終的に未捕捉のままraiseされ続けた」
ものだが、本venture側はリトライループの直下で同一階層をまとめて捕捉しており
同型の中間階層での取りこぼしが起きる構造自体がない)。

(c) 返金API呼び出し(`refund_client.create_refund()`)が送出する例外も
`except Exception as exc: # noqa: BLE001`(172行目)で個別に捕捉され、
`outcome="refund_failed"`として呼び出し側に返す設計であり、Stripe側エラーを
握りつぶさず状況を返すというdesign 5節の既存方針どおりであることを確認した。

(d) `main()`自体にcatch-all境界が存在せず、`receive_stripe_webhook()`が想定外の
例外を送出した場合はCloud Functionsが素の500を返す点はaircon-pasha・kura-pasha
と同様だが、これはフェーズ405のaircon-pasha監査(d)で確認済みのとおり
venture固有の欠落ではなく7venture共通のfail-loud設計(Cloud Functions側の500を
LINE Platform/Stripeのリトライに委ねる方針)であり、是正対象ではない。

## 結論

event-komiguai-pashaにはフェーズ401と同型の「専用例外の中間階層での未捕捉」は
存在しない。是正不要。残る1venture(line-reservation-ai)は次回以降、決済Webhook
関連6ファイルの構造を踏まえて継続する(フェーズ405次回候補(2)を引き続き踏襲)。

本監査はコード直接確認によるドキュメント作業のみであり、コード変更は一切
伴わない。
