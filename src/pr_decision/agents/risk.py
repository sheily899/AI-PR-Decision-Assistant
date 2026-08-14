from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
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


@dataclass(frozen=True)
class RiskCandidate:
    focus_id: str
    claim: Claim
    reviewer_question: str
    counter_evidence: tuple[str, ...]
    review_status: Literal["passed", "failed", "not_assessable"]
    attention_priority: Literal["P0", "P1", "P2"]
    security_severity: Literal["low", "medium", "high", "not_applicable"]
    requirement_evidence_id: str
    code_evidence_id: str
    coverage_status: Literal["covered", "uncovered", "not_assessable"]
    verified: bool
    verification_reason: str | None = None

    def to_review_focus(self) -> ReviewFocus:
        return ReviewFocus(
            focus_id=self.focus_id,
            claim=self.claim,
            reviewer_question=self.reviewer_question,
            counter_evidence=list(self.counter_evidence),
            review_status=self.review_status,
            attention_priority=self.attention_priority,
            security_severity=self.security_severity,
        )


@dataclass(frozen=True)
class RiskPipelineDiagnostics:
    candidate_count: int
    verified_candidate_count: int
    selected_candidate_count: int
    limitation_count: int


class RiskSynthesizer:
    def __init__(self, *, provider: ModelProvider, max_tool_calls: int = 3) -> None:
        self._provider = provider
        self._max_tool_calls = max_tool_calls
        self._last_diagnostics: RiskPipelineDiagnostics | None = None

    def run(
        self, *, requirements: RequirementSet, mapping: MappingResult
    ) -> RiskSynthesisResult:
        classifications: list[dict[str, Any]] = []
        candidate_drafts = _generate_candidates(requirements, mapping)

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
            self._last_diagnostics = RiskPipelineDiagnostics(
                candidate_count=len(candidate_drafts),
                verified_candidate_count=sum(1 for item in candidate_drafts if item.verified),
                selected_candidate_count=0,
                limitation_count=0,
            )
            return RiskSynthesisResult(
                status="degraded",
                limitations=[loop_result.limitation or "Risk synthesis was limited."],
                trace=loop_result.trace,
                metrics=loop_result.metrics,
            )

        output = RiskFinalOutput.model_validate(loop_result.final_result)
        focuses, selected_drafts, limitations = _verify_and_rank_candidates(
            output.top_review_focus,
            candidate_drafts,
            allow_candidate_fallback=mapping.coverage_status != "covered",
        )

        retained, gate_limitations = _apply_review_gate(focuses)
        limitations.extend(gate_limitations)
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
        self._last_diagnostics = RiskPipelineDiagnostics(
            candidate_count=len(candidate_drafts),
            verified_candidate_count=sum(1 for item in candidate_drafts if item.verified),
            selected_candidate_count=len(selected_drafts),
            limitation_count=len(limitations),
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


def _generate_candidates(
    requirements: RequirementSet, mapping: MappingResult
) -> list[RiskCandidate]:
    candidates: list[RiskCandidate] = []
    for index, requirement in enumerate(requirements.claims, start=1):
        if requirement.confidence < 0.60:
            continue
        mapping_claim = _best_mapping_claim(requirement, mapping)
        code_evidence_id = _first_code_evidence_id(mapping)
        if code_evidence_id is None:
            continue
        requirement_evidence_id = requirement.evidence_ids[0]
        coverage_status = mapping.coverage_status
        focus_id = f"RISK-CAND-{index:03d}"
        if coverage_status == "covered":
            claim_value = f"当前实现是否仍满足：{requirement.value}"
            reviewer_question = f"当前实现是否仍完整满足：{requirement.value}？"
            counter_evidence = (
                "相关代码已经展示出对应实现，但仍需要确认是否覆盖所有路径。",
            )
            review_status: Literal["passed", "failed", "not_assessable"] = "passed"
            attention_priority: Literal["P0", "P1", "P2"] = "P1"
        elif coverage_status == "uncovered":
            claim_value = f"当前变更是否遗漏了满足：{requirement.value} 的实现路径"
            reviewer_question = f"本次变更是否遗漏了满足：{requirement.value} 的实现路径？"
            counter_evidence = (
                "映射结果没有给出足够完整的实现证据，仍需人工确认遗漏路径。",
            )
            review_status = "not_assessable"
            attention_priority = "P0"
        else:
            claim_value = f"当前证据不足以确认：{requirement.value} 是否已被实现"
            reviewer_question = f"现有证据是否足以确认：{requirement.value} 已被实现？"
            counter_evidence = (
                "当前证据只覆盖局部路径，无法单独证明该需求已被完整实现。",
            )
            review_status = "not_assessable"
            attention_priority = "P1"

        claim = Claim(
            value=claim_value,
            confidence=min(requirement.confidence, mapping_claim.confidence),
            basis="inferred",
            evidence_ids=[requirement_evidence_id, code_evidence_id],
        )
        candidates.append(
            RiskCandidate(
                focus_id=focus_id,
                claim=claim,
                reviewer_question=reviewer_question,
                counter_evidence=counter_evidence,
                review_status=review_status,
                attention_priority=attention_priority,
                security_severity="not_applicable",
                requirement_evidence_id=requirement_evidence_id,
                code_evidence_id=code_evidence_id,
                coverage_status=coverage_status,
                verified=True,
                verification_reason=None,
            )
        )
    return candidates


def _best_mapping_claim(
    requirement: Claim, mapping: MappingResult
) -> Claim:
    requirement_ids = set(requirement.evidence_ids)
    return max(
        mapping.claims,
        key=lambda claim: len(requirement_ids & set(claim.evidence_ids)),
        default=mapping.claims[0],
    )


def _first_code_evidence_id(mapping: MappingResult) -> str | None:
    return mapping.evidence[0].evidence_id if mapping.evidence else None


def _verify_and_rank_candidates(
    model_focuses: list[ReviewFocus],
    candidates: list[RiskCandidate],
    *,
    allow_candidate_fallback: bool,
) -> tuple[list[ReviewFocus], list[RiskCandidate], list[RiskLimitation]]:
    retained = list(model_focuses)
    selected_candidates: list[RiskCandidate] = []
    limitations: list[RiskLimitation] = []

    retained_signatures = {_focus_signature(item) for item in retained}
    verified_candidates = [candidate for candidate in candidates if candidate.verified]
    ranked_candidates = sorted(
        verified_candidates,
        key=lambda item: (
            _candidate_rank(item.coverage_status),
            -item.claim.confidence,
            item.focus_id,
        ),
    )
    if allow_candidate_fallback:
        for candidate in ranked_candidates:
            if len(retained) >= 3:
                break
            if _candidate_signature(candidate) in retained_signatures:
                continue
            retained.append(candidate.to_review_focus())
            selected_candidates.append(candidate)
            retained_signatures.add(_candidate_signature(candidate))

    if len(retained) > 3:
        retained = retained[:3]

    return retained, selected_candidates, limitations


def _candidate_rank(coverage_status: Literal["covered", "uncovered", "not_assessable"]) -> int:
    order = {"uncovered": 0, "not_assessable": 1, "covered": 2}
    return order[coverage_status]


def _candidate_signature(candidate: RiskCandidate) -> tuple[str, str]:
    return (candidate.requirement_evidence_id, candidate.code_evidence_id)


def _focus_signature(focus: ReviewFocus) -> tuple[str, str]:
    requirement_ids = [item for item in focus.claim.evidence_ids if item.startswith("REQ-")]
    code_ids = [item for item in focus.claim.evidence_ids if item.startswith("EV-")]
    return (requirement_ids[0] if requirement_ids else "", code_ids[0] if code_ids else "")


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
