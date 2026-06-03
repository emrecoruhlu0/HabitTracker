from datetime import date

import pytest

pytestmark = pytest.mark.integration


def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_put_get_delete_flow(client):
    day = "2026-05-17"

    # GET missing -> default
    res = client.get(f"/entries/{day}")
    assert res.status_code == 200
    assert res.json() == {"date": day, "sport": False, "creatine": False}

    # PUT
    res = client.put(f"/entries/{day}", json={"sport": True, "creatine": True})
    assert res.status_code == 200
    assert res.json()["sport"] is True

    # GET
    res = client.get(f"/entries/{day}")
    assert res.json() == {"date": day, "sport": True, "creatine": True}

    # DELETE
    res = client.delete(f"/entries/{day}")
    assert res.status_code == 204

    # DELETE again -> 404
    res = client.delete(f"/entries/{day}")
    assert res.status_code == 404


def test_list_with_date_range(client):
    for d, s, c in [
        ("2026-05-10", True, False),
        ("2026-05-15", True, True),
        ("2026-05-20", False, True),
    ]:
        client.put(f"/entries/{d}", json={"sport": s, "creatine": c})

    res = client.get("/entries", params={"from_": "2026-05-12", "to": "2026-05-18"})
    assert res.status_code == 200
    body = res.json()
    assert len(body) == 1
    assert body[0]["date"] == "2026-05-15"


def test_stats_endpoint(client):
    today = date(2026, 5, 17).isoformat()
    client.put("/entries/2026-05-17", json={"sport": True, "creatine": True})
    client.put("/entries/2026-05-16", json={"sport": False, "creatine": True})
    client.put("/entries/2026-05-15", json={"sport": True, "creatine": True})

    res = client.get("/stats", params={"today": today})
    assert res.status_code == 200
    data = res.json()
    assert data["creatine_streak"] == 3
    assert data["month_creatine_total"] == 3
    assert data["month_sport_total"] == 2


def test_metrics_endpoint(client):
    res = client.get("/metrics")
    assert res.status_code == 200
    assert "http_request" in res.text or "python_info" in res.text


def test_upsert_empty_removes_record(client):
    day = "2026-05-17"
    client.put(f"/entries/{day}", json={"sport": True, "creatine": True})
    client.put(f"/entries/{day}", json={"sport": False, "creatine": False})
    res = client.get("/entries")
    assert all(e["date"] != day for e in res.json())


# --- Auth -------------------------------------------------------------------


def test_protected_requires_auth(anon_client):
    """Oturumsuz erişim 401 döner."""
    assert anon_client.get("/entries").status_code == 401
    assert anon_client.get("/stats").status_code == 401
    assert anon_client.put("/entries/2026-05-17", json={"sport": True}).status_code == 401


def test_register_login_logout_flow(anon_client):
    # Kayıt -> cookie set edilir, korumalı endpoint erişilebilir
    r = anon_client.post(
        "/auth/register", json={"email": "flow@test.com", "password": "password123"}
    )
    assert r.status_code == 201
    assert r.json()["email"] == "flow@test.com"
    assert anon_client.get("/auth/me").status_code == 200
    assert anon_client.get("/entries").status_code == 200

    # Çıkış -> cookie silinir
    assert anon_client.post("/auth/logout").status_code == 204
    assert anon_client.get("/auth/me").status_code == 401

    # Tekrar giriş
    r = anon_client.post(
        "/auth/login", json={"email": "flow@test.com", "password": "password123"}
    )
    assert r.status_code == 200
    assert anon_client.get("/auth/me").status_code == 200


def test_duplicate_email_rejected(anon_client):
    anon_client.post(
        "/auth/register", json={"email": "dup@test.com", "password": "password123"}
    )
    anon_client.post("/auth/logout")
    r = anon_client.post(
        "/auth/register", json={"email": "dup@test.com", "password": "password123"}
    )
    assert r.status_code == 400


def test_wrong_password_rejected(anon_client):
    anon_client.post(
        "/auth/register", json={"email": "wp@test.com", "password": "password123"}
    )
    anon_client.post("/auth/logout")
    r = anon_client.post(
        "/auth/login", json={"email": "wp@test.com", "password": "wrong-password"}
    )
    assert r.status_code == 401


def test_short_password_rejected(anon_client):
    r = anon_client.post(
        "/auth/register", json={"email": "short@test.com", "password": "short"}
    )
    assert r.status_code == 422  # pydantic min_length


def test_entries_isolated_between_users(make_client):
    """A kullanıcısının verisi B kullanıcısına görünmez."""
    alice = make_client("alice@api.com")
    bob = make_client("bob@api.com")

    alice.put("/entries/2026-05-17", json={"sport": True, "creatine": True})

    assert len(alice.get("/entries").json()) == 1
    assert len(bob.get("/entries").json()) == 0
    bob_view = bob.get("/entries/2026-05-17").json()
    assert bob_view == {"date": "2026-05-17", "sport": False, "creatine": False}
