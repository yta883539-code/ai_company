#!/usr/bin/env python3
"""
access-url-resend-api-design.md(フェーズ42)で確定した「アクセスURLを再送する」ページ
(monthly-pass-identity-design.md 3節)の処理本体をコード化したもの。

位置づけ:
- fan_pass_store.pyに続く本venture3本目のprototype/コード。実Stripe接続・実メール送信は
  いずれもオーナー承認待ちの範囲(pending-approval.md参照)のため、本モジュールでは行わない。
- `StripeSubscriptionLookupProtocol`は`customers.list(email=...)`→
  `subscriptions.list(customer=..., status="active")`の実呼び出しを1回の問い合わせに
  集約した抽象で、本フェーズではインメモリの偽実装のみを用意する。
- 「見つからない」をどう見せるか(design.md 4節)は本モジュールの責務外とし、
  `found: bool`を含む`ResendRequestResult`を返すところまでを担う
  (HTTPエントリポイント側で常に同一レスポンスに畳み込む想定)。
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Callable, Optional, Protocol

from fan_pass_store import FanPass, InMemoryFanPassStore


class _FanPassLookupAndReissueProtocol(Protocol):
    """fan_pass_store.InMemoryFanPassStoreのうち、本モジュールが使う2メソッドのみを
    束ねた最小Protocol(forklift-pashaの`_EmailFieldStoreProtocol`と同じ考え方)。
    fan-pass-store-protocol-design.mdの`FanPassStoreProtocol`本体はコード化されていない
    (ドキュメント内のインターフェース定義のみ)ため、実装クラスから直接構造的に合致させる。
    """

    def get_by_stripe_subscription_id(self, stripe_subscription_id: str) -> "FanPass | None": ...

    def reissue_access_token(self, internal_id: str, *, new_access_token: str) -> None: ...


class MultipleActiveSubscriptionsError(Exception):
    """同一メールアドレスに対し複数の有効なサブスクリプションが見つかった場合に送出する
    (fan-pass-store-protocol-design.md 3節の単一プラン前提が崩れた異常系)。"""


class FanPassNotFoundForSubscriptionError(Exception):
    """Stripe側に有効なサブスクリプションがあるのに、対応するfan_passドキュメントが
    Firestore側に見つからない場合に送出する(Webhook処理の未完了・不整合を示す異常系)。"""


class StripeSubscriptionLookupProtocol(Protocol):
    def find_active_subscription_id_by_email(self, email: str) -> "str | None":
        """design.md 2節参照。見つからない場合はNone。"""
        ...


@dataclass(frozen=True)
class ResendRequestResult:
    found: bool
    internal_id: Optional[str] = None
    new_access_token: Optional[str] = None
    destination_email: Optional[str] = None


def handle_resend_request(
    fan_pass_store: _FanPassLookupAndReissueProtocol,
    stripe_lookup: StripeSubscriptionLookupProtocol,
    email: str,
    *,
    new_access_token_factory: Callable[[], str],
) -> ResendRequestResult:
    """design.md 3節の処理順序どおりに実行する。"""

    stripe_subscription_id = stripe_lookup.find_active_subscription_id_by_email(email)
    if stripe_subscription_id is None:
        return ResendRequestResult(found=False)

    fan_pass = fan_pass_store.get_by_stripe_subscription_id(stripe_subscription_id)
    if fan_pass is None:
        raise FanPassNotFoundForSubscriptionError(
            f"stripe_subscription_id={stripe_subscription_id!r} has an active Stripe "
            "subscription but no matching fan_pass document"
        )

    new_access_token = new_access_token_factory()
    fan_pass_store.reissue_access_token(fan_pass.internal_id, new_access_token=new_access_token)

    return ResendRequestResult(
        found=True,
        internal_id=fan_pass.internal_id,
        new_access_token=new_access_token,
        destination_email=email,
    )


@dataclass(frozen=True)
class ResendHttpResult:
    status_code: int
    error: Optional[str] = None


def receive_resend_request(
    fan_pass_store: _FanPassLookupAndReissueProtocol,
    stripe_lookup: StripeSubscriptionLookupProtocol,
    email: Optional[str],
    *,
    new_access_token_factory: Callable[[], str],
) -> ResendHttpResult:
    """「アクセスURLを再送する」フォームの送信操作を受け取るHTTPエントリポイントの処理本体
    (access-url-resend-http-entry-point-design.md 2節)。`handle_resend_request()`との
    違いは、本人特定の鍵が存在しない公開エンドポイントであるため、`found`の真偽にかかわらず
    常に同一レスポンス(`"OK", 200`)を返す点(enumeration対策、design.md 1節・4節)。
    `MultipleActiveSubscriptionsError`・`FanPassNotFoundForSubscriptionError`は運用上の
    アラート対象であり利用者の入力ミスではないため、本関数では捕捉しない(design.md 3節)。
    """

    stripped_email = (email or "").strip()
    if not stripped_email:
        return ResendHttpResult(status_code=400, error="missing_email")

    handle_resend_request(
        fan_pass_store,
        stripe_lookup,
        stripped_email,
        new_access_token_factory=new_access_token_factory,
    )

    return ResendHttpResult(status_code=200)


class InMemoryStripeSubscriptionLookup:
    """StripeSubscriptionLookupProtocolの検証用インメモリ実装。
    `email -> stripe_subscription_id`(単一)または`email -> [stripe_subscription_id, ...]`
    (複数登録して異常系をテストする用途)の対応表を保持する。
    """

    def __init__(self) -> None:
        self._subscription_ids_by_email: dict[str, list[str]] = {}

    def register(self, email: str, stripe_subscription_id: str) -> None:
        self._subscription_ids_by_email.setdefault(email, []).append(stripe_subscription_id)

    def find_active_subscription_id_by_email(self, email: str) -> "str | None":
        subscription_ids = self._subscription_ids_by_email.get(email, [])
        if not subscription_ids:
            return None
        if len(subscription_ids) > 1:
            raise MultipleActiveSubscriptionsError(
                f"email={email!r} has {len(subscription_ids)} active subscriptions, expected at most 1"
            )
        return subscription_ids[0]


def get_resend_runtime_dependencies() -> dict:
    """functions_framework実行時に注入する依存一式。

    stripe_webhook.get_stripe_runtime_dependencies()と同じ考え方で、実Stripe API接続・
    実Firestore接続はいずれもオーナー承認待ち(pending-approval.md参照)のため、検証用の
    インメモリ実装のみを返す(`fan_pass_store`は本来Webhook処理〈フェーズ100等〉で
    作成済みのFirestoreドキュメントを参照する前提だが、実Firestore接続が未着手のため
    単体では空のインメモリ実装を返す)。
    """
    return {
        "fan_pass_store": InMemoryFanPassStore(),
        "stripe_lookup": InMemoryStripeSubscriptionLookup(),
    }


def main(request, *, runtime_dependencies: Optional[dict] = None):
    """Cloud Run functionsのHTTPエントリポイント(`functions_framework`想定)。

    access-url-resend-http-entry-point-design.md 5節の残課題「Cloud Functionsの実
    エントリポイント`main(request)`(`request.form.get("email")`からの値取り出し配線)」を
    checkout_result_page_handler.py・generation_request_handler.pyと同一パターンで
    実コード化した(フェーズ197)。design.md冒頭のとおり、本venture向けWebフォームは
    通常のHTML form submit(`application/x-www-form-urlencoded`)を想定するため、
    JSONボディ前提の他2エントリポイントとは異なり`request.form.get("email")`を使う。

    `new_access_token_factory`はfan_pass_store.InMemoryFanPassStore.create()と同じ
    `uuid.uuid4().hex`を既定値とする。

    `runtime_dependencies`省略時は`get_resend_runtime_dependencies()`の戻り値(呼び出し
    ごとに新規のインメモリ実装一式)を使うため、事前に紐付け済みの`fan_pass_store`・
    `stripe_lookup`をテスト・簡易ローカルサーバーから注入できるようにしてある
    (他HTTPエントリポイントと同じ考え方)。
    """
    email = request.form.get("email")
    deps = (
        runtime_dependencies
        if runtime_dependencies is not None
        else get_resend_runtime_dependencies()
    )

    result = receive_resend_request(
        deps["fan_pass_store"],
        deps["stripe_lookup"],
        email,
        new_access_token_factory=lambda: uuid.uuid4().hex,
    )

    if result.status_code == 200:
        return "OK", 200
    return (result.error or "error"), result.status_code
