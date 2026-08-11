from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from pr_decision.models import MappingResult, RequirementSet, RiskAssessment
from pr_decision.quality_gate import validate_candidate
from pr_decision.tool_loop import ToolLoopMetrics
from pr_decision.tool_trace import TraceEvent

SESSION_ARTIFACTS = [
    "manifest.json",
    "input/requirement.md",
    "input/change.patch",
    "requirement.json",
    "mapping.json",
    "risk.json",
    "brief.md",
    "tool-trace.jsonl",
    "metrics.json",
]


def renumber_trace_events(events: Sequence[TraceEvent]) -> list[TraceEvent]:
    """Create one Session-wide trace sequence from per-Agent traces."""
    return [event.model_copy(update={"sequence": index}) for index, event in enumerate(events, start=1)]


def combine_tool_loop_metrics(metrics: Sequence[ToolLoopMetrics]) -> ToolLoopMetrics:
    """Aggregate the per-Agent loop metrics stored with a Session."""
    attempts = sum(item.structured_action_attempts for item in metrics)
    failures = sum(item.schema_validation_failures for item in metrics)
    retries = sum(item.repair_retries for item in metrics)
    return ToolLoopMetrics(
        structured_action_attempts=attempts,
        schema_validation_failures=failures,
        schema_validation_failure_rate=failures / attempts if attempts else 0.0,
        repair_retries=retries,
        repair_retry_rate=retries / attempts if attempts else 0.0,
        tool_calls=sum(item.tool_calls for item in metrics),
    )


class SessionManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(min_length=1)
    input_level: Literal["L0", "L1", "L2", "L3"]
    source_input_level: Literal["L1", "L2", "L3"] | None = None
    status: Literal["complete"] = "complete"
    artifacts: list[str] = Field(min_length=1)


class PendingMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["not_collected"] = "not_collected"
    available_from: Literal["Task 3"] = "Task 3"


class SessionStore:
    """Persist one validated local analysis session using fixed artifact paths."""

    def __init__(self, output_dir: Path) -> None:
        self.output_dir = output_dir

    def persist(
        self,
        *,
        session_id: str,
        input_level: Literal["L1", "L2", "L3"],
        source_input_level: Literal["L1", "L2", "L3"] | None = None,
        requirement_text: str,
        patch: str,
        requirement: RequirementSet,
        mapping: MappingResult,
        risk: RiskAssessment,
        brief: str,
        tool_trace: Sequence[TraceEvent] | None = None,
        metrics: ToolLoopMetrics | None = None,
        additional_artifacts: dict[str, str] | None = None,
    ) -> None:
        if (tool_trace is None) is not (metrics is None):
            raise ValueError("tool_trace and metrics must be provided together")
        validate_candidate(
            {
                "input_level": input_level,
                "mapping": mapping.model_dump(mode="json"),
                "risk": risk.model_dump(mode="json"),
            }
        )
        additional_artifacts = additional_artifacts or {}
        manifest = SessionManifest(
            session_id=session_id,
            input_level=input_level,
            source_input_level=source_input_level,
            artifacts=[*SESSION_ARTIFACTS, *additional_artifacts],
        )
        persisted_metrics: BaseModel = metrics if metrics is not None else PendingMetrics()

        input_dir = self.output_dir / "input"
        input_dir.mkdir(parents=True, exist_ok=True)
        self._write_model("manifest.json", manifest)
        self._write_text("input/requirement.md", requirement_text)
        self._write_text("input/change.patch", patch)
        self._write_model("requirement.json", requirement)
        self._write_model("mapping.json", mapping)
        self._write_model("risk.json", risk)
        self._write_text("brief.md", brief)
        trace_content = ""
        if tool_trace is not None:
            trace_content = "".join(event.model_dump_json() + "\n" for event in tool_trace)
        self._write_text("tool-trace.jsonl", trace_content, add_final_newline=False)
        self._write_model("metrics.json", persisted_metrics)
        for relative_path, content in additional_artifacts.items():
            self._write_text(relative_path, content)

    def _write_model(self, relative_path: str, model: BaseModel) -> None:
        self._write_text(relative_path, model.model_dump_json(indent=2))

    def _write_text(
        self,
        relative_path: str,
        content: str,
        *,
        add_final_newline: bool = True,
    ) -> None:
        if add_final_newline and not content.endswith("\n"):
            content += "\n"
        (self.output_dir / relative_path).write_text(content, encoding="utf-8")
