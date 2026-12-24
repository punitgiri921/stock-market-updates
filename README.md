# Stock Market Automation

Python browser-automation solution for the [RPA Stock Market Challenge](https://rpachallenge.com/assets/rpaStockMarket/index.html) covering Scenarios A, B, and C using one shared Playwright scraper, exact `Decimal` validation, and multi-sheet Excel persistence.

> **Disclaimer:** Scenario C's `BUY` / `SELL` / `HOLD` outputs implement a rule-based challenge comparison against `config/expected_prices.xlsx` and are **not** financial or investment advice.

![Stock Market Automation — Visual Guide to Scenarios A, B & C](docs/scenarios_visual_guide.png)

---

## Project Status

- **Stages 0–9 (Local Build, Scenarios A/B/C, Orchestration & Acceptance Testing):** Complete — see [docs/discovery_report.md](docs/discovery_report.md), [docs/architecture_and_flow.md](docs/architecture_and_flow.md), and [docs/test_report.md](docs/test_report.md).
- **Stage 10 (AWS Cloud Deployment):** Deployed on ECS Fargate and verified with a manual cloud run. The daily EventBridge schedule is not built yet. See [deploy/aws/README.md](deploy/aws/README.md).

---

## AWS Architecture

![How the AWS services work together: Fargate runs the container, one IAM role covers ECR and CloudWatch, the other covers S3 and SNS, and CloudFront serves the dashboard](docs/aws_architecture_flow.png)

- **ECS Fargate** runs the Docker image stored in **ECR**.
- **`ecsTaskExecutionRole`** lets ECS pull the image and write logs to **CloudWatch**.
- **`StockAutomationTaskRole`** lets the Python code read and write **S3** and send alerts through **SNS**.
- **CloudFront** serves the dashboard from the private S3 bucket.

---

## Setup (Windows / Python 3.11.7)

```powershell
# 1. Create and activate virtual environment (if not already created)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Install pinned dependencies and Chromium browser
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
```

---

## Configuration (`config/config.json`)

All business parameters live in `config/config.json` (no secrets). Optional notification/AWS credentials go in `.env` (see `.env.example`, git-ignored).

| Section | Key | Confirmed Value / Purpose |
|---|---|---|
| `application` | `base_url` | `https://rpachallenge.com/assets/rpaStockMarket/index.html` |
| `application` | `headless` | `false` (override via `--headed` / `--headless`) |
| `scenario_a` | `readings_per_company`, `reading_interval_seconds`, `stale_watch_seconds` | `3` readings, `4s` interval, `30s` frozen-page watch (`STALE_DATA`) |
| `scenario_b` | `company_scope`, `default_threshold`, `poll_interval_seconds`, `max_cycles`, `alert_mode` | `all_discovered` (dedicated tab per company), `$70.00`, `30s` poll, `3` cycles, `crossing_with_recovery` |
| `scenario_c` | `expected_prices_file`, `equal_decision`, `evaluation_scope`, `auto_register_unmatched` | `config/expected_prices.xlsx`, `HOLD`, `latest_valid_per_company`, `true` |
| `execution` | `all_order`, `dry_run` | `["A", "C", "B"]`, `false` |
| `output` | `workbook`, `save_after_each_reading` | `data/output/stock_market_results.xlsx`, `true` |
| `notifications` | `channel`, `smtp_enabled`, `sns_enabled` | `local`, `false`, `false` (external channels blocked until Stage 10 approval) |

> **Illustrative Input Workbook:** [config/expected_prices.xlsx](config/expected_prices.xlsx) (and [data/input/expected_prices_template.xlsx](data/input/expected_prices_template.xlsx)) contains illustrative sample USD target prices for `Exenon UI Pharma`, `WEX Academy Inc.`, and `Exxon RPA Corp.`. Replace them with your stakeholder-approved values.

---

## CLI Run Commands

```powershell
# Validate configuration without opening a browser
.\.venv\Scripts\python.exe -m stock_market_automation.main --check-config

# Inspect the live challenge page and save a diagnostic screenshot
.\.venv\Scripts\python.exe -m stock_market_automation.main --inspect --headless

# Offline practice run across A -> C -> B using simulated prices (< 1s)
.\.venv\Scripts\python.exe -m stock_market_automation.main --scenario all --dry-run

# Run individual scenarios against the live challenge page
.\.venv\Scripts\python.exe -m stock_market_automation.main --scenario A --headed
.\.venv\Scripts\python.exe -m stock_market_automation.main --scenario B --max-cycles 3 --headless
.\.venv\Scripts\python.exe -m stock_market_automation.main --scenario C --headless

# Run all scenarios sequentially (A -> C -> B)
.\.venv\Scripts\python.exe -m stock_market_automation.main --scenario all --headless

# Run Scenario B continuously until Ctrl+C (gracefully saves RunSummary)
.\.venv\Scripts\python.exe -m stock_market_automation.main --scenario B --continuous --headless
```

---

## Testing

```powershell
# Run fast unit tests only (no browser/network needed)
.\.venv\Scripts\pytest.exe -v -m "not integration"

# Run full suite including live Playwright tests against rpachallenge.com
.\.venv\Scripts\pytest.exe -v
```

---

## Output Workbook (`data/output/stock_market_results.xlsx`)

Every run appends rows tagged with a unique `RunID` across four worksheets:
1. **`PriceReadings`** — `RunID, Scenario, Company, ReadingNo, Price, Currency, PageLastUpdated, CapturedAt, Status, ErrorMessage`
2. **`Alerts`** — `RunID, Company, Price, Threshold, AlertType, PageLastUpdated, CapturedAt, DeliveryStatus, Message`
3. **`Decisions`** — `RunID, Company, ActualPrice, ExpectedPrice, Difference, DifferencePct, Decision, PageLastUpdated, CapturedAt, Status`
4. **`RunSummary`** — `RunID, StartedAt, EndedAt, Scenario, CompaniesFound, ReadingsSucceeded, ReadingsFailed, AlertsTriggered, DecisionsCreated, OverallStatus`

---

## Troubleshooting

- **Excel `PermissionError` / `ExcelIOError`:** Close `data/output/stock_market_results.xlsx` or `config/expected_prices.xlsx` in Microsoft Excel and re-run.
- **Scenario B never drops below `$70`:** Ensure `select_company` is only clicked once per tab (already handled automatically by `scenario_b.py` via per-company dedicated tabs).
- **Missing Playwright browser binary:** Run `.\.venv\Scripts\python.exe -m playwright install chromium`.
- **Logs & failure screenshots:** Check `logs/automation.log` (rotating `2 MB` x 5 backups) and `screenshots/`.
