# Video Script 12: Testing Strategy (Unit vs. Integration) & Debugging

**Target Length:** 11 minutes  
**Modules Covered:** `tests/test_stage1..9_*.py`, `pyproject.toml`

---

## Teaching Walkthrough (9-Step Flow)
1. **Problem & Why:** Testing only by watching Chrome click around for 2 minutes every time is too slow and misses rare bugs like `NaN`, frozen pages, or locked Excel files.
2. **Simple Explanation (Level 1):** Unit tests are crash-test dummies in a lab (fast, repeatable, safe); integration tests are test-driving the actual car on a real highway (`rpachallenge.com`).
3. **Code Implementation (Level 2):**
   - `pyproject.toml:14–19`: `@pytest.mark.integration` marker.
   - `@pytest.mark.parametrize` (`test_stage3_scraper.py`, `test_stage6_scenario_b.py`, `test_stage7_scenario_c.py`): testing `$69.99`, `$70.00`, `$70.01`, `BUY`/`SELL`/`HOLD`, `NaN`.
   - `tmp_path` & `monkeypatch` (`test_stage4_excel.py`, `test_stage8_orchestration.py`, `test_stage9_acceptance.py`): simulating Excel locks, retries, `Ctrl+C`, and failure screenshots without breaking production files.
   - Injectable `sleep_fn` making 30s Scenario A/B tests run in `< 0.1s`.
4. **Runtime Demo:** Run `.\.venv\Scripts\pytest.exe -v -m "not integration"` (`< 2s`), then inspect `docs/test_report.md` mapping `AC-01`..`AC-15`.
5. **VS Code Debugging Demo:** Set breakpoint inside `test_scenario_b_crossing_suppresses_repeats_and_fires_recovery` and inspect variable transitions.

## Review Questions
See [course_outline.md](../course_outline.md#chapter-12--testing-and-debugging).
