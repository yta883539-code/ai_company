# 実GCPプロジェクト作成の承認ハードルを下げるための請求額上限(Billing Budget)安全策

## 背景
line-reservation-ai(2026-11-11 04:00 UTC、フェーズ続き386)が実GCPプロジェクト・Firestore
作成の承認依頼について、Cloud Billing Budgets & alertsによる月間予算上限+閾値到達時の
自動課金停止策を設計し、aircon-pasha・kura-pasha・oshien-pashaへ横展開済み(2026-11-13
13:00 UTC・2026-11-13 21:00 UTC記載)。本venture(course-set-pasha)もpending-approval.md
(2026-10-24 09:00 UTC記載分)で同種の実GCPプロジェクト・Firestore作成の承認依頼を抱えており、
kura-pashaフェーズ側の申し送り(「残る横展開先〈course-set-pasha・forklift-pasha・
oshien-pasha〉への同種Billing Budget安全策設計の横展開」、oshien-pashaは本リポジトリの
直前フェーズで対応済み)に対応し、本venture側でも同じ安全策を設計する。残る横展開先は
forklift-pashaの1件のみとなる。

## 本venture固有の前提確認
- tech-stack.md(コンポーネント2)の通り、本ventureもline-reservation-ai同様にGCP Cloud Run
  functions(2nd gen)を採用する設計であり、line-reservation-ai側で確認済みの「Firestore
  〈Sparkプラン〉自体は課金設定なしで利用開始できるが、Cloud Run functionsはCloud Build等
  への依存によりBlazeプラン〈課金設定〉が実質必須」という切り分けはそのまま本ventureにも
  当てはまる。
- 本ventureはCloud Storageを利用しない設計(firestore-provider-adapter-design.md相当の
  Firestoreのみ)のため、Cloud Storageバケット作成の課金設定必須化は無関係(line-
  reservation-ai・kura-pasha同様の結論)。
- 想定コスト規模: unit-economics-estimate.mdの試算によれば、1オーナーあたりのLLM API原価は
  最大プラン(セッター複数・月30回)でもキャッシュなしで約267.3円/月、決済手数料込みの
  月次粗利率は約91.2%〜94.4%と見込まれる。candidate-longlist-draft.md想定の候補母数
  (ボルダリングジム等)を踏まえると、想定される全オーナー合計の月間コストは少数オーナー×
  数百円程度の水準に留まる見込み。

## 提案: Billing Budget(予算アラート)+ 閾値到達時の自動停止による上限保証
line-reservation-ai・kura-pasha・aircon-pasha・oshien-pashaのbilling-budget-cap-safeguard-
design.mdと同じ構成を本venture用に採用する。

1. GCPプロジェクト作成・Blazeプランへのアップグレード直後に、請求先アカウント単位で
   Billing Budgetを作成する。本venture固有の想定オーナー数(構造的に少数)を踏まえ、
   line-reservation-ai・kura-pasha・oshien-pashaと同じ月間500円を暫定予算額として採用する
   (aircon-pashaは1顧客あたりのLLM原価がさらに重いため独自に約52,000円を採用しており、本venture
   はそちらには揃えない。2026-12-31 21:57 UTC〈フェーズ253、event-komiguai-pasha側セッション〉
   是正: 「他ventureと同じ月間500円」という記載は、本文書作成〈2026-11-13 22:00 UTC〉時点で
   既にaircon-pashaがフェーズ378〈2026-11-13 01:00 UTC〉で500円から約52,000円へ変更済みで
   あったため作成当初から事実と異なっていた長期陳腐化であり、対象venture名を明記する形に
   訂正した)。50%・90%・100%到達時にオーナー宛
   メール通知。想定オーナー数が増え、セッター複数プランの上限(267.3円/オーナー)を
   使い切るオーナーが2件を超える規模になった場合は、オーナー確認の上で引き上げる前提とする
   (この見直しプロセス自体はフェーズ380でlaunch-readiness-checklist.mdの運用手順として
   反映済み。aircon-pashaフェーズ387・388と同種の横展開)。
2. 閾値到達時に請求先アカウントを自動デタッチして課金を機械的に停止する
   `budget-cap-auto-disable`用Cloud Function(予算アラート→Pub/Sub→Cloud Function)の
   構成も、line-reservation-ai側の設計をそのまま流用する候補としてdeployment-runbook.mdへの
   追加候補とする(本venture側は既にdeployment-runbook.mdが存在するため、実GCPプロジェクト
   作成後にこの節を追記する想定)。
3. 自動停止は請求先アカウントのデタッチのみでFirestoreデータ自体の削除を伴わないため、
   復旧時はオーナー確認の上での再アタッチのみで済む(データ損失リスクを増やさない)。

## 承認依頼への反映方針
本ドキュメントは設計のみであり、実行(GCPプロジェクト作成・課金設定・Budget作成)は
依然オーナー承認が必要なアクションのため一切行わない。pending-approval.md既存エントリ
(2026-10-24 09:00 UTC記載)自体の文面は履行記録としてそのまま保持し、新規の承認依頼
エントリも追加しない(承認を求めるアクションの実体は変わらないため)。次回承認依頼の
検討・提示時には、本ドキュメントが示す「月間500円上限のBilling Budget+自動停止」を
添えて提示する。

## 未確定・今後の課題
- 500円という暫定閾値は他ventureの値をそのまま踏襲した置きの値であり、本venture固有の
  オーナー数見込み(顧客ヒアリング未実施、customer-interview-design.md参照)を踏まえた
  精緻化は今後の課題として残す。
- `budget-cap-auto-disable`用Cloud Functionの判定ロジック自体は、line-reservation-ai・
  aircon-pashaの横展開として`prototype/budget_cap_auto_disable.py`
  (`InMemoryBillingAccountProvider`によるPub/Subメッセージ解析・100%到達時の自動停止・
  at-least-once配信重複対策)を2026-12-01 20:00 UTC〈フェーズ424〉で実装済み(テスト9件、
  既存933件+新規9件=942件いずれもパス)。実Cloud Billing API呼び出し・実際のCloud
  Functionデプロイ・deployment-runbook.mdへの追記は、実GCPプロジェクト作成後の課題として
  残る。
- (解消済み・2026-12-04 05:00 UTC〈フェーズ426〉: aircon-pashaフェーズ435・
  line-reservation-aiフェーズ続き432・event-komiguai-pashaフェーズ164が発見・是正した、
  `handle_budget_alert()`が`alert.budget_display_name`を一度も検証していない設計上の欠落
  〈同一Pub/Subトピックを他Budgetと共有した場合に誤って他venture用請求先アカウントを
  デタッチしうる〉が本venture側の同名モジュールにも存在することを確認し、同じ修正
  〈`expected_budget_display_name`引数追加、既定値`course-set-pasha-budget`〉を横展開した。
  テスト1件追加、既存942件+新規1件=943件いずれもパス)
- (解消済み・2026-11-23 23:00 UTC棚卸しで判明: 「残る横展開先(forklift-pasha)についても
  同種のBilling Budget安全策設計が未着手」という本項目は、本ドキュメント作成〈2026-11-13
  22:00 UTC〉の1時間後にあたる2026-11-13 23:00 UTCに forklift-pasha 側で
  billing-budget-cap-safeguard-design.md が新規作成済み〈line-reservation-aiの設計を
  横展開〉であり、line-reservation-ai/kura-pasha/aircon-pasha/oshien-pasha/course-set-pasha/
  forklift-pashaの6venture全てに同種のBilling Budget安全策設計が揃っていることを確認した。
  本項目は作成当時点のまま更新されず取り残されていた記載漏れ。forklift-pasha側のコード・
  文言変更は行っていない、本ファイルの記載の是正のみ)

最終更新: 2026-11-13 22:00 UTC(新規作成: line-reservation-ai/kura-pasha/aircon-pasha/
oshien-pashaのbilling-budget-cap-safeguard-design.mdをcourse-set-pasha向けに横展開。
実行〈GCPプロジェクト作成・課金設定・Budget作成〉は一切行っていない。)
最終更新: 2026-11-23 23:00 UTC(フェーズ403: 上記「未確定・今後の課題」3点目〈forklift-pasha
横展開未着手〉の記載陳腐化を発見・是正。コード変更なし、ドキュメントの是正のみ。)
最終更新: 2026-12-01 20:00 UTC(フェーズ424: line-reservation-ai/aircon-pashaの
budget_cap_auto_disable.py横展開として`prototype/budget_cap_auto_disable.py`を新規実装。
実Cloud Billing API接続・GCPプロジェクト作成・課金設定・Budget作成は一切行っていない。)
最終更新: 2026-12-06 22:00 UTC(フェーズ435: aircon-pashaフェーズ444の横展開確認時に
未確認のまま残っていた本venture側で、forklift-pasha・event-komiguai-pasha版には既に
存在するPub/Subトリガー用`main(cloud_event, *, runtime_dependencies=None)`エントリ
ポイント〈functions_framework.cloud_event想定〉が`prototype/budget_cap_auto_disable.py`
に未実装のまま残っていたことを発見し、同型のラッパーを追加した。テスト5件追加、既存944件
+新規5件=949件・schema検証22件いずれもパス。実Cloud Billing API接続・GCPプロジェクト
作成・課金設定・Budget作成は一切行っていない。)
最終更新: 2026-12-31 21:57 UTC(event-komiguai-pasha側フェーズ253: 「提案」節1がaircon-pashaを
「他ventureと同じ月間500円」のグループに含めていたが、aircon-pashaは本文書作成〈2026-11-13
22:00 UTC〉より前のフェーズ378〈2026-11-13 01:00 UTC〉で既に独自の約52,000円へ変更済みで
あり、作成当初から事実と異なっていた長期陳腐化であったため、対象venture名〈line-reservation-ai・
kura-pasha・oshien-pasha〉を明記する形に訂正した。本venture側コード変更なし、文書訂正のみ。)
