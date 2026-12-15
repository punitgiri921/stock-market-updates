"""Stage 2 tests for BrowserSession, page_inspector, and --inspect CLI."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest
from playwright.sync_api import Error as PlaywrightError

from stock_market_automation.browser import BrowserSession
from stock_market_automation.config_loader import load_config
from stock_market_automation.exceptions import NavigationError, SelectorError
from stock_market_automation.main import main
from stock_market_automation.page_inspector import (
    PageInspectionResult,
    format_inspection_report,
    inspect_page,
)


def _build_mock_playwright():
    page = MagicMock()
    page.url = "https://rpachallenge.com/assets/rpaStockMarket/index.html"
    page.title.return_value = "RPA Stock Market"

    context = MagicMock()
    context.new_page.return_value = page

    browser = MagicMock()
    browser.new_context.return_value = context

    pw = MagicMock()
    pw.chromium.launch.return_value = browser

    factory = MagicMock()
    factory.return_value.start.return_value = pw
    return factory, pw, browser, context, page


def test_browser_session_cleans_up_on_exception(tmp_path: Path):
    factory, pw, browser, context, page = _build_mock_playwright()

    with pytest.raises(RuntimeError, match="boom"):
        with BrowserSession(headless=True, screenshots_dir=tmp_path, playwright_factory=factory) as session:
            session.new_page("https://example.com")
            raise RuntimeError("boom")

    page.close.assert_called_once()
    context.close.assert_called_once()
    browser.close.assert_called_once()
    pw.stop.assert_called_once()


def test_browser_session_navigation_error_wrapped(tmp_path: Path):
    factory, _, _, _, page = _build_mock_playwright()
    page.goto.side_effect = PlaywrightError("net::ERR_NAME_NOT_RESOLVED")

    with BrowserSession(headless=True, screenshots_dir=tmp_path, playwright_factory=factory) as session:
        with pytest.raises(NavigationError, match="Failed to load URL"):
            session.new_page("https://bad.invalid")


def test_inspect_page_extracts_controls_and_screenshot(tmp_path: Path):
    page = MagicMock()
    page.url = "https://rpachallenge.com/assets/rpaStockMarket/index.html"
    page.title.return_value = "RPA Stock Market"

    def locator_side_effect(selector: str):
        loc = MagicMock()
        first = MagicMock()
        first.count.return_value = 1
        first.is_visible.return_value = True
        texts = {
            "#result": "Exenon UI Pharma",
            "#cnt": "70.65",
            "#CurDate": "Dec 16, 2026 3:17:31 AM EST",
        }
        first.inner_text.return_value = texts.get(selector, "")
        loc.first = first
        return loc

    page.locator.side_effect = locator_side_effect
    page.evaluate.return_value = [
        {"index": 0, "text": "----- Select -----", "value": "None"},
        {"index": 1, "text": "Exenon UI  Pharma.", "value": "Exenon UI  Pharma."},
        {"index": 2, "text": "WEX Academy Inc.", "value": "WEX Academy Inc."},
        {"index": 3, "text": "Exxon RPA Corp.", "value": "Exxon RPA Corp."},
    ]

    result = inspect_page(page, screenshots_dir=tmp_path)
    assert result.title == "RPA Stock Market"
    assert len(result.options) == 4
    assert len(result.companies) == 3
    assert [c.text for c in result.companies] == [
        "Exenon UI  Pharma.",
        "WEX Academy Inc.",
        "Exxon RPA Corp.",
    ]
    assert result.displayed_price == "70.65"
    assert result.screenshot_path is not None
    assert result.screenshot_path.parent == tmp_path
    page.screenshot.assert_called_once()

    report = format_inspection_report(result)
    assert "Companies Found (3):" in report
    assert "Exenon UI  Pharma." in report


def test_inspect_page_missing_control_raises_selector_error(tmp_path: Path):
    page = MagicMock()
    missing = MagicMock()
    missing.first.count.return_value = 0
    missing.first.is_visible.return_value = False
    page.locator.return_value = missing

    with pytest.raises(SelectorError, match="company dropdown"):
        inspect_page(page, screenshots_dir=tmp_path)


def test_cli_conflicting_headed_and_headless_fails():
    exit_code = main(["--check-config", "--headed", "--headless"])
    assert exit_code == 2


def test_cli_inspect_uses_run_inspect(monkeypatch, capsys):
    fake_result = PageInspectionResult(
        url="https://example.com",
        title="Mock Page",
        inspected_at="2026-12-16T00:00:00+00:00",
        dropdown_selector="select#country",
        search_button_selector=".navbar2 input[type='image']",
        search_button_visible=True,
        company_heading_selector="#result",
        price_selector="#cnt",
        last_updated_selector="#CurDate",
        displayed_company="Exenon UI Pharma",
        displayed_price="78",
        displayed_last_updated="Dec 16, 2026 3:17:31 AM EST",
        options=(),
    )

    class DummySession:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def new_page(self, url):
            return MagicMock(url=url)

    monkeypatch.setattr("stock_market_automation.main.BrowserSession", DummySession)
    monkeypatch.setattr("stock_market_automation.main.inspect_page", lambda page, screenshots_dir: fake_result)

    exit_code = main(["--inspect", "--headless"])
    out = capsys.readouterr().out
    assert exit_code == 0
    assert "Mock Page" in out


@pytest.mark.integration
def test_live_page_browser_launch_and_inspection(tmp_path: Path):
    cfg = load_config("config/config.json")
    with BrowserSession(
        headless=True,
        navigation_timeout_ms=cfg.application.navigation_timeout_ms,
        screenshots_dir=tmp_path,
    ) as session:
        page = session.new_page(cfg.application.base_url)
        result = inspect_page(page, screenshots_dir=tmp_path, screenshot_label="stage2_live")

    assert result.title == "RPA Stock Market"
    assert result.search_button_visible is True
    assert [opt.text for opt in result.companies] == [
        "Exenon UI  Pharma.",
        "WEX Academy Inc.",
        "Exxon RPA Corp.",
    ]
    assert result.displayed_price != ""
    assert result.displayed_last_updated != ""
    assert result.screenshot_path is not None and result.screenshot_path.is_file()
