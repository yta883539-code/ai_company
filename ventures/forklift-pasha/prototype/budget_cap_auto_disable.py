#!/usr/bin/env python3
"""
billing-budget-cap-safeguard-design.md(forklift-pasha版)で設計した
`budget-cap-auto-disable`用Cloud Functionの実コード化。

aircon-pasha(フェーズ433〜435)・line-reservation-ai(フェーズ続き430〜432)・
course-set-pasha・event-komiguai-pashaで横展開済みの判定ロジック(Pub/Subの
at-least-once配信重複対策・budget_display_name検証を含む)を、本venture向けに
横展開する(本venture側のdesign文書は完成していたが、実コード化のみ「実GCP
プロジェクト作成後の課題」として先送りされていた分。他venture同様、実LLM/実
Billing API接続を要さない純粋なロジックの実コード化・テストは承認待ちのままでも
着手可能という前例に基づく)。

位置づけ:
- Cloud Billing Budgets & alertsがPub/Subトピックへルーティングする予算アラート通知
  (Google公式ドキュメント記載のJSON形式: `budgetDisplayName`・`costAmount`・
  `budgetAmount`・`alertThresholdExceeded`等)を受信し、閾値到達率(`alertThresholdExceeded`)
  が100%(1.0)以上の場合にのみ、請求先アカウントをプロジェクトから自動的にデタッチして
  課金を強制停止する(design「提案」節)。
- 実Google Cloud Billing API呼び出しは他venture同様の設計思想(本番用の環境変数が立って
  いる場合のみ実クライアントを構築し、未設定時は常にInMemory実装にフォールバックする
  安全側設計)に従う想定だが、本フェーズでは実GCPプロジェクト自体が未作成(オーナー承認
  待ち、pending-approval.md 2026-10-24 07:00 UTC記載分)のため、実クライアント
  (`RealBillingAccountProvider`相当)は未実装のまま残し、`InMemoryBillingAccountProvider`
  による検証可能なロジックの実装のみを行う。
- 自動停止は請求先アカウントのデタッチであり、Firestoreデータ自体の削除は伴わない
  (design「提案」節3項)。本モジュールは「どの条件でデタッチを呼ぶか」の判定ロジックと、
  デタッチ呼び出しの記録のみを扱う。

設計の参照元: billing-budget-cap-safeguard-design.md(forklift-pasha版)
"""

from __future__ import annotations

import base64
import json
import logging
import os
from dataclasses import dataclass, field
from typing import Optional, Protocol

logger = logging.getLogger(__name__)


# design「提案」節: 複数台プラン顧客の最大原価(約598.4円/月)×5件程度でも閾値に
# 達しない水準として、暫定的に月間3,000円を採用する(他venture採用の暫定値500円より
# 大きいのは、本ventureが保有台数に応じて課金単位が線形に増える構造のため)。
PROVISIONAL_MONTHLY_BUDGET_CAP_JPY = 3_000

# 閾値到達率がこの値以上の場合にのみ自動停止を発動する(design「提案」節1項: 100%到達時)。
AUTO_DISABLE_THRESHOLD_RATIO = 1.0


class BudgetAlertParseError(ValueError):
    """Pub/Subメッセージのdata欄が想定するJSON形式ではない場合に投げる。"""


@dataclass(frozen=True)
class BudgetAlert:
    """Cloud Billing Budgets & alertsがPub/Subへ送るJSON通知のうち、本判定に必要な項目のみ。"""

    budget_display_name: str
    alert_threshold_exceeded: float
    cost_amount: float
    budget_amount: float
    currency_code: str


def parse_budget_alert_pubsub_message(envelope: dict) -> BudgetAlert:
    """Pub/Subプッシュ配信のenvelope(`{"message": {"data": "<base64>"}}`)から
    BudgetAlertを取り出す。design背景節が参照するGoogle公式サンプルパターンの
    通知形式に合わせる。"""
    try:
        encoded_data = envelope["message"]["data"]
    except (KeyError, TypeError) as exc:
        raise BudgetAlertParseError("envelopeにmessage.dataが存在しない") from exc

    try:
        decoded = base64.b64decode(encoded_data).decode("utf-8")
        payload = json.loads(decoded)
    except (ValueError, UnicodeDecodeError) as exc:
        raise BudgetAlertParseError("message.dataがbase64+JSONとして解釈できない") from exc

    try:
        return BudgetAlert(
            budget_display_name=payload["budgetDisplayName"],
            alert_threshold_exceeded=float(payload["alertThresholdExceeded"]),
            cost_amount=float(payload["costAmount"]),
            budget_amount=float(payload["budgetAmount"]),
            currency_code=payload.get("currencyCode", "JPY"),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise BudgetAlertParseError("payloadに想定するフィールドが揃っていない") from exc


class BillingAccountProvider(Protocol):
    def is_billing_account_disabled(self, billing_account_name: str) -> bool:
        """請求先アカウントが既にデタッチ済みかどうかを返す。"""

    def disable_billing_account(self, billing_account_name: str) -> None:
        """請求先アカウントをプロジェクトからデタッチする(課金停止)。"""


@dataclass
class InMemoryBillingAccountProvider:
    """実Cloud Billing APIを呼ばず、デタッチ呼び出しを記録するだけの検証用実装。
    実GCPプロジェクト作成・承認後に、実APIを呼ぶ実装へ差し替える
    (他venture同じ横展開パターン)。"""

    disabled_billing_account_names: list[str] = field(default_factory=list)

    def is_billing_account_disabled(self, billing_account_name: str) -> bool:
        return billing_account_name in self.disabled_billing_account_names

    def disable_billing_account(self, billing_account_name: str) -> None:
        self.disabled_billing_account_names.append(billing_account_name)


@dataclass(frozen=True)
class BudgetCapAutoDisableResult:
    disabled: bool
    reason: str


def handle_budget_alert(
    alert: BudgetAlert,
    *,
    billing_account_name: str,
    provider: BillingAccountProvider,
    expected_budget_display_name: str = "forklift-pasha-budget",
) -> BudgetCapAutoDisableResult:
    """design「提案」節の判定ロジック本体。50%・90%通知はオーナーへのメール通知
    (Cloud Billing Budgets & alerts自体の機能)に任せ、本関数は100%到達時の
    自動停止のみを扱う(design本文が示す月間3,000円という暫定上限は、Budget作成時に
    `budget_amount`として設定される前提で、本関数の判定対象外)。

    Cloud Billing Budgets & alertsは同一プロジェクト内の複数Budgetを同一Pub/Subトピックへ
    ルーティングできるため(Google公式ドキュメントが明示する構成)、`alert.budget_display_name`
    が本venture用に作成したBudget(既定値`forklift-pasha-budget`)と一致する場合のみ判定・自動
    停止処理を行う。一致しない場合は、プロジェクト内の他Budget(他venture用等)のアラートが
    同じトピック経由で届いた可能性があるとみなし、デタッチを呼ばずにスキップする
    (aircon-pashaフェーズ435と同じ横展開パターン)。"""
    if alert.budget_display_name != expected_budget_display_name:
        return BudgetCapAutoDisableResult(
            disabled=False,
            reason=(
                f"Budget名「{alert.budget_display_name}」が本venture用の想定Budget名"
                f"「{expected_budget_display_name}」と一致しないため、同一Pub/Subトピックを"
                "共有する他Budgetのアラートとみなしスキップした"
            ),
        )

    if alert.alert_threshold_exceeded < AUTO_DISABLE_THRESHOLD_RATIO:
        return BudgetCapAutoDisableResult(
            disabled=False,
            reason=(
                f"閾値到達率{alert.alert_threshold_exceeded:.0%}が"
                f"{AUTO_DISABLE_THRESHOLD_RATIO:.0%}未満のため自動停止しない"
            ),
        )

    if provider.is_billing_account_disabled(billing_account_name):
        # Pub/Subはat-least-once配信のため同一アラートが再配信される場合がある。
        # 実Cloud Billing APIでは、既にデタッチ済みの請求先アカウントへ再度
        # デタッチを呼ぶとエラーになりうるため、重複配信時は二重に呼ばない。
        return BudgetCapAutoDisableResult(
            disabled=False,
            reason=(
                f"請求先アカウント「{billing_account_name}」は既にデタッチ済みのため、"
                "Pub/Subの再配信による重複アラートとみなしスキップした"
            ),
        )

    provider.disable_billing_account(billing_account_name)
    return BudgetCapAutoDisableResult(
        disabled=True,
        reason=(
            f"閾値到達率{alert.alert_threshold_exceeded:.0%}が"
            f"{AUTO_DISABLE_THRESHOLD_RATIO:.0%}以上のため請求先アカウント"
            f"「{billing_account_name}」をデタッチした"
        ),
    )


# 実請求先アカウント名は実GCPプロジェクト作成後に確定する(オーナー承認待ち、
# pending-approval.md 2026-10-24 07:00 UTC記載分)。確定前の検証実行時はこの
# placeholder値を使う(cloud_function_send_trial_end_emails.pyの
# `_PLACEHOLDER_BASE_URL`と同じ考え方)。
_PLACEHOLDER_BILLING_ACCOUNT_NAME = "billingAccounts/<請求先アカウントID未確定>"


def get_budget_cap_auto_disable_runtime_dependencies() -> dict:
    """main()が使う依存の既定値を組み立てる。

    実Google Cloud Billing API接続(`RealBillingAccountProvider`相当)は実GCP
    プロジェクト作成・Blazeプランへのアップグレード(オーナー承認待ち、
    pending-approval.md参照)後でなければ構築できないため、現時点では検証用の
    `InMemoryBillingAccountProvider()`を返す(他venture・他Cloud Function横展開分と
    同じ安全側設計)。承認・実接続後は、この関数の中身を実クライアントを返すように
    差し替えるだけで`main()`・`handle_budget_alert()`双方を変更せずに接続できる。
    """
    return {"provider": InMemoryBillingAccountProvider()}


def main(cloud_event, *, runtime_dependencies: Optional[dict] = None) -> BudgetCapAutoDisableResult:
    """Pub/SubトリガーのCloud Functions (2nd gen)エントリポイント
    (`functions_framework.cloud_event`想定)。

    tech-stack.md(コンポーネント2)が確定済みのGCP Cloud Functions (Python) 2nd gen
    (Cloud Run functions)構成では、Pub/Subトリガーは`@functions_framework.cloud_event`
    で受けるCloudEvent 1個(`cloud_event`)が引数となり、1st gen(Background Functions)の
    `main(event, context)`形式とは異なる。deployment-runbook.md・billing-budget-cap-
    safeguard-design.mdが本関数の名称として記していた「Pub/Sub用の`main(event,
    context)`エントリポイントのラッパー」という記載は、他Cloud Function(本venture他5関数)が
    いずれも2nd gen HTTPトリガー(`main(request)`形式)である一方、本関数のみPub/Subトリガーと
    いう構成差に起因する1st gen/2nd gen形式の混同であり、実装に合わせて本関数のdocstring・
    deployment-runbook.mdの表記を是正する(本関数のフェーズでの発見・是正)。

    `cloud_event.data`がPub/SubのMessagePublishedData形式(`{"message": {"data":
    "<base64>", ...}, "subscription": "..."}`)を満たす前提で、
    `parse_budget_alert_pubsub_message()`にそのまま渡す。テスト・ローカル実行時は
    `cloud_event`に`.data`属性を持つオブジェクトの代わりに同形式のdictを直接渡せるよう、
    `.data`属性が無い場合は`cloud_event`自体をenvelopeとして扱う。

    `billing_account_name`は環境変数`BILLING_ACCOUNT_NAME`から取得する(実GCPプロジェクト
    作成時に請求先アカウント名が確定する想定、未設定時は`_PLACEHOLDER_BILLING_ACCOUNT_NAME`
    にフォールバックする検証用の暫定値)。

    不正な形式のメッセージ(`BudgetAlertParseError`)は、Pub/Subへの再配信要求(例外の
    再スロー)を行わず警告ログのみ出力して正常終了する(再配信されても同じ理由で失敗する
    メッセージのPub/Sub再試行ループを防ぐ、trial_end_email_scheduler.py等の既存バッチが
    採用する「失敗しても次回起動で自然に再試行される」設計とは異なり、本関数は単発アラート
    なので再配信ループ防止を優先する)。

    `runtime_dependencies`省略時は`get_budget_cap_auto_disable_runtime_dependencies()`の
    戻り値(呼び出しごとに新規のInMemory実装)を使うため、実Cloud Functions環境・既存呼び出し
    元の挙動は変わらない。stripe_webhook.main()等と同じ依存注入パターンにより、テストから
    事前にデタッチ済み状態を仕込んだproviderを注入できる。
    """
    envelope = cloud_event.data if hasattr(cloud_event, "data") else cloud_event
    deps = (
        runtime_dependencies
        if runtime_dependencies is not None
        else get_budget_cap_auto_disable_runtime_dependencies()
    )
    billing_account_name = os.environ.get(
        "BILLING_ACCOUNT_NAME", _PLACEHOLDER_BILLING_ACCOUNT_NAME
    )

    try:
        alert = parse_budget_alert_pubsub_message(envelope)
    except BudgetAlertParseError as exc:
        logger.warning("budget_cap_auto_disable: 不正な形式のメッセージをスキップした: %s", exc)
        return BudgetCapAutoDisableResult(
            disabled=False, reason=f"メッセージ形式が不正なためスキップした: {exc}"
        )

    result = handle_budget_alert(
        alert,
        billing_account_name=billing_account_name,
        provider=deps["provider"],
    )
    logger.info("budget_cap_auto_disable: disabled=%s reason=%s", result.disabled, result.reason)
    return result


def _demo() -> None:
    demo_payload = {
        "budgetDisplayName": "forklift-pasha-budget",
        "alertThresholdExceeded": 1.0,
        "costAmount": 3000.0,
        "budgetAmount": 3000.0,
        "currencyCode": "JPY",
    }
    encoded = base64.b64encode(json.dumps(demo_payload).encode("utf-8")).decode("ascii")
    demo_cloud_event = {"message": {"data": encoded}}
    result = main(demo_cloud_event)
    print(f"disabled={result.disabled!r}, reason={result.reason!r}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    _demo()
