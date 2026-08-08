from __future__ import annotations

from typing import Any, Literal

from pydantic import Field, ValidationError

from pr_decision.models import StrictModel


class ThreatClassificationInput(StrictModel):
    finding: str = Field(min_length=1)
    likelihood: Literal["low", "medium", "high"]
    impact: Literal["low", "medium", "high"]


class InvalidThreatClassificationInput(ValueError):
    """Raised when classifier arguments violate the bounded tool contract."""


_CATEGORY_KEYWORDS = (
    ("elevation_of_privilege", ("permission", "authorization", "privilege", "administrator", "admin")),
    ("spoofing", ("identity", "authentication", "impersonat", "credential")),
    ("tampering", ("integrity", "tamper", "unauthorized modification")),
    ("repudiation", ("audit", "non-repudiation", "deny having")),
    ("information_disclosure", ("secret", "privacy", "disclosure", "leak", "sensitive data")),
    ("denial_of_service", ("availability", "denial of service", "resource exhaustion")),
)
_SCORE = {"low": 1, "medium": 2, "high": 3}


def classify_threat_category(arguments: dict[str, Any]) -> dict[str, Any]:
    """Apply bounded keyword and matrix labels; never confirm a vulnerability."""
    try:
        item = ThreatClassificationInput.model_validate(arguments)
    except ValidationError as error:
        raise InvalidThreatClassificationInput(
            "classify_threat_category requires finding, likelihood, and impact"
        ) from error

    finding = item.finding.casefold()
    category = next(
        (
            name
            for name, keywords in _CATEGORY_KEYWORDS
            if any(keyword in finding for keyword in keywords)
        ),
        "not_applicable",
    )
    if category == "not_applicable":
        severity = "not_applicable"
    else:
        matrix_score = _SCORE[item.likelihood] * _SCORE[item.impact]
        severity = "low" if matrix_score <= 2 else "medium" if matrix_score <= 4 else "high"

    return {
        "threat_category": category,
        "likelihood": item.likelihood,
        "impact": item.impact,
        "security_severity": severity,
        "vulnerability_confirmed": False,
        "limitation": "Conditional classification only; a reviewer must verify exploitability and controls.",
    }
