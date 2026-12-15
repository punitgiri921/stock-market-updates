# Video Script 04: Configuration & Fail-Fast Validation

**Target Length:** 9 minutes  
**Modules Covered:** `config/config.json`, `src/stock_market_automation/config_loader.py`, `.env.example`

---

## Teaching Walkthrough (9-Step Flow)
1. **Problem & Why:** Hardcoding URLs, `$70.00`, or `30` seconds inside business logic forces risky code edits—and silent typos (like `"seventy"`) would crash halfway through a 2-minute browser run.
2. **Simple Explanation (Level 1):** Checking a pre-flight checklist before takeoff. `config.json` is the flight plan; `config_loader.py` verifies every number and setting in milliseconds before Chrome even opens.
3. **Code Implementation (Level 2):**
   - `normalize_company_name(name)` (`config_loader.py:28`): regex `\s+` collapse, `.rstrip(".")`, `.lower()` — explain `"Exenon UI  Pharma."` -> `"exenon ui pharma"`.
   - Frozen dataclasses (`@dataclass(frozen=True)`): `ApplicationConfig`, `ScenarioAConfig`, `ScenarioBConfig` (including `threshold_for()` lookup), `ScenarioCConfig`, `AppConfig`.
   - `_parse_decimal()` & `_parse_positive_int()` raising `ConfigurationError`.
4. **Runtime Demo:** Run `python -m stock_market_automation.main --check-config` and show exit code `2` on an invalid temp config (`test_invalid_threshold_raises_configuration_error`).
5. **Alternatives, Trade-offs & Failure Scenarios (Level 3):** JSON + dataclasses vs raw `dict` globals vs Pydantic; `.env` secrets separation (`SMTP_PASSWORD`, `AWS_SNS_TOPIC_ARN`).

## Review Questions
See [course_outline.md](../course_outline.md#chapter-04--configuration).
