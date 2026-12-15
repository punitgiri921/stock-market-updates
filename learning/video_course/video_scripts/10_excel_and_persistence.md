# Video Script 10: Excel Persistence, Validation & File-Lock Handling

**Target Length:** 10 minutes  
**Modules Covered:** `src/stock_market_automation/excel_handler.py`

---

## Teaching Walkthrough (9-Step Flow)
1. **Problem & Why:** Excel files are easy for users to read, yet fragile in automation: storing rows only in memory loses data on crashes, open Excel windows raise Windows `PermissionError`, and duplicate normalized company rows cause silent wrong joins.
2. **Simple Explanation (Level 1):** `ExcelResultStore` is a careful bookkeeper who writes every single line to the ledger immediately and politely says *"Please close Excel and retry"* if someone left the binder locked on their desk.
3. **Code Implementation (Level 2):**
   - `EXPECTED_PRICES_HEADERS` & `OUTPUT_SHEETS` (`excel_handler.py:27–77`): schema definitions for `PriceReadings`, `Alerts`, `Decisions`, `RunSummary`.
   - `read_expected_prices()` (`excel_handler.py:260–332`): checks missing columns, duplicate `normalize_company_name` keys, `Active` booleans, and active `Decimal > 0` prices.
   - `register_unmatched_company()` (`excel_handler.py:335–374`): idempotent insert using `loaded.all_keys`.
   - `ExcelResultStore` (`excel_handler.py:377–492`): `ensure_workbook()`, `_append_row()`, `_save_workbook_safe()` catching `PermissionError` -> `ExcelIOError`.
4. **Runtime Demo:** Inspect generated `data/output/stock_market_results.xlsx` (`RunID` filtering across multiple runs) + run `tests/test_stage4_excel.py`.
5. **Alternatives, Trade-offs & Failure Scenarios (Level 3):** `openpyxl` vs `pandas` vs SQLite/PostgreSQL; atomic temp-file writes vs direct save when `openpyxl` preserves styles/history.

## Review Questions
See [course_outline.md](../course_outline.md#chapter-10--excel-and-persistence).
