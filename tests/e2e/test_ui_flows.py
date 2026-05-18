"""Playwright E2E senaryoları (yeni takvim UI'ı için).

Şartname: 3-5 senaryo. Burada 5 senaryo var.
"""

from datetime import date

import pytest
from playwright.sync_api import Page, expect

pytestmark = pytest.mark.e2e


def _today_key() -> str:
    return date.today().isoformat()


def test_homepage_loads_with_calendar(page: Page, base_url: str):
    page.goto(base_url)
    expect(page.locator("h1")).to_contain_text("Spor & Kreatin Takip")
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


def test_toggle_today_persists(page: Page, base_url: str):
    page.goto(base_url)
    today = _today_key()

    sport = page.locator(f"[data-test='mark-sport-{today}']")
    creatine = page.locator(f"[data-test='mark-creatine-{today}']")

    expect(sport).to_be_visible()
    sport.click()
    creatine.click()

    # CSS class 'active' eklenmiş olmalı
    expect(sport).to_have_class(__import__("re").compile(r"\bactive\b"))
    expect(creatine).to_have_class(__import__("re").compile(r"\bactive\b"))

    # Reload → state korunmuş olmalı
    page.reload()
    sport_after = page.locator(f"[data-test='mark-sport-{today}']")
    creatine_after = page.locator(f"[data-test='mark-creatine-{today}']")
    expect(sport_after).to_have_class(__import__("re").compile(r"\bactive\b"))
    expect(creatine_after).to_have_class(__import__("re").compile(r"\bactive\b"))

    # Temizle (sport+creatine kapat)
    sport_after.click()
    creatine_after.click()


def test_month_navigation(page: Page, base_url: str):
    page.goto(base_url)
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
    page.goto(base_url)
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
