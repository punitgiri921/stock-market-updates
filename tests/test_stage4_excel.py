"""Stage 4 tests for Excel input validation, auto-registration, and incremental output."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook

from stock_market_automation.exceptions import ExcelIOError
from stock_market_automation.excel_handler import (
    OUTPUT_SHEETS,
    AlertEventRow,
    DecisionRow,
    ExcelResultStore,
    PriceReadingRow,
    RunSummaryRow,
    create_expected_prices_template,
    read_expected_prices,
    register_unmatched_company,
)


def test_create_and_read_expected_prices_template(tmp_path: Path):
    xlsx = tmp_path / "expected_prices.xlsx"
    created = create_expected_prices_template(xlsx)
    assert created.is_file()

    loaded = read_expected_prices(xlsx)
    assert "exenon ui pharma" in loaded.active_by_key
    assert loaded.active_by_key["exenon ui pharma"].expected_price == Decimal("75.00")
    assert loaded.active_by_key["wex academy inc"].expected_price == Decimal("50.00")
    assert loaded.active_by_key["exxon rpa corp"].expected_price == Decimal("80.00")


def test_read_expected_prices_rejects_duplicates(tmp_path: Path):
    xlsx = tmp_path / "dup.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "ExpectedPrices"
    ws.append(["Company", "ExpectedPrice", "Currency", "Active"])
    ws.append(["Exenon UI Pharma", 75.00, "USD", True])
    ws.append(["Exenon UI  Pharma.", 76.00, "USD", True])
    wb.save(xlsx)

    with pytest.raises(ExcelIOError, match="Duplicate company"):
        read_expected_prices(xlsx)


def test_read_expected_prices_rejects_invalid_active_price(tmp_path: Path):
    xlsx = tmp_path / "bad_price.xlsx"
    wb = Workbook()
    ws = wb.active
    ws.title = "ExpectedPrices"
    ws.append(["Company", "ExpectedPrice", "Currency", "Active"])
    ws.append(["Exenon UI Pharma", "not-a-number", "USD", True])
    wb.save(xlsx)

    with pytest.raises(ExcelIOError, match="Invalid ExpectedPrice"):
        read_expected_prices(xlsx)


def test_register_unmatched_company_appends_once(tmp_path: Path):
    xlsx = tmp_path / "expected_prices.xlsx"
    create_expected_prices_template(xlsx)

    added_first = register_unmatched_company(xlsx, company_name="New BioTech Ltd.")
    added_second = register_unmatched_company(xlsx, company_name="New BioTech  Ltd")
    assert added_first is True
    assert added_second is False

    loaded = read_expected_prices(xlsx)
    assert "new biotech ltd" in loaded.all_keys
    assert "new biotech ltd" not in loaded.active_by_key


def test_excel_result_store_creates_sheets_and_preserves_history(tmp_path: Path):
    out = tmp_path / "results.xlsx"
    store = ExcelResultStore(out)

    store.append_price_reading(
        PriceReadingRow(
            run_id="run-1",
            scenario="A",
            company="Exenon UI  Pharma.",
            reading_no=1,
            price=Decimal("77.35"),
            currency="USD",
            page_last_updated="Dec 16, 2026 3:30:00 AM EST",
            captured_at="2026-12-16T03:30:01+05:30",
            status="OK",
        )
    )
    store.append_alert_event(
        AlertEventRow(
            run_id="run-1",
            company="Exenon UI  Pharma.",
            price=Decimal("69.65"),
            threshold=Decimal("70.00"),
            alert_type="CROSSING_BELOW",
            page_last_updated="Dec 16, 2026 3:30:45 AM EST",
            captured_at="2026-12-16T03:30:45+05:30",
            delivery_status="LOCAL_LOGGED",
            message="Price dropped below $70.00",
        )
    )
    store.append_decision(
        DecisionRow(
            run_id="run-1",
            company="Exenon UI  Pharma.",
            actual_price=Decimal("72.50"),
            expected_price=Decimal("75.00"),
            difference=Decimal("-2.50"),
            difference_pct=Decimal("-3.33"),
            decision="BUY",
            page_last_updated="Dec 16, 2026 3:30:20 AM EST",
            captured_at="2026-12-16T03:30:20+05:30",
            status="OK",
        )
    )
    store.append_run_summary(
        RunSummaryRow(
            run_id="run-1",
            started_at="2026-12-16T03:30:00+05:30",
            ended_at="2026-12-16T03:31:00+05:30",
            scenario="all",
            companies_found=3,
            readings_succeeded=9,
            readings_failed=0,
            alerts_triggered=1,
            decisions_created=3,
            overall_status="SUCCESS",
        )
    )

    # Second run appends without overwriting Run 1
    store.append_price_reading(
        PriceReadingRow(
            run_id="run-2",
            scenario="A",
            company="WEX Academy Inc.",
            reading_no=1,
            price=Decimal("46.35"),
            currency="USD",
            page_last_updated="Dec 16, 2026 3:35:00 AM EST",
            captured_at="2026-12-16T03:35:01+05:30",
            status="OK",
        )
    )

    wb = load_workbook(out)
    try:
        assert set(wb.sheetnames) == set(OUTPUT_SHEETS)
        assert wb["PriceReadings"].max_row == 3
        assert wb["Alerts"].max_row == 2
        assert wb["Decisions"].max_row == 2
        assert wb["RunSummary"].max_row == 2
        assert wb["PriceReadings"].cell(2, 1).value == "run-1"
        assert wb["PriceReadings"].cell(3, 1).value == "run-2"
    finally:
        wb.close()


def test_excel_result_store_raises_excel_io_error_when_locked(tmp_path: Path, monkeypatch):
    out = tmp_path / "locked.xlsx"
    store = ExcelResultStore(out)

    def raise_perm(_self, _path):
        raise PermissionError("file open in Excel")

    monkeypatch.setattr(Workbook, "save", raise_perm)

    with pytest.raises(ExcelIOError, match="locked or open in Excel"):
        store.ensure_workbook()
