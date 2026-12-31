# Cloud Monitoringログベース指標・アラートポリシー設計(フェーズ192・新規作成)

runtime-dependency-switching-design.md 5.3節が「本venture未作成の
cloud-monitoring-alert-policy-design.md相当文書への横展開を次回候補とする」と
記載していた課題に対応し、本ファイルを本venture向けに新規作成する。
kura-pasha/cloud-monitoring-alert-policy-design.md 4節(フェーズ265、Firestore
ランタイム依存構築失敗アラート)と同型の設計を横展開するが、本ventureには
aircon-pasha・course-set-pasha・kura-pashaが備える「chatbot意図分類失敗」系の
既存アラート(1〜3節相当)は存在しない(1. 現状の棚卸しの通り、本ventureは
LINE非依存・Webフォーム+メール通知構成でchatbot自体が無いため)。したがって
本ファイルはFirestoreランタイム依存構築失敗アラートのみを対象として新規作成する。

実際のGCPプロジェクト上での指標・アラートポリシー作成作業自体は、既存のオーナー
承認待ち事項(実Firestoreプロジェクト・GCPアカウントの開設)の範囲内であり本フェーズ
では実行しないが、承認・プロジェクト作成後に即座に設定できるよう設定値をここで
確定しておく。

## 1. ログベース指標(Log-based Metric)

- 種別: カウンタ型(該当ログ1件ごとに1カウント)。
- 名前(案): `forklift_pasha_firestore_runtime_dependency_construction_failure_count`
  (kura-pashaの命名規則`<venture-prefix>_firestore_runtime_dependency_
  construction_failure_count`を踏襲し、将来同一GCPプロジェクト配下で複数venture分を
  運用する際の指標名衝突を避けるため`forklift_pasha_`接頭辞を付与する)。
- フィルタ(Logging クエリ言語):
  ```
  resource.type="cloud_run_revision"
  jsonPayload.event="firestore_runtime_dependency_construction_failed"
  severity="ERROR"
  ```
  `resource.type`は他venture側のcloud-functions-generation-decision.mdの確定
  (2nd gen / Cloud Run functions、Googleが新規プロジェクトでの1st gen新規作成を
  停止済みのため他venture共通で選択の余地がない)を踏襲する。本ventureには同種の
  決定文書がまだ無いため、本節の記載をもって本venture側の世代選択の確定記録とする。
  `service_name`・`revision_name`等の具体的なリソースラベル値は実プロジェクト作成後
  (4関数デプロイ後)でなければ確定できないため、引き続き要確認として残す。
- ログ出力側(runtime-dependency-switching-design.md 5.2節の擬似コード内
  `logger.exception(...)`)は現状メッセージ文字列のみで`event`キーを持たないため、
  他venture同様に結合実装フェーズで
  `logger.exception(..., extra={"json_fields": {"event": "firestore_runtime_dependency_construction_failed"}})`
  相当の構造化ログに揃える必要がある(本フェーズは設計のみ、`.py`実装への反映は
  次回候補)。
- severityをERRORとする理由: 本事象は「フラグON時に実Firestore接続が必要な場面で
  接続できていない」という設定・権限上の不具合であり、5.3節の整理の通り顧客影響
  (チェックアウト失敗・5xx応答・定期スケジューラ処理の未実行)を伴うため。

## 2. アラートポリシー

- 条件: 上記ログベース指標が「直近60分間で合計1件以上」発生した場合に発火する
  しきい値アラート(`count > 0`, ローリングウィンドウ60分, アラート集計は`sum`)。
  kura-pashaフェーズ265と同じく、フラグON時の構築失敗は即時表面化させる方針
  (5.1節)のため、しきい値を緩める理由がない。
- 通知チャネル: 本venture固有の対外(フリート事業者・紹介元団体)向け通知経路は
  Webフォーム+メール通知構成(tech-stack.md)であり運営者自身向けではないため、
  本アラートにはそのまま流用しない。他venture同様にCloud Monitoring標準のメール
  通知チャネル(`OWNER_ALERT_EMAIL_PLACEHOLDER`)を運営者自身向けの技術監視用途
  として新規に用いる。実際の送信先メールアドレス設定は、GCPプロジェクト作成
  (既存承認待ち事項)後にオーナー自身がCloud Monitoringコンソール上で設定する想定
  とし、本ドキュメントではプレースホルダのみを定義する。
- 対象関数は、本ファイル新規作成時点(フェーズ192)の4つ(`get_checkout_runtime_
  dependencies()`・`get_stripe_runtime_dependencies()`・
  `get_deletion_confirmation_runtime_dependencies()`・
  `get_trial_end_email_runtime_dependencies()`)に加え、その後の各フェーズで実
  コード化された`get_reissue_runtime_dependencies()`(access-url-reissue-
  http-entry-point-design.md)・`get_payment_failure_reminder_runtime_
  dependencies()`(payment-failure-reminder-scheduler-design.md)・
  `get_form_submission_runtime_dependencies()`(web-form-raw-text-assembly-
  design.md)の3つを合わせた計~~7つ~~**8つ**(`get_initial_registration_runtime_
  dependencies()`〈initial-registration-http-entry-point-design.md、フェーズ318〉
  を追加。フェーズ350で発見・是正した陳腐化記載、詳細はフェーズ350追記を参照)に
  増えている(本フェーズで発見・是正した陳腐化記載。`get_budget_cap_auto_disable_
  runtime_dependencies()`〈billing-budget-cap-safeguard-design.md〉は実Firestore
  接続ではなく実Billing API接続の切替のみを扱うため対象外)。ログベース指標・
  アラートポリシーはいずれも1節の共通`event`名で検知するため、関数ごとに個別の
  指標・ポリシーを分ける必要はない(kura-pashaが意図分類失敗とFirestore構築失敗の
  2指標に分けた理由は検知対象の種類が異なるためであり、本venture側の8関数はいずれも
  検知対象が同一〈Firestoreランタイム依存構築失敗〉であるため、kura-pashaとは異なり
  1指標に集約する)。

## 3. スコープ外(引き続き次回以降の課題)

- 1節のログ出力側(`.py`実装)への`event`フィールド構造化反映は、実
  `google-cloud-firestore`導入・本venture用Firestoreアダプタ設計(access-token-
  store-firestore-adapter-design.md以外の3関数向けアダプタ設計)とセットの結合実装
  フェーズに持ち越す。
- `resource.type`のリソースラベル値(`service_name`等)は、実プロジェクト作成後に
  7関数それぞれのデプロイ単位を確認して確定する。
- `get_checkout_runtime_dependencies()`(LP/フォーム経由のチェックアウト起点、
  5.3節)で発生した場合の申込者向けエラー表示自体の文面設計は、本ファイルの
  範囲外(承認後の結合実装フェーズでの別途検討)。
- 実際のログベース指標・アラートポリシーの作成(`gcloud logging metrics create`
  および`gcloud alpha monitoring policies create`相当の操作)は、GCPプロジェクト
  作成後にオーナー承認の範囲内で実施する。

最終更新: 2026-10-26 01:00 UTC (フェーズ192: runtime-dependency-switching-design.md
5.3節の次回候補「本venture未作成のcloud-monitoring-alert-policy-design.md相当
文書への横展開」に対応し、本ファイルを新規作成。kura-pashaフェーズ265の
Firestoreランタイム依存構築失敗アラート設計(同ファイル4節)を横展開したが、
本ventureにはchatbot意図分類失敗系の既存アラートが無いため、Firestore構築失敗
アラートのみを対象とした。これでkura-pasha・aircon-pasha・course-set-pasha・
forklift-pashaの4venture全てにFirestoreランタイム依存構築失敗アラート設計が
揃った。残る横展開先はline-reservation-aiのみ。)

追記(フェーズ193・2026-10-26 09:00 UTC): line-reservation-ai側がフェーズ続き348
(2026-10-26 04:00 UTC)で自ventureのcloud-monitoring-alert-policy-design.mdを
新規作成済みであることを確認した。したがって上記「残る横展開先はline-reservation-ai
のみ」は解消済みであり、本設計(Firestoreランタイム依存構築失敗アラート)は
kura-pasha・aircon-pasha・course-set-pasha・forklift-pasha・line-reservation-aiの
5venture全てに揃った。詳細はREADME.mdフェーズ193を参照。

追記(フェーズ350・2026-12-31 15:57 UTC): 2節が「対象関数は計7つに増えている」と
記載していた件数が、現状のprototype/配下の実装と乖離していたことを発見した。
`grep -rln "^def get_.*runtime_dependencies" prototype/*.py`で全件を機械的に
洗い出したところ、initial-registration-http-entry-point-design.md(フェーズ318・
2節の7関数確定より後に新規作成)で実装された`get_initial_registration_runtime_
dependencies()`(prototype/initial_registration_handler.py)が2節の列挙から
漏れていた。この関数も他の7関数と同じく、実GCPプロジェクト承認後にInMemory実装から
実Firestore接続へ切り替える対象(現状は`InMemoryAccessTokenStore`・
`InMemoryFleetOperatorStore`を返す)であり、`get_budget_cap_auto_disable_
runtime_dependencies()`(実Billing API接続のみを扱うため対象外、2節既述)とは異なり
対象に含めるべき関数である。したがって2節の「計7つ」は「計8つ」が正しく、本ログ
ベース指標・アラートポリシーの検知対象関数は結合実装フェーズで8関数目として
`initial_registration_handler.py`側のログ出力にも`event`フィールドの構造化反映
(3節既述の対応)を行う必要がある。ドキュメントの記載修正のみでコード変更は伴わず、
既存テスト29ファイル(`python3 -I prototype/run_all_tests.py`)・schema検証11件
(`python3 -I schema/validate_test_cases.py`)をいずれも独立実行で再検証しパス
(回帰なし)を確認した。実GCP/Firestore/Stripe API接続、支払い・アカウント作成・
外部公開・送信は本フェーズでも一切行っていない。
