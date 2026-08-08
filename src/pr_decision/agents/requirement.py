from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError

from pr_decision.model_provider import ModelProvider
from pr_decision.models import RequirementPoint, RequirementSet, StrictModel
from pr_decision.tool_loop import ToolLoop, ToolLoopMetrics
from pr_decision.tool_trace import TraceEvent
from pr_decision.tools.risk_patterns import lookup_risk_pattern

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "requirement.md"


class InvalidRequirementOutputError(RuntimeError):
    """Raised when a completed Agent action violates the RequirementSet contract."""


class RequirementFinalOutput(StrictModel):
    points: list[RequirementPoint] = Field(min_length=1)


class RequirementInterpretationResult(StrictModel):
    status: Literal["completed", "degraded"]
    requirement_set: RequirementSet | None = None
    limitations: list[str] = Field(default_factory=list)
    trace: list[TraceEvent]
    metrics: ToolLoopMetrics


class RequirementInterpreter:
    def __init__(self, *, provider: ModelProvider, max_tool_calls: int = 3) -> None:
        self._loop = ToolLoop(
            provider=provider,
            tools={"lookup_risk_pattern": lookup_risk_pattern},
            max_tool_calls=max_tool_calls,
        )

    def run(
        self,
        *,
        input_level: Literal["L1", "L2"],
        requirement_text: str,
        source_evidence_id: str,
    ) -> RequirementInterpretationResult:
        loop_result = self._loop.run(
            {
                "system_prompt": PROMPT_PATH.read_text(encoding="utf-8"),
                "input_level": input_level,
                "requirement": requirement_text,
                "source_evidence_id": source_evidence_id,
            }
        )
        if loop_result.status == "degraded":
            return RequirementInterpretationResult(
                status="degraded",
                limitations=[loop_result.limitation or "Requirement analysis was limited."],
                trace=loop_result.trace,
                metrics=loop_result.metrics,
            )

        try:
            output = RequirementFinalOutput.model_validate(loop_result.final_result)
            _validate_source_contract(output, input_level, source_evidence_id)
        except (ValidationError, ValueError) as error:
            raise InvalidRequirementOutputError(
                "Requirement Interpreter returned an invalid RequirementSet"
            ) from error

        return RequirementInterpretationResult(
            status="completed",
            requirement_set=RequirementSet(
                claims=[point.statement for point in output.points],
                points=output.points,
            ),
            trace=loop_result.trace,
            metrics=loop_result.metrics,
        )


def _validate_source_contract(
    output: RequirementFinalOutput,
    input_level: Literal["L1", "L2"],
    source_evidence_id: str,
) -> None:
    for point in output.points:
        if source_evidence_id not in point.statement.evidence_ids:
            raise ValueError("requirement point does not cite the provided source")
        if input_level == "L2" and point.statement.basis != "inferred":
            raise ValueError("L2 requirement points must use inferred basis")
