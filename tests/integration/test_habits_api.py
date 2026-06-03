from datetime import date

import pytest

pytestmark = pytest.mark.integration


def test_habit_crud_flow(client):
    # Kayıtla gelen yerleşik habit sayısını referans al (Spor + Kreatin).
    base = len(client.get("/habits").json())

    # Oluştur
    r = client.post("/habits", json={"name": "Su içtim", "icon": "💧", "color": "#00aaff"})
    assert r.status_code == 201, r.text
    h = r.json()
    assert h["name"] == "Su içtim"
    assert h["done_today"] is False
    assert h["streak"] == 0
    hid = h["id"]

    # Listele
    r = client.get("/habits")
    assert r.status_code == 200
    assert len(r.json()) == base + 1

    # Güncelle
    r = client.patch(f"/habits/{hid}", json={"name": "Su (2L)"})
    assert r.status_code == 200
    assert r.json()["name"] == "Su (2L)"

    # Sil
    assert client.delete(f"/habits/{hid}").status_code == 204
    assert len(client.get("/habits").json()) == base


def test_habit_toggle_log_and_streak(client):
    hid = client.post("/habits", json={"name": "Koşu"}).json()["id"]
    today = date.today().isoformat()

    r = client.put(f"/habits/{hid}/logs/{today}")
    assert r.status_code == 200
    assert r.json()["done"] is True

    # done_today + streak yansıdı mı (yerleşik habit'ler de listede, id ile bul)
    def _find(hid: int) -> dict:
        return next(h for h in client.get("/habits").json() if h["id"] == hid)

    h = _find(hid)
    assert h["done_today"] is True
    assert h["streak"] == 1

    # Tekrar toggle -> kaldır
    assert client.put(f"/habits/{hid}/logs/{today}").json()["done"] is False
    assert _find(hid)["done_today"] is False


def test_habit_requires_auth(anon_client):
    assert anon_client.get("/habits").status_code == 401
    assert anon_client.post("/habits", json={"name": "X"}).status_code == 401


def test_habit_isolated_between_users(make_client):
    alice = make_client("alice@h.com")
    bob = make_client("bob@h.com")

    base = len(bob.get("/habits").json())
    hid = alice.post("/habits", json={"name": "Gizli"}).json()["id"]

    # Bob'un listesi alice'in eklediğinden etkilenmez (kendi yerleşikleri kalır).
    assert len(bob.get("/habits").json()) == base
    # Bob başkasının habit'ine erişemez -> 404
    assert bob.patch(f"/habits/{hid}", json={"name": "Hack"}).status_code == 404
    assert bob.delete(f"/habits/{hid}").status_code == 404
    assert bob.put(f"/habits/{hid}/logs/{date.today().isoformat()}").status_code == 404
