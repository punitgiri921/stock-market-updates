"""Stage 8 tests for rotating logging, --dry-run orchestration, retries, and graceful exit."""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path

import pytest
from openpyxl import load_workbook

from stock_market_automation.config_loader import load_config
from stock_market_automation.exceptions import ExcelIOError, NavigationError
from stock_market_automation.excel_handler import create_expected_prices_template
from stock_market_automation.logger import PACKAGE_LOGGER_NAME, configure_logging
from stock_market_automation.main import main, run_scenarios


def _write_temp_config(tmp_path: Path, *, exp_file: Path, out_file: Path, log_file: Path) -> Path:
    raw = json.loads(Path("config/config.json").read_text(encoding="utf-8"))
    raw["scenario_c"]["expected_prices_file"] = str(exp_file)
    raw["output"]["workbook"] = str(out_file)
    raw["logging"]["file"] = str(log_file)
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps(raw), encoding="utf-8")
    return cfg_path


def test_configure_logging_creates_file_with_run_id_and_no_duplicate_handlers(tmp_path: Path):
    log_path = tmp_path / "logs" / "test.log"
    configure_logging(log_file=log_path, level="INFO", run_id="run-test-1", console=False)
    configure_logging(log_file=log_path, level="INFO", run_id="run-test-2", console=False)

    pkg_logger = logging.getLogger(PACKAGE_LOGGER_NAME)
    assert len(pkg_logger.handlers) == 1

    logging.getLogger("stock_market_automation.test").info("hello orchestration")
    for h in pkg_logger.handlers:
        h.flush()
        h.close()
    pkg_logger.handlers.clear()

    content = log_path.read_text(encoding="utf-8")
    assert "run-test-2" in content
    assert "hello orchestration" in content


def test_cli_dry_run_all_scenarios_creates_full_workbook(tmp_path: Path):
    exp_xlsx = tmp_path / "expected.xlsx"
    create_expected_prices_template(exp_xlsx)
    out_xlsx = tmp_path / "results.xlsx"
    log_file = tmp_path / "automation.log"
    cfg_path = _write_temp_config(tmp_path, exp_file=exp_xlsx, out_file=out_xlsx, log_file=log_file)

    exit_code = main(["--config", str(cfg_path), "--scenario", "all", "--dry-run"])
    assert exit_code == 0
    assert out_xlsx.is_file()
    assert log_file.is_file()

    wb = load_workbook(out_xlsx)
    try:
        # Scenario A: 3 companies * 3 reads = 9 rows; Scenario B: 3 companies * 3 cycles = 9 rows -> 18 rows
        assert wb["PriceReadings"].max_row == 19
        # Scenario C: 3 decision rows
        assert wb["Decisions"].max_row == 4
        # Scenario B dry-run triggers crossing alerts for WEX ($47 < $70) and Exenon ($78 -> $72.50 -> $67)
        assert wb["Alerts"].max_row == 3
        # RunSummary has 1 SUCCESS row
        assert wb["RunSummary"].max_row == 2
        assert wb["RunSummary"].cell(2, 4).value == "all"
        assert wb["RunSummary"].cell(2, 10).value == "SUCCESS"
    finally:
        wb.close()

    # Release log handlers cleanly
    pkg_logger = logging.getLogger(PACKAGE_LOGGER_NAME)
    for h in list(pkg_logger.handlers):
        h.close()
        pkg_logger.removeHandler(h)


def test_run_scenarios_retries_transient_navigation_error_and_succeeds(tmp_path: Path, monkeypatch):
    exp_xlsx = tmp_path / "expected.xlsx"
    create_expected_prices_template(exp_xlsx)
    out_xlsx = tmp_path / "retry_results.xlsx"
    log_file = tmp_path / "retry.log"
    cfg = load_config(_write_temp_config(tmp_path, exp_file=exp_xlsx, out_file=out_xlsx, log_file=log_file))

    attempts = {"count": 0}

    def flaky_run_c(*_args, **_kwargs):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise NavigationError("temporary timeout")
        from stock_market_automation.scenario_c import ScenarioCResult

        return ScenarioCResult(decisions=(), matched_count=0, unmatched_count=0, auto_registered_count=0, error_count=0)

    monkeypatch.setattr("stock_market_automation.main.run_scenario_c", flaky_run_c)

    exit_code = run_scenarios(
        config=cfg,
        scenario_arg="C",
        run_id="run-retry-ok",
        headless=True,
        dry_run=True,
        max_retries=2,
    )
    assert exit_code == 0
    assert attempts["count"] == 2

    wb = load_workbook(out_xlsx)
    try:
        assert wb["RunSummary"].cell(2, 10).value == "SUCCESS"
    finally:
        wb.close()


def test_run_scenarios_exhausted_retries_logs_failed_summary(tmp_path: Path, monkeypatch):
    exp_xlsx = tmp_path / "expected.xlsx"
    create_expected_prices_template(exp_xlsx)
    out_xlsx = tmp_path / "fail_results.xlsx"
    log_file = tmp_path / "fail.log"
    cfg = load_config(_write_temp_config(tmp_path, exp_file=exp_xlsx, out_file=out_xlsx, log_file=log_file))

    def always_fail(*_args, **_kwargs):
        raise NavigationError("site unreachable")

    monkeypatch.setattr("stock_market_automation.main.run_scenario_c", always_fail)

    exit_code = run_scenarios(
        config=cfg,
        scenario_arg="C",
        run_id="run-retry-fail",
        headless=True,
        dry_run=True,
        max_retries=2,
    )
    assert exit_code == 3

    wb = load_workbook(out_xlsx)
    try:
        assert wb["RunSummary"].cell(2, 10).value == "FAILED (NavigationError)"
    finally:
        wb.close()


def test_run_scenarios_handles_keyboard_interrupt_gracefully(tmp_path: Path, monkeypatch):
    exp_xlsx = tmp_path / "expected.xlsx"
    create_expected_prices_template(exp_xlsx)
    out_xlsx = tmp_path / "interrupt.xlsx"
    log_file = tmp_path / "interrupt.log"
    cfg = load_config(_write_temp_config(tmp_path, exp_file=exp_xlsx, out_file=out_xlsx, log_file=log_file))

    def interrupt_fn(*_args, **_kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr("stock_market_automation.main.run_scenario_c", interrupt_fn)

    exit_code = run_scenarios(
        config=cfg,
        scenario_arg="C",
        run_id="run-int",
        headless=True,
        dry_run=True,
    )
    assert exit_code == 130
    wb = load_workbook(out_xlsx)
    try:
        assert wb["RunSummary"].cell(2, 10).value == "INTERRUPTED"
    finally:
        wb.close()


def test_run_scenarios_excel_lock_returns_exit_code_4(tmp_path: Path, monkeypatch):
    exp_xlsx = tmp_path / "expected.xlsx"
    create_expected_prices_template(exp_xlsx)
    out_xlsx = tmp_path / "locked.xlsx"
    log_file = tmp_path / "locked.log"
    cfg = load_config(_write_temp_config(tmp_path, exp_file=exp_xlsx, out_file=out_xlsx, log_file=log_file))

    def raise_locked(*_args, **_kwargs):
        raise ExcelIOError("Workbook is open in Excel")

    monkeypatch.setattr("stock_market_automation.main.run_scenario_c", raise_locked)

    exit_code = run_scenarios(
        config=cfg,
        scenario_arg="C",
        run_id="run-locked",
        headless=True,
        dry_run=True,
    )
    assert exit_code == 4


@pytest.mark.integration
def test_live_cli_scenario_c_headless(tmp_path: Path):
    exp_copy = tmp_path / "expected.xlsx"
    shutil.copyfile("config/expected_prices.xlsx", exp_copy)
    out_xlsx = tmp_path / "live_cli_c.xlsx"
    log_file = tmp_path / "live_cli_c.log"
    cfg_path = _write_temp_config(tmp_path, exp_file=exp_copy, out_file=out_xlsx, log_file=log_file)

    exit_code = main(["--config", str(cfg_path), "--scenario", "C", "--headless"])
    assert exit_code == 0

    wb = load_workbook(out_xlsx)
    try:
        assert wb["Decisions"].max_row == 4
        assert wb["RunSummary"].cell(2, 10).value == "SUCCESS"
    finally:
        wb.close()

    pkg_logger = logging.getLogger(PACKAGE_LOGGER_NAME)
    for h in list(pkg_logger.handlers):
        h.close()
        pkg_logger.removeHandler(h)
