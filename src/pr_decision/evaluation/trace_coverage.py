from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from pr_decision.models import StrictModel


class TraceAdjudication(StrictModel):
    adjudicator_id: str = Field(min_length=1)
    adjudicated_at: str = Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
    alignment_basis: Literal["blinded_human_adjudication"]
    requirement_matches: dict[str, list[str]]
    supported_mapping_claim_ids: dict[str, list[str]]
    supported_focus_ids: dict[str, list[str]]
    notes: str = Field(min_length=1)


class TraceAlignmentTemplate(StrictModel):
    """Pins a prediction-to-GT annotation task without pre-filling semantic judgments."""

    schema_version: Literal[1]
    status: Literal["pending_blind_adjudication", "blind_frozen"]
    case_id: str = Field(pattern=r"^case-[0-9]{3}$")
    mode: Literal["diff_only", "requirement_diff"]
    session_fingerprint: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    gt_requirement_ids: list[str] = Field(min_length=1)
    gt_mapping_ids: list[str] = Field(min_length=1)
    gt_focus_ids: list[str] = Field(min_length=1)
    predicted_requirement_ids: list[str]
    predicted_focus_ids: list[str]
    mapping_claim_ids_available: bool
    adjudication: TraceAdjudication | None = None

    @model_validator(mode="after")
    def require_metadata_for_frozen_alignment(self) -> TraceAlignmentTemplate:
        if self.status == "blind_frozen" and self.adjudication is None:
            raise ValueError("blind-frozen alignment requires independent adjudication metadata")
        if self.status == "pending_blind_adjudication" and self.adjudication is not None:
            raise ValueError("pending alignment must not contain adjudication results")
        return self
