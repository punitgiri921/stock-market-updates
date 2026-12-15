"""Stage 7 tests for Scenario C expected-price comparison and unmatched handling."""

from __future__ import annotations

import shutil
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from openpyxl import Workbook, load_workbook

from stock_market_automation.browser import BrowserSession
from stock_market_automation.config_loader import ScenarioCConfig, load_config
from stock_market_automation.excel_handler import (
    ExcelResultStore,
    create_expected_prices_template,
    read_expected_prices,
)
from stock_market_automation.scenario_c import evaluate_price_decision, run_scenario_c
from stock_market_automation.scraper import PriceRecord, StockMarketScraper


def _cfg(xlsx: Path, *, auto_register: bool = True) -> ScenarioCConfig:
    return ScenarioCConfig(
        enabled=True,
        expected_prices_file=xlsx,
        worksheet="ExpectedPrices",
        below_expected_decision="BUY",
        above_expected_decision="SELL",
        equal_decision="HOLD",
        evaluation_scope="latest_valid_per_company",
        auto_register_unmatched=auto_register,
    )


@pytest.mark.parametrize(
    ("actual", "expected", "want_decision", "want_diff"),
    [
        (Decimal("68.00"), Decimal("75.00"), "BUY", Decimal("-7.00")),
        (Decimal("80.00"), Decimal("75.00"), "SELL", Decimal("5.00")),
        (Decimal("75.00"), Decimal("75.00"), "HOLD", Decimal("0.00")),
    ],
)
def test_evaluate_price_decision_rules(
    tmp_path: Path,
    actual: Decimal,
    expected: Decimal,
    want_decision: str,
    want_diff: Decimal,
):
    decision, diff, _pct = evaluate_price_decision(actual, expected, _cfg(tmp_path / "x.xlsx"))
    assert decision == want_decision
    assert diff == want_diff


def _rec(company: str, price: str, currency: str = "USD") -> PriceRecord:
    return PriceRecord(
        company=company,
        displayed_company=company.replace("  ", " "),
        price=Decimal(price),
        raw_price=price,
        currency=currency,
        page_last_updated="Dec 16, 2026 3:50:00 AM EST",
        captured_at="2026-12-16T03:50:01+05:30",
        changed_from_previous=True,
        status="OK",
    )


def test_scenario_c_normalized_join_preserves_original_name_and_auto_registers(tmp_path: Path):
    exp_xlsx = tmp_path / "expected_prices.xlsx"
    create_expected_prices_template(exp_xlsx)
    out_xlsx = tmp_path / "results.xlsx"

    latest = {
        "exenon ui pharma": _rec("Exenon UI  Pharma.", "68.00"),       # < 75 -> BUY
        "wex academy inc": _rec("WEX Academy Inc.", "50.00"),         # == 50 -> HOLD
        "exxon rpa corp": _rec("Exxon RPA Corp.", "85.00"),           # > 80 -> SELL
        "new bio corp": _rec("New Bio Corp.", "42.00"),               # UNMATCHED -> auto-register
    }

    res = run_scenario_c(
        page=None,
        run_id="run-c-1",
        config=_cfg(exp_xlsx, auto_register=True),
        scraper=MagicMock(spec=StockMarketScraper),
        result_store=ExcelResultStore(out_xlsx),
        latest_records=latest,
    )

    assert res.matched_count == 3
    assert res.unmatched_count == 1
    assert res.auto_registered_count == 1
    assert res.error_count == 0

    by_company = {d.company: d for d in res.decisions}
    assert by_company["Exenon UI  Pharma."].decision == "BUY"
    assert by_company["WEX Academy Inc."].decision == "HOLD"
    assert by_company["Exxon RPA Corp."].decision == "SELL"
    assert by_company["New Bio Corp."].decision == "UNMATCHED"
    assert by_company["New Bio Corp."].status == "UNMATCHED"

    # Original scraped spelling preserved in Decisions sheet
    wb = load_workbook(out_xlsx)
    try:
        saved_names = [wb["Decisions"].cell(r, 2).value for r in range(2, 6)]
        assert "Exenon UI  Pharma." in saved_names
    finally:
        wb.close()

    # Auto-registered as Active=FALSE in ExpectedPrices
    reloaded = read_expected_prices(exp_xlsx)
    assert "new bio corp" in reloaded.all_keys
    assert "new bio corp" not in reloaded.active_by_key


def test_scenario_c_flags_currency_mismatch(tmp_path: Path):
    exp_xlsx = tmp_path / "eur.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "ExpectedPrices"
    ws.append(["Company", "ExpectedPrice", "Currency", "Active"])
    ws.append(["Exenon UI Pharma", 75.00, "EUR", True])
    wb.save(exp_xlsx)

    res = run_scenario_c(
        page=None,
        run_id="run-c-cur",
        config=_cfg(exp_xlsx, auto_register=False),
        scraper=MagicMock(spec=StockMarketScraper),
        result_store=ExcelResultStore(tmp_path / "res.xlsx"),
        latest_records={"exenon ui pharma": _rec("Exenon UI  Pharma.", "68.00", currency="USD")},
    )

    assert res.matched_count == 0
    assert res.error_count == 1
    assert "CURRENCY_MISMATCH" in res.decisions[0].status


@pytest.mark.integration
def test_live_scenario_c_standalone(tmp_path: Path):
    cfg = load_config("config/config.json")
    exp_copy = tmp_path / "expected_prices.xlsx"
    shutil.copyfile(cfg.scenario_c.expected_prices_file, exp_copy)
    c_cfg = _cfg(exp_copy, auto_register=True)

    out_xlsx = tmp_path / "live_c.xlsx"
    store = ExcelResultStore(out_xlsx)
    scraper = StockMarketScraper()

    with BrowserSession(
        headless=True,
        navigation_timeout_ms=cfg.application.navigation_timeout_ms,
        screenshots_dir=tmp_path,
    ) as session:
        page = session.new_page(cfg.application.base_url)
        res = run_scenario_c(
            page,
            run_id="live-c-test",
            config=c_cfg,
            scraper=scraper,
            result_store=store,
        )

    assert res.matched_count == 3
    assert res.unmatched_count == 0
    assert res.error_count == 0
    assert all(d.decision in {"BUY", "SELL", "HOLD"} for d in res.decisions)
