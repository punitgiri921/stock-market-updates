"""Notification delivery for Scenario B threshold alerts (Stages 6 and 10).

Imports:
- logging, dataclasses, typing (Python standard library): logs alert events cleanly,
  defines delivery results, and accepts optional injectable AWS SDK clients.
- stock_market_automation.config_loader.NotificationConfig (internal module): checks whether
  external channels (SMTP / AWS SNS) are disabled before dispatching locally.
- stock_market_automation.exceptions.NotificationError (internal module): guards against
  unapproved external notification runs or missing Stage 10 topic configuration.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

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


class SnsNotifier(LocalNotifier):
    """Approved Stage 10 AWS SNS email/message notifier alongside local logging."""

    def __init__(
        self,
        config: NotificationConfig,
        *,
        region: str,
        topic_arn: str,
        emit_stdout: bool = True,
        sns_client: Any | None = None,
    ) -> None:
        super().__init__(config, emit_stdout=emit_stdout)
        clean_arn = topic_arn.strip()
        if not clean_arn.startswith("arn:aws:sns:"):
            raise NotificationError(
                "AWS SNS topic ARN must start with 'arn:aws:sns:' before sending Stage 10 alerts."
            )
        self.region = region
        self.topic_arn = clean_arn
        self._sns_client = sns_client

    def _client(self) -> Any:
        if self._sns_client is None:
            import boto3

            self._sns_client = boto3.client("sns", region_name=self.region)
        return self._sns_client

    def send_alert(self, *, alert_type: str, company: str, message: str) -> AlertDispatchResult:
        """Log alert locally and publish email/notification payload to the approved AWS SNS topic."""
        if self.config.smtp_enabled:
            raise NotificationError("SMTP alerts remain disabled; only approved AWS SNS is enabled.")

        formatted = f"[ALERT:{alert_type}] {company} — {message}"
        logger.warning(formatted)
        if self.emit_stdout:
            print(formatted)
        self.sent_messages.append(formatted)

        subject = f"Stock Alert [{alert_type}]: {company}"[:100]
        body = (
            f"Stock Market Automation Alert\n"
            f"Event: {alert_type}\n"
            f"Company: {company}\n"
            f"Details: {message}\n"
        )
        try:
            self._client().publish(
                TopicArn=self.topic_arn,
                Subject=subject,
                Message=body,
            )
        except Exception as exc:
            raise NotificationError(f"AWS SNS publish failed: {exc}") from exc

        return AlertDispatchResult(delivery_status="SNS_PUBLISHED", channel="sns")
