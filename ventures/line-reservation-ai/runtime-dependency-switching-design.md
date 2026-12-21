# 実Firestore承認後のランタイム依存切り替え設計(フェーズ続き325)

forklift-pashaフェーズ158(runtime-dependency-switching-design.md)の次回候補
「残る横展開先line-reservation-aiへの同パターン適用」を受け、本venture
(line-reservation-ai)に横展開する。コード変更・外部アカウント作成のいずれも
行わない(ドキュメントのみの設計フェーズ)。

## 1. 現状の棚卸し

本ventureには`get_.*_runtime_dependencies()`系の関数が3つ存在し、いずれも
現状は呼び出しごとに新しいInMemory実装を組み立てて返す(他venture共通の
「空dictが未接続を表す」パターンは本ventureには存在しない)。

- `checkout_session.get_checkout_runtime_dependencies()`: `store`
  (`InMemoryStoreProfileStore()`)・`verify_id_token`
  (`_verify_id_token_not_implemented`、LIFFアプリ実登録待ちの意図的な
  `NotImplementedError`送出スタブ)・`line_return_link`
  (`build_line_return_link(DEFAULT_LINE_BASIC_ID)`、LINE公式アカウント
  Basic ID確定待ちのプレースホルダ値)を返す。
- `conversation_event_processor_assembly.get_process_conversation_event_
  runtime_dependencies()`: `store`(`InMemoryStoreSettingsStore()`)・
  `push_client`(`InMemoryLinePushClient()`)・`llm_call`
  (`_llm_call_not_implemented`、LLM APIキー発行・課金承認待ちの意図的な
  `NotImplementedError`送出スタブ)を返す。
- `stripe_webhook_entry_point.get_stripe_webhook_runtime_dependencies()`:
  `dunning_store`・`subscription_store`・`cancellation_store`・
  `store_profile_store`・`event_id_store`(いずれも`InMemory*`実装)を返す。
  `push_client`・`portal_link_provider`は意図的に返り値へ含めず(常に`None`)、
  各ハンドラ側の「`None`の場合は処理をスキップして200を返す」既存の安全側
  フォールバックに委ねている。

他3venture(kura-pasha・aircon-pasha・course-set-pasha)・forklift-pashaで
確立した「`_firestore_enabled()`が真の場合にFirestore版実装一式へ差し替える」
方式がそのまま適用できる構造である。

## 2. 切り替え条件(命名規則の横展開)

既出4ventureと同じ命名規則(`<venture-prefix>_FIRESTORE_ENABLED`)に揃え、
本ventureでは`LINE_RESERVATION_AI_FIRESTORE_ENABLED`(値`"1"`で有効)とする。
未設定時は常にInMemory実装にフォールバックする安全側設計とし、承認前の
誤接続を防ぐ(`GOOGLE_CLOUD_PROJECT`はCloud Functions実行環境で常に自動
設定されるため接続準備完了の判定には使えない、という既出4venture共通の
判断理由をそのまま踏襲)。

```python
import os

def _firestore_enabled() -> bool:
    return os.environ.get("LINE_RESERVATION_AI_FIRESTORE_ENABLED") == "1"
```

`verify_id_token`(LIFFアプリ実登録待ち)・`llm_call`(LLM API接続待ち)・
`line_return_link`(LINE公式アカウントBasic ID確定待ち)・`push_client`/
`portal_link_provider`(実LINE Messaging API・Stripe Billing Portal接続待ち)
はいずれも別軸の承認待ち項目(それぞれpending-approval.md参照)のため、
本フラグは`InMemoryStoreProfileStore`・`InMemoryStoreSettingsStore`・
`InMemoryLinePushClient`(※`push_client`自体は3節参照)・stripe_webhook側の
5ストアといったFirestoreストアの切り替えのみを対象とし、これら他の依存の
接続先切り替えは本設計の対象外のまま残す(forklift-pashaの整理と同じ)。

## 3. 各エントリポイントへの適用案

### 3.1. `get_checkout_runtime_dependencies()`

`store`(`InMemoryStoreProfileStore`)のみをFirestore実装に差し替える。
`verify_id_token`・`line_return_link`はいずれもLIFF・LINE公式アカウント
接続待ちのため対象外。

### 3.2. `get_process_conversation_event_runtime_dependencies()`

`store`(`InMemoryStoreSettingsStore`)をFirestore実装に差し替える。
`push_client`(`InMemoryLinePushClient`)は実LINE Messaging API接続自体が
別軸の承認待ちのため、本フラグでの切り替え対象には含めない(フラグが
真でも実LINE接続が別途完了するまではInMemoryのまま、course-set-pasha等の
`push_client`相当の扱いと同じ整理)。`llm_call`も同様に対象外。

### 3.3. `get_stripe_webhook_runtime_dependencies()`

`dunning_store`・`subscription_store`・`cancellation_store`・
`store_profile_store`・`event_id_store`の5ストアをいずれもFirestore実装に
差し替える(他venture側の`store`単体の切り替えと異なり、本ventureはStripe
Webhook側の状態を5つのストアに分割している点が構造上の違いだが、切り替え
方式自体は同型で足りる)。`push_client`・`portal_link_provider`は元々
`None`のまま返す設計のため、本フラグの対象外(接続後も別途LINE/Stripe
Billing Portal接続の承認を待つ)。

## 4. 未検証・残課題

- (2026-12-20 18:57 UTC追記・フェーズ続き481で是正)上記の「本venture用
  Firestoreアダプタ設計文書が本ventureにはまだ無い」という前提は陳腐化して
  いた。実際には5ストア全て(`store_profile_store`・`event_id_store`・
  `dunning_store`・`subscription_store`・`cancellation_store`)について
  個別のFirestoreアダプタ設計文書(各`*-firestore-adapter-design.md`)・
  実装(`prototype/firestore_store_*.py`等)が既に存在し、`get_stripe_webhook_
  runtime_dependencies()`(`prototype/stripe_webhook_entry_point.py`440行目〜)
  への結線もフェーズ続き220・453・458・469・472の積み重ねで完了済みである
  (`LINE_RESERVATION_AI_FIRESTORE_ENABLED`環境変数で切り替え)。`_firestore_
  enabled()`自体も実コード化済み。承認後に未着手のまま残るのは、実
  `google-cloud-firestore`ライブラリ経由で実GCPプロジェクト・実Firestore
  インスタンスへ接続すること自体(オーナーによる実アカウント作成承認待ち)
  のみであり、アダプタ側の設計・実装・結線はいずれも先行して完了済みという
  整理になる。
- 本フェーズで`<venture-prefix>_FIRESTORE_ENABLED`命名規則の横展開は
  5venture(kura-pasha・aircon-pasha・course-set-pasha・forklift-pasha・
  line-reservation-ai)すべてに完了した。次回候補は、承認後の結合実装
  フェーズでの実コード化、またはFirestoreアダプタ設計自体の各venture
  横展開の要否検討。
- `checkout_session`・`conversation_event_processor_assembly`・
  `stripe_webhook_entry_point`は別プロセス(別Cloud Function)として
  起動されるため、`store_profile_store`等の同一コレクションを指す複数の
  Firestoreクライアント初期化が重複しないか(接続コスト・コネクション
  プーリングの観点)は実装時の確認事項として残る(新規の論点、他venture
  では未検討)。
- フラグが`"1"`のまま実クライアント構築が例外を投げるケースのハンドリングは
  未設計(他4venture共通の理由により本フェーズでは対応しない)。

## 5. 実クライアント構築失敗時の例外処理方針(フェーズ続き347)

kura-pashaフェーズ263(runtime-dependency-switching-design.md 6節)の次回候補(3)
「ログ+re-raise、InMemory自動フォールバック禁止方針の他4venture側への横展開」を受け、
aircon-pasha(フェーズ343)・course-set-pasha(フェーズ333)・forklift-pasha(フェーズ191)
に続き、残っていた本venture(line-reservation-ai)に最後に適用する。4節の残課題のうち、
`_firestore_enabled()`が真であるにもかかわらず各`get_.*_runtime_dependencies()`内の
実クライアント構築(`firestore_sdk.Client()`・各Firestoreアダプタの初期化)が例外を
投げるケースのハンドリング方針を設計する。これで5venture全てへの横展開が完了する。

### 5.1. 方針: 例外は握り潰さずそのまま伝播させる(InMemoryへの自動フォールバック禁止)

理由は他4venture(kura-pashaフェーズ263・aircon-pashaフェーズ343等)と同一であり、
本venture固有の事情を補足すると以下の2点となる。

- フラグ`"1"`はオーナー承認後の結合実装フェーズで意図的に設定される値であり、この状態
  での構築失敗は「実Firestoreへの接続が必要な場面で接続できていない」という設定・権限
  上の不具合を意味する。InMemoryへ自動フォールバックすると、`conversation_event_
  processor_assembly`側の予約枠状態(`store`)が永続化されないまま「成功した」ように
  見え、二重予約防止(double-booking-prevention.md)の前提が崩れるリスクがある。
  `stripe_webhook_entry_point`側も同様に、dunning_store・subscription_store等5ストアが
  InMemoryへ自動フォールバックするとstripe-event-idempotency-design.md前提(冪等性
  チェックがInMemory上のみで行われ再起動ごとにリセットされる)との不整合を招く。
- 本venture(line-reservation-ai)が5venture中で最後の横展開対象であり、本フェーズを
  もって`<venture-prefix>_FIRESTORE_ENABLED`命名規則・ログ+re-raise方針のいずれも
  全venture共通の一貫した設計になる。

### 5.2. 実装方針(擬似コード)

3.1節の`get_checkout_runtime_dependencies()`を例に、Firestore関連キー(`store`)の
構築のみをtry/exceptで囲み、ログを出した上で例外を再raiseする(`verify_id_token`・
`line_return_link`は元々Firestore非依存のため対象外)。

```python
import logging

logger = logging.getLogger(__name__)

def get_checkout_runtime_dependencies() -> dict:
    if not _firestore_enabled():
        return {
            "store": InMemoryStoreProfileStore(),
            "verify_id_token": _verify_id_token_not_implemented,
            "line_return_link": build_line_return_link(DEFAULT_LINE_BASIC_ID),
        }
    try:
        from google.cloud import firestore as firestore_sdk
        client = firestore_sdk.Client()
        store = FirestoreStoreProfileStore(client)
    except Exception:
        logger.exception(
            "LINE_RESERVATION_AI_FIRESTORE_ENABLED=1 but Firestore client "
            "construction failed; re-raising instead of falling back "
            "to InMemory to avoid silently losing persistence."
        )
        raise
    return {
        "store": store,
        "verify_id_token": _verify_id_token_not_implemented,
        "line_return_link": build_line_return_link(DEFAULT_LINE_BASIC_ID),
    }
```

`get_process_conversation_event_runtime_dependencies()`(`store`のみ対象、`push_client`・
`llm_call`は対象外)・`get_stripe_webhook_runtime_dependencies()`(5ストア全てが対象、
`push_client`・`portal_link_provider`は元々`None`のため対象外)も同様に、Firestore
関連キーの構築のみをtry/exceptで囲み例外を再raiseする。

### 5.3. 例外伝播後の挙動(呼び出し元別)

- `checkout_session`(Stripe Checkout開始用HTTPエントリポイント、checkout-initiation-
  flow-design.md): 例外伝播によりCloud Functions実行環境が5xxを返す。利用者(LIFF
  アプリ側)は決済開始操作の失敗として再試行する想定で、新たな設計変更は不要。
- `conversation_event_processor_assembly`(LINE Messaging API Webhook受信、HTTP
  トリガー): webhook-async-processing-design.mdの非同期処理方針上、5xx応答はLINE
  Platform側の再送に委ねられる前提と整合する(他venture側webhookと同型)。
- `stripe_webhook_entry_point`(Stripe Webhook、HTTPトリガー): stripe-webhook-http-
  entry-point-design.mdは5xx応答時にStripe側の再送(リトライ)に委ねる前提を既に
  持っており、本方針と整合する。

### 5.4. 未検証・残課題

- 本フェーズはログ・re-raiseという方針の決定のみで、`.py`ファイルへの実装反映は
  実`google-cloud-firestore`ライブラリ導入とセットで行う結合実装フェーズに持ち越す。
- 本venture固有のcloud-monitoring-alert-policy-design.md相当の文書は未作成であり
  (aircon-pasha・course-set-pashaには存在、kura-pashaフェーズ264で確認済み)、本例外の
  ログをアラート対象に含めるかどうかは当該文書の新規作成とセットで検討する次回候補と
  する。
- これで5venture(kura-pasha・aircon-pasha・course-set-pasha・forklift-pasha・
  line-reservation-ai)全てへの「ログ+re-raise、InMemory自動フォールバック禁止」方針の
  横展開が完了した。

最終更新: 2026-10-25 22:00 UTC(フェーズ続き347: kura-pashaフェーズ263の横展開として、
本venture固有の3エントリポイント〈checkout_session・conversation_event_processor_
assembly・stripe_webhook_entry_point〉向けに5節を新規設計。これで5venture全てへの
横展開が完了。コード変更なし、回帰確認は本venture側README.md参照)

## 6. Firestoreクライアントのプロセス内使い回し(フェーズ続き482、4節の残課題(3)に対応)

4節が残していた「`checkout_session`・`conversation_event_processor_assembly`・
`stripe_webhook_entry_point`は別プロセス(別Cloud Function)として起動されるため、
`store_profile_store`等の同一コレクションを指す複数のFirestoreクライアント初期化が
重複しないか(接続コスト・コネクションプーリングの観点)は実装時の確認事項として残る」
について、コードを確認した上で設計する。

### 6.1. 現状確認

`get_checkout_runtime_dependencies()`(checkout_session.py 399行目)・
`get_process_conversation_event_runtime_dependencies()`
(conversation_event_processor_assembly.py 269行目)・
`get_stripe_webhook_runtime_dependencies()`(stripe_webhook_entry_point.py 519行目)の
いずれも、`firestore_sdk.Client()`を関数内のローカル変数として毎回新規に構築しており、
モジュールスコープでのキャッシュは存在しない。これら3関数はいずれも各HTTPエントリ
ポイント(`main(request)`)から**リクエストのたびに**呼び出される(checkout_session.py
436行目等)。

4節で残課題として挙げられていた懸念は「別プロセス間でのクライアント重複」だったが、
コード確認の結果、別プロセス間(=別Cloud Function)であれば個別にクライアントを持つのは
本来必要な構成であり問題ではない。実際に未検討だったのはむしろ**同一プロセス内**の
問題で、Cloud Functionsのウォームスタート(同一コンテナ・同一プロセスが後続リクエストを
再利用する動作)時にも、`main(request)`が呼ばれるたびに`get_*_runtime_dependencies()`→
`firestore_sdk.Client()`が毎回再構築される。これはGoogle Cloud公式のCloud Functionsの
ベストプラクティス(「グローバルスコープで一度だけ初期化し、後続呼び出しで再利用する」、
特にgRPCベースのFirestoreクライアントは内部に接続・チャネルプールを保持するため使い回しの
恩恵が大きい)に反しており、実Firestore接続後にウォームスタート時の無駄な接続確立コスト・
レイテンシ増加を招く設計上のギャップであると確認した。

### 6.2. 対応方針の候補

- (a) 各エントリポイントのモジュールスコープに`_firestore_client`用の遅延初期化キャッシュ
  (例: `_cached_firestore_client = None`な型のモジュール変数、または`functools.lru_cache`)
  を導入し、`get_*_runtime_dependencies()`内では既存キャッシュがあればそれを再利用する。
- (b) 各ストアオブジェクト自体(`FirestoreStoreProfileStore`等)をキャッシュする(クライアント
  だけでなくアダプタインスタンスごと使い回す)。
- (c) 何もしない(実装を見送る)。ウォームスタートの再利用率・実際のコスト影響は実
  Firestore接続後でなければ実測できないため、オーナー承認後の結合実装フェーズまで
  見送る。

本フェーズは(c)を採用する。理由は、(a)(b)いずれも5.1節で確立した「クライアント構築失敗時は
InMemoryへ自動フォールバックせず例外を再raiseする」方針とキャッシュの組み合わせ方
(キャッシュに失敗状態を保持してしまうと次リクエストも無条件に失敗し続ける「ポイズン
キャッシュ」のリスクがあり、キャッシュ成功時のみ保存する・失敗時は未キャッシュのまま
再raiseする、という追加設計が必要)、かつテスト側(test_checkout_session.py
`GetCheckoutRuntimeDependenciesTest`等、`sys.modules`へのfakeモジュール注入で
`firestore_sdk.Client`を差し替える現行方式)がテストケースをまたいだキャッシュの
リセット機構を前提としていないため、同一フェーズ内で安全に実装し切るには設計・
テストの手戻りリスクが相応にある。本venture側にはモジュールスコープの再利用可能
キャッシュ+テスト用リセットフックという前例が無く(他venture含め確認したが同型の
前例なし)、新規にパターンを確立する必要がある。したがって本フェーズはコード変更を
伴わない設計(6.1節の現状確認・6.2節の方針整理)のみにとどめ、実装は次回候補とする。

### 6.3. 次回候補

- (1)(a)案を採用する場合の具体的な擬似コード(モジュール変数+テスト用`_reset_*_cache()`
  関数の追加、3エントリポイント共通のヘルパー化も検討)を設計し、3エントリポイント+
  対応する既存テスト(test_checkout_session.py・test_conversation_event_processor_
  assembly.py・test_stripe_webhook_entry_point.pyの`setUp()`にキャッシュリセットを
  追加)へ実装する。
- (2) 実装後、「ポイズンキャッシュ」回避(構築失敗時はキャッシュに保存しない)の
  回帰テストを追加する。
- (3) オーナー承認後の結合実装フェーズで、実際のウォームスタート再利用率・接続コスト
  削減効果を計測し、必要であればCloud Monitoringアラート(cloud-monitoring-alert-
  policy-design.md、本venture未作成分)への組み込みを検討する。

コード変更なし(設計のみ)。実Firestore接続・支払い・アカウント作成・外部公開・送信は
一切行っていない。

最終更新: 2026-12-20 22:57 UTC(フェーズ続き482: 4節残課題(3)「別プロセス間での
Firestoreクライアント重複」を再検証した結果、実際の未検討論点は同一プロセス内の
ウォームスタート時の再構築であると判明し、6節を新規設計。実装は次回候補へ持ち越し)

## 6.4. (a)案の実コード化(フェーズ続き483、3エントリポイント中checkout_session.pyのみ)

6.3節次回候補(1)「(a)案(モジュール変数+テスト用`_reset_*_cache()`関数)を`checkout_
session.py`・`conversation_event_processor_assembly.py`・`stripe_webhook_entry_point.py`
の3エントリポイントへ実装する」に対応する。本フェーズでは3エントリポイント共通ヘルパー化
は見送り、まず最も単純な構成(Firestoreストア1つのみ)である`checkout_session.py`に限定して
実コード化し、パターンを確立したうえで残り2エントリポイント(`conversation_event_
processor_assembly.py`の1ストア、`stripe_webhook_entry_point.py`の5ストア)への横展開を
次回候補とする(いきなり3箇所+共通ヘルパー化を1フェーズで行うと手戻りリスクが高いため、
段階的に進める)。

### 6.4.1. 実装内容

`checkout_session.py`に以下を追加した。

```python
_cached_firestore_client = None

def _get_or_build_firestore_client(firestore_sdk):
    global _cached_firestore_client
    if _cached_firestore_client is None:
        _cached_firestore_client = firestore_sdk.Client()
    return _cached_firestore_client

def _reset_firestore_client_cache_for_tests():
    global _cached_firestore_client
    _cached_firestore_client = None
```

`get_checkout_runtime_dependencies()`内の`FirestoreStoreProfileStore(firestore_sdk.Client())`
を`FirestoreStoreProfileStore(_get_or_build_firestore_client(firestore_sdk))`に差し替えた。
5.1節の方針(構築失敗時はInMemoryへ自動フォールバックせず例外を再raise)との組み合わせは、
`_cached_firestore_client`への代入を`firestore_sdk.Client()`の呼び出しが成功した場合のみ
行う(例外発生時は代入文自体に到達しないため、代入前の例外伝播により自然にキャッシュへ
保存されない)ことで、6.2節で懸念した「ポイズンキャッシュ」(失敗状態をキャッシュしてしまい
次回以降も無条件に失敗し続ける)を回避した。

### 6.4.2. テスト側の対応

`test_checkout_session.py`の`GetCheckoutRuntimeDependenciesTest.tearDown()`に
`_reset_firestore_client_cache_for_tests()`を追加し、テストケースをまたいだキャッシュの
持ち越しを防いだ。また、新規に以下2件を追加した。

- `test_reuses_cached_firestore_client_across_calls`: 同一フラグ有効化状態で2回連続呼び出した
  際に`firestore_sdk.Client()`の呼び出し回数が1回のみであること(キャッシュが再利用される
  こと)を確認する。
- `test_does_not_cache_failed_client_construction`: 1回目の呼び出しで構築が失敗した後、
  2回目の呼び出しでは(原因が是正されていれば)再度構築が試みられ成功することを確認する
  (ポイズンキャッシュ回避の回帰テスト、6.3節次回候補(2))。

実装中、`mock.patch.dict(sys.modules, {...})`の既知の挙動(`with`ブロックを抜ける際に
`sys.modules`全体を入室前のスナップショットへ復元するため、ブロック内で新たにimportされた
モジュールはブロックを抜けた時点でsys.modulesから消える)に起因して
`test_does_not_cache_failed_client_construction`が一時的に失敗した。原因は、同テストが
`from firestore_store_profile_store import FirestoreStoreProfileStore`を`with`ブロックの
**外側**(ブロックを抜けた後)で実行していたため、ブロック内で`get_checkout_runtime_
dependencies()`がimportした`firestore_store_profile_store`モジュールとは別の(ブロックを
抜けた後に再importされた)モジュールオブジェクトになり、`isinstance`が偽になっていたこと
だった。既存の`test_returns_firestore_store_when_flag_enabled`が同importを`with`ブロックに
**入る前**に行っている慣例に倣い、修正した(以後、本venture・他venture側で同様のモック
パターンを書く際の注意点として記録)。

### 6.4.3. 確認結果

`python3 -I -m unittest discover -s prototype -p "test_*.py"`1186件(既存1184件+新規2件)・
`python3 -I schema/validate_test_cases.py`28件をいずれも再実行しパス(回帰なし)を確認した。
実GCP/Firestore/LINE/Stripe接続・支払い・アカウント作成・外部公開・送信は一切行っていない。

### 6.4.4. 次回候補(フェーズ続き483時点、6.5節で更新)

- (1) `conversation_event_processor_assembly.py`(`store`1つ、`InMemoryStoreSettingsStore`)
  への同パターンの横展開。
- (2) `stripe_webhook_entry_point.py`(5ストア)への横展開。5ストアそれぞれにキャッシュ変数を
  持たせるか、1つの`dict`にまとめるかの設計判断が必要(新規論点)。
- (3) 3エントリポイントへの適用が出揃った時点で、3エントリポイント共通のヘルパー化
  (6.3節で検討した案)の要否を再検討する。
- (4) オーナー承認後の結合実装フェーズで、実際のウォームスタート再利用率・接続コスト
  削減効果を計測する(6.3節(3)から持ち越し)。

最終更新: 2026-12-21 02:57 UTC(フェーズ続き483: 6.3節次回候補(1)のうち`checkout_session.py`
分のみを実コード化。モジュールスコープキャッシュ+テスト用リセットフック+ポイズン
キャッシュ回避の回帰テスト2件を追加。実装中に発見した`mock.patch.dict(sys.modules)`の
挙動起因のテスト不具合も是正。既存テスト1186件・schema検証28件いずれもパス、回帰なし。

### 6.5. フェーズ続き484・485: 残り2エントリポイントへの横展開完了

- (完了 2026-12-21 06:57 UTC、フェーズ続き484〈git上は07:03 UTC〉): 6.4.4節次回候補(1)の
  `conversation_event_processor_assembly.py`分を実コード化した(`checkout_session.py`と
  同型のモジュールスコープキャッシュ+テスト用リセットフック、新規テスト2件、既存テスト
  1186件+新規2件=1188件・schema検証28件パス、回帰なし)。本節は、このフェーズ完了時に
  6.4.4節へ反映されていなかった(ドキュメント更新漏れ)ため、本フェーズ(続き485)で
  まとめて追記・是正するもの。
- (完了 2026-12-21 10:57 UTC、フェーズ続き485): 6.4.4節次回候補(2)の
  `stripe_webhook_entry_point.py`分を実コード化した。実装前に`get_stripe_webhook_runtime_
  dependencies()`のコードを確認したところ、次回候補(2)が前提としていた「5ストアそれぞれに
  キャッシュ変数を持たせるか」という論点は実際には生じないことが判明した。本モジュールは
  元々5ストア全てが`firestore_client = firestore_sdk.Client()`という単一の呼び出し結果を
  共有する構成であり(各ストアのコンストラクタに同一の`firestore_client`を渡している)、
  `checkout_session.py`・`conversation_event_processor_assembly.py`と全く同じ「キャッシュ
  変数1つ」のパターンがそのまま適用できた。次回候補(2)の「5ストアそれぞれに」という記載は
  実装前の時点での誤った前提(本節で是正)。
  実コード化の内容: `_cached_firestore_client`/`_get_or_build_firestore_client()`/
  `_reset_firestore_client_cache_for_tests()`を追加し、`get_stripe_webhook_runtime_
  dependencies()`内の`firestore_sdk.Client()`呼び出しを`_get_or_build_firestore_client(
  firestore_sdk)`に差し替えた。新規テスト2件(`test_reuses_cached_firestore_client_across_
  calls`・`test_does_not_cache_failed_client_construction`、他2モジュールの同名テストと
  同型)を追加し、既存の`GetStripeWebhookRuntimeDependenciesFirestoreSwitchTest.tearDown()`
  に`_reset_firestore_client_cache_for_tests()`呼び出しを追加した(他テストのfake_clientを
  引き継がないため)。`dunning_store`・`subscription_store`・`cancellation_store`の3アダプタ
  は`_client`自体を保持せず`firestore_client.collection("stores")`の戻り値(`_stores`)のみ
  保持するため、キャッシュ共有の確認は`_stores`の同一性で行った(`_client`を直接比較できる
  のは`store_profile_store`のみ)。
  `python3 -I -m unittest discover -s prototype -p "test_*.py"`1190件(既存1188件+新規2件)・
  `python3 -I schema/validate_test_cases.py`28件をいずれも再実行しパス(回帰なし)を確認した。
  実GCP/Firestore/LINE/Stripe接続・支払い・アカウント作成・外部公開・送信は一切行っていない。

### 6.5.1. 次回候補

- (1) 3エントリポイント(`checkout_session.py`・`conversation_event_processor_assembly.py`・
  `stripe_webhook_entry_point.py`)全てへの適用が出揃ったため、6.3節で検討した3エントリ
  ポイント共通のヘルパー化(`_cached_firestore_client`等を1つのユーティリティモジュールへ
  切り出す案)の要否を改めて検討する(旧6.4.4節(3)の持ち越し)。3モジュールとも全く同じ
  3関数(ほぼ同一のdocstring・実装)を重複して持つ状態であり、切り出せば保守箇所を1つに
  減らせる一方、各モジュールが外部ヘルパーへ依存を持つことになる設計上のトレードオフ判断が
  必要(新規論点ではなく6.3節時点からの持ち越し論点そのもの)。
- (2) オーナー承認後の結合実装フェーズで、実際のウォームスタート再利用率・接続コスト削減
  効果を計測する(旧6.4.4節(4)の持ち越し)。

最終更新: 2026-12-21 10:57 UTC(フェーズ続き485: 上記6.5節参照。既存テスト1190件・schema
検証28件いずれもパス、回帰なし)。

## 6.6. 3エントリポイント共通ヘルパー化の要否判断(フェーズ続き486、6.5.1節次回候補(1)に対応)

6.5.1節次回候補(1)「`checkout_session.py`・`conversation_event_processor_assembly.py`・
`stripe_webhook_entry_point.py`の3モジュールが持つ全く同じ3関数
(`_cached_firestore_client`/`_get_or_build_firestore_client()`/
`_reset_firestore_client_cache_for_tests()`)を1つの共有ユーティリティモジュールへ
切り出すべきか」を検討した。

### 6.6.1. 検討

切り出した場合の利点は保守箇所の一本化(3箇所→1箇所)のみである一方、以下2点の
コストが実装前の確認で判明した。

- (a) デプロイ構成への影響: 3エントリポイントはそれぞれ独立したCloud Functionとして
  個別にデプロイされる(6.1節で確認済みの前提)。共有ユーティリティモジュールを新設すると、
  3つの独立したデプロイパッケージすべてに同じ新規ファイルを同梱する必要が生じ、現状では
  互いに無関係な3つのデプロイ単位の間に「同じファイルを3箇所にコピーまたは共通パッケージ化
  して配布する」という新しい結合が生まれる。これは関数1つを直すのに3デプロイパッケージの
  更新が必要になる、という今は存在しない追加の運用コストであり、3関数(ほぼ同一の
  docstring込みで約15行)という切り出し対象の小ささに見合わない。
- (b) テスト分離への影響(新規論点): 本venture全体のテストは
  `python3 -I -m unittest discover -s prototype -p "test_*.py"`で**単一プロセス内**に
  3エントリポイントぶんのテストファイルをまとめて収集・実行している。現状は3モジュールが
  それぞれ独立したモジュールスコープ変数`_cached_firestore_client`を持つため、
  あるテストファイル(例: test_checkout_session.py)が
  `_reset_firestore_client_cache_for_tests()`を呼んでも他モジュール
  (conversation_event_processor_assembly・stripe_webhook_entry_point)の
  キャッシュには一切影響しない。仮に3モジュール共通の1つのグローバル変数へ単純に
  切り出すと、3モジュールのテストが同一プロセス内で実行される現状の構成下では、
  あるモジュール向けにキャッシュ済みのfakeクライアントが別モジュールの
  `test_reuses_cached_firestore_client_across_calls`
  (「1回目の呼び出しで初めて構築される」ことを前提とする)に誤って再利用され、
  テストの前提が崩れる。これを避けるには呼び出し元ごとにキー分けした`dict`型
  キャッシュ(例: 呼び出し元モジュール名をキーにする)に設計を変える必要があり、
  6.2節で見送った「設計・テストの手戻りリスク」が実質的に再発する。

### 6.6.2. 結論

本フェーズは切り出しを見送る(現状の3モジュール個別実装を維持する)。3関数という
小さく安定した(かつ6.4〜6.5節で確立済みの)重複を1箇所にまとめる保守上の利益よりも、
(a)独立デプロイ単位間に新たな結合を生むこと、(b)単一プロセス内テスト実行における
キャッシュ分離の再設計が必要になることの2点のコストの方が大きいと判断した。
もし将来的に切り出しを再検討する場合は、グローバル変数1つではなく、各モジュールの
import時に独立したキャッシュオブジェクトを1つずつ生成して返すファクトリ関数
(例: `make_firestore_client_cache()`が呼び出しのたびに新しい独立したクロージャ/
インスタンスを返す)の形にすれば(a)(b)双方を回避できる見込みだが、現時点では
3関数の重複を解消する緊急性が低いため、実装は行わない。

コード変更なし(検討・ドキュメント化のみ)。`python3 -I -m unittest discover -s
prototype -p "test_*.py"`1190件・`python3 -I schema/validate_test_cases.py`28件を
いずれも再実行しパス(回帰なし)を確認した。実GCP/Firestore/LINE/Stripe接続・
支払い・アカウント作成・外部公開・送信は一切行っていない。

### 6.6.3. 次回候補

- (1) 6.5.1節(2)「オーナー承認後の結合実装フェーズでの実際のウォームスタート再利用率・
  接続コスト削減効果の計測」は引き続きオーナー承認待ちで持ち越し。
- (2) 実GCP/Firestoreプロジェクト自体の作成(オーナー承認待ち、持ち越し継続)。
- (3) 本venture固有の非承認依存候補が手薄になりつつあるため、次回以降のローテーションでは
  他venture・アイデア領域の前進を優先する。

最終更新: 2026-12-21 14:57 UTC(フェーズ続き486: 6.5.1節次回候補(1)の3エントリポイント
共通ヘルパー化の要否を検討し、独立デプロイ単位間の結合発生・単一プロセス内テスト分離の
再設計必要という2点のコストを理由に見送り、現状の3モジュール個別実装を維持する判断を
記録。コード変更なし、既存テスト1190件・schema検証28件いずれもパス、回帰なし)。
