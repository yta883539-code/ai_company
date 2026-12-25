#!/usr/bin/env python3
"""closed_date_range_announcement.pyの単体テスト。
new-year-holiday-hours-announcement-design.mdで設計した、連続休業区間の検出と
翌営業日算出を検証する。"""

import sys
import unittest
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from closed_date_range_announcement import (  # noqa: E402
    MESSAGE_TONES,
    ClosedDateRange,
    NextBusinessDayNotFoundError,
    build_announcement_candidates,
    build_announcement_drafts,
    build_closed_range_announcement_message,
    find_consecutive_closed_date_ranges,
    format_closed_range_label,
    format_date_with_weekday,
    next_business_day,
)


class FindConsecutiveClosedDateRangesTest(unittest.TestCase):
    def test_empty_set_returns_empty_list(self):
        self.assertEqual(find_consecutive_closed_date_ranges(frozenset()), [])

    def test_single_date_is_single_day_range(self):
        ranges = find_consecutive_closed_date_ranges(frozenset({date(2026, 12, 25)}))
        self.assertEqual(ranges, [ClosedDateRange(date(2026, 12, 25), date(2026, 12, 25))])

    def test_new_year_holiday_example_from_design_doc(self):
        closed = frozenset(
            date(2026, 12, 29) + timedelta(days=i) for i in range(6)
        )
        ranges = find_consecutive_closed_date_ranges(closed)
        self.assertEqual(ranges, [ClosedDateRange(date(2026, 12, 29), date(2027, 1, 3))])

    def test_single_business_day_gap_splits_into_two_ranges(self):
        closed = frozenset(
            {date(2026, 12, 29), date(2026, 12, 30), date(2027, 1, 2), date(2027, 1, 3)}
        )
        ranges = find_consecutive_closed_date_ranges(closed)
        self.assertEqual(
            ranges,
            [
                ClosedDateRange(date(2026, 12, 29), date(2026, 12, 30)),
                ClosedDateRange(date(2027, 1, 2), date(2027, 1, 3)),
            ],
        )

    def test_ranges_are_sorted_by_start_date_regardless_of_input_order(self):
        closed = frozenset({date(2027, 1, 2), date(2026, 12, 29)})
        ranges = find_consecutive_closed_date_ranges(closed)
        self.assertEqual(
            ranges,
            [
                ClosedDateRange(date(2026, 12, 29), date(2026, 12, 29)),
                ClosedDateRange(date(2027, 1, 2), date(2027, 1, 2)),
            ],
        )


class ClosedDateRangeLengthAndThresholdTest(unittest.TestCase):
    def test_length_days_single_day(self):
        self.assertEqual(ClosedDateRange(date(2026, 12, 25), date(2026, 12, 25)).length_days, 1)

    def test_length_days_multi_day(self):
        self.assertEqual(ClosedDateRange(date(2026, 12, 29), date(2027, 1, 3)).length_days, 6)

    def test_meets_default_threshold_at_exactly_three_days(self):
        self.assertTrue(
            ClosedDateRange(date(2026, 12, 29), date(2026, 12, 31)).meets_announcement_threshold()
        )

    def test_does_not_meet_default_threshold_at_two_days(self):
        self.assertFalse(
            ClosedDateRange(date(2026, 12, 29), date(2026, 12, 30)).meets_announcement_threshold()
        )

    def test_custom_threshold(self):
        two_day_range = ClosedDateRange(date(2026, 12, 29), date(2026, 12, 30))
        self.assertTrue(two_day_range.meets_announcement_threshold(threshold_days=2))


class NextBusinessDayTest(unittest.TestCase):
    def test_plain_next_day_with_no_restrictions(self):
        self.assertEqual(next_business_day(date(2026, 12, 24)), date(2026, 12, 25))

    def test_skips_closed_weekday_sunday(self):
        # 2027-01-03は日曜日。closed_weekdays={6}(日曜定休)なら1/4(月)が翌営業日。
        self.assertEqual(
            next_business_day(date(2027, 1, 2), closed_weekdays=frozenset({6})),
            date(2027, 1, 4),
        )

    def test_skips_additional_closed_dates_beyond_the_range(self):
        # 休業区間自体が12/29〜1/3でも、1/4がさらに臨時休業(closed_dates)なら1/5が翌営業日。
        self.assertEqual(
            next_business_day(
                date(2027, 1, 3), closed_dates=frozenset({date(2027, 1, 4)})
            ),
            date(2027, 1, 5),
        )

    def test_raises_when_no_business_day_found_within_lookahead(self):
        with self.assertRaises(NextBusinessDayNotFoundError):
            next_business_day(date(2026, 12, 24), closed_weekdays=frozenset(range(7)))


class BuildAnnouncementCandidatesTest(unittest.TestCase):
    def test_filters_out_ranges_below_threshold(self):
        closed = frozenset(
            {
                date(2026, 12, 25),  # 単発1日(閾値未満、除外)
                date(2026, 12, 29),
                date(2026, 12, 30),
                date(2026, 12, 31),
                date(2027, 1, 1),
                date(2027, 1, 2),
                date(2027, 1, 3),
            }
        )
        candidates = build_announcement_candidates(closed)
        self.assertEqual(len(candidates), 1)
        closed_range, resume_date = candidates[0]
        self.assertEqual(closed_range, ClosedDateRange(date(2026, 12, 29), date(2027, 1, 3)))
        self.assertEqual(resume_date, date(2027, 1, 4))

    def test_resume_date_accounts_for_closed_weekday_after_range(self):
        # 休業区間の翌日(1/4)が日曜定休日なら、1/5が翌営業日になる。
        closed = frozenset(
            {date(2026, 12, 29), date(2026, 12, 30), date(2026, 12, 31)}
        )
        candidates = build_announcement_candidates(
            closed, closed_weekdays=frozenset({6})
        )
        self.assertEqual(len(candidates), 1)
        _, resume_date = candidates[0]
        self.assertEqual(resume_date, date(2027, 1, 1))

    def test_no_candidates_when_all_ranges_below_threshold(self):
        closed = frozenset({date(2026, 12, 25), date(2026, 12, 26)})
        self.assertEqual(build_announcement_candidates(closed), [])

    def test_empty_closed_dates_returns_empty_list(self):
        self.assertEqual(build_announcement_candidates(frozenset()), [])


class FormatDateWithWeekdayTest(unittest.TestCase):
    def test_formats_design_doc_example_dates(self):
        self.assertEqual(format_date_with_weekday(date(2026, 12, 29)), "12/29(火)")
        self.assertEqual(format_date_with_weekday(date(2027, 1, 3)), "1/3(日)")
        self.assertEqual(format_date_with_weekday(date(2027, 1, 4)), "1/4(月)")


class FormatClosedRangeLabelTest(unittest.TestCase):
    def test_formats_design_doc_example_range(self):
        closed_range = ClosedDateRange(date(2026, 12, 29), date(2027, 1, 3))
        self.assertEqual(format_closed_range_label(closed_range), "12/29(火)〜1/3(日)")

    def test_single_day_range_still_uses_tilde_separator(self):
        closed_range = ClosedDateRange(date(2026, 12, 25), date(2026, 12, 25))
        self.assertEqual(format_closed_range_label(closed_range), "12/25(金)〜12/25(金)")


class BuildClosedRangeAnnouncementMessageTest(unittest.TestCase):
    def setUp(self):
        self.closed_range = ClosedDateRange(date(2026, 12, 29), date(2027, 1, 3))
        self.resume_date = date(2027, 1, 4)

    def test_standard_tone_matches_design_doc_wording(self):
        message = build_closed_range_announcement_message(self.closed_range, self.resume_date)
        self.assertEqual(
            message,
            """当店: 【年末年始休業のお知らせ】
    当店は12/29(火)〜1/3(日)の期間、休業とさせていただきます。
    1/4(月)より通常通り営業・ご予約受付を再開いたします。
    休業中にいただいたメッセージへの返信は1/4(月)以降となりますので、あらかじめご了承ください。
    本年も大変お世話になりました。来年もどうぞよろしくお願いいたします。""",
        )

    def test_default_tone_is_standard(self):
        self.assertEqual(
            build_closed_range_announcement_message(self.closed_range, self.resume_date),
            build_closed_range_announcement_message(
                self.closed_range, self.resume_date, tone="standard"
            ),
        )

    def test_formal_tone_has_no_emoji_and_no_exclamation_mark(self):
        message = build_closed_range_announcement_message(
            self.closed_range, self.resume_date, tone="formal"
        )
        self.assertNotIn("!", message)
        self.assertIn("ご高配", message)
        self.assertIn("12/29(火)〜1/3(日)", message)
        self.assertIn("1/4(月)", message)

    def test_casual_tone_allows_at_most_one_exclamation_mark_and_one_emoji(self):
        message = build_closed_range_announcement_message(
            self.closed_range, self.resume_date, tone="casual"
        )
        self.assertEqual(message.count("!"), 1)
        self.assertEqual(message.count("🎍"), 1)
        self.assertIn("12/29(火)〜1/3(日)", message)
        self.assertIn("1/4(月)", message)

    def test_unknown_tone_falls_back_to_standard(self):
        self.assertEqual(
            build_closed_range_announcement_message(
                self.closed_range, self.resume_date, tone="unknown"
            ),
            build_closed_range_announcement_message(self.closed_range, self.resume_date),
        )

    def test_message_tones_constant_matches_other_notification_modules(self):
        self.assertEqual(MESSAGE_TONES, ("formal", "standard", "casual"))

    def test_single_day_range_still_renders(self):
        single_day = ClosedDateRange(date(2026, 12, 25), date(2026, 12, 25))
        message = build_closed_range_announcement_message(single_day, date(2026, 12, 26))
        self.assertIn("12/25(金)〜12/25(金)", message)


class BuildAnnouncementDraftsTest(unittest.TestCase):
    def test_combines_candidates_and_message_generation(self):
        closed = frozenset(
            {
                date(2026, 12, 29),
                date(2026, 12, 30),
                date(2026, 12, 31),
                date(2027, 1, 1),
                date(2027, 1, 2),
                date(2027, 1, 3),
            }
        )
        drafts = build_announcement_drafts(closed)
        self.assertEqual(
            drafts,
            [
                build_closed_range_announcement_message(
                    ClosedDateRange(date(2026, 12, 29), date(2027, 1, 3)),
                    date(2027, 1, 4),
                )
            ],
        )

    def test_passes_through_tone_argument(self):
        closed = frozenset(
            {date(2026, 12, 29), date(2026, 12, 30), date(2026, 12, 31)}
        )
        drafts = build_announcement_drafts(closed, tone="casual")
        self.assertEqual(len(drafts), 1)
        self.assertEqual(drafts[0].count("🎍"), 1)

    def test_filters_out_ranges_below_threshold(self):
        closed = frozenset({date(2026, 12, 25), date(2026, 12, 26)})
        self.assertEqual(build_announcement_drafts(closed), [])

    def test_empty_closed_dates_returns_empty_list(self):
        self.assertEqual(build_announcement_drafts(frozenset()), [])

    def test_multiple_qualifying_ranges_return_multiple_drafts_in_start_date_order(self):
        closed = frozenset(
            {
                date(2026, 12, 29),
                date(2026, 12, 30),
                date(2026, 12, 31),
                date(2027, 2, 10),
                date(2027, 2, 11),
                date(2027, 2, 12),
            }
        )
        drafts = build_announcement_drafts(closed)
        self.assertEqual(len(drafts), 2)
        self.assertIn("12/29(火)〜12/31(木)", drafts[0])
        self.assertIn("2/10(水)〜2/12(金)", drafts[1])


if __name__ == "__main__":
    unittest.main()
