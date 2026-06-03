"""Playwright E2E senaryoları (yeni takvim UI'ı için).

Şartname: 3-5 senaryo. Burada 5 senaryo var.
"""

import itertools
from datetime import date

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e

_email_counter = itertools.count(1)


def _today_key() -> str:
    return date.today().isoformat()


def login(page: Page, base_url: str) -> None:
    """Yeni bir kullanıcı kaydedip uygulamaya girer (takvim görünür hale gelir)."""
    page.goto(base_url)
    email = f"e2e{next(_email_counter)}@test.com"
    page.locator("[data-test='tab-register']").click()
    page.locator("[data-test='auth-email']").fill(email)
    page.locator("[data-test='auth-password']").fill("password123")
    page.locator("[data-test='auth-submit']").click()
    # Kayıt sonrası takvim görünür olmalı
    expect(page.locator("[data-test='days-grid']")).to_be_visible()


def test_homepage_loads_with_calendar(page: Page, base_url: str):
    login(page, base_url)
    # Auth ekranında da bir <h1> var; uygulama görünümündekini hedefle.
    expect(page.locator("#appView h1")).to_contain_text("Spor & Kreatin Takip")
    expect(page.locator("[data-test='days-grid']")).to_be_visible()
    expect(page.locator("[data-test='cal-title']")).not_to_be_empty()
    # 5 stat kartı görünmeli
    for stat in [
        "stat-week-goal",
        "stat-sport-streak",
        "stat-creatine-streak",
        "stat-month-totals",
        "stat-best-streak",
    ]:
        expect(page.locator(f"[data-test='{stat}']")).to_be_visible()


def test_toggle_today_via_drawer_persists(page: Page, base_url: str):
    """Güne tıkla → sağ panel açılır → spor & kreatin işaretle → kalıcı mı?"""
    import re

    login(page, base_url)
    today = _today_key()

    # Bugünün hücresine tıkla → sağ panel açılır
    page.locator(f"[data-date='{today}']").click()
    drawer = page.locator("[data-test='day-drawer']")
    expect(drawer).to_be_visible()

    sport_row = page.locator("[data-test='drawer-item-sport']")
    creatine_row = page.locator("[data-test='drawer-item-creatine']")
    sport_row.click()
    creatine_row.click()

    # İşaretli (done) class'ı eklenmiş olmalı
    expect(sport_row).to_have_class(re.compile(r"\bdone\b"))
    expect(creatine_row).to_have_class(re.compile(r"\bdone\b"))

    # Reload → state korunmuş olmalı (takvim hücresinde rozetler)
    page.reload()
    expect(page.locator("[data-test='days-grid']")).to_be_visible()
    cell = page.locator(f"[data-date='{today}'] .day-badges")
    expect(cell).to_contain_text("💪")
    expect(cell).to_contain_text("💊")


def test_palette_paint_marks_day(page: Page, base_url: str):
    """Paletten kreatin seç (boyama) → bir güne tıkla → o gün işaretlenir."""
    login(page, base_url)
    today = _today_key()

    # Palette kreatin chip'ine tıkla → boyama modu
    page.locator("[data-test='pal-creatine']").click()
    # Bugüne tıkla → boyanmalı (drawer açılmaz)
    page.locator(f"[data-date='{today}']").click()

    cell = page.locator(f"[data-date='{today}'] .day-badges")
    expect(cell).to_contain_text("💊")
    # Boyama modunda drawer açılmamalı. Drawer hep DOM'da durur ve transform ile
    # ekran dışına itilir (display:none değil), o yüzden "görünürlük" yerine
    # açık-durum göstergesi olan `.show` class'ının eklenmediğini doğrularız.
    import re

    expect(page.locator("[data-test='day-drawer']")).not_to_have_class(
        re.compile(r"\bshow\b")
    )


def test_month_navigation(page: Page, base_url: str):
    login(page, base_url)
    initial_title = page.locator("[data-test='cal-title']").inner_text()

    page.locator("[data-test='month-nav-prev']").click()
    prev_title = page.locator("[data-test='cal-title']").inner_text()
    assert prev_title != initial_title

    page.locator("[data-test='month-nav-today']").click()
    back_title = page.locator("[data-test='cal-title']").inner_text()
    assert back_title == initial_title

    page.locator("[data-test='month-nav-next']").click()
    next_title = page.locator("[data-test='cal-title']").inner_text()
    assert next_title != initial_title


def test_theme_toggle_persists(page: Page, base_url: str):
    login(page, base_url)
    body = page.locator("body")
    initial = body.get_attribute("data-theme")
    page.locator("[data-test='theme-toggle']").click()
    after = body.get_attribute("data-theme")
    assert initial != after

    # localStorage'a yazıldı mı, reload sonrası kalıcı mı?
    page.reload()
    persisted = page.locator("body").get_attribute("data-theme")
    assert persisted == after


def test_metrics_endpoint_exposed(page: Page, base_url: str):
    res = page.request.get(f"{base_url}/metrics")
    assert res.status == 200
    body = res.text()
    assert "python_info" in body or "process_cpu_seconds_total" in body
