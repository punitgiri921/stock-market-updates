"""Playwright Chromium lifecycle management for Stock Market Automation.

Imports:
- datetime, pathlib.Path, typing (Python standard library): timestamp failure screenshots
  and manage paths cleanly.
- playwright.sync_api (third-party ``playwright`` library): launches Chromium, creates isolated
  browser contexts/tabs, navigates pages, and captures PNG evidence.
- stock_market_automation.exceptions.NavigationError (internal module): wraps Playwright
  startup or page-load timeouts into a clear application-level error.
"""

from __future__ import annotations

import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, BrowserContext, Error as PlaywrightError, Page, Playwright, sync_playwright

from stock_market_automation.exceptions import NavigationError


class BrowserSession:
    """Manage a single Playwright Chromium browser and context with guaranteed cleanup."""

    def __init__(
        self,
        *,
        headless: bool = False,
        navigation_timeout_ms: int = 60000,
        screenshots_dir: Path | str = Path("screenshots"),
        playwright_factory: Any = sync_playwright,
    ) -> None:
        self.headless = headless
        self.navigation_timeout_ms = navigation_timeout_ms
        self.screenshots_dir = Path(screenshots_dir)
        self._playwright_factory = playwright_factory
        self._playwright: Playwright | None = None
        self._browser: Browser | None = None
        self._context: BrowserContext | None = None
        self._pages: list[Page] = []

    def __enter__(self) -> BrowserSession:
        self.open()
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        self.close()

    def open(self) -> BrowserSession:
        """Launch Chromium and create an isolated browser context."""
        if self._context is not None:
            return self
        try:
            self._playwright = self._playwright_factory().start()
            launch_kwargs: dict[str, Any] = {"headless": self.headless}
            if sys.platform.startswith("linux"):
                # Prevent 3-tab Chromium crashes inside 64 MB /dev/shm containers (e.g., AWS Fargate).
                launch_kwargs["args"] = ["--disable-dev-shm-usage"]
            self._browser = self._playwright.chromium.launch(**launch_kwargs)
            self._context = self._browser.new_context(viewport={"width": 1280, "height": 900})
            self._context.set_default_timeout(self.navigation_timeout_ms)
            self._context.set_default_navigation_timeout(self.navigation_timeout_ms)
        except Exception as exc:
            self.close()
            raise NavigationError(f"Failed to launch Chromium browser: {exc}") from exc
        return self

    def new_page(self, url: str | None = None) -> Page:
        """Open a new browser tab and optionally navigate to ``url``."""
        if self._context is None:
            raise NavigationError("BrowserSession is not open; call open() or use a 'with' block.")
        page = self._context.new_page()
        self._pages.append(page)
        if url is not None:
            self.navigate(page, url)
        return page

    def navigate(self, page: Page, url: str, ready_selector: str = "select#country") -> None:
        """Navigate ``page`` to ``url`` and wait for DOM readiness."""
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=self.navigation_timeout_ms)
            if ready_selector:
                page.locator(ready_selector).first.wait_for(
                    state="visible",
                    timeout=self.navigation_timeout_ms,
                )
        except PlaywrightError as exc:
            raise NavigationError(f"Failed to load URL '{url}': {exc}") from exc
        except Exception as exc:
            raise NavigationError(f"Unexpected navigation failure for '{url}': {exc}") from exc

    def capture_screenshot(self, page: Page | None, label: str = "diagnostic") -> Path | None:
        """Save a PNG screenshot under ``screenshots_dir``; return path or None on failure."""
        if page is None:
            return None
        try:
            self.screenshots_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            safe_label = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in label)
            target = self.screenshots_dir / f"{safe_label}_{stamp}.png"
            page.screenshot(path=str(target), full_page=True)
            return target
        except Exception:
            return None

    def close(self) -> None:
        """Close all tracked pages, context, browser, and Playwright cleanly."""
        errors: list[Exception] = []
        for page in list(self._pages):
            try:
                page.close()
            except Exception as exc:
                errors.append(exc)
        self._pages.clear()

        for resource_name in ("_context", "_browser"):
            resource = getattr(self, resource_name, None)
            if resource is not None:
                try:
                    resource.close()
                except Exception as exc:
                    errors.append(exc)
                setattr(self, resource_name, None)

        if self._playwright is not None:
            try:
                self._playwright.stop()
            except Exception as exc:
                errors.append(exc)
            self._playwright = None
