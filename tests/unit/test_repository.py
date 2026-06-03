from datetime import date

from src.services import repository as repo


def test_upsert_creates(db_session, test_user):
    e = repo.upsert_entry(db_session, test_user.id, date(2026, 5, 17), sport=True, creatine=False)
    assert e.sport is True
    assert e.creatine is False


def test_upsert_updates_existing(db_session, test_user):
    day = date(2026, 5, 17)
    repo.upsert_entry(db_session, test_user.id, day, sport=True, creatine=False)
    e = repo.upsert_entry(db_session, test_user.id, day, sport=False, creatine=True)
    assert e.sport is False
    assert e.creatine is True


def test_upsert_empty_deletes(db_session, test_user):
    day = date(2026, 5, 17)
    repo.upsert_entry(db_session, test_user.id, day, sport=True, creatine=True)
    repo.upsert_entry(db_session, test_user.id, day, sport=False, creatine=False)
    assert repo.get_entry(db_session, test_user.id, day) is None


def test_list_filters_by_range(db_session, test_user):
    repo.upsert_entry(db_session, test_user.id, date(2026, 5, 10), sport=True, creatine=False)
    repo.upsert_entry(db_session, test_user.id, date(2026, 5, 15), sport=True, creatine=False)
    repo.upsert_entry(db_session, test_user.id, date(2026, 5, 20), sport=True, creatine=False)
    rows = repo.list_entries(
        db_session, test_user.id, start=date(2026, 5, 12), end=date(2026, 5, 18)
    )
    assert [r.date for r in rows] == [date(2026, 5, 15)]


def test_delete_returns_true_when_found(db_session, test_user):
    day = date(2026, 5, 17)
    repo.upsert_entry(db_session, test_user.id, day, sport=True, creatine=False)
    assert repo.delete_entry(db_session, test_user.id, day) is True
    assert repo.delete_entry(db_session, test_user.id, day) is False


def test_first_user_adopts_orphan_entries(db_session):
    """Auth öncesi sahipsiz (user_id IS NULL) entry'ler ilk kayıt olan kullanıcıya geçer."""
    from src.models import Entry
    from src.services import auth as auth_service

    # Auth eklenmeden önce yazılmış eski veriler (user_id yok)
    db_session.add(Entry(date=date(2026, 5, 17), sport=True, creatine=True))
    db_session.add(Entry(date=date(2026, 5, 18), sport=False, creatine=True))
    db_session.commit()

    first = auth_service.register_user(db_session, "first@test.com", "password123")
    assert len(repo.list_entries(db_session, first.id)) == 2

    # Sonraki kullanıcı bu eski veriyi DEVRALMAZ
    second = auth_service.register_user(db_session, "second@test.com", "password123")
    assert len(repo.list_entries(db_session, second.id)) == 0


def test_entries_are_isolated_per_user(db_session):
    """Bir kullanıcının entry'si başka kullanıcıya görünmez."""
    from src.services import auth as auth_service

    alice = auth_service.register_user(db_session, "alice@test.com", "password123")
    bob = auth_service.register_user(db_session, "bob@test.com", "password123")

    repo.upsert_entry(db_session, alice.id, date(2026, 5, 17), sport=True, creatine=True)

    assert len(repo.list_entries(db_session, alice.id)) == 1
    assert len(repo.list_entries(db_session, bob.id)) == 0
    assert repo.get_entry(db_session, bob.id, date(2026, 5, 17)) is None
