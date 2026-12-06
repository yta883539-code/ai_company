#!/usr/bin/env python3
"""
result-display-page-generation-request-design.md(フェーズ102)2節で設計された基本形
(月額フリーパス`fan_pass`のみを正として扱う暫定版)に、one-time-plan-access-token-design.md
(フェーズ104)4節で設計された都度プラン(`one_time_pass`)側の403(`already_consumed`)・
404(`expiresAt`超過時は`unknown_access_token`と同一に扱う)分岐を統合し、
`receive_generation_request()`を新規実コード化したもの(フェーズ107、フェーズ106次回候補(1)
に対応)。

位置づけ:
- フェーズ102のdesignは「都度プラン対応は次回候補」として月額フリーパスのみの暫定実装に
  留めており、フェーズ104のdesignも「具体的な分岐コード(isinstance相当の判定か、
  PassLookupResultにplan_typeフィールドを持たせるか)は次回以降のプロトタイプ実コード化時に
  確定する」としていた(いずれも未着手)。本モジュールでは、access_tokenを
  `fan_pass_store`→`one_time_pass_store`の順で問い合わせ、最初に見つかったストアの種別で
  分岐する方式を採用した(`CombinedPassLookupProtocol`〈checkout_result_page_handler.py〉は
  Checkout SessionのmodeフィールドというStripe側の情報を前提にしており、本関数は
  access_tokenのみを受け取るため同じ仕組みは使えない)。
- 実LLM呼び出し・実Firestore接続はいずれもオーナー承認待ちの範囲(pending-approval.md参照)
  のため、本モジュールでもProtocol/Callableで差し替え可能にし、検証用の偽実装のみ用意する
  (checkout_result_page_handler.pyと同じ考え方)。
- フェーズ111: llm-generation-failure-handling-design.mdで確定した、llm_client.generate()が
  例外を投げた場合(タイムアウト・Structured Outputs不整合等をまとめて「技術的失敗」として
  扱う)の502 llm_generation_failed分岐を追加。リトライは行わず1回で打ち切り、fan_passは
  generation_log.record()を、one_time_passはmark_consumed()をいずれも呼ばないことで、
  失敗時に月次カウント・都度プランの1回分のいずれも消費させない。
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional, Protocol

from fan_pass_store import FanPass, InMemoryFanPassStore
from one_time_pass_store import OneTimePass, InMemoryOneTimePassStore


class _FanPassAccessTokenLookupProtocol(Protocol):
    def get_by_access_token(self, access_token: str) -> "FanPass | None": ...


class _OneTimePassAccessTokenLookupProtocol(Protocol):
    def get_by_access_token(self, access_token: str) -> "OneTimePass | None": ...

    def mark_consumed(self, internal_id: str, *, consumed_at: int) -> None: ...


class LlmGenerationClientProtocol(Protocol):
    def generate(self, raw_input: dict) -> dict:
        """schema/output.schema.json形式のレスポンス本体(status分岐込み)を返す。
        本フェーズではProtocolの入出力形だけを確定し、リトライ・エラーハンドリングの詳細は
        llm-quality-verification-plan.md側の既存論点として引き続き未設計のままとする
        (result-display-page-generation-request-design.md 4節)。"""
        ...


class GenerationLogProtocol(Protocol):
    def record(self, internal_id: str) -> None:
        """generation-count-design.md 2節。月額フリーパスのケースのみ呼び出す
        (都度プランは1回使用後に失効するため、月次カウントの対象外)。"""
        ...


@dataclass(frozen=True)
class GenerationHttpResult:
    status_code: int
    output: Optional[dict] = None
    error: Optional[str] = None


# llm-generation-failure-handling-design.md(フェーズ111)で確定した技術的失敗の扱い。
# llm_client.generate()が例外を投げた場合(タイムアウト・Structured Outputs不整合等の
# パース失敗を区別せず、いずれも同一の失敗として扱う)、本関数内でリトライはせず1回で
# 打ち切り、502 llm_generation_failedとして呼び出し元に返す。
_LLM_GENERATION_FAILED_STATUS_CODE = 502
_LLM_GENERATION_FAILED_ERROR = "llm_generation_failed"


def receive_generation_request(
    fan_pass_store: _FanPassAccessTokenLookupProtocol,
    one_time_pass_store: _OneTimePassAccessTokenLookupProtocol,
    generation_log: GenerationLogProtocol,
    llm_client: LlmGenerationClientProtocol,
    access_token: Optional[str],
    raw_input: dict,
    *,
    now: int,
) -> GenerationHttpResult:
    """result-display-page-generation-request-design.md 2節(基本形)・
    one-time-plan-access-token-design.md 4節(都度プランの403/404分岐)を統合した処理順序。

    `now`は`consumedAt`書き込み時刻・`expiresAt`判定基準時刻として呼び出し元が明示的に渡す
    (fan_pass_store.pyの`event_time`引数と同じ、`time.time()`呼び出し自体は本モジュールの
    責務外とする方針を踏襲)。
    """

    if access_token is None or not access_token.strip():
        return GenerationHttpResult(status_code=400, error="missing_access_token")

    fan_pass = fan_pass_store.get_by_access_token(access_token)
    if fan_pass is not None:
        if fan_pass.subscription_status == "canceled":
            return GenerationHttpResult(status_code=403, error="subscription_canceled")

        try:
            output = llm_client.generate(raw_input)
        except Exception:
            # 失敗時はgeneration_log.record()を呼ばない(月次カウントを消費させない)。
            return GenerationHttpResult(
                status_code=_LLM_GENERATION_FAILED_STATUS_CODE,
                error=_LLM_GENERATION_FAILED_ERROR,
            )
        generation_log.record(fan_pass.internal_id)
        return GenerationHttpResult(status_code=200, output=output)

    one_time_pass = one_time_pass_store.get_by_access_token(access_token)
    if one_time_pass is not None:
        # design.md 4節の順序どおり、expiresAt超過はconsumedAtの状態によらず404として扱う
        # (期限切れと「そもそも存在しない」を呼び出し側から区別させないため、consumedAtの
        # 判定より先に判定する)。
        if now >= one_time_pass.expires_at:
            return GenerationHttpResult(status_code=404, error="unknown_access_token")
        if one_time_pass.consumed_at is not None:
            return GenerationHttpResult(status_code=403, error="already_consumed")

        try:
            output = llm_client.generate(raw_input)
        except Exception:
            # 失敗時はmark_consumed()を呼ばない(都度プランの1回分を消費させない。
            # 同一access_tokenで再送信すれば追加決済なしに再試行できる)。
            return GenerationHttpResult(
                status_code=_LLM_GENERATION_FAILED_STATUS_CODE,
                error=_LLM_GENERATION_FAILED_ERROR,
            )
        # design.md 4節: 「生成成功を確認してから消費済みにする」順序を厳守する
        # (LLM呼び出し成功確認後にのみmark_consumed()を呼ぶ)。
        one_time_pass_store.mark_consumed(one_time_pass.internal_id, consumed_at=now)
        return GenerationHttpResult(status_code=200, output=output)

    return GenerationHttpResult(status_code=404, error="unknown_access_token")


class _InMemoryGenerationLog:
    """検証用の`GenerationLogProtocol`実装(実Firestore接続はオーナー承認待ち、
    pending-approval.md参照)。stripe_webhook.pyのInMemoryFanPassStore同様、
    呼び出しごとに新規作成する前提の使い捨てインスタンス。"""

    def __init__(self) -> None:
        self._recorded: list[str] = []

    def record(self, internal_id: str) -> None:
        self._recorded.append(internal_id)


class _StubLlmGenerationClient:
    """検証用の`LlmGenerationClientProtocol`実装。実LLM API呼び出しはオーナー承認待ち
    (pending-approval.md参照)のため、固定のスタブ応答のみを返す。"""

    def generate(self, raw_input: dict) -> dict:
        return {"status": "ok", "itinerary_draft": "stub"}


def get_generation_runtime_dependencies() -> dict:
    """functions_framework実行時に注入する依存一式。

    stripe_webhook.get_stripe_runtime_dependencies()と同じ考え方で、実Firestore接続・
    実LLM API接続のいずれもオーナー承認待ち(pending-approval.md参照)のため、検証用の
    インメモリ実装・スタブのみを返す。"""
    return {
        "fan_pass_store": InMemoryFanPassStore(),
        "one_time_pass_store": InMemoryOneTimePassStore(),
        "generation_log": _InMemoryGenerationLog(),
        "llm_client": _StubLlmGenerationClient(),
    }


def main(request, *, runtime_dependencies: Optional[dict] = None):
    """Cloud Run functionsのHTTPエントリポイント(`functions_framework`想定)。

    result-display-page-generation-request-design.md 2節で設計された
    `receive_generation_request()`は実装済み(フェーズ107・111)だったが、実リクエスト
    オブジェクトからの入力取り出し配線(本関数)のみが未着手のまま残っていた
    (README.mdフェーズ194次回候補(1)対応、stripe_webhook.main()と対称の構成)。

    `access_token`・`raw_input`はcheckout_session.main()のPOSTボディ(JSON)対応
    (checkout-session-cloud-function-entry-point-design.md 4節)と同じ形で、
    `request.get_json(silent=True)`から取り出す(`get_json`を持たないリクエストスタブ
    〈既存テスト〉ではNoneのまま空dict扱いにフォールバックする)。`now`は
    `time.time()`をここで呼び出し、`receive_generation_request()`へ明示的に渡す
    (fan_pass_store.pyの`event_time`引数と同じ、時刻取得自体は呼び出し元の責務とする
    既存方針を踏襲)。

    `runtime_dependencies`省略時は`get_generation_runtime_dependencies()`の戻り値
    (呼び出しごとに新規のインメモリ実装)を使うため、事前に紐付け済みの依存一式を
    テスト・簡易ローカルサーバーから注入できるようにしてある。
    """
    get_json = getattr(request, "get_json", None)
    json_body = get_json(silent=True) if callable(get_json) else None
    if not isinstance(json_body, dict):
        json_body = {}

    access_token = json_body.get("access_token")
    raw_input = json_body.get("raw_input")
    if not isinstance(raw_input, dict):
        raw_input = {}

    result = receive_generation_request(
        **(runtime_dependencies if runtime_dependencies is not None else get_generation_runtime_dependencies()),
        access_token=access_token,
        raw_input=raw_input,
        now=int(time.time()),
    )

    if result.status_code == 200:
        return (result.output or {}), result.status_code
    return {"error": result.error}, result.status_code
