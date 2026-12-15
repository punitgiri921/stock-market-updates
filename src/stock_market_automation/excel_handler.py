"""Excel input/output handling for ExpectedPrices and results workbook (Stage 4).

Imports:
- dataclasses, decimal.Decimal, pathlib.Path, typing (Python standard library): typed row
  structures, exact money values, and filesystem paths.
- openpyxl (third-party ``openpyxl`` library): reads ``ExpectedPrices`` and creates/appends
  ``.xlsx`` worksheets (``PriceReadings``, ``Alerts``, ``Decisions``, ``RunSummary``).
- stock_market_automation.* (internal modules):
  - ``config_loader.normalize_company_name``: joins Excel rows despite spacing/period differences.
  - ``exceptions.ExcelIOError``: surfaces locked workbooks or malformed sheets clearly.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font
from openpyxl.utils.exceptions import InvalidFileException

from stock_market_automation.config_loader import normalize_company_name
from stock_market_automation.exceptions import ExcelIOError

EXPECTED_PRICES_HEADERS = ("Company", "ExpectedPrice", "Currency", "Active", "Notes")

OUTPUT_SHEETS: dict[str, tuple[str, ...]] = {
    "PriceReadings": (
        "RunID",
        "Scenario",
        "Company",
        "ReadingNo",
        "Price",
        "Currency",
        "PageLastUpdated",
        "CapturedAt",
        "Status",
        "ErrorMessage",
    ),
    "Alerts": (
        "RunID",
        "Company",
        "Price",
        "Threshold",
        "AlertType",
        "PageLastUpdated",
        "CapturedAt",
        "DeliveryStatus",
        "Message",
    ),
    "Decisions": (
        "RunID",
        "Company",
        "ActualPrice",
        "ExpectedPrice",
        "Difference",
        "DifferencePct",
        "Decision",
        "PageLastUpdated",
        "CapturedAt",
        "Status",
    ),
    "RunSummary": (
        "RunID",
        "StartedAt",
        "EndedAt",
        "Scenario",
        "CompaniesFound",
        "ReadingsSucceeded",
        "ReadingsFailed",
        "AlertsTriggered",
        "DecisionsCreated",
        "OverallStatus",
    ),
}

SAMPLE_EXPECTED_PRICES: tuple[tuple[str, Decimal, str, bool, str], ...] = (
    (
        "Exenon UI Pharma",
        Decimal("75.00"),
        "USD",
        True,
        "Illustrative sample price only — replace with approved target",
    ),
    (
        "WEX Academy Inc.",
        Decimal("50.00"),
        "USD",
        True,
        "Illustrative sample price only — replace with approved target",
    ),
    (
        "Exxon RPA Corp.",
        Decimal("80.00"),
        "USD",
        True,
        "Illustrative sample price only — replace with approved target",
    ),
)


@dataclass(frozen=True)
class ExpectedPriceEntry:
    """Validated expected-price row from the input workbook."""

    company: str
    normalized_key: str
    expected_price: Decimal
    currency: str
    active: bool
    notes: str = ""


@dataclass(frozen=True)
class ExpectedPricesLoadResult:
    """Loaded active expected-price entries and all known normalized keys."""

    active_by_key: dict[str, ExpectedPriceEntry]
    all_keys: set[str]


@dataclass(frozen=True)
class PriceReadingRow:
    run_id: str
    scenario: str
    company: str
    reading_no: int
    price: Decimal | None
    currency: str
    page_last_updated: str
    captured_at: str
    status: str
    error_message: str = ""


@dataclass(frozen=True)
class AlertEventRow:
    run_id: str
    company: str
    price: Decimal
    threshold: Decimal
    alert_type: str
    page_last_updated: str
    captured_at: str
    delivery_status: str
    message: str


@dataclass(frozen=True)
class DecisionRow:
    run_id: str
    company: str
    actual_price: Decimal | None
    expected_price: Decimal | None
    difference: Decimal | None
    difference_pct: Decimal | None
    decision: str
    page_last_updated: str
    captured_at: str
    status: str


@dataclass(frozen=True)
class RunSummaryRow:
    run_id: str
    started_at: str
    ended_at: str
    scenario: str
    companies_found: int
    readings_succeeded: int
    readings_failed: int
    alerts_triggered: int
    decisions_created: int
    overall_status: str


def _parse_bool_cell(value: Any, row_idx: int) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)) and value in (0, 1):
        return bool(value)
    text = str(value or "").strip().lower()
    if text in {"true", "yes", "1", "y"}:
        return True
    if text in {"false", "no", "0", "n", ""}:
        return False
    raise ExcelIOError(f"Invalid Active boolean value {value!r} on row {row_idx}.")


def _parse_expected_decimal(value: Any, row_idx: int, company: str) -> Decimal:
    if value is None or str(value).strip() == "":
        raise ExcelIOError(
            f"Missing ExpectedPrice for active company {company!r} on row {row_idx}."
        )
    try:
        dec = Decimal(str(value).replace("$", "").replace(",", "").strip())
    except InvalidOperation as exc:
        raise ExcelIOError(
            f"Invalid ExpectedPrice {value!r} for company {company!r} on row {row_idx}."
        ) from exc
    if not dec.is_finite() or dec <= Decimal("0"):
        raise ExcelIOError(
            f"ExpectedPrice must be > 0 for company {company!r} on row {row_idx}, got {dec}."
        )
    return dec


def _save_workbook_safe(workbook: Workbook, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        workbook.save(path)
    except PermissionError as exc:
        raise ExcelIOError(
            f"Cannot save workbook '{path}' because it is locked or open in Excel. "
            "Close the file and retry."
        ) from exc
    except OSError as exc:
        raise ExcelIOError(f"Failed saving workbook '{path}': {exc}") from exc


def _load_workbook_safe(path: Path) -> Workbook:
    try:
        return load_workbook(path)
    except PermissionError as exc:
        raise ExcelIOError(
            f"Cannot open workbook '{path}' because it is locked or open in Excel."
        ) from exc
    except (InvalidFileException, OSError) as exc:
        raise ExcelIOError(f"Failed reading workbook '{path}': {exc}") from exc


def create_expected_prices_template(
    path: str | Path,
    *,
    worksheet: str = "ExpectedPrices",
    overwrite: bool = False,
) -> Path:
    """Create an ExpectedPrices Excel workbook with illustrative sample rows."""
    target = Path(path)
    if target.exists() and not overwrite:
        return target

    wb = Workbook()
    ws = wb.active
    ws.title = worksheet
    ws.append(list(EXPECTED_PRICES_HEADERS))
    for cell in ws[1]:
        cell.font = Font(bold=True)
    ws.freeze_panes = "A2"

    for company, price, currency, active, notes in SAMPLE_EXPECTED_PRICES:
        ws.append([company, price, currency, active, notes])

    _save_workbook_safe(wb, target)
    return target


def read_expected_prices(
    path: str | Path,
    worksheet: str = "ExpectedPrices",
) -> ExpectedPricesLoadResult:
    """Load and validate expected prices from ``path`` / ``worksheet``."""
    target = Path(path)
    if not target.is_file():
        raise ExcelIOError(f"Expected-prices workbook not found: '{target}'")

    wb = _load_workbook_safe(target)
    try:
        if worksheet not in wb.sheetnames:
            raise ExcelIOError(
                f"Worksheet '{worksheet}' not found in '{target}'. Available: {wb.sheetnames}"
            )
        ws = wb[worksheet]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            raise ExcelIOError(f"Worksheet '{worksheet}' in '{target}' is empty.")

        headers = [str(col).strip() if col is not None else "" for col in rows[0]]
        required = ("Company", "ExpectedPrice", "Currency", "Active")
        missing = [col for col in required if col not in headers]
        if missing:
            raise ExcelIOError(
                f"Worksheet '{worksheet}' is missing required columns {missing}. Found: {headers}"
            )

        idx = {name: headers.index(name) for name in headers if name}
        active_by_key: dict[str, ExpectedPriceEntry] = {}
        all_keys: set[str] = set()

        for row_num, row in enumerate(rows[1:], start=2):
            if row is None or all(cell is None or str(cell).strip() == "" for cell in row):
                continue

            raw_company = row[idx["Company"]] if idx["Company"] < len(row) else None
            company = str(raw_company or "").strip()
            if not company:
                raise ExcelIOError(f"Blank Company name on row {row_num} of '{worksheet}'.")

            key = normalize_company_name(company)
            if key in all_keys:
                raise ExcelIOError(
                    f"Duplicate company entry {company!r} (normalized key {key!r}) on row {row_num}."
                )
            all_keys.add(key)

            raw_active = row[idx["Active"]] if idx["Active"] < len(row) else True
            active = _parse_bool_cell(raw_active, row_num)
            raw_currency = row[idx["Currency"]] if idx["Currency"] < len(row) else "USD"
            currency = str(raw_currency or "USD").strip().upper() or "USD"
            notes = ""
            if "Notes" in idx and idx["Notes"] < len(row) and row[idx["Notes"]] is not None:
                notes = str(row[idx["Notes"]]).strip()

            if not active:
                continue

            raw_price = row[idx["ExpectedPrice"]] if idx["ExpectedPrice"] < len(row) else None
            expected_price = _parse_expected_decimal(raw_price, row_num, company)
            active_by_key[key] = ExpectedPriceEntry(
                company=company,
                normalized_key=key,
                expected_price=expected_price,
                currency=currency,
                active=True,
                notes=notes,
            )

        return ExpectedPricesLoadResult(active_by_key=active_by_key, all_keys=all_keys)
    finally:
        wb.close()


def register_unmatched_company(
    path: str | Path,
    *,
    worksheet: str = "ExpectedPrices",
    company_name: str,
    currency: str = "USD",
) -> bool:
    """Append an ``Active=FALSE`` placeholder row for a newly discovered company if absent."""
    target = Path(path)
    if not target.is_file():
        raise ExcelIOError(f"Expected-prices workbook not found: '{target}'")

    loaded = read_expected_prices(target, worksheet=worksheet)
    norm_key = normalize_company_name(company_name)
    if norm_key in loaded.all_keys:
        return False

    wb = _load_workbook_safe(target)
    try:
        ws = wb[worksheet]
        headers = [str(cell.value).strip() if cell.value is not None else "" for cell in ws[1]]
        row_values: list[Any] = []
        for col in headers:
            if col == "Company":
                row_values.append(company_name)
            elif col == "ExpectedPrice":
                row_values.append(None)
            elif col == "Currency":
                row_values.append(currency)
            elif col == "Active":
                row_values.append(False)
            elif col == "Notes":
                row_values.append("Auto-discovered; set ExpectedPrice and change Active to TRUE")
            else:
                row_values.append(None)
        ws.append(row_values)
        _save_workbook_safe(wb, target)
        return True
    finally:
        wb.close()


class ExcelResultStore:
    """Safe, incremental multi-sheet Excel writer for Stock Market Automation."""

    def __init__(self, workbook_path: str | Path) -> None:
        self.workbook_path = Path(workbook_path)

    def ensure_workbook(self) -> None:
        """Create output workbook or ensure all 4 expected worksheets exist."""
        if self.workbook_path.exists():
            wb = _load_workbook_safe(self.workbook_path)
            modified = False
        else:
            wb = Workbook()
            first_sheet = wb.active
            first_name = next(iter(OUTPUT_SHEETS))
            first_sheet.title = first_name
            first_sheet.append(list(OUTPUT_SHEETS[first_name]))
            for cell in first_sheet[1]:
                cell.font = Font(bold=True)
            first_sheet.freeze_panes = "A2"
            modified = True

        try:
            for sheet_name, headers in OUTPUT_SHEETS.items():
                if sheet_name not in wb.sheetnames:
                    ws = wb.create_sheet(title=sheet_name)
                    ws.append(list(headers))
                    for cell in ws[1]:
                        cell.font = Font(bold=True)
                    ws.freeze_panes = "A2"
                    modified = True
            if modified:
                _save_workbook_safe(wb, self.workbook_path)
        finally:
            wb.close()

    def _append_row(self, sheet_name: str, row: list[Any]) -> None:
        self.ensure_workbook()
        wb = _load_workbook_safe(self.workbook_path)
        try:
            ws = wb[sheet_name]
            ws.append(row)
            _save_workbook_safe(wb, self.workbook_path)
        finally:
            wb.close()

    def append_price_reading(self, row: PriceReadingRow) -> None:
        """Append one row to the ``PriceReadings`` worksheet."""
        self._append_row(
            "PriceReadings",
            [
                row.run_id,
                row.scenario,
                row.company,
                row.reading_no,
                row.price,
                row.currency,
                row.page_last_updated,
                row.captured_at,
                row.status,
                row.error_message,
            ],
        )

    def append_alert_event(self, row: AlertEventRow) -> None:
        """Append one row to the ``Alerts`` worksheet."""
        self._append_row(
            "Alerts",
            [
                row.run_id,
                row.company,
                row.price,
                row.threshold,
                row.alert_type,
                row.page_last_updated,
                row.captured_at,
                row.delivery_status,
                row.message,
            ],
        )

    def append_decision(self, row: DecisionRow) -> None:
        """Append one row to the ``Decisions`` worksheet."""
        self._append_row(
            "Decisions",
            [
                row.run_id,
                row.company,
                row.actual_price,
                row.expected_price,
                row.difference,
                row.difference_pct,
                row.decision,
                row.page_last_updated,
                row.captured_at,
                row.status,
            ],
        )

    def append_run_summary(self, row: RunSummaryRow) -> None:
        """Append one row to the ``RunSummary`` worksheet."""
        self._append_row(
            "RunSummary",
            [
                row.run_id,
                row.started_at,
                row.ended_at,
                row.scenario,
                row.companies_found,
                row.readings_succeeded,
                row.readings_failed,
                row.alerts_triggered,
                row.decisions_created,
                row.overall_status,
            ],
        )
