# Video Script 01: Project Overview (Phase B Prototype Benchmark)

**Target Length:** 12 minutes  
**Modules Covered:** Whole repository, `README.md`, `config/config.json`, `main.py`  
**Diagrams Used:** `diagrams/system_architecture.png`, `docs/scenarios_visual_guide.png`  
**Live Demo Command:** `.\.venv\Scripts\python.exe -m stock_market_automation.main --scenario all --dry-run`

---

## Segment 1 (0:00–1:45) — Problem & Why This App Exists
- **[Visual]** Show the live `rpachallenge.com/assets/rpaStockMarket/index.html` page alongside `docs/scenarios_visual_guide.png`.
- **[Narration — Level 1 Simple English]:**
  "Imagine checking stock prices by hand every few seconds: pick a company from a dropdown, click Search, write down the price, calculate if it's cheap or expensive against your target sheet, and watch constantly in case a stock drops below $70. Doing that manually is slow and error-prone. This project automates all three jobs in Python and saves a permanent audit trail in Excel."

## Segment 2 (1:45–4:00) — High-Level Architecture (4 Layers)
- **[Visual]** Open `diagrams/system_architecture.png` and highlight Column 1 -> Column 2 -> Column 3 -> Column 4 with moving focus boxes.
- **[Narration]:**
  - Column 1 (`config/config.json`, `config_loader.py`, `exceptions.py`): holds rules and safety checks.
  - Column 2 (`main.py`, `logger.py`, `browser.py`, `page_inspector.py`): launches the browser, stamps a `RunID`, and drives the sequence.
  - Column 3 (`scraper.py`, `price_parser.py`, `scenario_a/b/c.py`): one shared scraper feeds all three scenarios.
  - Column 4 (`excel_handler.py`, `notification.py`): saves every reading, alert, decision, and summary row cleanly to disk.

## Segment 3 (4:00–6:30) — Code-Level Tour of Entry & Orchestration (`main.py`)
- **[Visual]** Open VS Code file tree + `src/stock_market_automation/main.py` lines 447–504 (`main()`) and lines 259–391 (`run_scenarios()`). Highlight shared object creation (`store`, `notifier`, `scraper`) and the `for code in scenario_list:` loop (`A -> C -> B`).
- **[Narration — Level 2 Code]:**
  "Notice how `main.py` doesn't scrape the webpage itself or write Excel cells directly. Instead, `run_scenarios()` creates one `ExcelResultStore`, one `LocalNotifier`, and one `StockMarketScraper`, opens a `BrowserSession`, and hands those helpers to Scenario A, then Scenario C, then Scenario B."

## Segment 4 (6:30–9:00) — Runtime Demonstration (`--dry-run` & Real Excel Results)
- **[Visual]** Run `.\.venv\Scripts\python.exe -m stock_market_automation.main --scenario all --dry-run` in terminal, then open the 4 generated tabs (`PriceReadings`, `Alerts`, `Decisions`, `RunSummary`).
- **[Narration]:**
  "With `--dry-run`, the exact same orchestration runs offline in under a second using `_DryRunSession` and `_DryRunScraper`. Watch the terminal print `[ALERT:CROSSING_BELOW]` when WEX and Exenon drop below `$70.00`, and see how every row shares the exact same `RunID`."

## Segment 5 (9:00–11:00) — Senior Perspective: Alternatives, Trade-Offs & Failure Safety
- **[Visual]** Split view: `exceptions.py` on left, `docs/test_report.md` on right.
- **[Narration — Level 3 Senior]:**
  - Why modular vs one script? Independent unit tests (`73` tests pass, offline tests in `< 1s`).
  - What could go wrong? Webpage freezes (`STALE_DATA`), JS shows `"NaN"` (`PRICE_ERROR`), Excel is locked open (`ExcelIOError`), or browser crashes (failure PNG + `BrowserSession.__exit__()` cleanup).
  - Real-world reminder: Scenario C's `BUY`/`SELL`/`HOLD` labels are challenge rules, never investment advice.

## Segment 6 (11:00–12:00) — Chapter Recap & Review Questions
- **[Visual]** Show Chapter 01 questions on screen (no answers revealed).
- **[Review Questions]:** See [course_outline.md](../course_outline.md#chapter-01--project-overview) (answers in Section 4 Instructor Notes).
