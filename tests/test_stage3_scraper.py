"""Stage 3 unit and live integration tests for price_parser and StockMarketScraper."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from stock_market_automation.browser import BrowserSession
from stock_market_automation.config_loader import load_config
from stock_market_automation.exceptions import PriceParseError, SelectorError, StaleDataError
from stock_market_automation.price_parser import parse_page_timestamp, parse_price
from stock_market_automation.scraper import StockMarketScraper


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("70.65", Decimal("70.65")),
        ("75.8", Decimal("75.8")),
        ("78", Decimal("78")),
        ("$ 69.99", Decimal("69.99")),
        ("$1,234.50", Decimal("1234.50")),
        ("USD 70.00", Decimal("70.00")),
    ],
)
def test_parse_price_valid(raw: str, expected: Decimal):
    parsed = parse_price(raw)
    assert parsed.amount == expected
    assert parsed.currency == "USD"


@pytest.mark.parametrize(
    "bad_raw",
    ["", "   ", "NaN", "Infinity", "-5.00", "--", "N/A", "0.28 0.41%", "abc"],
)
def test_parse_price_rejects_invalid(bad_raw: str):
    with pytest.raises(PriceParseError):
        parse_price(bad_raw)


def test_parse_page_timestamp_valid_and_unknown():
    dt = parse_page_timestamp("Dec 16, 2026 3:17:31 AM EST")
    assert dt is not None
    assert dt.year == 2026 and dt.month == 12 and dt.day == 16
    assert parse_page_timestamp("unrecognized format") is None


def _make_mock_page(
    *,
    options=None,
    result_seq=None,
    price_seq=None,
    ts_seq=None,
):
    page = MagicMock()
    page.evaluate.return_value = options or [
        {"text": "----- Select -----", "value": "None"},
        {"text": "Exenon UI  Pharma.", "value": "Exenon UI  Pharma."},
        {"text": "WEX Academy Inc.", "value": "WEX Academy Inc."},
        {"text": "Exxon RPA Corp.", "value": "Exxon RPA Corp."},
    ]

    seqs = {
        "#result": iter(result_seq or ["Exenon UI Pharma."] * 10),
        "#cnt": iter(price_seq or ["78"] * 10),
        "#CurDate": iter(ts_seq or ["Dec 16, 2026 3:25:00 AM EST"] * 10),
    }
    last_vals = {
        "#result": "Exenon UI Pharma.",
        "#cnt": "78",
        "#CurDate": "Dec 16, 2026 3:25:00 AM EST",
    }

    def locator_side_effect(selector: str):
        loc = MagicMock()
        first = MagicMock()
        first.count.return_value = 1

        def next_text():
            if selector in seqs:
                try:
                    last_vals[selector] = next(seqs[selector])
                except StopIteration:
                    pass
                return last_vals[selector]
            return ""

        first.inner_text.side_effect = next_text
        loc.first = first
        return loc

    page.locator.side_effect = locator_side_effect
    return page


def test_scraper_get_company_names_skips_placeholder():
    page = _make_mock_page()
    scraper = StockMarketScraper()
    assert scraper.get_company_names(page) == [
        "Exenon UI  Pharma.",
        "WEX Academy Inc.",
        "Exxon RPA Corp.",
    ]


def test_scraper_select_company_normalizes_and_clicks_search():
    page = _make_mock_page(
        result_seq=["Exenon UI Pharma.", "Exenon UI Pharma."],
        price_seq=["78", "77.35", "77.35"],
        ts_seq=[
            "Oct 29, 2021 4:52:44 PM EST",
            "Oct 29, 2021 4:52:44 PM EST",
            "Dec 16, 2026 3:25:03 AM EST",
        ],
    )
    scraper = StockMarketScraper()
    selected = scraper.select_company(page, "Exenon UI Pharma", wait_for_fresh_tick=True)

    assert selected == "Exenon UI  Pharma."
    page.select_option.assert_called_once_with("select#country", value="Exenon UI  Pharma.")


def test_scraper_unknown_company_raises_selector_error():
    page = _make_mock_page()
    scraper = StockMarketScraper()
    with pytest.raises(SelectorError, match="not found"):
        scraper.select_company(page, "Nonexistent Corp")


def test_scraper_wait_for_update_raises_stale_data_when_frozen():
    page = _make_mock_page(
        price_seq=["75.00"] * 10,
        ts_seq=["Dec 16, 2026 3:25:00 AM EST"] * 10,
    )
    scraper = StockMarketScraper()
    with pytest.raises(StaleDataError, match="did not change"):
        scraper.wait_for_update(
            page,
            previous_price="75.00",
            previous_timestamp="Dec 16, 2026 3:25:00 AM EST",
            timeout_seconds=0.3,
            poll_ms=50,
        )


def test_scraper_get_price_record_handles_nan_without_crashing():
    page = _make_mock_page(
        result_seq=["Exenon UI Pharma."],
        price_seq=["NaN"],
        ts_seq=["Dec 16, 2026 3:25:00 AM EST"],
    )
    scraper = StockMarketScraper()
    record = scraper.get_price_record(
        page,
        "Exenon UI  Pharma.",
        select=False,
        raise_on_parse_error=False,
    )
    assert record.status == "PRICE_ERROR"
    assert record.price is None
    assert "NaN" in record.raw_price


@pytest.mark.integration
def test_live_scraper_reads_all_companies(tmp_path: Path):
    cfg = load_config("config/config.json")
    scraper = StockMarketScraper()

    with BrowserSession(
        headless=True,
        navigation_timeout_ms=cfg.application.navigation_timeout_ms,
        screenshots_dir=tmp_path,
    ) as session:
        page = session.new_page(cfg.application.base_url)
        companies = scraper.get_company_names(page)
        assert companies == [
            "Exenon UI  Pharma.",
            "WEX Academy Inc.",
            "Exxon RPA Corp.",
        ]

        records = []
        for comp in companies:
            rec = scraper.get_price_record(page, comp, select=True, wait_for_fresh_tick=True)
            records.append(rec)

    assert len(records) == 3
    for rec in records:
        assert rec.status == "OK"
        assert rec.price is not None and rec.price > Decimal("0")
        assert rec.currency == "USD"
        assert "2021" not in rec.page_last_updated
