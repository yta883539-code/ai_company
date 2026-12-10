# cross-venture llm-api-cost-estimate.md モデル世代陳腐化サーベイ(フェーズ続き369)

## 背景

kura-pashaフェーズ続き368(2026-12-08 14:00 UTC)で、本venture自身のllm-api-cost-
estimate.mdがHaiku 4.5/Sonnet 5/Opus 5という旧世代モデルの料金表のまま陳腐化していた
のを発見し、claude-apiスキル記載の最新料金表(Haiku 5.5: $0.10/$0.50、Sonnet 5.5:
$2.00/$10.00、Opus 5.5: $4.00/$20.00)に基づき是正した。その際の「次回候補(2)」として、
同じ陳腐化パターンが他6venture(course-set-pasha・aircon-pasha・event-komiguai-pasha・
forklift-pasha・line-reservation-ai・oshien-pasha)のコスト試算文書にも存在する可能性が
指摘されていた。本フェーズでは各venture該当ファイルの料金表を目視確認し、陳腐化の有無を
横断的に棚卸しする(個別venture側ファイルの修正自体は本フェーズのスコープ外とし、次回
以降の各venture個別フェーズでの修正候補として記録するのみ)。

## 確認結果

| venture | 該当ファイル | 料金表の状態 |
| --- | --- | --- |
| course-set-pasha | llm-api-cost-estimate.md | **陳腐化**: Haiku 4.5/Sonnet 5($3、導入価格$2は2026-08-31終了済み)/Opus 5のまま |
| aircon-pasha | llm-api-cost-estimate.md | **陳腐化**: course-set-pashaと同様、Haiku 4.5/Sonnet 5(導入価格表記含む)/Opus 5のまま |
| line-reservation-ai | llm-api-cost-estimate.md | **陳腐化**: 作成時点(2026-09-11)で既に導入価格終了を自己言及しつつ標準料金のHaiku 4.5/Sonnet 5/Opus 5を採用、5.5世代への更新は未反映 |
| event-komiguai-pasha | llm-api-cost-estimate.md | 是正済み: Haiku 5.5/Sonnet 5.5/Opus 5.5の料金表 |
| forklift-pasha | llm-api-cost-estimate.md | 是正済み: Haiku 4.5(入力トークン表記部分のみ旧世代名が残存)/Sonnet 5.5(現行Sonnet)/Opus 5.5(現行Opus・既定モデル)表記、aircon-pasha版との世代差を本文中に補注済み |
| oshien-pasha | (該当ファイルなし) | 対象外: llm-api-cost-estimate.md系ファイル自体が存在しない |

## 示唆

- 6venture中3venture(course-set-pasha・aircon-pasha・line-reservation-ai)が未是正。
  いずれも「結論(LLM API原価は事業性を圧迫する主要因にならない)」自体が変わる可能性は
  低いが(kura-pasha是正時も最保守的組み合わせがOpus 5約8.48円→Opus 5.5約6.78円に低下した
  のみで結論は不変)、1ターン・1予約あたりのコスト試算の絶対値・pricing-plan.md等の
  参照数値は是正により下がる方向になる見込み。
- forklift-pashaは既にSonnet 5.5/Opus 5.5へ是正済みだが、料金表見出し行の「Claude Haiku
  4.5」表記のみ旧世代名が残っている(値自体はHaiku系の$1.00/$5.00のまま、5.5世代の
  $0.10/$0.50への更新が未反映である可能性があるため、forklift-pasha側の次回フェーズで
  要再確認)。
- 3venture分の是正は各venture自身の次回「最も更新が止まっているventure」選定フェーズで
  実施するのが本リポジトリの既存運用パターン(1フェーズ1venture前進)と整合する。本サーベイは
  発見・記録のみに留め、他venture側ファイルの編集は行っていない。

## 参照元

- kura-pasha/llm-api-cost-estimate.md(フェーズ続き368是正版)
- course-set-pasha/llm-api-cost-estimate.md
- aircon-pasha/llm-api-cost-estimate.md
- line-reservation-ai/llm-api-cost-estimate.md
- event-komiguai-pasha/llm-api-cost-estimate.md
- forklift-pasha/llm-api-cost-estimate.md
