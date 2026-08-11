import json
from pathlib import Path

import pytest

from pr_decision.evaluation.dataset import DatasetValidationError, validate_manifest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MANIFEST = PROJECT_ROOT / "datasets" / "showcase" / "manifest.jsonl"


def test_showcase_manifest_freezes_eleven_complete_public_cases() -> None:
    report = validate_manifest(MANIFEST)

    assert report.case_count == 11
    assert report.case_ids == [f"case-{number:03d}" for number in range(1, 12)]
    assert report.distinct_repositories >= 3
    assert report.review_comments_in_inputs == 0
    assert report.code_semantics_frozen_cases == 11
    assert report.code_semantics_pending_cases == 0


def test_validator_rejects_review_comment_leakage(tmp_path: Path) -> None:
    case = json.loads((MANIFEST.parent / "case-001.json").read_text(encoding="utf-8"))
    case["input"]["review_comments"] = ["A maintainer later identified a bug."]
    case_path = tmp_path / "case-001.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")
    manifest_path = tmp_path / "manifest.jsonl"
    manifest_path.write_text(
        json.dumps(
            {
                "case_id": "case-001",
                "case_path": "case-001.json",
                "case_sha256": "0" * 64,
                "repo_url": case["source"]["repo_url"],
                "pr_url": case["source"]["pr_url"],
                "base_sha": case["source"]["base_sha"],
                "head_sha": case["source"]["head_sha"],
                "license_spdx": case["source"]["license"]["spdx_id"],
                "input_level": case["input_level"],
                "size_bucket": case["size_bucket"],
                "scenario_tags": case["scenario_tags"],
            }
        )
        + "\n",
        encoding="utf-8",
    )

    with pytest.raises(DatasetValidationError, match="review comment|Review Comment"):
        validate_manifest(manifest_path)


def test_validator_rejects_incomplete_ground_truth(tmp_path: Path) -> None:
    case = json.loads((MANIFEST.parent / "case-002.json").read_text(encoding="utf-8"))
    case["ground_truth"]["review_focus"] = []
    case_path = tmp_path / "case-002.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="ground truth"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_validator_rejects_frozen_code_semantics_outside_the_changed_diff(tmp_path: Path) -> None:
    case = json.loads((MANIFEST.parent / "case-003.json").read_text(encoding="utf-8"))
    case["ground_truth"]["code_semantics"]["constraints"][0]["line_start"] = 1
    case["ground_truth"]["code_semantics"]["constraints"][0]["line_end"] = 1
    case_path = tmp_path / "case-003.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="code semantics label must cite"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def _single_case_manifest(tmp_path: Path, case: dict, case_path: Path) -> Path:
    import hashlib

    manifest_path = tmp_path / "manifest.jsonl"
    manifest_path.write_text(
        json.dumps(
            {
                "case_id": case["case_id"],
                "case_path": case_path.name,
                "case_sha256": hashlib.sha256(case_path.read_bytes()).hexdigest(),
                "repo_url": case["source"]["repo_url"],
                "pr_url": case["source"]["pr_url"],
                "base_sha": case["source"]["base_sha"],
                "head_sha": case["source"]["head_sha"],
                "license_spdx": case["source"]["license"]["spdx_id"],
                "input_level": case["input_level"],
                "size_bucket": case["size_bucket"],
                "scenario_tags": case["scenario_tags"],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    return manifest_path
