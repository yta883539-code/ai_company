#!/usr/bin/env python3
"""
billing-budget-cap-safeguard-design.md(aircon-pasha版)3節で設計した
`budget-cap-auto-disable`用Cloud Functionの実コード化(フェーズ433)。

位置づけ:
- Cloud Billing Budgets & alertsがPub/Subトピックへルーティングする予算アラート通知
  (Google公式ドキュメント記載のJSON形式: `budgetDisplayName`・`costAmount`・
  `budgetAmount`・`alertThresholdExceeded`等)を受信し、閾値到達率(`alertThresholdExceeded`)
  が100%(1.0)以上の場合にのみ、請求先アカウントをプロジェクトから自動的にデタッチして
  課金を強制停止する(design 3節)。
- 実Google Cloud Billing API呼び出しはruntime-dependency-switching-design.mdと同じ
  設計思想(`AIRCON_PASHA_BILLING_API_ENABLED`環境変数が`"1"`の場合のみ実クライアントを
  構築し、未設定時は常にInMemory実装にフォールバックする安全側設計)に従う想定だが、
  本フェーズでは実GCPプロジェクト自体が未作成(オーナー承認待ち)のため、実クライアント
  (`RealBillingAccountProvider`相当)は未実装のまま残し、`InMemoryBillingAccountProvider`
  による検証可能なロジックの実装のみを行う。
- 自動停止は請求先アカウントのデタッチであり、Firestoreデータ自体の削除は伴わない
  (design 3節)。本モジュールは「どの条件でデタッチを呼ぶか」の判定ロジックと、
  デタッチ呼び出しの記録のみを扱う。

設計の参照元: billing-budget-cap-safeguard-design.md(aircon-pasha版)
"""

from __future__ import annotations

import base64
import json
import logging
import os
from dataclasses import dataclass, field
from typing import Optional, Protocol

logger = logging.getLogger(__name__)

# 実Billing Budget作成後に確定する請求先アカウント名を読み込む環境変数名
# (deployment-runbook.mdステップ4-2(a)、フェーズ444でラッパーを実コード化)。
BILLING_ACCOUNT_NAME_ENV_VAR = "AIRCON_PASHA_BUDGET_CAP_BILLING_ACCOUNT_NAME"


# design 1節: 10業者 × 約1,732.5円(繁忙期対応プラン最悪ケース) × 3倍の安全マージン ≒ 約52,000円。
PROVISIONAL_MONTHLY_BUDGET_CAP_JPY = 52_000

# 閾値到達率がこの値以上の場合にのみ自動停止を発動する(design 3節: 100%到達時)。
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


# 実Cloud Billing API有効化の切り替え条件(runtime-dependency-switching-design.md 2節と
# 同じ命名規則・安全側設計: 未設定時は常にInMemory実装にフォールバックし、承認前の誤接続を防ぐ)。
BILLING_API_ENABLED_ENV_VAR = "AIRCON_PASHA_BILLING_API_ENABLED"

# RealBillingAccountProviderが操作対象を特定するための`projects/{project_id}`形式の文字列
# (Cloud Billing APIの`get_project_billing_info`/`update_project_billing_info`が要求する形式)。
# 実GCPプロジェクト作成(オーナー承認待ち)後に値が確定するため、本フェーズでは環境変数経由
# での注入のみ用意する。
GCP_PROJECT_NAME_ENV_VAR = "AIRCON_PASHA_GCP_PROJECT_NAME"


def _billing_api_enabled() -> bool:
    return os.environ.get(BILLING_API_ENABLED_ENV_VAR) == "1"


class RealBillingAccountProvider:
    """実Google Cloud Billing API(`google-cloud-billing`)を呼ぶ実装(フェーズ450で
    `RealBillingAccountProvider`相当として実コード化、deployment-runbook.mdステップ4-2(b))。

    `client`省略時のみ`google.cloud.billing_v1.CloudBillingClient()`を遅延importして構築する
    (importが発生するのは本クラスが実際に実クライアントで使われる場合のみであり、InMemory経路や
    本クラスのユニットテストでは発生しない。runtime-dependency-switching-design.md 2節の
    `google.cloud.firestore`遅延import方針と同じ思想)。

    `update_project_billing_info`へ渡す`project_billing_info`は、Cloud Billing APIクライアント
    (proto-plusベース)がメッセージ型の代わりに同じフィールド名のdictを受け付ける仕様に従い、
    `{"billing_account_name": ...}`という素のdictで組み立てる。これにより本クラス自体は
    `google.cloud.billing_v1`のメッセージ型をimportせずに済み、`client`を注入した状態でのテスト
    (`google-cloud-billing`未インストール環境でのCI実行を含む)が常に成立する。

    実GCPプロジェクト未作成のため、本実装はGoogle Cloud Billing API公開ドキュメント記載の
    インターフェース仕様に基づくのみで実APIに対しては未検証(design「未確定・今後の課題」節に
    明記、本ファイルのテストはフェイククライアントによるI/F適合確認に限る)。"""

    def __init__(self, *, project_name: str, client=None) -> None:
        self._project_name = project_name
        if client is not None:
            self._client = client
        else:
            from google.cloud import billing_v1  # 実利用時のみimport(上記docstring参照)

            self._client = billing_v1.CloudBillingClient()

    def is_billing_account_disabled(self, billing_account_name: str) -> bool:
        info = self._client.get_project_billing_info(name=self._project_name)
        # 実際に紐づいている請求先アカウントが呼び出し元の想定と異なる場合も、
        # (この請求先アカウントとしては)デタッチ済みとみなす
        # (handle_budget_alert()の重複配信ガードと同じ安全側判断)。
        return (not info.billing_enabled) or (info.billing_account_name != billing_account_name)

    def disable_billing_account(self, billing_account_name: str) -> None:
        del billing_account_name  # Billing APIはプロジェクト単位でのデタッチのみを提供する
        self._client.update_project_billing_info(
            name=self._project_name,
            project_billing_info={"billing_account_name": ""},
        )


@dataclass(frozen=True)
class BudgetCapAutoDisableResult:
    disabled: bool
    reason: str


def handle_budget_alert(
    alert: BudgetAlert,
    *,
    billing_account_name: str,
    provider: BillingAccountProvider,
    expected_budget_display_name: str = "aircon-pasha-budget",
) -> BudgetCapAutoDisableResult:
    """design 3〜4節の判定ロジック本体。50%・90%通知はオーナーへのメール通知
    (Cloud Billing Budgets & alerts自体の機能、design 2節)に任せ、本関数は
    100%到達時の自動停止のみを扱う(design 1節の約52,000円という暫定上限は
    `budget_amount`としてBudget作成時に設定される前提で、本関数の判定対象外)。

    Cloud Billing Budgets & alertsは同一プロジェクト内の複数Budgetを同一Pub/Subトピックへ
    ルーティングできるため(Google公式ドキュメントが明示する構成)、`alert.budget_display_name`
    が本venture用に作成したBudget(既定値`aircon-pasha-budget`)と一致する場合のみ判定・自動
    停止処理を行う。一致しない場合は、プロジェクト内の他Budget(他venture用等)のアラートが
    同じトピック経由で届いた可能性があるとみなし、デタッチを呼ばずにスキップする(フェーズ435)。"""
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


def get_budget_cap_auto_disable_runtime_dependencies() -> dict:
    """main(cloud_event, ...)に渡す依存関係一式を組み立てるファクトリ(フェーズ444、
    deployment-runbook.mdステップ4-2で未着手として記載されていた(a)Pub/Subエントリポイント
    のラッパーに対応する最初の配線。stripe_webhook.get_stripe_runtime_dependencies()・
    cloud_function_webhook.pyの同種ファクトリと同じ切り替え方針)。

    - provider: `RealBillingAccountProvider`(フェーズ450で実コード化、deployment-runbook.md
      同ステップ(b))は、環境変数`AIRCON_PASHA_BILLING_API_ENABLED`が`"1"`かつ
      `AIRCON_PASHA_GCP_PROJECT_NAME`が設定されている場合のみ構築する
      (runtime-dependency-switching-design.md 2節と同じ安全側設計)。実GCPプロジェクト自体が
      未作成(オーナー承認待ち、pending-approval.md参照)の現状ではいずれの環境変数も未設定の
      ため、本番相当の呼び出しでも従来通り`InMemoryBillingAccountProvider()`にフォールバック
      する。プロセス起動ごとに初期化されるため、実Cloud Functions環境ではInMemory経路で
      デタッチ済みフラグが呼び出しをまたいで保持されない(他ventureの同種ファクトリと同じ
      既知の限界、Real経路では該当しない)。
    - billing_account_name: 環境変数`BILLING_ACCOUNT_NAME_ENV_VAR`から取得する。実Billing
      Budget作成時に確定する値のため、未設定時は空文字列のまま返す(main()側で空の場合は
      デタッチを呼ばずログのみ出す安全側動作)。
    """
    if _billing_api_enabled():
        project_name = os.environ.get(GCP_PROJECT_NAME_ENV_VAR, "")
        if project_name:
            return {
                "provider": RealBillingAccountProvider(project_name=project_name),
                "billing_account_name": os.environ.get(BILLING_ACCOUNT_NAME_ENV_VAR, ""),
            }
        logger.warning(
            "%sが1だが%sが未設定のため、RealBillingAccountProviderへの切り替えをスキップし"
            "InMemory実装にフォールバックした",
            BILLING_API_ENABLED_ENV_VAR,
            GCP_PROJECT_NAME_ENV_VAR,
        )
    return {
        "provider": InMemoryBillingAccountProvider(),
        "billing_account_name": os.environ.get(BILLING_ACCOUNT_NAME_ENV_VAR, ""),
    }


def main(
    cloud_event, *, runtime_dependencies: Optional[dict] = None
) -> Optional[BudgetCapAutoDisableResult]:
    """Pub/SubトリガーのCloud Functions (2nd gen)エントリポイント
    (`functions_framework.cloud_event`想定、deployment-runbook.mdステップ4-2(a)で
    未着手として残っていたラッパー、フェーズ444で実コード化)。

    tech-stack.md(コンポーネント2)が確定済みのGCP Cloud Functions (Python) 2nd gen
    (Cloud Run functions)構成では、Pub/Subトリガーは`@functions_framework.cloud_event`
    で受けるCloudEvent 1個(`cloud_event`)が引数となり、1st gen(Background Functions)の
    `main(event, context)`形式とは異なる。フェーズ444が当初記していた「`main(event,
    context)`」という表記は、forklift-pasha・event-komiguai-pasha側で既に発見・是正
    済みの1st gen/2nd gen形式の混同であり、本フェーズで同種の是正を行った。

    `cloud_event.data`がPub/SubのMessagePublishedData形式(`{"message": {"data":
    "<base64>", ...}, "subscription": "..."}`)を満たす前提で、
    `parse_budget_alert_pubsub_message()`にそのまま渡す。テスト・ローカル実行時は
    `cloud_event`に`.data`属性を持つオブジェクトの代わりに同形式のdictを直接渡せるよう、
    `.data`属性が無い場合は`cloud_event`自体をenvelopeとして扱う。

    billing_account_name未設定(環境変数未設定、Billing Budget未作成)の場合は、
    billing-budget-cap-safeguard-design.md「未確定・今後の課題」記載の通り実デプロイ前の
    状態のため、デタッチを呼ばずログ出力のみで終える(安全側: 空文字列を実Billing APIに
    渡して予期しないエラーを起こさないようにする)。

    不正な形式のメッセージ(`BudgetAlertParseError`)は、Pub/Subへの再配信要求(例外の
    再スロー)を行わず警告ログのみ出力して正常終了する(forklift-pasha版main()と同じ
    再配信ループ防止の設計)。

    `runtime_dependencies`省略時は`get_budget_cap_auto_disable_runtime_dependencies()`の
    戻り値(呼び出しごとに新規のInMemory実装)を使うため、実Cloud Functions環境・既存呼び出し
    元の挙動は変わらない。テストから事前にデタッチ済み状態を仕込んだproviderを注入できる。
    """
    envelope = cloud_event.data if hasattr(cloud_event, "data") else cloud_event
    deps = (
        runtime_dependencies
        if runtime_dependencies is not None
        else get_budget_cap_auto_disable_runtime_dependencies()
    )
    billing_account_name = deps["billing_account_name"]

    if not billing_account_name:
        logger.warning(
            "環境変数%sが未設定のため、budget-cap-auto-disableの判定をスキップした"
            "(Billing Budget未作成・実デプロイ前の状態を想定)",
            BILLING_ACCOUNT_NAME_ENV_VAR,
        )
        return None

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
    logger.info(
        "budget-cap-auto-disable判定結果: disabled=%s reason=%s",
        result.disabled,
        result.reason,
    )
    return result
