"""Stage 9 acceptance verification tests (deliverables & AC-15 failure screenshot)."""

from __future__ import annotations

import json
from pathlib import Path

from stock_market_automation.config_loader import load_config
from stock_market_automation.exceptions import SelectorError
from stock_market_automation.excel_handler import create_expected_prices_template
from stock_market_automation.main import run_scenarios


def test_browser_failure_captures_screenshot_and_cleans_up(tmp_path: Path, monkeypatch):
    exp_xlsx = tmp_path / "expected.xlsx"
    create_expected_prices_template(exp_xlsx)
    out_xlsx = tmp_path / "out.xlsx"
    log_file = tmp_path / "app.log"

    raw = json.loads(Path("config/config.json").read_text(encoding="utf-8"))
    raw["scenario_c"]["expected_prices_file"] = str(exp_xlsx)
    raw["output"]["workbook"] = str(out_xlsx)
    raw["logging"]["file"] = str(log_file)
    cfg_path = tmp_path / "cfg.json"
    cfg_path.write_text(json.dumps(raw), encoding="utf-8")
    cfg = load_config(cfg_path)

    captured_shots: list[str] = []
    closed_flag = {"closed": False}

    class FailingFakeSession:
        def __init__(self, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            closed_flag["closed"] = True

        def new_page(self, _url):
            return object()

        def capture_screenshot(self, _page, label: str = "err"):
            shot = tmp_path / f"{label}.png"
            shot.write_bytes(b"png-stub")
            captured_shots.append(str(shot))
            return shot

    def raise_selector(*_args, **_kwargs):
        raise SelectorError("Simulated missing selector")

    monkeypatch.setattr("stock_market_automation.main.BrowserSession", FailingFakeSession)
    monkeypatch.setattr("stock_market_automation.main.run_scenario_c", raise_selector)

    exit_code = run_scenarios(
        config=cfg,
        scenario_arg="C",
        run_id="run-ac15",
        headless=True,
        dry_run=False,
        max_retries=1,
    )

    assert exit_code == 3
    assert closed_flag["closed"] is True
    assert len(captured_shots) == 1
    assert Path(captured_shots[0]).is_file()


def test_required_project_deliverables_exist():
    required_paths = [
        "README.md",
        "requirements.txt",
        "pyproject.toml",
        ".env.example",
        "config/config.json",
        "config/expected_prices.xlsx",
        "data/input/expected_prices_template.xlsx",
        "docs/discovery_report.md",
        "docs/architecture_and_flow.md",
        "docs/test_report.md",
        "docs/stage0_verified.png",
        "docs/scenarios_visual_guide.png",
        "learning_state.json",
        "scripts/build_learning_tracker.py",
    ]
    for rel in required_paths:
        assert Path(rel).is_file(), f"Missing required deliverable: {rel}"

    report_text = Path("docs/test_report.md").read_text(encoding="utf-8")
    for idx in range(1, 16):
        assert f"AC-{idx:02d}" in report_text
