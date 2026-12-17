"""Custom exception hierarchy for Stock Market Automation.

Why separate exception classes exist:
- Instead of catching a generic ``Exception``, each layer raises a specific error category
  (configuration, browser navigation, DOM selector, price parsing, stale page, Excel lock,
  or notification). That lets ``main.py`` retry transient web errors while stopping
  immediately on broken configuration or a locked Excel workbook.

Imports:
- Built-in Python ``Exception`` base class only (no external imports).
"""


class StockAutomationError(Exception):
    """Base exception for all stock market automation errors."""


class ConfigurationError(StockAutomationError):
    """Raised when configuration files or CLI overrides are invalid."""


class NavigationError(StockAutomationError):
    """Raised when the browser fails to open or load the target URL."""


class SelectorError(StockAutomationError):
    """Raised when expected DOM controls or fields cannot be located."""


class PriceParseError(StockAutomationError):
    """Raised when a displayed price cannot be parsed as a valid Decimal."""


class StaleDataError(StockAutomationError):
    """Raised when page price and timestamp fail to refresh within the watch window."""


class ExcelIOError(StockAutomationError):
    """Raised when reading or writing an Excel workbook fails (e.g., locked file)."""


class NotificationError(StockAutomationError):
    """Raised when sending an alert notification fails."""


class CloudSyncError(StockAutomationError):
    """Raised when Stage 10 AWS S3 artifact synchronization fails."""
