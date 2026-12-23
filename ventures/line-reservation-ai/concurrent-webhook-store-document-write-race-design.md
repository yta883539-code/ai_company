# 複数Webhookイベント同時処理時のstores/{storeId}ドキュメント競合書き込みリスク設計検討

## 1. 背景・契機

フェーズ続き472(2026-12-18 23:57 UTC)の次回候補(1)「design.md 5節3.が指摘する『複数スト
アが同一`stores/{storeId}`ドキュメントへほぼ同時に書き込む場合の競合確認』」への対応として
本フェーズで調査・検証した。

## 2. 具体的な競合シナリオ(コード根拠)

- `prototype/stripe_webhook_entry_point.py` 258〜288行目: `EVENT_CHECKOUT_SESSION_COMPLETED`
  分岐は`subscription_store.get_subscription_state()` → `handle_subscription_activated()`で
  メモリ上のstateを変更 → `subscription_store.set_subscription_state()`という
  get→mutate→set(merge=True)の往復を行い、`plan`・`nextBillingDate`・`messageTone`・
  `suspensionReason`・`lastSubscriptionEventTime`の5フィールドを無条件に書き戻す
  (`firestore_store_subscription_state_adapter.py` 54〜61行目)。
- 同373〜430行目: `EVENT_CUSTOMER_SUBSCRIPTION_UPDATED`分岐は
  `cancellation_store.get_cancellation_state()` → `handle_subscription_updated()` →
  `cancellation_store.set_cancellation_state()`という同型の往復を行い、`plan`・
  `ownerUserId`・`periodEndDate`・`messageTone`・`suspensionReason`等10フィールドを無条件に
  書き戻す(`firestore_store_cancellation_state_adapter.py` 63〜78行目)。
- `firestore_store_cancellation_state_adapter.py`のdocstring(11〜16行目)が明記する通り、
  `plan`・`messageTone`・`suspensionReason`・`lastSubscriptionEventTime`は
  `subscription_store`・`cancellation_store`の両方が読み書きする共有フィールドである。
- Stripeは実運用上、決済完了直後に`checkout.session.completed`と
  `customer.subscription.updated`をほぼ同時(数百ミリ秒差)に配信することが一般的であり、
  Cloud Functions側も同時実行数>1の設定や再送による重複起動を許す構成では、この2イベントが
  異なるインスタンスで並行処理されうる。

## 3. 失われる更新(lost update)の発生メカニズム

T0: 両ハンドラがそれぞれ`get()`で同一ドキュメントの現在状態を読む(互いに他方の変更をまだ
見ていない) → ハンドラA(`checkout.session.completed`)がメモリ上のstateを変更し
`set(merge=True)`で書き込む → ハンドラB(`customer.subscription.updated`)が(T0時点で読んだ)
古いstateを基に、Aの変更を含まない値で`messageTone`等の共有フィールドを上書きする。結果、
Aが書き込んだ値は消え、Bが読んだ時点の古い値に巻き戻る。

これは既存のstale-eventガード(`subscription-event-order-guard-design.md`等、event_timeと
`last_subscription_event_time`/`last_subscription_updated_event_time`の比較)では検知でき
ない。ガードは「このイベント自体が過去に処理済みのイベントより古いか」だけを見ており、
「自分の`get()`と`set()`の間に別ハンドラの書き込みが割り込んだか」は見ていないため。

さらに、既存テスト`test_set_cancellation_state_writes_owner_line_user_id_to_avoid_
regression_on_next_read`が明示する通り、各ストアは「読み取った値をそのまま書き戻す」設計
方針を意図的に採用している(無関係フィールドを書き戻さないと次回読み取り時に後退するため)。
この方針自体はstore単体の後退防止には有効だが、他storeとの共有フィールド競合に対しては
逆に競合範囲を広げる副作用がある(本来今回のイベントでは変更していないフィールドまで、
`get()`時点の値で毎回上書きしてしまうため)。

## 4. 対応案の比較

- (a) Firestoreトランザクション化: `run_transaction()`で`get`→`mutate`→`set`を1トランザク
  ションにまとめ、同時書き込み時はFirestore側が自動リトライする。現状のProtocol(`get_xxx_
  state`/`set_xxx_state`の2メソッド分離)を崩す必要があり、各adapter・呼び出し元の変更コスト
  が大きい。また実Firestore接続後でないと本番相当の競合挙動(トランザクション競合時のリトライ
  動作)を検証できない。
- (b) 部分更新(update)化: `.set(merge=True)`で全読み取りフィールドを書き戻す現行方式をやめ、
  各ハンドラが実際に変更したフィールドのみ`.update({変更フィールド: 値})`する。これにより
  「今回読んだだけで変更していないフィールドを古い値で上書きする」経路自体を無くせるため、
  本フェーズで再現したlost updateの発生条件そのものを削減できる。Protocol変更は不要
  (adapter内部の書き込み実装のみ変更)で済み、実Firestore未接続の現段階でも設計・実装・
  フェイクでの検証を進められる。ただし`handle_xxx()`各関数が「変更したフィールドの一覧」を
  現状返していない(常に全フィールドを持つstateオブジェクトを返す設計)ため、変更差分をどう
  機械的に導出するかの設計が別途必要。
- (c) store_id単位の直列化キュー: Cloud Tasks等で同一store_idのイベントを直列処理に強制する。
  根本解決だが実GCPサービス(Cloud Tasks)の追加契約・構成が必要で、現状「実GCPプロジェクト
  未承認」という全venture共通のボトルネック(2026-11-08 08:00 UTC運営方針確認、オーナー無回答
  継続中)にさらに依存が増えるため、現段階では採用しない。

## 5. 本フェーズの結論

実Firestore接続がオーナー承認待ちで未着手の現段階では(a)(c)は本格検証できないため、承認不要
な範囲で設計・検証を進められる(b)を優先候補として記録する。本フェーズでは設計の記録と、
現行実装でlost updateが実際に起こることを示す再現テストの追加に留め、3アダプタの書き込み
ロジック変更自体は次回以降のフェーズに持ち越す(1フェーズでの変更範囲を抑える既存運用方針に
合わせる)。

## 6. 再現テスト

`prototype/test_concurrent_store_document_write_race.py`に、2つのハンドラが同一
`stores/{storeId}`ドキュメントに対し`get`→`mutate`→`set(merge=True)`をinterleaveする
再現テストを追加し、現行方式ではlost updateが発生すること(
`test_interleaved_writes_to_shared_fields_lose_the_earlier_update`)、および非共有フィール
ドはこの競合の影響を受けないこと(`test_non_shared_fields_are_not_affected_by_the_race`)を
それぞれ確認した。全テスト実行(`python3 -I -m unittest discover -s prototype -p
"test_*.py"`)は1182件(新規2件含む)全てパス、schema検証28件も回帰なしを確認した。

このテストは現状の実装の挙動を記録するものであり、修正の正しさを検証するものではない。
(b)の部分更新方式を実装した後は、同じ手順(interleaveされたget/set呼び出し順)を再実行し、
`messageTone`の値が`"gentle"`のまま残る(lost updateが解消される)ことを確認する回帰テスト
として転用する想定。

## 次回候補(フェーズ続き473時点)

(1) 対応案(b)の部分更新方式を実際に`subscription_store`・`cancellation_store`・
`dunning_store`の3アダプタに適用し、本フェーズの再現テストを「lost updateが解消される」
内容に書き換えて回帰確認する、(2) `handle_xxx()`各関数の戻り値から「実際に変更したフィールド
一覧」をどう機械的に導出するか(現状は全フィールドを持つstateオブジェクトを無条件に返す設計
のため、変更差分の検出ロジックが別途必要)の設計、(3) 実GCP/Firestoreプロジェクト自体の作成
(オーナー承認待ち)。

実LLM/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は本フェーズでも
一切行っていない。承認が必要な新規アクションなし。

## 7. 対応案(b)の実装(フェーズ続き474、2026-12-19 04:57 UTC)

上記次回候補(1)を実施した。`handle_xxx()`側の戻り値形式(次回候補(2))を変更せずに済む
よう、差分検出はアダプタ内部に閉じて実装した。各アダプタのインスタンスに
`self._last_read: dict[str, dict]`を持たせ、`get_xxx_state()`が読んだ生データ
(Firestoreドキュメントの素の`dict`)をstore_id単位で記録しておき、`set_xxx_state()`では
これから書こうとする新しい値を、記録しておいた読み取り時点の値とフィールドごとに比較し、
実際に変化したフィールドのみを`.update()`で書き込む(変化したフィールドが無ければ書き込み
自体を省略)。このインスタンスで一度も`get()`していない(または未契約/対象外だった)
store_idへの初回書き込みは比較の基準が無いため、従来通り`.set(merge=True)`で全フィールドを
書き戻すフォールバックを残した(新規契約時の初回書き込み等はこの経路を通る)。

3アダプタ(`firestore_store_subscription_state_adapter.py`・
`firestore_store_cancellation_state_adapter.py`・`firestore_store_dunning_state_adapter.py`)
全てに同型の修正を適用した。Protocol(`get_xxx_state`/`set_xxx_state`の2メソッド構成)・
呼び出し元(`stripe_webhook_entry_point.py`等)は無変更。

再現テスト`test_concurrent_store_document_write_race.py`の
`test_interleaved_writes_to_shared_fields_lose_the_earlier_update`を
`test_interleaved_writes_to_shared_fields_no_longer_lose_the_earlier_update`に書き換え、
同じinterleave手順で今度は`messageTone`が`"gentle"`のまま残る(lost updateが解消される)
ことを確認する回帰テストとした。もう一方の`test_non_shared_fields_are_not_affected_by_the_race`
は変更不要で引き続きパスすることを確認した。3アダプタそれぞれの単体テスト
(`test_firestore_store_subscription_state_adapter.py`等)のフェイクDocumentRefに
`update()`メソッドを追加(既存の`set(merge=True)`呼び出しテストは無変更で引き続きパス)。
全テスト実行(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)は1182件全て
パス、schema検証(`python3 -I schema/validate_test_cases.py`)も28件全てパスを確認した。

本フェーズでは実GCP/Firestoreプロジェクトは未作成(オーナー承認待ち継続中)のため、本番
Firestore相手の実際の同時書き込み挙動(ネットワーク遅延・リトライ等)はまだ検証できていない。
上記の次回候補(2)(`handle_xxx()`戻り値からの変更差分の機械的導出)・(3)
(実GCP/Firestoreプロジェクト作成)は引き続き持ち越し。

実LLM/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は本フェーズでも
一切行っていない。承認が必要な新規アクションなし。

## 8. 次回候補(2)「`handle_xxx()`戻り値からの変更差分の機械的導出」の要否再検証(フェーズ続き475、2026-12-19 09:57 UTC)

フェーズ続き474の次回候補(2)(「`handle_xxx()`各関数の戻り値から『実際に変更したフィールド
一覧』をどう機械的に導出するか」)が、7節で実装済みの方式(アダプタが`get()`時点の生データを
`self._last_read`に記録し、`set()`時点の新しい値と逐一比較して差分フィールドのみ`update()`
する方式)によって既に実質的に解消されているかどうかをコード根拠で再確認した。

`stripe_webhook_entry_point.py` 270〜287行目(`EVENT_CHECKOUT_SESSION_COMPLETED`分岐)を
確認したところ、`handle_subscription_activated()`の戻り値`outcome`が`SEND_FAILED`の場合
のみ`set_subscription_state()`自体を呼ばずreturnするが、それ以外の全outcome
(`STALE_EVENT`・`ALREADY_ACTIVE`・`OUT_OF_SCOPE_PAYMENT_FAILED`・正常系)では、
`handle_subscription_activated()`が`state`を変更したか否かに関わらず無条件に
`set_subscription_state(store_id, state)`を呼んでいることを確認した。

`cloud_function_subscription_activated_webhook.py`の`handle_subscription_activated()`
175〜220行目を確認すると、`STALE_EVENT`(199行目)・`ALREADY_ACTIVE`/
`OUT_OF_SCOPE_PAYMENT_FAILED`(203〜204行目)のいずれの早期returnでも`state`は一切変更
されず、呼び出し元から渡された引数のまま(読み取り時点の値のまま)呼び出し元に返る。つまり
これらのoutcomeでは、呼び出し元が「呼ぶべきかどうか」を判断するまでもなく、
`set_subscription_state()`に渡される`state`は`get_subscription_state()`が返した値と
フィールドレベルで完全に一致する。

この場合、7節で実装済みのアダプタ側diff(`baseline.get(k) != v`での比較)は`changed = {}`
(空集合)となり、`update()`呼び出し自体がスキップされる(`firestore_store_subscription_
state_adapter.py` `set_subscription_state()`の`if changed:`分岐)。つまり、
`handle_xxx()`側が明示的に「何も変更していない」という情報をオブジェクトの戻り値や専用の
フラグとして呼び出し元・アダプタへ伝える設計を別途追加しなくても、アダプタ内部の値レベル差分
検出だけで同じ効果(不要な書き込みの抑止)が既に得られている。

結論として、次回候補(2)は独立した設計・実装課題としては不要であり、7節の実装時点で
事実上クローズ済みであったと判断する。INDEX.mdの該当記述(フェーズ続き474時点で「持ち越し」
としていた記載)を本フェーズの結論に合わせて訂正する。

検証はコード読解のみで、プロダクションコードの変更は行っていない。念のため既存テスト
`python3 -I -m unittest discover -s prototype -p "test_*.py"`(1182件)・
`python3 -I schema/validate_test_cases.py`(28件)を再実行し、いずれもパス(回帰なし)を
確認した。

## 次回候補(フェーズ続き475時点)

(1) 実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、(2) 他venture・
アイデア領域の前進。

実LLM/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は本フェーズでも
一切行っていない。承認が必要な新規アクションなし。

## 9. 他Firestoreアダプタ(store_profile_store・store_settings_store)への横展開確認(フェーズ続き493)

本節の対象は`stores/{storeId}`ドキュメントを共有する5アダプタ(subscription_store・
cancellation_store・dunning_store・store_profile_store・store_settings_store)のうち、
4節〜7節でlost update対応(diffベースの部分更新化)を実装済みのsubscription_store・
cancellation_store・dunning_storeの3件を除いた残り2件(`firestore_store_profile_store.py`・
`firestore_store_settings_store.py`)について、同種のlost updateリスクが残っていないかを
確認した。

両ファイルの全setter(`set_stripe_customer_id`・`set_owner_is_following`・
`set_owner_user_id`・`set_suspension_reason`・`set_owner_email`・
`set_blocked_but_billing_owner_notified_at`・`set_plan`・`set_menu_durations`・
`set_store_faq_info`・`set_checkout_session_completed_event_time`・
`set_business_hours_raw`・`set_weekday_business_hours_raw`・`set_closed_weekdays`・
`set_closed_dates`・`set_slot_interval_minutes`等、計15メソッド)を確認したところ、いずれも
「`get()`で読んだ全フィールドを含む辞書を組み立てて`set()`で書き戻す」という、4節で問題と
なっていたパターン(3・4節で確認済みのsubscription_store等の旧実装)ではなく、各setterが
自分の担当する1フィールドのみを`{"fieldName": value}, merge=True`で書き込む設計になっている
ことを確認した。`merge=True`は指定したフィールドのみを更新し他の既存フィールドには一切
触れないため、別のsetter(または別アダプタ)が同一ドキュメントの別フィールドへ同時に書き
込んでも、互いの変更を上書き・消失させることはない。したがって両ファイルは4節の対応(b)を
後から適用するまでもなく、設計時点からlost updateが構造的に発生しない実装になっていると
判断した(是正不要)。

検証はコード読解のみで、プロダクションコードの変更は行っていない。既存テスト
`python3 -I -m unittest discover -s prototype -p "test_*.py"`(1190件)・`python3 -I
schema/validate_test_cases.py`(28件)を再実行し、いずれもパス(回帰なし)を確認した。

## 次回候補(フェーズ続き493時点)

(1) 実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、(2) 他venture・
アイデア領域の前進。

実LLM/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は本フェーズでも
一切行っていない。承認が必要な新規アクションなし。

## 10. `conversation_state_store`(フェーズ続き499で新規実装)への横展開確認(フェーズ続き500)

フェーズ続き499で新規実装された`firestore_conversation_state_adapter.
FirestoreConversationStateStore`は、本文書が対象としてきた`stores/{storeId}`ドキュメントを
共有する5アダプタ(subscription_store・cancellation_store・dunning_store・
store_profile_store・store_settings_store)とは異なる`stores/{storeId}/
conversations/{sessionId}`サブコレクションに書き込む設計である
(firestore_conversation_state_adapter.py docstring、firestore-data-model.md 3節)。
同アダプタのdocstringは「他アダプタと異なりフィールド名変換・部分更新(diffベースupdate)は
行わない薄いパススルー」である旨を既に明記しているが、4節で問題となった「lost update」
自体が本当に発生しえない設計かどうか(コード根拠)は本文書側でまだ明示的に確認していな
かったため、本フェーズで確認した。

firestore-data-model.md 3節・396行目を確認したところ、`stores/{storeId}/
conversations/{sessionId}`ドキュメントへの書き込み元は
`ConversationFlowStateMachine._states`(= `cloud_function_process_event.py`の
`_persist_conversation_state()`経由の`conversation_state_store.set()`呼び出し)の
1箇所のみであり、他のどのアダプタ・どのsetterもこのドキュメントパスへ書き込まない
(他5アダプタはいずれも`stores/{storeId}`直下のドキュメントが対象で、サブコレクション
`conversations/{sessionId}`は対象外)。また同一`sessionId`(= `userId`)に対する
書き込みも、1回のLINE Webhookリクエスト処理につき`_persist_conversation_state()`が
単一の会話フロー(`ConversationFlowStateMachine`)から高々1回呼ばれる設計であり、
同一ユーザーからの複数リクエストが同時に重複処理される前提自体を本venture側は想定して
いない(他のwebhook冪等性設計でも同様の前提を置いている)。したがって、4節で実際に
問題となった「同一ドキュメントの異なるフィールドへの同時書き込みによる取りこぼし」という
意味でのlost updateは、`conversation_state_store`について構造的に発生しえないことを
確認した(是正不要、フェーズ続き499の設計判断は妥当)。

検証はコード読解のみ(`firestore-data-model.md`・`firestore_conversation_state_adapter.py`・
`cloud_function_process_event.py`)で、プロダクションコードの変更は行っていない。既存テスト
`python3 -I -m unittest discover -s prototype -p "test_*.py"`(1217件)・`python3 -I
schema/validate_test_cases.py`(28件)を再実行し、いずれもパス(回帰なし)を確認した。

## 次回候補(フェーズ続き500時点)

(1) 実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)、(2) 他venture・
アイデア領域の前進。本文書が対象とする6アダプタ(5+conversation_state_store)はいずれも
lost update観点での確認が完了し、残課題なし。

実LLM/Stripe/GCP/Firestore API接続・支払い・アカウント作成・外部公開・送信は本フェーズでも
一切行っていない。承認が必要な新規アクションなし。
