"""Custom exception hierarchy for Stock Market Automation."""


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
