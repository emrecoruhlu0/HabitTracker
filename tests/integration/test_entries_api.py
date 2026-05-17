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
