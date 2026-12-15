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

## 追記(フェーズ続き384、2026-12-15 09:57 UTC): 全6venture是正完了のクローズ

本サーベイ時点(フェーズ続き369)で「未是正」とした3venture(course-set-pasha・
aircon-pasha・line-reservation-ai)について、各venture側ファイルを改めて確認した
結果、全て是正済みであることを確認した。

| venture | 是正時期 | 備考 |
| --- | --- | --- |
| course-set-pasha | 2026-10-16追記(本サーベイより前) | 本サーベイ作成時点で既に追記済みだったが、本文冒頭の旧世代表のみを見て「陳腐化」と誤判定していた。末尾の「追記(2026-10-16)」節にHaiku 5.5/Sonnet 5.5/Opus 5.5の更新後料金表・試算が存在する |
| aircon-pasha | 2026-12-11 フェーズ454 | 「訂正」節で是正済み |
| line-reservation-ai | 2026-12-14「追記」 | 是正済み(kura-pashaフェーズ続き381で確認時点では未是正だったが、同日中にline-reservation-ai自身のフェーズで是正) |
| forklift-pasha | 直近コミット(Haiku 4.5→5.5是正) | 本サーベイが指摘した見出し行の旧世代名残存も解消済み |
| event-komiguai-pasha | (本サーベイ時点で既に是正済み) | 変更なし |
| oshien-pasha | 対象外 | llm-api-cost-estimate.md系ファイル自体が存在しないため変更なし |

なお、kura-pasha自身のフェーズ続き381(2026-12-14 17:57 UTC)でcourse-set-pasha・
aircon-pasha・line-reservation-aiの是正状況を横断確認し、本サーベイの次回候補(2)〜(3)
を本venture側README.mdの「次回候補」リストからは既にクローズ済みだったが、本サーベイ
ファイル自体の上表(「確認結果」節)は旧い「陳腐化」判定のまま更新されずに残っており、
cross-document parityの陳腐化(ある文書の記載更新が別文書側の確定済み結論に追随して
いない)が生じていた。本追記により、本サーベイファイル自体も含めて全6venture分の
是正状況が一致したことを確認し、本件を完全にクローズする。次回以降、新たなモデル世代
(現行Claude 5.5世代の後継)が登場した際は、改めて横断サーベイを起こす。

## 参照元

- kura-pasha/llm-api-cost-estimate.md(フェーズ続き368是正版)
- course-set-pasha/llm-api-cost-estimate.md(2026-10-16追記)
- aircon-pasha/llm-api-cost-estimate.md(フェーズ454・2026-12-11是正)
- line-reservation-ai/llm-api-cost-estimate.md(2026-12-14是正)
- event-komiguai-pasha/llm-api-cost-estimate.md
- forklift-pasha/llm-api-cost-estimate.md(是正済み)
