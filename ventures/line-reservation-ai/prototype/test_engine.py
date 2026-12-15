#!/usr/bin/env python3
"""prototype/engine.py の自動テストスイート(unittest、外部ライブラリ非依存)。

位置づけ:
- これまでengine.pyの`_demo()`はprint文中心で、要所にassertを挟むのみだった
  (実行しないと壊れたことに気づけず、どの振る舞いが壊れたかも出力を目視するまで分からない)。
  本ファイルはそこから独立した、`python3 -m unittest`で実行できる正式なテストスイートとして
  主要な振る舞いをTestCaseに切り出したもの。
- `_demo()`はデモ・動作確認用の読み物として引き続き残し、置き換えない。
- 実LLM呼び出しは行わない(engine.py本体の方針を踏襲)。

実行方法: python3 -m unittest ventures/line-reservation-ai/prototype/test_engine.py -v
          (もしくはprototype/ディレクトリで python3 -m unittest test_engine -v)
"""

from __future__ import annotations

import csv
import io
import re
import sys
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "schema"))

from engine import (  # noqa: E402
    AvailabilitySearcher,
    BOOKING_UPCOMING_STATUS,
    BookingListEntry,
    BookingSlotManager,
    BusinessHoursConfigError,
    CANCELLED_STATUS,
    CHANGED_STATUS,
    ConversationFlowError,
    ConversationFlowStateMachine,
    CustomerBookingRecord,
    EscalationConsolidator,
    InMemoryBookingRecordStore,
    LINE_TEXT_MESSAGE_MAX_UTF16_UNITS,
    LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD,
    NO_SHOW_CONFIRMED_STATUS,
    NotificationLogAggregator,
    PRECHECK_STRENGTHENING_BADGE_THRESHOLD,
    RECONFIRM_MAX_ATTEMPTS,
    VISITED_STATUS,
    build_customer_detail_view,
    check_soft_length_threshold_for_monitoring,
    count_utf16_code_units,
    format_booking_list_csv,
    format_cancel_confirmed_message,
    format_cancel_not_found_message,
    format_cancel_pending_message,
    format_change_not_found_message,
    format_change_started_message,
    format_confirmation_message,
    format_escalation_notification,
    format_faq_address_message,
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
    format_notification_log_csv,
    format_reminder_message,
    format_reminder_blocked_owner_notice,
    format_reminder_resend_message,
    label_from_slot_key,
    mark_booking_no_show_confirmed,
    mark_booking_visited,
    process_llm_output,
    resolve_candidate_selection,
    search_candidates_from_llm_output,
)

T0 = datetime(2026, 7, 31, 10, 0, 0)


class _RecordingEscalationConsolidator(EscalationConsolidator):
    """on_event()に渡されたイベントをそのまま記録するテスト用スパイ。
    change_booking()がbooking_cancelledではなくbooking_change_startedを渡していることの
    確認など、_windowsの有無だけでは区別できないescalation_reasonの検証に使う。
    """

    def __init__(self) -> None:
        super().__init__()
        self.events: list[tuple[str, dict]] = []

    def on_event(self, user_id: str, event: dict, now: datetime) -> list[tuple[str, object]]:
        self.events.append((user_id, event))
        return super().on_event(user_id, event, now)


class ProcessLlmOutputTest(unittest.TestCase):
    def test_succeeds_after_one_retry(self):
        attempts = iter([
            {"intent": "new_booking"},  # 必須フィールド不足 → NG
            {"intent": "new_booking", "name": "田中", "menu": "カット",
             "datetime_candidate": "来週土曜15時台の候補", "confirmed": False,
             "needs_owner_check": False},
        ])
        result = process_llm_output(lambda: next(attempts))
        self.assertFalse(result.used_fallback)
        self.assertEqual(result.retry_count, 1)

    def test_falls_back_after_exhausting_retries(self):
        attempts = iter([{"intent": "unknown_intent"}, {"intent": "unknown_intent"}])
        result = process_llm_output(lambda: next(attempts))
        self.assertTrue(result.used_fallback)
        self.assertEqual(result.output["intent"], "escalation")
        self.assertTrue(result.output["needs_owner_check"])


class EscalationConsolidatorTest(unittest.TestCase):
    def test_first_event_is_immediate_then_window_queues(self):
        c = EscalationConsolidator()
        first = c.on_event("user_sato", {"escalation_reason": None}, T0)
        self.assertEqual(first, [("immediate", {"escalation_reason": None})])

        second = c.on_event("user_sato", {"escalation_reason": None}, T0 + timedelta(minutes=2))
        self.assertEqual(second, [])  # ウィンドウ内 → キューに貯まるのみ

        flushed = c.flush_due_windows(T0 + timedelta(minutes=6))
        self.assertEqual(len(flushed), 1)
        user_id, queued = flushed[0]
        self.assertEqual(user_id, "user_sato")
        self.assertEqual(len(queued), 1)

    def test_refire_limit_switches_to_immediate(self):
        c = EscalationConsolidator()
        c.on_event("user_x", {}, T0)  # 1回目: immediate、ウィンドウを開く
        # ウィンドウ(5分)経過後に再発火させる
        c.on_event("user_x", {}, T0 + timedelta(minutes=6))  # refire 1
        c.on_event("user_x", {}, T0 + timedelta(minutes=12))  # refire 2
        third = c.on_event("user_x", {}, T0 + timedelta(minutes=18))  # refire 3 → 都度通知
        self.assertEqual(len(third), 1)
        self.assertEqual(third[0][0], "immediate_refire")

    def test_reset_after_30_minutes_of_silence(self):
        c = EscalationConsolidator()
        c.on_event("user_y", {}, T0)
        # 30分以上何も起きなければリセットされ、次のイベントは再び"immediate"(新規扱い)になる
        after_silence = c.on_event("user_y", {}, T0 + timedelta(minutes=31))
        self.assertEqual(after_silence, [("immediate", {})])


class NotificationLogAggregatorTest(unittest.TestCase):
    def test_unique_topic_counting_and_category_split(self):
        logs = NotificationLogAggregator()
        # 同日中の同一topic重複は1件扱い
        logs.record("user_tanaka", {"intent": "faq", "needs_owner_check": True,
                                     "faq_segments": [{"topic": "parking", "resolved": False}]}, T0)
        logs.record("user_tanaka", {"intent": "faq", "needs_owner_check": True,
                                     "faq_segments": [{"topic": "parking", "resolved": False}]},
                    T0 + timedelta(hours=1))
        self.assertEqual(logs.unique_unresolved_topic_count(), 1)

        logs.record("user_a", {"intent": "escalation", "needs_owner_check": True,
                                "escalation_reason": "unimplemented_feature"}, T0)
        self.assertEqual(logs.unimplemented_feature_count, 1)

        logs.record("user_b", {"intent": "escalation", "needs_owner_check": True,
                                "escalation_reason": None}, T0)
        self.assertEqual(logs.consultation_count, 1)

        logs.record("user_c", {"intent": "escalation", "needs_owner_check": True,
                                "escalation_reason": "booking_conflict"}, T0)
        self.assertEqual(logs.system_event_counts.get("booking_conflict"), 1)
        self.assertEqual(logs.system_event_total(), 1)
        # システム内部イベントは一般相談件数に混ざらない
        self.assertEqual(logs.consultation_count, 1)

    def test_resolved_faq_segments_counted_as_auto_handled_without_dedup(self):
        # trial-end-scheduler-design.md 5節: resolved:trueのfaq_segmentsは
        # 「自動対応できたお問い合わせ」としてauto_handled_faq_countに集計される。
        # resolved:falseの未登録FAQ相談と異なり、通知の重複抑止が目的ではないため
        # 同一日・同一userId・同一topicの再送でも実際の応答回数分をそのままカウントする。
        logs = NotificationLogAggregator()
        logs.record("user_tanaka", {"intent": "faq", "needs_owner_check": False,
                                     "faq_segments": [{"topic": "hours", "resolved": True}]}, T0)
        logs.record("user_tanaka", {"intent": "faq", "needs_owner_check": False,
                                     "faq_segments": [{"topic": "hours", "resolved": True}]},
                    T0 + timedelta(hours=1))
        logs.record("user_sato", {"intent": "faq", "needs_owner_check": True,
                                   "faq_segments": [
                                       {"topic": "access", "resolved": True},
                                       {"topic": "parking", "resolved": False},
                                   ]}, T0)
        self.assertEqual(logs.auto_handled_faq_count, 3)
        # resolved:falseの集計(未登録FAQ相談)には混入しない
        self.assertEqual(logs.unique_unresolved_topic_count(), 1)

    def test_llm_and_line_push_failure_reasons_recorded_as_system_events(self):
        # api-call-failure-handling.md: LLM/LINE Push API呼び出し自体の失敗も
        # 一般相談(consultation_count)とは別枠のsystem_event_countsに記録される。
        logs = NotificationLogAggregator()
        logs.record("user_d", {"intent": "escalation", "needs_owner_check": True,
                                "escalation_reason": "llm_unavailable"}, T0)
        logs.record("user_e", {"intent": "escalation", "needs_owner_check": True,
                                "escalation_reason": "line_push_failed"}, T0)
        self.assertEqual(logs.system_event_counts.get("llm_unavailable"), 1)
        self.assertEqual(logs.system_event_counts.get("line_push_failed"), 1)
        self.assertEqual(logs.system_event_total(), 2)
        self.assertEqual(logs.consultation_count, 0)

    def test_topic_and_feature_hint_breakdown_dedup_like_totals(self):
        # topic_counts/feature_hint_countsは(日付,userId,topic)の重複排除後にカウントされる
        # 内訳であり、unique_unresolved_topic_count()/unimplemented_feature_countの合計と
        # 整合すること(同日中の同一topic再送は1件のまま増えないこと)を確認する。
        logs = NotificationLogAggregator()
        logs.record("user_tanaka", {"intent": "faq", "needs_owner_check": True,
                                     "faq_segments": [{"topic": "parking", "resolved": False}]}, T0)
        logs.record("user_tanaka", {"intent": "faq", "needs_owner_check": True,
                                     "faq_segments": [{"topic": "parking", "resolved": False}]},
                    T0 + timedelta(hours=1))
        logs.record("user_sato", {"intent": "faq", "needs_owner_check": True,
                                   "faq_segments": [{"topic": "payment", "resolved": False}]}, T0)
        self.assertEqual(logs.topic_counts, {"parking": 1, "payment": 1})
        self.assertEqual(sum(logs.topic_counts.values()), logs.unique_unresolved_topic_count())

        logs.record("user_a", {"intent": "escalation", "needs_owner_check": True,
                                "escalation_reason": "unimplemented_feature",
                                "feature_hint": "デポジット決済"}, T0)
        logs.record("user_b", {"intent": "escalation", "needs_owner_check": True,
                                "escalation_reason": "unimplemented_feature",
                                "feature_hint": "デポジット決済"}, T0)
        self.assertEqual(logs.feature_hint_counts, {"デポジット決済": 2})
        self.assertEqual(logs.unimplemented_feature_count, 2)

    def test_format_notification_log_csv_matches_wireframe_categories(self):
        logs = NotificationLogAggregator()
        logs.record("user_tanaka", {"intent": "faq", "needs_owner_check": True,
                                     "faq_segments": [{"topic": "parking", "resolved": False}]}, T0)
        logs.record("user_sato", {"intent": "faq", "needs_owner_check": True,
                                   "faq_segments": [{"topic": "payment", "resolved": False}]}, T0)
        logs.record("user_a", {"intent": "escalation", "needs_owner_check": True,
                                "escalation_reason": "unimplemented_feature",
                                "feature_hint": "デポジット決済"}, T0)
        logs.record("user_b", {"intent": "escalation", "needs_owner_check": True,
                                "escalation_reason": None}, T0)
        logs.record("user_c", {"intent": "escalation", "needs_owner_check": True,
                                "escalation_reason": "booking_conflict"}, T0)

        csv_text = format_notification_log_csv(logs)
        rows = [line.split(",") for line in csv_text.strip("\n").split("\n")]
        self.assertEqual(rows[0], ["区分", "内訳", "件数"])
        self.assertIn(["未登録FAQ相談", "", "2"], rows)
        self.assertIn(["未登録FAQ相談", "駐車場", "1"], rows)
        self.assertIn(["未登録FAQ相談", "支払い方法", "1"], rows)
        self.assertIn(["未実装機能の問い合わせ", "", "1"], rows)
        self.assertIn(["未実装機能の問い合わせ", "デポジット決済", "1"], rows)
        self.assertIn(["その他エスカレーション(6番)", "", "1"], rows)
        self.assertIn(["システム内部イベント", "", "1"], rows)
        self.assertIn(["システム内部イベント", "予約枠の競合(システム)", "1"], rows)

    def test_format_notification_log_csv_menu_topic_uses_japanese_label(self):
        # menu-pricing-faq-topic-decision.mdでtopic列挙値に"menu"が追加された際、
        # FAQ_TOPIC_LABELS(escalation-notification-templates.md「topicラベル対応表」実装)への
        # 反映が漏れており、未登録メニューFAQの内訳が生の"menu"文字列のまま出力される
        # 記載漏れ・実装漏れがあった(2026-09-14に発見・修正)。日本語ラベル
        # 「メニュー・料金表」が使われ、生の"menu"が出力されないことを固定する回帰テスト。
        logs = NotificationLogAggregator()
        logs.record("user_tanaka", {"intent": "faq", "needs_owner_check": True,
                                     "faq_segments": [{"topic": "menu", "resolved": False}]}, T0)

        csv_text = format_notification_log_csv(logs)
        rows = [line.split(",") for line in csv_text.strip("\n").split("\n")]
        self.assertIn(["未登録FAQ相談", "メニュー・料金表", "1"], rows)
        self.assertNotIn(["未登録FAQ相談", "menu", "1"], rows)

    def test_format_notification_log_csv_escapes_feature_hint_with_comma(self):
        # feature_hintはLLMの自由記述でカンマを含みうるため、csvモジュールでの
        # クオート処理が正しく効くことを確認する(素朴なカンマ結合だと列がずれる)。
        logs = NotificationLogAggregator()
        logs.record("user_a", {"intent": "escalation", "needs_owner_check": True,
                                "escalation_reason": "unimplemented_feature",
                                "feature_hint": "複数店舗一括予約, 家族分まとめて"}, T0)
        csv_text = format_notification_log_csv(logs)
        parsed_rows = list(csv.reader(io.StringIO(csv_text)))
        self.assertIn(
            ["未実装機能の問い合わせ", "複数店舗一括予約, 家族分まとめて", "1"],
            parsed_rows,
        )
        # 素朴な文字列結合であれば5列になってしまうところ、正しくクオートされていれば3列のまま。
        matching = [r for r in parsed_rows if r[0] == "未実装機能の問い合わせ" and "複数店舗一括予約" in r[1]]
        self.assertEqual(len(matching), 1)
        self.assertEqual(len(matching[0]), 3)


class FormatBookingListCsvTest(unittest.TestCase):
    def test_matches_wireframe_columns_and_order(self):
        bookings = [
            BookingListEntry(date(2026, 8, 1), 11 * 60, "田中", "カット"),
            BookingListEntry(date(2026, 8, 1), 16 * 60, "佐藤", "カラー"),
            BookingListEntry(date(2026, 8, 2), 13 * 60, "鈴木", "カット"),
        ]
        csv_text = format_booking_list_csv(bookings)
        rows = list(csv.reader(io.StringIO(csv_text)))
        self.assertEqual(rows[0], ["日付", "曜日", "時刻", "お客様名", "メニュー"])
        self.assertEqual(rows[1], ["8/1", "土", "11:00", "田中", "カット"])
        self.assertEqual(rows[2], ["8/1", "土", "16:00", "佐藤", "カラー"])
        self.assertEqual(rows[3], ["8/2", "日", "13:00", "鈴木", "カット"])

    def test_empty_list_produces_header_only(self):
        csv_text = format_booking_list_csv([])
        rows = list(csv.reader(io.StringIO(csv_text)))
        self.assertEqual(rows, [["日付", "曜日", "時刻", "お客様名", "メニュー"]])

    def test_escapes_customer_name_with_comma(self):
        # 自由記述で入力されうる氏名・メニュー名にカンマが含まれても列がずれないことを確認する
        # (format_notification_log_csv_escapes_feature_hint_with_commaと同種の観点)。
        bookings = [BookingListEntry(date(2026, 8, 1), 9 * 60, "田中, 太郎", "カット, カラー")]
        csv_text = format_booking_list_csv(bookings)
        parsed_rows = list(csv.reader(io.StringIO(csv_text)))
        self.assertIn(["8/1", "土", "09:00", "田中, 太郎", "カット, カラー"], parsed_rows)


class BuildCustomerDetailViewTest(unittest.TestCase):
    def test_aggregates_counts_and_latest_no_show_date(self):
        records = [
            CustomerBookingRecord(date(2026, 6, 30), "カット", "来店済み", True),
            CustomerBookingRecord(date(2026, 7, 12), "カラー", NO_SHOW_CONFIRMED_STATUS, False),
            CustomerBookingRecord(date(2026, 7, 28), "カット", "来店済み", True),
        ]
        view = build_customer_detail_view("田中", records)
        self.assertEqual(view.total_bookings, 3)
        self.assertEqual(view.no_show_confirmed_count, 1)
        self.assertEqual(view.latest_no_show_date, date(2026, 7, 12))
        # 直近予約(7/28)のreminder_repliedを見る。無断キャンセルだった7/12の値ではない。
        self.assertTrue(view.latest_reminder_replied)

    def test_recent_history_is_sorted_desc_and_capped_at_five(self):
        records = [
            CustomerBookingRecord(date(2026, 1, d), "カット", "来店済み", True)
            for d in (1, 5, 10, 15, 20, 25)
        ]
        view = build_customer_detail_view("佐藤", records)
        self.assertEqual(len(view.recent_history), 5)
        self.assertEqual(
            [r.visit_date for r in view.recent_history],
            [date(2026, 1, d) for d in (25, 20, 15, 10, 5)],
        )

    def test_no_booking_history_yields_none_fields(self):
        view = build_customer_detail_view("鈴木", [])
        self.assertEqual(view.total_bookings, 0)
        self.assertEqual(view.no_show_confirmed_count, 0)
        self.assertIsNone(view.latest_no_show_date)
        self.assertIsNone(view.latest_reminder_replied)
        self.assertEqual(view.recent_history, [])
        self.assertFalse(view.precheck_strengthening_flag)

    def test_precheck_strengthening_flag_matches_threshold(self):
        # precheck-strengthening.md 案B: 無断キャンセル確定数が閾値(仮2件)未満ならバッジなし
        below = [
            CustomerBookingRecord(date(2026, 7, d), "カット", NO_SHOW_CONFIRMED_STATUS, False)
            for d in (1,)
        ]
        self.assertFalse(build_customer_detail_view("A", below).precheck_strengthening_flag)

        at_threshold = [
            CustomerBookingRecord(date(2026, 7, d), "カット", NO_SHOW_CONFIRMED_STATUS, False)
            for d in range(1, 1 + PRECHECK_STRENGTHENING_BADGE_THRESHOLD)
        ]
        self.assertTrue(build_customer_detail_view("B", at_threshold).precheck_strengthening_flag)

    def test_unconfirmed_no_show_candidate_status_not_counted(self):
        # no-show-handling.mdの通り、「未対応」段階(オーナーがまだ1タップ確認していない)候補は
        # 無断キャンセル確定数に含めない。ここではその他のstatus文字列として扱われることを確認する。
        records = [CustomerBookingRecord(date(2026, 7, 1), "カット", "未対応", False)]
        view = build_customer_detail_view("C", records)
        self.assertEqual(view.no_show_confirmed_count, 0)
        self.assertIsNone(view.latest_no_show_date)


class BookingSlotManagerTest(unittest.TestCase):
    def test_hold_confirm_and_conflict(self):
        slots = BookingSlotManager()
        key = ("shop_1", "2026-08-09", "15:30")
        self.assertTrue(slots.hold(key, "user_tanaka", T0))
        self.assertFalse(slots.hold(key, "user_suzuki", T0 + timedelta(minutes=1)))
        self.assertTrue(slots.confirm(key, "user_tanaka", T0 + timedelta(minutes=3)))

    def test_pending_times_out_and_frees_slot(self):
        slots = BookingSlotManager()
        key = ("shop_1", "2026-08-09", "17:00")
        slots.hold(key, "user_sato", T0)
        self.assertIsNone(slots.status(key, T0 + timedelta(minutes=7)))
        self.assertTrue(slots.hold(key, "user_takahashi", T0 + timedelta(minutes=7)))
        self.assertFalse(slots.confirm(key, "user_sato", T0 + timedelta(minutes=8)))


class ConversationFlowStateMachineTest(unittest.TestCase):
    def test_happy_path_to_confirmed(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        key = ("shop_1", "2026-08-09", "14:00")
        flow.present_candidates("user_tanaka", now=T0)
        result = flow.select_slot("user_tanaka", key, T0)
        self.assertTrue(result.success)
        self.assertTrue(flow.provide_details("user_tanaka", "田中", "カット", T0 + timedelta(minutes=2)).confirmed)
        self.assertEqual(flow.stage("user_tanaka"), "confirmed")

    def test_present_candidates_escalates_when_customer_already_has_confirmed_booking(self):
        # concurrent-booking-per-customer-state-overwrite-design.md「対応方針1(最小対応案)」準拠。
        # 確定済み予約を持つ顧客が同じuser_idで2件目の新規予約を申し出た場合、present_candidates()は
        # 既存のconfirmed状態を上書きせずオーナーへエスカレーションする(1件目がcancel/change等の
        # 会話内操作の対象から実質的に外れてしまうのを防ぐため)。
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        key1 = ("shop_1", "2026-08-09", "14:00")
        flow.present_candidates("user_tanaka", now=T0)
        flow.select_slot("user_tanaka", key1, T0)
        confirm_result = flow.provide_details("user_tanaka", "田中", "カット", T0 + timedelta(minutes=2))
        self.assertTrue(confirm_result.confirmed)
        self.assertEqual(flow.stage("user_tanaka"), "confirmed")

        key2 = ("shop_1", "2026-08-16", "15:00")
        second_candidates = [_fake_candidate(key2, "8/16(日) 15:00〜")]
        result = flow.present_candidates(
            "user_tanaka", second_candidates, now=T0 + timedelta(days=1)
        )
        self.assertTrue(result.escalated)
        self.assertIn("担当より改めてご連絡", result.message)
        # 1件目のconfirmed状態は上書きされず残る(cancel/change等の対象から外れない)。
        self.assertEqual(flow.stage("user_tanaka"), "confirmed")
        self.assertEqual(len(result.owner_notify_actions), 1)
        kind, event = result.owner_notify_actions[0]
        self.assertEqual(kind, "immediate")
        self.assertEqual(event["escalation_reason"], "second_booking_while_confirmed_exists")

    def test_present_candidates_escalation_event_includes_existing_bookings_from_record_store(self):
        # concurrent-booking-per-customer-state-overwrite-design.md「残る課題」で申し送られていた、
        # find_upcoming_bookings_for_customer()の結果をエスカレーションイベントへ組み込む配線の
        # 回帰テスト。record_storeを渡している場合、エスカレーションイベントのexisting_bookingsに
        # 1件目の確定済み予約(InMemoryBookingRecordStore.find_upcoming_bookings_for_customer()の
        # 戻り値)が含まれることを確認する。
        record_store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(
            BookingSlotManager(), EscalationConsolidator(), record_store=record_store
        )
        key1 = ("shop_1", "2026-08-09", "14:00")
        flow.present_candidates("user_tanaka", now=T0)
        flow.select_slot("user_tanaka", key1, T0)
        flow.provide_details("user_tanaka", "田中", "カット", T0 + timedelta(minutes=2))

        key2 = ("shop_1", "2026-08-16", "15:00")
        second_candidates = [_fake_candidate(key2, "8/16(日) 15:00〜")]
        result = flow.present_candidates(
            "user_tanaka", second_candidates, now=T0 + timedelta(days=1)
        )
        self.assertTrue(result.escalated)
        kind, event = result.owner_notify_actions[0]
        self.assertEqual(len(event["existing_bookings"]), 1)
        existing_booking = event["existing_bookings"][0]
        self.assertEqual(existing_booking.customer_name, "田中")
        self.assertEqual(existing_booking.menu, "カット")
        self.assertEqual(existing_booking.slot_key, key1)

    def test_present_candidates_escalation_event_existing_bookings_empty_without_record_store(self):
        # record_store未指定時はexisting.nameがあっても検索できないため、existing_bookingsは
        # 空のまま(_escalation_detail_text()が従来通りLINEトーク画面参照にフォールバックする)
        # ことを確認する回帰テスト。
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        key1 = ("shop_1", "2026-08-09", "14:00")
        flow.present_candidates("user_tanaka", now=T0)
        flow.select_slot("user_tanaka", key1, T0)
        flow.provide_details("user_tanaka", "田中", "カット", T0 + timedelta(minutes=2))

        key2 = ("shop_1", "2026-08-16", "15:00")
        second_candidates = [_fake_candidate(key2, "8/16(日) 15:00〜")]
        result = flow.present_candidates(
            "user_tanaka", second_candidates, now=T0 + timedelta(days=1)
        )
        kind, event = result.owner_notify_actions[0]
        self.assertEqual(event["existing_bookings"], [])

    def test_format_escalation_notification_lists_existing_bookings_in_detail(self):
        # _escalation_detail_text()がexisting_bookingsを「内容」欄に反映することの直接確認
        # (統合テストはtest_cloud_function_process_event.pyのSecondBookingWhileConfirmed
        # EscalationTestsで別途検証済み)。
        record_store = InMemoryBookingRecordStore()
        record_store.record_confirmed("shop_1", ("shop_1", "2026-08-09", "14:00"), "田中", "カット")
        existing_bookings = record_store.find_upcoming_bookings_for_customer("shop_1", "田中")
        event = {
            "intent": "escalation",
            "needs_owner_check": True,
            "escalation_reason": "second_booking_while_confirmed_exists",
            "existing_bookings": existing_bookings,
        }
        text = format_escalation_notification("田中様", event, T0 + timedelta(days=1))
        self.assertIn("8/9(日) 14:00〜 カット", text)

    def test_format_escalation_notification_falls_back_when_no_existing_bookings(self):
        event = {
            "intent": "escalation",
            "needs_owner_check": True,
            "escalation_reason": "second_booking_while_confirmed_exists",
            "existing_bookings": [],
        }
        text = format_escalation_notification("田中様", event, T0 + timedelta(days=1))
        self.assertIn("詳細はLINEトーク画面で内容をご確認ください。", text)

    def test_present_candidates_does_not_escalate_without_existing_confirmed_state(self):
        # エスカレーションはstage=="confirmed"のときのみで、候補提示直後の再提示(確定操作競合時の
        # 再検索等)では従来通り状態が上書きされることを確認する回帰テスト。
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        flow.present_candidates("user_ito", now=T0)
        result = flow.present_candidates("user_ito", now=T0 + timedelta(minutes=1))
        self.assertFalse(result.escalated)
        self.assertIsNone(result.message)
        self.assertEqual(result.owner_notify_actions, [])
        self.assertEqual(flow.stage("user_ito"), "candidates_presented")

    def test_first_confirmed_booking_triggers_self_check_once(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        key1 = ("shop_1", "2026-08-09", "14:00")
        flow.present_candidates("user_tanaka", now=T0)
        flow.select_slot("user_tanaka", key1, T0)
        flow.provide_details("user_tanaka", "田中", "カット", T0 + timedelta(minutes=2))
        self.assertTrue(flow.consume_first_booking_self_check())
        # 消費済みなので同じ確定について再度Trueにはならない
        self.assertFalse(flow.consume_first_booking_self_check())

        key2 = ("shop_1", "2026-08-09", "17:00")
        flow.present_candidates("user_suzuki", now=T0 + timedelta(minutes=5))
        flow.select_slot("user_suzuki", key2, T0 + timedelta(minutes=5))
        flow.provide_details("user_suzuki", "鈴木", "カラー", T0 + timedelta(minutes=6))
        # 2件目の確定では発火しない(店舗全体で最初の1回のみ)
        self.assertFalse(flow.consume_first_booking_self_check())

    def _confirm_booking(self, flow, user_id, hour, now):
        key = ("shop_1", "2026-08-09", f"{hour:02d}:00")
        flow.present_candidates(user_id, now=now)
        flow.select_slot(user_id, key, now)
        return flow.provide_details(user_id, "田中", "カット", now)

    def test_monthly_booking_limit_notice_fires_once_at_threshold(self):
        # monthly-booking-limit-notification-design.md準拠。plan_limit=10なら
        # 10-5=5件目の確定で1回だけ発火する。
        flow = ConversationFlowStateMachine(
            BookingSlotManager(), EscalationConsolidator(), monthly_booking_limit=10
        )
        for i in range(4):
            self._confirm_booking(flow, f"user_{i}", 9 + i, T0 + timedelta(minutes=i))
            self.assertFalse(flow.consume_monthly_booking_limit_notice())

        self._confirm_booking(flow, "user_4", 13, T0 + timedelta(minutes=4))
        self.assertTrue(flow.consume_monthly_booking_limit_notice())
        # 消費済みなので同じ月の以降の確定では再度Trueにならない
        self.assertFalse(flow.consume_monthly_booking_limit_notice())

        self._confirm_booking(flow, "user_5", 14, T0 + timedelta(minutes=5))
        self.assertFalse(flow.consume_monthly_booking_limit_notice())

    def test_monthly_booking_limit_notice_disabled_when_limit_not_set(self):
        # monthly_booking_limit未指定(None)では従来通り発火しない(後方互換)。
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        for i in range(5):
            self._confirm_booking(flow, f"user_{i}", 9 + i, T0 + timedelta(minutes=i))
            self.assertFalse(flow.consume_monthly_booking_limit_notice())

    def test_monthly_booking_limit_notice_resets_across_month_boundary(self):
        # 月が変わるとカウンタ・通知フラグとも別キーへ移り、翌月あらためて閾値到達時に発火する。
        flow = ConversationFlowStateMachine(
            BookingSlotManager(), EscalationConsolidator(), monthly_booking_limit=10
        )
        july_now = datetime(2026, 7, 31, 10, 0, 0)
        for i in range(5):
            self._confirm_booking(flow, f"user_jul_{i}", 9 + i, july_now + timedelta(minutes=i))
        self.assertTrue(flow.consume_monthly_booking_limit_notice())
        self.assertEqual(flow.get_monthly_confirmed_count("2026-07"), 5)

        august_now = datetime(2026, 8, 1, 10, 0, 0)
        self._confirm_booking(flow, "user_aug_0", 15, august_now)
        # 8月分のカウンタは0からやり直しなので、7月分の累計は引き継がない
        self.assertEqual(flow.get_monthly_confirmed_count("2026-08"), 1)
        self.assertFalse(flow.consume_monthly_booking_limit_notice())

        for i in range(1, 5):
            self._confirm_booking(flow, f"user_aug_{i}", 15 + i, august_now + timedelta(minutes=i))
        self.assertTrue(flow.consume_monthly_booking_limit_notice())

    def test_monthly_booking_limit_notice_message_includes_counts(self):
        message = format_monthly_booking_limit_notice_message(plan_limit=50, current_count=45)
        self.assertIn("50件", message)
        self.assertIn("45件", message)

    def test_first_confirmed_booking_sets_trial_start_at_once(self):
        # trial-start-anchor-decision.md準拠。店舗全体で最初の予約確定成功時に1回だけ
        # trialStartAtを設定し、以降不変。
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        self.assertIsNone(flow.get_trial_start_at())

        key1 = ("shop_1", "2026-08-09", "14:00")
        flow.present_candidates("user_tanaka", now=T0)
        flow.select_slot("user_tanaka", key1, T0)
        flow.provide_details("user_tanaka", "田中", "カット", T0 + timedelta(minutes=2))
        self.assertEqual(flow.get_trial_start_at(), T0 + timedelta(minutes=2))

        key2 = ("shop_1", "2026-08-09", "17:00")
        flow.present_candidates("user_suzuki", now=T0 + timedelta(minutes=5))
        flow.select_slot("user_suzuki", key2, T0 + timedelta(minutes=5))
        flow.provide_details("user_suzuki", "鈴木", "カラー", T0 + timedelta(minutes=6))
        # 2件目の確定では上書きされない(最初の確定時刻のまま)。
        self.assertEqual(flow.get_trial_start_at(), T0 + timedelta(minutes=2))

    def test_mark_trial_end_report_sent_is_idempotent_and_keeps_first_timestamp(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        self.assertIsNone(flow.get_trial_end_report_sent_at())

        flow.mark_trial_end_report_sent(T0)
        self.assertEqual(flow.get_trial_end_report_sent_at(), T0)

        flow.mark_trial_end_report_sent(T0 + timedelta(days=1))
        self.assertEqual(flow.get_trial_end_report_sent_at(), T0)

    def test_select_slot_conflict_keeps_stage_and_returns_message(self):
        slots = BookingSlotManager()
        flow = ConversationFlowStateMachine(slots, EscalationConsolidator())
        key = ("shop_1", "2026-08-09", "14:00")
        flow.present_candidates("user_tanaka", now=T0)
        flow.select_slot("user_tanaka", key, T0)
        flow.provide_details("user_tanaka", "田中", "カット", T0 + timedelta(minutes=1))

        flow.present_candidates("user_yamada", now=T0 + timedelta(minutes=1))
        result = flow.select_slot("user_yamada", key, T0 + timedelta(minutes=1),
                                   slot_label="8/9(土) 14:00〜", alt_candidates="8/9(土) 17:00")
        self.assertFalse(result.success)
        self.assertIn("8/9(土) 14:00〜", result.message)
        self.assertEqual(flow.stage("user_yamada"), "candidates_presented")

    def test_confirm_conflict_reverts_to_candidates_presented(self):
        slots = BookingSlotManager()
        consolidator = EscalationConsolidator()
        flow = ConversationFlowStateMachine(slots, consolidator)
        key = ("shop_1", "2026-08-09", "16:00")

        flow.present_candidates("user_sato", now=T0)
        flow.select_slot("user_sato", key, T0)  # pending取得成功、7分放置してタイムアウトさせる

        flow.present_candidates("user_takahashi", now=T0 + timedelta(minutes=7))
        flow.select_slot("user_takahashi", key, T0 + timedelta(minutes=7))
        self.assertTrue(
            flow.provide_details("user_takahashi", "高橋", "カラー", T0 + timedelta(minutes=8)).confirmed
        )

        # 佐藤さんが遅れてconfirmしようとしても、枠は既に高橋さんに確定済みなので失敗する
        result = flow.provide_details("user_sato", "佐藤", "パーマ", T0 + timedelta(minutes=9))
        self.assertFalse(result.confirmed)
        self.assertEqual(flow.stage("user_sato"), "candidates_presented")
        # 横取りした高橋さんの確定は維持される(誤って解放されない)
        self.assertEqual(slots.status(key, T0 + timedelta(minutes=9)), "confirmed")
        # escalation-notification-templates.md「次のステップ候補」準拠。booking_conflict発火時は
        # EscalationConsolidator.on_event()の即時通知アクションがowner_notify_actionsに乗って返る
        # (engine.py自体はI/Oを持たないため、実際のpushは呼び出し側の責務)。
        self.assertEqual(len(result.owner_notify_actions), 1)
        kind, event = result.owner_notify_actions[0]
        self.assertEqual(kind, "immediate")
        self.assertEqual(event["escalation_reason"], "booking_conflict")

    def test_reconfirm_loop_escalates_after_max_attempts(self):
        candidates = [
            _fake_candidate(("shop_1", "2026-08-09", "14:00"), "8/9(土) 14:00〜"),
            _fake_candidate(("shop_1", "2026-08-09", "17:00"), "8/9(土) 17:00〜"),
        ]
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        flow.present_candidates("user_takahashi_r", candidates, now=T0)

        for _ in range(RECONFIRM_MAX_ATTEMPTS):
            result = flow.select_slot_from_reply("user_takahashi_r", "午後がいいです", T0)
            self.assertFalse(result.success)
            self.assertEqual(flow.stage("user_takahashi_r"), "candidates_presented")

        escalated = flow.select_slot_from_reply("user_takahashi_r", "午後がいいです", T0)
        self.assertFalse(escalated.success)
        self.assertIn("担当より改めてご連絡", escalated.message)
        # エスカレーション後もcandidates_presentedのまま(呼び出し側が候補を再提示する想定)
        self.assertEqual(flow.stage("user_takahashi_r"), "candidates_presented")
        # candidate_selection_unresolvedもowner_notify_actionsとして呼び出し側へ伝播する。
        self.assertEqual(len(escalated.owner_notify_actions), 1)
        kind, event = escalated.owner_notify_actions[0]
        self.assertEqual(kind, "immediate")
        self.assertEqual(event["escalation_reason"], "candidate_selection_unresolved")

    def test_release_idle_conversations_frees_state_stuck_after_escalation(self):
        # candidate-presentation-and-selection-design.md 6節「今後の課題」で長らく未設計
        # としてきた「エスカレーション後に顧客が無反応のまま会話が終了した場合のクリーンアップ」
        # を検証する回帰テスト。select_slot_from_reply()はエスカレーション分岐でも
        # last_activity_atを更新するため(engine.py L992)、エスカレーション後の
        # candidates_presented状態も既存の汎用idle cleanup(release_idle_conversations())が
        # 専用ロジックなしにそのまま回収できることを確認する。
        candidates = [
            _fake_candidate(("shop_1", "2026-08-09", "14:00"), "8/9(土) 14:00〜"),
            _fake_candidate(("shop_1", "2026-08-09", "17:00"), "8/9(土) 17:00〜"),
        ]
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        flow.present_candidates("user_escalated_then_silent", candidates, now=T0)

        for _ in range(RECONFIRM_MAX_ATTEMPTS + 1):
            flow.select_slot_from_reply("user_escalated_then_silent", "午後がいいです", T0)
        self.assertEqual(flow.stage("user_escalated_then_silent"), "candidates_presented")

        stuck_before_timeout = flow.release_idle_conversations(T0 + timedelta(minutes=29))
        self.assertEqual(stuck_before_timeout, [])
        self.assertEqual(flow.stage("user_escalated_then_silent"), "candidates_presented")

        released = flow.release_idle_conversations(T0 + timedelta(minutes=31))
        released_ids = {r.user_id: r.stage for r in released}
        self.assertEqual(released_ids.get("user_escalated_then_silent"), "candidates_presented")
        self.assertIsNone(flow.stage("user_escalated_then_silent"))

    def test_unexpected_stage_call_raises(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        with self.assertRaises(ConversationFlowError):
            flow.provide_details("nobody", "名前", "メニュー", T0)

    def test_provide_details_before_select_slot_raises(self):
        # 厳守事項2(候補提示→選択→確定の2ステップを必ず踏む)の構造的な裏付け。
        # present_candidates()直後(candidates_presented)の状態でprovide_details()を呼ぶと、
        # select_slot()を経ていない(awaiting_detailsに達していない)ためConversationFlowErrorに
        # なることを確認する。intent-to-flow-mapping.mdの対応表通り、provide_details()は
        # awaiting_detailsからしか呼べない設計であることの裏付け。
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        flow.present_candidates("user_skip_selection", now=T0)
        self.assertEqual(flow.stage("user_skip_selection"), "candidates_presented")
        with self.assertRaises(ConversationFlowError):
            flow.provide_details("user_skip_selection", "名前", "メニュー", T0)
        # 例外発生後もステージはcandidates_presentedのまま(誤ってconfirmedへ進んでいない)
        self.assertEqual(flow.stage("user_skip_selection"), "candidates_presented")

    def test_release_idle_conversations_frees_hold_but_keeps_confirmed(self):
        slots = BookingSlotManager()
        flow = ConversationFlowStateMachine(slots, EscalationConsolidator())

        idle_key = ("shop_1", "2026-08-09", "18:30")
        flow.present_candidates("user_nakamura", now=T0)
        flow.select_slot("user_nakamura", idle_key, T0)

        confirmed_key = ("shop_1", "2026-08-09", "19:00")
        flow.present_candidates("user_kobayashi", now=T0)
        flow.select_slot("user_kobayashi", confirmed_key, T0)
        flow.provide_details("user_kobayashi", "小林", "カット", T0 + timedelta(minutes=2))

        released = flow.release_idle_conversations(T0 + timedelta(minutes=31))
        released_ids = {r.user_id: r.stage for r in released}
        self.assertEqual(released_ids.get("user_nakamura"), "awaiting_details")
        self.assertIsNone(flow.stage("user_nakamura"))
        self.assertEqual(flow.stage("user_kobayashi"), "confirmed")  # confirmed済みは対象外

    def test_archive_completed_conversations_waits_one_day_past_visit(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        key = ("shop_1", "2026-07-31", "16:00")
        flow.present_candidates("user_sato", now=T0)
        flow.select_slot("user_sato", key, T0)
        flow.provide_details("user_sato", "佐藤", "カラー", T0 + timedelta(minutes=1))

        same_day = flow.archive_completed_conversations(T0 + timedelta(hours=8))
        self.assertEqual(same_day, [])
        self.assertEqual(flow.stage("user_sato"), "confirmed")

        two_days_later = flow.archive_completed_conversations(T0 + timedelta(days=2))
        self.assertEqual(two_days_later, ["user_sato"])
        self.assertIsNone(flow.stage("user_sato"))

    def test_maybe_run_idle_cleanup_throttles_within_min_interval(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        flow.present_candidates("user_endo", now=T0)

        first = flow.maybe_run_idle_cleanup(T0)
        self.assertEqual(first, [])  # まだ誰も失効していない

        skipped = flow.maybe_run_idle_cleanup(T0 + timedelta(minutes=2))
        self.assertIsNone(skipped)  # 間引き対象

        third = flow.maybe_run_idle_cleanup(T0 + timedelta(minutes=31))
        self.assertEqual([r.user_id for r in third], ["user_endo"])

    def test_cancel_booking_with_no_state_reports_not_found(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        result = flow.cancel_booking("nobody", T0)
        self.assertFalse(result.found)
        self.assertIsNone(result.stage)

    def test_cancel_booking_while_candidates_presented_clears_state_without_slot_release(self):
        slots = BookingSlotManager()
        flow = ConversationFlowStateMachine(slots, EscalationConsolidator())
        flow.present_candidates("user_ito", now=T0)

        result = flow.cancel_booking("user_ito", T0)
        self.assertTrue(result.found)
        self.assertEqual(result.stage, "candidates_presented")
        self.assertIsNone(flow.stage("user_ito"))

    def test_cancel_booking_while_awaiting_details_releases_pending_hold(self):
        slots = BookingSlotManager()
        flow = ConversationFlowStateMachine(slots, EscalationConsolidator())
        key = ("shop_1", "2026-08-09", "14:00")
        flow.present_candidates("user_kato", now=T0)
        flow.select_slot("user_kato", key, T0)
        self.assertEqual(slots.status(key, T0), "pending")

        result = flow.cancel_booking("user_kato", T0)
        self.assertTrue(result.found)
        self.assertEqual(result.stage, "awaiting_details")
        self.assertEqual(result.slot_key, key)
        self.assertIsNone(slots.status(key, T0))
        self.assertIsNone(flow.stage("user_kato"))

    def test_cancel_booking_after_confirmed_releases_slot_and_notifies_owner(self):
        slots = BookingSlotManager()
        consolidator = EscalationConsolidator()
        flow = ConversationFlowStateMachine(slots, consolidator)
        key = ("shop_1", "2026-08-09", "16:00")
        flow.present_candidates("user_suzuki", now=T0)
        flow.select_slot("user_suzuki", key, T0)
        flow.provide_details("user_suzuki", "鈴木", "カラー", T0 + timedelta(minutes=1))
        self.assertEqual(slots.status(key, T0), "confirmed")

        result = flow.cancel_booking("user_suzuki", T0 + timedelta(minutes=2))
        self.assertTrue(result.found)
        self.assertEqual(result.stage, "confirmed")
        self.assertEqual(result.name, "鈴木")
        self.assertIsNone(slots.status(key, T0 + timedelta(minutes=2)))
        self.assertIsNone(flow.stage("user_suzuki"))
        # confirmed分のみEscalationConsolidator経由でオーナーに即時通知される
        # (cancel-intent-handling-design.md準拠)。
        self.assertIn("user_suzuki", consolidator._windows)
        # escalation-notification-templates.md「次のステップ候補」準拠。engine.py自体は
        # I/Oを持たないため、実際のpushができるよう即時通知アクションを戻り値で運ぶ。
        self.assertEqual(len(result.owner_notify_actions), 1)
        kind, event = result.owner_notify_actions[0]
        self.assertEqual(kind, "immediate")
        self.assertEqual(event["escalation_reason"], "booking_cancelled")

    def test_change_booking_with_no_state_reports_not_found(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        result = flow.change_booking("nobody", T0)
        self.assertFalse(result.found)
        self.assertIsNone(result.stage)

    def test_change_booking_while_candidates_presented_clears_state_without_slot_release(self):
        slots = BookingSlotManager()
        flow = ConversationFlowStateMachine(slots, EscalationConsolidator())
        flow.present_candidates("user_ito", now=T0)

        result = flow.change_booking("user_ito", T0)
        self.assertTrue(result.found)
        self.assertEqual(result.stage, "candidates_presented")
        self.assertIsNone(flow.stage("user_ito"))

    def test_change_booking_while_awaiting_details_releases_pending_hold(self):
        slots = BookingSlotManager()
        flow = ConversationFlowStateMachine(slots, EscalationConsolidator())
        key = ("shop_1", "2026-08-09", "14:00")
        flow.present_candidates("user_kato", now=T0)
        flow.select_slot("user_kato", key, T0)
        self.assertEqual(slots.status(key, T0), "pending")

        result = flow.change_booking("user_kato", T0)
        self.assertTrue(result.found)
        self.assertEqual(result.stage, "awaiting_details")
        self.assertEqual(result.slot_key, key)
        self.assertIsNone(slots.status(key, T0))
        self.assertIsNone(flow.stage("user_kato"))

    def test_change_booking_after_confirmed_releases_slot_and_notifies_owner(self):
        slots = BookingSlotManager()
        consolidator = _RecordingEscalationConsolidator()
        flow = ConversationFlowStateMachine(slots, consolidator)
        key = ("shop_1", "2026-08-09", "16:00")
        flow.present_candidates("user_suzuki", now=T0)
        flow.select_slot("user_suzuki", key, T0)
        flow.provide_details("user_suzuki", "鈴木", "カラー", T0 + timedelta(minutes=1))
        self.assertEqual(slots.status(key, T0), "confirmed")

        result = flow.change_booking("user_suzuki", T0 + timedelta(minutes=2))
        self.assertTrue(result.found)
        self.assertEqual(result.stage, "confirmed")
        self.assertEqual(result.name, "鈴木")
        self.assertIsNone(slots.status(key, T0 + timedelta(minutes=2)))
        self.assertIsNone(flow.stage("user_suzuki"))
        # confirmed分のみEscalationConsolidator経由でオーナーに即時通知される。
        # cancelと同じ通知経路だが、escalation_reasonをbooking_change_startedとして区別する
        # (change-intent-handling-design.md準拠)。
        self.assertIn("user_suzuki", consolidator._windows)
        self.assertEqual(consolidator.events[-1][1]["escalation_reason"], "booking_change_started")
        # cancelと同じくowner_notify_actionsで即時通知アクションを呼び出し側へ伝播する。
        self.assertEqual(len(result.owner_notify_actions), 1)
        kind, event = result.owner_notify_actions[0]
        self.assertEqual(kind, "immediate")
        self.assertEqual(event["escalation_reason"], "booking_change_started")

    def test_change_booking_after_confirmed_does_not_delete_the_original_booking_twice(self):
        # change_booking()はcancel_bookingと同じくstate削除後に呼び出し側が新規候補検索へ
        # 進む設計のため、同じuser_idで再度present_candidates()を呼んでも旧slot_keyを
        # 引きずらないことを確認する(session再利用時の取り違え防止)。
        slots = BookingSlotManager()
        flow = ConversationFlowStateMachine(slots, EscalationConsolidator())
        old_key = ("shop_1", "2026-08-09", "16:00")
        flow.present_candidates("user_mori", now=T0)
        flow.select_slot("user_mori", old_key, T0)
        flow.provide_details("user_mori", "森", "カット", T0 + timedelta(minutes=1))

        flow.change_booking("user_mori", T0 + timedelta(minutes=2))
        flow.present_candidates("user_mori", now=T0 + timedelta(minutes=3))
        self.assertEqual(flow.stage("user_mori"), "candidates_presented")
        new_key = ("shop_1", "2026-08-10", "10:00")
        select_result = flow.select_slot("user_mori", new_key, T0 + timedelta(minutes=3))
        self.assertTrue(select_result.success)


class ConversationFlowStateMachineSystemEventLoggingTest(unittest.TestCase):
    """system-event-log-gap-fix.md準拠。ConversationFlowStateMachineが発火する
    システム内部イベント(SYSTEM_ESCALATION_REASONS)が、logsを渡した場合に
    NotificationLogAggregator.system_event_countsにも記録されることを確認する。
    従来はEscalationConsolidatorのみに通知しており、通知ログ集計画面向けの
    集計には反映されないギャップがあった。
    """

    def test_logs_none_by_default_does_not_error(self):
        # logs未指定(デフォルトNone)でも既存の呼び出し側・テストと同様に動作すること
        # (後方互換の確認)。
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        key = ("shop_1", "2026-08-09", "16:00")
        flow.present_candidates("user_sato", now=T0)
        flow.select_slot("user_sato", key, T0)
        flow.provide_details("user_sato", "佐藤", "カラー", T0 + timedelta(minutes=1))
        self.assertEqual(flow.stage("user_sato"), "confirmed")

    def test_confirm_conflict_records_booking_conflict_in_logs(self):
        slots = BookingSlotManager()
        logs = NotificationLogAggregator()
        flow = ConversationFlowStateMachine(slots, EscalationConsolidator(), logs=logs)
        key = ("shop_1", "2026-08-09", "16:00")

        flow.present_candidates("user_sato", now=T0)
        flow.select_slot("user_sato", key, T0)  # pending取得成功、7分放置してタイムアウトさせる

        flow.present_candidates("user_takahashi", now=T0 + timedelta(minutes=7))
        flow.select_slot("user_takahashi", key, T0 + timedelta(minutes=7))
        flow.provide_details("user_takahashi", "高橋", "カラー", T0 + timedelta(minutes=8))

        flow.provide_details("user_sato", "佐藤", "パーマ", T0 + timedelta(minutes=9))
        self.assertEqual(logs.system_event_counts.get("booking_conflict"), 1)
        self.assertEqual(logs.system_event_total(), 1)

    def test_reconfirm_loop_escalation_records_candidate_selection_unresolved_in_logs(self):
        candidates = [
            _fake_candidate(("shop_1", "2026-08-09", "14:00"), "8/9(土) 14:00〜"),
            _fake_candidate(("shop_1", "2026-08-09", "17:00"), "8/9(土) 17:00〜"),
        ]
        logs = NotificationLogAggregator()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), logs=logs)
        flow.present_candidates("user_takahashi_r", candidates, now=T0)

        for _ in range(RECONFIRM_MAX_ATTEMPTS):
            flow.select_slot_from_reply("user_takahashi_r", "午後がいいです", T0)
        flow.select_slot_from_reply("user_takahashi_r", "午後がいいです", T0)

        self.assertEqual(logs.system_event_counts.get("candidate_selection_unresolved"), 1)

    def test_cancel_booking_after_confirmed_records_booking_cancelled_in_logs(self):
        slots = BookingSlotManager()
        logs = NotificationLogAggregator()
        flow = ConversationFlowStateMachine(slots, EscalationConsolidator(), logs=logs)
        key = ("shop_1", "2026-08-09", "16:00")
        flow.present_candidates("user_suzuki", now=T0)
        flow.select_slot("user_suzuki", key, T0)
        flow.provide_details("user_suzuki", "鈴木", "カラー", T0 + timedelta(minutes=1))

        flow.cancel_booking("user_suzuki", T0 + timedelta(minutes=2))
        self.assertEqual(logs.system_event_counts.get("booking_cancelled"), 1)

    def test_change_booking_after_confirmed_records_booking_change_started_in_logs(self):
        slots = BookingSlotManager()
        logs = NotificationLogAggregator()
        flow = ConversationFlowStateMachine(slots, EscalationConsolidator(), logs=logs)
        key = ("shop_1", "2026-08-09", "16:00")
        flow.present_candidates("user_suzuki", now=T0)
        flow.select_slot("user_suzuki", key, T0)
        flow.provide_details("user_suzuki", "鈴木", "カラー", T0 + timedelta(minutes=1))

        flow.change_booking("user_suzuki", T0 + timedelta(minutes=2))
        self.assertEqual(logs.system_event_counts.get("booking_change_started"), 1)

    def test_cancel_while_candidates_presented_does_not_touch_logs(self):
        # confirmed分以外(オーナー通知自体が発生しないケース)ではlogsも増えないことを確認する。
        logs = NotificationLogAggregator()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), logs=logs)
        flow.present_candidates("user_ito", now=T0)
        flow.cancel_booking("user_ito", T0)
        self.assertEqual(logs.system_event_total(), 0)


class LabelFromSlotKeyAndCancelMessageTest(unittest.TestCase):
    def test_label_from_slot_key_matches_candidate_label_format(self):
        label = label_from_slot_key(("shop_1", "2026-08-09", "14:00"))
        self.assertEqual(label, "8/9(日) 14:00〜")

    def test_format_cancel_confirmed_message_includes_label_and_menu(self):
        message = format_cancel_confirmed_message("8/9(日) 14:00〜", "カット")
        self.assertIn("8/9(日) 14:00〜", message)
        self.assertIn("カット", message)
        self.assertIn("キャンセルを承りました", message)

    def test_format_cancel_pending_message_does_not_claim_a_confirmed_cancellation(self):
        message = format_cancel_pending_message()
        self.assertIn("中止", message)
        self.assertNotIn("キャンセルを承りました", message)

    def test_format_cancel_not_found_message_prompts_owner_follow_up(self):
        message = format_cancel_not_found_message()
        self.assertIn("担当より改めてご連絡", message)

    def test_format_change_started_message_includes_label_menu_and_leads_into_new_candidates(self):
        message = format_change_started_message("8/9(日) 14:00〜", "カット")
        self.assertIn("8/9(日) 14:00〜", message)
        self.assertIn("カット", message)
        self.assertIn("取り消し", message)
        # cancelの確定メッセージと異なり「あらためて日時を伺う」前振りで終える必要がある
        # (直後にformat_candidates_message()が続く設計、change-intent-handling-design.md準拠)。
        self.assertNotIn("キャンセルを承りました", message)

    def test_format_change_not_found_message_prompts_owner_follow_up(self):
        message = format_change_not_found_message()
        self.assertIn("担当より改めてご連絡", message)


class AvailabilitySearcherTest(unittest.TestCase):
    def test_excludes_confirmed_slot(self):
        searcher = AvailabilitySearcher(business_hours=(9 * 60, 19 * 60))
        slots = BookingSlotManager()
        booked = ("shop_1", "2026-08-09", "15:30")
        slots.hold(booked, "user_existing", T0)
        slots.confirm(booked, "user_existing", T0)

        found = searcher.find_candidates(
            store_id="shop_1", date_range=(date(2026, 8, 9), date(2026, 8, 10)),
            time_of_day_preference="afternoon", menu_duration_minutes=60,
            booking_slots=slots, now=T0, max_candidates=3,
        )
        self.assertTrue(all(c.slot_key != booked for c in found))

    def test_candidate_label_includes_weekday(self):
        # candidate-presentation-and-selection-design.mdが一時「曜日を含まない」残課題として
        # 記載していたが、実際は本フォーマットで既に曜日を含んでいたことが確認できた
        # (2026-08-24 09:00 UTC訂正)。tone-and-manner-guideline.mdの表記例(`8/9(土)`)との
        # 一致を回帰防止する。
        searcher = AvailabilitySearcher(business_hours=(9 * 60, 19 * 60))
        found = searcher.find_candidates(
            store_id="shop_1", date_range=(date(2026, 8, 25), date(2026, 8, 25)),
            time_of_day_preference="morning", menu_duration_minutes=60,
            booking_slots=BookingSlotManager(), now=T0, max_candidates=1,
        )
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].label, "8/25(火) 09:00〜")

    def test_excludes_closed_weekday(self):
        searcher = AvailabilitySearcher(business_hours=(9 * 60, 19 * 60), closed_weekdays=frozenset({6}))
        found = searcher.find_candidates(
            store_id="shop_1", date_range=(date(2026, 8, 9), date(2026, 8, 10)),
            time_of_day_preference="afternoon", menu_duration_minutes=60,
            booking_slots=BookingSlotManager(), now=T0, max_candidates=3,
        )
        self.assertTrue(all(c.slot_key[1] != "2026-08-09" for c in found))  # 8/9(日)は定休日

    def test_excludes_ad_hoc_closed_date(self):
        # 定例の曜日定休(closed_weekdays)とは別に、祝日・臨時休業など特定日付のみを
        # 単発で休業扱いにできることを確認する(ad-hoc-closed-dates-support.md)。
        searcher = AvailabilitySearcher(
            business_hours=(9 * 60, 19 * 60), closed_dates=frozenset({date(2026, 8, 10)}),
        )
        found = searcher.find_candidates(
            store_id="shop_1", date_range=(date(2026, 8, 10), date(2026, 8, 11)),
            time_of_day_preference="afternoon", menu_duration_minutes=60,
            booking_slots=BookingSlotManager(), now=T0, max_candidates=5,
        )
        self.assertTrue(all(c.slot_key[1] != "2026-08-10" for c in found))
        self.assertTrue(any(c.slot_key[1] == "2026-08-11" for c in found))

    def test_closed_weekday_and_closed_date_combine(self):
        # 定休日(曜日)と臨時休業(特定日付)は独立に併用でき、両方が除外されることを確認する。
        searcher = AvailabilitySearcher(
            business_hours=(9 * 60, 19 * 60),
            closed_weekdays=frozenset({6}),  # 日曜定休
            closed_dates=frozenset({date(2026, 8, 10)}),  # 8/10(月)を臨時休業
        )
        found = searcher.find_candidates(
            store_id="shop_1", date_range=(date(2026, 8, 9), date(2026, 8, 11)),
            time_of_day_preference="afternoon", menu_duration_minutes=60,
            booking_slots=BookingSlotManager(), now=T0, max_candidates=5,
        )
        excluded_dates = {"2026-08-09", "2026-08-10"}
        self.assertTrue(all(c.slot_key[1] not in excluded_dates for c in found))
        self.assertTrue(any(c.slot_key[1] == "2026-08-11" for c in found))

    def test_weekday_business_hours_override(self):
        searcher = AvailabilitySearcher(
            business_hours=(9 * 60, 19 * 60), weekday_business_hours={5: (10 * 60, 15 * 60)},
        )
        outside_hours = searcher.find_candidates(
            store_id="shop_1", date_range=(date(2026, 8, 8), date(2026, 8, 8)),
            time_of_day_preference="evening", menu_duration_minutes=60,
            booking_slots=BookingSlotManager(), now=T0, max_candidates=5,
        )
        self.assertEqual(outside_hours, [])

        within_hours = searcher.find_candidates(
            store_id="shop_1", date_range=(date(2026, 8, 8), date(2026, 8, 8)),
            time_of_day_preference=None, menu_duration_minutes=60,
            booking_slots=BookingSlotManager(), now=T0, max_candidates=5,
        )
        self.assertTrue(all(10 * 60 <= c.start_minutes and c.start_minutes + 60 <= 15 * 60
                             for c in within_hours))

    def test_lunch_break_excluded_from_candidates(self):
        searcher = AvailabilitySearcher(business_hours=[(9 * 60, 12 * 60), (15 * 60, 19 * 60)])
        found = searcher.find_candidates(
            store_id="shop_1", date_range=(date(2026, 8, 10), date(2026, 8, 10)),
            time_of_day_preference=None, menu_duration_minutes=60,
            booking_slots=BookingSlotManager(), now=T0, max_candidates=20,
        )
        self.assertTrue(all(not (12 * 60 <= c.start_minutes < 15 * 60) for c in found))
        self.assertIn(11 * 60, [c.start_minutes for c in found])
        self.assertIn(15 * 60, [c.start_minutes for c in found])

    def test_rejects_overlapping_and_inverted_ranges_but_allows_adjacent(self):
        with self.assertRaises(BusinessHoursConfigError):
            AvailabilitySearcher(business_hours=[(9 * 60, 15 * 60), (12 * 60, 19 * 60)])
        with self.assertRaises(BusinessHoursConfigError):
            AvailabilitySearcher(business_hours=(15 * 60, 9 * 60))
        with self.assertRaises(BusinessHoursConfigError):
            AvailabilitySearcher(business_hours=(9 * 60, 19 * 60),
                                  weekday_business_hours={5: (10 * 60, 10 * 60)})
        # 隣接するだけ(終了=次の開始)は重複扱いにせず許可する
        try:
            AvailabilitySearcher(
                business_hours=(9 * 60, 19 * 60),
                weekday_business_hours={5: [(9 * 60, 12 * 60), (12 * 60, 15 * 60)]},
            )
        except BusinessHoursConfigError:
            self.fail("隣接区間(重複なし)はBusinessHoursConfigErrorを送出しないはず")


class SearchCandidatesFromLlmOutputTest(unittest.TestCase):
    def test_returns_none_when_date_range_missing(self):
        searcher = AvailabilitySearcher(business_hours=(9 * 60, 19 * 60))
        output = {"requested_date_range": None, "time_of_day_preference": "afternoon"}
        result = search_candidates_from_llm_output(
            searcher, BookingSlotManager(), "shop_1", output, 60, T0
        )
        self.assertIsNone(result)

    def test_connects_llm_output_to_search(self):
        searcher = AvailabilitySearcher(business_hours=(9 * 60, 19 * 60))
        output = {
            "requested_date_range": {"start": "2026-08-09", "end": "2026-08-09"},
            "time_of_day_preference": "afternoon",
        }
        result = search_candidates_from_llm_output(
            searcher, BookingSlotManager(), "shop_1", output, 60, T0
        )
        self.assertTrue(len(result) > 0)
        self.assertTrue(all(c.slot_key[1] == "2026-08-09" for c in result))

    def test_clamps_range_wider_than_max_search_range_days(self):
        # 「今月空いてる日」のような広い要求でもFirestore読み取り件数が際限なく
        # 増えないよう、MAX_SEARCH_RANGE_DAYSでレンジを打ち切る
        # (firestore-traffic-cost-estimate.md残課題への対応)。
        searcher = AvailabilitySearcher(business_hours=(9 * 60, 19 * 60))
        booking_slots = BookingSlotManager()
        far_slot_key = ("shop_1", "2026-09-15", "10:00")
        booking_slots.hold(far_slot_key, "cust_far", T0)
        booking_slots.confirm(far_slot_key, "cust_far", T0)
        output = {
            "requested_date_range": {"start": "2026-08-01", "end": "2026-09-30"},
            "time_of_day_preference": "morning",
        }
        result = search_candidates_from_llm_output(
            searcher, booking_slots, "shop_1", output, 60, T0, max_candidates=1000
        )
        self.assertTrue(all(c.slot_key[1] <= "2026-08-15" for c in result))


class ResolveCandidateSelectionTest(unittest.TestCase):
    def setUp(self):
        self.candidates = [
            _fake_candidate(("shop_1", "2026-08-09", "14:00"), "8/9(土) 14:00〜"),
            _fake_candidate(("shop_1", "2026-08-09", "17:00"), "8/9(土) 17:00〜"),
            _fake_candidate(("shop_1", "2026-08-10", "14:00"), "8/10(日) 14:00〜"),
        ]

    def test_plain_digit(self):
        self.assertEqual(resolve_candidate_selection("2", self.candidates),
                          self.candidates[1].slot_key)

    def test_fullwidth_ordinal(self):
        self.assertEqual(resolve_candidate_selection("２番目でお願いします", self.candidates),
                          self.candidates[1].slot_key)

    def test_kanji_digit(self):
        self.assertEqual(resolve_candidate_selection("三番でお願いします", self.candidates),
                          self.candidates[2].slot_key)

    def test_natural_text_date_and_time_match(self):
        result = resolve_candidate_selection("8/9の14:00〜でお願いします", self.candidates)
        self.assertEqual(result, self.candidates[0].slot_key)

    def test_weekday_suffix_does_not_break_matching(self):
        # ラベル自体に曜日"(土)"が含まれていても、曜日抜きの返信で一致すること
        result = resolve_candidate_selection("8/9の17:00でお願いします", self.candidates)
        self.assertEqual(result, self.candidates[1].slot_key)

    def test_unresolvable_reply_returns_none(self):
        self.assertIsNone(resolve_candidate_selection("午後がいいです", self.candidates))


class ResolveCandidateSelectionSingleCandidateAffirmationTest(unittest.TestCase):
    """候補が1件のみ提示された状態での指示語のみの返信(「その時間で」等)の解決。
    multi-turn-scenario-harness-design.md「残る課題」で候補として残していた
    「直前提示候補が1件のみの場合に限定すれば安全に指示語対応できる可能性がある」への対応。
    """

    def setUp(self):
        self.single = [_fake_candidate(("shop_1", "2026-08-09", "14:00"), "8/9(土) 14:00〜")]
        self.multiple = [
            _fake_candidate(("shop_1", "2026-08-09", "14:00"), "8/9(土) 14:00〜"),
            _fake_candidate(("shop_1", "2026-08-09", "17:00"), "8/9(土) 17:00〜"),
        ]

    def test_sono_jikan_de_resolves_when_single_candidate(self):
        self.assertEqual(
            resolve_candidate_selection("その時間でお願いします", self.single),
            self.single[0].slot_key,
        )

    def test_sorede_resolves_when_single_candidate(self):
        self.assertEqual(
            resolve_candidate_selection("それでお願いします", self.single),
            self.single[0].slot_key,
        )

    def test_negation_is_not_treated_as_affirmation(self):
        self.assertIsNone(
            resolve_candidate_selection("その時間は無理です", self.single)
        )

    def test_demonstrative_reply_not_applied_when_multiple_candidates(self):
        # 候補が複数ある場合は「それで」だけではどれを指すか特定できないため、
        # 誤確定を避けるため引き続きNone(聞き返し)を返す。
        self.assertIsNone(
            resolve_candidate_selection("それでお願いします", self.multiple)
        )


class FormatFaqHoursMessageWeeklyTest(unittest.TestCase):
    """hours-other-faq-topic-resolution.mdの残課題(曜日別営業時間・複数区間(昼休憩等)を
    使う店舗向けの自然文生成)に対応した format_faq_hours_message_weekly() の単体テスト。
    """

    def test_uniform_week_collapses_to_single_group(self):
        message = format_faq_hours_message_weekly(
            default_ranges=[(10 * 60, 19 * 60)], weekday_ranges={},
        )
        self.assertEqual(message, "当店の営業時間は月〜日: 10:00〜19:00です。")

    def test_weekday_override_and_lunch_break_and_closed_day(self):
        message = format_faq_hours_message_weekly(
            default_ranges=[(10 * 60, 13 * 60), (14 * 60, 19 * 60)],
            weekday_ranges={5: [(10 * 60, 15 * 60)]},  # 5=土曜
            closed_weekdays=frozenset({6}),  # 6=日曜
        )
        self.assertEqual(
            message,
            "当店の営業時間は月〜金: 10:00〜13:00、14:00〜19:00、土: 10:00〜15:00、"
            "日: 定休日です。",
        )

    def test_non_contiguous_matching_days_are_not_merged(self):
        # 月・水・金だけ短縮営業のような非連続な一致は、連続する曜日のみをまとめる設計上
        # まとめず個別に列挙される(登録値の機械的な組み立てのみを行い、パターン推測はしない)。
        short_hours = [(10 * 60, 15 * 60)]
        message = format_faq_hours_message_weekly(
            default_ranges=[(10 * 60, 19 * 60)],
            weekday_ranges={0: short_hours, 2: short_hours, 4: short_hours},
        )
        self.assertEqual(
            message,
            "当店の営業時間は月: 10:00〜15:00、火: 10:00〜19:00、水: 10:00〜15:00、"
            "木: 10:00〜19:00、金: 10:00〜15:00、土〜日: 10:00〜19:00です。",
        )

    def test_tone_variants_differ(self):
        formal = format_faq_hours_message_weekly(
            default_ranges=[(10 * 60, 19 * 60)], weekday_ranges={}, tone="formal",
        )
        casual = format_faq_hours_message_weekly(
            default_ranges=[(10 * 60, 19 * 60)], weekday_ranges={}, tone="casual",
        )
        self.assertNotEqual(formal, casual)
        self.assertTrue(casual.endswith("!"))


class FormatFaqMenuMessageTest(unittest.TestCase):
    """menu-pricing-faq-topic-decision.md(2026-09-12追加)に対応した
    format_faq_menu_message() の単体テスト。メニュー設定ページに登録済みの
    メニュー名をそのまま列挙し、料金は「任意表示」がオンの項目のみ金額を添える。
    """

    def test_lists_names_and_shows_price_only_when_displayed(self):
        message = format_faq_menu_message([
            {"name": "カット", "price": 4000, "price_displayed": True},
            {"name": "カラー", "price": 8000, "price_displayed": True},
            {"name": "トリートメント", "price": 3000, "price_displayed": False},
        ])
        self.assertEqual(
            message,
            "当店のメニューはカット(¥4,000)、カラー(¥8,000)、トリートメントです。",
        )

    def test_single_item_with_no_price_displayed_omits_amount(self):
        message = format_faq_menu_message([{"name": "カット", "price": None, "price_displayed": False}])
        self.assertEqual(message, "当店のメニューはカットです。")

    def test_tone_variants_differ(self):
        formal = format_faq_menu_message(
            [{"name": "カット", "price": 4000, "price_displayed": True}], tone="formal",
        )
        casual = format_faq_menu_message(
            [{"name": "カット", "price": 4000, "price_displayed": True}], tone="casual",
        )
        self.assertNotEqual(formal, casual)


class FormatFaqParkingUnavailableMessageTest(unittest.TestCase):
    """format_faq_parking_unavailable_message()(フェーズ続き465で追加)の単体テスト。
    faq-response-templates.md「駐車場」節[なしの場合]の定型文をトーン別に返す。
    """

    def test_standard_tone_matches_template(self):
        self.assertEqual(
            format_faq_parking_unavailable_message(),
            "当店: 申し訳ございません、当店に駐車場はご用意しておりません。",
        )

    def test_tone_variants_differ(self):
        formal = format_faq_parking_unavailable_message(tone="formal")
        casual = format_faq_parking_unavailable_message(tone="casual")
        self.assertNotEqual(formal, casual)
        self.assertIn("🙏", casual)


class CountUtf16CodeUnitsTest(unittest.TestCase):
    """character-limit-fallback-design.md準拠。count_utf16_code_units()の単体テスト。"""

    def test_ascii_and_japanese_bmp_characters_count_one_unit_each(self):
        self.assertEqual(count_utf16_code_units("abc"), 3)
        self.assertEqual(count_utf16_code_units("当店のメニュー"), 7)

    def test_supplementary_plane_character_counts_as_surrogate_pair(self):
        # 基本多言語面外の文字(補助文字面、U+10000以降)はUTF-16では2コード単位になるが、
        # Pythonのlen()では1文字と数えるためズレが生じる。ここでは絵文字(U+1F600)で確認する。
        supplementary_char = "\U0001F600"
        self.assertEqual(len(supplementary_char), 1)
        self.assertEqual(count_utf16_code_units(supplementary_char), 2)

    def test_empty_string_is_zero(self):
        self.assertEqual(count_utf16_code_units(""), 0)


class CheckSoftLengthThresholdForMonitoringTest(unittest.TestCase):
    """character-limit-fallback-design.md「残る課題」(ソフト閾値)対応・フェーズ続き436。
    check_soft_length_threshold_for_monitoring()の単体テスト。本関数は観測専用で
    resolved書き換え・送信フローには影響しない(監視ログ用の戻り値のみを確認する)。
    """

    def test_text_within_soft_threshold_returns_none(self):
        self.assertIsNone(check_soft_length_threshold_for_monitoring("当店のメニューはカットです。"))

    def test_text_exceeding_soft_threshold_returns_its_length(self):
        text = "あ" * (LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD + 1)
        self.assertEqual(
            check_soft_length_threshold_for_monitoring(text),
            LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD + 1,
        )

    def test_text_exactly_at_soft_threshold_returns_none(self):
        text = "あ" * LINE_TEXT_MESSAGE_SOFT_LENGTH_THRESHOLD
        self.assertIsNone(check_soft_length_threshold_for_monitoring(text))


class ToneRenderingTest(unittest.TestCase):
    def test_known_tone_selects_matching_variant(self):
        formal = format_confirmation_message("8/9(土) 15:30〜", "カット", "田中", tone="formal")
        casual = format_confirmation_message("8/9(土) 15:30〜", "カット", "田中", tone="casual")
        self.assertNotEqual(formal, casual)
        self.assertIn("田中様", formal)
        self.assertIn("田中様", casual)

    def test_unknown_tone_falls_back_to_standard(self):
        unknown = format_faq_parking_message("3", tone="loud")
        standard = format_faq_parking_message("3", tone="standard")
        self.assertEqual(unknown, standard)

    def test_first_booking_self_check_message_has_no_tone_variants(self):
        message = format_first_booking_self_check_message("8/9(土) 15:30〜", "カット", "田中")
        self.assertIn("田中様", message)
        self.assertIn("8/9(土) 15:30〜", message)
        self.assertIn("カット", message)

    def test_emoji_allowed_false_omits_emoji_in_casual_tone(self):
        with_emoji = format_confirmation_message("8/9(土) 15:30〜", "カット", "田中", tone="casual")
        without_emoji = format_confirmation_message(
            "8/9(土) 15:30〜", "カット", "田中", tone="casual", emoji_allowed=False
        )
        self.assertIn("🙌", with_emoji)
        self.assertNotIn("🙌", without_emoji)
        # 絵文字の有無以外の本文は変わらない
        self.assertEqual(with_emoji.replace("🙌", ""), without_emoji)

    def test_emoji_allowed_false_is_noop_for_non_casual_tones(self):
        # message-tone-variants.mdの絵文字頻度上限はcasualトーン専用。formal/standardは元々
        # 絵文字を含まないため、emoji_allowed=Falseを渡しても本文は変わらない。
        standard_default = format_hold_message("8/9(土) 15:30〜", "カット", tone="standard")
        standard_no_emoji = format_hold_message(
            "8/9(土) 15:30〜", "カット", tone="standard", emoji_allowed=False
        )
        self.assertEqual(standard_default, standard_no_emoji)


class FixedVocabularyInvariantAcrossTonesTest(unittest.TestCase):
    """fixed-vocabulary-tone-check-design.md準拠。message-tone-variants.md「前提: 3トーン共通で
    変えてはいけないもの」のうち「仮押さえ」「確定」という語(tone-and-manner-guideline.md
    基本方針2)について、tone引数を持つ全関数を対象に、いずれかのトーンに出現するならず全トーンに
    出現する(=言い換えられていない)ことを機械チェックする。関数ごとにどちらの語を使うかを
    事前列挙せず出現パターンの一致だけを見るall-or-nothing方式のため、将来関数を追加しても
    検知漏れが起きにくい(ただしFIXED_VOCABULARY.md参照リストへの追加自体は手動)。
    """

    FIXED_VOCABULARY = ["仮押さえ", "確定"]

    # tone引数を持つ全関数を代表引数付きで網羅する。関数を追加した場合はここにも追加すること。
    TONE_FUNCTIONS = [
        (format_confirmation_message, ("8/9(土) 15:30〜", "カット", "田中"), {}),
        (format_reminder_message, ("8/9(土) 15:30〜", "カット"), {}),
        (format_reminder_resend_message, ("15:30〜", "カット"), {}),
        (format_hold_message, ("8/9(土) 15:30〜", "カット"), {}),
        (format_cancel_confirmed_message, ("8/9(土) 15:30〜", "カット"), {}),
        (format_cancel_pending_message, (), {}),
        (format_cancel_not_found_message, (), {}),
        (format_change_started_message, ("8/9(土) 15:30〜", "カット"), {}),
        (format_change_not_found_message, (), {}),
        (format_faq_parking_message, ("3",), {}),
        (format_faq_parking_unavailable_message, (), {}),
        (format_faq_address_message, ("東京都渋谷区1-2-3",), {}),
        (format_faq_payment_message, (["現金", "クレジットカード"],), {}),
        (format_faq_hours_message, (10 * 60, 19 * 60), {}),
        (format_faq_hours_message_weekly, (), {"default_ranges": [(10 * 60, 19 * 60)], "weekday_ranges": {}}),
        (format_faq_menu_message, ([{"name": "カット", "price": 4000, "price_displayed": True}],), {}),
        (format_faq_unregistered_message, (), {}),
    ]

    def test_fixed_vocabulary_appears_in_all_tones_or_none(self):
        for func, args, kwargs in self.TONE_FUNCTIONS:
            outputs = {
                tone: func(*args, **kwargs, tone=tone)
                for tone in ("formal", "standard", "casual")
            }
            for word in self.FIXED_VOCABULARY:
                presence = {tone: (word in text) for tone, text in outputs.items()}
                with self.subTest(func=func.__name__, word=word, presence=presence):
                    self.assertIn(
                        len(set(presence.values())), (1,),
                        f"{func.__name__}: 「{word}」の出現有無がトーン間で不一致 {presence}",
                    )

    def test_table_covers_every_tone_rendering_function(self):
        # TONE_FUNCTIONSの網羅漏れを検知する。engine.py側でtone引数を持つ関数を追加したのに
        # ここへの追加を忘れると、fixed-vocabulary-tone-check-design.mdの前提が崩れるため、
        # 少なくとも件数の変化には気づけるようにする(17はformat_faq_parking_unavailable_message
        # 追加(フェーズ続き465、FAQ情報配線バグ是正)後の現在の関数数)。
        self.assertEqual(len(self.TONE_FUNCTIONS), 17)


class NoEmojiInFormalStandardTonesTest(unittest.TestCase):
    """message-tone-variants.md 表(絵文字欄): formal/standardトーンは絵文字を「使用しない」が
    厳守事項であるのに対し、これまでの機械チェックはToneRenderingTest・
    CasualEmojiFrequencyLimitTestともformat_confirmation_message()・format_hold_message()の
    2関数のみを対象にしたスポットチェックに留まり、他13関数(FAQ・キャンセル・変更・リマインド等)は
    未検証だった(fixed-vocabulary-tone-check-design.md「残る課題」2項目目で将来課題として
    言及されていた「自由文側の機械チェック(絵文字不使用の検証等)」に対応)。
    FixedVocabularyInvariantAcrossTonesTest.TONE_FUNCTIONSを再利用し、tone引数を持つ全15関数を
    対象にformal/standard出力に絵文字が一切含まれないことを機械チェックする。
    """

    # engine.py内で実際に使われている絵文字はこの2種のみ(🙌・🙏)。将来関数を追加した際に
    # 新しい絵文字を使うと本パターンでは検知できないため、絵文字Unicode範囲での判定にする。
    EMOJI_PATTERN = re.compile("[\U0001F300-\U0001FAFF☀-➿]")

    def test_formal_and_standard_never_contain_emoji(self):
        for func, args, kwargs in FixedVocabularyInvariantAcrossTonesTest.TONE_FUNCTIONS:
            for tone in ("formal", "standard"):
                text = func(*args, **kwargs, tone=tone)
                with self.subTest(func=func.__name__, tone=tone):
                    self.assertNotRegex(
                        text, self.EMOJI_PATTERN,
                        f"{func.__name__}(tone={tone}): formal/standardに絵文字が混入している",
                    )


class ReminderMessageTest(unittest.TestCase):
    """format_reminder_message()(前日リマインド)・format_reminder_resend_message()
    (当日朝の再送、reminder-timing-and-resend-rules.md ルール2)には
    これまでテストが無かったため新規に追加する。
    """

    def test_initial_reminder_uses_tomorrow_wording_and_tone_variants(self):
        formal = format_reminder_message("8/9(土) 15:30〜", "カット", tone="formal")
        casual = format_reminder_message("8/9(土) 15:30〜", "カット", tone="casual")
        self.assertNotEqual(formal, casual)
        self.assertIn("明日", formal)
        self.assertIn("8/9(土) 15:30〜", formal)
        self.assertIn("カット", formal)

    def test_resend_uses_today_wording_and_tone_variants(self):
        formal = format_reminder_resend_message("15:30〜", "カット", tone="formal")
        casual = format_reminder_resend_message("15:30〜", "カット", tone="casual")
        self.assertNotEqual(formal, casual)
        self.assertIn("本日", formal)
        self.assertIn("本日", casual)
        self.assertIn("15:30〜", formal)
        self.assertIn("カット", formal)

    def test_resend_unknown_tone_falls_back_to_standard(self):
        unknown = format_reminder_resend_message("15:30〜", "カット", tone="loud")
        standard = format_reminder_resend_message("15:30〜", "カット", tone="standard")
        self.assertEqual(unknown, standard)

    def test_resend_is_shorter_than_initial_reminder(self):
        # reminder-timing-and-resend-rules.md ルール2: 再送は初回リマインドより簡潔にする。
        initial = format_reminder_message("8/9(土) 15:30〜", "カット", tone="standard")
        resend = format_reminder_resend_message("15:30〜", "カット", tone="standard")
        self.assertLess(len(resend), len(initial))


class ReminderBlockedOwnerNoticeTest(unittest.TestCase):
    """format_reminder_blocked_owner_notice()
    (reminder-blocked-delivery-owner-signal-design.md、前日リマインドがLINEブロックで
    配信不能だった際のオーナー向け早期通知)。
    """

    def test_notice_mentions_booking_details_and_blocked_possibility(self):
        text = format_reminder_blocked_owner_notice("8/9(土) 15:30〜", "カット")
        self.assertIn("8/9(土) 15:30〜", text)
        self.assertIn("カット", text)
        self.assertIn("ブロック", text)
        self.assertIn("要確認", text)

    def test_notice_has_no_tone_variants(self):
        # format_escalation_notification()と同様、オーナー向け事実通知にトーン引数は無い。
        first = format_reminder_blocked_owner_notice("8/9(土) 15:30〜", "カット")
        second = format_reminder_blocked_owner_notice("8/9(土) 15:30〜", "カット")
        self.assertEqual(first, second)


class CasualEmojiFrequencyLimitTest(unittest.TestCase):
    """message-tone-variants.md「絵文字頻度上限」節: casualトーンの絵文字は連続する
    顧客向けメッセージで直前に使用していたら次の1通は見送り、その次でまた使えるようにする
    (直近2通に1回まで)というConversationFlowStateMachine.consume_casual_emoji_allowance()の挙動。
    """

    def test_no_state_yet_allows_emoji(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        self.assertTrue(flow.consume_casual_emoji_allowance("user_tanaka"))

    def test_alternates_true_false_across_consecutive_calls(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        flow.present_candidates("user_tanaka", now=T0)
        # hold直後の1通目は許可、confirm直後の2通目は見送り、その次の3通目でまた許可される。
        self.assertTrue(flow.consume_casual_emoji_allowance("user_tanaka"))
        self.assertFalse(flow.consume_casual_emoji_allowance("user_tanaka"))
        self.assertTrue(flow.consume_casual_emoji_allowance("user_tanaka"))
        self.assertFalse(flow.consume_casual_emoji_allowance("user_tanaka"))

    def test_tracked_independently_per_user(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        flow.present_candidates("user_tanaka", now=T0)
        flow.present_candidates("user_suzuki", now=T0)
        self.assertTrue(flow.consume_casual_emoji_allowance("user_tanaka"))
        self.assertFalse(flow.consume_casual_emoji_allowance("user_tanaka"))
        # 鈴木さんは田中さんの直前使用履歴に影響されず、初回はTrue
        self.assertTrue(flow.consume_casual_emoji_allowance("user_suzuki"))


def _fake_candidate(slot_key, label):
    from engine import _Candidate  # noqa: E402 (テスト専用にプライベート型を直接利用)
    return _Candidate(slot_key=slot_key, label=label, start_minutes=0)


class ConversationStatePersistenceTest(unittest.TestCase):
    """conversation-state-persistence-design.md準拠。
    export_state_for_persistence()/import_state_from_persistence()による
    firestore-data-model.md 3節スキーマとの相互変換。
    """

    def test_export_returns_none_when_no_state(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        self.assertIsNone(flow.export_state_for_persistence("user_tanaka"))

    def test_round_trip_candidates_presented_stage(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        candidates = [
            _fake_candidate(("shop_1", "2026-08-09", "14:00"), "8/9(日) 14:00〜"),
            _fake_candidate(("shop_1", "2026-08-09", "17:00"), "8/9(日) 17:00〜"),
        ]
        flow.present_candidates("user_tanaka", candidates, now=T0)

        exported = flow.export_state_for_persistence("user_tanaka")
        self.assertEqual(exported["stage"], "candidates_presented")
        self.assertIsNone(exported["slotKey"])
        self.assertEqual(
            exported["candidates"],
            [
                {"slotKey": "2026-08-09_14:00", "label": "8/9(日) 14:00〜", "startMinutes": 0},
                {"slotKey": "2026-08-09_17:00", "label": "8/9(日) 17:00〜", "startMinutes": 0},
            ],
        )
        self.assertEqual(exported["lastActivityAt"], T0)

        restored = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        restored.import_state_from_persistence("user_tanaka", "shop_1", exported)
        self.assertEqual(restored.stage("user_tanaka"), "candidates_presented")
        # 復元後も通常のselect_slot()フローがそのまま使えること
        result = restored.select_slot("user_tanaka", ("shop_1", "2026-08-09", "14:00"), T0)
        self.assertTrue(result.success)

    def test_round_trip_awaiting_details_and_confirmed_stage(self):
        # BookingSlotManagerの保留状態(bookingSlotsコレクション、firestore-data-model.md 2節)は
        # export_state_for_persistence()の対象外の別コレクションのため、実運用ではrestored側も
        # 同じ店舗のBookingSlotManagerを共有する想定でテストする(会話状態だけを差し替えても、
        # 保留した枠の実体〈hold済みslot〉自体は別途同じ店舗のslotsストアから復元される前提)。
        slots = BookingSlotManager()
        flow = ConversationFlowStateMachine(slots, EscalationConsolidator())
        key = ("shop_1", "2026-08-09", "14:00")
        flow.present_candidates("user_tanaka", now=T0)
        flow.select_slot("user_tanaka", key, T0)

        exported = flow.export_state_for_persistence("user_tanaka")
        self.assertEqual(exported["stage"], "awaiting_details")
        self.assertEqual(exported["slotKey"], "2026-08-09_14:00")
        self.assertIsNone(exported["candidates"])

        restored = ConversationFlowStateMachine(slots, EscalationConsolidator())
        restored.import_state_from_persistence("user_tanaka", "shop_1", exported)
        confirm_result = restored.provide_details(
            "user_tanaka", "田中", "カット", T0 + timedelta(minutes=2)
        )
        self.assertTrue(confirm_result.confirmed)

        confirmed_exported = restored.export_state_for_persistence("user_tanaka")
        self.assertEqual(confirmed_exported["stage"], "confirmed")
        self.assertEqual(confirmed_exported["name"], "田中")
        self.assertEqual(confirmed_exported["menu"], "カット")

    def test_import_defaults_optional_fields_when_absent(self):
        # reconfirmCount/emojiUsedLastを含まない最小限のdict(例: 過去バージョンの
        # ドキュメントとの後方互換)でも復元できること。
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        flow.import_state_from_persistence(
            "user_tanaka", "shop_1", {"stage": "candidates_presented", "slotKey": None}
        )
        self.assertEqual(flow.stage("user_tanaka"), "candidates_presented")
        self.assertTrue(flow.consume_casual_emoji_allowance("user_tanaka"))

    def test_emoji_used_last_round_trips(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        flow.present_candidates("user_tanaka", now=T0)
        self.assertTrue(flow.consume_casual_emoji_allowance("user_tanaka"))  # emoji_used_last -> True

        exported = flow.export_state_for_persistence("user_tanaka")
        self.assertTrue(exported["emojiUsedLast"])

        restored = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        restored.import_state_from_persistence("user_tanaka", "shop_1", exported)
        self.assertFalse(restored.consume_casual_emoji_allowance("user_tanaka"))


class InMemoryBookingRecordStoreTest(unittest.TestCase):
    """InMemoryBookingRecordStoreとConversationFlowStateMachine.provide_details()の連動、
    および取得結果がformat_booking_list_csv()/build_customer_detail_view()にそのまま
    渡せることを確認する(README.md「次にやること」で挙げていた、予約一覧CSV・顧客詳細ページの
    「取得元」配線)。
    """

    def _confirm(self, flow, user_id, slot_key, name, menu, now=T0):
        flow.present_candidates(user_id, now=now)
        self.assertTrue(flow.select_slot(user_id, slot_key, now).success)
        result = flow.provide_details(user_id, name, menu, now)
        self.assertTrue(result.confirmed)

    def test_record_store_none_is_backward_compatible(self):
        # record_store未指定でも従来通り例外なく確定できる(後方互換)。
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        self._confirm(flow, "user_a", ("shop_1", "2026-08-10", "11:00"), "田中", "カット")
        self.assertEqual(flow.stage("user_a"), "confirmed")

    def test_confirmed_booking_is_recorded(self):
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        self._confirm(flow, "user_a", ("shop_1", "2026-08-10", "11:00"), "田中", "カット")

        entries = store.list_booking_entries("shop_1", date(2026, 8, 1), date(2026, 8, 31))
        self.assertEqual(len(entries), 1)
        self.assertEqual(
            entries[0],
            BookingListEntry(
                date(2026, 8, 10), 11 * 60, "田中", "カット",
                store_id="shop_1", slot_key=("shop_1", "2026-08-10", "11:00"),
            ),
        )

    def test_list_booking_entries_filters_by_store_and_date_range_and_sorts(self):
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        self._confirm(flow, "user_a", ("shop_1", "2026-08-10", "16:00"), "佐藤", "カラー")
        self._confirm(flow, "user_b", ("shop_1", "2026-08-10", "11:00"), "田中", "カット")
        self._confirm(flow, "user_c", ("shop_1", "2026-09-01", "10:00"), "鈴木", "カット")  # 期間外
        self._confirm(flow, "user_d", ("shop_2", "2026-08-10", "12:00"), "山本", "カット")  # 別店舗

        entries = store.list_booking_entries("shop_1", date(2026, 8, 1), date(2026, 8, 31))
        self.assertEqual([e.customer_name for e in entries], ["田中", "佐藤"])  # 時刻順にソートされる

    def test_customer_records_feed_build_customer_detail_view(self):
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        self._confirm(flow, "user_a", ("shop_1", "2026-08-10", "11:00"), "田中", "カット")
        self._confirm(flow, "user_e", ("shop_1", "2026-08-17", "11:00"), "田中", "カラー")

        records = store.customer_records("田中")
        view = build_customer_detail_view("田中", records)
        self.assertEqual(view.total_bookings, 2)
        self.assertEqual(view.recent_history[0].status, BOOKING_UPCOMING_STATUS)
        # 来店予定はNO_SHOW_CONFIRMED_STATUSではないため、無断キャンセルとしては数えない。
        self.assertEqual(view.no_show_confirmed_count, 0)

    def test_find_upcoming_bookings_for_customer_returns_multiple_confirmed_slots(self):
        # concurrent-booking-per-customer-state-overwrite-design.md「残る課題」の調査:
        # BookingSlotManager自体はcustomer_nameを保持しないため直接検索できないが、
        # 本メソッドで同一店舗・同一顧客名の複数confirmed(来店予定)枠を日時昇順で
        # 列挙できることを確認する。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        self._confirm(flow, "user_a", ("shop_1", "2026-08-24", "11:00"), "田中", "カラー")
        # present_candidates()は既存confirmed状態への上書きをエスカレーションするため、
        # 同一user_idで2件目を確定させる前に1件目を確定済み会話メモリから外す
        # (test_count_unique_customers_counts_distinct_names_per_storeと同じ手順)。
        flow.archive_completed_conversations(datetime(2026, 8, 26, 10, 0, 0))
        self._confirm(flow, "user_a", ("shop_1", "2026-08-10", "11:00"), "田中", "カット")

        entries = store.find_upcoming_bookings_for_customer("shop_1", "田中")
        # 確定順ではなく来店日時の昇順で返る。
        self.assertEqual([e.menu for e in entries], ["カット", "カラー"])

    def test_find_upcoming_bookings_for_customer_excludes_cancelled_other_store_and_name(self):
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        self._confirm(flow, "user_a", ("shop_1", "2026-08-10", "11:00"), "田中", "カット")
        flow.cancel_booking("user_a", T0 + timedelta(minutes=5))  # キャンセル済みは除外されるべき
        self._confirm(flow, "user_b", ("shop_1", "2026-08-17", "11:00"), "佐藤", "カラー")  # 別顧客
        self._confirm(flow, "user_c", ("shop_2", "2026-08-17", "11:00"), "田中", "カラー")  # 別店舗

        self.assertEqual(store.find_upcoming_bookings_for_customer("shop_1", "田中"), [])

    def test_unconfirmed_booking_is_not_recorded(self):
        # select_slot()止まり(provide_details()未実行)では記録されない。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        flow.present_candidates("user_a", now=T0)
        flow.select_slot("user_a", ("shop_1", "2026-08-10", "11:00"), T0)
        self.assertEqual(store.list_booking_entries("shop_1", date(2026, 8, 1), date(2026, 8, 31)), [])

    def test_count_confirmed_bookings_counts_per_store(self):
        # trial-end-scheduler-design.md「件数条件(予約20件)」判定用。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        self._confirm(flow, "user_a", ("shop_1", "2026-08-10", "11:00"), "田中", "カット")
        self._confirm(flow, "user_b", ("shop_1", "2026-08-10", "16:00"), "佐藤", "カラー")
        self._confirm(flow, "user_c", ("shop_2", "2026-08-10", "12:00"), "山本", "カット")  # 別店舗

        self.assertEqual(store.count_confirmed_bookings("shop_1"), 2)
        self.assertEqual(store.count_confirmed_bookings("shop_2"), 1)
        self.assertEqual(store.count_confirmed_bookings("shop_3"), 0)

    def test_count_confirmed_bookings_keeps_counting_cancelled_records(self):
        # 「予約20件到達」は利用実績の指標であり、キャンセル済みレコードも
        # カウントし続ける(list_booking_entries()の来店予定一覧とは異なる)。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        key = ("shop_1", "2026-08-10", "11:00")
        self._confirm(flow, "user_a", key, "田中", "カット")
        flow.cancel_booking("user_a", T0 + timedelta(minutes=5))

        self.assertEqual(store.count_confirmed_bookings("shop_1"), 1)
        self.assertEqual(store.list_booking_entries("shop_1", date(2026, 8, 1), date(2026, 8, 31)), [])

    def test_count_unique_customers_counts_distinct_names_per_store(self):
        # billing-upgrade-flow-design.md 1節の利用実績レポート4項目目(ご利用いただいた
        # お客様数)用。同じお客様の複数回予約は1人として数える。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        self._confirm(flow, "user_a", ("shop_1", "2026-08-10", "11:00"), "田中", "カット")
        # concurrent-booking-per-customer-state-overwrite-design.md「対応方針1」準拠。
        # present_candidates()は既存confirmed状態への上書きをエスカレーションするため、
        # 同一user_idでのリピート予約を試す前に、本番同様1件目をarchive_completed_conversations()
        # で確定済み会話メモリから外す(来店日+ARCHIVE_AFTER_VISIT経過後に自動で行われる処理、
        # confirmed-state-archival.md準拠)。
        flow.archive_completed_conversations(datetime(2026, 8, 12, 10, 0, 0))
        self._confirm(flow, "user_a", ("shop_1", "2026-08-17", "11:00"), "田中", "カラー")  # リピート
        self._confirm(flow, "user_b", ("shop_1", "2026-08-10", "16:00"), "佐藤", "カラー")
        self._confirm(flow, "user_c", ("shop_2", "2026-08-10", "12:00"), "山本", "カット")  # 別店舗

        self.assertEqual(store.count_unique_customers("shop_1"), 2)
        self.assertEqual(store.count_unique_customers("shop_2"), 1)
        self.assertEqual(store.count_unique_customers("shop_3"), 0)
        # のべ件数(count_confirmed_bookings)はリピート分も数えるため、人数以上になる。
        self.assertEqual(store.count_confirmed_bookings("shop_1"), 3)

    def test_count_unique_customers_keeps_counting_cancelled_records(self):
        # count_confirmed_bookings()と同じく、利用実績の指標のためキャンセル済みレコードの
        # お客様も引き続き「利用いただいたお客様」として数える。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        key = ("shop_1", "2026-08-10", "11:00")
        self._confirm(flow, "user_a", key, "田中", "カット")
        flow.cancel_booking("user_a", T0 + timedelta(minutes=5))

        self.assertEqual(store.count_unique_customers("shop_1"), 1)

    def test_cancel_booking_after_confirmed_updates_record_store_status(self):
        # booking-record-store-design.md「次の課題」だった、cancel_booking()と連動した
        # 記録更新(削除はせずCANCELLED_STATUSへ更新)を確認する。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        key = ("shop_1", "2026-08-10", "11:00")
        self._confirm(flow, "user_a", key, "田中", "カット")

        flow.cancel_booking("user_a", T0 + timedelta(minutes=5))

        # 予約一覧(来店予定のみを対象とする想定)からは除外される。
        self.assertEqual(store.list_booking_entries("shop_1", date(2026, 8, 1), date(2026, 8, 31)), [])
        # 顧客詳細ページの履歴には残り、statusがキャンセル済みに更新される(削除はしない)。
        records = store.customer_records("田中")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].status, CANCELLED_STATUS)

    def test_change_booking_after_confirmed_updates_record_store_status(self):
        # change_booking()はCANCELLED_STATUSではなくCHANGED_STATUSへ更新し、
        # オーナー通知のescalation_reason(booking_change_started)との区別を保つ。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        key = ("shop_1", "2026-08-10", "11:00")
        self._confirm(flow, "user_a", key, "田中", "カット")

        flow.change_booking("user_a", T0 + timedelta(minutes=5))

        self.assertEqual(store.list_booking_entries("shop_1", date(2026, 8, 1), date(2026, 8, 31)), [])
        records = store.customer_records("田中")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].status, CHANGED_STATUS)

        # 変更後に新しい日時で再確定すると、旧レコード(変更済み)とは別に新レコードが
        # 来店予定として追加される(旧レコードを上書きするのではなく2件になる)。
        self._confirm(flow, "user_a", ("shop_1", "2026-08-17", "11:00"), "田中", "カット", now=T0 + timedelta(minutes=6))
        records_after = store.customer_records("田中")
        self.assertEqual(len(records_after), 2)
        statuses = sorted(r.status for r in records_after)
        self.assertEqual(statuses, sorted([CHANGED_STATUS, BOOKING_UPCOMING_STATUS]))

    def test_cancel_booking_without_record_store_does_not_raise(self):
        # record_store未指定(既定None)でもcancel_booking()は従来通り例外なく動作する(後方互換)。
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        self._confirm(flow, "user_a", ("shop_1", "2026-08-10", "11:00"), "田中", "カット")
        result = flow.cancel_booking("user_a", T0 + timedelta(minutes=5))
        self.assertTrue(result.found)

    def test_record_visited_updates_status_and_excludes_from_booking_list(self):
        # no-show-handling.mdの検知条件2(オーナーが予約一覧から「来店済み」を1タップ)を反映する。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        key = ("shop_1", "2026-08-10", "11:00")
        self._confirm(flow, "user_a", key, "田中", "カット")

        store.record_visited("shop_1", key)

        # 来店済みは「来店予定」一覧からは外れる(cancel/change済みと同様の扱い)。
        self.assertEqual(store.list_booking_entries("shop_1", date(2026, 8, 1), date(2026, 8, 31)), [])
        records = store.customer_records("田中")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].status, VISITED_STATUS)

    def test_record_no_show_confirmed_is_counted_by_customer_detail_view(self):
        # オーナーが無断キャンセル候補を最終確定した際、build_customer_detail_view()の
        # 無断キャンセル確定数・直近の無断キャンセル日に反映されることを確認する。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        key = ("shop_1", "2026-08-10", "11:00")
        self._confirm(flow, "user_a", key, "田中", "カット")

        store.record_no_show_confirmed("shop_1", key)

        records = store.customer_records("田中")
        view = build_customer_detail_view("田中", records)
        self.assertEqual(view.no_show_confirmed_count, 1)
        self.assertEqual(view.latest_no_show_date, date(2026, 8, 10))

    def test_record_visited_for_unknown_slot_does_not_raise(self):
        # 一致するレコードが無い場合(record_store未指定のまま確定した過去データ等)は何もしない。
        store = InMemoryBookingRecordStore()
        store.record_visited("shop_1", ("shop_1", "2026-08-10", "11:00"))
        self.assertEqual(store.customer_records("田中"), [])

    def test_record_reminder_replied_updates_customer_detail_view(self):
        # customer-reply-detection-design.md準拠。record_reminder_replied()の直接呼び出しが
        # build_customer_detail_view()の「前回リマインドへの返信」に反映されることを確認する。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        key = ("shop_1", "2026-08-10", "11:00")
        self._confirm(flow, "user_a", key, "田中", "カット")

        records_before = store.customer_records("田中")
        self.assertFalse(records_before[0].reminder_replied)
        view_before = build_customer_detail_view("田中", records_before)
        self.assertFalse(view_before.latest_reminder_replied)

        store.record_reminder_replied("shop_1", key)

        records_after = store.customer_records("田中")
        self.assertTrue(records_after[0].reminder_replied)
        view_after = build_customer_detail_view("田中", records_after)
        self.assertTrue(view_after.latest_reminder_replied)
        # statusは変化しない(reminder_repliedはstatusとは独立したフラグ)。
        self.assertEqual(records_after[0].status, BOOKING_UPCOMING_STATUS)

    def test_record_reminder_replied_for_unknown_slot_does_not_raise(self):
        store = InMemoryBookingRecordStore()
        store.record_reminder_replied("shop_1", ("shop_1", "2026-08-10", "11:00"))
        self.assertEqual(store.customer_records("田中"), [])

    def test_flow_record_reminder_reply_updates_store_only_when_confirmed(self):
        # ConversationFlowStateMachine.record_reminder_reply()経由の配線を確認する。
        # candidates_presented段階(未確定)では何もしない。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        flow.present_candidates("user_a", now=T0)
        flow.record_reminder_reply("user_a")  # 例外を送出しない
        self.assertEqual(store.customer_records("田中"), [])

        key = ("shop_1", "2026-08-10", "11:00")
        self._confirm(flow, "user_a", key, "田中", "カット")
        flow.record_reminder_reply("user_a")

        self.assertTrue(store.customer_records("田中")[0].reminder_replied)

    def test_flow_record_reminder_reply_without_record_store_does_not_raise(self):
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator())
        self._confirm(flow, "user_a", ("shop_1", "2026-08-10", "11:00"), "田中", "カット")
        flow.record_reminder_reply("user_a")  # record_store未指定でも例外を送出しない

    def test_flow_record_reminder_reply_unknown_user_does_not_raise(self):
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        flow.record_reminder_reply("unknown_user")

    def test_list_booking_entries_carries_store_id_and_slot_key_for_owner_actions(self):
        # booking-record-store-design.md「MVPスコープの範囲外として残す点」にあった、
        # 予約一覧ページの「来店済み」チェック操作からrecord_visited()への実呼び出し配線には
        # どのレコードかを特定する識別子が必要。list_booking_entries()が返すBookingListEntryに
        # store_id/slot_keyが含まれ、mark_booking_visited()にそのまま渡せることを確認する。
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        key = ("shop_1", "2026-08-10", "11:00")
        self._confirm(flow, "user_a", key, "田中", "カット")

        entries = store.list_booking_entries("shop_1", date(2026, 8, 1), date(2026, 8, 31))
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0].store_id, "shop_1")
        self.assertEqual(entries[0].slot_key, key)


class MarkBookingOwnerActionTest(unittest.TestCase):
    """mark_booking_visited()/mark_booking_no_show_confirmed()
    (booking-record-store-design.md「MVPスコープの範囲外として残す点」だった、予約一覧ページの
    「来店済み」チェック・無断キャンセル確定操作からrecord_storeへの実呼び出し配線)を確認する。
    実際の画面描画・クリックイベント自体はホスティング基盤確定後の課題として引き続き残る。
    """

    def _confirm(self, flow, user_id, slot_key, name, menu, now=T0):
        flow.present_candidates(user_id, now=now)
        self.assertTrue(flow.select_slot(user_id, slot_key, now).success)
        result = flow.provide_details(user_id, name, menu, now)
        self.assertTrue(result.confirmed)

    def test_mark_booking_visited_updates_record_store(self):
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        key = ("shop_1", "2026-08-10", "11:00")
        self._confirm(flow, "user_a", key, "田中", "カット")
        entry = store.list_booking_entries("shop_1", date(2026, 8, 1), date(2026, 8, 31))[0]

        self.assertTrue(mark_booking_visited(store, entry))

        records = store.customer_records("田中")
        self.assertEqual(records[0].status, VISITED_STATUS)

    def test_mark_booking_no_show_confirmed_updates_record_store(self):
        store = InMemoryBookingRecordStore()
        flow = ConversationFlowStateMachine(BookingSlotManager(), EscalationConsolidator(), record_store=store)
        key = ("shop_1", "2026-08-10", "11:00")
        self._confirm(flow, "user_a", key, "田中", "カット")
        entry = store.list_booking_entries("shop_1", date(2026, 8, 1), date(2026, 8, 31))[0]

        self.assertTrue(mark_booking_no_show_confirmed(store, entry))

        records = store.customer_records("田中")
        self.assertEqual(records[0].status, NO_SHOW_CONFIRMED_STATUS)

    def test_mark_booking_visited_without_slot_key_is_noop(self):
        # record_storeを介さず組み立てられたBookingListEntry(slot_key未設定)では何もしない。
        store = InMemoryBookingRecordStore()
        entry = BookingListEntry(date(2026, 8, 10), 11 * 60, "田中", "カット")

        self.assertFalse(mark_booking_visited(store, entry))
        self.assertFalse(mark_booking_no_show_confirmed(store, entry))


class SystemEscalationReasonLabelParityTest(unittest.TestCase):
    """SYSTEM_ESCALATION_REASONSと_SYSTEM_EVENT_LABELSの対応漏れを防ぐ回帰テスト。

    2026-11-22にsecond_booking_while_confirmed_existsがSYSTEM_ESCALATION_REASONSには
    追加済みなのに_SYSTEM_EVENT_LABELS側への追加が漏れ、オーナー通知の「種別:」欄が
    デフォルトの「予約以外のご相談」にフォールバックしていた実バグ
    (concurrent-booking-per-customer-state-overwrite-design.md参照)を踏まえ、
    同種の追加漏れを次回以降は自動検知できるようにする。
    """

    def test_every_system_escalation_reason_has_a_label(self):
        from engine import SYSTEM_ESCALATION_REASONS, _SYSTEM_EVENT_LABELS

        missing = SYSTEM_ESCALATION_REASONS - _SYSTEM_EVENT_LABELS.keys()
        self.assertEqual(
            missing, set(),
            f"_SYSTEM_EVENT_LABELSへのラベル追加が漏れているescalation_reason: {missing}",
        )


if __name__ == "__main__":
    unittest.main()
