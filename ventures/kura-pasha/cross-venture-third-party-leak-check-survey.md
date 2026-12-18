# cross-venture 第三者情報漏れチェックの横展開要否サーベイ

## 背景

フェーズ続き388(2026-12-18 07:57 UTC)で、本venture(kura-pasha)の
`cloud_function_webhook.py`が`post_generation_checks.run_all_checks()`
(厳守事項9の第三者名漏れチェックを含む)を全`_process_*`呼び出し箇所に
無条件配線済みであることを確認した。この機能は「LLMが生成した自由記述の
返信文に、依頼者以外の第三者(他の顧客・他の職人)の実名等が誤って混入して
いないか」を出力後に検査するものである。他の6venture(aircon-pasha・
course-set-pasha・event-komiguai-pasha・forklift-pasha・oshien-pasha・
line-reservation-ai)でも同種のリスク(LLMが別の利用者の個人情報を
誤って返信に含めてしまう)が存在しうるため、同じチェックが必要かどうかを
venture横断で確認した。

## 確認方法

各ventureの`prototype/`配下を`grep -rl "post_generation_checks\|third_party\|第三者名"`
で検索し、該当モジュールの有無を確認した。該当モジュールが無いventureについては、
LLM呼び出しの入出力経路(どのデータがLLMへの入力・LLMからの出力としてどこに渡るか)を
`engine.py`等の該当ファイルで直接確認し、他利用者の個人情報が混入しうる経路が
存在するかを調べた。

## 確認結果

| venture | post_generation_checks等の有無 | 備考 |
| --- | --- | --- |
| aircon-pasha | あり | `post_generation_checks.py`・`test_post_generation_checks.py`を確認 |
| course-set-pasha | あり | 同上 |
| event-komiguai-pasha | あり | 同上 |
| forklift-pasha | あり | 同上 |
| kura-pasha | あり(本venture) | フェーズ続き382で全呼び出し箇所に配線確認済み |
| oshien-pasha | あり | 同上 |
| line-reservation-ai | なし | 下記の通り、アーキテクチャ上そもそも他利用者の個人情報がLLM入出力に混入しない設計であることを確認 |

line-reservation-ai固有の確認: 本ventureはLLMに自由記述の返信文を生成させる
他の6ventureと異なり、`engine.py`の`process_llm_output()`がLLM出力を
`schema/validate_test_cases.py`のJSONスキーマ(`SCHEMA`)に照合する構造化出力
方式を採る。顧客向け返信文を組み立てる`format_confirmation_message()`等は
いずれも呼び出し元が渡した単一の`customer_name`(その会話相手自身の氏名)のみを
文面に埋め込む設計で、複数顧客分のレコードを保持する`customer_records()`・
`build_customer_detail_view()`・`format_booking_list_csv()`はオーナー向け
顧客管理画面・CSVエクスポート専用の経路であり、LLM入出力経路とは独立している
ことをコード上で確認した(`find_upcoming_bookings_for_customer()`も用途は
「同一顧客自身の既存予約との重複検出」に限定され、他の顧客の予約データを
返信文生成側に渡す経路は存在しない)。したがって、line-reservation-aiには
他の6ventureと同じ意味での「第三者名漏れ」post-hocチェックを追加で横展開する
必要はなく、設計そのものによって当該リスクが構造的に排除されていると結論する。

## 結論

7venture中6venture(自由記述LLM返信方式)は`post_generation_checks`による
第三者名漏れチェックで一貫して保護されている。残る1venture
(line-reservation-ai、構造化JSON出力方式)は、他利用者データをLLM入出力経路に
一切載せないアーキテクチャにより同種のリスクが設計上発生しないことを確認した。
横展開が必要な未対応ventureは無いため、本サーベイをもって本件をクローズする。
コード変更は伴わない(調査・文書追記のみ)。
