"""Notification delivery for Scenario B threshold alerts (Stage 6).

Imports:
- logging, dataclasses (Python standard library): logs alert events cleanly and returns
  structured delivery metadata.
- stock_market_automation.config_loader.NotificationConfig (internal module): checks whether
  external channels (SMTP / AWS SNS) are disabled before dispatching.
- stock_market_automation.exceptions.NotificationError (internal module): guards against
  unapproved external notification runs prior to Stage 10.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from stock_market_automation.config_loader import NotificationConfig
from stock_market_automation.exceptions import NotificationError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AlertDispatchResult:
    """Result returned after dispatching an alert event."""

    delivery_status: str
    channel: str


class LocalNotifier:
    """Safe local console/log notifier; external channels stay disabled unless approved."""

    def __init__(self, config: NotificationConfig, *, emit_stdout: bool = True) -> None:
        self.config = config
        self.emit_stdout = emit_stdout
        self.sent_messages: list[str] = []

    def send_alert(self, *, alert_type: str, company: str, message: str) -> AlertDispatchResult:
        """Record an alert locally (and guard against unapproved external channels)."""
        if self.config.smtp_enabled or self.config.sns_enabled:
            raise NotificationError(
                "External notifications (SMTP/SNS) require explicit Stage 10 configuration and approval."
            )

        formatted = f"[ALERT:{alert_type}] {company} — {message}"
        logger.warning(formatted)
        if self.emit_stdout:
            print(formatted)
        self.sent_messages.append(formatted)
        return AlertDispatchResult(delivery_status="LOCAL_LOGGED", channel=self.config.channel)
