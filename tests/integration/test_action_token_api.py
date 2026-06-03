from datetime import date

import pytest

pytestmark = pytest.mark.integration


def _make_habit_with_token(client) -> tuple[int, str]:
    hid = client.post("/habits", json={"name": "Kreatin", "icon": "💊"}).json()["id"]
    res = client.post(f"/habits/{hid}/token").json()
    return hid, res["token"]


def test_qr_png_returns_image(client):
    hid = client.post("/habits", json={"name": "Kreatin"}).json()["id"]
    r = client.get(f"/habits/{hid}/qr.png")
    assert r.status_code == 200
    assert r.headers["content-type"] == "image/png"
    assert r.content[:8] == b"\x89PNG\r\n\x1a\n"  # PNG magic byte


def test_api_action_token_toggles(client):
    _, token = _make_habit_with_token(client)
    today = date.today().isoformat()

    # İlk okutma -> işaretle
    r = client.post(f"/api/q/{token}")
    assert r.status_code == 200
    body = r.json()
    assert body["done"] is True
    assert body["habit"] == "Kreatin"
    assert body["date"] == today

    # İkinci okutma -> toggle ile kaldır
    assert client.post(f"/api/q/{token}").json()["done"] is False


def test_browser_action_page_returns_html(client):
    _, token = _make_habit_with_token(client)
    r = client.get(f"/q/{token}")
    assert r.status_code == 200
    assert r.headers["content-type"].startswith("text/html")
    assert "Kreatin" in r.text


def test_invalid_token_404(client):
    assert client.post("/api/q/yok-boyle-bir-token").status_code == 404
    assert client.get("/q/yok-boyle-bir-token").status_code == 404


def test_revoked_token_404(client):
    hid, token = _make_habit_with_token(client)
    assert client.delete(f"/habits/{hid}/token").status_code == 204
    assert client.post(f"/api/q/{token}").status_code == 404


def test_rotate_invalidates_old_token(client):
    hid, old_token = _make_habit_with_token(client)
    new_token = client.post(f"/habits/{hid}/token/rotate").json()["token"]

    assert old_token != new_token
    assert client.post(f"/api/q/{old_token}").status_code == 404
    assert client.post(f"/api/q/{new_token}").status_code == 200


def test_action_token_needs_no_auth(client, make_client):
    """Token, oturum olmadan da çalışır (QR/ESP32) ama hesaba erişim vermez."""
    _, token = _make_habit_with_token(client)

    # Oturumsuz bir client ile sadece token endpoint'i çalışır
    anon = make_client("biri@x.com")
    anon.cookies.clear()  # tamamen oturumsuz hale getir
    assert anon.post(f"/api/q/{token}").status_code == 200
    # ama hesap verisine erişemez
    assert anon.get("/habits").status_code == 401


def test_issue_token_idempotent_keeps_qr_stable(client):
    hid = client.post("/habits", json={"name": "Kreatin"}).json()["id"]
    t1 = client.post(f"/habits/{hid}/token").json()["token"]
    t2 = client.post(f"/habits/{hid}/token").json()["token"]
    assert t1 == t2  # POST /token QR'ı değiştirmez


# --- Okutma logları (scan audit) --------------------------------------------


def test_scan_logs_record_each_scan_append_only(client):
    """Her okutma kalıcı log'a satır ekler; toggle ile silinmez."""
    hid, token = _make_habit_with_token(client)
    today = date.today().isoformat()

    client.post(f"/api/q/{token}")  # işaretle
    client.post(f"/api/q/{token}")  # toggle ile kaldır

    logs = client.get(f"/habits/{hid}/scan-logs").json()
    assert len(logs) == 2  # her iki okutma da loglandı
    # En yeniden eskiye sıralı: ilk eleman son okutma (işaret kaldırıldı)
    assert logs[0]["resulted_done"] is False
    assert logs[1]["resulted_done"] is True
    assert all(item["date"] == today for item in logs)
    assert all(item["source"] == "esp32" for item in logs)


def test_scan_logs_distinguish_source_browser_vs_esp32(client):
    hid, token = _make_habit_with_token(client)
    client.get(f"/q/{token}")  # QR tarayıcıyla
    client.post(f"/api/q/{token}")  # ESP32 JSON API

    sources = {item["source"] for item in client.get(f"/habits/{hid}/scan-logs").json()}
    assert sources == {"browser", "esp32"}


def test_scan_logs_require_auth_and_ownership(client, make_client):
    hid, token = _make_habit_with_token(client)
    client.post(f"/api/q/{token}")

    # Başka bir kullanıcı başkasının loglarını göremez (404 — sahiplik)
    other = make_client("baskasi@x.com")
    assert other.get(f"/habits/{hid}/scan-logs").status_code == 404

    # Oturumsuz erişim 401
    other.cookies.clear()
    assert other.get(f"/habits/{hid}/scan-logs").status_code == 401
