# Video Script 07: Scenario A — Collecting Multiple Price Readings

**Target Length:** 10 minutes  
**Modules Covered:** `src/stock_market_automation/scenario_a.py`

---

## Teaching Walkthrough (9-Step Flow)
1. **Problem & Why:** Challenge requirement: collect at least 3 price readings for every company in the dropdown—without saving 3 identical frozen reads if the page stops refreshing.
2. **Simple Explanation (Level 1):** Scenario A walks down the list of companies one by one, reads price #1, waits 4 seconds for the webpage clock to tick, reads #2, waits 4 seconds, reads #3—and if a company's clock stays frozen for 30 seconds, writes `"Price is not changing"` instead of lying.
3. **Code Implementation (Level 2):**
   - `run_scenario_a()` (`scenario_a.py:44`): `companies = scraper.get_company_names(page)` (never hardcoded!).
   - Inner loop `reading_no in range(1, config.readings_per_company + 1)`:
     - Reading 1 (`select=True, wait_for_fresh_tick=True`)
     - Readings 2–3: `sleep_fn(config.reading_interval_seconds)` + `scraper.wait_for_update(..., timeout_seconds=float(config.stale_watch_seconds))` + `select=False`.
   - `result_store.append_price_reading(row)` called immediately on every reading (including `STALE_DATA`, `PRICE_ERROR`, `SELECTOR_ERROR`).
   - Populates `latest_valid[normalize_company_name(company)] = record` and returns `ScenarioAResult`.
4. **Runtime Demo:** Run `.\.venv\Scripts\python.exe -m stock_market_automation.main --scenario A --headless` (or dry-run) and inspect `PriceReadings` rows 1–9.
5. **Alternatives, Trade-offs & Failure Scenarios (Level 3):** Injectable `sleep_fn` makes unit tests instant; incremental saves prevent partial data loss if Company 3 fails.

## Review Questions
See [course_outline.md](../course_outline.md#chapter-07--scenario-a).
