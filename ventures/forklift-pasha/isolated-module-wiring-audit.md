# 孤立モジュール配線監査(フェーズ324)

## 目的

line-reservation-ai(フェーズ続き476)・kura-pasha(フェーズ続き391)・course-set-pasha
(フェーズ464)で順次実施されている「prototype/配下の各.pyファイル(テスト除く)が
自ファイル・対応テストファイル以外のどこからも参照されていない『孤立モジュール』が
ないか」の機械的監査を、本venture(forklift-pasha)に対しても横並びで適用する。

## 手順

`prototype/`配下の`test_*.py`・`run_all_tests.py`を除く全.pyファイルについて、
自ファイル名・対応するテストファイル名以外から参照(grep一致)されている件数を
機械的に集計した。

## 結果

27モジュール中、他ファイルから一切参照されていない(件数0)候補は以下の5件だった。

| モジュール | 位置づけ |
| --- | --- |
| `budget_cap_auto_disable.py` | Cloud Billing Budgets & alertsのPub/Subアラートを受けるCloud Function本体。コード側から直接呼び出すのではなくGCP側のPub/Subサブスクリプションがエントリポイントとして呼び出す設計のため、他.pyファイルから参照されない。`cloud_function_send_deletion_confirmations.py`等と同型。 |
| `cloud_function_send_deletion_confirmations.py` | Cloud Schedulerが起動するCloud Function本体。同上の理由で他ファイルからの参照は発生しない設計。 |
| `firestore_access_token_store.py` | access-token-store-firestore-adapter-design.md(フェーズ159)の設計通りの実Firestore接続実装。`firestore_fleet_operator_adapter.py`(こちらは2件参照あり)と同じく、実GCPプロジェクト未作成(オーナー承認待ち、pending-approval.md 2026-10-24 07:00 UTC記載分の範囲内)のため、`access_token_store.InMemoryAccessTokenStore`からの実差し替え配線自体が未着手のまま残っている。設計通りの状態であり是正不要。 |
| `initial_registration_handler.py` | モジュール自身のdocstring(フェーズ318対応)に明記されている通り、実LPフォームのルーティング実装・実メール送信・実Firestore接続が本venture全体の稼働に必須の前提(実GCPプロジェクト・実ドメイン確定)と同じオーナー承認待ち事項の範囲内のため、HTTPエントリポイントへの配線自体が未着手。ロジック本体を先に実装し依存注入でテストを固める方針(`access_url_reissue_handler.py`と同方針)に沿っており是正不要。 |
| `plan_selection_highlight.py` | モジュール自身のdocstringに明記されている通り、呼び出し元となる`main(request)`(Webフォームバックエンドのルーティング未確定のため本venture未実装)が存在しないため配線されていない。design(フェーズ140)が前提とする「ルーティング確定後に`daily_form_render.py`等から呼び出す」という位置づけ通りであり是正不要。 |

## 結論

5件はいずれも、line-reservation-aiのfirestore_store_document_provider(フェーズ続き476で
発見された「本来配線すべきだったのに配線漏れしていた」真正のバグ)とは異なり、(a)GCP側の
トリガーから直接起動されるCloud Function本体であるか、(b)設計文書・docstring自身が
「上流の未確定事項(Webフォームのルーティング未確定、実GCPプロジェクト未作成)の解消後に
配線する」と明記した**意図的な保留**であるかのいずれかであることを確認した。
したがって本venture側での是正は不要と判断する(是正不要)。

## 承認後の配線チェックリスト(将来の参照用)

実GCPプロジェクト・実ドメインが承認・確定した段階で、以下の配線作業が必要になる
(いずれも新規の承認待ち事項ではなく、既存のpending-approval.md記載事項の範囲内):

1. `initial_registration_handler.py`のHTTPエントリポイントをWebフォームのルーティングに接続する。
2. `plan_selection_highlight.py`の`apply_current_plan_highlight()`を、Webフォームの
   ルーティング確定後に`daily_form_render.py`またはそれに相当するレンダリング処理から呼び出す。
3. `access_token_store.InMemoryAccessTokenStore`から`firestore_access_token_store.
   FirestoreAccessTokenStore`への実差し替え(環境変数分岐、他venture同様の
   runtime-dependency-switching-design.mdパターンを踏襲)。
4. `budget_cap_auto_disable.py`・`cloud_function_send_deletion_confirmations.py`の
   実GCP Cloud Function/Pub/Subサブスクリプションへのデプロイ(deployment-runbook.md参照)。

## 検証

- `python3 -I -m unittest discover -s prototype -p "test_*.py"`(148件)・
  `python3 -I schema/validate_test_cases.py`(11件)をいずれも再実行し、パス(回帰なし)
  であることを確認した(本監査はドキュメント追記のみで、コード変更を伴わない)。
- 実GCP/Stripe/LINEアカウント作成、建荷協各支部・労働局への実際の問い合わせ・送信は
  本フェーズでも一切行っていない。
