"""Scenario B: Multi-tab threshold monitoring and crossing/recovery alerts (Stage 6).

Imports:
- threading, time, collections.abc, dataclasses, decimal.Decimal (Python standard library):
  graceful stop events, non-overlapping 30s polling, and exact threshold math.
- playwright.sync_api.Page (third-party ``playwright`` library): dedicated tab per company.
- stock_market_automation.* (internal modules):
  - ``browser.BrowserSession``: opens extra dedicated tabs so 3s counters never reset each other.
  - ``config_loader``: company scope, per-company thresholds, and name normalization.
  - ``excel_handler``: persists poll observations (``PriceReadings``) and events (``Alerts``).
  - ``notification.LocalNotifier``: delivers crossing/recovery alerts locally without spam.
  - ``scraper.StockMarketScraper``: reads live prices on each tab without re-clicking Search.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal

from playwright.sync_api import Page

from stock_market_automation.browser import BrowserSession
from stock_market_automation.config_loader import (
    NotificationConfig,
    ScenarioBConfig,
    normalize_company_name,
)
from stock_market_automation.exceptions import SelectorError
from stock_market_automation.excel_handler import (
    AlertEventRow,
    ExcelResultStore,
    PriceReadingRow,
)
from stock_market_automation.notification import LocalNotifier
from stock_market_automation.scraper import PriceRecord, StockMarketScraper


@dataclass(frozen=True)
class ScenarioBResult:
    """Summary and alert events produced by Scenario B monitoring."""

    monitored_companies: tuple[str, ...]
    cycles_completed: int
    readings_succeeded: int
    readings_failed: int
    alerts: tuple[AlertEventRow, ...]
    latest_valid_by_company: dict[str, PriceRecord]


def evaluate_alert_transition(
    *,
    price: Decimal,
    threshold: Decimal,
    previous_state: str,
    alert_mode: str,
) -> tuple[str, str | None]:
    """Evaluate threshold comparison and return ``(next_state, alert_type_or_none)``.

    Strict rule: ``price < threshold`` is BELOW; ``price == threshold`` is AT_OR_ABOVE.
    """
    is_below = price < threshold
    next_state = "BELOW" if is_below else "AT_OR_ABOVE"

    if alert_mode == "every_poll":
        return next_state, ("THRESHOLD_BELOW" if is_below else None)

    if is_below:
        if previous_state in ("UNKNOWN", "AT_OR_ABOVE"):
            return next_state, "CROSSING_BELOW"
        return next_state, None

    if previous_state == "BELOW" and alert_mode == "crossing_with_recovery":
        return next_state, "RECOVERY"

    return next_state, None


def _resolve_target_companies(
    page: Page,
    config: ScenarioBConfig,
    scraper: StockMarketScraper,
) -> list[str]:
    discovered = scraper.get_company_names(page)
    if config.company_scope == "all_discovered":
        return discovered

    by_norm = {normalize_company_name(name): name for name in discovered}
    targets: list[str] = []
    for wanted in config.companies:
        key = normalize_company_name(wanted)
        if key not in by_norm:
            raise SelectorError(
                f"Configured Scenario B company {wanted!r} not found in dropdown {discovered}"
            )
        targets.append(by_norm[key])
    return targets


def run_scenario_b(
    *,
    session: BrowserSession,
    initial_page: Page,
    base_url: str,
    run_id: str,
    config: ScenarioBConfig,
    scraper: StockMarketScraper,
    result_store: ExcelResultStore,
    notifier: LocalNotifier | None = None,
    sleep_fn: Callable[[float], None] = time.sleep,
    monotonic_fn: Callable[[], float] = time.monotonic,
    stop_event: threading.Event | None = None,
) -> ScenarioBResult:
    """Monitor configured or discovered companies in isolated tabs every ``poll_interval_seconds``."""
    active_notifier = notifier or LocalNotifier(
        NotificationConfig(channel="local", smtp_enabled=False, sns_enabled=False)
    )
    targets = _resolve_target_companies(initial_page, config, scraper)

    company_tabs: dict[str, Page] = {}
    extra_tabs: list[Page] = []
    states: dict[str, str] = {company: "UNKNOWN" for company in targets}
    prev_records: dict[str, PriceRecord] = {}
    latest_valid: dict[str, PriceRecord] = {}
    alerts: list[AlertEventRow] = []
    succeeded = 0
    failed = 0
    cycles_completed = 0

    try:
        # Dedicate one tab per monitored company and click Search ONCE so independent
        # 3-second client-side JS counters never reset each other.
        for idx, company in enumerate(targets):
            if idx == 0:
                tab = initial_page
            else:
                tab = session.new_page(base_url)
                extra_tabs.append(tab)
            scraper.select_company(tab, company, wait_for_fresh_tick=True)
            company_tabs[company] = tab

        start_time = monotonic_fn()
        cycle = 0
        while True:
            if stop_event is not None and stop_event.is_set():
                break
            if config.max_cycles is not None and cycle >= config.max_cycles:
                break
            if config.duration_seconds is not None and cycle > 0:
                if (monotonic_fn() - start_time) >= config.duration_seconds:
                    break

            cycle += 1
            cycle_start = monotonic_fn()

            for company in targets:
                tab = company_tabs[company]
                prev = prev_records.get(company)
                record = scraper.get_price_record(
                    tab,
                    company,
                    select=False,
                    previous_price=prev.price if prev else None,
                    previous_timestamp=prev.page_last_updated if prev else None,
                    raise_on_parse_error=False,
                )

                reading_row = PriceReadingRow(
                    run_id=run_id,
                    scenario="B",
                    company=record.company,
                    reading_no=cycle,
                    price=record.price,
                    currency=record.currency,
                    page_last_updated=record.page_last_updated,
                    captured_at=record.captured_at,
                    status=record.status,
                    error_message=record.error_message,
                )
                result_store.append_price_reading(reading_row)

                if record.status != "OK" or record.price is None:
                    failed += 1
                    continue

                succeeded += 1
                prev_records[company] = record
                latest_valid[normalize_company_name(company)] = record

                threshold = config.threshold_for(company)
                next_state, alert_type = evaluate_alert_transition(
                    price=record.price,
                    threshold=threshold,
                    previous_state=states[company],
                    alert_mode=config.alert_mode,
                )
                states[company] = next_state

                if alert_type is not None:
                    if alert_type == "RECOVERY":
                        msg = f"Price recovered to ${record.price} (>= ${threshold})."
                    else:
                        msg = f"Price dropped to ${record.price} (strictly below ${threshold})."
                    dispatch = active_notifier.send_alert(
                        alert_type=alert_type,
                        company=record.company,
                        message=msg,
                    )
                    alert_row = AlertEventRow(
                        run_id=run_id,
                        company=record.company,
                        price=record.price,
                        threshold=threshold,
                        alert_type=alert_type,
                        page_last_updated=record.page_last_updated,
                        captured_at=record.captured_at,
                        delivery_status=dispatch.delivery_status,
                        message=msg,
                    )
                    result_store.append_alert_event(alert_row)
                    alerts.append(alert_row)

            cycles_completed = cycle

            if config.max_cycles is not None and cycle >= config.max_cycles:
                break
            if stop_event is not None and stop_event.is_set():
                break

            elapsed = monotonic_fn() - cycle_start
            wait_seconds = max(0.0, float(config.poll_interval_seconds) - elapsed)
            if config.duration_seconds is not None:
                remaining_total = float(config.duration_seconds) - (monotonic_fn() - start_time)
                if remaining_total <= 0:
                    break
                wait_seconds = min(wait_seconds, remaining_total)
            if wait_seconds > 0:
                sleep_fn(wait_seconds)
    finally:
        for tab in extra_tabs:
            try:
                tab.close()
            except Exception:
                pass

    return ScenarioBResult(
        monitored_companies=tuple(targets),
        cycles_completed=cycles_completed,
        readings_succeeded=succeeded,
        readings_failed=failed,
        alerts=tuple(alerts),
        latest_valid_by_company=latest_valid,
    )
