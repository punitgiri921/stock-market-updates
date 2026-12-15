"""Strict monetary price and page timestamp parsing (Stage 3).

Imports:
- re, dataclasses, datetime, decimal.Decimal (Python standard library): validate single-number
  dollar text with regex, convert to exact base-10 ``Decimal`` (avoiding float rounding drift),
  and parse displayed clock strings.
- stock_market_automation.exceptions.PriceParseError (internal module): raised on blank,
  ``NaN``, negative, or ambiguous text so bad data never triggers false alerts or decisions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal, InvalidOperation

from stock_market_automation.exceptions import PriceParseError

_VALID_NUMBER_RE = re.compile(r"^(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?$")


@dataclass(frozen=True)
class ParsedPrice:
    """Validated monetary value parsed from displayed page text."""

    amount: Decimal
    currency: str
    raw_text: str


def parse_price(raw_text: str, default_currency: str = "USD") -> ParsedPrice:
    """Parse a displayed stock price into a finite non-negative ``Decimal``.

    Rejects empty strings, ``NaN``, ``Infinity``, negative numbers, percentages,
    and ambiguous multi-number text such as ``'0.28 0.41%'``.
    """
    if raw_text is None:
        raise PriceParseError("Displayed price is None.")

    cleaned = str(raw_text).strip()
    if not cleaned:
        raise PriceParseError("Displayed price is blank.")

    currency = default_currency
    working = cleaned
    if "$" in working:
        currency = "USD"
        working = working.replace("$", "").strip()
    elif working.upper().startswith("USD"):
        currency = "USD"
        working = working[3:].strip()
    elif working.upper().endswith("USD"):
        currency = "USD"
        working = working[:-3].strip()

    if not _VALID_NUMBER_RE.fullmatch(working):
        raise PriceParseError(f"Invalid or ambiguous displayed price format: {raw_text!r}")

    normalized_num = working.replace(",", "")
    try:
        amount = Decimal(normalized_num)
    except InvalidOperation as exc:
        raise PriceParseError(f"Could not convert price {raw_text!r} to Decimal: {exc}") from exc

    if not amount.is_finite() or amount < Decimal("0"):
        raise PriceParseError(f"Non-finite or negative price rejected: {raw_text!r}")

    return ParsedPrice(amount=amount, currency=currency, raw_text=cleaned)


def parse_page_timestamp(raw_text: str) -> datetime | None:
    """Best-effort parser for the challenge page's ``#CurDate`` display string.

    Observed format on the live site: ``'Dec 16, 2026 3:17:31 AM EST'``.
    Returns ``None`` if the site changes format so callers can still preserve raw text.
    """
    cleaned = str(raw_text or "").strip()
    if not cleaned:
        return None
    without_tz = re.sub(r"\s+[A-Z]{2,5}$", "", cleaned)
    for fmt in ("%b %d, %Y %I:%M:%S %p", "%b %d, %Y %H:%M:%S"):
        try:
            return datetime.strptime(without_tz, fmt)
        except ValueError:
            continue
    return None
