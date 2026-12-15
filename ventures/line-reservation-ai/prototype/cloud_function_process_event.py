#!/usr/bin/env python3
"""
webhook-async-processing-design.md / intent-to-flow-mapping.mdで設計した
「Cloud Function B: process_conversation_event」を初めて実行可能なコードに落とし込んだもの。

位置づけ:
- 実LLM呼び出しは、engine.pyのllm_callスタブをそのまま利用する(実API接続は
  pending-approval.md記載のAPIキー・課金承認待ち)。
- LINE Push Message APIの送信も、Cloud Function A(cloud_function_webhook.py)の
  `TaskQueueClient`プロトコルと同じ考え方で`LinePushClient`プロトコルとして
  差し替え可能にした。承認・LINE公式アカウント開設後は`InMemoryLinePushClient`を
  実際のLINE Messaging API SDKのクライアントに差し替えるだけで動作する設計。
- Cloud Tasksから1件デキューされたペイロード(Cloud Function Aがenqueueした
  LINEイベント)を受け取り、intent-to-flow-mapping.mdの対応表に従って
  ConversationFlowStateMachineのメソッドを呼び分ける、というAとBをつなぐ
  「配線」自体がこれまで未着手だったため、その部分を実装した。

実装範囲: intent-to-flow-mapping.mdの対応表のうち new_booking 系の3行
(曖昧な日時→候補提示、候補選択→hold、氏名/メニュー確定→confirm)に加え、
webhook-function-b-implementation.mdの残課題だった(1)escalation/faq intentの
顧客向け返信、(2)確定操作競合時の新しい空き枠の再提示を実装した。
- intent: "faq" かつ `faq_segments` が付与されている場合、faq-response-templates.mdの
  項目別テンプレートに従い項目ごとに1通ずつ送信する(resolved: trueは登録値をそのまま案内、
  resolved: falseは共通の保留文言)。json-schema-multi-intent-extension.mdの
  2026-08-02改訂により、厳守事項9aに基づく回答は複合質問(2項目以上)だけでなく
  単一項目でも`faq_segments`を1要素配列で付与する方針になったため、E10・E14前半のような
  単一項目9aケースも本ルートで自動返信されるようになった(faq-escalation-customer-reply-
  implementation.mdに記載していた「単一項目FAQは自動返信できない」制約は解消)。
- intent: "escalation" の場合、faq-response-templates.mdの「未登録・一部未入力の
  ケース(共通)」の保留文言を一次応答として即時送信する。
- 厳守事項9b(雑談、E6等)のように特定の店舗FAQ項目に基づかない`faq` intentは、
  `faq_segments`が`null`のままとなる設計のため、引き続きオーナーへの転送のみ
  (顧客への自動返信なし)を安全側フォールバックとして維持する。実LLMが
  上記の改訂ルールに従わずtopicなしで単一項目FAQを返した場合も同じ経路で
  安全側に倒れる。
- 確定操作自体が競合した場合(`provide_details()`がFalseを返す、booking-slot-manager-design.md
  参照)、初回の候補提示時に使った検索条件(`requested_date_range`/`time_of_day_preference`/
  メニュー所要時間)を`_search_context_by_user`にキャッシュしておき、`now`時点で再検索して
  新しい空き枠をその場で顧客へ再提示する(奪われた枠は`BookingSlotManager`側で既に
  埋まっているため自然に候補から除外される)。再検索しても候補が0件の場合は従来通り
  謝罪文言のみを送りオーナーの人手対応に委ねる。
- intent: "cancel" の場合、cancel-intent-handling-design.md準拠でConversationFlowStateMachine.
  cancel_booking()を呼び、会話のstage(candidates_presented/awaiting_details/confirmed/状態なし)に
  応じてBookingSlotManager側の枠解放・顧客への返信・オーナー通知(confirmed分のみ)を行う。
- intent: "change" の場合、change-intent-handling-design.md準拠でConversationFlowStateMachine.
  change_booking()を呼び、cancelと同じ分岐で旧枠を解放・confirmed分のみオーナー通知した後、
  同じLLM出力(requested_date_range/time_of_day_preference/menu)を使って_start_new_booking()と
  同じ新規候補検索・present_candidates()へそのまま接続し、同じ会話の中で新しい日時の予約フローを
  開始する(「変更 = 旧予約の解放 + 新規予約フローの開始」という設計)。

- reminder-scheduler-design.mdの残課題だった「確定後の顧客からの返信検知の配線」を実装した
  (customer-reply-detection-design.md参照)。confirmed状態の会話へメッセージが届いた事実を、
  内容を問わず`ConfirmedReplyRecorder`プロトコル経由で記録する(未指定時は何もしない)。

- owner-notification-channel-design.mdの残課題だった「EscalationConsolidator/
  NotificationLogAggregatorが返す通知を実際にオーナーへpushする配線」を実装した。
  これまで`consolidator.on_event()`の戻り値(即時通知すべきアクション一覧)は全ての呼び出し箇所で
  破棄されており、エスカレーション等が発生してもオーナーへの実送信は一切行われていなかった。
  `_notify_owner()`ヘルパーに集約し、escalation-notification-templates.md準拠の
  `format_escalation_notification()`(engine.py新規追加)で整形して`owner_user_id`へ`_send()`する。
  また、5分ウィンドウで貯まったまとめ通知(`EscalationConsolidator.flush_due_windows()`)を
  取り出してオーナーへpushする`flush_escalation_windows()`を新設した。これはCloud Scheduler等の
  定期実行トリガーから呼び出す想定(reminder_scheduler.pyの前日リマインド判定と同じ位置づけ)で、
  実際のCloud Scheduler設定自体は「アカウント作成」に該当するため引き続きオーナー承認待ち
  (呼び出しロジック自体は実クラウド接続なしで検証可能)。

- escalation-notification-templates.md「次のステップ候補」準拠。上記の残課題だった
  `ConversationFlowStateMachine`内部(engine.py)から発火するシステムイベント
  (booking_conflict/candidate_selection_unresolved/booking_cancelled/booking_change_started)の
  伝播を実装した。engine.pyはLINE Push等のI/Oを持たない純粋ロジック層のままとし、
  `select_slot_from_reply()`/`provide_details()`/`cancel_booking()`/`change_booking()`の
  戻り値に`owner_notify_actions`フィールドを追加(`provide_details()`は戻り値をbool単体から
  `ProvideDetailsResult`に変更)して、Flow側が既に呼び済みの`consolidator.on_event()`の
  戻り値をそのまま呼び出し側へ運ぶ設計とした。Cloud Function B側は新設の
  `_dispatch_flow_notify_actions()`でこれを受け取りpushする(`_notify_owner()`と異なり
  `consolidator.on_event()`を再度呼ばない。二重に呼ぶとウィンドウ状態が二重更新されるため)。
"""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable, Optional, Protocol

sys.path.insert(0, str(Path(__file__).parent))

_logger = logging.getLogger(__name__)

from blocked_but_billing_owner_email_notification import (  # noqa: E402
    clear_blocked_but_billing_owner_notified_at,
)
from store_deletion_candidate import (  # noqa: E402
    clear_store_deletion_confirmation_unreachable_at,
)
from owner_faq_router import (  # noqa: E402
    is_owner_faq_menu_trigger,
    match_owner_faq_item_code,
    render_owner_faq_answer_message,
    render_owner_faq_menu_message,
)
from launch_announcement_draft import (  # noqa: E402
    FRIEND_ADD_URL_PLACEHOLDER,
    is_launch_announcement_trigger,
    render_launch_announcement_pop,
    render_launch_announcement_sns,
)
from engine import (  # noqa: E402
    AvailabilitySearcher,
    BookingSlotManager,
    CONVERSATION_IDLE_TIMEOUT,
    ConversationFlowStateMachine,
    EscalationConsolidator,
    NotificationLogAggregator,
    _Candidate,
    LINE_TEXT_MESSAGE_MAX_UTF16_UNITS,
    _slot_key_from_string,
    _slot_key_to_string,
    LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD,
    check_soft_length_threshold_for_monitoring,
    count_utf16_code_units,
    format_candidates_message,
    format_cancel_confirmed_message,
    format_cancel_not_found_message,
    format_cancel_pending_message,
    format_change_not_found_message,
    format_change_started_message,
    format_confirmation_message,
    format_escalation_digest_message,
    format_escalation_notification,
    format_faq_address_message,
    is_escalation_event_owner_notable,
    format_faq_hours_message,
    format_faq_hours_message_weekly,
    format_faq_menu_message,
    format_faq_parking_message,
    format_faq_parking_unavailable_message,
    format_faq_payment_message,
    format_faq_unregistered_message,
    format_first_booking_self_check_message,
    format_hold_message,
    format_monthly_booking_limit_notice_message,
    label_from_slot_key,
    process_llm_output,
    resolve_candidate_selection,
    search_candidates_from_llm_output,
)


# ---------------------------------------------------------------------------
# LINE Push Message APIクライアントのプロトコル(実クライアントとInMemory版の共通インターフェース)
# ---------------------------------------------------------------------------

class LinePushDeliveryError(Exception):
    """api-call-failure-handling.md「方針2」準拠。send_message()が5xx・レート制限429・
    ネットワーク断等、送信自体の失敗(応答は届いたが中身が不正、ではなく呼び出しそのものの失敗)を
    表現するために送出する想定の例外。実クライアントに差し替える際は、line-bot-sdk等が送出する
    APIエラーをこの例外に変換して送出する(またはこの例外のサブクラスにする)ことで、
    ConversationEventProcessor._send()側のリトライ・オーナー通知ロジックをそのまま流用できる。
    """


class LinePushBlockedError(LinePushDeliveryError):
    """reminder-blocked-delivery-owner-signal-design.md準拠。LINEのブロック・未フォロー
    (「the user hasn't added the LINE Official Account as a friend」等)を理由とした
    配信不能を表す。5xx・レート制限等の一時的な失敗(基底クラスLinePushDeliveryError)とは異なり
    顧客が能動的に関係を断っている限り解消しないため、cloud_function_send_reminders.pyの
    send_reminders()はこれを区別して捕捉し、無断キャンセルリスクの早期シグナルとして
    オーナーへ一次通知する。LinePushDeliveryErrorのサブクラスのため、区別しない既存の
    `except LinePushDeliveryError`箇所(ConversationEventProcessor._send()等)の挙動は
    変わらない。"""


class LinePushClient(Protocol):
    def send_message(self, user_id: str, text: str) -> None:
        """送信に失敗した場合はLinePushDeliveryErrorを送出する想定。"""
        ...


class InMemoryLinePushClient:
    """LINE Messaging APIのpush送信を模した検証用クライアント。
    GCPプロジェクト作成・LINE公式アカウント開設後は、実際のline-bot-sdk等のクライアントに
    差し替えるだけで動作させられる設計。
    """

    def __init__(self) -> None:
        self.sent: list[tuple[str, str]] = []

    def send_message(self, user_id: str, text: str) -> None:
        self.sent.append((user_id, text))


class ConfirmedReplyRecorder(Protocol):
    def record(self, user_id: str, now: datetime) -> None:
        ...


class InMemoryConfirmedReplyRecorder:
    """customer-reply-detection-design.md準拠。confirmed状態の会話にメッセージが届いた
    事実を記録する検証用クライアント。実装時はFirestoreのconversationドキュメントの
    `customerRepliedAt`フィールドを`now`で更新する処理に差し替えるだけで動作する設計。
    """

    def __init__(self) -> None:
        self.recorded: list[tuple[str, datetime]] = []

    def record(self, user_id: str, now: datetime) -> None:
        self.recorded.append((user_id, now))


class OwnerFollowStatusStoreProtocol(Protocol):
    """blocked-but-billing-detection-design.md 1節準拠。オーナー自身の店舗公式アカウント
    ブロック状態(`ownerIsFollowing`)を書き込むための最小インターフェース。
    blocked-but-billing-owner-email-notification-design.md 5節「クリア配線」
    (フェーズ続き178)対応で、`blocked_but_billing_owner_notified_at`の読み書きも
    あわせて要求するよう拡張した。suspension-reason-new-booking-block-design.md準拠で
    `get_suspension_reason`もあわせて要求するよう拡張した(新規予約受付停止の判定用)。
    `store_profile_store.StoreProfileStoreProtocol`(ひいては`InMemoryStoreProfileStore`)は
    いずれのメソッドも既に持つため、構造的に(duck typing)本Protocolを満たす。
    """

    def set_owner_is_following(self, store_id: str, is_following: bool) -> None:
        ...

    def get_blocked_but_billing_owner_notified_at(self, store_id: str) -> Optional[str]:
        ...

    def set_blocked_but_billing_owner_notified_at(
        self, store_id: str, value: Optional[str]
    ) -> None:
        ...

    def get_suspension_reason(self, store_id: str) -> Optional[str]:
        ...


class StoreNameProviderProtocol(Protocol):
    """follow-unfollow-event-handling-design.md 2節準拠。ウェルカムメッセージへの店舗名
    差し込み用に、`stores/{storeId}`ドキュメントの`businessName`(store-settings-save-
    flow-design.md 9節)を取得するための最小インターフェース。aircon-pashaの
    `ApplicationFormLinkProvider`と同じ「未接続・未設定時は安全側のフォールバック
    (プレースホルダの代わりに店舗名なしの共通文言)を返す」設計方針を踏襲する。
    """

    def get_business_name(self, store_id: str) -> str:
        """未設定・取得失敗時は空文字列を返す契約とする(店舗名なし文言へのフォールバック)。"""
        ...


class InMemoryStoreNameProvider:
    """固定の店舗名(または未設定を表す空文字列)を返す検証用スタブ。"""

    def __init__(self, business_name: str = "") -> None:
        self._business_name = business_name

    def get_business_name(self, store_id: str) -> str:
        return self._business_name


class RegionNameProviderProtocol(Protocol):
    """launch-announcement-draft-design.md 7節・9節準拠。SNS告知文の地域タグ差し込み用に、
    `stores/{storeId}`ドキュメントの任意項目「地域名」(owner-settings-wireframe.md
    「営業情報設定ページ」)を取得するための最小インターフェース。StoreNameProviderProtocol
    と対称の設計(未設定・取得失敗時は空文字列を返す安全側フォールバック)。
    """

    def get_region_name(self, store_id: str) -> str:
        """未設定・取得失敗時は空文字列を返す契約とする(地域タグなしへのフォールバック)。"""
        ...


class InMemoryRegionNameProvider:
    """固定の地域名(または未設定を表す空文字列)を返す検証用スタブ。"""

    def __init__(self, region_name: str = "") -> None:
        self._region_name = region_name

    def get_region_name(self, store_id: str) -> str:
        return self._region_name


class ConversationStateStoreProtocol(Protocol):
    """conversation-state-wiring-design.md準拠。firestore-data-model.md 3節
    `stores/{storeId}/conversations/{sessionId}`ドキュメント1件分のget/set/deleteのみを
    要求する最小インターフェース。`ConversationFlowStateMachine.export_state_for_persistence()`/
    `import_state_from_persistence()`(conversation-state-persistence-design.md、フェーズ続き188)が
    変換するplain dictをそのまま読み書きする想定で、Firestoreクエリ等の高度な操作は含めない
    (`OwnerFollowStatusStoreProtocol`と同じ「実クライアントとInMemory版の共通インターフェース」
    という位置づけ)。
    """

    def get(self, store_id: str, user_id: str) -> Optional[dict]:
        """該当するドキュメントが無ければNoneを返す(初回会話・アイドル失効後の再会話等)。"""
        ...

    def set(self, store_id: str, user_id: str, data: dict) -> None:
        ...

    def delete(self, store_id: str, user_id: str) -> None:
        """cancel_booking()/change_booking()が`_states`からエントリを削除した結果、
        `export_state_for_persistence()`がNoneを返す場合に呼ばれる想定
        (firestore-data-model.md 3節の「会話状態自体を削除する」運用に対応)。
        既に存在しないドキュメントに対して呼ばれても例外を送出しない(冪等)。
        """
        ...


class InMemoryConversationStateStore:
    """conversation-state-wiring-design.md準拠。Firestoreの
    `stores/{storeId}/conversations/{sessionId}`ドキュメントを模した検証用ストア。
    実装時は実Firestoreクライアントの`get()`/`set()`/`delete()`呼び出しに差し替えるだけで
    動作する設計(`InMemoryLinePushClient`等と同じ位置づけ)。
    """

    def __init__(self) -> None:
        self._docs: dict[tuple[str, str], dict] = {}

    def get(self, store_id: str, user_id: str) -> Optional[dict]:
        return self._docs.get((store_id, user_id))

    def set(self, store_id: str, user_id: str, data: dict) -> None:
        self._docs[(store_id, user_id)] = data

    def delete(self, store_id: str, user_id: str) -> None:
        self._docs.pop((store_id, user_id), None)


# ---------------------------------------------------------------------------
# 顧客への案内文言(未実装の聞き直しパターン向けの暫定文言)
# ---------------------------------------------------------------------------

REASK_DATE_RANGE_MESSAGE = (
    "当店: ご希望の日時をもう少し詳しく教えていただけますか?"
    "(例:「来週土曜の午後」「8/9の午前中」)"
)
# change-intent-handling-design.md「残る課題」準拠。change後の新規候補検索が0件だった場合、
# 単純なREASK_DATE_RANGE_MESSAGEだけでは「以前の予約は既に取り消し済みである」ことを
# 顧客が失念しうるため、change専用に出し分ける。
CHANGE_NO_CANDIDATES_MESSAGE = (
    "当店: 大変申し訳ございません、ご希望の期間に日時変更後の空きが見つかりませんでした。"
    "以前のご予約は取り消し済みですので、改めてご希望の日時を教えていただけますか?"
    "(例:「来週土曜の午後」「8/9の午前中」)"
)
REASK_NAME_MENU_MESSAGE = "当店: お名前とご希望のメニューを教えていただけますか?"
# menu-unmentioned-vs-unregistered-design.md準拠。新規予約開始ターンでメニューが
# 未言及(LLM出力のmenuがNone)の場合に、検索前に聞き返す文言。
REASK_MENU_MESSAGE = "当店: ご希望のメニューを教えていただけますか?"
# menu-unmentioned-vs-unregistered-design.md「既知の限界・今回のスコープ外」準拠。change経由で
# _start_new_booking()に入りメニュー未言及だった場合、CHANGE_NO_CANDIDATES_MESSAGEと同様に
# 「以前のご予約は取り消し済み」である旨を含めないと顧客が失念しうるため専用文言を用意する。
CHANGE_REASK_MENU_MESSAGE = (
    "当店: 日時変更を承りました(以前のご予約は取り消し済みです)。"
    "変更後のご希望のメニューを教えていただけますか?"
)
BOOKING_CONFLICT_MESSAGE = (
    "当店: 大変申し訳ございません、ちょうど別のお客様のご予約と重なってしまいました。"
    "担当より改めて空き状況をご案内いたしますので少々お待ちください。"
)
BOOKING_CONFLICT_RETRY_MESSAGE = (
    "当店: 大変申し訳ございません、ちょうど別のお客様のご予約と重なってしまいました。"
    "改めて空いているお時間をご案内しますので、よろしければ番号でお選びください。"
)
# suspension-reason-new-booking-block-design.md準拠。owner-settings-wireframe.md「4節への
# suspension_reason分岐の反映」の対応表(新規予約受付: 停止)3値と、subscription-cancellation-
# flow-design.md 2節が追加した`cancelled`(休止モードと同じ「新規予約受付停止」扱い)。
# `payment_failed`(猶予期間中)は同表で新規予約受付「継続」のためここには含めない。
SUSPENSION_REASONS_BLOCKING_NEW_BOOKING = frozenset(
    {"trial_unselected", "payment_suspended", "cancelled"}
)
SUSPENDED_NEW_BOOKING_MESSAGE = (
    "当店: 大変申し訳ございません、現在新規のご予約受付を一時的に停止しております。"
    "恐れ入りますが、ご予約に関しては店舗まで直接お問い合わせくださいますようお願いいたします。"
)


@dataclass
class DispatchResult:
    action: str
    # "candidates_presented" | "held" | "confirmed" | "booking_conflict" |
    # "reask" | "forwarded_to_owner" | "cancelled" | "escalation_replied" |
    # "new_booking_blocked_suspended"
    detail: str = ""


@dataclass
class FollowProcessResult:
    reply_sent: bool


@dataclass
class UnfollowProcessResult:
    handled: bool


# follow-unfollow-event-handling-design.md 2節準拠。フォロー時点ではオーナー/顧客の
# 判別ができないため、どちらが読んでも違和感のない共通の固定文言を送る。
FOLLOW_WELCOME_MESSAGE_BODY = (
    "こちらのLINE公式アカウントでは、空き時間の確認から予約の確定・前日リマインドまで、"
    "トークだけで完結します。\n"
    "\n"
    "ご希望の日時やメニューを、そのままメッセージで送ってください。\n"
    "(例:「今週土曜の午後に予約したいです」)\n"
    "\n"
    "営業日・アクセス・お支払い方法などのご質問もこちらでお答えします。"
)

# 店舗名が取得できない場合の冒頭文言(従来のFOLLOW_WELCOME_MESSAGE相当)。
_FOLLOW_WELCOME_GREETING_WITHOUT_NAME = "ご登録ありがとうございます!"

# launch-announcement-draft-design.md 3節準拠。店舗名(StoreNameProviderProtocol)が
# 未登録(空文字列)の状態で「告知文」コマンドを受け取った場合の案内文言。
# design 3節が想定する「オンボーディング未完了状態での誤生成を自然に防げる」を
# 実現するため、実際のPOP/SNS下書き生成は行わずここで案内を返す。
_LAUNCH_ANNOUNCEMENT_MISSING_STORE_NAME_MESSAGE = (
    "告知文の下書きを作成するには、まず「営業情報設定」ページで店舗名の登録が必要です。"
    "登録後にもう一度「告知文」と送信してください。"
)


def format_follow_welcome_message(business_name: str = "") -> str:
    """follow-unfollow-event-handling-design.md 2節「店舗名差し込み版ウェルカムメッセージ」
    準拠。`business_name`が空文字列(店舗設定未保存・StoreNameProviderProtocol未接続時の
    安全側フォールバック)の場合は従来通りの店舗名なし共通文言を返す。"""
    greeting = (
        f"{business_name}にご登録ありがとうございます!"
        if business_name
        else _FOLLOW_WELCOME_GREETING_WITHOUT_NAME
    )
    return f"{greeting}\n\n{FOLLOW_WELCOME_MESSAGE_BODY}"


def resolve_menu_duration(menu_name: Optional[str], menu_durations: dict) -> Optional[int]:
    """店舗設定のメニュー別所要時間から検索用の分数を引く。未登録メニューはNoneを返し、
    呼び出し側はオーナーへのエスカレーションに倒す(owner-settings-wireframe.mdの
    メニュー登録漏れに相当する状況のため、安全側で人間に引き継ぐ)。

    menu-unmentioned-vs-unregistered-design.md準拠。`menu_name`が未言及(None・空文字列)の
    ケースと、言及されたが店舗未登録のケースは呼び出し側(_start_new_booking())で区別しており、
    未言及の場合はこの関数を呼ばずに聞き返しへ倒す。この関数がNoneを返しうるのは主に
    「言及されたが未登録」の場合のみだが、menu_name未指定で呼ばれた場合も後方互換のため
    従来通りNoneを返す。
    """
    if not menu_name:
        return None
    return menu_durations.get(menu_name)


class ConversationEventProcessor:
    """Cloud Function Bの本体。1店舗分の会話処理をまとめて保持する。

    user_idごとの会話状態自体はConversationFlowStateMachineが保持するが、
    「直近提示した候補一覧」「holdした枠のラベル」はBが顧客への案内文言(hold時の
    候補ラベル・confirm時の予約内容ラベル)を組み立てるためだけに必要で、
    ConversationFlowStateMachine自体の責務(hold/confirm可否の判定)には不要なため、
    Flow内部状態には追加せずこちらでキャッシュする(実装ではFirestoreの
    会話状態ドキュメントに含める想定、firestore-data-model.md参照)。

    conversation-state-wiring-design.md(フェーズ続き189)準拠。`conversation_state_store`を
    渡すと、`process()`冒頭で該当ユーザーの永続化済み会話状態を`ConversationFlowStateMachine`へ
    hydrateし、処理完了後にdehydrateして書き戻す(HTTP起動のCloud Functionsインスタンスが
    ウォームスタートを保証されないため、`flow`自体は毎回新規構築される前提の設計、同md 2節参照)。
    未指定(None)の場合は従来通りhydrate/dehydrateを行わず、呼び出し元が保持し続ける`flow`
    インスタンスの内部状態(オンメモリ)だけに依存する(既存呼び出し元・テストへの後方互換)。

    processor-cache-persistence-design.md(フェーズ続き190)準拠。上記の`_candidates_by_user`等
    このクラス自身が持つuser_idごとのローカルキャッシュ(`_held_label_by_user`・
    `_search_context_by_user`・`_pending_new_booking_context_by_user`も同様)も、
    `conversation_state_store`が設定されていれば`_states`と同じドキュメントの
    `processorCache`キーへhydrate/dehydrateされる(conversation-state-wiring-design.md 4節の
    残課題への対応、対応方針(b)を採用)。
    """

    def __init__(
        self,
        *,
        flow: ConversationFlowStateMachine,
        searcher: AvailabilitySearcher,
        booking_slots: BookingSlotManager,
        consolidator: EscalationConsolidator,
        logs: NotificationLogAggregator,
        push_client: LinePushClient,
        store_id: str,
        menu_durations: dict,
        store_faq_info: Optional[dict] = None,
        confirmed_reply_recorder: Optional[ConfirmedReplyRecorder] = None,
        owner_user_id: Optional[str] = None,
        store_profile: Optional[OwnerFollowStatusStoreProtocol] = None,
        conversation_state_store: Optional[ConversationStateStoreProtocol] = None,
        store_name_provider: Optional[StoreNameProviderProtocol] = None,
        region_name_provider: Optional[RegionNameProviderProtocol] = None,
        friend_add_url: Optional[str] = None,
    ) -> None:
        self._flow = flow
        self._searcher = searcher
        self._booking_slots = booking_slots
        self._consolidator = consolidator
        self._logs = logs
        self._push = push_client
        self._store_id = store_id
        self._menu_durations = menu_durations
        # customer-reply-detection-design.md準拠。未指定(None)の場合は何もしない。
        self._confirmed_reply_recorder = confirmed_reply_recorder
        # owner-notification-channel-design.md準拠。オーナー自身のLINE userId
        # (onboarding-guide.mdステップ4のテストメッセージ経由で取得する想定)。
        # 未設定(オンボーディング未完了等)の場合はオーナー宛の直接送信を静かにスキップする。
        self._owner_user_id = owner_user_id
        # blocked-but-billing-detection-design.md 1節準拠。未指定(None)の場合は
        # `owner_is_following`の更新を行わない(customer-reply-detection-design.mdの
        # confirmed_reply_recorderと同じ「未指定時は何もしない」後方互換パターン)。
        self._store_profile = store_profile
        # conversation-state-wiring-design.md(フェーズ続き189)準拠。未指定(None)の場合は
        # hydrate/dehydrateを行わない(上記docstring参照、既存呼び出し元への後方互換)。
        self._conversation_state_store = conversation_state_store
        # follow-unfollow-event-handling-design.md 2節準拠。ウェルカムメッセージへの店舗名
        # 差し込み用(未指定(None)の場合は店舗名なしの共通文言のまま、aircon-pashaの
        # form_link_providerと同じ「未接続時は安全側フォールバック」パターン)。
        self._store_name_provider = store_name_provider
        # launch-announcement-draft-design.md 7節・9節準拠。SNS告知文への地域タグ差し込み用
        # (未指定(None)の場合は地域タグなしのまま、store_name_providerと同じ「未接続時は
        # 安全側フォールバック」パターン)。
        self._region_name_provider = region_name_provider
        # launch-announcement-draft-design.md 4.1節準拠。未指定(None)の場合は
        # FRIEND_ADD_URL_PLACEHOLDER(実LINE公式アカウント開設後に確定)をそのまま
        # 差し込む(kura-pashaのOWNER_LINE_USER_ID_PLACEHOLDER等と同じプレースホルダパターン)。
        self._friend_add_url = friend_add_url or FRIEND_ADD_URL_PLACEHOLDER
        # 店舗FAQ情報(owner-settings-wireframe.mdの「店舗FAQ情報」入力欄に対応)。
        # 例: {"address": "○○駅から徒歩5分", "parking": {"available": True, "capacity": "3"},
        #      "payment_methods": ["現金", "クレジットカード"]}
        # 未登録の項目はキー自体を省略してよい(その場合topic該当時もresolved扱いにしない)。
        self._store_faq_info = store_faq_info or {}
        self._candidates_by_user: dict[str, list] = {}
        self._held_label_by_user: dict[str, str] = {}
        # 直近の空き枠検索に使ったLLM出力とメニュー所要時間。確定操作競合時
        # (_represent_candidates_after_conflict)に同じ条件で再検索するために保持する。
        self._search_context_by_user: dict[str, tuple[dict, int]] = {}
        # candidate-selection-details-suspension-recheck-design.md準拠。当該候補提示が
        # change_context=True(change経由、旧予約を既に解放済み)で始まったかどうかを
        # _search_context_by_userと同じタイミングで記録する。_handle_candidate_selection()/
        # _handle_details()が候補提示後・確定前のsuspension_reason再チェックをスキップして
        # よいかどうかの判定に使う(change経由なら_start_new_booking()と同様スキップし続ける)。
        # 未記録(キー無し)の場合はFalse扱い(=再チェックする、安全側デフォルト)。
        self._change_context_by_user: dict[str, bool] = {}
        # menu-unmentioned-vs-unregistered-design.md準拠。新規予約開始ターンでメニューが
        # 未言及だったためREASK_MENU_MESSAGEで聞き返した際の、その時点のLLM出力(日時範囲等)。
        # stageはNoneのままのため次ターンも_start_new_booking()に落ちてくる。そこで
        # requested_date_range/time_of_day_preferenceのうち今回の出力に無い項目だけを
        # ここから補って引き継ぐ(_carried_over_menu()と対称の設計)。
        # pending-new-booking-context-ttl-design.md準拠。値は(output, set_at)のタプルで、
        # set_atはこのエントリを書き込んだ時点のnow。_merge_pending_new_booking_context()で
        # CONVERSATION_IDLE_TIMEOUT(30分)以上経過していれば期限切れとして破棄する
        # (present_candidates()未実行のためこのユーザーは_flow._statesにエントリを
        # 持たず、engine.py側のrelease_idle_conversations()では救えないケース)。
        self._pending_new_booking_context_by_user: dict[str, tuple[dict, datetime]] = {}
        # escalation-digest-flush-trigger-design.md準拠。Webhook便乗トリガー
        # (maybe_run_escalation_flush())の前回実行時刻。
        self._last_escalation_flush_at: Optional[datetime] = None

    def _send(self, user_id: str, text: str, now: datetime) -> None:
        """LINE Push Message API送信のラッパー。api-call-failure-handling.md「方針2」準拠。

        この時点で呼び出し元の`ConversationFlowStateMachine`/`BookingSlotManager`の状態遷移
        (hold/confirm等)は既に成功しているため、送信失敗時にタスク全体を失敗させて
        Cloud Tasksに再実行させると状態変更処理が二重に走ってしまう(二重予約防止ロジック・
        通知ログ集計の二重カウントを招く)。そのため送信失敗はここで完結させ、例外を外へは
        伝播させない。「LINE送信部分のみ」を対象にした即時1回のみのリトライに留め、それでも
        失敗すれば`system_event_counts`の`line_push_failed`として記録した上でオーナーへ
        即時通知する(顧客への配信自体はここで諦める)。
        """
        for _attempt in range(2):
            try:
                self._push.send_message(user_id, text)
                return
            except LinePushDeliveryError:
                continue
        event = {"needs_owner_check": True, "escalation_reason": "line_push_failed"}
        self._logs.record(user_id, event, now)
        if user_id == self._owner_user_id:
            # オーナー自身への送信が失敗した場合、これ以上オーナーへpushで通知しようがないため
            # 集約状態の記録のみ行い実送信は諦める(_notify_owner()を呼ぶと再度_send()を
            # 呼び出し同じ送信先への無限再帰になるため、ここでは直接on_event()に留める)。
            self._consolidator.on_event(user_id, event, now)
            return
        self._notify_owner(user_id, event, now)

    def _maybe_render_owner_faq_reply(self, reply_text: str) -> Optional[tuple[str, str, str]]:
        """owner-faq-routing-design.md準拠。reply_textが「FAQ」トリガーまたは
        「Q1」〜「Q7」に一致すれば(送信本文, DispatchResult.action, detail)を返す。
        一致しなければNone(呼び出し元は通常のLLM解釈フローへそのまま進める)。
        """
        if is_owner_faq_menu_trigger(reply_text):
            return render_owner_faq_menu_message(), "owner_faq_menu", ""
        code = match_owner_faq_item_code(reply_text)
        if code is not None:
            return render_owner_faq_answer_message(code), "owner_faq_answer", code
        return None

    def _maybe_render_launch_announcement_reply(
        self, reply_text: str, tone: str
    ) -> Optional[tuple[str, str, str]]:
        """launch-announcement-draft-design.md 3節準拠。reply_textが「告知文」
        トリガーに一致すれば(送信本文, DispatchResult.action, detail)を返す。
        一致しなければNone(呼び出し元は通常のLLM解釈フローへそのまま進める)。

        店舗名(StoreNameProviderProtocol)が未登録(空文字列)の場合は、design 3節
        「オンボーディング未完了状態での誤生成を自然に防げる」の通り実際の下書き生成は
        行わず_LAUNCH_ANNOUNCEMENT_MISSING_STORE_NAME_MESSAGEを返す。friend_add_url
        未設定時はFRIEND_ADD_URL_PLACEHOLDERをそのまま差し込む(design 2節「QRコード
        画像自体の生成・添付は対象外」と同じく、プレースホルダのまま送ることを許容する
        暫定仕様)。地域名(RegionNameProviderProtocol)が未接続・未設定(空文字列)の
        場合はdesign 9節の通りSNS告知文に地域タグを含めない(design 7節準拠の配線)。
        owner_faq_router.pyと同じくLLM呼び出し・LINE送信は持たない純粋関数構成
        (呼び出し元の_process_message_event()がI/O(_send())を担う)。
        """
        if not is_launch_announcement_trigger(reply_text):
            return None
        business_name = ""
        if self._store_name_provider is not None:
            business_name = self._store_name_provider.get_business_name(self._store_id) or ""
        if not business_name:
            return _LAUNCH_ANNOUNCEMENT_MISSING_STORE_NAME_MESSAGE, "launch_announcement_missing_store_name", ""
        region_name = ""
        if self._region_name_provider is not None:
            region_name = self._region_name_provider.get_region_name(self._store_id) or ""
        pop = render_launch_announcement_pop(business_name, self._friend_add_url, tone)
        sns = render_launch_announcement_sns(
            business_name, self._friend_add_url, tone, region_name=region_name
        )
        message = f"【店頭POP文言】\n\n{pop}\n\n【SNS告知文】\n\n{sns}"
        return message, "launch_announcement", ""

    def _notify_owner(
        self, user_id: str, output: dict, now: datetime, reply_text: Optional[str] = None
    ) -> None:
        """owner-notification-channel-design.md準拠。EscalationConsolidator.on_event()を呼び、
        返ってきた即時通知アクション(("immediate"|"immediate_refire", event))があれば
        format_escalation_notification()で整形して`owner_user_id`へ実際にpushする。
        ウィンドウ内に貯まった分(まとめ通知)はここでは送らず、flush_escalation_windows()の
        領分とする。owner_user_id未設定時は集約状態の記録のみ行い、送信は静かにスキップする
        (first-booking-self-check-notification-design.md等と同じ安全側フォールバック)。

        このメソッドはLLM構造化出力(=Cloud Function B自身がintentを判定したイベント)向け。
        `ConversationFlowStateMachine`のメソッド(select_slot_from_reply/provide_details/
        cancel_booking/change_booking)が内部で発火するシステムイベント(booking_conflict等)は
        Flow側が既にconsolidator.on_event()を呼び済みで戻り値(owner_notify_actions)として
        返してくるため、ここではなく`_dispatch_flow_notify_actions()`を使う
        (on_event()を二重に呼ぶとEscalationConsolidatorのウィンドウ状態が二重更新されてしまうため)。

        reply_textはこのイベントの元になった顧客の生メッセージ本文(process()のevent.message.text)。
        escalation-notification-templates.md「次のステップ候補」の会話要約フィールド検討の結論により、
        LLMに要約させず生のメッセージ本文をそのまま「内容」欄に引用する
        (engine.py _escalation_detail_text()参照)。cancel_not_found/change_not_found/
        unregistered_menuのようにこのメソッドが合成したイベント向けにも同じreply_textを渡してよい
        (顧客の直近メッセージという点は変わらないため)。
        """
        actions = self._consolidator.on_event(user_id, output, now)
        customer_label = f"{output.get('name')}様" if output.get("name") else "お客様"
        self._dispatch_notify_actions(actions, customer_label, now, reply_text)

    def _dispatch_flow_notify_actions(self, actions: list, now: datetime) -> None:
        """escalation-notification-templates.md「次のステップ候補」準拠。
        `ConversationFlowStateMachine`内部(engine.py)から発火するシステムイベント
        (booking_conflict/candidate_selection_unresolved/booking_cancelled/
        booking_change_started)は、engine.py自体がLINE Push等のI/Oを持たない純粋ロジック層のため、
        Flow側の各メソッドの戻り値(owner_notify_actions)経由でこちらへ伝播してくる。
        Flow側で既にEscalationConsolidator.on_event()を呼び済みのため、ここでは
        `_notify_owner()`と異なりon_event()を再度呼ばず、渡されたactionsをそのままpushするだけに留める
        (再度呼ぶとウィンドウ状態が二重に進んでしまう)。

        reply_textを渡さない(=常にLINEトーク画面参照の案内文言になる)のは意図的な設計。
        これらのシステムイベントは「顧客の1メッセージに対する応答」ではなく状態遷移の結果
        (確定操作が競合した、再確認ループが上限を超えた等)であり、直近のreply_textを引用しても
        イベントの内容(何が起きたか)を説明したことにはならないため、_escalation_type_label()の
        種別ラベルで十分と判断した(会話要約フィールド検討の結論、escalation-notification-
        templates.md参照)。
        """
        for kind, event in actions:
            customer_label = f"{event.get('name')}様" if event.get("name") else "お客様"
            self._dispatch_notify_actions([(kind, event)], customer_label, now)

    def _dispatch_notify_actions(
        self, actions: list, customer_label: str, now: datetime, reply_text: Optional[str] = None
    ) -> None:
        """(kind, event)のリストをformat_escalation_notification()で整形してオーナーへpushする
        共通処理。owner_user_id未設定時は静かにスキップする。
        """
        if not self._owner_user_id:
            return
        for _kind, event in actions:
            if not is_escalation_event_owner_notable(event):
                # needs_owner_check: falseのイベント(例: E6の雑談・9b)はEscalationConsolidator
                # 自体のウィンドウ管理対象にはなるが、オーナーへの実push対象ではないためスキップする。
                continue
            self._send(
                self._owner_user_id,
                format_escalation_notification(customer_label, event, now, reply_text),
                now,
            )

    def flush_escalation_windows(self, now: datetime) -> int:
        """Cloud Scheduler等、定期実行のトリガーから呼び出す想定の関数
        (reminder_scheduler.pyのsend_reminders相当)。EscalationConsolidator.flush_due_windows()で
        ウィンドウ(5分)が経過し未送信のまとめ通知があるユーザー分を取り出し、
        format_escalation_digest_message()で1通にまとめてオーナーへpushする。
        実際のCloud Scheduler設定自体は「アカウント作成」に該当するため引き続き
        オーナー承認待ち(pending-approval.md参照)。戻り値は実際に送信した件数
        (テスト・デモでの確認用)。
        """
        if not self._owner_user_id:
            return 0
        sent = 0
        for _user_id, events in self._consolidator.flush_due_windows(now):
            notable = [e for e in events if is_escalation_event_owner_notable(e)]
            if not notable:
                # ウィンドウ内が全てneeds_owner_check: false(9b雑談等)だった場合、
                # ウィンドウ自体は消費済み扱いとしつつオーナーへの実pushは行わない。
                continue
            first_name = next((e.get("name") for e in notable if e.get("name")), None)
            customer_label = f"{first_name}様" if first_name else "お客様"
            self._send(self._owner_user_id, format_escalation_digest_message(customer_label, notable, now), now)
            sent += 1
        return sent

    # idle-conversation-trigger-design.mdの「Webhook便乗トリガー」と同じ考え方を
    # flush_escalation_windows()にも適用したもの(escalation-digest-flush-trigger-design.md参照)。
    ESCALATION_FLUSH_MIN_INTERVAL = timedelta(minutes=1)

    def maybe_run_escalation_flush(self, now: datetime) -> Optional[int]:
        """Webhook受信時に呼び出す想定の便乗トリガー。前回実行からESCALATION_FLUSH_MIN_INTERVAL
        (1分)未満の場合は間引いてNoneを返す。実Cloud Scheduler接続後は、flush_escalation_windows()
        を専用トリガーから直接呼ぶ運用に切り替えられる(本メソッドの設計変更は不要)。
        maybe_run_idle_cleanup()/maybe_run_archive()と同様、process()からの自動呼び出しは
        今回は行わない(実Cloud Functionsエントリポイント確定時に配線する)。
        """
        if (
            self._last_escalation_flush_at is not None
            and now - self._last_escalation_flush_at < self.ESCALATION_FLUSH_MIN_INTERVAL
        ):
            return None
        self._last_escalation_flush_at = now
        return self.flush_escalation_windows(now)

    def _hydrate_conversation_state(self, user_id: str) -> None:
        """conversation-state-wiring-design.md準拠。`conversation_state_store`未指定時は
        何もしない(後方互換)。永続化済みドキュメントが無い場合(初回会話・アイドル失効後の
        再会話等)も何もせず、`flow`側は状態なし(stage() is None)のまま新規会話として扱われる。

        processor-cache-persistence-design.md(フェーズ続き190)準拠。`processorCache`キーが
        あれば`_candidates_by_user`等5つのローカルキャッシュも復元する(`_change_context_by_user`は
        candidate-selection-details-suspension-recheck-design.md準拠で追加)。`stage`キーが無い
        (=`_pending_new_booking_context_by_user`のみ永続化されており`_flow._states`側の
        エントリが存在しなかった)場合は`import_state_from_persistence()`を呼ばない
        (同メソッドは`data["stage"]`必須のため)。
        """
        if self._conversation_state_store is None:
            return
        data = self._conversation_state_store.get(self._store_id, user_id)
        if data is None:
            return
        if "stage" in data:
            self._flow.import_state_from_persistence(user_id, self._store_id, data)
        cache = data.get("processorCache")
        if cache is not None:
            self._import_processor_cache_for_user(user_id, cache)

    def _persist_conversation_state(self, user_id: str) -> None:
        """`_hydrate_conversation_state()`の対。`export_state_for_persistence()`と
        `_export_processor_cache_for_user()`の両方がNoneを返す場合のみドキュメントを削除する
        (ConversationStateStoreProtocol.delete()参照)。どちらか一方でも値があれば、同じ
        ドキュメントへ`processorCache`キーとしてマージして書き込む
        (processor-cache-persistence-design.md、フェーズ続き190。conversation-state-wiring-
        design.md 4節の対応方針(b)を採用)。
        """
        if self._conversation_state_store is None:
            return
        data = self._flow.export_state_for_persistence(user_id)
        cache = self._export_processor_cache_for_user(user_id)
        if data is None and cache is None:
            self._conversation_state_store.delete(self._store_id, user_id)
            return
        merged = dict(data) if data is not None else {}
        if cache is not None:
            merged["processorCache"] = cache
        self._conversation_state_store.set(self._store_id, user_id, merged)

    def _export_processor_cache_for_user(self, user_id: str) -> Optional[dict]:
        """processor-cache-persistence-design.md準拠。`_candidates_by_user`等5つの
        (`_change_context_by_user`はcandidate-selection-details-suspension-recheck-design.md準拠で追加)
        ローカルキャッシュのうち、当該user_idの分だけをplain dictへ変換する。
        いずれのキャッシュにもuser_idのエントリが無ければNoneを返す。
        """
        cache: dict = {}
        if user_id in self._candidates_by_user:
            cache["candidates"] = [
                {
                    "slotKey": _slot_key_to_string(c.slot_key),
                    "label": c.label,
                    "startMinutes": c.start_minutes,
                }
                for c in self._candidates_by_user[user_id]
            ]
        if user_id in self._held_label_by_user:
            cache["heldLabel"] = self._held_label_by_user[user_id]
        if user_id in self._search_context_by_user:
            output, menu_minutes = self._search_context_by_user[user_id]
            cache["searchContext"] = {"output": output, "menuMinutes": menu_minutes}
        if user_id in self._change_context_by_user:
            cache["changeContext"] = self._change_context_by_user[user_id]
        if user_id in self._pending_new_booking_context_by_user:
            output, set_at = self._pending_new_booking_context_by_user[user_id]
            cache["pendingNewBookingContext"] = {"output": output, "setAt": set_at}
        return cache if cache else None

    def _import_processor_cache_for_user(self, user_id: str, data: dict) -> None:
        """`_export_processor_cache_for_user()`の逆変換。"""
        if "candidates" in data:
            self._candidates_by_user[user_id] = [
                _Candidate(
                    slot_key=_slot_key_from_string(self._store_id, c["slotKey"]),
                    label=c["label"],
                    start_minutes=c["startMinutes"],
                )
                for c in data["candidates"]
            ]
        if "heldLabel" in data:
            self._held_label_by_user[user_id] = data["heldLabel"]
        if "searchContext" in data:
            search_context = data["searchContext"]
            self._search_context_by_user[user_id] = (
                search_context["output"],
                search_context["menuMinutes"],
            )
        if "changeContext" in data:
            self._change_context_by_user[user_id] = data["changeContext"]
        if "pendingNewBookingContext" in data:
            pending = data["pendingNewBookingContext"]
            self._pending_new_booking_context_by_user[user_id] = (
                pending["output"],
                pending["setAt"],
            )

    def process(
        self,
        event: dict,
        llm_call: Callable[[], dict],
        now: datetime,
        tone: str = "standard",
    ) -> DispatchResult:
        """Cloud Tasksから1件デキューされたイベント(Cloud Function Aのenqueueペイロード)を処理する。

        conversation-state-wiring-design.md準拠。`conversation_state_store`が設定されていれば、
        実処理(`_process_message_event()`)の前後で会話状態をhydrate/dehydrateする。
        `_process_message_event()`が例外を送出した場合はdehydrate(書き戻し)を行わない
        (`handle_process_conversation_event()`がstatus_code=500へ正規化しCloud Tasksに
        再実行させる想定のため、次回の再試行時は直近の永続化済み状態から再度hydrateし直せば良く、
        失敗した処理途中の不完全な状態を書き戻さない方が安全側)。
        """
        user_id = event.get("source", {}).get("userId")
        if not user_id:
            raise ValueError("event is missing required field 'source.userId'")
        self._hydrate_conversation_state(user_id)
        result = self._process_message_event(user_id, event, llm_call, now, tone)
        self._persist_conversation_state(user_id)
        return result

    def _process_message_event(
        self,
        user_id: str,
        event: dict,
        llm_call: Callable[[], dict],
        now: datetime,
        tone: str,
    ) -> DispatchResult:
        """process()の本体(intentごとの振り分け)。user_idの取り出し・会話状態の
        hydrate/dehydrateはprocess()側の責務のため、ここではuser_idを引数で受け取る。
        """
        reply_text = event.get("message", {}).get("text", "")

        # owner-faq-routing-design.md準拠。オーナー本人確定時のみ、LLM呼び出し・
        # 会話状態参照より前に「FAQ」「Q1」〜「Q7」のコマンドを判定する。運用コマンドの
        # ためNotificationLogAggregatorへの記録・オーナーへの転送(自分自身への転送になり
        # 意味がない)は行わない。一致しない入力は従来通り以降の分岐にそのまま流れる。
        if self._owner_user_id is not None and user_id == self._owner_user_id:
            owner_faq_reply = self._maybe_render_owner_faq_reply(reply_text)
            if owner_faq_reply is not None:
                message, action, detail = owner_faq_reply
                self._send(user_id, message, now)
                return DispatchResult(action=action, detail=detail)
            # launch-announcement-draft-design.md 3節・7節準拠。同じくオーナー本人確定時のみ、
            # LLM呼び出しより前に「告知文」コマンドを判定する。運用コマンドのため
            # NotificationLogAggregatorへの記録は行わない(owner FAQコマンドと同じ扱い)。
            launch_announcement_reply = self._maybe_render_launch_announcement_reply(reply_text, tone)
            if launch_announcement_reply is not None:
                message, action, detail = launch_announcement_reply
                self._send(user_id, message, now)
                return DispatchResult(action=action, detail=detail)

        # customer-reply-detection-design.md準拠。LLM呼び出し・intent判定より前に、
        # confirmed状態の会話へメッセージが届いた事実そのものを記録する(内容は問わない)。
        # 複数回返信があっても呼ぶたびに最新の時刻で上書きする。
        if self._flow.stage(user_id) == "confirmed":
            if self._confirmed_reply_recorder is not None:
                self._confirmed_reply_recorder.record(user_id, now)
            # record_storeが保持する予約レコードのreminder_replied(no-show-handling.mdの
            # 「事前リマインドへの返信有無」表示元)も同じ事実で更新する。confirmed_reply_recorder
            # (Firestore向け、オーナー承認待ち)とは独立して、GCP接続無しでも動作する
            # (booking-record-store-design.md「MVPスコープの範囲外として残す点」の解消)。
            self._flow.record_reminder_reply(user_id)

        llm_result = process_llm_output(llm_call)
        output = llm_result.output
        intent = output.get("intent")

        if intent == "new_booking" and output.get("needs_owner_check"):
            # new-booking-needs-owner-check-notification-design.md準拠。E8(自然文とJSONの矛盾)
            # 相当のケースはintentがnew_bookingのまま安全側でconfirmed=False・
            # needs_owner_check=Trueだけが上書きされるため、放置すると_notify_owner()にも
            # NotificationLogAggregatorの集計にもつながらず実質無視されてしまう
            # (発見の経緯は同mdの「背景・発見の経緯」参照)。現行のllm-system-prompt-draft.md
            # ではLLMがintent: new_bookingのままescalation_reasonを付与することは無いため
            # (rule10のunimplemented_feature等は必ずintent: escalationにする)、常に
            # output_contradictionとして合成してよい。システム内部イベントとしてオーナーへ
            # 通知しつつ、顧客向けの処理(このあと続くstage分岐による通常の予約フロー)は
            # 変更しない。
            output = {**output, "escalation_reason": "output_contradiction"}
            self._notify_owner(user_id, output, now, reply_text)

        self._apply_menu_length_fallback(output, tone)
        self._logs.record(user_id, output, now)

        if intent == "faq" and output.get("faq_segments"):
            return self._handle_faq(user_id, output, now, tone, reply_text)
        if intent == "escalation":
            return self._handle_escalation(user_id, output, now, tone, reply_text)
        if intent == "cancel":
            return self._handle_cancel(user_id, now, tone, reply_text)
        if intent == "change":
            return self._handle_change(user_id, output, now, tone, reply_text)
        if intent != "new_booking":
            # intent-to-flow-mapping.md: faq_segments無しのfaq(9b雑談等・レガシー出力)・
            # その他は予約フロー外のため ConversationFlowStateMachineは呼ばず、
            # オーナーへの転送のみ行う(単一項目9a FAQがここに落ちない理由は
            # モジュールdocstring「実装範囲」参照。cancel/changeはそれぞれの設計md準拠で
            # 上記の_handle_cancel/_handle_changeへ分岐済みのためここには来ない)。
            self._notify_owner(user_id, output, now, reply_text)
            return DispatchResult(action="forwarded_to_owner", detail=intent or "unknown")

        stage = self._flow.stage(user_id)
        if stage in (None, "confirmed"):
            return self._start_new_booking(user_id, output, now, reply_text=reply_text)
        if stage == "candidates_presented":
            return self._handle_candidate_selection(user_id, reply_text, output, now, tone)
        if stage == "awaiting_details":
            return self._handle_details(user_id, output, now, tone)

        # ここに到達するのはstageがawaiting_details/candidates_presented/confirmed/None
        # のいずれでもない場合で、ConversationFlowStateMachineの実装上通常発生しないが、
        # 安全側でオーナーへ転送する。
        self._notify_owner(user_id, output, now, reply_text)
        return DispatchResult(action="forwarded_to_owner", detail=f"unexpected_stage:{stage}")

    def _is_new_booking_blocked_by_suspension(self) -> bool:
        """suspension-reason-new-booking-block-design.md準拠。`store_profile`未指定
        (None、既存呼び出し元への後方互換)の場合は常にFalse(従来通りブロックしない)。
        """
        if self._store_profile is None:
            return False
        return (
            self._store_profile.get_suspension_reason(self._store_id)
            in SUSPENSION_REASONS_BLOCKING_NEW_BOOKING
        )

    def _block_in_progress_new_booking_if_suspended(
        self, user_id: str, now: datetime
    ) -> Optional[DispatchResult]:
        """candidate-selection-details-suspension-recheck-design.md準拠。
        stage: candidates_presented/awaiting_details(=候補提示後・確定前)の各ターンの先頭で
        呼ぶ。change_context=True(change経由、旧予約を既に解放済み)で始まった候補提示は
        _start_new_booking()と同様チェックをスキップし続ける(スキップしないと顧客が旧予約・
        新予約のどちらも持たない状態に陥るため、change-intent-handling-design.md準拠)。

        ブロックする場合は`_start_new_booking()`のブロック時と同じ文言を送り、
        `ConversationFlowStateMachine.cancel_booking()`と同じ後始末(hold中の枠のrelease・
        会話状態の削除)を行う。この時点のstageはcandidates_presented/awaiting_detailsの
        いずれかでconfirmedではないため、cancel_booking()はオーナー通知を発生させない
        (同メソッドのdocstring参照、_start_new_booking()のブロック時にオーナー通知が
        無いことと挙動を揃えている)。

        ブロックしない場合はNoneを返す(呼び出し側は通常の処理を続ける)。
        """
        if self._change_context_by_user.get(user_id, False):
            return None
        if not self._is_new_booking_blocked_by_suspension():
            return None
        self._flow.cancel_booking(user_id, now)
        self._candidates_by_user.pop(user_id, None)
        self._held_label_by_user.pop(user_id, None)
        self._search_context_by_user.pop(user_id, None)
        self._change_context_by_user.pop(user_id, None)
        suspension_reason = self._store_profile.get_suspension_reason(self._store_id)
        self._send(user_id, SUSPENDED_NEW_BOOKING_MESSAGE, now)
        return DispatchResult(action="new_booking_blocked_suspended", detail=suspension_reason)

    def _start_new_booking(
        self,
        user_id: str,
        output: dict,
        now: datetime,
        *,
        change_context: bool = False,
        reply_text: Optional[str] = None,
    ) -> DispatchResult:
        # suspension-reason-new-booking-block-design.md準拠。change_context=Trueの場合は
        # ここでブロックしない: _handle_change()は本メソッド呼び出し前に既に旧予約を解放済み
        # (change-intent-handling-design.md)であり、ここで新規検索まで止めると顧客は
        # 旧予約・新予約のどちらも持たない状態に陥ってしまう。既存確定予約の変更は
        # owner-settings-wireframe.md 4節の対応表が言う「新規予約受付停止」の対象外
        # (休止モード中も「既存確定予約とリマインドは継続」)と整合させるため、
        # change経由のみ suspension_reason に関わらず従来通り検索を続行する。
        if not change_context and self._is_new_booking_blocked_by_suspension():
            suspension_reason = self._store_profile.get_suspension_reason(self._store_id)
            self._send(user_id, SUSPENDED_NEW_BOOKING_MESSAGE, now)
            return DispatchResult(action="new_booking_blocked_suspended", detail=suspension_reason)
        output = self._merge_pending_new_booking_context(user_id, output, now)
        menu_name = output.get("menu")
        if not menu_name:
            # menu-unmentioned-vs-unregistered-design.md準拠(オプションb採用)。「メニュー
            # 未言及」は「メニュー未登録」とは区別し、その場でオーナー転送にはせず、検索前に
            # 聞き返す。日時範囲等の既出情報は_pending_new_booking_context_by_userに保持し
            # 次ターンへ引き継ぐ(オーナーへの人手対応を減らす狙い)。
            # change経由(旧予約を解放済み)の場合はCHANGE_NO_CANDIDATES_MESSAGEと対称に、
            # 「以前のご予約は取り消し済み」である旨を含む専用文言を送る(menu-unmentioned-vs-
            # unregistered-design.md「既知の限界」準拠)。
            # pending-new-booking-context-ttl-design.md準拠。書き込み時刻(now)をあわせて
            # 保持し、次回読み出し時にCONVERSATION_IDLE_TIMEOUTを超えていれば破棄する。
            self._pending_new_booking_context_by_user[user_id] = (output, now)
            message = CHANGE_REASK_MENU_MESSAGE if change_context else REASK_MENU_MESSAGE
            self._send(user_id, message, now)
            detail = "menu_not_mentioned_change" if change_context else "menu_not_mentioned"
            return DispatchResult(action="reask", detail=detail)
        self._pending_new_booking_context_by_user.pop(user_id, None)

        menu_minutes = resolve_menu_duration(menu_name, self._menu_durations)
        if menu_minutes is None:
            self._notify_owner(
                user_id, {**output, "escalation_reason": "unregistered_menu"}, now, reply_text
            )
            return DispatchResult(action="forwarded_to_owner", detail="unregistered_menu")

        candidates = search_candidates_from_llm_output(
            self._searcher, self._booking_slots, self._store_id, output, menu_minutes, now
        )
        if not candidates:
            # change-intent-handling-design.md準拠。change経由の場合は旧予約を既に解放済みである
            # ことを顧客が失念しないよう、その旨を含めた専用文言を送る(呼び出し元の
            # format_change_started_message()は解放"直後"の案内のみでこの後続には触れないため)。
            if change_context:
                self._send(user_id, CHANGE_NO_CANDIDATES_MESSAGE, now)
                return DispatchResult(action="reask", detail="no_date_range_or_no_candidates_change")
            self._send(user_id, REASK_DATE_RANGE_MESSAGE, now)
            return DispatchResult(action="reask", detail="no_date_range_or_no_candidates")

        # concurrent-booking-per-customer-state-overwrite-design.md「対応方針1(最小対応案)」準拠。
        # change_context=Trueの場合は呼び出し前にchange_booking()が既にconfirmed状態を削除済み
        # (engine.change_booking()参照)のため、ここでescalated=Trueになるのは常に
        # change_context=False(通常の新規予約)で、既に確定済みの予約を別途持つ顧客が
        # 2件目を申し出たケースに限られる。
        present_result = self._flow.present_candidates(user_id, candidates, now=now)
        if present_result.escalated:
            self._dispatch_flow_notify_actions(present_result.owner_notify_actions, now)
            self._send(user_id, present_result.message, now)
            return DispatchResult(
                action="forwarded_to_owner", detail="second_booking_while_confirmed_exists"
            )
        # 確定操作競合時の再検索(_represent_candidates_after_conflict)用に検索条件を保持する。
        self._search_context_by_user[user_id] = (output, menu_minutes)
        # candidate-selection-details-suspension-recheck-design.md準拠。この候補提示が
        # change_context=True(change経由)で始まったかどうかを記録し、以降の
        # _handle_candidate_selection()/_handle_details()でのsuspension_reason再チェックの
        # 要否判定に使う。
        self._change_context_by_user[user_id] = change_context
        self._candidates_by_user[user_id] = candidates
        self._send(user_id, format_candidates_message(candidates), now)
        return DispatchResult(action="candidates_presented", detail=str(len(candidates)))

    def _handle_candidate_selection(
        self, user_id: str, reply_text: str, output: dict, now: datetime, tone: str
    ) -> DispatchResult:
        blocked = self._block_in_progress_new_booking_if_suspended(user_id, now)
        if blocked is not None:
            return blocked
        candidates = self._candidates_by_user.get(user_id, [])
        select_result = self._flow.select_slot_from_reply(user_id, reply_text, now)
        if not select_result.success:
            # candidate_selection_unresolved(再確認上限超過)の場合、Flow側が既に
            # consolidator.on_event()を呼び済みでowner_notify_actionsに積んで返している。
            # 再確認継続中(まだ上限に達していない)はowner_notify_actionsが空のため何もしない。
            self._dispatch_flow_notify_actions(select_result.owner_notify_actions, now)
            self._send(user_id, select_result.message, now)
            return DispatchResult(action="reask", detail="candidate_selection_pending")

        # select_slot_from_reply()はcandidatesを内部(Flowのprivate state)に保持するのみで
        # 選ばれたslot_keyやlabelを戻り値に含まないため、同じ入力(reply_text, candidates)から
        # 決定的に同じ結果を返すresolve_candidate_selection()をここでも呼び、
        # 案内文言に使うlabelだけを取り出す(副作用はなく、Flow側の判定とは独立)。
        slot_key = resolve_candidate_selection(reply_text, candidates)
        label = next((c.label for c in candidates if c.slot_key == slot_key), "")
        self._held_label_by_user[user_id] = label

        # conversation-samples-test-cases.md N6準拠。turn1のキャッシュ(_search_context_by_user)が
        # 何らかの理由で欠けており、かつLLM出力にもmenuが無い異常系では、_carried_over_menu()が
        # Noneを返すため従来は""(空文字)にフォールバックしていた。この場合でも仮押さえ自体は
        # 安全(confirmedにはならず、次ターンの_handle_details()でmenuが依然不明ならREASK_NAME_
        # MENU_MESSAGEへ安全側に倒れる)だが、本ターンの案内文に空欄(二重スペース)が出る見た目上の
        # 不具合があったため、プレースホルダ"ご予約"で補う(確定処理には使われず表示専用)。
        menu = output.get("menu") or self._carried_over_menu(user_id) or "ご予約"
        emoji_allowed = self._flow.consume_casual_emoji_allowance(user_id)
        self._send(user_id, format_hold_message(label, menu, tone, emoji_allowed=emoji_allowed), now)
        return DispatchResult(action="held")

    def _carried_over_menu(self, user_id: str) -> Optional[str]:
        """llm-turn-context-design.md準拠。候補提示・詳細確認の各ターンでLLMに渡す入力は
        当該メッセージ単体であり会話履歴を含めない設計のため、顧客が「1番で」「山田です」の
        ように1ターン目で伝えたメニューを再度明示しない返信をした場合、LLM構造化出力の
        `menu`がNoneになりうる。その場合は`_start_new_booking()`が検索直前に
        `_search_context_by_user`へキャッシュした1ターン目確定分のメニュー名を引き継ぐ
        (サーバー側の構造的な引き継ぎであり、LLMの記憶に依存しない)。
        """
        context = self._search_context_by_user.get(user_id)
        return context[0].get("menu") if context else None

    def _merge_pending_new_booking_context(self, user_id: str, output: dict, now: datetime) -> dict:
        """直前ターンでメニュー未言及のためREASK_MENU_MESSAGEを送った場合、当該ターンの
        requested_date_range/time_of_day_preferenceを次ターンへ引き継ぐ(_carried_over_menu()の
        逆方向)。今回の出力に無い項目のみ補う(今回の発言で日時が更新された場合はそちらを優先)。

        pending-new-booking-context-ttl-design.md準拠。保持しているのが
        CONVERSATION_IDLE_TIMEOUT(30分)以上前のものであれば、顧客がその場を離れた後に
        全く無関係な要件で話しかけてきた可能性が高いとみなし、期限切れとしてマージせずに
        エントリを破棄する(古い日時条件を誤って引き継がないため)。
        """
        entry = self._pending_new_booking_context_by_user.get(user_id)
        if not entry:
            return output
        pending, set_at = entry
        if now - set_at >= CONVERSATION_IDLE_TIMEOUT:
            self._pending_new_booking_context_by_user.pop(user_id, None)
            return output
        merged = dict(output)
        for key in ("requested_date_range", "time_of_day_preference"):
            if not merged.get(key):
                merged[key] = pending.get(key)
        return merged

    def _handle_details(self, user_id: str, output: dict, now: datetime, tone: str) -> DispatchResult:
        blocked = self._block_in_progress_new_booking_if_suspended(user_id, now)
        if blocked is not None:
            return blocked
        name = output.get("name")
        menu = output.get("menu") or self._carried_over_menu(user_id)
        if not name or not menu:
            self._send(user_id, REASK_NAME_MENU_MESSAGE, now)
            return DispatchResult(action="reask", detail="missing_name_or_menu")

        details_result = self._flow.provide_details(user_id, name, menu, now)
        if not details_result.confirmed:
            # provide_details()失敗時はConversationFlowStateMachineが内部で
            # EscalationConsolidator.on_event()を既に呼んでいるため、ここでon_event()を再度呼ぶ
            # 二重通知はしない。返ってきたowner_notify_actionsをそのままpushするだけに留める。
            self._dispatch_flow_notify_actions(details_result.owner_notify_actions, now)
            return self._represent_candidates_after_conflict(user_id, now)

        label = self._held_label_by_user.pop(user_id, "")
        emoji_allowed = self._flow.consume_casual_emoji_allowance(user_id)
        self._send(
            user_id,
            format_confirmation_message(
                candidate_label=label, menu=menu, customer_name=name, tone=tone, emoji_allowed=emoji_allowed
            ),
            now,
        )
        # first-booking-self-check-notification-design.md / owner-notification-channel-design.md準拠。
        # 店舗全体で最初の確定の場合のみ、EscalationConsolidator/NotificationLogAggregatorを経由せず
        # オーナー自身のuserIdへ直接1回だけ追加送信する。owner_user_id未設定時は静かにスキップする
        # (通知を諦めるだけで、顧客への確定処理・確定メッセージ送信自体は失敗させない)。
        if self._flow.consume_first_booking_self_check() and self._owner_user_id:
            self._send(
                self._owner_user_id,
                format_first_booking_self_check_message(
                    candidate_label=label, menu=menu, customer_name=name
                ),
                now,
            )
        # monthly-booking-limit-notification-design.md準拠。上記first_booking_self_checkと
        # 同じ「オーナーuserId直接1回送信・未設定時は静かにスキップ」パターンを踏襲する。
        # 月キーはconsume側(engine.py)がnowのJST月で判定済みのため、ここではその月の
        # 確定件数を取り直して文言に埋め込むだけでよい。
        if self._flow.consume_monthly_booking_limit_notice() and self._owner_user_id:
            plan_limit = self._flow.get_monthly_booking_limit()
            month_key = now.strftime("%Y-%m")
            current_count = self._flow.get_monthly_confirmed_count(month_key)
            if plan_limit is not None:
                self._send(
                    self._owner_user_id,
                    format_monthly_booking_limit_notice_message(
                        plan_limit=plan_limit, current_count=current_count
                    ),
                    now,
                )
        return DispatchResult(action="confirmed")

    def _represent_candidates_after_conflict(self, user_id: str, now: datetime) -> DispatchResult:
        """booking-slot-manager-design.mdの今後の課題だった、確定操作競合時の新しい空き枠の
        再提示。初回の候補提示時にキャッシュしておいた検索条件(_search_context_by_user)で
        `now`時点の空き状況を再検索し、奪われた枠を除いた候補をその場で顧客へ提示する
        (`ConversationFlowStateMachine.provide_details()`が既にstageをcandidates_presentedへ
        差し戻しているため、`present_candidates()`で状態を上書きするだけでよい)。
        検索条件が見つからない、または再検索しても候補が0件の場合(混雑等で近日中に空きが無い)は
        従来通り謝罪文言のみを送り、オーナーの人手対応に委ねる。
        """
        context = self._search_context_by_user.get(user_id)
        candidates = None
        if context is not None:
            original_output, menu_minutes = context
            candidates = search_candidates_from_llm_output(
                self._searcher, self._booking_slots, self._store_id, original_output, menu_minutes, now
            )
        if not candidates:
            self._send(user_id, BOOKING_CONFLICT_MESSAGE, now)
            return DispatchResult(action="booking_conflict", detail="no_alternative_forwarded_to_owner")

        # この時点のstageは呼び出し元(provide_details())が既にcandidates_presentedへ
        # 差し戻し済み(本メソッドdocstring参照)のため、ここでescalated=Trueになることは
        # 実運用上無いが、concurrent-booking-per-customer-state-overwrite-design.md準拠の
        # 戻り値を無視せず、他の呼び出し元と同じ防御的な扱いを揃えておく。
        present_result = self._flow.present_candidates(user_id, candidates, now=now)
        if present_result.escalated:
            self._dispatch_flow_notify_actions(present_result.owner_notify_actions, now)
            self._send(user_id, present_result.message, now)
            return DispatchResult(
                action="forwarded_to_owner", detail="second_booking_while_confirmed_exists"
            )
        self._candidates_by_user[user_id] = candidates
        self._send(user_id, BOOKING_CONFLICT_RETRY_MESSAGE, now)
        self._send(user_id, format_candidates_message(candidates), now)
        return DispatchResult(action="booking_conflict", detail=f"represented_{len(candidates)}_candidates")

    def _handle_faq(
        self, user_id: str, output: dict, now: datetime, tone: str, reply_text: Optional[str] = None
    ) -> DispatchResult:
        """複合FAQ質問(faq_segments、json-schema-multi-intent-extension.md)への顧客向け返信。
        faq-response-templates.mdの「1メッセージ1用件」原則に従い、項目ごとに1通ずつ送信する。
        文字数上限超過による`resolved`の安全側書き換え(character-limit-fallback-design.md)は
        `_apply_menu_length_fallback()`で`_logs.record()`より前に完了している前提のため、
        ここでは通常の未解決項目と同じ扱いでそのまま`_render_faq_segment()`に委ねる。
        """
        segments = output["faq_segments"]
        for seg in segments:
            self._send(user_id, self._render_faq_segment(seg["topic"], seg["resolved"], tone), now)
        # 通知ログ集計(未解決topicのユニーク集計)・resolved:false項目のオーナー通知は
        # 既存のEscalationConsolidator/NotificationLogAggregatorに委ねる(全体のoutputを渡す)。
        self._notify_owner(user_id, output, now, reply_text)
        unresolved = sum(1 for seg in segments if not seg["resolved"])
        return DispatchResult(action="faq_replied", detail=f"{len(segments)}_segments_{unresolved}_unresolved")

    def _apply_menu_length_fallback(self, output: dict, tone: str) -> None:
        """character-limit-fallback-design.md準拠。`faq_segments`のうち店舗のメニュー登録件数に
        比例して際限なく伸びうる`topic: "menu"`について、組み立て後の本文がLINE Messaging APIの
        テキストメッセージ文字数上限(UTF-16コード単位、LINE_TEXT_MESSAGE_MAX_UTF16_UNITS)を
        超えていないか確認する。超過時は長文のまま送信させず(尻切れ・API側エラーを避けるため)、
        `seg["resolved"]`をFalseへ書き換えて他の未登録項目と同じ安全側の保留文言に倒す
        (`_render_faq_segment()`がresolved:falseを`format_faq_unregistered_message()`に
        変換する既存の仕組みをそのまま利用する)。

        `_process_message_event()`が`self._logs.record()`を呼ぶ**前**に呼ぶこと。
        NotificationLogAggregator.record()はこの時点のoutputをそのまま集計するため、
        `_handle_faq()`側で書き換えても未解決件数の集計には反映されない。
        """
        for seg in output.get("faq_segments") or []:
            if not seg.get("resolved") or seg.get("topic") != "menu":
                continue
            text = self._render_faq_segment(seg["topic"], seg["resolved"], tone)
            if count_utf16_code_units(text) > LINE_TEXT_MESSAGE_MAX_UTF16_UNITS:
                seg["resolved"] = False
                continue
            # character-limit-fallback-design.md「残る課題」(ソフト閾値)対応・
            # フェーズ続き436。ハード上限未満の「通常想定を超える長さ」を観測するための
            # ログのみで、`seg["resolved"]`の書き換えや送信フローには一切影響させない
            # (aircon-pashaフェーズ439と同じ、非ブロッキングな監視目的の暫定実装)。
            soft_exceeded_length = check_soft_length_threshold_for_monitoring(text)
            if soft_exceeded_length is not None:
                _logger.warning(
                    "generated menu faq message exceeds soft length threshold "
                    "(monitoring only, not blocking)",
                    extra={
                        "event": "soft_length_threshold_exceeded",
                        "field": "faq_segments.menu",
                        "length": soft_exceeded_length,
                    },
                )

    def _render_faq_segment(self, topic: str, resolved: bool, tone: str) -> str:
        if not resolved:
            return format_faq_unregistered_message(tone)
        if topic == "parking" and self._store_faq_info.get("parking"):
            parking = self._store_faq_info["parking"]
            if parking.get("available"):
                return format_faq_parking_message(parking.get("capacity", ""), tone)
            return format_faq_parking_unavailable_message(tone)
        if topic == "access" and self._store_faq_info.get("address"):
            return format_faq_address_message(self._store_faq_info["address"], tone)
        if topic == "payment" and self._store_faq_info.get("payment_methods"):
            return format_faq_payment_message(self._store_faq_info["payment_methods"], tone)
        if topic == "hours" and self._store_faq_info.get("hours"):
            hours = self._store_faq_info["hours"]
            # 曜日別営業時間・複数区間(昼休憩等)を使う「複雑な店舗」は"default_ranges"/
            # "weekday_ranges"キーを持つ形式で渡される(hours-other-faq-topic-resolution.mdの
            # 「決定1」参照)。単一区間のみの「シンプルな店舗」は従来通りopen_minutes/close_minutes形式。
            if "default_ranges" in hours or "weekday_ranges" in hours:
                return format_faq_hours_message_weekly(
                    hours.get("default_ranges", []),
                    hours.get("weekday_ranges", {}),
                    hours.get("closed_weekdays", frozenset()), tone,
                )
            return format_faq_hours_message(
                hours["open_minutes"], hours["close_minutes"],
                hours.get("closed_weekdays", frozenset()), tone,
            )
        if topic == "menu" and self._store_faq_info.get("menu"):
            return format_faq_menu_message(self._store_faq_info["menu"], tone)
        # topic: "other"は店舗FAQ情報欄に対応する登録項目が無いため常にこのフォールバックに落ちる
        # (hours-other-faq-topic-resolution.md参照、意図的な設計でありバグではない)。
        # resolved: trueだがstore_faq_infoに該当する登録値が無い(店舗設定と構造化出力の
        # 不整合)場合は、誤った断定回答を避けるため保留文言に安全側フォールバックする。
        return format_faq_unregistered_message(tone)

    def _handle_escalation(
        self, user_id: str, output: dict, now: datetime, tone: str, reply_text: Optional[str] = None
    ) -> DispatchResult:
        """厳守事項6(予約以外の相談)・10(未実装機能問い合わせ)発生時の顧客への一次応答。
        faq-response-templates.mdの共通保留文言を即時送信し、詳細な対応はオーナーに委ねる。
        """
        self._send(user_id, format_faq_unregistered_message(tone), now)
        self._notify_owner(user_id, output, now, reply_text)
        return DispatchResult(action="escalation_replied", detail=output.get("escalation_reason") or "consultation")

    def _handle_cancel(
        self, user_id: str, now: datetime, tone: str, reply_text: Optional[str] = None
    ) -> DispatchResult:
        """cancel-intent-handling-design.md準拠。intent: "cancel"の一次処理。
        ConversationFlowStateMachine.cancel_booking()にstageに応じたrelease()・オーナー通知
        (confirmed分のみ)を委ね、ここでは顧客への返信文言の出し分けとローカルキャッシュの
        後始末のみを行う。
        """
        result = self._flow.cancel_booking(user_id, now)
        self._candidates_by_user.pop(user_id, None)
        self._held_label_by_user.pop(user_id, None)
        self._search_context_by_user.pop(user_id, None)
        self._change_context_by_user.pop(user_id, None)

        if not result.found:
            # このエンジンの会話メモリだけでは実在の予約有無を確定できないため、安全側でオーナーに転送する
            # (cancel_booking()自身は状態が無い場合オーナー通知を行わないため、ここで行う)。
            # system-event-log-gap-fix.md準拠。EscalationConsolidatorとNotificationLogAggregatorの
            # 両方に記録する(ConversationFlowStateMachine._notify_system_event()と同じ理由で、
            # ここもflow内部から発火するイベントではないため個別に両方呼ぶ必要がある)。
            not_found_event = {
                "intent": "cancel", "needs_owner_check": True, "escalation_reason": "cancel_not_found",
            }
            self._notify_owner(user_id, not_found_event, now, reply_text)
            self._logs.record(user_id, not_found_event, now)
            self._send(user_id, format_cancel_not_found_message(tone), now)
            return DispatchResult(action="forwarded_to_owner", detail="cancel_not_found")

        if result.stage == "confirmed":
            # booking_cancelledはcancel_booking()内部で既にconsolidator.on_event()済みのため、
            # 返ってきたowner_notify_actionsをそのままpushする(_notify_owner()は使わない)。
            self._dispatch_flow_notify_actions(result.owner_notify_actions, now)
            label = label_from_slot_key(result.slot_key)
            self._send(
                user_id, format_cancel_confirmed_message(label, result.menu or "", tone), now
            )
            return DispatchResult(action="cancelled", detail="confirmed")

        self._send(user_id, format_cancel_pending_message(tone), now)
        return DispatchResult(action="cancelled", detail=result.stage)

    def _handle_change(
        self, user_id: str, output: dict, now: datetime, tone: str, reply_text: Optional[str] = None
    ) -> DispatchResult:
        """change-intent-handling-design.md準拠。intent: "change"の一次処理。
        ConversationFlowStateMachine.change_booking()にcancelと同じ分岐(stageに応じたrelease()・
        confirmed分のみオーナー通知)を委ね、found=Trueの場合は同じLLM出力を使って
        _start_new_booking()と同じ新規候補検索へそのまま接続する(旧予約があった場合のみ、
        先に「取り消した」旨の案内を送ってから新しい候補を提示する)。
        """
        result = self._flow.change_booking(user_id, now)
        self._candidates_by_user.pop(user_id, None)
        self._held_label_by_user.pop(user_id, None)
        self._search_context_by_user.pop(user_id, None)
        self._change_context_by_user.pop(user_id, None)

        if not result.found:
            # cancelの安全側フォールバックと同じ考え方(_handle_cancelのcancel_not_found参照)。
            # change_booking()自身は状態が無い場合オーナー通知を行わないため、ここで行う。
            # system-event-log-gap-fix.md準拠でNotificationLogAggregatorにも記録する。
            not_found_event = {
                "intent": "change", "needs_owner_check": True, "escalation_reason": "change_not_found",
            }
            self._notify_owner(user_id, not_found_event, now, reply_text)
            self._logs.record(user_id, not_found_event, now)
            self._send(user_id, format_change_not_found_message(tone), now)
            return DispatchResult(action="forwarded_to_owner", detail="change_not_found")

        # booking_change_startedはchange_booking()内部で既にconsolidator.on_event()済みのため、
        # 返ってきたowner_notify_actionsをそのままpushする(_notify_owner()は使わない。
        # confirmed以外はresult.owner_notify_actionsが空リストのため何もしない)。
        self._dispatch_flow_notify_actions(result.owner_notify_actions, now)

        # 実際に旧予約を解放した(=顧客に「取り消した」旨を伝えた)場合のみ、以降の0件時文言を
        # change専用に出し分ける。candidates_presentedだった場合は解放すべき実体が無く
        # 「取り消した」旨の案内もしていないため、通常のnew_bookingと同じ文言で聞き直す。
        released_old_booking = result.stage in ("awaiting_details", "confirmed")
        if released_old_booking:
            label = label_from_slot_key(result.slot_key)
            self._send(
                user_id, format_change_started_message(label, result.menu or "", tone), now
            )

        return self._start_new_booking(
            user_id, output, now, change_context=released_old_booking, reply_text=reply_text
        )

    def process_follow_event(self, event: dict, now: datetime) -> FollowProcessResult:
        """follow-unfollow-event-handling-design.md 2節準拠。`userId`欠落時は送信しない
        (aircon-pasha・course-set-pashaと同じ防御的分岐)。オーナー/顧客の判別ができない
        時点のイベントのため、共通の固定文言を1回送るだけの薄い実装に留める。

        blocked-but-billing-detection-design.md 1節準拠。フォローしたのが
        `owner_user_id`本人(かつ確定済み)の場合のみ、`store_profile`が渡されていれば
        `owner_is_following`を`True`に戻す(再フォロー)。一般顧客のfollowでは何も
        書き込まない。

        blocked-but-billing-owner-email-notification-design.md 5節「クリア配線」
        (フェーズ続き178)準拠。同じ再フォロー時に、`blocked_but_billing_owner_
        notified_at`が設定済み(=一度「ブロック中かつ契約継続中」候補として通知
        メールを送っている)であればあわせてクリアする。再びブロックされた場合に
        改めて通知できるようにするため。

        store-deletion-candidate-final-confirmation-design.md 5節「クリア配線」
        (2026-10-17追記、aircon-pashaフェーズ321・course-set-pashaフェーズ300の
        横展開)準拠。同じ再フォロー時に、`store_deletion_confirmation_unreachable_at`が
        設定済み(=削除候補の最終確認LINE push送信が失敗し「連絡不能」と記録されている)
        であればあわせてクリアする。再びブロックされ連絡不能になった場合は次回バッチの
        送信時に改めて記録される。

        follow-unfollow-event-handling-design.md 2節「店舗名差し込み版ウェルカム
        メッセージ」(2026-09-08追記)準拠。`store_name_provider`が設定されていれば
        `get_business_name(store_id)`で店舗名を取得しメッセージ冒頭に差し込む。
        未接続、または未設定(空文字列)の場合は従来通り店舗名なしの共通文言を送る
        (安全側フォールバック、取得失敗時に例外で処理全体を止めない)。
        """
        user_id = event.get("source", {}).get("userId")
        if not user_id:
            return FollowProcessResult(reply_sent=False)
        if (
            self._store_profile is not None
            and self._owner_user_id is not None
            and user_id == self._owner_user_id
        ):
            self._store_profile.set_owner_is_following(self._store_id, True)
            clear_blocked_but_billing_owner_notified_at(self._store_profile, self._store_id)
            clear_store_deletion_confirmation_unreachable_at(self._store_profile, self._store_id)
        business_name = ""
        if self._store_name_provider is not None:
            business_name = self._store_name_provider.get_business_name(self._store_id) or ""
        self._send(user_id, format_follow_welcome_message(business_name), now)
        return FollowProcessResult(reply_sent=True)

    def process_unfollow_event(self, event: dict, now: datetime) -> UnfollowProcessResult:
        """follow-unfollow-event-handling-design.md 3節準拠。会話状態・bookingSlots・
        Stripeサブスクリプション・通知ログのいずれも変更しない(意図的な設計判断)。
        LINEへの返信・オーナー通知も行わない(送達不可のため)。実装としてはaircon-pasha版と
        同様にデータの検索・削除処理を一切行わない極めて薄いものになる。

        blocked-but-billing-detection-design.md 1節準拠。unfollowしたのが
        `owner_user_id`本人(かつ確定済み)の場合のみ、`store_profile`が渡されていれば
        `owner_is_following`を`False`に設定する(能動検知バッチの候補抽出に使う)。
        一般顧客のunfollowでは何も書き込まない(3節の表の方針は変更しない)。
        """
        user_id = event.get("source", {}).get("userId")
        if (
            self._store_profile is not None
            and self._owner_user_id is not None
            and user_id is not None
            and user_id == self._owner_user_id
        ):
            self._store_profile.set_owner_is_following(self._store_id, False)
        return UnfollowProcessResult(handled=True)


def dispatch_process_event(
    processor: ConversationEventProcessor,
    event: dict,
    llm_call: Callable[[], dict],
    now: datetime,
    tone: str = "standard",
):
    """follow-unfollow-event-handling-design.md 1節準拠。Cloud Tasksからデキューされた
    1件を`event["type"]`ごとに振り分ける。Function B本体(未実装)は今後
    `processor.process(...)`を直接呼ぶ代わりにこちらを呼ぶ形に差し替える想定。
    `message`イベントの扱い(`processor.process()`)自体は変更しない。
    """
    event_type = event.get("type")
    if event_type == "message":
        return processor.process(event, llm_call, now, tone)
    if event_type == "follow":
        return processor.process_follow_event(event, now)
    if event_type == "unfollow":
        return processor.process_unfollow_event(event, now)
    return DispatchResult(action="ignored", detail=event_type or "unknown")


class MissingDestinationError(ValueError):
    """`destination`フィールドが欠落したペイロードに対して送出される
    (store-id-resolution-and-owner-identity-design.md準拠)。"""


def resolve_store_id_from_destination(payload: dict) -> str:
    """store-id-resolution-and-owner-identity-design.md「結論・推奨方針」1.準拠。

    storeIdは`destination`(LINE Webhookのチャネル自身のuserId、そのWebhookがどの
    公式アカウント=店舗宛かを示す値)を正とする。Cloud Function A
    (`cloud_function_webhook.py`の`webhook_receiver()`)が`destination`引数を
    渡された場合、enqueueする各イベントのpayloadに複製しているため、ここでは
    それをそのまま読み出すだけでよい。

    1呼び出し=1店舗分の`ConversationEventProcessor`を組み立てる呼び出し元
    (Firestoreから店舗プロフィールを読み込んで`ConversationEventProcessor`を
    構築する工程、実Firestore接続はオーナー承認待ちのため未実装)は、まず本関数で
    storeIdを解決してから店舗プロフィールを引く、という順序になる想定
    (`handle_process_conversation_event()`はそのように組み立て済みの`processor`を
    受け取る前提のままで、本関数自体はまだそこから呼び出されていない)。

    `destination`が欠落・非文字列・空文字列の場合は`MissingDestinationError`
    (`ValueError`のサブクラス)を送出する。LINE Messaging APIの仕様上
    `destination`は常に付与されるはずのため、欠落は通常発生しない異常系
    (Cloud Function Aの実装漏れ等)とみなし、安全側で早期に失敗させる。
    """
    destination = payload.get("destination")
    if not isinstance(destination, str) or not destination:
        raise MissingDestinationError("payload is missing required field 'destination'")
    return destination


@dataclass
class ProcessEventResult:
    status_code: int
    detail: str


def handle_process_conversation_event(
    payload: dict,
    processor: ConversationEventProcessor,
    llm_call: Callable[[], dict],
    now: datetime,
    tone: str = "standard",
) -> ProcessEventResult:
    """Cloud Function B(process_conversation_event)の実エントリポイント。

    Cloud Function A(cloud_function_webhook.pyのhandle_webhook_event())がCloud Tasksへ
    `payload=event`としてenqueueした、LINEイベント1件のdictをそのまま受け取る。これまで
    `dispatch_process_event()`はintentごとの振り分けロジックとしては実装済みだったが、
    Cloud Tasksからデキューされて実際に呼び出される側のエントリポイント自体が存在しない
    「配線漏れ」(フェーズ続き164の残課題)だった。本関数がその配線本体にあたる。

    1呼び出し=1店舗分の`ConversationEventProcessor`を呼び出し元が既に構築済み(store-id-
    resolution-and-owner-identity-design.md準拠でWebhookの`destination`からstore_idを
    解決し、店舗ごとのFirestoreコレクションを束ねたprocessorを組み立てる想定)であることを
    前提とし、本関数自身はstore_idの解決やFirestore接続には関与しない(実Firestore接続は
    引き続きGCPプロジェクト作成後のオーナー承認待ち)。

    `dispatch_process_event()`が送出した例外はCloud TasksがHTTPステータスでリトライ要否を
    判断できるよう`status_code=500`へ正規化して返す(Cloud Tasksへのenqueue自体は
    webhookEventId起点で決定的に重複排除されているため、再試行させても同じイベントが
    複数回処理されるだけで安全側に倒れる)。
    """
    try:
        result = dispatch_process_event(processor, payload, llm_call, now, tone)
    except Exception as exc:  # noqa: BLE001 - Cloud Tasksへのリトライ判断のため意図的に広く捕捉
        return ProcessEventResult(status_code=500, detail=f"unhandled_error: {exc}")
    # dispatch_process_event()はevent["type"]に応じてDispatchResult/FollowProcessResult/
    # UnfollowProcessResultのいずれかを返す(型が異なるのはevent["type"]自体が既にログへ
    # 残っているため、ここでの返り値はデバッグ用の付随情報でよいという判断)。
    if isinstance(result, DispatchResult):
        detail = result.action
    else:
        detail = type(result).__name__
    return ProcessEventResult(status_code=200, detail=detail)


def _demo() -> None:
    from datetime import date, timedelta

    # system-event-log-gap-fix.md準拠。logsをflow・processorの両方に渡すことで、
    # booking_conflict/booking_cancelled/booking_change_started等のシステム内部イベントが
    # NotificationLogAggregator.system_event_countsにも記録されるようにする。
    logs = NotificationLogAggregator()
    flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), logs=logs)
    booking_slots = flow._slots  # デモ用に同一インスタンスを共有(本番はDIで渡す)
    searcher = AvailabilitySearcher(business_hours=(9 * 60, 18 * 60), slot_interval_minutes=30)
    consolidator = flow._consolidator
    push = InMemoryLinePushClient()
    confirmed_replies = InMemoryConfirmedReplyRecorder()
    processor = ConversationEventProcessor(
        flow=flow,
        searcher=searcher,
        booking_slots=booking_slots,
        consolidator=consolidator,
        logs=logs,
        push_client=push,
        confirmed_reply_recorder=confirmed_replies,
        store_id="store-1",
        menu_durations={"カット": 30},
        owner_user_id="U-owner",
        store_faq_info={
            "address": "○○駅から徒歩5分",
            "parking": {"available": True, "capacity": "3"},
            "payment_methods": ["現金", "クレジットカード"],
            "hours": {"open_minutes": 10 * 60, "close_minutes": 19 * 60, "closed_weekdays": frozenset({6})},
        },
    )

    now = datetime(2026, 8, 3, 10, 0)  # 月曜
    event = {"source": {"userId": "U1"}, "message": {"text": "来週土曜カットでお願いします"}}

    def llm_call_1() -> dict:
        return {
            "intent": "new_booking",
            "name": None,
            "menu": "カット",
            "datetime_candidate": "来週土曜の空き候補",
            "confirmed": False,
            "needs_owner_check": False,
            "requested_date_range": {
                "start": (now.date() + timedelta(days=(5 - now.weekday()) % 7 or 7)).isoformat(),
                "end": (now.date() + timedelta(days=(5 - now.weekday()) % 7 or 7)).isoformat(),
            },
        }

    r1 = processor.process(event, llm_call_1, now, tone="standard")
    print(f"1) action={r1.action} detail={r1.detail}")
    print(f"   push: {push.sent[-1][1]}")

    def llm_call_2() -> dict:
        return {
            "intent": "new_booking", "name": None, "menu": "カット",
            "datetime_candidate": "1番目の候補", "confirmed": False, "needs_owner_check": False,
        }

    event2 = {"source": {"userId": "U1"}, "message": {"text": "1番で"}}
    r2 = processor.process(event2, llm_call_2, now, tone="standard")
    print(f"2) action={r2.action} detail={r2.detail}")
    print(f"   push: {push.sent[-1][1]}")

    def llm_call_3() -> dict:
        return {
            "intent": "new_booking", "name": "山田", "menu": "カット",
            "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
        }

    event3 = {"source": {"userId": "U1"}, "message": {"text": "山田です、カットでお願いします"}}
    r3 = processor.process(event3, llm_call_3, now, tone="standard")
    print(f"3) action={r3.action} detail={r3.detail}")
    # owner-notification-channel-design.md: 店舗全体で最初の確定なので、顧客への確定メッセージに
    # 続けてowner_user_id宛のセルフチェック促し通知が1件追加送信されているはず(pushの最後の1件)。
    print(f"   push(customer): {push.sent[-2][1]}")
    print(f"   push(owner): {[t for uid, t in push.sent if uid == 'U-owner']}")

    # 3b) confirmed後の返信検知(customer-reply-detection-design.md): 前日リマインド後に
    # 顧客から何かしら返信が来たことを、内容を問わずConfirmedReplyRecorderへ記録する。
    def llm_call_3b() -> dict:
        return {
            "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
            "confirmed": False, "needs_owner_check": False,
            "faq_segments": [{"topic": "parking", "resolved": True}],
        }

    event3b = {"source": {"userId": "U1"}, "message": {"text": "駐車場ありますか"}}
    reminder_reply_time = now + timedelta(days=1, hours=8)
    r3b = processor.process(event3b, llm_call_3b, reminder_reply_time, tone="standard")
    print(f"3b) action={r3b.action} detail={r3b.detail}")
    print(f"    customer_replied_at recorded: {confirmed_replies.recorded}")

    # 4) 複合FAQ(E13b相当): 駐車場は登録済み(resolved: true)、電子マネーは未チェック(resolved: false)
    def llm_call_4() -> dict:
        return {
            "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
            "confirmed": False, "needs_owner_check": True,
            "faq_segments": [{"topic": "parking", "resolved": True}, {"topic": "payment", "resolved": False}],
        }

    event4 = {"source": {"userId": "U2"}, "message": {"text": "駐車場ある?電子マネーは使える?"}}
    r4 = processor.process(event4, llm_call_4, now, tone="standard")
    print(f"4) action={r4.action} detail={r4.detail}")
    for text in [t for uid, t in push.sent if uid == "U2"]:
        print(f"   push: {text}")

    # 4b) 単一項目FAQ(E10相当、2026-08-02改訂: 単一項目でもfaq_segmentsを1要素配列で付与)
    def llm_call_4b() -> dict:
        return {
            "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
            "confirmed": False, "needs_owner_check": False,
            "faq_segments": [{"topic": "parking", "resolved": True}],
        }

    event4b = {"source": {"userId": "U4"}, "message": {"text": "駐車場はありますか"}}
    r4b = processor.process(event4b, llm_call_4b, now, tone="standard")
    print(f"4b) action={r4b.action} detail={r4b.detail}")
    print(f"   push: {push.sent[-1][1]}")

    # 4c) 営業時間FAQ(E17相当、2026-08-03新規)
    def llm_call_4c() -> dict:
        return {
            "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
            "confirmed": False, "needs_owner_check": False,
            "faq_segments": [{"topic": "hours", "resolved": True}],
        }

    event4c = {"source": {"userId": "U5"}, "message": {"text": "営業時間を教えてください"}}
    r4c = processor.process(event4c, llm_call_4c, now, tone="standard")
    print(f"4c) action={r4c.action} detail={r4c.detail}")
    print(f"   push: {push.sent[-1][1]}")

    # 5) escalation(厳守事項6、予約以外の相談)
    def llm_call_5() -> dict:
        return {
            "intent": "escalation", "name": None, "menu": None, "datetime_candidate": None,
            "confirmed": False, "needs_owner_check": True,
        }

    event5 = {"source": {"userId": "U3"}, "message": {"text": "施術で肌荒れしたんですが大丈夫でしょうか"}}
    r5 = processor.process(event5, llm_call_5, now, tone="standard")
    print(f"5) action={r5.action} detail={r5.detail}")
    print(f"   push: {push.sent[-1][1]}")

    # 6) cancel(予約なし): system-event-log-gap-fix.mdの修正確認。cancel_not_foundが
    # NotificationLogAggregator.system_event_countsにも記録されることを示す。
    def llm_call_6() -> dict:
        return {
            "intent": "cancel", "name": None, "menu": None, "datetime_candidate": None,
            "confirmed": False, "needs_owner_check": True,
        }

    event6 = {"source": {"userId": "U5"}, "message": {"text": "予約キャンセルします"}}
    r6 = processor.process(event6, llm_call_6, now, tone="standard")
    print(f"6) action={r6.action} detail={r6.detail}")
    print(f"   push: {push.sent[-1][1]}")
    print(f"   system_event_counts: {logs.system_event_counts} (合計{logs.system_event_total()}件)")


if __name__ == "__main__":
    _demo()
