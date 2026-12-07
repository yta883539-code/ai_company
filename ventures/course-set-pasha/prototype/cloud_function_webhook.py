#!/usr/bin/env python3
"""
webhook-processing-flow-design.mdで設計した、Webhook受信〜LLM呼び出し〜返信の
バックエンド処理フローを実行可能なコードに落とし込んだもの。

位置づけ:
- 実際のGCPプロジェクト作成・Cloud Functionsのデプロイ、実LLM API・LINE Messaging API
  への接続は「アカウント作成」「支払い」に該当し、引き続きオーナー承認待ち
  (pending-approval.md参照)。本モジュールはそれとは別に、「受信したメモをどう解釈し、
  どのタイミングで何を検証し、どう返信文を組み立てるか」という処理ロジック自体を
  実クラウド接続なしで検証可能にしたもの(line-reservation-aiのengine.py・
  cloud_function_webhook.pyと同じ位置づけ)。
- LLM呼び出し(llm_call)・LINE返信送信(reply_client)はいずれも差し替え可能なProtocolとし、
  承認後は実クライアントに差し替えるだけで動作させられるように設計している。

設計の参照元: webhook-processing-flow-design.md
"""

from __future__ import annotations

import json
import logging
import os
import random
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Protocol

_logger = logging.getLogger(__name__)

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "schema"))

from history_export import history_rows_to_csv_text  # noqa: E402
from post_generation_checks import (  # noqa: E402
    LENGTH_LIMIT_ERROR_PREFIX,
    check_soft_length_threshold_for_monitoring,
    run_all_checks,
)
from user_id_linking import (  # noqa: E402
    LinkingCodePurgeThrottle,
    LinkingCodeStoreProtocol,
    RandomChoiceSource,
    delete_pending_links_for_user,
    is_linking_code_reissue_trigger,
    issue_linking_code_on_follow,
    reissue_linking_code,
    render_linking_code_reissue_message,
)
from validate_test_cases import (  # noqa: E402
    SCHEMA,
    validate_against_schema,
    validate_cross_field_rules,
)
from trial_end_scheduler import (  # noqa: E402
    LIFF_URL_PLACEHOLDER,
    TRIAL_GENERATION_LIMIT,
    LinePushClient,
    LinePushDeliveryError,
    format_trial_end_notification_message,
)
from application_form_submission_flow import (  # noqa: E402
    UserProfileStoreProtocol,
)
from deletion_candidate_final_confirmation import (  # noqa: E402
    DeletionConfirmationUnreachableAtStoreProtocol,
    clear_deletion_confirmation_unreachable_at,
)
from owner_faq_router import (  # noqa: E402
    is_owner_faq_menu_trigger,
    match_owner_faq_item_code,
    render_owner_faq_answer_message,
    render_owner_faq_menu_message,
)
from chatbot_intent_router import (  # noqa: E402
    OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT,
    append_faq_followup_hint,
    route_chatbot_intent,
)


# ---------------------------------------------------------------------------
# 生成一時停止(trial-end-notification-design.md 4節、README.mdフェーズ114)
# ---------------------------------------------------------------------------

# トライアル終了通知(条件A/Bいずれか)送信済みかつ未アップグレードのユーザーへの
# 固定返信文言。4節の方針通り、この間はLLM呼び出し自体を行わず定型文のみ返す。
GENERATION_PAUSED_MESSAGE = (
    "現在、無料トライアルの期間または生成回数の上限に達しているため、"
    "投稿文の生成を一時停止しています。\n"
    "引き続きご利用いただくには、有料プランへのご登録をお願いいたします。\n"
    f"ご登録はこちら: {LIFF_URL_PLACEHOLDER}"
)


def _is_generation_paused(
    usage_counter: Optional["UsageCounterProtocol"], user_id: Optional[str]
) -> bool:
    """trial-end-notification-design.md 4節の一時停止判定。

    トライアル終了通知の送信済みフラグ(get_trial_end_notified_at、条件A/Bいずれの経路でも
    共通してset_trial_end_notified_at()で書き込まれる、trial-end-scheduler-design.md 3節
    「いずれか早い方で1回のみ」)が設定済みで、かつ有料転換未了(get_upgraded_atがNone)の
    場合のみ一時停止対象とする。usage_counterがこれらのメソッドに対応していない場合
    (未接続時・後方互換)は既存の挙動を維持するため常にFalseを返す。
    """
    if usage_counter is None or user_id is None:
        return False
    if not (
        hasattr(usage_counter, "get_trial_end_notified_at")
        and hasattr(usage_counter, "get_upgraded_at")
    ):
        return False
    return (
        usage_counter.get_trial_end_notified_at(user_id) is not None
        and usage_counter.get_upgraded_at(user_id) is None
    )


# ---------------------------------------------------------------------------
# Stripeカスタマーポータルへのリンク差し込み(subscription-cancellation-flow-design.md、
# payment-failure-dunning-design.md 5節。解約・ダウングレード案内と決済失敗時の制限モード
# 案内はいずれも「新規Checkout用LIFFではなく既存サブスクリプションのStripeカスタマー
# ポータルへのリンクが必要」という同じ論点を持つため、URL差し込み・失敗時フォールバックの
# 仕組みを1箇所に定義し両方から再利用する)
# ---------------------------------------------------------------------------

# schema/validate_test_cases.py CI1・CI2のbody文言、およびPAYMENT_SUSPENDED_MESSAGEに
# 埋め込まれている、Stripeカスタマーポータルの実URLへ置き換えるべき箇所を示す目印。
PORTAL_LINK_PLACEHOLDER = "{Stripeカスタマーポータル URL}"

# ポータルURLを取得できなかった場合(provider未接続・API呼び出し失敗)の安全側フォールバック。
# 壊れたプレースホルダ文字列をそのまま顧客に見せることは避け、問い合わせ導線へ差し替える。
PORTAL_LINK_UNAVAILABLE_FALLBACK = (
    "現在、お手続きページの発行に失敗しました。お手数ですが、しばらく経ってから再度"
    "このメッセージを送信いただくか、店舗まで直接ご連絡ください。"
)


# ---------------------------------------------------------------------------
# 決済失敗時の制限モード(payment-failure-dunning-design.md 3節・5節・6節、
# README.mdフェーズ118・フェーズ123)
# ---------------------------------------------------------------------------

# payment-failure-dunning-design.md 3節「猶予期間7日」(他venture共通の暫定値、実測データなし)。
PAYMENT_FAILURE_GRACE_PERIOD_DAYS = 7

# 猶予期間終了後(制限モード)に投稿文の代わりに返す定型文言
# (payment-failure-dunning-design.md 4節「制限モード移行時」の案内と同趣旨、
# メモ受信のたびに繰り返し返す応答用に短縮)。
# (フェーズ123: 5節で指摘されていた通り、決済失敗からの復旧に必要なのは新規Checkout用
# LIFFのURLではなく既存サブスクリプションのStripeカスタマーポータルURLであるため、
# LIFF_URL_PLACEHOLDERからPORTAL_LINK_PLACEHOLDERへ差し替えた。実際のURL差し込みは
# 下記render_payment_suspended_message()が行う)
PAYMENT_SUSPENDED_MESSAGE = (
    "お支払い手続きが確認できないため、投稿文の生成を一時停止しています。\n"
    "お支払い方法をご確認いただければ、確認完了後に自動で生成を再開します。\n"
    f"お支払い方法を確認する: {PORTAL_LINK_PLACEHOLDER}"
)


SUBSCRIPTION_CANCELED_MESSAGE = (
    "現在のご契約は解約手続きが完了しているため、投稿文の生成を停止しています。\n"
    "引き続きご利用いただくには、新規のお申し込みをお願いいたします。\n"
    f"お申し込みはこちら: {LIFF_URL_PLACEHOLDER}"
)


def _is_subscription_canceled(
    usage_counter: Optional["UsageCounterProtocol"], user_id: Optional[str]
) -> bool:
    """subscription-canceled-immediate-block-design.md準拠の解約確定判定。

    `customer.subscription.deleted`受信時にstripe_webhook.pyが書き込む
    `subscription_canceled_at`が設定済みであれば、_is_generation_paused・
    _is_payment_suspendedとは独立に(トライアル進捗・決済失敗猶予期間の状態によらず)
    生成を即座にブロックする。usage_counterが本フィールドに対応していない場合
    (未接続時・後方互換)は_is_generation_paused等と同じ安全側デフォルトとして
    常にFalseを返す。
    """
    if usage_counter is None or user_id is None:
        return False
    if not hasattr(usage_counter, "get_subscription_canceled_at"):
        return False
    return usage_counter.get_subscription_canceled_at(user_id) is not None


def render_payment_suspended_message(
    portal_link_provider: Optional["PortalLinkProvider"],
    user_id: Optional[str],
) -> str:
    """payment-failure-dunning-design.md 4節「制限モード移行時」の文言を実際の返信文へ
    組み立てる(フェーズ123、5節「CTAリンクの実装課題」への対応)。

    render_subscription_procedure_notice()と同じ契約: portal_link_providerが未接続
    (None)、またはuser_id不明、またはURL取得自体に失敗した場合は、壊れたプレースホルダを
    そのまま顧客に見せず、PORTAL_LINK_UNAVAILABLE_FALLBACKへ全文差し替える(その状態でも
    _is_payment_suspended()の判定自体には影響しないため、生成停止という事実は次回のメモ
    送信時にも変わらず案内される)。
    """
    url = None
    if portal_link_provider is not None and user_id:
        url = portal_link_provider.get_portal_url(user_id)
    if not url:
        return PORTAL_LINK_UNAVAILABLE_FALLBACK
    return PAYMENT_SUSPENDED_MESSAGE.replace(PORTAL_LINK_PLACEHOLDER, url)


def _is_payment_suspended(
    usage_counter: Optional["UsageCounterProtocol"],
    user_id: Optional[str],
    now: Optional[datetime],
) -> bool:
    """payment-failure-dunning-design.md 3節の段階3(制限モード)判定。

    決済失敗検知時刻(get_payment_failure_detected_at)からPAYMENT_FAILURE_GRACE_PERIOD_DAYS
    (7日)以上経過していれば制限モードとみなす。design 6節「残課題」がset/get/clearの
    3メソッドのみを挙げ、別途の状態フラグを挙げていなかったため、専用フィールドを追加せず
    検知時刻+猶予日数から都度算出する設計とした。usage_counterが
    get_payment_failure_detected_atに対応していない場合(未接続時・後方互換)や、
    検知時刻・nowのいずれかが得られない場合は常にFalseを返す
    (_is_generation_pausedと同じ安全側デフォルト)。
    """
    if usage_counter is None or user_id is None or now is None:
        return False
    if not hasattr(usage_counter, "get_payment_failure_detected_at"):
        return False
    detected_at = usage_counter.get_payment_failure_detected_at(user_id)
    if detected_at is None:
        return False
    return (now - detected_at) >= timedelta(days=PAYMENT_FAILURE_GRACE_PERIOD_DAYS)


# ---------------------------------------------------------------------------
# 署名検証(line-reservation-ai/prototype/cloud_function_webhook.pyから移植、変更なし)
# ---------------------------------------------------------------------------

def verify_line_signature(body: bytes, signature_header: Optional[str], channel_secret: str) -> bool:
    """X-Line-Signatureの検証(HMAC-SHA256 + Base64)。channel_secretの取得自体は
    LINE公式アカウント開設(オーナー承認待ち)後に得られる値のため、実際の検証はその後に行う。
    """
    import base64
    import hashlib
    import hmac

    if not signature_header:
        return False
    computed = hmac.new(channel_secret.encode("utf-8"), body, hashlib.sha256).digest()
    computed_b64 = base64.b64encode(computed).decode("utf-8")
    return hmac.compare_digest(computed_b64, signature_header)


# ---------------------------------------------------------------------------
# LLM呼び出し・返信送信のProtocol(実クライアントとスタブ版の共通インターフェース)
# ---------------------------------------------------------------------------

class LlmApiError(Exception):
    """llm_call.generate()自体が失敗した(タイムアウト・5xx・429・ネットワーク断等)ことを
    表す例外。応答は得られたが中身(JSON)が不正な場合(validate_llm_outputのエラー)とは
    別層のエラーとして区別する(api-call-failure-handling.md方針1)。実クライアント側は
    この例外を送出する契約とする。"""


class ReplyApiError(Exception):
    """reply_client.reply()自体が失敗したことを表す例外(api-call-failure-handling.md方針2)。"""


class LlmCallClient(Protocol):
    def generate(self, memo_text: str, has_photo: bool, retry_context: Optional[str] = None) -> dict:
        """schema/output.schema.jsonに準拠した構造化出力(dict)を返す想定。

        retry_contextが渡された場合(1回目の検証エラー後の再生成時)、直前の出力の
        何が不正だったか(検証エラーの概要)を実LLM接続後にプロンプトへ添える想定
        (json-output-retry-fallback.mdの「同一入力で1回だけ再生成」方針に準拠)。
        呼び出し自体が失敗した場合はLlmApiErrorを送出する契約とする。
        """
        ...


class ReplyClient(Protocol):
    def reply(self, reply_token: str, message_text: str) -> None:
        """呼び出し自体が失敗した場合はReplyApiErrorを送出する契約とする。"""
        ...


class InMemoryReplyClient:
    """実LINE API接続の代わりに送信内容を記録するだけの検証用クライアント。"""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def reply(self, reply_token: str, message_text: str) -> None:
        self.sent.append((reply_token, message_text))


# ---------------------------------------------------------------------------
# 月間生成回数カウント・上限接近通知
# (limit-approaching-notification-design.md 5節、
#  notification-threshold-per-plan-review.md 4節で設計した「プラン→閾値」マッピングの実装)
# ---------------------------------------------------------------------------

class UsageCounterProtocol(Protocol):
    def get_count(self, user_id: str, month: str) -> int:
        ...

    def increment(self, user_id: str, month: str) -> int:
        """インクリメント後のカウント値を返す契約とする。"""
        ...

    def set_trial_start_at_if_unset(self, user_id: str, trial_start_at: datetime) -> None:
        """trial-start-anchor-decision.md 3節: usage_counterドキュメントの`trial_start_at`
        フィールドへの書き込み。既に値が設定済みのユーザーに対しては何もしない(初回生成成功時に
        1回だけ設定、以降不変という契約を実装側で冪等に保証する)。このメソッドを実装しない
        UsageCounterProtocol実装ではtrial_start_atの記録自体がスキップされる
        (process_memo_event側でhasattr()により対応有無を判定する、increment_and_mark_notice
        と同じ後方互換の考え方)。"""
        ...

    def get_trial_start_at(self, user_id: str) -> Optional[datetime]:
        ...

    def set_upgraded_at_if_unset(self, user_id: str, upgraded_at: datetime) -> None:
        """trial-end-scheduler-design.md 2節: `checkout.session.completed`受信時に
        1回だけ設定する有料転換日時。trial_start_atと同じ「既に値がある場合は上書きしない」
        冪等性を持つ。このメソッドを実装しないUsageCounterProtocol実装ではupgraded_atの
        記録自体がスキップされる(set_trial_start_at_if_unsetと同じhasattr()判定の対象)。"""
        ...

    def get_upgraded_at(self, user_id: str) -> Optional[datetime]:
        ...

    def set_trial_end_notified_at(self, user_id: str, notified_at: datetime) -> None:
        """trial-end-scheduler-design.md 4節: Cloud Function D
        (send_trial_end_notifications、trial_end_scheduler.py)が通知送信に成功した直後に
        1回だけ書き込む。set_trial_start_at_if_unset/set_upgraded_at_if_unsetと異なり
        「未設定なら」という条件は呼び出し側(select_due_trial_end_notifications()が
        既にtrial_end_notified_at is Noneのユーザーのみを対象に絞り込む)で担保するため、
        本メソッド自体は単純な上書きでよい。"""
        ...

    def get_trial_end_notified_at(self, user_id: str) -> Optional[datetime]:
        ...

    def increment_trial_generation_count(self, user_id: str) -> int:
        """trial-end-notification-design.md 3節の通知文言「投稿文生成: ○回」に使う、
        トライアル期間中の生成回数の累計。月次でリセットされるget_count()/increment()
        (Stripe請求・上限判定用)とは別に、trial_start_atと同様「trial_start_at〜通知時点」の
        期間をまたぐ月境界の影響を受けない専用カウンタとして持つ(README.mdフェーズ105参照)。
        インクリメント後のカウント値を返す契約とする。このメソッドを実装しない
        UsageCounterProtocol実装では、この専用カウントの記録自体がスキップされ、
        trial_end_scheduler.py側は0件(プレースホルダ)のまま通知する
        (set_trial_start_at_if_unsetと同じhasattr()判定による後方互換の考え方)。"""
        ...

    def get_trial_generation_count(self, user_id: str) -> int:
        ...

    def increment_trial_area_count(self, user_id: str, area_count: int) -> int:
        """content-generation-time-estimate.md「複数エリア同時更新時の按分式(フェーズ109)」の
        `minutes(n) = 10 + 5n`をトライアル全体で`10×生成回数 + 5×エリア更新総数`に積み上げる
        ための、トライアル期間中のエリア更新総数(1回の生成につきhistory_rowsの要素数を加算)。
        increment_trial_generation_countと対になる専用カウンタで、同じくトライアル期間限定・
        月境界をまたがない。インクリメント後の累計値を返す契約とする。このメソッドを実装しない
        UsageCounterProtocol実装では記録がスキップされ、trial_end_scheduler.py側は
        フェーズ109以前と同じ`minutes(n)=15×generation_count`の単純化式にフォールバックする
        (hasattr()判定による後方互換の考え方、increment_trial_generation_countと同様)。"""
        ...

    def get_trial_area_count(self, user_id: str) -> int:
        ...

    def set_payment_failure_detected_at(self, user_id: str, detected_at: datetime) -> None:
        """payment-failure-dunning-design.md 6節: 決済失敗(invoice.payment_failed)を
        検知した時刻の記録。set_trial_start_at_if_unset等と異なり「1回だけ」ではなく、
        再度の決済失敗検知のたびに上書きする単純な書き込みでよい(猶予期間の起点を
        最新の失敗検知時刻で数え直す設計。design 3節の猶予期間はいずれも「検知〜N日」で
        定義されており、複数回失敗した場合に古い検知時刻を残す理由がないため)。
        このメソッドを実装しないUsageCounterProtocol実装では決済失敗状態の記録自体が
        スキップされる(他のset_*系メソッドと同じhasattr()判定による後方互換の考え方)。"""
        ...

    def get_payment_failure_detected_at(self, user_id: str) -> Optional[datetime]:
        ...

    def clear_payment_failure_detected_at(self, user_id: str) -> None:
        """invoice.payment_succeededによる復旧時に決済失敗検知時刻を消去する
        (design 4節「決済成功による復旧時」)。"""
        ...

    def set_payment_failure_reminder_sent_at(self, user_id: str, sent_at: datetime) -> None:
        """payment-failure-reminder-scheduler-design.md 3節: Cloud Function E
        (send_payment_failure_reminders、payment_failure_reminder_scheduler.py)が
        猶予期間終了直前リマインドの送信に成功した直後に1回だけ書き込む。単純な上書きでよい
        (絞り込み自体はselect_due_payment_failure_reminders()側で行う、
        set_trial_end_notified_atと同じ考え方)。"""
        ...

    def get_payment_failure_reminder_sent_at(self, user_id: str) -> Optional[datetime]:
        ...

    def clear_payment_failure_reminder_sent_at(self, user_id: str) -> None:
        """invoice.payment_succeededによる復旧時に送信済みフラグも消去する
        (payment-failure-reminder-scheduler-design.md 3節。消去しないと再度の決済失敗時に
        リマインドが二度と送信されなくなるため)。"""
        ...

    def set_payment_suspension_owner_notified_at(self, user_id: str, notified_at: datetime) -> None:
        """payment-suspension-owner-notification-design.md 3節: Cloud Function F
        (send_payment_suspension_owner_notifications、payment_suspension_owner_
        notification.py)が制限モード移行の運営者向け通知に成功した直後に1回だけ書き込む。
        単純な上書きでよい(絞り込み自体はselect_due_payment_suspension_owner_
        notifications()側で行う、set_payment_failure_reminder_sent_atと同じ考え方)。"""
        ...

    def get_payment_suspension_owner_notified_at(self, user_id: str) -> Optional[datetime]:
        ...

    def clear_payment_suspension_owner_notified_at(self, user_id: str) -> None:
        """invoice.payment_succeededによる復旧時に通知済みフラグも消去する
        (payment-suspension-owner-notification-design.md 6節。消去しないと再度の決済失敗で
        制限モードへ移行した際にオーナー通知が二度と送信されなくなるため)。"""
        ...

    def set_subscription_canceled_at(self, user_id: str, canceled_at: datetime) -> None:
        """subscription-canceled-immediate-block-design.md: `customer.subscription.deleted`
        受信時(解約確定)に書き込む。単純な上書きでよい(同一ユーザーが再契約後に再度
        解約した場合、最新の解約確定時刻で数え直す設計。set_payment_failure_detected_atと
        同じ考え方)。このメソッドを実装しないUsageCounterProtocol実装では解約状態の
        記録自体がスキップされる(他のset_*系メソッドと同じhasattr()判定による後方互換の
        考え方)。"""
        ...

    def get_subscription_canceled_at(self, user_id: str) -> Optional[datetime]:
        ...

    def clear_subscription_canceled_at(self, user_id: str) -> None:
        """`customer.subscription.created`受信時(再契約)に解約フラグを消去する
        (消去しないと再契約後も生成が永久にブロックされたままになってしまうため)。"""
        ...

    def set_subscription_state_event_time(self, user_id: str, event_time: datetime) -> None:
        """subscription-event-out-of-order-guard-design.md対応。Stripe Webhookは配信順序が
        保証されないため、`customer.subscription.deleted`/`customer.subscription.created`の
        うち最後に実際へ反映したイベントの発生時刻(`event.created`)を記録する。
        stripe_webhook.pyのdispatch_stripe_event()は、新たに届いたイベントの発生時刻が
        この記録時刻以前であればstaleな(配信順序が入れ替わった・大幅に遅延再送された)
        イベントとみなし、subscription_canceled_atへの反映をスキップする。このメソッドを
        実装しないUsageCounterProtocol実装では順序ガード自体がスキップされ、従来通り
        (常に最新イベントとして扱う)の挙動になる(他のset_*系メソッドと同じhasattr()
        判定による後方互換の考え方)。"""
        ...

    def get_subscription_state_event_time(self, user_id: str) -> Optional[datetime]:
        ...

    def set_payment_failure_state_event_time(self, user_id: str, event_time: datetime) -> None:
        """payment-failure-event-order-guard-design.md対応。`set_subscription_state_
        event_time`と同じ考え方だが、`invoice.payment_failed`/`invoice.payment_succeeded`
        (dunning系)は`customer.subscription.*`とは別のイベント系列のため、独立した基準線
        として持つ。最後に実際へ反映した(検知・復旧を問わない)イベントの発生時刻
        (`event.created`)を記録し、stripe_webhook.pyのdispatch_stripe_event()はそれ以前の
        イベントをstaleとみなして状態変更・通知をスキップする。このメソッドを実装しない
        UsageCounterProtocol実装では順序ガード自体がスキップされ、従来通り(常に最新
        イベントとして扱う)の挙動になる。"""
        ...

    def get_payment_failure_state_event_time(self, user_id: str) -> Optional[datetime]:
        ...

    def set_subscription_updated_event_time(self, user_id: str, event_time: datetime) -> None:
        """subscription-updated-event-order-guard-design.md対応(kura-pashaフェーズ198の
        横展開)。`customer.subscription.updated`のうち最後に実際へ反映した(plan変更・
        解約予約受理/取り消し通知いずれか)イベントの発生時刻(`event.created`)を記録する。
        `customer.subscription.deleted`/`created`用の`subscription_state_event_time`とは
        別イベント系列のため独立した基準線として持つ。このメソッドを実装しない
        UsageCounterProtocol実装では順序ガード自体がスキップされ、従来通り(常に最新
        イベントとして扱う)の挙動になる。"""
        ...

    def get_subscription_updated_event_time(self, user_id: str) -> Optional[datetime]:
        ...


class AtomicNoticeUsageCounterProtocol(UsageCounterProtocol, Protocol):
    """usage_counterとfirst_generation_notice_storeが同一ドキュメント(同一インスタンス)を
    表す場合にのみ実装される、count増分とnotice_sent更新の単一書き込み版
    (first-generation-notice-implementation-design.md 3節「書き込みの原子性」準拠)。
    このメソッドを実装しないUsageCounterProtocol実装は従来通り2ステップの書き込みにとどまる
    (process_memo_event側でhasattr()により対応有無を判定する)。"""

    def increment_and_mark_notice(
        self,
        user_id: str,
        month: str,
        mark_notice_sent: bool,
        trial_start_at: Optional[datetime] = None,
    ) -> int:
        """count増分と(mark_notice_sent=Trueの場合のみ)first_generation_notice_sentの更新、
        および(trial_start_atが渡され、かつ未設定の場合のみ)trial_start_atの設定を
        単一書き込みとして行う(trial-start-anchor-decision.md 3節「同一書き込みに相乗り」)。
        インクリメント後のカウント値を返す契約とする。"""
        ...


class InMemoryUsageCounter:
    """実Firestore接続の代わりにdictでカウントを保持する検証用スタブ。

    first-generation-notice-implementation-design.md 1節の設計(`first_generation_notice_sent`は
    `usage_counter`と同一ドキュメントのフィールド)に合わせ、has_sent()/mark_sent()
    (FirstGenerationNoticeStoreProtocol互換)も実装する。process_memo_event呼び出し側が
    usage_counterとfirst_generation_notice_storeの両方に同一のInMemoryUsageCounterインスタンスを
    渡すことで、実Firestoreの単一ドキュメント更新に相当する原子的な書き込み経路
    (increment_and_mark_notice)を使わせることができる。"""

    def __init__(self) -> None:
        self._counts: dict[tuple[str, str], int] = {}
        self._notice_sent: set = set()
        # trial-end-scheduler-design.md等のCloud Scheduler本体がFirestoreクエリ相当で
        # 「全ユーザーのuser_id一覧」を取得する処理を検証用に代替するための集合
        # (aircon-pasha/user_id_linking.InMemoryUserProfileStore.all_user_ids()と対称)。
        # increment()・set_trial_start_at_if_unset()等、ユーザーが実在するとみなせる
        # 書き込みのたびに追加する。
        self._all_user_ids: set[str] = set()
        self._trial_start_at: dict[str, datetime] = {}
        self._upgraded_at: dict[str, datetime] = {}
        self._trial_end_notified_at: dict[str, datetime] = {}
        self._trial_generation_count: dict[str, int] = {}
        self._trial_area_count: dict[str, int] = {}
        self._payment_failure_detected_at: dict[str, datetime] = {}
        self._payment_failure_reminder_sent_at: dict[str, datetime] = {}
        self._payment_suspension_owner_notified_at: dict[str, datetime] = {}
        self._subscription_canceled_at: dict[str, datetime] = {}
        self._subscription_state_event_time: dict[str, datetime] = {}
        self._payment_failure_state_event_time: dict[str, datetime] = {}
        self._subscription_updated_event_time: dict[str, datetime] = {}

    def get_count(self, user_id: str, month: str) -> int:
        return self._counts.get((user_id, month), 0)

    def increment(self, user_id: str, month: str) -> int:
        key = (user_id, month)
        self._counts[key] = self._counts.get(key, 0) + 1
        self._all_user_ids.add(user_id)
        return self._counts[key]

    def has_sent(self, user_id: str) -> bool:
        return user_id in self._notice_sent

    def mark_sent(self, user_id: str) -> None:
        self._notice_sent.add(user_id)

    def set_trial_start_at_if_unset(self, user_id: str, trial_start_at: datetime) -> None:
        self._all_user_ids.add(user_id)
        if user_id not in self._trial_start_at:
            self._trial_start_at[user_id] = trial_start_at

    def all_user_ids(self) -> Iterable[str]:
        """trial_end_scheduler.run_due_trial_end_notifications()等、Cloud Scheduler本体が
        「全ユーザーを対象に絞り込み条件を適用する」ために必要とする一覧取得
        (aircon-pashaのuser_id_linking.InMemoryUserProfileStore.all_user_ids()と対称)。"""
        return list(self._all_user_ids)

    def get_trial_start_at(self, user_id: str) -> Optional[datetime]:
        return self._trial_start_at.get(user_id)

    def set_upgraded_at_if_unset(self, user_id: str, upgraded_at: datetime) -> None:
        if user_id not in self._upgraded_at:
            self._upgraded_at[user_id] = upgraded_at

    def get_upgraded_at(self, user_id: str) -> Optional[datetime]:
        return self._upgraded_at.get(user_id)

    def set_trial_end_notified_at(self, user_id: str, notified_at: datetime) -> None:
        self._trial_end_notified_at[user_id] = notified_at

    def get_trial_end_notified_at(self, user_id: str) -> Optional[datetime]:
        return self._trial_end_notified_at.get(user_id)

    def increment_trial_generation_count(self, user_id: str) -> int:
        self._trial_generation_count[user_id] = self._trial_generation_count.get(user_id, 0) + 1
        return self._trial_generation_count[user_id]

    def get_trial_generation_count(self, user_id: str) -> int:
        return self._trial_generation_count.get(user_id, 0)

    def increment_trial_area_count(self, user_id: str, area_count: int) -> int:
        self._trial_area_count[user_id] = self._trial_area_count.get(user_id, 0) + area_count
        return self._trial_area_count[user_id]

    def get_trial_area_count(self, user_id: str) -> int:
        return self._trial_area_count.get(user_id, 0)

    def set_payment_failure_detected_at(self, user_id: str, detected_at: datetime) -> None:
        self._payment_failure_detected_at[user_id] = detected_at

    def get_payment_failure_detected_at(self, user_id: str) -> Optional[datetime]:
        return self._payment_failure_detected_at.get(user_id)

    def clear_payment_failure_detected_at(self, user_id: str) -> None:
        self._payment_failure_detected_at.pop(user_id, None)

    def set_payment_failure_reminder_sent_at(self, user_id: str, sent_at: datetime) -> None:
        self._payment_failure_reminder_sent_at[user_id] = sent_at

    def get_payment_failure_reminder_sent_at(self, user_id: str) -> Optional[datetime]:
        return self._payment_failure_reminder_sent_at.get(user_id)

    def clear_payment_failure_reminder_sent_at(self, user_id: str) -> None:
        self._payment_failure_reminder_sent_at.pop(user_id, None)

    def set_payment_suspension_owner_notified_at(self, user_id: str, notified_at: datetime) -> None:
        self._payment_suspension_owner_notified_at[user_id] = notified_at

    def get_payment_suspension_owner_notified_at(self, user_id: str) -> Optional[datetime]:
        return self._payment_suspension_owner_notified_at.get(user_id)

    def clear_payment_suspension_owner_notified_at(self, user_id: str) -> None:
        self._payment_suspension_owner_notified_at.pop(user_id, None)

    def set_subscription_canceled_at(self, user_id: str, canceled_at: datetime) -> None:
        self._subscription_canceled_at[user_id] = canceled_at

    def get_subscription_canceled_at(self, user_id: str) -> Optional[datetime]:
        return self._subscription_canceled_at.get(user_id)

    def clear_subscription_canceled_at(self, user_id: str) -> None:
        self._subscription_canceled_at.pop(user_id, None)

    def set_subscription_state_event_time(self, user_id: str, event_time: datetime) -> None:
        self._subscription_state_event_time[user_id] = event_time

    def get_subscription_state_event_time(self, user_id: str) -> Optional[datetime]:
        return self._subscription_state_event_time.get(user_id)

    def set_payment_failure_state_event_time(self, user_id: str, event_time: datetime) -> None:
        self._payment_failure_state_event_time[user_id] = event_time

    def get_payment_failure_state_event_time(self, user_id: str) -> Optional[datetime]:
        return self._payment_failure_state_event_time.get(user_id)

    def set_subscription_updated_event_time(self, user_id: str, event_time: datetime) -> None:
        self._subscription_updated_event_time[user_id] = event_time

    def get_subscription_updated_event_time(self, user_id: str) -> Optional[datetime]:
        return self._subscription_updated_event_time.get(user_id)

    def increment_and_mark_notice(
        self,
        user_id: str,
        month: str,
        mark_notice_sent: bool,
        trial_start_at: Optional[datetime] = None,
    ) -> int:
        if mark_notice_sent:
            self._notice_sent.add(user_id)
        if trial_start_at is not None:
            self.set_trial_start_at_if_unset(user_id, trial_start_at)
        return self.increment(user_id, month)


# ---------------------------------------------------------------------------
# 初回生成確認案内(onboarding-settings-and-self-check-design.md、
# first-generation-notice-implementation-design.mdで設計した「そのユーザーにとって生涯で
# 最初の生成成功時のみ1回だけ末尾に付記する」確認案内の実装)
# ---------------------------------------------------------------------------

FIRST_GENERATION_NOTICE_BODY = (
    "【ご確認のお願い】これが最初の生成です。ジム名・地域名の表示やハッシュタグが意図通りか、"
    "この機会にご確認ください。設定を直したい場合は、このトーク画面で「コード再発行」と送信すると"
    "新しい連携コードが届きますので、それで申込フォームから入力し直してください"
    "(最初にご入力いただいたコードは使用済みのため、フォームの再利用には再発行が必要です)。"
    "問題がなければ今後この案内はありません。"
    "料金プランや解約方法などよくあるご質問は、トークルームで「FAQ」と送信するとご確認いただけます。"
)
FIRST_GENERATION_NOTICE_AREA_UNCONFIGURED_SUFFIX = (
    "ジム名・地域名が未設定です。ハッシュタグ精度を上げたい場合は設定をご検討ください。"
)


class FirstGenerationNoticeStoreProtocol(Protocol):
    """usage_counterのmonthly count(月次でリセットされる)とは独立したライフサイクルを持つ、
    「生涯で最初の確認案内を送信済みか」を保持するProtocol
    (first-generation-notice-implementation-design.md 1節参照)。"""

    def has_sent(self, user_id: str) -> bool:
        ...

    def mark_sent(self, user_id: str) -> None:
        ...


class InMemoryFirstGenerationNoticeStore:
    """実Firestore接続の代わりにsetで送信済みユーザーを保持する検証用スタブ。"""

    def __init__(self) -> None:
        self._sent: set[str] = set()

    def has_sent(self, user_id: str) -> bool:
        return user_id in self._sent

    def mark_sent(self, user_id: str) -> None:
        self._sent.add(user_id)


def append_first_generation_notice(reply_text: str, gym_area_configured: bool) -> str:
    """確認案内本文を返信の末尾に追記する。ジム名・地域名が未設定の場合は追加の一文も付記する
    (onboarding-settings-and-self-check-design.md「確認案内の文面案」準拠)。"""
    notice = FIRST_GENERATION_NOTICE_BODY
    if not gym_area_configured:
        notice = f"{notice}\n{FIRST_GENERATION_NOTICE_AREA_UNCONFIGURED_SUFFIX}"
    return f"{reply_text}\n\n{notice}"


class GymAreaConfigStoreProtocol(Protocol):
    """`gym_area_configured`(申込フォームでジム名・地域名を入力済みか)の実データ参照経路
    (first-generation-notice-implementation-design.md 5節参照)。申込フォーム提出時に
    書き込まれる`user_profile/{user_id}.gym_area_pairs`(onboarding-settings-and-
    self-check-design.md 1節、カンマ区切りの自由記述文字列)の有無を表す。書き込みは
    申込フォーム提出フロー(本モジュールの対象外)の責務であり、本Protocolは読み取り専用とする。
    """

    def is_configured(self, user_id: str) -> bool:
        ...


class InMemoryGymAreaConfigStore:
    """実Firestore接続の代わりにdictで設定有無を保持する検証用スタブ。
    未登録ユーザー(申込フォーム提出前、または`gym_area_pairs`が空欄のまま提出)は
    `is_configured`が既定でFalseを返す(実データ不在=未設定という素直な対応)。"""

    def __init__(self, configured_user_ids: Optional[set] = None) -> None:
        self._configured_user_ids: set = set(configured_user_ids or ())

    def is_configured(self, user_id: str) -> bool:
        return user_id in self._configured_user_ids

    def set_configured(self, user_id: str, configured: bool = True) -> None:
        if configured:
            self._configured_user_ids.add(user_id)
        else:
            self._configured_user_ids.discard(user_id)


# ---------------------------------------------------------------------------
# 解約・ダウングレード案内(subscription-cancellation-flow-design.md、
# schema/output.schema.jsonのsubscription_procedure_notice、フェーズ54で追加した
# status=cancellation_intent/downgrade_intent/cancellation_unclearの返信組み立て)
#
# PORTAL_LINK_PLACEHOLDER・PORTAL_LINK_UNAVAILABLE_FALLBACKは、決済失敗時制限モードの
# render_payment_suspended_message()(フェーズ123)とも共有するため、ファイル前方の
# 「Stripeカスタマーポータルへのリンク差し込み」セクションで定義している。
# ---------------------------------------------------------------------------


class PortalLinkProvider(Protocol):
    """Stripe Billing Portalのセッション作成(顧客ごとに都度発行される一時URL)を表す
    差し替え可能なProtocol。実装時はuser_id(LINEの顧客識別子)からStripe顧客IDを引き、
    `stripe.billing_portal.Session.create()`相当のAPI呼び出しでURLを取得する想定だが、
    実Stripe接続はオーナー承認待ちのため本モジュールではProtocol化のみ行う
    (llm_call・reply_clientと同じ位置づけ)。取得できない場合はNoneを返す契約とする。"""

    def get_portal_url(self, user_id: str) -> Optional[str]:
        ...


class InMemoryPortalLinkProvider:
    """実Stripe接続の代わりに固定URL(またはNone)を返す検証用スタブ。"""

    def __init__(self, url: Optional[str] = "https://billing.stripe.com/p/session/stub") -> None:
        self._url = url

    def get_portal_url(self, user_id: str) -> Optional[str]:
        return self._url


# ---------------------------------------------------------------------------
# followイベント・ウェルカムメッセージ(follow-event-welcome-message-design.md、フェーズ80)
# ---------------------------------------------------------------------------

# 実フォームURL確定(Googleフォーム作成、オーナー承認待ち)までのプレースホルダ。
# PORTAL_LINK_PLACEHOLDERと同じ考え方(design 1節参照)。
APPLICATION_FORM_URL_PLACEHOLDER = "{お申込みフォーム URL}"


class ApplicationFormLinkProvider(Protocol):
    """申込フォームの共有URL取得を表す差し替え可能なProtocol。PortalLinkProviderと異なり
    ユーザーごとの出し分けは不要な想定(design 4節)だが、インターフェースの形をそろえておく。
    取得できない場合はNoneを返す契約とする。"""

    def get_form_url(self) -> Optional[str]:
        ...


class InMemoryApplicationFormLinkProvider:
    """実フォームURL確定前の代わりに固定URL(またはNone)を返す検証用スタブ。"""

    def __init__(self, url: Optional[str] = "https://forms.gle/stub-application-form") -> None:
        self._url = url

    def get_form_url(self) -> Optional[str]:
        return self._url


def format_welcome_message(
    linking_code: str, form_link_provider: Optional[ApplicationFormLinkProvider]
) -> str:
    """design 1節のウェルカムメッセージ本文を組み立てる。form_link_providerが未接続
    (None)、またはURL取得自体に失敗した場合はプレースホルダのまま返す
    (design 1節: 未接続段階では本メッセージ自体がまだ実送信されないため実害が無く、
    PORTAL_LINK_UNAVAILABLE_FALLBACKのような全文差し替えフォールバックまでは不要)。
    """
    form_url = APPLICATION_FORM_URL_PLACEHOLDER
    if form_link_provider is not None:
        fetched = form_link_provider.get_form_url()
        if fetched:
            form_url = fetched

    return (
        "コースセットパシャッと 友だち追加ありがとうございます!\n\n"
        "このサービスは、課題入れ替え後のメモを送るだけでSNS投稿文・告知文・履歴記録の"
        "下書きをまとめて生成するツールです。\n\n"
        "ご利用開始には、下記の連携コードを申込フォームにご入力ください"
        "(24時間有効・1回限り)。\n\n"
        f"連携コード: {linking_code}\n\n"
        "▼ お申込みフォーム\n"
        f"{form_url}\n\n"
        "コードの有効期限が切れた場合は、お手数ですがこのトーク画面で「コード再発行」と"
        "送信してください。新しいコードをお送りします。\n\n"
        "ご利用方法やプラン変更・解約などのご質問は、トークルームで「FAQ」と送信すると"
        "いつでもご案内します。"
    )


@dataclass
class FollowProcessResult:
    """process_follow_event()の結果(design 2節)。"""

    handled: bool
    reply_sent: bool
    linking_code: Optional[str] = None


def process_follow_event(
    event: dict,
    linking_store: LinkingCodeStoreProtocol,
    reply_client: ReplyClient,
    *,
    form_link_provider: Optional[ApplicationFormLinkProvider] = None,
    rng: Optional[RandomChoiceSource] = None,
    purge_throttle: Optional[LinkingCodePurgeThrottle] = None,
    profile_store: Optional[UserProfileStoreProtocol] = None,
    deletion_store: Optional[DeletionConfirmationUnreachableAtStoreProtocol] = None,
    now: Optional[datetime] = None,
) -> FollowProcessResult:
    """LINEの`follow`イベント1件を処理する(署名検証済みの前提、design 2節)。

    design 3節: `purge_throttle`が渡された場合のみ、本題(コード発行・返信)に先立って
    案B(followイベント便乗パージ)を実行する。MVP初期の呼び出し元は`purge_throttle`を
    渡さない(案Cのみ稼働)方針を維持するが、将来案Bを有効化する際にコード変更なしで
    対応できるよう引数自体は用意しておく。

    `profile_store`はblocked-but-billing-detection-design.md準拠。渡された場合のみ、
    `user_profile/{user_id}.is_following`を`True`に更新する(再フォロー時の復帰含む)。
    未指定(`None`)の場合は他のイベントハンドラと同じ「未接続時は安全側で素通り」方針とする。

    同時に`blocked_but_billing_owner_notified_at`もクリアする
    (blocked-but-billing-owner-notification-design.md 4節。フォロー再開時にクリアしないと、
    一度通知された顧客が再度フォロー解除→再契約継続という状態に戻った場合に二度と通知が
    飛ばなくなるため)。

    `deletion_store`はdeletion-candidate-query-consolidation-decision.md「`MARK_
    UNREACHABLE`候補の扱い」節(aircon-pashaフェーズ321の横展開)準拠。渡された場合のみ、
    同じフォロー再開タイミングで`deletion_confirmation_unreachable_at`もクリアする
    (本venture固有の2store構成のため、`profile_store`とは別引数。未指定時は従来通り
    クリアを行わない安全側フォールバック)。
    """
    resolved_now = now or datetime.now(timezone(timedelta(hours=9)))

    if purge_throttle is not None:
        purge_throttle.maybe_run(linking_store, resolved_now)

    if event.get("type") != "follow":
        return FollowProcessResult(handled=False, reply_sent=False)

    user_id = event.get("source", {}).get("userId")
    if not user_id:
        return FollowProcessResult(handled=True, reply_sent=False)

    if profile_store is not None:
        profile_store.set_is_following(user_id, True)
        profile_store.clear_blocked_but_billing_owner_notified_at(user_id)
    if deletion_store is not None:
        clear_deletion_confirmation_unreachable_at(deletion_store, user_id)

    resolved_rng = rng if rng is not None else random.Random()
    linking_code = issue_linking_code_on_follow(
        user_id, linking_store, resolved_now, resolved_rng
    )
    message_text = format_welcome_message(linking_code, form_link_provider)
    reply_sent = _reply_with_retry(reply_client, event["replyToken"], message_text)
    return FollowProcessResult(handled=True, reply_sent=reply_sent, linking_code=linking_code)


@dataclass
class UnfollowProcessResult:
    """process_unfollow_event()の結果(unfollow-event-handling-design.md「決定のまとめ」)。"""

    handled: bool
    deleted_link_count: int = 0


def process_unfollow_event(
    event: dict,
    linking_store: Optional[LinkingCodeStoreProtocol],
    *,
    profile_store: Optional[UserProfileStoreProtocol] = None,
) -> UnfollowProcessResult:
    """LINEの`unfollow`イベント1件を処理する(署名検証済みの前提、
    unfollow-event-handling-design.md「決定のまとめ」)。

    - `gym_area_pairs`・`email`・`usage_counter`・履歴データはいずれも変更しない
      (再フォロー時に設定し直す手間を省くため保持する、unfollow-event-handling-design.md
      論点3)。`is_following`フラグのみ例外で、blocked-but-billing-detection-design.md準拠
      `profile_store`が渡された場合に`False`へ更新する(「ブロック中かつ契約継続中」の
      検知に使うためのフラグであり、論点3が対象とした「ユーザー設定・利用実績データ」とは
      別種の状態である)。
    - LINEへの返信は行わない(ブロックされているため送達不可)。
    - `linking_store`未接続の場合は該当user_id宛の未使用連携コードの削除を行わず、
      `profile_store`未接続の場合は`is_following`の更新を行わない。いずれも他のイベント
      ハンドラと同じ「未接続時は安全側で素通り」方針。
    """
    if event.get("type") != "unfollow":
        return UnfollowProcessResult(handled=False)

    user_id = event.get("source", {}).get("userId")
    if not user_id:
        return UnfollowProcessResult(handled=True, deleted_link_count=0)

    if profile_store is not None:
        profile_store.set_is_following(user_id, False)

    if linking_store is None:
        return UnfollowProcessResult(handled=True, deleted_link_count=0)

    deleted_count = delete_pending_links_for_user(user_id, linking_store)
    return UnfollowProcessResult(handled=True, deleted_link_count=deleted_count)


def render_subscription_procedure_notice(
    notice: dict,
    portal_link_provider: Optional[PortalLinkProvider],
    user_id: Optional[str],
) -> str:
    """status=cancellation_intent/downgrade_intent/cancellation_unclearの
    subscription_procedure_notice.bodyを実際の返信文へ組み立てる。

    - includes_portal_link=Falseの場合(cancellation_unclear)はbodyをそのまま返す
      (厳守事項7a(iv)準拠、ポータルリンク・手続き完了前提の文言を含めない)。
    - includes_portal_link=Trueの場合はPORTAL_LINK_PLACEHOLDERを実URLへ置換する。
      providerが未接続(None)、またはuser_id不明、またはURL取得自体に失敗した場合は、
      プレースホルダをそのまま顧客に見せる(壊れたテンプレート文字列の露出)を避けるため、
      PORTAL_LINK_UNAVAILABLE_FALLBACKへ全文差し替える
      (api-call-failure-handling.mdの「呼び出し失敗時は安全側の定型文言」と同じ考え方)。
    """
    body = notice["body"]
    if not notice["includes_portal_link"]:
        return body

    url = None
    if portal_link_provider is not None and user_id:
        url = portal_link_provider.get_portal_url(user_id)

    if not url:
        return PORTAL_LINK_UNAVAILABLE_FALLBACK

    return body.replace(PORTAL_LINK_PLACEHOLDER, url)


# pricing-plan.md「料金プラン」表準拠
PLAN_MONTHLY_LIMITS = {"ライト": 8, "スタンダード": 15, "セッター複数": 30}
PLAN_OVERAGE_UNIT_PRICE_JPY = {"ライト": 150, "スタンダード": 120, "セッター複数": 100}
# notification-threshold-per-plan-review.md 4節: 実測データが取れるまでは全プラン
# 「残り2回」を維持(案B暫定採用)しつつ、単一定数ではなく「プラン→閾値」マッピングとして
# 外だしし、セッター複数プランのみ引き上げ(案A)が必要になった場合も設定値変更のみで
# 対応できるようにする。
PLAN_NOTICE_THRESHOLDS = {"ライト": 2, "スタンダード": 2, "セッター複数": 2}


def current_month_jst() -> str:
    """JST基準の暦月をYYYY-MM形式で返す(limit-approaching-notification-design.md 2節、
    月の区切りはJST基準の暦月とする方針に準拠)。"""
    from datetime import datetime, timedelta, timezone

    return datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m")


def build_usage_notice(plan: str, count_after_increment: int) -> Optional[str]:
    """limit-approaching-notification-design.md 3〜4節の通知文言を、該当条件のときのみ返す
    (残り2回に達した生成完了時、または上限を超えた生成完了時)。それ以外はNoneを返す。
    """
    limit = PLAN_MONTHLY_LIMITS[plan]
    threshold = PLAN_NOTICE_THRESHOLDS[plan]
    unit_price = PLAN_OVERAGE_UNIT_PRICE_JPY[plan]

    if count_after_increment > limit:
        return f"※今月の無料生成回数の上限を超えたため、本回は追加料金{unit_price}円が発生します"
    if limit - count_after_increment == threshold:
        return (
            f"※今月の生成回数は残り{threshold}回です"
            f"(上限到達後は1回あたり{unit_price}円の追加料金がかかります)"
        )
    return None


# ---------------------------------------------------------------------------
# 返信本文の組み立て(status別)
# ---------------------------------------------------------------------------

VALIDATION_FAILURE_FALLBACK_MESSAGE = (
    "内容の確認中に問題が発生しました。お手数ですが、もう一度メモを送り直してください。"
)

API_FAILURE_FALLBACK_MESSAGE = (
    "只今混み合っております。少し時間をおいて同じ内容をもう一度送ってください。"
)

# character-limit-fallback-design.md準拠。組み立て後の返信文全体がLINE文字数上限を
# 超えた場合専用のフォールバック通知。汎用のVALIDATION_FAILURE_FALLBACK_MESSAGEとは
# 文面を区別し、本venture固有の回避策(1回のメモでの更新エリア数を減らす)も案内する。
LENGTH_LIMIT_FALLBACK_MESSAGE = (
    "生成結果が長くなりすぎたため、下書きを作成できませんでした。"
    "恐れ入りますが、入力メモを少し短くして再度お送りください"
    "(1回のメモでの更新エリア数を減らしていただくのも有効です)。"
)


def _is_length_limit_error(errors: list[str]) -> bool:
    """検証エラーの中にLINE文字数上限超過(character-limit-fallback-design.md)が
    含まれているかを判定する。"""
    return any(error.startswith(LENGTH_LIMIT_ERROR_PREFIX) for error in errors)


def format_generated_reply(instance: dict) -> str:
    """status=generatedの構造化出力を、出力1・出力2・出力3をまとめた1通の返信文に組み立てる。"""
    sns_post = instance["sns_post"]
    line_web_notice = instance["line_web_notice"]
    history_rows = instance["history_rows"]

    sns_body = sns_post["body"]
    hashtags_line = " ".join(sns_post["hashtags"])
    csv_text = history_rows_to_csv_text(history_rows)

    parts = [
        "【SNS投稿文の下書き】",
        sns_body if not hashtags_line else f"{sns_body}\n{hashtags_line}",
        "",
        "【LINE/Web告知文の下書き】",
        line_web_notice["body"],
        "",
        "【更新履歴(スプレッドシート転記用)】",
        csv_text.rstrip("\n"),
    ]
    return "\n".join(parts)


def format_reply_text(
    instance: dict,
    *,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    user_id: Optional[str] = None,
) -> str:
    status = instance["status"]
    if status == "generated":
        return format_generated_reply(instance)
    if status == "out_of_scope":
        return instance["out_of_scope_message"]
    if status == "insufficient_input":
        return instance["missing_fields_request"]
    if status in ("cancellation_intent", "downgrade_intent", "cancellation_unclear"):
        return render_subscription_procedure_notice(
            instance["subscription_procedure_notice"], portal_link_provider, user_id
        )
    if status in ("checkout_intent", "pricing_inquiry", "checkout_intent_unclear"):
        # checkout-initiation-flow-design.md 3節・schema/output.schema.json
        # checkout_notice(フェーズ206追加)。includes_checkout_urlは常にfalse
        # (厳守事項7b(i)、実Checkout Session URLは案内しない)のため、
        # subscription_procedure_noticeと異なりプレースホルダ置換は不要で、
        # checkout_notice.bodyをそのまま返せばよい。
        return instance["checkout_notice"]["body"]
    raise ValueError(f"unexpected status: {status!r}")


# ---------------------------------------------------------------------------
# 構造化出力の検証(スキーマ適合性・クロスフィールドルール・後処理ヒューリスティック)
# ---------------------------------------------------------------------------

def validate_llm_output(instance: dict) -> list[str]:
    """3段階の検証をまとめて行い、エラーメッセージのリストを返す(空リスト=検証OK)。"""
    errors = validate_against_schema(instance, SCHEMA)
    if errors:
        # スキーマ自体に適合しない場合、cross-fieldや後処理チェックはstatus等の前提が
        # 崩れているため実行しない(line-reservation-aiのjson-output-retry-fallback.mdの
        # 「構文崩れは一律escalation合成」と同じ考え方で、以降の詳細検証をスキップする)。
        return errors

    errors += validate_cross_field_rules(instance)
    # フェーズ360(aircon-pasha)で発見された同種の不具合: run_all_checks()をstatus=="generated"
    # 限定で呼ぶと、check_subscription_notice_consistency()・check_checkout_notice_consistency()
    # (いずれもstatus!="generated"のときのみ非nullとなるsubscription_procedure_notice・
    # checkout_noticeが対象、mutually exclusive)が実行条件を一度も満たせずdead codeになる。
    # run_all_checks内の各チェックは対象フィールドがNoneの場合を安全にスキップする設計の
    # ため、無条件実行に変更する。
    errors += run_all_checks(instance)
    # character-limit-fallback-design.md「残課題」(ソフト閾値)対応。aircon-pashaフェーズ439・
    # line-reservation-aiフェーズ436と同じ目的・位置づけ。ハード上限未満の「通常想定を超える
    # 長さ」を観測するためのログのみで、errorsには混ぜない(生成失敗扱いにしない・送信フローに
    # 影響させない)。実LLM接続後の実測データ(llm-quality-verification-plan.md)が蓄積するまでの
    # 暫定的な監視目的。
    soft_threshold_length = check_soft_length_threshold_for_monitoring(instance)
    if soft_threshold_length is not None:
        _logger.warning(
            "generated output exceeds soft length threshold (monitoring only, not blocking)",
            extra={
                "event": "soft_length_threshold_exceeded",
                "length": soft_threshold_length,
            },
        )
    return errors


# ---------------------------------------------------------------------------
# チャットボット一次受付 意図分類(chatbot-intent-router-webhook-wiring-design.md)
# ---------------------------------------------------------------------------


class ChatbotIntentClassifierProtocol(Protocol):
    """自由入力テキストをCHATBOT_INTENT_VALUES(5分類)のいずれかへ分類する
    差し替え可能なProtocol。実装は実LLM呼び出しを伴うため、承認後に実クライアントで
    差し替える(llm_callと同じ位置づけ)。"""

    def classify(self, memo_text: str) -> str:
        ...


# ---------------------------------------------------------------------------
# 1メモ単位の処理結果
# ---------------------------------------------------------------------------

@dataclass
class MemoProcessResult:
    handled: bool  # False=画像単体イベント等、本フローの処理対象外だったため何もしなかった
    reply_sent: bool
    reply_text: Optional[str]
    validation_errors: list = field(default_factory=list)
    retried: bool = False  # True=1回目の検証エラー後、再生成を1回試みた
    api_failure: bool = False  # True=LLM API呼び出し自体が即時リトライ後も失敗した
    generation_paused: bool = False  # True=トライアル終了・未アップグレードのため一時停止応答
    payment_suspended: bool = False  # True=決済失敗の猶予期間超過による制限モード応答
    subscription_canceled: bool = False  # True=customer.subscription.deleted受信済み(解約確定)のため停止応答
    owner_faq_action: Optional[str] = None  # "menu"|"Q1"〜"Q6"=owner-faq-routing-design.md準拠のFAQコマンド応答
    chatbot_intent: Optional[str] = None  # intent_classifier接続時のみ設定。CHATBOT_INTENT_VALUESのいずれか
    reissued_linking_code: Optional[str] = None  # linking-code-reissue-command-design.md準拠。「コード再発行」コマンド応答時のみ新コードを設定


def _summarize_errors_for_retry(errors: list[str]) -> str:
    """再生成プロンプトに添える検証エラーの短い概要(実LLM接続後に使用)。"""
    return "; ".join(errors[:3])


def _classify_intent_with_retry(
    intent_classifier: ChatbotIntentClassifierProtocol,
    memo_text: str,
) -> Optional[str]:
    """intent_classifier.classify()自体の失敗(LlmApiError)に対し、_generate_with_api_retry()と
    同じ即時1回のみのリトライ方針を適用する(chatbot-intent-router-webhook-wiring-design.md
    5節が未設計のまま残していた「意図分類自体の失敗時のフォールバック」への対応、フェーズ246)。
    2回ともLlmApiErrorとなった場合は例外を外へ伝播させずNoneを返し、呼び出し元は
    intent_classifier未指定時と同じ既存の生成フロー(post_generation_request相当)へ
    フォールスルーする(API_FAILURE_FALLBACK_MESSAGEで無応答にするより、通常の投稿文生成を
    試みる方を安全側とする。design 5節「無応答放置を避けることを優先する」と同じ考え方)。"""
    try:
        return intent_classifier.classify(memo_text)
    except LlmApiError:
        pass
    try:
        return intent_classifier.classify(memo_text)
    except LlmApiError:
        _logger.warning(
            "intent classification failed after retry, falling through to generation flow",
            extra={
                "event": "chatbot_intent_classification_failed",
                "memo_length": len(memo_text),
            },
        )
        return None


def _generate_with_api_retry(
    llm_call: LlmCallClient,
    memo_text: str,
    has_photo: bool,
    retry_context: Optional[str] = None,
) -> dict:
    """LLM API呼び出し自体の失敗(LlmApiError)に対し、即時1回のみリトライする
    (api-call-failure-handling.md方針1)。Cloud Tasks等の非同期再試行基盤を持たない
    同期処理のため、待機を挟まず即時1回に限定する。2回とも失敗した場合はLlmApiErrorを
    そのまま呼び出し元へ伝播させる。"""
    try:
        return llm_call.generate(memo_text, has_photo, retry_context=retry_context)
    except LlmApiError:
        return llm_call.generate(memo_text, has_photo, retry_context=retry_context)


def _reply_with_retry(reply_client: ReplyClient, reply_token: str, message_text: str) -> bool:
    """Reply API呼び出し自体の失敗(ReplyApiError)に対し、即時1回のみリトライする
    (api-call-failure-handling.md方針2)。reply_tokenは1回限り有効なため、2回とも
    失敗した場合はPush API等の代替送達手段を持たず(tech-stack.mdの方針)、これ以上は
    何もできない。呼び出し元がreply_sent=Falseとして結果を扱えるようbool を返す
    (例外は外へ伝播させない)。"""
    try:
        reply_client.reply(reply_token, message_text)
        return True
    except ReplyApiError:
        pass
    try:
        reply_client.reply(reply_token, message_text)
        return True
    except ReplyApiError:
        return False


def merge_text_and_photo_events(events: list[dict]) -> list[dict]:
    """同一Webhookリクエスト内の`events`配列を`source.userId`単位でグルーピングし、
    テキストイベント1件+画像イベント0件以上のグループを`hasPhoto`付きの単一メモ
    イベントへ統合する(text-image-bundling-design.md「ケースA」の実装)。

    テキストイベントが0件または2件以上のグループは誤統合を避けるため統合せず、
    元の順序のままそれぞれ個別のイベントとして結果に含める(呼び出し側で従来通り
    process_memo_event()を1件ずつ適用すればよい)。userIdが取得できないイベント
    (source.userIdが無い等)もグルーピング対象外とし、そのまま個別に扱う。
    """
    groups: dict[str, list[dict]] = {}
    ungrouped: list[dict] = []
    order: list[str] = []

    for event in events:
        user_id = event.get("source", {}).get("userId")
        if not user_id:
            ungrouped.append(event)
            continue
        if user_id not in groups:
            groups[user_id] = []
            order.append(user_id)
        groups[user_id].append(event)

    merged: list[dict] = []
    for user_id in order:
        group = groups[user_id]
        text_events = [e for e in group if e.get("message", {}).get("type") == "text"]
        photo_events = [e for e in group if e.get("message", {}).get("type") == "image"]

        if len(text_events) == 1 and len(text_events) + len(photo_events) == len(group):
            merged_event = dict(text_events[0])
            merged_event["hasPhoto"] = bool(photo_events)
            merged.append(merged_event)
        else:
            merged.extend(group)

    return merged + ungrouped


def process_memo_event(
    event: dict,
    llm_call: LlmCallClient,
    reply_client: ReplyClient,
    *,
    usage_counter: Optional[UsageCounterProtocol] = None,
    plan: Optional[str] = None,
    month: Optional[str] = None,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    first_generation_notice_store: Optional[FirstGenerationNoticeStoreProtocol] = None,
    gym_area_config_store: Optional[GymAreaConfigStoreProtocol] = None,
    linking_store: Optional[LinkingCodeStoreProtocol] = None,
    purge_throttle: Optional[LinkingCodePurgeThrottle] = None,
    profile_store: Optional[UserProfileStoreProtocol] = None,
    intent_classifier: Optional[ChatbotIntentClassifierProtocol] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    rng: Optional[RandomChoiceSource] = None,
    now: Optional[datetime] = None,
) -> MemoProcessResult:
    """LINEのmessageイベント1件を処理する(署名検証済みの前提)。

    設計上の判断(webhook-processing-flow-design.md準拠):
    1. message.type != "text" のイベント(画像単体送信等)は本フローの対象外とし、
       返信を送らずhandled=Falseで返す。
    2. has_photoはイベント側の付随情報として受け取る(束ね方自体は残課題、
       webhook-processing-flow-design.md「残課題」参照)。
    2.45. linking-code-reissue-command-design.md準拠。本文が「コード再発行」(NFKC正規化+
       strip()後の完全一致)の場合、linking_storeが渡されていれば(未接続時は従来通り
       素通りしFAQ判定・既存フローへフォールスルーする)、LLM呼び出し・月間カウント増分を
       一切行わず、そのユーザー宛の未使用の古いコードを削除してから新しいコードを発行し
       (reissue_linking_code()、issue_linking_code_on_follow()と同じ`follow`イベント不要の
       経路)、案内文を直接返信して処理を終える(reissued_linking_code=発行したコード)。
       2.5節のFAQコマンド判定より前に判定する(「コード再発行」はFAQ項目の文言
       「Q1」〜「Q6」「FAQ」と衝突しないため順序自体に優先度上の意味はないが、design 4節の
       記載順に合わせた)。
    2.5. owner-faq-routing-design.md準拠。本文が「FAQ」または「Q1」〜「Q6」に一致する
       場合、LLM呼び出し・生成一時停止/決済失敗制限モードの判定・月間カウント増分を
       一切行わず、FAQメニューまたは該当項目の回答を直接返信して処理を終える
       (owner_faq_action="menu"|"Q1"〜"Q6")。本ventureには来店客に相当する層がおらず
       送信者は常に契約者本人であるため、owner_user_idのような絞り込みは行わない。
    2.6. intent_classifierが渡された場合のみ、chatbot-intent-router-webhook-wiring-
       design.md準拠で自由入力テキストの意図分類(CHATBOT_INTENT_VALUES)を行う。
       分類結果が"post_generation_request"以外(FAQ 3分類・other_needs_human)の場合は
       route_chatbot_intent()に委譲し、LLM呼び出し・月間カウント増分等は一切行わず
       ここで処理を終える。ただしother_needs_humanでescalation_push_client未接続の
       場合はroute_chatbot_intent()を呼ばず(push_client必須のためValueErrorになる)、
       運営者通知を送らずにOTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXTのみ返す(design 5節、
       無応答放置よりも通知漏れを許容する安全側フォールバック)。分類結果が
       "post_generation_request"の場合は下の既存フローへそのままフォールスルーし、
       生成成功時(status=="generated")の返信文組み立て直後(4節参照)に
       append_faq_followup_hint()を適用する。intent_classifier未指定時(既存呼び出し元)
       は本節の判定自体を一切行わず、既存の挙動を変えない。intent_classifier.classify()
       自体がLlmApiErrorを送出した場合は_classify_intent_with_retry()が即時1回のみ
       リトライし(3節の即時リトライ方針と同じ)、2回とも失敗した場合はchatbot_intentを
       Noneのまま下の既存フロー(post_generation_request相当)へフォールスルーする
       (design 5節フェーズ246追記、無応答よりも通常の投稿文生成を試みる方を優先する)。
    3. LLM呼び出し結果を検証し、エラーがあれば同一入力で1回だけ再生成をリクエストする
       (json-output-retry-fallback.mdの「同一入力で1回だけ」方針をline-reservation-aiと
       同じ形で採用。再生成後もエラーが残る場合は安全側に倒し、定型の再送依頼文言を返す)。
    4. usage_counter・planが渡された場合のみ、月間生成回数カウント・上限接近通知
       (limit-approaching-notification-design.md)を行う。カウント対象はstatus=="generated"の
       場合のみとし、返信本文組み立て直後(2節の方針通り)にインクリメントする。
       usage_counterがNoneの場合(未接続時)はカウント処理自体をスキップする。
       plan判定にはprofile_store(渡された場合のみ)によるユーザーごとの実際のプラン
       (checkout-session-plan-selection-design.md、フェーズ152でuser_profile/{user_id}.planに
       書き込まれる値)を優先する。profile_store未指定、またはそのユーザーにplanが
       未記録(トライアル中で未購入等)の場合は、引数`plan`(呼び出し元が全イベント一律で
       渡す従来値、複数プラン混在のバッチでは不正確になりうる)にフォールバックする
       (詳細はcheckout-session-plan-selection-design.md「残課題」参照)。
    5. status=cancellation_intent/downgrade_intent/cancellation_unclearの場合、
       portal_link_providerが渡されていればsubscription_procedure_notice.body中の
       ポータルURLプレースホルダを実URLへ置換する(subscription-cancellation-flow-design.md、
       render_subscription_procedure_notice参照)。未接続時は安全側フォールバック文言を返す。
    6. usage_counter・first_generation_notice_storeが渡された場合のみ、そのユーザーにとって
       最初の生成成功時(status=="generated"かつusage_counterのカウントが増分前0)に限り、
       確認案内を返信の末尾に1回だけ付記する(onboarding-settings-and-self-check-design.md、
       first-generation-notice-implementation-design.md参照)。increment前のカウントで
       判定するため、この判定は5.のカウント増分ブロックより前に行う必要がある。
       ジム名・地域名設定有無(gym_area_configured)はgym_area_config_storeが渡された場合のみ
       store.is_configured(user_id)から取得し、未接続時(None)は従来通り「設定済み」を
       既定値として扱う(未接続時に誤って未設定の注意喚起を出さない安全側の挙動、
       first-generation-notice-implementation-design.md 5節参照)。
       確認案内送信フラグの書き込み自体は、5.のカウント増分と合わせて行う(下記参照)。
       usage_counterとfirst_generation_notice_storeに同一インスタンス(実Firestoreの単一
       ドキュメントに相当)が渡され、かつそのインスタンスがincrement_and_mark_notice()を
       実装している場合は、count増分とnotice_sent更新を単一の書き込み呼び出しにまとめる
       (first-generation-notice-implementation-design.md 3節「書き込みの原子性」準拠)。
       それ以外(異なる2つのストアが渡された場合、または未実装の場合)は従来通り
       mark_sent()とincrement()を別々に呼ぶ2ステップのままとする。
    7. linking_store・purge_throttleが両方渡された場合のみ、本メモ処理の本題(LLM呼び出し・
       返信)に先立ってpurge_expired_links()の便乗トリガー(1時間間引き)を実行する
       (linking-code-purge-trigger-design.md準拠)。いずれかがNoneの場合(未接続時・
       テストで不要な場合)はスキップし、既存の呼び出し元への影響はない。
    8. usage_counterがトライアル終了通知の送信済みフラグ・アップグレード日時に対応している
       場合のみ、_is_generation_paused()でトライアル終了(条件A/Bいずれか)後かつ未
       アップグレードかを判定する(trial-end-notification-design.md 4節「生成一時停止」)。
       該当する場合はLLM呼び出し自体を行わず、GENERATION_PAUSED_MESSAGEを返信して
       即座に処理を終える(月間カウント・トライアル生成回数カウントも増分しない)。
    9. usage_counterが決済失敗検知時刻に対応している場合のみ、_is_payment_suspended()で
       決済失敗検知からPAYMENT_FAILURE_GRACE_PERIOD_DAYS(7日)以上経過した制限モードかを
       判定する(payment-failure-dunning-design.md 3節「段階3」)。該当する場合は8と同様、
       LLM呼び出し・各種カウント増分を一切行わず、render_payment_suspended_message()
       (フェーズ123、5節「CTAリンクの実装課題」)が組み立てた文言を返信して即座に処理を
       終える。portal_link_providerが渡されていれば5.と同じStripeカスタマーポータルの
       実URLへ差し込み、未接続・取得失敗時はPORTAL_LINK_UNAVAILABLE_FALLBACKへ全文
       差し替える。8のトライアル未アップグレード判定(get_upgraded_atがNone前提)とは
       前提条件が排他的(本判定は既に有料転換済みのユーザーのみが対象)であるため、両者が
       同時にTrueになることは想定しない。
    10. usage_counterが解約確定時刻(subscription_canceled_at)に対応している場合のみ、
       _is_subscription_canceled()で`customer.subscription.deleted`受信済みかを判定する
       (subscription-canceled-immediate-block-design.md)。該当する場合は8・9より先に
       (トライアル進捗・決済失敗猶予期間の状態によらず)判定し、LLM呼び出し・各種
       カウント増分を一切行わずSUBSCRIPTION_CANCELED_MESSAGEを返信して即座に処理を終える。
       kura-pashaフェーズ188で発見された「解約という終端イベントが専用分岐を持たず
       既存の判定(トライアル進捗・決済失敗)に紛れて扱われ、解約後も生成を使い続けられて
       しまう」パターンの横展開対応(本ventureは元々kura-pashaのようなsubscription_status
       列挙型ではなく個別タイムスタンプの組み合わせで状態を表現していたため、解約確定の
       検知自体がどの既存フィールドにも紐付いておらず、8・9より広く「無期限に生成を
       使い続けられる」欠落だった)。
    """
    if linking_store is not None and purge_throttle is not None:
        purge_throttle.maybe_run(linking_store, now or datetime.now(timezone(timedelta(hours=9))))

    message = event.get("message", {})
    if message.get("type") != "text":
        return MemoProcessResult(handled=False, reply_sent=False, reply_text=None)

    reply_token = event["replyToken"]
    memo_text = message["text"]
    has_photo = bool(event.get("hasPhoto", False))
    user_id_for_pause_check = event.get("source", {}).get("userId")

    # linking-code-reissue-command-design.md準拠(4節の配線方針)。linking_store未接続時は
    # 安全側で判定自体をスキップし、既存の呼び出し元への影響を一切与えない。
    if linking_store is not None and is_linking_code_reissue_trigger(memo_text) and user_id_for_pause_check:
        resolved_rng = rng if rng is not None else random.Random()
        reissued_code = reissue_linking_code(
            user_id_for_pause_check, linking_store, now or datetime.now(timezone(timedelta(hours=9))), resolved_rng
        )
        reissue_message = render_linking_code_reissue_message(reissued_code)
        reply_sent = _reply_with_retry(reply_client, reply_token, reissue_message)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=reissue_message if reply_sent else None,
            reissued_linking_code=reissued_code,
        )

    # owner-faq-routing-design.md準拠。本ventureには来店客に相当する層がおらず、
    # メッセージ送信者は常に契約者本人であるため、owner_user_idのような絞り込み判定は
    # 不要(line-reservation-ai・kura-pashaとの違い)。LLM呼び出し・月間カウント増分より
    # 前に判定し、一致する場合はここで応答を完結させる。一時停止・制限モードの判定より
    # 先に行う(design 2節「優先順位」参照。Q2・Q3の内容がまさに一時停止・制限モード中の
    # 契約者が知りたい内容であり、副作用を持たないコマンドのため優先させても安全)。
    if is_owner_faq_menu_trigger(memo_text):
        reply_sent = _reply_with_retry(reply_client, reply_token, render_owner_faq_menu_message())
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=render_owner_faq_menu_message() if reply_sent else None,
            owner_faq_action="menu",
        )
    owner_faq_code = match_owner_faq_item_code(memo_text)
    if owner_faq_code is not None:
        answer_message = render_owner_faq_answer_message(owner_faq_code)
        reply_sent = _reply_with_retry(reply_client, reply_token, answer_message)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=answer_message if reply_sent else None,
            owner_faq_action=owner_faq_code,
        )

    if _is_subscription_canceled(usage_counter, user_id_for_pause_check):
        reply_sent = _reply_with_retry(reply_client, reply_token, SUBSCRIPTION_CANCELED_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=SUBSCRIPTION_CANCELED_MESSAGE if reply_sent else None,
            subscription_canceled=True,
        )

    if _is_generation_paused(usage_counter, user_id_for_pause_check):
        reply_sent = _reply_with_retry(reply_client, reply_token, GENERATION_PAUSED_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=GENERATION_PAUSED_MESSAGE if reply_sent else None,
            generation_paused=True,
        )

    if _is_payment_suspended(usage_counter, user_id_for_pause_check, now):
        payment_suspended_message = render_payment_suspended_message(
            portal_link_provider, user_id_for_pause_check
        )
        reply_sent = _reply_with_retry(reply_client, reply_token, payment_suspended_message)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=payment_suspended_message if reply_sent else None,
            payment_suspended=True,
        )

    chatbot_intent = None
    if intent_classifier is not None:
        chatbot_intent = _classify_intent_with_retry(intent_classifier, memo_text)
        if chatbot_intent is not None and chatbot_intent != "post_generation_request":
            if chatbot_intent == "other_needs_human" and escalation_push_client is None:
                reply_text = OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT
            else:
                reply_text = route_chatbot_intent(
                    chatbot_intent,
                    user_id=user_id_for_pause_check,
                    memo_text=memo_text,
                    push_client=escalation_push_client,
                )
            reply_sent = _reply_with_retry(reply_client, reply_token, reply_text)
            return MemoProcessResult(
                handled=True, reply_sent=reply_sent,
                reply_text=reply_text if reply_sent else None,
                chatbot_intent=chatbot_intent,
            )

    try:
        instance = _generate_with_api_retry(llm_call, memo_text, has_photo)
    except LlmApiError:
        reply_sent = _reply_with_retry(reply_client, reply_token, API_FAILURE_FALLBACK_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=API_FAILURE_FALLBACK_MESSAGE if reply_sent else None, api_failure=True,
        )

    errors = validate_llm_output(instance)
    retried = False

    if errors:
        retried = True
        try:
            instance = _generate_with_api_retry(
                llm_call, memo_text, has_photo, retry_context=_summarize_errors_for_retry(errors)
            )
        except LlmApiError:
            reply_sent = _reply_with_retry(reply_client, reply_token, API_FAILURE_FALLBACK_MESSAGE)
            return MemoProcessResult(
                handled=True, reply_sent=reply_sent,
                reply_text=API_FAILURE_FALLBACK_MESSAGE if reply_sent else None,
                retried=retried, api_failure=True,
            )
        errors = validate_llm_output(instance)

    if errors:
        fallback_message = (
            LENGTH_LIMIT_FALLBACK_MESSAGE if _is_length_limit_error(errors)
            else VALIDATION_FAILURE_FALLBACK_MESSAGE
        )
        reply_sent = _reply_with_retry(reply_client, reply_token, fallback_message)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=fallback_message if reply_sent else None,
            validation_errors=errors, retried=retried,
        )

    reply_text = format_reply_text(
        instance,
        portal_link_provider=portal_link_provider,
        user_id=event.get("source", {}).get("userId"),
    )
    if chatbot_intent == "post_generation_request" and instance["status"] == "generated":
        reply_text = append_faq_followup_hint(reply_text)
    should_mark_notice_sent = False
    notice_user_id = None
    if (
        instance["status"] == "generated"
        and usage_counter is not None
        and first_generation_notice_store is not None
    ):
        user_id = event.get("source", {}).get("userId")
        if user_id:
            is_first_generation = usage_counter.get_count(user_id, month or current_month_jst()) == 0
            if is_first_generation and not first_generation_notice_store.has_sent(user_id):
                gym_area_configured = (
                    True if gym_area_config_store is None
                    else gym_area_config_store.is_configured(user_id)
                )
                reply_text = append_first_generation_notice(reply_text, gym_area_configured)
                should_mark_notice_sent = True
                notice_user_id = user_id

    # trial-start-anchor-decision.md 3節: trial_start_atはfirst_generation_notice_sentと同じ
    # トリガー(should_mark_notice_sent、初回生成成功時)で1回だけ書き込む。
    trial_start_at_value = (
        (now or datetime.now(timezone(timedelta(hours=9)))) if should_mark_notice_sent else None
    )

    # checkout-session-plan-selection-design.md(フェーズ152): profile_storeが渡され、かつ
    # そのユーザーのplanが記録済み(実際にCheckout Session経由で契約済み)であれば、引数
    # `plan`(呼び出し元がバッチ全体に一律で渡す従来値)より優先する。未記録(トライアル中等)
    # またはprofile_store未指定の場合は、従来通り引数`plan`にフォールバックする(後方互換、
    # profile_storeを渡さない既存の呼び出し元・テストは挙動不変)。
    resolved_plan = plan
    if profile_store is not None and hasattr(profile_store, "get_plan"):
        plan_lookup_user_id = event.get("source", {}).get("userId")
        if plan_lookup_user_id:
            stored_plan = profile_store.get_plan(plan_lookup_user_id)
            if stored_plan is not None:
                resolved_plan = stored_plan

    notice_marked_atomically = False
    if instance["status"] == "generated" and usage_counter is not None and resolved_plan is not None:
        user_id = event.get("source", {}).get("userId")
        if user_id:
            if (
                usage_counter is first_generation_notice_store
                and hasattr(usage_counter, "increment_and_mark_notice")
            ):
                # usage_counterとfirst_generation_notice_storeが同一インスタンス(実Firestoreの
                # 単一ドキュメントに相当)の場合は、notice_sentを更新する必要があるかに関わらず
                # 常にincrement_and_mark_notice()の単一呼び出しでcount増分を行う
                # (mark_notice_sent=Falseのときはフラグ更新なしの単なるcount増分として働く)。
                # trial_start_atも同一書き込みに相乗りさせる(trial-start-anchor-decision.md 3節)。
                count = usage_counter.increment_and_mark_notice(
                    user_id, month or current_month_jst(),
                    mark_notice_sent=should_mark_notice_sent,
                    trial_start_at=trial_start_at_value,
                )
                notice_marked_atomically = should_mark_notice_sent
            else:
                count = usage_counter.increment(user_id, month or current_month_jst())
                if trial_start_at_value is not None and hasattr(usage_counter, "set_trial_start_at_if_unset"):
                    usage_counter.set_trial_start_at_if_unset(user_id, trial_start_at_value)
            # README.mdフェーズ105: トライアル終了通知(trial_end_scheduler.py)の
            # 「投稿文生成: ○回」用に、月次でリセットされない専用カウンタを別途積み上げる。
            # 既に有料転換済み(get_upgraded_atがNoneでない)のユーザーは対象外とし、
            # トライアル中の生成回数のみを数える(hasattr()判定は既存の後方互換パターンを踏襲)。
            if hasattr(usage_counter, "increment_trial_generation_count") and hasattr(
                usage_counter, "get_upgraded_at"
            ):
                if usage_counter.get_upgraded_at(user_id) is None:
                    trial_generation_count = usage_counter.increment_trial_generation_count(user_id)
                    # content-generation-time-estimate.md「複数エリア同時更新時の按分式
                    # (フェーズ109)」: history_rowsの要素数(=更新対象エリア数)をトライアル
                    # 期間中の累計に積み上げる(hasattr()判定は既存の後方互換パターンを踏襲)。
                    trial_area_count = None
                    if hasattr(usage_counter, "increment_trial_area_count"):
                        trial_area_count = usage_counter.increment_trial_area_count(
                            user_id, len(instance["history_rows"])
                        )
                    # trial-end-notification-design.md 2節(A)/TRIAL_GENERATION_LIMIT(5回)到達時:
                    # (B)期間到達用の日次スケジューラ(trial_end_scheduler.py)を待たず、この返信に
                    # 便乗させてトライアル終了通知を送る(trial-end-condition-a-implementation-
                    # design.md参照)。get_trial_end_notified_at()が未設定の場合のみ送信し、
                    # 既に(B)側等で送信済みなら二重送信しない(「いずれか早い方で1回のみ」、2節)。
                    if (
                        trial_generation_count == TRIAL_GENERATION_LIMIT
                        and hasattr(usage_counter, "get_trial_end_notified_at")
                        and hasattr(usage_counter, "set_trial_end_notified_at")
                        and usage_counter.get_trial_end_notified_at(user_id) is None
                    ):
                        notification_now = now or datetime.now(timezone(timedelta(hours=9)))
                        trial_end_message = format_trial_end_notification_message(
                            trial_generation_count, area_count=trial_area_count,
                        )
                        reply_text = f"{reply_text}\n\n{trial_end_message}"
                        usage_counter.set_trial_end_notified_at(user_id, notification_now)
            notice = build_usage_notice(resolved_plan, count)
            if notice:
                reply_text = f"{reply_text}\n\n{notice}"

    if should_mark_notice_sent and not notice_marked_atomically:
        first_generation_notice_store.mark_sent(notice_user_id)

    reply_sent = _reply_with_retry(reply_client, reply_token, reply_text)
    return MemoProcessResult(
        handled=True, reply_sent=reply_sent, reply_text=reply_text if reply_sent else None, retried=retried,
        chatbot_intent=chatbot_intent,
    )


# ---------------------------------------------------------------------------
# Webhook即時ACK・2関数構成への翻案(process-memo-event-async-split-design.md、
# フェーズ370「残課題・次回候補(1)」の実装)
# ---------------------------------------------------------------------------

class PushBackedReplyClient:
    """process_memo_event_async()(Function B相当)がprocess_memo_event()本体を
    変更せずそのまま呼び出せるようにする、ReplyClientプロトコルをpush_client経由で
    満たすアダプタ(process-memo-event-async-split-design.md「既存コードへの影響」節:
    `reply_client`の代わりに`push_client`を渡す形に差し替えるだけで流用できる、の実装)。

    Cloud Tasks経由では`replyToken`(1回限り有効)は伝播されないため、`reply()`に渡される
    `reply_token`は無視し、コンストラクタで固定されたuser_idへ常に
    `push_client.send_message()`で送信する。`_reply_with_retry()`がReplyApiErrorを捕捉して
    1回だけ再試行する既存の挙動をそのまま活かすため、push送信失敗(LinePushDeliveryError)は
    ReplyApiErrorへ変換して再送出する。
    """

    def __init__(self, push_client: LinePushClient, user_id: str) -> None:
        self._push_client = push_client
        self._user_id = user_id

    def reply(self, reply_token: str, message_text: str) -> None:
        try:
            self._push_client.send_message(self._user_id, message_text)
        except LinePushDeliveryError as exc:
            raise ReplyApiError(str(exc)) from exc


def process_memo_event_async(
    event: dict,
    llm_call: LlmCallClient,
    push_client: LinePushClient,
    *,
    usage_counter: Optional[UsageCounterProtocol] = None,
    plan: Optional[str] = None,
    month: Optional[str] = None,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    first_generation_notice_store: Optional[FirstGenerationNoticeStoreProtocol] = None,
    gym_area_config_store: Optional[GymAreaConfigStoreProtocol] = None,
    linking_store: Optional[LinkingCodeStoreProtocol] = None,
    purge_throttle: Optional[LinkingCodePurgeThrottle] = None,
    profile_store: Optional[UserProfileStoreProtocol] = None,
    intent_classifier: Optional[ChatbotIntentClassifierProtocol] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    now: Optional[datetime] = None,
) -> MemoProcessResult:
    """process-memo-event-async-split-design.md「採用方式」のFunction B相当。

    Cloud Tasksキューから起動され、Function A(`receive_webhook`)がenqueueした
    イベント(`source.userId`・`message`本文・`webhookEventId`のみ、`replyToken`は含まない
    設計)を受け取り、`PushBackedReplyClient`経由でPush API送信に差し替えた上で
    `process_memo_event()`本体(経路3・4の分岐・後処理ロジック)をそのまま呼び出す。
    `event`に`replyToken`キーが無い場合でも`process_memo_event()`が要求する必須キーを
    満たすため、未使用のプレースホルダ値(空文字列)を補う。
    """
    user_id = event["source"]["userId"]
    event_for_reply_client = event if "replyToken" in event else {**event, "replyToken": ""}
    return process_memo_event(
        event_for_reply_client,
        llm_call,
        PushBackedReplyClient(push_client, user_id),
        usage_counter=usage_counter,
        plan=plan,
        month=month,
        portal_link_provider=portal_link_provider,
        first_generation_notice_store=first_generation_notice_store,
        gym_area_config_store=gym_area_config_store,
        linking_store=linking_store,
        purge_throttle=purge_throttle,
        profile_store=profile_store,
        intent_classifier=intent_classifier,
        escalation_push_client=escalation_push_client,
        now=now,
    )


# ---------------------------------------------------------------------------
# LINE Webhook `webhookEventId`べき等性対策(line-webhook-event-id-idempotency-design.md参照)
# ---------------------------------------------------------------------------

DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS = 7 * 24 * 60 * 60  # 7日(kura-pashaフェーズ287と同値)


class LineWebhookEventIdStoreProtocol(Protocol):
    """`webhookEventId`の処理済み記録へのアクセスを抽象化するインターフェース
    (line-webhook-event-id-idempotency-design.md 2節)。"""

    def has_processed(self, webhook_event_id: str, *, now: Optional[datetime] = None) -> bool:
        raise NotImplementedError

    def mark_processed(self, webhook_event_id: str, *, now: Optional[datetime] = None) -> None:
        raise NotImplementedError


class InMemoryLineWebhookEventIdStore:
    """検証用のインメモリ実装(stripe_webhook.pyの`InMemoryStripeEventIdStore`・
    kura-pashaの同名クラスと同じ構造)。実Cloud Functions環境ではプロセスをまたいで
    状態が保持されない既知の限界があり、実装はFirestoreアダプタへの差し替えが必要。"""

    def __init__(self, ttl_seconds: int = DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS) -> None:
        self._ttl_seconds = ttl_seconds
        self._processed_at: Dict[str, datetime] = {}

    def has_processed(self, webhook_event_id: str, *, now: Optional[datetime] = None) -> bool:
        processed_at = self._processed_at.get(webhook_event_id)
        if processed_at is None:
            return False
        now = now or datetime.now(timezone.utc)
        if (now - processed_at).total_seconds() <= self._ttl_seconds:
            return True
        # TTL超過: Firestore側でTTLポリシーにより削除された後の状態と同じ扱い(遅延GC)。
        del self._processed_at[webhook_event_id]
        return False

    def mark_processed(self, webhook_event_id: str, *, now: Optional[datetime] = None) -> None:
        self._processed_at[webhook_event_id] = now or datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# dispatch_webhook_events()のFAQ/非FAQ振り分け前処理
# (process-memo-event-async-split-design.md「残課題・次回候補(2)」の実装)
# ---------------------------------------------------------------------------

class TaskAlreadyExistsError(Exception):
    """同名タスクが既にキューに存在する場合に送出される(Cloud Tasks側の重複排除を模す)。
    line-reservation-ai/prototype/cloud_function_webhook.pyの同名クラスと同じ構造。"""


class TaskQueueClient(Protocol):
    def create_task(self, task_name: str, payload: dict) -> None:
        """task_nameが既存であればTaskAlreadyExistsErrorを送出する想定。"""
        ...


class InMemoryTaskQueueClient:
    """検証用のインメモリCloud Tasksクライアント(line-reservation-aiの同名クラスと
    同じ構造、決定的タスク名による重複排除のみを模す)。"""

    def __init__(self) -> None:
        self.created: Dict[str, dict] = {}

    def create_task(self, task_name: str, payload: dict) -> None:
        if task_name in self.created:
            raise TaskAlreadyExistsError(task_name)
        self.created[task_name] = payload


def make_memo_task_name(webhook_event_id: str) -> str:
    """webhookEventIdからCloud Tasksの決定的タスク名を導出する
    (process-memo-event-async-split-design.md「既存コードへの影響」節、
    line-reservation-aiの`make_task_name()`と同じ検証方針をタスク名プレフィックス
    `course-set-pasha-event-`で踏襲する)。"""
    if not webhook_event_id:
        raise ValueError("webhook_event_id must be a non-empty string")
    task_name = f"course-set-pasha-event-{webhook_event_id}"
    if len(task_name) > 500:
        raise ValueError("task_name exceeds Cloud Tasks 500-character limit")
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")
    if not set(task_name) <= allowed:
        raise ValueError(f"task_name contains characters unsupported by Cloud Tasks: {task_name!r}")
    return task_name


def is_sync_faq_memo_event(event: dict) -> bool:
    """merge_text_and_photo_events()適用後のメモイベント1件が、経路2(FAQ固定応答・
    同期reply、process-memo-event-async-split-design.md「採用方式」節)に該当するかを
    判定する。本文が「FAQ」またはQ1〜Q6に一致するテキストイベントのみが対象で、画像が
    束ねられたイベント(hasPhoto=True)は同designの「既存コードへの影響」節が明記する
    「画像付きイベントはFAQ対象外」という確定事項により経路3/4側(非同期)に回す。
    """
    message = event.get("message", {})
    if message.get("type") != "text":
        return False
    if event.get("hasPhoto", False):
        return False
    text = message.get("text", "")
    return is_owner_faq_menu_trigger(text) or match_owner_faq_item_code(text) is not None


# ---------------------------------------------------------------------------
# Webhook本体のイベント種別ディスパッチ(webhook-event-dispatch-design.md参照)
# ---------------------------------------------------------------------------

@dataclass
class DispatchResult:
    """dispatch_webhook_events()の結果(design 2節)。"""

    follow_results: list = field(default_factory=list)
    memo_results: list = field(default_factory=list)
    enqueued_webhook_event_ids: List[str] = field(default_factory=list)
    unfollow_results: list = field(default_factory=list)
    ignored_types: list = field(default_factory=list)
    duplicate_webhook_event_ids: List[str] = field(default_factory=list)
    enqueue_fallback_webhook_event_ids: List[str] = field(default_factory=list)


def dispatch_webhook_events(
    events: list[dict],
    *,
    linking_store: Optional[LinkingCodeStoreProtocol] = None,
    reply_client: Optional[ReplyClient] = None,
    llm_call: Optional[LlmCallClient] = None,
    form_link_provider: Optional[ApplicationFormLinkProvider] = None,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    usage_counter: Optional[UsageCounterProtocol] = None,
    plan: Optional[str] = None,
    month: Optional[str] = None,
    first_generation_notice_store: Optional[FirstGenerationNoticeStoreProtocol] = None,
    gym_area_config_store: Optional[GymAreaConfigStoreProtocol] = None,
    purge_throttle: Optional[LinkingCodePurgeThrottle] = None,
    rng: Optional[RandomChoiceSource] = None,
    profile_store: Optional[UserProfileStoreProtocol] = None,
    deletion_store: Optional[DeletionConfirmationUnreachableAtStoreProtocol] = None,
    intent_classifier: Optional[ChatbotIntentClassifierProtocol] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    webhook_event_id_store: Optional[LineWebhookEventIdStoreProtocol] = None,
    task_queue_client: Optional[TaskQueueClient] = None,
    now: Optional[datetime] = None,
) -> DispatchResult:
    """署名検証済みのWebhookリクエストの`events`配列を、`event["type"]`ごとに
    `process_follow_event()`/`process_memo_event()`へ振り分ける(design 1節)。

    - "follow": そのまま1件ずつ`process_follow_event()`へ渡す(text-image束ねの対象外)。
    - "message": `merge_text_and_photo_events()`で束ねてから`process_memo_event()`へ渡す
      (message イベントのみを事前に絞り込んでから渡すことで、follow イベントが
      `ungrouped`扱いで混入しないようにする)。
    - "unfollow": そのまま1件ずつ`process_unfollow_event()`へ渡す
      (unfollow-event-handling-design.md参照。返信は行わないため`reply_client`は不要)。
    - それ以外の種別(postback・join等)は無視し、`ignored_types`に種別名のみ記録する。
    - `reply_client`/`linking_store`が未接続(follow)、`reply_client`/`llm_call`が
      未接続(message)の場合は、該当種別のイベントを処理せず素通りする(design 1節)。

    `profile_store`はblocked-but-billing-detection-design.md準拠(フェーズ続き)。指定時、
    follow/unfollowイベント受信のたびに`user_profile/{user_id}.is_following`を更新する。
    未指定(`None`)時は従来通り更新を行わない(既存呼び出し経路への後方互換)。

    `intent_classifier`/`escalation_push_client`はchatbot-intent-router-webhook-wiring-
    design.md準拠(フェーズ244で`process_memo_event()`本体に実装済み)。本関数はそのまま
    `process_memo_event()`へ受け渡すのみで、未指定(`None`)時は従来通りの挙動を一切
    変えない(process_memo_event()側の安全側フォールバックに委ねる)。

    `deletion_store`はdeletion-candidate-query-consolidation-decision.md「`MARK_
    UNREACHABLE`候補の扱い」節準拠(aircon-pashaフェーズ321の横展開)。そのまま
    `process_follow_event()`へ受け渡すのみで、未指定(`None`)時は従来通り
    `deletion_confirmation_unreachable_at`のクリアを行わない。

    `webhook_event_id_store`はline-webhook-event-id-idempotency-design.md準拠
    (フェーズ368)。指定時、各イベントの`webhookEventId`が既に処理済みであれば
    ハンドラを一切呼び出さず(副作用ゼロで)スキップし、`result.duplicate_webhook_
    event_ids`に記録する。未指定(`None`)時、または`webhookEventId`が欠落・非文字列の
    場合は従来通りべき等性チェックを行わない(安全側のフォールバック)。

    `task_queue_client`はprocess-memo-event-async-split-design.md「採用方式」節準拠
    (フェーズ372)。指定時、`merge_text_and_photo_events()`適用後のメモイベントを
    `is_sync_faq_memo_event()`で経路2(FAQ固定応答)と経路3/4(意図分類・投稿文生成)に
    振り分け、経路2のみ従来通り`process_memo_event()`で同期replyし、残りは
    `task_queue_client.create_task()`でCloud Tasksへenqueueするのみに留め
    `process_memo_event()`を呼び出さない(enqueueしたwebhookEventIdは
    `result.enqueued_webhook_event_ids`に記録する)。`webhookEventId`が欠落・非文字列で
    タスク名を導出できないイベントは、二重配信保護なしで無応答のまま放置するより安全側として
    従来通り同期処理する(process-memo-event-async-split-design.mdの対象外の異常系)。
    `task_queue_client.create_task()`が`TaskAlreadyExistsError`以外の例外(クォータ超過・
    ネットワーク障害等の一時的エラー)を送出した場合も、同期処理へフォールバックし
    `result.enqueue_fallback_webhook_event_ids`に記録する
    (enqueue-failure-partial-processing-safety-design.md、フェーズ373)。
    未指定(`None`)時は全メモイベントを従来通り同期処理し、挙動を一切変えない。
    """
    result = DispatchResult()

    pending_events = []
    for event in events:
        webhook_event_id = event.get("webhookEventId")
        if (
            webhook_event_id_store is not None
            and isinstance(webhook_event_id, str)
            and webhook_event_id_store.has_processed(webhook_event_id, now=now)
        ):
            result.duplicate_webhook_event_ids.append(webhook_event_id)
            continue
        pending_events.append(event)
    events = pending_events

    for event in events:
        event_type = event.get("type")
        if event_type not in ("follow", "message", "unfollow"):
            result.ignored_types.append(event_type or "unknown")

    def _mark_processed(handled_events: list[dict]) -> None:
        if webhook_event_id_store is None:
            return
        for handled_event in handled_events:
            webhook_event_id = handled_event.get("webhookEventId")
            if isinstance(webhook_event_id, str):
                webhook_event_id_store.mark_processed(webhook_event_id, now=now)

    follow_events = [e for e in events if e.get("type") == "follow"]
    if follow_events and reply_client is not None and linking_store is not None:
        for event in follow_events:
            result.follow_results.append(
                process_follow_event(
                    event,
                    linking_store,
                    reply_client,
                    form_link_provider=form_link_provider,
                    rng=rng,
                    purge_throttle=purge_throttle,
                    profile_store=profile_store,
                    deletion_store=deletion_store,
                    now=now,
                )
            )
        _mark_processed(follow_events)

    message_events = [e for e in events if e.get("type") == "message"]
    if message_events and reply_client is not None and llm_call is not None:
        merged_memo_events = merge_text_and_photo_events(message_events)

        def _process_sync(event: dict) -> None:
            result.memo_results.append(
                process_memo_event(
                    event,
                    llm_call,
                    reply_client,
                    usage_counter=usage_counter,
                    plan=plan,
                    month=month,
                    portal_link_provider=portal_link_provider,
                    first_generation_notice_store=first_generation_notice_store,
                    gym_area_config_store=gym_area_config_store,
                    linking_store=linking_store,
                    purge_throttle=purge_throttle,
                    profile_store=profile_store,
                    intent_classifier=intent_classifier,
                    escalation_push_client=escalation_push_client,
                    now=now,
                )
            )

        if task_queue_client is None:
            for event in merged_memo_events:
                _process_sync(event)
        else:
            for event in merged_memo_events:
                if is_sync_faq_memo_event(event):
                    _process_sync(event)
                    continue
                webhook_event_id = event.get("webhookEventId")
                if not isinstance(webhook_event_id, str) or not webhook_event_id:
                    _process_sync(event)
                    continue
                try:
                    task_queue_client.create_task(
                        make_memo_task_name(webhook_event_id), payload=event
                    )
                    result.enqueued_webhook_event_ids.append(webhook_event_id)
                except TaskAlreadyExistsError:
                    pass
                except Exception:
                    # enqueue-failure-partial-processing-safety-design.md準拠(フェーズ373)。
                    # Cloud Tasks側の一時的なエラー(クォータ超過・ネットワーク障害等)を
                    # 伝播させると、本関数呼び出し元(receive_webhook())がこの時点で
                    # 例外送出となり、同一バッチ内で既に同期replyPushし終えた先行イベント
                    # (経路2・FAQ固定応答)が`_mark_processed()`未到達のままLINE側の
                    # Webhook再送対象になり、FAQ返信が重複送信されるおそれがある
                    # (`_mark_processed(message_events)`はループ全体が例外なく完了した
                    # 場合のみ呼ばれるため)。replyTokenはこの時点でまだ有効な想定のため、
                    # enqueue失敗イベントは安全側としてその場で同期処理にフォールバックし、
                    # バッチ全体の処理を継続する。
                    result.enqueue_fallback_webhook_event_ids.append(webhook_event_id)
                    _logger.warning(
                        "enqueue to Cloud Tasks failed, falling back to synchronous"
                        " processing",
                        extra={
                            "event": "enqueue_fallback_occurred",
                            "webhook_event_id": webhook_event_id,
                        },
                    )
                    _process_sync(event)

        _mark_processed(message_events)

    unfollow_events = [e for e in events if e.get("type") == "unfollow"]
    for event in unfollow_events:
        result.unfollow_results.append(
            process_unfollow_event(event, linking_store, profile_store=profile_store)
        )
    if unfollow_events:
        _mark_processed(unfollow_events)

    return result


# ---------------------------------------------------------------------------
# Webhook本体のHTTPエントリポイント(receive-webhook-http-entry-point-design.md参照)
# ---------------------------------------------------------------------------

@dataclass
class WebhookReceiverResult:
    """receive_webhook()の結果。"""

    status_code: int
    dispatch_result: Optional[DispatchResult] = None
    error: Optional[str] = None


def receive_webhook(
    body: bytes,
    signature_header: Optional[str],
    channel_secret: str,
    *,
    linking_store: Optional[LinkingCodeStoreProtocol] = None,
    reply_client: Optional[ReplyClient] = None,
    llm_call: Optional[LlmCallClient] = None,
    form_link_provider: Optional[ApplicationFormLinkProvider] = None,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    usage_counter: Optional[UsageCounterProtocol] = None,
    plan: Optional[str] = None,
    month: Optional[str] = None,
    first_generation_notice_store: Optional[FirstGenerationNoticeStoreProtocol] = None,
    gym_area_config_store: Optional[GymAreaConfigStoreProtocol] = None,
    purge_throttle: Optional[LinkingCodePurgeThrottle] = None,
    rng: Optional[RandomChoiceSource] = None,
    profile_store: Optional[UserProfileStoreProtocol] = None,
    deletion_store: Optional[DeletionConfirmationUnreachableAtStoreProtocol] = None,
    intent_classifier: Optional[ChatbotIntentClassifierProtocol] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    webhook_event_id_store: Optional[LineWebhookEventIdStoreProtocol] = None,
    now: Optional[datetime] = None,
    task_queue_client: Optional[TaskQueueClient] = None,
    enqueue_fallback_owner_push_client: Optional[LinePushClient] = None,
) -> WebhookReceiverResult:
    """Cloud Functionの本体エントリポイント。生のリクエストボディ(bytes)を受け取り、
    署名検証(verify_line_signature)・JSONパース・dispatch_webhook_events()への配線までを
    行う(webhook-event-dispatch-design.mdまでで未着手だった「実HTTPリクエストのJSONパース
    〜verify_line_signature()との結線」に対応)。

    - 署名検証に失敗した場合は401相当を返し、JSONパース・dispatch_webhook_events()への
      配線を一切行わない(不正なリクエストへの余計な処理を避ける)。
    - 署名検証後にbodyをJSONとしてパースする。パース失敗、または`events`キーが配列でない
      場合は400相当を返す(LINE Platformからの実際のリクエストでは通常発生しないはずの
      異常系だが、エントリポイントとして不正な入力に対しても例外を外に漏らさない設計とする)。
    - 検証・パースに成功した場合はdispatch_webhook_events()にそのまま委譲し200を返す。
      個々のイベント処理内のエラー(LLM API障害・返信API障害等)はprocess_memo_event()/
      process_follow_event()側で既にフォールバック済みのため、ここでは追加のtry/exceptは
      行わない。
    - `profile_store`(blocked-but-billing-detection-design.md)・`deletion_store`
      (deletion-candidate-query-consolidation-decision.md)は、dispatch_webhook_events()
      自体には以前から存在した引数だったが、本関数(receive_webhook())がこれらを宣言・
      転送していなかったため、get_runtime_dependencies()が将来実クライアントを返すように
      なっても本関数経由では一切渡せない欠落配線だった(フェーズ434で発見・解消)。
    - dispatch_webhook_events()の結果にenqueue_fallback_webhook_event_idsが非空で含まれ、
      enqueue_fallback_owner_push_clientが指定されている場合は、enqueue-fallback-owner-
      notification-design.md(フェーズ374)に従いオーナーへdigest通知を1回送る(未指定時は
      何もしない既存の後方互換パターン)。task_queue_clientはdispatch_webhook_events()
      へそのまま委譲する(これまでreceive_webhook()からは配線されていなかったギャップを
      本フェーズで併せて解消した)。
    - 実際のCloud Functions(functions_framework)のリクエストオブジェクトからbody
      (`request.get_data()`)・署名ヘッダ(`request.headers.get("X-Line-Signature")`)を
      取り出してこの関数に渡す薄い配線自体は、実Cloud Functionsデプロイ(オーナー承認待ち)
      後の課題として残る。
    """
    if not verify_line_signature(body, signature_header, channel_secret):
        return WebhookReceiverResult(status_code=401, error="invalid_signature")

    try:
        payload = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return WebhookReceiverResult(status_code=400, error="invalid_json")

    events = payload.get("events") if isinstance(payload, dict) else None
    if not isinstance(events, list):
        return WebhookReceiverResult(status_code=400, error="missing_events")

    dispatch_result = dispatch_webhook_events(
        events,
        linking_store=linking_store,
        reply_client=reply_client,
        llm_call=llm_call,
        form_link_provider=form_link_provider,
        portal_link_provider=portal_link_provider,
        usage_counter=usage_counter,
        plan=plan,
        month=month,
        first_generation_notice_store=first_generation_notice_store,
        gym_area_config_store=gym_area_config_store,
        purge_throttle=purge_throttle,
        rng=rng,
        profile_store=profile_store,
        deletion_store=deletion_store,
        intent_classifier=intent_classifier,
        escalation_push_client=escalation_push_client,
        webhook_event_id_store=webhook_event_id_store,
        now=now,
        task_queue_client=task_queue_client,
    )
    if dispatch_result.enqueue_fallback_webhook_event_ids and enqueue_fallback_owner_push_client is not None:
        from enqueue_fallback_owner_notification import send_enqueue_fallback_owner_notification

        send_enqueue_fallback_owner_notification(
            dispatch_result.enqueue_fallback_webhook_event_ids,
            enqueue_fallback_owner_push_client,
        )
    return WebhookReceiverResult(status_code=200, dispatch_result=dispatch_result)


# ---------------------------------------------------------------------------
# functions_frameworkエントリポイント(receive-webhook-http-entry-point-design.md「残課題」参照)
# ---------------------------------------------------------------------------

def get_runtime_dependencies() -> dict:
    """receive_webhook()に渡す実クライアント一式を組み立てるファクトリ。

    実Firestore・実LINE Messaging API・実LLM API接続は、いずれも実GCPプロジェクト作成・
    実LINE公式アカウント開設(オーナー承認待ち、pending-approval.md参照)後でなければ
    実クライアントを構築できないため、現時点では空の辞書(=全依存関係が未接続の`None`扱い)を
    返す。dispatch_webhook_events()側は`reply_client`/`llm_call`が`None`のときイベント処理を
    スキップする既存の安全側フォールバックを持つため、未接続のまま`main()`を呼び出しても
    例外にはならない。承認・実クレデンシャル取得後は、この関数の中身を実クライアント
    (Firestore版LinkingCodeStore・LINE Reply API版ReplyClient・実LLM呼び出し等)を返すように
    差し替えるだけで`main()`・`receive_webhook()`双方を変更せずに接続できる設計とした。
    """
    return {}


def main(request):
    """Cloud FunctionsのHTTPエントリポイント(`functions_framework`想定)。

    `functions_framework`が渡す`request`はFlaskの`Request`と同じインターフェース
    (`get_data()`・`headers.get(...)`)を持つため、本関数はそのインターフェースにのみ
    依存し`functions_framework`自体をインポートしない(ローカルでの単体テスト時は同じ
    インターフェースを持つ軽量なスタブで代替できる)。

    receive-webhook-http-entry-point-design.md「残課題」で未着手のまま残っていた、
    実リクエストオブジェクトからの`body`(`request.get_data()`)・署名ヘッダ
    (`request.headers.get("X-Line-Signature")`)取り出し配線をここで行い、
    `receive_webhook()`に委譲する。`channel_secret`は環境変数`LINE_CHANNEL_SECRET`から
    取得する(実際の値の取得・保管方法自体は実デプロイ時の設計課題として別途残る)。
    """
    body = request.get_data()
    signature_header = request.headers.get("X-Line-Signature")
    channel_secret = os.environ.get("LINE_CHANNEL_SECRET", "")

    result = receive_webhook(body, signature_header, channel_secret, **get_runtime_dependencies())

    if result.status_code == 200:
        return "OK", 200
    return (result.error or "error"), result.status_code


def _demo() -> None:
    class StubLlmClient:
        """schema/validate_test_cases.pyのG1フィクスチャ相当を返す固定スタブ。"""

        def generate(self, memo_text: str, has_photo: bool, retry_context: Optional[str] = None) -> dict:
            return {
                "status": "generated",
                "out_of_scope_message": None,
                "missing_fields_request": None,
                "sns_post": {
                    "body": "【課題入れ替えのお知らせ】エリアAに新着課題8本追加しました。",
                    "hashtags": ["#ボルダリング", "#新着課題"],
                    "mentions_photo": has_photo,
                },
                "line_web_notice": {"body": "エリアA:新着8本(黄テープ帯)を追加しました。"},
                "history_rows": [
                    {
                        "revision_date": "2026-08-09",
                        "area": "エリアA",
                        "tape_color_or_grade_band": "黄テープ",
                        "count": 8,
                        "feature_keywords": ["ダイナミック"],
                    },
                ],
                "unchanged_areas": [],
                "subscription_procedure_notice": None,
            }

    class StubCancellationLlmClient:
        """schema/validate_test_cases.pyのCI1(cancellation_intent)フィクスチャ相当を返す
        固定スタブ。ポータルURLプレースホルダの置換動作を確認するためのデモ用。"""

        def generate(self, memo_text: str, has_photo: bool, retry_context: Optional[str] = None) -> dict:
            return {
                "status": "cancellation_intent",
                "out_of_scope_message": None,
                "missing_fields_request": None,
                "sns_post": None,
                "line_web_notice": None,
                "history_rows": None,
                "unchanged_areas": [],
                "subscription_procedure_notice": {
                    "kind": "cancellation_intent",
                    "body": (
                        "解約をご希望とのことで承知しました。下記リンクから"
                        f"お手続きください。▼ {PORTAL_LINK_PLACEHOLDER}"
                    ),
                    "includes_portal_link": True,
                },
            }

    reply_client = InMemoryReplyClient()
    event = {
        "replyToken": "demo-reply-token",
        "message": {"type": "text", "text": "エリアA 黄テープ 8本新規、2026/8/9改訂"},
        "hasPhoto": False,
    }
    result = process_memo_event(event, StubLlmClient(), reply_client)
    print(f"handled={result.handled} reply_sent={result.reply_sent}")
    print(result.reply_text)

    image_only_event = {"replyToken": "demo-reply-token-2", "message": {"type": "image"}}
    result2 = process_memo_event(image_only_event, StubLlmClient(), reply_client)
    print(f"\n[image-only event] handled={result2.handled}")

    cancellation_event = {
        "replyToken": "demo-reply-token-3",
        "message": {"type": "text", "text": "解約したいです"},
        "source": {"userId": "demo-user-1"},
    }
    result3 = process_memo_event(
        cancellation_event, StubCancellationLlmClient(), reply_client,
        portal_link_provider=InMemoryPortalLinkProvider(),
    )
    print(f"\n[cancellation, provider接続あり] handled={result3.handled}")
    print(result3.reply_text)

    result4 = process_memo_event(
        cancellation_event, StubCancellationLlmClient(), reply_client,
        portal_link_provider=None,
    )
    print(f"\n[cancellation, provider未接続] handled={result4.handled}")
    print(result4.reply_text)


if __name__ == "__main__":
    _demo()
