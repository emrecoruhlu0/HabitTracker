from collections.abc import Iterable
from datetime import date, timedelta

from src.models import Entry
from src.schemas import StatsOut


def _by_date(entries: Iterable[Entry]) -> dict[date, Entry]:
    return {e.date: e for e in entries}


def calc_creatine_streak(entries: Iterable[Entry], today: date) -> int:
    """Bugünden geriye doğru ardışık `creatine=True` gün sayısı."""
    by_date = _by_date(entries)
    streak = 0
    cursor = today
    while True:
        e = by_date.get(cursor)
        if e is None or not e.creatine:
            break
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def habit_current_streak(logged_dates: Iterable[date], today: date) -> int:
    """Bugünden geriye doğru ardışık işaretli gün sayısı (generic alışkanlık)."""
    done = set(logged_dates)
    streak = 0
    cursor = today
    while cursor in done:
        streak += 1
        cursor -= timedelta(days=1)
    return streak


def _week_start(d: date) -> date:
    """Pazartesi'yi haftanın başı kabul eder."""
    return d - timedelta(days=d.weekday())


def count_sport_in_week(entries: Iterable[Entry], week_start: date) -> int:
    by_date = _by_date(entries)
    return sum(
        1
        for i in range(7)
        if (e := by_date.get(week_start + timedelta(days=i))) and e.sport
    )


def calc_weekly_sport_streak(entries: Iterable[Entry], today: date, goal: int = 3) -> int:
    """Bu haftadan geriye doğru ardışık `goal+ spor/hafta` sayısı."""
    cached = list(entries)
    streak = 0
    cursor = _week_start(today)
    while count_sport_in_week(cached, cursor) >= goal:
        streak += 1
        cursor -= timedelta(days=7)
    return streak


def calc_best_weekly_sport_streak(entries: Iterable[Entry], goal: int = 3) -> int:
    cached = list(entries)
    if not cached:
        return 0
    sport_dates = sorted(e.date for e in cached if e.sport)
    if not sport_dates:
        return 0
    first_week = _week_start(sport_dates[0])
    last_week = _week_start(sport_dates[-1])
    best = current = 0
    cursor = first_week
    while cursor <= last_week:
        if count_sport_in_week(cached, cursor) >= goal:
            current += 1
            best = max(best, current)
        else:
            current = 0
        cursor += timedelta(days=7)
    return best


def calc_month_totals(entries: Iterable[Entry], year: int, month: int) -> tuple[int, int]:
    sport = creatine = 0
    for e in entries:
        if e.date.year == year and e.date.month == month:
            sport += int(e.sport)
            creatine += int(e.creatine)
    return sport, creatine


def build_stats(entries: list[Entry], today: date) -> StatsOut:
    sport_total, creatine_total = calc_month_totals(entries, today.year, today.month)
    return StatsOut(
        creatine_streak=calc_creatine_streak(entries, today),
        weekly_sport_streak=calc_weekly_sport_streak(entries, today),
        best_weekly_sport_streak=calc_best_weekly_sport_streak(entries),
        month_sport_total=sport_total,
        month_creatine_total=creatine_total,
    )
