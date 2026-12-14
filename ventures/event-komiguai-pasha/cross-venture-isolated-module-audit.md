# 他venture横断「孤立モジュール」監査(フェーズ189次回候補(2)の実施記録)

フェーズ189(2026-12-13)で、本venture(event-komiguai-pasha)の`inquiry_response_drafting`
配線調査中に「判定・整形ロジックは実装済みだが実際の配線先(呼び出し元)が存在しない孤立
モジュール」というパターンを発見したことを受け、同種のパターンが他6venture(aircon-pasha・
course-set-pasha・forklift-pasha・kura-pasha・line-reservation-ai・oshien-pasha)にも
存在しないか横断確認する調査。1回のフェーズで全6venture・全モジュールを調査するのは
過大なため、複数フェーズに分けて進める(本ファイルは監査の進捗記録。各ventureの修正自体は
そのventureが次に選定されたフェーズで行う)。

## 調査方法

各ventureの`prototype/`配下で、本体コード(`test_*.py`を除く)に定義された関数・クラスが、
テストファイル以外のどの本体コードからも呼び出されていない(=実行時の配線先が存在しない)
ケースを`grep`で抽出する簡易監査。設計ドキュメント(design.md等)で「次回以降に配線」と
明記済みの既知ギャップは対象外とし、設計上は配線済みの前提であるにもかかわらず実際には
呼ばれていないものを優先して記録する。

## フェーズ193時点の調査範囲・結果(1/6venture完了)

### oshien-pasha(調査済み)

- `prototype/itinerary_draft_postprocessor.py`の`apply_venue_match_postprocessing()`:
  `test_itinerary_draft_postprocessor.py`からのみ呼び出されており、
  `generation_request_handler.py`等の本体コードからは一切呼び出されていないことを確認した。
  会場マスタとの突合・競合検出ロジックが実装済みであるにもかかわらず、生成リクエスト処理の
  実行経路に配線されていない状態(event-komiguai-pashaの`summarize_generated_output()`が
  フェーズ192まで未配線だったのと同型のパターン)。
- `prototype/post_generation_checks.py`の`run_all_checks()`(内部で`check_no_emoji_anywhere()`・
  `check_no_heading_brackets_anywhere()`を呼び出す、生成結果の絵文字・見出し記号混入チェック):
  `post_generation_checks.py`自身以外から呼び出されておらず、`generation_request_handler.py`に
  一切importされていない。他venture(例: course-set-pashaの類似チェック関数、INDEX.md記載の
  cross-venture parity言及あり)では生成直後にこの種のポストチェックが配線されている可能性が
  高く、oshien-pashaのみ配線漏れである疑いがある(他venture側の配線状況は本フェーズでは未確認、
  次回以降の調査対象)。
- 上記2件はいずれもoshien-pasha自身のコード変更は行わず、発見・記録のみに留めた(本venture
  〈event-komiguai-pasha〉の選定フェーズでは他ventureのコードを変更しない方針のため)。
  実際の配線修正はoshien-pashaが次に選定されたフェーズで対応する前提とする。

### 未調査(次回以降)

- aircon-pasha / course-set-pasha / forklift-pasha / kura-pasha / line-reservation-ai の
  5ventureは本フェーズでは未着手。次回以降のフェーズで1〜2venture/回のペースで継続する。

## 次回フェーズへの引き継ぎ

- 本監査の継続(残り5venture)。
- oshien-pashaが次に選定されたフェーズで、上記2件(`apply_venue_match_postprocessing`・
  `run_all_checks`)の配線修正(または意図的に配線しない設計判断であればその理由の明記)を
  検討する。
