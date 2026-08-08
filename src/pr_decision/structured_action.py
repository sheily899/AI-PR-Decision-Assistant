from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter


class StrictAction(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FinalAction(StrictAction):
    action: Literal["final"]
    result: dict[str, Any]
    reason: str = Field(min_length=1)


class CallToolAction(StrictAction):
    action: Literal["call_tool"]
    tool_name: str = Field(min_length=1)
    arguments: dict[str, Any]
    reason: str = Field(min_length=1)


StructuredAction = Annotated[FinalAction | CallToolAction, Field(discriminator="action")]
STRUCTURED_ACTION_ADAPTER = TypeAdapter(StructuredAction)


def parse_action(payload: dict[str, Any] | str) -> StructuredAction:
    if isinstance(payload, str):
        return STRUCTURED_ACTION_ADAPTER.validate_json(payload)
    return STRUCTURED_ACTION_ADAPTER.validate_python(payload)
