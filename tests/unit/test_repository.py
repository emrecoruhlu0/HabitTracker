from datetime import date

from src.services import repository as repo


def test_upsert_creates(db_session):
    e = repo.upsert_entry(db_session, date(2026, 5, 17), sport=True, creatine=False)
    assert e.sport is True
    assert e.creatine is False


def test_upsert_updates_existing(db_session):
    day = date(2026, 5, 17)
    repo.upsert_entry(db_session, day, sport=True, creatine=False)
    e = repo.upsert_entry(db_session, day, sport=False, creatine=True)
    assert e.sport is False
    assert e.creatine is True


def test_upsert_empty_deletes(db_session):
    day = date(2026, 5, 17)
    repo.upsert_entry(db_session, day, sport=True, creatine=True)
    repo.upsert_entry(db_session, day, sport=False, creatine=False)
    assert repo.get_entry(db_session, day) is None


def test_list_filters_by_range(db_session):
    repo.upsert_entry(db_session, date(2026, 5, 10), sport=True, creatine=False)
    repo.upsert_entry(db_session, date(2026, 5, 15), sport=True, creatine=False)
    repo.upsert_entry(db_session, date(2026, 5, 20), sport=True, creatine=False)
    rows = repo.list_entries(db_session, start=date(2026, 5, 12), end=date(2026, 5, 18))
    assert [r.date for r in rows] == [date(2026, 5, 15)]


def test_delete_returns_true_when_found(db_session):
    day = date(2026, 5, 17)
    repo.upsert_entry(db_session, day, sport=True, creatine=False)
    assert repo.delete_entry(db_session, day) is True
    assert repo.delete_entry(db_session, day) is False
