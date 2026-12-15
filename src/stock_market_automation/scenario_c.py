"""Scenario C: Compare scraped prices against ExpectedPrices workbook (Stage 7).

Imports:
- dataclasses, decimal (Python standard library): structured decision summaries and exact
  ``Decimal`` difference/percentage calculations.
- playwright.sync_api.Page (third-party ``playwright`` library): used when Scenario C runs standalone.
- stock_market_automation.* (internal modules):
  - ``config_loader``: decision labels (BUY/SELL/HOLD) and normalized company matching.
  - ``excel_handler``: loads ``ExpectedPrices``, auto-registers ``UNMATCHED`` placeholders,
    and saves rows into the ``Decisions`` worksheet.
  - ``scraper.StockMarketScraper``: captures fresh prices if Scenario C is run without Scenario A.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from playwright.sync_api import Page

from stock_market_automation.config_loader import ScenarioCConfig, normalize_company_name
from stock_market_automation.excel_handler import (
    DecisionRow,
    ExcelResultStore,
    PriceReadingRow,
    read_expected_prices,
    register_unmatched_company,
)
from stock_market_automation.scraper import PriceRecord, StockMarketScraper


@dataclass(frozen=True)
class ScenarioCResult:
    """Summary of decisions evaluated in Scenario C."""

    decisions: tuple[DecisionRow, ...]
    matched_count: int
    unmatched_count: int
    auto_registered_count: int
    error_count: int


def evaluate_price_decision(
    actual_price: Decimal,
    expected_price: Decimal,
    config: ScenarioCConfig,
) -> tuple[str, Decimal, Decimal]:
    """Compare ``actual_price`` vs ``expected_price`` using exact ``Decimal`` rules.

    Returns ``(decision, difference, difference_pct)``.
    Note: Challenge demonstration rule only — not financial advice.
    """
    difference = (actual_price - expected_price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    difference_pct = ((actual_price - expected_price) / expected_price * Decimal("100")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    if actual_price < expected_price:
        decision = config.below_expected_decision
    elif actual_price > expected_price:
        decision = config.above_expected_decision
    else:
        decision = config.equal_decision

    return decision, difference, difference_pct


def _scrape_latest_per_company(
    page: Page,
    *,
    run_id: str,
    scraper: StockMarketScraper,
    result_store: ExcelResultStore,
) -> list[PriceRecord]:
    companies = scraper.get_company_names(page)
    records: list[PriceRecord] = []
    for idx, company in enumerate(companies, start=1):
        rec = scraper.get_price_record(
            page,
            company,
            select=True,
            wait_for_fresh_tick=True,
            raise_on_parse_error=False,
        )
        result_store.append_price_reading(
            PriceReadingRow(
                run_id=run_id,
                scenario="C",
                company=rec.company,
                reading_no=idx,
                price=rec.price,
                currency=rec.currency,
                page_last_updated=rec.page_last_updated,
                captured_at=rec.captured_at,
                status=rec.status,
                error_message=rec.error_message,
            )
        )
        records.append(rec)
    return records


def run_scenario_c(
    page: Page | None,
    *,
    run_id: str,
    config: ScenarioCConfig,
    scraper: StockMarketScraper,
    result_store: ExcelResultStore,
    latest_records: dict[str, PriceRecord] | None = None,
) -> ScenarioCResult:
    """Evaluate latest valid price per company against ``config.expected_prices_file``."""
    loaded = read_expected_prices(config.expected_prices_file, worksheet=config.worksheet)

    if latest_records:
        records_to_evaluate = list(latest_records.values())
    else:
        if page is None:
            raise ValueError("Scenario C requires either 'latest_records' or an open browser page.")
        records_to_evaluate = _scrape_latest_per_company(
            page,
            run_id=run_id,
            scraper=scraper,
            result_store=result_store,
        )

    decisions: list[DecisionRow] = []
    matched = 0
    unmatched = 0
    auto_registered = 0
    errors = 0

    for rec in records_to_evaluate:
        if rec.status != "OK" or rec.price is None:
            errors += 1
            row = DecisionRow(
                run_id=run_id,
                company=rec.company,
                actual_price=None,
                expected_price=None,
                difference=None,
                difference_pct=None,
                decision="UNAVAILABLE",
                page_last_updated=rec.page_last_updated,
                captured_at=rec.captured_at,
                status=rec.status,
            )
            result_store.append_decision(row)
            decisions.append(row)
            continue

        norm_key = normalize_company_name(rec.company)
        expected_entry = loaded.active_by_key.get(norm_key)

        if expected_entry is None:
            unmatched += 1
            if config.auto_register_unmatched:
                added = register_unmatched_company(
                    config.expected_prices_file,
                    worksheet=config.worksheet,
                    company_name=rec.company,
                    currency=rec.currency,
                )
                if added:
                    auto_registered += 1
            row = DecisionRow(
                run_id=run_id,
                company=rec.company,
                actual_price=rec.price,
                expected_price=None,
                difference=None,
                difference_pct=None,
                decision="UNMATCHED",
                page_last_updated=rec.page_last_updated,
                captured_at=rec.captured_at,
                status="UNMATCHED",
            )
            result_store.append_decision(row)
            decisions.append(row)
            continue

        if rec.currency.upper() != expected_entry.currency.upper():
            errors += 1
            row = DecisionRow(
                run_id=run_id,
                company=rec.company,
                actual_price=rec.price,
                expected_price=expected_entry.expected_price,
                difference=None,
                difference_pct=None,
                decision="UNMATCHED",
                page_last_updated=rec.page_last_updated,
                captured_at=rec.captured_at,
                status=f"CURRENCY_MISMATCH ({rec.currency} vs {expected_entry.currency})",
            )
            result_store.append_decision(row)
            decisions.append(row)
            continue

        matched += 1
        decision, diff, diff_pct = evaluate_price_decision(
            rec.price,
            expected_entry.expected_price,
            config,
        )
        row = DecisionRow(
            run_id=run_id,
            company=rec.company,
            actual_price=rec.price,
            expected_price=expected_entry.expected_price,
            difference=diff,
            difference_pct=diff_pct,
            decision=decision,
            page_last_updated=rec.page_last_updated,
            captured_at=rec.captured_at,
            status="OK",
        )
        result_store.append_decision(row)
        decisions.append(row)

    return ScenarioCResult(
        decisions=tuple(decisions),
        matched_count=matched,
        unmatched_count=unmatched,
        auto_registered_count=auto_registered,
        error_count=errors,
    )
