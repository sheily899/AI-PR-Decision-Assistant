from __future__ import annotations

import re
from copy import deepcopy
from typing import Any

EXCERPT_HASH_PATTERN = re.compile(r"^sha256:[0-9a-f]{64}$")


class QualityGateViolation(ValueError):
    """Raised when a candidate output violates a deterministic product rule."""


def validate_candidate(candidate: dict[str, Any]) -> dict[str, Any]:
    """Validate fields already present without defining future Agent schemas."""
    validated = deepcopy(candidate)
    input_level = validated.get("input_level")
    mapping = validated.get("mapping", {})
    risk = validated.get("risk", {})

    _validate_evidence(mapping.get("evidence", []))
    _validate_l3_coverage(input_level, mapping.get("coverage_status"))
    _downgrade_low_confidence_focus(risk)
    _validate_top_review_focus(risk.get("top_review_focus", []))
    return validated


def _validate_evidence(evidence_items: list[dict[str, Any]]) -> None:
    for evidence in evidence_items:
        line_start = evidence.get("line_start")
        line_end = evidence.get("line_end")
        if (
            not isinstance(line_start, int)
            or not isinstance(line_end, int)
            or line_start < 1
            or line_end < line_start
        ):
            raise QualityGateViolation("evidence has an invalid line range")
        if not evidence.get("file_path"):
            raise QualityGateViolation("evidence requires a file path")
        if evidence.get("source") not in {"diff", "repo_tool"}:
            raise QualityGateViolation("evidence has an invalid source")
        excerpt_hash = evidence.get("excerpt_hash")
        if not isinstance(excerpt_hash, str) or not EXCERPT_HASH_PATTERN.fullmatch(
            excerpt_hash
        ):
            raise QualityGateViolation("evidence has an invalid excerpt hash")


def _validate_l3_coverage(input_level: Any, coverage_status: Any) -> None:
    if input_level == "L3" and coverage_status in {"covered", "uncovered"}:
        raise QualityGateViolation("L3 cannot contain covered or uncovered conclusions")


def _validate_top_review_focus(focus_items: list[dict[str, Any]]) -> None:
    if len(focus_items) > 3:
        raise QualityGateViolation("Top Review Focus cannot contain more than three items")
    for focus in focus_items:
        claim = focus.get("claim", focus)
        confidence = claim.get("confidence")
        if not isinstance(confidence, int | float):
            raise QualityGateViolation("Top Review Focus confidence must be at least 0.60")
        if not claim.get("evidence_ids"):
            raise QualityGateViolation("Top Review Focus requires evidence")
        if not focus.get("reviewer_question"):
            raise QualityGateViolation("Top Review Focus requires a Reviewer question")
        if not (focus.get("counter_evidence") or focus.get("falsification_check")):
            raise QualityGateViolation("Top Review Focus requires a falsification check")


def _downgrade_low_confidence_focus(risk: dict[str, Any]) -> None:
    retained: list[dict[str, Any]] = []
    downgraded: list[dict[str, Any]] = []
    for focus in risk.get("top_review_focus", []):
        confidence = focus.get("claim", focus).get("confidence")
        if isinstance(confidence, int | float) and confidence < 0.60:
            downgraded.append(
                {**focus, "limitation_reason": "confidence_below_0.60"}
            )
        else:
            retained.append(focus)

    if not downgraded:
        return
    limitations = risk.setdefault("limitations", [])
    if not isinstance(limitations, list):
        raise QualityGateViolation("risk limitations must be a list")
    limitations.extend(downgraded)
    risk["top_review_focus"] = retained
