import pytest

from pr_decision.quality_gate import QualityGateViolation, validate_candidate


def valid_candidate() -> dict:
    return {
        "input_level": "L1",
        "mapping": {
            "coverage_status": "covered",
            "evidence": [
                {
                    "evidence_id": "EV-001",
                    "file_path": "src/example.py",
                    "line_start": 10,
                    "line_end": 12,
                    "source": "diff",
                    "excerpt_hash": "sha256:" + "a" * 64,
                }
            ],
        },
        "risk": {
            "top_review_focus": [
                {
                    "confidence": 0.75,
                    "evidence_ids": ["EV-001", "REQ-001"],
                    "reviewer_question": "Does the changed behavior match the requirement?",
                    "falsification_check": "Check the unchanged caller path.",
                }
            ]
        },
    }


def test_valid_candidate_passes_the_quality_gate() -> None:
    assert validate_candidate(valid_candidate()) == valid_candidate()


def test_rejects_evidence_with_an_invalid_line_range() -> None:
    candidate = valid_candidate()
    candidate["mapping"]["evidence"][0]["line_end"] = 9

    with pytest.raises(QualityGateViolation, match="line range"):
        validate_candidate(candidate)


@pytest.mark.parametrize("coverage_status", ["covered", "uncovered"])
def test_rejects_l3_coverage_conclusions(coverage_status: str) -> None:
    candidate = valid_candidate()
    candidate["input_level"] = "L3"
    candidate["mapping"]["coverage_status"] = coverage_status

    with pytest.raises(QualityGateViolation, match="L3"):
        validate_candidate(candidate)


def test_downgrades_low_confidence_top_review_focus_to_limitations() -> None:
    candidate = valid_candidate()
    candidate["risk"]["top_review_focus"][0]["confidence"] = 0.59

    validated = validate_candidate(candidate)

    assert validated["risk"]["top_review_focus"] == []
    assert validated["risk"]["limitations"] == [
        {
            "confidence": 0.59,
            "evidence_ids": ["EV-001", "REQ-001"],
            "reviewer_question": "Does the changed behavior match the requirement?",
            "falsification_check": "Check the unchanged caller path.",
            "limitation_reason": "confidence_below_0.60",
        }
    ]
    assert candidate["risk"]["top_review_focus"][0]["confidence"] == 0.59
    assert "limitations" not in candidate["risk"]


def test_rejects_top_review_focus_without_falsification_check() -> None:
    candidate = valid_candidate()
    del candidate["risk"]["top_review_focus"][0]["falsification_check"]

    with pytest.raises(QualityGateViolation, match="falsification"):
        validate_candidate(candidate)
