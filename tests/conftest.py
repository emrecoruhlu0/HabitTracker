import os
from collections.abc import Iterator

# Testcontainers'in Ryuk (resource reaper) container'i Docker Desktop on Windows
# ortaminda 8080 port-mapping'i yapamayip tum container baslatmayi patlatiyor.
# Ryuk sadece otomatik temizlik icindir; testlerdeki `with PostgresContainer(...)`
# bloklari cikista container'i zaten durduruyor, bu yuzden kapatmak guvenli.
os.environ.setdefault("TESTCONTAINERS_RYUK_DISABLED", "true")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker


@pytest.fixture()
def sqlite_db_url(tmp_path) -> str:
    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture()
def db_session(sqlite_db_url) -> Iterator[Session]:
    import src.models  # noqa: F401 — register Entry on Base
    from src.db import Base

    engine = create_engine(sqlite_db_url, connect_args={"check_same_thread": False}, future=True)
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(sqlite_db_url) -> Iterator[TestClient]:
    """API integration test client. Test başına izole SQLite kullanır."""

    # Temiz bir engine + Base
    import src.db as db_mod
    import src.models  # noqa: F401

    test_engine = create_engine(
        sqlite_db_url, connect_args={"check_same_thread": False}, future=True
    )
    TestSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, future=True
    )

    # Tabloyu yarat
    db_mod.Base.metadata.create_all(bind=test_engine)

    # main'i import et, get_db override et
    from src.main import app  # noqa: F401
    from src.main import get_db as real_get_db

    def override_get_db() -> Iterator[Session]:
        s = TestSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[real_get_db] = override_get_db

    # Lifespan'deki init_db() modül seviyesindeki src.db.engine'i kullanır.
    # .env'deki prod Postgres URL'ine bağlanmaması için test engine'ine yönlendir.
    orig_engine = db_mod.engine
    orig_sessionlocal = db_mod.SessionLocal
    db_mod.engine = test_engine
    db_mod.SessionLocal = TestSessionLocal

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    db_mod.engine = orig_engine
    db_mod.SessionLocal = orig_sessionlocal
    db_mod.Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()
