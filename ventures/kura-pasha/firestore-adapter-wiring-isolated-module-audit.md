# Firestoreアダプタ「孤立モジュール」監査(フェーズ続き391)

## 背景

line-reservation-aiフェーズ続き476で、`store_name_provider`/`region_name_provider`相当の
Firestoreアダプタ実装(`firestore_store_document_provider.FirestoreStoreDocumentProvider`)が
実コード化済みにもかかわらず組み立て関数(`build_conversation_event_processor_for_payload()`)
への結線自体が抜けていた「孤立モジュール」バグが発見・是正された。course-set-pashaフェーズ464
では同種の監査パターン(`prototype/`配下の全.pyファイル〈テスト除く〉についてモジュール名の
出現回数を機械的にカウント)を適用し該当0件(是正不要)を確認している。

7venture中、前回最終更新(2026-12-19 13:57 UTC、フェーズ続き390)が最も古かった本venture
(kura-pasha)に、本時刻も同じ監査パターンを適用した。

## 監査方法

`prototype/`配下の全.pyファイル(`test_*.py`を除く)について、各モジュール名(拡張子を除いた
ファイル名)が他の非テスト.pyファイル群の中に何回出現するかを`grep -o`で機械的にカウントした。

## 結果:course-set-pashaの先例と異なり、Firestoreアダプタ系モジュールは軒並み低出現

```
0  cloud_function_run_daily_workshop_checks  (Cloud Functionエントリポイント自体、想定通り)
0  firestore_stripe_event_id_adapter
0  firestore_user_profile_adapter
0  run_all_tests  (テストランナー自体、想定通り)
1  enqueue_fallback_owner_notification
1  firestore_line_webhook_event_id_adapter
2  budget_cap_auto_disable
2  firestore_workshop_adapter
3  firestore_linking_code_adapter
...
```

`firestore_stripe_event_id_adapter.FirestoreStripeEventIdStore`・
`firestore_user_profile_adapter.FirestoreUserProfileProvider`は、出現回数0件
(自ファイル内にすら自分自身のファイル名を含む文字列が存在せず、`test_firestore_stripe_event_id_
adapter.py`・`test_firestore_user_profile_adapter.py`からimportされるのみ)。クラス名
(`FirestoreStripeEventIdStore`・`FirestoreUserProfileProvider`)で再検索しても、ヒットするのは
各自のモジュールファイルと対応するテストファイルのみで、`cloud_function_webhook.py`・
`stripe_webhook.py`・`daily_scheduler.py`・`cloud_function_run_daily_workshop_checks.py`の
いずれにも一切参照されていない。同様に`firestore_workshop_adapter.FirestoreWorkshopStore`・
`firestore_linking_code_adapter.FirestorePendingLinkStore`/`FirestoreWorkshopInviteStore`・
`firestore_usage_counter_adapter.FirestoreUsageCounterProvider`・
`firestore_line_webhook_event_id_adapter.FirestoreLineWebhookEventIdStore`も、いずれのクラス名も
各自のモジュールファイル・対応テストファイル以外からは一切参照されていないことを確認した
(機械的カウントで2件以上と出た`firestore_workshop_adapter`等も、実際はクラス名ではなく
他アダプタファイルの docstring内の「firestore_workshop_adapter.pyと同型の方針を踏襲し」という
文章中の言及によるものであり、コードレベルでの配線参照ではない)。

## 結論:line-reservation-aiの発見とは異なり、本venture側は是正不要(バグではない)

line-reservation-aiの組み立て関数`build_conversation_event_processor_for_payload()`は、
`LINE_RESERVATION_AI_FIRESTORE_ENABLED`環境変数で分岐し、依存ごとに個別にFirestore実装/
InMemory実装を切り替える設計であり、`store`は既に分岐対象に含めていたのに
`store_name_provider`/`region_name_provider`だけ分岐に追加し忘れていたという「部分的な
配線漏れ」が実際のバグだった。

一方、本venture(kura-pasha)・course-set-pasha・aircon-pashaは、個別の依存ごとに分岐するのでは
なく、`get_runtime_dependencies()`という単一のファクトリ関数が依存関係一式をまとめて返す設計
(`cloud_function_webhook.py` 2722行目〜)を採用しており、現状は意図的に空の辞書`{}`を返す
設計である(関数docstring参照: 「実LINE Messaging API・実LLM API・実Firestore接続は、いずれも
実GCPプロジェクト作成・実LINE公式アカウント開設〈オーナー承認待ち〉後でなければ実クライアントを
構築できないため、現時点では空の辞書〈=全依存関係が未接続のNone扱い〉を返す」「承認・実
クレデンシャル取得後は、この関数の中身を実クライアントを返すように差し替えるだけでmain()・
receive_webhook()双方を変更せずに接続できる」)。

したがって、各Firestoreアダプタが現時点で`get_runtime_dependencies()`から呼ばれていないのは、
line-reservation-aiのような「個別分岐への配線漏れ」ではなく、「単一スイッチ(本関数の中身を
承認後にまとめて差し替える)がまだオンになっていない」という設計通りの状態であり、
是正(配線追加)は不要と判断した。aircon-pasha・course-set-pashaも同一の`get_runtime_
dependencies()`パターンを採用していることを`grep -n "def get_runtime_dependencies"`で
確認済みであり、kura-pashaだけが特殊ではない。

## 次回以降への申し送り

- 本監査で用いた「モジュール名の機械的出現回数カウント」は、get_runtime_dependencies()型の
  単一スイッチ設計を採る複数venture(kura-pasha・course-set-pasha・aircon-pasha)では、
  Firestoreアダプタ系モジュールの低出現が構造的に発生しうる(誤検知が出やすい)ことが判明した。
  今後これらのventureに同監査を適用する際は、低出現=即バグではなく、まず該当venture側の
  依存組み立て方式(個別環境変数分岐 対 単一ファクトリ関数)を先に確認したうえで判定する
  必要がある。
- 実Firestore接続(オーナー承認待ち、運営方針確認2026-11-08 08:00 UTC記載)が得られた段階で、
  `get_runtime_dependencies()`の中身を実クライアント返却に差し替える際、上記7アダプタ
  (firestore_workshop_adapter・firestore_linking_code_adapter×2クラス・
  firestore_usage_counter_adapter・firestore_line_webhook_event_id_adapter・
  firestore_stripe_event_id_adapter・firestore_user_profile_adapter)すべてを漏れなく
  インスタンス化して辞書に含める必要がある(本監査で全アダプタの実装済み一覧を棚卸しできた
  ため、承認後の差し替え作業時のチェックリストとして利用できる)。

## 実施結果

`python3 -I prototype/run_all_tests.py`(29ファイル)・`python3 -I schema/validate_test_cases.py`
(32件)をいずれも再実行し、パス(回帰なし)を確認した。本監査はコード変更を伴わない(既存設計が
正しいことの確認のみ)。実GCP/Stripe/LINE/Firestoreアカウント作成、顧客への実際の問い合わせ・
連絡は本フェーズでも一切行っていない。
