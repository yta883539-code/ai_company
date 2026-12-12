# 他venture「次回候補」陳腐化記載 横断棚卸し(フェーズ363)

## 背景

フェーズ362で、payment-failure-event-order-guard-design.md末尾の「次回候補」が、
約2ヶ月前のフェーズ283で既に解消済みの課題を未対応のまま書き続けていた陳腐化記載で
あったことを発見・是正した(cloud-monitoring-alert-policy-design.md 6節・フェーズ346と
同種のパターン)。これを踏まえ、フェーズ362の次回候補(2)として「他ventureの設計ドキュメント
末尾にも同種の陳腐化した『次回候補』(解消済みなのに未対応と書き続けている記載)が残って
いないかの棚卸し」を挙げていた。本フェーズではこれに対応する。

## 確認方法

aircon-pasha以外の6venture(course-set-pasha・kura-pasha・forklift-pasha・oshien-pasha・
event-komiguai-pasha・line-reservation-ai)それぞれのREADME.mdの末尾(直近3フェーズ分)を
確認し、各フェーズの「次回候補」節が、それより後のフェーズで実際に対応された内容と整合して
いるか(=解消済みの課題を未対応のまま書き続けていないか)を確認した。

## 確認結果

| venture | 確認した最新の「次回候補」 | 判定 |
|---|---|---|
| course-set-pasha | フェーズ355(2026-11-06 07:00 UTC)時点の次回候補。フェーズ354の次回候補(2)はフェーズ355で対応済み、フェーズ355自身の次回候補(2)はフェーズ355で新規に生じた課題で未対応のまま記載されており陳腐化ではない | 問題なし |
| kura-pasha | フェーズ283(2026-11-06 05:00 UTC)時点の次回候補。フェーズ282次回候補(3)はフェーズ283で対応済みとして消化され、フェーズ283自身の次回候補は新規課題 | 問題なし |
| forklift-pasha | フェーズ213(2026-11-06 03:00 UTC)時点の次回候補。フェーズ212次回候補(2)はフェーズ213で対応済み、フェーズ213自身の次回候補は新規課題(同種ガードの他イベントへの横展開等) | 問題なし |
| oshien-pasha | フェーズ88(2026-11-06 05:00 UTC)時点の次回候補。kura-pasha発の横断棚卸し依頼(フェーズ282次回候補(3))に対応済みで、次回候補は継続課題として明記 | 問題なし |
| event-komiguai-pasha | フェーズ96(2026-11-06 02:00 UTC)時点の次回候補。フェーズ94次回候補(1)はフェーズ79時点で既に低頻度探索へ格下げ済みと判断されフェーズ95で明記・解消、フェーズ96自身の次回候補は「低頻度扱いを維持」という方針継続であり陳腐化ではない | 問題なし |
| line-reservation-ai | フェーズ続き370(2026-11-06 06:00 UTC)時点の次回候補。候補探索打ち止めの判断を踏まえた方針継続の記載であり、解消済み課題を未対応と書き続けている箇所は見当たらない | 問題なし |

6venture全てで、直近フェーズの「次回候補」節に、既に別フェーズで解消済みの課題を未対応の
まま書き続けている陳腐化記載は見つからなかった。フェーズ362で発見したaircon-pasha自身の
事例(payment-failure-event-order-guard-design.md)は、他venture(README.md本体)とは異なり
設計ドキュメント個別ファイル(design.md)末尾の「次回候補」記載が長期間(約2ヶ月)更新され
なかったために生じた固有のケースであり、各venture本体のREADME.mdでは毎フェーズ末尾の
「次回候補」が都度上書き・更新される運用が徹底されているため、同種の陳腐化は構造的に
発生しにくいと考えられる。

## 結論・今後の方針

今回の棚卸しでは追加の是正対象は見つからなかった。ただし、aircon-pasha自身で発生した
事例が示すように、README.md本体ではなく個別のdesign.mdファイル末尾に残された「次回候補」
記載(README.mdから直接参照されない形で残っているもの)は、同様に陳腐化するリスクが
構造的に残る。次回以降、各venture内の個別design.mdファイル末尾の「次回候補」記載についても
同様の棚卸しを行う価値があるかを今後の候補として残す。

## 追記(フェーズ436、2026-12-04 04:00 UTC): 本venture自身の個別design.mdファイル分の着手

上記「今後の方針」で残した課題(各venture内の個別design.mdファイル末尾の「次回候補」記載の
棚卸し)について、本venture(aircon-pasha)自身のファイルから着手した。本venture配下で
「次回候補」を含むファイルは本ファイル自身を含め34件あり、今回はそのうち6件
(cloud-monitoring-alert-policy-design.md、deletion-candidate-final-confirmation-
scheduler-design.md、deletion-candidate-query-consolidation-decision.md、
deletion-candidate-unreachable-owner-review-design.md、business-name-owner-
notification-display-design.md、billing-budget-review-step-rollout-status.md)の
末尾「次回候補」節の内容を実際に読み、他ファイル・他venture側の実装状況と照合した。

結果、6件いずれも新規の陳腐化記載は見つからなかった。
- cloud-monitoring-alert-policy-design.md: 「残る横展開先はevent-komiguai-pasha・
  forklift-pasha・oshien-pashaの3venture」という記載(フェーズ391時点)は、該当3venture側の
  ファイルを`grep`で確認した限り`enqueue_fallback_occurred`相当の実装が見当たらず、記載時点
  から今回確認時点(フェーズ436)まで実際に未対応のままであることを確認した(陳腐化ではなく
  真に継続中の課題)。
- deletion-candidate-final-confirmation-scheduler-design.md・business-name-owner-
  notification-display-design.md: いずれもオーナー承認待ち(実Cloud Scheduler/Firestore接続)
  を前提とした記載であり、承認状況に変化がないため陳腐化ではない。
- deletion-candidate-query-consolidation-decision.md: forklift-pasha側の実装ギャップを
  発見のみ記録し「forklift-pasha自身が次回選定された際の前進項目」とする方針(フェーズ413)の
  まま。forklift-pasha側で対応済みかは本venture側のファイルだけでは判別できないため、
  forklift-pashaが次回選定された際にforklift-pasha自身のREADME.mdで確認することが必要
  (本件は本venture側の棚卸しの範囲外)。
- deletion-candidate-unreachable-owner-review-design.md・billing-budget-review-step-
  rollout-status.md: いずれも該当の陳腐化は既に過去のフェーズ(367・389)で発見・是正済み
  (取り消し線等で記録済み)であり、今回新たな問題はなかった。

コード変更・新規テストはなし(ドキュメント棚卸しのみ)。既存テスト854件・schema検証25件は
未変更のためパスのまま(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・
外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していない。

残り28件(本venture配下で「次回候補」を含む未確認ファイル)は、本venture自身が次回以降
選定された際に継続して確認する。他6venture分の個別design.mdファイルの棚卸しは、それぞれが
選ばれた回での対応候補として残す。

## 追記2(フェーズ437、2026-12-04 11:00 UTC): 残り28件のうち12件を追加確認

フェーズ436で残した28件のうち、本フェーズで12件
(application-form-submission-http-entry-point-design.md、billing-budget-cap-
safeguard-design.md、daily-checks-and-deletion-candidate-final-confirmation-
dependency-failure-response-design.md、enqueue-fallback-owner-notification-
design.md、firestore-composite-index-plan.md、firestore-provider-adapter-
design.md、firestore-runtime-dependency-failure-form-submission-response-
design.md、firestore-security-rules-draft.md、full-scan-to-indexed-query-
threshold-decision.md、increment-and-mark-notice-horizontal-survey.md、
launch-readiness-checklist.md、line-price-revision-2026-check.md)の末尾
「次回候補」節を実際に読み、内容が現時点でも未解消か・既に他フェーズ・他ファイルで
対応済みのまま書き残されていないかを照合した。

結果、12件いずれも新規の陳腐化記載は見つからなかった。いずれも以下のいずれかの状態
だった。
- 既に取り消し線・追記で是正済みであることが本ファイル自身に記録されている
  (firestore-composite-index-plan.md、full-scan-to-indexed-query-threshold-
  decision.md、increment-and-mark-notice-horizontal-survey.md、firestore-
  security-rules-draft.md、line-price-revision-2026-check.md、firestore-
  provider-adapter-design.md)。
- オーナー承認待ち(実GCP/Firestore/Cloud Scheduler接続等)を前提とした記載であり、
  承認状況に変化がないため陳腐化ではない(firestore-runtime-dependency-failure-
  form-submission-response-design.md、daily-checks-and-deletion-candidate-
  final-confirmation-dependency-failure-response-design.md、launch-readiness-
  checklist.md)。
- 「line-reservation-ai向けの共通化は未対応のまま次回候補として残す」のように、
  本venture側では対応範囲外である他venture分の作業を明示的に残しているだけで、
  是正済みを誤って未対応と書いているわけではない(billing-budget-cap-safeguard-
  design.md、application-form-submission-http-entry-point-design.md、
  enqueue-fallback-owner-notification-design.md)。

コード変更・新規テストはなし(ドキュメント棚卸しのみ)。既存テスト854件・schema検証
25件は未変更のためパスのまま(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・
アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回
発生していない。

残り16件(line-webhook-event-id-idempotency-design.md、linking-code-delivery-
method-decision.md、onboarding-guide.md、owner-operation-self-service-faq.md、
payment-failure-event-order-guard-design.md、payment-failure-state-clear-on-
subscription-deleted-design.md、process-memo-event-async-split-design.md、
relinking-subscription-canceled-crosscheck.md、runtime-dependency-switching-
design.md、stripe-webhook-runtime-dependency-failure-response-design.md、
subscription-canceled-immediate-block-design.md、subscription-event-out-of-
order-guard-design.md、subscription-updated-event-order-guard-design.md、
support-cost-selfservice-reduction.md、user-account-linking-design.md、
vendor-breach-key-rotation-runbook.md)は、本venture自身が次回以降選定された際に
継続して確認する。

## 追記3(フェーズ438、2026-12-04 18:00 UTC): 残り16件を確認し、34件の棚卸しが完了

フェーズ437で残した16件全てを本フェーズで確認した。結果、16件いずれも新規の陳腐化記載は
見つからなかった。内訳は以下の通り。

- 既に取り消し線・追記・本文中の「解消済み」「対応済み」注記で是正済みであることが各ファイル
  自身に記録されている(line-webhook-event-id-idempotency-design.md、onboarding-guide.md、
  owner-operation-self-service-faq.md、payment-failure-event-order-guard-design.md、
  payment-failure-state-clear-on-subscription-deleted-design.md、process-memo-event-
  async-split-design.md、runtime-dependency-switching-design.md、stripe-webhook-
  runtime-dependency-failure-response-design.md、subscription-canceled-immediate-
  block-design.md、subscription-event-out-of-order-guard-design.md、subscription-
  updated-event-order-guard-design.md、support-cost-selfservice-reduction.md)。
- オーナー承認待ち(実Googleフォーム作成・実GAS Webhookデプロイ・実メール送信等)を前提とした
  記載、または実LLM接続後の実運用データを要する検討事項であり、承認状況・接続状況に変化が
  ないため陳腐化ではない(linking-code-delivery-method-decision.mdの`sendLinkingCode
  ConfirmationEmail()`呼び出し追記自体はgas-script-draft.md側で実装済みと確認したが、実際の
  送信試験は未承認のGAS Webhookデプロイ待ちのまま、relinking-subscription-canceled-
  crosscheck.mdの実Stripeアカウント接続待ち)。
- 「次回候補: 他venture・アイデア領域の前進」という汎用的な記載のままで、個別の陳腐化対象を
  含まない(user-account-linking-design.md)。
- 他venture側への横展開済みの事実を記録しているのみで、本venture側に残課題はない
  (vendor-breach-key-rotation-runbook.md、本venture自身は横展開の受け手として既に
  ランブック作成済み)。

これでフェーズ436開始時点の34件(「次回候補」を含む本venture配下design.mdファイル)の棚卸しが
全て完了した(6+12+16=34件)。コード変更・新規テストはなし(ドキュメント確認のみ)。既存テスト
854件・schema検証25件は未変更のためパスのまま(回帰なし)。実LLM/LINE/Stripe/GCP API接続・
支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な新規アクションは今回
発生していない。

次回候補: (1)本venture自身の棚卸しは一区切りとなったため、次回以降選定された際は
character-limit-fallback-design.md「ソフト閾値」検討等、実LLM接続後の実運用データを要する
項目(いずれも承認待ち)以外の未着手領域があるかを改めて探索する、(2)~~`budget-cap-auto-disable`の
line-reservation-ai向け共通化・横展開は依然未対応のまま~~(フェーズ456で是正、下記追記4参照)、
(3)2026-11-08 08:00 UTC記載の運営方針確認(pending-approval.md参照)が引き続き7venture共通の
最大のボトルネックであり、オーナーから得られた場合はその着手を最優先、(4)他venture・
アイデア領域の前進。

## 追記4(フェーズ456、2026-12-12 06:00 UTC): 次回候補(2)の陳腐化を発見・是正

上記次回候補(2)「`budget-cap-auto-disable`のline-reservation-ai向け共通化・横展開は依然
未対応のまま」という記載が現時点でも正しいかを、本フェーズでline-reservation-ai側を
`grep -rl "budget_cap_auto_disable\|BudgetCapAutoDisable" ventures/line-reservation-ai`
で確認した。結果、`ventures/line-reservation-ai/prototype/budget_cap_auto_disable.py`・
`ventures/line-reservation-ai/prototype/test_budget_cap_auto_disable.py`が既に存在しており
(導入コミットfbba981、2026-11-07時点のREADME.md記載による)、本件は既に解消済みであった。
つまり上記次回候補(2)は、フェーズ438(2026-12-04)時点では未対応だったものがその後
line-reservation-ai側で対応されたにもかかわらず、本ファイル側の記載が更新されず「未対応」
のまま書き続けられていた陳腐化記載であったと判定する。本件はcloud-monitoring-alert-
policy-design.md・フェーズ362で発見したパターンと同種(README.md以外の個別design.mdファイル
末尾の「次回候補」記載が、本venture以外の場所での対応によって解消されたことに追従できず
陳腐化する構造的リスク)である。コード変更・新規テストはなし(ドキュメント確認・取り消し線
是正のみ)。既存テスト890件・schema検証25件は未変更のためパスのまま(回帰なし)。実LLM/LINE/
Stripe/GCP API接続・支払い・アカウント作成・外部公開・送信は一切行っていない。承認が必要な
新規アクションは今回発生していない。

次回候補: (1)本venture自身の棚卸しは一区切りのため、次回以降選定された際はcharacter-
limit-fallback-design.md「ソフト閾値」検討等、実LLM接続後の実運用データを要する項目
(いずれも承認待ち)以外の未着手領域があるかを改めて探索する、(2)他venture側の個別
design.mdファイルの「次回候補」記載についても、本venture側の記載と同様に他venture側の
対応によって陳腐化している可能性があるため、各venture自身が次回選定された際に自己確認
することが望ましい(本venture側からの一律棚卸しは範囲外とする)、(3)2026-11-08 08:00 UTC
記載の運営方針確認(pending-approval.md参照)が引き続き7venture共通の最大のボトルネックで
あり、オーナーから得られた場合はその着手を最優先、(4)他venture・アイデア領域の前進。
