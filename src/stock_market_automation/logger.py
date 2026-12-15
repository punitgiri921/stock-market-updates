"""Rotating file and console logging configuration with RunID tracking (Stage 8).

Imports:
- logging / logging.handlers (Python standard library): provides Logger, console StreamHandler,
  and RotatingFileHandler so log files rotate safely instead of growing forever.
- pathlib.Path (Python standard library): creates the logs/ directory cleanly across OSes.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

PACKAGE_LOGGER_NAME = "stock_market_automation"


class RunIdFilter(logging.Filter):
    """Attach the current ``run_id`` to every log record so multi-run logs stay traceable."""

    def __init__(self, run_id: str) -> None:
        super().__init__()
        self.run_id = run_id

    def filter(self, record: logging.LogRecord) -> bool:
        # Inject run_id attribute so the formatter can always print [run_id]
        record.run_id = self.run_id
        return True


def configure_logging(
    *,
    log_file: str | Path = Path("logs/automation.log"),
    level: str = "INFO",
    run_id: str = "no-run-id",
    console: bool = True,
) -> logging.Logger:
    """Configure rotating file + console logging for ``stock_market_automation``.

    Existing handlers are cleared first so repeated calls (for example inside pytest)
    never produce duplicate log lines.
    """
    log_path = Path(log_file)
    log_path.parent.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(PACKAGE_LOGGER_NAME)
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)
    logger.propagate = False

    # Close and remove any previous handlers to keep logging idempotent across runs/tests
    for old_handler in list(logger.handlers):
        logger.removeHandler(old_handler)
        try:
            old_handler.close()
        except Exception:
            pass

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(run_id)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S%z",
    )
    run_filter = RunIdFilter(run_id)

    # Rotating file handler caps each log file at ~2 MB and keeps up to 5 backups
    file_handler = RotatingFileHandler(
        log_path,
        maxBytes=2_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setLevel(numeric_level)
    file_handler.setFormatter(formatter)
    file_handler.addFilter(run_filter)
    logger.addHandler(file_handler)

    if console:
        console_handler = logging.StreamHandler()
        console_handler.setLevel(numeric_level)
        console_handler.setFormatter(formatter)
        console_handler.addFilter(run_filter)
        logger.addHandler(console_handler)

    return logger
