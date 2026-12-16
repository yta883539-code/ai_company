# LIFF利用状況・プランカード表示 Cloud Functionsエントリポイント設計

作成日: 2026-12-16(フェーズ459)

INDEX.md「既知の運営課題」・cross-venture-isolated-module-audit.md(event-komiguai-pasha
経由、フェーズ456時点)が指摘していた「`liff_usage_status.py`・`liff_plan_card_action.py`は
実装済みだが、呼び出し元のCloud Functions側HTTPエントリポイントが本venture全体に存在しない」
という構造的な未配線に対応する。forklift-pashaの`issue_initial_access_token()`と同種の
ギャップ(フロントエンド未着手による構造的未配線)だが、同事例の結論(「HTTPエントリポイント
設計文書の作成・InMemoryスタブでの実装・テスト追加自体はオーナー承認を要しない設計作業」)
に倣い、実LIFF SDK接続・実Firestore接続を伴わない範囲でエントリポイントを先行実装する。

checkout-session-cloud-function-entry-point-design.md(フェーズ115)と対称の構成とする。

## 1. 方針

- 画面(liff-plan-selection-ui-wireframe.md)がページ表示時に必要とする情報は2つ:
  (a)「現在のご利用状況」欄の文言、(b)3プランカードそれぞれの「このプランを選ぶ」ボタンの
  遷移先アクション。いずれもサーバー側で`current_plan`(`get_plan()`)が1回わかれば純粋関数
  (`get_current_usage_status()`・`format_usage_status_line()`・`resolve_plan_card_action()`)
  だけで計算できるため、画面ロード時に1回のGETリクエストで両方をまとめて返す単一
  エンドポイント`liff_status_endpoint.py`の`main(request)`として設計する(ボタンごとの
  個別リクエストは不要)。
- 認証方式はcheckout-session-cloud-function-entry-point-design.mdと同じ
  (`Authorization: Bearer <IDトークン>`、`verify_id_token`は同様に未実装プレースホルダ)。
  LIFFアプリ実登録前は本venture内のどのLIFF向けエントリポイントも同じ理由で501を返す
  べきであり、`verify_id_token`本体を一度実装すれば両エントリポイントに共通適用される
  (`checkout_session._verify_id_token_not_implemented`をそのまま再利用し、本ファイル側では
  重複定義しない)。

## 2. `get_liff_status()`

`checkout_session.create_checkout_session()`と対称の、実リクエストオブジェクトに依存しない
本体ロジック。

```python
def get_liff_status(
    authorization_header: Optional[str],
    *,
    verify_id_token: Callable[[str], Optional[str]],
    user_profile_store: UserProfileStoreProtocol,  # get_plan()のみ必要
    usage_counter: UsageStatusUsageCounterProtocol,
    now: datetime,
    current_month: str,
) -> GetLiffStatusResult:
    ...
```

- `Authorization`ヘッダ欠落・非Bearer形式は401 `missing_or_malformed_authorization_header`
  (checkout_session.create_checkout_session()と同一文言。画面側のエラー表示方針
  〈liff-plan-selection-ui-wireframe.md「遷移・パラメータ設計」2.〉は本venture内の
  全LIFFエントリポイントで共通の汎用エラーメッセージに倒すため、文言を揃える)。
- `verify_id_token`失敗(`None`)は401 `invalid_id_token`。
- 認証成功後、`liff_usage_status.get_current_usage_status()`で`TrialUsageStatus`/
  `PaidUsageStatus`を求め、`format_usage_status_line()`で表示文言に変換する。
- `user_profile_store.get_plan(user_id)`を`current_plan`とし、
  `cloud_function_webhook.PLAN_MONTHLY_LIMITS`の全プラン名について
  `liff_plan_card_action.resolve_plan_card_action(current_plan, card_plan)`を計算し、
  `{プラン名: アクション}`のdictにまとめる(`PLAN_MONTHLY_LIMITS`を単一の正とし、プラン名の
  並び順もそのキー順に従う。新規プラン追加時は本エンドポイントの変更が不要になるよう、
  プラン名のハードコードは行わない)。
- 成功時は200、`usage_status_line`(str)・`current_plan`(`Optional[str]`)・
  `card_actions`(`dict[str, Literal["start_checkout", "open_portal", "current_plan"]]`)の
  3キーを持つdictを返す。

## 3. `GetLiffStatusResult`

```python
@dataclass
class GetLiffStatusResult:
    status_code: int
    usage_status_line: Optional[str] = None
    current_plan: Optional[str] = None
    card_actions: Optional[dict] = None
    error: Optional[str] = None
```

checkout_session.CreateCheckoutSessionResult・stripe_webhook.StripeWebhookReceiverResultと
同じ形(status_code必須、成功時フィールドと`error`はどちらか一方のみ埋まる)。

## 4. `verify_id_token`の扱い

checkout-session-cloud-function-entry-point-design.md 2節と同一方針。
`checkout_session._verify_id_token_not_implemented`をimportしてそのまま使う(本venture内に
LIFF向けIDトークン検証ロジックを複数箇所に複製しない)。`main(request)`は
`get_liff_status()`呼び出しを`try/except NotImplementedError`で囲み、捕捉時は
`status_code=501`・`error="verify_id_token_not_implemented"`相当を返す。

## 5. `get_liff_status_runtime_dependencies()`

checkout_session.get_checkout_runtime_dependencies()と対称の構成。

- `user_profile_store`: `InMemoryUserProfileStore()`
  (`application_form_submission_flow.py`)を1つ生成する。checkout_session.py側と同様、
  実運用では同一Firestoreの`user_profile`コレクションを共有する想定だが、別プロセス・
  別インスタンス初期化のため呼び出しをまたいだ状態保持はされない(実Firestore接続後に
  解消される既知の限界、checkout-session-cloud-function-entry-point-design.md 3節と同じ)。
- `usage_counter`: `InMemoryUsageCounter()`(`cloud_function_webhook.py`)を1つ生成する。
  同様に別プロセスのため状態は引き継がれない。
- `verify_id_token`: `checkout_session._verify_id_token_not_implemented`。
- `now`: `datetime.now(timezone.utc)`。
- `current_month`: `now.strftime("%Y-%m")`(`cloud_function_webhook.py`内の月文字列表現と
  同一フォーマットに合わせる)。

## 6. `main(request)`

```python
def main(request):
    authorization_header = request.headers.get("Authorization")
    try:
        result = get_liff_status(
            authorization_header, **get_liff_status_runtime_dependencies()
        )
    except NotImplementedError:
        return "verify_id_token_not_implemented", 501

    if result.status_code == 200:
        return {
            "usage_status_line": result.usage_status_line,
            "current_plan": result.current_plan,
            "card_actions": result.card_actions,
        }, 200
    return (result.error or "error"), result.status_code
```

checkout_session.main()・stripe_webhook.main()と同じ形の戻り値((body, status_code)の
タプル)とする。

## 残課題

- `verify_id_token`実装本体(LINE Platform API `/oauth2/v2.1/verify`への実HTTPリクエスト)は
  checkout-session-cloud-function-entry-point-design.mdと共通の課題としてLIFFアプリ実登録後
  (オーナー承認待ち)まで残る。実装本体を差し替えれば、本エンドポイント・Checkout
  Sessionエンドポイントの両方に同時適用される。
- 実Cloud Functions環境で`user_profile_store`・`usage_counter`をFirestore版に差し替える
  配線は、他venture同様、実Firestore接続確定後に行う。
- フロントエンド側(LIFF画面のHTML/JS)が本エンドポイントを`liff.init()`後にfetchし、
  `card_actions`の値に応じて各カードのボタン遷移先(`start_checkout`→Checkout
  Sessionエンドポイント、`open_portal`→カスタマーポータルエンドポイント、`current_plan`→
  ボタン無効化)を分岐させる実装自体は、実LIFF SDK接続後(オーナー承認待ち)の課題として
  引き続き未着手のまま残る(liff-plan-selection-ui-wireframe.md「未確定・今後の課題」と
  同じ)。
