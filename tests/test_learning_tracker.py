"""Tests for learning_state.json and local HTML learning tracker generator."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from build_learning_tracker import build_trackers, render_html  # noqa: E402


def test_learning_state_structure():
    state = json.loads((ROOT_DIR / "learning_state.json").read_text(encoding="utf-8"))
    assert state["coaching_mode"] == "Build + Teach + Gate"
    assert state["current_stage"] >= 9
    assert len(state["stages"]) == 11  # Stages 0..10
    assert state["stages"][0]["status"] == "DONE"
    assert state["stages"][1]["status"] == "DONE"
    assert state["stages"][2]["status"] == "DONE"
    assert state["stages"][3]["status"] == "DONE"
    assert state["stages"][4]["status"] == "DONE"
    assert state["stages"][5]["status"] == "DONE"
    assert state["stages"][6]["status"] == "DONE"
    assert state["stages"][7]["status"] == "DONE"
    assert state["stages"][8]["status"] == "DONE"
    assert state["stages"][9]["status"] == "DONE"
    assert state["stages"][10]["status"] in {"OPTIONAL", "IN_PROGRESS", "DONE"}
    assert len(state["technical_questions"]) >= 9
    assert len(state["failure_scenarios"]) >= 5


def test_build_trackers_creates_both_html_files(tmp_path: Path):
    state_path = ROOT_DIR / "learning_state.json"
    written = build_trackers(state_path=state_path, out_dir=tmp_path)
    names = {p.name for p in written}
    assert names == {"stock_market_learning_tracker.html", "index.html"}

    content = (tmp_path / "stock_market_learning_tracker.html").read_text(encoding="utf-8")
    assert "Stock Market Automation" in content
    assert "Exenon UI  Pharma." in content
    assert "Plain English (Start Here)" in content
    assert "Technical Details" in content
    assert "TQ-01" in content
    assert "FS-01" in content
    assert "switchTab" in content
    assert "openDeepDive" in content
    assert "step-cards" in content
    assert "ui-pill" in content
    assert "cmd-part-card" in content
    assert "aws-toggle" in content
    assert "aws-step-card" in content
    assert "aws-toggle-all-btn" in content
    assert "STAGE10_AWS_ENABLED" in content
    assert 'data-mode="dark"' in content and 'data-mode="light"' in content
    assert 'id="ds-slider"' in content
    assert ':root[data-theme="light"]' in content
    assert "docs/iam_roles_project_flow.jpg" in content
    assert "docs/aws_s3_docker_ecr_flow.jpg" in content
    assert "Core IAM Building Blocks (Textual Guide)" in content
    assert "Policy Attachment Flow (Lifecycle" in content
    assert "How All Three Connect Together" in content
    assert content.count('<img src="docs/aws_architecture_flow.png"') == 2  # TQ-12 card + top of AWS tab
    assert content.count("<img ") == 5  # the 2 above + scenarios guide + ECR flow + IAM roles flow
    assert render_html(json.loads(state_path.read_text(encoding="utf-8"))) == content
