"""Configuration loader and validator for Stock Market Automation.

Imports:
- json, re, dataclasses, decimal.Decimal, pathlib.Path, typing (Python standard library):
  read JSON settings, normalize company names, represent immutable config objects,
  and validate exact monetary thresholds using ``Decimal``.
- stock_market_automation.exceptions.ConfigurationError (internal module):
  fail fast with a clear error whenever config/config.json is missing or invalid.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field, replace
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from stock_market_automation.exceptions import ConfigurationError

VALID_ALERT_MODES = frozenset({"crossing_with_recovery", "crossing_only", "cooldown", "every_poll"})
VALID_COMPANY_SCOPES = frozenset({"all_discovered", "configured_list"})
VALID_EQUAL_DECISIONS = frozenset({"HOLD", "NO ACTION", "SKIP"})
VALID_SCENARIOS = frozenset({"A", "B", "C"})


def normalize_company_name(name: str) -> str:
    """Normalize company name for matching (collapse whitespace, strip punctuation, lowercase)."""
    collapsed = re.sub(r"\s+", " ", name).strip()
    return collapsed.rstrip(".").strip().lower()


@dataclass(frozen=True)
class ApplicationConfig:
    """Browser and application-level configuration."""

    name: str
    base_url: str
    headless: bool
    navigation_timeout_ms: int


@dataclass(frozen=True)
class ScenarioAConfig:
    """Scenario A multi-reading scraping configuration."""

    enabled: bool
    readings_per_company: int
    reading_interval_seconds: int
    stale_watch_seconds: int
    max_parallel_tabs: int = 5


@dataclass(frozen=True)
class ScenarioBConfig:
    """Scenario B threshold monitoring configuration (single or multi-company)."""

    enabled: bool
    company_scope: str
    companies: tuple[str, ...]
    default_threshold: Decimal
    company_thresholds: dict[str, Decimal]
    poll_interval_seconds: int
    max_cycles: int | None
    duration_seconds: int | None
    alert_mode: str

    @property
    def company(self) -> str:
        """Primary configured company name for single-target compatibility."""
        return self.companies[0] if self.companies else ""

    @property
    def threshold(self) -> Decimal:
        """Primary threshold for single-target compatibility."""
        if self.companies:
            return self.threshold_for(self.companies[0])
        return self.default_threshold

    def threshold_for(self, company_name: str) -> Decimal:
        """Return per-company threshold override if configured, else default_threshold."""
        norm = normalize_company_name(company_name)
        for key, value in self.company_thresholds.items():
            if normalize_company_name(key) == norm:
                return value
        return self.default_threshold


@dataclass(frozen=True)
class ScenarioCConfig:
    """Scenario C expected-price comparison configuration."""

    enabled: bool
    expected_prices_file: Path
    worksheet: str
    below_expected_decision: str
    above_expected_decision: str
    equal_decision: str
    evaluation_scope: str
    auto_register_unmatched: bool


@dataclass(frozen=True)
class ExecutionConfig:
    """Orchestration execution settings."""

    all_order: tuple[str, ...]
    dry_run: bool


@dataclass(frozen=True)
class OutputConfig:
    """Excel output configuration."""

    workbook: Path
    save_after_each_reading: bool


@dataclass(frozen=True)
class NotificationConfig:
    """Alert delivery configuration (local by default)."""

    channel: str
    smtp_enabled: bool
    sns_enabled: bool


@dataclass(frozen=True)
class LoggingConfig:
    """Logging destination and verbosity."""

    level: str
    file: Path


@dataclass(frozen=True)
class AwsConfig:
    """Optional Stage 10 AWS cloud deployment & static web showcase settings."""

    enabled: bool = False
    region: str = "ap-southeast-2"
    s3_bucket: str = ""
    s3_results_key: str = "output/stock_market_results.xlsx"
    s3_expected_prices_key: str = "input/expected_prices.xlsx"
    s3_dashboard_key: str = "index.html"
    s3_downloads_prefix: str = "downloads"
    sns_topic_arn: str = ""
    schedule_cron_utc: str = "cron(30 3 * * ? *)"
    schedule_description: str = "9:00 AM IST daily"


@dataclass(frozen=True)
class AppConfig:
    """Top-level validated configuration container."""

    application: ApplicationConfig
    scenario_a: ScenarioAConfig
    scenario_b: ScenarioBConfig
    scenario_c: ScenarioCConfig
    execution: ExecutionConfig
    output: OutputConfig
    notifications: NotificationConfig
    logging: LoggingConfig
    aws: AwsConfig = field(default_factory=AwsConfig)


def _require_section(raw: dict[str, Any], key: str) -> dict[str, Any]:
    value = raw.get(key)
    if not isinstance(value, dict):
        raise ConfigurationError(f"Missing or invalid config section: '{key}'")
    return value


def _parse_positive_int(value: Any, field_name: str, allow_none: bool = False) -> int | None:
    if value is None and allow_none:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ConfigurationError(f"'{field_name}' must be a positive integer, got {value!r}")
    return value


def _parse_decimal(value: Any, field_name: str) -> Decimal:
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ConfigurationError(f"'{field_name}' must be a valid decimal, got {value!r}") from exc
    if not parsed.is_finite() or parsed <= Decimal("0"):
        raise ConfigurationError(f"'{field_name}' must be > 0, got {parsed}")
    return parsed


def _parse_scenario_b(b_raw: dict[str, Any]) -> ScenarioBConfig:
    alert_mode = str(b_raw.get("alert_mode", ""))
    if alert_mode not in VALID_ALERT_MODES:
        raise ConfigurationError(
            f"'scenario_b.alert_mode' must be one of {sorted(VALID_ALERT_MODES)}, got {alert_mode!r}"
        )

    company_scope = str(b_raw.get("company_scope", "configured_list"))
    if company_scope not in VALID_COMPANY_SCOPES:
        raise ConfigurationError(
            f"'scenario_b.company_scope' must be one of {sorted(VALID_COMPANY_SCOPES)}, got {company_scope!r}"
        )

    raw_companies = b_raw.get("companies")
    if raw_companies is None and "company" in b_raw:
        raw_companies = [b_raw["company"]]
    if not isinstance(raw_companies, list):
        raise ConfigurationError("'scenario_b.companies' must be a list of company names")
    companies = tuple(str(c).strip() for c in raw_companies if str(c).strip())
    if company_scope == "configured_list" and not companies:
        raise ConfigurationError("'scenario_b.companies' must not be empty when company_scope='configured_list'")

    raw_default_threshold = b_raw.get("default_threshold", b_raw.get("threshold"))
    default_threshold = _parse_decimal(raw_default_threshold, "scenario_b.default_threshold")

    raw_overrides = b_raw.get("company_thresholds", {})
    if not isinstance(raw_overrides, dict):
        raise ConfigurationError("'scenario_b.company_thresholds' must be a JSON object")
    company_thresholds: dict[str, Decimal] = {}
    for comp_key, comp_val in raw_overrides.items():
        clean_key = str(comp_key).strip()
        if not clean_key:
            raise ConfigurationError("'scenario_b.company_thresholds' contains an empty company key")
        company_thresholds[clean_key] = _parse_decimal(
            comp_val, f"scenario_b.company_thresholds[{clean_key!r}]"
        )

    return ScenarioBConfig(
        enabled=bool(b_raw.get("enabled", True)),
        company_scope=company_scope,
        companies=companies,
        default_threshold=default_threshold,
        company_thresholds=company_thresholds,
        poll_interval_seconds=_parse_positive_int(
            b_raw.get("poll_interval_seconds"), "scenario_b.poll_interval_seconds"
        )
        or 30,
        max_cycles=_parse_positive_int(
            b_raw.get("max_cycles"), "scenario_b.max_cycles", allow_none=True
        ),
        duration_seconds=_parse_positive_int(
            b_raw.get("duration_seconds"), "scenario_b.duration_seconds", allow_none=True
        ),
        alert_mode=alert_mode,
    )


def _parse_aws(aws_raw: Any) -> AwsConfig:
    if not isinstance(aws_raw, dict):
        raise ConfigurationError("'aws' config section must be a JSON object")
    region = str(aws_raw.get("region", "ap-southeast-2")).strip()
    if not region:
        raise ConfigurationError("'aws.region' must not be blank")
    return AwsConfig(
        enabled=bool(aws_raw.get("enabled", False)),
        region=region,
        s3_bucket=str(aws_raw.get("s3_bucket", "")).strip(),
        s3_results_key=str(aws_raw.get("s3_results_key", "output/stock_market_results.xlsx")).strip()
        or "output/stock_market_results.xlsx",
        s3_expected_prices_key=str(aws_raw.get("s3_expected_prices_key", "input/expected_prices.xlsx")).strip()
        or "input/expected_prices.xlsx",
        s3_dashboard_key=str(aws_raw.get("s3_dashboard_key", "index.html")).strip() or "index.html",
        s3_downloads_prefix=str(aws_raw.get("s3_downloads_prefix", "downloads")).strip().strip("/"),
        sns_topic_arn=str(aws_raw.get("sns_topic_arn", "")).strip(),
        schedule_cron_utc=str(aws_raw.get("schedule_cron_utc", "cron(30 3 * * ? *)")).strip(),
        schedule_description=str(aws_raw.get("schedule_description", "9:00 AM IST daily")).strip(),
    )


def _env_flag(value: str | None) -> bool | None:
    if value is None or not value.strip():
        return None
    norm = value.strip().lower()
    if norm in {"1", "true", "yes", "on"}:
        return True
    if norm in {"0", "false", "no", "off"}:
        return False
    return None


def apply_aws_env_overrides(config: AppConfig) -> AppConfig:
    """Apply optional Stage 10 environment variable overrides without mutating config.json."""
    aws_cfg = config.aws
    notif_cfg = config.notifications

    region = os.environ.get("AWS_REGION", "").strip() or os.environ.get("AWS_DEFAULT_REGION", "").strip()
    if region:
        aws_cfg = replace(aws_cfg, region=region)
    bucket = os.environ.get("AWS_S3_BUCKET", "").strip()
    if bucket:
        aws_cfg = replace(aws_cfg, s3_bucket=bucket)
    topic_arn = os.environ.get("AWS_SNS_TOPIC_ARN", "").strip()
    if topic_arn:
        aws_cfg = replace(aws_cfg, sns_topic_arn=topic_arn)

    aws_flag = _env_flag(os.environ.get("STAGE10_AWS_ENABLED"))
    if aws_flag is not None:
        aws_cfg = replace(aws_cfg, enabled=aws_flag)

    sns_flag = _env_flag(os.environ.get("STAGE10_SNS_ENABLED"))
    if sns_flag is not None:
        notif_cfg = replace(
            notif_cfg,
            sns_enabled=sns_flag,
            channel="sns" if sns_flag else notif_cfg.channel,
        )

    return replace(config, aws=aws_cfg, notifications=notif_cfg)


def load_config(config_path: str | Path = "config/config.json") -> AppConfig:
    """Load and validate JSON configuration from disk."""
    path = Path(config_path)
    if not path.is_file():
        raise ConfigurationError(f"Configuration file not found: {path}")

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigurationError(f"Invalid JSON in {path}: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigurationError(f"Configuration root in {path} must be a JSON object")

    app_raw = _require_section(raw, "application")
    a_raw = _require_section(raw, "scenario_a")
    b_raw = _require_section(raw, "scenario_b")
    c_raw = _require_section(raw, "scenario_c")
    exec_raw = _require_section(raw, "execution")
    out_raw = _require_section(raw, "output")
    notif_raw = _require_section(raw, "notifications")
    log_raw = _require_section(raw, "logging")

    base_url = str(app_raw.get("base_url", "")).strip()
    if not base_url.startswith(("http://", "https://")):
        raise ConfigurationError(f"'application.base_url' must be an HTTP(S) URL, got {base_url!r}")

    equal_decision = str(c_raw.get("equal_decision", ""))
    if equal_decision not in VALID_EQUAL_DECISIONS:
        raise ConfigurationError(
            f"'scenario_c.equal_decision' must be one of {sorted(VALID_EQUAL_DECISIONS)}, got {equal_decision!r}"
        )

    all_order_raw = exec_raw.get("all_order")
    if not isinstance(all_order_raw, list) or not all_order_raw:
        raise ConfigurationError("'execution.all_order' must be a non-empty list of scenario codes")
    all_order = tuple(str(item).upper() for item in all_order_raw)
    if any(item not in VALID_SCENARIOS for item in all_order):
        raise ConfigurationError(f"'execution.all_order' contains invalid scenario code: {all_order}")

    return AppConfig(
        application=ApplicationConfig(
            name=str(app_raw.get("name", "stock_market_automation")),
            base_url=base_url,
            headless=bool(app_raw.get("headless", False)),
            navigation_timeout_ms=_parse_positive_int(
                app_raw.get("navigation_timeout_ms"), "application.navigation_timeout_ms"
            )
            or 60000,
        ),
        scenario_a=ScenarioAConfig(
            enabled=bool(a_raw.get("enabled", True)),
            readings_per_company=_parse_positive_int(
                a_raw.get("readings_per_company"), "scenario_a.readings_per_company"
            )
            or 3,
            reading_interval_seconds=_parse_positive_int(
                a_raw.get("reading_interval_seconds"), "scenario_a.reading_interval_seconds"
            )
            or 4,
            stale_watch_seconds=_parse_positive_int(
                a_raw.get("stale_watch_seconds"), "scenario_a.stale_watch_seconds"
            )
            or 30,
            max_parallel_tabs=_parse_positive_int(
                a_raw.get("max_parallel_tabs", 5), "scenario_a.max_parallel_tabs"
            )
            or 5,
        ),
        scenario_b=_parse_scenario_b(b_raw),
        scenario_c=ScenarioCConfig(
            enabled=bool(c_raw.get("enabled", True)),
            expected_prices_file=Path(str(c_raw.get("expected_prices_file", "config/expected_prices.xlsx"))),
            worksheet=str(c_raw.get("worksheet", "ExpectedPrices")),
            below_expected_decision=str(c_raw.get("below_expected_decision", "BUY")),
            above_expected_decision=str(c_raw.get("above_expected_decision", "SELL")),
            equal_decision=equal_decision,
            evaluation_scope=str(c_raw.get("evaluation_scope", "latest_valid_per_company")),
            auto_register_unmatched=bool(c_raw.get("auto_register_unmatched", True)),
        ),
        execution=ExecutionConfig(
            all_order=all_order,
            dry_run=bool(exec_raw.get("dry_run", False)),
        ),
        output=OutputConfig(
            workbook=Path(str(out_raw.get("workbook", "data/output/stock_market_results.xlsx"))),
            save_after_each_reading=bool(out_raw.get("save_after_each_reading", True)),
        ),
        notifications=NotificationConfig(
            channel=str(notif_raw.get("channel", "local")),
            smtp_enabled=bool(notif_raw.get("smtp_enabled", False)),
            sns_enabled=bool(notif_raw.get("sns_enabled", False)),
        ),
        logging=LoggingConfig(
            level=str(log_raw.get("level", "INFO")).upper(),
            file=Path(str(log_raw.get("file", "logs/automation.log"))),
        ),
        aws=_parse_aws(raw.get("aws", {})),
    )
