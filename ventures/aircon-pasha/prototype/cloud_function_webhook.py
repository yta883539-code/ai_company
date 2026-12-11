#!/usr/bin/env python3
"""
mvp-flow-draft.mdで整理した「作業後メモ→LLM呼び出し→3種類の下書き生成→返信」という
単方向バッチ処理のフローを実行可能なコードに落とし込んだもの。

位置づけ:
- 実際のGCPプロジェクト作成・Cloud Functionsのデプロイ、実LLM API・LINE公式アカウント等
  への接続は「アカウント作成」「支払い」に該当し、引き続きオーナー承認待ち
  (pending-approval.md参照)。本モジュールはそれとは別に、「受信したメモをどう解釈し、
  どのタイミングで何を検証し、どう返信文を組み立てるか」という処理ロジック自体を
  実クラウド接続なしで検証可能にしたもの(course-set-pasha・line-reservation-aiの
  prototype/cloud_function_webhook.pyと同じ位置づけ)。
- LLM呼び出し(llm_call)・返信送信(reply_client)はいずれも差し替え可能なProtocolとし、
  承認後は実クライアントに差し替えるだけで動作させられるように設計している。
- course-set-pashaとの主な差異: 本ventureのhistory_rowsは配列だが(同一訪問先で2台以上を
  同時に分解洗浄するケースが一般的、2026-08-21改訂・schema/output.schema.json参照)、
  スプレッドシート転記用の表現はCSV化ではなく項目名付きの箇条書きテキストのままとした
  (course-set-pashaのhistory_export.pyのようなCSV変換モジュールは導入せず、
  format_history_rows_text()で1件ずつ整形して連結する)。テキスト・画像の束ね方
  (text-image-bundling-design.md相当)も、mvp-flow-draft.mdで写真は「任意添付」の
  扱いにとどまり出力スキーマにhasPhoto相当のフィールドが無いため、本モジュールでは
  対応を見送った(必要になった場合の課題としてREADME.mdの「次にやること」に残す)。

設計の参照元: mvp-flow-draft.md, llm-system-prompt-draft.md, schema/output.schema.json
"""

from __future__ import annotations

import logging
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional, Protocol

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "schema"))

from blocked_but_billing_owner_notification import (  # noqa: E402
    clear_blocked_but_billing_owner_notified_at,
)
from deletion_candidate_final_confirmation import (  # noqa: E402
    clear_deletion_confirmation_unreachable_at,
)
from chatbot_intent_router import (  # noqa: E402
    OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT,
    append_faq_followup_hint,
    render_faq_guidance_message,
    route_chatbot_intent,
)
from checkout_session import (  # noqa: E402
    PLAN_TO_STRIPE_PRICE_ID_PLACEHOLDER,
    build_checkout_session_params,
    build_start_checkout_postback_data,
    parse_start_checkout_postback_data,
)
from owner_faq_router import (  # noqa: E402
    is_owner_faq_menu_trigger,
    match_owner_faq_item_code,
    render_owner_faq_answer_message,
    render_owner_faq_menu_message,
)
from post_generation_checks import (  # noqa: E402
    LENGTH_LIMIT_ERROR_PREFIX,
    check_soft_length_threshold_for_monitoring,
    run_all_checks,
)
from trial_end_scheduler import (  # noqa: E402
    LinePushClient,
    LinePushDeliveryError,
    format_minutes_saved_line,
)
from user_id_linking import (  # noqa: E402
    InMemoryUserProfileStore,
    LinkingCodeStoreProtocol,
    UserProfile,
    UserProfileStoreProtocol,
    resolve_linking_code,
)
from validate_test_cases import (  # noqa: E402
    SCHEMA,
    validate_against_schema,
    validate_cross_field_rules,
)

_logger = logging.getLogger(__name__)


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
    def generate(self, memo_text: str, retry_context: Optional[str] = None) -> dict:
        """schema/output.schema.jsonに準拠した構造化出力(dict)を返す想定。

        retry_contextが渡された場合(1回目の検証エラー後の再生成時)、直前の出力の
        何が不正だったか(検証エラーの概要)を実LLM接続後にプロンプトへ添える想定
        (course-set-pasha/line-reservation-aiのjson-output-retry-fallback.mdの
        「同一入力で1回だけ再生成」方針に準拠)。
        呼び出し自体が失敗した場合はLlmApiErrorを送出する契約とする。
        """
        ...


@dataclass(frozen=True)
class QuickReplyButton:
    """テキスト返信に添付するpostbackボタン1個分(trial-end-condition-a-cta-design.md)。

    本ventureのCTA(有料プランへ進む)はLIFF URLのようなプレーンテキストリンクではなく
    postbackアクションでのみ実現できる(checkout-initiation-flow-design.md)ため、
    条件A(生成回数到達、process_memo_event()内での返信便乗)ではLINE Messaging APIの
    quickReply機能(どのメッセージタイプにも添付できる、Flex Message化は不要)で
    ボタンを添える。checkout-session-plan-selection-design.md 3節フェーズ181対応:
    条件A・一時停止(生成一時停止/制限モード)通知のCTAは`_build_plan_selection_
    quick_reply()`で本クラス3個分(スモール/スタンダード/繁忙期対応)のリストとして
    組み立て、trial_end_scheduler.build_trial_end_notification_flex_message()の
    footerボタンとpostback_data(checkout_session.build_start_checkout_postback_data()、
    `"action=start_checkout&plan=<プラン名>"`)を揃える。process_postback_event()側は
    parse_start_checkout_postback_data()で従来通り解釈できるため変更不要。"""

    label: str
    postback_data: str


class ReplyClient(Protocol):
    def reply(
        self,
        reply_token: str,
        message_text: str,
        *,
        quick_reply: Optional[list[QuickReplyButton]] = None,
    ) -> None:
        """呼び出し自体が失敗した場合はReplyApiErrorを送出する契約とする。

        quick_replyが渡された場合、実装側はLINE Messaging APIのテキストメッセージ
        オブジェクトに`quickReply.items`として渡されたボタン数ぶんのpostbackアクションを
        追加する想定(既存呼び出し元との後方互換のためキーワード専用引数・デフォルトNone)。
        checkout-session-plan-selection-design.md 3節フェーズ181対応: 従来はボタン1個分の
        `QuickReplyButton`単体を受け取っていたが、条件A・一時停止/制限モード通知等の
        checkout系CTAをtrial_end_scheduler.build_trial_end_notification_flex_message()と
        同じ3プラン分割にするため、リストで受け取る形に変更した。"""
        ...


class ChatbotIntentClassifierProtocol(Protocol):
    """自由入力テキストをchatbot_intent_router.CHATBOT_INTENT_VALUES(3分類)のいずれかへ
    分類する差し替え可能なProtocol(chatbot-intent-router-webhook-wiring-design.md
    フェーズ260、course-set-pashaのChatbotIntentClassifierProtocolと同じ位置づけ)。
    実装は実LLM呼び出しを伴うため、承認後に実クライアントで差し替える(llm_callと同じ)。"""

    def classify(self, memo_text: str) -> str:
        ...


class InMemoryReplyClient:
    """実LINE API/フォーム通知接続の代わりに送信内容を記録するだけの検証用クライアント。

    `sent`は既存呼び出し元・既存テストとの後方互換のため`(reply_token, message_text)`の
    2要素タプルのまま変更しない。quick_replyは`quick_replies_sent`(indexが`sent`と対応)に
    別途記録する(未指定時はNoneを記録)。"""

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []
        self.quick_replies_sent: list[Optional[list[QuickReplyButton]]] = []

    def reply(
        self,
        reply_token: str,
        message_text: str,
        *,
        quick_reply: Optional[list[QuickReplyButton]] = None,
    ) -> None:
        self.sent.append((reply_token, message_text))
        self.quick_replies_sent.append(quick_reply)


class CheckoutSessionClient(Protocol):
    """Stripe Checkout Session作成API呼び出しを表す差し替え可能なProtocol
    (checkout-initiation-flow-design.md 3節手順5、llm_call/reply_clientと同じ位置づけ)。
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
        self.calls: list[dict] = []

    def create(self, params: dict) -> str:
        self.calls.append(params)
        return self._url


# ---------------------------------------------------------------------------
# follow/unfollowイベント処理
# (follow-unfollow-event-handling-design.mdの実装。course-set-pashaのFollowProcessResult/
#  process_follow_event/UnfollowProcessResult/process_unfollow_eventと構成をそろえたが、
#  本ventureは「フォーム送信 → LINE友だち追加」の順序が確定しているため、followイベント
#  自体では連携コードを発行しない〈design 1節〉。そのためlinking_store・rng・nowの引数は
#  不要で、course-set-pasha版より単純な実装になっている。)
# ---------------------------------------------------------------------------

APPLICATION_FORM_URL_PLACEHOLDER = "{お申込みフォーム URL}"


class ApplicationFormLinkProvider(Protocol):
    """申込フォームの共有URL取得を表す差し替え可能なProtocol(course-set-pashaと同じ位置づけ)。
    取得できない場合はNoneを返す契約とする。"""

    def get_form_url(self) -> Optional[str]:
        ...


class InMemoryApplicationFormLinkProvider:
    """実フォームURL確定前の代わりに固定URL(またはNone)を返す検証用スタブ。"""

    def __init__(self, url: Optional[str] = "https://forms.gle/stub-application-form") -> None:
        self._url = url

    def get_form_url(self) -> Optional[str]:
        return self._url


def format_welcome_message(form_link_provider: Optional[ApplicationFormLinkProvider]) -> str:
    """design 1節のウェルカムメッセージ本文を組み立てる。本ventureはfollow時点でコードを
    発行しないため、course-set-pashaのformat_welcome_message()と異なり連携コードの差し込みは
    行わない(固定テンプレート)。form_link_providerが未接続(None)、またはURL取得自体に
    失敗した場合はプレースホルダのまま返す(design 1節と同じ考え方)。

    末尾のFAQ周知文言はowner-faq-routing-design.md 5節の残課題(「FAQ」という単語自体を
    契約者が思いつかない可能性がある周知課題)への対応。従来はSELF_CHECK_NOTICE_TEXT
    (初回生成成功時)のみに案内があり、友だち追加直後〜初回生成までの間は案内が無かった。
    他3venture(course-set-pasha・kura-pasha・line-reservation-ai)が既にfollowイベントの
    ウェルカムメッセージ(または相当する最速の確実な導線)へ同種の一文を追記済みであり、
    本ventureのウェルカムメッセージも実LINE API接続前から机上実装・テスト可能な固定
    テンプレートであるため、横展開に実LINE接続は不要と判断した(2026-09-18定例更新)。"""
    form_url = APPLICATION_FORM_URL_PLACEHOLDER
    if form_link_provider is not None:
        fetched = form_link_provider.get_form_url()
        if fetched:
            form_url = fetched

    return (
        "エアコンパシャッと 友だち追加ありがとうございます!\n\n"
        "このサービスは、エアコンクリーニング作業後の簡単なメモを送るだけで、依頼者向け完了報告・"
        "お手入れ案内・作業記録の下書きをまとめて生成するツールです。\n\n"
        "お申込みフォームで発行された連携コード(6文字)をお持ちの方は、そのままこのトークに"
        "コードを送信してください。\n\n"
        "まだお申込みがお済みでない方は、下記フォームからお申込みください。\n"
        f"{form_url}\n\n"
        "ご利用方法や料金プラン変更・解約などのご質問は、トークルームで「FAQ」と送信すると"
        "いつでもご案内します。"
    )


@dataclass
class FollowProcessResult:
    """process_follow_event()の結果(design 1節)。コード発行を伴わないため
    course-set-pasha版のlinking_codeフィールドは持たない。"""

    handled: bool
    reply_sent: bool


def process_follow_event(
    event: dict,
    reply_client: ReplyClient,
    *,
    form_link_provider: Optional[ApplicationFormLinkProvider] = None,
    profile_store: Optional[UserProfileStoreProtocol] = None,
) -> FollowProcessResult:
    """LINEの`follow`イベント1件を処理する(署名検証済みの前提、design 1節)。

    `profile_store`が渡され、かつ`user_id`に対応する連携済みprofileが既に存在する場合
    (blocked-but-billing-detection-design.md フェーズ167で追加した再フォローのケース)、
    `is_following`を`True`に戻す。未連携の`user_id`(初回follow、まだ連携コード未送信)は
    そもそもprofileが存在しないため対象外(`UserProfile.is_following`の既定値`True`のまま
    連携時に作成される、design 2節)。

    同じ再フォロー時に、blocked-but-billing-owner-notification-design.md 6節
    「クリア配線」(フェーズ175)のとおり`blocked_but_billing_owner_notified_at`も
    あわせてクリアする(「ブロック中かつ契約継続中」候補として一度オーナーへ通知された
    後にフォローが再開された場合、次に再びブロックされたときに改めて通知できるようにする
    ため)。

    同様に、deletion-candidate-query-consolidation-decision.md「残る課題」(フェーズ320)
    への対応として`deletion_confirmation_unreachable_at`(削除候補の最終確認がブロック中で
    送達できず連絡不能扱いになっていた場合の記録)もクリアする(フェーズ321「クリア配線」)。
    これにより、再フォロー後は次回バッチでLINE push経路に戻って最終確認を送達できる。
    """
    if event.get("type") != "follow":
        return FollowProcessResult(handled=False, reply_sent=False)

    user_id = event.get("source", {}).get("userId")
    if not user_id:
        return FollowProcessResult(handled=True, reply_sent=False)

    if profile_store is not None and profile_store.exists(user_id):
        profile_store.set_is_following(user_id, True)
        clear_blocked_but_billing_owner_notified_at(profile_store, user_id)
        clear_deletion_confirmation_unreachable_at(profile_store, user_id)

    message_text = format_welcome_message(form_link_provider)
    reply_sent = _reply_with_retry(reply_client, event["replyToken"], message_text)
    return FollowProcessResult(handled=True, reply_sent=reply_sent)


@dataclass
class UnfollowProcessResult:
    """process_unfollow_event()の結果(design 2節「決定のまとめ」)。"""

    handled: bool


def process_unfollow_event(
    event: dict,
    *,
    profile_store: Optional[UserProfileStoreProtocol] = None,
) -> UnfollowProcessResult:
    """LINEの`unfollow`イベント1件を処理する(署名検証済みの前提、design 2節)。

    design 2節「決定のまとめ」の通り、本ventureはunfollow時に契約情報(`current_plan_id`・
    `stripe_customer_id`等)を一切変更しない(`pending_links`はuser_idと紐付かないため
    検索不能・24時間の自然失効に委ねる、`user_profile`・`usage_counter`は再フォロー時の
    手間を省くため保持)。LINEへの返信も行わない(ブロックされているため送達不可)。
    course-set-pasha版と異なりlinking_store引数を持たない(削除対象となるデータが
    存在しないため)。

    `profile_store`が渡され、かつ`user_id`に対応する連携済みprofileが存在する場合のみ、
    blocked-but-billing-detection-design.md(フェーズ167)で追加した`is_following`を
    `False`に更新する。これは契約情報の変更ではなく「実際にメッセージが届くか」を
    追跡するためのフラグ更新であり、design 2節の決定(契約情報は不変)とは矛盾しない。
    """
    if event.get("type") != "unfollow":
        return UnfollowProcessResult(handled=False)

    user_id = event.get("source", {}).get("userId")
    if profile_store is not None and user_id and profile_store.exists(user_id):
        profile_store.set_is_following(user_id, False)

    return UnfollowProcessResult(handled=True)


# ---------------------------------------------------------------------------
# 月間生成回数カウント・上限接近通知
# (limit-approaching-notification-design.md 2〜5節の実装。course-set-pashaの
#  UsageCounterProtocol/InMemoryUsageCounter/build_usage_noticeと同じ構成だが、
#  本ventureは3プランとも閾値「残り5回」で固定〈設計2節〉のため、
#  course-set-pashaのPLAN_NOTICE_THRESHOLDSに相当するプラン別マッピングは持たない。)
# ---------------------------------------------------------------------------

class UsageCounterProtocol(Protocol):
    def get_count(self, user_id: str, month: str) -> int:
        ...

    def increment(self, user_id: str, month: str) -> int:
        """インクリメント後のカウント値を返す契約とする。"""
        ...


class InMemoryUsageCounter:
    """実Firestore接続の代わりにdictでカウントを保持する検証用スタブ。"""

    def __init__(self) -> None:
        self._counts: dict[tuple[str, str], int] = {}

    def get_count(self, user_id: str, month: str) -> int:
        return self._counts.get((user_id, month), 0)

    def increment(self, user_id: str, month: str) -> int:
        key = (user_id, month)
        self._counts[key] = self._counts.get(key, 0) + 1
        return self._counts[key]


# pricing-plan.md「料金プラン」表準拠
PLAN_MONTHLY_LIMITS = {"スモール": 40, "スタンダード": 90, "繁忙期対応": 150}
PLAN_OVERAGE_UNIT_PRICE_JPY = {"スモール": 60, "スタンダード": 50, "繁忙期対応": 40}
# limit-approaching-notification-design.md 2節: 3プラン共通で「残り5回」固定
# (日次件数の上振れ〈繁忙期含む〉をカバーできる最大値として採用、プラン別の使い分けは見送り)。
NOTICE_THRESHOLD = 5

# フェーズ162: subscription-cancellation-flow-design.md「当月生成回数上限の適用方法」節が
# 前提とする「Stripe Webhookで受信した最新プランIDに上限判定を紐づける」を実際に配線する際、
# 有料転換済み(upgraded_at設定済み)なのに`current_plan_id`がまだ同期されていない
# (subscription.created/updated受信前の一時的なずれ、またはsubscription_plan_sync.py導入
# 以前に転換した既存ユーザー)場合の安全側デフォルトとして使う最小プラン。上限判定自体を
# 省略する(無制限扱いになる)よりは、最も低い上限で従量課金に切り替わる側に倒す。
DEFAULT_PLAN_FOR_UNSYNCED_UPGRADED_USER = "スモール"


def current_month_jst() -> str:
    """JST基準の暦月をYYYY-MM形式で返す(limit-approaching-notification-design.md 3節、
    月の区切りはJST基準の暦月とする方針に準拠)。"""
    from datetime import datetime, timedelta, timezone

    return datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m")


def build_usage_notice(plan: str, count_after_increment: int) -> Optional[str]:
    """limit-approaching-notification-design.md 4節の通知文言を、該当条件のときのみ返す
    (残り5回に達した生成完了時、または上限を超えた生成完了時)。それ以外はNoneを返す。
    """
    limit = PLAN_MONTHLY_LIMITS[plan]
    unit_price = PLAN_OVERAGE_UNIT_PRICE_JPY[plan]

    if count_after_increment > limit:
        return f"※今月の無料生成回数の上限を超えたため、本回は追加料金{unit_price}円が発生します"
    if limit - count_after_increment == NOTICE_THRESHOLD:
        return (
            f"※今月の生成回数は残り{NOTICE_THRESHOLD}回です"
            f"(上限到達後は1回あたり{unit_price}円の追加料金がかかります)"
        )
    return None


def _resolve_plan_for_limit_check(
    profile: Optional[UserProfile], plan: Optional[str]
) -> Optional[str]:
    """月間生成回数の上限判定・上限接近通知(build_usage_notice)に使うプランIDを決定する
    (subscription_plan_sync.pyがStripe `customer.subscription.*`受信のたびに書き込む
    `user_profile.current_plan_id`〈フェーズ161〉を実際にここへ配線する、
    subscription-cancellation-flow-design.md「当月生成回数上限の適用方法」節の
    後段部分)。

    - `profile.current_plan_id`が設定済みならそれを最優先で使う。値自体は
      `profile_store.get_current_plan_id(user_id)`と同じもの(InMemoryUserProfileStoreの
      実装参照)だが、process_memo_event()冒頭で一度取得済みのprofileをそのまま再利用し、
      同一ストアへの重複呼び出しを避ける(フェーズ138でprofile取得を前倒しした際と
      同じ考え方)。
    - `current_plan_id`が未設定(None)でも`profile.upgraded_at`が設定済み(一度は有料転換
      済み)の場合は、Stripe Webhookの受信順序次第で一時的に同期漏れが起きているだけと
      判断し、上限判定自体を省略せずDEFAULT_PLAN_FOR_UNSYNCED_UPGRADED_USER(スモール)を
      安全側デフォルトとして使う。
    - それ以外(トライアル中で一度も有料転換していない、またはprofile自体が無い=
      profile_store未接続・未連携user_id)の場合は、呼び出し元が明示的に渡した`plan`引数
      (未指定ならNone)をそのまま使う。トライアル中はcurrent_plan_idが無くて当然であり
      (pricing-plan.mdの月間プラン上限はトライアル終了後にのみ適用対象で、トライアル中の
      回数制限はTRIAL_GENERATION_LIMIT側が別途担う)、ここでプランを補ってしまうと
      本来無制限のはずのトライアル生成に誤って月間上限を適用することになるため補わない。
    """
    if profile is not None:
        if profile.current_plan_id is not None:
            return profile.current_plan_id
        if profile.upgraded_at is not None:
            return DEFAULT_PLAN_FOR_UNSYNCED_UPGRADED_USER
    return plan


# ---------------------------------------------------------------------------
# 解約・プラン変更案内(subscription_procedure_notice)の返信組み立て
# (schema/output.schema.jsonのstatus=cancellation_intent/downgrade_intent/
#  cancellation_unclear対応。course-set-pasha/prototype/cloud_function_webhook.pyの
#  PortalLinkProvider/render_subscription_procedure_noticeと同じ構成。)
# ---------------------------------------------------------------------------

# schema/validate_test_cases.py CI1・CI2のbody文言に埋め込まれている、Stripeカスタマー
# ポータルの実URLへ置き換えるべき箇所を示す目印(LLM出力にはこの文字列がそのまま含まれる)。
PORTAL_LINK_PLACEHOLDER = "{Stripeカスタマーポータル URL}"

# ポータルURLを取得できなかった場合(provider未接続・API呼び出し失敗)の安全側フォールバック。
# 壊れたプレースホルダ文字列をそのまま顧客(業者本人)に見せることは避け、問い合わせ導線へ
# 差し替える。
PORTAL_LINK_UNAVAILABLE_FALLBACK = (
    "現在、お手続きページの発行に失敗しました。お手数ですが、しばらく経ってから再度"
    "このメッセージを送信いただくか、サポート窓口まで直接ご連絡ください。"
)


class PortalLinkProvider(Protocol):
    """Stripe Billing Portalのセッション作成(顧客ごとに都度発行される一時URL)を表す
    差し替え可能なProtocol。実装時はuser_id(LINEの業者識別子)からStripe顧客IDを引き、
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


def render_subscription_procedure_notice(
    notice: dict,
    portal_link_provider: Optional[PortalLinkProvider],
    user_id: Optional[str],
) -> str:
    """status=cancellation_intent/downgrade_intent/cancellation_unclearの
    subscription_procedure_notice.bodyを実際の返信文へ組み立てる。

    - includes_portal_link=Falseの場合(cancellation_unclear)はbodyをそのまま返す
      (厳守事項6a(iv)準拠、ポータルリンク・手続き完了前提の文言を含めない)。
    - includes_portal_link=Trueの場合はPORTAL_LINK_PLACEHOLDERを実URLへ置換する。
      providerが未接続(None)、またはuser_id不明、またはURL取得自体に失敗した場合は、
      プレースホルダをそのまま業者に見せる(壊れたテンプレート文字列の露出)を避けるため、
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


# ---------------------------------------------------------------------------
# 返信本文の組み立て(status別)
# ---------------------------------------------------------------------------

VALIDATION_FAILURE_FALLBACK_MESSAGE = (
    "内容の確認中に問題が発生しました。お手数ですが、もう一度メモを送り直してください。"
)

API_FAILURE_FALLBACK_MESSAGE = (
    "只今混み合っております。少し時間をおいて同じ内容をもう一度送ってください。"
)

# character-limit-fallback-design.md準拠。依頼者へ転送される文面がLINE文字数上限を
# 超えた場合専用のフォールバック通知(業者向け、固定文言・LLM生成物ではない)。
# 汎用のVALIDATION_FAILURE_FALLBACK_MESSAGEとは文面を区別する(原因を業者が把握し、
# 入力メモを短くして再送するという具体的な次のアクションを示すため)。
LENGTH_LIMIT_FALLBACK_MESSAGE = (
    "生成結果が長くなりすぎたため、報告文を作成できませんでした。"
    "恐れ入りますが、入力メモを少し短くして再度お送りください。"
)

# first-generation-self-check-design.md 4節準拠。そのユーザー(業者)にとって生涯最初の
# 生成成功時のみ、レスポンス末尾に付記する(completion_report・care_guideのbody自体には
# 一切混入させない。依頼者へそのまま転送されうる本文と区別するため文面内に転送不要の旨を
# 明記する、design 2節の安全設計)。
# owner-faq-routing-design.md 5節の残課題(「FAQ」コマンドの存在をどう周知するか)に対応し、
# フェーズ226でFAQコマンドの案内文を追記した(first-generation-self-check-design.md
# 「残課題」参照)。この初回生成時セルフチェック案内は全業者が生涯に一度は必ず受け取る
# 唯一確実な導線であるため、既存の固定文言(セルフチェック依頼)を変更せず末尾に1文
# 追記するのみとし、新たな送信トリガー・状態フィールドの追加は行わない。
SELF_CHECK_NOTICE_TEXT = (
    "【ご確認のお願い(業者様向け・依頼者への転送不要)】\n"
    "これが最初の生成です。分解洗浄の範囲や次回推奨時期の記載が実際の作業内容と合っているか、"
    "この機会にご確認ください。冷媒・電気系統についての専門的な当否評価が混ざっていないかも"
    "あわせてご確認いただくと安心です。問題がなければ今後この案内はありません。\n\n"
    "料金プランの変更・解約方法などよくあるご質問は、トークルームで「FAQ」と送信すると"
    "いつでもご確認いただけます。"
)

# trial-end-notification-design.md 2節(A): 生成回数10回到達で無料トライアル終了通知を送る
# (pricing-plan.md「無料トライアル条件(仮)」の「生成10回到達」と一致)。
TRIAL_GENERATION_LIMIT = 10

# trial-end-condition-a-cta-design.md: (B)期間到達側(trial_end_scheduler.py内の
# build_trial_end_notification_flex_message)と本文の骨子は揃えつつ、こちらは
# process_memo_event()の返信本文への便乗(プレーンテキスト)のため、CTAボタンの説明のみ
# 「下のボタン」という共通の言い回しにとどめ、実際のボタンはquick_replyとして別途添付する
# (本文中にURLやpostbackデータそのものを埋め込まない)。
TRIAL_END_CONDITION_A_NOTICE_TEMPLATE = (
    "[エアコンパシャッと] 14日間の無料トライアル、お疲れさまでした!\n\n"
    "これまでの生成実績:\n"
    "・作業完了報告・お手入れ案内の生成: {generation_count}回\n"
    "{minutes_saved_line}\n\n"
    "引き続きご利用いただく場合は、下のボタンから有料プランをお選びください。"
    "このまま何もしなければ自動課金は発生せず、生成のみ一時停止となります。"
)


def format_trial_end_condition_a_notice(generation_count: int, unit_count: int = 0) -> str:
    """条件A(生成回数到達)用のトライアル終了通知文を組み立てる。

    trial-end-notification-design.md 3節の文面と、trial_end_scheduler.build_trial_end_
    notification_flex_message()(条件B・Push Message側)の本文を揃える(「回数到達だから」
    「期間到達だから」で文言を分けない、design 3節の判断を踏襲)。「浮いた作業時間の目安」の
    行は、両者で共通のtrial_end_scheduler.format_minutes_saved_line()を呼んで組み立てる
    (content-generation-time-estimate.md、フェーズ192)。"""
    return TRIAL_END_CONDITION_A_NOTICE_TEMPLATE.format(
        generation_count=generation_count,
        minutes_saved_line=format_minutes_saved_line(generation_count, unit_count),
    )


# ---------------------------------------------------------------------------
# 生成一時停止(trial-end-notification-design.md 4節、course-set-pashaフェーズ114相当)
# ---------------------------------------------------------------------------

# トライアル終了通知(条件A/Bいずれか)送信済みかつ未アップグレードのユーザーへの固定返信文言。
# course-set-pashaのGENERATION_PAUSED_MESSAGEと異なり、本ventureのCTAはLIFF URLではなく
# postbackボタンのため、本文中にURLを埋め込まず「下のボタン」という言い回しにとどめ、
# 実際のボタンはquick_replyとして別途添付する(TRIAL_END_CONDITION_A_NOTICE_TEMPLATEと
# 同じ方針)。
GENERATION_PAUSED_MESSAGE = (
    "現在、無料トライアルの期間または生成回数の上限に達しているため、"
    "作業完了報告・お手入れ案内の生成を一時停止しています。\n"
    "引き続きご利用いただくには、下のボタンから有料プランへお進みください。"
)


def _is_generation_paused(profile: Optional[UserProfile]) -> bool:
    """trial-end-notification-design.md 4節の一時停止判定。

    `user_profile.trial_end_notified_at`(条件A/Bいずれの経路でも共通して
    set_trial_end_notified_at()で書き込まれる、trial-end-scheduler-design.md 3節
    「いずれか早い方で1回のみ」)が設定済みで、かつ`upgraded_at`が未設定(有料転換前)の
    場合のみ一時停止対象とする。profileがNone(profile_store未接続時・未連携user_id)の
    場合は既存の挙動を維持するため常にFalseを返す(course-set-pashaの
    _is_generation_paused()と同じ安全側方針)。"""
    if profile is None:
        return False
    return profile.trial_end_notified_at is not None and profile.upgraded_at is None


# ---------------------------------------------------------------------------
# 決済失敗時の制限モード(payment-failure-dunning-design.md 3節・6節、
# course-set-pashaフェーズ140の_is_payment_suspended()相当)
# ---------------------------------------------------------------------------

# 本ventureはcourse-set-pashaと異なり、猶予期間経過を都度計算するのではなく、
# フェーズ140で追加済みの`payment_suspended_at`フィールド(スケジューラが猶予期間
# 経過後に1回だけ書き込む想定、payment-failure-dunning-design.md 6節)の設定有無で
# 判定する。この書き込み経路は`payment_suspension_scheduler.py`の
# `send_payment_suspensions()`としてフェーズ145で実装済み(実Cloud Scheduler接続自体は
# 引き続きオーナー承認待ち)。両モジュールが同一のInMemoryUserProfileStoreを介して実際に
# つながることは、フェーズ155の
# PaymentSuspensionSchedulerToPaymentSuspendedWiringTestで確認済み。
#
# 本ventureのCTA(お支払い方法の確認)は、GENERATION_PAUSED_MESSAGEと同じくpostback
# ボタンで表現する(_is_generation_pausedと同じ方針)。遷移先はcheckout-
# initiation-flow-design.mdの新規Checkout Session発行ロジックではなく、Stripe
# Customer Portal(支払い方法更新)への遷移が必要という見込みだったが、
# render_subscription_procedure_notice()(フェーズ131以前・解約/プラン変更案内向け)が
# 既にPortalLinkProvider.get_portal_url(user_id)というStripe Billing Portalセッション
# 取得の差し替え可能な口を用意済みであると判明したため、payment-failure-dunning-design.md
# 5節の懸案(新規クライアント種別が必要か)はこの既存Protocolの再利用で解消する
# (フェーズ142、process_postback_event()参照)。
UPDATE_PAYMENT_METHOD_BUTTON_LABEL = "お支払い方法を確認する"
UPDATE_PAYMENT_METHOD_POSTBACK_DATA = "action=update_payment_method"

# payment-failure-dunning-design.md 4節「制限モード移行時(段階3)」の案内文言。
# GENERATION_PAUSED_MESSAGEと同じく、本文中にURLを埋め込まずボタン(quick_reply)を
# 別途添付する方針にあわせて短縮した。
PAYMENT_SUSPENDED_MESSAGE = (
    "お支払い未確認のため、作業完了報告・お手入れ案内の生成を一時停止しています。\n"
    "恐れ入りますが、下のボタンからお支払い方法をご確認ください。確認完了後、"
    "自動で生成を再開します。"
)


def _is_payment_suspended(profile: Optional[UserProfile]) -> bool:
    """payment-failure-dunning-design.md 3節の段階3(制限モード)判定。

    `user_profile.payment_suspended_at`(フェーズ140で追加、猶予期間終了後に
    スケジューラが1回だけ書き込む想定のフィールド)が設定済みかどうかで判定する。
    profileがNoneの場合は_is_generation_pausedと同じく安全側でFalseを返す。"""
    if profile is None:
        return False
    return profile.payment_suspended_at is not None


# ---------------------------------------------------------------------------
# 解約確定時の生成即時ブロック(subscription-canceled-immediate-block-design.md、
# kura-pashaフェーズ188・course-set-pashaフェーズ258の横展開)
# ---------------------------------------------------------------------------

# 本ventureは有料転換後の再解約を想定しても`upgraded_at`が不変(以降クリアされない)ため、
# _is_generation_paused()(upgraded_at未設定が条件)・_is_payment_suspended()(決済失敗検知が
# 前提)のいずれも、既に有料転換済みのユーザーが決済失敗を一度も経験せず解約した場合は
# Falseのままとなり、解約確定後も無期限に生成を使い続けられてしまう欠落があった
# (kura-pashaフェーズ188で発見された「解約確定が専用分岐を持たない」欠落と同型)。
SUBSCRIPTION_CANCELED_MESSAGE = (
    "現在のご契約は解約手続きが完了しているため、作業完了報告・お手入れ案内の生成を"
    "停止しています。\n"
    "再開をご希望の際は、いつでも新規契約と同じお手続きでお申し込みいただけます。"
)


def _is_subscription_canceled(profile: Optional[UserProfile]) -> bool:
    """subscription-canceled-immediate-block-design.md準拠の解約確定判定。

    `user_profile.subscription_canceled_at`(`customer.subscription.deleted`受信時に
    stripe_dispatch.pyが書き込む、フェーズ275追加)が設定済みであれば、
    _is_generation_paused()・_is_payment_suspended()とは独立に(トライアル進捗・決済失敗
    猶予期間の状態によらず)生成を即座にブロックする。profileがNoneの場合は他の判定関数と
    同じく安全側でFalseを返す。"""
    if profile is None:
        return False
    return profile.subscription_canceled_at is not None


def _is_length_limit_error(errors: list[str]) -> bool:
    """検証エラーの中にLINE文字数上限超過(character-limit-fallback-design.md)が
    含まれているかを判定する。"""
    return any(error.startswith(LENGTH_LIMIT_ERROR_PREFIX) for error in errors)


def format_history_row_text(history_row: dict, index: Optional[int] = None) -> str:
    """history_rows内の1台分を表1行分の読みやすいテキストに整形する。
    course-set-pashaのhistory_rows_to_csv_text()相当だが、本ventureはCSV化ではなく
    項目名付きの箇条書きとした(スプレッドシートへの手動転記を想定、
    mvp-flow-draft.md「出力3」参照)。indexが指定された場合(2台以上のとき)は
    先頭に「n台目」の見出しを付ける(2026-08-21改訂、history_rows配列化対応)。"""
    labels = [
        ("施工日", history_row.get("work_date")),
        ("機種系統・号数", history_row.get("model_type_and_capacity")),
        ("汚れ状況", history_row.get("dirt_condition")),
        ("追加施工", history_row.get("additional_treatment")),
        ("次回推奨時期", history_row.get("next_recommended_date")),
    ]
    body = "\n".join(f"{label}: {value if value is not None else '(未記載)'}" for label, value in labels)
    if index is None:
        return body
    return f"[{index}台目]\n{body}"


def format_history_rows_text(history_rows: list) -> str:
    """history_rows(配列)を、台数分のテキストに整形して連結する。1件のみの場合は
    従来通り台数見出し無しの表記のまま(返信文言・既存テストとの後方互換)、2件以上の
    場合は「[1台目]」「[2台目]」の見出しで区切る(2026-08-21改訂、market-research.md
    調査で同一訪問先の複数台同時分解洗浄が業界で一般的と判明したことに対応)。"""
    if len(history_rows) == 1:
        return format_history_row_text(history_rows[0])
    return "\n\n".join(
        format_history_row_text(row, index=i + 1) for i, row in enumerate(history_rows)
    )


def format_generated_reply(instance: dict) -> str:
    """status=generatedの構造化出力を、出力1・出力2・出力3をまとめた1通の返信文に組み立てる。"""
    parts = [
        "【作業完了報告メッセージの下書き】",
        instance["completion_report"]["body"],
        "",
        "【お手入れ案内の下書き】",
        instance["care_guide"]["body"],
        "",
        "【作業履歴記録(スプレッドシート転記用)】",
        format_history_rows_text(instance["history_rows"]),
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
        # checkout_notice.includes_checkout_urlは厳守事項6b(i)によりkindによらず常にfalseの
        # ため(schema/output.schema.json参照)、subscription_procedure_noticeのような
        # includes_portal_link分岐・URL解決は不要でbodyをそのまま返せばよい。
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
        # 崩れているため実行しない(course-set-pasha/line-reservation-aiと同じ考え方)。
        return errors

    errors += validate_cross_field_rules(instance)
    # フェーズ359でcheck_message_length_within_line_limit()をstatus=generated以外の
    # 4フィールド(out_of_scope_message等)にも拡張したが、ここが依然status=="generated"
    # 限定のままだったため、当の4フィールドはrun_all_checksが呼ばれる状況
    # (=status=="generated")では常にnull(mutually exclusive)であり、拡張したチェックが
    # 実質的に一度も実行されないdead codeになっていた(フェーズ360で発見・是正)。
    # run_all_checks内の他チェックはいずれもNoneのセクションを安全にスキップする設計
    # (post_generation_checks.py各関数の`if section is None: return errors`相当)なため、
    # 無条件呼び出しに変更しても非generatedステータスで不正な例外は発生しない。
    errors += run_all_checks(instance)
    # character-limit-fallback-design.md「残課題」(ソフト閾値)対応・フェーズ439。
    # ハード上限未満の「通常想定を超える長さ」を観測するためのログのみで、errorsには
    # 混ぜない(生成失敗扱いにしない・送信フローに影響させない)。実LLM接続後の実測データ
    # (llm-quality-verification-plan.md)が蓄積するまでの暫定的な監視目的。
    for field_name, length in check_soft_length_threshold_for_monitoring(instance):
        _logger.warning(
            "generated output exceeds soft length threshold (monitoring only, not blocking)",
            extra={
                "event": "soft_length_threshold_exceeded",
                "field": field_name,
                "length": length,
            },
        )
    return errors


# ---------------------------------------------------------------------------
# 1メモ単位の処理結果
# ---------------------------------------------------------------------------

@dataclass
class MemoProcessResult:
    handled: bool  # False=テキスト以外の単体イベント等、本フローの処理対象外だったため何もしなかった
    reply_sent: bool
    reply_text: Optional[str]
    validation_errors: list = field(default_factory=list)
    retried: bool = False  # True=1回目の検証エラー後、再生成を1回試みた
    api_failure: bool = False  # True=LLM API呼び出し自体が即時リトライ後も失敗した
    generation_paused: bool = False  # True=トライアル終了・未アップグレードのため一時停止応答
    payment_suspended: bool = False  # True=決済失敗の猶予期間超過による制限モード応答
    subscription_canceled: bool = False  # True=customer.subscription.deleted受信済み(解約確定)のため停止応答
    owner_faq_action: Optional[str] = None  # "menu"|"Q1"〜"Q7"=owner-faq-routing-design.md準拠のFAQコマンド応答
    chatbot_intent: Optional[str] = None  # intent_classifier接続時のみ設定。CHATBOT_INTENT_VALUESのいずれか


def _summarize_errors_for_retry(errors: list[str]) -> str:
    """再生成プロンプトに添える検証エラーの短い概要(実LLM接続後に使用)。"""
    return "; ".join(errors[:3])


def _classify_intent_with_retry(
    intent_classifier: ChatbotIntentClassifierProtocol,
    memo_text: str,
) -> Optional[str]:
    """intent_classifier.classify()自体の失敗(LlmApiError)に対し、
    _generate_with_api_retry()と同じ即時1回のみのリトライ方針を適用する
    (course-set-pashaの_classify_intent_with_retry()・フェーズ246相当をフェーズ260で
    本venture向けに移植)。2回ともLlmApiErrorとなった場合は例外を外へ伝播させずNoneを
    返し、呼び出し元はintent_classifier未指定時と同じ既存の生成フローへフォールスルー
    する(API_FAILURE_FALLBACK_MESSAGEで無応答にするより、通常の完了報告書生成を
    試みる方を安全側とする)。"""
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
    retry_context: Optional[str] = None,
) -> dict:
    """LLM API呼び出し自体の失敗(LlmApiError)に対し、即時1回のみリトライする
    (api-call-failure-handling.md方針1)。Cloud Tasks等の非同期再試行基盤を持たない
    同期処理のため、待機を挟まず即時1回に限定する。2回とも失敗した場合はLlmApiErrorを
    そのまま呼び出し元へ伝播させる。"""
    try:
        return llm_call.generate(memo_text, retry_context=retry_context)
    except LlmApiError:
        return llm_call.generate(memo_text, retry_context=retry_context)


def _reply_with_retry(
    reply_client: ReplyClient,
    reply_token: str,
    message_text: str,
    *,
    quick_reply: Optional[list[QuickReplyButton]] = None,
) -> bool:
    """Reply API呼び出し自体の失敗(ReplyApiError)に対し、即時1回のみリトライする
    (api-call-failure-handling.md方針2)。reply_tokenは1回限り有効なため、2回とも
    失敗した場合はPush API等の代替送達手段を持たず(tech-stack.mdの方針)、これ以上は
    何もできない。呼び出し元がreply_sent=Falseとして結果を扱えるようboolを返す
    (例外は外へ伝播させない)。

    quick_replyは指定された場合のみreply_client.reply()へキーワード引数として渡す
    (Noneのときは渡さない)。既存の呼び出し元・テスト用スタブの多くは
    `reply(self, reply_token, message_text)`という2引数シグネチャのままのため、
    quick_reply未使用の既存経路を一切変更しないための後方互換措置。"""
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


def _build_plan_selection_quick_reply() -> list[QuickReplyButton]:
    """checkout-session-plan-selection-design.md 3節フェーズ181対応: 条件A(生成回数到達)・
    一時停止(生成一時停止/制限モード)通知のCTAを、trial_end_scheduler.build_trial_end_
    notification_flex_message()と同じくpricing-plan.mdの3プラン(`PLAN_TO_STRIPE_PRICE_ID_
    PLACEHOLDER`のキー順、スモール/スタンダード/繁忙期対応)ぶんのボタンに分割する。
    ラベルは同関数のfooterボタンと表記を揃える(`"{plan}プランで始める"`)。"""
    return [
        QuickReplyButton(
            label=f"{plan}プランで始める", postback_data=build_start_checkout_postback_data(plan),
        )
        for plan in PLAN_TO_STRIPE_PRICE_ID_PLACEHOLDER
    ]


def process_memo_event(
    event: dict,
    llm_call: LlmCallClient,
    reply_client: ReplyClient,
    *,
    usage_counter: Optional[UsageCounterProtocol] = None,
    plan: Optional[str] = None,
    month: Optional[str] = None,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    profile_store: Optional[UserProfileStoreProtocol] = None,
    intent_classifier: Optional[ChatbotIntentClassifierProtocol] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    now: Optional[datetime] = None,
) -> MemoProcessResult:
    """テキストメモ1件を処理する(署名検証等の受信基盤側の処理は別モジュールの前提)。

    設計上の判断(mvp-flow-draft.md準拠):
    1. message.type != "text" のイベント(画像単体送信等)は本フローの対象外とし、
       返信を送らずhandled=Falseで返す。
    1.5. owner-faq-routing-design.md準拠。本文が「FAQ」または「Q1」〜「Q7」に一致する
       場合、LLM呼び出し・生成一時停止/決済失敗制限モードの判定・各種カウント増分を
       一切行わず、FAQメニューまたは該当項目の回答を直接返信して処理を終える
       (owner_faq_action="menu"|"Q1"〜"Q7")。本ventureには来店客に相当する層がおらず
       送信者は常に契約者本人であるため、owner_user_idのような絞り込みは行わない。
    1.6. chatbot-intent-router-webhook-wiring-design.md(フェーズ260、course-set-pasha
       フェーズ244相当を移植)準拠。intent_classifierが渡された場合のみ、生成一時停止/
       決済失敗制限モードの判定より後・LLM呼び出しより前に自由入力テキストの意図分類
       (chatbot_intent_router.CHATBOT_INTENT_VALUES、3分類)を行う。
       - "faq_guidance_candidate": LLM呼び出しを行わずrender_faq_guidance_message()を
         返信してここで処理を終える。
       - "other_needs_human": escalation_push_clientが渡されていればroute_chatbot_
         intent()経由でuser_idと本文を運営者へ即時通知したうえで
         OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXTを返信する。escalation_push_client未接続
         時はroute_chatbot_intent()を呼ばず(push_client必須のためValueErrorになる)、
         運営者通知を送らずにOTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXTのみ返す
         (design 5節、無応答放置よりも通知漏れを許容する安全側フォールバック)。
       - "completion_report_request": 判定結果だけ記録し、下の既存フロー(LLM呼び出し)へ
         そのままフォールスルーする。status=="generated"の場合、返信文組み立て直後に
         append_faq_followup_hint()を適用する(4節参照)。
       - 分類自体が失敗した場合(_classify_intent_with_retry()が即時1回のみリトライした
         うえでNoneを返した場合)も、"completion_report_request"と同じく既存の生成フローへ
         フォールスルーする(design 5節「無応答放置を避けることを優先する」)。
       intent_classifier未指定時(既存呼び出し元)は本節の判定自体を一切行わず、
       既存の挙動を変えない。
    2. LLM呼び出し結果を検証し、エラーがあれば同一入力で1回だけ再生成をリクエストする
       (course-set-pasha/line-reservation-aiのjson-output-retry-fallback.mdの
       「同一入力で1回だけ」方針を踏襲。再生成後もエラーが残る場合は安全側に倒し、
       定型の再送依頼文言を返す)。
    3. usage_counterが渡された場合のみ、月間生成回数カウント・上限接近通知
       (limit-approaching-notification-design.md)を行う。カウント対象はstatus=="generated"の
       場合のみとし、返信本文組み立て直後にインクリメントする。
       usage_counterがNoneの場合(未接続時)はカウント処理自体をスキップする。
       上限判定に使うプランIDは_resolve_plan_for_limit_check()で決定する(フェーズ162、
       subscription-cancellation-flow-design.md「当月生成回数上限の適用方法」節の後段部分)。
       profile_storeが渡され対応するprofileが存在し、かつ`profile.current_plan_id`が
       設定済み(subscription_plan_sync.pyがStripe `customer.subscription.*`受信のたびに
       同期する、フェーズ161)ならそれを最優先で使い、引数`plan`は無視する。
       `current_plan_id`未設定でも`upgraded_at`設定済み(同期漏れの一時的なずれ)なら
       DEFAULT_PLAN_FOR_UNSYNCED_UPGRADED_USER(スモール)を使う。それ以外
       (トライアル中、またはprofile_store未接続・未連携user_id)は従来通り引数`plan`を
       そのまま使う(plan・resolved_planのいずれもNoneならカウント処理自体をスキップする)。
    4. status=cancellation_intent/downgrade_intent/cancellation_unclearの場合、
       portal_link_providerが渡されていればsubscription_procedure_notice.body中の
       ポータルURLプレースホルダを実URLへ置換する(subscription-cancellation-flow-design.md、
       render_subscription_procedure_notice参照)。未接続時は安全側フォールバック文言を返す。
       これら3つのstatusは厳守事項6a準拠でusage_counterの対象外(status=="generated"の
       ときのみカウントする既存方針は変更しない)。
    5. profile_storeが渡され、かつstatus=="generated"の場合のみ、初回生成時セルフチェック
       案内(first-generation-self-check-design.md)を行う。「そのユーザーにとって生涯
       最初の生成成功」の判定は、trial-start-anchor-decision.md 3節で確定した
       `user_profile.trial_start_at`(初回生成成功時に1回だけ設定・以降不変)が未設定
       (None)かどうかで行う。course-set-pashaの設計(usage_counter側に別立ての
       `first_generation_notice_sent`フラグを新設する案)とは異なり、本ventureは
       trial_start_at自体が既に「生涯1回だけ設定される」不変フィールドとして
       user_profile側に実装済み(フェーズ134)のため、それをそのままセルフチェック
       案内の要否判定にも兼用する(新規フラグを追加しない)。未設定なら
       SELF_CHECK_NOTICE_TEXTを返信本文の末尾に付記し(completion_report・care_guide
       のbody自体は変更しない、design 2節の安全設計)、`profile_store.set_trial_start_at()`
       で書き込む。profile_storeがNone、または対応するuser_profileが存在しない場合は
       スキップする(未連携user_idの通常メモ送信は本フローに到達しない前提だが、念のため
       安全側に倒す)。
    6. profile_storeが渡され、かつstatus=="generated"、かつ`user_profile.upgraded_at`が
       未設定(有料転換前)の場合、`profile_store.increment_trial_generation_count()`で
       トライアル専用生成回数カウンタ(フェーズ137で追加)をインクリメントする
       (trial-end-notification-design.md 2節(A))。インクリメント後の値が
       TRIAL_GENERATION_LIMIT(10)ちょうど、かつ`trial_end_notified_at`が未設定
       (=(B)期間到達側の日次スケジューラでまだ通知していない)の場合のみ、
       format_trial_end_condition_a_notice()で組み立てたトライアル終了通知文を返信本文の
       末尾に付記し、`profile_store.set_trial_end_notified_at()`で書き込む
       (「いずれか早い方で1回のみ」を(A)(B)間で保つ、trial-end-condition-a-cta-design.md
       参照)。本venture固有の対応として、CTA(有料プランへ進む)はLIFF URLのような
       プレーンテキストリンクでは表現できないpostbackボタンのため、通知文中にはボタンを
       埋め込まず、`_reply_with_retry()`へ`quick_reply=_build_plan_selection_quick_reply()`
       (checkout-session-plan-selection-design.md 3節フェーズ181対応、3プラン分の
       `QuickReplyButton`リスト)を渡してLINE Messaging APIのquickReplyとして同じ返信
       メッセージに添付する(追加のPush API呼び出し・課金を発生させない、
       trial-end-notification-design.md 2節(A)の方針を踏襲)。
    7. profile_storeが渡され、かつ対応するuser_profileが存在する場合、_is_subscription_canceled()で
       解約確定(`customer.subscription.deleted`受信時にstripe_dispatch.pyが書き込む
       `subscription_canceled_at`が設定済み)かを判定する(subscription-canceled-immediate-
       block-design.md、kura-pashaフェーズ188・course-set-pashaフェーズ258相当の横展開)。
       該当する場合は8.・9.の判定(トライアル進捗・決済失敗猶予期間の状態)によらず最優先で
       LLM呼び出し自体を行わずSUBSCRIPTION_CANCELED_MESSAGEを返信して即座に処理を終える
       (月間カウント・トライアル生成回数カウント・セルフチェック案内のいずれも行わない)。
       本ventureは`upgraded_at`が有料転換後に不変(以降クリアされない)のため、解約確定後も
       `upgraded_at`が設定済みのままとなり8.の判定(`upgraded_at`未設定が条件)は常にFalseと
       なる。決済失敗が一度も検知されないまま解約された場合は9.の判定も常にFalseとなるため、
       専用分岐を設けなければ既に有料転換済みのユーザーが解約後も無期限に生成を使い続けられて
       しまう(kura-pashaフェーズ188・course-set-pashaフェーズ258で発見された欠落と同型)。
    8. profile_storeが渡され、かつ対応するuser_profileが存在する場合、_is_generation_paused()で
       トライアル終了(条件A/Bいずれか、`trial_end_notified_at`設定済み)後かつ未アップグレード
       (`upgraded_at`未設定)かを判定する(trial-end-notification-design.md 4節「生成一時停止」、
       course-set-pashaフェーズ114相当)。該当する場合はLLM呼び出し自体を行わず
       GENERATION_PAUSED_MESSAGEを返信して即座に処理を終える(月間カウント・トライアル
       生成回数カウント・セルフチェック案内のいずれも行わない)。本venture固有の対応として、
       CTAボタンは6.と同じく`_build_plan_selection_quick_reply()`のquick_replyとして
       返信に添付する。
    9. profile_storeが渡され、かつ対応するuser_profileが存在する場合、_is_payment_suspended()で
       決済失敗検知後の猶予期間超過による制限モード(`payment_suspended_at`設定済み、
       payment-failure-dunning-design.md 3節「段階3」)かを判定する。該当する場合は8.と同様、
       LLM呼び出し自体を行わずPAYMENT_SUSPENDED_MESSAGEを返信して即座に処理を終える。8.の
       トライアル未アップグレード判定(`upgraded_at`未設定が前提)とは前提条件が排他的
       (本判定は既に有料転換済みのユーザーのみが対象)であるため、両者が同時にTrueになる
       ことは想定しない。CTAボタンはプラン選択ではない(支払い方法の更新)ため、6.・8.とは
       異なり`_build_plan_selection_quick_reply()`は使わずUPDATE_PAYMENT_METHOD_POSTBACK_DATAの
       単一ボタンのまま(quick_reply引数の型に合わせ要素数1のリストとして渡す)。
       process_postback_event()側の実処理配線はフェーズ142で対応済み(既存の
       `PortalLinkProvider`を再利用し、`UPDATE_PAYMENT_METHOD_POSTBACK_DATA`受信時に
       `portal_link_provider.get_portal_url(user_id)`を呼ぶ分岐を実装。本docstringの
       この一文はフェーズ141時点のまま更新されずに残っていた記載漏れで、
       payment-failure-dunning-design.md 5節・7節では既にフェーズ142対応済みと
       記載されている。フェーズ194で訂正)。
    """
    message = event.get("message", {})
    if message.get("type") != "text":
        return MemoProcessResult(handled=False, reply_sent=False, reply_text=None)

    reply_token = event["replyToken"]
    memo_text = message["text"]
    user_id = event.get("source", {}).get("userId")
    profile = profile_store.get(user_id) if profile_store is not None and user_id else None

    # owner-faq-routing-design.md準拠。本ventureには来店客に相当する層がおらず、
    # メッセージ送信者は常に契約者本人であるため、owner_user_idのような絞り込み判定は
    # 不要(course-set-pashaと同じ構造)。LLM呼び出し・各種カウント増分より前に判定し、
    # 一致する場合はここで応答を完結させる。一時停止・制限モードの判定より先に行う
    # (design 2節「優先順位」参照。Q2・Q3の内容がまさに一時停止・制限モード中の契約者が
    # 知りたい内容であり、副作用を持たないコマンドのため優先させても安全)。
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

    if _is_subscription_canceled(profile):
        reply_sent = _reply_with_retry(reply_client, reply_token, SUBSCRIPTION_CANCELED_MESSAGE)
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=SUBSCRIPTION_CANCELED_MESSAGE if reply_sent else None,
            subscription_canceled=True,
        )

    if _is_generation_paused(profile):
        reply_sent = _reply_with_retry(
            reply_client, reply_token, GENERATION_PAUSED_MESSAGE,
            quick_reply=_build_plan_selection_quick_reply(),
        )
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=GENERATION_PAUSED_MESSAGE if reply_sent else None,
            generation_paused=True,
        )

    if _is_payment_suspended(profile):
        # 支払い方法の更新はプラン選択ではないため、他の2ケースと異なり単一ボタンのまま
        # (Stripe Customer Portalへの導線、_build_plan_selection_quick_reply()は使わない)。
        suspended_quick_reply = [
            QuickReplyButton(
                label=UPDATE_PAYMENT_METHOD_BUTTON_LABEL,
                postback_data=UPDATE_PAYMENT_METHOD_POSTBACK_DATA,
            )
        ]
        reply_sent = _reply_with_retry(
            reply_client, reply_token, PAYMENT_SUSPENDED_MESSAGE, quick_reply=suspended_quick_reply,
        )
        return MemoProcessResult(
            handled=True, reply_sent=reply_sent,
            reply_text=PAYMENT_SUSPENDED_MESSAGE if reply_sent else None,
            payment_suspended=True,
        )

    chatbot_intent = None
    if intent_classifier is not None:
        chatbot_intent = _classify_intent_with_retry(intent_classifier, memo_text)
        if chatbot_intent == "faq_guidance_candidate":
            reply_text = render_faq_guidance_message()
            reply_sent = _reply_with_retry(reply_client, reply_token, reply_text)
            return MemoProcessResult(
                handled=True, reply_sent=reply_sent,
                reply_text=reply_text if reply_sent else None,
                chatbot_intent=chatbot_intent,
            )
        if chatbot_intent == "other_needs_human":
            if user_id is not None and escalation_push_client is not None:
                reply_text = route_chatbot_intent(
                    chatbot_intent,
                    user_id=user_id,
                    memo_text=memo_text,
                    push_client=escalation_push_client,
                )
            else:
                reply_text = OTHER_NEEDS_HUMAN_CUSTOMER_REPLY_TEXT
            reply_sent = _reply_with_retry(reply_client, reply_token, reply_text)
            return MemoProcessResult(
                handled=True, reply_sent=reply_sent,
                reply_text=reply_text if reply_sent else None,
                chatbot_intent=chatbot_intent,
            )

    try:
        instance = _generate_with_api_retry(llm_call, memo_text)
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
                llm_call, memo_text, retry_context=_summarize_errors_for_retry(errors)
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
        instance, portal_link_provider=portal_link_provider, user_id=user_id,
    )
    if chatbot_intent == "completion_report_request" and instance["status"] == "generated":
        reply_text = append_faq_followup_hint(reply_text)
    if instance["status"] == "generated" and usage_counter is not None:
        resolved_plan = _resolve_plan_for_limit_check(profile, plan)
        if user_id and resolved_plan is not None:
            count = usage_counter.increment(user_id, month or current_month_jst())
            notice = build_usage_notice(resolved_plan, count)
            if notice:
                reply_text = f"{reply_text}\n\n{notice}"

    if instance["status"] == "generated" and profile_store is not None and profile is not None:
        if profile.trial_start_at is None:
            resolved_now = now if now is not None else datetime.now(timezone.utc)
            reply_text = f"{reply_text}\n\n{SELF_CHECK_NOTICE_TEXT}"
            profile_store.set_trial_start_at(user_id, resolved_now)

    # trial-end-condition-a-cta-design.md: 生成回数10回到達(条件A)時、(B)期間到達側の
    # 日次スケジューラを待たずこの返信に便乗させてトライアル終了通知を送る。有料転換済み
    # (upgraded_at設定済み)なら対象外、既に((B)側等で)通知済みなら二重送信しない
    # (trial-end-notification-design.md 2節「いずれか早い方で1回のみ」)。
    quick_reply: Optional[list[QuickReplyButton]] = None
    if (
        instance["status"] == "generated"
        and profile_store is not None
        and profile is not None
        and profile.upgraded_at is None
    ):
        trial_generation_count = profile_store.increment_trial_generation_count(user_id)
        trial_unit_count = profile_store.increment_trial_unit_count(
            user_id, len(instance["history_rows"])
        )
        if (
            trial_generation_count == TRIAL_GENERATION_LIMIT
            and profile.trial_end_notified_at is None
        ):
            resolved_now = now if now is not None else datetime.now(timezone.utc)
            reply_text = (
                f"{reply_text}\n\n"
                f"{format_trial_end_condition_a_notice(trial_generation_count, trial_unit_count)}"
            )
            profile_store.set_trial_end_notified_at(user_id, resolved_now)
            quick_reply = _build_plan_selection_quick_reply()

    reply_sent = _reply_with_retry(reply_client, reply_token, reply_text, quick_reply=quick_reply)
    return MemoProcessResult(
        handled=True, reply_sent=reply_sent, reply_text=reply_text if reply_sent else None, retried=retried,
        chatbot_intent=chatbot_intent,
    )


# ---------------------------------------------------------------------------
# Webhook即時ACK・2関数構成への翻案(process-memo-event-async-split-design.md、
# フェーズ380「残課題・次回候補(1)」の実装。course-set-pashaフェーズ371の
# PushBackedReplyClient/process_memo_event_async()を本venture向けに翻案したもの)
# ---------------------------------------------------------------------------

_PUSH_REPLY_ALT_TEXT = "[エアコンパシャッと] 完了報告・お手入れ案内"


def _build_push_reply_flex_message(
    message_text: str, quick_reply: Optional[list[QuickReplyButton]] = None,
) -> dict:
    """PushBackedReplyClient.reply()がLinePushClient.send_flex_message()へ委譲する際の
    変換。course-set-pashaのLinePushClientはプレーンテキスト送信(send_message())を
    公開しているが、本ventureのLinePushClient(trial_end_scheduler.py)は
    send_flex_message()のみを公開しているため、そのまま翻案できない差異がある
    (process-memo-event-async-split-design.mdには明記されていなかった本venture固有の
    差分として、本フェーズで対応した)。trial_end_scheduler.build_trial_end_notification_
    flex_message()と同じbubble構成(body:テキスト1件、footer:postbackボタン列)に
    合わせ、quick_reply未指定時はfooterを持たないbubbleを返す。"""
    bubble: dict = {
        "type": "bubble",
        "body": {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {"type": "text", "text": message_text, "wrap": True},
            ],
        },
    }
    if quick_reply:
        bubble["footer"] = {
            "type": "box",
            "layout": "vertical",
            "contents": [
                {
                    "type": "button",
                    "style": "primary",
                    "action": {
                        "type": "postback",
                        "label": button.label,
                        "data": button.postback_data,
                    },
                }
                for button in quick_reply
            ],
        }
    return bubble


class PushBackedReplyClient:
    """process_memo_event_async()(Function B相当)がprocess_memo_event()本体を
    変更せずそのまま呼び出せるようにする、ReplyClientプロトコルをpush_client経由で
    満たすアダプタ(process-memo-event-async-split-design.md「既存コードへの影響」節:
    `reply_client`の代わりに`push_client`を渡す形に差し替えるだけで流用できる、の実装)。

    Cloud Tasks経由では`replyToken`(1回限り有効)は伝播されないため、`reply()`に渡される
    `reply_token`は無視し、コンストラクタで固定されたuser_idへ常に
    `push_client.send_flex_message()`で送信する(本venture既存のLinePushClientが
    プレーンテキスト送信を持たないため、_build_push_reply_flex_message()でFlex
    Messageへ詰め替える)。`_reply_with_retry()`がReplyApiErrorを捕捉して1回だけ
    再試行する既存の挙動をそのまま活かすため、push送信失敗(LinePushDeliveryError)は
    ReplyApiErrorへ変換して再送出する。
    """

    def __init__(self, push_client: LinePushClient, user_id: str) -> None:
        self._push_client = push_client
        self._user_id = user_id

    def reply(
        self,
        reply_token: str,
        message_text: str,
        *,
        quick_reply: Optional[list[QuickReplyButton]] = None,
    ) -> None:
        contents = _build_push_reply_flex_message(message_text, quick_reply)
        try:
            self._push_client.send_flex_message(self._user_id, _PUSH_REPLY_ALT_TEXT, contents)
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
    profile_store: Optional[UserProfileStoreProtocol] = None,
    intent_classifier: Optional[ChatbotIntentClassifierProtocol] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    now: Optional[datetime] = None,
) -> MemoProcessResult:
    """process-memo-event-async-split-design.md「採用方式」のFunction B相当。

    Cloud Tasksキューから起動され、Function A(`receive_webhook`)がenqueueした
    イベント(`source.userId`・`message`本文・`webhookEventId`のみ、`replyToken`は含まない
    設計)を受け取り、`PushBackedReplyClient`経由でPush API送信に差し替えた上で
    `process_memo_event()`本体(経路1.6・2の分岐・後処理ロジック)をそのまま呼び出す。
    `event`に`replyToken`キーが無い場合でも`process_memo_event()`が要求する必須キーを
    満たすため、未使用のプレースホルダ値(空文字列)を補う。

    経路1.5(FAQ固定応答)はdesign.md「採用方式」の通りFunction A側で同期reply済みの
    想定であり、本関数はFunction Aからenqueueされる時点で経路1.6・2相当のイベントに
    絞り込まれている前提に立つ(dispatch_webhook_events()への振り分け前処理の実コード
    反映はdesign.md「残課題(2)」として次回以降の課題)。経路1.5相当のイベントが誤って
    本関数へ渡された場合でも、process_memo_event()自体はowner_faq_router分岐を
    そのまま処理しPushBackedReplyClient経由で返信するため、動作自体は破綻しない。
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
        profile_store=profile_store,
        intent_classifier=intent_classifier,
        escalation_push_client=escalation_push_client,
        now=now,
    )


# ---------------------------------------------------------------------------
# messageイベントの入口(連携コード判定 vs 施工メモ)
# (user-account-linking-design.md 3節の実装。フェーズ111・112で実装したfollow/unfollowに
#  続き、フェーズ107設計で「未実装のまま残る」としていたもう一方の残課題。)
# ---------------------------------------------------------------------------

LINKING_SUCCESS_MESSAGE = "連携が完了しました。テスト送信をお試しください。"

# design 3節「解決失敗時の案内文言は次回以降の課題」の通り確定文言ではない。ここでは
# 「連携コード自体が見つからない(未連携・期限切れ・入力ミス等)」と「未連携のまま施工メモを
# 送った」を区別せず同一の案内に倒す(design 3節の通り、正規表現の形式一致のみでは連携コードと
# 判定しないため、この2つのケースをこの時点で区別する手段が無い)。
LINKING_REQUIRED_MESSAGE = (
    "先に連携コードの送信が必要です。お申込みフォーム送信完了画面またはメール記載の"
    "6文字の連携コードを、このトークにそのまま送信してください。"
)


@dataclass
class MessageEventResult:
    """process_message_event()の結果。"""

    handled: bool
    reply_sent: bool
    reply_text: Optional[str]
    linked_now: bool = False  # True=本イベントで新規に連携が完了した


def process_message_event(
    event: dict,
    llm_call: LlmCallClient,
    reply_client: ReplyClient,
    profile_store: UserProfileStoreProtocol,
    linking_store: LinkingCodeStoreProtocol,
    now: datetime,
    **memo_kwargs,
) -> MessageEventResult:
    """LINEの`message`イベント(テキスト)を受け取った際の入口。design 3節の通り、
    まず送信元user_idが`user_profile`に連携済みかどうかで処理を分岐する。

    - 連携済み(profile_store.exists(user_id)): 通常の施工メモ生成フロー
      (process_memo_event、mvp-flow-draft.md)へそのまま委譲する。
    - 未連携: 受信テキストが`pending_links`の連携コードと完全一致するかのみを判定根拠とする
      (resolve_linking_code、design 3節「辞書引き一致を必須とし、正規表現の形式一致のみでは
      連携コードと判定しない」)。一致すればuser_profileを新規作成して連携完了を案内し、
      一致しなければ(誤入力・期限切れ・施工メモの先送り送信のいずれであっても)連携コード
      送信を促す案内を返す。この間、mvp-flow-draft.mdの生成フロー(process_memo_event)へは
      一切進めない(design 3節「連携未完了のまま施工メモを送信された場合」の方針通り、
      未連携user_idの利用回数カウントは発生させない)。
    - user_idが取得できないイベント(通常発生しない想定)は安全側に倒し連携コード送信を
      促す案内を返す。
    """
    message = event.get("message", {})
    if message.get("type") != "text":
        return MessageEventResult(handled=False, reply_sent=False, reply_text=None)

    reply_token = event["replyToken"]
    user_id = event.get("source", {}).get("userId")

    if user_id and profile_store.exists(user_id):
        memo_result = process_memo_event(
            event, llm_call, reply_client, profile_store=profile_store, now=now, **memo_kwargs
        )
        return MessageEventResult(
            handled=memo_result.handled,
            reply_sent=memo_result.reply_sent,
            reply_text=memo_result.reply_text,
        )

    if not user_id:
        reply_sent = _reply_with_retry(reply_client, reply_token, LINKING_REQUIRED_MESSAGE)
        return MessageEventResult(
            handled=True, reply_sent=reply_sent,
            reply_text=LINKING_REQUIRED_MESSAGE if reply_sent else None,
        )

    resolution = resolve_linking_code(message["text"], user_id, linking_store, profile_store, now)
    if resolution.ok:
        reply_sent = _reply_with_retry(reply_client, reply_token, LINKING_SUCCESS_MESSAGE)
        return MessageEventResult(
            handled=True, reply_sent=reply_sent,
            reply_text=LINKING_SUCCESS_MESSAGE if reply_sent else None, linked_now=True,
        )

    reply_sent = _reply_with_retry(reply_client, reply_token, LINKING_REQUIRED_MESSAGE)
    return MessageEventResult(
        handled=True, reply_sent=reply_sent,
        reply_text=LINKING_REQUIRED_MESSAGE if reply_sent else None,
    )


# ---------------------------------------------------------------------------
# postbackイベント処理(決済導線)
# (checkout-initiation-flow-design.md フェーズ131「残課題」1点目の実装。トライアル終了
#  通知のFlex Messageボタン(postbackアクション、data="action=start_checkout")がタップ
#  された際の入口。design 2節手順1〜3(postback data判定→user_id取得→user_profile確認)に
#  4節のbuild_checkout_session_params()呼び出しと、実Stripe接続後に差し替える
#  CheckoutSessionClient.create()呼び出しを組み合わせる。)
# ---------------------------------------------------------------------------

def format_checkout_reply_message(checkout_url: str) -> str:
    """design 3節手順5「呼び出し後に得られるURLをLINEへのreplyメッセージとして返す処理」の
    文面。プレーンテキストでURLを案内する(Flex Message化は本フェーズの対応範囲外)。"""
    return (
        "お支払い手続きへのリンクをご案内します。下記URLからお進みください。\n"
        f"{checkout_url}"
    )


def format_payment_portal_reply_message(portal_url: Optional[str]) -> str:
    """payment-failure-dunning-design.md 5節のCTA(`action=update_payment_method`)が
    タップされた際の返信文面。取得したStripe Billing PortalのURLをそのまま案内する。
    `portal_url`が取得できなかった場合(provider未接続・API呼び出し失敗)は、
    render_subscription_procedure_notice()と同じ安全側フォールバック
    (PORTAL_LINK_UNAVAILABLE_FALLBACK)へ差し替える。"""
    if not portal_url:
        return PORTAL_LINK_UNAVAILABLE_FALLBACK
    return "お支払い方法の確認・変更はこちらからお願いします。\n" f"{portal_url}"


@dataclass
class PostbackEventResult:
    """process_postback_event()の結果。"""

    handled: bool
    reply_sent: bool
    checkout_url: Optional[str] = None


def process_postback_event(
    event: dict,
    checkout_session_client: CheckoutSessionClient,
    reply_client: ReplyClient,
    profile_store: UserProfileStoreProtocol,
    portal_link_provider: Optional[PortalLinkProvider] = None,
) -> PostbackEventResult:
    """LINEの`postback`イベント1件を処理する(署名検証済みの前提、design 2〜3節、
    payment-failure-dunning-design.md 5節)。

    `data`がstart_checkout系(プラン未指定の`START_CHECKOUT_POSTBACK_DATA`、または
    checkout-session-plan-selection-design.md 3節・フェーズ180対応の
    `"action=start_checkout&plan=<プラン名>"`)・`action=update_payment_method`以外の
    postback(本venture未着手の将来アクション、design 2節「将来別アクションを追加する場合」。
    未知のプラン名を含むstart_checkout系postbackもここに含む、
    parse_start_checkout_postback_data()参照)は`handled=False`として素通りする。
    user_idが取得できない、またはuser_profileが未連携(design 3節手順3の異常系)の場合は
    user_id_linking.pyの既存の未連携案内文言(LINKING_REQUIRED_MESSAGE)を返す
    (2つのアクションで共通)。

    `action=update_payment_method`の場合は、既存のCheckout Session発行
    (`build_checkout_session_params()`)とは別に、`portal_link_provider`
    (render_subscription_procedure_notice()と共有するPortalLinkProvider Protocol)から
    Stripe Billing PortalのURLを取得して案内する。`portal_link_provider`が未接続
    (None)の場合もURL取得失敗時と同様にフォールバック文言を返す(素通りにはしない、
    ボタンをタップした業者に無反応を返さないため)。
    """
    data = event.get("postback", {}).get("data")
    start_checkout_plan = parse_start_checkout_postback_data(data)
    if start_checkout_plan is None and data != UPDATE_PAYMENT_METHOD_POSTBACK_DATA:
        return PostbackEventResult(handled=False, reply_sent=False)

    reply_token = event["replyToken"]
    user_id = event.get("source", {}).get("userId")
    profile = profile_store.get(user_id) if user_id else None

    if profile is None:
        reply_sent = _reply_with_retry(reply_client, reply_token, LINKING_REQUIRED_MESSAGE)
        return PostbackEventResult(handled=True, reply_sent=reply_sent)

    if data == UPDATE_PAYMENT_METHOD_POSTBACK_DATA:
        portal_url = (
            portal_link_provider.get_portal_url(user_id) if portal_link_provider else None
        )
        reply_sent = _reply_with_retry(
            reply_client, reply_token, format_payment_portal_reply_message(portal_url)
        )
        return PostbackEventResult(handled=True, reply_sent=reply_sent, checkout_url=portal_url)

    params = build_checkout_session_params(
        user_id, profile.stripe_customer_id, plan=start_checkout_plan
    )
    checkout_url = checkout_session_client.create(params)
    reply_sent = _reply_with_retry(
        reply_client, reply_token, format_checkout_reply_message(checkout_url)
    )
    return PostbackEventResult(handled=True, reply_sent=reply_sent, checkout_url=checkout_url)


# ---------------------------------------------------------------------------
# LINE Webhook `webhookEventId`べき等性(重複配信)対策
# (line-webhook-event-id-idempotency-design.md、kura-pashaフェーズ286・287・
#  course-set-pashaフェーズ368の横展開。kura-pashaフェーズ286で発見された
#  「本venture・course-set-pashaはStripe Webhook側のべき等性対策は済んでいるが、
#  LINE Messaging API Webhook側には一度もイベント単位のべき等性チェックが実装
#  されていない」というギャップを本venture側でも是正する。)
# ---------------------------------------------------------------------------

class LineWebhookEventIdStoreProtocol(Protocol):
    """`webhookEventId`単位の処理済み記録を保持するストアのインターフェース
    (line-webhook-event-id-idempotency-design.md 2節)。`now`はテスト用の時刻注入で、
    省略時は実装側が現在時刻を用いる。"""

    def has_processed(
        self, webhook_event_id: str, *, now: Optional[datetime] = None
    ) -> bool:
        ...

    def mark_processed(
        self, webhook_event_id: str, *, now: Optional[datetime] = None
    ) -> None:
        ...


#: `webhookEventId`処理済み記録のデフォルト保持期間(kura-pashaフェーズ287で確定した値を
#: そのまま採用)。LINE公式はWebhook再送の最大回数・期間を明記していないため、再送が
#: 実際に発生しうる現実的な期間に対して十分な安全マージンを確保しつつ、無期限保持による
#: Firestore容量の肥大化を避けるバランス値として7日間(604800秒)を採用する。
DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS = 7 * 24 * 60 * 60


class InMemoryLineWebhookEventIdStore:
    """検証用のインメモリ実装(kura-pashaの`InMemoryLineWebhookEventIdStore`と同じ構造)。
    プロセス起動ごとに初期化されるため、実Cloud Functions環境では呼び出しをまたいで
    保持されない(StripeEventIdStoreと同じ既知の限界。実装時はFirestoreアダプタへの
    差し替えが必要)。`processed_at`を保持し、`has_processed()`呼び出し時点でTTLを
    超えていれば「処理済み記録は既にFirestore側のTTLポリシーで失効済み(ドキュメント
    不在)」と同じ状態として扱い`False`を返す(=再送が来れば通常通り処理される)。"""

    def __init__(
        self, *, ttl_seconds: int = DEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS
    ) -> None:
        self._ttl_seconds = ttl_seconds
        self._processed_at: dict[str, datetime] = {}

    def has_processed(
        self, webhook_event_id: str, *, now: Optional[datetime] = None
    ) -> bool:
        processed_at = self._processed_at.get(webhook_event_id)
        if processed_at is None:
            return False
        resolved_now = now if now is not None else datetime.now(timezone.utc)
        if resolved_now - processed_at > timedelta(seconds=self._ttl_seconds):
            del self._processed_at[webhook_event_id]
            return False
        return True

    def mark_processed(
        self, webhook_event_id: str, *, now: Optional[datetime] = None
    ) -> None:
        self._processed_at[webhook_event_id] = (
            now if now is not None else datetime.now(timezone.utc)
        )


# 実Firestore接続への切り替え条件(budget_cap_auto_disable.pyのBILLING_API_ENABLED_ENV_VAR/
# GCP_PROJECT_NAME_ENV_VARと同じ命名規則・安全側設計: いずれか未設定時は常にInMemory実装に
# フォールバックし、承認前の誤接続を防ぐ。GCP_PROJECT_NAME_ENV_VAR自体はbudget_cap_auto_
# disable.pyと同じ値を指すが、circular import回避のため文字列として独立して持つ
# 〈firestore_line_webhook_event_id_adapter.pyのDEFAULT_LINE_WEBHOOK_EVENT_ID_TTL_SECONDS
# 独立定義と同じ方針〉)。
FIRESTORE_ENABLED_ENV_VAR = "AIRCON_PASHA_FIRESTORE_ENABLED"
GCP_PROJECT_NAME_ENV_VAR = "AIRCON_PASHA_GCP_PROJECT_NAME"


def get_line_webhook_event_id_store_runtime_dependency() -> LineWebhookEventIdStoreProtocol:
    """get_runtime_dependencies()が`webhook_event_id_store`に渡す依存関係を組み立てる
    ファクトリ(README次回候補(2)「`cloud_function_webhook.py`呼び出し側でInMemory/
    Firestoreを環境変数で切り替える配線」、フェーズ452で実コード化)。

    環境変数`AIRCON_PASHA_FIRESTORE_ENABLED`が`"1"`かつ`AIRCON_PASHA_GCP_PROJECT_NAME`が
    設定されている場合のみ、`firestore_line_webhook_event_id_adapter.
    FirestoreLineWebhookEventIdStore`を実`google.cloud.firestore.Client`で構築する
    (budget_cap_auto_disable.pyの`get_budget_cap_auto_disable_runtime_dependencies()`と
    同じ安全側設計)。実GCPプロジェクト自体が未作成(オーナー承認待ち、pending-approval.md
    参照)の現状ではいずれの環境変数も未設定のため、本番相当の呼び出しでも従来通り
    `InMemoryLineWebhookEventIdStore()`にフォールバックする(=本関数を
    `get_runtime_dependencies()`に組み込んでも承認前の実挙動自体は変化しない。既存の
    「`webhook_event_id_store`省略時はNoneでべき等性チェック自体をスキップする」挙動から
    「InMemory実装〈プロセス起動ごとにリセット〉でべき等性チェックは行う」挙動へ変わる点
    のみが差分であり、この変化自体はcourse-set-pasha等の既存ventureが`get_runtime_
    dependencies()`で他ストアに対して採っている方針〈未接続時もInMemory実装でAPIの形は
    満たす〉と揃える意味もある)。

    `google.cloud.firestore`は実際にFirestoreへ接続する場合のみ遅延importする
    (`RealBillingAccountProvider`の`google.cloud.billing_v1`遅延import方針と同じ思想、
    `google-cloud-firestore`未インストールの本実行環境でも本関数自体は呼び出し可能)。
    """
    if os.environ.get(FIRESTORE_ENABLED_ENV_VAR) == "1":
        project_name = os.environ.get(GCP_PROJECT_NAME_ENV_VAR, "")
        if project_name:
            from google.cloud import firestore  # 実利用時のみimport(上記docstring参照)
            from firestore_line_webhook_event_id_adapter import (
                FirestoreLineWebhookEventIdStore,
            )

            return FirestoreLineWebhookEventIdStore(
                firestore.Client(project=project_name)
            )
        _logger.warning(
            "%sが1だが%sが未設定のため、FirestoreLineWebhookEventIdStoreへの切り替えを"
            "スキップしInMemory実装にフォールバックした",
            FIRESTORE_ENABLED_ENV_VAR,
            GCP_PROJECT_NAME_ENV_VAR,
        )
    return InMemoryLineWebhookEventIdStore()


def get_user_profile_store_runtime_dependency() -> UserProfileStoreProtocol:
    """get_runtime_dependencies()が`profile_store`に渡す依存関係を組み立てるファクトリ
    (フェーズ452次回候補(2)「LINE/LLM/プロフィール/連携コード等の他の依存関係についても
    同種のInMemoryデフォルトを検討する」の実装、`get_line_webhook_event_id_store_runtime_
    dependency()`と同じ環境変数・安全側フォールバック設計をそのまま転用)。

    環境変数`AIRCON_PASHA_FIRESTORE_ENABLED`が`"1"`かつ`AIRCON_PASHA_GCP_PROJECT_NAME`が
    設定されている場合のみ、`firestore_user_profile_adapter.FirestoreUserProfileStore`を
    実`google.cloud.firestore.Client`で構築する。実GCPプロジェクト自体が未作成(オーナー
    承認待ち、pending-approval.md参照)の現状ではいずれの環境変数も未設定のため、本番相当の
    呼び出しでも従来通り`InMemoryUserProfileStore()`にフォールバックする(=本関数を
    `get_runtime_dependencies()`に組み込んでも承認前の実挙動自体は変化しない。既存の
    「`profile_store`省略時はNoneで連携・トライアル等のプロフィール依存処理自体をスキップ
    する」挙動から「InMemory実装〈プロセス起動ごとにリセット〉でプロフィール依存処理は
    行うが連携情報は永続化されない」挙動へ変わる点のみが差分)。

    `webhook_event_id_store`と同じFirestoreプロジェクト設定を共有する前提のため、
    専用の環境変数は設けず既存の`FIRESTORE_ENABLED_ENV_VAR`/`GCP_PROJECT_NAME_ENV_VAR`を
    再利用する(1つのGCPプロジェクトに`line_webhook_event_ids`・`user_profile`・
    `stripe_customer_index`の各コレクションを同居させる設計、firestore-security-rules-
    draft.mdの対象コレクション一覧と一致)。

    `google.cloud.firestore`は実際にFirestoreへ接続する場合のみ遅延importする
    (`get_line_webhook_event_id_store_runtime_dependency()`と同じ思想)。
    """
    if os.environ.get(FIRESTORE_ENABLED_ENV_VAR) == "1":
        project_name = os.environ.get(GCP_PROJECT_NAME_ENV_VAR, "")
        if project_name:
            from google.cloud import firestore  # 実利用時のみimport(上記docstring参照)
            from firestore_user_profile_adapter import FirestoreUserProfileStore

            return FirestoreUserProfileStore(firestore.Client(project=project_name))
        _logger.warning(
            "%sが1だが%sが未設定のため、FirestoreUserProfileStoreへの切り替えを"
            "スキップしInMemory実装にフォールバックした",
            FIRESTORE_ENABLED_ENV_VAR,
            GCP_PROJECT_NAME_ENV_VAR,
        )
    return InMemoryUserProfileStore()


# ---------------------------------------------------------------------------
# Webhook本体のイベント種別ディスパッチ
# (フェーズ111・112(follow/unfollow)・フェーズ113(message)で実装した3つのイベント処理
#  関数を、実際のWebhookリクエストの`events`配列から呼び分ける入口。フェーズ107設計時点の
#  「残課題」3点のうち最後まで残っていたもの。course-set-pasha/webhook-event-dispatch-design.md
#  の`dispatch_webhook_events()`と同じ位置づけだが、本ventureはtext-image束ね
#  (merge_text_and_photo_events()相当)を持たないため対応する処理は行わない。)
# ---------------------------------------------------------------------------

@dataclass
class DispatchResult:
    """dispatch_webhook_events()の結果。"""

    follow_results: list = field(default_factory=list)
    message_results: list = field(default_factory=list)
    unfollow_results: list = field(default_factory=list)
    postback_results: list = field(default_factory=list)
    ignored_types: list = field(default_factory=list)
    duplicate_webhook_event_ids: list = field(default_factory=list)
    enqueued_webhook_event_ids: list = field(default_factory=list)
    enqueue_fallback_webhook_event_ids: list = field(default_factory=list)


# ---------------------------------------------------------------------------
# dispatch_webhook_events()のFAQ/非FAQ振り分け前処理
# (process-memo-event-async-split-design.md「残課題・次回候補(2)」の実装、
#  course-set-pashaフェーズ372相当の翻案)
# ---------------------------------------------------------------------------

class TaskAlreadyExistsError(Exception):
    """同名タスクが既にキューに存在する場合に送出される(Cloud Tasks側の重複排除を模す)。
    course-set-pasha/prototype/cloud_function_webhook.pyの同名クラスと同じ構造。"""


class TaskQueueClient(Protocol):
    def create_task(self, task_name: str, payload: dict) -> None:
        """task_nameが既存であればTaskAlreadyExistsErrorを送出する想定。"""
        ...


class InMemoryTaskQueueClient:
    """検証用のインメモリCloud Tasksクライアント(course-set-pasha/line-reservation-aiの
    同名クラスと同じ構造、決定的タスク名による重複排除のみを模す)。"""

    def __init__(self) -> None:
        self.created: dict[str, dict] = {}

    def create_task(self, task_name: str, payload: dict) -> None:
        if task_name in self.created:
            raise TaskAlreadyExistsError(task_name)
        self.created[task_name] = payload


def make_memo_task_name(webhook_event_id: str) -> str:
    """webhookEventIdからCloud Tasksの決定的タスク名を導出する
    (course-set-pashaフェーズ372の`make_memo_task_name()`と同じ検証方針を
    タスク名プレフィックス`aircon-pasha-event-`で踏襲する)。"""
    if not webhook_event_id:
        raise ValueError("webhook_event_id must be a non-empty string")
    task_name = f"aircon-pasha-event-{webhook_event_id}"
    if len(task_name) > 500:
        raise ValueError("task_name exceeds Cloud Tasks 500-character limit")
    allowed = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_")
    if not set(task_name) <= allowed:
        raise ValueError(f"task_name contains characters unsupported by Cloud Tasks: {task_name!r}")
    return task_name


def is_sync_faq_memo_event(event: dict, profile_store: "UserProfileStoreProtocol") -> bool:
    """このmessageイベントが、process_message_event()内でLLM呼び出しを伴わずに完結する
    経路(同期reply継続が妥当な経路)に該当するかを判定する。

    process-memo-event-async-split-design.md「現状の分岐構造」節はprocess_memo_event()
    内部の経路1〜2のみを記述しており、dispatch_webhook_events()が実際に呼び出すのは
    その手前に位置するprocess_message_event()(user-account-linking-design.md 3節)で
    あることを見落としていた。process_message_event()はまず送信元user_idが連携済みかを
    判定し、未連携の場合は連携コード一致判定(LLM呼び出しを含まない)のみを行って終了する。
    本関数での判定を怠って未連携ユーザーのイベントを誤ってenqueueすると、
    process_memo_event_async()は`event["source"]["userId"]`しか参照せず連携コード解決
    (resolve_linking_code()、linking_storeへの書き込みを伴う)を一切行えないため、
    連携フロー自体が機能しなくなる(本関数はこの振り分け前処理の実装〈残課題(2)〉に
    着手する過程で新たに判明したギャップであり、design.mdの記述漏れとして本実装で
    是正する)。

    - message.type != "text" → True(process_message_event()が副作用なく素通りするだけの
      パスのため、enqueueする意味がない)。
    - user_idが未取得、または未連携(`profile_store.exists(user_id)`が偽)→ True
      (連携コード判定経路、LLM呼び出しを含まない)。
    - 連携済みで本文が「FAQ」または「Q1」〜「Q7」に一致する → True(経路1.5、owner_faq_
      router.py準拠)。
    - それ以外(連携済み・FAQ不一致の自由入力)→ False(経路1.6・2相当、非同期化の対象)。
    """
    message = event.get("message", {})
    if message.get("type") != "text":
        return True
    user_id = event.get("source", {}).get("userId")
    if not user_id or not profile_store.exists(user_id):
        return True
    text = message.get("text", "")
    return is_owner_faq_menu_trigger(text) or match_owner_faq_item_code(text) is not None


def dispatch_webhook_events(
    events: list[dict],
    *,
    reply_client: Optional[ReplyClient] = None,
    llm_call: Optional[LlmCallClient] = None,
    profile_store: Optional[UserProfileStoreProtocol] = None,
    linking_store: Optional[LinkingCodeStoreProtocol] = None,
    form_link_provider: Optional[ApplicationFormLinkProvider] = None,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    usage_counter: Optional[UsageCounterProtocol] = None,
    plan: Optional[str] = None,
    month: Optional[str] = None,
    now: Optional[datetime] = None,
    checkout_session_client: Optional[CheckoutSessionClient] = None,
    intent_classifier: Optional[ChatbotIntentClassifierProtocol] = None,
    escalation_push_client: Optional[LinePushClient] = None,
    webhook_event_id_store: Optional[LineWebhookEventIdStoreProtocol] = None,
    task_queue_client: Optional[TaskQueueClient] = None,
) -> DispatchResult:
    """署名検証済みのWebhookリクエストの`events`配列を、`event["type"]`ごとに
    `process_follow_event()`/`process_message_event()`/`process_unfollow_event()`/
    `process_postback_event()`へ振り分ける。

    - "follow": 1件ずつ`process_follow_event()`へ渡す。`reply_client`が未接続の場合は
      該当イベントを処理せず素通りする。
    - "message": 1件ずつ`process_message_event()`へ渡す(連携コード判定と施工メモ生成の
      両方を内包する入口、design 3節参照)。`reply_client`・`llm_call`・`profile_store`・
      `linking_store`・`now`のいずれかが未接続の場合は素通りする(連携済みか未連携かの
      判定自体に`profile_store`が必須のため、course-set-pashaと異なりmessageイベントの
      処理条件にlinking_store・profile_storeも含める)。`intent_classifier`・
      `escalation_push_client`はいずれも未接続時Noneのままprocess_message_event()経由で
      process_memo_event()へ素通しし(フェーズ260)、他の必須依存関係の有無判定には含めない
      (未接続でも意図分類を行わない既存フローとして動作するため)。
    - "unfollow": 1件ずつ`process_unfollow_event()`へ渡す(design 2節の通り契約情報の
      data store類は不要なため、他の種別と異なり`profile_store`未接続でも常に処理する。
      `profile_store`が接続されている場合のみ、フェーズ167で追加した`is_following`の
      更新を行う)。
    - "postback": 1件ずつ`process_postback_event()`へ渡す(checkout-initiation-flow-design.md
      2〜3節、payment-failure-dunning-design.md 5節)。`reply_client`・`profile_store`・
      `checkout_session_client`のいずれかが未接続の場合は素通りする(user_profile確認に
      profile_storeが必須、`action=start_checkout`のURL取得にcheckout_session_clientが
      必須のため)。`portal_link_provider`は`action=update_payment_method`側のみで使う値
      のため、未接続でも他のpostback処理自体は素通りしない(process_postback_event()内で
      フォールバック文言に切り替える)。
    - それ以外の種別(join等)は無視し、`ignored_types`に種別名のみ記録する。

    `webhook_event_id_store`(line-webhook-event-id-idempotency-design.md、省略時はNoneで
    従来通りべき等性チェックなし、既存呼び出し経路への後方互換措置): 各eventの
    `webhookEventId`が既に処理済みなら、種別を問わずハンドラを一切呼び出さず
    `duplicate_webhook_event_ids`に記録して以降の振り分け(follow/message/unfollow/postback
    への分類、ignored_typesへの記録)から除外する。`webhookEventId`が欠落している、または
    文字列でない場合はチェックをスキップし従来通り処理する(安全側に倒す)。記録
    (`mark_processed`)は各ハンドラ呼び出し「後」に行い、依存関係未接続で該当イベントが
    素通りされた場合(= 当該リストのループ自体に到達しない場合)は記録しない(未処理のまま
    処理済み扱いになる事故を避け、依存が接続された際に改めて処理できるようにする安全側の
    判断)。

    `task_queue_client`(省略時None、後方互換)はprocess-memo-event-async-split-design.md
    「採用方式」準拠。指定時、messageイベントを`is_sync_faq_memo_event()`で「同期継続
    (経路1.5のFAQ固定応答、または未連携ユーザーの連携コード判定)」と「非同期化対象
    (経路1.6・2、連携済みユーザーの自由入力)」に振り分け、後者のみ`task_queue_client.
    create_task()`でCloud Tasksへenqueueするのみに留め`process_message_event()`を呼び出さない
    (enqueueしたwebhookEventIdは`result.enqueued_webhook_event_ids`に記録する)。
    `webhookEventId`が欠落・非文字列でタスク名を導出できないイベントは、二重配信保護なしで
    無応答のまま放置するより安全側として従来通り同期処理する。`task_queue_client.
    create_task()`が`TaskAlreadyExistsError`以外の例外(クォータ超過・ネットワーク障害等の
    一時的エラー)を送出した場合も同期処理へフォールバックし`result.enqueue_fallback_
    webhook_event_ids`に記録する(enqueue-failure-partial-processing-safety-design.md、
    course-set-pashaフェーズ373相当)。未指定(`None`)時は全messageイベントを従来通り
    同期処理し、挙動を一切変えない。
    """
    result = DispatchResult()

    effective_events = []
    for event in events:
        webhook_event_id = event.get("webhookEventId")
        if (
            webhook_event_id_store is not None
            and isinstance(webhook_event_id, str)
            and webhook_event_id_store.has_processed(webhook_event_id, now=now)
        ):
            result.duplicate_webhook_event_ids.append(webhook_event_id)
            continue
        effective_events.append(event)

    for event in effective_events:
        event_type = event.get("type")
        if event_type not in ("follow", "message", "unfollow", "postback"):
            result.ignored_types.append(event_type or "unknown")

    def _mark_processed(processed_event: dict) -> None:
        webhook_event_id = processed_event.get("webhookEventId")
        if webhook_event_id_store is not None and isinstance(webhook_event_id, str):
            webhook_event_id_store.mark_processed(webhook_event_id, now=now)

    follow_events = [e for e in effective_events if e.get("type") == "follow"]
    if follow_events and reply_client is not None:
        for event in follow_events:
            result.follow_results.append(
                process_follow_event(
                    event,
                    reply_client,
                    form_link_provider=form_link_provider,
                    profile_store=profile_store,
                )
            )
            _mark_processed(event)

    message_events = [e for e in effective_events if e.get("type") == "message"]
    if (
        message_events
        and reply_client is not None
        and llm_call is not None
        and profile_store is not None
        and linking_store is not None
        and now is not None
    ):
        def _process_message_sync(event: dict) -> None:
            result.message_results.append(
                process_message_event(
                    event,
                    llm_call,
                    reply_client,
                    profile_store,
                    linking_store,
                    now,
                    usage_counter=usage_counter,
                    plan=plan,
                    month=month,
                    portal_link_provider=portal_link_provider,
                    intent_classifier=intent_classifier,
                    escalation_push_client=escalation_push_client,
                )
            )

        if task_queue_client is None:
            for event in message_events:
                _process_message_sync(event)
                _mark_processed(event)
        else:
            for event in message_events:
                if is_sync_faq_memo_event(event, profile_store):
                    _process_message_sync(event)
                    _mark_processed(event)
                    continue
                webhook_event_id = event.get("webhookEventId")
                if not isinstance(webhook_event_id, str) or not webhook_event_id:
                    _process_message_sync(event)
                    _mark_processed(event)
                    continue
                try:
                    task_queue_client.create_task(
                        make_memo_task_name(webhook_event_id), payload=event
                    )
                    result.enqueued_webhook_event_ids.append(webhook_event_id)
                except TaskAlreadyExistsError:
                    pass
                except Exception:
                    # enqueue-failure-partial-processing-safety-design.md準拠
                    # (course-set-pashaフェーズ373相当)。Cloud Tasks側の一時的エラーを
                    # そのまま伝播させると、本関数呼び出し元が例外送出となり、同一バッチ内で
                    # 既にreply送信済みの先行イベント(FAQ・未連携案内)が_mark_processed()
                    # 未到達のままLINE側のWebhook再送対象になりうる。replyTokenはこの時点で
                    # まだ有効な想定のため、enqueue失敗イベントは安全側としてその場で
                    # 同期処理にフォールバックする。
                    result.enqueue_fallback_webhook_event_ids.append(webhook_event_id)
                    # cloud-monitoring-alert-policy-design.md 7節(フェーズ385、
                    # course-set-pashaフェーズ376を横展開)準拠。顧客応答自体は後続の
                    # 同期フォールバックで吸収されるためseverityはWARNING。
                    _logger.warning(
                        "enqueue to task queue failed, falling back to sync processing",
                        extra={
                            "event": "enqueue_fallback_occurred",
                            "webhook_event_id": webhook_event_id,
                        },
                    )
                    _process_message_sync(event)
                _mark_processed(event)

    unfollow_events = [e for e in effective_events if e.get("type") == "unfollow"]
    for event in unfollow_events:
        result.unfollow_results.append(
            process_unfollow_event(event, profile_store=profile_store)
        )
        _mark_processed(event)

    postback_events = [e for e in effective_events if e.get("type") == "postback"]
    if (
        postback_events
        and reply_client is not None
        and profile_store is not None
        and checkout_session_client is not None
    ):
        for event in postback_events:
            result.postback_results.append(
                process_postback_event(
                    event,
                    checkout_session_client,
                    reply_client,
                    profile_store,
                    portal_link_provider=portal_link_provider,
                )
            )
            _mark_processed(event)

    return result


# ---------------------------------------------------------------------------
# 署名検証 + HTTPエントリポイント
# (webhook-http-entry-point-design.md フェーズ115。実HTTPリクエストの署名ヘッダ付き
#  JSONボディを受け取り、署名検証を通してからdispatch_webhook_events()へ渡す入口。)
# ---------------------------------------------------------------------------

def verify_line_signature(body: bytes, signature_header: Optional[str], channel_secret: str) -> bool:
    """X-Line-Signatureの検証(HMAC-SHA256 + Base64)。channel_secretの実際の値は
    LINE公式アカウント開設(オーナー承認待ち)後に得られるため、実際の検証はその後に行う。"""
    import base64
    import hashlib
    import hmac

    if not signature_header:
        return False
    computed = hmac.new(channel_secret.encode("utf-8"), body, hashlib.sha256).digest()
    computed_b64 = base64.b64encode(computed).decode("utf-8")
    return hmac.compare_digest(computed_b64, signature_header)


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
    reply_client: Optional[ReplyClient] = None,
    llm_call: Optional[LlmCallClient] = None,
    profile_store: Optional[UserProfileStoreProtocol] = None,
    linking_store: Optional[LinkingCodeStoreProtocol] = None,
    form_link_provider: Optional[ApplicationFormLinkProvider] = None,
    portal_link_provider: Optional[PortalLinkProvider] = None,
    usage_counter: Optional[UsageCounterProtocol] = None,
    plan: Optional[str] = None,
    month: Optional[str] = None,
    now: Optional[datetime] = None,
    checkout_session_client: Optional[CheckoutSessionClient] = None,
    webhook_event_id_store: Optional[LineWebhookEventIdStoreProtocol] = None,
    task_queue_client: Optional[TaskQueueClient] = None,
    enqueue_fallback_owner_push_client: Optional[LinePushClient] = None,
) -> WebhookReceiverResult:
    """署名検証済みのHTTPリクエストボディ(bytes)を`dispatch_webhook_events()`まで
    橋渡しする薄いエントリポイント(webhook-http-entry-point-design.md 2節)。
    `webhook_event_id_store`(省略時None、後方互換)はそのまま`dispatch_webhook_events()`
    へ橋渡しする(line-webhook-event-id-idempotency-design.md)。

    1. 署名不正時はJSONパース・dispatchのいずれも行わず401を返す。
    2. JSONとしてパースできないbodyは400(error="invalid_json")。
    3. "events"キーがlistでないbodyは400(error="missing_events")。
    4. 上記を通過したら`events`をdispatch_webhook_events()にそのまま委譲する。
    5. `task_queue_client`(省略時None、後方互換)はこれまで本関数から
       `dispatch_webhook_events()`へ橋渡しされていなかったギャップ(process-memo-event-
       async-split-design.md「残課題・次回候補(2)」実装時の見落とし)だったため、本フェーズ
       (enqueue-fallback-owner-notification-design.md aircon-pasha版)で併せて橋渡しする。
    6. dispatch結果の`enqueue_fallback_webhook_event_ids`が非空かつ
       `enqueue_fallback_owner_push_client`が指定されている場合は、
       enqueue-fallback-owner-notification-design.md(aircon-pasha版)に従いオーナーへ
       digest通知を1回送る(未指定時は何もしない既存の後方互換パターン)。
    """
    import json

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
        reply_client=reply_client,
        llm_call=llm_call,
        profile_store=profile_store,
        linking_store=linking_store,
        form_link_provider=form_link_provider,
        portal_link_provider=portal_link_provider,
        usage_counter=usage_counter,
        plan=plan,
        month=month,
        now=now,
        checkout_session_client=checkout_session_client,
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

    実LINE Messaging API・実LLM API・実連携コードストア接続は、いずれも実GCPプロジェクト
    作成・実LINE公式アカウント開設(オーナー承認待ち、pending-approval.md参照)後でなければ
    実クライアントを構築できないため、これらは依然`None`扱い(=辞書に含めない)のままと
    する(course-set-pashaのget_runtime_dependencies()と同じ設計)。
    dispatch_webhook_events()側は`reply_client`/`llm_call`等が`None`のときイベント処理を
    スキップする既存の安全側フォールバックを持つため、未接続のまま`main()`を呼び出しても
    例外にはならない。承認・実クレデンシャル取得後は、この関数の中身を実クライアントを
    返すように差し替えるだけで`main()`・`receive_webhook()`双方を変更せずに接続できる。

    `webhook_event_id_store`(フェーズ452)・`profile_store`(フェーズ453、本フェーズで追加)
    の2つは、`AIRCON_PASHA_FIRESTORE_ENABLED`+`AIRCON_PASHA_GCP_PROJECT_NAME`が未設定でも
    それぞれ`InMemoryLineWebhookEventIdStore()`/`InMemoryUserProfileStore()`を返す
    (実GCPプロジェクト未作成でも安全に呼び出せる)ため、他の依存関係のように全体を空の
    辞書で待つ必要がなく、常に辞書へ含める。
    """
    return {
        "webhook_event_id_store": get_line_webhook_event_id_store_runtime_dependency(),
        "profile_store": get_user_profile_store_runtime_dependency(),
    }


def main(request):
    """Cloud FunctionsのHTTPエントリポイント(`functions_framework`想定)。

    `functions_framework`が渡す`request`はFlaskの`Request`と同じインターフェース
    (`get_data()`・`headers.get(...)`)を持つため、本関数はそのインターフェースにのみ
    依存し`functions_framework`自体をインポートしない(ローカルでの単体テスト時は同じ
    インターフェースを持つ軽量なスタブで代替できる)。

    webhook-http-entry-point-design.md「残課題」で未着手のまま残っていた、実リクエスト
    オブジェクトからの`body`(`request.get_data()`)・署名ヘッダ
    (`request.headers.get("X-Line-Signature")`)取り出し配線をここで行い、
    `receive_webhook()`に委譲する(course-set-pashaのmain()と同じ設計)。`channel_secret`は
    環境変数`LINE_CHANNEL_SECRET`から取得する(実際の値の取得・保管方法自体は実デプロイ時の
    設計課題として別途残る)。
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
        """schema/validate_test_cases.pyのG1_basicフィクスチャ相当を返す固定スタブ。"""

        def generate(self, memo_text: str, retry_context: Optional[str] = None) -> dict:
            return {
                "status": "generated",
                "out_of_scope_message": None,
                "missing_fields_request": None,
                "completion_report": {
                    "body": "壁掛け型2.2kWのエアコンについて、フィルター・熱交換器・送風ファンまで分解洗浄いたしました。"
                            "カビ・ホコリの汚れは中程度でしたが、洗浄後はきれいな状態になっております。防カビコートも施工いたしました。",
                    "mentions_refrigerant_or_electrical": False,
                },
                "care_guide": {
                    "body": "フィルターは月1回程度を目安に、掃除機やご自身で水洗いいただくと効果的です。"
                            "次回の分解洗浄は来年同時期を目安にご検討ください。自己分解洗浄は内部の破損・感電等のリスクが"
                            "あるため、分解を伴う清掃は専門業者へのご依頼をおすすめします。",
                    "next_recommended_date_is_estimate": False,
                },
                "history_rows": [
                    {
                        "work_date": "2026-08-09",
                        "model_type_and_capacity": "壁掛け型2.2kW",
                        "dirt_condition": "カビ・ホコリ汚れ中程度",
                        "additional_treatment": "防カビコートあり",
                        "next_recommended_date": "来年同時期",
                    },
                ],
                "subscription_procedure_notice": None,
            }

    reply_client = InMemoryReplyClient()
    event = {
        "replyToken": "demo-reply-token",
        "message": {
            "type": "text",
            "text": "壁掛け型2.2kW、フィルター・熱交換器・送風ファンまで分解洗浄、カビ・ホコリ汚れ中程度、"
                    "防カビコート施工あり、次回推奨は来年同時期",
        },
    }
    result = process_memo_event(event, StubLlmClient(), reply_client)
    print(f"handled={result.handled} reply_sent={result.reply_sent}")
    print(result.reply_text)

    image_only_event = {"replyToken": "demo-reply-token-2", "message": {"type": "image"}}
    result2 = process_memo_event(image_only_event, StubLlmClient(), reply_client)
    print(f"\n[image-only event] handled={result2.handled}")

    follow_event = {
        "type": "follow",
        "replyToken": "demo-reply-token-3",
        "source": {"userId": "demo-user-1"},
    }
    follow_result = process_follow_event(follow_event, reply_client)
    print(f"\n[follow event] handled={follow_result.handled} reply_sent={follow_result.reply_sent}")

    unfollow_event = {"type": "unfollow", "source": {"userId": "demo-user-1"}}
    unfollow_result = process_unfollow_event(unfollow_event)
    print(f"[unfollow event] handled={unfollow_result.handled}")


if __name__ == "__main__":
    _demo()
