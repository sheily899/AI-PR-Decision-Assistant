from __future__ import annotations

import re
from typing import Literal

from pydantic import Field

from pr_decision.diff_parser import ParsedHunk, parse_unified_diff
from pr_decision.models import Claim, StrictModel

TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_]+")
STOPWORDS = {"a", "an", "and", "for", "in", "is", "of", "on", "or", "the", "to", "with"}


class EvidenceCandidate(StrictModel):
    evidence_id: str = Field(min_length=1)
    file_path: str = Field(min_length=1)
    line_start: int = Field(ge=1)


class EvidenceAudit(StrictModel):
    evidence_id: str
    valid: bool
    reason: str


class MetricValues(StrictModel):
    requirement_recall: float = Field(ge=0, le=1)
    mapping_precision: float = Field(ge=0, le=1)
    focus_recall_at_3: float = Field(ge=0, le=1)
    evidence_validity: float = Field(ge=0, le=1)
    unsupported_claim_rate: float = Field(ge=0, le=1)
    search_space_reduction: float = Field(ge=0, le=1)


class RequirementCapabilityMetrics(StrictModel):
    """Keep direct requirement extraction separate from code-semantic inference."""

    explicit_requirement_recall: float | None = Field(default=None, ge=0, le=1)
    explicit_label_status: Literal["available", "not_labeled"]
    semantic_constraint_recall: float | None = Field(default=None, ge=0, le=1)
    inferred_constraint_precision: float | None = Field(default=None, ge=0, le=1)
    code_derived_label_status: Literal[
        "available", "not_labeled", "not_comparable_language"
    ]


MetricName = Literal[
    "requirement_recall",
    "explicit_requirement_recall",
    "mapping_precision",
    "focus_recall_at_3",
]
JudgmentLevel = Literal["competitive", "directional_gap", "no_external_reference"]
RelativeTrend = Literal["improved", "unchanged", "regressed"]


class MetricJudgment(StrictModel):
    """External-reference-aware interpretation of one aggregate metric."""

    metric_name: MetricName
    current_value: float = Field(ge=0, le=1)
    baseline_value: float = Field(ge=0, le=1)
    relative_trend: RelativeTrend
    reference_source: str
    reference_range: tuple[float, float] | None = None
    judgment_level: JudgmentLevel
    rationale: str


def judge_core_metrics(
    current: MetricValues,
    baseline: MetricValues,
    *,
    current_capabilities: RequirementCapabilityMetrics | None = None,
    baseline_capabilities: RequirementCapabilityMetrics | None = None,
) -> list[MetricJudgment]:
    """Judge the Requirement+Diff arm against Diff-only and documented references."""
    current_explicit = (
        current_capabilities.explicit_requirement_recall
        if current_capabilities is not None
        else None
    )
    baseline_explicit = (
        baseline_capabilities.explicit_requirement_recall
        if baseline_capabilities is not None
        else None
    )
    requirement_judgment = (
        _judgment_with_reference(
            metric_name="explicit_requirement_recall",
            current_value=current_explicit,
            baseline_value=baseline_explicit,
            reference_source=(
                "TraceLLM (Alturayeif et al., 2026, DOI 10.1007/s00766-026-00460-1): "
                "optimized binary traceability recall is approximately 0.60-0.70; "
                "this harder PR-intent task uses a calibrated 0.35-0.40 phase target."
            ),
            reference_range=(0.35, 0.40),
        )
        if current_explicit is not None and baseline_explicit is not None
        else MetricJudgment(
            metric_name="explicit_requirement_recall",
            current_value=0.0,
            baseline_value=0.0,
            relative_trend="unchanged",
            reference_source="No explicit-input labels are available for this evaluated subset.",
            reference_range=None,
            judgment_level="no_external_reference",
            rationale="Explicit Requirement Recall is not labeled for this subset and is not shown as zero.",
        )
    )
    return [
        requirement_judgment,
        _judgment_with_reference(
            metric_name="mapping_precision",
            current_value=current.mapping_precision,
            baseline_value=baseline.mapping_precision,
            reference_source=(
                "CoEST traceability benchmarks (Albergate, EasyClinic, SMOS, eTour, iTrust): "
                "best reported F1 commonly falls around 0.35-0.58; used as a contextual "
                "reference, not as an identical precision measure."
            ),
            reference_range=(0.35, 0.58),
        ),
        MetricJudgment(
            metric_name="focus_recall_at_3",
            current_value=current.focus_recall_at_3,
            baseline_value=baseline.focus_recall_at_3,
            relative_trend=_relative_trend(current.focus_recall_at_3, baseline.focus_recall_at_3),
            reference_source=(
                "No reliable external academic reference was identified; current Focus Recall@3 "
                "is a lexical proxy and may undercount semantic matches."
            ),
            reference_range=None,
            judgment_level="no_external_reference",
            rationale="Report the relative trend only; do not make an absolute pass/fail judgment.",
        ),
    ]


def _judgment_with_reference(
    *,
    metric_name: Literal["requirement_recall", "explicit_requirement_recall", "mapping_precision"],
    current_value: float,
    baseline_value: float,
    reference_source: str,
    reference_range: tuple[float, float],
) -> MetricJudgment:
    lower, upper = reference_range
    trend = _relative_trend(current_value, baseline_value)
    if current_value >= upper:
        level: JudgmentLevel = "competitive"
        rationale = f"{current_value:.3f} reaches or exceeds the reference upper bound {upper:.2f}."
    else:
        level = "directional_gap"
        gap = max(0.0, lower - current_value)
        rationale = (
            f"{current_value:.3f} is {trend} relative to the baseline {baseline_value:.3f}, "
            f"but remains {gap:.3f} below the reference lower bound {lower:.2f}."
        )
    return MetricJudgment(
        metric_name=metric_name,
        current_value=current_value,
        baseline_value=baseline_value,
        relative_trend=trend,
        reference_source=reference_source,
        reference_range=reference_range,
        judgment_level=level,
        rationale=rationale,
    )


def _relative_trend(current_value: float, baseline_value: float) -> RelativeTrend:
    if current_value > baseline_value:
        return "improved"
    if current_value < baseline_value:
        return "regressed"
    return "unchanged"


def tokens(text: str) -> set[str]:
    return {item.casefold() for item in TOKEN.findall(text)} - STOPWORDS


def lexical_recall(reference: str, candidate: str) -> float:
    expected = tokens(reference)
    if not expected:
        return 1.0
    return len(expected & tokens(candidate)) / len(expected)


def evaluate_requirement_capabilities(
    claims: list[Claim],
    *,
    explicit_points: list[str] | None,
    code_derived_constraints: list[str] | None,
    code_derived_labels_comparable: bool = True,
) -> RequirementCapabilityMetrics:
    """Score explicit extraction and inferred semantic constraints independently."""
    explicit_claims = [
        claim.value for claim in claims if "EV-REQ-INPUT" in claim.evidence_ids
    ]
    inferred_claims = [
        claim.value for claim in claims if any(item.startswith("EV-HUNK-") for item in claim.evidence_ids)
    ]
    explicit_text = "\n".join(explicit_claims)
    inferred_text = "\n".join(inferred_claims)
    explicit_recall = (
        mean([lexical_recall(point, explicit_text) for point in explicit_points])
        if explicit_points is not None
        else None
    )
    explicit_status: Literal["available", "not_labeled"] = (
        "available" if explicit_points is not None else "not_labeled"
    )
    if code_derived_constraints is None:
        return RequirementCapabilityMetrics(
            explicit_requirement_recall=explicit_recall,
            explicit_label_status=explicit_status,
            code_derived_label_status="not_labeled",
        )
    if not code_derived_labels_comparable:
        return RequirementCapabilityMetrics(
            explicit_requirement_recall=explicit_recall,
            explicit_label_status=explicit_status,
            code_derived_label_status="not_comparable_language",
        )
    semantic_recall = mean(
        [lexical_recall(constraint, inferred_text) for constraint in code_derived_constraints]
    )
    precision = (
        mean(
            [
                max(
                    (lexical_recall(constraint, claim) for constraint in code_derived_constraints),
                    default=0.0,
                )
                for claim in inferred_claims
            ]
        )
        if inferred_claims
        else None
    )
    return RequirementCapabilityMetrics(
        explicit_requirement_recall=explicit_recall,
        explicit_label_status=explicit_status,
        semantic_constraint_recall=semantic_recall,
        inferred_constraint_precision=precision,
        code_derived_label_status="available",
    )


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def audit_evidence(patch: str, evidence: list[EvidenceCandidate]) -> list[EvidenceAudit]:
    hunks = parse_unified_diff(patch)
    paths = {hunk.file_path for hunk in hunks}
    audits: list[EvidenceAudit] = []
    for item in evidence:
        if item.file_path not in paths:
            audits.append(
                EvidenceAudit(evidence_id=item.evidence_id, valid=False, reason="unknown_file")
            )
            continue
        in_hunk = any(
            hunk.file_path == item.file_path
            and hunk.new_start <= item.line_start <= _hunk_end(hunk)
            for hunk in hunks
        )
        audits.append(
            EvidenceAudit(
                evidence_id=item.evidence_id,
                valid=in_hunk,
                reason="valid" if in_hunk else "line_outside_diff_hunk",
            )
        )
    return audits


def _hunk_end(hunk: ParsedHunk) -> int:
    return hunk.new_start + max(hunk.new_count, 1) - 1
