import os
from collections.abc import Iterator

# Lokal/CI'da .env içindeki VDS prod DATABASE_URL'i (host=postgres) testlere
# sızıp init_db() sırasında çözülemeyen hosta bağlanmaya çalışmasın diye, daha
# Settings yüklenmeden önce in-memory SQLite'a sabitliyoruz. Testler kendi
# SQLite engine'lerini fixture'larda kuruyor; bu yalnızca lifespan/init_db'nin
# kullandığı global engine'i zararsız hale getirir.
os.environ["DATABASE_URL"] = "sqlite://"

# Testler HTTP (http://testserver) üzerinden çalışır; Secure cookie aksi halde
# saklanmaz ve oturum kurulamaz. Env üzerinden ayarlanır ki Settings yeniden
# yüklense bile (ör. test_backup_s3.py reload eder) değer korunur.
os.environ.setdefault("COOKIE_SECURE", "false")
os.environ.setdefault("JWT_SECRET", "test-secret")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402

from src.config import settings as _settings  # noqa: E402

_settings.cookie_secure = False


@pytest.fixture()
def sqlite_db_url(tmp_path) -> str:
    return f"sqlite:///{tmp_path / 'test.db'}"


@pytest.fixture()
def db_session(sqlite_db_url) -> Iterator[Session]:
    import src.models  # noqa: F401 — register Entry/User on Base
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
def test_user(db_session) -> "object":
    """Repository testleri için doğrudan DB'ye yazılmış bir kullanıcı."""
    from src.services import auth as auth_service

    return auth_service.register_user(db_session, "repo@test.com", "password123")


@pytest.fixture()
def anon_client(sqlite_db_url) -> Iterator[TestClient]:
    """Oturum açmamış (cookie'siz) API client'ı.

    Auth endpoint'lerini ve korumalı endpoint'lerin 401 davranışını test etmek için.
    """
    import src.db as db_mod
    import src.models  # noqa: F401

    test_engine = create_engine(
        sqlite_db_url, connect_args={"check_same_thread": False}, future=True
    )
    TestSessionLocal = sessionmaker(
        bind=test_engine, autoflush=False, autocommit=False, future=True
    )
    db_mod.Base.metadata.create_all(bind=test_engine)

    from src.db import get_db as real_get_db
    from src.main import app

    def override_get_db() -> Iterator[Session]:
        s = TestSessionLocal()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[real_get_db] = override_get_db

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    db_mod.Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture()
def client(anon_client) -> TestClient:
    """Oturum açmış API client'ı (varsayılan kullanıcı kayıtlı + cookie set).

    Mevcut entry/stats testleri bu fixture'la authenticated çalışır.
    """
    res = anon_client.post(
        "/auth/register", json={"email": "user@test.com", "password": "password123"}
    )
    assert res.status_code == 201, res.text
    return anon_client


@pytest.fixture()
def make_client(anon_client):
    """Aynı uygulamada birden çok kullanıcı oturumu açmak için fabrika.

    İzolasyon testlerinde kullanılır. Her çağrı ayrı cookie'li yeni bir
    TestClient döndürür (aynı backend / aynı DB).
    """
    from src.main import app

    created: list[TestClient] = []

    def _make(email: str, password: str = "password123") -> TestClient:
        c = TestClient(app)
        r = c.post("/auth/register", json={"email": email, "password": password})
        assert r.status_code == 201, r.text
        created.append(c)
        return c

    yield _make

    for c in created:
        c.close()
