# Video Script 05: Browser Automation, Lifecycle & Page Inspection

**Target Length:** 11 minutes  
**Modules Covered:** `src/stock_market_automation/browser.py`, `src/stock_market_automation/page_inspector.py`

---

## Teaching Walkthrough (9-Step Flow)
1. **Problem & Why:** Raw HTTP requests (`urllib`/`requests`) only download static HTML (`70.65` and `"Oct 29, 2021"`) and cannot execute the page's JavaScript dropdown or 3-second countdown. Meanwhile, badly managed browsers leave zombie Chrome processes open after crashes.
2. **Simple Explanation (Level 1):** `Browser` is Chrome itself, `BrowserContext` is a clean incognito window, and `Page` is one tab. `BrowserSession` is an automatic light switch (`with` block) that guarantees every tab and browser shuts off even if an exception trips you.
3. **Code Implementation (Level 2):**
   - `BrowserSession` (`browser.py:23`): `__enter__`/`__exit__`, `open()`, `new_page(url)`, `navigate()` wrapping `PlaywrightError` into `NavigationError`, `capture_screenshot()`, `close()`.
   - `page_inspector.py:22–26`: central constants `DROPDOWN_SELECTOR`, `SEARCH_BUTTON_SELECTOR`, `COMPANY_HEADING_SELECTOR`, `PRICE_SELECTOR`, `LAST_UPDATED_SELECTOR`.
   - `inspect_page()` (`page_inspector.py:75`): `_require_visible()`, `page.evaluate(...)` reading `<select>` options, separating placeholder `value="None"`.
4. **Runtime Demo:** Run `.\.venv\Scripts\python.exe -m stock_market_automation.main --inspect --headless` and inspect the saved PNG in `screenshots/`.
5. **Alternatives, Trade-offs & What Could Go Wrong (Level 3):** Playwright vs Selenium; headed debugging vs headless speed; what happens if a button moves (`SelectorError` + `inspect_error_*.png`).

## Review Questions
See [course_outline.md](../course_outline.md#chapter-05--browser-automation).
