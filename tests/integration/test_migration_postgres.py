"""Alembic migration'ının PostgreSQL üzerinde eski veriyi koruduğunu doğrular.

Senaryo (VDS gerçeği): Auth eklenmeden önce 'entries' tablosu PK=date ile dolu.
Migration çalıştıktan sonra:
  - users/entries şeması yeni hale gelir,
  - eski entry'ler korunur (user_id NULL = orphan),
  - ilk kullanıcı kayıt olunca bu orphan'lar ona devredilir.

Docker yoksa atlanır.
"""

import pytest

try:
    from testcontainers.postgres import PostgresContainer
except ImportError:  # pragma: no cover
    PostgresContainer = None  # type: ignore[assignment]

from alembic.config import Config
from sqlalchemy import create_engine, text

from alembic import command

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def legacy_pg_url():
    """Eski şemayla (PK=date) doldurulmuş bir Postgres döndürür."""
    if PostgresContainer is None:
        pytest.skip("testcontainers not installed")
    try:
        with PostgresContainer("postgres:16-alpine") as pg:
            url = pg.get_connection_url().replace("postgresql+psycopg2", "postgresql")
            url = url.replace("postgresql://", "postgresql+psycopg2://")
            engine = create_engine(url, future=True)
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "CREATE TABLE entries ("
                        "date DATE PRIMARY KEY, "
                        "sport BOOLEAN NOT NULL DEFAULT false, "
                        "creatine BOOLEAN NOT NULL DEFAULT false)"
                    )
                )
                conn.execute(
                    text("INSERT INTO entries (date, sport, creatine) VALUES "
                         "('2026-05-17', true, true), ('2026-05-18', false, true)")
                )
            engine.dispose()
            yield url
    except Exception as exc:  # docker yoksa atla
        pytest.skip(f"Docker/Postgres container kullanılamıyor: {exc}")


def test_migration_preserves_legacy_data_and_first_user_adopts(legacy_pg_url, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", legacy_pg_url)

    # alembic config'i bu DB'ye yönlendir
    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", legacy_pg_url)

    command.upgrade(cfg, "head")

    engine = create_engine(legacy_pg_url, future=True)

    # 1. Eski veriler korundu (henüz sahipsiz)
    with engine.connect() as conn:
        cnt = conn.execute(text("SELECT count(*) FROM entries")).scalar()
        orphans = conn.execute(
            text("SELECT count(*) FROM entries WHERE user_id IS NULL")
        ).scalar()
    assert cnt == 2
    assert orphans == 2

    # 2. İlk kullanıcı kayıt olunca orphan'ları devralır
    from sqlalchemy.orm import sessionmaker

    from src.services import auth as auth_service
    from src.services import repository as repo

    SessionLocal = sessionmaker(bind=engine, future=True)
    with SessionLocal() as s:
        first = auth_service.register_user(s, "owner@test.com", "password123")
        assert len(repo.list_entries(s, first.id)) == 2

        second = auth_service.register_user(s, "other@test.com", "password123")
        assert len(repo.list_entries(s, second.id)) == 0

    engine.dispose()
