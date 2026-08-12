from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pr_decision.agents.change_mapper import ChangeMapper
from pr_decision.agents.requirement import RequirementInterpreter
from pr_decision.agents.risk import RiskSynthesizer
from pr_decision.brief_renderer import render_risk_brief
from pr_decision.context_resolver import ContextResolver
from pr_decision.evaluation.dataset import load_validated_cases
from pr_decision.evaluation.repository_snapshot import repository_snapshot
from pr_decision.model_provider import DeepSeekProvider, ModelProvider
from pr_decision.models import ContextInput, DegradedContext, RequirementSource
from pr_decision.session_store import (
    SESSION_ARTIFACTS,
    SessionStore,
    combine_tool_loop_metrics,
    renumber_trace_events,
)


def evaluation_input_levels(
    source_input_level: Literal["L1", "L2", "L3"], *, mode: str
) -> tuple[Literal["L1", "L2", "L3"], Literal["L1", "L2", "L3"]]:
    """Keep case provenance distinct from the inputs exposed by one ablation arm."""
    if mode == "diff_only":
        return source_input_level, "L3"
    if mode == "requirement_diff":
        return source_input_level, source_input_level
    raise ValueError(f"Unknown evaluation mode: {mode}")


def resolve_evaluation_input_levels(
    case: dict, *, mode: str
) -> tuple[Literal["L1", "L2", "L3"], Literal["L1", "L2", "L3"]]:
    """Resolve the level from the inputs actually exposed by one evaluation arm."""
    source_input_level = case["input_level"]
    if mode == "diff_only":
        return source_input_level, "L3"
    if mode != "requirement_diff":
        raise ValueError(f"Unknown evaluation mode: {mode}")

    requirement = case["input"]["requirement"]
    source_kind = (
        "prd" if requirement["source_type"] == "design_doc" else requirement["source_type"]
    )
    resolved = ContextResolver().resolve(
        ContextInput(
            patch=case["input"]["patch"],
            sources=[
                RequirementSource(
                    source_id="EV-REQ-INPUT",
                    kind=source_kind,
                    title=requirement["title"],
                    body=requirement["description"],
                )
            ],
        )
    )
    if isinstance(resolved, DegradedContext):
        raise TypeError(
            f"{case['case_id']}:{mode}: Context Resolver degraded: "
            + "; ".join(resolved.missing_information)
        )
    return source_input_level, resolved.input_level


def generate_requirement_sessions(
    manifest_path: Path,
    sessions_root: Path,
    *,
    model: str = "deepseek-v4-flash",
    case_ids: set[str] | None = None,
    enable_code_derived_constraints: bool = False,
) -> list[Path]:
    """Generate local, schema-validated Agent Sessions for the core ablation."""
    cases = [case.model_dump(mode="json") for case in load_validated_cases(manifest_path)]
    if case_ids is not None:
        cases = [case for case in cases if case["case_id"] in case_ids]
        unknown_case_ids = case_ids - {case["case_id"] for case in cases}
        if unknown_case_ids:
            raise ValueError(
                "Requested case IDs are absent from the validated manifest: "
                + ", ".join(sorted(unknown_case_ids))
            )
    outputs: list[Path] = []
    failed_cases: list[dict[str, str]] = []
    input_level_comparisons: list[dict[str, str | bool]] = []
    resumed_arms = 0
    sessions_root.mkdir(parents=True, exist_ok=True)
    _write_generation_report(
        sessions_root,
        attempted_arms=len(cases) * 2,
        completed_arms=0,
        resumed_arms=resumed_arms,
        failed_cases=failed_cases,
        input_level_comparisons=input_level_comparisons,
    )
    for case in cases:
        pending_modes: list[tuple[str, Path]] = []
        for mode in ("diff_only", "requirement_diff"):
            try:
                source_input_level, runtime_input_level = resolve_evaluation_input_levels(
                    case, mode=mode
                )
                input_level_comparisons.append(
                    {
                        "case_id": case["case_id"],
                        "mode": mode,
                        "declared_input_level": source_input_level,
                        "runtime_input_level": runtime_input_level,
                        "matches_declared": source_input_level == runtime_input_level,
                    }
                )
            except (OSError, RuntimeError, ValueError, TypeError) as error:
                failed_cases.append(
                    {
                        "case_id": case["case_id"],
                        "mode": mode,
                        "error_type": type(error).__name__,
                        "message": str(error),
                    }
                )
                _write_generation_report(
                    sessions_root,
                    attempted_arms=len(cases) * 2,
                    completed_arms=len(outputs),
                    resumed_arms=resumed_arms,
                    failed_cases=failed_cases,
                    input_level_comparisons=input_level_comparisons,
                )
                continue
            output = sessions_root / case["case_id"] / mode
            if _is_complete_session(output):
                outputs.append(output)
                resumed_arms += 1
            else:
                pending_modes.append((mode, output))

        if not pending_modes:
            _write_generation_report(
                sessions_root,
                attempted_arms=len(cases) * 2,
                completed_arms=len(outputs),
                resumed_arms=resumed_arms,
                failed_cases=failed_cases,
                input_level_comparisons=input_level_comparisons,
            )
            continue
        try:
            with repository_snapshot(
                case["source"]["repo_url"], case["source"]["base_sha"]
            ) as repo_root:
                for mode, output in pending_modes:
                    try:
                        _run_case(
                            case,
                            mode=mode,
                            output_dir=output,
                            provider=DeepSeekProvider(model=model),
                            repo_root=repo_root,
                            enable_code_derived_constraints=enable_code_derived_constraints,
                        )
                    except (OSError, RuntimeError, ValueError, TypeError) as error:
                        # Continue with every remaining evaluation arm.
                        failed_cases.append(
                            {
                                "case_id": case["case_id"],
                                "mode": mode,
                                "error_type": type(error).__name__,
                                "message": str(error),
                            }
                        )
                        _write_generation_report(
                            sessions_root,
                            attempted_arms=len(cases) * 2,
                            completed_arms=len(outputs),
                            resumed_arms=resumed_arms,
                            failed_cases=failed_cases,
                            input_level_comparisons=input_level_comparisons,
                        )
                        continue
                    outputs.append(output)
                    _write_generation_report(
                        sessions_root,
                        attempted_arms=len(cases) * 2,
                        completed_arms=len(outputs),
                        resumed_arms=resumed_arms,
                        failed_cases=failed_cases,
                        input_level_comparisons=input_level_comparisons,
                    )
        except (OSError, RuntimeError, ValueError, TypeError) as error:
            # A snapshot failure prevents both arms for this case only.
            failed_cases.append(
                {
                    "case_id": case["case_id"],
                    "mode": "snapshot",
                    "error_type": type(error).__name__,
                    "message": str(error),
                }
            )
        _write_generation_report(
            sessions_root,
            attempted_arms=len(cases) * 2,
            completed_arms=len(outputs),
            resumed_arms=resumed_arms,
            failed_cases=failed_cases,
            input_level_comparisons=input_level_comparisons,
        )
    _write_generation_report(
        sessions_root,
        attempted_arms=len(cases) * 2,
        completed_arms=len(outputs),
        resumed_arms=resumed_arms,
        failed_cases=failed_cases,
        input_level_comparisons=input_level_comparisons,
    )
    return outputs


def _is_complete_session(output_dir: Path) -> bool:
    return all((output_dir / artifact).is_file() for artifact in SESSION_ARTIFACTS)


def _write_generation_report(
    sessions_root: Path,
    *,
    attempted_arms: int,
    completed_arms: int,
    resumed_arms: int,
    failed_cases: list[dict[str, str]],
    input_level_comparisons: list[dict[str, str | bool]],
) -> None:
    (sessions_root / "generation-report.json").write_text(
        json.dumps(
            {
                "attempted_arms": attempted_arms,
                "completed_arms": completed_arms,
                "resumed_arms": resumed_arms,
                "failed_cases": failed_cases,
                "input_level_comparisons": input_level_comparisons,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def _run_case(
    case: dict,
    *,
    mode: str,
    output_dir: Path,
    provider: ModelProvider,
    repo_root: Path,
    enable_code_derived_constraints: bool = False,
) -> None:
    source_input_level, effective_input_level = resolve_evaluation_input_levels(case, mode=mode)
    supplied_requirement = case["input"]["requirement"]
    requirement_text = (
        f"{supplied_requirement['title']}\n{supplied_requirement['description']}"
        if mode == "requirement_diff"
        else "No authored requirement was supplied. Infer only cautious change intent from the Diff."
    )
    source_id = "EV-REQ-INPUT" if mode == "requirement_diff" else "EV-DIFF-ONLY-INPUT"
    requirement = RequirementInterpreter(
        provider=provider,
        enable_code_derived_constraints=enable_code_derived_constraints,
    ).run(
        input_level="L1" if effective_input_level == "L1" else "L2",
        requirement_text=requirement_text,
        source_evidence_id=source_id,
        patch=case["input"]["patch"] if enable_code_derived_constraints else None,
    )
    if requirement.requirement_set is None:
        raise RuntimeError(f"{case['case_id']}:{mode}: requirement agent degraded")
    mapping = ChangeMapper(provider=provider, repo_root=repo_root).run(
        requirements=requirement.requirement_set,
        patch=case["input"]["patch"],
        input_level=effective_input_level,
        max_tokens=8_000,
    )
    if mapping.mapping is None:
        raise RuntimeError(f"{case['case_id']}:{mode}: mapping agent degraded")
    risk = RiskSynthesizer(provider=provider).run(
        requirements=requirement.requirement_set, mapping=mapping.mapping
    )
    if risk.risk_assessment is None:
        raise RuntimeError(f"{case['case_id']}:{mode}: risk agent degraded")
    traces = renumber_trace_events([*requirement.trace, *mapping.trace, *risk.trace])
    metrics = combine_tool_loop_metrics([requirement.metrics, mapping.metrics, risk.metrics])
    SessionStore(output_dir).persist(
        session_id=f"{case['case_id']}-{mode}",
        input_level=effective_input_level,
        source_input_level=source_input_level,
        requirement_text=requirement_text,
        patch=case["input"]["patch"],
        requirement=requirement.requirement_set,
        mapping=mapping.mapping,
        risk=risk.risk_assessment,
        brief=render_risk_brief(
            requirement.requirement_set,
            mapping.mapping,
            risk.risk_assessment,
        ),
        tool_trace=traces,
        metrics=metrics,
    )
