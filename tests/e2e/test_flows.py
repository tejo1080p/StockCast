"""Click-through tests in a real browser. Run against a running app:

    E2E_BASE_URL=http://localhost:8000 pytest tests/e2e -q

Skipped when E2E_BASE_URL is not set (CI has no database with the forecasts).
"""

import os

import pytest

BASE = os.environ.get("E2E_BASE_URL")
pytestmark = pytest.mark.skipif(not BASE, reason="set E2E_BASE_URL to run browser tests")


@pytest.fixture(scope="module")
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        b = p.chromium.launch()
        yield b
        b.close()


@pytest.fixture()
def page(browser):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    pg = ctx.new_page()
    pg.set_default_timeout(60_000)
    yield pg
    ctx.close()


def test_every_page_has_masthead_and_sections(page):
    for path in ["/", "/reorder", "/products", "/abc", "/model"]:
        page.goto(BASE + path, wait_until="networkidle")
        assert page.locator(".sections a").count() == 5, path
        assert page.get_by_text("Weekly briefing").first.is_visible(), path


def test_overview_has_lede_figures_and_annotated_chart(page):
    page.goto(BASE + "/", wait_until="networkidle")
    lede = page.locator(".lede").first
    lede.wait_for()
    assert "products need reordering this week" in lede.inner_text()
    assert page.locator(".figure").count() == 3
    page.wait_for_selector("canvas")
    page.locator(".ag-row").first.wait_for()


def test_reorder_tabs_and_export(page):
    page.goto(BASE + "/reorder", wait_until="networkidle")
    page.locator(".ag-row").first.wait_for()
    page.locator(".tabs button", has_text="All products").click()
    page.wait_for_timeout(1000)
    assert page.locator(".tabs button.on").inner_text() == "All products"
    with page.expect_download() as d:
        page.get_by_role("button", name="Export CSV").click()
    assert d.value.suggested_filename == "reorder_list.csv"


def test_open_a_product_from_the_reorder_table(page):
    page.goto(BASE + "/", wait_until="networkidle")
    page.locator(".ag-row").first.wait_for()
    page.locator(".ag-row").first.locator(".ag-cell").first.click()
    page.wait_for_url("**/products/*")
    page.wait_for_selector("canvas")
    assert page.locator(".figure").count() == 5


def test_theme_toggle_and_about(page):
    page.goto(BASE + "/", wait_until="networkidle")
    page.get_by_label("Switch between light and dark theme").click()
    page.wait_for_selector("body.body--dark", timeout=10_000)
    assert page.get_by_text("Day edition").is_visible()
    page.get_by_label("About this project").click()
    page.get_by_text("Tech stack").wait_for(state="visible")


def test_abc_and_model_pages_render_charts(page):
    page.goto(BASE + "/abc", wait_until="networkidle")
    page.wait_for_selector("canvas")
    assert page.locator("canvas").count() >= 2
    page.goto(BASE + "/model", wait_until="networkidle")
    page.wait_for_selector("canvas")
    assert page.locator(".figure").count() == 4
