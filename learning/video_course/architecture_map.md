# Architecture Map — Modules, Layers & Design Trade-Offs

![Complete System Architecture](diagrams/system_architecture.png)

---

## 1. Why Separate Modules Instead of One `main.py`?

Putting CLI flags, Playwright clicks, `Decimal` parsing, business rules, Excel formatting, and logging into one big script creates three problems immediately:
1. **You cannot test math without opening Chrome:** With separate modules, `tests/test_stage3_scraper.py` tests `parse_price("NaN")` in 5 milliseconds with zero browser startup.
2. **Every scenario re-invents scraping:** Scenarios A, B, and C all share one `StockMarketScraper` class (`scraper.py`). Fixing a selector in `page_inspector.py` fixes all three scenarios at once.
3. **Hard to read and debug:** When an Excel file is locked, you jump straight to `excel_handler.py`; when a threshold misses, you jump straight to `scenario_b.py`.

---

## 2. Responsibility & Layer Matrix (All 14 Files Under `src/stock_market_automation/`)

| Module | Layer / Category | Primary Responsibility | Reusable / Business / External |
|---|---|---|---|
| `__init__.py` | Package Root | Exports package `__version__ = "0.1.0"` | Core metadata |
| `exceptions.py` | Core Error Hierarchy | Defines `StockAutomationError` + 7 typed subclasses (`ConfigurationError`, `NavigationError`, `SelectorError`, `PriceParseError`, `StaleDataError`, `ExcelIOError`, `NotificationError`) | Shared across all layers |
| `config_loader.py` | Configuration & Normalization | Reads `config/config.json`, validates into frozen dataclasses (`AppConfig`), enforces `Decimal > 0` thresholds, provides `normalize_company_name()` | Shared configuration + utility |
| `logger.py` | Observability | Sets up rotating file logs (`logs/automation.log`, `2 MB` x 5) + console output via `RunIdFilter` | Shared infrastructure |
| `browser.py` | Browser Adapter | `BrowserSession` context manager: launches Chromium, opens tabs (`new_page`), navigates with explicit waits, captures screenshots, guarantees `close()` | External boundary (Playwright) |
| `page_inspector.py` | DOM Contract & Discovery | Holds verified Stage 0 selectors (`DROPDOWN_SELECTOR`, `SEARCH_BUTTON_SELECTOR`, `#result`, `#cnt`, `#CurDate`) and powers `--inspect` | Reusable selector contract + External DOM |
| `price_parser.py` | Data Validation | `parse_price()` (`Decimal` + `is_finite()` + regex rejecting `NaN`/multi-numbers) and `parse_page_timestamp()` | Reusable pure validation |
| `scraper.py` | Shared Scraping Service | `StockMarketScraper`: dynamic `get_company_names()`, `select_company()`, `wait_for_update()` (30s stale watch), `get_price_record()` -> `PriceRecord` | Reusable service (Playwright) |
| `excel_handler.py` | Persistence Adapter | Reads/validates `ExpectedPrices`, appends disabled `Active=FALSE` unmatched rows, writes 4-sheet `ExcelResultStore` (`PriceReadings`, `Alerts`, `Decisions`, `RunSummary`), wraps `PermissionError` in `ExcelIOError` | External boundary (`openpyxl`) |
| `notification.py` | Alert Delivery | `LocalNotifier`: logs & prints `[ALERT:...]` locally; raises `NotificationError` if `smtp_enabled` or `sns_enabled` are turned on prematurely | External boundary (local now / AWS Stage 10) |
| `scenario_a.py` | Business Scenario A | Loops dynamically discovered companies, waits `4s` + `30s` stale watch, saves 3 readings/company, returns `latest_valid_by_company` | Business logic |
| `scenario_b.py` | Business Scenario B | Resolves `all_discovered` or `configured_list`, opens 1 dedicated tab per company, polls every 30s without clicking Search, runs `evaluate_alert_transition()` state machine | Business logic |
| `scenario_c.py` | Business Scenario C | Compares latest valid prices against `ExpectedPrices` (`BUY`/`SELL`/`HOLD`), flags `UNMATCHED` + auto-registers, checks currency match | Business logic |
| `main.py` | Orchestrator & CLI | Parses CLI args, loads `.env` & config, generates `RunID`, injects shared objects (`BrowserSession`, `StockMarketScraper`, `ExcelResultStore`, `LocalNotifier`), retries transient failures, handles `Ctrl+C`, writes `RunSummary`, provides `--dry-run` fakes | Application orchestrator |

---

## 3. How Dependency Injection Works Here

Instead of `scenario_a.py` creating its own `ExcelResultStore("data/output/stock_market_results.xlsx")` or `StockMarketScraper()` internally, **`main.py` creates them once and passes them in as arguments**:
- `run_scenario_a(page, run_id=..., config=config.scenario_a, scraper=scraper, result_store=store)`
- `run_scenario_c(page, run_id=..., config=config.scenario_c, scraper=scraper, result_store=store, latest_records=...)`
- `run_scenario_b(session=session, initial_page=page, ..., scraper=scraper, result_store=store, notifier=notifier)`

**Why this matters:**
- Tests can pass a `MagicMock(spec=StockMarketScraper)` or a `tmp_path` `ExcelResultStore` without changing a single line of `scenario_a/b/c.py`.
- `--dry-run` in `main.py` simply passes `_DryRunScraper()` and `_DryRunSession` through the exact same scenario functions!

---

## 4. Alternative Implementations & Architectural Trade-Offs (Verified Code Audit)

| # | Current Implementation | Alternative | Advantages of Alternative | Disadvantages of Alternative | Senior Recommendation |
|---|---|---|---|---|---|
| 1 | **Modular package (`13` files under `src/`)** | Single large Python script | Faster to start for a 50-line throwaway script | Impossible to unit test without browser; code duplication across A/B/C | **Keep modular** — massive readability and testing win |
| 2 | **Hybrid functions (`run_scenario_a`) + service classes (`BrowserSession`, `StockMarketScraper`, `ExcelResultStore`)** | Pure functions everywhere OR OOP classes for everything | Pure functions have less boilerplate; pure OOP forces uniform wrappers | Pure functions make stateful resource cleanup (`BrowserContext`) clumsy; pure classes add unnecessary `ScenarioARunner` boilerplate | **Keep hybrid** — classes for stateful resources/I/O, functions for stateless rules/pipelines |
| 3 | **Frozen `AppConfig` dataclasses (`config_loader.py`)** | Global `CONFIG = {...}` dictionary | Accessible anywhere without passing arguments | Hidden coupling, harder unit tests, accidental mid-run mutation | **Keep `AppConfig`** — explicit, immutable, fail-fast |
| 4 | **Playwright (`1.49.1`, Sync API)** | Selenium WebDriver | Very common in legacy RPA teams | Requires external WebDriver matching Chrome versions; flakier explicit waits; no built-in video/screenshot ergonomics | **Keep Playwright** — auto-waiting, clean multi-tab isolation, bundled Chromium |
| 5 | **One dedicated Playwright tab per company (Scenario B)** | Switching companies in 1 tab every 30s | Lower memory when monitoring 500 stocks | **Broken on this site:** `GetSelectedValue()` resets `counter = 78` on every click, preventing `< $70` crossing | **Keep multi-tab** for small company counts; on a real server API, use HTTP polling instead |
| 6 | **Python `Decimal` (`price_parser.py`)** | Python `float` | Slightly shorter syntax | Binary rounding bugs (`69.999999` vs `70.00`); `float('nan')` silently succeeds unless explicitly checked! | **Always keep `Decimal`** for money |
| 7 | **`openpyxl` Excel workbooks** | SQLite or PostgreSQL | Transactional multi-writer safety, fast SQL queries over millions of rows | Harder for business users to double-click and inspect; challenge workbook explicitly requires Excel `.xlsx` | **Keep Excel locally**; consider SQLite/Postgres only if scaled to thousands of runs/tickers |
| 8 | **Synchronous Playwright API (`sync_api`)** | `asyncio` Playwright (`async_api`) | True concurrent I/O when scraping 50+ independent URLs | Adds `async`/`await` complexity throughout CLI, tests, and `openpyxl` (which is sync) | **Keep sync** for 3–10 companies; switch to `async` only for high-concurrency scraping |
| 9 | **Fixed-interval polling (`30s` loop)** | Event-driven WebSockets / server push | Sub-second reaction with zero wasted polls | The challenge page has no WebSocket/API; it runs a browser-local `setInterval` | **Keep polling** (dictated by target page architecture) |
| 10 | **7 custom exception classes (`exceptions.py`)** | Catching generic `Exception` | Less boilerplate | Cannot distinguish a retryable `NavigationError` from a user-fixable `ExcelIOError` file lock | **Keep typed hierarchy** |
| 11 | **Dependency injection (`scraper`, `store`, `sleep_fn`)** | Instantiating dependencies inside each function | Fewer function parameters | Forces monkeypatching globals inside every unit test; prevents clean `--dry-run` swapping | **Keep DI** (and note one real improvement opportunity: implement `"cooldown"` mode in `evaluate_alert_transition()` or remove `"cooldown"` from `VALID_ALERT_MODES` so config and runtime match 100%). |
