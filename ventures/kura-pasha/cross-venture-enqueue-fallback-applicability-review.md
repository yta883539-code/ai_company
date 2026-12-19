# enqueue-fallback-owner-notification / 監視指標設計の他venture横展開可否レビュー

## 背景

フェーズ続き305・306(enqueue-fallback-owner-notification-design.md横展開、
cloud-monitoring-alert-policy-design.md 5節)の「次回候補」として、
forklift-pasha・event-komiguai-pasha・oshien-pashaの3ventureについても
Cloud Tasksのenqueue失敗時フォールバック挙動・関連する監視指標設計が
適用できるかの個別確認が残っていた。本フェーズで確認した。

## 確認結果: 3venture全て「対象外」

grep("Cloud Tasks|enqueue", ventures/<slug>/*.md)を各venture配下の全Markdownに対し実行し、
該当する設計文書・言及の有無を確認した。

- **forklift-pasha**: 0件。`stripe-webhook-entry-point-design.md`のみ存在し、Cloud Tasks等の
  非同期キューへの言及は無い。
- **oshien-pasha**: 0件。同様に`stripe-webhook-entry-point-design.md`のみで、Cloud Tasks言及なし。
- **event-komiguai-pasha**: 1件のみ(`deployment-runbook.md`)。ただし該当箇所を確認した結果、
  言及は「本ventureにはCloud Tasks経由の非同期処理は不要」という設計上の除外理由の説明
  だった。同ドキュメントは、line-reservation-aiのFunction B(Cloud Tasks経由の非同期本処理)・
  Function C(リマインド定期実行)に相当する処理が、本ventureでは不要である理由を以下のように
  明記している:
  - 会話状態マシンが無く「1フォーム送信=1イベント→LLM呼び出し→4出力生成→画面表示」で
    同期的に完結する構成であるため。
  - 課金モデルが都度決済(one-time-checkout)であり、継続課金のサブスクリプション状態管理・
    複数Webhookイベント種別の分岐が不要なため、Stripe Webhook処理自体も単純。

## 結論

3venture(forklift-pasha・event-komiguai-pasha・oshien-pasha)はいずれも、
kura-pasha・course-set-pasha・aircon-pasha・line-reservation-aiが持つ
「LINE Webhook受信→Cloud Tasksへenqueue→非同期本処理」という2段構成を
そもそも採用していない(Stripe Webhookのみ、または同期完結型のフォーム処理)。
したがって、enqueue-fallback-owner-notification-design.mdのパターンおよび
cloud-monitoring-alert-policy-design.md 5節の監視指標設計は、**3venture全てに
適用対象が存在せず「該当なし」**と判断する。今後、これら3ventureが将来的に
Cloud Tasks等の非同期キューを採用する設計変更を行う場合にのみ、本パターンの
適用を再検討すればよい。

本レビューにより、フェーズ続き305・306の次回候補(2)はクローズとする。

## 検証方法

```
grep -lE "Cloud Tasks|enqueue" ventures/forklift-pasha/*.md ventures/event-komiguai-pasha/*.md ventures/oshien-pasha/*.md
```

コード変更・設計変更は発生していない(横展開不要という結論の記録のみ)。

## 追記(2026-12-19 05:57 UTC、event-komiguai-pashaフェーズ203による再検証)

フェーズ202(本日00:57 UTC)で、kura-pasha側の別の横展開survey(subscription-updated-
event-order-guard-cross-venture-survey.md)が「調査範囲(呼び出し元かハンドラ関数自体か)
の見落とし」による誤判定を含んでいたことが判明した。本レビューも同種の検証範囲の見落とし
(具体的には、上記「検証方法」のgrepコマンドが`ventures/<slug>/*.md`という各venture直下の
Markdownのみを対象とし、サブディレクトリ〈prototype/等〉や実装コード〈*.py〉を対象に
含んでいなかった点)がないかを再検証した。

```
grep -rlE "Cloud Tasks|enqueue" ventures/forklift-pasha/ ventures/event-komiguai-pasha/ ventures/oshien-pasha/ --include="*.md"
grep -rlE "Cloud Tasks|enqueue|cloud_tasks" ventures/forklift-pasha/ ventures/event-komiguai-pasha/ ventures/oshien-pasha/ --include="*.py"
```

再検証の結果、再帰検索でも新たな該当ファイルは増えなかった(`*.py`は0件、`*.md`で
ヒットしたforklift-pasha/README.md・event-komiguai-pasha/README.md・
cross-venture-isolated-module-audit.mdはいずれも本レビュー作成日〈2026-12-15〉より後に
追記された箇所であり、内容を確認してもいずれも「Cloud Tasks非同期キューを採用していない
ため対象外」という本レビューの結論をそのまま踏襲する言及か、kura-pasha自身のエントリ
ポイントに関する言及であって、3venture側に新たなenqueue実装が追加された事実はないことを
確認した)。したがって、本レビューの「3venture全て該当なし」という結論に検証範囲の見落とし
は無く、訂正は不要と判断する(フェーズ202の誤判定とは異なり、本件は是正不要でクローズ)。

本venture(event-komiguai-pasha)自身のコード変更は伴わない(他venture配下ファイルの
確認が中心)。回帰確認として本venture側の既存テスト247件・schema検証22件を再実行し、
いずれもパス(回帰なし)を確認した。
