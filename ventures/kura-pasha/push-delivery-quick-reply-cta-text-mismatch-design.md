# Push配信経路でのquick_reply読み捨てに伴う本文「下のボタンから」表記の不整合(フェーズ続き392)

## 発見の経緯

`cloud_function_webhook.PushBackedReplyClient`(webhook-async-two-function-design.md
「残課題・次回候補(1)」実装、フェーズ続き300)は、既知の制約として「`LinePushClient.
send_message()`にはquick_reply相当の引数が無いため、quick_replyを黙って読み捨てる」と
docstringに明記済みだった(クラス冒頭コメント参照)。本フェーズはこの既知の制約の
実害範囲を具体的に確認した。

`format_trial_end_notification_message()`が組み立てるトライアル終了通知本文は、
quick_reply添付を前提に以下の一文を含む(本文中にはURL・postbackデータを埋め込まない
設計、同関数docstring参照):

```
引き続きご利用いただく場合は、下のボタンから有料プランをお選びください。
```

この本文は、`PushBackedReplyClient`経由(Function B / Cloud Tasks非同期配信経路)で
送信された場合、`TRIAL_END_QUICK_REPLY`(「▼ 有料プランへ進む」ボタン)が読み捨てられて
添付されないため、**実在しないボタンへの案内文言だけが届く**という不整合になる。単に
CTAの利便性が落ちる(タップできないだけ)という程度の話ではなく、文面が指し示す操作
対象自体が存在しない状態になる点が、既存docstringの「既知の制約」の記載よりも一段具体的な
実害である。

## 「返信テキストで代替」が機能しない理由(確認済み)

このボタンのpostback_data(`checkout_session.START_CHECKOUT_POSTBACK_DATA`=
`"action=start_checkout"`)は、LINEのpostbackイベント経由でのみ解釈される
(`checkout_session.parse_start_checkout_postback_data()`参照)。`chatbot_intent_
router.py`を確認したところ、本venture側の自由文テキスト意図分類にはcheckout開始に
相当するカテゴリが存在しない(他venture、例えばaircon-pasha/course-set-pashaの
`checkout-intent-*-chitchat-status-mapping-review.md`に相当する文書・配線が本venture
には無い)。したがって、利用者に「『有料プランへ進む』と返信してください」のような
テキスト代替を案内しても、それを受け取った側の自由文処理は現状postbackと同じ結果には
つながらず、誤った導線を新たに作ってしまう。このため、本フェーズでは安易なテキスト
代替案内の追記は行わなかった(過大な主張を避ける)。

## 実害が発生する経路の広さ(未確認事項)

`quick_reply=TRIAL_END_QUICK_REPLY`が付与されるのは、トライアル終了通知
(`TRIAL_PERIOD_OVER_NOTICE`、1270行目付近)および`attach_limit_notice_cta`時
(1499行目付近)の2経路。いずれも`process_message_event()`が`ReplyClient`越しに
呼ぶため、呼び出し元がFunction A(同期reply、quick_reply添付成功)かFunction B
(`PushBackedReplyClient`経由、quick_reply読み捨て)かで実際の配信結果が変わる。
webhook-async-two-function-design.md「採用方式」によれば、Function Bに到達するのは
2b./2c./4.の経路のみだが、トライアル終了判定自体がメッセージ種別(2b./2c.か1./2a./3.か)
とは独立した横断チェックであるため、同一利用者が偶然どちらの経路を通るかでボタンの
有無が変わり得る。どの程度の割合がFunction B経由になるかは実LINE接続前のため実測できず、
未確認のまま次回に申し送る。

## 対応方針(未着手・次回候補)

以下はコード変更を伴わない設計上の選択肢の整理のみで、本フェーズでは実装していない
(影響範囲の精査にさらに時間を要するため、拙速な実装を避けた)。

1. **本文の出し分け**: `format_trial_end_notification_message()`に
   「ボタンを添付できるか」を示す引数を追加し、添付できない場合は「下のボタンから」の
   一文自体を出さない(例:「有料プランへのお申し込みをご希望の場合は、改めてご案内
   いたします」等、次の同期reply機会を待つ前提の文言に差し替える)文面分岐を設ける。
   影響範囲: 本関数の全呼び出し元(1291行目・1499行目)・既存テスト多数。
2. **自由文チェックアウト意図の新設**: aircon-pasha/course-set-pasha相当の
   checkout-intent-chitchat-status-mapping-reviewを本ventureにも新設し、
   Push配信時のみテキスト代替案内を文面に追加する。影響範囲が意図分類ロジック全体に
   及ぶため、本venture単独の小修正では済まない。
3. **現状維持+既知の制約の記載範囲拡大のみ**: 実害が発生する実際の頻度が不明なため、
   最小対応として本フェーズのようにdocstring・本設計文書への記載拡充にとどめ、実装は
   実LINE接続後に実利用ログで発生頻度を確認してから着手する。

本フェーズは上記3択の整理と実害範囲の確認までとし、いずれの実装にも着手していない。
`PushBackedReplyClient`・`format_trial_end_notification_message()`本体のコード変更は
無く、既存テスト379件・schema検証32件を再実行しいずれもパス(回帰なし)を確認した。
実LLM/Stripe/GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・
送信は一切行っていない。承認が必要な新規アクションは発生していないため
pending-approval.mdへの新規追記はしない(状況記録のみ、本フェーズ内で完結)。

次回候補: (1)上記3択のいずれを採用するかの判断(デフォルトは選択肢3の現状維持、
実LINE接続〈オーナー承認待ち〉後の実利用ログ確認を待つ)、(2)運営方針判断
(2026-11-08 08:00 UTC記載)が得られた場合はその着手を最優先、(3)候補継続2件
(「馬具職人工房」「Apion-leather craft lab」)の連絡チャネル確定、(4)他venture・
アイデア領域の前進。

## 是正実施(フェーズ続き393、2026-12-20 08:57 UTC)

上記3択のうち選択肢1「本文の出し分け」を採用し実装した(承認不要・実LINE接続を要さない
コード変更のため、選択肢3のデフォルト〈実LINE接続後まで現状維持〉を待たずに着手できると
判断)。

- `ReplyClient`プロトコルに`supports_quick_reply: bool = True`を追加。`InMemoryReplyClient`
  (Function A・同期経路)は`True`、`PushBackedReplyClient`(Function B・非同期経路)は
  `False`を明示する。
- `format_trial_end_notification_message()`に`can_attach_button: bool = True`引数を追加し、
  `False`時は「下のボタンから有料プランをお選びください」の一文を「引き続きご利用いただく
  場合は、有料プランへのお申し込みが必要です。」に差し替える。
- 静的文言`TRIAL_PERIOD_OVER_NOTICE`(TrialPeriodOverError発生時、1270行目付近)についても
  同種の問題があったため、ボタン非添付版`TRIAL_PERIOD_OVER_NOTICE_NO_BUTTON`を新設した。
- `process_memo_event()`側の3箇所の呼び出し元(TrialPeriodOverError・trial_end_
  notification_due・attach_limit_notice_cta経由のquick_reply添付可否判定)を
  `getattr(reply_client, "supports_quick_reply", True)`で判定し分岐するよう配線した。
  未知の`reply_client`実装(本属性を持たないテスト用スタブ等)はTrue相当(既存動作維持)
  にフォールバックする。
- `daily_scheduler.send_trial_end_reports()`(経路(B)、`LinePushClient`を直接使用し
  quick_replyの概念自体が無い)は常に`can_attach_button=False`を渡すよう修正した。これは
  本設計文書が当初「`PushBackedReplyClient`経由かどうかで確率的に発生」と整理していた
  範囲とは別に、**daily_scheduler経由の経路(B)では100%の頻度で同じ文言不整合が
  発生していた**ことを示す(オーナー承認待ちのため実LINE未接続の段階では未発覚だったが、
  コードレベルでは確定的なバグだった)。
- 新規テスト1件(`test_process_message_event_async_first_success_trial_end_notice_has_
  no_button_reference`)を追加し、既存テスト1件(`test_process_message_event_async_drops_
  quick_reply_without_error`)の期待値を是正後の文言に更新した。既存テスト380件
  (新規1件含む)・schema検証32件を再実行しいずれもパス(回帰なし)を確認した。

実LLM/Stripe/GCP/Firestore/LINE/Billing API接続・支払い・アカウント作成・外部公開・送信は
一切行っていない。承認が必要な新規アクションは発生していないためpending-approval.mdへの
新規追記はしない。

次回候補: (1)運営方針判断(2026-11-08 08:00 UTC記載)が得られた場合はその着手を最優先、
(2)候補継続2件(「馬具職人工房」「Apion-leather craft lab」)の連絡チャネル確定(直近複数回の
表記ゆれ変更検索でも特定できず保留継続中、同一手法での再検索は次回候補から除外する方針)、
(3)他venture・アイデア領域の前進。
