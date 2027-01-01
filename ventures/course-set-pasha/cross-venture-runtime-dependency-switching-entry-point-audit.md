# 他venture横展開調査: runtime-dependency-switching-design.md相当文書の後発エントリポイント記載漏れ

フェーズ492(本venture)でrelease-dependency-switching-design.mdの1節棚卸し中、
`liff_status_endpoint.get_liff_status_runtime_dependencies()`(LIFF向けの後発HTTP
エントリポイント)が約2.5ヶ月にわたり1節・3節・5節いずれにも未反映だった長期陳腐化を
発見・是正した(詳細はruntime-dependency-switching-design.md本体参照)。フェーズ492の
「次回候補(3)」として、他venture側にも同種の「後発エントリポイントが棚卸しから漏れている」
事例がないかを横展開確認する、としていた。本ドキュメントはその調査結果。

## 1. 調査方法

1. 他6venture(line-reservation-ai・kura-pasha・aircon-pasha・forklift-pasha・
   event-komiguai-pasha・oshien-pasha)の`runtime-dependency-switching-design.md`
   (相当文書)の有無を確認。
2. 各ventureの`prototype/`配下でファイル名に`endpoint`・`handler`・`webhook`を含む
   実装ファイル(テストファイルを除く)を機械的に洗い出し。
3. 各ファイル名が自venture側の`runtime-dependency-switching-design.md`内に文字列として
   言及されているか(`grep -c`)を確認。

## 2. 調査結果

### 2.1 文書自体の有無

oshien-pashaのみ`runtime-dependency-switching-design.md`相当文書が存在しない
(本venture含む他5ventureには存在する)。oshien-pashaは`budget_cap_auto_disable.py`等
Firestore読み書きを伴わない構成が中心と見受けられるが、これが「対象外だから文書自体が
不要」なのか「単に作成されていないだけ」なのかは本調査の範囲では未確定。是正の要否を含め
oshien-pasha自身が次回選定された際の確認事項として持ち越す(本ventureから直接手を
入れることはしない)。

### 2.2 本venture(liff_status_endpoint.py)と同型の「後発status系エンドポイント」の有無

`status_endpoint`という名称パターンで他venture全体を機械検索した結果、該当ファイルは
0件(本venture以外に存在しない)。よって本venture同様の"LIFFステータス確認用エンドポイントの
記載漏れ"という事象そのものは他ventureには存在しないことを確認した(是正対象なし)。

### 2.3 その他エントリポイントファイルの文字列言及件数(機械的grep、内容の精査は未実施)

| venture | ファイル | 自文書内の言及件数(grep -c) |
|---|---|---|
| aircon-pasha | cloud_function_webhook | 2 |
| aircon-pasha | firestore_line_webhook_event_id_adapter | 0 |
| aircon-pasha | stripe_webhook | 3 |
| event-komiguai-pasha | cloud_function_handle_stripe_webhook | 0 |
| event-komiguai-pasha | stripe_webhook | 9 |
| forklift-pasha | access_url_reissue_handler | 0 |
| forklift-pasha | initial_registration_handler | 0 |
| forklift-pasha | stripe_webhook | 1 |
| kura-pasha | cloud_function_webhook | 3 |
| kura-pasha | firestore_line_webhook_event_id_adapter | 0 |
| kura-pasha | stripe_webhook | 1 |
| line-reservation-ai | cloud_function_payment_webhook | 0 |
| line-reservation-ai | cloud_function_subscription_activated_webhook | 0 |
| line-reservation-ai | cloud_function_subscription_cancelled_webhook | 0 |
| line-reservation-ai | cloud_function_webhook | 0 |
| line-reservation-ai | stripe_webhook | 21 |
| line-reservation-ai | stripe_webhook_entry_point | 16 |

言及0件の項目が複数見つかったが、本venture過去フェーズの`budget_cap_auto_disable.py`の
事例(Firestoreストアを含まないため文書の対象外と判断され、0件でも正当)がある通り、
ファイル名の文字列一致が0件であることは直ちに陳腐化を意味しない。対象ファイルの実際の
Firestore依存有無・文書側の対象範囲定義(各文書の1節・2節の記載ルール)を個別に読み込んで
突き合わせる必要があり、これは該当venture自身のコードベース・文書構成への精査を要するため、
本venture(course-set-pasha)側から代理で是正することはしない。

## 3. 結論・持ち越し事項

- 本venture同様の「LIFFステータスエンドポイント記載漏れ」と全く同型の事例は他ventureには
  存在しないことを確認した(2.2、是正対象なし)。
- 上表(2.3)の言及0件の項目は、各venture自身が次回選定された際の
  design.md陳腐化棚卸しサイクルの候補として持ち越す(true positiveかfalse positiveかの
  判定含め、各venture側での個別精査が必要)。
- oshien-pashaの`runtime-dependency-switching-design.md`相当文書の不在についても、
  oshien-pasha自身が次回選定された際の確認事項として持ち越す。
- 本調査はドキュメント横断の文字列調査のみであり、コード変更は一切伴わない。実LLM/Stripe/
  GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・送信は一切行って
  いない。

- 作成: 2027-01-01 09:57 UTC(フェーズ493)
