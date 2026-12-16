#!/usr/bin/env python3
"""liff-status-http-entry-point-design.md(フェーズ459)で設計した、LIFFプラン選択画面
(liff-plan-selection-ui-wireframe.md)がページ表示時に必要とする「現在のご利用状況」欄・
各プランカードの遷移先アクションをまとめて返すCloud FunctionsのHTTPエントリポイント。

位置づけ:
- 実LIFF SDK接続・実Firestore接続はいずれも実アカウント接続後の話であり、外部サービスへの
  設定・実HTTPリクエスト送信を伴うためオーナー承認待ち(pending-approval.md参照)。
- 本モジュールはそれとは独立に、認証済みuser_idから`liff_usage_status.py`・
  `liff_plan_card_action.py`(いずれも実装済みだが呼び出し元のHTTPエントリポイントが
  存在しなかった、cross-venture-isolated-module-audit.md参照)を実接続なしで呼び出し可能
  にする配線部分のみを検証可能にしたもの。

設計の参照元: liff-status-http-entry-point-design.md
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Callable, Optional, Protocol

from application_form_submission_flow import InMemoryUserProfileStore
from checkout_session import _verify_id_token_not_implemented
from cloud_function_webhook import PLAN_MONTHLY_LIMITS, InMemoryUsageCounter
from liff_plan_card_action import PlanCardAction, resolve_plan_card_action
from liff_usage_status import (
    UsageStatusUsageCounterProtocol,
    format_usage_status_line,
    get_current_usage_status,
)


class UserProfileStoreProtocol(Protocol):
    """get_liff_status()が必要とする部分のみを表す最小限のProtocol。

    checkout_session.UserProfileStoreProtocolと同様、循環インポートを避けるため
    `get_plan`のみを持つ別Protocolとして定義する(structural typingのため、同ストア
    インスタンスをそのまま渡せる)。
    """

    def get_plan(self, user_id: str) -> Optional[str]:
        ...


@dataclass
class GetLiffStatusResult:
    """liff-status-http-entry-point-design.md 3節。checkout_session.
    CreateCheckoutSessionResultと同じ形(status_code必須、他はどちらか一方のみ埋まる)。"""

    status_code: int
    usage_status_line: Optional[str] = None
    current_plan: Optional[str] = None
    card_actions: Optional[dict[str, PlanCardAction]] = None
    error: Optional[str] = None


_BEARER_PREFIX = "Bearer "


def get_liff_status(
    authorization_header: Optional[str],
    *,
    verify_id_token: Callable[[str], Optional[str]],
    user_profile_store: UserProfileStoreProtocol,
    usage_counter: UsageStatusUsageCounterProtocol,
    now: datetime,
    current_month: str,
) -> GetLiffStatusResult:
    """liff-status-http-entry-point-design.md 2節の処理順序を実装する。

    `verify_id_token`・`user_profile_store`・`usage_counter`はいずれも呼び出し元から注入する
    依存で、実LINE Platform API・実Firestore接続なしでテスト可能にする。
    """
    if authorization_header is None or not authorization_header.startswith(_BEARER_PREFIX):
        return GetLiffStatusResult(
            status_code=401, error="missing_or_malformed_authorization_header"
        )

    id_token = authorization_header[len(_BEARER_PREFIX):]
    user_id = verify_id_token(id_token)
    if user_id is None:
        return GetLiffStatusResult(status_code=401, error="invalid_id_token")

    status = get_current_usage_status(
        user_id, user_profile_store, usage_counter, now, current_month
    )
    usage_status_line = format_usage_status_line(status)

    current_plan = user_profile_store.get_plan(user_id)
    card_actions = {
        card_plan: resolve_plan_card_action(current_plan, card_plan)
        for card_plan in PLAN_MONTHLY_LIMITS
    }

    return GetLiffStatusResult(
        status_code=200,
        usage_status_line=usage_status_line,
        current_plan=current_plan,
        card_actions=card_actions,
    )


def get_liff_status_runtime_dependencies() -> dict:
    """main()が使う依存の既定値を組み立てる(checkout_session.
    get_checkout_runtime_dependencies()と対称の構成、design 5節)。

    `verify_id_token`はcheckout_session._verify_id_token_not_implementedをそのまま再利用する
    (LIFF向けIDトークン検証ロジックを本venture内に複製しない、design 1節)。
    """
    now = datetime.now(timezone.utc)
    return {
        "user_profile_store": InMemoryUserProfileStore(),
        "usage_counter": InMemoryUsageCounter(),
        "verify_id_token": _verify_id_token_not_implemented,
        "now": now,
        "current_month": now.strftime("%Y-%m"),
    }


def main(request):
    """Cloud FunctionsのHTTPエントリポイント(`functions_framework`想定、LIFF利用状況版)。

    checkout_session.main()と対称の構成(design 6節)。
    """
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
