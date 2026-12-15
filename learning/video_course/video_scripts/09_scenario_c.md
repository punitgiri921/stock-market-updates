# Video Script 09: Scenario C — Expected-Price Comparison (BUY / SELL / HOLD)

**Target Length:** 10 minutes  
**Modules Covered:** `src/stock_market_automation/scenario_c.py`, `config/expected_prices.xlsx`

---

## Teaching Walkthrough (9-Step Flow)
1. **Problem & Why:** Compare live company prices against stakeholder target prices in Excel and produce a `BUY`, `SELL`, or `HOLD` label—without guessing when a company is missing or mixing currencies. *(Explicit disclaimer: challenge rule-based comparison only, NOT investment advice.)*
2. **Simple Explanation (Level 1):** Like checking a shopping budget list: if an item costs less than your target price -> `BUY`; more -> `SELL`; exact match -> `HOLD`. If an unknown brand appears on the shelf, don't guess its budget—write `"UNMATCHED"` and leave a blank starter line in your list.
3. **Code Implementation (Level 2):**
   - `evaluate_price_decision(actual_price, expected_price, config)` (`scenario_c.py:43–65`): computes `Decimal` `difference` and `difference_pct` rounded `ROUND_HALF_UP` to 2 decimals, then applies `<` (`BUY`), `>` (`SELL`), `==` (`HOLD`).
   - `run_scenario_c()` (`scenario_c.py:103–227`):
     - Loads `ExpectedPrices` via `read_expected_prices()`.
     - Reuses `latest_records` from Scenario A when passed, or runs `_scrape_latest_per_company()` standalone.
     - Joins via `normalize_company_name(rec.company)` while writing original `rec.company` into `Decisions`.
     - On `expected_entry is None`: records `DecisionRow(decision="UNMATCHED", status="UNMATCHED")` and calls `register_unmatched_company()` if `auto_register_unmatched=True`.
     - Guards against `rec.currency != expected_entry.currency` (`CURRENCY_MISMATCH`).
4. **Runtime Demo:** Run `.\.venv\Scripts\pytest.exe tests/test_stage7_scenario_c.py -v -k "not live"` and inspect `Decisions` rows (`Exenon UI  Pharma.` preserved, `New Bio Corp.` auto-registered with `Active=FALSE`).
5. **Alternatives, Trade-offs & Failure Scenarios (Level 3):** Latest valid reading vs evaluating every reading; why guessing `$70` violates `AC-13`.

## Review Questions
See [course_outline.md](../course_outline.md#chapter-09--scenario-c).
