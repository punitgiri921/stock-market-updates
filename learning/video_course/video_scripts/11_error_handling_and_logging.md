# Video Script 11: Custom Exceptions, Rotating Logging & Resilience

**Target Length:** 10 minutes  
**Modules Covered:** `src/stock_market_automation/exceptions.py`, `src/stock_market_automation/logger.py`, `src/stock_market_automation/main.py`

---

## Teaching Walkthrough (9-Step Flow)
1. **Problem & Why:** `print()` statements disappear after a terminal closes, one infinite log file fills a disk, and `except Exception:` treats a flaky Wi-Fi timeout the same as an open Excel file.
2. **Simple Explanation (Level 1):** Color-coded emergency tags (`exceptions.py`), a numbered flight recorder (`RunIdFilter` + `RotatingFileHandler`), and smart recovery rules in `main.py`.
3. **Code Implementation (Level 2):**
   - `exceptions.py:14–43`: `StockAutomationError` base class + 7 domain exceptions.
   - `logger.py:18–84`: `RunIdFilter.filter()`, idempotent handler cleanup, `RotatingFileHandler(maxBytes=2_000_000, backupCount=5)`.
   - `main.py:288–444`: retry loop (`for attempt in range(1, attempts + 1)`), screenshot capture on `NavigationError`/`SelectorError`, immediate exit `4` on `ExcelIOError`, graceful `KeyboardInterrupt` (`130`) writing `RunSummary` (`INTERRUPTED`).
4. **Runtime Demo:** Inspect `logs/automation.log` lines from live run `run-20261216T040044-d58f4f` + run `tests/test_stage8_orchestration.py`.
5. **Alternatives, Trade-offs & Failure Scenarios (Level 3):** Note what happens on retry after partial Scenario A writes (Excel gets attempt 2 rows under same `RunID` unless a fresh `RunID` or rollback is desired — great design discussion!).

## Review Questions
See [course_outline.md](../course_outline.md#chapter-11--error-handling-and-logging).
