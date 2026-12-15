# Dependency Map & Complete Codebase Inventory

![Module Dependency Map](diagrams/module_dependencies.png)

---

## 1. Verified Repository Structure

```text
Stock Market Project/
├── .agents/rules/learning-coaching-rule.md   # Coaching & Plain-English rules
├── AGENTS.md                                 # Workspace & local-HTML retention workflow
├── README.md                                 # Setup, CLI commands & troubleshooting
├── pyproject.toml                            # Package build & pytest config (pythonpath=["src"])
├── requirements.txt                          # Pinned runtime & test packages
├── .env.example                              # Template for optional future Stage 10 secrets
├── .gitignore                                # Excludes .venv/, .env, *.html, logs/*.log, output/*.xlsx
├── learning_state.json                       # Single source of truth for stage progress & Q&A
├── config/
│   ├── config.json                           # All confirmed Scenario A/B/C/logging settings
│   └── expected_prices.xlsx                  # Active Scenario C targets (ExpectedPrices sheet)
├── data/
│   ├── input/expected_prices_template.xlsx   # Clean template with illustrative rows
│   └── output/stock_market_results.xlsx      # Multi-run results workbook (local runtime artifact)
├── docs/
│   ├── architecture_and_flow.md              # Living Mermaid architecture & change log
│   ├── discovery_report.md                   # Stage 0 live DOM selectors, JS mechanics & rule log
│   ├── test_report.md                        # AC-01..AC-15 acceptance matrix & live run evidence
│   ├── stage0_verified.png                   # Live webpage screenshot from Stage 0
│   └── scenarios_visual_guide.png            # Lossless 3420x1260 visual guide (A, B, C)
├── scripts/
│   └── build_learning_tracker.py             # Generates index.html & stock_market_learning_tracker.html
├── src/stock_market_automation/
│   ├── __init__.py                           # __version__ = "0.1.0"
│   ├── exceptions.py                         # Root StockAutomationError + 7 typed subclasses
│   ├── config_loader.py                      # AppConfig validation + normalize_company_name()
│   ├── logger.py                             # RotatingFileHandler + RunIdFilter
│   ├── browser.py                            # BrowserSession lifecycle + screenshots
│   ├── page_inspector.py                     # Verified DOM selectors + inspect_page()
│   ├── price_parser.py                       # parse_price() (Decimal) + parse_page_timestamp()
│   ├── scraper.py                            # StockMarketScraper + PriceRecord
│   ├── excel_handler.py                      # ExpectedPrices I/O + ExcelResultStore (4 sheets)
│   ├── notification.py                       # LocalNotifier (blocks unapproved SMTP/SNS)
│   ├── scenario_a.py                         # run_scenario_a() + ScenarioAResult
│   ├── scenario_b.py                         # run_scenario_b() + evaluate_alert_transition()
│   ├── scenario_c.py                         # run_scenario_c() + evaluate_price_decision()
│   └── main.py                               # CLI parser, _DryRun*, run_scenarios(), retries
└── tests/
    ├── test_learning_tracker.py              # State JSON & HTML generator tests (2 tests)
    ├── test_stage1_scaffold.py               # Imports, exceptions, normalization, config (8 tests)
    ├── test_stage2_browser.py                # BrowserSession cleanup, inspector, --inspect (7 tests)
    ├── test_stage3_scraper.py                # Price parsing, scraper mocks & live scrape (22 tests)
    ├── test_stage4_excel.py                  # Templates, duplicates, auto-register, locks (6 tests)
    ├── test_stage5_scenario_a.py             # Scenario A 3-reads, STALE_DATA, live E2E (4 tests)
    ├── test_stage6_scenario_b.py             # Boundaries, crossing+recovery, multi-tab, live 60s (9 tests)
    ├── test_stage7_scenario_c.py             # BUY/SELL/HOLD, UNMATCHED, currency, live CLI (6 tests)
    ├── test_stage8_orchestration.py          # Logger, --dry-run all, retries, Ctrl+C, lock (7 tests)
    └── test_stage9_acceptance.py             # AC-15 failure screenshot & deliverables check (2 tests)
```

---

## 2. Exact Internal Module Import Matrix

Notice this dependency graph is a **clean Directed Acyclic Graph (DAG)** — there are **zero circular imports** anywhere in `src/stock_market_automation/`.

| Module | Internal Modules It Imports | External Libraries It Imports |
|---|---|---|
| `exceptions.py` | *(none)* | *(stdlib only)* |
| `logger.py` | *(none)* | `logging`, `logging.handlers`, `pathlib` |
| `config_loader.py` | `exceptions` | `json`, `re`, `dataclasses`, `decimal`, `pathlib` |
| `price_parser.py` | `exceptions` | `re`, `dataclasses`, `datetime`, `decimal` |
| `page_inspector.py` | `exceptions` | `playwright.sync_api`, `dataclasses`, `datetime`, `pathlib` |
| `browser.py` | `exceptions` | `playwright.sync_api`, `datetime`, `pathlib` |
| `notification.py` | `config_loader`, `exceptions` | `logging`, `dataclasses` |
| `excel_handler.py` | `config_loader`, `exceptions` | `openpyxl`, `dataclasses`, `decimal`, `pathlib` |
| `scraper.py` | `config_loader`, `exceptions`, `page_inspector`, `price_parser` | `playwright.sync_api`, `time`, `dataclasses`, `datetime`, `decimal` |
| `scenario_a.py` | `config_loader`, `exceptions`, `excel_handler`, `scraper` | `playwright.sync_api`, `time`, `dataclasses`, `datetime` |
| `scenario_b.py` | `browser`, `config_loader`, `exceptions`, `excel_handler`, `notification`, `scraper` | `playwright.sync_api`, `threading`, `time`, `dataclasses`, `decimal` |
| `scenario_c.py` | `config_loader`, `excel_handler`, `scraper` | `playwright.sync_api`, `dataclasses`, `decimal` |
| `main.py` | `__init__`, `browser`, `config_loader`, `exceptions`, `excel_handler`, `logger`, `notification`, `page_inspector`, `scenario_a`, `scenario_b`, `scenario_c`, `scraper` | `python-dotenv`, `argparse`, `logging`, `sys`, `threading`, `uuid`, `dataclasses`, `datetime`, `decimal`, `pathlib` |

---

## 3. Key Function-to-Function & Class Relationships

### Class & Dataclass Map
- **`AppConfig`** (`config_loader.py`) composes 8 frozen configuration dataclasses: `ApplicationConfig`, `ScenarioAConfig`, `ScenarioBConfig`, `ScenarioCConfig`, `ExecutionConfig`, `OutputConfig`, `NotificationConfig`, `LoggingConfig`.
- **`BrowserSession`** (`browser.py`) owns Playwright `Playwright`, `Browser`, `BrowserContext`, and tracked `list[Page]` tabs.
- **`StockMarketScraper`** (`scraper.py`) operates on any Playwright `Page` and returns **`PriceRecord`** frozen dataclasses (using **`ParsedPrice`** from `price_parser.py`).
- **`ExcelResultStore`** (`excel_handler.py`) persists 4 typed row dataclasses: **`PriceReadingRow`**, **`AlertEventRow`**, **`DecisionRow`**, **`RunSummaryRow`**.
- **`LocalNotifier`** (`notification.py`) consumes `NotificationConfig` and returns **`AlertDispatchResult`**.
- **`_DryRunSession`** & **`_DryRunScraper(StockMarketScraper)`** (`main.py`) inherit/mimic `BrowserSession` and `StockMarketScraper` for offline `--dry-run` testing.

### Primary Call Graph (`--scenario all`)
- `main()` -> `load_config()` -> `generate_run_id()` -> `configure_logging()` -> `run_scenarios()`
- `run_scenarios()` -> `BrowserSession.__enter__()` -> `BrowserSession.new_page(base_url)` -> `BrowserSession.navigate()`
- `run_scenarios()` -> `run_scenario_a()` -> `scraper.get_company_names()`, `scraper.get_price_record()`, `scraper.wait_for_update()`, `store.append_price_reading()`
- `run_scenarios()` -> `run_scenario_c()` -> `read_expected_prices()`, `evaluate_price_decision()`, `register_unmatched_company()`, `store.append_decision()`
- `run_scenarios()` -> `run_scenario_b()` -> `_resolve_target_companies()`, `session.new_page()`, `scraper.select_company()`, `scraper.get_price_record()`, `evaluate_alert_transition()`, `notifier.send_alert()`, `store.append_price_reading()`, `store.append_alert_event()`
- `run_scenarios()` -> `store.append_run_summary()` -> `BrowserSession.__exit__()` -> `BrowserSession.close()`

---

## 4. External Libraries & Exact Responsibilities

| Package (`requirements.txt`) | Pinned Version | Where Used | Why Chosen |
|---|---|---|---|
| `playwright` | `1.49.1` | `browser.py`, `page_inspector.py`, `scraper.py`, `scenario_*.py` | Drives real Chromium to observe client-side JS `3s setInterval` price ticks; provides multi-tab isolation and auto-waiting |
| `openpyxl` | `3.1.5` | `excel_handler.py`, tests | Reads `ExpectedPrices` and appends rows directly to `.xlsx` sheets while preserving `Decimal` values and bold/frozen headers |
| `pytest` | `8.3.4` | `tests/*` | Runs 73 automated unit & `@pytest.mark.integration` tests with `tmp_path`, `monkeypatch`, and `@pytest.mark.parametrize` |
| `python-dotenv` | `1.0.1` | `main.py` (`load_dotenv()`) | Loads optional `.env` variables at CLI startup without hardcoding secrets in JSON or Python |
