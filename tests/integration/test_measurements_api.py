import pytest

pytestmark = pytest.mark.integration


def test_measurement_crud_flow(client):
    day = "2026-06-01"

    # GET missing -> 404
    assert client.get(f"/measurements/{day}").status_code == 404

    # PUT (upsert)
    r = client.put(f"/measurements/{day}", json={"weight_kg": 80.5, "waist_cm": 85.0})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["weight_kg"] == 80.5
    assert body["date"] == day
    assert body["chest_cm"] is None

    # GET
    assert client.get(f"/measurements/{day}").json()["weight_kg"] == 80.5

    # Listele
    assert len(client.get("/measurements").json()) == 1

    # DELETE
    assert client.delete(f"/measurements/{day}").status_code == 204
    assert client.delete(f"/measurements/{day}").status_code == 404


def test_measurement_all_null_rejected(client):
    r = client.put(
        "/measurements/2026-06-01",
        json={"weight_kg": None, "waist_cm": None, "chest_cm": None,
              "arm_cm": None, "body_fat_pct": None},
    )
    assert r.status_code == 400


def test_measurement_requires_auth(anon_client):
    assert anon_client.get("/measurements").status_code == 401
    assert anon_client.put("/measurements/2026-06-01", json={"weight_kg": 80}).status_code == 401


def test_measurement_isolated_between_users(make_client):
    alice = make_client("alice@m.com")
    bob = make_client("bob@m.com")

    alice.put("/measurements/2026-06-01", json={"weight_kg": 80})

    assert len(alice.get("/measurements").json()) == 1
    assert len(bob.get("/measurements").json()) == 0
    assert bob.get("/measurements/2026-06-01").status_code == 404
