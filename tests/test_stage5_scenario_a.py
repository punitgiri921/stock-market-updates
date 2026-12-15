"""Stage 5 tests for Scenario A (multi-reading scraping & 30s stale detection)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from openpyxl import load_workbook

from stock_market_automation.browser import BrowserSession
from stock_market_automation.config_loader import ScenarioAConfig, load_config
from stock_market_automation.exceptions import StaleDataError
from stock_market_automation.excel_handler import ExcelResultStore
from stock_market_automation.scenario_a import run_scenario_a
from stock_market_automation.scraper import PriceRecord, StockMarketScraper


def _make_record(company: str, price: str, ts: str, status: str = "OK", err: str = "") -> PriceRecord:
    return PriceRecord(
        company=company,
        displayed_company=company.replace("  ", " "),
        price=Decimal(price) if status == "OK" else None,
        raw_price=price if status == "OK" else "NaN",
        currency="USD",
        page_last_updated=ts,
        captured_at="2026-12-16T03:35:00+05:30",
        changed_from_previous=True,
        status=status,
        error_message=err,
    )


def test_scenario_a_collects_three_readings_per_company(tmp_path: Path):
    companies = ["Exenon UI  Pharma.", "WEX Academy Inc.", "Exxon RPA Corp."]
    scraper = MagicMock(spec=StockMarketScraper)
    scraper.get_company_names.return_value = companies

    per_company_prices = {
        "Exenon UI  Pharma.": ["77.35", "76.9", "76.25"],
        "WEX Academy Inc.": ["46.35", "45.9", "45.25"],
        "Exxon RPA Corp.": ["80.35", "79.9", "79.25"],
    }
    counters = {c: 0 for c in companies}

    def fake_get_price_record(_page, company_name, **_kwargs):
        idx = counters[company_name]
        counters[company_name] += 1
        return _make_record(
            company_name,
            per_company_prices[company_name][idx],
            f"Dec 16, 2026 3:35:0{idx * 4} AM EST",
        )

    scraper.get_price_record.side_effect = fake_get_price_record
    scraper.wait_for_update.return_value = ("76.9", "Dec 16, 2026 3:35:04 AM EST")

    out_xlsx = tmp_path / "results.xlsx"
    store = ExcelResultStore(out_xlsx)
    sleeps: list[float] = []

    res = run_scenario_a(
        MagicMock(),
        run_id="run-a-1",
        config=ScenarioAConfig(
            enabled=True,
            readings_per_company=3,
            reading_interval_seconds=4,
            stale_watch_seconds=30,
        ),
        scraper=scraper,
        result_store=store,
        sleep_fn=sleeps.append,
    )

    assert res.companies_found == tuple(companies)
    assert res.readings_succeeded == 9
    assert res.readings_failed == 0
    assert len(res.readings) == 9
    assert sleeps == [4, 4, 4, 4, 4, 4]
    assert res.latest_valid_by_company["exenon ui pharma"].price == Decimal("76.25")
    assert res.latest_valid_by_company["wex academy inc"].price == Decimal("45.25")
    assert res.latest_valid_by_company["exxon rpa corp"].price == Decimal("79.25")

    wb = load_workbook(out_xlsx)
    try:
        assert wb["PriceReadings"].max_row == 10  # 1 header + 9 rows
    finally:
        wb.close()


def test_scenario_a_flags_stale_data_and_continues(tmp_path: Path):
    scraper = MagicMock(spec=StockMarketScraper)
    scraper.get_company_names.return_value = ["Exenon UI  Pharma.", "WEX Academy Inc."]

    def fake_get_price_record(_page, company_name, **_kwargs):
        if "Exenon" in company_name:
            return _make_record(company_name, "77.35", "Dec 16, 2026 3:35:00 AM EST")
        return _make_record(company_name, "46.35", "Dec 16, 2026 3:35:40 AM EST")

    def fake_wait(_page, *, previous_price, **_kwargs):
        if previous_price == "77.35":
            raise StaleDataError("Price and timestamp did not change within 30s")
        return ("45.9", "Dec 16, 2026 3:35:44 AM EST")

    scraper.get_price_record.side_effect = fake_get_price_record
    scraper.wait_for_update.side_effect = fake_wait

    out_xlsx = tmp_path / "stale.xlsx"
    res = run_scenario_a(
        MagicMock(),
        run_id="run-stale",
        config=ScenarioAConfig(
            enabled=True,
            readings_per_company=2,
            reading_interval_seconds=4,
            stale_watch_seconds=30,
        ),
        scraper=scraper,
        result_store=ExcelResultStore(out_xlsx),
        sleep_fn=lambda _s: None,
    )

    assert res.readings_succeeded == 3
    assert res.readings_failed == 1
    stale_rows = [r for r in res.readings if r.status == "STALE_DATA"]
    assert len(stale_rows) == 1
    assert "Price is not changing" in stale_rows[0].error_message


def test_scenario_a_records_price_error_without_dropping_next_reading(tmp_path: Path):
    scraper = MagicMock(spec=StockMarketScraper)
    scraper.get_company_names.return_value = ["Exenon UI  Pharma."]
    seq = iter(
        [
            _make_record("Exenon UI  Pharma.", "77.35", "Dec 16, 2026 3:35:00 AM EST"),
            _make_record(
                "Exenon UI  Pharma.",
                "NaN",
                "Dec 16, 2026 3:35:04 AM EST",
                status="PRICE_ERROR",
                err="Invalid displayed price 'NaN'",
            ),
            _make_record("Exenon UI  Pharma.", "76.25", "Dec 16, 2026 3:35:08 AM EST"),
        ]
    )
    scraper.get_price_record.side_effect = lambda *_a, **_kw: next(seq)
    scraper.wait_for_update.return_value = ("76.25", "Dec 16, 2026 3:35:08 AM EST")

    res = run_scenario_a(
        MagicMock(),
        run_id="run-err",
        config=ScenarioAConfig(
            enabled=True,
            readings_per_company=3,
            reading_interval_seconds=4,
            stale_watch_seconds=30,
        ),
        scraper=scraper,
        result_store=ExcelResultStore(tmp_path / "err.xlsx"),
        sleep_fn=lambda _s: None,
    )

    assert [r.status for r in res.readings] == ["OK", "PRICE_ERROR", "OK"]
    assert res.readings_succeeded == 2
    assert res.readings_failed == 1


@pytest.mark.integration
def test_live_scenario_a_end_to_end(tmp_path: Path):
    cfg = load_config("config/config.json")
    out_xlsx = tmp_path / "live_scenario_a.xlsx"
    store = ExcelResultStore(out_xlsx)
    scraper = StockMarketScraper()

    with BrowserSession(
        headless=True,
        navigation_timeout_ms=cfg.application.navigation_timeout_ms,
        screenshots_dir=tmp_path,
    ) as session:
        page = session.new_page(cfg.application.base_url)
        res = run_scenario_a(
            page,
            run_id="live-a-test",
            config=cfg.scenario_a,
            scraper=scraper,
            result_store=store,
        )

    assert len(res.companies_found) == 3
    assert res.readings_succeeded == 9
    assert res.readings_failed == 0
    assert len(res.latest_valid_by_company) == 3
    for comp in res.companies_found:
        comp_prices = [r.price for r in res.readings if r.company == comp]
        assert len(comp_prices) == 3
        assert len(set(comp_prices)) >= 2  # genuine refreshed readings, not static duplicates
