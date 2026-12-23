#!/usr/bin/env python3
"""new-year-holiday-hours-announcement-design.md 残課題準拠。
store_settings_save_flow.py保存済みの`closed_dates`(臨時休業日の集合)から、
(1) 1日刻みで連続する休業区間の検出、(2) 区間最終日の翌営業日
(`closed_weekdays`・`closed_dates`を考慮)の算出、を行う。

owner-settings-wireframe.md「1. 営業情報設定ページ」の「[休業アナウンス文面を生成]」
ボタン(2026-12-23 07:57 UTC導線反映時点では目視確認を前提にスコープ外としていた
専用ロジック本体)に対応する。文面生成(トーン出し分け)自体は本モジュールのスコープ外
とし、呼び出し側(未実装、実LINE API接続・本格開発フェーズで着手)が
ClosedDateRange.start/end/next_business_dayを文面テンプレートへ埋め込む想定。
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

# design: 表示条件は「1日刻みで3日以上連続する区間」。この定数は
# owner-settings-wireframe.md側のボタン表示条件と揃える。
ANNOUNCEMENT_THRESHOLD_DAYS = 3

# next_business_day()が無限ループに陥らないための安全上限(閉店日が
# 不自然に長期連続する設定ミスを想定)。
_MAX_NEXT_BUSINESS_DAY_LOOKAHEAD_DAYS = 400


class NextBusinessDayNotFoundError(RuntimeError):
    """closed_weekdays・closed_datesの組み合わせにより、
    _MAX_NEXT_BUSINESS_DAY_LOOKAHEAD_DAYS以内に営業日が見つからない場合に送出する
    (例: closed_weekdaysが7曜日全てを含むような設定ミス)。"""


# engine.py の_WEEKDAY_JA(label_from_slot_key()等で使用)と同じ曜日表記。
# 本モジュールはengine.pyに依存しない自己完結設計のため、別途定義する
# (engine._WEEKDAY_JAはアンダースコア始まりのモジュール内部定数で公開APIではない)。
_WEEKDAY_JA = ("月", "火", "水", "木", "金", "土", "日")


def format_date_with_weekday(d: date) -> str:
    """tone-and-manner-guideline.mdの数字表記規約("12/29(火)"形式)で日付を整形する。
    文面生成(トーン出し分け)自体への組み込みはnew-year-holiday-hours-announcement-
    design.md残課題のとおり見送り中だが、呼び出し側がいつ着手しても同じ書式の日付
    ラベルを使えるよう、日付表示部分のみ先に用意しておく。"""
    return f"{d.month}/{d.day}({_WEEKDAY_JA[d.weekday()]})"


def format_closed_range_label(closed_range: ClosedDateRange) -> str:
    """ClosedDateRangeを「12/29(火)〜1/3(日)」形式のラベルに整形する。"""
    return (
        f"{format_date_with_weekday(closed_range.start)}"
        f"〜{format_date_with_weekday(closed_range.end)}"
    )


@dataclass(frozen=True)
class ClosedDateRange:
    start: date
    end: date

    @property
    def length_days(self) -> int:
        return (self.end - self.start).days + 1

    def meets_announcement_threshold(
        self, threshold_days: int = ANNOUNCEMENT_THRESHOLD_DAYS
    ) -> bool:
        return self.length_days >= threshold_days


def find_consecutive_closed_date_ranges(
    closed_dates: frozenset[date],
) -> list[ClosedDateRange]:
    """design 2節: `closed_dates`を日付順に走査し、1日刻みで連続する区間を
    まとめて`ClosedDateRange`のリストを返す(開始日の昇順)。
    間に1日でも営業日(closed_datesに含まれない日)が挟まれば区間を分割する。
    空集合の場合は空リストを返す。"""
    if not closed_dates:
        return []

    sorted_dates = sorted(closed_dates)
    ranges: list[ClosedDateRange] = []
    range_start = sorted_dates[0]
    prev = sorted_dates[0]
    for current in sorted_dates[1:]:
        if current == prev + timedelta(days=1):
            prev = current
            continue
        ranges.append(ClosedDateRange(start=range_start, end=prev))
        range_start = current
        prev = current
    ranges.append(ClosedDateRange(start=range_start, end=prev))
    return ranges


def next_business_day(
    after: date,
    closed_weekdays: frozenset[int] = frozenset(),
    closed_dates: frozenset[date] = frozenset(),
) -> date:
    """design 2節: `after`の翌日から走査し、`closed_weekdays`
    (date.weekday()準拠、月=0〜日=6)にも`closed_dates`にも該当しない
    最初の日を翌営業日として返す。"""
    candidate = after + timedelta(days=1)
    for _ in range(_MAX_NEXT_BUSINESS_DAY_LOOKAHEAD_DAYS):
        if candidate.weekday() not in closed_weekdays and candidate not in closed_dates:
            return candidate
        candidate += timedelta(days=1)
    raise NextBusinessDayNotFoundError(
        f"{after}から{_MAX_NEXT_BUSINESS_DAY_LOOKAHEAD_DAYS}日以内に営業日が見つかりません"
        "(closed_weekdays/closed_datesの設定を確認してください)"
    )


def build_announcement_candidates(
    closed_dates: frozenset[date],
    closed_weekdays: frozenset[int] = frozenset(),
    threshold_days: int = ANNOUNCEMENT_THRESHOLD_DAYS,
) -> list[tuple[ClosedDateRange, date]]:
    """design 2節: 表示条件(閾値以上連続する区間)を満たす区間のみを対象に、
    各区間と翌営業日のペアを(開始日の昇順で)返す。
    owner-settings-wireframe.mdの「[休業アナウンス文面を生成]」ボタンが
    表示対象を決める際にそのまま使う想定。"""
    candidates = []
    for closed_range in find_consecutive_closed_date_ranges(closed_dates):
        if not closed_range.meets_announcement_threshold(threshold_days):
            continue
        resume_date = next_business_day(closed_range.end, closed_weekdays, closed_dates)
        candidates.append((closed_range, resume_date))
    return candidates
