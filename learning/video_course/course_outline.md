# Course Outline — Stock Market Automation (13 Chapters)

**Target Audience:** Beginner-to-intermediate Python developers learning real-world automation, multi-module architecture, and production error handling.  
**Target Length:** ~8–15 minutes per chapter (scaled to complexity; Chapter 03 and Chapter 08 get extra depth).

---

## 1. Implementation Reality Audit (Verified Against Source Code)

| Category | Verified Status in Repository |
|---|---|
| **Implemented & Verified (`73 passed` in `pytest`)** | Stages 0–9: `config_loader.py`, `exceptions.py`, `logger.py`, `browser.py`, `page_inspector.py`, `price_parser.py`, `scraper.py`, `excel_handler.py`, `notification.py` (`LocalNotifier`), `scenario_a.py`, `scenario_b.py`, `scenario_c.py`, `main.py` (including `--dry-run`, `--inspect`, retries, `RunSummary`). Live end-to-end run `run-20261216T040044-d58f4f` succeeded (`18` `PriceReadings`, `3` `Alerts`, `3` `Decisions`, `1` `RunSummary`). |
| **Configured / Guarded Stubs (Verified Behavior)** | `notifications.smtp_enabled` & `sns_enabled` are parsed in `config_loader.py` and intentionally raise `NotificationError` in `LocalNotifier.send_alert()` until Stage 10. `VALID_ALERT_MODES` accepts `"cooldown"`, while `evaluate_alert_transition()` implements `"crossing_with_recovery"`, `"crossing_only"`, and `"every_poll"`. `save_after_each_reading` is parsed in `OutputConfig` while `ExcelResultStore` always saves immediately on every `append_*()` call. |
| **Documented Future / Optional Scope** | **Stage 10 AWS Deployment** (ECS Fargate / Lambda container + EventBridge + S3 + CloudWatch + SNS + optional public showcase URL). Not implemented locally by design. |

---

## 2. Chapter Syllabus (13 Chapters)

| # | Video / Script | Target Length | Primary Modules Covered | Key Engineering Concepts & Demos |
|---|---|---|---|---|
| **01** | `01_project_overview` *(Phase B Prototype)* | 12 min | Whole repo, `README.md`, `main.py`, `config/config.json` | Problem -> Solution, 4-layer architecture, live `--scenario all --dry-run` demo, Excel 4-tab output tour |
| **02** | `02_folder_structure` | 8 min | Repo root, `src/`, `tests/`, `config/`, `data/`, `docs/`, `scripts/` | `src/` package layout, `pyproject.toml`, `requirements.txt`, `.gitignore` protecting secrets & local HTML |
| **03** | `03_execution_flow` *(Core Deep Dive)* | 15 min | `main.py`, object lifecycle across A -> C -> B | Chronological trace of `--scenario all --headless`, call stack arrows, creating vs passing vs returning objects, VS Code `F12`/`Shift+F12`/Debugger |
| **04** | `04_configuration` | 9 min | `config/config.json`, `config_loader.py` | Frozen dataclasses, fail-fast validation, `Decimal` threshold parsing, `normalize_company_name()`, `.env` secrets |
| **05** | `05_browser_automation` | 11 min | `browser.py`, `page_inspector.py` | Browser vs BrowserContext vs Page, context manager `__enter__/__exit__`, live DOM discovery, `--inspect`, failure screenshots |
| **06** | `06_scraping_and_data_validation` | 12 min | `scraper.py`, `price_parser.py` | Reusable `StockMarketScraper`, CSS selectors, explicit `wait_for_update()`, `Decimal` vs `float`, rejecting `NaN` & `"0.28 0.41%"` |
| **07** | `07_scenario_a` | 10 min | `scenario_a.py` | Dynamic dropdown loop, 4s interval + 30s `StaleDataError` watch, incremental Excel saving, `latest_valid_by_company` handoff |
| **08** | `08_scenario_b` *(Extra Depth)* | 15 min | `scenario_b.py`, `notification.py` | Why Search resets the JS counter, multi-tab isolation (`session.new_page`), `UNKNOWN -> AT_OR_ABOVE -> BELOW -> RECOVERY` state machine, spam suppression |
| **09** | `09_scenario_c` | 10 min | `scenario_c.py`, `config/expected_prices.xlsx` | `BUY`/`SELL`/`HOLD` rules (not investment advice), normalized join preserving raw names, `UNMATCHED` + `auto_register_unmatched`, currency guard |
| **10** | `10_excel_and_persistence` | 10 min | `excel_handler.py` | `openpyxl` workbook lifecycle, 4 output schemas, `Decimal` cell fidelity, `PermissionError` -> `ExcelIOError`, duplicate row guards |
| **11** | `11_error_handling_and_logging` | 10 min | `exceptions.py`, `logger.py`, `main.py` | Exception hierarchy, retryable vs non-retryable errors, `RotatingFileHandler`, `RunIdFilter`, `KeyboardInterrupt` & `RunSummary` |
| **12** | `12_testing_and_debugging` | 11 min | `tests/test_stage1..9_*.py`, `pyproject.toml` | Unit vs integration tests, `MagicMock` & `monkeypatch`, `tmp_path`, testing `NaN` & Excel locks, VS Code step-debugging |
| **13** | `13_architecture_and_improvements` | 11 min | Whole architecture + `docs/test_report.md` | Dependency injection, composition, 11 architectural trade-offs (`Playwright` vs `Selenium`, `Excel` vs `SQLite`, `cooldown` gap, Stage 10 AWS path) |

---

## 3. Chapter Check-In Questions (Try Before Checking Section 4!)

> **Rule:** Answer each chapter's 4 questions on your own first. Answers are kept strictly in **Section 4: Instructor Notes** below.

### Chapter 01 — Project Overview
1. *(Basic)* In simple English, what three jobs does this automation perform when you run `--scenario all`?
2. *(Code)* Which module creates the single shared `StockMarketScraper` and `ExcelResultStore` objects before running Scenarios A, C, and B?
3. *(Debugging)* If you run `--scenario all --dry-run`, does it open Chrome or connect to `rpachallenge.com`? Which two helper classes in `main.py` replace the live browser?
4. *(Design)* Why does the project run Scenario **C** right after Scenario **A** (`A -> C -> B`) instead of running **C** without prices?

### Chapter 02 — Folder Structure
1. *(Basic)* Why are tests kept in `tests/` and application code kept in `src/stock_market_automation/` instead of mixing everything into one root folder?
2. *(Code)* What setting inside `pyproject.toml` lets `pytest` find `stock_market_automation` inside `src/`?
3. *(Debugging)* A teammate pushes changes to GitHub and accidentally commits `.env` and `stock_market_results.xlsx`. Which file prevents this, and what rules are already in it?
4. *(Design)* Why do `config/expected_prices.xlsx` and `data/input/expected_prices_template.xlsx` both exist?

### Chapter 03 — Execution Flow
1. *(Basic)* In plain words, what is the difference between *creating* an object and *passing* that object to a function?
2. *(Code)* Trace `run_scenarios()` in `main.py`: what object does `run_scenario_a(...)` return, and which parameter of `run_scenario_c(...)` receives part of that return value?
3. *(Debugging)* If you set a breakpoint on line 318 of `main.py` and press `F10` (Step Over) vs `F11` (Step Into), what is the difference in what VS Code shows you?
4. *(Design)* Why does `run_scenarios()` pass `store` into `run_scenario_a`, `run_scenario_b`, and `run_scenario_c` instead of letting each scenario instantiate its own `ExcelResultStore`?

### Chapter 04 — Configuration
1. *(Basic)* Why keep `$70.00` and `30` seconds inside `config/config.json` instead of typing them inside Python `if` statements?
2. *(Code)* Why are `AppConfig` and `ScenarioBConfig` decorated with `@dataclass(frozen=True)`?
3. *(Debugging)* What exit code does `main()` return if someone sets `"default_threshold": "-5"` in `config/config.json`? Which exact function raises the error?
4. *(Design)* How does `ScenarioBConfig.threshold_for("Exenon UI  Pharma.")` match `"Exenon UI Pharma"` in `company_thresholds`?

### Chapter 05 — Browser Automation
1. *(Basic)* In a real browser, what is the difference between a `Browser`, a `BrowserContext`, and a `Page`?
2. *(Code)* Why does `BrowserSession` implement `__enter__` and `__exit__`?
3. *(Debugging)* Suppose `page.goto()` times out because your Wi-Fi dropped. Which custom exception does `BrowserSession.navigate()` raise, and where is any diagnostic screenshot saved?
4. *(Design)* Why does `page_inspector.py` define `DROPDOWN_SELECTOR` and `PRICE_SELECTOR` once and let `scraper.py` import them?

### Chapter 06 — Scraping & Data Validation
1. *(Basic)* Why can't we use plain Python `float` math for `$69.99 < $70.00` checks?
2. *(Code)* Why does `select_company()` call `wait_for_update()` if `current_ts` still contains `"2021"` after clicking Search?
3. *(Debugging)* On the live challenge site, what happens in JavaScript when `counter < 32`, and how does `parse_price()` stop that bug from corrupting Scenario B?
4. *(Design)* What is the difference between setting `raise_on_parse_error=False` vs `True` in `get_price_record()`?

### Chapter 07 — Scenario A
1. *(Basic)* Why shouldn't Scenario A just read `#cnt` three times in 0.1 seconds without waiting?
2. *(Code)* In `run_scenario_a()`, what happens when `scraper.wait_for_update()` raises `StaleDataError` on reading #2 for company #1? Does company #2 still run?
3. *(Debugging)* A user complains Scenario A ran for 30 seconds on reading #2 and wrote `Status = STALE_DATA` with `"Price is not changing"`. Where would you look first to verify whether the page actually froze?
4. *(Design)* What happens automatically if the challenge site adds a 4th company to `select#country` tomorrow?

### Chapter 08 — Scenario B (Deep Focus)
1. *(Basic)* Why would clicking Search every 30 seconds break the `$70` alert for Exenon UI Pharma?
2. *(Code)* In `evaluate_alert_transition()`, what does the function return for `(price=Decimal("70.00"), threshold=Decimal("70.00"), previous_state="BELOW", alert_mode="crossing_with_recovery")`?
3. *(Debugging)* Suppose Exenon drops `$78 -> $72.50 -> $69.50 -> $66.00 -> $64.00`. How many rows are written to `PriceReadings`, and how many rows are written to `Alerts`?
4. *(Design)* In `run_scenario_b()`, why are extra tabs closed inside a `finally:` block even if cycle 2 throws an exception?

### Chapter 09 — Scenario C
1. *(Basic)* Why is it important to state that `BUY`, `SELL`, and `HOLD` here are challenge rules and not financial advice?
2. *(Code)* What does `evaluate_price_decision(Decimal("75.00"), Decimal("75.00"), cfg)` return?
3. *(Debugging)* A stakeholder puts `Exenon UI Pharma` in Excel with `Currency = EUR`, while the site reads `USD`. What `Status` does `run_scenario_c()` record?
4. *(Design)* When a new unknown company appears, why does `register_unmatched_company()` set `Active = FALSE` and leave `ExpectedPrice` blank instead of inserting `70.00`?

### Chapter 10 — Excel & Persistence
1. *(Basic)* Why is saving after every single reading safer than holding all rows in a Python list until the end of the script?
2. *(Code)* Why does `read_expected_prices()` track BOTH `active_by_key` and `all_keys`?
3. *(Debugging)* If you run the bot while `data/output/stock_market_results.xlsx` is open in Microsoft Excel, what exact exception is raised and what happens to `main()`?
4. *(Design)* What would break if two rows in `ExpectedPrices` said `"Exenon UI Pharma"` and `"Exenon UI  Pharma."`? How does `read_expected_prices()` handle that?

### Chapter 11 — Error Handling & Logging
1. *(Basic)* What is a `RunID`, and how does it help when you have 50 runs inside one log file and one Excel workbook?
2. *(Code)* Why does `configure_logging()` clear old handlers on `stock_market_automation` before adding a `RotatingFileHandler`?
3. *(Debugging)* Look at `run_scenarios()` in `main.py`: why does `except (NavigationError, SelectorError)` retry up to `max_retries`, while `except ExcelIOError` exits immediately with code `4`?
4. *(Design)* If you press `Ctrl+C` during cycle 2 of Scenario B, how does `run_scenarios()` avoid losing the summary for cycle 1?

### Chapter 12 — Testing & Debugging
1. *(Basic)* What is the practical difference between a unit test and a live integration test in `tests/`?
2. *(Code)* How can you run ONLY the fast offline unit tests in under 3 seconds?
3. *(Debugging)* How does `test_excel_result_store_raises_excel_io_error_when_locked` simulate an open Excel lock without actually opening Microsoft Excel?
4. *(Design)* Why do Scenario A (`sleep_fn`) and Scenario B (`sleep_fn`, `monotonic_fn`) accept injectable timing functions?

### Chapter 13 — Architecture & Improvements
1. *(Basic)* Why didn't we put all 1,800 lines of Python inside one big `main.py` file?
2. *(Code)* Look carefully at `VALID_ALERT_MODES` in `config_loader.py` vs `evaluate_alert_transition()` in `scenario_b.py`: what subtle gap exists today for `"cooldown"` mode?
3. *(Debugging)* If an engineer wanted to replace Excel storage with PostgreSQL later, which single module acts as the boundary they would swap or extend?
4. *(Design)* When would migrating from Excel to SQLite/PostgreSQL genuinely help, and when would it be unnecessary complexity for this project?

---

## 4. Instructor Notes (Answer Key — Do Not Peek Before Trying!)

<details>
<summary>Click to expand Instructor Notes (All 13 Chapters)</summary>

### Chapter 01 Answers
1. (A) Collects 3 live prices per company, (C) compares latest prices against Excel targets (`BUY`/`SELL`/`HOLD`), (B) monitors prices every 30s and alerts once when crossing below `$70`.
2. `run_scenarios()` inside `src/stock_market_automation/main.py`.
3. No—it stays completely offline using `_DryRunSession` and `_DryRunScraper`.
4. Running **A** first produces `latest_valid_by_company`, so **C** can evaluate all companies immediately without re-opening and re-scraping every option.

### Chapter 02 Answers
1. Keeping source code under `src/` prevents accidental root-directory imports and cleanly separates shippable code from tests, docs, configs, and runtime outputs.
2. `[tool.pytest.ini_options] pythonpath = ["src"]` in `pyproject.toml`.
3. `.gitignore` (excludes `.env`, `data/output/*.xlsx`, `logs/*.log`, `screenshots/*.png`, `*.html`, `.venv/`).
4. `data/input/expected_prices_template.xlsx` is a clean backup/reference template, while `config/expected_prices.xlsx` is the active input file read by `scenario_c.py` (which may have `Active=FALSE` auto-registered rows added over time).

### Chapter 03 Answers
1. Creating (`ExcelResultStore(path)`) allocates the object in memory; passing it (`result_store=store`) shares that exact object instance with another function so multiple functions read/write through the same coordinator.
2. Returns `ScenarioAResult`; its `.latest_valid_by_company` dict updates `latest_valid_by_company` in `main.py`, which is passed to `run_scenario_c(..., latest_records=...)`.
3. `F10` executes `run_scenario_a(...)` in one jump and stops on line 326; `F11` jumps inside `scenario_a.py` line 44 so you can inspect `run_scenario_a` step-by-step.
4. Centralizing creation in `main.py` (dependency injection) means tests or dry-runs can swap fakes/paths in one place, and every scenario writes to the exact same workbook consistently.

### Chapter 04 Answers
1. Non-developers or operators can tune thresholds/intervals in JSON without touching or risking bugs in Python code.
2. `frozen=True` makes config objects read-only after validation so no module can silently mutate rules mid-run (except intentional `dataclasses.replace()` overrides in `main.py`).
3. Exit code `2`; `_parse_decimal()` inside `config_loader.py` raises `ConfigurationError`.
4. Both keys pass through `normalize_company_name()`, reducing both to `"exenon ui pharma"`.

### Chapter 05 Answers
1. `Browser` is the running Chromium program; `BrowserContext` is an isolated incognito-like profile/session; `Page` is an individual tab inside that context.
2. Implementing `__enter__`/`__exit__` lets Python's `with BrowserSession(...) as session:` guarantee `close()` runs even when an exception interrupts execution.
3. `NavigationError`; saved under `screenshots/` via `session.capture_screenshot()`.
4. Single source of truth—if the website changes `#cnt`, updating `page_inspector.py` automatically fixes both `--inspect` and `StockMarketScraper`.

### Chapter 06 Answers
1. Binary IEEE-754 floats cannot represent base-10 fractions like `0.1` or `69.99` exactly, whereas `Decimal` stores exact base-10 arithmetic.
2. Clicking Search updates `#result` and `#cnt` immediately, while `#CurDate` keeps the static `"Oct 29, 2021 ..."` placeholder until the next 3-second `setInterval` tick.
3. JS assigns the string company name to `counter`, producing `"NaN"`; `parse_price()` rejects `"NaN"` via regex + `is_finite()`, raising `PriceParseError`.
4. `False` returns a `PriceRecord(status="PRICE_ERROR", price=None)` so Scenario A/B can log the bad row and continue; `True` propagates `PriceParseError` directly to the caller.

### Chapter 07 Answers
1. The page only ticks every 3s, so 3 reads in 0.1s would capture the exact same stale value 3 times.
2. `run_scenario_a()` catches `StaleDataError`, writes a `Status="STALE_DATA"` row for that reading, and the outer `for company in companies:` loop continues to company #2.
3. Check the `PriceReadings` Excel row's `ErrorMessage` and `logs/automation.log` (filtered by `RunID`), then inspect the live page with `--inspect` or `--headed`.
4. `scraper.get_company_names(page)` reads `<select id="country">` dynamically, so Scenario A automatically collects 3 readings for the 4th company with zero code edits.

### Chapter 08 Answers
1. `GetSelectedValue()` resets Exenon's JS `counter = 78` on every click, and in 30s it only drops `~$5.50` to `~$72.50`—so it would reset to `$78` before ever reaching `$70`.
2. Returns `("AT_OR_ABOVE", "RECOVERY")` because it transitioned from `"BELOW"` back to `>= $70.00` under `crossing_with_recovery`.
3. `5` rows in `PriceReadings` (one per poll) and `1` row in `Alerts` (`CROSSING_BELOW` at `$69.50`; `$66.00` and `$64.00` are suppressed).
4. `finally:` guarantees all opened tabs close cleanly even on mid-run errors, avoiding leaked browser tabs before `BrowserSession.__exit__` runs.

### Chapter 09 Answers
1. Scenario C only runs a simple rule (`actual < expected = BUY`, etc.) against a spreadsheet—it has no real market fundamentals, risk model, or brokerage integration (`Section 1 & 11`).
2. `("HOLD", Decimal("0.00"), Decimal("0.00"))`.
3. `"CURRENCY_MISMATCH (USD vs EUR)"` with `decision = "UNMATCHED"`.
4. Guessing `$70.00` would generate false `BUY`/`SELL` decisions (`AC-13` forbids guessing missing expected prices).

### Chapter 10 Answers
1. A crash or network outage in Cycle 2 or Company 3 won't lose rows already saved earlier in the run.
2. `active_by_key` holds only `Active=TRUE` targets for `BUY/SELL/HOLD` evaluation, while `all_keys` also remembers `Active=FALSE` rows so `register_unmatched_company()` doesn't append duplicate disabled placeholders.
3. `PermissionError` is wrapped into `ExcelIOError`, printed clearly to stderr, and `main()` exits with code `4` without retrying forever.
4. `read_expected_prices()` checks `if key in all_keys:` after normalizing and raises `ExcelIOError("Duplicate company entry...")` instead of allowing an ambiguous join.

### Chapter 11 Answers
1. A unique timestamped ID (`run-YYYYMMDDTHHMMSS-xxxxxx`) stamped into every log line and Excel row so you can filter and correlate a single run across logs and all 4 Excel sheets.
2. Prevents duplicate log lines if `configure_logging()` is called multiple times in the same Python process (especially across pytest tests).
3. Browser/network errors may resolve after a brief retry, whereas a Windows file lock won't disappear until a user manually closes Excel.
4. `KeyboardInterrupt` sets `overall_status = "INTERRUPTED"` and falls through to `store.append_run_summary(...)` before exiting with code `130`.

### Chapter 12 Answers
1. Unit tests mock the browser/network and finish in milliseconds (`test_stage*.py`), whereas `@pytest.mark.integration` tests launch real Chromium against `rpachallenge.com`.
2. `.\.venv\Scripts\pytest.exe -v -m "not integration"`.
3. Uses `monkeypatch.setattr(Workbook, "save", raise_perm)` to simulate Windows raising `PermissionError`.
4. Lets unit tests inject `lambda _s: None` so 30-second loops execute instantly and deterministically.

### Chapter 13 Answers
1. Modular files give each responsibility a clear owner (`config_loader`, `browser`, `scraper`, `excel_handler`, `scenario_a/b/c`, `main`), enable isolated unit tests without a browser, and let Scenario A/B/C reuse one scraper.
2. `VALID_ALERT_MODES` permits `"cooldown"` in `config_loader.py`, yet `evaluate_alert_transition()` in `scenario_b.py` only implements `"every_poll"`, `"crossing_only"`, and `"crossing_with_recovery"` (falling back to crossing-only behavior without tracking cooldown timestamps yet).
3. `excel_handler.py` (`ExcelResultStore` + `read_expected_prices()`).
4. Helpful if multiple concurrent workers write simultaneously or you need SQL analytics over millions of rows; unnecessary complexity for a single-user local RPA challenge where Excel is the required deliverable.

</details>
