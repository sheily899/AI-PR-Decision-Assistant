from __future__ import annotations

from pathlib import Path

from pr_decision.agents.change_mapper import ChangeMapper
from pr_decision.agents.requirement import RequirementInterpreter
from pr_decision.agents.risk import RiskSynthesizer
from pr_decision.brief_renderer import render_risk_brief
from pr_decision.evaluation.dataset import load_validated_cases
from pr_decision.evaluation.repository_snapshot import repository_snapshot
from pr_decision.model_provider import DeepSeekProvider, ModelProvider
from pr_decision.session_store import SessionStore
from pr_decision.tool_loop import ToolLoopMetrics
from pr_decision.tool_trace import TraceEvent


def generate_requirement_sessions(
    manifest_path: Path, sessions_root: Path, *, model: str = "deepseek-v4-flash"
) -> list[Path]:
    """Generate local, schema-validated Agent Sessions for the core ablation."""
    cases = [case.model_dump(mode="json") for case in load_validated_cases(manifest_path)]
    outputs: list[Path] = []
    for case in cases:
        with repository_snapshot(
            case["source"]["repo_url"], case["source"]["base_sha"]
        ) as repo_root:
            for mode in ("diff_only", "requirement_diff"):
                output = sessions_root / case["case_id"] / mode
                _run_case(
                    case,
                    mode=mode,
                    output_dir=output,
                    provider=DeepSeekProvider(model=model),
                    repo_root=repo_root,
                )
                outputs.append(output)
    return outputs


def _run_case(
    case: dict,
    *,
    mode: str,
    output_dir: Path,
    provider: ModelProvider,
    repo_root: Path,
) -> None:
    supplied_requirement = case["input"]["requirement"]
    requirement_text = (
        f"{supplied_requirement['title']}\n{supplied_requirement['description']}"
        if mode == "requirement_diff"
        else "No authored requirement was supplied. Infer only cautious change intent from the Diff."
    )
    source_id = "EV-REQ-INPUT" if mode == "requirement_diff" else "EV-DIFF-ONLY-INPUT"
    requirement = RequirementInterpreter(provider=provider).run(
        input_level="L2", requirement_text=requirement_text, source_evidence_id=source_id
    )
    if requirement.requirement_set is None:
        raise RuntimeError(f"{case['case_id']}:{mode}: requirement agent degraded")
    mapping = ChangeMapper(provider=provider, repo_root=repo_root).run(
        requirements=requirement.requirement_set,
        patch=case["input"]["patch"],
        input_level=case["input_level"],
        max_tokens=8_000,
    )
    if mapping.mapping is None:
        raise RuntimeError(f"{case['case_id']}:{mode}: mapping agent degraded")
    risk = RiskSynthesizer(provider=provider).run(
        requirements=requirement.requirement_set, mapping=mapping.mapping
    )
    if risk.risk_assessment is None:
        raise RuntimeError(f"{case['case_id']}:{mode}: risk agent degraded")
    traces = _renumber([*requirement.trace, *mapping.trace, *risk.trace])
    metrics = _combine_metrics([requirement.metrics, mapping.metrics, risk.metrics])
    SessionStore(output_dir).persist(
        session_id=f"{case['case_id']}-{mode}",
        input_level=case["input_level"],
        requirement_text=requirement_text,
        patch=case["input"]["patch"],
        requirement=requirement.requirement_set,
        mapping=mapping.mapping,
        risk=risk.risk_assessment,
        brief=render_risk_brief(risk.risk_assessment, mapping.mapping),
        tool_trace=traces,
        metrics=metrics,
    )


def _renumber(events: list[TraceEvent]) -> list[TraceEvent]:
    return [event.model_copy(update={"sequence": index}) for index, event in enumerate(events, start=1)]


def _combine_metrics(metrics: list[ToolLoopMetrics]) -> ToolLoopMetrics:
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
