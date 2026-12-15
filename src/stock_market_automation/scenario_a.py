"""Scenario A: Collect multiple refreshed price readings for every discovered company (Stage 5).

Imports:
- time, collections.abc, dataclasses, datetime (Python standard library): interval waits,
  summary structures, and local capture timestamps.
- playwright.sync_api.Page (third-party ``playwright`` library): active browser tab handle.
- stock_market_automation.* (internal modules):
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

from playwright.sync_api import Page

from stock_market_automation.config_loader import ScenarioAConfig, normalize_company_name
from stock_market_automation.exceptions import PriceParseError, SelectorError, StaleDataError
from stock_market_automation.excel_handler import ExcelResultStore, PriceReadingRow
from stock_market_automation.scraper import PriceRecord, StockMarketScraper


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


def run_scenario_a(
    page: Page,
    *,
    run_id: str,
    config: ScenarioAConfig,
    scraper: StockMarketScraper,
    result_store: ExcelResultStore,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> ScenarioAResult:
    """Discover all companies dynamically and collect ``readings_per_company`` readings each."""
    companies = scraper.get_company_names(page)
    all_rows: list[PriceReadingRow] = []
    latest_valid: dict[str, PriceRecord] = {}
    succeeded = 0
    failed = 0

    for company in companies:
        prev_record: PriceRecord | None = None

        for reading_no in range(1, config.readings_per_company + 1):
            row: PriceReadingRow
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
                    if prev_record is not None and prev_record.status == "OK":
                        scraper.wait_for_update(
                            page,
                            previous_price=prev_record.raw_price,
                            previous_timestamp=prev_record.page_last_updated,
                            timeout_seconds=float(config.stale_watch_seconds),
                        )
                    record = scraper.get_price_record(
                        page,
                        company,
                        select=False,
                        previous_price=prev_record.price if prev_record else None,
                        previous_timestamp=prev_record.page_last_updated if prev_record else None,
                        raise_on_parse_error=False,
                    )

                if record.status == "OK" and record.price is not None:
                    succeeded += 1
                    latest_valid[normalize_company_name(company)] = record
                else:
                    failed += 1

                prev_record = record
                row = PriceReadingRow(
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

            except StaleDataError as exc:
                failed += 1
                row = PriceReadingRow(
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
            except (SelectorError, PriceParseError) as exc:
                failed += 1
                row = PriceReadingRow(
                    run_id=run_id,
                    scenario="A",
                    company=company,
                    reading_no=reading_no,
                    price=None,
                    currency="USD",
                    page_last_updated="",
                    captured_at=_local_iso_timestamp(),
                    status="SELECTOR_ERROR" if isinstance(exc, SelectorError) else "PRICE_ERROR",
                    error_message=str(exc),
                )

            result_store.append_price_reading(row)
            all_rows.append(row)

    return ScenarioAResult(
        companies_found=tuple(companies),
        readings=tuple(all_rows),
        latest_valid_by_company=latest_valid,
        readings_succeeded=succeeded,
        readings_failed=failed,
    )
