# Video Script 06: Reusable Scraping & Strict Data Validation

**Target Length:** 12 minutes  
**Modules Covered:** `src/stock_market_automation/scraper.py`, `src/stock_market_automation/price_parser.py`  
**Diagram Used:** `diagrams/data_flow.png` (Part 1)

---

## Teaching Walkthrough (9-Step Flow)
1. **Problem & Why:** The live page hides three traps discovered in Stage 0: (1) selecting `<select id="country">` does nothing until Search is clicked; (2) `#CurDate` stays at `"Oct 29, 2021"` until the 3s `setInterval` ticks; (3) `#cnt` becomes `"NaN"` if the page counter falls below `32`, and standard floats fail exact dollar comparisons.
2. **Simple Explanation (Level 1):** Think of `StockMarketScraper` as a careful inspector with a magnifying glass (`page_inspector` selectors) and `price_parser` as a bank teller who refuses torn or fake bills before putting them in the register.
3. **Code Implementation (Level 2):**
   - `price_parser.py:20–69`: `_VALID_NUMBER_RE`, `parse_price()` stripping `$`/`USD`/`,` safely, `Decimal` conversion, `amount.is_finite()`, rejecting `"NaN"`, `"-5.00"`, `"0.28 0.41%"`.
   - `scraper.py:55–264`: `get_company_names()`, `_resolve_option_value()`, `select_company()` (`wait_for_fresh_tick`), `wait_for_update()` raising `StaleDataError`, `get_price_record()` returning `PriceRecord` (`status="OK"` or `"PRICE_ERROR"`).
4. **Runtime Demo:** Run `.\.venv\Scripts\pytest.exe tests/test_stage3_scraper.py -v -k "not live"` and step through `test_scraper_get_price_record_handles_nan_without_crashing`.
5. **Alternatives, Trade-offs & Failure Scenarios (Level 3):** `Decimal` vs `float`; `raise_on_parse_error=False` vs `True`; explicit DOM polling vs `time.sleep` guessing.

## Review Questions
See [course_outline.md](../course_outline.md#chapter-06--scraping-and-data-validation).
