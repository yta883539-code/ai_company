# アラート閾値・対象関数件数 横並び監査(フェーズ254)

フェーズ253「次回候補」(2)に対応し、billing-budget-cap-safeguard-design.md横展開確認
(フェーズ251〜253で完了)に続く「別種の横展開監査」として、7venture全ての
cloud-monitoring-alert-policy-design.mdを対象に、(a)アラート閾値(しきい値・ローリング
ウィンドウ)の横並び一致、(b)各venture側が明記する「対象関数/対象エントリポイント」の
個数・内訳が、実際のprototype/配下の実装(`def get_.*runtime_dependencies`で始まる関数)
と一致しているか、の2点を機械的に確認した。

## 確認方法

各venture配下で以下を実行し、実装側の実態を機械的に洗い出した上で、各venture側
cloud-monitoring-alert-policy-design.mdの記載と突き合わせた。

```
grep -rho "^def get_[a-zA-Z_]*runtime_dependencies" ventures/<venture>/prototype/*.py | sort -u
```

`get_budget_cap_auto_disable_runtime_dependencies()`は実Billing API接続の切替のみを扱い
Firestoreランタイム依存構築失敗の検知対象ではない(forklift-pashaフェーズ192以降、
全venture共通の既存整理)ため、件数比較からは一貫して除外した。

## 結果: しきい値(ローリングウィンドウ)

7venture全てで、Firestoreランタイム依存構築失敗アラート・意図分類失敗系アラートの
いずれも「直近60分間で合計1件以上(`count > 0`、ローリングウィンドウ60分、アラート
集計`sum`)」で統一されており、venture間の不一致は見つからなかった(是正対象なし)。
line-reservation-aiの5.3節(json出力リトライ失敗、日次6件以上)・oshien-pashaの
キャンセル待ち関連(24時間のべ10件以上)は、いずれも検知対象の性質が異なるため意図的に
緩い閾値を採用していることが各ドキュメント内に明記されており、横並びの不一致ではなく
正当な差異と判断した。

## 結果: 対象関数/エントリポイントの個数

| venture | ドキュメント記載の個数 | 実装側の実際の個数(budget_cap除く) | 判定 |
|---|---|---|---|
| aircon-pasha | 5(5.2節で列挙) | 5 | 一致 |
| course-set-pasha | 個数は明記せず「複数関数(webhook・checkout・portal・stripe・申込フォーム・ライフサイクル通知系)」と列挙のみ | 6 | 数値記載なし(是正対象なし、記載自体に誤りはない) |
| event-komiguai-pasha(本venture) | 4(フェーズ123で確定) | 4 | 一致 |
| forklift-pasha | 8(フェーズ350で7→8に是正済み) | 8 | 一致(既に是正済み) |
| kura-pasha | 数値記載は無いが「両エントリポイント」(Webhook・日次チェック)と記述 | 2 | 一致 |
| line-reservation-ai | 3(3関数、5.1節以降で一貫) | 3 | 一致 |
| oshien-pasha | runtime-dependency-switching-design.md相当の構成が未構築のため本種別のアラート自体が対象外(1節に明記) | 該当なし | 対象外(記載と実態が一致) |

forklift-pasha以外の6venture全てで、ドキュメント記載(数値を明記している場合)と実装側の
実際の関数個数に齟齬は見つからなかった。forklift-pashaは前回フェーズ350で既に是正済みの
ため、本監査でも一致を再確認したのみで新規の是正は発生していない。

## 結論

今回の横並び監査では、新規の長期陳腐化(記載と実態の齟齬)は見つからなかった
(是正対象なし)。これまでのフェーズ(252・253・350)で発見した齟齬はいずれも
是正済みであることを独立に再確認した形となる。

コード変更なし。本venture既存テスト(`python3 -I -m unittest discover -s prototype -p
"test_*.py"`、252件)・schema検証(`python3 -I schema/validate_test_cases.py`、22件中22件
パス)を独立再実行し、いずれもパス(回帰なし)を確認した。実LLM/Stripe/GCP/Firestore API
接続、支払い・アカウント作成・外部公開・送信は本フェーズでも一切行っていない。

次回候補: (1)運営方針確認へのオーナー回答が得られた場合はその着手を最優先、
(2)本監査で対象外とした`resource.type`のリソースラベル値確定(実プロジェクト作成後
に要確認、全venture共通の既存残課題)以外の横展開監査として、各ventureの通知チャネル
(`OWNER_ALERT_EMAIL_PLACEHOLDER`)の用途説明文言に齟齬がないか確認することを検討する、
(3)他venture・アイデア領域の前進(7venture中、最終更新が最も古いventureを次回以降も
優先的に選定する運用を継続)。
