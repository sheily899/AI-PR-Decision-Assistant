from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import Field

from pr_decision.diff_parser import parse_unified_diff
from pr_decision.evaluation.dataset import load_validated_cases
from pr_decision.evaluation.metrics import (
    EvidenceAudit,
    EvidenceCandidate,
    MetricJudgment,
    MetricValues,
    RequirementCapabilityMetrics,
    audit_evidence,
    evaluate_requirement_capabilities,
    judge_core_metrics,
    lexical_recall,
    mean,
)
from pr_decision.models import (
    MappingResult,
    RequirementSet,
    RiskAssessment,
    StrictModel,
)
from pr_decision.quality_gate import validate_candidate
from pr_decision.session_store import SessionManifest
from pr_decision.tool_loop import ToolLoopMetrics

Mode = Literal["diff_only", "requirement_diff"]
MODES: tuple[Mode, ...] = ("diff_only", "requirement_diff")

# This is a frozen scoring correction, not a model-facing prompt or dataset mutation.
# See docs/explicit-semantic-reclassification.md for the item-level evidence.
HISTORICAL_EXPLICIT_REQUIREMENT_CASE_IDS = frozenset({"case-008"})


class CostRecord(StrictModel):
    inference_calls: int = Field(ge=0)
    tool_calls: int = Field(ge=0)
    latency_ms: float = Field(ge=0.0)
    estimated_input_tokens: int = Field(ge=0)
    estimated_cost_usd: float = Field(ge=0.0)
    schema_failures: int = Field(ge=0)
    schema_failure_rate: float = Field(ge=0.0, le=1.0)
    repair_retries: int = Field(ge=0)


class CaseRun(StrictModel):
    mode: Mode
    metrics: MetricValues
    requirement_capabilities: RequirementCapabilityMetrics
    evidence_audit: list[EvidenceAudit]
    cost: CostRecord
    conservative_degradation: bool


class CaseResult(StrictModel):
    case_id: str
    runs: list[CaseRun]


class FailedCase(StrictModel):
    case_id: str
    mode: Mode
    error_type: str
    message: str


class Aggregate(StrictModel):
    by_mode: dict[str, MetricValues]
    requirement_capabilities_by_mode: dict[str, RequirementCapabilityMetrics]
    cost_by_mode: dict[str, CostRecord]
    failed_cases: list[FailedCase]
    conservative_degradation_cases: list[str]
    below_release_gate_cases: list[str]
    hypothesis_status: Literal["supported", "not_supported"]
    metric_judgments: list[MetricJudgment]


class EvaluationReport(StrictModel):
    schema_version: Literal[1] = 1
    evaluation_kind: Literal["deterministic_offline_proxy"] = "deterministic_offline_proxy"
    ablation: Literal["requirement"] = "requirement"
    sample_size: int
    cases: list[CaseResult]
    aggregate: Aggregate
    limitations: list[str]


class SessionOutputs(StrictModel):
    requirement: RequirementSet
    mapping: MappingResult
    risk: RiskAssessment
    metrics: ToolLoopMetrics


def run_requirement_ablation(
    manifest_path: Path,
    *,
    sessions_root: Path = Path("storage/evaluation/sessions"),
    json_output: Path,
    markdown_output: Path,
    case_ids: set[str] | None = None,
) -> EvaluationReport:
    cases = [case.model_dump(mode="json") for case in load_validated_cases(manifest_path)]
    if case_ids is not None:
        cases = [case for case in cases if case["case_id"] in case_ids]
        unknown_case_ids = case_ids - {case["case_id"] for case in cases}
        if unknown_case_ids:
            raise ValueError(
                "Requested case IDs are absent from the validated manifest: "
                + ", ".join(sorted(unknown_case_ids))
            )
    results: list[CaseResult] = []
    failures: list[FailedCase] = []
    for case in cases:
        runs: list[CaseRun] = []
        for mode in MODES:
            try:
                outputs = _load_session(sessions_root / case["case_id"] / mode)
                runs.append(_evaluate(case, mode, outputs))
            except Exception as error:  # noqa: BLE001 - one bad Session must not abort a batch
                failures.append(
                    FailedCase(
                        case_id=case["case_id"],
                        mode=mode,
                        error_type=type(error).__name__,
                        message=str(error),
                    )
                )
        results.append(CaseResult(case_id=case["case_id"], runs=runs))

    by_mode = {mode: _aggregate(results, mode) for mode in MODES}
    cost_by_mode = {mode: _aggregate_cost(results, mode) for mode in MODES}
    conservative_degradation = [
        f"{case.case_id}:{run.mode}"
        for case in results
        for run in case.runs
        if run.conservative_degradation
    ]
    below_release_gate = [
        f"{case.case_id}:{run.mode}"
        for case in results
        for run in case.runs
        if _is_below_release_gate(run.metrics)
    ]
    complete_modes = all(any(run.mode == mode for case in results for run in case.runs) for mode in MODES)
    report = EvaluationReport(
        sample_size=len(results),
        cases=results,
        aggregate=Aggregate(
            by_mode=by_mode,
            requirement_capabilities_by_mode={
                mode: _aggregate_requirement_capabilities(results, mode) for mode in MODES
            },
            cost_by_mode=cost_by_mode,
            failed_cases=failures,
            conservative_degradation_cases=conservative_degradation,
            below_release_gate_cases=below_release_gate,
            hypothesis_status=(
                "supported"
                if complete_modes
                and not failures
                and _passes_release_gates(by_mode["requirement_diff"])
                and by_mode["requirement_diff"].focus_recall_at_3
                > by_mode["diff_only"].focus_recall_at_3
                else "not_supported"
            ),
            metric_judgments=judge_core_metrics(
                by_mode["requirement_diff"],
                by_mode["diff_only"],
                current_capabilities=_aggregate_requirement_capabilities(
                    results, "requirement_diff"
                ),
                baseline_capabilities=_aggregate_requirement_capabilities(results, "diff_only"),
            ),
        ),
        limitations=[
            (
                f"Only {len(results)} public cases; results are directional, "
                "not statistically significant."
            ),
            "Scores are deterministic lexical proxies over real Agent Session outputs.",
            "Provider token counts, monetary cost, and end-to-end latency are not captured yet.",
            "No real Reviewer timing experiment was performed.",
        ],
    )
    json_output.parent.mkdir(parents=True, exist_ok=True)
    markdown_output.parent.mkdir(parents=True, exist_ok=True)
    json_output.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    markdown_output.write_text(render_markdown(report), encoding="utf-8")
    return report


def _load_session(path: Path) -> SessionOutputs:
    manifest = SessionManifest.model_validate_json((path / "manifest.json").read_text(encoding="utf-8"))
    requirement = RequirementSet.model_validate_json(
        (path / "requirement.json").read_text(encoding="utf-8")
    )
    mapping = MappingResult.model_validate_json(
        (path / "mapping.json").read_text(encoding="utf-8")
    )
    risk = RiskAssessment.model_validate_json(
        (path / "risk.json").read_text(encoding="utf-8")
    )
    metrics = ToolLoopMetrics.model_validate_json(
        (path / "metrics.json").read_text(encoding="utf-8")
    )
    validated = validate_candidate(
        {
            "input_level": manifest.input_level,
            "mapping": mapping.model_dump(mode="json"),
            "risk": risk.model_dump(mode="json"),
        }
    )
    return SessionOutputs(
        requirement=requirement,
        mapping=MappingResult.model_validate(validated["mapping"]),
        risk=RiskAssessment.model_validate(validated["risk"]),
        metrics=metrics,
    )


def _evaluate(case: dict, mode: Mode, outputs: SessionOutputs) -> CaseRun:
    truth = case["ground_truth"]
    patch = case["input"]["patch"]
    hunks = parse_unified_diff(patch)
    requirement_text = "\n".join(claim.value for claim in outputs.requirement.claims)
    cited_mapping_evidence_ids = {
        evidence_id
        for claim in outputs.mapping.claims
        for evidence_id in claim.evidence_ids
    }
    predicted_files = {
        item.file_path
        for item in outputs.mapping.evidence
        if item.evidence_id in cited_mapping_evidence_ids
    }
    expected_files = {item["file_path"] for item in truth["mapping"]}
    diff_evidence = [item for item in outputs.mapping.evidence if item.source == "diff"]
    audits = audit_evidence(
        patch,
        [
            EvidenceCandidate(
                evidence_id=item.evidence_id,
                file_path=item.file_path,
                line_start=item.line_start,
            )
            for item in diff_evidence
        ],
    )
    evidence_validity = mean([float(item.valid) for item in audits]) if audits else 0.0
    actual_questions = [item.reviewer_question for item in outputs.risk.top_review_focus]
    focus_scores = [
        max((lexical_recall(item["question"], question) for question in actual_questions), default=0.0)
        for item in truth["review_focus"]
    ]
    valid_code_ids = {item.evidence_id for item in audits if item.valid}
    requirement_ids = {
        evidence_id
        for claim in outputs.requirement.claims
        for evidence_id in claim.evidence_ids
    }
    code_ids = {item.evidence_id for item in outputs.mapping.evidence}
    unsupported = [
        not (
            set(focus.claim.evidence_ids) <= requirement_ids | code_ids
            and set(focus.claim.evidence_ids) & requirement_ids
            and set(focus.claim.evidence_ids) & valid_code_ids
        )
        for focus in outputs.risk.top_review_focus
    ]
    selected_hunks = {
        hunk.index
        for hunk in hunks
        for item in diff_evidence
        if hunk.file_path == item.file_path
        and hunk.new_start <= item.line_start <= hunk.new_start + max(hunk.new_count, 1) - 1
    }
    metrics = MetricValues(
        requirement_recall=mean(
            [
                lexical_recall(item["statement"], requirement_text)
                for item in truth["requirement_points"]
            ]
        ),
        mapping_precision=(
            len(predicted_files & expected_files) / len(predicted_files)
            if predicted_files
            else 0.0
        ),
        focus_recall_at_3=mean(focus_scores),
        evidence_validity=evidence_validity,
        unsupported_claim_rate=mean([float(item) for item in unsupported]),
        search_space_reduction=(
            1.0 - len(selected_hunks) / len(hunks) if hunks else 0.0
        ),
    )
    observed = outputs.metrics
    code_semantics = truth.get("code_semantics", {})
    frozen_constraints = (
        code_semantics.get("constraints", [])
        if code_semantics.get("status") == "blind_frozen"
        else []
    )
    english_equivalents = [item.get("english_equivalent") for item in frozen_constraints]
    has_english_equivalents = bool(frozen_constraints) and all(english_equivalents)
    code_constraints = (
        [str(item) for item in english_equivalents]
        if has_english_equivalents
        else [item["statement"] for item in frozen_constraints]
        if frozen_constraints
        else None
    )
    code_labels_comparable = has_english_equivalents or code_semantics.get(
        "annotation_language"
    ) == "en"
    explicit_points = explicit_requirement_points_for_case(case)
    return CaseRun(
        mode=mode,
        metrics=metrics,
        requirement_capabilities=evaluate_requirement_capabilities(
            outputs.requirement.claims,
            explicit_points=explicit_points,
            code_derived_constraints=code_constraints,
            code_derived_labels_comparable=code_labels_comparable,
        ),
        evidence_audit=audits,
        cost=CostRecord(
            inference_calls=observed.structured_action_attempts,
            tool_calls=observed.tool_calls,
            latency_ms=0.0,
            estimated_input_tokens=0,
            estimated_cost_usd=0.0,
            schema_failures=observed.schema_validation_failures,
            schema_failure_rate=observed.schema_validation_failure_rate,
            repair_retries=observed.repair_retries,
        ),
        conservative_degradation=bool(outputs.risk.limitations),
    )


def explicit_requirement_points_for_case(case: dict) -> list[str] | None:
    """Return only author-input-supported labels for Explicit Recall scoring.

    Business-semantic cases declare ``explicit_input`` in their frozen contract.
    The maintenance benchmark predates that contract; its one audited exception is
    case-008, whose title and PR description directly state the Colorama / ANSI goal.
    """
    truth = case["ground_truth"]
    is_explicit = (
        truth.get("requirement_label_origin") == "explicit_input"
        or case.get("case_id") in HISTORICAL_EXPLICIT_REQUIREMENT_CASE_IDS
    )
    if not is_explicit:
        return None
    return [item["statement"] for item in truth["requirement_points"]]


def _aggregate(cases: list[CaseResult], mode: Mode) -> MetricValues:
    values = [run.metrics for case in cases for run in case.runs if run.mode == mode]
    return MetricValues(
        **{
            name: mean([getattr(value, name) for value in values])
            for name in MetricValues.model_fields
        }
    )


def _aggregate_cost(cases: list[CaseResult], mode: Mode) -> CostRecord:
    values = [run.cost for case in cases for run in case.runs if run.mode == mode]
    return CostRecord(
        inference_calls=round(mean([item.inference_calls for item in values])),
        tool_calls=round(mean([item.tool_calls for item in values])),
        latency_ms=mean([item.latency_ms for item in values]),
        estimated_input_tokens=round(mean([item.estimated_input_tokens for item in values])),
        estimated_cost_usd=mean([item.estimated_cost_usd for item in values]),
        schema_failures=round(mean([item.schema_failures for item in values])),
        schema_failure_rate=mean([item.schema_failure_rate for item in values]),
        repair_retries=round(mean([item.repair_retries for item in values])),
    )


def _aggregate_requirement_capabilities(
    cases: list[CaseResult], mode: Mode
) -> RequirementCapabilityMetrics:
    values = [
        run.requirement_capabilities
        for case in cases
        for run in case.runs
        if run.mode == mode
    ]
    explicit_available = [item for item in values if item.explicit_label_status == "available"]
    available = [item for item in values if item.code_derived_label_status == "available"]
    inferred_precision_values = [
        item.inferred_constraint_precision
        for item in available
        if item.inferred_constraint_precision is not None
    ]
    has_cross_language_labels = any(
        item.code_derived_label_status == "not_comparable_language" for item in values
    )
    return RequirementCapabilityMetrics(
        explicit_requirement_recall=mean(
            [item.explicit_requirement_recall or 0.0 for item in explicit_available]
        ) if explicit_available else None,
        explicit_label_status="available" if explicit_available else "not_labeled",
        semantic_constraint_recall=(
            mean([item.semantic_constraint_recall or 0.0 for item in available])
            if available
            else None
        ),
        inferred_constraint_precision=(
            mean(inferred_precision_values)
            if inferred_precision_values
            else None
        ),
        code_derived_label_status=(
            "available"
            if available
            else "not_comparable_language"
            if has_cross_language_labels
            else "not_labeled"
        ),
    )


def _is_below_release_gate(metrics: MetricValues) -> bool:
    return not _passes_release_gates(metrics)


def _passes_release_gates(metrics: MetricValues) -> bool:
    return (
        metrics.requirement_recall >= 0.70
        and metrics.mapping_precision >= 0.70
        and metrics.focus_recall_at_3 >= 0.60
        and metrics.evidence_validity == 1.0
        and metrics.unsupported_claim_rate <= 0.20
    )


def render_markdown(report: EvaluationReport) -> str:
    labels = {"diff_only": "Diff-only", "requirement_diff": "Requirement+Diff"}
    lines = [
        "# Task 10 核心消融报告",
        "",
        (
            "> This is a deterministic offline proxy computed from real Agent Session outputs; "
            "it is not a real Reviewer timing experiment."
        ),
        "",
        "| Case | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for case in report.cases:
        for run in case.runs:
            metric = run.metrics
            lines.append(
                f"| {case.case_id} | {labels[run.mode]} | "
                f"{metric.requirement_recall:.3f} | {metric.mapping_precision:.3f} | "
                f"{metric.focus_recall_at_3:.3f} | {metric.evidence_validity:.3f} |"
            )
    lines.extend(
        [
            "",
            "## 聚合指标",
            "",
            "| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | Schema Failure Rate |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for mode, metric in report.aggregate.by_mode.items():
        cost = report.aggregate.cost_by_mode[mode]
        lines.append(
            f"| {labels[mode]} | {metric.requirement_recall:.3f} | "
            f"{metric.mapping_precision:.3f} | {metric.focus_recall_at_3:.3f} | "
            f"{metric.evidence_validity:.3f} | {cost.schema_failure_rate:.3f} |"
        )
    lines.extend(
        [
            "",
            "## Requirement capability labels",
            "",
            (
                "These scores keep author-provided requirements separate from Diff-derived "
                "semantic constraints. `not_labeled` and `not_comparable_language` are "
                "disclosure states, not zero scores."
            ),
            "",
            "| Mode | Explicit Requirement Recall | Explicit Label Status | Semantic Constraint Recall | Inferred Constraint Precision | Code-derived Label Status |",
            "|---|---:|---|---:|---:|---|",
        ]
    )
    for mode, capabilities in report.aggregate.requirement_capabilities_by_mode.items():
        explicit = (
            f"{capabilities.explicit_requirement_recall:.3f}"
            if capabilities.explicit_requirement_recall is not None
            else "not scored"
        )
        semantic = (
            f"{capabilities.semantic_constraint_recall:.3f}"
            if capabilities.semantic_constraint_recall is not None
            else "not scored"
        )
        precision = (
            f"{capabilities.inferred_constraint_precision:.3f}"
            if capabilities.inferred_constraint_precision is not None
            else "not scored"
        )
        lines.append(
            f"| {labels[mode]} | {explicit} | {capabilities.explicit_label_status} | "
            f"{semantic} | {precision} | {capabilities.code_derived_label_status} |"
        )
    lines.extend(
        [
            "",
            "### 评分口径修正",
            "",
            (
                "上方聚合表中的 `Requirement Recall` 仅作为历史混合口径保留。"
                "下方能力判断优先使用 `Explicit Requirement Recall`；"
                "必须依赖 Diff 的代码语义约束另行报告，不能再作为 Requirement Interpreter 的失败。"
            ),
            "",
            "## 分项能力判断",
            "",
            "| 指标 | 当前值（Requirement+Diff） | Diff-only 基线 | 相对趋势 | 判断层级 | 外部参照区间 | 参照依据 |",
            "|---|---:|---:|---|---|---|---|",
        ]
    )
    for judgment in report.aggregate.metric_judgments:
        reference_range = (
            "无可靠绝对参照"
            if judgment.reference_range is None
            else f"{judgment.reference_range[0]:.2f}-{judgment.reference_range[1]:.2f}"
        )
        lines.append(
            f"| {judgment.metric_name} | {judgment.current_value:.3f} | "
            f"{judgment.baseline_value:.3f} | {judgment.relative_trend} | "
            f"`{judgment.judgment_level}` | {reference_range} | "
            f"{judgment.reference_source} |"
        )
        lines.append(f"  - {judgment.rationale}")
    lines.extend(["", "## 证据审计", ""])
    for case in report.cases:
        for run in case.runs:
            valid = sum(item.valid for item in run.evidence_audit)
            lines.append(
                f"- {case.case_id} / {labels[run.mode]}: "
                f"{valid}/{len(run.evidence_audit)} 条 Diff 路径与行号证据有效。"
            )
    failed = [
        f"{item.case_id}:{item.mode} ({item.error_type})"
        for item in report.aggregate.failed_cases
    ]
    completed_runs = sum(len(case.runs) for case in report.cases)
    expected_runs = report.sample_size * len(MODES)
    lines.extend(
        [
            "",
            f"核心假设代理判断：**{report.aggregate.hypothesis_status}**。",
            "",
            f"成功运行：{completed_runs}/{expected_runs}。",
            (
                "Pipeline 保守降级："
                f"{', '.join(report.aggregate.conservative_degradation_cases) or '无'}。"
            ),
            (
                "评估未过 Release Gate："
                f"{', '.join(report.aggregate.below_release_gate_cases) or '无'}。"
            ),
            f"失败运行：{', '.join(failed) or '无'}。",
            (
                "Pipeline 保守降级表示低置信度或反证失败的候选被移出 Top Review Focus，"
                "体现“宁可少说、不乱说”；它不同于运行失败，也不同于评估指标未过门槛。"
            ),
            "",
            "## 样本量限制",
            "",
            *[f"- {item}" for item in report.limitations],
            "",
            "这些代理结果不能替代真实 Reviewer 时间实验，也不能证明节省 30% 时间。",
            "",
        ]
    )
    return "\n".join(lines)
