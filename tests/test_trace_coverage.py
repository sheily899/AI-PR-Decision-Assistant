import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from pr_decision.evaluation.trace_coverage import TraceAlignmentTemplate

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PILOT_TEMPLATE = PROJECT_ROOT / "docs" / "trace-alignment-pilot-template.json"


def test_pilot_templates_are_pending_and_session_pinned() -> None:
    payload = json.loads(PILOT_TEMPLATE.read_text(encoding="utf-8"))
    templates = [TraceAlignmentTemplate.model_validate(item) for item in payload]

    assert len(templates) == 6
    assert {item.case_id for item in templates} == {"case-001", "case-003", "case-010"}
    assert {item.mode for item in templates} == {"diff_only", "requirement_diff"}
    assert all(item.status == "pending_blind_adjudication" for item in templates)
    assert all(item.session_fingerprint.startswith("sha256:") for item in templates)
    assert all(item.gt_requirement_ids == ["GT-REQ-001"] for item in templates)
    assert all(item.gt_focus_ids == ["GT-FOCUS-001"] for item in templates)
    assert all(not item.mapping_claim_ids_available for item in templates)


def test_frozen_alignment_requires_independent_adjudication_metadata() -> None:
    pending = {
        "schema_version": 1,
        "status": "pending_blind_adjudication",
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
