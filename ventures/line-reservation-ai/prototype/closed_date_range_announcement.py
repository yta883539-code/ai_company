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


# message-tone-variants.mdの3トーン(formal/standard/casual)出し分けを適用する。
# dormant_mode_scheduler.py・dunning_notification_scheduler.py等、他venture内の
# 通知系モジュールと同じローカル複製方式(engine.pyへは依存しない)。
MESSAGE_TONES = ("formal", "standard", "casual")


def _render_by_tone(tone: str, variants: dict) -> str:
    """未知のtone値はstandardにフォールバックする(他モジュールと同じ安全側の挙動)。"""
    return variants.get(tone, variants["standard"])


# new-year-holiday-hours-announcement-design.md 4節の文面案(standardトーンは
# 同節の文言そのもの)。カジュアル・フォーマルは同ファイルの出し分け指針
# (絵文字1〜2種類まで/「!」1つまで、フォーマルは絵文字・感嘆符なし+あいさつ文追加)を
# 踏まえてmessage-tone-variants.md既存テンプレートと揃えた言い回しで書き起こした。
_ANNOUNCEMENT_MESSAGE = {
    "formal": """当店: 【年末年始休業のお知らせ】
    平素より格別のご高配を賜り、誠にありがとうございます。
    当店は{休業期間}の期間、休業とさせていただきます。
    {営業再開日}より通常通り営業・ご予約受付を再開いたします。
    休業中にいただいたメッセージへのご返信は{営業再開日}以降となりますので、あらかじめご了承くださいませ。
    本年も大変お世話になりました。来年もどうぞよろしくお願い申し上げます。""",
    "standard": """当店: 【年末年始休業のお知らせ】
    当店は{休業期間}の期間、休業とさせていただきます。
    {営業再開日}より通常通り営業・ご予約受付を再開いたします。
    休業中にいただいたメッセージへの返信は{営業再開日}以降となりますので、あらかじめご了承ください。
    本年も大変お世話になりました。来年もどうぞよろしくお願いいたします。""",
    "casual": """当店: 【年末年始はおやすみします】🎍
    {休業期間}はお休みをいただきます。
    {営業再開日}から通常通り営業・予約受付を再開します。
    お休み中にいただいたメッセージの返信は{営業再開日}以降になるので、ご了承くださいね。
    今年もありがとうございました。よいお年をお迎えください!""",
}


def build_closed_range_announcement_message(
    closed_range: ClosedDateRange, resume_date: date, tone: str = "standard"
) -> str:
    """design 4節の文面案を実装する。`closed_range`・`resume_date`は
    `build_announcement_candidates()`の戻り値の要素をそのまま渡す想定(表示条件
    〈3日以上連続〉を満たすかどうかの判定は呼び出し側が同関数で済ませている前提とし、
    本関数では再判定しない)。あくまで文面テキストの生成のみを行い、LINE公式アカウント
    マネージャーへの貼り付け・一斉送信自体は店主本人が行う(design 5節のスコープ外事項を
    踏襲、本関数からの実LINE API呼び出しは一切行わない)。
    """
    template = _render_by_tone(tone, _ANNOUNCEMENT_MESSAGE)
    return template.format(
        休業期間=format_closed_range_label(closed_range),
        営業再開日=format_date_with_weekday(resume_date),
    )


def build_announcement_drafts(
    closed_dates: frozenset[date],
    closed_weekdays: frozenset[int] = frozenset(),
    tone: str = "standard",
    threshold_days: int = ANNOUNCEMENT_THRESHOLD_DAYS,
) -> list[str]:
    """owner-settings-wireframe.mdの「[休業アナウンス文面を生成]」ボタンが実際に表示する
    文面テキスト一覧を1回の呼び出しで得るための結合関数。`build_announcement_candidates()`
    (表示条件を満たす区間の抽出・翌営業日算出)と`build_closed_range_announcement_message()`
    (文面生成)はこれまで個別に呼び出す必要があったが、呼び出し側(owner設定画面)が
    `ClosedDateRange`・`resume_date`のペアを自分で取り回す必要がないよう、本関数でまとめた。
    表示条件を満たす区間が複数ある場合(例: 休業登録が年末年始と別の時期の2区間に分かれている
    場合)は、区間の開始日昇順で複数件の文面を返す(`build_announcement_candidates()`の
    並び順をそのまま踏襲)。表示条件を満たす区間が1つもない場合は空リストを返す。
    あくまで文面テキストの生成のみを行い、実LINE API呼び出し・自動一斉送信は一切行わない
    (design 5節のスコープ外事項を踏襲、MVPは店主によるコピー&ペースト運用のまま)。
    """
    candidates = build_announcement_candidates(closed_dates, closed_weekdays, threshold_days)
    return [
        build_closed_range_announcement_message(closed_range, resume_date, tone)
        for closed_range, resume_date in candidates
    ]
