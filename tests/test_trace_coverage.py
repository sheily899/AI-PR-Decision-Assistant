import json
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from pr_decision.evaluation.trace_coverage import (
    BlindAdjudicationResponse,
    TraceAlignmentTemplate,
    TraceDimensionJudgment,
    TraceRequirementJudgment,
    TraceStrictE2EJudgment,
    TraceV2AdjudicationResponse,
    aggregate_trace_v2_results,
    build_blind_pilot_package,
    build_empty_adjudication_responses,
    build_full_business_trace_template,
    build_gt_atomicity_review,
    validate_blind_adjudications,
    validate_trace_v2_adjudications,
    write_trace_pilot_artifacts,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PILOT_TEMPLATE = PROJECT_ROOT / "docs" / "trace-alignment-pilot-template.json"
ATOMIC_V2_PILOT_TEMPLATE = (
    PROJECT_ROOT / "docs" / "trace-alignment-pilot-atomic-v2-template.json"
)


def test_legacy_pilot_templates_are_explicitly_pinned_to_aggregate_gt_snapshot() -> None:
    payload = json.loads(PILOT_TEMPLATE.read_text(encoding="utf-8"))
    templates = [TraceAlignmentTemplate.model_validate(item) for item in payload]

    assert len(templates) == 6
    assert {item.case_id for item in templates} == {"case-001", "case-003", "case-010"}
    assert {item.mode for item in templates} == {"diff_only", "requirement_diff"}
    assert all(item.status == "pending_blind_adjudication" for item in templates)
    assert all(item.ground_truth_snapshot == "aggregate_v1" for item in templates)
    assert all(item.session_fingerprint.startswith("sha256:") for item in templates)
    assert all(item.gt_requirement_ids == ["GT-REQ-001"] for item in templates)
    assert all(item.gt_focus_ids == ["GT-FOCUS-001"] for item in templates)
    assert all(not item.mapping_claim_ids_available for item in templates)


def test_atomic_v2_template_pins_the_current_atomic_gt_for_case_003() -> None:
    payload = json.loads(ATOMIC_V2_PILOT_TEMPLATE.read_text(encoding="utf-8"))
    templates = [TraceAlignmentTemplate.model_validate(item) for item in payload]
    case_003 = [item for item in templates if item.case_id == "case-003"]

    assert len(templates) == 6
    assert all(item.ground_truth_snapshot == "atomic_v2" for item in templates)
    assert len(case_003) == 2
    assert all(
        item.gt_requirement_ids == ["GT-REQ-001", "GT-REQ-002", "GT-REQ-003"]
        for item in case_003
    )
    assert all(
        item.gt_mapping_ids == ["GT-CODE-001", "GT-CODE-002", "GT-CODE-003"]
        for item in case_003
    )
    assert all(
        item.gt_focus_ids == ["GT-FOCUS-001", "GT-FOCUS-002", "GT-FOCUS-003"]
        for item in case_003
    )


def test_frozen_alignment_requires_independent_adjudication_metadata() -> None:
    pending = {
        "schema_version": 1,
        "status": "pending_blind_adjudication",
        "ground_truth_snapshot": "atomic_v2",
        "case_id": "case-001",
        "mode": "requirement_diff",
        "session_fingerprint": "sha256:" + "a" * 64,
        "gt_requirement_ids": ["GT-REQ-001"],
        "gt_mapping_ids": ["GT-CODE-001"],
        "gt_focus_ids": ["GT-FOCUS-001"],
        "predicted_requirement_ids": ["R1"],
        "predicted_focus_ids": ["F1"],
        "mapping_claim_ids_available": False,
        "adjudication": None,
    }
    pending["status"] = "blind_frozen"

    with pytest.raises(ValidationError, match="independent adjudication metadata"):
        TraceAlignmentTemplate.model_validate(pending)


def test_blind_pilot_package_hides_case_mode_and_original_prediction_ids() -> None:
    package = build_blind_pilot_package(
        project_root=PROJECT_ROOT,
        template_path=PILOT_TEMPLATE,
        seed="trace-pilot-v1",
    )
    rendered = json.dumps(package.model_dump(mode="json"), ensure_ascii=False)

    assert len(package.items) == 6
    assert [item.blind_id for item in package.items] == [f"BLIND-{n:03d}" for n in range(1, 7)]
    assert "case-001" not in rendered
    assert "case-003" not in rendered
    assert "case-010" not in rendered
    assert "diff_only" not in rendered
    assert "requirement_diff" not in rendered
    assert "session_fingerprint" not in rendered
    assert '"R1"' not in rendered
    assert '"F1"' not in rendered
    assert all(item.gt_requirements for item in package.items)
    assert all(item.gt_mappings for item in package.items)
    assert all(item.predicted_mappings for item in package.items)


def test_atomic_v2_blind_package_exposes_three_atomic_case_003_obligations() -> None:
    package = build_blind_pilot_package(
        project_root=PROJECT_ROOT,
        template_path=ATOMIC_V2_PILOT_TEMPLATE,
        seed="trace-pilot-atomic-v2",
    )

    matching = [
        item
        for item in package.items
        if {entry.requirement_id for entry in item.gt_requirements}
        == {"GT-REQ-001", "GT-REQ-002", "GT-REQ-003"}
    ]
    assert len(matching) == 2
    assert package.ground_truth_snapshot == "atomic_v2"
    assert all(len(item.gt_mappings) == 3 for item in matching)
    assert all(len(item.gt_focus_questions) == 3 for item in matching)


def test_atomic_v2_blind_package_contains_auditable_claims_evidence_and_gt_relations() -> None:
    package = build_blind_pilot_package(
        project_root=PROJECT_ROOT,
        template_path=ATOMIC_V2_PILOT_TEMPLATE,
        seed="trace-pilot-atomic-v2",
    )
    promotion_item = next(
        item
        for item in package.items
        if {entry.requirement_id for entry in item.gt_requirements}
        == {"GT-REQ-001", "GT-REQ-002", "GT-REQ-003"}
        and len(item.predicted_requirements) == 3
    )

    assert all(item.evidence_ids for item in promotion_item.predicted_requirements)
    assert all(item.confidence is not None for item in promotion_item.predicted_requirements)
    assert all(item.basis is not None for item in promotion_item.predicted_requirements)
    assert {focus.focus_id for focus in promotion_item.gt_focuses} == {
        "GT-FOCUS-001",
        "GT-FOCUS-002",
        "GT-FOCUS-003",
    }
    assert all(focus.requirement_ids and focus.mapping_ids for focus in promotion_item.gt_focuses)
    assert any(
        evidence.evidence_id.startswith("EV-HUNK-") and evidence.content.startswith("@@")
        for evidence in promotion_item.evidence_catalog
    )
    assert any(
        evidence.evidence_id == "REQ-SOURCE" and evidence.content
        for evidence in promotion_item.evidence_catalog
    )


def test_blind_pilot_package_is_deterministically_randomized() -> None:
    first = build_blind_pilot_package(PROJECT_ROOT, PILOT_TEMPLATE, seed="trace-pilot-v1")
    second = build_blind_pilot_package(PROJECT_ROOT, PILOT_TEMPLATE, seed="trace-pilot-v1")
    different = build_blind_pilot_package(PROJECT_ROOT, PILOT_TEMPLATE, seed="other-seed")

    assert first == second
    assert [item.predicted_requirements for item in first.items] != [
        item.predicted_requirements for item in different.items
    ]


def test_blind_adjudication_rejects_unknown_prediction_ids() -> None:
    package = build_blind_pilot_package(PROJECT_ROOT, PILOT_TEMPLATE, seed="trace-pilot-v1")
    responses = [_empty_response(entry) for entry in package.items]
    responses[0] = responses[0].model_copy(
        update={"requirement_matches": {"GT-REQ-001": ["PRED-REQ-999"]}}
    )

    with pytest.raises(ValueError, match="unknown predicted requirement"):
        validate_blind_adjudications(package, responses)


def test_blind_adjudication_requires_exactly_one_response_per_item() -> None:
    package = build_blind_pilot_package(PROJECT_ROOT, PILOT_TEMPLATE, seed="trace-pilot-v1")

    with pytest.raises(ValueError, match="exactly one response"):
        validate_blind_adjudications(package, [])


def test_empty_response_template_covers_every_blind_item_without_answers() -> None:
    package = build_blind_pilot_package(PROJECT_ROOT, PILOT_TEMPLATE, seed="trace-pilot-v1")
    responses = build_empty_adjudication_responses(package)

    assert len(responses) == 6
    assert all(all(not ids for ids in item.requirement_matches.values()) for item in responses)
    assert all(item.notes == "FILL_IN_BEFORE_SUBMISSION" for item in responses)


def test_atomicity_review_uses_only_frozen_gt_and_has_no_prefilled_decision() -> None:
    review = build_gt_atomicity_review(
        PROJECT_ROOT / "datasets" / "business-semantics" / "manifest.jsonl"
    )
    rendered = json.dumps(review, ensure_ascii=False)

    assert len(review) == 32
    assert all(item["decision"] is None for item in review)
    assert all(item["proposed_atomic_requirements"] == [] for item in review)
    assert "predicted" not in rendered
    assert "requirement_diff" not in rendered
    assert "diff_only" not in rendered


def test_trace_pilot_writer_creates_package_response_and_atomicity_files(tmp_path: Path) -> None:
    write_trace_pilot_artifacts(
        project_root=PROJECT_ROOT,
        template_path=ATOMIC_V2_PILOT_TEMPLATE,
        output_dir=tmp_path,
        seed="trace-pilot-v1",
    )

    package = json.loads((tmp_path / "blind-package.json").read_text(encoding="utf-8"))
    responses = json.loads((tmp_path / "blind-responses.json").read_text(encoding="utf-8"))
    atomicity = json.loads((tmp_path / "gt-atomicity-review.json").read_text(encoding="utf-8"))
    source_index = json.loads(
        (tmp_path / "maintainer-source-index.json").read_text(encoding="utf-8")
    )
    assert len(package["items"]) == 6
    assert len(responses) == 6
    assert len(atomicity) == 32
    assert len(source_index) == 6
    assert package["ground_truth_snapshot"] == "atomic_v2"
    assert {item["ground_truth_snapshot"] for item in source_index} == {"atomic_v2"}
    assert "case_id" not in json.dumps(package)
    assert "case_id" in json.dumps(source_index)


def test_business_blind_package_uses_actual_session_requirement_input(tmp_path: Path) -> None:
    full_template_path = tmp_path / "business-template.json"
    full_template_path.write_text(
        json.dumps(
            [
                item.model_dump(mode="json")
                for item in build_full_business_trace_template(
                    manifest_path=PROJECT_ROOT
                    / "datasets"
                    / "business-semantics"
                    / "manifest.jsonl",
                    sessions_root=PROJECT_ROOT
                    / "storage"
                    / "evaluation"
                    / "sessions-business-semantics",
                )
            ],
            indent=2,
        ),
        encoding="utf-8",
    )
    write_trace_pilot_artifacts(
        project_root=PROJECT_ROOT,
        template_path=full_template_path,
        output_dir=tmp_path,
        seed="business-trace-v2-2026-08-14",
        rubric_version="business-trace-v2",
    )
    package = json.loads((tmp_path / "blind-package.json").read_text(encoding="utf-8"))
    source_index = {
        item["blind_id"]: item
        for item in json.loads(
            (tmp_path / "maintainer-source-index.json").read_text(encoding="utf-8")
        )
    }
    items = {item["blind_id"]: item for item in package["items"]}
    diff_only_case_001 = next(
        blind_id
        for blind_id, item in source_index.items()
        if item["case_id"] == "case-001" and item["mode"] == "diff_only"
    )
    requirement_diff_case_001 = next(
        blind_id
        for blind_id, item in source_index.items()
        if item["case_id"] == "case-001" and item["mode"] == "requirement_diff"
    )

    diff_only_source = _evidence_content(items[diff_only_case_001], "REQ-SOURCE")
    requirement_diff_source = _evidence_content(items[requirement_diff_case_001], "REQ-SOURCE")

    assert diff_only_source.startswith("No authored requirement was supplied")
    assert "renamed model" not in diff_only_source
    assert "renamed model" in requirement_diff_source


def test_trace_pilot_cli_writes_artifacts(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pr_decision.evaluation.trace_coverage",
            "--project-root",
            str(PROJECT_ROOT),
            "--template",
            str(PILOT_TEMPLATE),
            "--output-dir",
            str(tmp_path),
            "--seed",
            "trace-pilot-v1",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr
    assert (tmp_path / "blind-package.json").exists()


def test_full_business_trace_template_covers_all_23_cases_and_46_arms() -> None:
    template = build_full_business_trace_template(
        manifest_path=PROJECT_ROOT / "datasets" / "business-semantics" / "manifest.jsonl",
        sessions_root=PROJECT_ROOT / "storage" / "evaluation" / "sessions-business-semantics",
    )

    assert len(template) == 46
    assert {item.mode for item in template} == {"diff_only", "requirement_diff"}
    assert {item.ground_truth_snapshot for item in template} == {"atomic_v2"}
    assert {item.case_id for item in template} == {
        f"case-{number:03d}" for number in range(1, 24)
    }
    assert all(item.status == "pending_blind_adjudication" for item in template)


def test_trace_v2_response_validation_and_strict_aggregation() -> None:
    package = build_blind_pilot_package(
        project_root=PROJECT_ROOT,
        template_path=ATOMIC_V2_PILOT_TEMPLATE,
        seed="trace-pilot-atomic-v2",
    )
    responses = [
        TraceV2AdjudicationResponse(
            blind_id=item.blind_id,
            judgments={
                requirement.requirement_id: TraceRequirementJudgment(
                    requirement_match=_dimension(
                        "pass", _first_ids(item.predicted_requirements), ["REQ-SOURCE"]
                    ),
                    mapping_relevance=_dimension(
                        "pass", _first_ids(item.predicted_mappings), _first_evidence_ids(item)
                    ),
                    mapping_evidence_sufficiency=_dimension(
                        "pass", _first_ids(item.predicted_mappings), _first_evidence_ids(item)
                    ),
                    focus_quality=_dimension(
                        "pass", _first_ids(item.predicted_focuses), ["REQ-SOURCE"]
                    ),
                    focus_grounding=_dimension(
                        "pass",
                        _first_ids(item.predicted_focuses),
                        ["REQ-SOURCE", *_first_evidence_ids(item)],
                    ),
                    strict_e2e=TraceStrictE2EJudgment(
                        status="pass",
                        reason="All core dimensions pass in this synthetic fixture.",
                    ),
                )
                for requirement in item.gt_requirements
            },
            notes="Synthetic all-pass response for aggregation contract.",
        )
        for item in package.items
    ]

    validate_trace_v2_adjudications(package, responses)
    summary = aggregate_trace_v2_results(package, responses)

    assert summary.total_requirements == 10
    assert summary.strict_e2e["pass"] == 10
    assert summary.strict_e2e["fail"] == 0
    assert summary.dimension_counts["mapping_evidence_sufficiency"]["pass"] == 10


def test_trace_v2_validation_rejects_inconsistent_declared_strict_e2e() -> None:
    package = build_blind_pilot_package(
        project_root=PROJECT_ROOT,
        template_path=ATOMIC_V2_PILOT_TEMPLATE,
        seed="trace-pilot-atomic-v2",
    )
    responses = [
        TraceV2AdjudicationResponse(
            blind_id=item.blind_id,
            judgments={
                requirement.requirement_id: TraceRequirementJudgment(
                    requirement_match=_dimension("pass", [], []),
                    mapping_relevance=_dimension("pass", [], []),
                    mapping_evidence_sufficiency=_dimension("pass", [], []),
                    focus_quality=_dimension("pass", [], []),
                    focus_grounding=_dimension("pass", [], []),
                    strict_e2e=TraceStrictE2EJudgment(
                        status="fail",
                        reason="Incorrect declared strict result for contract validation.",
                    ),
                )
                for requirement in item.gt_requirements
            },
            notes="Synthetic inconsistent response.",
        )
        for item in package.items
    ]

    with pytest.raises(ValueError, match="declared strict_e2e"):
        validate_trace_v2_adjudications(package, responses)


def _dimension(
    status: str, prediction_ids: list[str], evidence_ids: list[str]
) -> TraceDimensionJudgment:
    return TraceDimensionJudgment(
        status=status,
        prediction_ids=prediction_ids,
        evidence_ids=evidence_ids,
        reason=f"{status} for test fixture.",
    )


def _first_ids(entries: list) -> list[str]:
    if not entries:
        return []
    entry = entries[0]
    if hasattr(entry, "requirement_id"):
        return [entry.requirement_id]
    if hasattr(entry, "mapping_id"):
        return [entry.mapping_id]
    return [entry.focus_id]


def _first_evidence_ids(item) -> list[str]:
    return [
        evidence.evidence_id
        for evidence in item.evidence_catalog
        if evidence.evidence_id.startswith("EV-HUNK-")
    ][:1]


def _evidence_content(item: dict, evidence_id: str) -> str:
    return next(
        evidence["content"]
        for evidence in item["evidence_catalog"]
        if evidence["evidence_id"] == evidence_id
    )


def _empty_response(item) -> BlindAdjudicationResponse:
    gt_ids = [entry.requirement_id for entry in item.gt_requirements]
    return BlindAdjudicationResponse(
        blind_id=item.blind_id,
        requirement_matches={gt_id: [] for gt_id in gt_ids},
        supported_mapping_ids={gt_id: [] for gt_id in gt_ids},
        supported_focus_ids={gt_id: [] for gt_id in gt_ids},
        notes="No supported semantic alignment was found.",
    )
