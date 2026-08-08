from __future__ import annotations

import json
from pathlib import Path
from typing import Literal

from pydantic import Field

from pr_decision.diff_parser import parse_unified_diff
from pr_decision.evaluation.metrics import (
    EvidenceAudit,
    EvidenceCandidate,
    MetricValues,
    audit_evidence,
    lexical_recall,
    mean,
)
from pr_decision.models import StrictModel

Mode = Literal["diff_only", "requirement_diff"]


class CostRecord(StrictModel):
    inference_calls: Literal[0] = 0
    tool_calls: Literal[0] = 0
    latency_ms: Literal[0.0] = 0.0
    estimated_input_tokens: int = Field(ge=0)
    estimated_cost_usd: Literal[0.0] = 0.0
    schema_failures: Literal[0] = 0
    schema_failure_rate: Literal[0.0] = 0.0


class CaseRun(StrictModel):
    mode: Mode
    metrics: MetricValues
    evidence_audit: list[EvidenceAudit]
    cost: CostRecord


class CaseResult(StrictModel):
    case_id: str
    runs: list[CaseRun]


class Aggregate(StrictModel):
    by_mode: dict[str, MetricValues]
    cost_by_mode: dict[str, CostRecord]
    failed_cases: list[str]
    degraded_cases: list[str]
    hypothesis_status: Literal["supported", "not_supported"]


class EvaluationReport(StrictModel):
    schema_version: Literal[1] = 1
    evaluation_kind: Literal["deterministic_offline_proxy"] = "deterministic_offline_proxy"
    ablation: Literal["requirement"] = "requirement"
    sample_size: int
    cases: list[CaseResult]
    aggregate: Aggregate
    limitations: list[str]


def run_requirement_ablation(
    manifest_path: Path,
    *,
    json_output: Path,
    markdown_output: Path,
) -> EvaluationReport:
    cases = _load_cases(manifest_path)
    results = [
        CaseResult(
            case_id=case["case_id"],
            runs=[_evaluate(case, mode) for mode in ("diff_only", "requirement_diff")],
        )
        for case in cases
    ]
    by_mode = {mode: _aggregate(results, mode) for mode in ("diff_only", "requirement_diff")}
    cost_by_mode = {
        mode: CostRecord(
            estimated_input_tokens=round(
                mean(
                    [
                        next(
                            run.cost.estimated_input_tokens for run in case.runs if run.mode == mode
                        )
                        for case in results
                    ]
                )
            )
        )
        for mode in ("diff_only", "requirement_diff")
    }
    degraded = [
        f"{case.case_id}:{run.mode}"
        for case in results
        for run in case.runs
        if _is_degraded(run.metrics)
    ]
    report = EvaluationReport(
        sample_size=len(results),
        cases=results,
        aggregate=Aggregate(
            by_mode=by_mode,
            cost_by_mode=cost_by_mode,
            failed_cases=[],
            degraded_cases=degraded,
            hypothesis_status=(
                "supported"
                if _passes_release_gates(by_mode["requirement_diff"])
                and by_mode["requirement_diff"].focus_recall_at_3
                > by_mode["diff_only"].focus_recall_at_3
                else "not_supported"
            ),
        ),
        limitations=[
            "Only two small public Showcase cases are included.",
            "Scores are deterministic lexical proxies, not model-quality measurements.",
            "No real Reviewer timing experiment was performed.",
        ],
    )
    json_output.parent.mkdir(parents=True, exist_ok=True)
    markdown_output.parent.mkdir(parents=True, exist_ok=True)
    json_output.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    markdown_output.write_text(render_markdown(report), encoding="utf-8")
    return report


def _load_cases(manifest_path: Path) -> list[dict[str, object]]:
    entries = [
        json.loads(line)
        for line in manifest_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    root = manifest_path.resolve().parent
    cases = []
    for entry in entries:
        path = (root / entry["case_path"]).resolve(strict=True)
        path.relative_to(root)
        cases.append(json.loads(path.read_text(encoding="utf-8")))
    return cases


def _evaluate(case: dict[str, object], mode: Mode) -> CaseRun:
    inputs = case["input"]
    truth = case["ground_truth"]
    patch = inputs["patch"]
    hunks = parse_unified_diff(patch)
    added = "\n".join(
        line[1:]
        for hunk in hunks
        for line in hunk.lines
        if line.startswith("+") and not line.startswith("+++")
    )
    requirement = inputs["requirement"]
    requirement_text = f"{requirement['title']} {requirement['description']}"
    candidate_text = added if mode == "diff_only" else f"{requirement_text}\n{added}"
    predicted_files = {hunk.file_path for hunk in hunks}
    expected_files = {item["file_path"] for item in truth["mapping"]}
    evidence = [
        EvidenceCandidate(
            evidence_id=f"E-{hunk.index + 1}",
            file_path=hunk.file_path,
            line_start=max(hunk.new_start, 1),
        )
        for hunk in hunks
    ]
    audits = audit_evidence(patch, evidence)
    evidence_validity = mean([float(item.valid) for item in audits]) if audits else 0.0
    focus_scores = sorted(
        (lexical_recall(item["question"], candidate_text) for item in truth["review_focus"]),
        reverse=True,
    )[:3]
    metrics = MetricValues(
        requirement_recall=mean(
            [
                lexical_recall(item["statement"], candidate_text)
                for item in truth["requirement_points"]
            ]
        ),
        mapping_precision=len(predicted_files & expected_files) / len(predicted_files)
        if predicted_files
        else 0.0,
        focus_recall_at_3=mean(focus_scores),
        evidence_validity=evidence_validity,
        unsupported_claim_rate=1.0 - evidence_validity,
        search_space_reduction=0.0,
    )
    return CaseRun(
        mode=mode,
        metrics=metrics,
        evidence_audit=audits,
        cost=CostRecord(estimated_input_tokens=max(len(candidate_text.split()) // 4, 1)),
    )


def _aggregate(cases: list[CaseResult], mode: Mode) -> MetricValues:
    values = [next(run.metrics for run in case.runs if run.mode == mode) for case in cases]
    return MetricValues(
        **{
            name: mean([getattr(value, name) for value in values])
            for name in MetricValues.model_fields
        }
    )


def _is_degraded(metrics: MetricValues) -> bool:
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
        "> 本报告是 deterministic offline proxy；不是模型能力或真实 Reviewer 时间实验。",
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
    lines.extend(["", "## 证据审计", ""])
    for case in report.cases:
        for run in case.runs:
            valid = sum(item.valid for item in run.evidence_audit)
            lines.append(
                f"- {case.case_id} / {labels[run.mode]}: "
                f"{valid}/{len(run.evidence_audit)} 条 Diff 路径与行号证据有效。"
            )
    lines.extend(
        [
            "",
            f"核心假设代理判断：**{report.aggregate.hypothesis_status}**。",
            "",
            (
                f"退化运行：{', '.join(report.aggregate.degraded_cases) or '无'}；"
                f"失败 Case：{', '.join(report.aggregate.failed_cases) or '无'}。"
            ),
            "",
            "## 样本量限制",
            "",
            *[f"- {item}" for item in report.limitations],
            "",
            "这些代理结果不能替代真实 Reviewer 时间实验，也不能证明长期 North Star。",
            "",
        ]
    )
    return "\n".join(lines)
