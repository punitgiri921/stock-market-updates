"""CLI entrypoint for Stock Market Automation (Stage 1 scaffold)."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from stock_market_automation import __version__
from stock_market_automation.config_loader import load_config
from stock_market_automation.exceptions import StockAutomationError


def build_parser() -> argparse.ArgumentParser:
    """Build command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="stock_market_automation",
        description="Stock Market RPA challenge automation (Scenarios A, B, and C).",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--config",
        default="config/config.json",
        help="Path to JSON configuration file (default: config/config.json).",
    )
    parser.add_argument(
        "--check-config",
        action="store_true",
        help="Validate configuration and print resolved settings, then exit.",
    )
    parser.add_argument(
        "--inspect",
        action="store_true",
        help="Inspect the live challenge page and print discovered controls (Stage 2).",
    )
    parser.add_argument(
        "--scenario",
        choices=["A", "B", "C", "all"],
        help="Scenario to run (Stages 5-8).",
    )
    parser.add_argument(
        "--max-cycles",
        type=int,
        default=None,
        help="Override Scenario B maximum polling cycles.",
    )
    parser.add_argument(
        "--duration-seconds",
        type=int,
        default=None,
        help="Override Scenario B maximum monitoring duration in seconds.",
    )
    parser.add_argument(
        "--continuous",
        action="store_true",
        help="Run Scenario B continuously until stopped (ignores max_cycles).",
    )
    parser.add_argument(
        "--headed",
        action="store_true",
        help="Run browser with visible UI window.",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run browser in headless mode.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run with simulated prices instead of hitting the live browser.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Execute CLI command and return process exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
    except StockAutomationError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    if args.check_config:
        print(
            f"Config OK: url={config.application.base_url} | "
            f"A(readings={config.scenario_a.readings_per_company}, interval={config.scenario_a.reading_interval_seconds}s, stale_watch={config.scenario_a.stale_watch_seconds}s) | "
            f"B(scope={config.scenario_b.company_scope}, companies={list(config.scenario_b.companies)}, default_threshold=${config.scenario_b.default_threshold}, poll={config.scenario_b.poll_interval_seconds}s, mode={config.scenario_b.alert_mode}) | "
            f"C(equal={config.scenario_c.equal_decision}, scope={config.scenario_c.evaluation_scope}, auto_register={config.scenario_c.auto_register_unmatched})"
        )
        return 0

    if args.inspect or args.scenario:
        print(
            "Stage 1 scaffold is ready. Browser inspection and scenario execution "
            "will be implemented in Stages 2-8.",
            file=sys.stderr,
        )
        return 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
