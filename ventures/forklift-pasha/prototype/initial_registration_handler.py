#!/usr/bin/env python3
"""onboarding-guide.md「1. 初回登録(メールアドレス入力)」を実際の`fleet_operator`新規
作成・`access_token_store.issue_initial_access_token()`・`trial_management.
set_trial_start_at()`への呼び出しに配線する(initial-registration-http-entry-point-
design.md、フェーズ318対応)。

位置づけ:
- 本venture唯一の新規事業者獲得経路でありながら、再発行用(access_url_reissue_
  handler.py)・決済用(checkout_session.py)・Webhook用(stripe_webhook.py)と異なり
  対応するHTTPエントリポイントが一つも存在しなかった構造的ギャップ
  (event-komiguai-pasha/cross-venture-isolated-module-audit.md フェーズ195で発見)への
  対応。`issue_initial_access_token()`自体はフェーズ145時点で既に実装済みだった。
- 実際のLPフォームのルーティング実装・実メール送信・実Firestore接続自体は、本venture
  全体の稼働に必須の前提である実GCPプロジェクト・実ドメイン確定と同じ、オーナー承認待ち
  事項の範囲内のため未着手のまま残す(pending-approval.md記載の既存承認待ち事項の範囲内、
  新たな承認待ち事項ではない)。本モジュールは、接続後に呼ばれることになる処理本体を
  先に机上実装し、依存注入によるテストで動作を固めておく(access_url_reissue_handler.py
  と同じ「ロジック本体を先に作り、配線は承認後」の方針)。
"""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Protocol

from access_token_store import (
    AccessTokenStoreProtocol,
    AccessTokenStoreUrlProvider,
    InMemoryAccessTokenStore,
    issue_initial_access_token,
)
from access_url_reissue_handler import _is_plausible_email
from trial_management import FleetOperatorStoreProtocol, InMemoryFleetOperatorStore


class _AccessUrlProviderProtocol(Protocol):
    """access_token_store.AccessUrlProviderと同一の契約(構造的サブタイピングのため
    access_url_reissue_handler.pyと同様に再掲)。"""

    def get_access_url(self, internal_id: str) -> "str | None": ...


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


def generate_internal_id() -> str:
    """実Firestore接続後は`fleet_operator`コレクションへの新規ドキュメント追加時に
    Firestoreが自動的にドキュメントIDを払い出すが、実Firestore接続自体がオーナー承認待ち
    のため、InMemoryスタブ段階では`vehicle_registry.py`の`vehicle_id`発行
    (`secrets.token_hex(12)`)と同じ方式で模擬発行する。96ビット空間のため衝突確認は
    行わない(vehicle-label-duplicate-handling-design.mdが`vehicle_id`について下した
    判断と同じ)。"""

    return secrets.token_hex(12)


def receive_initial_registration_request(
    operator_store: FleetOperatorStoreProtocol,
    access_token_store: AccessTokenStoreProtocol,
    access_url_provider: _AccessUrlProviderProtocol,
    email: Optional[str],
    now: datetime,
) -> InitialRegistrationHttpResult:
    """initial-registration-http-entry-point-design.md 2節の処理順序そのまま。

    `email`が空・不正な場合は`internal_id`を発行する前に拒否する(未発行のまま終わらせ、
    `fleet_operator`ドキュメント・アクセストークンのいずれも作成しない)。
    """

    if email is None or email.strip() == "":
        return InitialRegistrationHttpResult(status_code=400, error="missing_email")

    if not _is_plausible_email(email):
        return InitialRegistrationHttpResult(status_code=400, error="invalid_email")

    internal_id = generate_internal_id()
    operator_store.set_email(internal_id, email)
    issue_initial_access_token(access_token_store, internal_id)
    operator_store.set_trial_start_at(internal_id, now)
    access_url = access_url_provider.get_access_url(internal_id)

    return InitialRegistrationHttpResult(
        status_code=200,
        result=InitialRegistrationResult(
            internal_id=internal_id,
            access_url=access_url,
            destination_email=email,
        ),
    )


_ERROR_MESSAGES_JA = {
    "missing_email": "メールアドレスを入力してください。",
    "invalid_email": "メールアドレスの形式が正しくないようです。ご確認のうえ、もう一度入力してください。",
}


def render_initial_registration_error_message(error: str) -> str:
    """`receive_initial_registration_request()`が返すエラーコード文字列を、
    web-form-mockup/register.html「入力エラー時の表示例」に記載済みの日本語文言へ変換する
    (initial-registration-http-entry-point-design.md 5節、フェーズ331)。

    `main()`のレスポンス本文(機械可読なエラーコード)はそのままとし、UI側で表示する際に
    本関数を呼び出す想定(実LPフォーム配線時に使用。`main()`内部からは呼び出さない)。
    未知のエラーコードは黙って握りつぶさず`ValueError`を送出する。
    """

    if error not in _ERROR_MESSAGES_JA:
        raise ValueError(f"未対応のエラーコードです: {error!r}")
    return _ERROR_MESSAGES_JA[error]


def render_initial_registration_email_body(result: InitialRegistrationResult) -> str:
    """access_url_reissue_handler.render_reissue_email_body()と対になる、初回登録完了後に
    送るメール本文の組み立て(実送信自体は既存の承認待ち事項の範囲内で未着手のまま)。"""

    url = result.access_url or "(アクセスURLを準備中です。しばらくしても届かない場合はお問い合わせください)"
    return (
        "ご登録ありがとうございます。以下のURLから点検メモの入力・設定変更が行えます。\n"
        f"{url}\n"
        "このURLはログインID・パスワードの代わりとなる大切な情報です。他の方と共有しないでください。"
    )


# ---------------------------------------------------------------------------
# Cloud Functions HTTPエントリポイント
# ---------------------------------------------------------------------------

# 本番LPドメインは未確定(access_url_reissue_handler._PLACEHOLDER_BASE_URLと同じ理由・
# 同じ値)。確定後はこの値を実ドメインに置き換えるだけでAccessTokenStoreUrlProviderの
# 接続先が切り替わる。
_PLACEHOLDER_BASE_URL = "https://<ドメイン未確定>"


def get_initial_registration_runtime_dependencies() -> dict:
    """main()が使う依存の既定値を組み立てる(access_url_reissue_handler.
    get_reissue_runtime_dependencies()と対称の構成)。

    実Firestore接続はいずれも実GCPプロジェクト・実ドメイン確定後でなければ構築できない
    ため(オーナー承認待ち)、現時点では検証用のInMemory実装を返す。呼び出しごとに新規
    生成されるため、実Cloud Functions環境でも呼び出しをまたいで状態が保持されない既知の
    限界が残る(他のHTTPエントリポイントと同じ限界)。
    """

    token_store = InMemoryAccessTokenStore()
    return {
        "operator_store": InMemoryFleetOperatorStore(),
        "access_token_store": token_store,
        "access_url_provider": AccessTokenStoreUrlProvider(token_store, _PLACEHOLDER_BASE_URL),
    }


def main(request, *, runtime_dependencies: Optional[dict] = None, now: Optional[datetime] = None):
    """Cloud FunctionsのHTTPエントリポイント(`functions_framework`想定、
    initial-registration-http-entry-point-design.md 2〜4節)。

    `email`はLP(landing-page-copy-draft.md)のWebフォームから
    `request.form.get("email")`で取り出し、`receive_initial_registration_request()`に
    委譲する。design.md 3節の方針どおり、レスポンス本文には`access_url`等を含めない
    (新URLはメール送信でのみ本人に届ける)。成功時は`"OK", 200`、エラー時は
    `(error文字列), status_code`を返す。

    `runtime_dependencies`省略時は`get_initial_registration_runtime_dependencies()`の
    戻り値(呼び出しごとに新規の空ストア)を使う(他のHTTPエントリポイントと同じ理由)。
    `now`省略時は`datetime.utcnow()`を使う(trial-start-anchor-decision.mdの既存方針
    どおり、テスト容易性のため呼び出し側からの注入を優先する)。
    """

    email = request.form.get("email")
    deps = (
        runtime_dependencies
        if runtime_dependencies is not None
        else get_initial_registration_runtime_dependencies()
    )
    http_result = receive_initial_registration_request(
        email=email,
        now=now if now is not None else datetime.utcnow(),
        **deps,
    )
    if http_result.status_code == 200:
        return "OK", 200
    return (http_result.error or "error"), http_result.status_code
