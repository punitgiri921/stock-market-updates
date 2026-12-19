"""Stage 1 scaffold and configuration smoke tests."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

import pytest

from stock_market_automation import __version__
from stock_market_automation.config_loader import load_config, normalize_company_name
from stock_market_automation.exceptions import (
    ConfigurationError,
    ExcelIOError,
    NavigationError,
    NotificationError,
    PriceParseError,
    SelectorError,
    StaleDataError,
    StockAutomationError,
)
from stock_market_automation.main import main


def test_package_imports_and_dependencies():
    import dotenv  # noqa: F401
    import openpyxl  # noqa: F401
    import playwright  # noqa: F401

    assert __version__ == "0.1.0"


def test_exception_hierarchy():
    for exc_cls in (
        ConfigurationError,
        NavigationError,
        SelectorError,
        PriceParseError,
        StaleDataError,
        ExcelIOError,
        NotificationError,
    ):
        assert issubclass(exc_cls, StockAutomationError)


def test_normalize_company_name():
    assert normalize_company_name("Exenon UI  Pharma.") == "exenon ui pharma"
    assert normalize_company_name("Exenon UI Pharma") == "exenon ui pharma"
    assert normalize_company_name("  WEX Academy Inc. ") == "wex academy inc"


def test_load_confirmed_config():
    cfg = load_config("config/config.json")
    assert cfg.application.base_url == "https://rpachallenge.com/assets/rpaStockMarket/index.html"
    assert cfg.scenario_a.readings_per_company == 3
    assert cfg.scenario_a.reading_interval_seconds == 4
    assert cfg.scenario_a.stale_watch_seconds == 30
    assert cfg.scenario_a.max_parallel_tabs == 5
    assert cfg.scenario_b.company_scope == "all_discovered"
    assert cfg.scenario_b.company == "Exenon UI Pharma"
    assert cfg.scenario_b.default_threshold == Decimal("70.00")
    assert cfg.scenario_b.threshold_for("Exenon UI  Pharma.") == Decimal("70.00")
    assert cfg.scenario_b.threshold_for("Any New Company Corp.") == Decimal("70.00")
    assert cfg.scenario_b.poll_interval_seconds == 30
    assert cfg.scenario_b.max_cycles == 3
    assert cfg.scenario_b.alert_mode == "crossing_with_recovery"
    assert cfg.scenario_c.below_expected_decision == "BUY"
    assert cfg.scenario_c.above_expected_decision == "SELL"
    assert cfg.scenario_c.equal_decision == "HOLD"
    assert cfg.scenario_c.evaluation_scope == "latest_valid_per_company"
    assert cfg.scenario_c.auto_register_unmatched is True
    assert cfg.execution.all_order == ("A", "C", "B")
    assert cfg.notifications.smtp_enabled is False
    assert cfg.notifications.sns_enabled is False


def test_invalid_threshold_raises_configuration_error(tmp_path: Path):
    raw = json.loads(Path("config/config.json").read_text(encoding="utf-8"))
    raw["scenario_b"]["default_threshold"] = "not-a-number"
    bad_cfg = tmp_path / "bad_config.json"
    bad_cfg.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ConfigurationError):
        load_config(bad_cfg)


def test_invalid_max_parallel_tabs_raises_configuration_error(tmp_path: Path):
    raw = json.loads(Path("config/config.json").read_text(encoding="utf-8"))
    raw["scenario_a"]["max_parallel_tabs"] = 0
    bad_cfg = tmp_path / "bad_tabs.json"
    bad_cfg.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ConfigurationError):
        load_config(bad_cfg)


def test_invalid_company_scope_raises_configuration_error(tmp_path: Path):
    raw = json.loads(Path("config/config.json").read_text(encoding="utf-8"))
    raw["scenario_b"]["company_scope"] = "invalid_scope"
    bad_cfg = tmp_path / "bad_scope.json"
    bad_cfg.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ConfigurationError):
        load_config(bad_cfg)


def test_invalid_max_parallel_tabs_raises_configuration_error(tmp_path: Path):
    raw = json.loads(Path("config/config.json").read_text(encoding="utf-8"))
    raw["scenario_a"]["max_parallel_tabs"] = 0
    bad_cfg = tmp_path / "bad_tabs.json"
    bad_cfg.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ConfigurationError):
        load_config(bad_cfg)


def test_invalid_equal_decision_raises_configuration_error(tmp_path: Path):
    raw = json.loads(Path("config/config.json").read_text(encoding="utf-8"))
    raw["scenario_c"]["equal_decision"] = "UNKNOWN"
    bad_cfg = tmp_path / "bad_equal.json"
    bad_cfg.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ConfigurationError):
        load_config(bad_cfg)


def test_invalid_max_parallel_tabs_raises_configuration_error(tmp_path: Path):
    raw = json.loads(Path("config/config.json").read_text(encoding="utf-8"))
    raw["scenario_a"]["max_parallel_tabs"] = 0
    bad_cfg = tmp_path / "bad_tabs.json"
    bad_cfg.write_text(json.dumps(raw), encoding="utf-8")

    with pytest.raises(ConfigurationError):
        load_config(bad_cfg)


def test_cli_check_config(capsys):
    exit_code = main(["--check-config"])
    captured = capsys.readouterr()
    assert exit_code == 0
    assert "Config OK:" in captured.out
    assert "scope=all_discovered" in captured.out
    assert "default_threshold=$70.00" in captured.out
    assert "equal=HOLD" in captured.out
    assert "auto_register=True" in captured.out
