# 初回登録(メールアドレス入力)のHTTPエントリポイント設計

作成日: 2026-12-15(フェーズ318)

## 背景

event-komiguai-pashaのcross-venture-isolated-module-audit.md(フェーズ195)が、本venture
唯一の新規事業者獲得経路であるオンボーディング手順1「初回登録(メールアドレス入力)」
(onboarding-guide.md)について、`access_token_store.issue_initial_access_token()`は
実装済みであるにもかかわらず、これを呼び出すHTTPエントリポイント自体が本venture内に
一つも存在しないという構造的ギャップを発見した。再発行用(access-url-reissue-http-
entry-point-design.md)・決済用(checkout-session-cloud-function-entry-point-design.md)・
Webhook用(stripe-webhook-entry-point-design.md)にはいずれも対応するHTTPエントリポイント
設計文書が存在する一方、オンボーディングの入口そのものだけが未着手のまま残っていた
(監査結果「forklift-pashaが次に選定されたフェーズで検討する(1)」への対応)。

本文書は、この入口を設計する。他のHTTPエントリポイント設計(access-url-reissue-http-
entry-point-design.md)と同じく、**設計・InMemoryスタブ実装・テスト追加までがオーナー
承認不要な作業範囲**であり、実際のメール送信・実Firestore接続・実ドメイン確定は
既存の承認待ち事項(pending-approval.md)の範囲内のまま変更しない。

## 1. 前提: 本エントリポイントが新規に扱う識別子

他のHTTPエントリポイント(再発行・決済・Webhook)はいずれも「既存の`internal_id`に
対する操作」を扱うのに対し、本エントリポイントは**`internal_id`自体をこれから新規に
作る**という点で性質が異なる(本venture初のケース)。Firestore接続後は`fleet_operator`
コレクションへの新規ドキュメント追加時にFirestoreが自動的にドキュメントIDを払い出すが、
実Firestore接続自体がオーナー承認待ちのため、InMemoryスタブ段階では
`vehicle_registry.py`の`vehicle_id`発行(`secrets.token_hex(12)`、フェーズ不明・
vehicle-label-duplicate-handling-design.md「2. vehicle_idの発行方式」)と同じ方式で
`internal_id`を模擬発行する。

## 2. 方針: `InitialRegistrationResult`・`receive_initial_registration_request()`

```python
@dataclass(frozen=True)
class InitialRegistrationResult:
    internal_id: str
    access_url: "str | None"
    destination_email: str


@dataclass(frozen=True)
class InitialRegistrationHttpResult:
    status_code: int
    result: Optional[InitialRegistrationResult] = None
    error: Optional[str] = None


def receive_initial_registration_request(
    operator_store: FleetOperatorStoreProtocol,
    access_token_store: AccessTokenStoreProtocol,
    access_url_provider: _AccessUrlProviderProtocol,
    email: Optional[str],
) -> InitialRegistrationHttpResult:
```

処理順序(onboarding-guide.md「1. 初回登録」の記載順をそのまま踏襲):

1. `email`が空(`None`・空文字列・空白のみ)の場合は`status_code=400`
   (`error="missing_email"`)を返す。この時点では何も作成しない。
2. `_is_plausible_email(email)`(access_url_reissue_handler.pyの既存ヘルパーと同一基準、
   「`@`を含み前後に文字がある」程度の最小チェック)が`False`の場合は
   `status_code=400`(`error="invalid_email"`)を返す。厳密なRFC準拠検証は行わない方針も
   既存モジュールと揃える。
3. `generate_internal_id()`で新規`internal_id`を発行する(1節参照)。衝突確認は行わない
   (`secrets.token_hex(12)`が返す96ビット空間は`vehicle_registry.py`と同じ前提で衝突
   確率を無視できるため。vehicle-label-duplicate-handling-design.mdが`vehicle_id`に
   ついて同じ判断をしていることと整合させる)。
4. `operator_store.set_email(internal_id, email)`でメールアドレスを保存する。
5. `access_token_store.issue_initial_access_token(internal_id)`でアクセストークンを
   発行する(「初回のみ設定」。本関数自体は新規`internal_id`に対してのみ呼ばれるため
   既存トークンが見つかるケースは理論上発生しないが、関数側の冪等性はそのまま活かす)。
6. この時点で無料トライアルが開始する。`trial_management.set_trial_start_at(internal_id,
   now)`を呼ぶ(onboarding-guide.md「この時点で無料トライアルが開始する」)。`now`は
   呼び出し側(Cloud Functions側の`main(request)`)が注入する(他venture・本venture内の
   既存設計〈trial-start-anchor-decision.md〉と同じ、時刻のテスト容易性のための外部注入
   方針を踏襲)。
7. `access_url_provider.get_access_url(internal_id)`で表示用アクセスURLを取得する
   (メール本文組み立て用。実際のメール送信自体は呼び出し側〈メール連携接続後、送信直前の
   毎回オーナー確認を経てのみ送信する既存運用〉に委ねる。レスポンス本文には含めない、
   後述3節)。
8. 成功時は`status_code=200`、`result`に`InitialRegistrationResult(internal_id,
   access_url, destination_email=email)`を格納する。

到達性確認(ダブルオプトイン)は設けない(onboarding-guide.md「1. 初回登録」3節の既存
決定をそのまま踏襲。本関数でも確認メール送信・確認トークンの発行は行わない)。

## 3. レスポンス本文の扱い

access-url-reissue-http-entry-point-design.md「3. レスポンス本文の扱い」と同じ方針を
踏襲する。成功時もアクセスURL・メールアドレスをレスポンス本文に含めない
(`"OK", 200`のみ)。アクセスURLは「メールでのみ本人に届ける」という既存の運用方針との
整合のため。settings.html側と同様、LP(landing-page-copy-draft.md)のフォームもJS不使用
のモックアップのため、送信後は常に「メールをご確認ください」という案内画面に遷移させる
割り切りを採用する。

- 成功時: `"OK", 200`
- `missing_email`/`invalid_email`: `(error文字列), 400`

## 4. プロトタイプ実装方針

- 新規モジュール`prototype/initial_registration_handler.py`を追加する(既存の
  `access_url_reissue_handler.py`と対になる命名)。`access_token_store`・
  `trial_management`に依存するが、両モジュールへの変更は行わない(既存の
  `issue_initial_access_token()`・`set_trial_start_at()`・`set_email()`をそのまま
  呼び出すのみ)。
- `generate_internal_id()`は`secrets.token_hex(12)`をそのまま使う薄い関数とし、
  `vehicle_registry.py`の`vehicle_id`発行方式との対応関係をdocstringに明記する。
- `_is_plausible_email()`は`access_url_reissue_handler.py`に定義済みの同名関数を
  そのままインポートして再利用する(ロジックの二重実装を避ける。本venture内の
  他モジュール〈`payment_failure.py`等〉が`trial_management`の型を直接インポートして
  いる既存の慣習と同じ扱い)。
- Cloud FunctionsのHTTPエントリポイント`main(request)`は、`stripe_webhook.main()`・
  `access_url_reissue_handler.py`の想定と同様、実リクエストオブジェクトからの値取り出し
  配線のみを行う(`request.form.get("email")`を想定)。具体的な取り出し方はLPフォーム側の
  ルーティング実装(オーナー承認待ち事項の範囲内)確定後に決める。
- テストは`test_initial_registration_handler.py`に新設し、最低限以下をカバーする。
  - 正常系: 有効なメールアドレス→200・`result.internal_id`が新規発行された値、
    `operator_store.get_email(internal_id)`が入力値と一致、`access_token_store.
    get_access_token(internal_id)`がNoneでない、`operator_store.get_trial_start_at(
    internal_id)`が注入した`now`と一致。
  - メールアドレス欠落→400・`missing_email`、`operator_store`・`access_token_store`の
    いずれにも書き込みが発生しないこと(`all_internal_ids()`が空のまま)を確認する。
  - 不正なメールアドレス(`@`なし等)→400・`invalid_email`、同様に書き込みが発生しない
    ことを確認する。
  - 複数回の呼び出しでそれぞれ異なる`internal_id`が発行されること(新規登録のたびに
    別人として扱われることの確認。再発行〈`reissue_access_token`〉とは異なり「同じ人の
    再登録」という概念を本関数は持たない)。

## 5. エラーコードのUI表示文言マッピング(フェーズ331追記)

フェーズ330(web-form-mockup/register.html新設)で、`missing_email`/`invalid_email`という
エラーコード文字列自体は人が読む文言ではないにもかかわらず、`main()`はこれをそのまま
レスポンス本文として返しており(3節)、register.html側は「入力エラー時の表示例(参考)」
として下記の日本語文言を独自に静的記載していた。両者の対応関係がコード上に存在せず、
実装時にどちらの文言を正とするかが未決のまま残っていた(フェーズ330「次回候補(2)」)。

本フェーズで、register.htmlに記載済みの日本語文言を正としてコード側に取り込む方針とし、
`render_initial_registration_error_message(error: str) -> str`を新設した。

| エラーコード | UI表示文言(register.htmlの記載をそのまま採用) |
| --- | --- |
| `missing_email` | メールアドレスを入力してください。 |
| `invalid_email` | メールアドレスの形式が正しくないようです。ご確認のうえ、もう一度入力してください。 |

`main()`自体の戻り値(レスポンス本文)は変更しない(2節の`(error文字列), 400`のまま)。
理由: `main()`の戻り値はCloud Functions側のエラーコード(ログ・監視・将来の多言語対応の
ための機械可読な識別子)としての役割を担わせ、人が読む文言への変換はUI側(実LPフォームの
ルーティング実装時)の責務とする切り分けのほうが、`access_url_reissue_handler.py`等
既存モジュールの「ロジック本体を先に作り、配線は承認後」の方針と整合する。
`render_initial_registration_error_message()`は、実LPフォーム配線時にUI側が呼び出す
変換関数として先に用意しておくものであり、`main()`内部からは呼び出さない。

未対応のエラーコード(将来追加され得るもの)を渡した場合は、`ValueError`を送出する
(無言でのフォールバック文言表示は、未知のエラーを握りつぶし調査を遅らせるため採用しない)。

## 残課題

- 実際のLPフォームのルーティング実装(`main(request)`からの実リクエスト配線)・実メール
  送信・実Firestore接続自体は、本venture全体の稼働に必須の前提であるオーナー承認待ち
  事項(実GCPプロジェクト・Firestore・Stripeアカウント作成)の範囲内のため未着手のまま
  残す(pending-approval.md記載の既存承認待ち事項を参照。本文書は新たな承認待ち事項を
  追加しない)。
- `receive_initial_registration_request()`・`generate_internal_id()`自体のコード実装は
  本文書作成と同じフェーズ(フェーズ318)で行う(他のHTTPエントリポイント設計〈設計と
  実装を別フェーズに分けた access-url-reissue-http-entry-point-design.md〉とは異なり、
  本文書は設計のみに留めず実装・テストまで一括して進める。理由: 本機能は`issue_initial_
  access_token()`自身がフェーズ145時点で既に実装済みであり、設計上の論点(1〜3節)が
  小さく、既存の`_is_plausible_email()`等の再利用で済むため)。
