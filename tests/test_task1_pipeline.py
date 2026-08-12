import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from pr_decision.cli import _rerender_brief
from pr_decision.pipeline import (
    InvalidUpstreamStateError,
    MissingUpstreamStateError,
    StubChangeMapper,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CASE_PATH = PROJECT_ROOT / "tests" / "fixtures" / "real_pr_smoke.json"


def test_cli_generates_four_schema_valid_artifacts_and_review_brief(tmp_path: Path) -> None:
    output_dir = tmp_path / "smoke"
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(PROJECT_ROOT / "src")

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pr_decision.cli",
            "analyze",
            "--case",
            str(CASE_PATH),
            "--output",
            str(output_dir),
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert {path.name for path in output_dir.iterdir()} == {
        "requirement.json",
        "mapping.json",
        "risk.json",
        "brief.md",
    }

    for artifact_name in ("requirement.json", "mapping.json", "risk.json"):
        artifact = json.loads((output_dir / artifact_name).read_text(encoding="utf-8"))
        assert artifact
        for claim in artifact["claims"]:
            assert 0.0 <= claim["confidence"] <= 1.0
            assert claim["basis"] in {"explicit", "inferred", "tool_observed"}
            assert claim["evidence_ids"]

    mapping = json.loads((output_dir / "mapping.json").read_text(encoding="utf-8"))
    evidence = mapping["evidence"][0]
    assert evidence["file_path"] == "SensReader/python/SensorData.py"
    assert evidence["line_start"] == evidence["line_end"] == 18
    assert evidence["source"] == "diff"
    assert evidence["excerpt_hash"].startswith("sha256:")

    brief = (output_dir / "brief.md").read_text(encoding="utf-8")
    assert "Python 3" in brief
    assert "SensReader/python/SensorData.py" in brief
    assert "## 建议重点确认" in brief


def test_change_mapper_rejects_missing_requirement_state() -> None:
    with pytest.raises(MissingUpstreamStateError, match="RequirementSet"):
        StubChangeMapper().run(requirements=None, patch="valid diff")


def test_rerender_brief_rewrites_an_existing_session_without_model_access(tmp_path: Path) -> None:
    output_dir = tmp_path / "smoke"
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(PROJECT_ROOT / "src")
    subprocess.run(
        [
            sys.executable,
            "-m",
            "pr_decision.cli",
            "analyze",
            "--case",
            str(CASE_PATH),
            "--output",
            str(output_dir),
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        check=True,
    )
    (output_dir / "brief.md").write_text("legacy Brief", encoding="utf-8")

    _rerender_brief(output_dir)

    brief = (output_dir / "brief.md").read_text(encoding="utf-8")
    assert "# 审阅决策简报" in brief
    assert "legacy Brief" not in brief


def test_cli_returns_l0_result_for_a_case_without_a_valid_diff(tmp_path: Path) -> None:
    case_path = tmp_path / "no-diff.json"
    case_path.write_text(
        json.dumps(
            {
                "source": {
                    "pr_url": "https://example.test/pull/1",
                    "base_sha": "base",
                    "head_sha": "head",
                },
                "requirement": {"title": "Initial review", "description": "No change yet."},
            }
        ),
        encoding="utf-8",
    )
    output_dir = tmp_path / "l0"
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(PROJECT_ROOT / "src")

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pr_decision.cli",
            "analyze",
            "--case",
            str(case_path),
            "--output",
            str(output_dir),
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert {path.name for path in output_dir.iterdir()} == {"result.json"}
    degraded_result = json.loads((output_dir / "result.json").read_text(encoding="utf-8"))
    assert degraded_result["input_level"] == "L0"
    assert degraded_result["missing_information"]
    assert degraded_result["safe_recommendations"]
    assert "coverage" not in degraded_result
    assert "risk" not in degraded_result
    assert "reviewer_focus" not in degraded_result


def test_cli_returns_l0_result_for_an_unparseable_case(tmp_path: Path) -> None:
    case_path = tmp_path / "invalid.json"
    case_path.write_text("{not json", encoding="utf-8")
    output_dir = tmp_path / "l0"
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(PROJECT_ROOT / "src")

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pr_decision.cli",
            "analyze",
            "--case",
            str(case_path),
            "--output",
            str(output_dir),
        ],
        cwd=PROJECT_ROOT,
        env=environment,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    degraded_result = json.loads((output_dir / "result.json").read_text(encoding="utf-8"))
    assert degraded_result["input_level"] == "L0"
    assert degraded_result["missing_information"]
    assert degraded_result["safe_recommendations"]


def test_change_mapper_rejects_invalid_requirement_structure() -> None:
    with pytest.raises(InvalidUpstreamStateError, match="RequirementSet"):
        StubChangeMapper().run(
            requirements={"claims": []},
            patch="diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-a\n+b\n",
        )
