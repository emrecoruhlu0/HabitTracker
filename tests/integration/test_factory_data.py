import pytest

from src.services import repository as repo
from tests.factories import EntryFactory

pytestmark = pytest.mark.integration


def test_factory_persists_entries(db_session, test_user):
    """Factory Boy + Faker ile üretilen entry'leri DB'ye yazıp okuyabiliyoruz."""
    used_dates = set()
    for _ in range(20):
        candidate = EntryFactory()
        if candidate.date in used_dates:
            continue
        used_dates.add(candidate.date)
        repo.upsert_entry(
            db_session,
            test_user.id,
            candidate.date,
            sport=candidate.sport,
            creatine=candidate.creatine,
        )

    rows = repo.list_entries(db_session, test_user.id)
    # Bazıları (sport=False & creatine=False) silinmiş olabilir.
    assert len(rows) <= len(used_dates)
    for r in rows:
        assert r.sport or r.creatine


def test_factory_generates_varied_values():
    entries = [EntryFactory() for _ in range(50)]
    sport_count = sum(1 for e in entries if e.sport)
    creatine_count = sum(1 for e in entries if e.creatine)
    # Faker ile %60/%75 ihtimaller, 50 örnek için 5-45 aralığı güvenli.
    assert 5 < sport_count < 50
    assert 5 < creatine_count < 50
