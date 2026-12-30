# event-komiguai-pasha 公開までのチェックリスト(フェーズ119時点)

目的: 設計・実装・テストは完了しているが、実際の稼働にはオーナー承認が必要な外部サービス
設定が複数残っている。オーナーがpending-approval.mdを一つずつ確認する際に迷わないよう、
本ventureに関わる承認待ち事項を依存順に並べ、承認後すぐ着手できる作業内容を1箇所にまとめる。
aircon-pasha(フェーズ289)・kura-pasha(フェーズ196)・course-set-pasha(フェーズ266)・
line-reservation-ai(フェーズ続き286)・forklift-pasha・oshien-pashaと同型の整理であり、
7venture中これまで本checklistが未作成だった唯一のventureだったため今回新規作成した
(INDEX.mdにも追記)。

## 現状(実装・検証済み、追加作業不要)

- 申込フォーム(event-information/organizer入力)・問い合わせフォームのHTTPエントリポイント
  (inquiry-form-http-entry-point-design.md・submit-event-form-http-entry-point-design.md)、
  都度決済(one-time-checkout-no-account-design.md)のCheckout Session発行・Stripe Webhook
  受信/署名検証/イベントディスパッチ(stripe-checkout-session-params-design.md・
  stripe-webhook-signature-verification-design.md・stripe-event-idempotency-design.md)、
  結果ページのTTL付きアクセス制御・配信失敗時の返金判定(result-page-ttl-access-design.md・
  ttl-expiry-result-delivery-refund-design.md)、冪等性キーの重複検出・書き込み競合制御
  (idempotency-key-duplicate-detection-firestore-query-design.md・
  idempotency-key-write-conflict-control-design.md)はいずれも設計・プロトタイプコード
  (prototype/)・InMemory相当のモック/スタブによるテスト252件・schema検証22件まで完了
  (2026-12-30 04:57 UTC時点で`python3 -I -m unittest discover -s prototype -p
  "test_*.py"`・`python3 -I schema/validate_test_cases.py`を再実行し確認。フェーズ119
  作成時点の「184件」という記載は、その後のフェーズで追加された新規テストファイル増分を
  反映しておらず陳腐化していたため本フェーズで是正)。
- LLMによるイベント告知文生成(llm-system-prompt-draft.md)・出力品質検証方針
  (llm-quality-verification-plan.md・output-samples-validation.md)、料金プラン
  (pricing-plan.md、月間開催件数ベース3プラン)・単価試算(unit-economics-estimate.md)は
  机上設計まで完了。
- 顧客ヒアリング候補研究: 候補1(奈良NEVER LAND、オーナー兼店長 岩城吉映氏)の初回コンタクト
  文面案A・B(initial-contact-message-draft.md、フェーズ33)まで作成済み。候補2(那覇市、
  中山一朗氏)は屋号未特定のため対象外。
- Billing Budget安全策(billing-budget-cap-safeguard-design.md、月間予算500円)は
  フェーズ118で設定済み(本venture自体の都度決済モデルとGCP側コスト監視が独立した別軸で
  あることを確認済み)。

## 承認待ち事項(依存順、pending-approval.md記載の要約)

1. **実GCPプロジェクト作成 + Firestoreデータベース新規作成**(2026-10-28 06:00 UTC記載)
   `one_time_draft`コレクション(TTL24時間自動失効)・`inquiry`コレクション・
   `idempotency_key_index`コレクション等、tech-stack.md・one-time-checkout-no-account-
   design.md・ttl-expiry-result-delivery-refund-design.md・inquiry-handling-design.md・
   idempotency-key-write-conflict-control-design.mdで設計済みの実コレクション・ドキュメント
   構造のデプロイ先。本venture自体の稼働に必須の前提。
   → 承認後: 実GCPプロジェクトの作成、Firestoreデータベースの新規作成、各設計文書で
   確定済みのコレクション構造の実デプロイ・結合実装から着手。

2. **実Stripeアカウント開設**(1.と同一エントリ内に記載、本venture自体の稼働に必須)
   本人確認・銀行口座登録、本番用APIキー・Webhook署名シークレット取得、Stripe側Webhook
   エンドポイント登録(mode=paymentの都度決済Checkout Session発行先)。
   → 承認後: 実APIキー・Webhookシークレットの設定、Webhookエンドポイント登録から着手。

3. **顧客ヒアリングの実施**(2026-10-21 03:00 UTC記載)
   候補1(奈良NEVER LAND)への初回コンタクト・ヒアリング協力依頼。電話番号「0742-36-2431」
   (ticketjam.jp・eplus.jpの2ソースで一致確認済み)、メールアドレス「naraneverland@
   yahoo.co.jp」(フェーズ134で新規発見、ragnet.co.jp掲載情報)の2経路を確認済みだが、
   いずれも第三者サイト由来で公式サイト(nara-neverland.com)上での確証は未確認のまま。
   フェーズ181でWebFetch・WebSearchによる再確認を実際に試行したが、WebFetchは本セッションの
   ネットワーク許可ドメイン外のため到達不可、WebSearchでも公式サイト・電話番号は検索結果に
   出現せず、新規の裏付けは得られなかった。フェーズ197で再度WebSearchを試行し、独立する
   第4の第三者ソース(livefans.jp、会場ID5592、住所「奈良市法華寺町122-1」の会場情報)を
   確認したが、これも公式サイト自体ではなく第三者サイトであり、確証には至っていない。
   フェーズ218で再度WebSearchを試行したところ、Yahoo!マップ上に法華寺町299-1(電話番号
   0742-33-1733)という第5の断片情報が見つかったが、店名の記載自体がなく「ネバーランド」
   であるという確証はなく、かつ既存の電話番号(0742-36-2431)・住所(法華寺町122-1)とも
   一致しないため、新規候補としては採用せず「食い違う断片情報が存在する」という留意点の
   記録にとどめた。承認後の初回連絡時には、まず屋号を名乗って本人確認を行い、この電話番号
   相違を踏まえて慎重に進める必要がある。承認後も「窓口確認→文面確定→送信」の順になる見込み。
   フェーズ219でこの留意点を実運用に落とし込み、interview-rehearsal-script.mdに
   S0(通話開始直後の屋号確認、否定・不明瞭な場合は要件を伝えずに通話終了)を新設した。
   → 承認後: 電話での実連絡はオーナー自身が行うか、メール送信はGmail連携接続後に送信直前の
   毎回確認を経てのみ行う。実発信時はinterview-rehearsal-script.mdのS0を先頭で必ず実施する。

## 次回候補

上記1〜3のいずれかがオーナーから承認された場合、その着手を最優先とする。承認が得られる
までの間は、他venture・アイデア領域の前進を優先し、本venture側の軽微な記載漏れ・陳腐化
記載の棚卸しは実質的な変更が必要になった時点まで保留する(aircon-pashaフェーズ293の
「重複作業の抑制方針」と同じ考え方を踏襲)。
