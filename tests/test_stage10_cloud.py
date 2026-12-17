"""Stage 10 cloud module unit tests (S3 sync, SNS alerts, Option A HTML dashboard, AWS config)."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from stock_market_automation.aws_stage10 import S3ArtifactManager
from stock_market_automation.config_loader import (
    AwsConfig,
    NotificationConfig,
    apply_aws_env_overrides,
    load_config,
)
from stock_market_automation.dashboard_builder import build_dashboard_html
from stock_market_automation.exceptions import CloudSyncError, ExcelIOError, NotificationError
from stock_market_automation.excel_handler import (
    AlertEventRow,
    DecisionRow,
    ExcelResultStore,
    PriceReadingRow,
    RunSummaryRow,
    create_expected_prices_template,
)
from stock_market_automation.main import main
from stock_market_automation.notification import LocalNotifier, SnsNotifier


def test_aws_config_defaults_and_env_overrides(monkeypatch):
    cfg = load_config("config/config.json")
    assert cfg.aws.enabled is False
    assert cfg.aws.region == "ap-southeast-2"
    assert cfg.aws.schedule_cron_utc == "cron(30 3 * * ? *)"
    assert cfg.aws.schedule_description == "9:00 AM IST daily"

    monkeypatch.setenv("AWS_REGION", "ap-southeast-2")
    monkeypatch.setenv("AWS_S3_BUCKET", "punit-stock-automation-demo")
    monkeypatch.setenv("AWS_SNS_TOPIC_ARN", "arn:aws:sns:ap-southeast-2:218133495149:stock-alerts")
    monkeypatch.setenv("STAGE10_AWS_ENABLED", "true")
    monkeypatch.setenv("STAGE10_SNS_ENABLED", "true")

    updated = apply_aws_env_overrides(cfg)
    assert updated.aws.enabled is True
    assert updated.aws.s3_bucket == "punit-stock-automation-demo"
    assert updated.aws.sns_topic_arn.endswith(":stock-alerts")
    assert updated.notifications.sns_enabled is True
    assert updated.notifications.channel == "sns"


def test_sns_notifier_validates_arn_and_publishes_via_client():
    with pytest.raises(NotificationError, match="arn:aws:sns:"):
        SnsNotifier(
            NotificationConfig(channel="sns", smtp_enabled=False, sns_enabled=True),
            region="ap-south-1",
            topic_arn="invalid-topic",
            emit_stdout=False,
        )

    fake_sns = MagicMock()
    notifier = SnsNotifier(
        NotificationConfig(channel="sns", smtp_enabled=False, sns_enabled=True),
        region="ap-south-1",
        topic_arn="arn:aws:sns:ap-south-1:218133495149:stock-alerts",
        emit_stdout=False,
        sns_client=fake_sns,
    )
    res = notifier.send_alert(
        alert_type="CROSSING_BELOW",
        company="Exenon UI  Pharma.",
        message="Price dropped to $67.00 (strictly below $70.00).",
    )
    assert res.delivery_status == "SNS_PUBLISHED"
    assert res.channel == "sns"
    fake_sns.publish.assert_called_once()
    call_kw = fake_sns.publish.call_args.kwargs
    assert call_kw["TopicArn"] == "arn:aws:sns:ap-south-1:218133495149:stock-alerts"
    assert "Exenon UI  Pharma." in call_kw["Subject"]

    # LocalNotifier still blocks unapproved external flags even alongside Stage 10 support
    local = LocalNotifier(
        NotificationConfig(channel="sns", smtp_enabled=False, sns_enabled=True),
        emit_stdout=False,
    )
    with pytest.raises(NotificationError, match="explicit Stage 10"):
        local.send_alert(alert_type="CROSSING_BELOW", company="X", message="test")


def test_s3_sync_downloads_tolerating_first_run_404_and_uploads_artifacts(tmp_path: Path):
    with pytest.raises(CloudSyncError, match="bucket"):
        S3ArtifactManager(AwsConfig(enabled=True, s3_bucket=""))

    class FakeNoSuchKey(Exception):
        response = {"Error": {"Code": "404"}}

    fake_s3 = MagicMock()
    fake_s3.download_file.side_effect = [None, FakeNoSuchKey("missing")]

    aws_cfg = AwsConfig(enabled=True, region="ap-south-1", s3_bucket="demo-bucket")
    mgr = S3ArtifactManager(aws_cfg, s3_client=fake_s3)

    exp_path = tmp_path / "expected.xlsx"
    res_path = tmp_path / "results.xlsx"
    sync_map = mgr.sync_inputs_from_s3(
        expected_prices_path=exp_path,
        results_workbook_path=res_path,
    )
    assert sync_map == {"expected_prices": True, "results_workbook": False}

    # Prepare local outputs to upload
    res_path.write_bytes(b"xlsx-stub")
    dash_path = tmp_path / "dashboard.html"
    dash_path.write_text("<html>ok</html>", encoding="utf-8")
    log_path = tmp_path / "automation.log"
    log_path.write_text("run log line", encoding="utf-8")
    shot_dir = tmp_path / "screenshots"
    shot_dir.mkdir()
    (shot_dir / "err.png").write_bytes(b"png-stub")

    uploaded = mgr.upload_run_artifacts(
        results_workbook_path=res_path,
        dashboard_html_path=dash_path,
        log_file=log_path,
        screenshots_dir=shot_dir,
    )
    assert uploaded["results_workbook"] == "s3://demo-bucket/output/stock_market_results.xlsx"
    assert uploaded["download_workbook"] == "s3://demo-bucket/downloads/results.xlsx"
    assert uploaded["dashboard"] == "s3://demo-bucket/index.html"
    assert uploaded["log"] == "s3://demo-bucket/logs/automation.log"
    assert uploaded["screenshot:err.png"] == "s3://demo-bucket/screenshots/err.png"


def test_dashboard_builder_renders_latest_tabs_and_disclaimer(tmp_path: Path):
    missing_html = tmp_path / "missing.html"
    with pytest.raises(ExcelIOError):
        build_dashboard_html(tmp_path / "does_not_exist.xlsx", missing_html)

    wb_path = tmp_path / "results.xlsx"
    store = ExcelResultStore(wb_path)
    store.append_price_reading(
        PriceReadingRow(
            run_id="run-s10-1",
            scenario="A",
            company="Exenon UI  Pharma.",
            reading_no=1,
            price=Decimal("76.25"),
            currency="USD",
            page_last_updated="Dec 17, 2026 9:00:05 AM EST",
            captured_at="2026-12-17T09:00:05+05:30",
            status="OK",
        )
    )
    store.append_alert_event(
        AlertEventRow(
            run_id="run-s10-1",
            company="Exenon UI  Pharma.",
            price=Decimal("68.50"),
            threshold=Decimal("70.00"),
            alert_type="CROSSING_BELOW",
            page_last_updated="Dec 17, 2026 9:01:05 AM EST",
            captured_at="2026-12-17T09:01:05+05:30",
            delivery_status="SNS_PUBLISHED",
            message="Price dropped to $68.50 (strictly below $70.00).",
        )
    )
    store.append_decision(
        DecisionRow(
            run_id="run-s10-1",
            company="Exenon UI  Pharma.",
            actual_price=Decimal("76.25"),
            expected_price=Decimal("75.00"),
            difference=Decimal("1.25"),
            difference_pct=Decimal("1.67"),
            decision="SELL",
            page_last_updated="Dec 17, 2026 9:00:05 AM EST",
            captured_at="2026-12-17T09:00:05+05:30",
            status="OK",
        )
    )
    store.append_run_summary(
        RunSummaryRow(
            run_id="run-s10-1",
            started_at="2026-12-17T09:00:00+05:30",
            ended_at="2026-12-17T09:01:10+05:30",
            scenario="all",
            companies_found=1,
            readings_succeeded=2,
            readings_failed=0,
            alerts_triggered=1,
            decisions_created=1,
            overall_status="SUCCESS",
        )
    )

    out_html = build_dashboard_html(
        wb_path,
        tmp_path / "dash.html",
        workbook_download_href="downloads/results.xlsx",
        schedule_label="9:00 AM IST daily",
    )
    html_text = out_html.read_text(encoding="utf-8")
    assert "run-s10-1" in html_text
    assert "9:00 AM IST daily" in html_text
    assert "SNS_PUBLISHED" in html_text
    assert "SELL" in html_text
    assert "downloads/results.xlsx" in html_text
    assert "<strong>not</strong> financial or investment advice" in html_text.lower()


def test_cli_dry_run_with_build_dashboard_creates_html(tmp_path: Path):
    exp_xlsx = tmp_path / "expected.xlsx"
    create_expected_prices_template(exp_xlsx)
    out_xlsx = tmp_path / "dry_results.xlsx"
    out_html = tmp_path / "dashboard.html"
    log_file = tmp_path / "dry.log"

    raw = json.loads(Path("config/config.json").read_text(encoding="utf-8"))
    raw["scenario_c"]["expected_prices_file"] = str(exp_xlsx)
    raw["output"]["workbook"] = str(out_xlsx)
    raw["logging"]["file"] = str(log_file)
    cfg_path = tmp_path / "cfg.json"
    cfg_path.write_text(json.dumps(raw), encoding="utf-8")

    code = main(
        [
            "--config",
            str(cfg_path),
            "--scenario",
            "all",
            "--dry-run",
            "--build-dashboard",
            "--dashboard-output",
            str(out_html),
        ]
    )
    assert code == 0
    assert out_xlsx.is_file()
    assert out_html.is_file()
    assert "CROSSING_BELOW" in out_html.read_text(encoding="utf-8")
