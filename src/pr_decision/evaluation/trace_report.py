from __future__ import annotations

import json
from enum import Enum
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from pr_decision.agents.change_mapper import ChangeMapper
from pr_decision.agents.requirement import RequirementInterpreter
from pr_decision.agents.risk import RiskSynthesizer
from pr_decision.model_provider import FakeProvider
from pr_decision.models import StrictModel
from pr_decision.tool_loop import ToolLoopMetrics
from pr_decision.tool_trace import TraceEvent


class FailureCategory(str, Enum):
    MODEL_JSON_INVALID = "model_json_invalid"
    TOOL_ARGUMENTS_INVALID = "tool_arguments_invalid"
    TOOL_RESULT_INSUFFICIENT = "tool_result_insufficient"
    BUDGET_EXHAUSTED = "budget_exhausted"


class AgentScripts(StrictModel):
    requirement_interpreter: list[dict[str, Any] | str] = Field(min_length=1)
    change_mapper: list[dict[str, Any] | str] = Field(min_length=1)
    risk_synthesizer: list[dict[str, Any] | str] = Field(min_length=1)


class AutonomyCase(StrictModel):
    case_id: str = Field(min_length=1)
    input_sufficiency: Literal["sufficient", "insufficient"]
    requirement_text: str = Field(min_length=1)
    source_evidence_id: str = Field(min_length=1)
    patch: str = Field(min_length=1)
    repo_root: str = Field(min_length=1)
    scripts: AgentScripts


class AutonomyCases(StrictModel):
    cases: list[AutonomyCase] = Field(min_length=2, max_length=2)


class CaseAgentTrace(StrictModel):
    agent: str
    status: Literal["completed", "degraded"]
    actions: list[str]
    reasons: list[str]
    tool_calls: int
    failure_category: FailureCategory | None = None


class CaseTraceReport(StrictModel):
    case_id: str
    input_sufficiency: Literal["sufficient", "insufficient"]
    agents: list[CaseAgentTrace]


class AgentMetricsReport(StrictModel):
    agent: str
    runs: int
    schema_validation_failure_rate: float
    repair_retry_rate: float
    tool_calls: int
    budget_exhaustions: int


class TraceCapabilityReport(StrictModel):
    provider: Literal["FakeProvider"] = "FakeProvider"
    scope_limitation: str = (
        "Scripted actions verify the project protocol; this does not establish local model capability."
    )
    cases: list[CaseTraceReport]
    agents: list[AgentMetricsReport]


class _ObservedRun:
    def __init__(
        self,
        *,
        agent: str,
        status: Literal["completed", "degraded"],
        trace: list[TraceEvent],
        metrics: ToolLoopMetrics,
        limitation: str | None,
    ) -> None:
        self.agent = agent
        self.status = status
        self.trace = trace
        self.metrics = metrics
        self.limitation = limitation


def build_trace_report(cases_path: Path, *, project_root: Path) -> TraceCapabilityReport:
    definitions = AutonomyCases.model_validate_json(cases_path.read_text(encoding="utf-8"))
    case_reports: list[CaseTraceReport] = []
    observed_by_agent: dict[str, list[_ObservedRun]] = {}

    for case in definitions.cases:
        runs = _run_case(case, project_root=project_root)
        case_reports.append(
            CaseTraceReport(
                case_id=case.case_id,
                input_sufficiency=case.input_sufficiency,
                agents=[_case_trace(run) for run in runs],
            )
        )
        for run in runs:
            observed_by_agent.setdefault(run.agent, []).append(run)

    return TraceCapabilityReport(
        cases=case_reports,
        agents=[
            _aggregate(agent, runs)
            for agent, runs in sorted(observed_by_agent.items())
        ],
    )


def _run_case(case: AutonomyCase, *, project_root: Path) -> list[_ObservedRun]:
    requirement = RequirementInterpreter(
        provider=FakeProvider(case.scripts.requirement_interpreter)
    ).run(
        input_level="L1",
        requirement_text=case.requirement_text,
        source_evidence_id=case.source_evidence_id,
    )
    if requirement.requirement_set is None:
        raise ValueError(f"{case.case_id}: requirement fixture did not complete")

    mapping = ChangeMapper(
        provider=FakeProvider(case.scripts.change_mapper),
        repo_root=project_root / case.repo_root,
    ).run(
        requirements=requirement.requirement_set,
        patch=case.patch,
        input_level="L1",
        max_tokens=200,
    )
    if mapping.mapping is None:
        raise ValueError(f"{case.case_id}: mapping fixture did not complete")

    risk = RiskSynthesizer(
        provider=FakeProvider(case.scripts.risk_synthesizer)
    ).run(requirements=requirement.requirement_set, mapping=mapping.mapping)

    return [
        _ObservedRun(
            agent="requirement_interpreter",
            status=requirement.status,
            trace=requirement.trace,
            metrics=requirement.metrics,
            limitation="; ".join(requirement.limitations) or None,
        ),
        _ObservedRun(
            agent="change_mapper",
            status=mapping.status,
            trace=mapping.trace,
            metrics=mapping.metrics,
            limitation="; ".join(mapping.limitations) or None,
        ),
        _ObservedRun(
            agent="risk_synthesizer",
            status=risk.status,
            trace=risk.trace,
            metrics=risk.metrics,
            limitation="; ".join(risk.limitations) or None,
        ),
    ]


def classify_failure(
    trace: list[TraceEvent], limitation: str | None
) -> FailureCategory | None:
    if any(not event.schema_valid for event in trace):
        return FailureCategory.MODEL_JSON_INVALID
    if limitation and "Tool execution failed:" in limitation:
        return FailureCategory.TOOL_ARGUMENTS_INVALID
    if limitation and "Tool call budget exhausted." in limitation:
        return FailureCategory.BUDGET_EXHAUSTED
    for event in trace:
        if event.tool_result_summary:
            try:
                result = json.loads(event.tool_result_summary)
            except json.JSONDecodeError:
                continue
            if result.get("status") == "degraded":
                return FailureCategory.TOOL_RESULT_INSUFFICIENT
    return None


def _case_trace(run: _ObservedRun) -> CaseAgentTrace:
    return CaseAgentTrace(
        agent=run.agent,
        status=run.status,
        actions=[event.action or "schema_invalid" for event in run.trace],
        reasons=[
            event.reason or event.validation_error or "No reason supplied."
            for event in run.trace
        ],
        tool_calls=run.metrics.tool_calls,
        failure_category=classify_failure(run.trace, run.limitation),
    )


def _aggregate(agent: str, runs: list[_ObservedRun]) -> AgentMetricsReport:
    attempts = sum(run.metrics.structured_action_attempts for run in runs)
    failures = sum(run.metrics.schema_validation_failures for run in runs)
    retries = sum(run.metrics.repair_retries for run in runs)
    return AgentMetricsReport(
        agent=agent,
        runs=len(runs),
        schema_validation_failure_rate=failures / attempts if attempts else 0.0,
        repair_retry_rate=retries / attempts if attempts else 0.0,
        tool_calls=sum(run.metrics.tool_calls for run in runs),
        budget_exhaustions=sum(
            run.limitation == "Tool call budget exhausted." for run in runs
        ),
    )


def render_markdown(report: TraceCapabilityReport) -> str:
    lines = [
        "# Model Capability Report",
        "",
        f"Provider: {report.provider}",
        "",
        f"Scope: {report.scope_limitation}",
        "",
        "## Per-Agent Metrics",
        "",
        "| Agent | Runs | Schema failure rate | Repair retry rate | Tool calls | Budget exhaustions |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    lines.extend(
        f"| {item.agent} | {item.runs} | {item.schema_validation_failure_rate:.3f} | "
        f"{item.repair_retry_rate:.3f} | {item.tool_calls} | {item.budget_exhaustions} |"
        for item in report.agents
    )
    lines.extend(["", "## Case Traces", ""])
    for case in report.cases:
        lines.append(f"### {case.case_id} ({case.input_sufficiency})")
        lines.append("")
        for agent in case.agents:
            failure = agent.failure_category.value if agent.failure_category else "none"
            lines.append(
                f"- `{agent.agent}`: actions={agent.actions}; tool_calls={agent.tool_calls}; "
                f"failure={failure}; reasons={agent.reasons}"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
