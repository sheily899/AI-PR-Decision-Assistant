from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from pr_decision.model_provider import ModelProvider
from pr_decision.models import RequirementPoint, RequirementSet, StrictModel
from pr_decision.session_store import combine_tool_loop_metrics, renumber_trace_events
from pr_decision.tool_loop import ToolLoop, ToolLoopMetrics
from pr_decision.tool_trace import TraceEvent
from pr_decision.tools.risk_patterns import lookup_risk_pattern

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "requirement.md"
CHECKLIST_PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "requirement_checklist.md"

ISO25010Characteristic = Literal[
    "functional_suitability",
    "performance_efficiency",
    "compatibility",
    "usability",
    "reliability",
    "security",
    "maintainability",
    "portability",
]
ISO25010_CHARACTERISTICS: set[ISO25010Characteristic] = {
    "functional_suitability",
    "performance_efficiency",
    "compatibility",
    "usability",
    "reliability",
    "security",
    "maintainability",
    "portability",
}


class InvalidRequirementOutputError(RuntimeError):
    """Raised when a completed Agent action violates the RequirementSet contract."""


class RequirementFinalOutput(StrictModel):
    points: list[RequirementPoint] = Field(min_length=1)


class ISO25010Check(StrictModel):
    characteristic: ISO25010Characteristic
    decision: Literal["added", "skipped"]
    reason: str = Field(min_length=1)
    requirement_ids: list[str] = Field(default_factory=list)


class RequirementChecklistOutput(StrictModel):
    additional_points: list[RequirementPoint] = Field(default_factory=list)
    checks: list[ISO25010Check] = Field(min_length=8, max_length=8)

    @model_validator(mode="after")
    def validate_complete_checklist(self) -> RequirementChecklistOutput:
        characteristics = {check.characteristic for check in self.checks}
        if characteristics != ISO25010_CHARACTERISTICS:
            raise ValueError("ISO 25010 checklist must cover every characteristic exactly once")
        added_ids = {point.requirement_id for point in self.additional_points}
        for check in self.checks:
            if check.decision == "skipped" and check.requirement_ids:
                raise ValueError("skipped ISO 25010 checks cannot reference new requirement ids")
            if check.decision == "added" and not check.requirement_ids:
                raise ValueError("added ISO 25010 checks must reference new requirement ids")
            if not set(check.requirement_ids) <= added_ids:
                raise ValueError("ISO 25010 check references an unknown additional requirement")
        return self


class RequirementInterpretationResult(StrictModel):
    status: Literal["completed", "degraded"]
    requirement_set: RequirementSet | None = None
    limitations: list[str] = Field(default_factory=list)
    trace: list[TraceEvent]
    metrics: ToolLoopMetrics


class RequirementInterpreter:
    def __init__(
        self,
        *,
        provider: ModelProvider,
        max_tool_calls: int = 3,
        enable_iso_25010_checklist: bool = False,
    ) -> None:
        self._loop = ToolLoop(
            provider=provider,
            tools={"lookup_risk_pattern": lookup_risk_pattern},
            max_tool_calls=max_tool_calls,
        )
        self._checklist_loop = ToolLoop(provider=provider, tools={}, max_tool_calls=0)
        self._enable_iso_25010_checklist = enable_iso_25010_checklist

    def run(
        self,
        *,
        input_level: Literal["L1", "L2"],
        requirement_text: str,
        source_evidence_id: str,
        diff_summary: str | None = None,
    ) -> RequirementInterpretationResult:
        def validate_final(payload: dict) -> dict:
            output = RequirementFinalOutput.model_validate(payload)
            _validate_source_contract(output, input_level, source_evidence_id)
            return output.model_dump(mode="json")

        loop_result = self._loop.run(
            {
                "system_prompt": PROMPT_PATH.read_text(encoding="utf-8"),
                "input_level": input_level,
                "requirement": requirement_text,
                "source_evidence_id": source_evidence_id,
            },
            final_validator=validate_final,
        )
        if loop_result.status == "degraded":
            return RequirementInterpretationResult(
                status="degraded",
                limitations=[loop_result.limitation or "Requirement analysis was limited."],
                trace=loop_result.trace,
                metrics=loop_result.metrics,
            )

        output = RequirementFinalOutput.model_validate(loop_result.final_result)
        initial_requirement_set = RequirementSet(
            claims=[point.statement for point in output.points],
            points=output.points,
        )
        if not self._enable_iso_25010_checklist or diff_summary is None:
            return RequirementInterpretationResult(
                status="completed",
                requirement_set=initial_requirement_set,
                trace=loop_result.trace,
                metrics=loop_result.metrics,
            )

        checklist_result = self._checklist_loop.run(
            {
                "system_prompt": CHECKLIST_PROMPT_PATH.read_text(encoding="utf-8"),
                "input_level": input_level,
                "requirement": requirement_text,
                "diff_summary": diff_summary,
                "source_evidence_id": source_evidence_id,
                "initial_points": [point.model_dump(mode="json") for point in output.points],
            },
            final_validator=lambda payload: _validate_checklist_output(
                payload,
                input_level=input_level,
                source_evidence_id=source_evidence_id,
                initial_points=output.points,
            ),
        )
        trace = renumber_trace_events([*loop_result.trace, *checklist_result.trace])
        metrics = combine_tool_loop_metrics([loop_result.metrics, checklist_result.metrics])
        if checklist_result.status == "degraded":
            return RequirementInterpretationResult(
                status="completed",
                requirement_set=initial_requirement_set,
                limitations=[
                    "ISO 25010 checklist enrichment was unavailable: "
                    + (checklist_result.limitation or "unknown limitation")
                ],
                trace=trace,
                metrics=metrics,
            )

        checklist_output = RequirementChecklistOutput.model_validate(checklist_result.final_result)
        points = [*output.points, *checklist_output.additional_points]

        return RequirementInterpretationResult(
            status="completed",
            requirement_set=RequirementSet(
                claims=[point.statement for point in points],
                points=points,
            ),
            trace=trace,
            metrics=metrics,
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


def _validate_checklist_output(
    payload: dict,
    *,
    input_level: Literal["L1", "L2"],
    source_evidence_id: str,
    initial_points: list[RequirementPoint],
) -> dict:
    output = RequirementChecklistOutput.model_validate(payload)
    initial_ids = {point.requirement_id for point in initial_points}
    additional_ids = [point.requirement_id for point in output.additional_points]
    if initial_ids.intersection(additional_ids) or len(set(additional_ids)) != len(additional_ids):
        raise ValueError("ISO 25010 additions must use unique requirement ids")
    for point in output.additional_points:
        if point.statement.basis != "inferred":
            raise ValueError("ISO 25010 additions must use inferred basis")
        if source_evidence_id not in point.statement.evidence_ids:
            raise ValueError("ISO 25010 addition does not cite the provided source")
        if point.inference_reason is None:
            raise ValueError("ISO 25010 addition must explain its inferred requirement")
    return output.model_dump(mode="json")


def summarize_diff_for_requirement_checklist(patch: str) -> str:
    """Expose only changed-file and hunk metadata to the requirement checklist pass."""
    files: list[str] = []
    hunks: list[str] = []
    for line in patch.splitlines():
        if line.startswith("diff --git "):
            parts = line.split()
            if len(parts) >= 4:
                files.append(parts[3].removeprefix("b/"))
        elif line.startswith("@@"):
            hunks.append(line)
    file_summary = ", ".join(dict.fromkeys(files)) or "no file metadata available"
    hunk_summary = "; ".join(hunks[:8]) or "no hunk metadata available"
    return f"Changed files: {file_summary}. Hunk metadata: {hunk_summary}."
