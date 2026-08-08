from pr_decision.tools.threat_classifier import classify_threat_category


def test_threat_classifier_returns_conditional_stride_and_matrix_labels() -> None:
    result = classify_threat_category(
        {
            "finding": "A caller may bypass the administrator permission check.",
            "likelihood": "high",
            "impact": "high",
        }
    )

    assert result["threat_category"] == "elevation_of_privilege"
    assert result["security_severity"] == "high"
    assert result["vulnerability_confirmed"] is False


def test_threat_classifier_keeps_ordinary_findings_not_applicable() -> None:
    result = classify_threat_category(
        {
            "finding": "The profile display name formatting changed.",
            "likelihood": "low",
            "impact": "low",
        }
    )

    assert result["threat_category"] == "not_applicable"
    assert result["security_severity"] == "not_applicable"

