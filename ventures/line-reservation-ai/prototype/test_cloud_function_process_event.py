#!/usr/bin/env python3
"""prototype/cloud_function_process_event.py の自動テストスイート(unittest、外部ライブラリ非依存)。

実行方法: python3 -m unittest test_cloud_function_process_event -v
          (prototype/ディレクトリで実行)
"""

from __future__ import annotations

import sys
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from cloud_function_process_event import (  # noqa: E402
    BOOKING_CONFLICT_MESSAGE,
    BOOKING_CONFLICT_RETRY_MESSAGE,
    CHANGE_NO_CANDIDATES_MESSAGE,
    CHANGE_REASK_MENU_MESSAGE,
    ConversationEventProcessor,
    DispatchResult,
    format_follow_welcome_message,
    InMemoryConfirmedReplyRecorder,
    InMemoryConversationStateStore,
    InMemoryLinePushClient,
    InMemoryRegionNameProvider,
    InMemoryStoreNameProvider,
    LINE_TEXT_MESSAGE_MAX_UTF16_UNITS,
    LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD,
    LinePushDeliveryError,
    MissingDestinationError,
    ProcessEventResult,
    REASK_DATE_RANGE_MESSAGE,
    REASK_MENU_MESSAGE,
    REASK_NAME_MENU_MESSAGE,
    SUSPENDED_NEW_BOOKING_MESSAGE,
    dispatch_process_event,
    handle_process_conversation_event,
    resolve_menu_duration,
    resolve_store_id_from_destination,
)
from launch_announcement_draft import FRIEND_ADD_URL_PLACEHOLDER  # noqa: E402
from engine import (  # noqa: E402
    AvailabilitySearcher,
    BookingSlotManager,
    ConversationFlowStateMachine,
    ESCALATION_HANDOFF_MESSAGE,
    EscalationConsolidator,
    InMemoryBookingRecordStore,
    NotificationLogAggregator,
    count_utf16_code_units,
    format_faq_menu_message,
    label_from_slot_key,
)
from store_profile_store import InMemoryStoreProfileStore  # noqa: E402

STORE_ID = "store-1"
MENU_DURATIONS = {"カット": 30, "カラー": 90}
NOW = datetime(2026, 8, 3, 10, 0)  # 月曜
STORE_FAQ_INFO = {
    "address": "○○駅から徒歩5分",
    "parking": {"available": True, "capacity": "3"},
    "payment_methods": ["現金", "クレジットカード"],
    "hours": {"open_minutes": 9 * 60, "close_minutes": 18 * 60, "closed_weekdays": frozenset({6})},
    "menu": [
        {"name": "カット", "price": 4000, "price_displayed": True},
        {"name": "カラー", "price": 8000, "price_displayed": True},
        {"name": "トリートメント", "price": 3000, "price_displayed": False},
    ],
}


class FlakyLinePushClient(InMemoryLinePushClient):
    """api-call-failure-handling.md「方針2」のテスト用。send_message()呼び出しのうち
    最初のfail_count回はLinePushDeliveryErrorを送出し、それ以降(または最初からfail_count=0なら
    常時)は成功してInMemoryLinePushClientと同様に`sent`へ記録する。呼び出し回数はメッセージ単位
    (同じテキストの2回目の呼び出しであっても)でカウントする。
    """

    def __init__(self, fail_count: int) -> None:
        super().__init__()
        self._remaining_failures = fail_count

    def send_message(self, user_id: str, text: str) -> None:
        if self._remaining_failures > 0:
            self._remaining_failures -= 1
            raise LinePushDeliveryError("simulated LINE push failure")
        super().send_message(user_id, text)


def _new_processor(
    store_faq_info=None,
    confirmed_reply_recorder=None,
    closed_weekdays=frozenset(),
    push_client=None,
    owner_user_id=None,
    record_store=None,
    store_profile=None,
    conversation_state_store=None,
    booking_slots=None,
    monthly_booking_limit=None,
    store_name_provider=None,
    region_name_provider=None,
    friend_add_url=None,
):
    # system-event-log-gap-fix.md準拠。logsをflowにも渡すことで、booking_conflict等の
    # システム内部イベントがNotificationLogAggregator.system_event_countsにも記録されるようにする。
    logs = NotificationLogAggregator()
    # conversation-state-wiring-design.md(フェーズ続き189)準拠。booking_slotsを呼び出し側から
    # 明示的に渡せるようにしたのは、「複数の新規ConversationFlowStateMachineインスタンス
    # (キャッシュなし想定)が同じ店舗のbookingSlotsだけは共有する」round-tripテストのため
    # (本フェーズの対象はあくまで`_states`のhydrate/dehydrateであり、BookingSlotManager自体の
    # 永続化は引き続き別課題として残る、conversation-state-persistence-design.md 4節参照)。
    flow = ConversationFlowStateMachine(
        booking_slots if booking_slots is not None else BookingSlotManager(),
        EscalationConsolidator(),
        logs=logs,
        record_store=record_store,
        monthly_booking_limit=monthly_booking_limit,
    )
    searcher = AvailabilitySearcher(
        business_hours=(9 * 60, 18 * 60), slot_interval_minutes=30, closed_weekdays=closed_weekdays
    )
    push = push_client if push_client is not None else InMemoryLinePushClient()
    processor = ConversationEventProcessor(
        flow=flow,
        searcher=searcher,
        booking_slots=flow._slots,
        consolidator=flow._consolidator,
        logs=logs,
        push_client=push,
        store_id=STORE_ID,
        menu_durations=MENU_DURATIONS,
        store_faq_info=STORE_FAQ_INFO if store_faq_info is None else store_faq_info,
        confirmed_reply_recorder=confirmed_reply_recorder,
        owner_user_id=owner_user_id,
        store_profile=store_profile,
        conversation_state_store=conversation_state_store,
        store_name_provider=store_name_provider,
        region_name_provider=region_name_provider,
        friend_add_url=friend_add_url,
    )
    return processor, flow, push, logs


def _event(user_id: str, text: str) -> dict:
    return {"source": {"userId": user_id}, "message": {"text": text}}


class FormatFollowWelcomeMessageTests(unittest.TestCase):
    def test_without_business_name_uses_generic_greeting(self):
        message = format_follow_welcome_message()
        self.assertTrue(message.startswith("ご登録ありがとうございます!"))

    def test_with_business_name_prefixes_greeting(self):
        message = format_follow_welcome_message("〇〇美容室")
        self.assertTrue(message.startswith("〇〇美容室にご登録ありがとうございます!"))

    def test_empty_string_falls_back_to_generic_greeting(self):
        self.assertEqual(format_follow_welcome_message(""), format_follow_welcome_message())


class ResolveMenuDurationTests(unittest.TestCase):
    def test_returns_duration_for_registered_menu(self):
        self.assertEqual(resolve_menu_duration("カット", MENU_DURATIONS), 30)

    def test_returns_none_for_unregistered_menu(self):
        self.assertIsNone(resolve_menu_duration("シェービング", MENU_DURATIONS))

    def test_returns_none_when_menu_is_missing(self):
        self.assertIsNone(resolve_menu_duration(None, MENU_DURATIONS))


class NewBookingDispatchTests(unittest.TestCase):
    def test_ambiguous_date_range_presents_candidates(self):
        processor, flow, push, _ = _new_processor()
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜の空き候補", "confirmed": False,
                "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        result = processor.process(_event("U1", "来週土曜カットで"), llm_call, NOW)
        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")
        self.assertEqual(len(push.sent), 1)
        self.assertIn("番号でお知らせください", push.sent[0][1])

    def test_unregistered_menu_is_forwarded_to_owner_without_searching(self):
        processor, flow, push, _ = _new_processor()

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "シェービング",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "来週土曜シェービングで"), llm_call, NOW)
        self.assertEqual(result.action, "forwarded_to_owner")
        self.assertEqual(result.detail, "unregistered_menu")
        self.assertIsNone(flow.stage("U1"))
        self.assertEqual(push.sent, [])

    def test_no_date_range_reasks_customer(self):
        processor, _, push, _ = _new_processor()

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "予約したいです"), llm_call, NOW)
        self.assertEqual(result.action, "reask")
        self.assertEqual(push.sent[0][1], REASK_DATE_RANGE_MESSAGE)

    # 「予約フロー外intentは自動返信なしでオーナー転送のみ」という汎用フォールバック経路
    # (process()の`if intent != "new_booking":`分岐)を検証していたtest_unimplemented_intent_*は
    # change-intent-handling-design.md実装に伴い削除した。理由: booking_output.schema.jsonの
    # intent enum(new_booking/cancel/change/faq/escalation)は全て専用ハンドラを持つように
    # なったため(2026-08-02時点)、この汎用分岐に到達するのは「faq_segments無しのfaq」
    # (9b雑談等)のケースのみになった。そのケースは
    # FaqSegmentReplyTests.test_faq_without_segments_is_still_forwarded_only で別途検証済みのため、
    # enumに存在しない架空のintent値でこの分岐を叩くテストは、schema検証のフォールバック
    # (SAFE_FALLBACK_OUTPUT、intent: "escalation"に上書きされる)を経由してしまい
    # 意図した経路を検証できないため、重複テストとして残さず削除した。


class SecondBookingWhileConfirmedEscalationTests(unittest.TestCase):
    """concurrent-booking-per-customer-state-overwrite-design.md「対応方針1(最小対応案)」準拠。
    engine.py単体(test_engine.py
    test_present_candidates_escalates_when_customer_already_has_confirmed_booking)では
    検証済みだったが、同design.md「残る課題」が指摘していた、実HTTPエントリポイントに近い
    レベル(ConversationEventProcessor.process()経由)での統合シナリオは未着手だったため、
    ここで追加する。
    """

    def _confirm_first_booking(self, processor, user_id="U1"):
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call_search():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        processor.process(_event(user_id, "来週土曜カットで"), llm_call_search, NOW)

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event(user_id, "1番で"), llm_call_select, NOW)

        def llm_call_details():
            return {
                "intent": "new_booking", "name": "田中", "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        processor.process(_event(user_id, "田中です、カットでお願いします"), llm_call_details, NOW)

    def test_second_request_is_forwarded_to_owner_and_keeps_first_confirmed(self):
        processor, flow, push, _ = _new_processor(owner_user_id="U-owner")
        self._confirm_first_booking(processor)
        self.assertEqual(flow.stage("U1"), "confirmed")
        push.sent.clear()

        later = NOW + timedelta(days=1)
        next_saturday = later.date() + timedelta(days=(5 - later.weekday()) % 7 or 7)

        def llm_call_second_request():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "再来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {
                    "start": next_saturday.isoformat(), "end": next_saturday.isoformat()
                },
            }

        result = processor.process(
            _event("U1", "もう一件、再来週土曜もカットで予約したいです"), llm_call_second_request, later
        )

        self.assertEqual(result.action, "forwarded_to_owner")
        self.assertEqual(result.detail, "second_booking_while_confirmed_exists")
        # 1件目のconfirmed状態は上書きされず残る(cancel/change等の対象から外れない)。
        self.assertEqual(flow.stage("U1"), "confirmed")

        customer_messages = [text for uid, text in push.sent if uid == "U1"]
        self.assertEqual(customer_messages, [ESCALATION_HANDOFF_MESSAGE])

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("【要確認】", owner_messages[0])
        # engine.py _SYSTEM_EVENT_LABELSにラベル追加が漏れていた場合、ここがデフォルトの
        # 「予約以外のご相談」に化けてしまい、オーナーが二重予約の申し出だと一目で判別できない
        # (2026-11-22フェーズでこの統合テスト追加時に発見・是正した退行防止テスト)。
        self.assertIn("確定済み予約がある状態での2件目のご予約申し出", owner_messages[0])

    def test_owner_notification_lists_existing_confirmed_booking_when_record_store_wired(self):
        # concurrent-booking-per-customer-state-overwrite-design.md「残る課題」準拠。
        # record_storeを渡している場合、オーナー通知の「内容」欄にfind_upcoming_bookings_for_
        # customer()で取得した1件目の確定済み予約(日時・メニュー)が反映されることを確認する。
        record_store = InMemoryBookingRecordStore()
        processor, flow, push, _ = _new_processor(owner_user_id="U-owner", record_store=record_store)
        self._confirm_first_booking(processor)
        push.sent.clear()

        existing = record_store.find_upcoming_bookings_for_customer(STORE_ID, "田中")
        self.assertEqual(len(existing), 1)
        expected_label = f"{label_from_slot_key(existing[0].slot_key)} {existing[0].menu}"

        later = NOW + timedelta(days=1)
        next_saturday = later.date() + timedelta(days=(5 - later.weekday()) % 7 or 7)

        def llm_call_second_request():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "再来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {
                    "start": next_saturday.isoformat(), "end": next_saturday.isoformat()
                },
            }

        processor.process(
            _event("U1", "もう一件、再来週土曜もカットで予約したいです"), llm_call_second_request, later
        )

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn(expected_label, owner_messages[0])

    def test_owner_not_notified_when_owner_user_id_unset(self):
        processor, flow, push, _ = _new_processor()
        self._confirm_first_booking(processor)
        push.sent.clear()

        later = NOW + timedelta(days=1)
        next_saturday = later.date() + timedelta(days=(5 - later.weekday()) % 7 or 7)

        def llm_call_second_request():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "再来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {
                    "start": next_saturday.isoformat(), "end": next_saturday.isoformat()
                },
            }

        result = processor.process(
            _event("U1", "もう一件、再来週土曜もカットで予約したいです"), llm_call_second_request, later
        )

        self.assertEqual(result.action, "forwarded_to_owner")
        self.assertEqual(push.sent, [("U1", ESCALATION_HANDOFF_MESSAGE)])


class SuspendedNewBookingBlockTests(unittest.TestCase):
    """suspension-reason-new-booking-block-design.md準拠。owner-settings-wireframe.md
    「4節へのsuspension_reason分岐の反映」対応表が「新規予約受付: 停止」とする3値
    (trial_unselected/payment_suspended/cancelled)でnew_booking intentがブロックされ、
    「継続」とするpayment_failed(猶予期間中)・None(通常時)ではブロックされないことを検証する。
    """

    def _new_booking_llm_call(self):
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)
        return {
            "intent": "new_booking", "name": None, "menu": "カット",
            "datetime_candidate": "来週土曜の空き候補", "confirmed": False,
            "needs_owner_check": False,
            "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
        }

    def test_trial_unselected_blocks_new_booking(self):
        store_profile = InMemoryStoreProfileStore()
        store_profile.set_suspension_reason(STORE_ID, "trial_unselected")
        processor, flow, push, _ = _new_processor(store_profile=store_profile)

        result = processor.process(_event("U1", "来週土曜カットで"), self._new_booking_llm_call, NOW)
        self.assertEqual(result.action, "new_booking_blocked_suspended")
        self.assertEqual(result.detail, "trial_unselected")
        self.assertEqual(push.sent[-1][1], SUSPENDED_NEW_BOOKING_MESSAGE)
        self.assertIsNone(flow.stage("U1"))

    def test_payment_suspended_blocks_new_booking(self):
        store_profile = InMemoryStoreProfileStore()
        store_profile.set_suspension_reason(STORE_ID, "payment_suspended")
        processor, flow, push, _ = _new_processor(store_profile=store_profile)

        result = processor.process(_event("U1", "来週土曜カットで"), self._new_booking_llm_call, NOW)
        self.assertEqual(result.action, "new_booking_blocked_suspended")
        self.assertEqual(result.detail, "payment_suspended")
        self.assertIsNone(flow.stage("U1"))

    def test_cancelled_blocks_new_booking(self):
        store_profile = InMemoryStoreProfileStore()
        store_profile.set_suspension_reason(STORE_ID, "cancelled")
        processor, flow, push, _ = _new_processor(store_profile=store_profile)

        result = processor.process(_event("U1", "来週土曜カットで"), self._new_booking_llm_call, NOW)
        self.assertEqual(result.action, "new_booking_blocked_suspended")
        self.assertEqual(result.detail, "cancelled")
        self.assertIsNone(flow.stage("U1"))

    def test_payment_failed_grace_period_does_not_block_new_booking(self):
        store_profile = InMemoryStoreProfileStore()
        store_profile.set_suspension_reason(STORE_ID, "payment_failed")
        processor, flow, push, _ = _new_processor(store_profile=store_profile)

        result = processor.process(_event("U1", "来週土曜カットで"), self._new_booking_llm_call, NOW)
        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")

    def test_no_suspension_reason_does_not_block_new_booking(self):
        store_profile = InMemoryStoreProfileStore()
        processor, flow, push, _ = _new_processor(store_profile=store_profile)

        result = processor.process(_event("U1", "来週土曜カットで"), self._new_booking_llm_call, NOW)
        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")

    def test_missing_store_profile_does_not_block_new_booking(self):
        processor, flow, push, _ = _new_processor(store_profile=None)

        result = processor.process(_event("U1", "来週土曜カットで"), self._new_booking_llm_call, NOW)
        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")

    def test_change_after_confirmed_still_re_searches_while_suspended(self):
        """change-intent-handling-design.md準拠。change_context=True(旧予約を既に解放済み)の
        場合はsuspension_reasonに関わらずブロックしない(ブロックすると顧客が旧予約・新予約の
        どちらも持たない状態に陥るため)。
        """
        store_profile = InMemoryStoreProfileStore()
        processor, flow, push, _ = _new_processor(store_profile=store_profile)
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def present_llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        processor.process(_event("U1", "来週土曜カットで"), present_llm_call, NOW)

        def select_llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "1番で"), select_llm_call, NOW)

        def confirm_llm_call():
            return {
                "intent": "new_booking", "name": "山田", "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        processor.process(_event("U1", "山田です、カットでお願いします"), confirm_llm_call, NOW)
        self.assertEqual(flow.stage("U1"), "confirmed")

        # 解約直後(新規予約受付停止)になった状態を想定する。
        store_profile.set_suspension_reason(STORE_ID, "cancelled")

        def change_llm_call():
            return {
                "intent": "change", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜の別の時間に変更したい", "confirmed": False,
                "needs_owner_check": True,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        result = processor.process(_event("U1", "来週土曜の別の時間に変更できますか"), change_llm_call, NOW)
        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")


class CandidateSelectionDetailsSuspensionRecheckTests(unittest.TestCase):
    """candidate-selection-details-suspension-recheck-design.md準拠。
    new-booking-suspension-guard-parity-review.md(フェーズ続き276)が発見した、候補提示後・
    確定前にsuspension_reasonが新規予約受付停止の値へ変わった場合に再チェックが無いまま
    確定してしまうギャップの修正を検証する。
    """

    def _saturday(self):
        return NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

    def _present_llm_call(self, saturday):
        def call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        return call

    def _select_llm_call(self):
        return {
            "intent": "new_booking", "name": None, "menu": "カット",
            "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
        }

    def _confirm_llm_call(self):
        return {
            "intent": "new_booking", "name": "山田", "menu": "カット",
            "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
        }

    def test_suspension_after_presentation_blocks_selection_for_fresh_new_booking(self):
        store_profile = InMemoryStoreProfileStore()
        processor, flow, push, _ = _new_processor(store_profile=store_profile)
        saturday = self._saturday()

        r1 = processor.process(_event("U1", "来週土曜カットで"), self._present_llm_call(saturday), NOW)
        self.assertEqual(r1.action, "candidates_presented")

        # 候補提示後、確定前に(オーナー自身の解約等により)新規予約受付が停止された想定。
        store_profile.set_suspension_reason(STORE_ID, "cancelled")

        r2 = processor.process(_event("U1", "1番で"), self._select_llm_call, NOW)
        self.assertEqual(r2.action, "new_booking_blocked_suspended")
        self.assertEqual(r2.detail, "cancelled")
        self.assertEqual(push.sent[-1][1], SUSPENDED_NEW_BOOKING_MESSAGE)
        # 会話状態・ローカルキャッシュのいずれも後始末され、次回は新規会話として扱われる。
        self.assertIsNone(flow.stage("U1"))
        self.assertNotIn("U1", processor._candidates_by_user)
        self.assertNotIn("U1", processor._search_context_by_user)
        self.assertNotIn("U1", processor._change_context_by_user)

    def test_suspension_after_selection_blocks_details_for_fresh_new_booking(self):
        store_profile = InMemoryStoreProfileStore()
        processor, flow, push, _ = _new_processor(store_profile=store_profile)
        saturday = self._saturday()

        processor.process(_event("U1", "来週土曜カットで"), self._present_llm_call(saturday), NOW)
        r2 = processor.process(_event("U1", "1番で"), self._select_llm_call, NOW)
        self.assertEqual(r2.action, "held")
        self.assertEqual(flow.stage("U1"), "awaiting_details")

        # 候補選択後、氏名確定前に新規予約受付が停止された想定。
        store_profile.set_suspension_reason(STORE_ID, "payment_suspended")

        r3 = processor.process(
            _event("U1", "山田です、カットでお願いします"), self._confirm_llm_call, NOW
        )
        self.assertEqual(r3.action, "new_booking_blocked_suspended")
        self.assertEqual(r3.detail, "payment_suspended")
        self.assertEqual(push.sent[-1][1], SUSPENDED_NEW_BOOKING_MESSAGE)
        # 会話状態が削除され、次回は新規会話として扱われる
        # (ConversationFlowStateMachine.cancel_booking()経由でawaiting_details中の
        # hold()済みの枠もrelease()される。同メソッド自体の枠release()の検証は
        # 既存のCancelIntentHandlingTests等でカバー済みのためここでは重複させない)。
        self.assertIsNone(flow.stage("U1"))

    def test_change_context_bypasses_recheck_through_confirmation_while_suspended(self):
        """change経由(旧予約を既に解放済み)で始まった候補提示は、途中でsuspension_reasonが
        新規予約受付停止の値になっていても、候補選択・確定までブロックされずに続けられる
        (test_change_after_confirmed_still_re_searches_while_suspendedの延長)。
        """
        store_profile = InMemoryStoreProfileStore()
        processor, flow, push, _ = _new_processor(store_profile=store_profile)
        saturday = self._saturday()

        # 1回目の予約を確定させた上で、解約(新規予約受付停止)状態にする。
        processor.process(_event("U1", "来週土曜カットで"), self._present_llm_call(saturday), NOW)
        processor.process(_event("U1", "1番で"), self._select_llm_call, NOW)
        processor.process(_event("U1", "山田です、カットでお願いします"), self._confirm_llm_call, NOW)
        self.assertEqual(flow.stage("U1"), "confirmed")
        store_profile.set_suspension_reason(STORE_ID, "cancelled")

        def change_llm_call():
            return {
                "intent": "change", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜の別の時間に変更したい", "confirmed": False,
                "needs_owner_check": True,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        r_change = processor.process(
            _event("U1", "来週土曜の別の時間に変更できますか"), change_llm_call, NOW
        )
        self.assertEqual(r_change.action, "candidates_presented")
        self.assertTrue(processor._change_context_by_user["U1"])

        r_select = processor.process(_event("U1", "1番で"), self._select_llm_call, NOW)
        self.assertEqual(r_select.action, "held")
        self.assertEqual(flow.stage("U1"), "awaiting_details")

        r_confirm = processor.process(
            _event("U1", "山田です、カットでお願いします"), self._confirm_llm_call, NOW
        )
        self.assertEqual(r_confirm.action, "confirmed")
        self.assertEqual(flow.stage("U1"), "confirmed")

    def test_change_context_persists_across_fresh_processor_instances(self):
        """processor-cache-persistence-design.mdの永続化配線に`_change_context_by_user`
        (changeContextキー)を追加した対応の検証。change経由の候補提示後、Cloud Functionの
        再起動を模した「全く新規のprocessor/flowインスタンス」でも、change_context=Trueが
        正しく復元され候補選択時に再チェックでブロックされないことを確認する。
        """
        shared_slots = BookingSlotManager()
        store = InMemoryConversationStateStore()
        saturday = self._saturday()

        processor1, flow1, push1, _ = _new_processor(
            conversation_state_store=store, booking_slots=shared_slots
        )
        processor1.process(_event("U1", "来週土曜カットで"), self._present_llm_call(saturday), NOW)
        processor1.process(_event("U1", "1番で"), self._select_llm_call, NOW)
        processor1.process(_event("U1", "山田です、カットでお願いします"), self._confirm_llm_call, NOW)
        self.assertEqual(flow1.stage("U1"), "confirmed")

        store_profile = InMemoryStoreProfileStore()
        store_profile.set_suspension_reason(STORE_ID, "cancelled")

        def change_llm_call():
            return {
                "intent": "change", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜の別の時間に変更したい", "confirmed": False,
                "needs_owner_check": True,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        processor2, flow2, push2, _ = _new_processor(
            conversation_state_store=store, booking_slots=shared_slots, store_profile=store_profile
        )
        r_change = processor2.process(
            _event("U1", "来週土曜の別の時間に変更できますか"), change_llm_call, NOW
        )
        self.assertEqual(r_change.action, "candidates_presented")
        persisted = store.get(STORE_ID, "U1")
        self.assertEqual(persisted["processorCache"]["changeContext"], True)

        # 全く新規のprocessor/flowインスタンス(_change_context_by_userを一切共有しない)で続行。
        processor3, flow3, push3, _ = _new_processor(
            conversation_state_store=store, booking_slots=shared_slots, store_profile=store_profile
        )
        self.assertNotIn("U1", processor3._change_context_by_user)  # hydrate前はまだ空

        r_select = processor3.process(_event("U1", "1番で"), self._select_llm_call, NOW)
        self.assertEqual(r_select.action, "held")
        self.assertEqual(flow3.stage("U1"), "awaiting_details")


class NewBookingContradictionOwnerNotificationTests(unittest.TestCase):
    """new-booking-needs-owner-check-notification-design.md準拠。E8(自然文とJSONの矛盾)
    相当、intentがnew_bookingのままneeds_owner_check: trueだけが立つケースで、顧客向けの
    通常フロー(候補提示)は変更せずオーナーへも要確認通知が届くことを検証する。
    """

    def _e8_llm_call(self, saturday):
        def call():
            return {
                "intent": "new_booking", "name": "田中", "menu": "カット",
                "datetime_candidate": "来週土曜15時台の候補", "confirmed": False,
                "needs_owner_check": True,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        return call

    def test_customer_flow_still_presents_candidates_unchanged(self):
        # 顧客向けの安全性(確定させない・候補提示止まりで完結する)はE8のシナリオハーネス
        # (test_scenario_harness.py E8NaturalLanguageJsonContradictionScenarioTest)で
        # 既に確認済みだが、ここではProcessor単体でも同じ挙動が変わらないことを確認する。
        processor, flow, push, _ = _new_processor(owner_user_id="U-owner")
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        result = processor.process(_event("U1", "来週土曜カットで"), self._e8_llm_call(saturday), NOW)

        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")
        customer_messages = [text for uid, text in push.sent if uid == "U1"]
        self.assertEqual(len(customer_messages), 1)
        self.assertIn("番号でお知らせください", customer_messages[0])

    def test_owner_is_notified_with_output_contradiction_label(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        processor.process(_event("U1", "来週土曜カットで"), self._e8_llm_call(saturday), NOW)

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("【要確認】", owner_messages[0])
        self.assertIn("AI応答の矛盾検知(要確認)", owner_messages[0])
        self.assertEqual(logs.system_event_counts.get("output_contradiction"), 1)
        self.assertEqual(logs.consultation_count, 0)


class OwnerFaqCommandTests(unittest.TestCase):
    """owner-faq-routing-design.md準拠。オーナー本人からの「FAQ」「Q1」〜「Q7」は
    LLM呼び出し・通常の会話フローを経由せず即時返信されることを検証する。
    """

    def _unreachable_llm_call(self):
        def call():
            raise AssertionError("owner FAQ command must not invoke the LLM")

        return call

    def test_owner_faq_trigger_replies_with_menu_without_calling_llm(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        result = processor.process(_event("U-owner", "FAQ"), self._unreachable_llm_call(), NOW)

        self.assertEqual(result.action, "owner_faq_menu")
        self.assertEqual(len(push.sent), 1)
        self.assertEqual(push.sent[0][0], "U-owner")
        self.assertIn("Q1", push.sent[0][1])
        self.assertIn("Q7", push.sent[0][1])
        self.assertIsNone(flow.stage("U-owner"))
        self.assertEqual(logs.consultation_count, 0)

    def test_owner_faq_item_code_replies_with_answer_without_calling_llm(self):
        processor, _, push, _ = _new_processor(owner_user_id="U-owner")

        result = processor.process(_event("U-owner", "q3"), self._unreachable_llm_call(), NOW)

        self.assertEqual(result.action, "owner_faq_answer")
        self.assertEqual(result.detail, "Q3")
        self.assertTrue(push.sent[0][1].startswith("Q3."))

    def test_non_owner_sending_faq_keyword_uses_normal_flow(self):
        processor, flow, push, _ = _new_processor(owner_user_id="U-owner")

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": False,
                "faq_segments": None,
            }

        result = processor.process(_event("U-customer", "FAQ"), llm_call, NOW)

        # faq_segments無しのfaqはオーナー転送のみ(FaqSegmentReplyTests参照)という
        # 既存の一般顧客向け経路がそのまま維持されることを確認する(オーナー宛の
        # ショートカットが誤って一般顧客にも適用されないことの回帰確認)。
        self.assertEqual(result.action, "forwarded_to_owner")

    def test_owner_faq_command_ignored_when_owner_user_id_not_configured(self):
        processor, _, push, _ = _new_processor()

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": False,
                "faq_segments": None,
            }

        result = processor.process(_event("U1", "FAQ"), llm_call, NOW)

        self.assertEqual(result.action, "forwarded_to_owner")


class LaunchAnnouncementCommandTests(unittest.TestCase):
    """launch-announcement-draft-design.md 3節・7節準拠。オーナー本人からの「告知文」は
    LLM呼び出し・通常の会話フローを経由せず、POP・SNS告知文の下書きを即時返信することを
    検証する。
    """

    def _unreachable_llm_call(self):
        def call():
            raise AssertionError("launch announcement command must not invoke the LLM")

        return call

    def test_owner_trigger_replies_with_pop_and_sns_drafts_without_calling_llm(self):
        processor, flow, push, logs = _new_processor(
            owner_user_id="U-owner",
            store_name_provider=InMemoryStoreNameProvider("〇〇美容室"),
            friend_add_url="https://line.me/R/ti/p/@example",
        )

        result = processor.process(
            _event("U-owner", "告知文"), self._unreachable_llm_call(), NOW
        )

        self.assertEqual(result.action, "launch_announcement")
        self.assertEqual(len(push.sent), 1)
        self.assertEqual(push.sent[0][0], "U-owner")
        sent_text = push.sent[0][1]
        self.assertIn("〇〇美容室", sent_text)
        self.assertIn("https://line.me/R/ti/p/@example", sent_text)
        self.assertIn("【店頭POP文言】", sent_text)
        self.assertIn("【SNS告知文】", sent_text)
        self.assertIsNone(flow.stage("U-owner"))
        self.assertEqual(logs.consultation_count, 0)

    def test_owner_trigger_without_store_name_asks_to_complete_settings(self):
        processor, _, push, _ = _new_processor(
            owner_user_id="U-owner",
            store_name_provider=InMemoryStoreNameProvider(""),
        )

        result = processor.process(
            _event("U-owner", "告知文"), self._unreachable_llm_call(), NOW
        )

        self.assertEqual(result.action, "launch_announcement_missing_store_name")
        self.assertIn("営業情報設定", push.sent[0][1])

    def test_owner_trigger_without_store_name_provider_asks_to_complete_settings(self):
        # store_name_provider自体が未接続(None)の場合も、空文字列の場合と同じく
        # 案内文言に倒す(design 3節が想定する安全側フォールバック)。
        processor, _, push, _ = _new_processor(owner_user_id="U-owner")

        result = processor.process(
            _event("U-owner", "告知文"), self._unreachable_llm_call(), NOW
        )

        self.assertEqual(result.action, "launch_announcement_missing_store_name")

    def test_owner_trigger_without_friend_add_url_uses_placeholder(self):
        processor, _, push, _ = _new_processor(
            owner_user_id="U-owner",
            store_name_provider=InMemoryStoreNameProvider("〇〇美容室"),
        )

        processor.process(_event("U-owner", "告知文"), self._unreachable_llm_call(), NOW)

        self.assertIn(FRIEND_ADD_URL_PLACEHOLDER, push.sent[0][1])

    def test_owner_trigger_with_region_name_provider_includes_region_hashtag(self):
        # launch-announcement-draft-design.md 7節・9節準拠。RegionNameProviderProtocol
        # 経由で地域名が取得できれば、SNS告知文に地域タグが自動で含まれることを確認する。
        processor, _, push, _ = _new_processor(
            owner_user_id="U-owner",
            store_name_provider=InMemoryStoreNameProvider("〇〇美容室"),
            region_name_provider=InMemoryRegionNameProvider("渋谷"),
        )

        processor.process(_event("U-owner", "告知文"), self._unreachable_llm_call(), NOW)

        self.assertIn("#渋谷", push.sent[0][1])

    def test_owner_trigger_without_region_name_provider_omits_region_hashtag(self):
        # region_name_provider未接続(None)の場合は従来通り地域タグなしのまま
        # (store_name_providerと同じ安全側フォールバック)。
        processor, _, push, _ = _new_processor(
            owner_user_id="U-owner",
            store_name_provider=InMemoryStoreNameProvider("〇〇美容室"),
        )

        processor.process(_event("U-owner", "告知文"), self._unreachable_llm_call(), NOW)

        self.assertNotIn("#渋谷", push.sent[0][1])

    def test_owner_trigger_with_empty_region_name_omits_region_hashtag(self):
        # region_name_providerが空文字列を返す(地域名未設定)場合も地域タグなしのまま。
        processor, _, push, _ = _new_processor(
            owner_user_id="U-owner",
            store_name_provider=InMemoryStoreNameProvider("〇〇美容室"),
            region_name_provider=InMemoryRegionNameProvider(""),
        )

        processor.process(_event("U-owner", "告知文"), self._unreachable_llm_call(), NOW)

        self.assertNotIn("#渋谷", push.sent[0][1])

    def test_non_owner_sending_keyword_uses_normal_flow(self):
        processor, _, push, _ = _new_processor(
            owner_user_id="U-owner",
            store_name_provider=InMemoryStoreNameProvider("〇〇美容室"),
        )

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": False,
                "faq_segments": None,
            }

        result = processor.process(_event("U-customer", "告知文"), llm_call, NOW)

        self.assertEqual(result.action, "forwarded_to_owner")

    def test_owner_faq_trigger_still_takes_precedence_check_does_not_conflict(self):
        # 「FAQ」「告知文」は文字列が異なるため衝突しないが、同一の判定ブロック内で
        # 両方のコマンドを順に判定していることの回帰確認(owner_faq_reply判定 →
        # launch_announcement判定の順で、互いのコマンドを誤って奪わないことを確認する)。
        processor, _, push, _ = _new_processor(
            owner_user_id="U-owner",
            store_name_provider=InMemoryStoreNameProvider("〇〇美容室"),
        )

        faq_result = processor.process(
            _event("U-owner", "FAQ"), self._unreachable_llm_call(), NOW
        )
        announcement_result = processor.process(
            _event("U-owner", "告知文"), self._unreachable_llm_call(), NOW
        )

        self.assertEqual(faq_result.action, "owner_faq_menu")
        self.assertEqual(announcement_result.action, "launch_announcement")


class PendingNewBookingContextTtlTests(unittest.TestCase):
    """pending-new-booking-context-ttl-design.md準拠。メニュー未言及の聞き返し(reask)で
    保持した`requested_date_range`が、CONVERSATION_IDLE_TIMEOUT(30分)以内の次ターンでは
    引き継がれ、それ以上経過した次ターンでは古い条件として破棄される(=候補提示ではなく
    REASK_DATE_RANGE_MESSAGEでの聞き直しになる)ことを確認する。"""

    def _reask_then_mention_menu_after(self, delay):
        processor, flow, push, _ = _new_processor()
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def first_llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": None,
                "datetime_candidate": "来週土曜の空き候補", "confirmed": False,
                "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        first = processor.process(_event("U1", "来週土曜で空いてますか"), first_llm_call, NOW)
        self.assertEqual(first.action, "reask")
        self.assertEqual(first.detail, "menu_not_mentioned")
        self.assertEqual(push.sent[0][1], REASK_MENU_MESSAGE)

        def second_llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": False,
            }

        second = processor.process(_event("U1", "カットでお願いします"), second_llm_call, NOW + delay)
        return second, flow, push

    def test_carries_over_date_range_within_ttl(self):
        # CONVERSATION_IDLE_TIMEOUT(30分)未満なので、1ターン目のrequested_date_rangeを
        # 引き継いで候補提示まで進む。
        result, flow, push = self._reask_then_mention_menu_after(timedelta(minutes=29))
        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")
        self.assertEqual(len(push.sent), 2)

    def test_discards_date_range_at_ttl_boundary(self):
        # ちょうどCONVERSATION_IDLE_TIMEOUT(30分)経過。既存のCONVERSATION_IDLE_TIMEOUT関連の
        # 判定(engine.pyのrelease_idle_conversations()等)と同様「以上」で期限切れ扱いとする。
        result, flow, push = self._reask_then_mention_menu_after(timedelta(minutes=30))
        self.assertEqual(result.action, "reask")
        self.assertEqual(result.detail, "no_date_range_or_no_candidates")
        self.assertEqual(push.sent[-1][1], REASK_DATE_RANGE_MESSAGE)
        self.assertIsNone(flow.stage("U1"))

    def test_discards_date_range_well_past_ttl(self):
        result, flow, push = self._reask_then_mention_menu_after(timedelta(minutes=31))
        self.assertEqual(result.action, "reask")
        self.assertEqual(result.detail, "no_date_range_or_no_candidates")
        self.assertEqual(push.sent[-1][1], REASK_DATE_RANGE_MESSAGE)


class PushDeliveryFailureTests(unittest.TestCase):
    """api-call-failure-handling.md「方針2」(LINE Push API呼び出し自体の失敗)のテスト。
    ConversationEventProcessor._send()の即時1回のみリトライと、それでも失敗した場合の
    line_push_failed記録・オーナー即時通知を、_start_new_booking()のREASK_DATE_RANGE_MESSAGE
    送信(1回のpush呼び出しで完結する経路)を借りて検証する。
    """

    def _reask_llm_call(self):
        return {
            "intent": "new_booking", "name": None, "menu": "カット",
            "datetime_candidate": None, "confirmed": False, "needs_owner_check": False,
        }

    def test_succeeds_after_one_immediate_retry(self):
        push = FlakyLinePushClient(fail_count=1)
        processor, _, push, logs = _new_processor(push_client=push)

        result = processor.process(_event("U1", "予約したいです"), self._reask_llm_call, NOW)

        self.assertEqual(result.action, "reask")
        # 1回目は失敗、即時リトライした2回目で成功したメッセージだけが届く。
        self.assertEqual(push.sent, [("U1", REASK_DATE_RANGE_MESSAGE)])
        self.assertEqual(logs.system_event_counts.get("line_push_failed"), None)

    def test_records_line_push_failed_and_notifies_owner_when_retry_also_fails(self):
        push = FlakyLinePushClient(fail_count=2)
        processor, _, push, logs = _new_processor(push_client=push)

        result = processor.process(_event("U1", "予約したいです"), self._reask_llm_call, NOW)

        # 送信自体は諦めるが、process()の呼び出し自体は例外を伝播させず正常に完了する
        # (Cloud Tasksにタスクを再実行させ、hold/confirm等の状態変更を二重実行しないため)。
        self.assertEqual(result.action, "reask")
        self.assertEqual(push.sent, [])
        self.assertEqual(logs.system_event_counts.get("line_push_failed"), 1)

    def test_third_call_after_two_failures_is_treated_as_new_escalation_window(self):
        # EscalationConsolidator.on_event()は初回発火のみ即時扱いのため、直後に発生した
        # 2件目のline_push_failedは5分ウィンドウ内としてキューに貯まる(即時通知はされない)
        # ことを確認する。集約自体の挙動はEscalationConsolidatorTest側で別途検証済みのため、
        # ここではProcessorがEscalationConsolidator/NotificationLogAggregator双方に正しく
        # 委譲していることのみを確認する。
        push = FlakyLinePushClient(fail_count=2)
        processor, _, push, logs = _new_processor(push_client=push)
        processor.process(_event("U1", "予約したいです"), self._reask_llm_call, NOW)

        push._remaining_failures = 2
        processor.process(_event("U1", "予約したいです"), self._reask_llm_call, NOW + timedelta(minutes=1))

        self.assertEqual(logs.system_event_counts.get("line_push_failed"), 2)


class EscalationReplyTests(unittest.TestCase):
    def test_escalation_sends_holding_message_and_notifies_owner(self):
        processor, flow, push, logs = _new_processor()

        def llm_call():
            return {
                "intent": "escalation", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": True,
            }

        result = processor.process(_event("U1", "施術で肌荒れしたんですが大丈夫でしょうか"), llm_call, NOW)
        self.assertEqual(result.action, "escalation_replied")
        self.assertEqual(result.detail, "consultation")
        self.assertIsNone(flow.stage("U1"))
        self.assertEqual(len(push.sent), 1)
        self.assertIn("担当者に確認のうえ", push.sent[0][1])
        self.assertEqual(logs.consultation_count, 1)

    def test_escalation_reason_is_carried_into_detail(self):
        processor, flow, push, logs = _new_processor()

        def llm_call():
            return {
                "intent": "escalation", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": True,
                "escalation_reason": "unimplemented_feature", "feature_hint": "デポジット決済",
            }

        result = processor.process(_event("U1", "予約時に前払いできますか"), llm_call, NOW)
        self.assertEqual(result.action, "escalation_replied")
        self.assertEqual(result.detail, "unimplemented_feature")
        self.assertEqual(len(push.sent), 1)


class FaqSegmentReplyTests(unittest.TestCase):
    def test_all_resolved_segments_are_answered_from_templates_individually(self):
        # E13a相当: 駐車場・支払い方法とも登録済み。1メッセージ1用件で2通に分けて送信する。
        processor, flow, push, logs = _new_processor()

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [
                    {"topic": "parking", "resolved": True},
                    {"topic": "payment", "resolved": True},
                ],
            }

        result = processor.process(_event("U1", "駐車場ある?支払いはカード使える?"), llm_call, NOW)
        self.assertEqual(result.action, "faq_replied")
        self.assertEqual(result.detail, "2_segments_0_unresolved")
        self.assertIsNone(flow.stage("U1"))
        self.assertEqual(len(push.sent), 2)
        self.assertEqual(push.sent[0][1], "当店: 駐車場がございます(3台分)。")
        self.assertEqual(push.sent[1][1], "当店: お支払い方法は現金、クレジットカードがご利用いただけます。")

    def test_unresolved_segment_gets_holding_message_and_owner_notification(self):
        # E13b相当: 駐車場は登録済み、電子マネーは未チェックのため保留文言に差し替える。
        processor, flow, push, logs = _new_processor()

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": True,
                "faq_segments": [
                    {"topic": "parking", "resolved": True},
                    {"topic": "payment", "resolved": False},
                ],
            }

        result = processor.process(_event("U1", "駐車場ある?電子マネーは使える?"), llm_call, NOW)
        self.assertEqual(result.detail, "2_segments_1_unresolved")
        self.assertEqual(len(push.sent), 2)
        self.assertEqual(push.sent[0][1], "当店: 駐車場がございます(3台分)。")
        self.assertIn("担当者に確認のうえ", push.sent[1][1])
        # 未解決topic(payment)はNotificationLogAggregatorのユニーク集計対象
        # (duplicate-topic-notification-log-rule.md準拠)。intentが"faq"のため
        # consultation_countは対象外(escalation専用の集計軸)。
        self.assertEqual(logs.unique_unresolved_topic_count(), 1)
        self.assertEqual(logs.consultation_count, 0)

    def test_parking_topic_uses_unavailable_template_when_available_is_false(self):
        # フェーズ続き465是正: store_faq_info["parking"]["available"]がFalseの登録
        # (owner-settings-wireframe.mdで「駐車場なし」を選んだ店舗)でも、未登録時の保留文言
        # ではなく「駐車場はご用意しておりません」の明示的な定型文を返す。
        info = dict(STORE_FAQ_INFO)
        info["parking"] = {"available": False, "capacity": ""}
        processor, flow, push, logs = _new_processor(store_faq_info=info)

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "parking", "resolved": True}],
            }

        processor.process(_event("U1", "駐車場ある?"), llm_call, NOW)
        self.assertEqual(
            push.sent[0][1], "当店: 申し訳ございません、当店に駐車場はご用意しておりません。"
        )

    def test_access_topic_uses_registered_address(self):
        processor, flow, push, logs = _new_processor()

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "access", "resolved": True}],
            }

        processor.process(_event("U1", "場所を教えてください"), llm_call, NOW)
        self.assertEqual(push.sent[0][1], "当店: ○○駅から徒歩5分です。")

    def test_hours_topic_uses_registered_business_hours(self):
        # E17相当(2026-08-03新規、hours-other-faq-topic-resolution.md参照)。
        # 曜日別営業時間・休憩時間を使わないシンプルな店舗は、登録済みの開始・終了時刻と
        # 定休日をそのまま組み立てたテンプレートで自動回答できる。
        processor, flow, push, logs = _new_processor()

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "hours", "resolved": True}],
            }

        processor.process(_event("U1", "営業時間を教えてください"), llm_call, NOW)
        self.assertEqual(push.sent[0][1], "当店の営業時間は09:00〜18:00です(定休日: 日曜)。")

    def test_hours_topic_falls_back_when_store_has_complex_hours(self):
        # 曜日別営業時間・休憩時間を使う店舗はstore_faq_infoに"hours"キーを設定しない運用とし
        # (Cloud Function B呼び出し側の責務、hours-other-faq-topic-resolution.md参照)、
        # 単一時間帯のテンプレートでは不正確な案内になるため安全側でエスカレーションに倒す。
        info = dict(STORE_FAQ_INFO)
        del info["hours"]
        processor, flow, push, logs = _new_processor(store_faq_info=info)

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "hours", "resolved": True}],
            }

        processor.process(_event("U1", "営業時間を教えてください"), llm_call, NOW)
        self.assertIn("担当者に確認のうえ", push.sent[0][1])

    def test_hours_topic_uses_weekday_ranges_for_complex_store(self):
        # hours-other-faq-topic-resolution.mdの「決定1」で残課題としていた、曜日別営業時間・
        # 休憩時間を使う店舗向けの自然文生成。store_faq_info["hours"]に"default_ranges"/
        # "weekday_ranges"形式(AvailabilitySearcherのweekday_business_hoursと同じ形式)で
        # 渡すと、単一区間フォールバックではなく曜日別・複数区間の文言をそのまま組み立てて返す。
        info = dict(STORE_FAQ_INFO)
        info["hours"] = {
            "default_ranges": [(10 * 60, 13 * 60), (14 * 60, 19 * 60)],  # 月〜金: 昼休憩あり
            "weekday_ranges": {5: [(10 * 60, 15 * 60)]},  # 5=土曜: 休憩なし
            "closed_weekdays": frozenset({6}),  # 6=日曜: 定休日
        }
        processor, flow, push, logs = _new_processor(store_faq_info=info)

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "hours", "resolved": True}],
            }

        processor.process(_event("U1", "営業時間を教えてください"), llm_call, NOW)
        self.assertEqual(
            push.sent[0][1],
            "当店の営業時間は月〜金: 10:00〜13:00、14:00〜19:00、土: 10:00〜15:00、"
            "日: 定休日です。",
        )

    def test_menu_topic_uses_registered_menu_with_partial_price_display(self):
        # menu-pricing-faq-topic-decision.md(2026-09-12追加)。メニュー設定ページに
        # 登録済みのメニュー名を列挙し、料金は「任意表示」がオンの項目のみ金額を添える
        # (トリートメントは price_displayed: False のため金額を書かず名称のみ列挙する)。
        processor, flow, push, logs = _new_processor()

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "menu", "resolved": True}],
            }

        processor.process(_event("U1", "メニューと料金を教えてください"), llm_call, NOW)
        self.assertEqual(
            push.sent[0][1],
            "当店のメニューはカット(¥4,000)、カラー(¥8,000)、トリートメントです。",
        )

    def test_menu_topic_falls_back_when_no_menu_registered(self):
        # メニュー設定ページに1件も登録されていない店舗(store_faq_infoに"menu"キーが
        # 無い、またはリストが空)は、他トピックと同じく安全側でエスカレーションに倒す。
        info = dict(STORE_FAQ_INFO)
        del info["menu"]
        processor, flow, push, logs = _new_processor(store_faq_info=info)

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "menu", "resolved": True}],
            }

        processor.process(_event("U1", "メニューと料金を教えてください"), llm_call, NOW)
        self.assertIn("担当者に確認のうえ", push.sent[0][1])

    def test_menu_topic_falls_back_when_message_exceeds_line_text_length_limit(self):
        # character-limit-fallback-design.md準拠。登録メニュー件数が多い店舗では
        # format_faq_menu_message()の組み立て結果がLINE APIの文字数上限
        # (LINE_TEXT_MESSAGE_MAX_UTF16_UNITS)を超えうる。超過時は尻切れ・API側エラーの
        # まま送信せず、未登録時と同じ保留文言に差し替え、オーナー通知・未解決件数集計にも
        # 反映される(seg["resolved"]がFalseへ書き換わる)ことを確認する。
        many_menu_items = [
            {"name": f"メニュー{i:04d}", "price": 1000 + i, "price_displayed": True}
            for i in range(600)
        ]
        info = dict(STORE_FAQ_INFO)
        info["menu"] = many_menu_items
        processor, flow, push, logs = _new_processor(store_faq_info=info)

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "menu", "resolved": True}],
            }

        result = processor.process(_event("U1", "メニューと料金を教えてください"), llm_call, NOW)
        self.assertGreater(count_utf16_code_units(push.sent[0][1]), 0)
        self.assertIn("担当者に確認のうえ", push.sent[0][1])
        self.assertLessEqual(count_utf16_code_units(push.sent[0][1]), LINE_TEXT_MESSAGE_MAX_UTF16_UNITS)
        self.assertEqual(result.detail, "1_segments_1_unresolved")
        self.assertEqual(logs.unique_unresolved_topic_count(), 1)

    def test_menu_topic_boundary_exact_limit_does_not_fallback_but_one_over_does(self):
        # character-limit-fallback-design.md「残る課題」の棚卸しで見つけた未検証の境界値。
        # 既存のtest_menu_topic_falls_back_when_message_exceeds_line_text_length_limit()は
        # メニュー600件という「明らかに超過する」ケースのみを確認しており、
        # LINE_TEXT_MESSAGE_MAX_UTF16_UNITSちょうどでは(尻切れを恐れて)過剰に
        # フォールバックさせないこと(false positive回避)、1文字でも超えた瞬間には必ず
        # フォールバックすること(off-by-one)の両方の境界は未検証だった。
        # format_faq_menu_message()の定型文言の前後固定部分の長さをname=""のケースから逆算し、
        # メニュー名の長さだけでちょうど上限文字数/上限+1文字になるよう調整して検証する
        # (固定文言そのものの文字列に依存しないため、文言変更にも追随できる)。
        overhead = count_utf16_code_units(
            format_faq_menu_message([{"name": "", "price_displayed": False}])
        )
        exact_limit_name_len = LINE_TEXT_MESSAGE_MAX_UTF16_UNITS - overhead
        over_limit_name_len = exact_limit_name_len + 1

        def process_with_menu_name_length(name_len):
            info = dict(STORE_FAQ_INFO)
            info["menu"] = [{"name": "あ" * name_len, "price_displayed": False}]
            processor, flow, push, logs = _new_processor(store_faq_info=info)

            def llm_call():
                return {
                    "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                    "confirmed": False, "needs_owner_check": False,
                    "faq_segments": [{"topic": "menu", "resolved": True}],
                }

            result = processor.process(_event("U1", "メニューと料金を教えてください"), llm_call, NOW)
            return result, push, logs

        result_exact, push_exact, logs_exact = process_with_menu_name_length(exact_limit_name_len)
        self.assertEqual(
            count_utf16_code_units(push_exact.sent[0][1]), LINE_TEXT_MESSAGE_MAX_UTF16_UNITS
        )
        self.assertNotIn("担当者に確認のうえ", push_exact.sent[0][1])
        self.assertEqual(result_exact.detail, "1_segments_0_unresolved")
        self.assertEqual(logs_exact.unique_unresolved_topic_count(), 0)

        result_over, push_over, logs_over = process_with_menu_name_length(over_limit_name_len)
        self.assertIn("担当者に確認のうえ", push_over.sent[0][1])
        self.assertEqual(result_over.detail, "1_segments_1_unresolved")
        self.assertEqual(logs_over.unique_unresolved_topic_count(), 1)

    def test_soft_length_threshold_exceeded_logs_warning_without_blocking(self):
        # character-limit-fallback-design.md「残る課題」(ソフト閾値)対応・フェーズ続き436。
        # ハード上限(5,000文字)未満・ソフト閾値(1,000文字)超過の場合、警告ログは出るが
        # seg["resolved"]は書き換わらない(保留文言への差し替えは発生せず、通常の
        # メニュー案内メッセージがそのまま送信される)ことを確認する。
        info = dict(STORE_FAQ_INFO)
        info["menu"] = [{"name": "あ" * 1100, "price_displayed": False}]
        processor, flow, push, logs = _new_processor(store_faq_info=info)

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "menu", "resolved": True}],
            }

        with self.assertLogs("cloud_function_process_event", level="WARNING") as captured:
            result = processor.process(_event("U1", "メニューと料金を教えてください"), llm_call, NOW)

        self.assertGreater(count_utf16_code_units(push.sent[0][1]), LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD)
        self.assertLessEqual(count_utf16_code_units(push.sent[0][1]), LINE_TEXT_MESSAGE_MAX_UTF16_UNITS)
        self.assertNotIn("担当者に確認のうえ", push.sent[0][1])
        self.assertEqual(result.detail, "1_segments_0_unresolved")
        self.assertEqual(logs.unique_unresolved_topic_count(), 0)
        self.assertTrue(
            any("soft length threshold" in m for m in captured.output),
            captured.output,
        )

    def test_message_within_soft_threshold_logs_no_warning(self):
        processor, flow, push, logs = _new_processor()

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "menu", "resolved": True}],
            }

        with self.assertRaises(AssertionError):
            # assertLogsは対象ロガーで何も記録されなければAssertionErrorを送出する
            # (aircon-pashaのtest_body_within_soft_threshold_logs_no_warningと同じ前提)。
            with self.assertLogs("cloud_function_process_event", level="WARNING"):
                processor.process(_event("U1", "メニューと料金を教えてください"), llm_call, NOW)

    def test_other_topic_always_falls_back_to_holding_message(self):
        # topic: "other"は店舗FAQ情報欄に対応する登録項目が存在しないため常にエスカレーションに
        # 倒す設計(hours-other-faq-topic-resolution.md参照)。resolved: trueが返っても安全側。
        processor, flow, push, logs = _new_processor()

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "other", "resolved": True}],
            }

        processor.process(_event("U1", "予約は何件まで一度に取れますか"), llm_call, NOW)
        self.assertIn("担当者に確認のうえ", push.sent[0][1])

    def test_resolved_topic_without_registered_value_falls_back_to_holding_message(self):
        # 構造化出力がresolved: trueを返しても店舗FAQ情報が未登録なら断定回答しない(安全側)。
        processor, flow, push, logs = _new_processor(store_faq_info={})

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [
                    {"topic": "parking", "resolved": True},
                    {"topic": "access", "resolved": True},
                ],
            }

        processor.process(_event("U1", "駐車場と場所を教えてください"), llm_call, NOW)
        self.assertIn("担当者に確認のうえ", push.sent[0][1])
        self.assertIn("担当者に確認のうえ", push.sent[1][1])

    def test_single_item_faq_segments_is_answered_from_template(self):
        # E10相当(2026-08-02改訂): json-schema-multi-intent-extension.mdの改訂により、
        # 厳守事項9aに基づく単一項目FAQでもfaq_segmentsを1要素配列で付与する方針になった。
        # 既存の複合質問向けループ(_handle_faq)がそのまま流用され、1通だけ自動返信される。
        processor, flow, push, logs = _new_processor()

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "parking", "resolved": True}],
            }

        result = processor.process(_event("U1", "駐車場はありますか"), llm_call, NOW)
        self.assertEqual(result.action, "faq_replied")
        self.assertEqual(result.detail, "1_segments_0_unresolved")
        self.assertEqual(len(push.sent), 1)
        self.assertEqual(push.sent[0][1], "当店: 駐車場がございます(3台分)。")

    def test_faq_without_segments_is_still_forwarded_only(self):
        # faq_segmentsが付与されないfaq intent(厳守事項9b雑談(E6等)や、2026-08-02改訂の
        # 付与ルールに実LLMが従わなかったレガシー出力)は、topic情報が無いため
        # 引き続きオーナー転送のみ(自動返信なし)の安全側フォールバックを維持する。
        processor, flow, push, logs = _new_processor()

        def llm_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "こんにちは!"), llm_call, NOW)
        self.assertEqual(result.action, "forwarded_to_owner")
        self.assertEqual(push.sent, [])


class CandidateSelectionAndDetailsTests(unittest.TestCase):
    def _present_candidates(self, processor, user_id="U1"):
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        return processor.process(_event(user_id, "来週土曜カットで"), llm_call, NOW)

    def test_selecting_a_candidate_holds_the_slot_and_sends_hold_message(self):
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "1番で"), llm_call, NOW)
        self.assertEqual(result.action, "held")
        self.assertEqual(flow.stage("U1"), "awaiting_details")
        self.assertIn("仮押さえいたしました", push.sent[-1][1])
        self.assertIn("09:00", push.sent[-1][1])

    def test_unresolvable_reply_reasks_and_keeps_stage(self):
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "うーん、どうしよう"), llm_call, NOW)
        self.assertEqual(result.action, "reask")
        self.assertEqual(flow.stage("U1"), "candidates_presented")

    def test_details_shaped_output_at_candidates_presented_stage_does_not_skip_selection(self):
        """mandatory-two-step-order-enforcement-design.md「残る課題」の検証。
        LLM出力の中身(name/menu/confirmed)が`_handle_details()`(provide_details()呼び出し)を
        誘発しそうな形(name・menu両方非null、confirmed: true)であっても、Cloud Function側の
        分岐は`self._flow.stage(user_id)`(candidates_presented)のみを見て`_handle_candidate_
        selection()`へルーティングする(intent-to-flow-mapping.md「呼び出し側ステージ前提:
        awaiting_details」)ため、`provide_details()`は呼ばれずstageもconfirmedへ飛ばないことを
        確認する。reply_textはどの候補ラベルにも一致しない文言にし、選択未了(reask)のまま
        candidates_presentedに留まることまで確認する。
        """
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)

        def llm_call():
            return {
                "intent": "new_booking", "name": "山田", "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "うーん、どうしよう"), llm_call, NOW)
        self.assertEqual(result.action, "reask")
        self.assertEqual(flow.stage("U1"), "candidates_presented")

    def test_full_flow_reaches_confirmed_with_candidate_label_in_message(self):
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "1番で"), llm_call_select, NOW)

        def llm_call_details():
            return {
                "intent": "new_booking", "name": "山田", "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "山田です、カットでお願いします"), llm_call_details, NOW)
        self.assertEqual(result.action, "confirmed")
        self.assertEqual(flow.stage("U1"), "confirmed")
        message = push.sent[-1][1]
        self.assertIn("山田様", message)
        self.assertIn("09:00", message)  # holdしたcandidateのlabelが引き継がれていること

    def test_casual_tone_hold_and_confirm_suppresses_emoji_on_second_message(self):
        # message-tone-variants.md「絵文字頻度上限」準拠。hold(1通目)は許可、confirm(2通目)は
        # 直前の絵文字使用を受けて見送られる(consume_casual_emoji_allowance()の直近2通に1回まで)。
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "1番で"), llm_call_select, NOW, tone="casual")
        hold_message = push.sent[-1][1]
        self.assertIn("🙏", hold_message)

        def llm_call_details():
            return {
                "intent": "new_booking", "name": "山田", "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        processor.process(_event("U1", "山田です、カットでお願いします"), llm_call_details, NOW, tone="casual")
        confirm_message = push.sent[-1][1]
        self.assertNotIn("🙌", confirm_message)

    def test_missing_name_or_menu_reasks_without_calling_provide_details(self):
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "1番で"), llm_call_select, NOW)

        def llm_call_incomplete():
            return {
                "intent": "new_booking", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "はい"), llm_call_incomplete, NOW)
        self.assertEqual(result.action, "reask")
        self.assertEqual(result.detail, "missing_name_or_menu")
        self.assertEqual(push.sent[-1][1], REASK_NAME_MENU_MESSAGE)
        self.assertEqual(flow.stage("U1"), "awaiting_details")

    def test_candidate_selection_carries_over_menu_when_llm_omits_it(self):
        # llm-turn-context-design.md準拠。候補選択ターンのLLM呼び出しは会話履歴を含まない
        # 単発のメッセージ処理のため、顧客が「1番で」とだけ返信しメニューを再度明示しない
        # 場合、実LLMがmenuをNoneで返す可能性がある。turn 1(新規予約検索)でキャッシュ済みの
        # メニューを引き継ぎ、hold文言のメニュー欄が空欄化しないことを確認する。
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)  # turn1: menu="カット"で検索・候補提示済み

        def llm_call_select_without_menu():
            return {
                "intent": "new_booking", "name": None, "menu": None,
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "1番で"), llm_call_select_without_menu, NOW)
        self.assertEqual(result.action, "held")
        self.assertIn("カット", push.sent[-1][1])
        self.assertEqual(flow.stage("U1"), "awaiting_details")

    def test_details_carries_over_menu_when_llm_omits_it_and_confirms(self):
        # 同上。氏名・メニュー確認ターンで顧客が「山田です」とだけ返信した場合も、
        # メニューが既知(turn1でカットと確定済み)なら再質問せずturn1のメニューで確定できる。
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "1番で"), llm_call_select, NOW)

        def llm_call_details_without_menu():
            return {
                "intent": "new_booking", "name": "山田", "menu": None,
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "山田です"), llm_call_details_without_menu, NOW)
        self.assertEqual(result.action, "confirmed")
        self.assertEqual(flow.stage("U1"), "confirmed")
        self.assertIn("山田様", push.sent[-1][1])
        self.assertIn("カット", push.sent[-1][1])

    def test_candidate_selection_falls_back_to_placeholder_when_cache_and_llm_both_miss_menu(self):
        # conversation-samples-test-cases.md N6準拠。llm-turn-context-design.md「残る課題」の
        # 境界ケース(turn1自体がキャッシュされずに終わっている異常系)を再現する。
        # _search_context_by_userを候補選択ターンの直前に明示的に消し、引き継ぎ元が無い状態で
        # LLMもmenuを返さなかった場合、仮押さえ文言が空欄(二重スペース)にならずプレースホルダ
        # 「ご予約」で補われることを確認する(confirmedには使われないため安全性には影響しない)。
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)
        processor._search_context_by_user.pop("U1", None)

        def llm_call_select_without_menu():
            return {
                "intent": "new_booking", "name": None, "menu": None,
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "1番で"), llm_call_select_without_menu, NOW)
        self.assertEqual(result.action, "held")
        self.assertIn("ご予約で仮押さえいたしました", push.sent[-1][1])
        self.assertNotIn("  ", push.sent[-1][1])
        self.assertEqual(flow.stage("U1"), "awaiting_details")

    def test_details_reasks_when_cache_and_llm_both_miss_menu(self):
        # 同上の境界ケースを_handle_details()側で確認する。候補選択ターンでキャッシュが
        # 欠けたまま(プレースホルダ表示のみで実際のメニューは不明)details確認ターンに進んだ
        # 場合、LLMもmenuを返さなければ安全側(再質問)に倒れ、不明なメニューのまま
        # confirmed: Trueにはならないことを確認する。
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)
        processor._search_context_by_user.pop("U1", None)

        def llm_call_select_without_menu():
            return {
                "intent": "new_booking", "name": None, "menu": None,
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "1番で"), llm_call_select_without_menu, NOW)

        def llm_call_details_without_menu():
            return {
                "intent": "new_booking", "name": "山田", "menu": None,
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "山田です"), llm_call_details_without_menu, NOW)
        self.assertEqual(result.action, "reask")
        self.assertEqual(result.detail, "missing_name_or_menu")
        self.assertEqual(push.sent[-1][1], REASK_NAME_MENU_MESSAGE)
        self.assertEqual(flow.stage("U1"), "awaiting_details")

    def test_booking_conflict_notifies_owner_once_and_represents_fresh_candidates(self):
        processor, flow, push, logs = _new_processor()
        self._present_candidates(processor)

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "1番で"), llm_call_select, NOW)

        # ConversationFlowStateMachine.confirm()を確実に失敗させるため、hold中の枠を
        # 横から別ユーザーの確定で奪う(BookingSlotManagerの競合シナリオを再現)。
        held_slot_key = next(iter(flow._slots._slots))
        flow._slots.release(held_slot_key)
        flow._slots.hold(held_slot_key, "OTHER_USER", NOW)
        flow._slots.confirm(held_slot_key, "OTHER_USER", NOW)

        def llm_call_details():
            return {
                "intent": "new_booking", "name": "山田", "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "山田です、カットでお願いします"), llm_call_details, NOW)
        self.assertEqual(result.action, "booking_conflict")
        self.assertTrue(result.detail.startswith("represented_"))
        # 謝罪(BOOKING_CONFLICT_RETRY_MESSAGE)に続けて、奪われた枠を除いた新しい候補一覧を送る。
        self.assertEqual(push.sent[-2][1], BOOKING_CONFLICT_RETRY_MESSAGE)
        self.assertIn("番号でお知らせください", push.sent[-1][1])
        self.assertNotIn(held_slot_key[2], push.sent[-1][1])
        self.assertEqual(flow.stage("U1"), "candidates_presented")
        # system-event-log-gap-fix.md準拠。booking_conflictはEscalationConsolidatorだけでなく
        # NotificationLogAggregator.system_event_countsにも記録される。
        self.assertEqual(logs.system_event_counts.get("booking_conflict"), 1)

        # 差し戻された候補一覧からも、通常の候補選択→hold と同じ流れで再確定できること。
        def llm_call_reselect():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        result2 = processor.process(_event("U1", "1番で"), llm_call_reselect, NOW)
        self.assertEqual(result2.action, "held")

    def test_booking_conflict_falls_back_to_apology_when_no_alternative_slot(self):
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "1番で"), llm_call_select, NOW)

        # hold中の枠を横から奪われた状況を再現しつつ、検索条件のキャッシュが無いケース
        # (再検索できない、通常は発生しないが安全側フォールバックの確認)をシミュレートする。
        held_slot_key = next(iter(flow._slots._slots))
        flow._slots.release(held_slot_key)
        flow._slots.hold(held_slot_key, "OTHER_USER", NOW)
        flow._slots.confirm(held_slot_key, "OTHER_USER", NOW)
        del processor._search_context_by_user["U1"]

        def llm_call_details():
            return {
                "intent": "new_booking", "name": "山田", "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "山田です、カットでお願いします"), llm_call_details, NOW)
        self.assertEqual(result.action, "booking_conflict")
        self.assertEqual(result.detail, "no_alternative_forwarded_to_owner")
        self.assertEqual(push.sent[-1][1], BOOKING_CONFLICT_MESSAGE)
        self.assertEqual(flow.stage("U1"), "candidates_presented")


class FirstBookingSelfCheckNotificationTests(unittest.TestCase):
    """owner-notification-channel-design.md / first-booking-self-check-notification-design.md準拠。
    店舗全体で最初の確定にのみ、owner_user_id宛にセルフチェック促し通知が1回だけ追加送信されること。
    """

    def _present_candidates(self, processor, user_id):
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        return processor.process(_event(user_id, "来週土曜カットで"), llm_call, NOW)

    def _reach_confirmed(self, processor, user_id, name="山田"):
        self._present_candidates(processor, user_id)

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event(user_id, "1番で"), llm_call_select, NOW)

        def llm_call_details():
            return {
                "intent": "new_booking", "name": name, "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        return processor.process(_event(user_id, f"{name}です、カットでお願いします"), llm_call_details, NOW)

    def test_first_confirmation_sends_self_check_to_owner(self):
        processor, flow, push, _ = _new_processor(owner_user_id="U-owner")
        result = self._reach_confirmed(processor, "U1", name="山田")

        self.assertEqual(result.action, "confirmed")
        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("最初のご予約確定", owner_messages[0])
        self.assertIn("山田様", owner_messages[0])
        # 顧客への確定メッセージの直後に送られていること(pushの最後の1件がオーナー宛)。
        self.assertEqual(push.sent[-1], ("U-owner", owner_messages[0]))

    def test_second_confirmation_does_not_resend_self_check(self):
        processor, flow, push, _ = _new_processor(owner_user_id="U-owner")
        self._reach_confirmed(processor, "U1", name="山田")
        self._reach_confirmed(processor, "U2", name="鈴木")

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)

    def test_no_owner_push_when_owner_user_id_not_configured(self):
        processor, flow, push, _ = _new_processor(owner_user_id=None)
        result = self._reach_confirmed(processor, "U1", name="山田")

        self.assertEqual(result.action, "confirmed")
        self.assertEqual([uid for uid, _ in push.sent if uid == "U-owner"], [])
        # オーナー宛が無いだけで、顧客への確定メッセージ送信自体は成功していること。
        self.assertIn("山田様", push.sent[-1][1])


class MonthlyBookingLimitNoticeNotificationTests(unittest.TestCase):
    """monthly-booking-limit-notification-design.md準拠。engine.py側の
    consume_monthly_booking_limit_notice()/get_monthly_booking_limit()/
    get_monthly_confirmed_count()は既に実装・テスト済み(test_engine.py)だが、
    Cloud Function側(_handle_details)への実配線(オーナーuserId直接1回送信)は
    未接続のまま残っていた(同設計doc5節)。first_booking_self_checkと同じ配線パターンで
    接続したことを確認する。monthly_booking_limit=6・MARGIN=5とすることで、
    1件目の確定(count=1)で即座に通知が発火する設定にしている。
    """

    def _present_candidates(self, processor, user_id):
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        return processor.process(_event(user_id, "来週土曜カットで"), llm_call, NOW)

    def _reach_confirmed(self, processor, user_id, name="山田"):
        self._present_candidates(processor, user_id)

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event(user_id, "1番で"), llm_call_select, NOW)

        def llm_call_details():
            return {
                "intent": "new_booking", "name": name, "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        return processor.process(_event(user_id, f"{name}です、カットでお願いします"), llm_call_details, NOW)

    def test_threshold_confirmation_sends_notice_to_owner(self):
        processor, flow, push, _ = _new_processor(owner_user_id="U-owner", monthly_booking_limit=6)
        result = self._reach_confirmed(processor, "U1", name="山田")

        self.assertEqual(result.action, "confirmed")
        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        limit_messages = [m for m in owner_messages if "プラン上限" in m]
        self.assertEqual(len(limit_messages), 1)
        self.assertIn("1件になりました", limit_messages[0])
        self.assertIn("6件", limit_messages[0])

    def test_no_notice_when_monthly_booking_limit_not_configured(self):
        processor, flow, push, _ = _new_processor(owner_user_id="U-owner", monthly_booking_limit=None)
        self._reach_confirmed(processor, "U1", name="山田")

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual([m for m in owner_messages if "プラン上限" in m], [])

    def test_second_confirmation_in_same_month_does_not_resend_notice(self):
        processor, flow, push, _ = _new_processor(owner_user_id="U-owner", monthly_booking_limit=6)
        self._reach_confirmed(processor, "U1", name="山田")
        self._reach_confirmed(processor, "U2", name="鈴木")

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len([m for m in owner_messages if "プラン上限" in m]), 1)

    def test_no_owner_push_when_owner_user_id_not_configured(self):
        processor, flow, push, _ = _new_processor(owner_user_id=None, monthly_booking_limit=6)
        result = self._reach_confirmed(processor, "U1", name="山田")

        self.assertEqual(result.action, "confirmed")
        self.assertEqual([uid for uid, _ in push.sent if uid == "U-owner"], [])


class CancelIntentTests(unittest.TestCase):
    """cancel-intent-handling-design.md準拠。会話のstageごとにcancel intentの挙動を検証する。"""

    def _present_candidates(self, processor, user_id="U1"):
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        return processor.process(_event(user_id, "来週土曜カットで"), llm_call, NOW)

    def _select_first_candidate(self, processor, user_id="U1"):
        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        return processor.process(_event(user_id, "1番で"), llm_call, NOW)

    def _confirm_details(self, processor, user_id="U1", name="山田"):
        def llm_call():
            return {
                "intent": "new_booking", "name": name, "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        return processor.process(_event(user_id, f"{name}です、カットでお願いします"), llm_call, NOW)

    def _cancel(self, processor, user_id="U1"):
        def llm_call():
            return {
                "intent": "cancel", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": True,
            }

        return processor.process(_event(user_id, "キャンセルでお願いします"), llm_call, NOW)

    def test_cancel_with_no_active_state_is_forwarded_to_owner(self):
        processor, flow, push, logs = _new_processor()

        result = self._cancel(processor)
        self.assertEqual(result.action, "forwarded_to_owner")
        self.assertEqual(result.detail, "cancel_not_found")
        self.assertIn("確認できな", push.sent[-1][1])
        self.assertIsNone(flow.stage("U1"))
        # system-event-log-gap-fix.md準拠。cancel_not_foundもNotificationLogAggregatorに記録される。
        self.assertEqual(logs.system_event_counts.get("cancel_not_found"), 1)

    def test_cancel_while_candidates_presented_clears_state_without_owner_notice(self):
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)
        slots_before = dict(flow._slots._slots)

        result = self._cancel(processor)
        self.assertEqual(result.action, "cancelled")
        self.assertEqual(result.detail, "candidates_presented")
        self.assertIsNone(flow.stage("U1"))
        self.assertIn("中止", push.sent[-1][1])
        # candidates_presentedの段階ではまだhold()していないため、枠の状態は変化しない。
        self.assertEqual(dict(flow._slots._slots), slots_before)

    def test_cancel_while_awaiting_details_releases_the_held_slot(self):
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)
        self._select_first_candidate(processor)
        held_slot_key = next(iter(flow._slots._slots))
        self.assertEqual(flow._slots.status(held_slot_key, NOW), "pending")

        result = self._cancel(processor)
        self.assertEqual(result.action, "cancelled")
        self.assertEqual(result.detail, "awaiting_details")
        self.assertIsNone(flow.stage("U1"))
        self.assertIsNone(flow._slots.status(held_slot_key, NOW))
        self.assertIn("中止", push.sent[-1][1])

    def test_cancel_after_confirmed_releases_slot_and_notifies_owner(self):
        processor, flow, push, logs = _new_processor()
        self._present_candidates(processor)
        self._select_first_candidate(processor)
        self._confirm_details(processor, name="山田")
        confirmed_slot_key = next(iter(flow._slots._slots))
        self.assertEqual(flow._slots.status(confirmed_slot_key, NOW), "confirmed")

        result = self._cancel(processor)
        self.assertEqual(result.action, "cancelled")
        self.assertEqual(result.detail, "confirmed")
        self.assertIsNone(flow.stage("U1"))
        self.assertIsNone(flow._slots.status(confirmed_slot_key, NOW))
        message = push.sent[-1][1]
        self.assertIn("キャンセルを承りました", message)
        self.assertIn("09:00", message)

        # 確定済みキャンセルはEscalationConsolidator経由でオーナーに即時通知される
        # (candidates_presented/awaiting_detailsの段階とは異なり、外部予約記録の更新が必要なため)。
        window = flow._consolidator._windows["U1"]
        self.assertEqual(window.last_event_at, NOW)
        # system-event-log-gap-fix.md準拠。booking_cancelledもNotificationLogAggregatorに記録される。
        self.assertEqual(logs.system_event_counts.get("booking_cancelled"), 1)


class ChangeIntentTests(unittest.TestCase):
    """change-intent-handling-design.md準拠。会話のstageごとにchange intentの挙動を検証する
    (旧枠の解放部分はCancelIntentTestsと対称だが、changeは会話を終わらせず新規候補検索へ
    そのまま接続する点が異なる)。
    """

    def _present_candidates(self, processor, user_id="U1"):
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        return processor.process(_event(user_id, "来週土曜カットで"), llm_call, NOW)

    def _select_first_candidate(self, processor, user_id="U1"):
        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        return processor.process(_event(user_id, "1番で"), llm_call, NOW)

    def _confirm_details(self, processor, user_id="U1", name="山田"):
        def llm_call():
            return {
                "intent": "new_booking", "name": name, "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        return processor.process(_event(user_id, f"{name}です、カットでお願いします"), llm_call, NOW)

    def _change(self, processor, user_id="U1", date_range_day=None, menu="カット"):
        day = date_range_day or NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call():
            return {
                "intent": "change", "name": None, "menu": menu,
                "datetime_candidate": "来週土曜の別の時間に変更したい", "confirmed": False,
                "needs_owner_check": True,
                "requested_date_range": {"start": day.isoformat(), "end": day.isoformat()},
            }

        return processor.process(_event(user_id, "来週土曜の別の時間に変更できますか"), llm_call, NOW)

    def test_change_with_no_active_state_is_forwarded_to_owner(self):
        processor, flow, push, logs = _new_processor()

        result = self._change(processor)
        self.assertEqual(result.action, "forwarded_to_owner")
        self.assertEqual(result.detail, "change_not_found")
        self.assertIn("確認できな", push.sent[-1][1])
        self.assertIsNone(flow.stage("U1"))
        # system-event-log-gap-fix.md準拠。change_not_foundもNotificationLogAggregatorに記録される。
        self.assertEqual(logs.system_event_counts.get("change_not_found"), 1)

    def test_change_while_candidates_presented_re_searches_without_release_notice(self):
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)
        slots_before = dict(flow._slots._slots)
        sent_before_change = len(push.sent)

        result = self._change(processor)
        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")
        # candidates_presentedの段階ではまだhold()していないため、枠の状態は変化しない。
        self.assertEqual(dict(flow._slots._slots), slots_before)
        # 解放すべき実体が無いため「取り消した」旨の案内なしに、新しい候補一覧のみ1通届く。
        self.assertEqual(len(push.sent) - sent_before_change, 1)
        self.assertIn("番号でお知らせください", push.sent[-1][1])

    def test_change_while_awaiting_details_releases_the_held_slot_then_represents_candidates(self):
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)
        self._select_first_candidate(processor)
        held_slot_key = next(iter(flow._slots._slots))
        self.assertEqual(flow._slots.status(held_slot_key, NOW), "pending")

        result = self._change(processor)
        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")
        self.assertIsNone(flow._slots.status(held_slot_key, NOW))
        self.assertIn("取り消し", push.sent[-2][1])
        self.assertIn("番号でお知らせください", push.sent[-1][1])

    def test_change_after_confirmed_releases_slot_notifies_owner_then_represents_candidates(self):
        processor, flow, push, logs = _new_processor()
        self._present_candidates(processor)
        self._select_first_candidate(processor)
        self._confirm_details(processor, name="山田")
        confirmed_slot_key = next(iter(flow._slots._slots))
        self.assertEqual(flow._slots.status(confirmed_slot_key, NOW), "confirmed")

        result = self._change(processor)
        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")
        self.assertIsNone(flow._slots.status(confirmed_slot_key, NOW))
        message = push.sent[-2][1]
        self.assertIn("取り消し", message)
        self.assertIn("09:00", message)
        self.assertIn("番号でお知らせください", push.sent[-1][1])

        # cancelと同じくEscalationConsolidator経由でオーナーに即時通知される
        # (外部予約記録の更新が必要なため。escalation_reasonはbooking_change_startedで
        # cancelのbooking_cancelledと区別する)。
        window = flow._consolidator._windows["U1"]
        self.assertEqual(window.last_event_at, NOW)
        # system-event-log-gap-fix.md準拠。booking_change_startedもNotificationLogAggregatorに記録される。
        self.assertEqual(logs.system_event_counts.get("booking_change_started"), 1)

    def test_change_after_confirmed_with_no_new_candidates_uses_change_specific_reask(self):
        """change-intent-handling-design.mdの「残る課題」で指摘していた、change後の新規候補
        検索が0件だった場合の文言出し分け。旧予約を解放済み(confirmed→release)であるにも
        かかわらず新しい候補が見つからない場合は、通常のREASK_DATE_RANGE_MESSAGEではなく
        「以前のご予約は取り消し済み」である旨を含むCHANGE_NO_CANDIDATES_MESSAGEを送る。
        """
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)
        self._select_first_candidate(processor)
        self._confirm_details(processor, name="山田")
        confirmed_slot_key = next(iter(flow._slots._slots))
        self.assertEqual(flow._slots.status(confirmed_slot_key, NOW), "confirmed")

        # 新規候補検索が確実に0件になるよう、既に過ぎた日付をrequested_date_rangeに指定する。
        past_day = NOW.date() - timedelta(days=1)
        result = self._change(processor, date_range_day=past_day)

        self.assertEqual(result.action, "reask")
        self.assertEqual(result.detail, "no_date_range_or_no_candidates_change")
        # 旧予約は既にreleaseされている(通常のchange成功時と変わらない)。
        self.assertIsNone(flow._slots.status(confirmed_slot_key, NOW))
        # 「取り消した」旨の案内 → 新候補0件時のchange専用文言、の順に2通届く。
        self.assertIn("取り消し", push.sent[-2][1])
        self.assertEqual(push.sent[-1][1], CHANGE_NO_CANDIDATES_MESSAGE)

    def test_change_while_candidates_presented_with_no_new_candidates_uses_generic_reask(self):
        """旧予約を解放していない(candidates_presented、まだhold()していない)場合は
        「取り消した」実体が無いため、change専用文言ではなく通常のREASK_DATE_RANGE_MESSAGEで
        聞き直す(CHANGE_NO_CANDIDATES_MESSAGEの「以前のご予約は取り消し済み」は不正確なため)。
        """
        processor, _, push, _ = _new_processor()
        self._present_candidates(processor)

        past_day = NOW.date() - timedelta(days=1)
        result = self._change(processor, date_range_day=past_day)

        self.assertEqual(result.action, "reask")
        self.assertEqual(result.detail, "no_date_range_or_no_candidates")
        self.assertEqual(push.sent[-1][1], REASK_DATE_RANGE_MESSAGE)

    def test_change_after_confirmed_with_menu_not_mentioned_uses_change_specific_reask(self):
        """menu-unmentioned-vs-unregistered-design.md「既知の限界」で指摘していた、change経由で
        _start_new_booking()に入りメニューが未言及だった場合の文言出し分け。旧予約を解放済み
        (confirmed→release)であるにもかかわらずメニューが不明な場合は、通常のREASK_MENU_MESSAGE
        ではなく「以前のご予約は取り消し済み」である旨を含むCHANGE_REASK_MENU_MESSAGEを送る。
        """
        processor, flow, push, _ = _new_processor()
        self._present_candidates(processor)
        self._select_first_candidate(processor)
        self._confirm_details(processor, name="山田")
        confirmed_slot_key = next(iter(flow._slots._slots))
        self.assertEqual(flow._slots.status(confirmed_slot_key, NOW), "confirmed")

        result = self._change(processor, menu=None)

        self.assertEqual(result.action, "reask")
        self.assertEqual(result.detail, "menu_not_mentioned_change")
        # 旧予約は既にreleaseされている(通常のchange成功時と変わらない)。
        self.assertIsNone(flow._slots.status(confirmed_slot_key, NOW))
        # 「取り消した」旨の案内 → メニュー未言及時のchange専用文言、の順に2通届く。
        self.assertIn("取り消し", push.sent[-2][1])
        self.assertEqual(push.sent[-1][1], CHANGE_REASK_MENU_MESSAGE)

    def test_change_while_candidates_presented_with_menu_not_mentioned_uses_generic_reask(self):
        """旧予約を解放していない(candidates_presented、まだhold()していない)場合は
        「取り消した」実体が無いため、change専用文言ではなく通常のREASK_MENU_MESSAGEで
        聞き直す(test_change_while_candidates_presented_with_no_new_candidates_uses_generic_reask
        と対称)。
        """
        processor, _, push, _ = _new_processor()
        self._present_candidates(processor)

        result = self._change(processor, menu=None)

        self.assertEqual(result.action, "reask")
        self.assertEqual(result.detail, "menu_not_mentioned")
        self.assertEqual(push.sent[-1][1], REASK_MENU_MESSAGE)


class ConfirmedReplyRecordingTests(unittest.TestCase):
    """customer-reply-detection-design.md準拠。confirmed状態の会話へメッセージが届いた
    事実がConfirmedReplyRecorderへ記録されることを検証する。
    """

    def _reach_confirmed(self, processor, user_id="U1"):
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call_present():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        processor.process(_event(user_id, "来週土曜カットで"), llm_call_present, NOW)

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event(user_id, "1番で"), llm_call_select, NOW)

        def llm_call_details():
            return {
                "intent": "new_booking", "name": "山田", "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        processor.process(_event(user_id, "山田です、カットでお願いします"), llm_call_details, NOW)

    def test_message_while_confirmed_is_recorded_regardless_of_intent(self):
        recorder = InMemoryConfirmedReplyRecorder()
        processor, flow, push, _ = _new_processor(confirmed_reply_recorder=recorder)
        self._reach_confirmed(processor)
        self.assertEqual(flow.stage("U1"), "confirmed")
        self.assertEqual(recorder.recorded, [])  # 確定直後はまだ返信していない

        def llm_call_faq():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "parking", "resolved": True}],
            }

        later = NOW + timedelta(hours=2)
        processor.process(_event("U1", "駐車場ありますか"), llm_call_faq, later)
        self.assertEqual(recorder.recorded, [("U1", later)])
        # faq返信自体はconfirmed後の通常経路のまま継続する(記録は副作用として追加されるのみ)。
        self.assertTrue(any("駐車場" in text for _, text in push.sent))

    def test_second_message_overwrites_with_latest_timestamp(self):
        recorder = InMemoryConfirmedReplyRecorder()
        processor, flow, _, _ = _new_processor(confirmed_reply_recorder=recorder)
        self._reach_confirmed(processor)

        def llm_call_escalation():
            return {
                "intent": "escalation", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": True,
            }

        first_reply = NOW + timedelta(hours=1)
        second_reply = NOW + timedelta(hours=3)
        processor.process(_event("U1", "ありがとうございます"), llm_call_escalation, first_reply)
        processor.process(_event("U1", "体調が心配です"), llm_call_escalation, second_reply)
        self.assertEqual(recorder.recorded, [("U1", first_reply), ("U1", second_reply)])

    def test_not_recorded_before_confirmed_stage(self):
        recorder = InMemoryConfirmedReplyRecorder()
        processor, flow, _, _ = _new_processor(confirmed_reply_recorder=recorder)

        def llm_call_present():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {
                    "start": (NOW.date() + timedelta(days=5)).isoformat(),
                    "end": (NOW.date() + timedelta(days=5)).isoformat(),
                },
            }

        processor.process(_event("U1", "来週土曜カットで"), llm_call_present, NOW)
        self.assertEqual(flow.stage("U1"), "candidates_presented")
        self.assertEqual(recorder.recorded, [])

    def test_reminder_replied_recorded_in_record_store_when_confirmed(self):
        # booking-record-store-design.md「MVPスコープの範囲外として残す点」だった
        # reminder_replied配線を検証する。confirmed_reply_recorder(Firestore向け)を
        # 指定しなくても、record_storeだけでreminder_repliedが更新されることを確認する
        # (GCP接続無しで動作する点が本配線の狙いのため)。
        store = InMemoryBookingRecordStore()
        processor, flow, push, _ = _new_processor(record_store=store)
        self._reach_confirmed(processor)

        records_before = store.customer_records("山田")
        self.assertFalse(records_before[0].reminder_replied)

        def llm_call_faq():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "parking", "resolved": True}],
            }

        processor.process(_event("U1", "駐車場ありますか"), llm_call_faq, NOW + timedelta(hours=2))

        records_after = store.customer_records("山田")
        self.assertTrue(records_after[0].reminder_replied)

    def test_reminder_replied_not_touched_without_record_store(self):
        # record_store未指定(confirmed_reply_recorderのみ指定)でも例外なく動作する(後方互換)。
        recorder = InMemoryConfirmedReplyRecorder()
        processor, flow, push, _ = _new_processor(confirmed_reply_recorder=recorder)
        self._reach_confirmed(processor)

        def llm_call_faq():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "parking", "resolved": True}],
            }

        processor.process(_event("U1", "駐車場ありますか"), llm_call_faq, NOW + timedelta(hours=2))
        self.assertEqual(recorder.recorded, [("U1", NOW + timedelta(hours=2))])

    def test_recorder_is_optional_and_defaults_to_no_op(self):
        processor, flow, push, _ = _new_processor()  # confirmed_reply_recorder未指定
        self._reach_confirmed(processor)

        def llm_call_faq():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
                "faq_segments": [{"topic": "parking", "resolved": True}],
            }

        # recorder未指定でも例外にならず、通常の返信処理は継続すること。
        result = processor.process(_event("U1", "駐車場ありますか"), llm_call_faq, NOW)
        self.assertEqual(result.action, "faq_replied")


class FailForUserPushClient(InMemoryLinePushClient):
    """指定したuser_id宛の送信のみ常に失敗させる検証用クライアント。
    _send()の「オーナー自身への送信失敗時は再帰しない」ガードを検証するために使う。
    """

    def __init__(self, failing_user_id: str) -> None:
        super().__init__()
        self._failing_user_id = failing_user_id

    def send_message(self, user_id: str, text: str) -> None:
        if user_id == self._failing_user_id:
            raise LinePushDeliveryError("simulated failure")
        super().send_message(user_id, text)


class OwnerEscalationNotificationTests(unittest.TestCase):
    """owner-notification-channel-design.mdの残課題だった「EscalationConsolidator/
    NotificationLogAggregatorが返す通知を実際にオーナーへpushする配線」のテスト。
    """

    def _escalation_llm_call(self, reason=None, feature_hint=None):
        def call():
            output = {
                "intent": "escalation", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": True,
            }
            if reason:
                output["escalation_reason"] = reason
            if feature_hint:
                output["feature_hint"] = feature_hint
            return output

        return call

    def test_escalation_notifies_owner_with_consultation_label(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        result = processor.process(
            _event("U1", "施術で肌荒れしたんですが大丈夫でしょうか"), self._escalation_llm_call(), NOW
        )

        self.assertEqual(result.action, "escalation_replied")
        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("【要確認】", owner_messages[0])
        self.assertIn("予約以外のご相談", owner_messages[0])
        self.assertIn("お客様", owner_messages[0])

    def test_unimplemented_feature_notification_includes_feature_hint(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        processor.process(
            _event("U1", "予約時に前払いできますか"),
            self._escalation_llm_call("unimplemented_feature", "デポジット決済"),
            NOW,
        )

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("未対応機能に関するお問い合わせ", owner_messages[0])
        self.assertIn("デポジット決済", owner_messages[0])

    def test_chitchat_like_forward_does_not_notify_owner(self):
        # E6相当(9b雑談、needs_owner_check: false)。forwarded_to_ownerにはなるが
        # オーナーへの実pushは対象外(EscalationConsolidatorのウィンドウ管理には乗る)。
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        def chitchat_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "こんにちは!"), chitchat_call, NOW)

        self.assertEqual(result.action, "forwarded_to_owner")
        self.assertEqual([uid for uid, _ in push.sent if uid == "U-owner"], [])

    def test_unresolved_faq_segment_notifies_owner_with_topic_label(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        def faq_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": True,
                "faq_segments": [
                    {"topic": "parking", "resolved": True},
                    {"topic": "payment", "resolved": False},
                ],
            }

        processor.process(_event("U2", "駐車場ある?電子マネーは使える?"), faq_call, NOW)

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("未登録FAQへのお問い合わせ", owner_messages[0])
        self.assertIn("支払い方法", owner_messages[0])

    def test_unresolved_menu_faq_segment_notifies_owner_with_japanese_label(self):
        # menu-pricing-faq-topic-decision.mdでfaq_segmentsのtopicに"menu"が追加された際、
        # FAQ_TOPIC_LABELS(escalation-notification-templates.md「topicラベル対応表」実装)への
        # 反映が漏れており、未登録メニューFAQのオーナー通知が生の"menu"文字列のまま
        # 表示されてしまう記載漏れ・実装漏れがあった(2026-09-14に発見・修正)。
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        def faq_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": True,
                "faq_segments": [{"topic": "menu", "resolved": False}],
            }

        processor.process(_event("U3", "メニューと料金を教えてください"), faq_call, NOW)

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("未登録FAQへのお問い合わせ", owner_messages[0])
        self.assertIn("メニュー・料金表", owner_messages[0])
        self.assertNotIn("(menu)", owner_messages[0])

    def test_unregistered_menu_notifies_owner(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "フェイシャル",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
            }

        result = processor.process(_event("U1", "フェイシャルで予約したいです"), llm_call, NOW)

        self.assertEqual(result.detail, "unregistered_menu")
        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("未登録メニューでのご予約希望", owner_messages[0])

    def test_line_push_failed_notifies_owner(self):
        push = FlakyLinePushClient(fail_count=2)
        processor, flow, push, logs = _new_processor(push_client=push, owner_user_id="U-owner")

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "予約したいです"), llm_call, NOW)

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("LINE送信エラー", owner_messages[0])

    def test_owner_push_failure_does_not_recurse(self):
        push = FailForUserPushClient(failing_user_id="U-owner")
        processor, flow, push, logs = _new_processor(push_client=push, owner_user_id="U-owner")

        # 例外なく完了すれば_send()の再帰防止ガードが機能している。
        result = processor.process(
            _event("U1", "施術で肌荒れしたんですが大丈夫でしょうか"), self._escalation_llm_call(), NOW
        )

        self.assertEqual(result.action, "escalation_replied")
        self.assertEqual([uid for uid, _ in push.sent if uid == "U-owner"], [])
        self.assertEqual(logs.system_event_counts.get("line_push_failed"), 1)

    def test_escalation_notification_quotes_raw_customer_message(self):
        # escalation-notification-templates.md「次のステップ候補」で残っていた会話要約フィールドの
        # 検討結論(LLM要約フィールドは追加せず、Cloud Function Bが既に持つ顧客の生メッセージ本文を
        # そのまま引用する)を確認する。
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        processor.process(
            _event("U1", "施術で肌荒れしたんですが大丈夫でしょうか"), self._escalation_llm_call(), NOW
        )

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("「施術で肌荒れしたんですが大丈夫でしょうか」といった内容です。", owner_messages[0])
        self.assertNotIn("詳細はLINEトーク画面で内容をご確認ください。", owner_messages[0])

    def test_cancel_not_found_notification_quotes_raw_customer_message(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        def cancel_call():
            return {
                "intent": "cancel", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "予約キャンセルしたいんですが"), cancel_call, NOW)

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("「予約キャンセルしたいんですが」といった内容です。", owner_messages[0])


class EscalationWindowFlushTests(unittest.TestCase):
    """owner-notification-channel-design.mdの残課題だったflush_escalation_windows()
    (Cloud Scheduler経由のまとめ通知)のテスト。
    """

    def _escalation_llm_call(self, reason=None, feature_hint=None):
        def call():
            output = {
                "intent": "escalation", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": True,
            }
            if reason:
                output["escalation_reason"] = reason
            if feature_hint:
                output["feature_hint"] = feature_hint
            return output

        return call

    def test_second_escalation_within_window_is_queued_then_flushed_as_digest(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        processor.process(_event("U1", "肌荒れの相談"), self._escalation_llm_call(), NOW)
        self.assertEqual(len([t for uid, t in push.sent if uid == "U-owner"]), 1)

        # 5分ウィンドウ内の2回目は即時通知されずキューに貯まる。
        processor.process(
            _event("U1", "デポジット決済できますか"),
            self._escalation_llm_call("unimplemented_feature", "デポジット決済"),
            NOW + timedelta(minutes=2),
        )
        self.assertEqual(len([t for uid, t in push.sent if uid == "U-owner"]), 1)

        sent = processor.flush_escalation_windows(NOW + timedelta(minutes=6))

        self.assertEqual(sent, 1)
        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 2)
        self.assertIn("【まとめてご確認】", owner_messages[-1])
        self.assertIn("未対応機能に関するお問い合わせ", owner_messages[-1])

    def test_flush_returns_zero_when_owner_not_configured(self):
        processor, flow, push, logs = _new_processor(owner_user_id=None)
        processor.process(_event("U1", "肌荒れの相談"), self._escalation_llm_call(), NOW)

        sent = processor.flush_escalation_windows(NOW + timedelta(minutes=6))

        self.assertEqual(sent, 0)

    def test_flush_skips_window_with_only_non_notable_events(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        def chitchat_call():
            return {
                "intent": "faq", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "こんにちは!"), chitchat_call, NOW)
        processor.process(_event("U1", "(URLのみのメッセージ)"), chitchat_call, NOW + timedelta(minutes=1))

        sent = processor.flush_escalation_windows(NOW + timedelta(minutes=6))

        self.assertEqual(sent, 0)
        self.assertEqual([uid for uid, _ in push.sent if uid == "U-owner"], [])


class MaybeRunEscalationFlushTests(unittest.TestCase):
    """escalation-digest-flush-trigger-design.md準拠。flush_escalation_windows()の
    Webhook便乗トリガー(maybe_run_escalation_flush())の間引き挙動のテスト。
    """

    def _escalation_llm_call(self):
        def call():
            return {
                "intent": "escalation", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": True,
            }

        return call

    def test_throttles_within_min_interval_then_flushes_after(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")

        processor.process(_event("U1", "肌荒れの相談"), self._escalation_llm_call(), NOW)
        processor.process(
            _event("U1", "デポジット決済できますか"), self._escalation_llm_call(), NOW + timedelta(minutes=2)
        )

        first = processor.maybe_run_escalation_flush(NOW)
        self.assertEqual(first, 0)  # まだウィンドウ(5分)が閉じていない

        skipped = processor.maybe_run_escalation_flush(NOW + timedelta(seconds=30))
        self.assertIsNone(skipped)  # ESCALATION_FLUSH_MIN_INTERVAL(1分)未満は間引き対象

        third = processor.maybe_run_escalation_flush(NOW + timedelta(minutes=6))
        self.assertEqual(third, 1)  # 間引き対象外になり、閉じたウィンドウがまとめて送られる
        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 2)
        self.assertIn("【まとめてご確認】", owner_messages[-1])


class FlowInternalEventOwnerNotificationTests(unittest.TestCase):
    """escalation-notification-templates.md「次のステップ候補」準拠。
    ConversationFlowStateMachine内部(booking_conflict/candidate_selection_unresolved/
    booking_cancelled/booking_change_started)から発火するイベントが、owner_notify_actions経由で
    実際にオーナーへpushされるようになったことを確認する。owner_user_id未設定のテストでは
    従来通りEscalationConsolidatorのウィンドウ記録のみを既存テストで確認済みのため、
    ここではowner_user_id="U-owner"を設定して実際のpushの有無まで検証する。
    """

    def _present_candidates(self, processor, user_id="U1"):
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        return processor.process(_event(user_id, "来週土曜カットで"), llm_call, NOW)

    def _select_first_candidate(self, processor, user_id="U1"):
        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        return processor.process(_event(user_id, "1番で"), llm_call, NOW)

    def _confirm_details(self, processor, user_id="U1", name="山田"):
        def llm_call():
            return {
                "intent": "new_booking", "name": name, "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        return processor.process(_event(user_id, f"{name}です、カットでお願いします"), llm_call, NOW)

    def test_booking_conflict_pushes_owner_notification(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")
        self._present_candidates(processor)
        self._select_first_candidate(processor)

        # 別ユーザーの確定で横から枠を奪い、confirm()を確実に失敗させる
        # (test_booking_conflict_notifies_owner_once_and_represents_fresh_candidatesと同じ手法)。
        held_slot_key = next(iter(flow._slots._slots))
        flow._slots.release(held_slot_key)
        flow._slots.hold(held_slot_key, "OTHER_USER", NOW)
        flow._slots.confirm(held_slot_key, "OTHER_USER", NOW)

        self._confirm_details(processor, name="山田")

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("予約枠の競合(システム)", owner_messages[0])
        self.assertEqual(logs.system_event_counts.get("booking_conflict"), 1)
        # 会話要約フィールド検討の結論(_dispatch_flow_notify_actionsのdocstring参照)により、
        # システム内部イベントは特定の顧客メッセージの引用ではなく従来通りの案内文言のままとなる。
        self.assertIn("詳細はLINEトーク画面で内容をご確認ください。", owner_messages[0])

    def test_candidate_selection_unresolved_pushes_owner_notification(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")
        self._present_candidates(processor)

        def unresolvable_llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": False,
            }

        # RECONFIRM_MAX_ATTEMPTS(=2)回までは再確認文言のみで、owner_notify_actionsは空。
        for _ in range(2):
            processor.process(_event("U1", "うーん、どうしよう"), unresolvable_llm_call, NOW)
        self.assertEqual([uid for uid, _ in push.sent if uid == "U-owner"], [])

        # 3回目でcandidate_selection_unresolvedが発火し、オーナーへ即時pushされる。
        processor.process(_event("U1", "うーん、どうしよう"), unresolvable_llm_call, NOW)

        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        self.assertEqual(len(owner_messages), 1)
        self.assertIn("候補選択が確定しなかった(システム)", owner_messages[0])
        self.assertEqual(logs.system_event_counts.get("candidate_selection_unresolved"), 1)

    def test_cancel_after_confirmed_pushes_owner_notification(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")
        self._present_candidates(processor)
        self._select_first_candidate(processor)
        self._confirm_details(processor, name="山田")

        def cancel_llm_call():
            return {
                "intent": "cancel", "name": None, "menu": None,
                "datetime_candidate": None, "confirmed": False, "needs_owner_check": True,
            }

        processor.process(_event("U1", "キャンセルでお願いします"), cancel_llm_call, NOW)

        # この会話は店舗全体で最初の確定でもあるため、consume_first_booking_self_check()由来の
        # 別メッセージもオーナーへ届く(first-booking-self-check-notification-design.md)。
        # ここで見たいのはbooking_cancelledの即時通知そのものなので、該当メッセージだけを見る。
        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        cancel_messages = [m for m in owner_messages if "予約キャンセル(確定分)" in m]
        self.assertEqual(len(cancel_messages), 1)
        self.assertIn("山田様", cancel_messages[0])
        self.assertEqual(logs.system_event_counts.get("booking_cancelled"), 1)

    def test_change_after_confirmed_pushes_owner_notification(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")
        self._present_candidates(processor)
        self._select_first_candidate(processor)
        self._confirm_details(processor, name="山田")

        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def change_llm_call():
            return {
                "intent": "change", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜の別の時間に変更したい", "confirmed": False,
                "needs_owner_check": True,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        processor.process(_event("U1", "来週土曜の別の時間に変更できますか"), change_llm_call, NOW)

        # cancelと同じく、この会話は店舗全体で最初の確定でもあるため
        # 別途first-booking-self-check通知も届く。ここではbooking_change_started分のみ見る。
        owner_messages = [text for uid, text in push.sent if uid == "U-owner"]
        change_messages = [m for m in owner_messages if "予約変更(旧予約解放)" in m]
        self.assertEqual(len(change_messages), 1)
        self.assertIn("山田様", change_messages[0])
        self.assertEqual(logs.system_event_counts.get("booking_change_started"), 1)


class FollowUnfollowEventTests(unittest.TestCase):
    """follow-unfollow-event-handling-design.md準拠。dispatch_process_event()の
    type別振り分けと、process_follow_event()/process_unfollow_event()の挙動を検証する。
    """

    def test_dispatch_routes_message_event_to_process(self):
        processor, flow, push, _ = _new_processor()
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        event = {"type": "message", **_event("U1", "来週土曜カットで")}
        result = dispatch_process_event(processor, event, llm_call, NOW)
        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")

    def test_dispatch_routes_follow_event_and_sends_welcome_message(self):
        processor, flow, push, _ = _new_processor()
        event = {"type": "follow", "source": {"userId": "U1"}}

        result = dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertEqual(result.reply_sent, True)
        self.assertEqual(push.sent, [("U1", format_follow_welcome_message())])
        # follow単体では会話フローの状態を一切作らない。
        self.assertIsNone(flow.stage("U1"))

    def test_follow_event_without_user_id_sends_nothing(self):
        processor, _, push, _ = _new_processor()
        event = {"type": "follow", "source": {}}

        result = dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertEqual(result.reply_sent, False)
        self.assertEqual(push.sent, [])

    def test_follow_event_with_store_name_provider_includes_business_name(self):
        processor, _, push, _ = _new_processor(
            store_name_provider=InMemoryStoreNameProvider("〇〇美容室")
        )
        event = {"type": "follow", "source": {"userId": "U1"}}

        result = dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertEqual(result.reply_sent, True)
        self.assertEqual(
            push.sent, [("U1", format_follow_welcome_message("〇〇美容室"))]
        )
        self.assertIn("〇〇美容室にご登録ありがとうございます!", push.sent[0][1])

    def test_follow_event_with_unset_store_name_provider_falls_back_to_generic_greeting(self):
        processor, _, push, _ = _new_processor(
            store_name_provider=InMemoryStoreNameProvider("")
        )
        event = {"type": "follow", "source": {"userId": "U1"}}

        dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertEqual(push.sent, [("U1", format_follow_welcome_message())])

    def test_dispatch_routes_unfollow_event_without_touching_state(self):
        processor, flow, push, logs = _new_processor(owner_user_id="U-owner")
        self._reach_confirmed(processor, flow)
        slots_before = dict(flow._slots._slots)
        push.sent.clear()

        event = {"type": "unfollow", "source": {"userId": "U1"}}
        result = dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertEqual(result.handled, True)
        # 会話状態・予約枠・通知ログのいずれも変更しない。
        self.assertEqual(flow.stage("U1"), "confirmed")
        self.assertEqual(dict(flow._slots._slots), slots_before)
        self.assertEqual(logs.system_event_counts.get("line_push_failed"), None)
        # LINEへの返信・オーナー通知も一切発生しない。
        self.assertEqual(push.sent, [])

    def test_unfollow_event_without_user_id_is_still_handled(self):
        # userId欠落時も安全側で何もしないだけで、処理自体は正常終了する
        # (followと異なり、unfollow側はそもそも送信を行わないため分岐不要)。
        processor, _, push, _ = _new_processor()
        event = {"type": "unfollow", "source": {}}

        result = dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertEqual(result.handled, True)
        self.assertEqual(push.sent, [])

    def test_dispatch_ignores_unknown_event_type(self):
        processor, _, push, _ = _new_processor()
        event = {"type": "postback", "source": {"userId": "U1"}}

        result = dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertIsInstance(result, DispatchResult)
        self.assertEqual(result.action, "ignored")
        self.assertEqual(result.detail, "postback")
        self.assertEqual(push.sent, [])

    def test_dispatch_ignores_event_with_missing_type(self):
        processor, _, push, _ = _new_processor()
        event = {"source": {"userId": "U1"}}

        result = dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertEqual(result.action, "ignored")
        self.assertEqual(result.detail, "unknown")

    # blocked-but-billing-detection-design.md 1節準拠。owner_user_idと一致する
    # follow/unfollowでのみowner_is_followingが更新されることを検証する。

    def test_owner_follow_event_sets_owner_is_following_true(self):
        store = InMemoryStoreProfileStore()
        store.set_owner_is_following(STORE_ID, False)
        processor, _, _, _ = _new_processor(owner_user_id="U-owner", store_profile=store)

        event = {"type": "follow", "source": {"userId": "U-owner"}}
        dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertTrue(store.get_owner_is_following(STORE_ID))

    # blocked-but-billing-owner-email-notification-design.md 5節「クリア配線」
    # (フェーズ続き178)準拠。オーナー本人の再フォロー時、`blocked_but_billing_owner_
    # notified_at`が設定済みであればあわせてクリアされることを検証する。

    def test_owner_follow_event_clears_blocked_but_billing_owner_notified_at(self):
        store = InMemoryStoreProfileStore()
        store.set_owner_is_following(STORE_ID, False)
        store.set_blocked_but_billing_owner_notified_at(STORE_ID, "2026-09-01T00:00:00Z")
        processor, _, _, _ = _new_processor(owner_user_id="U-owner", store_profile=store)

        event = {"type": "follow", "source": {"userId": "U-owner"}}
        dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertIsNone(store.get_blocked_but_billing_owner_notified_at(STORE_ID))

    def test_owner_follow_event_without_prior_notification_leaves_unset(self):
        # 一度も通知されていない(Noneのまま)場合、クリア呼び出しがあっても
        # 例外を送出せずNoneのままであることを確認する。
        store = InMemoryStoreProfileStore()
        store.set_owner_is_following(STORE_ID, False)
        processor, _, _, _ = _new_processor(owner_user_id="U-owner", store_profile=store)

        event = {"type": "follow", "source": {"userId": "U-owner"}}
        dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertIsNone(store.get_blocked_but_billing_owner_notified_at(STORE_ID))

    def test_customer_follow_event_does_not_clear_blocked_but_billing_owner_notified_at(self):
        store = InMemoryStoreProfileStore()
        store.set_owner_is_following(STORE_ID, False)
        store.set_blocked_but_billing_owner_notified_at(STORE_ID, "2026-09-01T00:00:00Z")
        processor, _, _, _ = _new_processor(owner_user_id="U-owner", store_profile=store)

        event = {"type": "follow", "source": {"userId": "U-customer"}}
        dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertEqual(
            store.get_blocked_but_billing_owner_notified_at(STORE_ID), "2026-09-01T00:00:00Z"
        )

    def test_customer_follow_event_does_not_touch_owner_is_following(self):
        store = InMemoryStoreProfileStore()
        store.set_owner_is_following(STORE_ID, False)
        processor, _, _, _ = _new_processor(owner_user_id="U-owner", store_profile=store)

        event = {"type": "follow", "source": {"userId": "U-customer"}}
        dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertFalse(store.get_owner_is_following(STORE_ID))

    # store-deletion-candidate-final-confirmation-design.md 5節「クリア配線」
    # (2026-10-17追記、aircon-pashaフェーズ321・course-set-pashaフェーズ300の横展開)準拠。
    # オーナー本人の再フォロー時、`store_deletion_confirmation_unreachable_at`が設定済み
    # であればあわせてクリアされることを検証する。

    def test_owner_follow_event_clears_store_deletion_confirmation_unreachable_at(self):
        store = InMemoryStoreProfileStore()
        store.set_owner_is_following(STORE_ID, False)
        store.set_store_deletion_confirmation_unreachable_at(STORE_ID, NOW)
        store.set_store_deletion_confirmation_unreachable_reason(
            STORE_ID, "line_push_delivery_failed"
        )
        processor, _, _, _ = _new_processor(owner_user_id="U-owner", store_profile=store)

        event = {"type": "follow", "source": {"userId": "U-owner"}}
        dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertIsNone(store.get_store_deletion_confirmation_unreachable_at(STORE_ID))
        self.assertIsNone(
            store.get_store_deletion_confirmation_unreachable_reason(STORE_ID)
        )

    def test_customer_follow_event_does_not_clear_store_deletion_confirmation_unreachable_at(
        self,
    ):
        store = InMemoryStoreProfileStore()
        store.set_owner_is_following(STORE_ID, False)
        store.set_store_deletion_confirmation_unreachable_at(STORE_ID, NOW)
        processor, _, _, _ = _new_processor(owner_user_id="U-owner", store_profile=store)

        event = {"type": "follow", "source": {"userId": "U-customer"}}
        dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertEqual(
            store.get_store_deletion_confirmation_unreachable_at(STORE_ID), NOW
        )

    def test_owner_unfollow_event_sets_owner_is_following_false(self):
        store = InMemoryStoreProfileStore()
        processor, _, _, _ = _new_processor(owner_user_id="U-owner", store_profile=store)

        event = {"type": "unfollow", "source": {"userId": "U-owner"}}
        dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertFalse(store.get_owner_is_following(STORE_ID))

    def test_customer_unfollow_event_does_not_touch_owner_is_following(self):
        store = InMemoryStoreProfileStore()
        processor, _, _, _ = _new_processor(owner_user_id="U-owner", store_profile=store)

        event = {"type": "unfollow", "source": {"userId": "U-customer"}}
        dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertTrue(store.get_owner_is_following(STORE_ID))

    def test_unfollow_event_without_store_profile_does_not_raise(self):
        # store_profile未指定(既定None)でも従来通り例外を送出せず正常終了する
        # (後方互換、既存のtest_dispatch_routes_unfollow_event_without_touching_stateと同じ前提)。
        processor, _, _, _ = _new_processor(owner_user_id="U-owner")

        event = {"type": "unfollow", "source": {"userId": "U-owner"}}
        result = dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertEqual(result.handled, True)

    def test_owner_unfollow_event_without_owner_user_id_configured_does_not_raise(self):
        # owner_user_id未確定(オンボーディング未完了)の間はどのuserIdでも一致しようが
        # ないため、store_profileが渡されていても書き込みは発生しない
        # (blocked-but-billing-detection-design.md 1節「実害は小さいと判断する」の通り)。
        store = InMemoryStoreProfileStore()
        processor, _, _, _ = _new_processor(store_profile=store)

        event = {"type": "unfollow", "source": {"userId": "U-someone"}}
        result = dispatch_process_event(processor, event, lambda: {}, NOW)

        self.assertEqual(result.handled, True)
        self.assertTrue(store.get_owner_is_following(STORE_ID))

    def _reach_confirmed(self, processor, flow):
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call_search():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        processor.process(_event("U1", "来週土曜カットで"), llm_call_search, NOW)

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目", "confirmed": False, "needs_owner_check": False,
            }

        processor.process(_event("U1", "1番で"), llm_call_select, NOW)

        def llm_call_details():
            return {
                "intent": "new_booking", "name": "山田", "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        processor.process(_event("U1", "山田です、カットでお願いします"), llm_call_details, NOW)


class ProcessConversationEventEntryPointTests(unittest.TestCase):
    """webhook-function-b-implementation.mdの残課題(フェーズ続き164)だった、Cloud Tasksが
    実際に呼び出す側のエントリポイント`handle_process_conversation_event()`を検証する。
    `dispatch_process_event()`への委譲自体はFollowUnfollowEventTestsで確認済みのため、
    ここではCloud Tasks向けのHTTPステータス正規化(200/500)のみを対象とする。
    """

    def test_message_event_delegates_to_dispatch_and_returns_200(self):
        processor, flow, push, _ = _new_processor()
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "来週土曜", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        payload = {"type": "message", **_event("U1", "来週土曜カットで")}
        result = handle_process_conversation_event(payload, processor, llm_call, NOW)

        self.assertIsInstance(result, ProcessEventResult)
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.detail, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")

    def test_follow_event_returns_200(self):
        processor, _, push, _ = _new_processor()
        payload = {"type": "follow", "source": {"userId": "U1"}}

        result = handle_process_conversation_event(payload, processor, lambda: {}, NOW)

        self.assertEqual(result.status_code, 200)
        self.assertEqual(push.sent, [("U1", format_follow_welcome_message())])

    def test_unknown_event_type_returns_200_with_ignored_detail(self):
        processor, _, push, _ = _new_processor()
        payload = {"type": "postback", "source": {"userId": "U1"}}

        result = handle_process_conversation_event(payload, processor, lambda: {}, NOW)

        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.detail, "ignored")
        self.assertEqual(push.sent, [])

    def test_processing_error_is_normalized_to_500_for_cloud_tasks_retry(self):
        # source.userId欠落はprocessor.process()がValueErrorを送出するケース
        # (ConversationEventProcessor.process()参照)。Cloud Tasksにリトライさせるため、
        # エントリポイントは例外を外へ伝播させず500として返す。
        processor, _, push, _ = _new_processor()
        payload = {"type": "message", "message": {"text": "こんにちは"}, "source": {}}

        result = handle_process_conversation_event(payload, processor, lambda: {}, NOW)

        self.assertEqual(result.status_code, 500)
        self.assertIn("unhandled_error", result.detail)
        self.assertEqual(push.sent, [])


class ConversationStateWiringTests(unittest.TestCase):
    """conversation-state-wiring-design.md(フェーズ続き189)準拠。`conversation_state_store`を
    渡した場合の`ConversationEventProcessor.process()`のhydrate/dehydrate配線を検証する。
    「キャッシュなし・呼び出しのたびに新規`ConversationFlowStateMachine`を構築する」設計
    (同md 2節)を再現するため、各テストの後半では`_new_processor()`を複数回呼んで、
    直前のターンとは別インスタンスの`flow`/`processor`(ただし同じ`conversation_state_store`と
    `BookingSlotManager`)で処理を継続する。
    """

    def _llm_call_ambiguous_date_range(self):
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)
        return {
            "intent": "new_booking", "name": None, "menu": "カット",
            "datetime_candidate": "来週土曜の空き候補", "confirmed": False,
            "needs_owner_check": False,
            "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
        }

    def test_first_turn_with_no_persisted_document_behaves_as_fresh_conversation(self):
        # 初回会話(まだ永続化済みドキュメントが無い)場合、get()がNoneを返すため
        # import_state_from_persistence()は呼ばれず、従来通り新規会話として扱われる。
        store = InMemoryConversationStateStore()
        self.assertIsNone(store.get(STORE_ID, "U1"))
        processor, flow, push, _ = _new_processor(conversation_state_store=store)

        result = processor.process(_event("U1", "来週土曜カットで"), self._llm_call_ambiguous_date_range, NOW)

        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")
        # process()完了時にdehydrate(export_state_for_persistence→set())されているはず。
        persisted = store.get(STORE_ID, "U1")
        self.assertIsNotNone(persisted)
        self.assertEqual(persisted["stage"], "candidates_presented")
        # processor-cache-persistence-design.md(フェーズ続き190)準拠。`_states`由来の
        # フィールドに加えて、`_candidates_by_user`/`_search_context_by_user`が
        # `processorCache`キーとして同じドキュメントへマージされる。
        expected = dict(flow.export_state_for_persistence("U1"))
        expected["processorCache"] = persisted["processorCache"]
        self.assertEqual(persisted, expected)
        self.assertIn("candidates", persisted["processorCache"])
        self.assertIn("searchContext", persisted["processorCache"])
        self.assertNotIn("heldLabel", persisted["processorCache"])
        self.assertNotIn("pendingNewBookingContext", persisted["processorCache"])

    def test_round_trip_persistence_across_fresh_state_machine_instances(self):
        # bookingSlots自体の永続化は本フェーズの対象外(conversation-state-persistence-
        # design.md 4節)のため、テストでは各「呼び出し」間でBookingSlotManagerのみ共有する
        # (実装ではこちらも別コレクションとして別途永続化される想定、firestore-data-model.md
        # 2節参照)。
        shared_slots = BookingSlotManager()
        store = InMemoryConversationStateStore()

        # 1ターン目: 曖昧な日時 → 候補提示。
        processor1, flow1, push1, _ = _new_processor(
            conversation_state_store=store, booking_slots=shared_slots
        )
        r1 = processor1.process(
            _event("U1", "来週土曜カットで"), self._llm_call_ambiguous_date_range, NOW
        )
        self.assertEqual(r1.action, "candidates_presented")

        # 2ターン目: 全く新規の(=_candidates_by_user等のローカルキャッシュを一切持たない)
        # processor/flowインスタンスで処理を継続する。conversation_state_storeが同じであれば、
        # process()冒頭のhydrateでflow2._statesが1ターン目の状態から復元されるため、
        # 「1番で」に対するselect_slot_from_reply()がFlow内部のcandidates一覧を使って
        # 正しく解決できる(ConversationFlowStateMachine自身が持つ状態、すなわちhold/confirm
        # 可否の判定に必要な部分は、hydrate/dehydrateにより正しく引き継がれることの確認)。
        processor2, flow2, push2, _ = _new_processor(
            conversation_state_store=store, booking_slots=shared_slots
        )
        self.assertIsNone(flow2.stage("U1"))  # hydrate前はまだ空

        def llm_call_select():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "1番目の候補", "confirmed": False, "needs_owner_check": False,
            }

        r2 = processor2.process(_event("U1", "1番で"), llm_call_select, NOW)
        self.assertEqual(r2.action, "held")
        self.assertEqual(flow2.stage("U1"), "awaiting_details")
        self.assertEqual(store.get(STORE_ID, "U1")["stage"], "awaiting_details")
        # processor-cache-persistence-design.md(フェーズ続き190)準拠。processor2は
        # processor1の`_candidates_by_user`を一切共有していない新規インスタンスだが、
        # hydrate時に`processorCache.candidates`から復元されるため、hold時の案内文言に
        # 含める候補ラベルが正しく解決できる(この復元が無いと`_held_label_by_user`が
        # 空文字列のままになり、案内文言の候補ラベルが欠落する、
        # conversation-state-wiring-design.md 4節参照)。
        held_label = processor2._held_label_by_user["U1"]
        self.assertNotEqual(held_label, "")
        self.assertIn(held_label, push2.sent[-1][1])

        # 3ターン目: さらに別の新規processor/flowインスタンスで氏名・メニューを確定する。
        processor3, flow3, push3, _ = _new_processor(
            conversation_state_store=store, booking_slots=shared_slots
        )
        self.assertIsNone(flow3.stage("U1"))  # hydrate前はまだ空

        def llm_call_confirm():
            return {
                "intent": "new_booking", "name": "山田", "menu": "カット",
                "datetime_candidate": "確定", "confirmed": True, "needs_owner_check": False,
            }

        r3 = processor3.process(_event("U1", "山田です、カットでお願いします"), llm_call_confirm, NOW)
        self.assertEqual(r3.action, "confirmed")
        self.assertEqual(flow3.stage("U1"), "confirmed")
        persisted = store.get(STORE_ID, "U1")
        self.assertEqual(persisted["stage"], "confirmed")
        self.assertEqual(persisted["name"], "山田")
        self.assertEqual(persisted["menu"], "カット")
        # processor3もprocessor2の`_held_label_by_user`を共有していない新規インスタンスだが、
        # hydrateされた`processorCache.heldLabel`から確定案内文言の候補ラベルが正しく
        # 復元できていることを確認する(held_labelと同じ値のはず)。
        self.assertIn(held_label, push3.sent[-1][1])

    def test_cancel_deletes_persisted_document(self):
        # cancel_booking()が_statesから当該エントリを削除する(=export_state_for_persistence()が
        # Noneを返す)場合、永続化側もdelete()されることを確認する。
        store = InMemoryConversationStateStore()
        processor1, flow1, push1, _ = _new_processor(conversation_state_store=store)
        processor1.process(_event("U1", "来週土曜カットで"), self._llm_call_ambiguous_date_range, NOW)
        self.assertIsNotNone(store.get(STORE_ID, "U1"))

        processor2, flow2, push2, _ = _new_processor(conversation_state_store=store)

        def llm_call_cancel():
            return {
                "intent": "cancel", "name": None, "menu": None, "datetime_candidate": None,
                "confirmed": False, "needs_owner_check": True,
            }

        result = processor2.process(_event("U1", "キャンセルします"), llm_call_cancel, NOW)

        self.assertEqual(result.action, "cancelled")
        self.assertIsNone(flow2.stage("U1"))
        self.assertIsNone(store.get(STORE_ID, "U1"))

    def test_pending_new_booking_context_persists_without_flow_state(self):
        # processor-cache-persistence-design.md(フェーズ続き190)準拠。メニュー未言及の
        # 新規予約1ターン目は`ConversationFlowStateMachine.present_candidates()`が未実行のため
        # `_flow._states`にエントリを持たない(=`export_state_for_persistence()`はNoneを返す)が、
        # `_pending_new_booking_context_by_user`だけは日時範囲の引き継ぎのため設定される。
        # このケースで永続化ドキュメントに`stage`キーの無い`processorCache`のみのdictが
        # 書き込まれ、次ターンのhydrateで正しく読み戻せることを確認する
        # (`_hydrate_conversation_state()`の`"stage" in data`ガードの直接テスト)。
        store = InMemoryConversationStateStore()
        saturday = NOW.date() + timedelta(days=(5 - NOW.weekday()) % 7 or 7)

        def llm_call_menu_unmentioned():
            return {
                "intent": "new_booking", "name": None, "menu": None,
                "datetime_candidate": "来週土曜の午後", "confirmed": False, "needs_owner_check": False,
                "requested_date_range": {"start": saturday.isoformat(), "end": saturday.isoformat()},
            }

        processor1, flow1, push1, _ = _new_processor(conversation_state_store=store)
        r1 = processor1.process(_event("U1", "来週土曜の午後お願いします"), llm_call_menu_unmentioned, NOW)

        self.assertEqual(r1.action, "reask")
        self.assertEqual(r1.detail, "menu_not_mentioned")
        self.assertIsNone(flow1.stage("U1"))  # _statesにエントリ無し

        persisted = store.get(STORE_ID, "U1")
        self.assertIsNotNone(persisted)
        self.assertNotIn("stage", persisted)
        self.assertIn("pendingNewBookingContext", persisted["processorCache"])

        # 2ターン目: 全く新規のprocessor/flowインスタンスで、今度はメニューのみ伝える
        # (日時範囲は1ターン目の分をpendingNewBookingContext経由で引き継ぐ想定)。
        processor2, flow2, push2, _ = _new_processor(conversation_state_store=store)

        def llm_call_menu_only():
            return {
                "intent": "new_booking", "name": None, "menu": "カット",
                "datetime_candidate": "カットで", "confirmed": False, "needs_owner_check": False,
            }

        r2 = processor2.process(_event("U1", "カットでお願いします"), llm_call_menu_only, NOW)

        self.assertEqual(r2.action, "candidates_presented")
        self.assertEqual(flow2.stage("U1"), "candidates_presented")
        self.assertNotIn("U1", processor2._pending_new_booking_context_by_user)

    def test_no_conversation_state_store_skips_hydrate_and_persist(self):
        # conversation_state_store未指定(None)時は従来通り何もしない後方互換の確認
        # (process()内のNoneガードが機能していることの直接テスト)。
        processor, flow, push, _ = _new_processor()
        result = processor.process(
            _event("U1", "来週土曜カットで"), self._llm_call_ambiguous_date_range, NOW
        )
        self.assertEqual(result.action, "candidates_presented")
        self.assertEqual(flow.stage("U1"), "candidates_presented")
        self.assertIsNone(processor._conversation_state_store)


class ResolveStoreIdFromDestinationTests(unittest.TestCase):
    """store-id-resolution-and-owner-identity-design.md「結論・推奨方針」1.準拠。
    storeIdは`destination`を正とすることを検証する。
    """

    def test_returns_destination_value_as_store_id(self):
        payload = {"type": "message", "destination": "Uofficialaccount123", "source": {"userId": "U1"}}
        self.assertEqual(resolve_store_id_from_destination(payload), "Uofficialaccount123")

    def test_missing_destination_raises(self):
        payload = {"type": "message", "source": {"userId": "U1"}}
        with self.assertRaises(MissingDestinationError):
            resolve_store_id_from_destination(payload)

    def test_empty_destination_raises(self):
        payload = {"type": "message", "destination": "", "source": {"userId": "U1"}}
        with self.assertRaises(MissingDestinationError):
            resolve_store_id_from_destination(payload)

    def test_non_string_destination_raises(self):
        payload = {"type": "message", "destination": 12345, "source": {"userId": "U1"}}
        with self.assertRaises(MissingDestinationError):
            resolve_store_id_from_destination(payload)

    def test_missing_destination_error_is_a_value_error(self):
        # Cloud Function AがdispatchするpayloadでValueError系がCloud Tasksへの500正規化
        # (handle_process_conversation_event()参照)と同じ扱いを受けられることを確認する。
        self.assertTrue(issubclass(MissingDestinationError, ValueError))


if __name__ == "__main__":
    unittest.main()
