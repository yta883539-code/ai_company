"""kura-pasha LINE Messaging Webhook層の基盤部分(フェーズ62)。

trial-end-notification-design.md「6. 今後の課題」で繰り返し残っていた「本venture自体に
LINE Webhook層(cloud_function_webhook.py相当)が存在しない」というギャップに対応する
最初の一歩。aircon-pashaのwebhook-http-entry-point-design.md(フェーズ115)・
trial-end-condition-a-cta-design.md(フェーズ137)と同じ構成要素を踏襲するが、本venture側は
process_memo_event()本体(LLM呼び出し・schema/output.schema.jsonの17通りのstatus分岐を
テキスト返信へ変換する処理)がまだ存在しないため、本フェーズは以下の基盤部品のみに
スコープを絞る。

1. verify_line_signature(): 署名検証(line-reservation-ai/course-set-pasha/aircon-pashaと
   同じHMAC-SHA256実装)。
2. QuickReplyButton / ReplyClient / InMemoryReplyClient: 返信へpostbackボタンを添付する
   ための抽象化(aircon-pashaのReplyClient.quick_reply引数と同じ設計)。
3. format_trial_end_notification_message(): trial-end-notification-design.md 3節の
   通知文言を実装する(経路(A)生涯最初の生成完了時の返信への便乗、経路(B)期間到達時の
   プッシュ送信のいずれからも呼び出せる共通関数)。

process_memo_event()本体(LLM出力の17通りのstatus分岐をテキストへ変換する処理)・
receive_webhook()(HTTPエントリポイント)・dispatch_webhook_events()は本フェーズの対象外
とし、次の課題として残す(README.md参照)。実LINE Messaging API接続・実チャネルシークレット
の取得はいずれもオーナー承認待ち(pending-approval.md参照)のため、本モジュールは検証用の
InMemory実装にとどめる。
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import random
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Protocol, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "schema"))

from checkout_session import (
    DEFAULT_CHECKOUT_PLAN,
    START_CHECKOUT_POSTBACK_DATA,
    build_checkout_session_params,
    parse_start_checkout_postback_data,
)
from blocked_but_billing_owner_notification import clear_blocked_but_billing_owner_notified_at
from deletion_candidate_final_confirmation import clear_deletion_confirmation_unreachable_at
from chatbot_intent_router import (  # noqa: E402
    OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT,
    append_faq_followup_hint,
    route_chatbot_intent,
)
from payment_failure_notification import PAYMENT_SUSPENDED_NOTICE
from post_generation_checks import run_all_checks
from usage_counter_workshop import (
    MESSAGE_CONTEXT_CLOSURE_PERIOD_ACTIVE,
    MESSAGE_CONTEXT_CLOSURE_PERIOD_REGISTRATION_CONFIRMATION,
    MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_CONFIRMATION,
    MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_EXPIRED_NOTICE,
    MESSAGE_CONTEXT_MEMBER_RETENTION_NOTICE,
    PROFILE_COLLECTION_STEP_AWAITING_EMAIL,
    PROFILE_COLLECTION_STEP_AWAITING_NAME,
    PROFILE_COLLECTION_STEP_AWAITING_USAGE_TYPE,
    PROFILE_COLLECTION_STEP_COMPLETED,
    MemberRemovedError,
    PaymentSuspendedError,
    REMOVED_MEMBER_NOTICE,
    SUBSCRIPTION_CANCELED_NOTICE,
    SubscriptionCanceledError,
    TrialPeriodOverError,
    UsageCheckResult,
    UsageCounterStoreProtocol,
    UserProfileStoreProtocol,
    WorkshopNotLinkedError,
    WorkshopStoreProtocol,
    apply_closure_period_registration,
    apply_contractor_transfer,
    cancel_pending_closure_period_registration,
    cancel_pending_contractor_transfer,
    is_within_closure_period,
    resolve_contractor_transfer_target,
    select_message_context,
    start_pending_closure_period_registration,
    start_pending_contractor_transfer,
)
from owner_faq_router import (  # noqa: E402
    is_owner_faq_menu_trigger,
    match_owner_faq_item_code,
    render_owner_faq_answer_message,
    render_owner_faq_menu_message,
)
from subscription_cancellation_notification import (  # noqa: E402
    LinePushClient,
    LinePushDeliveryError,
)
from validate_test_cases import (  # noqa: E402
    SCHEMA,
    validate_against_schema,
    validate_cross_field_rules,
)
from workshop_linking import (  # noqa: E402
    MAX_MEMBER_COUNT,
    LinkingCodeStoreProtocol,
    RandomChoiceSource,
    add_member_from_invite_code,
    create_workshop_from_linking_code,
    issue_invite_code_for_workshop,
    issue_linking_code_on_follow,
)

_logger = logging.getLogger(__name__)


def verify_line_signature(
    body: bytes, signature_header: Optional[str], channel_secret: str
) -> bool:
    """line-reservation-ai/course-set-pasha/aircon-pashaと同じHMAC-SHA256実装。

    - signature_headerが空(None・空文字列)の場合は即False。
    - channel_secretでのHMAC-SHA256署名をBase64エンコードした値と、
      signature_headerをhmac.compare_digest()で比較する(タイミング攻撃対策)。
    - 実際のchannel_secretの値はLINE公式アカウント開設(アカウント作成、オーナー承認待ち)
      後に得られる値のため、検証ロジック自体はここで実装するが実運用の検証はその後になる。
    """
    if not signature_header:
        return False
    digest = hmac.new(channel_secret.encode("utf-8"), body, hashlib.sha256).digest()
    expected = base64.b64encode(digest).decode("utf-8")
    return hmac.compare_digest(expected, signature_header)


@dataclass(frozen=True)
class QuickReplyButton:
    """テキスト返信・プッシュメッセージに添付するpostbackボタン1個分
    (trial-end-notification-design.md 3節・3.1節)。aircon-pashaの同名クラスと同じ設計だが、
    本ventureは複数プランの出し分け(aircon-pashaのcheckout-session-plan-selection-
    design.md相当)を採用していないため、ボタン1個分の単純な構造にとどめる。
    """

    label: str
    postback_data: str


class ReplyClient(Protocol):
    #  push-delivery-quick-reply-cta-text-mismatch-design.md(フェーズ続き392・393)対応:
    #  quick_replyを実際に添付できない実装(PushBackedReplyClient)はFalseを上書きする。
    #  呼び出し側は`getattr(reply_client, "supports_quick_reply", True)`で参照し、
    #  本属性を持たない他のReplyClient実装(テスト用スタブ等)はTrue相当として扱う。
    supports_quick_reply: bool = True

    def reply(
        self,
        reply_token: str,
        message_text: str,
        *,
        quick_reply: Optional[QuickReplyButton] = None,
    ) -> None:
        """呼び出し自体が失敗した場合は例外を送出する契約とする(実LINE API接続は
        オーナー承認待ちのため未実装)。quick_replyが渡された場合、実装側はLINE
        Messaging APIのテキストメッセージオブジェクトに`quickReply.items`として
        1件分のpostbackアクションを追加する想定。"""
        ...


class InMemoryReplyClient:
    """実LINE API接続の代わりに送信内容を記録するだけの検証用クライアント。

    `sent`は`(reply_token, message_text)`の2要素タプル、quick_replyは別属性
    `quick_replies_sent`(indexが`sent`と対応)に記録する(aircon-pashaの
    InMemoryReplyClientと同じ方針)。
    """

    supports_quick_reply = True

    def __init__(self) -> None:
        self.sent: List[Tuple[str, str]] = []
        self.quick_replies_sent: List[Optional[QuickReplyButton]] = []

    def reply(
        self,
        reply_token: str,
        message_text: str,
        *,
        quick_reply: Optional[QuickReplyButton] = None,
    ) -> None:
        self.sent.append((reply_token, message_text))
        self.quick_replies_sent.append(quick_reply)


# trial-end-notification-design.md 3節。checkout_session.START_CHECKOUT_POSTBACK_DATA
# (フェーズ61、"action=start_checkout")と揃える(プラン未指定の汎用ボタン、
# parse_start_checkout_postback_data()がDEFAULT_CHECKOUT_PLANとして解釈する)。
TRIAL_END_BUTTON_LABEL = "有料プランへ進む"
TRIAL_END_QUICK_REPLY = QuickReplyButton(
    label=TRIAL_END_BUTTON_LABEL, postback_data=START_CHECKOUT_POSTBACK_DATA
)

# content-generation-time-estimate.md(フェーズ18)「1回あたり平均20分と仮定」の仮置き値。
_MINUTES_PER_GENERATION = 20


def format_trial_end_notification_message(
    generation_count: int, *, can_attach_button: bool = True,
) -> str:
    """trial-end-notification-design.md 3節の通知文言を組み立てる。

    generation_count: これまでの生成実績回数。経路(A)(生涯最初の生成完了)では常に1、
    経路(B)(30日間一度も生成されないまま期間到達)では常に0として呼び出す想定(design 2節)。
    0の場合は「浮いた事務作業時間の目安」の行を省略する(design 3節: 浮いた時間が0分と
    なり訴求にならないため省略する分岐)。ボタン本体(TRIAL_END_QUICK_REPLY)はLINEの
    quickReplyとして別途添付する想定のため、本文中には実際のURLやpostbackデータそのものを
    埋め込まない(aircon-pashaと同じ方針)。

    can_attach_button: push-delivery-quick-reply-cta-text-mismatch-design.md
    (フェーズ続き392・393)対応。呼び出し元がquick_replyを実際に添付できない配信経路
    (PushBackedReplyClient、`reply_client.supports_quick_reply is False`)経由の場合は
    Falseを渡す。Falseの場合、本文は「下のボタンから」という実在しないボタンへの言及を
    含まない代替文言に差し替わる(デザイン文書の対応方針1「本文の出し分け」を採用)。
    """
    if generation_count < 0:
        raise ValueError(f"generation_count must be >= 0: {generation_count!r}")
    lines = [
        "【鞍パシャッと】無料トライアル、お疲れさまでした!",
        "",
        "これまでの生成実績:",
        f"・受注内容整理メモ・納品案内・お手入れ案内の生成: {generation_count}回",
    ]
    if generation_count > 0:
        minutes = generation_count * _MINUTES_PER_GENERATION
        lines += [
            "",
            f"浮いた事務作業時間の目安: 約{minutes}分(1回あたり平均20分と仮定、"
            "content-generation-time-estimate.md参照)",
        ]
    if can_attach_button:
        lines += [
            "",
            "引き続きご利用いただく場合は、下のボタンから有料プランをお選びください。",
            "このまま何もしなければ自動課金は発生せず、生成のみ一時停止となります。",
        ]
    else:
        lines += [
            "",
            "引き続きご利用いただく場合は、有料プランへのお申し込みが必要です。",
            "このまま何もしなければ自動課金は発生せず、生成のみ一時停止となります。",
        ]
    return "\n".join(lines)


def format_limit_approaching_notice(usage: UsageCheckResult, is_trial: bool) -> Optional[str]:
    """limit-approaching-notification-design.md 3節・4節・6節の通知文言を組み立てる。

    `check_and_increment_usage()`が返す`UsageCheckResult`をそのまま入力とする。
    - 残り1回(`count_after_increment == monthly_limit - 1`)に達した生成完了時点:
      上限接近の事前通知文言を返す。
    - 上限を超えた(`count_after_increment > monthly_limit`)生成完了時点:
      従量課金発生の通知文言を返す。
    - それ以外: Noneを返す(呼び出し側は追記しない)。
    `monthly_limit <= 1`の場合は「残り1回」判定自体が成立しない(design 4節のガード)ため
    上限超過判定のみ行う。

    `is_trial`(フェーズ74、design 6節): 呼び出し側が`workshop_store.
    get_subscription_status(workshop_id) != "active"`(`process_generation_request()`が
    トライアル終了判定〈`is_trial_period_over`〉と組み合わせて既に使っている判定式と同じ)を
    渡す想定。design 5節で残っていた課題の通り、トライアル中のworkshopはcraftsman-account-
    linking-design.md 7節の通り仮のplan_id(`"light"`)で上限判定が行われているだけで、
    実際には有償契約が未確定な状態のため、「上限到達後は追加料金」という表現は不正確
    (現実には従量課金ではなくトライアル終了・有償プラン開始が必要)である。`is_trial=True`
    の場合は従量単価(`overage_price_jpy`)に触れず、トライアル終了後は有料プランへの
    申し込みが必要である旨に差し替える。`is_trial=False`(`subscription_status=="active"`)
    の場合は従来通りの従量課金文言を返す。
    """
    if is_trial:
        if usage.monthly_limit - 1 >= 1 and usage.count_after_increment == usage.monthly_limit - 1:
            return (
                "※トライアル期間中にご利用いただける生成回数は残り1回です"
                "(トライアル終了後も引き続きご利用いただくには有料プランへのお申し込みが"
                "必要です)"
            )
        if usage.count_after_increment > usage.monthly_limit:
            return (
                "※トライアル期間中にご利用いただける生成回数の上限に達しました。"
                "引き続きご利用いただくには有料プランへのお申し込みが必要です"
            )
        return None
    if usage.monthly_limit - 1 >= 1 and usage.count_after_increment == usage.monthly_limit - 1:
        return (
            "※今月の生成回数は残り1回です"
            f"(上限到達後は1回あたり{usage.overage_price_jpy}円の追加料金がかかります)"
        )
    if usage.count_after_increment > usage.monthly_limit:
        return (
            "※今月の無料生成回数の上限を超えたため、"
            f"本回は追加料金{usage.overage_price_jpy}円が発生します"
        )
    return None


# ---------------------------------------------------------------------------
# process_follow_event()(フェーズ68)
#
# フェーズ66「次の課題」に残っていた「process_follow_event()自体(workshop_linking.pyを
# cloud_function_webhook.pyへ配線する処理)は未着手」に着手する。craftsman-account-
# linking-design.md 2節の通り、本ventureはaircon-pashaのような申込フォーム主導ではなく
# course-set-pashaと同じ「LINE友だち追加時にコードを発行する」方式を踏襲するが、
# 解決先が申込フォームではなく本venture固有のworkshop新規作成(design 3節)である点が
# 差分となる(prototype/workshop_linking.pyのcreate_workshop_from_linking_code()参照)。
# 友だち追加直後に届いたコードを職人がトーク上に送り返した際の解決(message event側での
# ルーティング)自体は本フェーズの対象外とし、引き続き次の課題として残す(README.md参照)。
# ---------------------------------------------------------------------------

def format_follow_welcome_message(linking_code: str) -> str:
    """craftsman-account-linking-design.md 2節のウェルカムメッセージ本文を組み立てる。

    course-set-pashaのformat_welcome_message()と異なり、本ventureには申込フォームが
    存在せず連携コードはこのままLINEトーク上に送り返してもらう想定(design 1節)のため、
    フォームURLの差し込みは行わない(固定テンプレート+コード埋め込みのみ)。

    末尾のFAQ案内文は、owner-faq-routing-design.md 6節が残課題としていた「『FAQ』という
    単語自体を契約者が思いつかない可能性があり、コマンドの存在をどう周知するか」への対応
    (course-set-pashaのformat_welcome_message()と同じ考え方)。本venture固有の唯一確実な
    初回導線であるこのウェルカムメッセージの末尾に追記した。
    """
    return (
        "鞍パシャッと 友だち追加ありがとうございます!\n\n"
        "このサービスは、依頼内容の簡単なメモを送るだけで受注内容整理メモ・納品案内・"
        "お手入れ案内の下書きをまとめて生成するツールです。\n\n"
        "ご利用開始には、下記の連携コードをこのままこのトークに送信してください"
        "(24時間有効・1回限り)。\n\n"
        f"連携コード: {linking_code}\n\n"
        "コードの有効期限が切れた場合は、もう一度このトークを開くと新しいコードが届きます。\n\n"
        "ご利用方法などのご質問は、トークルームで「FAQ」と送信するといつでもご案内します。"
    )


@dataclass
class FollowProcessResult:
    """process_follow_event()の結果(design 2節)。course-set-pashaのFollowProcessResultと
    同じ構造だが、purge_throttle便乗パージは本venture未着手(該当する設計・残課題自体が
    存在しない)のため対象外とする(profile_storeによるis_following復帰は
    blocked-but-billing-detection-design.md フェーズ80で追加した)。"""

    handled: bool
    reply_sent: bool
    linking_code: Optional[str] = None


def process_follow_event(
    event: dict,
    linking_store: LinkingCodeStoreProtocol,
    reply_client: ReplyClient,
    *,
    rng: Optional[RandomChoiceSource] = None,
    now: Optional[datetime] = None,
    profile_store: Optional[UserProfileStoreProtocol] = None,
    workshop_store: Optional[WorkshopStoreProtocol] = None,
) -> FollowProcessResult:
    """LINEの`follow`イベント1件を処理する(署名検証済みの前提、design 2節)。

    1. `event["type"] != "follow"`の場合は対象外としhandled=Falseで返す。
    2. `source.userId`が取得できない場合はhandled=Trueのまま何もせず返す
       (`workshop_linking.issue_linking_code_on_follow()`はuser_id必須のため)。
    3. `profile_store`が渡され、かつ`user_id`が既にworkshopへ連携済み
       (`get_workshop_id(user_id)`が非None、blocked-but-billing-detection-design.md
       フェーズ80で追加した再フォローのケース)の場合、`is_following`を`True`に戻す。
       未連携の`user_id`(初回follow、まだ連携コード未送信でprofile自体が未作成)は
       対象外(aircon-pashaのprocess_follow_event()と同じ判定方針だが、本ventureは
       `exists()`ではなく既存の`get_workshop_id()`をそのまま流用する。profile作成
       〈workshop_linking.create_workshop_from_linking_code()〉自体が本関数の対象外
       〈message event側で行う〉ため、`is_following`の初期値True設定は
       `InMemoryUserProfileStore.get_is_following()`の既定値True頼りで足りる)。
       (フェーズ81、blocked-but-billing-owner-notification-design.md 6節)さらに
       `workshop_store`も渡されている場合、この再フォロー時に
       `clear_blocked_but_billing_owner_notified_at()`を呼び、当該workshopの
       オーナー通知済みフラグをクリアする(再ブロック時に再度通知できるようにするため)。
       フェーズ241で`clear_deletion_confirmation_unreachable_at()`も同時に呼ぶように
       した(削除候補最終確認がMARK_UNREACHABLEに倒れていた場合、再フォローで解消し
       再度LINE push経路に戻れるようにするため、aircon-pasha版と同じ考え方)。
       `workshop_store`省略時は従来通り両方のクリアをスキップする(後方互換)。
    4. 連携コードを発行し(`workshop_linking.issue_linking_code_on_follow()`、
       `rng`未指定時は`random.Random()`)、`format_follow_welcome_message()`で
       組み立てたウェルカムメッセージを返信する。
    """
    if event.get("type") != "follow":
        return FollowProcessResult(handled=False, reply_sent=False)

    user_id = event.get("source", {}).get("userId")
    if not user_id:
        return FollowProcessResult(handled=True, reply_sent=False)

    if profile_store is not None and profile_store.get_workshop_id(user_id) is not None:
        profile_store.set_is_following(user_id, True)
        if workshop_store is not None:
            resolved_workshop_id = profile_store.get_workshop_id(user_id)
            clear_blocked_but_billing_owner_notified_at(workshop_store, resolved_workshop_id)
            clear_deletion_confirmation_unreachable_at(workshop_store, resolved_workshop_id)

    resolved_now = now if now is not None else datetime.now(timezone.utc)
    resolved_rng = rng if rng is not None else random.Random()
    linking_code = issue_linking_code_on_follow(
        user_id, linking_store, resolved_now, resolved_rng
    )
    message_text = format_follow_welcome_message(linking_code)
    reply_sent = _reply_with_retry(reply_client, event["replyToken"], message_text)
    return FollowProcessResult(handled=True, reply_sent=reply_sent, linking_code=linking_code)


@dataclass
class UnfollowProcessResult:
    """process_unfollow_event()の結果(unfollow-billing-faq.md「前提の整理」節)。"""

    handled: bool


def process_unfollow_event(
    event: dict,
    *,
    profile_store: Optional[UserProfileStoreProtocol] = None,
) -> UnfollowProcessResult:
    """LINEの`unfollow`イベント1件を処理する(署名検証済みの前提)。

    unfollow-billing-faq.md「前提の整理」節の通り、ブロック中はLINEへの返信自体が
    送達不可であるため返信は行わない。契約情報(plan_id・subscription_status等)を
    変更しない(契約情報不変という設計判断は他venture3件と揃っている)点も変わらない。

    blocked-but-billing-detection-design.md(フェーズ80)で`user_profile.is_following`
    フィールドを追加したため、`profile_store`が渡され、かつ`user_id`が既にworkshopへ
    連携済み(`get_workshop_id(user_id)`が非None)の場合のみ`is_following`を`False`に
    更新する(aircon-pasha等のprocess_unfollow_event()と同じ位置づけ。契約情報の変更
    ではなく「実際にメッセージが届くか」を追跡するためのフラグ更新であり、上記の
    契約情報不変という決定とは矛盾しない)。未連携のuser_id(そもそもworkshopを
    作らずに離脱したケース)はis_following自体を持つ意味が無いため対象外とする。
    """
    if event.get("type") != "unfollow":
        return UnfollowProcessResult(handled=False)

    user_id = event.get("source", {}).get("userId")
    if profile_store is not None and user_id and profile_store.get_workshop_id(user_id) is not None:
        profile_store.set_is_following(user_id, False)

    return UnfollowProcessResult(handled=True)


# ---------------------------------------------------------------------------
# process_memo_event()本体(フェーズ63)
#
# README.md「次にやること」(フェーズ62)に残っていた3つの未着手項目のうち、
# process_memo_event()本体(LLM出力の17通りのstatus分岐をテキストへ変換する処理)に着手する。
# aircon-pasha/prototype/cloud_function_webhook.pyのprocess_memo_event()と同じ骨格
# (LLM呼び出し即時1回リトライ→スキーマ検証→検証エラー時は同一入力で1回だけ再生成→
# それでも検証エラーなら定型フォールバック文言)を踏襲するが、本ventureはusage_counter・
# profile_store(トライアル生成回数カウント・生成一時停止・決済失敗制限モード)を
# まだ持たないため、それらのケースは対象外とし引き続き次の課題として残す(README.md参照)。
# receive_webhook()(HTTPエントリポイント)・dispatch_webhook_events()も本フェーズの対象外。
# ---------------------------------------------------------------------------

class LlmApiError(Exception):
    """llm_call.generate()自体が失敗した(タイムアウト・5xx・429・ネットワーク断等)ことを
    表す例外。実クライアント側はこの例外を送出する契約とする
    (aircon-pasha/course-set-pashaのapi-call-failure-handling.md方針1と同じ設計)。"""


class ReplyApiError(Exception):
    """reply_client.reply()自体が失敗したことを表す例外(方針2)。"""


class LlmCallClient(Protocol):
    def generate(
        self,
        memo_text: str,
        retry_context: Optional[str] = None,
        context: Optional[dict] = None,
        reference_date: Optional[str] = None,
        existing_closure_period_start_date: Optional[str] = None,
        existing_closure_period_end_date: Optional[str] = None,
        candidate_start_date: Optional[str] = None,
        candidate_end_date: Optional[str] = None,
        existing_start_date: Optional[str] = None,
        existing_end_date: Optional[str] = None,
    ) -> dict:
        """schema/output.schema.jsonに準拠した構造化出力(dict)を返す想定。

        retry_contextが渡された場合(1回目の検証エラー後の再生成時)、直前の出力の
        何が不正だったかの概要を実LLM接続後にプロンプトへ添える想定(他ventureの
        json-output-retry-fallback.md「同一入力で1回だけ再生成」方針を踏襲)。
        呼び出し自体が失敗した場合はLlmApiErrorを送出する契約とする。

        contextが渡された場合(フェーズ108、新設)、message-context-selection-design.md
        1節(a)〜(c)のうちアプリケーション側が検出した強制文脈を表す
        `{"kind": ..., "candidate_member_name": ...}`(kind以外のキーは文脈により
        有無が異なる)を渡す。実LLM接続後、llm-system-prompt-draft.mdの「文脈注入時の
        追加指示」(2026-09-13 07:00/10:00/12:00 UTC追記)をkindに応じてシステム
        プロンプトへ追加する契約とする(本protocol・スタブ実装は文脈をそのまま保持する
        だけで、実際のプロンプト組み立ては実LLM接続時の課題として残す)。Noneの場合は
        (d)通常の生成リクエスト文脈のまま呼び出す(既存呼び出し元の挙動は変更しない)。

        reference_dateが渡された場合(フェーズ428、新設。closure-period-input-flow-
        design.md 5節・フェーズ426で方針確定した「生成呼び出し共通コンテキスト」)、
        `event["timestamp"]`(LINE Webhookイベントが元々持つメッセージ受信時刻)をUTC
        日付化したISO 8601文字列("YYYY-MM-DD")を表す。contextとは異なりkind別の強制
        文脈ではなく、(a)〜(d)いずれの呼び出し経路でも常に同じ値が渡る(process_memo_
        event()が一度だけ算出し全呼び出しへ転送する)。実LLM接続後、「12/29〜1/5」の
        ような年を明示しない休業期間表記の年補完判定(日付が過去方向に逆転する場合は
        年またぎと解釈する、closure-period-input-flow-design.md 5節)にこの値を用いる
        想定とするが、具体的なプロンプト文面への反映自体は次フェーズ以降の課題として
        残す(本protocol・スタブ実装は値をそのまま保持するだけ)。`event["timestamp"]`
        が欠落・不正な場合はNoneとなり、年補完の判定材料なしの既存動作にフォールバック
        する(安全側、既存呼び出し元の挙動は変更しない)。

        existing_closure_period_start_date・existing_closure_period_end_dateが渡された
        場合(フェーズ431、新設。closure-period-input-flow-design.md 4節・フェーズ424で
        確定した上書き確認文言の2パターン分岐を実際に成立させるためのコンテキスト)、
        当該workshopに現在設定済みの`closure_period`(contractor_transfer_notice.
        candidate_member_nameと同じ発想で、statusがclosure_period_registration_
        selectionのときのclosure_period_notice.body生成にのみ使う想定の補助情報)の
        開始日・終了日をISO 8601("YYYY-MM-DD")文字列で表す。`closure_period`が
        未設定の場合は両方ともNone。reference_dateと同じ「kind別の強制文脈ではない
        常時引数」だが、reference_dateと異なりworkshop_id解決後でないと算出できない
        ため(d)経路(process_generation_request経路)でのみ渡り、(a)(b)(c)・(b2)の
        強制文脈経路(通常生成自体を差し替えるため、そもそもclosure_period_noticeを
        返しえない)では常にNoneのまま渡される。実LLM接続後、既存値がNoneかどうかで
        4節の2パターン(未設定時はそのまま登録確認/設定済み時は既存期間→新期間の
        語順で上書きを明示)をシステムプロンプトへ反映する契約とする(本protocol・
        スタブ実装は値をそのまま保持するだけで、具体的なプロンプト文面への反映自体は
        次フェーズ以降の課題として残す)。

        candidate_start_date・candidate_end_date・existing_start_date・
        existing_end_dateが渡された場合(フェーズ432、新設。README.md「次回候補(2)」
        で残っていた、_process_closure_period_registration_confirmation()
        (kind=closure_period_registration_confirmation、(b2)経路)側のcontext辞書
        への実配線)、llm-system-prompt-draft.md 3節のプロンプト文面が既に参照して
        いる`{candidate_start_date}`〜`{candidate_end_date}`(pending_closure_
        period_registrationの開始日・終了日)、`{existing_start_date}`〜
        `{existing_end_date}`(確認待ち時点でのclosure_periodの開始日・終了日、
        未設定ならいずれもNone)を表す。existing_closure_period_start_date/
        existing_closure_period_end_date(通常生成経路・kind=closure_period_
        registration_selection向け)とは別名の引数とする(本関数が(b2)経路専用で
        常にcandidate値を伴う点が異なるため、同名引数の使い回しは避けた)。本
        protocol・スタブ実装は値をそのまま保持するだけで、具体的なプロンプト文面への
        反映自体は次フェーズ以降の課題として残す。
        """
        ...


class ChatbotIntentClassificationClient(Protocol):
    """自由入力テキストをchatbot_intent_router.CHATBOT_INTENT_VALUES(6分類)のいずれかへ
    分類する差し替え可能なProtocol(chatbot-intent-classification-wiring-design.md 5節、
    aircon-pasha/course-set-pashaの同名Protocol〈`ChatbotIntentClassifierProtocol`〉と
    同じ位置づけだが、本ventureの設計文書自体が定めたクラス名をそのまま採用する)。
    実装は実LLM呼び出しを伴うため、承認後に実クライアントで差し替える(llm_callと同じ)。"""

    def classify(self, memo_text: str) -> str:
        """呼び出し自体が失敗した場合はLlmApiError(既存の例外を再利用)を送出する契約。
        分類の失敗時の扱い(2回リトライ後もフェイルセーフでmemo_processing_request扱いに
        フォールバックする)は呼び出し元の`_classify_chatbot_intent_with_retry()`が担う。"""
        ...


VALIDATION_FAILURE_FALLBACK_MESSAGE = (
    "内容の確認中に問題が発生しました。お手数ですが、もう一度メモを送り直してください。"
)

API_FAILURE_FALLBACK_MESSAGE = (
    "只今混み合っております。少し時間をおいて同じ内容をもう一度送ってください。"
)

# character-limit-fallback-design.md(フェーズ83)。LINE Messaging APIのテキストメッセージ
# 1件あたりの文字数上限(UTF-16コード単位)。
LINE_TEXT_MESSAGE_MAX_LENGTH = 5000

# character-limit-fallback-design.md「ソフト閾値監視」節。aircon-pashaフェーズ439・
# line-reservation-aiフェーズ436・course-set-pashaフェーズ続き364と同じ目的・位置づけの
# 本venture版。5,000文字というハード上限の手前で「通常想定を大きく超える長さ」を検知する
# ための暫定値(観測ログのみ、ブロッキングしない)。閾値自体の妥当性は実LLM接続後の
# 実測データ(llm-quality-verification-plan.md)を見ながら引き続き検討する。
LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD = 1000

CHARACTER_LIMIT_FALLBACK_MESSAGE = (
    "生成結果が長くなりすぎたため、下書きを作成できませんでした。お手数ですが、入力"
    "メモを少し短くして再度お送りください。"
)

# first-generation-self-check-notification-design.md(フェーズ178設計、フェーズ314で文面
# 是正)4節の文面案を採用(フェーズ179実装)。workshop単位で最初のstatus="generated"
# 成功時のみ、通常の3出力の末尾に1回だけ付記する。
# フェーズ314: 本venture固有の事情(format_follow_welcome_message()のdocstring・
# craftsman-account-linking-design.md 1節の通り、本ventureには申込フォーム自体が存在
# しない)を踏まえず、course-set-pashaの同種文面(申込内容の変更フォームからどうぞ)を
# そのまま転用していた誤りを是正し、本venture唯一の導線であるLINEトークへの返信に
# 書き換えた。
FIRST_GENERATION_NOTICE_MESSAGE = (
    "【ご確認のお願い】これが本workshopでの最初の生成です。受注内容整理メモ・納品案内・"
    "お手入れ案内の内容や書き味が意図通りか、この機会にご確認ください。修正したい点が"
    "あれば、このままこのトークにメッセージでお知らせください。問題がなければ今後この"
    "案内はありません。"
)


# ---------------------------------------------------------------------------
# プロフィール収集3問シーケンス(フェーズ続き318)
#
# craftsman-profile-collection-design.md 3節・4節が次フェーズ候補として残していた
# 「Webhookハンドラへの分岐配線」に対応する。LLMを介さない固定3問の決定的な状態機械
# (同design.md 3節)であり、process_memo_event()本体の通常の受注メモ生成(LLM呼び出し・
# usage_counter判定)とは完全に独立した経路として扱う。
# ---------------------------------------------------------------------------

# craftsman-profile-collection-design.md 2節の質問文言(手順1〜4)をそのまま踏襲する。
# 手順1(屋号の質問)はdesign.md 2節で「ウェルカムメッセージ(=LINKING_SUCCESS_MESSAGE)に
# 続けて送る」と指定されていたが、フェーズ続き318実装時はLINKING_SUCCESS_MESSAGE自体の
# 文言更新が漏れており(旧文言「依頼内容の簡単なメモを送ってください」のままだと、職人は
# 次に送るテキストが屋号として保存されることに気づけない)、本フェーズで是正する。
PROFILE_COLLECTION_ASK_NAME_MESSAGE = (
    "続けて、工房名(屋号)を教えてください。個人で活動されている場合はお名前で構いません。"
)
PROFILE_COLLECTION_ASK_EMAIL_MESSAGE = (
    "連絡先メールアドレスを教えてください(納品案内等の控えが必要な場合のみで構いません。"
    "不要な場合は「なし」とお送りください)。"
)
PROFILE_COLLECTION_ASK_USAGE_TYPE_MESSAGE = (
    "複数の職人でご利用される予定はありますか?"
    "(「個人のみ」/「複数人で利用予定」のいずれかでお答えください)"
)
PROFILE_COLLECTION_COMPLETED_MESSAGE = (
    "ありがとうございます。続けて手順3(接続テスト)にお進みください。"
)

# design.md 4節「連絡先メールアドレスを『なし』で回答された場合」の文言確定。
# ウェルカムメッセージ(format_follow_welcome_message等)・質問文言が「なし」という表記を
# 明示的に指定しているため、前後の空白を除いた完全一致のみを対象とする(expected_usage_type
# の2択判定〈後述〉と同じ、固定の定型回答を厳密一致で拾う方針)。一致しない場合は
# get_contact_email()のdocstring(フェーズ続き317)通り自由記述の値をそのまま保存する。
PROFILE_COLLECTION_EMAIL_NONE_ANSWER = "なし"

# design.md 2節手順3の2択の定型回答。一致しない場合はexpected_usage_typeとして自由記述の
# 値をそのまま保存する(design.md 3節「未分類時は自由記述をそのまま保存」)。
PROFILE_COLLECTION_USAGE_TYPE_SOLO_ANSWER = "個人のみ"
PROFILE_COLLECTION_USAGE_TYPE_MULTIPLE_ANSWER = "複数人で利用予定"


def _process_profile_collection_reply(
    reply_client: ReplyClient,
    reply_token: str,
    answer_text: str,
    workshop_store: WorkshopStoreProtocol,
    *,
    workshop_id: str,
    step: str,
) -> MemoProcessResult:
    """3問シーケンスの進行中(`profile_collection_step != "completed"`)に届いたテキストメッセージ
    1件を処理する。呼び出し元(process_memo_event())が`step`を既に取得済みの前提とし、
    本関数自体はstepの再取得を行わない。

    LLMを一切呼び出さず(design.md 3節、固定の決定的な状態機械)、以下の3ステップいずれかの
    回答として1問ずつ前進させる。想定外のstep値(本Protocol上は未到達のはずだが安全側として)
    は何もせずhandled=Falseで返す。
    """
    answer_text = answer_text.strip()
    if step == PROFILE_COLLECTION_STEP_AWAITING_NAME:
        workshop_store.set_workshop_name(workshop_id, answer_text)
        workshop_store.set_profile_collection_step(workshop_id, PROFILE_COLLECTION_STEP_AWAITING_EMAIL)
        reply_text = PROFILE_COLLECTION_ASK_EMAIL_MESSAGE
    elif step == PROFILE_COLLECTION_STEP_AWAITING_EMAIL:
        if answer_text != PROFILE_COLLECTION_EMAIL_NONE_ANSWER:
            workshop_store.set_contact_email(workshop_id, answer_text)
        workshop_store.set_profile_collection_step(
            workshop_id, PROFILE_COLLECTION_STEP_AWAITING_USAGE_TYPE
        )
        reply_text = PROFILE_COLLECTION_ASK_USAGE_TYPE_MESSAGE
    elif step == PROFILE_COLLECTION_STEP_AWAITING_USAGE_TYPE:
        if answer_text == PROFILE_COLLECTION_USAGE_TYPE_SOLO_ANSWER:
            resolved_usage_type = "solo"
        elif answer_text == PROFILE_COLLECTION_USAGE_TYPE_MULTIPLE_ANSWER:
            resolved_usage_type = "multiple"
        else:
            resolved_usage_type = answer_text
        workshop_store.set_expected_usage_type(workshop_id, resolved_usage_type)
        workshop_store.set_profile_collection_step(workshop_id, PROFILE_COLLECTION_STEP_COMPLETED)
        reply_text = PROFILE_COLLECTION_COMPLETED_MESSAGE
    else:
        return MemoProcessResult(handled=False, reply_sent=False, reply_text=None)

    reply_sent = _reply_with_retry(reply_client, reply_token, reply_text)
    return MemoProcessResult(
        handled=True, reply_sent=reply_sent, reply_text=reply_text if reply_sent else None,
        profile_collection_reply_sent=reply_sent,
    )


def count_utf16_code_units(text: str) -> int:
    """LINE Messaging APIの文字数上限はUTF-16コード単位でカウントされるため、
    Python標準のlen(str)(コードポイント単位)ではなくこちらを用いる
    (character-limit-fallback-design.md)。"""
    return len(text.encode("utf-16-le")) // 2


def check_message_length_within_line_limit(text: str) -> bool:
    """テキストがLINE Messaging APIの文字数上限(5,000文字、UTF-16コード単位)以内かどうか。"""
    return count_utf16_code_units(text) <= LINE_TEXT_MESSAGE_MAX_LENGTH


def check_soft_length_threshold_for_monitoring(text: str) -> Optional[int]:
    """character-limit-fallback-design.md「ソフト閾値監視」節対応。LINE_TEXT_MESSAGE_
    SOFT_LENGTH_THRESHOLDを超えている場合にその長さ(UTF-16コード単位)を返し、
    以内の場合はNoneを返す。戻り値は呼び出し元が任意でログ記録等の観測に使うためのみの
    もので、生成失敗扱いにはしない・送信もそのまま行う(check_message_length_within_
    line_limit()とは独立した非ブロッキングの監視用関数)。"""
    length = count_utf16_code_units(text)
    if length > LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD:
        return length
    return None

# subscription-cancellation-flow-design.md 「1. 解約意図検知時の案内メッセージ」記載の
# プレースホルダ文字列(aircon-pasha/course-set-pashaのPORTAL_LINK_PLACEHOLDERと同じ位置づけ)。
PORTAL_LINK_PLACEHOLDER = "{Stripeカスタマーポータル URL}"

PORTAL_LINK_UNAVAILABLE_FALLBACK = (
    "現在、お手続きページの発行に失敗しました。お手数ですが、しばらく経ってから再度"
    "このメッセージを送信いただくか、サポート窓口まで直接ご連絡ください。"
)


class PortalLinkProvider(Protocol):
    """Stripe Billing Portalのセッション作成を表す差し替え可能なProtocol
    (aircon-pasha/course-set-pashaと同じ位置づけ)。実Stripe接続はオーナー承認待ちのため
    本モジュールではProtocol化のみ行う。取得できない場合はNoneを返す契約とする。"""

    def get_portal_url(self, user_id: str) -> Optional[str]:
        ...


class InMemoryPortalLinkProvider:
    """実Stripe接続の代わりに固定URL(またはNone)を返す検証用スタブ。"""

    def __init__(self, url: Optional[str] = "https://billing.stripe.com/p/session/stub") -> None:
        self._url = url

    def get_portal_url(self, user_id: str) -> Optional[str]:
        return self._url


def render_subscription_procedure_notice(
    notice: dict,
    portal_link_provider: Optional[PortalLinkProvider],
    user_id: Optional[str],
) -> str:
    """status=cancellation_intent/downgrade_intent/cancellation_unclearの
    subscription_procedure_notice.bodyを実際の返信文へ組み立てる
    (aircon-pashaの同名関数と同じ設計)。

    includes_portal_link=Falseの場合(cancellation_unclear)はbodyをそのまま返す
    (厳守事項7a(iv)準拠)。includes_portal_link=Trueの場合はPORTAL_LINK_PLACEHOLDERを
    実URLへ置換する。providerが未接続・user_id不明・URL取得失敗のいずれかの場合は
    プレースホルダの露出を避けるためPORTAL_LINK_UNAVAILABLE_FALLBACKへ全文差し替える。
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


def format_generated_reply(instance: dict) -> str:
    """status=generatedの構造化出力を、出力1・出力2・出力3をまとめた1通の返信文に組み立てる。"""
    return "\n".join(
        [
            "【受注内容整理メモ】",
            instance["order_summary"]["body"],
            "",
            "【納品案内の下書き】",
            instance["delivery_notice"]["body"],
            "",
            "【お手入れ案内の下書き】",
            instance["care_notice"],
        ]
    )


def format_reply_text(
    instance: dict,
    *,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    user_id: Optional[str] = None,
) -> str:
    """schema/output.schema.jsonの19通りのstatusを、実際の返信文へ変換する。"""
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
    if status in ("member_retention_selection", "member_retention_unclear"):
        return instance["member_retention_notice"]["body"]
    if status in ("contractor_transfer_selection", "contractor_transfer_unclear"):
        return instance["contractor_transfer_notice"]["body"]
    if status in (
        "contractor_transfer_confirmed",
        "contractor_transfer_cancelled",
        "contractor_transfer_reconfirm_unclear",
    ):
        return instance["contractor_transfer_confirmation"]["body"]
    if status == "contractor_transfer_expired_notice":
        return instance["contractor_transfer_expired_notice"]["body"]
    if status in ("closure_period_registration_selection", "closure_period_registration_unclear"):
        return instance["closure_period_notice"]["body"]
    if status in (
        "closure_period_registration_confirmed",
        "closure_period_registration_cancelled",
        "closure_period_registration_reconfirm_unclear",
    ):
        return instance["closure_period_confirmation"]["body"]
    if status in ("checkout_intent", "pricing_inquiry", "checkout_intent_unclear"):
        return instance["checkout_notice"]["body"]
    if status in ("workshop_invite_request", "workshop_invite_request_unclear"):
        return instance["workshop_invite_notice"]["body"]
    raise ValueError(f"unexpected status: {status!r}")


def validate_llm_output(instance: dict) -> List[str]:
    """3段階の検証をまとめて行い、エラーメッセージのリストを返す(空リスト=検証OK)。
    schema/validate_test_cases.pyのvalidate_against_schema()・validate_cross_field_rules()に
    加え、post_generation_checks.run_all_checks()(本文テキストの内容自体のヒューリスティック
    検証、厳守事項6/7a/7b/7c/8/9・tone-and-manner-guideline.md方針2対応)も実行する。
    (フェーズ続き382で発見・是正: post_generation_checks.pyは本venture作成時から存在していたが
    ここに配線されておらず、docstringも「本ventureに存在しないため対象外」という誤った記載の
    まま取り残されていた〈event-komiguai-pasha/cross-venture-isolated-module-audit.mdの
    oshien-pasha調査と同型の配線漏れ〉。run_all_checks内の各チェックはいずれも対象セクションが
    Noneのときは安全にスキップする設計のため、aircon-pashaと同じく無条件呼び出しにしても
    非対象statusで不正な例外は発生しない。)"""
    errors = validate_against_schema(instance, SCHEMA)
    if errors:
        # スキーマ自体に適合しない場合、cross-field・後処理チェックはstatus等の前提が崩れて
        # いるため実行しない(aircon-pasha/course-set-pashaと同じ考え方)。
        return errors
    errors += validate_cross_field_rules(instance)
    errors += run_all_checks(instance)
    return errors


# trial-end-condition-design.md(フェーズ52)・payment-failure-dunning-design.md
# (フェーズ56)がそれぞれ`TrialPeriodOverError`・`PaymentSuspendedError`送出時の
# 呼び出し側文言として名指ししていた定数(README.mdフェーズ52・payment-failure-
# dunning-design.md 4節「制限モード移行時(段階3)」参照)。PAYMENT_SUSPENDED_NOTICEは
# design 4節の文言をそのまま踏襲し`payment_failure_notification.py`に定義済み(本フェーズで
# 新設)、TRIAL_PERIOD_OVER_NOTICEは対応する verbatim 文言が設計文書内に無かったため、
# aircon-pashaのGENERATION_PAUSED_MESSAGEと同じ構成(状態説明+CTA)で本フェーズ新規に
# 組み立てる。CTAボタンはTRIAL_END_QUICK_REPLY(フェーズ62で定義済み)をそのまま再利用する。
TRIAL_PERIOD_OVER_NOTICE = (
    "無料トライアル期間(初回の生成1回、またはworkshop作成から30日のいずれか早い方)が"
    "終了したため、受注内容整理メモ・納品案内・お手入れ案内の生成を一時停止しています。\n"
    "引き続きご利用いただく場合は、下のボタンから有料プランへお進みください。"
)

# push-delivery-quick-reply-cta-text-mismatch-design.md(フェーズ続き392・393)対応。
# TRIAL_END_QUICK_REPLYを添付できない配信経路(PushBackedReplyClient、
# supports_quick_reply=False)向けの、ボタンへの言及を含まない代替文言。
TRIAL_PERIOD_OVER_NOTICE_NO_BUTTON = (
    "無料トライアル期間(初回の生成1回、またはworkshop作成から30日のいずれか早い方)が"
    "終了したため、受注内容整理メモ・納品案内・お手入れ案内の生成を一時停止しています。\n"
    "引き続きご利用いただくには有料プランへのお申し込みが必要です。"
)


@dataclass
class MemoProcessResult:
    handled: bool  # False=テキスト以外の単体イベント等、本フローの処理対象外だったため何もしなかった
    reply_sent: bool
    reply_text: Optional[str]
    validation_errors: list = field(default_factory=list)
    retried: bool = False  # True=1回目の検証エラー後、再生成を1回試みた
    api_failure: bool = False  # True=LLM API呼び出し自体が即時リトライ後も失敗した
    generation_paused: bool = False  # True=トライアル終了・未アップグレードのため一時停止応答
    payment_suspended: bool = False  # True=決済失敗の猶予期間超過による制限モードの応答
    member_removed: bool = False  # True=縮小処理で除外済みメンバーからのリクエストへの応答(フェーズ401)
    subscription_canceled: bool = False  # True=解約確定済みworkshopからのリクエストへの応答(フェーズ401)
    workshop_not_linked: bool = False  # True=workshop未連携user_idがselect_message_contextまで到達した場合の安全側応答(フェーズ401)
    trial_end_notification_sent: bool = False  # True=今回の返信にトライアル終了通知を便乗させた
    first_generation_notice_sent: bool = False  # True=今回の返信にworkshop初回生成の確認案内を便乗させた
    limit_notice_cta_attached: bool = False  # True=トライアル中の上限接近/超過通知にCTAボタンを添付した
    checkout_url: Optional[str] = None  # 非None=handle_checkout_intentが実Checkout Sessionを発行した
    character_limit_exceeded: bool = False  # True=生成結果がLINE文字数上限を超えフォールバック応答した
    contractor_transfer_expired_notice_sent: bool = False  # True=(a)期限切れ案内の文脈注入経路で返信した(フェーズ108)
    contractor_transfer_confirmation_sent: bool = False  # True=(b)契約者交代・再確認応答検知の文脈注入経路で返信した(フェーズ109)
    member_retention_notice_sent: bool = False  # True=(c)「残すメンバー」連絡検知の文脈注入経路で返信した(フェーズ110)
    closure_period_registration_confirmation_sent: bool = False  # True=(b2)休業期間登録の確認応答検知の文脈注入経路で返信した(フェーズ423)
    chatbot_intent: Optional[str] = None  # chatbot_intent_classifier接続時のみ設定。CHATBOT_INTENT_VALUESのいずれか
    profile_collection_reply_sent: bool = False  # True=プロフィール収集3問シーケンス(進行中)への応答として返信した(フェーズ続き318)


def _summarize_errors_for_retry(errors: List[str]) -> str:
    """再生成プロンプトに添える検証エラーの短い概要(実LLM接続後に使用)。"""
    return "; ".join(errors[:3])


def _classify_chatbot_intent_with_retry(
    chatbot_intent_classifier: ChatbotIntentClassificationClient,
    memo_text: str,
) -> Optional[str]:
    """chatbot_intent_classifier.classify()自体の失敗(LlmApiError)に対し、
    _generate_with_api_retry()と同じ即時1回のみのリトライ方針を適用する
    (chatbot-intent-classification-wiring-design.md 5節、aircon-pasha/course-set-pashaの
    _classify_intent_with_retry()と同じ位置づけ)。2回ともLlmApiErrorとなった場合は
    例外を外へ伝播させずNoneを返し、呼び出し元は分類未接続時と同じ既存の生成フロー
    (memo_processing_request相当)へフォールスルーする(design 5節「分類自体が信頼
    できない場合は安全側〈=より高機能な既存フロー〉に倒す」方針と同じ考え方)。"""
    try:
        return chatbot_intent_classifier.classify(memo_text)
    except LlmApiError:
        pass
    try:
        return chatbot_intent_classifier.classify(memo_text)
    except LlmApiError:
        _logger.warning(
            "chatbot intent classification failed after retry, falling through to generation flow",
            extra={
                "event": "chatbot_intent_classification_failed",
                "memo_length": len(memo_text),
            },
        )
        return None


def _reference_date_from_event(event: dict) -> Optional[str]:
    """`event["timestamp"]`(LINE Messaging APIのWebhookイベントが持つ、メッセージ受信
    時刻のUnixエポックミリ秒)をUTC日付のISO 8601文字列("YYYY-MM-DD")へ変換する
    (フェーズ428、closure-period-input-flow-design.md 5節・フェーズ426方針)。

    本venture内の他の時刻処理(`process_memo_event()`の`now`引数既定値
    `datetime.now(timezone.utc)`、`resolved_today`等)と同じUTC基準で統一する。
    JSTとの日付境界のズレ(UTC深夜15:00〜23:59台に受信したメッセージはJSTでは既に
    翌日)は本フェーズのスコープ外とし、closure-period-input-flow-design.md 5節に
    倣い次回候補として持ち越す。

    `timestamp`キーが欠落・非数値、または変換不能な値の場合はNoneを返す(フォール
    バック。呼び出し元はreference_date未導入時と同じ挙動になる)。
    """
    timestamp = event.get("timestamp")
    if not isinstance(timestamp, (int, float)) or isinstance(timestamp, bool):
        return None
    try:
        return datetime.fromtimestamp(timestamp / 1000, tz=timezone.utc).date().isoformat()
    except (OverflowError, OSError, ValueError):
        return None


def _generate_with_api_retry(
    llm_call: LlmCallClient,
    memo_text: str,
    retry_context: Optional[str] = None,
    context: Optional[dict] = None,
    reference_date: Optional[str] = None,
    existing_closure_period_start_date: Optional[str] = None,
    existing_closure_period_end_date: Optional[str] = None,
    candidate_start_date: Optional[str] = None,
    candidate_end_date: Optional[str] = None,
    existing_start_date: Optional[str] = None,
    existing_end_date: Optional[str] = None,
) -> dict:
    """LLM API呼び出し自体の失敗(LlmApiError)に対し、即時1回のみリトライする。
    2回とも失敗した場合はLlmApiErrorをそのまま呼び出し元へ伝播させる。

    contextはLlmCallClient.generate()のcontext引数へそのまま転送する(フェーズ108、
    新設)。再生成時(retry_context指定時)も同じcontextを渡し続ける(強制文脈は検証
    エラーの有無に関わらず維持される)。reference_dateも同様にgenerate()のreference_
    date引数へそのまま転送する(フェーズ428、新設。再生成時も同じ値を渡し続ける)。
    existing_closure_period_start_date・existing_closure_period_end_dateも同様に
    generate()の同名引数へそのまま転送する(フェーズ431、新設。再生成時も同じ値を
    渡し続ける)。candidate_start_date・candidate_end_date・existing_start_date・
    existing_end_dateも同様にgenerate()の同名引数へそのまま転送する(フェーズ432、
    新設。再生成時も同じ値を渡し続ける)。
    """
    try:
        return llm_call.generate(
            memo_text, retry_context=retry_context, context=context, reference_date=reference_date,
            existing_closure_period_start_date=existing_closure_period_start_date,
            existing_closure_period_end_date=existing_closure_period_end_date,
            candidate_start_date=candidate_start_date, candidate_end_date=candidate_end_date,
            existing_start_date=existing_start_date, existing_end_date=existing_end_date,
        )
    except LlmApiError:
        return llm_call.generate(
            memo_text, retry_context=retry_context, context=context, reference_date=reference_date,
            existing_closure_period_start_date=existing_closure_period_start_date,
            existing_closure_period_end_date=existing_closure_period_end_date,
            candidate_start_date=candidate_start_date, candidate_end_date=candidate_end_date,
            existing_start_date=existing_start_date, existing_end_date=existing_end_date,
        )


def _reply_with_retry(
    reply_client: ReplyClient,
    reply_token: str,
    message_text: str,
    *,
    quick_reply: Optional[QuickReplyButton] = None,
) -> bool:
    """Reply API呼び出し自体の失敗(ReplyApiError)に対し、即時1回のみリトライする。
    reply_tokenは1回限り有効なため、2回とも失敗した場合はこれ以上何もできない。
    呼び出し元がreply_sent=Falseとして結果を扱えるようboolを返す(例外は外へ伝播させない)。"""
    kwargs = {"quick_reply": quick_reply} if quick_reply is not None else {}
    try:
        reply_client.reply(reply_token, message_text, **kwargs)
        return True
    except ReplyApiError:
        pass
    try:
        reply_client.reply(reply_token, message_text, **kwargs)
        return True
    except ReplyApiError:
        return False


def _process_contractor_transfer_expired_notice(
    llm_call: LlmCallClient,
    reply_client: ReplyClient,
    reply_token: str,
    memo_text: str,
    *,
    candidate_member_name: str,
    reference_date: Optional[str] = None,
) -> MemoProcessResult:
    """message-context-selection-design.md 1節(a)・6節が指摘していた配線漏れのうち
    (a)分をフェーズ108で実配線する処理。process_memo_event()から、
    check_and_expire_pending_contractor_transfer()が非Noneを返した場合にのみ
    呼び出される。llm-system-prompt-draft.md 2026-09-13 07:00 UTC追記の文脈注入指示
    (kind=contractor_transfer_expired_notice・candidate_member_name)をLLM呼び出しへ
    渡し、通常の受注メモ生成(process_generation_request以降、7a〜7cの意図検知含む)は
    一切行わない(7節「帰結」の通り、(a)(b)(c)は(d)そのものを差し替える強制文脈のため)。
    usage_counter・トライアル終了通知・上限接近通知もこの経路では発生しない
    (select_message_context()の(a)がprocess_generation_request()自体を呼び出さない
    設計と同じ)。

    LLM API失敗時・検証エラー時のフォールバック(API_FAILURE_FALLBACK_MESSAGE・
    VALIDATION_FAILURE_FALLBACK_MESSAGE、1回だけの再生成)はprocess_memo_event()本体の
    (d)経路と同じ扱いとする。
    """
    context = {
        "kind": MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_EXPIRED_NOTICE,
        "candidate_member_name": candidate_member_name,
    }
    try:
        instance = _generate_with_api_retry(
            llm_call, memo_text, context=context, reference_date=reference_date,
        )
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
                llm_call, memo_text, retry_context=_summarize_errors_for_retry(errors), context=context,
                reference_date=reference_date,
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
        reply_sent = _reply_with_retry(reply_client, reply_token, VALIDATION_FAILURE_FALLBACK_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=VALIDATION_FAILURE_FALLBACK_MESSAGE if reply_sent else None,
            validation_errors=errors, retried=retried,
        )

    reply_text = format_reply_text(instance)
    reply_sent = _reply_with_retry(reply_client, reply_token, reply_text)
    return MemoProcessResult(
        handled=True, reply_sent=reply_sent, reply_text=reply_text if reply_sent else None,
        retried=retried, contractor_transfer_expired_notice_sent=reply_sent,
    )


def _process_contractor_transfer_confirmation(
    llm_call: LlmCallClient,
    reply_client: ReplyClient,
    reply_token: str,
    memo_text: str,
    *,
    workshop_id: str,
    candidate_user_id: str,
    candidate_member_name: str,
    workshop_store: WorkshopStoreProtocol,
    reference_date: Optional[str] = None,
) -> MemoProcessResult:
    """message-context-selection-design.md 1節(b)・6節が指摘していた配線漏れのうち
    (b)分をフェーズ109で実配線する処理。process_memo_event()から、
    is_contractor_transfer_confirmation_context()が真の場合にのみ呼び出される。
    llm-system-prompt-draft.md 2026-09-13 10:00 UTC追記の文脈注入指示
    (kind=contractor_transfer_confirmation・candidate_member_name)をLLM呼び出しへ
    渡し、(a)と同様に通常の受注メモ生成(7a〜7cの意図検知含む)は一切行わない。

    contractor-transfer-confirmation-detection-design.md 3節の通り、LLMが返した
    statusに応じてアプリケーション側の状態更新を行う(LLMは文言生成のみを担い、
    更新処理自体には関与しない):
    - contractor_transfer_confirmed: apply_contractor_transfer()でcontractor_user_id
      を実際に更新する(pending_contractor_transferの削除も同関数内で行う)。
    - contractor_transfer_cancelled: cancel_pending_contractor_transfer()で
      pending_contractor_transferのみ削除し、contractor_user_idは更新しない。
    - contractor_transfer_reconfirm_unclear: pending_contractor_transferを維持したまま
      何もしない(期限内であれば次回メッセージでも再度この3パターンの判定対象となる)。

    LLM API失敗時・検証エラー時のフォールバックは(a)・process_memo_event()本体の
    (d)経路と同じ扱いとする。
    """
    context = {
        "kind": MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_CONFIRMATION,
        "candidate_member_name": candidate_member_name,
    }
    try:
        instance = _generate_with_api_retry(
            llm_call, memo_text, context=context, reference_date=reference_date,
        )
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
                llm_call, memo_text, retry_context=_summarize_errors_for_retry(errors), context=context,
                reference_date=reference_date,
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
        reply_sent = _reply_with_retry(reply_client, reply_token, VALIDATION_FAILURE_FALLBACK_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=VALIDATION_FAILURE_FALLBACK_MESSAGE if reply_sent else None,
            validation_errors=errors, retried=retried,
        )

    status = instance["status"]
    if status == "contractor_transfer_confirmed":
        apply_contractor_transfer(workshop_id, candidate_user_id, workshop_store)
    elif status == "contractor_transfer_cancelled":
        cancel_pending_contractor_transfer(workshop_id, workshop_store)
    # contractor_transfer_reconfirm_unclearの場合はpending_contractor_transferを
    # 維持したまま何もしない(design 3節、期限内であれば再度判定対象とする)。

    reply_text = format_reply_text(instance)
    reply_sent = _reply_with_retry(reply_client, reply_token, reply_text)
    return MemoProcessResult(
        handled=True, reply_sent=reply_sent, reply_text=reply_text if reply_sent else None,
        retried=retried, contractor_transfer_confirmation_sent=reply_sent,
    )


def _process_closure_period_registration_confirmation(
    llm_call: LlmCallClient,
    reply_client: ReplyClient,
    reply_token: str,
    memo_text: str,
    *,
    workshop_id: str,
    workshop_store: WorkshopStoreProtocol,
    reference_date: Optional[str] = None,
) -> MemoProcessResult:
    """closure-period-input-flow-design.md 3節・フェーズ423で新規配線する処理。
    _process_contractor_transfer_confirmation()と同型だが、
    is_closure_period_registration_confirmation_context()が真の場合にのみ
    process_memo_event()から呼び出される点、およびcandidate_user_id等を渡す
    必要がない(休業期間登録は既存メンバーとの突き合わせを伴わない)点が異なる。
    llm-system-prompt-draft.mdへのkind=closure_period_registration_confirmation
    文脈注入指示の反映自体は本フェーズのスコープ外(design.md6節の残課題)とし、
    contractor_transfer_confirmationと同じ`context`辞書の組み立て方のみ踏襲する。

    フェーズ432で、llm-system-prompt-draft.md 3節のプロンプト文面が既に参照して
    いる`{candidate_start_date}`〜`{candidate_end_date}`・`{existing_start_date}`
    〜`{existing_end_date}`を、`_generate_with_api_retry()`の同名引数として実際に
    渡すよう配線した(フェーズ431時点ではcontext辞書への反映のみでこれら4値は
    未配線だった、README.md「次回候補(2)」参照)。candidate値は本関数が常に
    pending_closure_period_registration存在時のみ呼ばれるため必ず非None、
    existing値はclosure_period未設定ならいずれもNoneとなる。プロンプトテンプレート
    自体への具体的な埋め込み処理は引き続き次フェーズ以降の課題として残す
    (LlmCallClient.generate()のdocstring参照)。

    closure-period-input-flow-design.md 3節の通り、LLMが返したstatusに応じて
    アプリケーション側の状態更新を行う(LLMは文言生成のみを担い、更新処理自体には
    関与しない):
    - closure_period_registration_confirmed: apply_closure_period_registration()で
      closure_periodを実際に更新する(pending_closure_period_registrationの削除も
      同関数内で行う)。
    - closure_period_registration_cancelled: cancel_pending_closure_period_
      registration()でpending_closure_period_registrationのみ削除し、
      closure_period自体は更新しない。
    - closure_period_registration_reconfirm_unclear:
      pending_closure_period_registrationを維持したまま何もしない
      (_process_contractor_transfer_confirmation()のreconfirm_unclear分岐と同型。
      本venture側はpending状態に期限を持たないため、次回メッセージでも引き続き
      この3パターンの判定対象となる)。

    LLM API失敗時・検証エラー時のフォールバックは(a)(b)・process_memo_event()本体の
    (d)経路と同じ扱いとする。
    """
    context = {"kind": MESSAGE_CONTEXT_CLOSURE_PERIOD_REGISTRATION_CONFIRMATION}
    pending = workshop_store.get_pending_closure_period_registration(workshop_id)
    candidate_start_date = pending.start_date.isoformat() if pending else None
    candidate_end_date = pending.end_date.isoformat() if pending else None
    existing = workshop_store.get_closure_period(workshop_id)
    existing_start_date = existing.start_date.isoformat() if existing else None
    existing_end_date = existing.end_date.isoformat() if existing else None
    try:
        instance = _generate_with_api_retry(
            llm_call, memo_text, context=context, reference_date=reference_date,
            candidate_start_date=candidate_start_date, candidate_end_date=candidate_end_date,
            existing_start_date=existing_start_date, existing_end_date=existing_end_date,
        )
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
                llm_call, memo_text, retry_context=_summarize_errors_for_retry(errors), context=context,
                reference_date=reference_date,
                candidate_start_date=candidate_start_date, candidate_end_date=candidate_end_date,
                existing_start_date=existing_start_date, existing_end_date=existing_end_date,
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
        reply_sent = _reply_with_retry(reply_client, reply_token, VALIDATION_FAILURE_FALLBACK_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=VALIDATION_FAILURE_FALLBACK_MESSAGE if reply_sent else None,
            validation_errors=errors, retried=retried,
        )

    status = instance["status"]
    if status == "closure_period_registration_confirmed":
        apply_closure_period_registration(workshop_id, workshop_store)
    elif status == "closure_period_registration_cancelled":
        cancel_pending_closure_period_registration(workshop_id, workshop_store)
    # closure_period_registration_reconfirm_unclearの場合はpending_closure_period_
    # registrationを維持したまま何もしない(design 3節)。

    reply_text = format_reply_text(instance)
    reply_sent = _reply_with_retry(reply_client, reply_token, reply_text)
    return MemoProcessResult(
        handled=True, reply_sent=reply_sent, reply_text=reply_text if reply_sent else None,
        retried=retried, closure_period_registration_confirmation_sent=reply_sent,
    )


def _process_member_retention_notice(
    llm_call: LlmCallClient,
    reply_client: ReplyClient,
    reply_token: str,
    memo_text: str,
    *,
    workshop_id: str,
    workshop_store: WorkshopStoreProtocol,
    reference_date: Optional[str] = None,
) -> MemoProcessResult:
    """message-context-selection-design.md 1節(c)・6節が指摘していた配線漏れのうち
    (c)分をフェーズ110で実配線する処理。process_memo_event()から、(a)(b)いずれも
    該当せず、送信者が契約者本人かつ`workshop_store.get_pending_reduction_effective_at()`
    が設定済みの場合にのみ呼び出される。llm-system-prompt-draft.md 2026-09-13 12:00 UTC
    追記の文脈注入指示(kind=member_retention_notice)をLLM呼び出しへ渡す。(a)(b)と同様、
    メンバー一覧・名前はプロンプトへ一切渡さない(9節の通り、LLMは受信メッセージ本文からの
    自由な名前・呼称抽出のみを担当する)。(a)と同様に通常の受注メモ生成(7a〜7cの意図検知
    含む)は一切行わない。

    member-retention-notice-design.md 3節の通り、LLMが返したstatusに応じて
    アプリケーション側の状態更新を行う(LLMは文言生成のみを担い、実際の`member_user_ids`
    縮小自体には関与しない。同design.md「3. schema拡張」body欄の通り、この時点では
    まだ縮小せず、次回生成リクエスト受信時の`check_and_apply_pending_member_reduction`
    都度チェックで反映する):
    - member_retention_selection: `workshop_store.set_specified_retention_member_name()`
      で`specified_member_name`を記録する(contractor-transfer-confirmation-detection-
      design.mdの`apply_contractor_transfer()`のような即時のメンバー入れ替えは行わない)。
    - member_retention_unclear: 何もしない(次回メッセージでも再度この2パターンの
      判定対象となる)。

    LLM API失敗時・検証エラー時のフォールバックは(a)(b)・process_memo_event()本体の
    (d)経路と同じ扱いとする。
    """
    context = {"kind": MESSAGE_CONTEXT_MEMBER_RETENTION_NOTICE}
    try:
        instance = _generate_with_api_retry(
            llm_call, memo_text, context=context, reference_date=reference_date,
        )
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
                llm_call, memo_text, retry_context=_summarize_errors_for_retry(errors), context=context,
                reference_date=reference_date,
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
        reply_sent = _reply_with_retry(reply_client, reply_token, VALIDATION_FAILURE_FALLBACK_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=VALIDATION_FAILURE_FALLBACK_MESSAGE if reply_sent else None,
            validation_errors=errors, retried=retried,
        )

    status = instance["status"]
    if status == "member_retention_selection":
        specified_member_name = instance["member_retention_notice"]["specified_member_name"]
        workshop_store.set_specified_retention_member_name(workshop_id, specified_member_name)
    # member_retention_unclearの場合は何もしない(design 3節、次回メッセージでも
    # 再度この2パターンの判定対象とする)。

    reply_text = format_reply_text(instance)
    reply_sent = _reply_with_retry(reply_client, reply_token, reply_text)
    return MemoProcessResult(
        handled=True, reply_sent=reply_sent, reply_text=reply_text if reply_sent else None,
        retried=retried, member_retention_notice_sent=reply_sent,
    )


def process_memo_event(
    event: dict,
    llm_call: LlmCallClient,
    reply_client: ReplyClient,
    *,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    user_profile_store: Optional[UserProfileStoreProtocol] = None,
    workshop_store: Optional[WorkshopStoreProtocol] = None,
    usage_counter_store: Optional[UsageCounterStoreProtocol] = None,
    checkout_session_client: Optional["CheckoutSessionClient"] = None,
    invite_store: Optional[LinkingCodeStoreProtocol] = None,
    rng: Optional[RandomChoiceSource] = None,
    now: Optional[datetime] = None,
    apply_chatbot_followup_hint: bool = False,
) -> MemoProcessResult:
    """テキストメモ1件を処理する(署名検証等の受信基盤側の処理は別モジュールの前提)。

    設計上の判断(mvp-flow-draft.md準拠、aircon-pashaのprocess_memo_event()と同じ骨格):
    0. (フェーズ続き318、craftsman-profile-collection-design.md 3節・4節「次フェーズ候補」
       への対応)`user_profile_store`・`workshop_store`の両方が渡され、かつ`user_id`が
       既存workshopへ連携済み(`get_workshop_id(user_id)`が非None)の場合、まず
       `workshop_store.get_profile_collection_step(workshop_id)`を確認する。
       `"completed"`以外(3問シーケンス進行中)であれば、本文中の受信テキストをLLMに
       一切渡さず`_process_profile_collection_reply()`へ委譲して即座にreturnする
       (通常の受注メモ生成・(a)(b)(c)の文脈注入経路・usage_counter判定のいずれへも
       進まない)。`workshop_store`省略時・未連携user_idの場合はこの分岐自体をスキップし
       (後方互換)、`"completed"`到達後は通常通り1.以降へ進む。
    1. message.type != "text" のイベント(画像単体送信等)は本フローの対象外とし、
       返信を送らずhandled=Falseで返す。
    2. LLM呼び出し結果を検証し、エラーがあれば同一入力で1回だけ再生成をリクエストする。
       再生成後もエラーが残る場合は安全側に倒し、定型の再送依頼文言を返す。
    2.5. (chatbot-intent-classification-wiring-design.md、新設)`apply_chatbot_followup_
       hint=True`(呼び出し元のprocess_message_event()がchatbot_intent_classifierで
       memo_processing_requestと判定した場合のみ渡す)の場合、status=="generated"の
       返信文組み立て直後(4節checkout_intent分岐以外)に`append_faq_followup_hint()`を
       適用する。意図分類レイヤー未接続時(既定のFalse)は本節を一切スキップし、既存の
       挙動を変えない。
    3. status=cancellation_intent/downgrade_intent/cancellation_unclearの場合、
       portal_link_providerが渡されていればsubscription_procedure_notice.body中の
       ポータルURLプレースホルダを実URLへ置換する。未接続時は安全側フォールバック文言を返す。
    4. (フェーズ64、新設) `user_profile_store`・`workshop_store`・`usage_counter_store`の
       3つ全てが渡された場合のみ、LLM呼び出しの前に`usage_counter_workshop.
       process_generation_request()`(フェーズ30〜60で実装済みの統合エントリポイント)を
       呼び出す。これは(1)`check_and_apply_pending_member_reduction`→(2)
       `ensure_member_is_active`→(3)`is_payment_suspended`/`is_trial_period_over`による
       生成可否判定→(4)`check_and_increment_usage`→(5)トライアル終了通知要否判定、の順で
       実行される(usage_counter_workshop.py参照)。`TrialPeriodOverError`・
       `PaymentSuspendedError`が送出された場合はLLM呼び出しを行わずそれぞれ
       `TRIAL_PERIOD_OVER_NOTICE`・`PAYMENT_SUSPENDED_NOTICE`を返信して即座に処理を終える
       (aircon-pashaの`_is_generation_paused()`/`_is_payment_suspended()`と同じ「LLM呼び出し
       前にブロックする」方針)。3つのうちいずれかが未接続(None)の場合は本ブロックを
       スキップし、従来通りusage_counter・トライアル判定なしで動作する(安全側デフォルト)。
       `dispatch_webhook_events()`(フェーズ62・63で次の課題としていたもの)はフェーズ続き
       (本docstring初出より後)で実装済みとなったが、その`process_message_event()`委譲は
       「3ストア全接続時のみ連携判定を行い未連携user_idをここまで到達させない」だけであり
       (process_message_event()docstring参照)、`SubscriptionCanceledError`・
       `MemberRemovedError`(解約確定済み・縮小除外済みのリンク済みuser_idから届く
       リクエスト)はこの連携判定の対象外のため従来通り到達しうる。`WorkshopNotLinkedError`も
       linking_store のみ未接続という構成では連携判定自体がスキップされ到達しうる
       (process_message_event()docstring「3つのストアのいずれかが未接続」節参照)。
       フェーズ401までこれら3例外は本関数のtry/exceptで捕捉しておらず未処理例外のまま
       呼び出し元へ伝播する欠落があったため、フェーズ401で`SUBSCRIPTION_CANCELED_NOTICE`・
       `REMOVED_MEMBER_NOTICE`・`LINKING_REQUIRED_MESSAGE`への変換をそれぞれ追加した
       (以下のtry/except参照)。
    5. (フェーズ64、新設) 4.の`process_generation_request()`が
       `GenerationRequestResult.trial_end_notification_due=True`を返した場合(経路(A)、
       trial-end-notification-design.md 2節)、最終的な返信文の末尾に
       `format_trial_end_notification_message(1)`(経路(A)は常に実績1回、design 2節)を
       付記し、`TRIAL_END_QUICK_REPLY`を返信のquick_replyとして添付する
       (aircon-pashaのフェーズ137相当、追加のPush API呼び出し・課金を発生させない方針)。
       この付記は`process_generation_request()`がLLM呼び出し前に実行される(4.参照)ため、
       最終的なstatusがgenerated以外(out_of_scope等)であっても行われる。これは
       `trial_generation_used`自体がLLM呼び出しの成否・内容と独立して「生成リクエストを
       受け付けた時点」で確定する既存の設計(usage_counter_workshop.pyフェーズ60時点の
       実装、`process_generation_request()`のdocstring参照)をそのまま踏襲したものであり、
       本フェーズで新たな判断を加えたものではない。なお、4.の時点で`trial_end_notified_at`
       は既に書き込み済みのため、この後LLM呼び出し自体が失敗(`api_failure=True`)・
       検証エラーが2回とも解消しない(定型フォールバック文言を返す)場合、通知文言は
       ユーザーへ届かないまま「送信済み」として記録される(二重送信防止フラグが先に
       立ってしまうため、次回以降の生成でも再送されない)。発生頻度は低いと見込むが
       未解消の既知の制約として次の課題に残す。
    6. (フェーズ73、フェーズ74で文言分岐を追加) 4.の`process_generation_request()`が返す
       `GenerationRequestResult.usage`(`UsageCheckResult`)と、`workshop_store.
       get_subscription_status()`から求めた`is_trial`(`!= "active"`、4.の
       `TrialPeriodOverError`判定と同じ式)を`format_limit_approaching_notice()`
       (limit-approaching-notification-design.md)に渡し、月間生成回数が「残り1回」に
       達した、または上限を超えた場合の定型文言を最終的な返信文の末尾に付記する。
       `is_trial=True`(トライアル中、有償契約未確定)の場合は「上限到達後は追加料金」
       ではなく「トライアル終了後は有料プランへの申し込みが必要」という文言に差し替わる
       (design 6節、フェーズ73が5節に残していた課題への対応)。5.のトライアル終了通知と
       判定条件が独立している(現行3プランでは原理的に同一回で重複しない)ため、両方が
       真になった場合はいずれも付記する。
    7. (フェーズ75、新設) 6.の`limit_notice`が`is_trial=True`(トライアル期間中)の文言で
       付記された場合、5.のトライアル終了通知と同じ`TRIAL_END_QUICK_REPLY`
       (「▼ 有料プランへ進む」ボタン)を返信のquick_replyとして併せて添付する
       (limit-approaching-notification-design.md 7節、フェーズ74が範囲外としていた課題への
       対応)。`is_trial=False`(既に有償契約済みで従量課金が発生するケース)の場合は
       ボタンを添付しない(既に契約済みのため「有料プランへ進む」という導線が不要なため)。
       5.のトライアル終了通知添付条件(生涯最初の生成1回目のみ)と6.の本条件(「残り1回」
       到達時のみ)は判定条件が独立しており現行プランでは同一回で重複しないため、
       両者の単純なor条件でボタン添付要否を決定する。
    8. (フェーズ108〜110で(a)(b)(c)個別に直接評価する積み上げ方式として実配線し、
       フェーズ111で`select_message_context()`統合関数への一本化に置き換えた)
       message-context-selection-design.md 6節が指摘していた`select_message_context()`
       未配線の3系統(a)(b)(c)について、4.の`process_generation_request()`を直接
       呼び出す代わりに`select_message_context()`を1回だけ呼び出し、その`kind`で
       (a)`contractor_transfer_expired_notice`→`_process_contractor_transfer_expired_
       notice()`、(b)`contractor_transfer_confirmation`→`_process_contractor_transfer_
       confirmation()`、(c)`member_retention_notice`→`_process_member_retention_
       notice()`、のいずれかへ委譲して即座にreturnする(いずれも文脈注入付きのLLM
       呼び出しで、4.以降〈通常の受注メモ生成・7a〜7cの意図検知・5.6.7.の付記〉へは
       一切進まない)。(d)`generation_request`の場合のみ、`select_message_context()`が
       内部で1回だけ実行した`process_generation_request()`の結果を
       `MessageContext.generation_result`からそのまま受け取り、4.以降の処理を続ける
       (message-context-selection-design.md 12節が一本化の前提条件としていた「(d)戻り値を
       そのまま使えば二重呼び出しにはならない」という整理の通り、本関数側で改めて
       `process_generation_request()`を呼び出すことはない)。`TrialPeriodOverError`・
       `PaymentSuspendedError`は(d)経路でのみ送出されうるため、`select_message_context()`
       呼び出し全体を1つのtry/exceptで囲めば従来と同じ捕捉ができる。
    9. (フェーズ178設計・フェーズ179実装、first-generation-self-check-notification-
       design.md) 8.の(d)経路で`generation_result.usage.workshop_id`を取得できた場合に
       限り、LLM出力の最終的な`status`が`"generated"`、かつ`workshop_store.
       get_first_generation_notice_sent(workshop_id)`がまだ`False`(そのworkshopに
       とって最初の`status="generated"`成功)の場合、6.7.の付記の後(文字数上限
       フォールバック早期return後、`_reply_with_retry`直前)に`FIRST_GENERATION_NOTICE_
       MESSAGE`を返信本文の末尾へ付記する。送信者が代表者・追加職人のいずれであっても
       workshop単位で1回のみ付記し、既に送信済みの場合や(a)(b)(c)の文脈注入経路
       (8.で即座にreturnするため到達しない)、`status`が`"generated"`以外の場合は
       付記しない。5.の`trial_end_notified_at`(呼び出し前に書き込む設計)とは異なり、
       本フラグは`_reply_with_retry`の戻り値`reply_sent`が`True`だった場合にのみ
       `workshop_store.set_first_generation_notice_sent()`を呼び出す(LINE API呼び出し
       自体が失敗した場合まで「案内送信済み」として記録してしまわないための意図的な差)。
    10. (フェーズ428、新設。closure-period-input-flow-design.md 5節・フェーズ426方針)
        1.の`message.type != "text"`判定の直後、分岐に入る前の時点で`_reference_date_
        from_event(event)`により`reference_date`(`event["timestamp"]`のUTC日付化、
        ISO 8601文字列)を一度だけ算出し、(a)(b)(c)(b2)・(d)いずれの`llm_call.
        generate()`呼び出し経路にも共通コンテキストとして渡す(`context`辞書とは別の
        常時引数)。新規の外部API接続は不要(LINE Webhookイベントが元々持つ
        フィールドのみを用いる)。`timestamp`欠落時はNoneとなり、reference_date未導入
        時と同じ既存動作にフォールバックする。
    11. (フェーズ431、新設。closure-period-input-flow-design.md 4節・フェーズ424方針)
        (d)generation_request経路(8.で`context.generation_result`を受け取った直後、
        closure_period_active文脈の算出と同じ箇所)でのみ、`workshop_store.
        get_closure_period()`の戻り値から`existing_closure_period_start_date`/
        `existing_closure_period_end_date`(いずれもISO 8601文字列、未設定ならNone)を
        算出し、`llm_call.generate()`へ常時引数として渡す。10.のreference_dateと異なり
        workshop_id解決後でないと算出できないため分岐前の共通算出はできず、
        (a)(b)(c)・(b2)の強制文脈経路(通常生成自体を差し替えるためclosure_period_
        noticeを返しえない)には渡らない(常にNone)。closure_period_active文脈の
        有無(今日が休業期間内かどうか)とは独立に、closure_period自体が設定済みで
        あれば常に渡す(4節の確認依頼文言2パターン分岐は「設定済みか否か」のみに
        依存するため)。
    """
    message = event.get("message", {})
    if message.get("type") != "text":
        return MemoProcessResult(handled=False, reply_sent=False, reply_text=None)

    reply_token = event["replyToken"]
    memo_text = message["text"]
    user_id = event.get("source", {}).get("userId")

    # フェーズ428(reference_dateの実配線、closure-period-input-flow-design.md 5節・
    # フェーズ426方針): (a)〜(d)いずれの呼び出し経路でも共通して使う値のため、分岐に
    # 入る前のこの時点で一度だけ算出する。
    reference_date = _reference_date_from_event(event)

    if user_profile_store is not None and workshop_store is not None and user_id:
        profile_collection_workshop_id = user_profile_store.get_workshop_id(user_id)
        if profile_collection_workshop_id is not None:
            profile_collection_step = workshop_store.get_profile_collection_step(
                profile_collection_workshop_id
            )
            if profile_collection_step != PROFILE_COLLECTION_STEP_COMPLETED:
                return _process_profile_collection_reply(
                    reply_client, reply_token, memo_text, workshop_store,
                    workshop_id=profile_collection_workshop_id, step=profile_collection_step,
                )

    trial_end_notification_due = False
    limit_notice: Optional[str] = None
    limit_notice_is_trial = False
    first_generation_workshop_id: Optional[str] = None
    if (
        user_profile_store is not None
        and workshop_store is not None
        and usage_counter_store is not None
        and user_id
    ):
        resolved_now = now if now is not None else datetime.now(timezone.utc)

        # フェーズ108(message-context-selection-design.md 6節の配線漏れのうち(a)分に
        # 対応): select_message_context()と同じcheck_and_expire_pending_contractor_
        # transfer()を直接呼び出し、期限切れpendingを検出した場合はprocess_generation_
        # request()以降(7a〜7cの意図検知を含む通常の受注メモ生成)へは一切進まず、(a)の
        # 文脈注入経路へ委譲する。送信者が契約者本人かどうかは問わない(1節(a)の通り)。
        # (b)契約者交代・再確認応答検知、(c)「残すメンバー」連絡検知への配線は次の課題
        # として未着手のまま残す(select_message_context()自体はまだ呼び出さない)。
        # フェーズ111(message-context-selection-design.md 12節「次の課題」に対応):
        # (a)(b)(c)それぞれ専用の判定条件をここで個別に直接評価していた積み上げ方式
        # (フェーズ108〜110)を廃し、select_message_context()への一本化に置き換えた。
        # (d)経路のprocess_generation_request()呼び出しもselect_message_context()内で
        # 1回のみ行われ、その結果はMessageContext.generation_resultとしてそのまま
        # 受け取るため、12節が懸念していた二重呼び出しは発生しない(select_message_
        # context()自身がprocess_generation_requestを呼ぶのは(d)判定に到達した場合の
        # 1回のみで、本関数側で改めて呼び出すことはない)。TrialPeriodOverError・
        # PaymentSuspendedError・SubscriptionCanceledError・MemberRemovedErrorは
        # (d)経路でのみ送出されうる((a)(b)(c)判定自体はprocess_generation_requestを
        # 呼ばない)。WorkshopNotLinkedErrorはselect_message_context()冒頭のworkshop_id
        # 解決時点((a)(b)(c)(d)いずれよりも前)で送出されうる。いずれもselect_message_
        # context()呼び出し全体を1つのtry/exceptで囲めば足りるため、以下で4例外種別
        # 全てをexcept節に列挙する(フェーズ401: 従来TrialPeriodOverError・
        # PaymentSuspendedErrorの2種別しか捕捉しておらず、残り2種別は未処理例外のまま
        # 呼び出し元へ伝播する欠落があった)。
        try:
            context = select_message_context(
                user_id, resolved_now, user_profile_store, workshop_store, usage_counter_store,
            )
        except TrialPeriodOverError:
            # push-delivery-quick-reply-cta-text-mismatch-design.md対応: quick_replyを
            # 実際に添付できない配信経路(supports_quick_reply=False)では、ボタンへの
            # 言及を含まない代替文言・quick_reply=Noneを使う。
            can_attach_button = getattr(reply_client, "supports_quick_reply", True)
            trial_over_notice = (
                TRIAL_PERIOD_OVER_NOTICE if can_attach_button else TRIAL_PERIOD_OVER_NOTICE_NO_BUTTON
            )
            reply_sent = _reply_with_retry(
                reply_client, reply_token, trial_over_notice,
                quick_reply=TRIAL_END_QUICK_REPLY if can_attach_button else None,
            )
            return MemoProcessResult(
                handled=True, reply_sent=reply_sent,
                reply_text=trial_over_notice if reply_sent else None,
                generation_paused=True,
            )
        except PaymentSuspendedError:
            reply_sent = _reply_with_retry(reply_client, reply_token, PAYMENT_SUSPENDED_NOTICE)
            return MemoProcessResult(
                handled=True, reply_sent=reply_sent,
                reply_text=PAYMENT_SUSPENDED_NOTICE if reply_sent else None,
                payment_suspended=True,
            )
        except SubscriptionCanceledError:
            # フェーズ401: process_generation_request()が送出しうるがこれまで本関数側で
            # 捕捉していなかった(TrialPeriodOverError・PaymentSuspendedErrorのみ捕捉)ため、
            # 解約確定済みworkshopからのメッセージで未処理例外のまま呼び出し元へ伝播していた
            # 欠落への対応(aircon-pashaのSubscriptionCanceledError捕捉と同じ方針)。
            reply_sent = _reply_with_retry(reply_client, reply_token, SUBSCRIPTION_CANCELED_NOTICE)
            return MemoProcessResult(
                handled=True, reply_sent=reply_sent,
                reply_text=SUBSCRIPTION_CANCELED_NOTICE if reply_sent else None,
                subscription_canceled=True,
            )
        except MemberRemovedError:
            # フェーズ401: 縮小猶予期間到達後、除外対象メンバー自身が最初に送ってきた
            # メッセージがcheck_and_apply_pending_member_reduction()の確定処理と同一
            # リクエスト内でMemberRemovedErrorを送出するケース(上記と同じ欠落)。
            reply_sent = _reply_with_retry(reply_client, reply_token, REMOVED_MEMBER_NOTICE)
            return MemoProcessResult(
                handled=True, reply_sent=reply_sent,
                reply_text=REMOVED_MEMBER_NOTICE if reply_sent else None,
                member_removed=True,
            )
        except WorkshopNotLinkedError:
            # フェーズ401: process_message_event()の連携判定(linking_enabled)が通常は
            # 未連携user_idをここまで到達させないが、3ストアのうちlinking_storeのみ未接続
            # (user_profile_store・workshop_store・usage_counter_storeは接続済み)という
            # 構成では連携判定自体がスキップされ、未連携user_idがそのままselect_message_
            # context()まで到達しうる(process_message_event()docstring「3つのストアの
            # いずれかが未接続」節参照)。安全側としてLINKING_REQUIRED_MESSAGEで応答する
            # (未連携時の既存文言をそのまま流用し、新規文言は設けない)。
            reply_sent = _reply_with_retry(reply_client, reply_token, LINKING_REQUIRED_MESSAGE)
            return MemoProcessResult(
                handled=True, reply_sent=reply_sent,
                reply_text=LINKING_REQUIRED_MESSAGE if reply_sent else None,
                workshop_not_linked=True,
            )

        if context.kind == MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_EXPIRED_NOTICE:
            return _process_contractor_transfer_expired_notice(
                llm_call, reply_client, reply_token, memo_text,
                candidate_member_name=context.expired_transfer.candidate_member_name,
                reference_date=reference_date,
            )
        if context.kind == MESSAGE_CONTEXT_CONTRACTOR_TRANSFER_CONFIRMATION:
            pending_transfer = workshop_store.get_pending_contractor_transfer(context.workshop_id)
            return _process_contractor_transfer_confirmation(
                llm_call, reply_client, reply_token, memo_text,
                workshop_id=context.workshop_id,
                candidate_user_id=pending_transfer.candidate_user_id,
                candidate_member_name=pending_transfer.candidate_member_name,
                workshop_store=workshop_store,
                reference_date=reference_date,
            )
        if context.kind == MESSAGE_CONTEXT_CLOSURE_PERIOD_REGISTRATION_CONFIRMATION:
            return _process_closure_period_registration_confirmation(
                llm_call, reply_client, reply_token, memo_text,
                workshop_id=context.workshop_id,
                workshop_store=workshop_store,
                reference_date=reference_date,
            )
        if context.kind == MESSAGE_CONTEXT_MEMBER_RETENTION_NOTICE:
            return _process_member_retention_notice(
                llm_call, reply_client, reply_token, memo_text,
                workshop_id=context.workshop_id,
                workshop_store=workshop_store,
                reference_date=reference_date,
            )

        generation_result = context.generation_result
        first_generation_workshop_id = generation_result.usage.workshop_id
        trial_end_notification_due = generation_result.trial_end_notification_due
        # フェーズ74: process_generation_request()内のTrialPeriodOverError分岐
        # (subscription_status != "active"判定)と同じ式で「トライアル中か」を求め、
        # format_limit_approaching_notice()の文言分岐に渡す(design 6節)。
        is_trial = workshop_store.get_subscription_status(generation_result.usage.workshop_id) != "active"
        limit_notice = format_limit_approaching_notice(generation_result.usage, is_trial)
        limit_notice_is_trial = is_trial

        # new-year-closure-notice-design.md フェーズ416: (d)generation_request経路でのみ、
        # is_within_closure_period()がTrueの場合に限りclosure_period_active文脈を注入する
        # (フェーズ413のclosure_notice_suffix〈status=generated時のみ非null許容〉を
        # 実際にLLMへ生成させるための、message-context-selection-design.mdの(a)(b)(c)とは
        # 別レイヤーの追加文脈。(a)(b)(c)のように通常生成を差し替えるものではなく、
        # 4.のprocess_generation_request()自体の可否判定とも独立している)。
        closure = workshop_store.get_closure_period(generation_result.usage.workshop_id)
        resolved_today = (now if now is not None else datetime.now(timezone.utc)).date()
        if is_within_closure_period(closure, resolved_today):
            generation_context = {
                "kind": MESSAGE_CONTEXT_CLOSURE_PERIOD_ACTIVE,
                "closure_end_date": closure.end_date.isoformat(),
            }
        else:
            generation_context = None

        # closure-period-input-flow-design.md 4節(フェーズ424確定)・フェーズ431で
        # 実配線する既存closure_period現在値のLLM入力コンテキスト注入。上記の
        # closure_period_active文脈(今日が休業期間内かどうか)とは独立に、
        # closure_period_registration_selection検知時のclosure_period_notice.body
        # 2パターン分岐(4節)にLLMが現在値を使えるよう、(d)経路でのみ常に算出する
        # (reference_dateと異なりworkshop_id解決後でないと算出できないため、
        # 分岐前ではなくこの(d)ブロック内で算出する。(a)(b)(c)・(b2)は通常生成自体を
        # 差し替える強制文脈のためclosure_period_noticeを返しえず、この値は不要)。
        existing_closure_period_start_date = closure.start_date.isoformat() if closure else None
        existing_closure_period_end_date = closure.end_date.isoformat() if closure else None
    else:
        generation_context = None
        existing_closure_period_start_date = None
        existing_closure_period_end_date = None

    try:
        instance = _generate_with_api_retry(
            llm_call, memo_text, context=generation_context, reference_date=reference_date,
            existing_closure_period_start_date=existing_closure_period_start_date,
            existing_closure_period_end_date=existing_closure_period_end_date,
        )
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
                llm_call, memo_text, retry_context=_summarize_errors_for_retry(errors),
                context=generation_context, reference_date=reference_date,
                existing_closure_period_start_date=existing_closure_period_start_date,
                existing_closure_period_end_date=existing_closure_period_end_date,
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
        reply_sent = _reply_with_retry(reply_client, reply_token, VALIDATION_FAILURE_FALLBACK_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=VALIDATION_FAILURE_FALLBACK_MESSAGE if reply_sent else None,
            validation_errors=errors, retried=retried,
        )

    if (
        instance["status"] == "checkout_intent"
        and checkout_session_client is not None
        and user_profile_store is not None
        and workshop_store is not None
    ):
        # handle_checkout_intent(checkout-initiation-flow-design.md 3節・5節末尾)。
        # LLMがcheckout_notice.bodyとして一次応答の文面を組み立てているが(厳守事項7b、
        # includes_checkout_urlは常にfalse)、status=checkout_intent(明確な意図、
        # pricing_inquiry/checkout_intent_unclearは対象外)かつ3依存が揃っている場合は、
        # resolve_checkout_intent()(process_postback_event()と共通の3節手順2〜7実装)が
        # 組み立てる実際の案内(未連携/非契約者/重複契約防止/実Checkout SessionのURL)で
        # checkout_notice.bodyを置き換える。3依存のいずれかが未接続の場合は従来通り
        # checkout_notice.bodyをそのまま返す(実Stripe接続前の後方互換フォールバック)。
        resolution = resolve_checkout_intent(
            user_id, checkout_session_client, user_profile_store, workshop_store,
        )
        reply_text = resolution.message
        checkout_url = resolution.checkout_url
    elif (
        instance["status"] == "workshop_invite_request"
        and invite_store is not None
        and user_profile_store is not None
        and workshop_store is not None
    ):
        # craftsman-account-linking-design.md 5節・11節: LLMがworkshop_invite_notice.body
        # として一次応答の文面を組み立てているが(includes_invite_codeは常にfalse、実際の
        # コード発行はPython側に委ねる設計)、status=workshop_invite_request(明確な意図、
        # workshop_invite_request_unclearは対象外)かつ3依存が揃っている場合は、
        # resolve_workshop_invite_request()が組み立てる実際の案内(未連携/非契約者/
        # プラン不足/人数上限/実招待コード)でworkshop_invite_notice.bodyを置き換える。
        # checkout_intent分岐と同じ後方互換方針で、invite_store等が未接続の場合は従来通り
        # workshop_invite_notice.bodyをそのまま返す。
        resolution = resolve_workshop_invite_request(
            user_id, invite_store, user_profile_store, workshop_store,
            now if now is not None else datetime.now(timezone.utc),
            rng if rng is not None else random.Random(),
        )
        reply_text = resolution.message
        checkout_url = None
    elif (
        instance["status"] == "contractor_transfer_selection"
        and workshop_store is not None
    ):
        # フェーズ420で新規発見した配線漏れ(kura-pashaフェーズ421で是正)。
        # contractor-transfer-design.md 3節・llm-system-prompt-draft.mdフェーズ107の
        # 方針により、LLMはcontractor_transfer_notice.specified_member_nameへ受信
        # メッセージ中の名指しをそのまま転記するのみで(member_user_idsとの突き合わせは
        # 行わない)、実際に既存メンバーと一致するかの判定はアプリケーション側の責務
        # (resolve_contractor_transfer_target)。一致した場合のみstart_pending_
        # contractor_transfer()でpending_contractor_transferを書き込み、次回メッセージで
        # is_contractor_transfer_confirmation_context()経由の確認文脈(b)へ遷移できる
        # ようにする(この書き込み自体がフェーズ34〜109のいずれでも配線されておらず、
        # 確認フロー全体が実質到達不能だった)。一致しない場合、LLMが生成した
        # contractor_transfer_notice.body(「◯◯様を新しい契約者として設定します」)を
        # そのまま返すと、存在しない・まだworkshopに参加していない相手でも手続きが
        # 進むかのように誤解させるため、CT2フィクスチャ(contractor_transfer_unclear)と
        # 同文のCONTRACTOR_TRANSFER_TARGET_NOT_FOUND_NOTICEへ差し替える。
        specified_member_name = instance["contractor_transfer_notice"]["specified_member_name"]
        candidate_user_id = resolve_contractor_transfer_target(
            first_generation_workshop_id, specified_member_name, workshop_store,
        )
        if candidate_user_id is not None:
            start_pending_contractor_transfer(
                first_generation_workshop_id, candidate_user_id, specified_member_name,
                now if now is not None else datetime.now(timezone.utc), workshop_store,
            )
            reply_text = format_reply_text(instance)
        else:
            reply_text = CONTRACTOR_TRANSFER_TARGET_NOT_FOUND_NOTICE
        checkout_url = None
    elif (
        instance["status"] == "closure_period_registration_selection"
        and workshop_store is not None
    ):
        # フェーズ421のREADME.md「次回候補(2)」で指摘した配線漏れの是正(kura-pasha
        # フェーズ422)。closure-period-input-flow-design.md 3節の確定方針
        # (`pending_contractor_transfer`と同型)にもかかわらず、本venture作成時から
        # set_pending_closure_period_registration()を呼び出す経路がどこにも存在せず、
        # apply_closure_period_registration()/cancel_pending_closure_period_registration()
        # (いずれもフェーズ417で新設・インポート済みだが未呼び出し)が前提とする
        # pending_closure_period_registrationが、休業期間登録フロー開始時点でそもそも
        # 一度も書き込まれないまま構造的に到達不能だった(contractor_transfer側で
        # フェーズ420〜421に発見・是正した配線漏れと同型)。closure_period_noticeの
        # start_date/end_date(LLMがISO 8601文字列として抽出済み)でstart_pending_
        # closure_period_registration()を呼び出し、pending_closure_period_registration
        # を書き込む。
        #
        # 注: 確認応答(「はい」「いいえ」等)受信後にapply_closure_period_registration()/
        # cancel_pending_closure_period_registration()を呼び出す確認文脈への遷移処理
        # (contractor_transfer側の_process_contractor_transfer_confirmation()・
        # is_contractor_transfer_confirmation_context()に相当するもの)は
        # is_closure_period_registration_confirmation_context()・
        # MESSAGE_CONTEXT_CLOSURE_PERIOD_REGISTRATION_CONFIRMATION・
        # _process_closure_period_registration_confirmation()としてフェーズ423で配線済み
        # (select_message_context()の(b2)分岐・本関数上部のcontext.kind分岐参照)。
        start_pending_closure_period_registration(
            first_generation_workshop_id,
            instance["closure_period_notice"]["start_date"],
            instance["closure_period_notice"]["end_date"],
            workshop_store,
        )
        reply_text = format_reply_text(instance)
        checkout_url = None
    elif (
        instance["status"] in ("cancellation_intent", "downgrade_intent")
        and user_profile_store is not None
        and workshop_store is not None
        and user_id is not None
        and (workshop_id_for_cancel := user_profile_store.get_workshop_id(user_id)) is not None
        and user_id != workshop_store.get_contractor_user_id(workshop_id_for_cancel)
    ):
        # subscription-cancellation-flow-design.md「複数職人プラン固有の論点」(フェーズ23
        # 仮決め方針)・step4-cancellation-downgrade-mock-script.md「次のステップ候補」
        # (フェーズ続き333で発見した未配線)への対応。checkout_intent分岐
        # (resolve_checkout_intent() 1950行目)・member_retention/contractor_transfer分岐
        # (1534・2255行目)と同じ`user_id != workshop_store.get_contractor_user_id(
        # workshop_id)`判定を、契約者本人以外からのcancellation_intent/downgrade_intentにも
        # 適用し、CONTRACTOR_ONLY_CHECKOUT_NOTICEと同型のCONTRACTOR_ONLY_CANCELLATION_
        # NOTICEへ置き換える。cancellation_unclear(厳守事項7a(iv)の意思確認一言のみの
        # 出力)は対象外とし、意図が明確でない入力まで誤って契約者以外をブロックしない。
        # checkout_intent分岐と同じ後方互換方針で、user_profile_store/workshop_store
        # いずれかが未接続・未連携user_idの場合は従来通りsubscription_procedure_notice.body
        # (またはそのポータルURL置換結果)をそのまま返す。
        reply_text = CONTRACTOR_ONLY_CANCELLATION_NOTICE
        checkout_url = None
    else:
        reply_text = format_reply_text(
            instance, portal_link_provider=portal_link_provider, user_id=user_id,
        )
        checkout_url = None
        if apply_chatbot_followup_hint and instance["status"] == "generated":
            reply_text = append_faq_followup_hint(reply_text)

    # character-limit-fallback-design.md(フェーズ83): status=generatedの3出力連結後の
    # 1本のテキストがLINE文字数上限を超える場合、limit_notice・トライアル終了通知の付記を
    # 行わず(既存のLlmApiError・検証エラー時フォールバックと同じ扱い)、
    # CHARACTER_LIMIT_FALLBACK_MESSAGEを職人向けに返す。
    if instance["status"] == "generated" and not check_message_length_within_line_limit(reply_text):
        reply_sent = _reply_with_retry(reply_client, reply_token, CHARACTER_LIMIT_FALLBACK_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=CHARACTER_LIMIT_FALLBACK_MESSAGE if reply_sent else None,
            retried=retried, character_limit_exceeded=True,
        )

    # character-limit-fallback-design.md「ソフト閾値監視」節対応。ハード上限未満の
    # 「通常想定を超える長さ」を観測するためのログのみで、生成失敗扱いにしない・
    # 送信フローに影響させない(aircon-pasha/course-set-pasha/line-reservation-aiと
    # 同じ目的・位置づけ)。
    if instance["status"] == "generated":
        soft_threshold_length = check_soft_length_threshold_for_monitoring(reply_text)
        if soft_threshold_length is not None:
            _logger.warning(
                "generated output exceeds soft length threshold (monitoring only, not blocking)",
                extra={
                    "event": "soft_length_threshold_exceeded",
                    "length": soft_threshold_length,
                },
            )

    # push-delivery-quick-reply-cta-text-mismatch-design.md対応: quick_replyを実際に
    # 添付できない配信経路(supports_quick_reply=False)かどうかを以降の文面出し分け・
    # ボタン添付判定の両方で共通して参照する。
    can_attach_button = getattr(reply_client, "supports_quick_reply", True)
    if limit_notice is not None:
        reply_text = f"{reply_text}\n\n{limit_notice}"
    if trial_end_notification_due:
        reply_text = (
            f"{reply_text}\n\n"
            f"{format_trial_end_notification_message(1, can_attach_button=can_attach_button)}"
        )
    # first-generation-self-check-notification-design.md(フェーズ178設計・フェーズ179
    # 実装)3節: そのworkshopにとって最初のstatus="generated"成功時のみ、送信者が
    # 代表者・追加職人のいずれであってもworkshop単位で1回だけ確認案内を付記する。
    # 文字数上限超過フォールバック時(上記で既に早期returnしている)には到達しないため、
    # limit_notice・トライアル終了通知と同じく自然に付記対象から除外される。
    # trial_end_notified_atが呼び出し前(process_generation_request内)で書き込まれるのとは
    # 異なり、本フラグはLINE返信の送信成功(reply_sent=True)を確認した後にのみ
    # set_first_generation_notice_sent()を呼び出す(下記)。これはLINE API呼び出し自体が
    # 失敗した場合に「案内は送れていないのに送信済み扱いになる」既知の制約
    # (docstring 5.参照)を本フラグには持ち込まないための意図的な差である。
    first_generation_notice_due = (
        instance["status"] == "generated"
        and workshop_store is not None
        and first_generation_workshop_id is not None
        and not workshop_store.get_first_generation_notice_sent(first_generation_workshop_id)
    )
    if first_generation_notice_due:
        reply_text = f"{reply_text}\n\n{FIRST_GENERATION_NOTICE_MESSAGE}"
    # フェーズ75: limit_notice_is_trial(トライアル中の残り1回/上限超過通知)の場合も
    # trial_end_notification_dueと同じCTAボタン(TRIAL_END_QUICK_REPLY)を添付する
    # (design.md 7節)。両条件が同時に真になることはない(5.のトライアル終了通知は生涯
    # 最初の生成1回目のみ、本CTAは「残り1回」到達時のみで現行プランでは同一回で重複
    # しない)ため、単純なor条件で足りる。
    attach_limit_notice_cta = limit_notice is not None and limit_notice_is_trial
    reply_sent = _reply_with_retry(
        reply_client, reply_token, reply_text,
        quick_reply=(
            TRIAL_END_QUICK_REPLY
            if (can_attach_button and (trial_end_notification_due or attach_limit_notice_cta))
            else None
        ),
    )
    if reply_sent and first_generation_notice_due:
        workshop_store.set_first_generation_notice_sent(first_generation_workshop_id)
    return MemoProcessResult(
        handled=True, reply_sent=reply_sent, reply_text=reply_text if reply_sent else None, retried=retried,
        trial_end_notification_sent=reply_sent and trial_end_notification_due,
        limit_notice_cta_attached=reply_sent and attach_limit_notice_cta,
        first_generation_notice_sent=reply_sent and first_generation_notice_due,
        checkout_url=checkout_url if reply_sent else None,
    )


# ---------------------------------------------------------------------------
# process_message_event()(フェーズ69、フェーズ98で招待コード解決を追加)
#
# フェーズ68「トーク上で送り返されたコードのworkshop作成への解決(message event側で
# コード形式のテキストをcreate_workshop_from_linking_code()へルーティングする処理)」を
# 次の課題として残していたのに着手する。aircon-pashaのprocess_message_event()
# (user-account-linking-design.md 3節)と同じ骨格(連携済みか否かで最初に分岐し、
# 未連携時は受信テキストが連携コードと解決できるかどうかのみを判定根拠とする、
# 「辞書引き一致を必須とし正規表現の形式一致のみでは連携コードと判定しない」方針)を
# 踏襲する。ただし本ventureはworkshop_linking.pyのcreate_workshop_from_linking_code()が
# 解決(resolve)とworkshop新規作成を1つの関数にまとめている点、および
# user_profile_store・workshop_store・linking_store3つ全てが揃わない限り連携判定
# そのものを行わない後方互換設計(フェーズ64のusage_counter連携と同じ考え方)である点が
# aircon-pasha版との差分となる。dispatch_webhook_events()側は本フェーズでmessageイベントの
# 委譲先をprocess_memo_event()からprocess_message_event()へ差し替える。
#
# フェーズ98追記: craftsman-account-linking-design.md 11.3節が残課題としていた
# 「招待コード(pending_workshop_invites)解決のmessage event側ルーティング配線」に
# 着手する。11.1〜11.2節の設計どおり、workshop新規作成用の連携コード(pending_links)と
# 既存workshopへの追加用の招待コード(pending_workshop_invites)は別名前空間で保存される
# ため、未連携ユーザーが送ってきたテキストは(1)まず連携コードとして
# create_workshop_from_linking_code()に解決を試み、(2)失敗した場合のみ招待コードとして
# add_member_from_invite_code()に解決を試みる、の2段構成とした(名前空間が分離されている
# ため両方を順に試しても誤って別の意味のコードとして解決される事故は起きない)。
# add_member_from_invite_code()自体が「既に同じworkshopに所属済みなら冪等成功」
# 「既に別workshopに所属済みならエラー」を内包しているが、本関数へ到達する時点で
# 呼び出し元は既に「user_profile_store.get_workshop_id(user_id) is None」を確認済み
# (このブロックの直前の分岐)であるため、招待コード解決に成功した場合は常に新規追加の
# 分岐(already_member=False)を通る。招待コードのみ有効(invite_storeのみ渡された)と
# いった組み合わせは想定していないため、招待コード解決の追加試行は`invite_store`が
# 渡された場合のみ行う後方互換設計とした(未指定時はフェーズ69までと同じ、連携コードの
# みを試す挙動のまま)。
# ---------------------------------------------------------------------------

LINKING_SUCCESS_MESSAGE = (
    "連携が完了しました。" + PROFILE_COLLECTION_ASK_NAME_MESSAGE
)

# design 11.3節が「本節未設計」として残していた招待コード解決成功時のウェルカムメッセージ
# (LINKING_SUCCESS_MESSAGE相当)。「連携」ではなく「工房への参加」という招待コード特有の
# 文脈を明示する以外はLINKING_SUCCESS_MESSAGEと同じ構成とした。
INVITE_JOIN_SUCCESS_MESSAGE = (
    "工房への参加が完了しました。依頼内容の簡単なメモを送ってください。"
)

# design 11.8節(フェーズ103): フェーズ102でadd_member_from_invite_code()に
# member_limit_reachedエラーが追加されたが、当時(フェーズ98)のcall site実装は
# membership.errorを見ずに「okでなければ全てLINKING_REQUIRED_MESSAGE」という分岐の
# ままだった。このエラーは「コード自体は正しく解決できたが業務ルールで拒否された」
# ケースであり、「コードが無効・期限切れ」と同じ案内では利用者が誤解する(正しい
# コードを送ったはずなのに連携コードの再送を促されてしまう)ため、専用の案内文言を
# 新設する(同エラーが追加された経緯・already_in_another_workshopとの扱いの違いは
# design 11.8節参照)。
MEMBER_LIMIT_REACHED_MESSAGE = (
    "このコードは有効ですが、工房の登録人数が上限に達しているため追加できません。"
    "人数の調整については契約者様にご確認ください。"
)

# design自体は解決失敗時の案内文言を確定させていないため、aircon-pashaのLINKING_REQUIRED_
# MESSAGEと同じ考え方(「連携コード自体が見つからない(未連携・期限切れ・入力ミス等)」と
# 「未連携のまま依頼メモを送った」を区別せず同一の案内に倒す)で本フェーズ新規に定める。
# フェーズ98: 招待コードとしても解決できなかった場合も同じ案内に倒す(連携コード・招待
# コードいずれも「6文字のコード」という見た目は同じであり、ユーザー視点でどちらの
# コードを送ったつもりかを区別する情報をこのメッセージだけでは持たないため)。
LINKING_REQUIRED_MESSAGE = (
    "先に連携コードの送信が必要です。友だち追加時にお送りした6文字の連携コードを、"
    "このトークにそのまま送信してください。コードの有効期限が切れた場合は、もう一度"
    "このトークを開くと新しいコードが届きます。"
)


def _maybe_handle_owner_faq_command(
    text: Optional[str],
    *,
    user_id: str,
    workshop_id: str,
    workshop_store: "WorkshopStoreProtocol",
    reply_client: ReplyClient,
    reply_token: str,
) -> Optional["MemoProcessResult"]:
    """owner-faq-routing-design.md(フェーズ126)の「FAQ」「Q1」〜「Q8」コマンド分岐。

    契約者本人(`workshop_store.get_contractor_user_id(workshop_id) == user_id`)から
    トリガーに一致する本文を受信した場合のみ処理し、`MemoProcessResult`を返す
    (LLM呼び出し・process_memo_event()へは進まない)。それ以外(契約者以外・
    トリガー不一致)は`None`を返し、呼び出し元に通常フローへ進ませる。
    """
    if user_id != workshop_store.get_contractor_user_id(workshop_id):
        return None

    if is_owner_faq_menu_trigger(text):
        reply_text = render_owner_faq_menu_message()
    else:
        code = match_owner_faq_item_code(text)
        if code is None:
            return None
        reply_text = render_owner_faq_answer_message(code)

    reply_sent = _reply_with_retry(reply_client, reply_token, reply_text)
    return MemoProcessResult(
        handled=True, reply_sent=reply_sent,
        reply_text=reply_text if reply_sent else None,
    )


def process_message_event(
    event: dict,
    llm_call: LlmCallClient,
    reply_client: ReplyClient,
    *,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    user_profile_store: Optional[UserProfileStoreProtocol] = None,
    workshop_store: Optional[WorkshopStoreProtocol] = None,
    usage_counter_store: Optional[UsageCounterStoreProtocol] = None,
    linking_store: Optional[LinkingCodeStoreProtocol] = None,
    invite_store: Optional[LinkingCodeStoreProtocol] = None,
    checkout_session_client: Optional["CheckoutSessionClient"] = None,
    chatbot_intent_classifier: Optional[ChatbotIntentClassificationClient] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    rng: Optional[RandomChoiceSource] = None,
    now: Optional[datetime] = None,
) -> MemoProcessResult:
    """messageイベントの入口(dispatch_webhook_events()からの委譲先)。

    `user_profile_store`・`workshop_store`・`linking_store`の3つ全てが渡された場合のみ、
    process_memo_event()へ進む前に連携状態で分岐する。

    - message.type != "text": process_memo_event()にそのまま委譲する(process_memo_event()
      自体が非テキストをhandled=Falseとして扱う既存の分岐をそのまま利用する)。
    - 連携済み(user_idかつ`user_profile_store.get_workshop_id(user_id)`が設定済み):
      まず`_maybe_handle_owner_faq_command()`(フェーズ126、owner-faq-routing-design.md)
      で契約者本人からの「FAQ」「Q1」〜「Q8」コマンドかどうかを判定し、一致すれば
      LLM呼び出し・process_memo_event()へは進まずその場で返信する。不一致の場合、
      `chatbot_intent_classifier`が渡されていれば
      chatbot-intent-classification-wiring-design.md 4節準拠で自由入力テキストの意図分類
      (CHATBOT_INTENT_VALUES、6分類)を行う。分類結果が`memo_processing_request`以外
      (FAQ系4分類・`other_needs_human`)の場合は`route_chatbot_intent()`に委譲し、
      LLM呼び出し・process_memo_event()へは進まずここで処理を終える。ただし
      `other_needs_human`で`escalation_push_client`未接続の場合は`route_chatbot_intent()`を
      呼ばず(push_client必須のためValueErrorになる)、運営者通知を送らずに
      `OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT`のみ返す(design 3節、無応答放置よりも
      通知漏れを許容する安全側フォールバック)。分類結果が`memo_processing_request`の場合
      (分類失敗による`None`フォールバックを含む)、および`chatbot_intent_classifier`
      未指定時(既存呼び出し元)は本節の判定自体を行わず、process_memo_event()へそのまま
      委譲する。`memo_processing_request`と判定された場合のみ
      `apply_chatbot_followup_hint=True`を渡し、生成成功時の返信文末尾に
      `append_faq_followup_hint()`を適用させる(process_memo_event() 2.5節参照)。
    - 未連携: 受信テキストを`create_workshop_from_linking_code()`へ渡す。連携コードとして
      解決・workshop新規作成に成功した場合のみLINKING_SUCCESS_MESSAGEを返す。解決できない
      場合で、かつ`invite_store`が渡されている場合は、続けて`add_member_from_invite_code()`
      (design 11.2節、既存workshopへの追加用招待コードの解決)を試みる。こちらが成功した
      場合はINVITE_JOIN_SUCCESS_MESSAGEを返す(フェーズ98、design 11.3節「ウェルカム
      メッセージ」の残課題に対応)。工房の人数上限到達で拒否された場合
      (`member_limit_reached`、design 11.8節、フェーズ103)は、コード自体は有効に
      解決できているため「コードが無効・期限切れ」の場合と区別してMEMBER_LIMIT_
      REACHED_MESSAGEを返す(`already_in_another_workshop`は本関数へ到達する時点で
      呼び出し元が既にuser_idが未連携であることを確認済みのため実質到達し得ない分岐で
      あり、専用メッセージへの分岐は設けていない。design 11.8節参照)。それ以外の解決
      失敗(コード不一致・期限切れ・依頼メモの先送り送信等、いずれも区別しない)は
      LINKING_REQUIRED_MESSAGEを返す。process_memo_event()へは一切進めない(未連携
      user_idの利用回数カウントを発生させないため)。
    - user_idが取得できない未連携イベント(通常発生しない想定)も安全側に倒し
      LINKING_REQUIRED_MESSAGEを返す。
    - 3つのストアのいずれかが未接続(None)の場合は、フェーズ68以前と同じ後方互換動作として
      連携判定自体を行わずprocess_memo_event()へ直接委譲する(本venture側dispatch層が
      「process_memo_eventへ到達するのは常に連携済みuser_idのみ」という前提をまだ
      保証していないケースを含む、フェーズ64のprocess_memo_event() docstring 4.と同じ考え方)。
      `invite_store`はこの3つには含めない(招待コード解決は連携コード解決が失敗した
      場合の追加試行に過ぎず、未指定でもフェーズ69までの挙動をそのまま維持できるため)。
    """
    linking_enabled = (
        user_profile_store is not None
        and workshop_store is not None
        and linking_store is not None
    )
    message = event.get("message", {})

    if not linking_enabled or message.get("type") != "text":
        return process_memo_event(
            event, llm_call, reply_client,
            portal_link_provider=portal_link_provider,
            user_profile_store=user_profile_store,
            workshop_store=workshop_store,
            usage_counter_store=usage_counter_store,
            checkout_session_client=checkout_session_client,
            invite_store=invite_store,
            rng=rng,
            now=now,
        )

    user_id = event.get("source", {}).get("userId")
    if user_id:
        workshop_id = user_profile_store.get_workshop_id(user_id)
        if workshop_id is not None:
            faq_result = _maybe_handle_owner_faq_command(
                message.get("text"),
                user_id=user_id,
                workshop_id=workshop_id,
                workshop_store=workshop_store,
                reply_client=reply_client,
                reply_token=event["replyToken"],
            )
            if faq_result is not None:
                return faq_result
            chatbot_intent = None
            if chatbot_intent_classifier is not None:
                chatbot_intent = _classify_chatbot_intent_with_retry(
                    chatbot_intent_classifier, message.get("text", ""),
                )
                if chatbot_intent is not None and chatbot_intent != "memo_processing_request":
                    if chatbot_intent == "other_needs_human" and escalation_push_client is None:
                        reply_text = OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT
                    else:
                        reply_text = route_chatbot_intent(
                            chatbot_intent,
                            user_id=user_id,
                            memo_text=message.get("text", ""),
                            push_client=escalation_push_client,
                        )
                    reply_sent = _reply_with_retry(reply_client, event["replyToken"], reply_text)
                    return MemoProcessResult(
                        handled=True, reply_sent=reply_sent,
                        reply_text=reply_text if reply_sent else None,
                        chatbot_intent=chatbot_intent,
                    )
            return process_memo_event(
                event, llm_call, reply_client,
                portal_link_provider=portal_link_provider,
                user_profile_store=user_profile_store,
                workshop_store=workshop_store,
                usage_counter_store=usage_counter_store,
                checkout_session_client=checkout_session_client,
                invite_store=invite_store,
                rng=rng,
                now=now,
                apply_chatbot_followup_hint=(chatbot_intent == "memo_processing_request"),
            )

    reply_token = event["replyToken"]
    if not user_id:
        reply_sent = _reply_with_retry(reply_client, reply_token, LINKING_REQUIRED_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=LINKING_REQUIRED_MESSAGE if reply_sent else None,
        )

    resolved_now = now if now is not None else datetime.now(timezone.utc)
    creation = create_workshop_from_linking_code(
        message.get("text"), linking_store, user_profile_store, workshop_store, resolved_now,
    )
    if creation.ok:
        reply_sent = _reply_with_retry(reply_client, reply_token, LINKING_SUCCESS_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=LINKING_SUCCESS_MESSAGE if reply_sent else None,
        )

    if invite_store is not None:
        membership = add_member_from_invite_code(
            message.get("text"), user_id, invite_store, user_profile_store, workshop_store,
            resolved_now,
        )
        if membership.ok:
            reply_sent = _reply_with_retry(
                reply_client, reply_token, INVITE_JOIN_SUCCESS_MESSAGE
            )
            return MemoProcessResult(
                handled=True, reply_sent=reply_sent,
                reply_text=INVITE_JOIN_SUCCESS_MESSAGE if reply_sent else None,
            )
        if membership.error == "member_limit_reached":
            reply_sent = _reply_with_retry(
                reply_client, reply_token, MEMBER_LIMIT_REACHED_MESSAGE
            )
            return MemoProcessResult(
                handled=True, reply_sent=reply_sent,
                reply_text=MEMBER_LIMIT_REACHED_MESSAGE if reply_sent else None,
            )

    reply_sent = _reply_with_retry(reply_client, reply_token, LINKING_REQUIRED_MESSAGE)
    return MemoProcessResult(
        handled=True, reply_sent=reply_sent,
        reply_text=LINKING_REQUIRED_MESSAGE if reply_sent else None,
    )


# ---------------------------------------------------------------------------
# Webhook即時ACK・2関数構成への翻案(webhook-async-two-function-design.md「残課題・次回
# 候補(1)」の実装)。course-set-pashaフェーズ371のPushBackedReplyClientパターンを、
# 本venture側はprocess_memo_event()ではなくprocess_message_event()の階層で適用する
# (設計書「採用方式」節: 同期reply可能な1./2a./3.はFunction A内で処理済みのため、
# Function Bに到達するイベントは常に2b./2c./4.のいずれかであり、process_message_event()
# 自体を無変更のまま呼び出し直しても1./2a./3.へは再度到達しない)。
# ---------------------------------------------------------------------------

class PushBackedReplyClient:
    """process_message_event_async()(Function B相当)がprocess_message_event()・
    process_memo_event()本体を変更せずそのまま呼び出せるようにする、ReplyClientプロトコルを
    push_client経由で満たすアダプタ(webhook-async-two-function-design.md「既存コードへの
    影響」節: `reply_client`の代わりに`push_client`を渡す形に差し替えるだけで流用できる、
    の実装。course-set-pashaフェーズ371のPushBackedReplyClientと同じ考え方)。

    Cloud Tasks経由では`replyToken`(1回限り有効)は伝播されないため、`reply()`に渡される
    `reply_token`は無視し、コンストラクタで固定されたuser_idへ常に
    `push_client.send_message()`で送信する。`_reply_with_retry()`がReplyApiErrorを捕捉して
    1回だけ再試行する既存の挙動をそのまま活かすため、push送信失敗(LinePushDeliveryError)は
    ReplyApiErrorへ変換して再送出する。

    既知の制約だった事項(フェーズ続き392・393): 本venture側の`ReplyClient`プロトコルは
    `quick_reply`(トライアル終了通知の「▼ 有料プランへ進む」ボタン、TRIAL_END_QUICK_REPLY)を
    受け取れるが、当時の`LinePushClient.send_message()`にはquick_reply相当の引数が無かった
    ため、本アダプタ経由の送信では`quick_reply`を黙って読み捨てていた。この読み捨てにより、
    `format_trial_end_notification_message()`・`TRIAL_PERIOD_OVER_NOTICE`本文中の「下のボタン
    から有料プランをお選びください」という一文が、本アダプタ経由の配信では実在しないボタンを
    指す不整合になる実害が確認され(push-delivery-quick-reply-cta-text-mismatch-design.md
    参照)、フェーズ続き393でクラス属性`supports_quick_reply = False`を公開し、呼び出し元
    (process_memo_event())が`getattr(reply_client, "supports_quick_reply", True)`で判定して
    ボタンへの言及を含まない代替文言(`TRIAL_PERIOD_OVER_NOTICE_NO_BUTTON`等)に出し分ける
    応急対応が取られていた。

    フェーズ400で根本対応: `LinePushClient.send_message()`自体にキーワード専用引数
    `quick_reply`(デフォルトNone)を追加し(LINE Messaging APIのPush API自体はReply API同様
    quickReplyオブジェクトをサポートする実仕様に合わせた拡張、subscription_cancellation_
    notification.py参照)、本クラスの`reply()`も`quick_reply`を読み捨てずpush_clientへ
    そのまま渡すようにした。これにより`supports_quick_reply`を`True`に戻し、
    フェーズ続き393の応急対応(ボタン非添付版の代替文言への出し分け)は実際には発動しなく
    なったが、他にも`ReplyClient`実装を追加する場合に備え、代替文言・分岐ロジック自体は
    (将来quick_reply非対応の配信経路が増える可能性に備えて)削除せず残してある。
    """

    supports_quick_reply = True

    def __init__(self, push_client: LinePushClient, user_id: str) -> None:
        self._push_client = push_client
        self._user_id = user_id

    def reply(
        self,
        reply_token: str,
        message_text: str,
        *,
        quick_reply: Optional[QuickReplyButton] = None,
    ) -> None:
        try:
            self._push_client.send_message(
                self._user_id, message_text, quick_reply=quick_reply
            )
        except LinePushDeliveryError as exc:
            raise ReplyApiError(str(exc)) from exc


def process_message_event_async(
    event: dict,
    llm_call: LlmCallClient,
    push_client: LinePushClient,
    *,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    user_profile_store: Optional[UserProfileStoreProtocol] = None,
    workshop_store: Optional[WorkshopStoreProtocol] = None,
    usage_counter_store: Optional[UsageCounterStoreProtocol] = None,
    linking_store: Optional[LinkingCodeStoreProtocol] = None,
    invite_store: Optional[LinkingCodeStoreProtocol] = None,
    checkout_session_client: Optional["CheckoutSessionClient"] = None,
    chatbot_intent_classifier: Optional[ChatbotIntentClassificationClient] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    rng: Optional[RandomChoiceSource] = None,
    now: Optional[datetime] = None,
) -> MemoProcessResult:
    """webhook-async-two-function-design.md「採用方式」のFunction B相当。

    Cloud TasksキューからFunction A(`dispatch_webhook_events()`内の振り分け前処理、
    次回候補(2))が起動する想定で、Function Aがenqueueしたイベント(`source.userId`・
    `message`本文・`webhookEventId`のみ、`replyToken`は含まない設計)を受け取り、
    `PushBackedReplyClient`経由でPush API送信に差し替えた上で`process_message_event()`を
    そのまま呼び出す。Function Aは2a.(FAQコマンド一致)・3.(連携コード/招待コード解決)・
    非テキストの3経路を既に同期処理済みのものだけをenqueueしないため、Function B側で
    `process_message_event()`を呼び直してもこれらの経路へ再度到達することはなく、
    2b.(意図分類→FAQ系/要人対応)・2c.(意図分類未接続時の生成)・4.(linking_enabled自体が
    偽の後方互換フォールバック)のいずれかに到達する。`event`に`replyToken`キーが無い場合
    でも`process_message_event()`・`process_memo_event()`が要求する必須キーを満たすため、
    未使用のプレースホルダ値(空文字列)を補う。
    """
    user_id = event.get("source", {}).get("userId")
    event_for_reply_client = event if "replyToken" in event else {**event, "replyToken": ""}
    return process_message_event(
        event_for_reply_client,
        llm_call,
        PushBackedReplyClient(push_client, user_id),
        portal_link_provider=portal_link_provider,
        user_profile_store=user_profile_store,
        workshop_store=workshop_store,
        usage_counter_store=usage_counter_store,
        linking_store=linking_store,
        invite_store=invite_store,
        checkout_session_client=checkout_session_client,
        chatbot_intent_classifier=chatbot_intent_classifier,
        escalation_push_client=escalation_push_client,
        rng=rng,
        now=now,
    )


# ---------------------------------------------------------------------------
# process_postback_event()(フェーズ71)
#
# フェーズ70で次の課題として残した「postback(有料プラン開始ボタン押下の処理関数)」に
# 着手する。aircon-pasha/prototype/cloud_function_webhook.pyのprocess_postback_event()・
# checkout-initiation-flow-design.md(フェーズ50)3節の`handle_checkout_intent`手順2〜7
# (手順1のLLM意図検知はpostback発火時には不要、ボタンのdata自体がstart_checkout系である
# ことで意図が既に確定しているため)と同じ骨格を、本ventureのworkshop単位の
# WorkshopStoreProtocol/UserProfileStoreProtocolへ翻案する。トライアル終了通知の
# 「▼ 有料プランへ進む」ボタン(TRIAL_END_QUICK_REPLY、フェーズ61・62で
# postback_data="action=start_checkout"を確定済み)がタップされた際の入口となる。
#
# aircon-pashaのprocess_postback_event()と異なり、本ventureにはStripe Billing Portal相当の
# `action=update_payment_method`ボタンの設計自体が無い(payment-failure-dunning-design.md
# 「1. 前提」参照、PortalLinkProviderは通知本文へのURL差し込みではなく文言案内のみで代替する
# 設計のため)。よって本フェーズはstart_checkout系postback1種類のみを対象とし、それ以外の
# `data`(未知のアクション・未知のplan_id)はhandled=Falseとして素通りする(将来別アクションを
# 追加する場合の拡張点、aircon-pashaと同じ考え方)。
# ---------------------------------------------------------------------------

CONTRACTOR_ONLY_CHECKOUT_NOTICE = (
    "有料プランのお申し込みは、契約者(工房を最初に作成した方)のみ操作できます。"
    "お手数ですが、契約者の方から改めてお申し込みください。"
)

# contractor-transfer-design.md「3. 確定する設計」(名指しされた相手がmember_user_idsに
# 含まれない場合、まだworkshopに参加していない第三者を指定した場合を含む)相当の文言。
# CT2フィクスチャ(status=contractor_transfer_unclear)のbodyと同文(フェーズ421、
# resolve_contractor_transfer_target()が一致を返さなかった場合にcontractor_transfer_
# selectionのLLM本文を差し替えるために使う)。
CONTRACTOR_TRANSFER_TARGET_NOT_FOUND_NOTICE = (
    "先に招待コードでworkshopへ加わっていただいてから、改めて契約者交代のご連絡をください。"
)

# subscription-cancellation-flow-design.md「複数職人プラン固有の論点」の仮決め方針
# (契約者本人以外からの解約・ダウングレード意図表明には「契約者様にご確認ください」
# 趣旨の案内に留める)に対応する文言。CONTRACTOR_ONLY_CHECKOUT_NOTICEと同じ文体で、
# 「申し込み」ではなく「解約・プラン変更のお手続き」に言い換えたもの(フェーズ続き334)。
CONTRACTOR_ONLY_CANCELLATION_NOTICE = (
    "解約・プラン変更のお手続きは、契約者(工房を最初に作成した方)のみ操作できます。"
    "お手数ですが、契約者の方からご確認・お手続きください。"
)

ALREADY_SUBSCRIBED_NOTICE = (
    "既にご契約中のため、この操作は不要です。プラン変更やお手続きについてご不明な点が"
    "あれば、そのままメモとしてご質問をお送りください。"
)


def format_checkout_reply_message(checkout_url: str) -> str:
    """checkout-initiation-flow-design.md 3節手順7の文面。aircon-pashaの
    format_checkout_reply_message()と同じくプレーンテキストでURLを案内する
    (Flex Message化は本フェーズの対応範囲外)。"""
    return (
        "お支払い手続きへのリンクをご案内します。下記URLからお進みください。\n"
        f"{checkout_url}"
    )


class CheckoutSessionClient(Protocol):
    """Stripe Checkout Session作成API呼び出しを表す差し替え可能なProtocol
    (checkout-initiation-flow-design.md 3節手順6、llm_call/reply_clientと同じ位置づけ)。
    実際の`stripe.checkout.Session.create(**params)`呼び出しは実Stripeアカウント接続後
    (オーナー承認待ち)に実クライアントへ差し替える。"""

    def create(self, params: dict) -> str:
        """`params`(build_checkout_session_params()の返り値)からCheckout SessionのURLを
        返す契約とする。"""
        ...


class InMemoryCheckoutSessionClient:
    """実Stripe接続の代わりに固定のプレースホルダURLを返すだけの検証用クライアント。
    呼び出しに使われたparamsを記録し、テストで組み立て内容を検証できるようにする。"""

    def __init__(self, url: str = "https://checkout.stripe.com/stub-session") -> None:
        self._url = url
        self.calls: List[dict] = []

    def create(self, params: dict) -> str:
        self.calls.append(params)
        return self._url


@dataclass
class PostbackEventResult:
    """process_postback_event()の結果。"""

    handled: bool
    reply_sent: bool
    checkout_url: Optional[str] = None


@dataclass
class CheckoutIntentResolution:
    """resolve_checkout_intent()の結果。`message`は呼び出し元がそのまま返信本文として
    使う想定(postback側はreply_token経由、message側はformat_reply_textの代わりに直接
    使う)。"""

    message: str
    checkout_url: Optional[str] = None


def resolve_checkout_intent(
    user_id: Optional[str],
    checkout_session_client: CheckoutSessionClient,
    user_profile_store: UserProfileStoreProtocol,
    workshop_store: WorkshopStoreProtocol,
    plan_id: str = DEFAULT_CHECKOUT_PLAN,
) -> CheckoutIntentResolution:
    """checkout-initiation-flow-design.md 3節手順2〜7の共通実装。

    process_postback_event()(postbackの`data`からplan_idが確定済みの経路)と
    process_memo_event()のcheckout_intent分岐(handle_checkout_intent、message eventで
    LLMが厳守事項7bによりcheckout_intentを検知した経路。ボタンによる明示的なplan選択が
    無いためDEFAULT_CHECKOUT_PLANを用いる)の双方から呼び出される
    (checkout-initiation-flow-design.md 5節末尾で「次に着手する際は本関数のロジックを
    message event側と共有できる形にリファクタリングできる見込み」としていた通り)。

    1. `user_profile_store.get_workshop_id(user_id)`でworkshopを特定する。user_id欠落・
       未連携(workshop_id未設定)の場合はLINKING_REQUIRED_MESSAGEを返す(design 3節手順2の
       異常系、craftsman-account-linking-design.mdの連携コード案内へフォールバック)。
    2. `workshop_store.get_contractor_user_id(workshop_id)`と`user_id`が一致しない場合、
       CONTRACTOR_ONLY_CHECKOUT_NOTICEを返し打ち切る(design 1節の権限モデル、design 3節
       手順3)。
    3. `workshop_store.get_subscription_status(workshop_id)`が既に`"active"`の場合、
       ALREADY_SUBSCRIBED_NOTICEを返し重複契約を防ぐ(design 3節手順4)。
    4. `workshop_store.get_stripe_customer_id(workshop_id)`(既存顧客の再利用、design 3節
       手順5)・`build_checkout_session_params()`(design 4節)・
       `checkout_session_client.create()`(design 3節手順6)でCheckout SessionのURLを取得し、
       `format_checkout_reply_message()`で返信本文を組み立てる(design 3節手順7)。
    """
    workshop_id = user_profile_store.get_workshop_id(user_id) if user_id else None
    if workshop_id is None:
        return CheckoutIntentResolution(message=LINKING_REQUIRED_MESSAGE)

    if user_id != workshop_store.get_contractor_user_id(workshop_id):
        return CheckoutIntentResolution(message=CONTRACTOR_ONLY_CHECKOUT_NOTICE)

    if workshop_store.get_subscription_status(workshop_id) == "active":
        return CheckoutIntentResolution(message=ALREADY_SUBSCRIBED_NOTICE)

    existing_stripe_customer_id = workshop_store.get_stripe_customer_id(workshop_id)
    params = build_checkout_session_params(workshop_id, plan_id, existing_stripe_customer_id)
    checkout_url = checkout_session_client.create(params)
    return CheckoutIntentResolution(
        message=format_checkout_reply_message(checkout_url), checkout_url=checkout_url,
    )


# ---------------------------------------------------------------------------
# resolve_workshop_invite_request()(フェーズ192)
#
# workshop_linking.issue_invite_code_for_workshop()(フェーズ97)は発行契機となる
# LLM意図検知(厳守事項7c、フェーズ99)・招待コード解決側のルーティング(フェーズ98)
# いずれも既に配線済みだったが、発行契機の意図検知(status=workshop_invite_request)を
# 受け取った後に実際にissue_invite_code_for_workshop()を呼び出すcall site自体が
# process_memo_event()に存在せず、常にworkshop_invite_notice.bodyの一次応答文言のみが
# 返され続ける(実際の招待コードが職人へ届かない)というcheckout_intent分岐との非対称な
# 抜けが残っていた。resolve_checkout_intent()と同じ骨格でこの抜けに対応する。
# ---------------------------------------------------------------------------

CONTRACTOR_ONLY_INVITE_NOTICE = (
    "職人の追加は、契約者(工房を最初に作成した方)のみ操作できます。"
    "お手数ですが、契約者の方から改めてお申し込みください。"
)

UPGRADE_REQUIRED_FOR_INVITE_NOTICE = (
    "職人の追加には複数職人プランへの変更が必要です。プラン変更をご希望の場合はその旨"
    "メッセージでお知らせください。"
)

INVITE_ISSUANCE_MEMBER_LIMIT_REACHED_NOTICE = (
    f"工房の登録人数が上限({MAX_MEMBER_COUNT}名)に達しているため、新たに招待コードを"
    "発行できません。人数の調整についてはご相談ください。"
)


def format_workshop_invite_reply_message(code: str) -> str:
    """design 5節: 発行した招待コードを、追加したい職人へ契約者自身が転送する文面。
    format_checkout_reply_message()と同じくプレーンテキストで組み立てる。"""
    return (
        "招待コードを発行しました。追加したい職人の方に下記コードをLINEで送っていただくよう"
        "お伝えください(24時間以内に一度だけ使用できます)。\n"
        f"{code}"
    )


@dataclass
class WorkshopInviteRequestResolution:
    """resolve_workshop_invite_request()の結果。`message`は呼び出し元がそのまま返信本文として
    使う想定(CheckoutIntentResolutionと同じ位置づけ)。"""

    message: str
    invite_code: Optional[str] = None


def resolve_workshop_invite_request(
    user_id: Optional[str],
    invite_store: LinkingCodeStoreProtocol,
    user_profile_store: UserProfileStoreProtocol,
    workshop_store: WorkshopStoreProtocol,
    now: datetime,
    rng: RandomChoiceSource,
) -> WorkshopInviteRequestResolution:
    """craftsman-account-linking-design.md 5節・11.1節の発行側実装。resolve_checkout_intent()と
    同じ骨格(user_idからworkshop_idを特定→専用ロジックへ委譲→エラー種別ごとに専用の
    案内文言へ変換)を踏襲する。

    1. `user_profile_store.get_workshop_id(user_id)`でworkshopを特定する。user_id欠落・
       未連携(workshop_id未設定)の場合はLINKING_REQUIRED_MESSAGEを返す。
    2. `issue_invite_code_for_workshop()`(design 5節・11.1節、フェーズ97実装済み)へ委譲する。
       同関数が発行主体チェック(`not_contractor`)・プランチェック(`upgrade_required`)・
       人数上限チェック(`member_limit_reached`、design 11.7節)を既に内包しているため、
       本関数はエラー種別ごとの専用案内文言への変換のみを行う。
    3. 成功時は`format_workshop_invite_reply_message()`で返信文を組み立てる。
    """
    workshop_id = user_profile_store.get_workshop_id(user_id) if user_id else None
    if workshop_id is None:
        return WorkshopInviteRequestResolution(message=LINKING_REQUIRED_MESSAGE)

    issuance = issue_invite_code_for_workshop(
        workshop_id, user_id, workshop_store, invite_store, now, rng,
    )
    if issuance.ok:
        return WorkshopInviteRequestResolution(
            message=format_workshop_invite_reply_message(issuance.code),
            invite_code=issuance.code,
        )
    if issuance.error == "not_contractor":
        return WorkshopInviteRequestResolution(message=CONTRACTOR_ONLY_INVITE_NOTICE)
    if issuance.error == "upgrade_required":
        return WorkshopInviteRequestResolution(message=UPGRADE_REQUIRED_FOR_INVITE_NOTICE)
    return WorkshopInviteRequestResolution(message=INVITE_ISSUANCE_MEMBER_LIMIT_REACHED_NOTICE)


def process_postback_event(
    event: dict,
    checkout_session_client: CheckoutSessionClient,
    reply_client: ReplyClient,
    user_profile_store: UserProfileStoreProtocol,
    workshop_store: WorkshopStoreProtocol,
) -> PostbackEventResult:
    """LINEの`postback`イベント1件を処理する(署名検証済みの前提、checkout-initiation-
    flow-design.md 3節手順2〜7)。

    `event["postback"]["data"]`をparse_start_checkout_postback_data()で解釈し、
    start_checkout系以外(未知のアクション・未知のplan_id)はhandled=Falseで素通りする。
    plan_idが確定した場合の以降の判定(未連携・非契約者・重複契約防止・Checkout Session
    発行)はresolve_checkout_intent()(design 3節手順2〜7の共通実装)に委譲する。
    """
    data = event.get("postback", {}).get("data")
    plan_id = parse_start_checkout_postback_data(data)
    if plan_id is None:
        return PostbackEventResult(handled=False, reply_sent=False)

    reply_token = event["replyToken"]
    user_id = event.get("source", {}).get("userId")
    resolution = resolve_checkout_intent(
        user_id, checkout_session_client, user_profile_store, workshop_store, plan_id,
    )
    reply_sent = _reply_with_retry(reply_client, reply_token, resolution.message)
    return PostbackEventResult(handled=True, reply_sent=reply_sent, checkout_url=resolution.checkout_url)


# ---------------------------------------------------------------------------
# dispatch_webhook_events() + receive_webhook()(フェーズ65、フェーズ68で follow を追加、
# フェーズ69でmessageの委譲先をprocess_message_event()へ差し替え、フェーズ70で unfollow
# を追加、フェーズ71で postback を追加)
#
# README.md「次にやること」に残っていたreceive_webhook()(HTTPエントリポイント)・
# dispatch_webhook_events()に着手する。aircon-pashaのwebhook-http-entry-point-design.md
# (フェーズ115)・dispatch_webhook_events()(フェーズ111〜114)と同じ構成を踏襲する。
# フェーズ68でprocess_follow_event()を実装したため、"follow"種別もmessageと同様に
# 振り分け対象へ追加した。フェーズ69で"message"種別の委譲先をprocess_memo_event()から
# process_message_event()(連携コード判定を挟む)へ差し替えた。フェーズ70でunfollowも
# process_unfollow_event()(handled=Trueを返すのみの受け皿)へ振り分けるようにした。
# unfollowはfollow/messageと異なり依存関係の有無を問わず常に処理する(返信を伴わず、
# 未接続でも安全側にフォールバックする必要が無いため)。フェーズ71でpostbackも
# process_postback_event()へ振り分けるようにした(message/followと同様、依存する
# reply_client・user_profile_store・workshop_store・checkout_session_clientのいずれかが
# 未接続の場合はignored_typesに記録して素通りする安全側フォールバック)。
# ---------------------------------------------------------------------------
# webhookEventIdべき等性チェック(フェーズ286、
# line-webhook-event-id-idempotency-design.md)
#
# stripe_webhook.pyのStripeEventIdStoreProtocol(フェーズ77)と同じ発想を、LINE
# Messaging API Webhookの各イベントオブジェクトが持つ`webhookEventId`(LINE公式ドキュメント
# が重複検知用に明記しているフィールド、再送時も同一値を維持する)へ翻案する。Stripe版との
# 違いは、本ストアがevent種別(message/follow/unfollow/postback)を問わず全イベントを
# 対象にする点(個別ハンドラごとのべき等性のばらつきを後から調べるより、エントリポイント層
# で一括して弾く方が安全かつシンプルという、Stripe版2節と同じ理由による)。
# ---------------------------------------------------------------------------

class LineWebhookEventIdStoreProtocol(Protocol):
    """`webhookEventId`単位の処理済み記録を保持するストアのインターフェース
    (line-webhook-event-id-idempotency-design.md 2節)。`now`はテスト用の時刻注入
    (フェーズ287、4節「TTL設計」)で、省略時は実装側が現在時刻を用いる。"""

    def has_processed(
        self, webhook_event_id: str, *, now: Optional[datetime] = None
    ) -> bool:
        ...

    def mark_processed(
        self, webhook_event_id: str, *, now: Optional[datetime] = None
    ) -> None:
        ...


#: `webhookEventId`処理済み記録のデフォルト保持期間(フェーズ287、
#: line-webhook-event-id-idempotency-design.md 4節「TTL設計」を解消)。LINE公式は
#: 再送の最大回数・期間を明記していないため、Stripe推奨のtolerance_seconds(300秒)の
#: ような公式根拠値は存在しない。Firestoreの無期限保持によるコレクション肥大化と、
#: 保持期間を短くしすぎて再送による重複実行を見逃すリスクの両方を踏まえ、本venture・
#: aircon-pasha・course-set-pashaいずれも低頻度決済ではなく日常的な利用を想定する
#: チャットボットである点を考慮し、他venture群のdata-retention-policy.md(個人情報の
#: 保有期間、1年)とは別軸の「配信の揺らぎを吸収するための技術的な保持期間」として、
#: 安全側に寄せた7日間(604800秒)を採用する。
DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS = 7 * 24 * 60 * 60


class InMemoryLineWebhookEventIdStore:
    """検証用のインメモリ実装。プロセス起動ごとに初期化されるため、実Cloud Functions環境
    では呼び出しをまたいで保持されない(StripeEventIdStoreと同じ既知の限界。実装時は
    Firestoreアダプタへの差し替えが必要、README.md次回候補参照)。

    フェーズ287: 実装時(Firestoreアダプタ)は各ドキュメントに`expires_at`フィールドを
    持たせ、Firestoreのネイティブ「TTLポリシー」機能で自動失効させる設計とする
    (event-komiguai-pashaのone_time_draft `expires_at`運用、ttl-expiry-result-delivery-
    refund-design.mdと同じパターン)。本インメモリ実装では`processed_at`を保持し、
    `has_processed()`呼び出し時点で`ttl_seconds`を超えていれば「処理済み記録は既に
    Firestore側で失効済み(ドキュメントが存在しない)」のと同じ状態として扱い、`False`を
    返す(=再送が来れば通常通り処理される)。Firestoreの実際のTTL削除は即時ではなく
    数時間程度のタイムラグが生じうるが、再送が来た時点で記録さえ残っていれば重複は防げる
    ため、このタイムラグが安全性に影響することはない(event-komiguai-pasha
    ttl-expiry-result-delivery-refund-design.md 1節と同じ考え方)。"""

    def __init__(
        self, *, ttl_seconds: int = DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS
    ) -> None:
        self._ttl_seconds = ttl_seconds
        self._processed_at: Dict[str, datetime] = {}

    def has_processed(
        self, webhook_event_id: str, *, now: Optional[datetime] = None
    ) -> bool:
        processed_at = self._processed_at.get(webhook_event_id)
        if processed_at is None:
            return False
        resolved_now = now if now is not None else datetime.now(timezone.utc)
        if resolved_now - processed_at > timedelta(seconds=self._ttl_seconds):
            # 失効済み: Firestore側でTTL削除された後の状態(ドキュメント不在)を模する。
            del self._processed_at[webhook_event_id]
            return False
        return True

    def mark_processed(
        self, webhook_event_id: str, *, now: Optional[datetime] = None
    ) -> None:
        self._processed_at[webhook_event_id] = (
            now if now is not None else datetime.now(timezone.utc)
        )


class TaskAlreadyExistsError(Exception):
    """同名タスクが既にキューに存在する場合に送出される(Cloud Tasks側の重複排除を模す)。
    course-set-pasha/line-reservation-aiの同名クラスと同じ構造。"""


class TaskQueueClient(Protocol):
    def create_task(self, task_name: str, payload: dict) -> None:
        """task_nameが既存であればTaskAlreadyExistsErrorを送出する想定。"""
        ...


class InMemoryTaskQueueClient:
    """検証用のインメモリCloud Tasksクライアント(course-set-pasha/line-reservation-aiの
    同名クラスと同じ構造、決定的タスク名による重複排除のみを模す)。"""

    def __init__(self) -> None:
        self.created: Dict[str, dict] = {}

    def create_task(self, task_name: str, payload: dict) -> None:
        if task_name in self.created:
            raise TaskAlreadyExistsError(task_name)
        self.created[task_name] = payload


def make_kura_message_task_name(webhook_event_id: str) -> str:
    """webhookEventIdからCloud Tasksの決定的タスク名を導出する
    (webhook-async-two-function-design.md「既存コードへの影響」節、course-set-pashaの
    `make_memo_task_name()`と同じ検証方針をタスク名プレフィックス`kura-pasha-event-`で
    踏襲する)。"""
    if not webhook_event_id:
        raise ValueError("webhook_event_id must be a non-empty string")
    task_name = f"kura-pasha-event-{webhook_event_id}"
    if len(task_name) > 500:
        raise ValueError("task_name exceeds Cloud Tasks 500-character limit")
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")
    if not set(task_name) <= allowed:
        raise ValueError(f"task_name contains characters unsupported by Cloud Tasks: {task_name!r}")
    return task_name


def is_sync_kura_message_event(
    event: dict,
    *,
    user_profile_store: Optional["UserProfileStoreProtocol"],
    workshop_store: Optional["WorkshopStoreProtocol"],
    linking_store: Optional["LinkingCodeStoreProtocol"],
) -> bool:
    """messageイベント1件が、webhook-async-two-function-design.md「採用方式」節の
    1.(非テキスト)・2a.(owner FAQコマンド一致)・3.(連携コード/招待コード解決)の
    いずれかに該当し、dispatch_webhook_events()内で同期処理すべきかを判定する
    (`process_message_event()`の冒頭の分岐と同じ考え方を、副作用(reply送信)なしの
    純粋な判定として切り出したもの。design「残課題・次回候補(2)」の実装)。

    Falseを返す場合は2b./2c./4.のいずれかに該当し、`task_queue_client`経由でenqueueして
    Function Bに委ねるべきイベントであることを意味する。
    """
    linking_enabled = (
        user_profile_store is not None
        and workshop_store is not None
        and linking_store is not None
    )
    message = event.get("message", {})
    if not linking_enabled or message.get("type") != "text":
        # 非テキスト(1.)はlinking_enabledの値に関わらず常に同期(無反応、LLM呼び出しなし)。
        # テキストだがlinking_enabledが偽(4.)はdesign上enqueue対象のため、
        # ここでは「非テキストかどうか」のみを返り値とする(テキストならFalse=非同期)。
        return message.get("type") != "text"

    user_id = event.get("source", {}).get("userId")
    if not user_id:
        return True  # 3.のuser_id欠落フォールバック(LINKING_REQUIRED_MESSAGE)、同期。

    workshop_id = user_profile_store.get_workshop_id(user_id)
    if workshop_id is None:
        return True  # 3.(連携コード/招待コード解決)、同期。

    if user_id != workshop_store.get_contractor_user_id(workshop_id):
        return False  # 契約者以外の自由入力は2b./2c.相当、非同期。

    text = message.get("text")
    return is_owner_faq_menu_trigger(text) or match_owner_faq_item_code(text) is not None


@dataclass
class DispatchResult:
    """dispatch_webhook_events()の結果。"""

    message_results: List[MemoProcessResult] = field(default_factory=list)
    follow_results: List[FollowProcessResult] = field(default_factory=list)
    unfollow_results: List[UnfollowProcessResult] = field(default_factory=list)
    postback_results: List[PostbackEventResult] = field(default_factory=list)
    ignored_types: List[str] = field(default_factory=list)
    duplicate_webhook_event_ids: List[str] = field(default_factory=list)
    enqueued_webhook_event_ids: List[str] = field(default_factory=list)
    enqueue_fallback_webhook_event_ids: List[str] = field(default_factory=list)


def dispatch_webhook_events(
    events: List[dict],
    *,
    llm_call: Optional[LlmCallClient] = None,
    reply_client: Optional[ReplyClient] = None,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    user_profile_store: Optional[UserProfileStoreProtocol] = None,
    workshop_store: Optional[WorkshopStoreProtocol] = None,
    usage_counter_store: Optional[UsageCounterStoreProtocol] = None,
    linking_store: Optional[LinkingCodeStoreProtocol] = None,
    invite_store: Optional[LinkingCodeStoreProtocol] = None,
    checkout_session_client: Optional[CheckoutSessionClient] = None,
    chatbot_intent_classifier: Optional[ChatbotIntentClassificationClient] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    rng: Optional[RandomChoiceSource] = None,
    now: Optional[datetime] = None,
    webhook_event_id_store: Optional[LineWebhookEventIdStoreProtocol] = None,
    task_queue_client: Optional[TaskQueueClient] = None,
) -> DispatchResult:
    """署名検証済みのWebhookリクエストの`events`配列を`event["type"]`ごとに振り分ける。

    `task_queue_client`はwebhook-async-two-function-design.md「採用方式」節準拠
    (「残課題・次回候補(2)」の実装)。指定時、各messageイベントを
    `is_sync_kura_message_event()`で2a./3./非テキスト(同期)と2b./2c./4.(非同期)に
    振り分け、同期側のみ従来通り`process_message_event()`で即時処理し、非同期側は
    `task_queue_client.create_task()`でCloud Tasksへenqueueするのみに留め
    `process_message_event()`を呼び出さない(enqueueしたwebhookEventIdは
    `result.enqueued_webhook_event_ids`に記録する)。`webhookEventId`が欠落・非文字列で
    タスク名を導出できないイベントは、二重配信保護なしで無応答のまま放置するより安全側
    として従来通り同期処理する(course-set-pashaフェーズ372と同じ異常系の扱い)。
    `task_queue_client.create_task()`が`TaskAlreadyExistsError`以外の例外(クォータ超過・
    ネットワーク障害等の一時的エラー)を送出した場合も同期処理へフォールバックし、
    `result.enqueue_fallback_webhook_event_ids`に記録する(course-set-pashaフェーズ373の
    enqueue-failure-partial-processing-safety-design.mdと同じ考え方)。
    未指定(`None`)時は全messageイベントを従来通り同期処理し、挙動を一切変えない。

    べき等性記録のタイミング(design「べき等性の再配置」節): 同期処理した
    messageイベント(2a./3./非テキスト、またはenqueueへのフォールバック)は従来通り
    ハンドラ呼び出し直後に`mark_processed()`を呼ぶ。enqueueに成功したイベントは
    Function A内では`mark_processed()`を呼ばない(Cloud Tasks自体のタスク名重複排除が
    一次防御、`mark_processed()`はFunction Bが`process_message_event_async()`の呼び出しに
    成功した後に呼ぶ設計のため、実際の呼び出しはFunction Bの実デプロイ時に行う)。

    `webhook_event_id_store`(フェーズ286、省略時はNoneで従来通りべき等性チェックなし、
    既存呼び出し経路への後方互換措置): 各eventの`webhookEventId`が既に処理済みなら、
    種別を問わずハンドラを一切呼び出さず`duplicate_webhook_event_ids`に記録して次のevent
    へ進む。LINE Platformはbotサーバーからの応答が2秒以内に返らないと`request_timeout`
    扱いとなり、Webhook再送(チャネル側で有効化されている場合)により同一`webhookEventId`
    のeventが再度届きうる(LINE公式ドキュメント、line-webhook-event-id-idempotency-
    design.md 1節参照)。本venture・aircon-pasha・course-set-pashaはいずれもLLM呼び出しを
    含む同期処理を1 Cloud Function内で行う設計のため、この2秒を日常的に超過している
    可能性が高い。`webhookEventId`が欠落している、または文字列でない場合はStripe版の
    `event.id`欠落時と同じ理由でチェックをスキップし従来通り処理する(安全側に倒す)。
    記録(`mark_processed`)はハンドラ呼び出し「後」に行う(Stripe版2節と同じ理由:
    ハンドラ内で例外が飛んだ場合に未処理のまま処理済み扱いになる事故を避けるため)。

    - "message": 1件ずつprocess_message_event()(フェーズ69)へ渡す。`llm_call`・
      `reply_client`のいずれかが未接続(None)の場合は該当イベントを一切処理せず素通りする。
      `user_profile_store`・`workshop_store`・`linking_store`の3つはprocess_message_event()
      自体が省略可能な設計(3つ全てが揃わない限り連携判定自体を行わない後方互換設計)のため、
      未接続でもmessageイベントの処理自体は行う(その場合連携コード判定・usage_counter連携
      なしで、フェーズ68以前と同じくprocess_memo_event()への直接委譲として動作する)。
      `invite_store`(フェーズ98で追加、design 11.3節の招待コード解決ルーティング)も同様に
      省略可能で、未接続の場合は招待コード(既存workshopへの追加)の解決は一切試みず連携
      コード(workshop新規作成)の判定のみ行う後方互換動作となる。
      `checkout_session_client`(フェーズ72で追加)も同様に省略可能で、未接続の場合は
      status=checkout_intentであっても実Checkout Sessionを発行せずcheckout_notice.bodyの
      一次応答文言のみを返す後方互換動作となる(postbackとは異なりmessageイベント自体は
      その他のstatus分岐処理のためignored_types送りにはしない)。
      `chatbot_intent_classifier`・`escalation_push_client`(chatbot-intent-classification-
      wiring-design.md、新設)も同様に省略可能で、`chatbot_intent_classifier`未接続時は
      process_message_event()側の意図分類ステップ自体を丸ごとスキップし、本フェーズ以前と
      全く同じ挙動(連携済みuser_idからのFAQコマンド以外は常にprocess_memo_event()の通常
      生成フローへ委譲)を維持する。
    - "follow"(フェーズ68で追加): 1件ずつprocess_follow_event()へ渡す。`reply_client`・
      `linking_store`のいずれかが未接続(None)の場合はmessageと同様、該当イベントを
      一切処理せず`ignored_types`に記録する(安全側フォールバック)。`user_profile_store`
      (フェーズ80でis_following復帰用に追加)・`workshop_store`(フェーズ81で
      blocked_but_billing_owner_notified_atクリア用に追加)はいずれも省略可能で、未接続でも
      連携コード発行・返信自体は行う(is_following復帰・オーナー通知済みフラグのクリアの
      みスキップされる後方互換動作)。
    - "unfollow"(フェーズ70で追加): 1件ずつprocess_unfollow_event()へ渡す。返信を伴わず
      必須の外部ストアも無いため、message/followと異なり依存関係の有無を問わず常に処理する
      (`user_profile_store`〈フェーズ80で追加〉は省略可能で、未接続の場合はis_following
      更新のみスキップされる)。
    - "postback"(フェーズ71で追加): 1件ずつprocess_postback_event()へ渡す。`reply_client`・
      `user_profile_store`・`workshop_store`・`checkout_session_client`のいずれかが未接続
      (None)の場合はmessage/followと同様、該当イベントを一切処理せず`ignored_types`に記録する
      (安全側フォールバック)。
    - それ以外の種別(join等)は常に無視し、`ignored_types`に種別名のみ記録する。
    """
    result = DispatchResult()
    message_ok = llm_call is not None and reply_client is not None
    follow_ok = reply_client is not None and linking_store is not None
    postback_ok = (
        reply_client is not None
        and user_profile_store is not None
        and workshop_store is not None
        and checkout_session_client is not None
    )

    for event in events:
        event_type = event.get("type")
        webhook_event_id = event.get("webhookEventId")
        if (
            webhook_event_id_store is not None
            and isinstance(webhook_event_id, str)
            and webhook_event_id_store.has_processed(webhook_event_id)
        ):
            result.duplicate_webhook_event_ids.append(webhook_event_id)
            continue
        if event_type == "message":
            if not message_ok:
                result.ignored_types.append(event_type)
                continue

            def _process_message_sync(current_event: dict = event) -> None:
                result.message_results.append(
                    process_message_event(
                        current_event,
                        llm_call,
                        reply_client,
                        portal_link_provider=portal_link_provider,
                        user_profile_store=user_profile_store,
                        workshop_store=workshop_store,
                        usage_counter_store=usage_counter_store,
                        linking_store=linking_store,
                        invite_store=invite_store,
                        checkout_session_client=checkout_session_client,
                        chatbot_intent_classifier=chatbot_intent_classifier,
                        escalation_push_client=escalation_push_client,
                        rng=rng,
                        now=now,
                    )
                )
                current_webhook_event_id = current_event.get("webhookEventId")
                if webhook_event_id_store is not None and isinstance(current_webhook_event_id, str):
                    webhook_event_id_store.mark_processed(current_webhook_event_id)

            if task_queue_client is None or is_sync_kura_message_event(
                event,
                user_profile_store=user_profile_store,
                workshop_store=workshop_store,
                linking_store=linking_store,
            ):
                _process_message_sync()
            elif not isinstance(webhook_event_id, str) or not webhook_event_id:
                # タスク名を導出できないイベントは、二重配信保護なしで無応答のまま放置する
                # より安全側として従来通り同期処理する(course-set-pashaフェーズ372と同じ
                # 異常系の扱い)。
                _process_message_sync()
            else:
                try:
                    task_queue_client.create_task(
                        make_kura_message_task_name(webhook_event_id), payload=event
                    )
                    result.enqueued_webhook_event_ids.append(webhook_event_id)
                except TaskAlreadyExistsError:
                    pass
                except Exception:
                    # enqueue-failure-partial-processing-safety-design.mdと同じ考え方
                    # (course-set-pashaフェーズ373)。Cloud Tasks側の一時的なエラーを
                    # 伝播させず、安全側として同期処理にフォールバックする。
                    result.enqueue_fallback_webhook_event_ids.append(webhook_event_id)
                    # cloud-monitoring-alert-policy-design.md 5節(フェーズ続き306、
                    # course-set-pashaフェーズ376・aircon-pashaフェーズ385を横展開)準拠。
                    # 顧客応答自体は後続の同期フォールバックで吸収されるためseverityは
                    # WARNING。
                    _logger.warning(
                        "enqueue to task queue failed, falling back to sync processing",
                        extra={
                            "event": "enqueue_fallback_occurred",
                            "webhook_event_id": webhook_event_id,
                        },
                    )
                    _process_message_sync()
        elif event_type == "follow":
            if not follow_ok:
                result.ignored_types.append(event_type)
                continue
            result.follow_results.append(
                process_follow_event(
                    event,
                    linking_store,
                    reply_client,
                    rng=rng,
                    now=now,
                    profile_store=user_profile_store,
                    workshop_store=workshop_store,
                )
            )
            if webhook_event_id_store is not None and isinstance(webhook_event_id, str):
                webhook_event_id_store.mark_processed(webhook_event_id)
        elif event_type == "unfollow":
            result.unfollow_results.append(
                process_unfollow_event(event, profile_store=user_profile_store)
            )
            if webhook_event_id_store is not None and isinstance(webhook_event_id, str):
                webhook_event_id_store.mark_processed(webhook_event_id)
        elif event_type == "postback":
            if not postback_ok:
                result.ignored_types.append(event_type)
                continue
            result.postback_results.append(
                process_postback_event(
                    event, checkout_session_client, reply_client, user_profile_store, workshop_store,
                )
            )
            if webhook_event_id_store is not None and isinstance(webhook_event_id, str):
                webhook_event_id_store.mark_processed(webhook_event_id)
        else:
            result.ignored_types.append(event_type or "unknown")

    return result


def deliver_enqueued_kura_message_task(
    payload: dict,
    llm_call: LlmCallClient,
    push_client: LinePushClient,
    *,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    user_profile_store: Optional[UserProfileStoreProtocol] = None,
    workshop_store: Optional[WorkshopStoreProtocol] = None,
    usage_counter_store: Optional[UsageCounterStoreProtocol] = None,
    linking_store: Optional[LinkingCodeStoreProtocol] = None,
    invite_store: Optional[LinkingCodeStoreProtocol] = None,
    checkout_session_client: Optional["CheckoutSessionClient"] = None,
    chatbot_intent_classifier: Optional[ChatbotIntentClassificationClient] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    rng: Optional[RandomChoiceSource] = None,
    now: Optional[datetime] = None,
    webhook_event_id_store: Optional[LineWebhookEventIdStoreProtocol] = None,
) -> MemoProcessResult:
    """Cloud TasksがFunction B(`process_message_event_async()`)をHTTPターゲットとして
    起動する経路の机上検証用シム(webhook-async-two-function-design.md「残課題・次回候補(4)」
    が「Cloud Tasks自体はスタブ(InMemoryキュー相当)で机上検証可能」と見込んでいた部分の実装)。

    実デプロイ時はCloud Tasksが`InMemoryTaskQueueClient.create_task()`で記録された
    `payload`(Function Aがenqueueした生のLINE event dict)をそのままHTTP POSTボディとして
    Function Bへ配信する形に置き換わる。本関数はそのHTTP層を介さず、`created[task_name]`の
    `payload`を直接`process_message_event_async()`へ渡すことで同じ処理経路を検証する。

    べき等性記録のタイミング(design「べき等性の再配置」節)はFunction Bの呼び出しが成功した
    後に`mark_processed()`を呼ぶ設計のため、`process_message_event_async()`が例外を送出した
    場合は`mark_processed()`を呼ばずに例外を再送出する。これによりCloud Tasks側の自動リトライが
    同じ`task_name`(webhookEventIdから導出済み、重複排除済み)で再配信した際も、
    `webhook_event_id_store`は未処理のまま残り、再試行が正しく失敗イベントを再処理できる。
    """
    result = process_message_event_async(
        payload,
        llm_call,
        push_client,
        portal_link_provider=portal_link_provider,
        user_profile_store=user_profile_store,
        workshop_store=workshop_store,
        usage_counter_store=usage_counter_store,
        linking_store=linking_store,
        invite_store=invite_store,
        checkout_session_client=checkout_session_client,
        chatbot_intent_classifier=chatbot_intent_classifier,
        escalation_push_client=escalation_push_client,
        rng=rng,
        now=now,
    )
    webhook_event_id = payload.get("webhookEventId")
    if webhook_event_id_store is not None and isinstance(webhook_event_id, str):
        webhook_event_id_store.mark_processed(webhook_event_id)
    return result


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
    llm_call: Optional[LlmCallClient] = None,
    reply_client: Optional[ReplyClient] = None,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    user_profile_store: Optional[UserProfileStoreProtocol] = None,
    workshop_store: Optional[WorkshopStoreProtocol] = None,
    usage_counter_store: Optional[UsageCounterStoreProtocol] = None,
    linking_store: Optional[LinkingCodeStoreProtocol] = None,
    invite_store: Optional[LinkingCodeStoreProtocol] = None,
    checkout_session_client: Optional[CheckoutSessionClient] = None,
    chatbot_intent_classifier: Optional[ChatbotIntentClassificationClient] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    rng: Optional[RandomChoiceSource] = None,
    now: Optional[datetime] = None,
    webhook_event_id_store: Optional[LineWebhookEventIdStoreProtocol] = None,
    task_queue_client: Optional[TaskQueueClient] = None,
    enqueue_fallback_owner_push_client: Optional[LinePushClient] = None,
) -> WebhookReceiverResult:
    """署名検証済みのHTTPリクエストボディ(bytes)をdispatch_webhook_events()まで橋渡しする
    薄いエントリポイント(aircon-pashaのwebhook-http-entry-point-design.md 2節と同じ設計)。

    1. 署名不正時はJSONパース・dispatchのいずれも行わず401を返す。
    2. JSONとしてパースできないbodyは400(error="invalid_json")。
    3. "events"キーがlistでないbodyは400(error="missing_events")。
    4. 上記を通過したらeventsをdispatch_webhook_events()にそのまま委譲する。

    フェーズ192: `invite_store`(フェーズ98でdispatch_webhook_events()・
    process_message_event()には追加済みだった既存workshopへの追加用招待コード解決の
    依存)が本関数の引数一覧に無く、dispatch_webhook_events()へも渡されていなかった
    (常にNoneのまま=招待コード解決が無効化された状態でしか実HTTPエントリポイントへ
    到達できない)記載漏れ相当のバグを発見し、本フェーズで追加した。

    フェーズ286: `webhook_event_id_store`(省略時None、後方互換)を追加し
    dispatch_webhook_events()へそのまま橋渡しする(line-webhook-event-id-idempotency-
    design.md参照)。

    フェーズ続き305: `task_queue_client`はフェーズ続き302でdispatch_webhook_events()に
    追加済みだったが、本関数からは橋渡しされていなかった(aircon-pashaフェーズ384で発見された
    ものと同種のギャップ)。本フェーズで橋渡しを追加し、Cloud Tasksへのenqueueが実HTTP
    エントリポイント経由でも有効になるよう修正した。併せて`enqueue_fallback_owner_push_client`
    (省略時None、後方互換)を新設し、dispatch結果の`enqueue_fallback_webhook_event_ids`が
    非空の場合にenqueue-fallback-owner-notification-design.md(鞍パシャッと版)に従い
    オーナーへdigest通知を1回送る。
    """
    if not verify_line_signature(body, signature_header, channel_secret):
        return WebhookReceiverResult(status_code=401, error="invalid_signature")

    try:
        payload = json.loads(body)
    except (json.JSONDecodeError, UnicodeDecodeError):
        return WebhookReceiverResult(status_code=400, error="invalid_json")

    if not isinstance(payload, dict) or not isinstance(payload.get("events"), list):
        return WebhookReceiverResult(status_code=400, error="missing_events")

    dispatch_result = dispatch_webhook_events(
        payload["events"],
        llm_call=llm_call,
        reply_client=reply_client,
        portal_link_provider=portal_link_provider,
        user_profile_store=user_profile_store,
        workshop_store=workshop_store,
        usage_counter_store=usage_counter_store,
        linking_store=linking_store,
        invite_store=invite_store,
        checkout_session_client=checkout_session_client,
        chatbot_intent_classifier=chatbot_intent_classifier,
        escalation_push_client=escalation_push_client,
        rng=rng,
        now=now,
        webhook_event_id_store=webhook_event_id_store,
        task_queue_client=task_queue_client,
    )
    if (
        dispatch_result.enqueue_fallback_webhook_event_ids
        and enqueue_fallback_owner_push_client is not None
    ):
        from enqueue_fallback_owner_notification import (
            send_enqueue_fallback_owner_notification,
        )

        send_enqueue_fallback_owner_notification(
            dispatch_result.enqueue_fallback_webhook_event_ids,
            enqueue_fallback_owner_push_client,
        )
    return WebhookReceiverResult(status_code=200, dispatch_result=dispatch_result)


def get_runtime_dependencies() -> dict:
    """receive_webhook()に渡す実クライアント一式を組み立てるファクトリ。

    実LINE Messaging API・実LLM API・実Firestore接続は、いずれも実GCPプロジェクト作成・
    実LINE公式アカウント開設(オーナー承認待ち、pending-approval.md参照)後でなければ実
    クライアントを構築できないため、現時点では空の辞書(=全依存関係が未接続のNone扱い)を
    返す(aircon-pasha/course-set-pashaのget_runtime_dependencies()と同じ設計)。
    dispatch_webhook_events()側はllm_call/reply_clientがNoneのときイベント処理をスキップ
    する既存の安全側フォールバックを持つため、未接続のままmain()を呼び出しても例外には
    ならない。承認・実クレデンシャル取得後は、この関数の中身を実クライアントを返すように
    差し替えるだけでmain()・receive_webhook()双方を変更せずに接続できる。
    """
    return {}


def main(request):
    """Cloud FunctionsのHTTPエントリポイント(`functions_framework`想定)。

    aircon-pasha/course-set-pashaのmain()と同じ設計。`functions_framework`が渡す
    `request`はFlaskの`Request`と同じインターフェース(`get_data()`・
    `headers.get(...)`)を持つため、本関数はそのインターフェースにのみ依存し
    `functions_framework`自体をインポートしない。`channel_secret`は環境変数
    `LINE_CHANNEL_SECRET`から取得する(実際の値の取得・保管方法自体は実デプロイ時の
    設計課題として別途残る)。
    """
    body = request.get_data()
    signature_header = request.headers.get("X-Line-Signature")
    channel_secret = os.environ.get("LINE_CHANNEL_SECRET", "")

    result = receive_webhook(body, signature_header, channel_secret, **get_runtime_dependencies())
    return ("", result.status_code)


def _demo() -> None:
    print(format_trial_end_notification_message(1))
    print("---")
    print(format_trial_end_notification_message(0))
    print("---quick reply---")
    print(TRIAL_END_QUICK_REPLY)


if __name__ == "__main__":
    _demo()
