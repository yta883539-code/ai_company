# 実GCPプロジェクト作成の承認ハードルを下げるための請求額上限(Billing Budget)安全策

## 背景
pending-approval.md(2026-10-23 12:00 UTC記載)に記録した「実GCPプロジェクトの作成(課金設定を
含む)・Firestoreデータベースの新規作成」の承認依頼は、本時刻(2026-11-11 04:00 UTC)時点で
約19日間オーナーからの回答が無いまま保留が続いている。他venture5件の同種依頼(最古は
aircon-pasha等で約1ヶ月超)も同様に保留中であり、「課金設定を含む」という表現が、実際の
想定コスト(unit-economics-estimate.md参照、無料枠を使い切った最悪ケースでも1店舗あたり
月間0.1〜2.6円程度)に比べて重く響き、承認判断を先送りさせる一因になっている可能性がある。
本ドキュメントは、実行(アカウント作成・課金設定)そのものは行わず、承認依頼のリスクを
技術的に小さく・見積もり可能にするための設計のみを行う。

## 今回新たに確認した事実(WebSearch、2026-11-11時点)
- Firestore(Sparkプラン=無料プラン)自体は、支払い情報の登録(クレジットカード登録・
  Blazeプランへの課金アップグレード)なしで利用を開始できる。無料枠(読み取り5万回/日・
  書き込み2万回/日等)を超えた場合はエラーで止まる仕様で、超過課金は発生しない。
- 一方、本venture(hosting-platform-selection.md)が採用したCloud Run functions(旧Cloud
  Functions 2nd gen)は、内部でCloud Build・Artifact Registry等Sparkプランの対象外サービスに
  依存するため、Blazeプラン(課金設定・クレジットカード登録)への切り替えが実質必須である
  (Firestore単体の制約ではなく、サーバーレス関数実行環境側の制約)。したがって「Firestoreは
  無料だがCloud Run functionsを使うなら課金設定が要る」という切り分けを明確にできた。
- 2026年2月3日以降、Cloud Storageのバケット作成・維持にも課金設定(Blazeプラン)が必須に
  なったことを確認したが、本ventureはCloud Storageを利用しない設計(firestore-data-model.md
  のみ)のため本件は影響しない(念のため記録)。

## 提案: Billing Budget(予算アラート)+ 閾値到達時の自動停止による上限保証
Blazeプラン自体は課金設定(クレジットカード登録)を伴うが、「上限なく課金されうる」ことと
「課金設定が必要であること」は別の論点であり、Google Cloudの標準機能である
Cloud Billing Budgets & alertsを使えば、想定外課金のダウンサイドを承認前に確定額へ
限定できる。

1. GCPプロジェクト作成・Blazeプランへのアップグレード直後に、請求先アカウント単位で
   Billing Budgetを作成する(例: 月間500円を予算額とし、50%・90%・100%到達時にオーナー
   宛メール通知)。500円はunit-economics-estimate.mdの最悪ケース試算(プロプラン相当・
   店舗数が仮に100店舗規模まで増えても原価は無視できる水準)に対し十分な安全マージンを
   持つ値として暫定設定する(実際の店舗数が想定を超えて伸びた場合は、オーナー確認の上で
   引き上げる前提)。
2. さらに、Google Cloud公式のサンプルパターン(予算アラートをPub/SubトピックへルーティングしCloud
   Functionで受信、閾値到達時に請求先アカウントをプロジェクトから自動的にデタッチ=
   課金を強制停止する構成)を参考に、`budget-cap-auto-disable`用のCloud Functionを
   deployment-runbook.mdのデプロイ手順に追加候補として記録する。これにより、想定外の
   無限ループ・設計ミス等が発生しても、実際の課金総額が設定した上限(例: 500円)を
   超える前に自動的に止まる(バグにより「気づかないまま数万円課金され続ける」事態を
   機械的に防ぐ)。
3. 自動停止は「請求先アカウントのデタッチ」であり、Firestoreデータ自体の削除は伴わない
   (Blaze→Spark相当への縮退に近い)ため、復旧時はオーナー確認の上で請求先アカウントを
   再アタッチするだけで済む設計とする(データ損失リスクを増やさない)。

## 承認依頼への反映方針
本ドキュメントは設計のみであり、実行(GCPプロジェクト作成・課金設定・Budget作成)は
依然オーナー承認が必要なアクションのため一切行わない。pending-approval.md既存エントリ
(2026-10-23 12:00 UTC記載)自体の文面は履行記録としてそのまま保持し、新規の承認依頼
エントリも追加しない(承認を求めるアクションの実体は変わらないため)。ただし、次回
承認依頼の検討・提示時には、本ドキュメントが示す「月間500円上限のBilling Budget+
自動停止」を添えて提示することで、オーナーが判断しやすい形にすることを次回候補とする。

## 未確定・今後の課題
- 500円という暫定閾値はunit-economics-estimate.mdの試算に基づく置きの値であり、
  実際の閾値確定・通知先メールアドレスの指定はオーナー自身の判断に委ねる。
- (解消済み 2026-12-01 12:00 UTC・フェーズ続き430: aircon-pashaフェーズ433と同じ
  横展開パターンで、`budget-cap-auto-disable`用Cloud Functionの判定ロジックを
  prototype/budget_cap_auto_disable.pyとして実コード化した。実Cloud Billing API接続は
  行わず、InMemoryBillingAccountProviderによる判定ロジックの検証のみを行う。実GCP
  プロジェクト作成後に実クライアント実装へ差し替える前提は変わらない。)
  (フェーズ続き431追記: aircon-pashaフェーズ434と同じPub/Subのat-least-once配信
  重複対策を横展開した。実Cloud Billing APIでは既にデタッチ済みの請求先アカウントへ
  再度デタッチを呼ぶとエラーになりうるため、`BillingAccountProvider`に
  `is_billing_account_disabled()`を追加し、`handle_budget_alert()`がデタッチ済みかどうかを
  先に確認してから呼ぶように是正した。本design.mdへの追記がフェーズ続き431当時漏れていた
  ため、本フェーズ続き432でまとめて追記した。)
  (フェーズ続き432追記: aircon-pashaフェーズ435で発見された、`handle_budget_alert()`が
  `alert.budget_display_name`を一度も検証していない設計上の欠落〈同一Pub/Subトピックを
  他Budgetと共有した場合に誤って他venture用請求先アカウントをデタッチしうる〉が、本venture
  側の実コード化(フェーズ続き430)にも同様に存在していたことを確認した。aircon-pasha
  フェーズ435と同じ`expected_budget_display_name`引数(既定値`"line-reservation-ai-budget"`)
  を追加し是正した(テスト1件追加、既存テスト含め全件パス)。)
- 他4venture(course-set-pasha・forklift-pasha・kura-pasha・oshien-pasha)については
  同種のBilling Budget安全策の実コード化が未着手のため、次回以降の横展開候補として残す
  (aircon-pasha・line-reservation-aiの2venture分は完了)。
- (解消済み 2026-12-06 23:00 UTC・フェーズ続き442: forklift-pashaフェーズ293・
  course-set-pashaフェーズ435で実コード化されたPub/Subトリガー用`main(cloud_event, *,
  runtime_dependencies=None)`エントリポイントのラッパーが、本venture側の
  `prototype/budget_cap_auto_disable.py`には未実装のまま残っていたことを発見し是正した。
  判定ロジック本体〈`handle_budget_alert()`〉はフェーズ続き430〜432で実コード化済みだったが、
  実Cloud Functionsとしてデプロイ可能にする薄い配線のみが欠落していた。
  `get_budget_cap_auto_disable_runtime_dependencies()`・`main()`・`_demo()`を追加し、
  テスト6件を追加した。実Cloud Billing API接続は依然行わない。)
