# 他venture横断「FAQ下書き文書とLP HTML実装の不一致」監査(フェーズ223次回候補(2)の実施記録)

フェーズ223(2026-12-22 21:57 UTC)で、本venture(event-komiguai-pasha)の
faq-draft.md(フェーズ222で新規作成)とlanding-page/index.htmlを実際に突き合わせたところ、
index.htmlには本文書作成前から別文面の簡易FAQ(4問)が既に存在していたことが判明し、
重複しない4問を追記する形で統合した。この「独立したFAQ下書き.mdを後から作成した結果、
HTML側に既存のFAQ記載があることを見落としていた」というパターンが、他6venture
(aircon-pasha・course-set-pasha・forklift-pasha・kura-pasha・line-reservation-ai・
oshien-pasha)にも存在しないか横断確認する。

## 調査方法

各venture配下を`find`で検索し、(1)LP掲載用の顧客向けFAQを主題とする独立したMarkdown
文書(本ventureのfaq-draft.mdに相当するもの)の有無、(2)landing-page/index.html内に
既に「よくある質問」セクションが存在するか、を確認した。

## 調査結果(6/6venture完了)

| venture | 独立したLP向けfaq-draft.md相当の文書 | index.html内のFAQセクション |
|---|---|---|
| aircon-pasha | なし(owner-faq-routing-design.md等は店舗オーナー向け運用FAQで対象外) | あり |
| course-set-pasha | なし(同上) | あり |
| forklift-pasha | なし | あり |
| kura-pasha | なし(同上) | あり |
| line-reservation-ai | なし(faq-escalation-boundary.md等は問い合わせ自動応答の線引き設計で対象外) | あり |
| oshien-pasha | なし | あり |

6venture全てで、LP向け顧客向けFAQは当初からindex.html側に直接記述されており、本venture
(event-komiguai-pasha)のように後から独立したfaq-draft.mdを新規作成する経緯を辿った
ventureは他に存在しなかった。独立したFAQ下書き文書とHTML実装の二重管理状態そのものが
発生していないため、フェーズ223で発覚した「後から作成した下書きが既存HTML記載を見落とす」
という不一致パターンが再発するリスクは他6venture側には存在しないと判断する。

(なお、各ventureに存在する`owner-faq-routing-design.md`等は、店舗オーナー・運用担当者
向けの問い合わせルーティング設計文書であり、本調査が対象とする「LP掲載用の顧客向けFAQ
文面」とは主題・読み手が異なるため比較対象に含めていない。)

## 結論・是正要否

是正不要。6/6venture完了。本監査はこれで完了としクローズする。今後いずれかのventureで
LP向けFAQを独立文書として新規作成する運用に切り替える場合は、作成前に当該venture自身の
index.htmlへの既存記載有無を最初に確認する(本venture フェーズ223の反省点)運用を徹底
すること。
