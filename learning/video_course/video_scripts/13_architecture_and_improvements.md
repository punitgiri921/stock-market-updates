# Video Script 13: Architecture Retrospective, Improvements & Stage 10 AWS Path

**Target Length:** 11 minutes  
**Modules Covered:** Whole system + `docs/test_report.md` + `architecture_map.md`

---

## Teaching Walkthrough (9-Step Flow)
1. **Problem & Why:** Knowing how to build an application is step one; knowing *where it can improve* and *when NOT to over-engineer* is what makes a senior Python developer.
2. **Reviewing the 11 Architectural Trade-Offs (Level 3):** Walk through the comparison table in [architecture_map.md](../architecture_map.md#4-alternative-implementations--architectural-trade-offs-verified-code-audit):
   - Modular vs single script, Hybrid OOP/Functions, Playwright vs Selenium, Multi-tab vs single-tab, `Decimal` vs `float`, Excel vs SQLite/PostgreSQL, Sync vs `async`, Polling vs WebSockets, Typed vs generic exceptions, DI vs direct imports.
3. **Genuine Improvements Discovered by Reading Real Code:**
   - **High-value fix:** Implement `"cooldown"` tracking in `scenario_b.py` (`evaluate_alert_transition`) or remove `"cooldown"` from `VALID_ALERT_MODES` in `config_loader.py` so validation matches runtime 100%.
   - **High-value scaling improvement:** If retry attempt 2 runs after partial Excel writes in `main.py`, generate a sub-attempt ID or buffer `RunID` suffix so partial attempt-1 rows are distinguishable from attempt-2 rows.
   - **Real-world improvement:** When graduating from this JS-timer site to a real stock API, replace browser polling with `httpx` + `SQLite/PostgreSQL` + async workers.
   - **Unnecessary complexity today:** Adding Kafka, Celery, or microservices for 3 dropdown options would hurt readability without helping.
4. **Future Stage 10 (Optional AWS Roadmap — Documented Only):**
   - Dockerize Playwright Chromium -> ECS Fargate or AWS Lambda container -> EventBridge schedule -> S3 workbook storage -> SNS alerts -> CloudWatch logs.
5. **Final Self-Check Mastery Checklist:** Can you open any file in `src/stock_market_automation/` and answer the 10 developer mastery questions?

## Review Questions
See [course_outline.md](../course_outline.md#chapter-13--architecture-and-improvements).
