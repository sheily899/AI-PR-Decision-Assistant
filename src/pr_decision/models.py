from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Claim(StrictModel):
    value: str = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)
    basis: Literal["explicit", "inferred", "tool_observed"]
    evidence_ids: list[str] = Field(min_length=1)


class CodeEvidence(StrictModel):
    evidence_id: str = Field(min_length=1)
    file_path: str = Field(min_length=1)
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    source: Literal["diff", "repo_tool"]
    excerpt_hash: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")


class GherkinCriterion(StrictModel):
    given: str = Field(min_length=1)
    when: str = Field(min_length=1)
    then: str = Field(min_length=1)


class RequirementPoint(StrictModel):
    requirement_id: str = Field(min_length=1)
    statement: Claim
    acceptance_criteria: list[GherkinCriterion] = Field(min_length=1)
    inference_reason: str | None = Field(default=None, min_length=1)


class RequirementSet(StrictModel):
    claims: list[Claim] = Field(min_length=1)
    points: list[RequirementPoint] = Field(default_factory=list)


class MappingResult(StrictModel):
    claims: list[Claim] = Field(min_length=1)
    evidence: list[CodeEvidence] = Field(min_length=1)
    coverage_status: Literal["covered", "uncovered", "not_assessable"] = (
        "not_assessable"
    )
    omitted_files: list[str] = Field(default_factory=list)


class CodeDerivedConstraint(StrictModel):
    """A behavior constraint inferred from code, never an authored requirement."""

    constraint_id: str = Field(min_length=1)
    statement: Claim
    rationale: str = Field(min_length=1)


class ReviewFocus(StrictModel):
    focus_id: str = Field(min_length=1)
    claim: Claim
    reviewer_question: str = Field(min_length=1)
    counter_evidence: list[str] = Field(min_length=1)
    review_status: Literal["passed", "failed", "not_assessable"]
    attention_priority: Literal["P0", "P1", "P2"]
    security_severity: Literal["low", "medium", "high", "not_applicable"] = (
        "not_applicable"
    )


class RiskLimitation(StrictModel):
    claim: Claim
    reason: Literal["confidence_below_0.60", "counter_evidence_failed"]


class RiskAssessment(StrictModel):
    claims: list[Claim] = Field(default_factory=list)
    reviewer_questions: list[Claim] = Field(default_factory=list, max_length=3)
    attention_priority: Literal["P0", "P1", "P2"]
    security_severity: Literal["low", "medium", "high", "not_applicable"]
    top_review_focus: list[ReviewFocus] = Field(default_factory=list, max_length=3)
    limitations: list[RiskLimitation] = Field(default_factory=list)


class RequirementSource(StrictModel):
    source_id: str = Field(min_length=1)
    kind: Literal[
        "prd",
        "jira",
        "tapd",
        "feishu",
        "github_issue",
        "pr_description",
        "commit_message",
        "pr_title",
    ]
    title: str = ""
    body: str = ""
    acceptance_criteria: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)


class SourceConflict(StrictModel):
    conflict_id: str = Field(min_length=1)
    source_ids: list[str] = Field(min_length=2, max_length=2)
    description: str = Field(min_length=1)
    resolvable: bool


class ContextInput(StrictModel):
    patch: str
    sources: list[RequirementSource] = Field(default_factory=list)
    conflicts: list[SourceConflict] = Field(default_factory=list)


class ResolvedContext(StrictModel):
    input_level: Literal["L1", "L2", "L3"]
    sources: list[RequirementSource]
    conflicts: list[SourceConflict] = Field(default_factory=list)
    capabilities: list[
        Literal[
            "interpret_requirements",
            "infer_requirements",
            "assess_requirement_coverage",
            "summarize_changes",
            "synthesize_review_focus",
        ]
    ]


class DegradedContext(StrictModel):
    input_level: Literal["L0"] = "L0"
    sources: list[RequirementSource] = Field(default_factory=list)
    conflicts: list[SourceConflict] = Field(default_factory=list)
    missing_information: list[str] = Field(min_length=1)
    safe_recommendations: list[str] = Field(min_length=1)


class DegradedResult(StrictModel):
    input_level: Literal["L0"]
    missing_information: list[str] = Field(min_length=1)
    safe_recommendations: list[str] = Field(min_length=1)
