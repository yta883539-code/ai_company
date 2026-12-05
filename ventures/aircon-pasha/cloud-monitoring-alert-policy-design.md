# Cloud Monitoringログベース指標・アラートポリシー設計(事前検討)

作成日: 2026-09-25(定例更新フェーズ261)

course-set-pashaのcloud-monitoring-alert-policy-design.md(フェーズ250)が「スコープ外」
として残していた「aircon-pasha側で同種の意図分類機能を実装する場合の本設計の横展開検討」に
対応する。フェーズ260で本venture向けに実装済みの`_classify_intent_with_retry()`が出力する
WARNINGログを対象に、Cloud Monitoringのログベース指標・アラートポリシーの設定内容を事前に
設計する。実際のGCPプロジェクト上での作成作業自体は、既存のオーナー承認待ち事項(GCPプロジェクト
作成、tech-stack.md想定コンポーネント)の範囲内であり実行しないが、承認・プロジェクト作成後に
即座に設定できるよう、設定値をここで確定しておく。

## 1. 前提

フェーズ260で`_classify_intent_with_retry()`が2回ともLlmApiErrorとなり`None`を返す直前に
WARNINGログ(`event=chatbot_intent_classification_failed`, `memo_length=<int>`)を出力する
実装が完了している(`prototype/cloud_function_webhook.py`)。course-set-pasha版と同じ
イベント名・フィールド構成であり、Cloud Functionsの標準`logging`連携により追加設定なしで
Cloud Loggingへ`jsonPayload`として転送される想定も同様(course-set-pashaのintent-
classification-failure-observability-design.md 1節と同じ考え方)。

## 2. ログベース指標(Log-based Metric)

- 種別: カウンタ型(該当ログ1件ごとに1カウント)。
- 名前(案): `chatbot_intent_classification_failure_count`(course-set-pasha版と同名)。
  各venture(aircon-pasha・course-set-pasha・kura-pasha)はそれぞれ別個のGCPプロジェクトを
  持つ想定(tech-stack.md)のため、venture間でのプロジェクト内リソース名の衝突は発生しない。
  同名を採用することで、将来複数venture分の運用ダッシュボードを横断比較する際にも指標名の
  読み替えが不要になる利点がある。
- フィルタ(Logging クエリ言語):
  ```
  resource.type="cloud_function"
  jsonPayload.event="chatbot_intent_classification_failed"
  severity="WARNING"
  ```
  course-set-pashaのcloud-functions-generation-decision.md(2026-09-25 11:00 UTC定例更新)の
  確定に基づき、`resource.type`は`cloud_run_revision`を採用する(2nd gen / Cloud Run
  functionsに確定。Googleが新規プロジェクトでの1st gen新規作成を停止済みのため、本venture
  含め未着手の全venture共通で選択の余地がない)。`service_name`・`revision_name`等の
  具体的なリソースラベル値は実プロジェクト作成後(関数デプロイ後)でなければ確定できないため、
  この点のみ引き続き要確認として残す。
- ラベル: `memo_length`はメモごとに値が変わりカーディナリティが高いため、ログベース指標の
  ラベルには含めない(course-set-pasha版と同じ判断)。障害調査時はCloud Logging側の
  ログ本文(jsonPayload全体)を直接参照する運用とし、指標は「発生有無・頻度」の検知に
  用途を絞る。

## 3. アラートポリシー

- 条件: 上記ログベース指標が「直近60分間で合計1件以上」発生した場合に発火するしきい値
  アラート(`count > 0`, ローリングウィンドウ60分, アラート集計は`sum`)。course-set-pasha版と
  同じしきい値を採用する。
- しきい値を「1件以上」とした理由: 本ventureも`chatbot_intent`が`None`の場合は既存の完了
  報告書生成フローへフォールスルーする設計(フェーズ260、chatbot-intent-classification-
  escalation-design.md 5節)であり顧客影響は軽微だが、LLM API側の障害・レート制限等の
  前兆を早期に把握する目的のため、件数の多寡によらず発生自体を即検知する方針とする
  (course-set-pasha版と同じ理由付け)。将来的に誤検知(一時的なAPI瞬断等)が頻発する場合は、
  しきい値を「60分間で3件以上」等に緩和する調整を運用開始後に検討する。
- 通知チャネル: 本venture既存のオーナー(運営者)向け通知は、payment-suspension-owner-
  notification-design.md・chatbot-intent-classification-escalation-design.mdいずれも
  LINE Push固定送信先(`OWNER_LINE_USER_ID_PLACEHOLDER`)経由だが、Cloud Monitoringの
  アラートポリシーはメール・Slack・PagerDuty等の通知チャネルを指定できる方式でLINE Push経路
  とは異なる。本アラートは低頻度・技術的な運用監視目的であるため、既存のLINE通知導線を
  流用せず、course-set-pasha版と同じくCloud Monitoring標準のメール通知チャネル
  (`OWNER_ALERT_EMAIL_PLACEHOLDER`)を素直に使う方針とする。実際の送信先メールアドレス設定は、
  GCPプロジェクト作成(既存承認待ち事項)後にオーナー自身がCloud Monitoringコンソール上で
  設定する想定とし、本ドキュメントではプレースホルダのみを定義する。

## 4. スコープ外(引き続き次回以降の課題)

- 上記フィルタの`service_name`・`revision_name`等の具体的なリソースラベル値は、
  実プロジェクト作成後(関数デプロイ後)に要確認(世代自体はcloud-functions-generation-
  decision.mdにて2nd genに確定済み)。
- 意図分類の成功率・レイテンシ等、失敗以外の運用指標の収集(course-set-pasha版と同じく
  範囲外)。
- kura-pasha側の横展開検討: kura-pashaはフェーズ174(`prototype/cloud_function_webhook.py`
  `_classify_intent_with_retry()`)で本ventureと同一のイベント名・フィールド構成
  (`event=chatbot_intent_classification_failed`, `memo_length`)のWARNINGログを既に
  実装済みのため、本ドキュメントの2節・3節の設計はkura-pasha側にもそのまま適用可能と
  見込まれる。実際の横展開ドキュメント化・確定はkura-pasha側の次回以降の課題として残す。
- 実際のログベース指標・アラートポリシーの作成(`gcloud logging metrics create`および
  `gcloud alpha monitoring policies create`相当の操作)は、GCPプロジェクト作成後にオーナー
  承認の範囲内で実施する。

## 5. Firestoreランタイム依存構築失敗アラート(フェーズ344)

runtime-dependency-switching-design.md 5節(フェーズ343)で決定した「フラグ
`AIRCON_PASHA_FIRESTORE_ENABLED`が`"1"`のまま実クライアント構築が失敗した場合はInMemoryへ
自動フォールバックせずログ出力の上で例外を再raiseする」方針について、5.3節は当初「本
venture既存のcloud-monitoring-alert-policy-design.md(本ファイル)に本例外のログも含まれる
想定」と記載していたが、これはkura-pashaフェーズ265が指摘した通り不正確だった。1節・2節は
意図分類失敗(`chatbot_intent_classification_failed`)専用であり、Firestoreランタイム依存
構築失敗(5節のre-raise方針が対象とする事象)は検知対象(LLM API起因かGCP認証・権限起因か)
が異なるため、1節・2節を転用せず、kura-pashaフェーズ265・forklift-pashaフェーズ192と同型の
設計を本venture向けに横展開し、以下を新規に定義する(5.3節は本フェーズで是正済み、
runtime-dependency-switching-design.md 5.3節・5.4節参照)。

### 5.1. ログベース指標

- 名前(案): `aircon_pasha_firestore_runtime_dependency_construction_failure_count`
  (kura-pasha・forklift-pashaの命名規則`<venture-prefix>_firestore_runtime_dependency_
  construction_failure_count`を踏襲)。
- フィルタ:
  ```
  resource.type="cloud_run_revision"
  jsonPayload.event="firestore_runtime_dependency_construction_failed"
  severity="ERROR"
  ```
  `resource.type`は本ファイル2節と同じく2nd gen / Cloud Run functionsを採用する(cloud-
  functions-generation-decision.md確定事項、本venture含め未着手の全venture共通で選択の
  余地がない)。`service_name`・`revision_name`等の具体的なリソースラベル値は実プロジェクト
  作成後(5エントリポイントのデプロイ後)でなければ確定できないため、2節と同様引き続き
  要確認として残す。
  ログ出力側(runtime-dependency-switching-design.md 5.2節の擬似コード内`logger.exception
  (...)`)は現状メッセージ文字列のみで`event`キーを持たないため、結合実装フェーズで
  `logger.exception(..., extra={"json_fields": {"event": "firestore_runtime_dependency_
  construction_failed"}})`相当の構造化ログに揃える必要がある(本フェーズは設計のみ、`.py`
  実装への反映は次回候補)。
- severityを意図分類失敗(WARNING)と区別しERRORとする理由: kura-pashaフェーズ265と同一。
  本事象は「フラグON時に実Firestore接続が必要な場面で接続できていない」という設定・権限
  上の不具合であり、5.1節(runtime-dependency-switching-design.md)の整理の通り顧客影響
  (チェックアウト失敗・5xx応答・日次/月次処理の未実行)を伴うため、顧客影響が軽微な
  意図分類失敗より重大度が高い。

### 5.2. アラートポリシー

- 条件: 上記指標が「直近60分間で合計1件以上」で発火(1節・2節と同一のローリングウィンドウ・
  しきい値)。フラグON時の構築失敗は即時表面化させる方針(runtime-dependency-switching-
  design.md 5.1節)のため、しきい値を緩める理由がない。
- 通知チャネル: 2節と同じCloud Monitoring標準メール通知チャネル(`OWNER_ALERT_EMAIL_
  PLACEHOLDER`)を共用する(運営者自身向けの技術監視目的で宛先・経路が1節・2節と同一の
  ため、チャネル自体を分ける必要はない。ポリシー自体は指標が異なるため1節・2節のポリシー
  とは別個に作成する)。
- 対象エントリポイントが5つ(`get_runtime_dependencies()`〈webhook〉・
  `get_stripe_runtime_dependencies()`・`get_application_form_submission_runtime_
  dependencies()`・`get_daily_checks_runtime_dependencies()`・`get_deletion_candidate_
  final_confirmation_runtime_dependencies()`)あるが、forklift-pashaフェーズ192と同じ理由
  (いずれも検知対象が同一〈Firestoreランタイム依存構築失敗〉)により、関数ごとに個別の
  指標・ポリシーを分ける必要はなく1指標に集約する。

### 5.3. スコープ外(引き続き次回以降の課題)

- 5.1節のログ出力側(`.py`実装)への`event`フィールド構造化反映は、3節既存項目と同様に
  実`google-cloud-firestore`導入・結合実装フェーズに持ち越す。
- `resource.type`のリソースラベル値(`service_name`等)は、実プロジェクト作成後に5関数
  それぞれのデプロイ単位を確認して確定する。
- course-set-pasha側の同種アラート設計は未対応のまま残っている(本フェーズで確認、
  forklift-pashaフェーズ192の「4venture全てに揃った」という記載はcourse-set-pasha分に
  ついて不正確だった)。本ファイルの範囲外として、course-set-pasha側の次回以降の課題として
  残す。
- 実際のログベース指標・アラートポリシーの作成(`gcloud logging metrics create`および
  `gcloud alpha monitoring policies create`相当の操作)は、GCPプロジェクト作成後にオーナー
  承認の範囲内で実施する。

最終更新: 2026-10-26 06:00 UTC (フェーズ344: kura-pashaフェーズ265の指摘〈検知対象の異なる
Firestoreランタイム依存構築失敗アラートは意図分類失敗用の既存指標とは別に必要〉を受け、
5.3節が「既存指標に含まれる想定」としていた記載の不正確さを是正し、forklift-pashaフェーズ
192と同型の専用ログベース指標・アラートポリシーを5節として新規設計した。あわせて
forklift-pashaフェーズ192の「kura-pasha・aircon-pasha・course-set-pasha・forklift-pashaの
4venture全てに揃った」という記載が、本venture・course-set-pashaの2venture分について
時点では不正確だったことを確認した。コード変更なし、全789件・schema検証25件いずれも
変更なしでパス)

## 6. 5.3節「course-set-pasha側は未対応」の陳腐化の発見・是正、横展開範囲の全venture棚卸し(フェーズ346)

5.3節は「course-set-pasha側の同種アラート設計は未対応のまま残っている」と記載していたが、
本フェーズでcourse-set-pasha側を直接確認したところ、course-set-pashaフェーズ335
(2026-10-26 14:00 UTC、本venture〈フェーズ344〉・forklift-pashaフェーズ192の両方を参照先
として)既に`cloud-monitoring-alert-policy-design.md`5節として同種のFirestoreランタイム
依存構築失敗アラートを新規設計済みであることが判明した。すなわち5.3節は4時間前の時点で
解消済みの残課題を未対応のまま参照し続けていた陳腐化記載だった。

あわせて、全6venture配下の`cloud-monitoring-alert-policy-design.md`を`grep`で横断確認した
結果、kura-pasha・aircon-pasha(本venture)・course-set-pasha・forklift-pasha・
line-reservation-aiの5ventureはいずれも当該Firestoreランタイム依存構築失敗アラートの
設計(ログベース指標+アラートポリシー)を保持済みだが、event-komiguai-pashaには
`cloud-monitoring-alert-policy-design.md`自体が存在せず、`runtime-dependency-switching-
design.md`相当のフラグ切替設計も見当たらないことを確認した。tech-stack.md(コンポーネント4)
でevent-komiguai-pashaもFirestore(課金・利用回数のデータストア)に依存していることは
明記されているため、これは他5ventureとの横展開漏れという「真の未対応」であり、本節5.3節が
扱ってきた「記載の陳腐化(既に対応済みを未対応と書き続ける)」とは異なる種類の課題である。
本venture側では対応範囲外のため着手せず、event-komiguai-pasha側の次回候補として記録する
(本venture側からの一方的な実装は、event-komiguai-pasha側のアーキテクチャ・Firestore依存
構造の前提確認を経ていないため避ける)。

コード変更なし(確認・ドキュメント是正のみ)、回帰確認として`python3 -m unittest discover
-s prototype -p "test_*.py"`(789件、変更なし)・`python3 schema/validate_test_cases.py`
(25件、変更なし)を実行しいずれも変更なしでパスすることを確認した(回帰なし)。承認が必要な
アクション(支払い・アカウント作成・外部公開・送信等)は今回発生していないため
pending-approval.mdへの追記なし。

次回候補: (1)承認待ち事項がオーナーから承認された場合はその着手を最優先、(2)[フェーズ365で
対応済み: event-komiguai-pasha側の横展開漏れは同venture側フェーズ62(cloud-monitoring-
alert-policy-design.md新規作成)・フェーズ63(runtime-dependency-switching-design.md新規
作成)で既に解消済み。本節は約1ヶ月半、解消済みの課題を未対応として書き続けていた陳腐化記載
だった]、(3)他venture・アイデア領域の前進。

最終更新: 2026-10-26 18:00 UTC (フェーズ346: 5.3節「course-set-pasha側は未対応」が、
course-set-pashaフェーズ335で既に解消済みだった残課題を参照し続けていた陳腐化記載である
ことを発見し是正。あわせて全6venture横断棚卸しにより、event-komiguai-pashaのみが本設計
パターン自体を持たない「真の横展開漏れ」であることを新たに発見し、同venture側の次回候補
として記録した。コード変更なし、全789件・schema検証25件いずれも変更なしでパス)

## 7. Enqueueフォールバック発生率アラート(フェーズ385、course-set-pashaフェーズ376の横展開)

course-set-pashaフェーズ376(2026-11-14 14:00 UTC)が、enqueue-failure-partial-processing-
safety-design.md(本venture版)相当の設計が残していた「enqueueフォールバックの監視指標」を
course-set-pasha側で新規設計・実装したことを確認した。本venture(aircon-pasha)も同種の
`dispatch_webhook_events()`内enqueue失敗→同期フォールバック処理(本ファイル作成時点では
構造化ログ出力自体が欠落)を持つため、本フェーズで横展開した。

### 7.1. 実装側の対応

`prototype/cloud_function_webhook.py`の`dispatch_webhook_events()`内、Cloud Tasksへの
enqueueが例外となり`result.enqueue_fallback_webhook_event_ids`へ記録して同期フォール
バックする分岐に、`_logger.warning(..., extra={"event": "enqueue_fallback_occurred",
"webhook_event_id": ...})`を追加した(course-set-pashaフェーズ376と同じ構造化ログ
パターン)。新規テスト`test_enqueue_failure_emits_warning_log`を1件追加。

### 7.2. ログベース指標

- 名前(案): `aircon_pasha_enqueue_fallback_occurred_count`(course-set-pasha版の
  `<venture-prefix>_enqueue_fallback_occurred_count`命名規則を踏襲)。
- フィルタ(Logging クエリ言語):
  ```
  resource.type="cloud_run_revision"
  jsonPayload.event="enqueue_fallback_occurred"
  severity="WARNING"
  ```
  severityをWARNINGとする理由: enqueue-fallback-owner-notification-design.md通知文言が
  明記する通り「顧客への応答自体は正常に行われています」(同期フォールバックで吸収される
  ため顧客影響がない)運用上のインシデント信号であり、1〜2節(意図分類失敗、WARNING)と
  同水準、5節(Firestoreランタイム依存構築失敗、ERROR)より重大度が低い。
- `webhook_event_id`はカーディナリティが高くログベース指標のラベルには不向きなため
  含めない(2節と同じ考え方)。障害調査時はCloud Logging側のログ本文を直接参照する。
- `resource.type`・`service_name`等のリソースラベル値は、他節と同様実プロジェクト
  作成後(関数デプロイ後)でなければ確定できないため引き続き要確認として残す。

### 7.3. アラートポリシー

- 条件: 上記ログベース指標が「直近60分間で合計1件以上」で発火(1〜5節と同一の
  ローリングウィンドウ・しきい値)。enqueue失敗はCloud Tasks側のクォータ超過・権限
  不備等の恒常的な問題を示唆しうるため、件数の多寡によらず発生自体を即検知する方針
  とする(course-set-pashaフェーズ376と同じ調整方針)。
- 通知チャネル: 1〜5節と同じCloud Monitoring標準メール通知チャネル
  (`OWNER_ALERT_EMAIL_PLACEHOLDER`)を共用する(ポリシー自体は指標が異なるため
  1〜5節のポリシーとは別個に作成する)。本アラートはenqueue-fallback-owner-
  notification-design.mdのLINE Push通知(個々のバッチ発生時にdigestで即時配信)とは
  経路・目的が異なり、Cloud Monitoring側は「恒常化していないか」を60分単位で技術監視
  する補完的な位置づけとする(両者は代替ではなく併用)。

### 7.4. スコープ外(引き続き次回以降の課題)

- `resource.type`のリソースラベル値は、実プロジェクト作成後に確定する(1〜5節と同様)。
- 実際のログベース指標・アラートポリシーの作成(`gcloud logging metrics create`および
  `gcloud alpha monitoring policies create`相当の操作)は、GCPプロジェクト作成後にオーナー
  承認の範囲内で実施する。
- 残る横展開先(event-komiguai-pasha・forklift-pasha・kura-pasha・line-reservation-ai・
  oshien-pasha)への同種設計・実装の横展開は、本フェーズでは範囲外とし次回以降の課題と
  して残す。

## 8. line-reservation-aiフェーズ続き387(ERROR severity変更版)の適用可否確認(フェーズ386)

line-reservation-aiフェーズ続き387(2026-11-15 02:00 UTC)が、7節(本ファイル)の
`enqueue_fallback_occurred`(WARNING)を横展開する際に、本venture版とは異なる
`enqueue_failed_occurred`(ERROR)という別パターンを新規設計したことを確認した。
line-reservation-ai版がseverityをERRORへ引き上げた理由は、同ventureの
Function A(`handle_webhook_event()`)が単一責務設計(LLM呼び出しを一切行わない)で
あるため、Cloud Tasksへのenqueueが失敗した場合に同期フォールバックという選択肢が
存在せず、該当イベントの処理自体を断念する(顧客への応答が行われない)ためである。

本venture(aircon-pasha)の`dispatch_webhook_events()`を確認したところ、
`create_task()`が`TaskAlreadyExistsError`以外の例外(クォータ超過・ネットワーク障害等)を
送出した場合も必ず同期処理へフォールバックする設計になっており(1802〜1909行目、
7節冒頭に前述の通り)、enqueue失敗によってイベント処理自体が断念される経路は存在しない。
したがって、line-reservation-ai版のERROR severity変更は本venture側の実装には適用されず、
7節で既に実装済みのWARNING severity(`enqueue_fallback_occurred`)のままで正しいことを
確認した。本節は是正の必要なしとの確認結果の記録のみであり、コード変更は行っていない。
既存843件・schema検証25件いずれも変更なしでパス(回帰なし)。承認が必要なアクション
(支払い・アカウント作成・外部公開・送信等)は今回発生していないためpending-approval.mdへの
追記なし。

次回候補: (1)残る横展開先(event-komiguai-pasha・forklift-pasha・kura-pasha・oshien-pasha)
への7節パターンの横展開(line-reservation-aiは対応済み、kura-pashaは未確認のまま残る)、
(2)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま7venture共通の最大の
ボトルネックとして残っている(pending-approval.md参照)ため、オーナーから得られた場合は
その着手を最優先、(3)他venture・アイデア領域の前進。

## 9. 「kura-pashaは未確認のまま残る」記載の是正(フェーズ391)

8節次回候補(1)の「kura-pashaは未確認のまま残る」を確認したところ、kura-pasha側は
本ファイル8節(2026-11-15 02:00 UTC、line-reservation-aiの横展開確認)より前の時点、
フェーズ続き306(2026-11-15 04:00 UTC)で既にcloud-monitoring-alert-policy-design.md
5節「Enqueueフォールバック発生アラート」として本パターン(構造化ログ`event:
"enqueue_fallback_occurred"`の追加・ログベース指標・アラートポリシー設計、いずれも
本ファイル7節と同型)を実装済みであることが判明した。8節時点の記載は、course-set-pasha
フェーズ376・本venture7節(フェーズ385)の横展開状況を確認した際にkura-pashaの実態
確認が漏れていた陳腐化記載だったため、是正する。

残る横展開先は event-komiguai-pasha・forklift-pasha・oshien-pasha の3venture
(kura-pasha・line-reservation-aiは対応済み)。コード変更なし(本ファイルの記載是正の
みで、kura-pasha側ファイルの変更は行っていない)。既存843件・schema検証25件いずれも
変更なしでパス(回帰なし)。実LINE/Stripe/GCP API接続・支払い・アカウント作成・外部
公開・送信は一切行っていない。承認が必要なアクションは今回発生していないため
pending-approval.mdへの追記なし。

次回候補: (1)残る横展開先(event-komiguai-pasha・forklift-pasha・oshien-pasha)への
7節パターンの横展開、(2)2026-11-08 08:00 UTC記載の運営方針判断が引き続き未回答のまま
7venture共通の最大のボトルネックとして残っている(pending-approval.md参照)ため、
オーナーから得られた場合はその着手を最優先、(3)他venture・アイデア領域の前進。

最終更新: 2026-11-15 05:00 UTC (フェーズ386: line-reservation-aiフェーズ続き387が新規設計した
ERROR severity変更版〈`enqueue_failed_occurred`〉の本venture側への適用可否を確認し、
本venture`dispatch_webhook_events()`は常に同期フォールバックを行う設計のため適用されず、
既存のWARNING severity〈`enqueue_fallback_occurred`〉のままで正しいことを8節として記録。
コード変更なし、既存843件・schema検証25件いずれもパス、回帰なし)

## 10. 「残る横展開先はevent-komiguai-pasha・forklift-pasha・oshien-pasha」記載の是正(フェーズ441)

9節までの次回候補、およびREADME.mdフェーズ436・440が引き続き記載していた「残る横展開先は
event-komiguai-pasha・forklift-pasha・oshien-pashaの3venture」(7節の`enqueue_fallback_
occurred`アラートパターン、およびこれとあわせて記載されていたLINE Webhookの
`webhookEventId`べき等性対策)について、本フェーズで実際に3venture側のコードを確認した。

確認結果:
- `grep`確認: event-komiguai-pasha・forklift-pasha・oshien-pashaのいずれにも`webhookEventId`や
  LINE Bot SDK相当のコードは存在しない。3ventureはいずれもLINE公式アカウントを使わず
  Webフォーム+Stripe決済のみの構成であり(event-komiguai-pashaはむしろ
  `idempotency_key_index_store.py`等でStripe側の冗長送信対策を既に実装済み)、
  「LINE Webhookのべき等性対策」という項目自体が3venture側には適用対象がない(該当なし)。
- `grep`確認: 3venture配下のいずれにも`enqueue_fallback`関連の構造化ログや、Cloud Tasksへの
  enqueue処理自体が存在しない。本venture・course-set-pasha・kura-pasha・line-reservation-aiが
  持つ「Webhook受信→Cloud Tasksへenqueue→失敗時は同期フォールバック」という
  `dispatch_webhook_events()`型のアーキテクチャを3ventureのいずれも採用しておらず、
  Webhookを受信したCloud Function内で同期的に処理を完結させる、より単純な構成になっている。
  したがって7節の`enqueue_fallback_occurred`アラートパターンも、そもそも監視対象となる
  enqueue失敗処理自体が存在しないため適用対象がない(該当なし)。

この記載は8節(フェーズ386)・9節(フェーズ391)で「残る横展開先」として引き継がれてきたが、
実際には「未対応」(今後実装すべき)ではなく「該当なし」(3ventureのアーキテクチャが
そもそも異なるため元々適用対象外)であったことが判明した。README.mdフェーズ436・440の
次回候補、および本ファイル8節・9節の該当記載は、本節の記録をもって是正済みとする
(過去のフェーズ記述自体は履歴として変更しない)。

コード変更・新規テストはなし(調査・記載是正のみ)。既存テスト862件・schema検証25件
いずれも変更なしでパス(回帰なし)。実LLM/LINE/Stripe/GCP API接続・支払い・アカウント作成・
外部公開・送信は一切行っていない。承認が必要な新規アクションは今回発生していない。

次回候補: (1)本venture・course-set-pasha・kura-pasha・line-reservation-aiの4venture間では
7節パターンの横展開は完了しているため、本パターンに関する次回候補はクローズする、
(2)2026-11-08 08:00 UTC記載の運営方針確認が引き続き7venture共通の最大のボトルネックとして
残っている(pending-approval.md参照)ため、オーナーから得られた場合はその着手を最優先、
(3)他venture・アイデア領域の前進。

最終更新: 2026-12-05 15:00 UTC (フェーズ441: 8節・9節が引き継いでいた「残る横展開先」記載を
検証し、event-komiguai-pasha・forklift-pasha・oshien-pashaはLINE非対応・enqueue構造を
持たない設計のためいずれも該当なしと判明、是正。コード変更なし、既存862件・schema検証25件
いずれもパス、回帰なし)
