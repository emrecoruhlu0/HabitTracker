from datetime import date

import pytest
from pydantic import ValidationError

from src.schemas import EntryIn, EntryOut, StatsOut


class TestEntryIn:
    def test_defaults_false(self):
        e = EntryIn()
        assert e.sport is False
        assert e.creatine is False

    def test_accepts_booleans(self):
        e = EntryIn(sport=True, creatine=True)
        assert e.sport and e.creatine


class TestEntryOut:
    def test_serializes_date(self):
        e = EntryOut(date=date(2026, 5, 17), sport=True, creatine=False)
        assert e.model_dump()["date"] == date(2026, 5, 17)

    def test_invalid_date_rejected(self):
        with pytest.raises(ValidationError):
            EntryOut(date="not-a-date", sport=True, creatine=False)


class TestStatsOut:
    def test_constructs(self):
        s = StatsOut(
            creatine_streak=3,
            weekly_sport_streak=1,
            best_weekly_sport_streak=4,
            month_sport_total=10,
            month_creatine_total=12,
        )
        assert s.creatine_streak == 3
