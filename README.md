# Stock Market Automation

Python browser-automation solution for the [RPA Stock Market Challenge](https://rpachallenge.com/assets/rpaStockMarket/index.html) covering Scenarios A, B, and C.

> **Disclaimer:** Scenario C's `BUY` / `SELL` / `HOLD` outputs implement a rule-based challenge comparison against an Excel file and are **not** financial or investment advice.

## Current Stage

- **Stage 0 (Discovery & Requirement Confirmation):** Complete — see [docs/discovery_report.md](docs/discovery_report.md).
- **Stage 1 (Local Environment & Project Scaffold):** Complete.
- **Stages 2–9:** Pending staged implementation and verification.
- **Stage 10 (Optional AWS Deployment):** Deferred until local acceptance and explicit user approval.

## Setup (Windows / Python 3.11.7)

```powershell
# Activate the virtual environment
.\.venv\Scripts\Activate.ps1

# If recreating from scratch:
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements.txt
.\.venv\Scripts\python.exe -m playwright install chromium
```

## Configuration

Settings live in `config/config.json` (no secrets). Optional credentials for future notification/AWS stages belong in `.env` (see `.env.example`), which is git-ignored.

## CLI Usage (Stage 1 Scaffold)

```powershell
# Verify configuration loads and validates cleanly
.\.venv\Scripts\python.exe -m stock_market_automation.main --check-config

# Run Stage 1 smoke tests
.\.venv\Scripts\pytest.exe -v
```
