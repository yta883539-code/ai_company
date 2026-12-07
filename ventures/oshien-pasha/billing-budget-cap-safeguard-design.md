# 実GCPプロジェクト作成の承認ハードルを下げるための請求額上限(Billing Budget)安全策

## 背景
pending-approval.md(2026-11-08 08:00 UTC記載、7venture共通の運営方針判断)の承認依頼は、
本時刻(2026-11-13 21:00 UTC)時点で5日間オーナーからの回答が無いまま保留が続いている。
line-reservation-ai・kura-pasha・aircon-pashaの3ventureでは、2026-11-11 04:00 UTC前後に
同種の安全策設計(billing-budget-cap-safeguard-design.md)を先行して作成済みだが、本venture
(oshien-pasha)では未着手だったため、line-reservation-ai版を土台に本venture向けに横展開する。
本ドキュメントは、実行(アカウント作成・課金設定)そのものは行わず、承認依頼のリスクを
技術的に小さく・見積もり可能にするための設計のみを行う。

## 本ventureの前提の違い
- tech-stack.mdで選定済みの構成はCloud Run(2nd gen)によるWebフォーム+バックエンド統合
  サービスであり、line-reservation-ai等と同様にCloud Build・Artifact Registry等Sparkプラン
  対象外のサービスに依存するため、Blazeプラン(課金設定・クレジットカード登録)への切り替えが
  実質必須である点は共通。
- 一方、本ventureはB2C・都度利用型(当落発表後の短期間に利用が集中、pricing-plan.md参照)で
  あり、line-reservation-aiのような店舗単位の継続利用とは利用パターンが異なる。ピーク時に
  短時間でLLM呼び出し・Cloud Run実行回数が集中する可能性がある点は、Billing Budgetの閾値を
  保守的に設定すべき追加の論点として記録する。
- 本ventureにはunit-economics-estimate.md相当の原価試算文書がまだ存在しないため、閾値額は
  line-reservation-ai同様の暫定値(月間500円)をそのまま踏襲し、確定はオーナー判断に委ねる。

## 提案: Billing Budget(予算アラート)+ 閾値到達時の自動停止による上限保証
1. GCPプロジェクト作成・Blazeプランへのアップグレード直後に、請求先アカウント単位で
   Billing Budgetを作成する(例: 月間500円を予算額とし、50%・90%・100%到達時にオーナー
   宛メール通知)。500円は暫定値であり、本venture特有のピーク集中リスクを踏まえ、実際の
   利用開始後に原価試算(unit-economics-estimate.md相当)を作成した上で見直す前提とする。
2. 予算アラートをPub/SubトピックへルーティングしCloud Functionで受信、閾値到達時に請求先
   アカウントをプロジェクトから自動的にデタッチする`budget-cap-auto-disable`構成を、
   deployment-runbook.md相当のデプロイ手順に追加候補として記録する(line-reservation-aiと
   同一パターン)。
3. 自動停止は請求先アカウントのデタッチであり、Firestoreデータ自体の削除は伴わないため、
   復旧時はオーナー確認の上で請求先アカウントを再アタッチするだけで済む。

## 承認依頼への反映方針
本ドキュメントは設計のみであり、実行(GCPプロジェクト作成・課金設定・Budget作成)は
依然オーナー承認が必要なアクションのため一切行わない。次回承認依頼の検討・提示時には、
本ドキュメントが示す「月間500円上限のBilling Budget+自動停止」を添えて提示する。

## 未確定・今後の課題
- [解消済み] 本venture向けの原価試算文書(unit-economics-estimate.md相当)が無いため500円
  閾値の十分性が未検証としていたが、フェーズ119(2026-11-14)でunit-economics-estimate.mdを
  新規作成し、月額フリーパス想定利用(月6回・キャッシュなしシナリオB)で1生成あたり約7.12円、
  会員1人あたり月間約42.72円という試算値を得た。フェーズ133でこの試算値に基づき、launch-
  readiness-checklist.md「運用手順」節として会員数に応じた予算見直しトリガー(10人想定・
  8割の8人到達時)を反映した。
- [解消済み] `budget-cap-auto-disable`用Cloud Functionの実コード化は、実GCPプロジェクト
  作成後の課題として残していたが、aircon-pashaフェーズ440での横展開未着手の発見を受け、
  他venture(aircon-pasha・course-set-pasha・event-komiguai-pasha・forklift-pasha・
  kura-pasha・line-reservation-ai)と同じ判定ロジックをprototype/budget_cap_auto_disable.py
  として実コード化した(本venture固有の判定ロジックのみで、実Cloud Billing API接続は
  実GCPプロジェクト作成・承認後の課題として引き続き残る)。
- [解消済み] 残る2venture(course-set-pasha・forklift-pasha・event-komiguai-pasha)についても
  同種の設計が未着手としていたが、その後の横展開でcourse-set-pasha・forklift-pasha・
  event-komiguai-pashaいずれもbilling-budget-cap-safeguard-design.mdを作成済みであることを
  確認した(本venture側フェーズ133時点)。7venture全ての安全策設計が完了している。
- [解消済み] 上記の「実コード化した」判定ロジック(`handle_budget_alert`等)は、Pub/Sub
  トリガーの2nd gen Cloud Functionsエントリポイント(`main(cloud_event, ...)`、他6venture
  全てが実装済み)が未着手のまま残っていたことが、aircon-pashaフェーズ446の7venture横展開
  確認で発見された。本venture側prototype/budget_cap_auto_disable.pyにforklift-pasha版と
  同型のmain()・get_budget_cap_auto_disable_runtime_dependencies()を追加し、7venture全てで
  エントリポイントの配線が揃った。
