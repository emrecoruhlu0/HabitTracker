from datetime import date, timedelta

from src.models import Entry
from src.services.stats import (
    build_stats,
    calc_best_weekly_sport_streak,
    calc_creatine_streak,
    calc_month_totals,
    calc_weekly_sport_streak,
    count_sport_in_week,
)


def _entry(d: date, sport: bool = False, creatine: bool = False) -> Entry:
    return Entry(date=d, sport=sport, creatine=creatine)


class TestCreatineStreak:
    def test_empty_returns_zero(self):
        assert calc_creatine_streak([], date(2026, 5, 17)) == 0

    def test_three_consecutive_days(self):
        today = date(2026, 5, 17)
        entries = [
            _entry(today, creatine=True),
            _entry(today - timedelta(days=1), creatine=True),
            _entry(today - timedelta(days=2), creatine=True),
        ]
        assert calc_creatine_streak(entries, today) == 3

    def test_gap_breaks_streak(self):
        today = date(2026, 5, 17)
        entries = [
            _entry(today, creatine=True),
            # day -1 missing
            _entry(today - timedelta(days=2), creatine=True),
        ]
        assert calc_creatine_streak(entries, today) == 1

    def test_today_not_taken_zero(self):
        today = date(2026, 5, 17)
        entries = [_entry(today - timedelta(days=1), creatine=True)]
        assert calc_creatine_streak(entries, today) == 0

    def test_creatine_false_breaks(self):
        today = date(2026, 5, 17)
        entries = [
            _entry(today, creatine=True),
            _entry(today - timedelta(days=1), creatine=False),
        ]
        assert calc_creatine_streak(entries, today) == 1


class TestCountSportInWeek:
    def test_counts_only_sport_true(self):
        monday = date(2026, 5, 11)
        entries = [
            _entry(monday, sport=True),
            _entry(monday + timedelta(days=1), sport=False),
            _entry(monday + timedelta(days=2), sport=True),
        ]
        assert count_sport_in_week(entries, monday) == 2


class TestWeeklySportStreak:
    def test_no_entries(self):
        assert calc_weekly_sport_streak([], date(2026, 5, 17)) == 0

    def test_current_week_meets_goal(self):
        today = date(2026, 5, 17)  # sunday
        monday = date(2026, 5, 11)
        entries = [
            _entry(monday, sport=True),
            _entry(monday + timedelta(days=2), sport=True),
            _entry(monday + timedelta(days=4), sport=True),
        ]
        assert calc_weekly_sport_streak(entries, today) == 1

    def test_two_consecutive_weeks(self):
        today = date(2026, 5, 17)
        entries = []
        for w in range(2):
            week_start = date(2026, 5, 11) - timedelta(days=7 * w)
            for d in (0, 2, 4):
                entries.append(_entry(week_start + timedelta(days=d), sport=True))
        assert calc_weekly_sport_streak(entries, today) == 2


class TestBestWeeklySportStreak:
    def test_empty(self):
        assert calc_best_weekly_sport_streak([]) == 0

    def test_no_sport_returns_zero(self):
        entries = [_entry(date(2026, 5, 17), creatine=True)]
        assert calc_best_weekly_sport_streak(entries) == 0

    def test_best_is_three(self):
        entries = []
        # 3 ardışık iyi hafta
        for w in range(3):
            week_start = date(2026, 4, 6) + timedelta(days=7 * w)
            for d in (0, 2, 4):
                entries.append(_entry(week_start + timedelta(days=d), sport=True))
        # 1 boş hafta
        # 1 iyi hafta
        late = date(2026, 5, 11)
        for d in (0, 2, 4):
            entries.append(_entry(late + timedelta(days=d), sport=True))
        assert calc_best_weekly_sport_streak(entries) == 3


class TestMonthTotals:
    def test_counts_per_month(self):
        entries = [
            _entry(date(2026, 5, 1), sport=True, creatine=True),
            _entry(date(2026, 5, 15), sport=True),
            _entry(date(2026, 4, 30), sport=True, creatine=True),
        ]
        sport, creatine = calc_month_totals(entries, 2026, 5)
        assert sport == 2
        assert creatine == 1


class TestBuildStats:
    def test_returns_full_payload(self):
        today = date(2026, 5, 17)
        entries = [
            _entry(today, sport=True, creatine=True),
            _entry(today - timedelta(days=1), creatine=True),
        ]
        stats = build_stats(entries, today)
        assert stats.creatine_streak == 2
        assert stats.month_creatine_total == 2
        assert stats.month_sport_total == 1
