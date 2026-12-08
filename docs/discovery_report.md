# Stage 0 Discovery Report & Confirmed Requirements Log

**Challenge URL:** `https://rpachallenge.com/assets/rpaStockMarket/index.html`  
**Inspected At:** 2026-12-08 (Playwright Chromium)  
**Page Title:** `RPA Stock Market`

---

## 1. Observed DOM Controls & Selectors

| Control / Field | Actual Selector | Observed Behavior / Notes |
|---|---|---|
| Company dropdown | `select#country` | `<select id="country">` containing 4 `<option>` elements (index 0 is a `"None"` placeholder). |
| Search / Load trigger | `.navbar2 input[type="image"][onclick="GetSelectedValue()"]` | Selecting an option in `select#country` alone does **not** update the displayed company or price. Clicking this search image button runs `GetSelectedValue()`. |
| Displayed company name | `#result` (`h1#result`) | Updated by `GetSelectedValue()` from `e.options[e.selectedIndex].text`. Initial static text on load is `Exenon UI Pharma`. |
| Price section label | `.inneritem1 h6` | Static label `PREMARKET` above the displayed dollar price. |
| Displayed stock price | `#cnt` (`span#cnt` inside `h2`) | Rendered as `$ <span id="cnt">70.65</span>`. Updated on search click and every 3 seconds by `window.setInterval`. |
| Last-updated timestamp | `#CurDate` (`span#CurDate` inside `h5`) | Rendered as `Last Updated: <span id="CurDate">...</span>`. Format: `Dec 8, 2026 4:57:04 PM EST` (browser local date/time with hardcoded `" EST"` suffix). |
| Modal search (unrelated) | `#search_string` + `button[onclick="myfun()"]` | Hidden inside `#myModal`; unrelated to `#country` dropdown workflow. |
| Static decoy fields | `XOM U.S. NYSE`, `0.28 0.41%`, `2.6K`, `Energy 1.20%` | Hardcoded HTML text that does not change when companies are switched. |

---

## 2. Exact Live Dropdown Options (`select#country`)

| Index | Option `text` | Option `value` | Initial `GetSelectedValue()` Price |
|---|---|---|---|
| `0` | `----- Select -----` | `None` | Placeholder (must skip) |
| `1` | `Exenon UI  Pharma.` *(note double space + trailing dot)* | `Exenon UI  Pharma.` | `78` |
| `2` | `WEX Academy Inc.` | `WEX Academy Inc.` | `47` |
| `3` | `Exxon RPA Corp.` | `Exxon RPA Corp.` | `81` |

> **Important normalization finding:** `<option>` 1 has two spaces (`"Exenon UI  Pharma."`) and a trailing period, whereas `#result` `innerText` collapses HTML whitespace to `"Exenon UI Pharma."`, and the specification/Excel config uses `"Exenon UI Pharma"`. Company-name matching must normalize whitespace, case, and trailing punctuation while preserving the original company name in Excel output.

---

## 3. Observed Refresh & Countdown Mechanics

1. **Client-side 3-second timer (`window.setInterval(..., 3000)`):**
   - Every 3 seconds, the page decrements `counter` alternately by `0.65` and `0.45` (rounded to 2 decimals, so trailing zeros may be omitted in HTML, e.g., `75.8`, `76.9`).
   - Writes `counter` to `#cnt` and updates `#CurDate` to the current timestamp + `" EST"`.
2. **Search button reset behavior (`GetSelectedValue()`):**
   - Clicking `.navbar2 input[type="image"]` resets `counter` to the company's starting price (`78`, `47`, or `81`), updates `#result` and `#cnt`, and leaves `#CurDate` unchanged until the next 3-second tick.
   - **Critical Scenario B implication:** Re-clicking the Search button on every 30-second Scenario B poll would reset `Exenon UI Pharma` back to `78` every 30s (it only drops ~`$5.50` in 30s) and prevent it from ever crossing below `$70.00`. Scenario B must select and search `Exenon UI  Pharma.` once (or only if `#result` is not already that company), then poll `#cnt` and `#CurDate` every 30s without resetting.
3. **Site JS edge-case bug (`counter < 32`):**
   - If `counter < 32`, the site JS sets `counter = document.getElementById("country").value` (a string!), causing `counter - 0.65` to produce `NaN` on subsequent ticks. Scraper validation must detect `NaN`/non-numeric prices cleanly rather than crashing.

---

## 4. Confirmed Business Rules & Engineering Decisions

| Decision Area | Confirmed Choice |
|---|---|
| Runtime & dependencies | Python 3.11.7 in `.venv`, Playwright + Chromium, `openpyxl`, `pytest`, `python-dotenv` |
| Scenario A interval & stale detection | `4` seconds between readings + wait for `#CurDate` / `#cnt` change; watch up to `30` seconds and flag `PRICE_NOT_CHANGING` (`STALE_DATA`) if neither changes |
| Scenario B company & threshold | `company_scope: all_discovered` (monitors all dropdown companies including `Exenon UI Pharma` using dedicated per-company browser tabs; per-company overrides via `company_thresholds`, fallback `default_threshold: $70.00`) |
| Scenario B polling & alert policy | `30` seconds poll interval; `crossing_with_recovery` (alert once on `>= threshold -> < threshold`, suppress repeats while `< threshold`, record/alert on recovery `>= threshold`) |
| Scenario B default duration | Configurable `max_cycles: 3` (~60s, captures `$78 -> ~$72.50 -> ~$67.00` crossing) + optional `--duration-seconds` / `--continuous` |
| Scenario C comparison & equality | `actual < expected` -> `BUY`; `actual > expected` -> `SELL`; `actual == expected` -> `HOLD` |
| Scenario C workbook & scope | Create `config/expected_prices.xlsx` + template (`ExpectedPrices` sheet, `USD`); one decision per company using latest valid price captured during run; normalized matching, original company name preserved in output; `auto_register_unmatched: true` appends missing companies as `Active=FALSE` placeholder rows while logging `UNMATCHED` without guessing a decision |
| Execution & output workbook | `--scenario all` runs sequentially (`A -> C -> B`, plus standalone `A`/`B`/`C`); append all runs by `RunID` into `data/output/stock_market_results.xlsx` |
| Notifications & AWS scope | Local console, rotating log, and Excel `Alerts` sheet first (Stages 1–9). Stage 10 AWS deployment (ECS/Lambda + EventBridge + S3 + SNS + optional showcase URL) only after local acceptance and explicit approval |
