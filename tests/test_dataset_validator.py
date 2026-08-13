import json
from pathlib import Path

import pytest

from pr_decision.evaluation.dataset import DatasetValidationError, validate_manifest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MANIFEST = PROJECT_ROOT / "datasets" / "showcase" / "manifest.jsonl"
BUSINESS_SEMANTICS_MANIFEST = (
    PROJECT_ROOT / "datasets" / "business-semantics" / "manifest.jsonl"
)


def test_showcase_manifest_freezes_eleven_complete_public_cases() -> None:
    report = validate_manifest(MANIFEST)

    assert report.case_count == 11
    assert report.case_ids == [f"case-{number:03d}" for number in range(1, 12)]
    assert report.distinct_repositories >= 3
    assert report.review_comments_in_inputs == 0
    assert report.code_semantics_frozen_cases == 11
    assert report.code_semantics_pending_cases == 0


def test_business_semantics_manifest_freezes_only_currently_eligible_public_cases() -> None:
    report = validate_manifest(BUSINESS_SEMANTICS_MANIFEST)

    assert report.case_count == 23
    assert report.case_ids == [f"case-{number:03d}" for number in range(1, 24)]
    assert report.distinct_repositories >= 13
    assert report.review_comments_in_inputs == 0

    cases = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(BUSINESS_SEMANTICS_MANIFEST.parent.glob("case-*.json"))
    ]
    assert sum(case["input_level"] == "L1" for case in cases) == 12
    assert sum(case["input_level"] == "L2" for case in cases) == 11
    assert all(case["ground_truth"]["trace_annotation_version"] == "1" for case in cases)
    assert all(
        focus["evidence_id"].startswith("GT-FOCUS-")
        for case in cases
        for focus in case["ground_truth"]["review_focus"]
    )
    requirements = [
        requirement
        for case in cases
        for requirement in case["ground_truth"]["requirement_points"]
    ]
    assert len(requirements) == 32
    assert all(requirement["atomicity"] == "atomic" for requirement in requirements)
    assert all(
        case["ground_truth"]["trace_annotation_migration"]["model_outputs_used"] is False
        and case["ground_truth"]["trace_annotation_migration"]["session_outputs_used"] is False
        for case in cases
    )


def test_trace_annotated_business_cases_freeze_atomic_requirement_obligations() -> None:
    cases = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(BUSINESS_SEMANTICS_MANIFEST.parent.glob("case-*.json"))
    ]
    case_003 = next(case for case in cases if case["case_id"] == "case-003")

    assert [
        requirement["evidence_id"] for requirement in case_003["ground_truth"]["requirement_points"]
    ] == ["GT-REQ-001", "GT-REQ-002", "GT-REQ-003"]
    assert all(
        requirement["atomicity"] == "atomic"
        for requirement in case_003["ground_truth"]["requirement_points"]
    )


def test_trace_annotated_case_requires_stable_focus_ids(tmp_path: Path) -> None:
    case = json.loads(
        (BUSINESS_SEMANTICS_MANIFEST.parent / "case-001.json").read_text(encoding="utf-8")
    )
    case["ground_truth"]["trace_annotation_version"] = "1"
    case["ground_truth"]["review_focus"][0].pop("evidence_id")
    case_path = tmp_path / "case-001.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="stable GT-FOCUS evidence_id"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_trace_annotated_case_rejects_non_atomic_requirement_labels(tmp_path: Path) -> None:
    case = json.loads(
        (BUSINESS_SEMANTICS_MANIFEST.parent / "case-001.json").read_text(encoding="utf-8")
    )
    case["ground_truth"]["requirement_points"][0]["atomicity"] = "composite"
    case_path = tmp_path / "case-001.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="independently atomic"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_trace_annotated_case_requires_output_blind_migration_record(tmp_path: Path) -> None:
    case = json.loads(
        (BUSINESS_SEMANTICS_MANIFEST.parent / "case-001.json").read_text(encoding="utf-8")
    )
    case["ground_truth"].pop("trace_annotation_migration")
    case_path = tmp_path / "case-001.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="output-blind migration record"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_trace_annotated_case_requires_every_requirement_to_reach_mapping_and_focus(
    tmp_path: Path,
) -> None:
    case = json.loads(
        (BUSINESS_SEMANTICS_MANIFEST.parent / "case-001.json").read_text(encoding="utf-8")
    )
    case["ground_truth"]["trace_annotation_version"] = "1"
    case["ground_truth"]["requirement_points"][0]["atomicity"] = "atomic"
    case["ground_truth"]["requirement_points"].append(
        {
            "evidence_id": "GT-REQ-002",
            "statement": "A second atomic requirement must remain traceable.",
            "atomicity": "atomic",
        }
    )
    case["ground_truth"]["review_focus"][0]["evidence_id"] = "GT-FOCUS-001"
    case_path = tmp_path / "case-001.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="every requirement must reach mapping and focus"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_trace_annotated_focus_must_cite_a_mapping_that_supports_its_requirement(
    tmp_path: Path,
) -> None:
    case = json.loads(
        (BUSINESS_SEMANTICS_MANIFEST.parent / "case-001.json").read_text(encoding="utf-8")
    )
    case["ground_truth"]["trace_annotation_version"] = "1"
    case["ground_truth"]["requirement_points"][0]["atomicity"] = "atomic"
    case["ground_truth"]["requirement_points"].append(
        {
            "evidence_id": "GT-REQ-002",
            "statement": "A second atomic requirement must remain traceable.",
            "atomicity": "atomic",
        }
    )
    case["ground_truth"]["mapping"].append(
        {
            **case["ground_truth"]["mapping"][0],
            "evidence_id": "GT-CODE-002",
            "requirement_evidence_ids": ["GT-REQ-002"],
        }
    )
    focus = case["ground_truth"]["review_focus"][0]
    focus["evidence_id"] = "GT-FOCUS-001"
    focus["evidence_ids"] = ["GT-REQ-002", "GT-CODE-001"]
    case["ground_truth"]["review_focus"].append(
        {
            "evidence_id": "GT-FOCUS-002",
            "question": "Does the first requirement use its own supporting mapping?",
            "evidence_ids": ["GT-REQ-001", "GT-CODE-002"],
        }
    )
    case_path = tmp_path / "case-001.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="focus trace relationship is inconsistent"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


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


def test_validator_requires_requirement_label_origin(tmp_path: Path) -> None:
    case = json.loads((MANIFEST.parent / "case-002.json").read_text(encoding="utf-8"))
    case["ground_truth"].pop("requirement_label_origin")
    case_path = tmp_path / "case-002.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="Field required"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_validator_rejects_l1_case_without_a_requirement_source_url(tmp_path: Path) -> None:
    case = json.loads((MANIFEST.parent / "case-001.json").read_text(encoding="utf-8"))
    case["input_level"] = "L1"
    case["input"]["requirement"]["source_type"] = "github_issue"
    case["input"]["requirement"]["source_content_verified"] = True
    case["input"]["input_sources"].append("github_issue")
    case["freeze"]["basis"].append("github_issue")
    case_path = tmp_path / "case-001.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="source_url is required"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_validator_rejects_l1_case_that_claims_a_pr_description_source(tmp_path: Path) -> None:
    case = json.loads((MANIFEST.parent / "case-001.json").read_text(encoding="utf-8"))
    case["input_level"] = "L1"
    case["input"]["requirement"]["source_url"] = "https://github.com/example/project/issues/1"
    case["input"]["requirement"]["source_content_verified"] = True
    case_path = tmp_path / "case-001.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="source_type must not be pr_description"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_validator_rejects_l1_case_without_manual_source_content_verification(
    tmp_path: Path,
) -> None:
    case = json.loads((MANIFEST.parent / "case-001.json").read_text(encoding="utf-8"))
    case["input_level"] = "L1"
    case["input"]["requirement"].update(
        {
            "source_type": "github_issue",
            "source_url": "https://github.com/example/project/issues/1",
        }
    )
    case["input"]["input_sources"].append("github_issue")
    case["freeze"]["basis"].append("github_issue")
    case_path = tmp_path / "case-001.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="source content must be manually verified"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_validator_rejects_github_issue_source_url_that_is_not_an_issue(tmp_path: Path) -> None:
    case = json.loads((MANIFEST.parent / "case-001.json").read_text(encoding="utf-8"))
    case["input_level"] = "L1"
    case["input"]["requirement"].update(
        {
            "source_type": "github_issue",
            "source_url": "https://github.com/example/project/pull/1",
            "source_content_verified": True,
        }
    )
    case["input"]["input_sources"].append("github_issue")
    case["freeze"]["basis"].append("github_issue")
    case_path = tmp_path / "case-001.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="GitHub Issue URL"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_validator_accepts_auditable_l1_github_issue_source(tmp_path: Path) -> None:
    case = json.loads((MANIFEST.parent / "case-001.json").read_text(encoding="utf-8"))
    case["input_level"] = "L1"
    case["input"]["requirement"].update(
        {
            "source_type": "github_issue",
            "source_url": "https://github.com/example/project/issues/1",
            "source_content_verified": True,
        }
    )
    case["input"]["input_sources"].append("github_issue")
    case["freeze"]["basis"].append("github_issue")
    case_path = tmp_path / "case-001.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    report = validate_manifest(_single_case_manifest(tmp_path, case, case_path))

    assert report.case_ids == ["case-001"]


def test_validator_rejects_frozen_code_semantics_outside_the_changed_diff(tmp_path: Path) -> None:
    case = json.loads((MANIFEST.parent / "case-003.json").read_text(encoding="utf-8"))
    case["ground_truth"]["code_semantics"]["constraints"][0]["line_start"] = 1
    case["ground_truth"]["code_semantics"]["constraints"][0]["line_end"] = 1
    case_path = tmp_path / "case-003.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="code semantics label must cite"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_validator_requires_a_language_for_blind_frozen_code_semantics(tmp_path: Path) -> None:
    case = json.loads((MANIFEST.parent / "case-003.json").read_text(encoding="utf-8"))
    case["ground_truth"]["code_semantics"].pop("annotation_language")
    case_path = tmp_path / "case-003.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    with pytest.raises(DatasetValidationError, match="require a date and constraints"):
        validate_manifest(_single_case_manifest(tmp_path, case, case_path))


def test_validator_accepts_a_human_reviewed_english_equivalent_constraint(tmp_path: Path) -> None:
    case = json.loads((MANIFEST.parent / "case-008.json").read_text(encoding="utf-8"))
    constraint = case["ground_truth"]["code_semantics"]["constraints"][0]
    constraint["english_equivalent"] = (
        "Click must not depend on Colorama as a Windows dependency or use its "
        "ANSI-wrapping helper."
    )
    constraint["english_equivalent_reviewed_at"] = "2026-08-12"
    case_path = tmp_path / "case-008.json"
    case_path.write_text(json.dumps(case), encoding="utf-8")

    report = validate_manifest(_single_case_manifest(tmp_path, case, case_path))

    assert report.case_ids == ["case-008"]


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
