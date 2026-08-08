from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from pr_decision.models import StrictModel

PATTERN_PATH = Path(__file__).resolve().parents[3] / "knowledge" / "security-risk-patterns.yaml"


class RiskPatternQuery(StrictModel):
    query: str


class InvalidRiskPatternQuery(ValueError):
    """Raised when tool arguments do not match the bounded query contract."""


def lookup_risk_pattern(arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        query = RiskPatternQuery.model_validate(arguments).query.casefold()
    except ValidationError as error:
        raise InvalidRiskPatternQuery("lookup_risk_pattern requires a query") from error

    patterns = json.loads(PATTERN_PATH.read_text(encoding="utf-8"))
    matches = [
        {"pattern_id": item["pattern_id"], "questions": item["questions"]}
        for item in patterns
        if any(keyword.casefold() in query for keyword in item["keywords"])
    ]
    return {"matches": matches[:3]}
