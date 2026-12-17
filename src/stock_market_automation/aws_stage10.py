"""AWS S3 artifact synchronization for Stage 10 cloud runs.

Imports:
- logging, pathlib.Path, typing (Python standard library): upload/download paths,
  diagnostic logs, and injectable boto3 client typing for offline unit tests.
- stock_market_automation.config_loader.AwsConfig (internal module): holds bucket,
  object keys, and region settings.
- stock_market_automation.exceptions.CloudSyncError (internal module): cleanly surfaces
  S3 download/upload failures without hiding partial local results.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from stock_market_automation.config_loader import AwsConfig
from stock_market_automation.exceptions import CloudSyncError

logger = logging.getLogger(__name__)


def _is_not_found_error(exc: Exception) -> bool:
    """Detect S3 404 / NoSuchKey cleanly across real botocore and lightweight mocks."""
    code = None
    response = getattr(exc, "response", None)
    if isinstance(response, dict):
        code = response.get("Error", {}).get("Code")
    if code in {"404", "NoSuchKey", "NotFound"}:
        return True
    name = type(exc).__name__
    return name == "NoSuchKey"


class S3ArtifactManager:
    """Syncs input/output workbooks, web showcase HTML, logs, and screenshots with S3."""

    def __init__(self, aws_config: AwsConfig, *, s3_client: Any | None = None) -> None:
        if not aws_config.s3_bucket.strip():
            raise CloudSyncError("AWS S3 bucket is empty; set aws.s3_bucket or AWS_S3_BUCKET.")
        self.aws_config = aws_config
        self._s3_client = s3_client

    def _client(self) -> Any:
        if self._s3_client is None:
            import boto3

            self._s3_client = boto3.client("s3", region_name=self.aws_config.region)
        return self._s3_client

    def _download_if_exists(self, s3_key: str, dest: Path) -> bool:
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._client().download_file(self.aws_config.s3_bucket, s3_key, str(dest))
            logger.info("Downloaded s3://%s/%s -> %s", self.aws_config.s3_bucket, s3_key, dest)
            return True
        except Exception as exc:
            if _is_not_found_error(exc):
                logger.info("No existing object at s3://%s/%s (first run).", self.aws_config.s3_bucket, s3_key)
                return False
            raise CloudSyncError(
                f"Failed downloading s3://{self.aws_config.s3_bucket}/{s3_key}: {exc}"
            ) from exc

    def sync_inputs_from_s3(
        self,
        *,
        expected_prices_path: Path,
        results_workbook_path: Path,
    ) -> dict[str, bool]:
        """Pull prior S3 workbook and target-price sheet if present so cloud history appends cleanly."""
        return {
            "expected_prices": self._download_if_exists(
                self.aws_config.s3_expected_prices_key, expected_prices_path
            ),
            "results_workbook": self._download_if_exists(
                self.aws_config.s3_results_key, results_workbook_path
            ),
        }

    def upload_run_artifacts(
        self,
        *,
        results_workbook_path: Path,
        dashboard_html_path: Path | None = None,
        log_file: Path | None = None,
        screenshots_dir: Path | None = None,
    ) -> dict[str, str]:
        """Push updated Excel workbook, Option A dashboard HTML, logs, and screenshots to S3."""
        client = self._client()
        bucket = self.aws_config.s3_bucket
        uploaded: dict[str, str] = {}

        try:
            if results_workbook_path.is_file():
                xlsx_extra = {
                    "ContentType": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                }
                client.upload_file(
                    str(results_workbook_path),
                    bucket,
                    self.aws_config.s3_results_key,
                    ExtraArgs=xlsx_extra,
                )
                uploaded["results_workbook"] = f"s3://{bucket}/{self.aws_config.s3_results_key}"

                if self.aws_config.s3_downloads_prefix:
                    dl_key = f"{self.aws_config.s3_downloads_prefix}/{results_workbook_path.name}"
                    client.upload_file(
                        str(results_workbook_path),
                        bucket,
                        dl_key,
                        ExtraArgs=xlsx_extra,
                    )
                    uploaded["download_workbook"] = f"s3://{bucket}/{dl_key}"

            if dashboard_html_path is not None and dashboard_html_path.is_file():
                client.upload_file(
                    str(dashboard_html_path),
                    bucket,
                    self.aws_config.s3_dashboard_key,
                    ExtraArgs={
                        "ContentType": "text/html; charset=utf-8",
                        "CacheControl": "no-cache, no-store, must-revalidate",
                    },
                )
                uploaded["dashboard"] = f"s3://{bucket}/{self.aws_config.s3_dashboard_key}"

            if log_file is not None and log_file.is_file():
                log_key = f"logs/{log_file.name}"
                client.upload_file(
                    str(log_file),
                    bucket,
                    log_key,
                    ExtraArgs={"ContentType": "text/plain; charset=utf-8"},
                )
                uploaded["log"] = f"s3://{bucket}/{log_key}"

            if screenshots_dir is not None and screenshots_dir.is_dir():
                for shot in sorted(screenshots_dir.glob("*.png")):
                    shot_key = f"screenshots/{shot.name}"
                    client.upload_file(
                        str(shot),
                        bucket,
                        shot_key,
                        ExtraArgs={"ContentType": "image/png"},
                    )
                    uploaded[f"screenshot:{shot.name}"] = f"s3://{bucket}/{shot_key}"
        except Exception as exc:
            raise CloudSyncError(f"Failed uploading Stage 10 artifacts to S3: {exc}") from exc

        return uploaded
