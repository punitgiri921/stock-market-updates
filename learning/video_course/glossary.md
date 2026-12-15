# Developer Glossary — Grounded in Stock Market Automation

Every term below is defined in **plain English** and linked directly to where it lives in your codebase.

| Technical Term | Simple Explanation | Where Used in This Repo | Concrete Example |
|---|---|---|---|
| **Module** | A single `.py` Python file holding related code. | Every file under `src/stock_market_automation/` | `price_parser.py` is the module dedicated to validating prices and timestamps. |
| **Package** | A folder containing `__init__.py` and one or more modules grouped under one name. | `src/stock_market_automation/` | `import stock_market_automation.scraper` imports from the package. |
| **Class** | A blueprint describing data and actions for a thing. | `browser.py`, `scraper.py`, `excel_handler.py`, `notification.py` | `class BrowserSession` defines how to open, navigate, screenshot, and close a browser. |
| **Object / Instance** | One actual working copy built from a class blueprint in memory. | `main.py` (`run_scenarios`) | `store = ExcelResultStore(config.output.workbook)` creates one `ExcelResultStore` instance. |
| **Method** | A function attached to a class that operates on an instance (`self`). | `ExcelResultStore`, `StockMarketScraper`, `BrowserSession` | `scraper.get_company_names(page)` is a method on `StockMarketScraper`. |
| **Function** | A standalone reusable block of code defined with `def` outside a class. | `config_loader.py`, `price_parser.py`, `scenario_a/b/c.py` | `evaluate_price_decision(actual, expected, config)` in `scenario_c.py`. |
| **Argument** | An input value handed to a function or method when you call it. | Every call site | Passing `run_id="run-2026..."` into `run_scenario_a(...)`. |
| **Return Value** | The result a function sends back to its caller using `return`. | Every non-void function | `load_config()` returns an `AppConfig` object to `main()`. |
| **Dependency** | Any other module, library, or resource that a file needs to do its job. | Top `import` lines of each module | `excel_handler.py` depends on `openpyxl` and `exceptions.py`. |
| **Dependency Injection** | Passing ready-made helpers into a function instead of creating them inside it. | `main.py` -> `scenario_a/b/c.py` | `main.py` passes `scraper`, `store`, and `sleep_fn` into `run_scenario_a()`. |
| **Orchestration** | Coordinating multiple independent steps in the right order with error handling. | `main.py` (`run_scenarios`) | Running `A -> C -> B`, retrying timeouts, catching `Ctrl+C`, and writing `RunSummary`. |
| **Context Manager** | A `with ... as ...:` wrapper that automatically runs setup (`__enter__`) and cleanup (`__exit__`). | `browser.py` (`BrowserSession`) | `with BrowserSession(...) as session:` closes Chrome even if an exception crashes mid-run. |
| **DOM (Document Object Model)** | The live HTML tree inside your browser that JavaScript reads and updates. | Live challenge site (`rpachallenge.com`) | JavaScript updates `<span id="cnt">76.25</span>` inside the DOM every 3 seconds. |
| **Selector (CSS Selector)** | An address string that points Playwright to a specific HTML element in the DOM. | `page_inspector.py` | `"select#country"`, `".navbar2 input[type='image']"`, `"#cnt"`, `"#CurDate"`. |
| **Browser Context** | An isolated incognito-style session inside a browser holding tabs and state. | `browser.py` (`self._context`) | One `BrowserContext` in Scenario B holds 3 isolated `Page` tabs side by side. |
| **Dataclass** | A compact Python class (`@dataclass`) built primarily to hold typed data fields cleanly. | `config_loader.py`, `scraper.py`, `excel_handler.py` | `@dataclass(frozen=True) class PriceRecord:` stores `company`, `price`, `status`, timestamps. |
| **Decimal** | Python's exact base-10 number type for money (avoids binary `float` rounding drift). | `price_parser.py`, `config_loader.py`, `scenario_b/c.py` | `Decimal("69.99") < Decimal("70.00")` is exact without `69.999999999` errors. |
| **Exception** | A Python error signal raised when something goes wrong so callers can catch and recover cleanly. | `exceptions.py` | `StaleDataError` tells Scenario A to log `STALE_DATA` and continue instead of crashing. |
| **State Machine** | Logic that remembers a current state and decides actions based on transitions between states. | `scenario_b.py` (`evaluate_alert_transition`) | Transitions `UNKNOWN -> AT_OR_ABOVE -> BELOW` (alert!) -> `BELOW` (suppress) -> `AT_OR_ABOVE` (recovery). |
| **Polling** | Checking a value repeatedly on a fixed timer instead of receiving push events. | `scenario_b.py` (`poll_interval_seconds=30`) | Checking each company tab every 30 seconds for threshold crossings. |
| **Persistence** | Saving data safely to permanent storage (like disk/Excel) so it survives program exit or crashes. | `excel_handler.py` (`ExcelResultStore`) | Writing each row immediately to `data/output/stock_market_results.xlsx`. |
| **Idempotency** | Running an operation more than once produces the same safe outcome without duplicate damage. | `excel_handler.py`, `logger.py` | `register_unmatched_company()` adds a missing company once; `configure_logging()` clears duplicate handlers. |
| **Integration Testing** | Tests that run real external systems (live browser + real webpage) instead of mocks. | `@pytest.mark.integration` in `tests/` | `test_live_scenario_b_exenon_crosses_below_70` watches real Chromium on `rpachallenge.com` for 60s. |
