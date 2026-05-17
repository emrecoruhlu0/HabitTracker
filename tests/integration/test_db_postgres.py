"""Testcontainers PostgreSQL tabanlı integration testler.

Şartname gereği "Testcontainers ile en az 2 test". Bu modül 2+ test sağlar.
Docker yoksa atlanır.
"""

from datetime import date

import pytest

try:
    from testcontainers.postgres import PostgresContainer
except ImportError:  # pragma: no cover
    PostgresContainer = None  # type: ignore[assignment]

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def pg_engine():
    if PostgresContainer is None:
        pytest.skip("testcontainers not installed")
    try:
        with PostgresContainer("postgres:16-alpine") as pg:
            url = pg.get_connection_url().replace("postgresql+psycopg2", "postgresql")
            url = url.replace("postgresql://", "postgresql+psycopg2://")
            engine = create_engine(url, future=True)
            import src.models  # noqa: F401
            from src.db import Base

            Base.metadata.create_all(bind=engine)
            yield engine
            engine.dispose()
    except Exception as exc:  # docker yoksa atla
        pytest.skip(f"Docker/Postgres container kullanılamıyor: {exc}")


@pytest.fixture()
def pg_session(pg_engine):
    SessionLocal = sessionmaker(bind=pg_engine, autoflush=False, autocommit=False, future=True)
    s = SessionLocal()
    try:
        # her test öncesi tabloyu temizle
        from src.models import Entry

        s.query(Entry).delete()
        s.commit()
        yield s
    finally:
        s.close()


def test_postgres_insert_and_read(pg_session):
    from src.services import repository as repo

    repo.upsert_entry(pg_session, date(2026, 5, 17), sport=True, creatine=False)
    rows = repo.list_entries(pg_session)
    assert len(rows) == 1
    assert rows[0].sport is True


def test_postgres_unique_date_constraint(pg_session):
    """Aynı tarihe iki kez yazmak upsert semantiği ile çalışmalı."""
    from src.services import repository as repo

    repo.upsert_entry(pg_session, date(2026, 5, 17), sport=True, creatine=False)
    repo.upsert_entry(pg_session, date(2026, 5, 17), sport=False, creatine=True)
    rows = repo.list_entries(pg_session)
    assert len(rows) == 1
    assert rows[0].creatine is True
