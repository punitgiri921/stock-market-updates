"""Scenario A: Collect multiple refreshed price readings for every discovered company (Stage 5).

Supports parallel multi-tab round-robin collection (capped by ``max_parallel_tabs``, default 5)
so Reading 1 across companies shares one synchronized time window, then waits
``reading_interval_seconds``, then Reading 2, and so on—falling back cleanly to single-tab
sequential mode if ``session`` is not supplied or ``max_parallel_tabs == 1``.

Imports:
- time, collections.abc, dataclasses, datetime (Python standard library): interval waits,
  summary structures, monotonic elapsed timing, and local capture timestamps.
- playwright.sync_api.Page (third-party ``playwright`` library): browser tab handle.
- stock_market_automation.* (internal modules):
  - ``browser.BrowserSession``: opens parallel tabs capped by ``max_parallel_tabs``.
  - ``config_loader``: Scenario A settings and company name normalization.
  - ``exceptions``: handles ``StaleDataError``, ``SelectorError``, and ``PriceParseError`` per row.
  - ``excel_handler``: appends each reading immediately to ``PriceReadings`` for crash safety.
  - ``scraper``: shared reusable dropdown/price reader used across all scenarios.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING

from playwright.sync_api import Page

from stock_market_automation.config_loader import ScenarioAConfig, normalize_company_name
from stock_market_automation.exceptions import PriceParseError, SelectorError, StaleDataError
from stock_market_automation.excel_handler import ExcelResultStore, PriceReadingRow
from stock_market_automation.scraper import PriceRecord, StockMarketScraper

if TYPE_CHECKING:
    from stock_market_automation.browser import BrowserSession


def _local_iso_timestamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


@dataclass(frozen=True)
class ScenarioAResult:
    """Summary and latest valid price map produced by Scenario A."""

    companies_found: tuple[str, ...]
    readings: tuple[PriceReadingRow, ...]
    latest_valid_by_company: dict[str, PriceRecord]
    readings_succeeded: int
    readings_failed: int


def _record_to_row(run_id: str, reading_no: int, record: PriceRecord) -> PriceReadingRow:
    return PriceReadingRow(
        run_id=run_id,
        scenario="A",
        company=record.company,
        reading_no=reading_no,
        price=record.price,
        currency=record.currency,
        page_last_updated=record.page_last_updated,
        captured_at=record.captured_at,
        status=record.status,
        error_message=record.error_message,
    )


def _exception_to_row(
    run_id: str,
    company: str,
    reading_no: int,
    exc: Exception,
    prev_record: PriceRecord | None,
) -> PriceReadingRow:
    if isinstance(exc, StaleDataError):
        return PriceReadingRow(
            run_id=run_id,
            scenario="A",
            company=company,
            reading_no=reading_no,
            price=prev_record.price if prev_record else None,
            currency=prev_record.currency if prev_record else "USD",
            page_last_updated=prev_record.page_last_updated if prev_record else "",
            captured_at=_local_iso_timestamp(),
            status="STALE_DATA",
            error_message=f"Price is not changing: {exc}",
        )
    status = "SELECTOR_ERROR" if isinstance(exc, SelectorError) else "PRICE_ERROR"
    return PriceReadingRow(
        run_id=run_id,
        scenario="A",
        company=company,
        reading_no=reading_no,
        price=None,
        currency="USD",
        page_last_updated="",
        captured_at=_local_iso_timestamp(),
        status=status,
        error_message=str(exc),
    )


def _save_reading_outcome(
    *,
    run_id: str,
    company: str,
    reading_no: int,
    record: PriceRecord | None,
    exc: Exception | None,
    prev_records: dict[str, PriceRecord],
    latest_valid: dict[str, PriceRecord],
    all_rows: list[PriceReadingRow],
    result_store: ExcelResultStore,
) -> bool:
    """Persist one reading row immediately and update per-company tracking; return True if OK."""
    if exc is not None or record is None:
        assert exc is not None
        row = _exception_to_row(run_id, company, reading_no, exc, prev_records.get(company))
        result_store.append_price_reading(row)
        all_rows.append(row)
        return False

    prev_records[company] = record
    row = _record_to_row(run_id, reading_no, record)
    result_store.append_price_reading(row)
    all_rows.append(row)
    if record.status == "OK" and record.price is not None:
        latest_valid[normalize_company_name(company)] = record
        return True
    return False


def _capture_subsequent_reading(
    tab: Page,
    company: str,
    *,
    prev_record: PriceRecord | None,
    stale_watch_seconds: int,
    scraper: StockMarketScraper,
) -> PriceRecord:
    """Verify live update (when prior reading succeeded) and read current company price."""
    if prev_record is not None and prev_record.status == "OK":
        scraper.wait_for_update(
            tab,
            previous_price=prev_record.raw_price,
            previous_timestamp=prev_record.page_last_updated,
            timeout_seconds=float(stale_watch_seconds),
        )
    return scraper.get_price_record(
        tab,
        company,
        select=False,
        previous_price=prev_record.price if prev_record else None,
        previous_timestamp=prev_record.page_last_updated if prev_record else None,
        raise_on_parse_error=False,
    )


def _run_sequential(
    page: Page,
    companies: list[str],
    *,
    run_id: str,
    config: ScenarioAConfig,
    scraper: StockMarketScraper,
    result_store: ExcelResultStore,
    sleep_fn: Callable[[float], None],
) -> tuple[list[PriceReadingRow], dict[str, PriceRecord], int, int]:
    all_rows: list[PriceReadingRow] = []
    latest_valid: dict[str, PriceRecord] = {}
    prev_records: dict[str, PriceRecord] = {}
    succeeded = 0
    failed = 0

    for company in companies:
        for reading_no in range(1, config.readings_per_company + 1):
            record: PriceRecord | None = None
            caught: Exception | None = None
            try:
                if reading_no == 1:
                    record = scraper.get_price_record(
                        page,
                        company,
                        select=True,
                        wait_for_fresh_tick=True,
                        raise_on_parse_error=False,
                    )
                else:
                    sleep_fn(config.reading_interval_seconds)
                    record = _capture_subsequent_reading(
                        page,
                        company,
                        prev_record=prev_records.get(company),
                        stale_watch_seconds=config.stale_watch_seconds,
                        scraper=scraper,
                    )
            except (StaleDataError, SelectorError, PriceParseError) as exc:
                caught = exc

            ok = _save_reading_outcome(
                run_id=run_id,
                company=company,
                reading_no=reading_no,
                record=record,
                exc=caught,
                prev_records=prev_records,
                latest_valid=latest_valid,
                all_rows=all_rows,
                result_store=result_store,
            )
            if ok:
                succeeded += 1
            else:
                failed += 1

    return all_rows, latest_valid, succeeded, failed


def _run_parallel_batch(
    *,
    page: Page,
    session: BrowserSession,
    base_url: str,
    batch: list[str],
    run_id: str,
    config: ScenarioAConfig,
    scraper: StockMarketScraper,
    result_store: ExcelResultStore,
    sleep_fn: Callable[[float], None],
    monotonic_fn: Callable[[], float],
) -> tuple[list[PriceReadingRow], dict[str, PriceRecord], int, int]:
    """Run synchronized round-robin readings across up to ``max_parallel_tabs`` open tabs."""
    all_rows: list[PriceReadingRow] = []
    latest_valid: dict[str, PriceRecord] = {}
    prev_records: dict[str, PriceRecord] = {}
    company_tabs: dict[str, Page] = {}
    extra_tabs: list[Page] = []
    setup_errors: dict[str, Exception] = {}
    succeeded = 0
    failed = 0

    try:
        # Phase 1: Open one tab per company in this batch (reusing initial `page` as tab 0)
        # and fire Search without per-tab blocking waits so JS timers start together.
        for idx, company in enumerate(batch):
            tab = page if idx == 0 else session.new_page(base_url)
            if idx > 0:
                extra_tabs.append(tab)
            company_tabs[company] = tab
            try:
                scraper.select_company(tab, company, wait_for_fresh_tick=False)
            except (StaleDataError, SelectorError, PriceParseError) as exc:
                setup_errors[company] = exc

        # Phase 2: Ensure initial live tick landed per healthy tab (first tab absorbs the ~3s wait
        # while sibling tabs tick concurrently in the background).
        for company in batch:
            if company in setup_errors:
                continue
            try:
                scraper.wait_for_live_tick(company_tabs[company])
            except (StaleDataError, SelectorError, PriceParseError) as exc:
                setup_errors[company] = exc

        # Phase 3: Round-robin cycles (Reading 1 across all companies -> wait -> Reading 2 -> ...).
        for reading_no in range(1, config.readings_per_company + 1):
            round_start = monotonic_fn()
            for company in batch:
                record: PriceRecord | None = None
                caught: Exception | None = setup_errors.get(company)
                if caught is None:
                    tab = company_tabs[company]
                    try:
                        if reading_no == 1:
                            record = scraper.get_price_record(
                                tab,
                                company,
                                select=False,
                                raise_on_parse_error=False,
                            )
                        else:
                            record = _capture_subsequent_reading(
                                tab,
                                company,
                                prev_record=prev_records.get(company),
                                stale_watch_seconds=config.stale_watch_seconds,
                                scraper=scraper,
                            )
                    except (StaleDataError, SelectorError, PriceParseError) as exc:
                        caught = exc

                ok = _save_reading_outcome(
                    run_id=run_id,
                    company=company,
                    reading_no=reading_no,
                    record=record,
                    exc=caught,
                    prev_records=prev_records,
                    latest_valid=latest_valid,
                    all_rows=all_rows,
                    result_store=result_store,
                )
                if ok:
                    succeeded += 1
                else:
                    failed += 1

            if reading_no < config.readings_per_company:
                elapsed = max(0.0, monotonic_fn() - round_start)
                wait_seconds = max(0.0, float(config.reading_interval_seconds) - elapsed)
                if wait_seconds > 0:
                    sleep_fn(wait_seconds)
    finally:
        for tab in extra_tabs:
            try:
                tab.close()
            except Exception:
                pass

    return all_rows, latest_valid, succeeded, failed


def run_scenario_a(
    page: Page,
    *,
    run_id: str,
    config: ScenarioAConfig,
    scraper: StockMarketScraper,
    result_store: ExcelResultStore,
    session: BrowserSession | None = None,
    base_url: str = "",
    sleep_fn: Callable[[float], None] = time.sleep,
    monotonic_fn: Callable[[], float] = time.monotonic,
) -> ScenarioAResult:
    """Discover all companies dynamically and collect ``readings_per_company`` readings each."""
    companies = scraper.get_company_names(page)

    if session is None or config.max_parallel_tabs <= 1 or len(companies) <= 1:
        all_rows, latest_valid, succeeded, failed = _run_sequential(
            page,
            companies,
            run_id=run_id,
            config=config,
            scraper=scraper,
            result_store=result_store,
            sleep_fn=sleep_fn,
        )
    else:
        batch_limit = max(1, config.max_parallel_tabs)
        all_rows = []
        latest_valid = {}
        succeeded = 0
        failed = 0
        for start_idx in range(0, len(companies), batch_limit):
            batch = companies[start_idx : start_idx + batch_limit]
            rows_b, valid_b, ok_b, fail_b = _run_parallel_batch(
                page=page,
                session=session,
                base_url=base_url,
                batch=batch,
                run_id=run_id,
                config=config,
                scraper=scraper,
                result_store=result_store,
                sleep_fn=sleep_fn,
                monotonic_fn=monotonic_fn,
            )
            all_rows.extend(rows_b)
            latest_valid.update(valid_b)
            succeeded += ok_b
            failed += fail_b

    return ScenarioAResult(
        companies_found=tuple(companies),
        readings=tuple(all_rows),
        latest_valid_by_company=latest_valid,
        readings_succeeded=succeeded,
        readings_failed=failed,
    )
