from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TraceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sequence: int = Field(ge=1)
    action: Literal["final", "call_tool"] | None
    tool_name: str | None = None
    arguments: dict[str, Any] = Field(default_factory=dict)
    reason: str | None = None
    schema_valid: bool
    repair_retry: bool = False
    failure_category: Literal[
        "structured_action_schema",
        "final_output_schema",
        "final_output_contract",
    ] | None = None
    validation_error: str | None = None
    policy_result: Literal["accepted", "rejected", "not_applicable"]
    tool_result_summary: str | None = None
    elapsed_ms: float = Field(ge=0.0)
