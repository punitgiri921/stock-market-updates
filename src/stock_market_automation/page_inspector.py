"""Live page control discovery and diagnostic inspection (Stage 2).

Imports:
- dataclasses, datetime, pathlib.Path (Python standard library): hold discovered page
  metadata and save diagnostic inspection screenshots.
- playwright.sync_api (third-party ``playwright`` library): checks visibility of DOM controls
  and reads live ``select#country`` options via ``page.evaluate``.
- stock_market_automation.exceptions.SelectorError (internal module): raised if any expected
  control (dropdown, search button, price, or timestamp) is missing on the page.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError, Page

from stock_market_automation.exceptions import SelectorError

DROPDOWN_SELECTOR = "select#country"
SEARCH_BUTTON_SELECTOR = ".navbar2 input[type='image']"
COMPANY_HEADING_SELECTOR = "#result"
PRICE_SELECTOR = "#cnt"
LAST_UPDATED_SELECTOR = "#CurDate"


@dataclass(frozen=True)
class DropdownOption:
    """Represents a single option discovered in ``select#country``."""

    index: int
    text: str
    value: str
    is_placeholder: bool


@dataclass(frozen=True)
class PageInspectionResult:
    """Structured snapshot of controls and values discovered on the challenge page."""

    url: str
    title: str
    inspected_at: str
    dropdown_selector: str
    search_button_selector: str
    search_button_visible: bool
    company_heading_selector: str
    price_selector: str
    last_updated_selector: str
    displayed_company: str
    displayed_price: str
    displayed_last_updated: str
    options: tuple[DropdownOption, ...]
    screenshot_path: Path | None = None

    @property
    def companies(self) -> tuple[DropdownOption, ...]:
        """Return only non-placeholder company options."""
        return tuple(opt for opt in self.options if not opt.is_placeholder)


def _require_visible(page: Page, selector: str, label: str) -> None:
    try:
        loc = page.locator(selector).first
        if loc.count() == 0 or not loc.is_visible():
            raise SelectorError(f"Expected {label} control not visible at selector '{selector}'")
    except SelectorError:
        raise
    except PlaywrightError as exc:
        raise SelectorError(f"Error locating {label} ('{selector}'): {exc}") from exc


def inspect_page(
    page: Page,
    *,
    screenshots_dir: Path | str | None = Path("screenshots"),
    screenshot_label: str = "inspect",
) -> PageInspectionResult:
    """Inspect live challenge page controls, dropdown options, and displayed fields."""
    _require_visible(page, DROPDOWN_SELECTOR, "company dropdown")
    _require_visible(page, SEARCH_BUTTON_SELECTOR, "search button")
    _require_visible(page, COMPANY_HEADING_SELECTOR, "company heading")
    _require_visible(page, PRICE_SELECTOR, "price field")
    _require_visible(page, LAST_UPDATED_SELECTOR, "last-updated timestamp")

    raw_options = page.evaluate(
        """(sel) => {
            const el = document.querySelector(sel);
            if (!el) return [];
            return Array.from(el.options).map((opt, idx) => ({
                index: idx,
                text: opt.textContent.trim(),
                value: opt.value
            }));
        }""",
        DROPDOWN_SELECTOR,
    )
    if not raw_options:
        raise SelectorError(f"No options found inside '{DROPDOWN_SELECTOR}'")

    options = tuple(
        DropdownOption(
            index=int(item["index"]),
            text=str(item["text"]),
            value=str(item["value"]),
            is_placeholder=(str(item["value"]).strip().lower() in {"", "none"}),
        )
        for item in raw_options
    )

    displayed_company = page.locator(COMPANY_HEADING_SELECTOR).first.inner_text().strip()
    displayed_price = page.locator(PRICE_SELECTOR).first.inner_text().strip()
    displayed_last_updated = page.locator(LAST_UPDATED_SELECTOR).first.inner_text().strip()

    screenshot_path: Path | None = None
    if screenshots_dir is not None:
        out_dir = Path(screenshots_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        screenshot_path = out_dir / f"{screenshot_label}_{stamp}.png"
        page.screenshot(path=str(screenshot_path), full_page=True)

    return PageInspectionResult(
        url=page.url,
        title=page.title(),
        inspected_at=datetime.now(timezone.utc).isoformat(),
        dropdown_selector=DROPDOWN_SELECTOR,
        search_button_selector=SEARCH_BUTTON_SELECTOR,
        search_button_visible=True,
        company_heading_selector=COMPANY_HEADING_SELECTOR,
        price_selector=PRICE_SELECTOR,
        last_updated_selector=LAST_UPDATED_SELECTOR,
        displayed_company=displayed_company,
        displayed_price=displayed_price,
        displayed_last_updated=displayed_last_updated,
        options=options,
        screenshot_path=screenshot_path,
    )


def format_inspection_report(result: PageInspectionResult) -> str:
    """Format a human-readable summary of discovered controls and companies."""
    lines = [
        f"Page Title          : {result.title}",
        f"URL                 : {result.url}",
        f"Inspected At (UTC)  : {result.inspected_at}",
        f"Dropdown Selector   : {result.dropdown_selector}",
        f"Search Trigger      : {result.search_button_selector} (visible={result.search_button_visible})",
        f"Displayed Company   : {result.displayed_company} ({result.company_heading_selector})",
        f"Displayed Price     : {result.displayed_price} ({result.price_selector})",
        f"Last Updated        : {result.displayed_last_updated} ({result.last_updated_selector})",
        f"Companies Found ({len(result.companies)}):",
    ]
    for opt in result.options:
        tag = "placeholder" if opt.is_placeholder else "company"
        lines.append(f"  [{opt.index}] ({tag}) text={opt.text!r} value={opt.value!r}")
    if result.screenshot_path is not None:
        lines.append(f"Diagnostic Screenshot: {result.screenshot_path}")
    return "\n".join(lines)
