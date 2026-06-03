from datetime import date

from src.services import repository as repo


def test_upsert_creates_measurement(db_session, test_user):
    m = repo.upsert_measurement(
        db_session, test_user.id, date(2026, 6, 1), weight_kg=80.5, waist_cm=85.0
    )
    assert m is not None
    assert m.weight_kg == 80.5
    assert m.waist_cm == 85.0
    assert m.chest_cm is None


def test_upsert_updates_existing(db_session, test_user):
    day = date(2026, 6, 1)
    repo.upsert_measurement(db_session, test_user.id, day, weight_kg=80.0)
    m = repo.upsert_measurement(db_session, test_user.id, day, weight_kg=79.0, arm_cm=35.0)

    assert m.weight_kg == 79.0
    assert m.arm_cm == 35.0
    # tek satır kaldı (unique user+date)
    assert len(repo.list_measurements(db_session, test_user.id)) == 1


def test_upsert_all_null_deletes(db_session, test_user):
    day = date(2026, 6, 1)
    repo.upsert_measurement(db_session, test_user.id, day, weight_kg=80.0)

    result = repo.upsert_measurement(
        db_session, test_user.id, day,
        weight_kg=None, waist_cm=None, chest_cm=None, arm_cm=None, body_fat_pct=None,
    )
    assert result is None
    assert repo.get_measurement(db_session, test_user.id, day) is None


def test_list_range_and_delete(db_session, test_user):
    for d in (date(2026, 6, 1), date(2026, 6, 5), date(2026, 6, 10)):
        repo.upsert_measurement(db_session, test_user.id, d, weight_kg=80.0)

    ranged = repo.list_measurements(
        db_session, test_user.id, start=date(2026, 6, 3), end=date(2026, 6, 7)
    )
    assert [m.date for m in ranged] == [date(2026, 6, 5)]

    assert repo.delete_measurement(db_session, test_user.id, date(2026, 6, 1)) is True
    assert repo.delete_measurement(db_session, test_user.id, date(2026, 6, 1)) is False
    assert len(repo.list_measurements(db_session, test_user.id)) == 2
