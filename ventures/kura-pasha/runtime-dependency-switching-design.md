# 実Firestore承認後のランタイム依存切り替え設計(フェーズ238)

workshop-store-firestore-adapter-design.md(基盤グループ+7グループ、全8節)・
firestore-provider-adapter-design.md・invite-code-store-firestore-adapter-design.md・
linking-code-store-firestore-adapter-design.mdは、それぞれのProtocolに対応する
`FirestoreXxxStore`/`FirestoreUserProfileProvider`クラスの設計(メソッド単位の
読み書き方針)までは完了しているが、実際にCloud Functionsのエントリポイントが
これらのクラスを「いつ・どう」選択するかは、各ファイルの
`get_xxx_runtime_dependencies()`側にまだ書かれていない(現状はInMemory実装を
常に返すのみ)。本ドキュメントはフェーズ228の次回候補(2)「テストダブル切り替え
方式の設計」を引き継ぎ、承認後すぐに適用できる切り替えロジックの草案を先行して
詰める。コード変更・外部アカウント作成のいずれも行わない。

## 1. 現状の棚卸し

本venture には`get_xxx_runtime_dependencies()`系の関数が2つ存在し、承認前の
現状では挙動が異なる。

- `cloud_function_run_daily_workshop_checks.get_daily_workshop_checks_runtime_
  dependencies()`: `workshop_store`・`user_profile_store`を**常に非None**
  (`InMemoryWorkshopStore()`等)で返す。`daily_scheduler.run_daily_workshop_
  checks()`側がNoneを想定していないため。
- `cloud_function_webhook.get_runtime_dependencies()`: **空dict**(`{}`)を返す。
  `dispatch_webhook_events()`側が各依存引数ごとに「Noneなら当該処理をスキップ」
  という安全側フォールバックを個別に持つため。

この2パターンは矛盾ではなく、呼び出し先がNoneを許容するかどうかに応じた合理的な
分岐である。したがって切り替え方式も、この2パターンそれぞれに「InMemoreyの既定値
を実クライアントに差し替える条件分岐」を追加する形で設計する(呼び出し先の
None許容方針自体は変更しない)。

## 2. 切り替え条件

実GCPプロジェクトの有無を判定する専用の環境変数を用意するのではなく、Firebase
Admin SDK/`google-cloud-firestore`が標準で参照する`GOOGLE_CLOUD_PROJECT`(Cloud
Functions実行環境では常に自動設定される)の存在だけでは「Firestoreへの接続準備が
整っているか」を判定できない(Cloud Functions自体は承認前でもデプロイし得るため、
変数の有無とオーナー承認は独立した軸)。そこで、承認後の初回デプロイ時にオーナー
(または代理の設定者)が明示的に設定する専用フラグ`KURA_PASHA_FIRESTORE_ENABLED`
(値`"1"`で有効)を切り替え条件とする。未設定時は常にInMemory実装にフォールバック
する安全側設計とし、専用フラグが無いままの誤接続(承認前の暴発)を防ぐ。

```python
import os

def _firestore_enabled() -> bool:
    return os.environ.get("KURA_PASHA_FIRESTORE_ENABLED") == "1"
```

## 3. 各エントリポイントへの適用案

### 3.1. `get_daily_workshop_checks_runtime_dependencies()`

```python
def get_daily_workshop_checks_runtime_dependencies() -> dict:
    if _firestore_enabled():
        from google.cloud import firestore as firestore_sdk

        client = firestore_sdk.Client()
        return {
            "workshop_store": FirestoreWorkshopStore(client),
            "user_profile_store": FirestoreUserProfileProvider(client),
            "push_client": LinePushClient(...),  # LINE接続は別軸、本設計の対象外
            "owner_line_user_id": OWNER_LINE_USER_ID_PLACEHOLDER,
        }
    return {
        "workshop_store": InMemoryWorkshopStore(),
        "user_profile_store": InMemoryUserProfileStore(),
        "push_client": InMemoryLinePushClient(),
        "owner_line_user_id": OWNER_LINE_USER_ID_PLACEHOLDER,
    }
```

`FirestoreWorkshopStore`・`FirestoreUserProfileProvider`は設計済みの擬似コード
(workshop-store-firestore-adapter-design.md各節・firestore-provider-adapter-
design.md 2節)をそのまま`.py`化する前提で、本設計では未実装のまま参照のみとする。

### 3.2. `get_runtime_dependencies()`(webhook)

空dict(`{}`)が「未接続」を表す既存の意味づけを維持するため、`_firestore_
enabled()`が偽の場合は現状通り`{}`を返し、真の場合のみFirestore関連キー
(`user_profile_store`・`workshop_store`・`usage_counter_store`・`linking_store`・
`invite_store`)を実クライアントで埋める。LLM API・LINE Messaging API接続は
別軸(それぞれ別の承認待ち項目)のため、本設計はFirestore関連キーのみを対象とし、
他キーは引き続き`{}`(未接続)のままで良い。

```python
def get_runtime_dependencies() -> dict:
    if not _firestore_enabled():
        return {}
    client = firestore_sdk.Client()
    return {
        "user_profile_store": FirestoreUserProfileProvider(client),
        "workshop_store": FirestoreWorkshopStore(client),
        "usage_counter_store": FirestoreUsageCounterProvider(client),
        "linking_store": FirestoreLinkingCodeStore(client),
        "invite_store": FirestoreInviteCodeStore(client),
    }
```

## 4. 未検証・残課題

- `_firestore_enabled()`・各`get_xxx_runtime_dependencies()`の実コード化
  (`.py`ファイルへの反映)自体は、実`google-cloud-firestore`ライブラリの導入・
  実Firestoreプロジェクトへの接続確認とセットで行うのが安全なため、承認後の
  結合実装フェーズに持ち越す(本フェーズはコード変更を行わない)。
- フラグが`"1"`のまま実クライアント構築(`firestore_sdk.Client()`)が例外を
  投げるケース(認証情報未設定等)のハンドリングは未設計。現時点では承認時点で
  認証情報も合わせて設定される前提のため、本フェーズでは例外処理を追加しない
  (発生したら結合実装フェーズで個別に対応する)。

## 5. 横展開確認(フェーズ243)

フェーズ238時点では他venture(aircon-pasha・course-set-pasha・line-reservation-ai・
forklift-pasha)がまだ同種の設計を持たないという前提で、`<venture-prefix>_
FIRESTORE_ENABLED`命名規則への横展開を次回候補として記録していた。本フェーズで
4venture全ての`runtime-dependency-switching-design.md`を確認した結果、いずれも
既に本venture(kura-pasha)と同時期の2026-10-16に同種の設計を完了済みであり、
フラグ名は`AIRCON_PASHA_FIRESTORE_ENABLED`・`COURSE_SET_PASHA_FIRESTORE_ENABLED`・
`FORKLIFT_PASHA_FIRESTORE_ENABLED`・`LINE_RESERVATION_AI_FIRESTORE_ENABLED`と、
いずれも`<venture-prefix(アンダースコア区切り)>_FIRESTORE_ENABLED`形式・
値`"1"`での真偽判定という、本venture(`KURA_PASHA_FIRESTORE_ENABLED`)と完全に
一致する命名規則・実装形式であることを確認した。したがって上記の次回候補は
横展開不要(既に全venture間で命名規則が揃っている)として解消する。

最終更新: 2026-10-17 15:00 UTC (フェーズ243: 他4venture側の同種設計との命名規則
横展開確認。全venture一致を確認し、フェーズ238の次回候補を解消)

## 6. 実クライアント構築失敗時の例外処理方針(フェーズ263)

4節の残課題のうち、`_firestore_enabled()`が真であるにもかかわらず
`firestore_sdk.Client()`(または各Firestoreアダプタの初期化)が例外を投げる
ケース(認証情報未設定・サービスアカウント権限不足・一時的なネットワーク障害等)の
ハンドリング方針を設計する。

### 6.1. 方針: 例外は握り潰さずそのまま伝播させる(InMemoryへの自動フォールバック禁止)

未設定時(フラグが`"1"`でない)は1節のとおりInMemory実装へ安全側フォールバックする
既定だが、フラグが明示的に`"1"`に設定された状態で実クライアント構築が失敗した場合に
InMemory実装へ自動的に切り替えることはしない。理由は以下の2点。

- フラグ`"1"`はオーナー承認後の結合実装フェーズで意図的に設定される値であり、
  この状態での構築失敗は「実Firestoreへの接続が必要な場面で接続できていない」という
  設定・権限上の不具合を意味する。これをInMemoryへ自動フォールバックすると、
  書き込みが実際には永続化されずに処理自体は正常終了したように見える
  (`daily_scheduler.run_daily_workshop_checks()`やwebhookディスパッチが「成功した」
  ログを出してしまう)ため、不具合の発覚が遅れ、顧客データの消失・重複処理
  (webhookイベント冪等性チェックがInMemory上のみで行われ再起動ごとにリセットされる等、
  stripe-event-idempotency-design.md前提との不整合)を招くリスクがある。
- 他venture(aircon-pasha・course-set-pasha・forklift-pasha・line-reservation-ai)の
  同ファイル4節も同一の残課題を抱えており(本フェーズ着手前に確認済み)、将来の横展開時に
  「フラグON時は失敗を隠さず表面化させる」という一貫した方針を揃えておく必要がある。

### 6.2. 実装方針(擬似コード)

```python
import logging

logger = logging.getLogger(__name__)

def get_runtime_dependencies() -> dict:
    if not _firestore_enabled():
        return {}
    try:
        client = firestore_sdk.Client()
        return {
            "user_profile_store": FirestoreUserProfileProvider(client),
            "workshop_store": FirestoreWorkshopStore(client),
            "usage_counter_store": FirestoreUsageCounterProvider(client),
            "linking_store": FirestoreLinkingCodeStore(client),
            "invite_store": FirestoreInviteCodeStore(client),
        }
    except Exception:
        logger.exception(
            "KURA_PASHA_FIRESTORE_ENABLED=1 but Firestore client "
            "construction failed; re-raising instead of falling back "
            "to InMemory to avoid silently losing persistence."
        )
        raise
```

`get_daily_workshop_checks_runtime_dependencies()`側も同様に、
try/exceptでログを出した上で例外を再raiseする形を取る(3.1節の擬似コードに
同じtry/except構造を追加するのみで、呼び出し先のNone許容方針自体は変更しない)。

### 6.3. 例外伝播後の挙動(呼び出し元別)

- Webhookエントリポイント(`cloud_function_webhook.py`、HTTPトリガー): 例外が
  Cloud Functions実行環境まで伝播すると5xxレスポンスを返す。stripe-webhook-
  http-entry-point-design.md・line側のWebhook仕様はいずれも5xx応答時に送信元
  (Stripe/LINE)側の再送(リトライ)に委ねる前提を既に持っており、本方針と整合する。
- 日次スケジューラ(`cloud_function_run_daily_workshop_checks.py`、Cloud
  Scheduler経由): 例外伝播によりCloud Functions実行がエラー終了し、Cloud
  Loggingにエラーログが記録される。実行自体の自動リトライ設定・エラー通知
  (アラートポリシー)の具体的な構成は、cloud-monitoring-alert-policy-design.md
  4節(フェーズ265で新規追加)の`kura_pasha_firestore_runtime_dependency_
  construction_failure_count`指標・アラートポリシーに委ねる。

### 6.4. 未検証・残課題

- 本フェーズはログ・re-raiseという方針の決定のみで、`.py`ファイルへの実装反映は
  3節同様、実`google-cloud-firestore`ライブラリ導入とセットで行う結合実装フェーズに
  持ち越す。
- cloud-monitoring-alert-policy-design.md 4節(フェーズ265)で新規設計した
  ログベース指標・アラートポリシーは、ログ出力側(6.2節疑似コード)への
  `event`フィールド構造化反映(`logger.exception`への`extra`付与)とセットで、
  3節同様実`google-cloud-firestore`導入とあわせた結合実装フェーズに持ち越す。
- 他4venture(aircon-pasha・course-set-pasha・forklift-pasha・line-reservation-ai)
  側は本フェーズ(263)着手前に既に横展開済みであることを確認済み(フェーズ263
  時点の確認通り)。

最終更新: 2026-10-25 23:00 UTC (フェーズ265: 6.3節が参照していた「本venture未作成の
cloud-monitoring-alert-policy-design.md相当の文書」という記載が、実際には既に
作成済みの同ファイルが意図分類失敗専用でFirestoreランタイム依存構築失敗を
カバーしていなかったことによる記載不整合だったと判明。同ファイル4節に新規の
ログベース指標・アラートポリシーが追加されたことを受け参照先を更新)

## 7. line-reservation-aiフェーズ481からの横展開確認依頼への回答(フェーズ396)

line-reservation-aiフェーズ481(2026-12-20 18:57 UTC)は、同venture自身の
`get_stripe_webhook_runtime_dependencies()`が実際には5ストア全件のFirestore
アダプタへの結線を既に完了していたにもかかわらず、`runtime-dependency-
switching-design.md`4節に「実コード化は結合実装フェーズに持ち越す」という
陳腐化した記載が残っていたことを発見・是正した。その際、他venture(本venture
kura-pasha等)の同ファイル4節にも同種の「記載と実装の乖離」が残っていないか、
次にそのventureが選定された際に確認するという次回候補(3)を残していた。

本フェーズで確認した結果、本venture(kura-pasha)では事情が異なることを確認した。

- `prototype/cloud_function_webhook.py`の`get_runtime_dependencies()`は
  現時点でも無条件に`{}`を返しており、`user_profile_store`・`workshop_store`・
  `usage_counter_store`・`linking_store`・`invite_store`・`webhook_event_id_store`
  のいずれも実Firestoreアダプタへ結線されていないことをコードを直接確認した
  (line-reservation-aiのケースのような「実装は完了済みだが文書が追いついて
  いない」という状態ではなく、文書(4節)の記載どおり実装も未着手のままである)。
- 一方、対応するFirestoreアダプタ実装自体(`firestore_user_profile_adapter.py`・
  `firestore_workshop_adapter.py`・`firestore_usage_counter_adapter.py`・
  `firestore_linking_code_adapter.py`〈`linking_store`・`invite_store`の両方が
  同一`LinkingCodeStoreProtocol`を実装するため共用可能〉・`firestore_line_
  webhook_event_id_adapter.py`)はテスト付きで既に存在し、6節(フェーズ263)で
  結線時の例外処理方針(構築失敗時は握り潰さず再raise)・擬似コードまで設計
  済みであることも確認した。
- したがって本venture固有の未検証・残課題は、4節・6.4節に明記されたとおり
  「設計は完了、実コード化は実`google-cloud-firestore`導入とセットで行う結合
  実装フェーズに意図的に持ち越す」という記載どおりの状態であり、line-
  reservation-aiのような記載の陳腐化(ドキュメント修正のみで済む不整合)は
  存在しないと結論する。ドキュメント修正・コード変更のいずれも本フェーズでは
  行わない。

line-reservation-aiフェーズ481の次回候補(3)(他venture側の同種陳腐化確認)は、
本venture(kura-pasha)については「陳腐化なし」として回答・クローズする。
残る5venture中、本フェーズで未確認なのはaircon-pasha・course-set-pasha・
forklift-pasha・event-komiguai-pasha・oshien-pashaの5件(いずれも4節相当の
記載が実装済み実態と乖離していないかは未確認のまま)であり、次回以降それぞれが
選定された際の確認候補として残す。

既存テスト(`python3 -I -m unittest discover -s prototype -p "test_*.py"`)
379件(直近のREADME記載では380件だが、本フェーズの実行結果は379件。コード
変更を伴わない本フェーズの範囲外の差異のため原因調査は次回以降の確認候補と
して残す)・schema検証(`python3 -I schema/validate_test_cases.py`)32件を
いずれも再実行しパス(回帰なし)を確認した。実LLM/Stripe/GCP/Firestore/LINE/
Billing API接続・支払い・
アカウント作成・外部公開・送信は一切行っていない。

最終更新: 2026-12-20 20:57 UTC (フェーズ396: line-reservation-aiフェーズ481の
横展開確認依頼に回答。本ventureは記載陳腐化なし、実装は意図的に未着手のままと
確認。他5venture分は次回以降の確認候補として残す)
