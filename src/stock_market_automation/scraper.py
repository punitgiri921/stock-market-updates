"""Reusable Playwright dropdown and stock price scraper shared by Scenarios A, B, and C (Stage 3).

Imports:
- time, dataclasses, datetime, decimal.Decimal (Python standard library): handle wait loops,
  structured ``PriceRecord`` outputs, capture timestamps, and monetary values.
- playwright.sync_api (third-party ``playwright`` library): interacts with live DOM elements.
- stock_market_automation.* (internal modules):
  - ``config_loader.normalize_company_name``: matches names despite extra spaces/periods.
  - ``exceptions``: raises ``SelectorError``, ``PriceParseError``, or ``StaleDataError``.
  - ``page_inspector``: reuses the single source of truth for verified Stage 0 selectors.
  - ``price_parser.parse_price``: validates and converts raw price strings into ``Decimal``.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from playwright.sync_api import Error as PlaywrightError, Page

from stock_market_automation.config_loader import normalize_company_name
from stock_market_automation.exceptions import PriceParseError, SelectorError, StaleDataError
from stock_market_automation.page_inspector import (
    COMPANY_HEADING_SELECTOR,
    DROPDOWN_SELECTOR,
    LAST_UPDATED_SELECTOR,
    PRICE_SELECTOR,
    SEARCH_BUTTON_SELECTOR,
)
from stock_market_automation.price_parser import parse_price


@dataclass(frozen=True)
class PriceRecord:
    """Normalized scrape output shared by Scenarios A, B, and C."""

    company: str
    displayed_company: str
    price: Decimal | None
    raw_price: str
    currency: str
    page_last_updated: str
    captured_at: str
    changed_from_previous: bool | None
    status: str
    error_message: str = ""


def _local_iso_timestamp() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


class StockMarketScraper:
    """Shared scraping logic grounded in the live challenge page's DOM."""

    def __init__(self) -> None:
        # Tracks each tab's pre-Search #CurDate text so parallel Scenario A setup can wait safely.
        self._pending_prev_ts: dict[int, str] = {}

    def get_company_names(self, page: Page) -> list[str]:
        """Discover all non-placeholder company names dynamically from ``select#country``."""
        try:
            dropdown = page.locator(DROPDOWN_SELECTOR).first
            dropdown.wait_for(state="visible")
            raw_options = page.evaluate(
                """(sel) => {
                    const el = document.querySelector(sel);
                    if (!el) return [];
                    return Array.from(el.options).map(o => ({
                        text: o.textContent.trim(),
                        value: o.value
                    }));
                }""",
                DROPDOWN_SELECTOR,
            )
        except PlaywrightError as exc:
            raise SelectorError(f"Failed to read options from '{DROPDOWN_SELECTOR}': {exc}") from exc

        companies = [
            str(opt["text"])
            for opt in raw_options
            if str(opt.get("value", "")).strip().lower() not in {"", "none"}
            and str(opt.get("text", "")).strip()
        ]
        if not companies:
            raise SelectorError(f"No selectable companies found in '{DROPDOWN_SELECTOR}'.")
        return companies

    def _resolve_option_value(self, page: Page, company_name: str) -> tuple[str, str]:
        target_norm = normalize_company_name(company_name)
        raw_options = page.evaluate(
            """(sel) => {
                const el = document.querySelector(sel);
                if (!el) return [];
                return Array.from(el.options).map(o => ({
                    text: o.textContent.trim(),
                    value: o.value
                }));
            }""",
            DROPDOWN_SELECTOR,
        )
        for opt in raw_options:
            value = str(opt.get("value", ""))
            text = str(opt.get("text", ""))
            if value.strip().lower() in {"", "none"}:
                continue
            if normalize_company_name(text) == target_norm or normalize_company_name(value) == target_norm:
                return text, value
        available = [str(o.get("text", "")) for o in raw_options if str(o.get("value", "")).lower() != "none"]
        raise SelectorError(
            f"Company {company_name!r} not found in '{DROPDOWN_SELECTOR}'. Available: {available}"
        )

    def select_company(
        self,
        page: Page,
        company_name: str,
        *,
        wait_for_fresh_tick: bool = True,
        fresh_tick_timeout_seconds: float = 6.0,
    ) -> str:
        """Select ``company_name`` in the dropdown, click Search, and wait for DOM update."""
        option_text, option_value = self._resolve_option_value(page, company_name)
        previous_ts = self.get_last_updated_time(page)
        self._pending_prev_ts[id(page)] = previous_ts

        try:
            page.select_option(DROPDOWN_SELECTOR, value=option_value)
            page.locator(SEARCH_BUTTON_SELECTOR).first.click()
        except PlaywrightError as exc:
            raise SelectorError(f"Failed to select and search {option_text!r}: {exc}") from exc

        expected_norm = normalize_company_name(option_text)
        deadline = time.monotonic() + max(fresh_tick_timeout_seconds, 2.0)
        while True:
            displayed = page.locator(COMPANY_HEADING_SELECTOR).first.inner_text().strip()
            raw_price = page.locator(PRICE_SELECTOR).first.inner_text().strip()
            if normalize_company_name(displayed) == expected_norm and raw_price:
                break
            if time.monotonic() >= deadline:
                raise SelectorError(
                    f"Timed out waiting for '#result' to update to {option_text!r} (saw {displayed!r})."
                )
            page.wait_for_timeout(150)

        if wait_for_fresh_tick:
            self.wait_for_live_tick(page, timeout_seconds=fresh_tick_timeout_seconds)

        return option_text

    def wait_for_live_tick(
        self,
        page: Page,
        *,
        timeout_seconds: float = 6.0,
    ) -> None:
        """Wait until ``#CurDate`` advances past the starter 2021 placeholder or prior timestamp."""
        previous_ts = self._pending_prev_ts.pop(id(page), "")
        current_ts = self.get_last_updated_time(page)
        if (previous_ts and current_ts == previous_ts) or "2021" in current_ts:
            # GetSelectedValue() updates #result and #cnt immediately, while #CurDate
            # retains its starter/previous value until the 3s setInterval ticks.
            self.wait_for_update(
                page,
                previous_price=page.locator(PRICE_SELECTOR).first.inner_text().strip(),
                previous_timestamp=current_ts,
                timeout_seconds=timeout_seconds,
            )

    def get_stock_price(self, page: Page) -> tuple[Decimal, str, str]:
        """Read and validate the displayed stock price from ``#cnt``."""
        try:
            loc = page.locator(PRICE_SELECTOR).first
            if loc.count() == 0:
                raise SelectorError(f"Price element '{PRICE_SELECTOR}' not found.")
            raw_price = loc.inner_text().strip()
        except PlaywrightError as exc:
            raise SelectorError(f"Failed to read price from '{PRICE_SELECTOR}': {exc}") from exc

        parsed = parse_price(raw_price, default_currency="USD")
        return parsed.amount, parsed.raw_text, parsed.currency

    def get_last_updated_time(self, page: Page) -> str:
        """Read the displayed Last Updated timestamp from ``#CurDate``."""
        try:
            loc = page.locator(LAST_UPDATED_SELECTOR).first
            if loc.count() == 0:
                raise SelectorError(f"Timestamp element '{LAST_UPDATED_SELECTOR}' not found.")
            text = loc.inner_text().strip()
        except PlaywrightError as exc:
            raise SelectorError(f"Failed to read timestamp from '{LAST_UPDATED_SELECTOR}': {exc}") from exc

        if not text:
            raise SelectorError(f"Timestamp element '{LAST_UPDATED_SELECTOR}' is empty.")
        return text

    def wait_for_update(
        self,
        page: Page,
        *,
        previous_price: str,
        previous_timestamp: str,
        timeout_seconds: float = 30.0,
        poll_ms: int = 250,
    ) -> tuple[str, str]:
        """Wait until either ``#cnt`` or ``#CurDate`` changes, or raise ``StaleDataError``."""
        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            cur_price = page.locator(PRICE_SELECTOR).first.inner_text().strip()
            cur_ts = page.locator(LAST_UPDATED_SELECTOR).first.inner_text().strip()
            if cur_price != previous_price or cur_ts != previous_timestamp:
                return cur_price, cur_ts
            page.wait_for_timeout(poll_ms)

        raise StaleDataError(
            f"Price and timestamp did not change within {timeout_seconds:.0f}s "
            f"(price={previous_price!r}, timestamp={previous_timestamp!r})."
        )

    def get_price_record(
        self,
        page: Page,
        company_name: str,
        *,
        select: bool = True,
        wait_for_fresh_tick: bool = True,
        previous_price: Decimal | None = None,
        previous_timestamp: str | None = None,
        raise_on_parse_error: bool = False,
    ) -> PriceRecord:
        """Capture a complete validated ``PriceRecord`` for ``company_name``."""
        canonical_name = company_name
        if select:
            canonical_name = self.select_company(
                page,
                company_name,
                wait_for_fresh_tick=wait_for_fresh_tick,
            )

        displayed_company = page.locator(COMPANY_HEADING_SELECTOR).first.inner_text().strip()
        captured_at = _local_iso_timestamp()
        page_ts = self.get_last_updated_time(page)

        try:
            raw_price = page.locator(PRICE_SELECTOR).first.inner_text().strip()
            parsed = parse_price(raw_price, default_currency="USD")
        except PriceParseError as exc:
            if raise_on_parse_error:
                raise
            return PriceRecord(
                company=canonical_name,
                displayed_company=displayed_company,
                price=None,
                raw_price=locals().get("raw_price", ""),
                currency="USD",
                page_last_updated=page_ts,
                captured_at=captured_at,
                changed_from_previous=None,
                status="PRICE_ERROR",
                error_message=str(exc),
            )

        changed: bool | None = None
        if previous_price is not None or previous_timestamp is not None:
            changed = (parsed.amount != previous_price) or (page_ts != previous_timestamp)

        return PriceRecord(
            company=canonical_name,
            displayed_company=displayed_company,
            price=parsed.amount,
            raw_price=parsed.raw_text,
            currency=parsed.currency,
            page_last_updated=page_ts,
            captured_at=captured_at,
            changed_from_previous=changed,
            status="OK",
        )
