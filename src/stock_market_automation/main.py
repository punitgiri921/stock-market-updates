"""CLI entrypoint and end-to-end orchestrator for Stock Market Automation (Stage 8).

Imports:
- argparse, dataclasses, datetime, decimal, logging, sys, threading, time, uuid, pathlib
  (Python standard library): CLI parsing, timestamps, exact money math, logging, stop events, IDs.
- dotenv.load_dotenv (third-party python-dotenv): optionally loads local .env without hardcoding secrets.
- stock_market_automation.* (internal package modules): configuration, browser lifecycle,
  inspection, shared scraper, Excel handler, notifications, logging, and Scenarios A/B/C.
"""

from __future__ import annotations

import argparse
import logging
import sys
import threading
import uuid
from collections.abc import Sequence
from dataclasses import replace
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from stock_market_automation import __version__
from stock_market_automation.aws_stage10 import S3ArtifactManager
from stock_market_automation.browser import BrowserSession
from stock_market_automation.config_loader import (
    AppConfig,
    ScenarioBConfig,
    apply_aws_env_overrides,
    load_config,
)
from stock_market_automation.dashboard_builder import build_dashboard_html
from stock_market_automation.exceptions import (
    CloudSyncError,
    ExcelIOError,
    NavigationError,
    NotificationError,
    SelectorError,
    StockAutomationError,
)
from stock_market_automation.excel_handler import ExcelResultStore, RunSummaryRow
from stock_market_automation.logger import configure_logging
from stock_market_automation.notification import LocalNotifier, SnsNotifier
from stock_market_automation.page_inspector import format_inspection_report, inspect_page
from stock_market_automation.scenario_a import run_scenario_a
from stock_market_automation.scenario_b import run_scenario_b
from stock_market_automation.scenario_c import run_scenario_c
from stock_market_automation.scraper import PriceRecord, StockMarketScraper

logger = logging.getLogger("stock_market_automation.main")


def _local_iso_timestamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def generate_run_id() -> str:
    """Create a unique, sortable RunID for correlating logs and Excel output rows."""
    stamp = datetime.now().astimezone().strftime("%Y%m%dT%H%M%S")
    short_hex = uuid.uuid4().hex[:6]
    return f"run-{stamp}-{short_hex}"


class _DryRunSession:
    """Simulated browser session used by ``--dry-run`` to test orchestration offline."""

    def __init__(self, **_kwargs: Any) -> None:
        self.closed = False

    def __enter__(self) -> _DryRunSession:
        return self

    def __exit__(self, *_args: Any) -> None:
        self.closed = True

    def new_page(self, url: str | None = None) -> dict[str, str]:
        return {"url": url or "dry-run://simulated", "company": "Exenon UI  Pharma."}

    def capture_screenshot(self, _page: Any, label: str = "dry_run") -> Path | None:
        return None


class _DryRunScraper(StockMarketScraper):
    """Deterministic simulated scraper emitting realistic prices without launching Chrome."""

    _SIMULATED_SEQUENCES: dict[str, tuple[str, ...]] = {
        "Exenon UI  Pharma.": ("78.00", "77.35", "76.90", "78.00", "72.50", "67.00"),
        "WEX Academy Inc.": ("47.00", "46.35", "45.90", "47.00", "46.35", "45.90"),
        "Exxon RPA Corp.": ("81.00", "80.35", "79.90", "81.00", "80.35", "79.90"),
    }

    def __init__(self) -> None:
        self._cursors: dict[tuple[int, str], int] = {}

    def get_company_names(self, page: Any) -> list[str]:
        return list(self._SIMULATED_SEQUENCES.keys())

    def select_company(
        self,
        page: Any,
        company_name: str,
        *,
        wait_for_fresh_tick: bool = True,
        fresh_tick_timeout_seconds: float = 6.0,
    ) -> str:
        if isinstance(page, dict):
            page["company"] = company_name
        return company_name

    def wait_for_live_tick(
        self,
        page: Any,
        *,
        timeout_seconds: float = 6.0,
    ) -> None:
        return None

    def wait_for_update(
        self,
        page: Any,
        *,
        previous_price: str,
        previous_timestamp: str,
        timeout_seconds: float = 30.0,
        poll_ms: int = 250,
    ) -> tuple[str, str]:
        return previous_price, _local_iso_timestamp()

    def get_price_record(
        self,
        page: Any,
        company_name: str,
        *,
        select: bool = True,
        wait_for_fresh_tick: bool = True,
        previous_price: Decimal | None = None,
        previous_timestamp: str | None = None,
        raise_on_parse_error: bool = False,
    ) -> PriceRecord:
        seq = self._SIMULATED_SEQUENCES.get(company_name, ("75.00",))
        key = (id(page), company_name)
        idx = self._cursors.get(key, 0)
        self._cursors[key] = idx + 1
        raw_price = seq[min(idx, len(seq) - 1)]
        now_str = _local_iso_timestamp()
        return PriceRecord(
            company=company_name,
            displayed_company=company_name.replace("  ", " "),
            price=Decimal(raw_price),
            raw_price=raw_price,
            currency="USD",
            page_last_updated=f"DRY-RUN {now_str}",
            captured_at=now_str,
            changed_from_previous=True if previous_price is not None else None,
            status="OK",
        )


def build_parser() -> argparse.ArgumentParser:
    """Build command-line argument parser."""
    parser = argparse.ArgumentParser(
        prog="stock_market_automation",
        description="Stock Market RPA challenge automation (Scenarios A, B, and C).",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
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
        help="Inspect the live challenge page and print discovered controls.",
    )
    parser.add_argument(
        "--scenario",
        choices=["A", "B", "C", "all"],
        help="Scenario to run: A, B, C, or all (runs configured order A -> C -> B).",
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
    parser.add_argument("--headed", action="store_true", help="Run browser with visible UI window.")
    parser.add_argument("--headless", action="store_true", help="Run browser in headless mode.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Run with simulated prices instead of hitting the live browser.",
    )
    parser.add_argument(
        "--max-retries",
        type=int,
        default=2,
        help="Maximum browser launch/navigation attempts on transient failure (default: 2).",
    )
    parser.add_argument(
        "--build-dashboard",
        action="store_true",
        help="Generate static Option A HTML dashboard from the results workbook.",
    )
    parser.add_argument(
        "--dashboard-output",
        default="data/output/dashboard.html",
        help="Output path for generated HTML dashboard (default: data/output/dashboard.html).",
    )
    parser.add_argument(
        "--aws-sync",
        action="store_true",
        help="Stage 10: Sync inputs/outputs and HTML showcase dashboard with configured S3 bucket.",
    )
    parser.add_argument(
        "--sns-alerts",
        action="store_true",
        help="Stage 10: Send Scenario B crossing/recovery alerts via configured AWS SNS topic.",
    )
    return parser


def _resolve_headless(args: argparse.Namespace, default_headless: bool) -> bool:
    if args.headed and args.headless:
        raise ValueError("Cannot specify both --headed and --headless.")
    if args.headed:
        return False
    if args.headless:
        return True
    return default_headless


def _apply_scenario_b_overrides(args: argparse.Namespace, sb_cfg: ScenarioBConfig) -> ScenarioBConfig:
    updated = sb_cfg
    if args.continuous:
        updated = replace(updated, max_cycles=None)
    elif args.max_cycles is not None:
        if args.max_cycles <= 0:
            raise ValueError("--max-cycles must be a positive integer.")
        updated = replace(updated, max_cycles=args.max_cycles)

    if args.duration_seconds is not None:
        if args.duration_seconds <= 0:
            raise ValueError("--duration-seconds must be a positive integer.")
        updated = replace(updated, duration_seconds=args.duration_seconds)
    return updated


def run_inspect(
    *,
    base_url: str,
    headless: bool,
    navigation_timeout_ms: int,
    screenshots_dir: Path = Path("screenshots"),
) -> int:
    """Open the challenge URL, inspect controls, print report, and close cleanly."""
    with BrowserSession(
        headless=headless,
        navigation_timeout_ms=navigation_timeout_ms,
        screenshots_dir=screenshots_dir,
    ) as session:
        page = None
        try:
            page = session.new_page(base_url)
            result = inspect_page(page, screenshots_dir=screenshots_dir)
            print(format_inspection_report(result))
            return 0
        except StockAutomationError as exc:
            shot = session.capture_screenshot(page, label="inspect_error")
            if shot is not None:
                print(f"Failure screenshot saved to: {shot}", file=sys.stderr)
            print(f"Inspection error: {exc}", file=sys.stderr)
            return 3


def _create_notifier(config: AppConfig, *, dry_run: bool, sns_alerts: bool) -> LocalNotifier:
    """Select local logger/notifier or approved Stage 10 SNS alert dispatcher."""
    if not dry_run and (sns_alerts or (config.aws.enabled and config.notifications.sns_enabled)):
        return SnsNotifier(
            config.notifications,
            region=config.aws.region,
            topic_arn=config.aws.sns_topic_arn,
            emit_stdout=True,
        )
    return LocalNotifier(config.notifications, emit_stdout=True)


def run_scenarios(
    *,
    config: AppConfig,
    scenario_arg: str,
    run_id: str,
    headless: bool,
    dry_run: bool,
    max_retries: int = 2,
    stop_event: threading.Event | None = None,
    sns_alerts: bool = False,
) -> int:
    """Execute requested scenario(s) with retry on transient browser failures and RunSummary logging."""
    started_at = _local_iso_timestamp()
    scenario_list = list(config.execution.all_order) if scenario_arg == "all" else [scenario_arg]
    store = ExcelResultStore(config.output.workbook)
    notifier = _create_notifier(config, dry_run=dry_run, sns_alerts=sns_alerts)

    # Counters aggregated across whichever scenarios run in this execution
    companies_found: set[str] = set()
    readings_succeeded = 0
    readings_failed = 0
    alerts_triggered = 0
    decisions_created = 0
    latest_valid_by_company: dict[str, PriceRecord] = {}
    overall_status = "SUCCESS"
    exit_code = 0

    sleep_override = (lambda _s: None) if dry_run else None
    attempts = max(1, max_retries)

    for attempt in range(1, attempts + 1):
        # Reset per-attempt counters only if a browser retry restarts from scratch
        if attempt > 1:
            logger.warning("Retrying scenario execution (attempt %d/%d)...", attempt, attempts)
            readings_succeeded = 0
            readings_failed = 0
            alerts_triggered = 0
            decisions_created = 0
            latest_valid_by_company.clear()
            overall_status = "SUCCESS"
            exit_code = 0

        session_cls = _DryRunSession if dry_run else BrowserSession
        scraper: StockMarketScraper = _DryRunScraper() if dry_run else StockMarketScraper()
        page = None

        try:
            with session_cls(
                headless=headless,
                navigation_timeout_ms=config.application.navigation_timeout_ms,
                screenshots_dir=Path("screenshots"),
            ) as session:
                page = session.new_page(config.application.base_url)

                for code in scenario_list:
                    if code == "A" and config.scenario_a.enabled:
                        logger.info(
                            "Starting Scenario A (readings=%d, max_parallel_tabs=%d)...",
                            config.scenario_a.readings_per_company,
                            config.scenario_a.max_parallel_tabs,
                        )
                        kwargs: dict[str, Any] = {}
                        if sleep_override is not None:
                            kwargs["sleep_fn"] = sleep_override
                        res_a = run_scenario_a(
                            page,
                            run_id=run_id,
                            config=config.scenario_a,
                            scraper=scraper,
                            result_store=store,
                            session=session,  # type: ignore[arg-type]
                            base_url=config.application.base_url,
                            **kwargs,
                        )
                        companies_found.update(res_a.companies_found)
                        readings_succeeded += res_a.readings_succeeded
                        readings_failed += res_a.readings_failed
                        latest_valid_by_company.update(res_a.latest_valid_by_company)
                        logger.info(
                            "Scenario A complete: ok=%d failed=%d",
                            res_a.readings_succeeded,
                            res_a.readings_failed,
                        )

                    elif code == "C" and config.scenario_c.enabled:
                        logger.info("Starting Scenario C (scope=%s)...", config.scenario_c.evaluation_scope)
                        res_c = run_scenario_c(
                            page,
                            run_id=run_id,
                            config=config.scenario_c,
                            scraper=scraper,
                            result_store=store,
                            latest_records=latest_valid_by_company or None,
                        )
                        for dec in res_c.decisions:
                            companies_found.add(dec.company)
                        decisions_created += len(res_c.decisions)
                        logger.info(
                            "Scenario C complete: matched=%d unmatched=%d auto_registered=%d errors=%d",
                            res_c.matched_count,
                            res_c.unmatched_count,
                            res_c.auto_registered_count,
                            res_c.error_count,
                        )

                    elif code == "B" and config.scenario_b.enabled:
                        logger.info(
                            "Starting Scenario B (scope=%s, interval=%ds, max_cycles=%s)...",
                            config.scenario_b.company_scope,
                            config.scenario_b.poll_interval_seconds,
                            config.scenario_b.max_cycles,
                        )
                        b_kwargs: dict[str, Any] = {}
                        if sleep_override is not None:
                            b_kwargs["sleep_fn"] = sleep_override
                        res_b = run_scenario_b(
                            session=session,  # type: ignore[arg-type]
                            initial_page=page,
                            base_url=config.application.base_url,
                            run_id=run_id,
                            config=config.scenario_b,
                            scraper=scraper,
                            result_store=store,
                            notifier=notifier,
                            stop_event=stop_event,
                            **b_kwargs,
                        )
                        companies_found.update(res_b.monitored_companies)
                        readings_succeeded += res_b.readings_succeeded
                        readings_failed += res_b.readings_failed
                        alerts_triggered += len(res_b.alerts)
                        latest_valid_by_company.update(res_b.latest_valid_by_company)
                        logger.info(
                            "Scenario B complete: cycles=%d alerts=%d ok=%d failed=%d",
                            res_b.cycles_completed,
                            len(res_b.alerts),
                            res_b.readings_succeeded,
                            res_b.readings_failed,
                        )
                break  # Completed without transient browser failure

        except (NavigationError, SelectorError) as exc:
            logger.error("Transient browser/page failure on attempt %d/%d: %s", attempt, attempts, exc)
            shot = session.capture_screenshot(page, label=f"failure_attempt_{attempt}") if "session" in locals() else None
            if shot is not None:
                logger.info("Captured failure screenshot: %s", shot)
            if attempt < attempts:
                continue
            overall_status = f"FAILED ({type(exc).__name__})"
            exit_code = 3
        except ExcelIOError as exc:
            logger.error("Excel I/O failure (not retrying): %s", exc)
            print(f"Excel error: {exc}", file=sys.stderr)
            return 4
        except KeyboardInterrupt:
            logger.warning("Run interrupted by user (KeyboardInterrupt); saving partial RunSummary.")
            if stop_event is not None:
                stop_event.set()
            overall_status = "INTERRUPTED"
            exit_code = 130
            break
        except StockAutomationError as exc:
            logger.error("Automation failure: %s", exc)
            overall_status = f"FAILED ({type(exc).__name__})"
            exit_code = 1
            break

    if readings_failed > 0 and overall_status == "SUCCESS":
        overall_status = "COMPLETED_WITH_WARNINGS"

    ended_at = _local_iso_timestamp()
    try:
        store.append_run_summary(
            RunSummaryRow(
                run_id=run_id,
                started_at=started_at,
                ended_at=ended_at,
                scenario=scenario_arg,
                companies_found=len(companies_found),
                readings_succeeded=readings_succeeded,
                readings_failed=readings_failed,
                alerts_triggered=alerts_triggered,
                decisions_created=decisions_created,
                overall_status=overall_status,
            )
        )
        logger.info("Saved RunSummary to '%s' (status=%s).", config.output.workbook, overall_status)
    except ExcelIOError as exc:
        logger.error("Failed writing RunSummary: %s", exc)
        print(f"Excel error: {exc}", file=sys.stderr)
        return 4

    return exit_code


def main(argv: Sequence[str] | None = None) -> int:
    """Execute CLI command and return process exit code."""
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
        config = apply_aws_env_overrides(config)
        headless = _resolve_headless(args, config.application.headless)
        sb_cfg = _apply_scenario_b_overrides(args, config.scenario_b)
        config = replace(config, scenario_b=sb_cfg)
    except (StockAutomationError, ValueError) as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    if args.check_config:
        print(
            f"Config OK: url={config.application.base_url} | "
            f"A(readings={config.scenario_a.readings_per_company}, interval={config.scenario_a.reading_interval_seconds}s, stale_watch={config.scenario_a.stale_watch_seconds}s, max_tabs={config.scenario_a.max_parallel_tabs}) | "
            f"B(scope={config.scenario_b.company_scope}, companies={list(config.scenario_b.companies)}, default_threshold=${config.scenario_b.default_threshold}, poll={config.scenario_b.poll_interval_seconds}s, mode={config.scenario_b.alert_mode}) | "
            f"C(equal={config.scenario_c.equal_decision}, scope={config.scenario_c.evaluation_scope}, auto_register={config.scenario_c.auto_register_unmatched})"
        )
        return 0

    run_id = generate_run_id()
    configure_logging(
        log_file=config.logging.file,
        level=config.logging.level,
        run_id=run_id,
        console=bool(args.scenario),
    )

    if args.inspect:
        try:
            return run_inspect(
                base_url=config.application.base_url,
                headless=headless,
                navigation_timeout_ms=config.application.navigation_timeout_ms,
            )
        except StockAutomationError as exc:
            print(f"Inspection error: {exc}", file=sys.stderr)
            return 3

    if args.scenario:
        dry_run = bool(args.dry_run or config.execution.dry_run)
        aws_sync_active = bool(args.aws_sync or (config.aws.enabled and not dry_run))
        s3_manager: S3ArtifactManager | None = None
        if aws_sync_active:
            try:
                s3_manager = S3ArtifactManager(config.aws)
                s3_manager.sync_inputs_from_s3(
                    expected_prices_path=config.scenario_c.expected_prices_file,
                    results_workbook_path=config.output.workbook,
                )
            except CloudSyncError as exc:
                logger.error("Stage 10 pre-run S3 sync failed: %s", exc)
                print(f"AWS S3 sync error: {exc}", file=sys.stderr)
                return 5

        logger.info("Run started (scenario=%s, dry_run=%s, headless=%s)", args.scenario, dry_run, headless)
        try:
            exit_code = run_scenarios(
                config=config,
                scenario_arg=args.scenario,
                run_id=run_id,
                headless=headless,
                dry_run=dry_run,
                max_retries=args.max_retries,
                sns_alerts=bool(args.sns_alerts),
            )
        except NotificationError as exc:
            logger.error("Notification failure: %s", exc)
            print(f"Notification error: {exc}", file=sys.stderr)
            return 6

        dashboard_path: Path | None = None
        if (args.build_dashboard or aws_sync_active) and config.output.workbook.is_file():
            try:
                dl_href = (
                    f"{config.aws.s3_downloads_prefix}/{config.output.workbook.name}"
                    if config.aws.s3_downloads_prefix
                    else config.output.workbook.name
                )
                dashboard_path = build_dashboard_html(
                    config.output.workbook,
                    args.dashboard_output,
                    workbook_download_href=dl_href,
                    schedule_label=config.aws.schedule_description,
                )
                logger.info("Generated HTML dashboard: %s", dashboard_path)
            except ExcelIOError as exc:
                logger.warning("Could not build HTML dashboard: %s", exc)

        if s3_manager is not None:
            try:
                uploaded = s3_manager.upload_run_artifacts(
                    results_workbook_path=config.output.workbook,
                    dashboard_html_path=dashboard_path,
                    log_file=config.logging.file,
                    screenshots_dir=Path("screenshots"),
                )
                logger.info("Uploaded %d Stage 10 artifacts to S3.", len(uploaded))
            except CloudSyncError as exc:
                logger.error("Stage 10 post-run S3 upload failed: %s", exc)
                print(f"AWS S3 upload error: {exc}", file=sys.stderr)
                return 5

        return exit_code

    if args.build_dashboard:
        try:
            out_html = build_dashboard_html(
                config.output.workbook,
                args.dashboard_output,
                workbook_download_href=str(config.output.workbook).replace("\\", "/"),
                schedule_label=config.aws.schedule_description,
            )
            print(f"Dashboard generated: {out_html}")
            return 0
        except ExcelIOError as exc:
            print(f"Dashboard error: {exc}", file=sys.stderr)
            return 4

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
