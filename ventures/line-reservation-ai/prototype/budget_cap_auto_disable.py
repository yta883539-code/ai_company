#!/usr/bin/env python3
"""
billing-budget-cap-safeguard-design.md(line-reservation-ai版)2節で設計した
`budget-cap-auto-disable`用Cloud Functionの実コード化(フェーズ続き430)。
フェーズ続き431で、aircon-pashaフェーズ434と同じPub/Subのat-least-once配信
重複対策(デタッチ済み請求先アカウントへの再デタッチ防止)を横展開した。
フェーズ続き432で、aircon-pashaフェーズ435と同じbudget_display_name検証
(同一Pub/Subトピックを他Budgetと共有した場合の誤デタッチ防止)を横展開した。
フェーズ続き442で、forklift-pashaフェーズ293・course-set-pashaフェーズ435と同じ
Pub/Subトリガー用`main(cloud_event, *, runtime_dependencies=None)`エントリポイントの
ラッパーが本ファイルに未実装のまま残っていたことを発見し、横展開して追加した
(判定ロジック本体`handle_budget_alert()`はフェーズ続き430〜432で実コード化済みだったが、
実Cloud Functionsとしてデプロイ可能にする薄い配線が本venture分だけ欠落していた)。

位置づけ:
- Cloud Billing Budgets & alertsがPub/Subトピックへルーティングする予算アラート通知
  (Google公式ドキュメント記載のJSON形式: `budgetDisplayName`・`costAmount`・
  `budgetAmount`・`alertThresholdExceeded`等)を受信し、閾値到達率(`alertThresholdExceeded`)
  が100%(1.0)以上の場合にのみ、請求先アカウントをプロジェクトから自動的にデタッチして
  課金を強制停止する(design 2節)。
- 実Google Cloud Billing API呼び出しはruntime-dependency-switching-design.mdと同じ
  設計思想(本番用の環境変数が立っている場合のみ実クライアントを構築し、未設定時は
  常にInMemory実装にフォールバックする安全側設計)に従う想定だが、本フェーズでは実GCP
  プロジェクト自体が未作成(オーナー承認待ち、launch-readiness-checklist.md承認待ち
  事項4)のため、実クライアント(`RealBillingAccountProvider`相当)は未実装のまま残し、
  `InMemoryBillingAccountProvider`による検証可能なロジックの実装のみを行う
  (aircon-pashaフェーズ433と同じ横展開パターン)。
- 自動停止は請求先アカウントのデタッチであり、Firestoreデータ自体の削除は伴わない
  (design 2節)。本モジュールは「どの条件でデタッチを呼ぶか」の判定ロジックと、
  デタッチ呼び出しの記録のみを扱う。

設計の参照元: billing-budget-cap-safeguard-design.md(line-reservation-ai版)
"""

from __future__ import annotations

import base64
import json
import logging
import os
from dataclasses import dataclass, field
from typing import Optional, Protocol

logger = logging.getLogger(__name__)


# design 1節: unit-economics-estimate.mdの最悪ケース試算(1店舗あたり月間0.1〜2.6円程度)に
# 対して十分な安全マージンを持つ値として、design本文が例示する月間500円を暫定閾値とする。
PROVISIONAL_MONTHLY_BUDGET_CAP_JPY = 500

# 閾値到達率がこの値以上の場合にのみ自動停止を発動する(design 2節: 100%到達時)。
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
    (runtime-dependency-switching-design.mdと同じ切り替え方針、design「未確定・今後の課題」節)。"""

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
    expected_budget_display_name: str = "line-reservation-ai-budget",
) -> BudgetCapAutoDisableResult:
    """design 2〜3節の判定ロジック本体。50%・90%通知はオーナーへのメール通知
    (Cloud Billing Budgets & alerts自体の機能、design本文)に任せ、本関数は
    100%到達時の自動停止のみを扱う(design本文が示す月間500円という暫定上限は
    `budget_amount`としてBudget作成時に設定される前提で、本関数の判定対象外)。

    Cloud Billing Budgets & alertsは同一プロジェクト内の複数Budgetを同一Pub/Subトピックへ
    ルーティングできるため(Google公式ドキュメントが明示する構成)、`alert.budget_display_name`
    が本venture用に作成したBudget(既定値`line-reservation-ai-budget`)と一致する場合のみ判定・
    自動停止処理を行う。一致しない場合は、プロジェクト内の他Budget(他venture用等)のアラートが
    同じトピック経由で届いた可能性があるとみなし、デタッチを呼ばずにスキップする
    (aircon-pashaフェーズ435と同じ横展開パターン、フェーズ続き432)。"""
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
# launch-readiness-checklist.md承認待ち事項4)。確定前の検証実行時はこのplaceholder値を
# 使う(forklift-pasha版budget_cap_auto_disable.pyの`_PLACEHOLDER_BILLING_ACCOUNT_NAME`と
# 同じ考え方)。
_PLACEHOLDER_BILLING_ACCOUNT_NAME = "billingAccounts/<請求先アカウントID未確定>"


def get_budget_cap_auto_disable_runtime_dependencies() -> dict:
    """main()が使う依存の既定値を組み立てる(フェーズ続き442)。

    実Google Cloud Billing API接続(`RealBillingAccountProvider`相当)は実GCPプロジェクト
    作成・Blazeプランへのアップグレード(オーナー承認待ち)後でなければ構築できないため、
    現時点では検証用の`InMemoryBillingAccountProvider()`を返す(forklift-pasha版と同じ
    安全側設計)。承認・実接続後は、この関数の中身を実クライアントを返すように差し替える
    だけで`main()`・`handle_budget_alert()`双方を変更せずに接続できる。
    """
    return {"provider": InMemoryBillingAccountProvider()}


def main(cloud_event, *, runtime_dependencies: Optional[dict] = None) -> BudgetCapAutoDisableResult:
    """Pub/SubトリガーのCloud Functions (2nd gen)エントリポイント
    (`functions_framework.cloud_event`想定、フェーズ続き442)。

    tech-stack.mdが確定済みのGCP Cloud Functions (Python) 2nd gen(Cloud Run functions)
    構成では、Pub/Subトリガーは`@functions_framework.cloud_event`で受けるCloudEvent 1個
    (`cloud_event`)が引数となり、本venture他関数(HTTPトリガー、`main(request)`形式)とは
    異なる。`cloud_event.data`がPub/SubのMessagePublishedData形式(`{"message": {"data":
    "<base64>", ...}, "subscription": "..."}`)を満たす前提で、
    `parse_budget_alert_pubsub_message()`にそのまま渡す。テスト・ローカル実行時は
    `cloud_event`に`.data`属性を持つオブジェクトの代わりに同形式のdictを直接渡せるよう、
    `.data`属性が無い場合は`cloud_event`自体をenvelopeとして扱う(forklift-pasha版
    `main()`と同じ構成)。

    `billing_account_name`は環境変数`BILLING_ACCOUNT_NAME`から取得する(実GCPプロジェクト
    作成時に請求先アカウント名が確定する想定、未設定時は`_PLACEHOLDER_BILLING_ACCOUNT_NAME`
    にフォールバックする検証用の暫定値)。

    不正な形式のメッセージ(`BudgetAlertParseError`)は、Pub/Subへの再配信要求(例外の
    再スロー)を行わず警告ログのみ出力して正常終了する(再配信されても同じ理由で失敗する
    メッセージのPub/Sub再試行ループを防ぐ)。

    `runtime_dependencies`省略時は`get_budget_cap_auto_disable_runtime_dependencies()`の
    戻り値(呼び出しごとに新規のInMemory実装)を使うため、実Cloud Functions環境・既存呼び出し
    元の挙動は変わらない。checkout_session.main()等と同じ依存注入パターンにより、テストから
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
        "budgetDisplayName": "line-reservation-ai-budget",
        "alertThresholdExceeded": 1.0,
        "costAmount": 500.0,
        "budgetAmount": 500.0,
        "currencyCode": "JPY",
    }
    encoded = base64.b64encode(json.dumps(demo_payload).encode("utf-8")).decode("ascii")
    demo_cloud_event = {"message": {"data": encoded}}
    result = main(demo_cloud_event)
    print(f"disabled={result.disabled!r}, reason={result.reason!r}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    _demo()
