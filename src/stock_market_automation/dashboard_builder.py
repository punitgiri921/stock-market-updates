"""Static Option A Live Web Dashboard generator from stock_market_results.xlsx (Stage 10).

Imports:
- html, datetime, pathlib.Path, typing (Python standard library): safe HTML escaping,
  UTC/local timestamp display, file I/O, and typed dictionary mappings.
- openpyxl.load_workbook (third-party openpyxl): reads completed output sheets
  (PriceReadings, Alerts, Decisions, RunSummary) directly from the persisted workbook.
- stock_market_automation.* (internal modules): reuses OUTPUT_SHEETS schema keys and
  surfaces missing/locked workbooks via ExcelIOError.
"""

from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException

from stock_market_automation.exceptions import ExcelIOError
from stock_market_automation.excel_handler import OUTPUT_SHEETS


def _esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def _read_sheet_dicts(wb: Any, sheet_name: str) -> list[dict[str, Any]]:
    """Read rows from a worksheet into dicts keyed by header row."""
    if sheet_name not in wb.sheetnames:
        return []
    ws = wb[sheet_name]
    rows_iter = ws.iter_rows(values_only=True)
    header_row = next(rows_iter, None)
    if not header_row:
        return []
    headers = [str(h) if h is not None else "" for h in header_row]
    records: list[dict[str, Any]] = []
    for row in rows_iter:
        if row is None or all(cell is None for cell in row):
            continue
        records.append({headers[i]: row[i] if i < len(row) else None for i in range(len(headers))})
    return records


def _badge_html(text: Any) -> str:
    raw = "" if text is None else str(text).strip()
    upper = raw.upper()
    cls = "badge-neutral"
    if upper in {"BUY", "OK", "SUCCESS", "SNS_PUBLISHED", "LOCAL_LOGGED"}:
        cls = "badge-green"
    elif upper in {"SELL", "CROSSING_BELOW", "THRESHOLD_BELOW"} or upper.startswith("FAILED"):
        cls = "badge-red"
    elif upper in {"HOLD", "RECOVERY", "COMPLETED_WITH_WARNINGS", "UNMATCHED", "INTERRUPTED"}:
        cls = "badge-amber"
    return f'<span class="badge {cls}">{_esc(raw)}</span>'


def _render_table(headers: list[str], rows: list[dict[str, Any]], empty_text: str) -> str:
    if not rows:
        return f'<p class="empty-msg">{_esc(empty_text)}</p>'
    th_cells = "".join(f"<th>{_esc(h)}</th>" for h in headers)
    badge_cols = {"Status", "Decision", "AlertType", "DeliveryStatus", "OverallStatus"}
    body_rows: list[str] = []
    for row in rows:
        tds: list[str] = []
        for col in headers:
            val = row.get(col)
            if col in badge_cols and val not in (None, ""):
                tds.append(f"<td>{_badge_html(val)}</td>")
            else:
                tds.append(f"<td>{_esc('-' if val is None else val)}</td>")
        body_rows.append(f"<tr>{''.join(tds)}</tr>")
    return (
        f'<div class="table-wrap"><table><thead><tr>{th_cells}</tr></thead>'
        f'<tbody>{"".join(body_rows)}</tbody></table></div>'
    )


def build_dashboard_html(
    workbook_path: str | Path,
    output_html_path: str | Path = "data/output/dashboard.html",
    *,
    workbook_download_href: str = "downloads/stock_market_results.xlsx",
    schedule_label: str = "9:00 AM IST daily",
) -> Path:
    """Render a self-contained Option A live web dashboard HTML file from an Excel workbook."""
    wb_path = Path(workbook_path)
    if not wb_path.is_file():
        raise ExcelIOError(f"Workbook not found for dashboard export: {wb_path}")

    try:
        wb = load_workbook(wb_path, read_only=True, data_only=True)
    except (PermissionError, InvalidFileException, OSError) as exc:
        raise ExcelIOError(f"Failed opening workbook '{wb_path}' for dashboard: {exc}") from exc

    try:
        summaries = _read_sheet_dicts(wb, "RunSummary")
        readings = _read_sheet_dicts(wb, "PriceReadings")
        alerts = _read_sheet_dicts(wb, "Alerts")
        decisions = _read_sheet_dicts(wb, "Decisions")
    finally:
        wb.close()

    latest_summary = summaries[-1] if summaries else {}
    latest_run_id = str(latest_summary.get("RunID") or (readings[-1].get("RunID") if readings else "N/A"))

    latest_decisions = [r for r in decisions if str(r.get("RunID")) == latest_run_id] or decisions[-10:]
    latest_readings = [r for r in readings if str(r.get("RunID")) == latest_run_id] or readings[-18:]
    latest_alerts = [r for r in alerts if str(r.get("RunID")) == latest_run_id]
    recent_alerts = list(reversed((latest_alerts or alerts)[-15:]))
    recent_runs = list(reversed(summaries[-10:]))

    generated_utc = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z")
    status_val = latest_summary.get("OverallStatus") or "NO_RUNS"
    companies_cnt = latest_summary.get("CompaniesFound", "-")
    ok_cnt = latest_summary.get("ReadingsSucceeded", 0)
    fail_cnt = latest_summary.get("ReadingsFailed", 0)
    alerts_cnt = latest_summary.get("AlertsTriggered", len(latest_alerts))
    decisions_cnt = latest_summary.get("DecisionsCreated", len(latest_decisions))

    download_btn = (
        f'<a class="dl-btn" href="{_esc(workbook_download_href)}" download>'
        f"Download Latest Excel Workbook (.xlsx)</a>"
        if workbook_download_href
        else ""
    )

    decisions_table = _render_table(
        ["Company", "ActualPrice", "ExpectedPrice", "Difference", "DifferencePct", "Decision", "Status", "CapturedAt"],
        latest_decisions,
        "No Scenario C decisions recorded for the latest run yet.",
    )
    alerts_table = _render_table(
        ["RunID", "Company", "Price", "Threshold", "AlertType", "DeliveryStatus", "CapturedAt", "Message"],
        recent_alerts,
        "No $70 threshold crossing alerts recorded yet.",
    )
    readings_table = _render_table(
        ["Scenario", "Company", "ReadingNo", "Price", "Currency", "PageLastUpdated", "Status"],
        latest_readings[-20:],
        "No Scenario A or B price readings found.",
    )
    runs_table = _render_table(
        list(OUTPUT_SHEETS["RunSummary"]),
        recent_runs,
        "No completed runs logged in RunSummary yet.",
    )

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Stock Market Automation — Live Cloud Dashboard</title>
<style>
  :root {{
    --bg: #f8fafc; --card: #ffffff; --ink: #0f172a; --muted: #475569;
    --line: #e2e8f0; --accent: #1d4ed8; --green: #059669; --red: #dc2626; --amber: #d97706;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; background: var(--bg); color: var(--ink); }}
  .wrap {{ max-width: 1340px; margin: 0 auto; padding: 24px 18px 48px; }}
  .hero {{
    background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 100%);
    color: #fff; border-radius: 16px; padding: 24px 28px;
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px;
  }}
  .hero h1 {{ margin: 0 0 6px; font-size: 26px; }}
  .hero p {{ margin: 0; color: #cbd5e1; font-size: 14.5px; }}
  .dl-btn {{
    background: #10b981; color: #052e16; text-decoration: none; font-weight: 700;
    padding: 11px 18px; border-radius: 10px; font-size: 14.5px; display: inline-block;
  }}
  .disclaimer {{
    margin: 14px 0 20px; background: #fffbeb; border: 1px solid #fde68a; border-left: 5px solid var(--amber);
    border-radius: 10px; padding: 12px 16px; font-size: 14px; color: #78350f;
  }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(190px, 1fr)); gap: 14px; margin-bottom: 22px; }}
  .kpi {{ background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 16px 18px; }}
  .kpi-lbl {{ font-size: 12.5px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); font-weight: 700; }}
  .kpi-val {{ font-size: 24px; font-weight: 800; margin-top: 6px; }}
  .section {{ background: var(--card); border: 1px solid var(--line); border-radius: 14px; padding: 18px 20px; margin-bottom: 18px; }}
  .section h2 {{ margin: 0 0 12px; font-size: 18px; }}
  .table-wrap {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.8px; }}
  th {{ text-align: left; background: #f1f5f9; color: #334155; padding: 8px 8px; border-bottom: 2px solid var(--line); white-space: nowrap; }}
  td {{ padding: 8px 8px; border-bottom: 1px solid var(--line); word-break: break-word; }}
  .badge {{ display: inline-block; padding: 3px 9px; border-radius: 999px; font-weight: 700; font-size: 12px; }}
  .badge-green {{ background: #dcfce7; color: #166534; }}
  .badge-red {{ background: #fee2e2; color: #991b1b; }}
  .badge-amber {{ background: #fef3c7; color: #92400e; }}
  .badge-neutral {{ background: #e2e8f0; color: #334155; }}
  .empty-msg {{ color: var(--muted); font-size: 14px; margin: 6px 0; }}
  footer {{ text-align: center; color: var(--muted); font-size: 13px; margin-top: 22px; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <div>
      <h1>Stock Market Automation — Live Report</h1>
      <p>Latest Run: <strong>{_esc(latest_run_id)}</strong> &bull; Schedule: {_esc(schedule_label)} &bull; Generated: {_esc(generated_utc)}</p>
    </div>
    {download_btn}
  </div>

  <div class="disclaimer">
    <strong>Challenge Rule Disclaimer:</strong> Scenario C <code>BUY</code> / <code>SELL</code> / <code>HOLD</code> tags compare live challenge prices against <code>ExpectedPrices</code> for demonstration only and are <strong>not</strong> financial or investment advice.
  </div>

  <div class="kpis">
    <div class="kpi"><div class="kpi-lbl">Overall Status</div><div class="kpi-val">{_badge_html(status_val)}</div></div>
    <div class="kpi"><div class="kpi-lbl">Companies Found</div><div class="kpi-val">{_esc(companies_cnt)}</div></div>
    <div class="kpi"><div class="kpi-lbl">Readings (OK / Fail)</div><div class="kpi-val">{_esc(ok_cnt)} / {_esc(fail_cnt)}</div></div>
    <div class="kpi"><div class="kpi-lbl">Crossing Alerts (&lt; $70)</div><div class="kpi-val">{_esc(alerts_cnt)}</div></div>
    <div class="kpi"><div class="kpi-lbl">Decisions Created</div><div class="kpi-val">{_esc(decisions_cnt)}</div></div>
  </div>

  <div class="section">
    <h2>Latest Decisions (Scenario C: Actual vs. Expected Price)</h2>
    {decisions_table}
  </div>

  <div class="section">
    <h2>Threshold Alerts History (Scenario B: Strictly Below $70.00)</h2>
    {alerts_table}
  </div>

  <div class="section">
    <h2>Latest Live Price Readings (Scenarios A &amp; B)</h2>
    {readings_table}
  </div>

  <div class="section">
    <h2>Recent Execution History (RunSummary)</h2>
    {runs_table}
  </div>

  <footer>Stock Market Automation &bull; Verified Stages 0–10 Cloud Showcase</footer>
</div>
</body>
</html>
"""
    out_path = Path(output_html_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(doc, encoding="utf-8")
    return out_path
