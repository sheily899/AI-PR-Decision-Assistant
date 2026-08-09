from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from pr_decision.model_provider import ModelProvider
from pr_decision.models import (
    Claim,
    MappingResult,
    RequirementSet,
    ReviewFocus,
    RiskAssessment,
    RiskLimitation,
    StrictModel,
)
from pr_decision.tool_loop import ToolLoop, ToolLoopMetrics
from pr_decision.tool_trace import TraceEvent
from pr_decision.tools.threat_classifier import classify_threat_category

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "risk.md"


class InvalidRiskOutputError(RuntimeError):
    """Raised when a completed Risk Synthesizer result violates its contract."""


class RiskFinalOutput(StrictModel):
    top_review_focus: list[ReviewFocus] = Field(max_length=3)


class RiskSynthesisResult(StrictModel):
    status: Literal["completed", "degraded"]
    risk_assessment: RiskAssessment | None = None
    limitations: list[str] = Field(default_factory=list)
    trace: list[TraceEvent]
    metrics: ToolLoopMetrics


class RiskSynthesizer:
    def __init__(self, *, provider: ModelProvider, max_tool_calls: int = 3) -> None:
        self._provider = provider
        self._max_tool_calls = max_tool_calls

    def run(
        self, *, requirements: RequirementSet, mapping: MappingResult
    ) -> RiskSynthesisResult:
        classifications: list[dict[str, Any]] = []

        def validate_final(payload: dict[str, Any]) -> dict[str, Any]:
            output = RiskFinalOutput.model_validate(payload)
            _validate_evidence(output, requirements, mapping)
            focuses = _normalize_security(output.top_review_focus, classifications)
            return RiskFinalOutput(top_review_focus=focuses).model_dump(mode="json")

        loop_result = ToolLoop(
            provider=self._provider,
            tools={
                "classify_threat_category": _recording_classifier(classifications)
            },
            max_tool_calls=self._max_tool_calls,
        ).run(
            {
                "system_prompt": PROMPT_PATH.read_text(encoding="utf-8"),
                "requirements": requirements.model_dump(mode="json"),
                "mapping": mapping.model_dump(mode="json"),
                "registered_tools": ["classify_threat_category"],
            },
            final_validator=validate_final,
        )
        if loop_result.status == "degraded":
            return RiskSynthesisResult(
                status="degraded",
                limitations=[loop_result.limitation or "Risk synthesis was limited."],
                trace=loop_result.trace,
                metrics=loop_result.metrics,
            )

        output = RiskFinalOutput.model_validate(loop_result.final_result)
        focuses = output.top_review_focus

        retained, limitations = _apply_review_gate(focuses)
        assessment = RiskAssessment(
            claims=[item.claim for item in retained],
            reviewer_questions=[
                Claim(
                    value=item.reviewer_question,
                    confidence=item.claim.confidence,
                    basis=item.claim.basis,
                    evidence_ids=item.claim.evidence_ids,
                )
                for item in retained
            ],
            attention_priority=_highest_priority(retained),
            security_severity=_highest_severity(retained),
            top_review_focus=retained,
            limitations=limitations,
        )
        return RiskSynthesisResult(
            status="completed",
            risk_assessment=assessment,
            trace=loop_result.trace,
            metrics=loop_result.metrics,
        )


def _recording_classifier(
    classifications: list[dict[str, Any]],
) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def invoke(arguments: dict[str, Any]) -> dict[str, Any]:
        result = classify_threat_category(arguments)
        classifications.append(result)
        return result

    return invoke


def _validate_evidence(
    output: RiskFinalOutput,
    requirements: RequirementSet,
    mapping: MappingResult,
) -> None:
    requirement_ids = {
        evidence_id
        for claim in requirements.claims
        for evidence_id in claim.evidence_ids
    }
    code_ids = {item.evidence_id for item in mapping.evidence}
    allowed_ids = requirement_ids | code_ids
    for item in output.top_review_focus:
        cited = set(item.claim.evidence_ids)
        unknown_ids = cited - allowed_ids
        if unknown_ids:
            raise ValueError(
                "risk focus cites unknown evidence: " + ", ".join(sorted(unknown_ids))
            )
        if not cited & requirement_ids or not cited & code_ids:
            raise ValueError("risk focus requires requirement and code evidence")


def _normalize_security(
    focuses: list[ReviewFocus], classifications: list[dict[str, Any]]
) -> list[ReviewFocus]:
    allowed_severities = {
        item["security_severity"]
        for item in classifications
        if item["security_severity"] != "not_applicable"
    }
    normalized: list[ReviewFocus] = []
    for focus in focuses:
        if not classifications:
            normalized.append(focus.model_copy(update={"security_severity": "not_applicable"}))
        elif (
            focus.security_severity != "not_applicable"
            and focus.security_severity not in allowed_severities
        ):
            raise ValueError("security severity is not backed by classifier output")
        else:
            normalized.append(focus)
    return normalized


def _apply_review_gate(
    focuses: list[ReviewFocus],
) -> tuple[list[ReviewFocus], list[RiskLimitation]]:
    retained: list[ReviewFocus] = []
    limitations: list[RiskLimitation] = []
    for focus in focuses:
        if focus.claim.confidence < 0.60:
            limitations.append(
                RiskLimitation(claim=focus.claim, reason="confidence_below_0.60")
            )
        elif focus.review_status == "failed":
            limitations.append(
                RiskLimitation(claim=focus.claim, reason="counter_evidence_failed")
            )
        else:
            retained.append(focus)
    return retained, limitations


def _highest_priority(focuses: list[ReviewFocus]) -> Literal["P0", "P1", "P2"]:
    return min((item.attention_priority for item in focuses), default="P2")


def _highest_severity(
    focuses: list[ReviewFocus],
) -> Literal["low", "medium", "high", "not_applicable"]:
    order = {"not_applicable": 0, "low": 1, "medium": 2, "high": 3}
    return max(
        (item.security_severity for item in focuses),
        key=order.__getitem__,
        default="not_applicable",
    )
