# Video Script 08: Scenario B — Multi-Tab Monitoring, State Machine & Alerts (Extended Chapter)

**Target Length:** 15 minutes  
**Modules Covered:** `src/stock_market_automation/scenario_b.py`, `src/stock_market_automation/notification.py`  
**Diagrams Used:** `diagrams/data_flow.png` (Part 2 — Animated State Machine)

---

## Teaching Walkthrough (Extended 9-Step Flow)
1. **Problem & Why:** Challenge requirement: monitor Exenon UI Pharma (and automatically any discovered company if configured) every 30 seconds and alert when its price drops strictly below `$70.00`—without resetting the price counter or spamming alerts every 30 seconds.
2. **Simple Explanation (Level 1):**
   - **Why Separate Tabs:** Clicking Search on this site resets the stock's timer back to the start (`$78` for Exenon, `$81` for Exxon). Because Exenon only drops ~`$5.50` in 30 seconds (`$78 -> $72.50`), re-clicking Search every 30s traps it above `$70` forever! Giving each company its own browser tab lets every timer run undisturbed.
   - **Why State Machine Alerts:** Think of a thermostat alarm: it beeps *once* when a freezer crosses above freezing, stays quiet while already warm (no spam!), and logs a *recovery* note when temperature returns to safe levels.
3. **Code Implementation (Level 2):**
   - `_resolve_target_companies()` (`scenario_b.py:81`): supports `company_scope == "all_discovered"` vs `"configured_list"`.
   - Tab isolation setup (`scenario_b.py:135–142`): reuses `initial_page` for index 0, calls `session.new_page(base_url)` for extra companies, and calls `scraper.select_company(tab, company)` **ONCE** per tab!
   - Non-overlapping polling loop (`scenario_b.py:146–240`): reads each tab with `select=False`, saves observation to `PriceReadings`, checks `max_cycles` / `duration_seconds` / `stop_event`, and sleeps `max(0.0, poll_interval_seconds - elapsed)`.
   - `evaluate_alert_transition()` (`scenario_b.py:53–78`):
     - `is_below = price < threshold` (so `$69.99 < $70.00` is `BELOW`; `$70.00 < $70.00` is `AT_OR_ABOVE`).
     - Transitions `UNKNOWN / AT_OR_ABOVE -> BELOW` emit `"CROSSING_BELOW"`.
     - `BELOW -> BELOW` emits `None` (suppresses repeat spam).
     - `BELOW -> AT_OR_ABOVE` under `"crossing_with_recovery"` emits `"RECOVERY"`.
   - `LocalNotifier.send_alert()` (`notification.py:39`): logs & prints `[ALERT:...]`, raising `NotificationError` if unapproved `smtp_enabled`/`sns_enabled` flags are `True`.
   - `finally:` (`scenario_b.py:241–246`) closes all `extra_tabs` cleanly.
4. **Actual Implementation vs. Simplified Illustration:**
   - Note explicitly: `config_loader.py` accepts `"cooldown"` in `VALID_ALERT_MODES`, whereas `evaluate_alert_transition()` currently implements `"every_poll"`, `"crossing_only"`, and `"crossing_with_recovery"` (a great real-world extension exercise!).
5. **Runtime Demonstration:** Show `--dry-run` instant trace (`$78.00 -> $72.50 -> $67.00`) AND live run log `run-20261216T040044-d58f4f` (`WEX` at `$45.9` on Cycle 1, `Exenon` at `$65.25` and `Exxon` at `$69.35` on Cycle 3, zero spam!).
6. **What Could Go Wrong (Level 3):** `NaN` price (`record.status != "OK"`) skips threshold check cleanly so no fake `< $70` alert fires (`AC-12`).

## Review Questions
See [course_outline.md](../course_outline.md#chapter-08--scenario-b-deep-focus).
