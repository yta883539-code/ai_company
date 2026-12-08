#!/usr/bin/env python3
"""
billing-budget-cap-safeguard-design.md(event-komiguai-pasha版)3節で設計した
`budget-cap-auto-disable`用Cloud Functionの実コード化(フェーズ163)。

位置づけ:
- Cloud Billing Budgets & alertsがPub/Subトピックへルーティングする予算アラート通知
  (Google公式ドキュメント記載のJSON形式: `budgetDisplayName`・`costAmount`・
  `budgetAmount`・`alertThresholdExceeded`等)を受信し、閾値到達率(`alertThresholdExceeded`)
  が100%(1.0)以上の場合にのみ、請求先アカウントをプロジェクトから自動的にデタッチして
  課金を強制停止する(design 3節)。他6venture(aircon-pasha・course-set-pasha・
  forklift-pasha・kura-pasha・oshien-pasha・line-reservation-ai)のbudget_cap_auto_
  disable.pyと同一の判定ロジックを本venture向けに横展開する。
- 実Google Cloud Billing API呼び出しはruntime-dependency-switching-design.mdと同じ
  設計思想(環境変数が明示的に有効化された場合のみ実クライアントを構築し、未設定時は
  常にInMemory実装にフォールバックする安全側設計)に従う想定だが、本フェーズでは実GCP
  プロジェクト自体が未作成(オーナー承認待ち)のため、実クライアント
  (`RealBillingAccountProvider`相当)は未実装のまま残し、`InMemoryBillingAccountProvider`
  による検証可能なロジックの実装のみを行う。
- 自動停止は請求先アカウントのデタッチであり、Firestoreデータ自体の削除は伴わない
  (design 3節)。本モジュールは「どの条件でデタッチを呼ぶか」の判定ロジックと、
  デタッチ呼び出しの記録のみを扱う。
- フェーズ164: aircon-pashaフェーズ435・line-reservation-aiフェーズ続き432が発見・是正した、
  `handle_budget_alert()`がPub/Subアラートの`budget_display_name`を一度も検証していない
  設計上の欠落(同一Pub/Subトピックを他Budgetと共有した場合に誤って他venture用請求先
  アカウントをデタッチしうる)が、本venture側の同名モジュールにも同様に存在することを
  確認し、同じ修正(`expected_budget_display_name`引数追加)を横展開した。
- フェーズ180: 7venture共通の最頻出の次回候補であった(b)実Google Cloud Billing APIを呼ぶ
  `RealBillingAccountProvider`相当を、aircon-pashaフェーズ450で確立済みのパターン
  (`BillingAccountProvider`プロトコル準拠のI/F適合スケルトン、フェイククライアント注入に
  よるユニットテスト、`google-cloud-billing`未インストールの本実行環境でも実行可能)を
  本venture向けに横展開して実コード化した。環境変数`EVENT_KOMIGUAI_PASHA_BILLING_API_ENABLED`・
  `EVENT_KOMIGUAI_PASHA_GCP_PROJECT_NAME`による切り替えを
  `get_budget_cap_auto_disable_runtime_dependencies()`に追加し、いずれか未設定時は従来通り
  `InMemoryBillingAccountProvider`にフォールバックする安全側設計とした(runtime-dependency-
  switching-design.mdと同じ方針)。実GCPプロジェクト自体は依然未作成のため、実APIに対しては
  未検証のまま残る(本docstring・deployment-runbook.mdに明記)。

設計の参照元: billing-budget-cap-safeguard-design.md(event-komiguai-pasha版)
"""

from __future__ import annotations

import base64
import json
import logging
import os
from dataclasses import dataclass, field
from typing import Optional, Protocol

logger = logging.getLogger(__name__)


# design「提案」節: 他6venture(月極め継続課金)と同水準の暫定予算額、月間500円。
PROVISIONAL_MONTHLY_BUDGET_CAP_JPY = 500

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
BILLING_API_ENABLED_ENV_VAR = "EVENT_KOMIGUAI_PASHA_BILLING_API_ENABLED"

# RealBillingAccountProviderが操作対象を特定するための`projects/{project_id}`形式の文字列
# (Cloud Billing APIの`get_project_billing_info`/`update_project_billing_info`が要求する形式)。
# 実GCPプロジェクト作成(オーナー承認待ち)後に値が確定するため、本フェーズでは環境変数経由
# での注入のみ用意する。
GCP_PROJECT_NAME_ENV_VAR = "EVENT_KOMIGUAI_PASHA_GCP_PROJECT_NAME"


def _billing_api_enabled() -> bool:
    return os.environ.get(BILLING_API_ENABLED_ENV_VAR) == "1"


class RealBillingAccountProvider:
    """実Google Cloud Billing API(`google-cloud-billing`)を呼ぶ実装(フェーズ180で
    aircon-pashaフェーズ450の実装を横展開して実コード化)。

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
    expected_budget_display_name: str = "event-komiguai-pasha-budget",
) -> BudgetCapAutoDisableResult:
    """design 3節の判定ロジック本体。50%・90%通知はオーナーへのメール通知
    (Cloud Billing Budgets & alerts自体の機能)に任せ、本関数は100%到達時の
    自動停止のみを扱う(design「提案」節の月間500円という暫定上限は
    `budget_amount`としてBudget作成時に設定される前提で、本関数の判定対象外)。

    Cloud Billing Budgets & alertsは同一プロジェクト内の複数Budgetを同一Pub/Subトピックへ
    ルーティングできるため(Google公式ドキュメントが明示する構成)、`alert.budget_display_name`
    が本venture用に作成したBudget(既定値`event-komiguai-pasha-budget`)と一致する場合のみ
    判定・自動停止処理を行う。一致しない場合は、プロジェクト内の他Budget(他venture用等)の
    アラートが同じトピック経由で届いた可能性があるとみなし、デタッチを呼ばずにスキップする
    (aircon-pashaフェーズ435で発見・是正された設計上の欠落〈同一Pub/Subトピックを他Budgetと
    共有した場合に誤って他venture用請求先アカウントをデタッチしうる〉を本venture側の同名
    モジュールにも横展開、フェーズ164)。"""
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


# 実請求先アカウント名は実GCPプロジェクト作成後に確定する(オーナー承認待ち)。
# 確定前の検証実行時はこのplaceholder値を使う(他6venture横展開分と同じ考え方)。
_PLACEHOLDER_BILLING_ACCOUNT_NAME = "billingAccounts/<請求先アカウントID未確定>"


def get_budget_cap_auto_disable_runtime_dependencies() -> dict:
    """main()が使う依存の既定値を組み立てる。

    実Google Cloud Billing API接続(`RealBillingAccountProvider`、フェーズ180でaircon-pasha
    フェーズ450の実装を横展開)は、環境変数`EVENT_KOMIGUAI_PASHA_BILLING_API_ENABLED`が`"1"`
    かつ`EVENT_KOMIGUAI_PASHA_GCP_PROJECT_NAME`が設定されている場合のみ構築する
    (runtime-dependency-switching-design.md 2節と同じ安全側設計)。実GCPプロジェクト自体が
    未作成(オーナー承認待ち、pending-approval.md参照)の現状ではいずれの環境変数も未設定の
    ため、本番相当の呼び出しでも従来通り`InMemoryBillingAccountProvider()`にフォールバック
    する。承認・実接続後は、該当の2環境変数を設定するだけで`main()`・`handle_budget_alert()`
    双方を変更せずに接続できる。
    """
    if _billing_api_enabled():
        project_name = os.environ.get(GCP_PROJECT_NAME_ENV_VAR, "")
        if project_name:
            return {"provider": RealBillingAccountProvider(project_name=project_name)}
        logger.warning(
            "%sが1だが%sが未設定のため、RealBillingAccountProviderへの切り替えをスキップし"
            "InMemory実装にフォールバックした",
            BILLING_API_ENABLED_ENV_VAR,
            GCP_PROJECT_NAME_ENV_VAR,
        )
    return {"provider": InMemoryBillingAccountProvider()}


def main(cloud_event, *, runtime_dependencies: Optional[dict] = None) -> BudgetCapAutoDisableResult:
    """Pub/SubトリガーのCloud Functions (2nd gen)エントリポイント
    (`functions_framework.cloud_event`想定、フェーズ172次回候補(2)に対応して実コード化)。

    tech-stack.md(コンポーネント2)が確定済みのGCP Cloud Run functions(2nd gen)
    構成では、Pub/Subトリガーは`@functions_framework.cloud_event`で受けるCloudEvent
    1個(`cloud_event`)が引数となり、1st gen(Background Functions)の`main(event,
    context)`形式とは異なる。deployment-runbook.mdステップ4が本関数の名称として記して
    いた「Pub/Sub用の`main(cloud_event)`形式ラッパー(未実装)」という記載を、本フェーズの
    実コード化により解消する(他5venture・forklift-pashaで確立済みの同パターンを横展開)。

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
    メッセージのPub/Sub再試行ループを防ぐ)。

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
        "budgetDisplayName": "event-komiguai-pasha-budget",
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
