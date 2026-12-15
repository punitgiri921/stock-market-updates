"""Stage 6 tests for Scenario B threshold monitoring, multi-tab isolation, and alerts."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from openpyxl import load_workbook

from stock_market_automation.browser import BrowserSession
from stock_market_automation.config_loader import NotificationConfig, ScenarioBConfig, load_config
from stock_market_automation.exceptions import NotificationError
from stock_market_automation.excel_handler import ExcelResultStore
from stock_market_automation.notification import LocalNotifier
from stock_market_automation.scenario_b import evaluate_alert_transition, run_scenario_b
from stock_market_automation.scraper import PriceRecord, StockMarketScraper


@pytest.mark.parametrize(
    ("price", "prev_state", "expected_state", "expected_alert"),
    [
        (Decimal("69.99"), "UNKNOWN", "BELOW", "CROSSING_BELOW"),
        (Decimal("70.00"), "UNKNOWN", "AT_OR_ABOVE", None),
        (Decimal("70.01"), "UNKNOWN", "AT_OR_ABOVE", None),
        (Decimal("68.50"), "BELOW", "BELOW", None),
        (Decimal("70.00"), "BELOW", "AT_OR_ABOVE", "RECOVERY"),
    ],
)
def test_evaluate_alert_transition_boundaries_and_crossing(
    price: Decimal,
    prev_state: str,
    expected_state: str,
    expected_alert: str | None,
):
    next_state, alert_type = evaluate_alert_transition(
        price=price,
        threshold=Decimal("70.00"),
        previous_state=prev_state,
        alert_mode="crossing_with_recovery",
    )
    assert next_state == expected_state
    assert alert_type == expected_alert


def _make_rec(company: str, price: str | None, ts: str, status: str = "OK") -> PriceRecord:
    return PriceRecord(
        company=company,
        displayed_company=company.replace("  ", " "),
        price=Decimal(price) if price is not None else None,
        raw_price=price if price is not None else "NaN",
        currency="USD",
        page_last_updated=ts,
        captured_at="2026-12-16T03:42:00+05:30",
        changed_from_previous=True,
        status=status,
        error_message="" if status == "OK" else "Invalid price",
    )


def test_scenario_b_crossing_suppresses_repeats_and_fires_recovery(tmp_path: Path):
    scraper = MagicMock(spec=StockMarketScraper)
    scraper.get_company_names.return_value = ["Exenon UI  Pharma.", "WEX Academy Inc."]

    prices = iter(
        [
            _make_rec("Exenon UI  Pharma.", "78.00", "t1"),
            _make_rec("Exenon UI  Pharma.", "69.99", "t2"),
            _make_rec("Exenon UI  Pharma.", "67.50", "t3"),
            _make_rec("Exenon UI  Pharma.", "70.00", "t4"),
        ]
    )
    scraper.get_price_record.side_effect = lambda *_a, **_kw: next(prices)

    cfg = ScenarioBConfig(
        enabled=True,
        company_scope="configured_list",
        companies=("Exenon UI Pharma",),
        default_threshold=Decimal("70.00"),
        company_thresholds={"Exenon UI Pharma": Decimal("70.00")},
        poll_interval_seconds=30,
        max_cycles=4,
        duration_seconds=None,
        alert_mode="crossing_with_recovery",
    )
    notifier = LocalNotifier(
        NotificationConfig(channel="local", smtp_enabled=False, sns_enabled=False),
        emit_stdout=False,
    )
    out_xlsx = tmp_path / "b_results.xlsx"

    res = run_scenario_b(
        session=MagicMock(),
        initial_page=MagicMock(),
        base_url="https://example.com",
        run_id="run-b-1",
        config=cfg,
        scraper=scraper,
        result_store=ExcelResultStore(out_xlsx),
        notifier=notifier,
        sleep_fn=lambda _s: None,
    )

    assert res.cycles_completed == 4
    assert res.readings_succeeded == 4
    assert [a.alert_type for a in res.alerts] == ["CROSSING_BELOW", "RECOVERY"]
    assert res.alerts[0].price == Decimal("69.99")
    assert res.alerts[1].price == Decimal("70.00")
    # Search clicked ONCE during setup; polling never re-clicks Search (select=False)
    scraper.select_company.assert_called_once()
    assert all(call.kwargs["select"] is False for call in scraper.get_price_record.call_args_list)


def test_scenario_b_multi_tab_all_discovered_and_nan_safe(tmp_path: Path):
    companies = ["Exenon UI  Pharma.", "WEX Academy Inc.", "Exxon RPA Corp."]
    scraper = MagicMock(spec=StockMarketScraper)
    scraper.get_company_names.return_value = companies

    initial_page = MagicMock(name="tab_0")
    extra_tab_1 = MagicMock(name="tab_1")
    extra_tab_2 = MagicMock(name="tab_2")
    session = MagicMock()
    session.new_page.side_effect = [extra_tab_1, extra_tab_2]

    tab_prices = {
        id(initial_page): iter(
            [
                _make_rec("Exenon UI  Pharma.", "78.00", "t1"),
                _make_rec("Exenon UI  Pharma.", None, "t2", status="PRICE_ERROR"),
            ]
        ),
        id(extra_tab_1): iter(
            [
                _make_rec("WEX Academy Inc.", "47.00", "t1"),
                _make_rec("WEX Academy Inc.", "46.35", "t2"),
            ]
        ),
        id(extra_tab_2): iter(
            [
                _make_rec("Exxon RPA Corp.", "81.00", "t1"),
                _make_rec("Exxon RPA Corp.", "79.50", "t2"),
            ]
        ),
    }
    scraper.get_price_record.side_effect = lambda tab, *_a, **_kw: next(tab_prices[id(tab)])

    cfg = ScenarioBConfig(
        enabled=True,
        company_scope="all_discovered",
        companies=("Exenon UI Pharma",),
        default_threshold=Decimal("70.00"),
        company_thresholds={"Exenon UI Pharma": Decimal("70.00")},
        poll_interval_seconds=30,
        max_cycles=2,
        duration_seconds=None,
        alert_mode="crossing_with_recovery",
    )
    out_xlsx = tmp_path / "b_multi.xlsx"
    res = run_scenario_b(
        session=session,
        initial_page=initial_page,
        base_url="https://example.com",
        run_id="run-b-multi",
        config=cfg,
        scraper=scraper,
        result_store=ExcelResultStore(out_xlsx),
        notifier=LocalNotifier(
            NotificationConfig(channel="local", smtp_enabled=False, sns_enabled=False),
            emit_stdout=False,
        ),
        sleep_fn=lambda _s: None,
    )

    assert res.monitored_companies == tuple(companies)
    assert session.new_page.call_count == 2
    assert scraper.select_company.call_count == 3
    # WEX Academy starts at $47 (< $70) -> 1 crossing alert; NaN on Exenon causes NO false alert!
    assert len(res.alerts) == 1
    assert res.alerts[0].company == "WEX Academy Inc."
    assert res.readings_succeeded == 5
    assert res.readings_failed == 1
    extra_tab_1.close.assert_called_once()
    extra_tab_2.close.assert_called_once()

    wb = load_workbook(out_xlsx)
    try:
        assert wb["Alerts"].max_row == 2
        assert wb["PriceReadings"].max_row == 7
    finally:
        wb.close()


def test_notifier_blocks_unapproved_external_channels():
    notifier = LocalNotifier(
        NotificationConfig(channel="smtp", smtp_enabled=True, sns_enabled=False),
        emit_stdout=False,
    )
    with pytest.raises(NotificationError, match="explicit Stage 10"):
        notifier.send_alert(alert_type="CROSSING_BELOW", company="Exenon UI Pharma", message="test")


@pytest.mark.integration
def test_live_scenario_b_exenon_crosses_below_70(tmp_path: Path):
    cfg = load_config("config/config.json")
    # Run Exenon UI Pharma with the confirmed 30s poll interval & 3 cycles (~60s total):
    # Cycle 1 (~0s): ~$77.35 | Cycle 2 (~30s): ~$71.85 | Cycle 3 (~60s): ~$66.35 (< $70 -> ALERT!)
    exenon_cfg = ScenarioBConfig(
        enabled=True,
        company_scope="configured_list",
        companies=("Exenon UI Pharma",),
        default_threshold=cfg.scenario_b.default_threshold,
        company_thresholds=cfg.scenario_b.company_thresholds,
        poll_interval_seconds=cfg.scenario_b.poll_interval_seconds,
        max_cycles=3,
        duration_seconds=None,
        alert_mode=cfg.scenario_b.alert_mode,
    )
    scraper = StockMarketScraper()
    store = ExcelResultStore(tmp_path / "live_b.xlsx")

    with BrowserSession(
        headless=True,
        navigation_timeout_ms=cfg.application.navigation_timeout_ms,
        screenshots_dir=tmp_path,
    ) as session:
        page = session.new_page(cfg.application.base_url)
        res = run_scenario_b(
            session=session,
            initial_page=page,
            base_url=cfg.application.base_url,
            run_id="live-b-test",
            config=exenon_cfg,
            scraper=scraper,
            result_store=store,
        )

    assert res.cycles_completed == 3
    assert res.readings_succeeded == 3
    assert len(res.alerts) == 1
    assert res.alerts[0].alert_type == "CROSSING_BELOW"
    assert res.alerts[0].price < Decimal("70.00")
