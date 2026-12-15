# Video Script 03: Deep Dive Into Execution Flow & VS Code Tracing (Core Chapter)

**Target Length:** 15 minutes  
**Modules Covered:** `main.py`, `config_loader.py`, `logger.py`, `browser.py`, `scenario_a/c/b.py`, `excel_handler.py`  
**Diagrams Used:** `diagrams/execution_flow.png`, `diagrams/data_flow.png`

---

## Teaching Walkthrough (Chronological Code Trace)
**Command Traced:** `python -m stock_market_automation.main --scenario all --headless`

1. **Problem & Why:** Seeing static files doesn't teach you *which line runs first*, how objects travel between files, or how to debug a failure yourself.
2. **Simple Explanation (Level 1):** Imagine a relay race where `main.py` is the team captain: it checks the rulebook (`config_loader`), grabs a stopwatch (`RunID`) and diary (`logger`), opens the stadium (`BrowserSession`), hands the same clipboard (`store`) and binoculars (`scraper`) to Runner A, then Runner C, then Runner B, and writes the final scorecard (`RunSummary`) before locking the doors (`close()`).
3. **Animated Call-by-Call Trace (Level 2 — Exact Lines & Return Values):**
   - `main.py:447` `main(argv)` -> `load_dotenv()` -> `build_parser().parse_args()` -> `config_loader.load_config("config/config.json")` -> returns frozen `AppConfig`.
   - `main.py:471` `generate_run_id()` -> returns `"run-YYYYMMDDTHHMMSS-xxxxxx"` -> `configure_logging(...)`.
   - `main.py:493` calls `run_scenarios(...)`.
   - `main.py:272–301` creates shared `store = ExcelResultStore(...)`, `notifier = LocalNotifier(...)`, `scraper = StockMarketScraper()`.
   - `main.py:305` enters `with BrowserSession(...) as session:` -> `session.new_page(base_url)` returns `page`.
   - `main.py:318` calls `run_scenario_a(page, ...)` -> animated arrow into `scenario_a.py:44` -> returns `ScenarioAResult` -> `latest_valid_by_company.update(res_a.latest_valid_by_company)`.
   - `main.py:338` calls `run_scenario_c(page, ..., latest_records=latest_valid_by_company or None)` -> animated arrow into `scenario_c.py:103` -> returns `ScenarioCResult`.
   - `main.py:367` calls `run_scenario_b(session=session, initial_page=page, ...)` -> animated arrow into `scenario_b.py:102` -> returns `ScenarioBResult`.
   - `main.py:424` writes `RunSummaryRow` via `store.append_run_summary(...)` -> returns exit code `0`.
4. **Creating vs Passing vs Calling vs Returning vs Mutating:** Dedicated visual comparison table from `data_flow.md`.
5. **VS Code Independent Tracing Demo:**
   - Press `F12` on `run_scenario_a` (`main.py:318`).
   - Press `Shift+F12` on `StockMarketScraper` to see all 4 callers.
   - Set a breakpoint (`F9`) on `main.py:318`, run `--dry-run`, demonstrate `F10` (Step Over) vs `F11` (Step Into), and inspect `res_a.latest_valid_by_company` in the Variables pane.
6. **Alternatives, Trade-offs & What Could Go Wrong (Level 3):** What breaks if you pass `latest_records={}`? (`or None` makes Scenario C scrape fresh instead of skipping!).

## Review Questions
See [course_outline.md](../course_outline.md#chapter-03--execution-flow).
