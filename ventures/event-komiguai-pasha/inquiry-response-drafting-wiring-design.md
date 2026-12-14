# 問い合わせ返信下書き生成フローの配線設計(フェーズ189)

## 1. 発見した問題

`cloud_function_submit_inquiry.py`(フェーズ188)のdocstring 17〜26行目に明記されている
とおり、`inquiry-handling-design.md`(フェーズ15・3-1節フェーズ83)が定めた問い合わせ
3類型(メール未着/再送希望・TTL失効後再送・品質不満返金)への返信下書き・オーナー向け
要約を組み立てる判定ロジックは、`prototype/inquiry_intake.py`(フェーズ85)の
`build_inquiry_response()`としてすでに実装・単体テスト済み(`test_inquiry_intake.py`)
だが、どのHTTPエントリポイントからも呼び出されていない。

実際に確認した呼び出し関係:

- `inquiry_form_http_entry.receive_inquiry_form_submission()`(フォーム送信の受付処理)は
  `inquiry_form_intake.py`に委譲し、`inquiry_form_intake.py`は`inquiry_intake`から
  `INQUIRY_CATEGORIES`(区分の定数)のみをimportしている。`build_inquiry_response()`
  自体は呼んでいない。
- `inquiry_intake.py`を実際に呼ぶのは`test_inquiry_intake.py`のみであり、本番コード側の
  呼び出し元が存在しない「孤立モジュール」状態になっている。

つまり、問い合わせフォームが受け付けた内容はFirestore `inquiry/{inquiry_id}`に
書き込まれるだけで、顧客向け返信文(類型1・2の固定文言)やオーナー向け要約(類型3・
「その他」)はどこにも生成・保存されておらず、オーナーが対応する際は`inquiry`ドキュメントの
`category`・`detail`を読んで毎回手動で判断する必要がある状態である。これは
`cloud_function_submit_inquiry.py`が次回候補(2)として残していた「類型1〜2の返信下書き
生成フロー自体の設計・実コード化」そのものであり、本フェーズで設計する。

## 2. 設計方針

### 2.1 配線のタイミング: 受付時点(`submit_inquiry`内)で同期的に下書きを生成する

問い合わせ受付とは別のバッチ処理・スケジュール実行を新設するのではなく、
`receive_inquiry_form_submission()`が`inquiry`ドキュメントを組み立てる際に、同じ処理の
中で`build_inquiry_response()`を呼び、その結果(`response_type`・`customer_reply`・
`owner_summary`・`requires_owner_action`)を同じドキュメントのフィールドとして埋め込む。

この方式を選ぶ理由:

- tech-stack.md(フェーズ7)の「低頻度利用に継続的な会話チャネル・常時稼働コンポーネントを
  増やさない」という本venture一貫の方針に、新規の常時稼働バッチより合致する。
- `InquiryCollectionProtocol`(`inquiry_collection_store.py`)は現状`add(inquiry_id,
  document)`のみを定義しており`update`を持たない。受付時点で1回の`add()`に下書きまで
  含めてしまえば、プロトコルを拡張せずに済み、既存の`FirestoreInquiryCollection`実装
  (フェーズ153設計)にも変更が不要になる。
- 2節(`inquiry-handling-design.md`)が定めた「受付時点でのAIによる自動一次回答は行わない」
  という方針とは矛盾しない。ここで生成するのは顧客への**自動送信**ではなく、
  `requires_owner_action: "send_after_confirmation"` / `"owner_judgment_required"` /
  `"manual_review_required"`が示すとおり、オーナーが確認した後に初めて送信される**下書き**
  である(`inquiry_intake.py`自身のdocstringが既にこの区別を明記している)。

### 2.2 `draft_exists`・`result_page_url`の取得方法

`build_inquiry_response()`は類型1・2(`_RESEND_CATEGORIES`)の判定に`draft_exists`
(`one_time_draft/{draft_id}`がTTL失効前で存在するか)と、類型1のときのみ
`result_page_url`を要求する。これらは`receive_inquiry_form_submission()`に新規の
依存として`draft_store`(`stripe_webhook.OneTimeDraftStoreProtocol`、
`firestore_one_time_draft_adapter.FirestoreOneTimeDraftStore` /
`InMemoryOneTimeDraftStore`と同じ契約)を注入して取得する。

```
draft = draft_store.get(draft_id)  # None または OneTimeDraft
draft_exists = draft is not None
result_page_url = f"{RESULT_PAGE_BASE_URL}/result/{draft_id}" if draft_exists else None
```

`RESULT_PAGE_BASE_URL`は`result-page-ttl-access-design.md`が定めるURL構成
(`/result/{draft_id}`)に準拠する既存の定数を再利用する想定とし、新規の値は増やさない。

類型3(返金希望)・「その他」は`draft_exists`を使わないため、`draft_store`の呼び出し自体を
分岐の外側で一度だけ行い、`_RESEND_CATEGORIES`以外では結果を無視する(`inquiry_intake.py`の
既存の分岐構造を変更しない)。

### 2.3 `generation_result_text`は本フェーズの対象外とする

類型3(品質不満返金)で「問い合わせ内容と当該draft_idの生成結果を並記する」
(3-1節3)ためには、`one_time_draft`の生成結果本体(`generation_result_text`相当の
フィールド)を追加で読み出す必要がある。これは`OneTimeDraft`が現在保持するフィールドの
確認(`stripe_webhook.py`の定義)を要する別論点のため、本フェーズでは`None`のまま
(「オーナーが別途確認してください」という既存のフォールバック文言のまま)とし、
次回候補として残す。

### 2.4 既存の重複検知・冪等性ロジックへの影響

`receive_inquiry_form_submission()`は既に冪等性キー(`idempotency_store`)による重複検知を
持ち、重複時は`document`が`None`になり`collection.add()`を呼ばない(フェーズ109設計の
既存方針)。下書き生成を`add()`呼び出し**前**の`document`組み立て段階に挿入するだけなので、
この重複検知の既存フローには影響しない(重複時は下書き生成自体も実行されず、
`draft_store.get()`の呼び出しも発生しない)。

## 3. 想定する実コード変更(次回以降の着手候補)

1. `inquiry_form_http_entry.receive_inquiry_form_submission()`(または委譲先の
   `inquiry_form_intake.handle_inquiry_form_submission()`)に`draft_store`引数を追加。
2. `document`組み立て時に`inquiry_intake.build_inquiry_response()`の戻り値4フィールドを
   マージする。
3. `cloud_function_submit_inquiry.get_submit_inquiry_runtime_dependencies()`に
   `draft_store`を追加(既定: `InMemoryOneTimeDraftStore()`。`EVENT_KOMIGUAI_PASHA_
   FIRESTORE_ENABLED`有効時は`FirestoreOneTimeDraftStore`、他3関数と同じフラグ・
   フォールバック方針を踏襲)。
4. 新規テスト: 類型1(`draft_exists=True`時の`customer_reply`埋め込み)・類型2
   (`draft_exists=False`)・類型3・「その他」の4パターンを`test_inquiry_form_intake.py`
   (または新規テストファイル)に追加。

## 4. 既知の限界(実装後も残る制約)

- `InMemoryOneTimeDraftStore`はCloud Functions呼び出しごとに新規生成されるため、実際の
  サーバーレス環境では`submit_inquiry`から見える`draft_store`は常に空であり、
  `EVENT_KOMIGUAI_PASHA_FIRESTORE_ENABLED`が有効化される(実GCPプロジェクト作成後、
  オーナー承認待ち)まで`draft_exists`は常に`False`に評価される既知の制約が残る
  (`idempotency_store`が既に抱えている同種の限界と同じ扱い)。
- 実際のメール送信・Stripe返金APIの実行は本設計の対象外のまま、pending-approval.mdの
  既存方針どおりオーナー承認後の課題として残る。

## 5. 次回候補

1. ~~本設計(2節・3節)を実コード化する。~~ → フェーズ190で実コード化済み(6節参照)。
2. `generation_result_text`取得のための`OneTimeDraft`フィールド確認(2.3節)。
3. 他6venture中まだ同種の「判定ロジックは実装済みだが配線先が存在しない」孤立モジュールが
   残っていないかの横断確認。
4. 他venture・アイデア領域の前進。

最終更新: 2026-12-13 07:57 UTC(フェーズ189: 新規作成。設計のみ、コード変更なし。
既存テスト232件・schema検証22件を再実行し、いずれもパス(回帰なし)を確認した)。

## 6. フェーズ190: 実コード化の記録

3節の想定どおり`inquiry_form_intake.handle_inquiry_form_submission()`・
`inquiry_form_http_entry.receive_inquiry_form_submission()`・
`cloud_function_submit_inquiry.get_submit_inquiry_runtime_dependencies()`の3箇所に
`draft_store`(・`base_url`)を実装した。設計からの差分は2点:

- `draft_store`は3節が必須引数を想定していたが、`idempotency_store`・`now`と同じ
  「省略可・既定`None`で旧動作」のDI方式に揃えた(既存呼び出し元・既存テストへの
  後方互換を優先)。
- `result_page_url`組み立て用の`RESULT_PAGE_BASE_URL`(2.2節)という専用定数は
  実際には存在せず、`checkout_session_creation.py`と同じ呼び出し側DIパラメータ
  (`base_url`)方式だったため、そちらに合わせた。

新規テスト8件、既存232件+新規8件=240件・schema検証22件いずれもパス(回帰なし、
詳細はREADME.mdフェーズ190ログ参照)。

最終更新: 2026-12-13 14:57 UTC(フェーズ190: 6節を追記。2節・3節を実コード化。
既存テスト232件+新規8件=240件・schema検証22件いずれもパス、回帰なし)。

## 7. フェーズ191: `generation_result_text`用フィールドの確認結果(2.3節の次回候補(1))

2.3節で「次回確認」としていた`OneTimeDraft`の生成結果フィールドを
`prototype/stripe_webhook.py`で確認した。結果:

- 該当フィールドは`OneTimeDraft.generated_output: Optional[dict]`(get-result-page-
  http-entry-point-design.mdフェーズ112で追加)。`status="generated"`時に
  `schema/output.schema.json`準拠のLLM構造化出力dict(`checklist`・`staffing_plan`・
  `notice_board_text`・`near_miss_record_template`・`fee_inquiry_note`の5キー)が
  そのまま保存される。`mark_generation_result()`が書き込み口。
- `build_inquiry_response()`(inquiry_intake.pyフェーズ85)が受け取る
  `generation_result_text`は**文字列**(`Optional[str]`)だが、`generated_output`は
  **dict**であり、型が一致しない。したがって2.3節が想定していた「そのまま読み出す」
  だけでは配線できず、`generated_output`(dict)→`generation_result_text`(str)への
  要約整形関数が別途必要であることが判明した(design差分として新規に発見)。
- 整形時の留意点: `generated_output`は`status="generated"`以外(TTL失効・生成失敗等)は
  `None`のままであり、類型3(品質不満返金)の問い合わせが来た時点で必ず値が入っている
  保証はない(TTL失効後に返金希望が来るケースもあり得る)。したがって整形関数は
  `generated_output is None`時に空文字やエラーではなく`None`を返し、
  `build_inquiry_response()`側の既存フォールバック(「オーナーが別途確認してください」)が
  そのまま機能するようにする必要がある。
- 整形内容の候補: `fee_inquiry_note`は厳守事項7(料金プラン言及不可)の確認用フィールドで
  オーナー向け要約には不要と考えられるため、`checklist`の項目数・`staffing_plan.focus`・
  `notice_board_text`の有無程度の短い要約(詳細本文は結果ページURL〈2.2節で既出〉から
  オーナー自身が確認する前提)に留めるのが妥当と考えられるが、具体的なフォーマットは
  次回以降に持ち越す。

本フェーズはフィールド調査・設計差分の記録のみで、コード変更は行っていない
(既存テスト240件・schema検証22件を再実行し、回帰なしを確認済み)。

次回候補: (1)上記整形関数(`generated_output` dict → `generation_result_text` str)の
設計・実コード化、(2)他6venture中同種の孤立モジュール横断確認(フェーズ189次回候補(2)から
持ち越し)、(3)他venture・アイデア領域の前進。

最終更新: 2026-12-13 22:57 UTC(フェーズ191: 7節を新規追加。`generated_output`
フィールドの型〈dict〉を確認し、2.3節が前提としていた「文字列をそのまま読み出す」設計との
型不一致を発見・記録した。設計調査のみ、コード変更なし。既存テスト240件・schema検証22件を
再実行し、回帰なしを確認した)。

## 8. フェーズ192: 要約整形関数の実コード化(7節次回候補(1))

7節が「次回以降に持ち越す」としていた`generated_output`(dict)→`generation_result_text`
(str)の要約整形関数を実装した。

- `inquiry_intake.summarize_generated_output(generated_output: Optional[dict]) ->
  Optional[str]`を新設した。`None`入力(TTL失効・生成失敗等でstatus != "generated"の
  場合、または類型3の問い合わせ時点でまだ生成結果が無い場合)は`None`を返し、
  `_build_owner_summary`の既存フォールバック文言(「オーナーが別途確認してください」)が
  そのまま機能する(7節の留意点どおり)。
- 要約内容は7節の候補どおり、`checklist`の件数・`staffing_plan.focus`・
  `notice_board_text`の有無の3点に限定した。`fee_inquiry_note`(厳守事項7確認用)は
  オーナー向け要約に不要と判断し含めていない(7節)。`near_miss_record_template`は
  status=generated時は常に固定5項目が入るため要約の情報量に乏しく、今回は含めなかった
  (必要になれば次回以降に追加可能)。
- 欠けているキーがあっても`KeyError`等を送出せず、`checklist`は0件・`focus`は「不明」
  として扱う既定値で埋める設計とした(実LLM出力の安定性は未検証の机上設計段階のため、
  要約生成自体がオーナー向け通知のボトルネックにならないようにする意図)。
- `inquiry_form_intake.handle_inquiry_form_submission()`を、`draft_store.get()`で得た
  `draft.generated_output`を`summarize_generated_output()`に通してから
  `build_inquiry_response()`へ渡すように変更した(3節の想定どおり、2.3節が残していた
  `generation_result_text=None`固定を解消)。`draft_exists=False`のときは
  `summarize_generated_output(None)`により従来どおり`None`が渡る。

新規テスト5件(`summarize_generated_output`単体3件、`handle_inquiry_form_submission`
経由の配線確認2件、うち1件は既存の「未取得」フォールバックが維持されることの確認)を追加し、
既存240件+新規5件=245件(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)・
schema検証22件(`python3 -I schema/validate_test_cases.py`)いずれもパス(回帰なし)を
確認した。他6venture(aircon-pasha/course-set-pasha/forklift-pasha/kura-pasha/
line-reservation-ai/oshien-pasha)の既存テストスイートも実行し、いずれも回帰なしを確認した。
実`google-cloud-firestore`ライブラリの実接続・実GCPプロジェクト作成はオーナー承認待ちのため
行っていない。

次回候補: (1)他6venture中同種の「判定ロジックは実装済みだが配線先が存在しない」孤立
モジュールが残っていないかの横断確認(フェーズ189次回候補(2)から持ち越し)、(2)実LLM API
接続時に`summarize_generated_output`が実際のLLM出力(机上設計のスキーマどおりとは限らない
可能性がある)に対しても例外を出さないかの検証、(3)他venture・アイデア領域の前進。

最終更新: 2026-12-14 02:57 UTC(フェーズ192: 8節を新規追加。`summarize_generated_output`を
実装し`handle_inquiry_form_submission`に配線。新規テスト7件、既存245件・schema検証22件
いずれもパス、他6venture回帰なし)。
