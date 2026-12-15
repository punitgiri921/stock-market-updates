# Deep-Dive Execution Flow & Data Trace (`--scenario all --headless`)

![Chronological Execution Flow](diagrams/execution_flow.png)
![Data Transformation & State Machine](diagrams/data_flow.png)

---

## 1. Chronological Execution Trace (Step-by-Step)

Command executed:
```powershell
.\.venv\Scripts\python.exe -m stock_market_automation.main --scenario all --headless
```

### Step 1 — CLI Parsing & Configuration Loading (`main.py` -> `config_loader.py`)
- **Executing File & Function:** `src/stock_market_automation/main.py` -> `main(argv=None)` (line 447)
- **What happens:**
  1. Line 449: `load_dotenv()` loads optional `.env` variables into process environment.
  2. Lines 450–451: `build_parser().parse_args(argv)` parses `--scenario="all"`, `--headless=True`, `--config="config/config.json"`.
  3. Line 454: Calls `load_config(args.config)` in `src/stock_market_automation/config_loader.py` (line 232).
     - **Arguments:** `config_path="config/config.json"`
     - **Internal work:** Validates JSON object, checks every section (`application`, `scenario_a`, `scenario_b`, `scenario_c`, `execution`, `output`, `notifications`, `logging`), parses `"70.00"` into `Decimal("70.00")`, validates `equal_decision == "HOLD"` and `all_order == ("A", "C", "B")`.
     - **Return value:** Immutable `AppConfig` instance stored in `config`.
  4. Lines 455–457: `_resolve_headless()` returns `True`; `_apply_scenario_b_overrides()` preserves `max_cycles=3`.
  5. *Failure branch:* Any `ConfigurationError` or `ValueError` prints to `stderr` and returns exit code `2`.

### Step 2 — RunID & Rotating Logging (`main.py` -> `logger.py`)
- **Executing File & Functions:** `main.py` -> `generate_run_id()` (line 52), then `logger.py` -> `configure_logging()` (line 31)
- **Data created:** `run_id = "run-20261216T040044-d58f4f"`
- **What `configure_logging` does:** Creates `logs/`, clears duplicate handlers on logger `"stock_market_automation"`, attaches `RotatingFileHandler("logs/automation.log", maxBytes=2_000_000, backupCount=5)` and `StreamHandler()`, and adds `RunIdFilter(run_id)` so every subsequent log line across all modules automatically includes `run_id`.
- **Next call:** Line 493 calls `run_scenarios(config=config, scenario_arg="all", run_id=run_id, headless=True, dry_run=False, max_retries=2)`.

### Step 3 — Shared Collaborators Created & Browser Launched (`main.py` -> `browser.py`)
- **Executing File & Function:** `main.py` -> `run_scenarios()` (line 259)
- **Shared objects created ONCE:**
  - `store = ExcelResultStore(config.output.workbook)` (`excel_handler.py` line 377)
  - `notifier = LocalNotifier(config.notifications, emit_stdout=True)` (`notification.py` line 31)
  - `scraper = StockMarketScraper()` (`scraper.py` line 55)
- **Browser launch:** Lines 305–310 enter `with BrowserSession(headless=True, ...) as session:`:
  - `BrowserSession.__enter__()` calls `self.open()`, starting Playwright + headless Chromium (`1280x900`).
  - `page = session.new_page(config.application.base_url)` opens tab 1 and calls `self.navigate(page, url, ready_selector="select#country")`.

### Step 4 — Scenario A Executes (`main.py` -> `scenario_a.py` -> `scraper.py` -> `price_parser.py` -> `excel_handler.py`)
- **Caller:** `main.py` line 318 (`res_a = run_scenario_a(page, run_id=run_id, config=config.scenario_a, scraper=scraper, result_store=store)`)
- **Inside `run_scenario_a()` (`scenario_a.py` line 44):**
  1. Calls `scraper.get_company_names(page)` -> evaluates `select#country` options, skips `value="None"`, returns `["Exenon UI  Pharma.", "WEX Academy Inc.", "Exxon RPA Corp."]`.
  2. Loops each company `reading_no` = `1..3`:
     - Reading 1 calls `scraper.get_price_record(page, company, select=True, wait_for_fresh_tick=True)`:
       - `select_company()` resolves option via `normalize_company_name()`, runs `page.select_option()`, clicks `.navbar2 input[type='image']`, waits for `#result` update, and calls `wait_for_update()` until `#CurDate` advances past `"2021"`.
       - Reads `#cnt` (`"77.35"`), passes it to `parse_price("77.35")` -> `ParsedPrice(Decimal("77.35"), "USD", "77.35")`.
       - Returns `PriceRecord(...)` back to `run_scenario_a()`.
     - Readings 2 & 3 sleep `4` seconds, call `scraper.wait_for_update(..., timeout_seconds=30.0)` (raises `StaleDataError` if frozen 30s), then read `#cnt` (`select=False`).
     - Every reading immediately calls `result_store.append_price_reading(row)` -> opens/creates `stock_market_results.xlsx`, appends row to `PriceReadings`, saves to disk.
     - Valid readings update `latest_valid[normalize_company_name(company)] = record`.
  3. **Return value to `main.py`:** `ScenarioAResult(companies_found=(...), readings=(9 rows), latest_valid_by_company={3 entries}, readings_succeeded=9, readings_failed=0)`.
  4. **State updated in `main.py`:** `latest_valid_by_company.update(res_a.latest_valid_by_company)`.

### Step 5 — Scenario C Executes (`main.py` -> `scenario_c.py` -> `excel_handler.py`)
- **Caller:** `main.py` line 338 (`res_c = run_scenario_c(page, run_id=run_id, config=config.scenario_c, scraper=scraper, result_store=store, latest_records=latest_valid_by_company or None)`)
- **Inside `run_scenario_c()` (`scenario_c.py` line 103):**
  1. Calls `read_expected_prices(config.expected_prices_file, worksheet="ExpectedPrices")` -> returns `ExpectedPricesLoadResult(active_by_key, all_keys)`.
  2. Since `latest_records` is populated from Scenario A, iterates those 3 `PriceRecord`s directly (no redundant scraping!).
  3. Looks up `normalize_company_name(rec.company)` in `loaded.active_by_key`:
     - If missing -> records `DecisionRow(decision="UNMATCHED", status="UNMATCHED")` and calls `register_unmatched_company()` (appending `Active=FALSE` blank row).
     - If currency differs -> records `CURRENCY_MISMATCH`.
     - If matched -> calls `evaluate_price_decision(actual, expected, config)` -> computes `Decimal` diff, diff%, and `BUY` / `SELL` / `HOLD`.
  4. Calls `result_store.append_decision(row)` preserving `rec.company` (original spelling like `"Exenon UI  Pharma."`).
  5. **Return value to `main.py`:** `ScenarioCResult(decisions=(3 rows), matched_count=3, unmatched_count=0, auto_registered_count=0, error_count=0)`.

### Step 6 — Scenario B Executes (`main.py` -> `scenario_b.py` -> `browser.py` -> `scraper.py` -> `notification.py` -> `excel_handler.py`)
- **Caller:** `main.py` line 367 (`res_b = run_scenario_b(session=session, initial_page=page, base_url=..., ...)`)
- **Inside `run_scenario_b()` (`scenario_b.py` line 102):**
  1. Calls `_resolve_target_companies(initial_page, config, scraper)` -> returns all 3 companies (`company_scope="all_discovered"`).
  2. Tab setup loop: reuses `initial_page` for company 0; opens 2 extra tabs via `session.new_page(base_url)` for companies 1 & 2; calls `scraper.select_company(tab, company, wait_for_fresh_tick=True)` **ONCE** per tab.
  3. Polling loop (`cycle = 1..3`, sleeping `max(0.0, 30.0 - elapsed)` between cycles):
     - Reads each tab with `select=False` (never resets `counter`!).
     - Appends every poll row to `PriceReadings`.
     - Calls `evaluate_alert_transition(price, threshold=Decimal("70.00"), previous_state=states[company], alert_mode="crossing_with_recovery")`.
     - When `alert_type` is `"CROSSING_BELOW"` or `"RECOVERY"`, calls `active_notifier.send_alert(...)` and `result_store.append_alert_event(alert_row)`.
  4. `finally:` closes the 2 extra tabs (`extra_tabs`) cleanly.
  5. **Return value to `main.py`:** `ScenarioBResult(monitored_companies=(...), cycles_completed=3, readings_succeeded=9, readings_failed=0, alerts=(3 AlertEventRows), ...)`.

### Step 7 — RunSummary & Clean Exit (`main.py`)
- `BrowserSession.__exit__()` closes `page`, `context`, `browser`, and stops Playwright automatically.
- `main.py` line 424 calls `store.append_run_summary(RunSummaryRow(..., overall_status="SUCCESS"))`.
- `run_scenarios()` returns `0` -> `main()` returns `0` -> `raise SystemExit(0)` exits cleanly.

---

## 2. Object Lifecycle: Creating vs. Passing vs. Mutating State

| Concept | Exact Code Example in This Repo | What It Means |
|---|---|---|
| **Creating an object** | `store = ExcelResultStore(config.output.workbook)` (`main.py:272`) | Allocates a new `ExcelResultStore` instance in memory knowing which `.xlsx` path to target. |
| **Passing an object** | `run_scenario_a(..., result_store=store)` (`main.py:323`) | Hands a reference to that *same* `store` instance into `run_scenario_a` instead of creating another one. |
| **Calling a method on it** | `result_store.append_price_reading(row)` (`scenario_a.py:141`) | Tells `store` to execute its `append_price_reading` behavior using `self.workbook_path`. |
| **Returning a result** | `return ScenarioAResult(...)` (`scenario_a.py:144`) | Hands an immutable summary bundle back to `main.py` without modifying globals. |
| **Modifying shared state** | `latest_valid_by_company.update(res_a.latest_valid_by_company)` (`main.py:329`) | Orchestrator `main.py` updates its shared dictionary so the next step (`run_scenario_c`) can read those prices. |

---

## 3. VS Code Independent Code-Tracing Guide

Add this `.vscode/launch.json` configuration locally if you want to step-debug `--dry-run` in VS Code (`F5`):
```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Debug Stock Automation (Dry Run)",
      "type": "debugpy",
      "request": "launch",
      "module": "stock_market_automation.main",
      "args": ["--scenario", "all", "--dry-run"],
      "cwd": "${workspaceFolder}",
      "console": "integratedTerminal"
    }
  ]
}
```
Recommended breakpoints while learning:
- `main.py:272` (watch `store`, `notifier`, `scraper` get created)
- `main.py:318` (press `F11` Step Into to follow execution into `scenario_a.py`)
- `scenario_b.py:193` (watch `evaluate_alert_transition` transition `UNKNOWN -> AT_OR_ABOVE -> BELOW`)
- `scenario_c.py:201` (inspect `actual_price`, `expected_price`, `decision`)
