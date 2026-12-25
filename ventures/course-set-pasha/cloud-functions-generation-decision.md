# Cloud Functions採用世代の確定(1st gen / 2nd gen)

cloud-monitoring-alert-policy-design.md 4節「スコープ外」に残っていた「Cloud Functions
採用世代(1st gen / 2nd gen)確定後にresource.typeを要調整」という保留事項について、
WebSearchでGoogle Cloudの最新の提供状況を確認し、方針を確定する。

## 1. 調査結果

- Google Cloudは2025年時点で、新規プロジェクトからのCloud Functions (1st gen) 新規作成を
  停止済み(既存の1st gen関数は引き続きサポートされるが、新規作成は不可)。
- 製品名自体も「Cloud Functions」から「Cloud Run functions」に改称されており、
  1st genは「Cloud Run functions (1st gen)」、2nd genは単に「Cloud Run functions」と
  呼ばれる。
- Googleは新規関数について2nd gen(Cloud Run functions)の採用を推奨している。
- 出典: nOps「Cloud Run Functions Pricing」、Google Cloud公式ドキュメント
  (Cloud Run functions release notes / version comparison / runtime support)。

## 2. 決定

本venture(および同じくGCP Cloud Functionsをホスティング候補としているaircon-pasha・
kura-pasha・line-reservation-ai)は、tech-stack.md・hosting-platform-selection.md
いずれの時点でもGCPプロジェクトを未作成(オーナー承認待ち)であるため、実際に
プロジェクトを作成する時点では1st genの新規作成自体が選べない。したがって

**採用世代は2nd gen(Cloud Run functions)に確定する。**

これは新規調査に基づく確定であり、追加の検証や承認を要する変更ではない
(1st genが選択肢として存在しないため、実質的に選択の余地がない)。

## 3. 影響範囲への反映

- `resource.type`は`cloud_run_revision`を採用する(cloud-monitoring-alert-policy-design.md
  2節のログフィルタから「要確認事項」を解消)。
- ラベル`service_name`・`revision_name`等、Cloud Run functions特有のリソースラベルが
  ログフィルタに追加で必要になる可能性があるが、具体的なラベル値はGCPプロジェクト作成後
  (関数デプロイ後)でなければ確定できないため、この点のみ引き続き実プロジェクト作成後の
  確認事項として残す。
- aircon-pasha・kura-pasha側の同種design docにも同じ決定を反映する(本フェーズで対応済み、
  各venture側README参照)。
- line-reservation-aiは本ドキュメント作成当時(フェーズ247確認済み)は意図分類のLLM呼び出し
  を持たないため対象ログが存在せずCloud Monitoringアラート設計自体が未着手だったが、
  その後line-reservation-ai側フェーズ続き387(2026-11-15 02:00 UTC)でenqueue失敗時の
  構造化ログ(`enqueue_failed_occurred`)に対するCloud Monitoringアラート設計が
  cloud-monitoring-alert-policy-design.md 7節として新規追加されており、現時点では
  「意図分類ログ向け」のアラート設計は依然未着手だが「Cloud Monitoringアラート設計
  自体が未着手」という記載は陳腐化している(本フェーズ424で発見・是正)。~~tech-stack.md・
  hosting-platform-selection.mdのホスティング候補記載に本決定を将来反映する余地は
  引き続き残る(次回候補)。~~
  → [フェーズ470で発見・是正] 上記「反映する余地が残る」という次回候補自体が陳腐化記載
  であった。本venture自身のtech-stack.md「想定コンポーネント2」(フェーズ253、2026-09-25
  21:00 UTC)、およびline-reservation-aiのhosting-platform-selection.md(フェーズ続き271)
  のいずれにも2nd gen確定の反映は既に完了済みであることを両ファイルを`grep`で再確認した。
  両反映ともフェーズ424(2026-11-15以降)より前の2026-09-25時点で完了していたため、
  フェーズ424がこの項目を未対応として次回候補に残したこと自体が誤り(陳腐化記載の
  新規発生)であった。次回候補から除去する。

## 4. 残る保留事項

- 実際のCloud Run functionsデプロイ・ログベース指標・アラートポリシーの作成は、
  GCPプロジェクト作成(既存のオーナー承認待ち事項)後にオーナー承認の範囲内で実施する。
