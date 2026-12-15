# Stock Market Automation — Acceptance Test & Handover Report

**Target URL:** `https://rpachallenge.com/assets/rpaStockMarket/index.html`  
**Verified Locally:** 2026-12-16 (Windows, Python 3.11.7, Playwright Chromium)  
**Latest Live End-to-End Run ID:** `run-20261216T040044-d58f4f` (`--scenario all --headless` -> `SUCCESS`)

---

## 1. Acceptance Criteria Verification (`AC-01` .. `AC-15`)

| ID | Requirement / Test | Verification Coverage | Result |
|---|---|---|---|
| **AC-01** | Open supplied challenge URL | `tests/test_stage2_browser.py::test_live_page_browser_launch_and_inspection` & `--inspect --headless` | **PASS** |
| **AC-02** | Read company dropdown dynamically | `tests/test_stage3_scraper.py::test_scraper_get_company_names_skips_placeholder`, `test_live_scraper_reads_all_companies` | **PASS** |
| **AC-03** | Select each company & read after refresh | `tests/test_stage3_scraper.py::test_scraper_select_company_normalizes_and_clicks_search`, `test_live_scraper_reads_all_companies` | **PASS** |
| **AC-04** | Scenario A: 3 readings/company with timestamps & status | `tests/test_stage5_scenario_a.py` (unit + `test_live_scenario_a_end_to_end`) & live run `run-20261216T040044-d58f4f` (`9` `OK` rows) | **PASS** |
| **AC-05** | Scenario B: price `$69.99` -> alert true | `tests/test_stage6_scenario_b.py::test_evaluate_alert_transition_boundaries_and_crossing` (`CROSSING_BELOW`) | **PASS** |
| **AC-06** | Scenario B: price `$70.00` -> alert false | `tests/test_stage6_scenario_b.py::test_evaluate_alert_transition_boundaries_and_crossing` (`None`) | **PASS** |
| **AC-07** | Scenario B: price `$70.01` -> alert false | `tests/test_stage6_scenario_b.py::test_evaluate_alert_transition_boundaries_and_crossing` (`None`) | **PASS** |
| **AC-08** | Scenario B: repeated below-threshold polls follow confirmed policy | `tests/test_stage6_scenario_b.py` (`crossing_with_recovery`: suppresses repeats, logs recovery on `>= $70`) + live 60s run | **PASS** |
| **AC-09** | Scenario C: actual `68`, expected `75` -> `BUY` | `tests/test_stage7_scenario_c.py::test_evaluate_price_decision_rules` | **PASS** |
| **AC-10** | Scenario C: actual `80`, expected `75` -> `SELL` | `tests/test_stage7_scenario_c.py::test_evaluate_price_decision_rules` | **PASS** |
| **AC-11** | Scenario C: actual equals expected -> `HOLD` | `tests/test_stage7_scenario_c.py::test_evaluate_price_decision_rules` | **PASS** |
| **AC-12** | Missing/invalid price -> no false alert/decision, logged cleanly | `tests/test_stage3_scraper.py` (`NaN`, blank, `0.28 0.41%`), `test_stage5_scenario_a.py`, `test_stage6_scenario_b.py` | **PASS** |
| **AC-13** | Missing expected price -> `UNMATCHED` (no guess) | `tests/test_stage7_scenario_c.py::test_scenario_c_normalized_join_preserves_original_name_and_auto_registers` | **PASS** |
| **AC-14** | Excel locked/unavailable -> clear error, no silent data loss | `tests/test_stage4_excel.py::test_excel_result_store_raises_excel_io_error_when_locked`, `test_stage8_orchestration.py` | **PASS** |
| **AC-15** | Browser failure -> screenshot captured & resources cleaned up | `tests/test_stage2_browser.py::test_browser_session_cleans_up_on_exception`, `tests/test_stage9_acceptance.py::test_browser_failure_captures_screenshot_and_cleans_up` | **PASS** |

---

## 2. Live End-to-End Evidence (`run-20261216T040044-d58f4f`)

Command: `.\.venv\Scripts\python.exe -m stock_market_automation.main --scenario all --headless`

- **Scenario A (`PriceReadings`):** Captured 9 live refreshed USD readings (`Exenon UI  Pharma.`: `77.35 -> 76.9 -> 76.25`; `WEX Academy Inc.`: `46.55 -> 45.9 -> 45.45`; `Exxon RPA Corp.`: `80.35 -> 79.9 -> 79.25`).
- **Scenario C (`Decisions`):** Joined all 3 companies against `config/expected_prices.xlsx` (`Exenon`: `76.25` vs `75` -> `SELL`; `WEX`: `45.45` vs `50` -> `BUY`; `Exxon`: `79.25` vs `80` -> `BUY`).
- **Scenario B (`PriceReadings` + `Alerts`):** Monitored all 3 companies in isolated tabs across 3 cycles (30s interval):
  - `WEX Academy Inc.` crossed `< $70` on Cycle 1 (`$45.9`) -> `CROSSING_BELOW` alert logged (Cycles 2–3 suppressed cleanly).
  - `Exenon UI  Pharma.` crossed `< $70` on Cycle 3 (`$65.25`) -> `CROSSING_BELOW` alert logged.
  - `Exxon RPA Corp.` crossed `< $70` on Cycle 3 (`$69.35`) -> `CROSSING_BELOW` alert logged.
- **`RunSummary`:** `companies_found=3`, `readings_succeeded=18`, `readings_failed=0`, `alerts_triggered=3`, `decisions_created=3`, `overall_status=SUCCESS`.

---

## 3. Deferred Stage 10 (AWS) Decisions

Local implementation (Stages 0–9) is complete with zero hidden local business rules. The following Stage 10 items remain intentionally deferred until you explicitly approve AWS deployment:
1. Target AWS account ID and region.
2. Preferred compute runtime (ECS Fargate vs. AWS Lambda container vs. EC2) and EventBridge schedule cadence.
3. Approved alert delivery destination (AWS SNS topic / email / SMS or SES) and S3 bucket / optional public showcase dashboard URL.
