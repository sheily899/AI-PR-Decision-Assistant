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


class RiskAssessment(StrictModel):
    claims: list[Claim] = Field(min_length=1)
    reviewer_questions: list[Claim] = Field(min_length=1, max_length=3)
    attention_priority: Literal["P0", "P1", "P2"]
    security_severity: Literal["low", "medium", "high", "not_applicable"]


class DegradedResult(StrictModel):
    input_level: Literal["L0"]
    missing_information: list[str] = Field(min_length=1)
    safe_recommendations: list[str] = Field(min_length=1)
