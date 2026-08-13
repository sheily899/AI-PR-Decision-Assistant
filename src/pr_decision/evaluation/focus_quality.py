from __future__ import annotations

import csv
import re
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, ValidationError

from pr_decision.model_provider import ModelProvider
from pr_decision.models import StrictModel
from pr_decision.structured_action import parse_action

FocusLabel = Literal["pass", "fail", "unsure"]
JudgeVersion = Literal["v1", "v1_revised", "grounding_v2", "grounding_v2_revised"]
DIMENSIONS = ("grounding", "relevance", "specificity", "actionability")


class FocusQualitySample(StrictModel):
    sample_id: str
    title: str
    evidence_package: str


class FocusQualityJudgment(StrictModel):
    sample_id: str
    grounding: FocusLabel
    relevance: FocusLabel
    specificity: FocusLabel
    actionability: FocusLabel
    notes: str = Field(min_length=1)


class FocusQualityComparison(StrictModel):
    sample_id: str
    owner: FocusQualityJudgment
    judge: FocusQualityJudgment


class DimensionAgreement(StrictModel):
    dimension: str
    exact_matches: int = Field(ge=0)
    total: int = Field(ge=0)
    agreement_rate: float = Field(ge=0.0, le=1.0)
    cohen_kappa: float


class FocusQualityCalibrationReport(StrictModel):
    model: str
    judge_version: JudgeVersion = "v1"
    sample_size: int
    dimensions: list[DimensionAgreement]
    exact_all_dimensions: int = Field(ge=0)
    exact_all_dimensions_rate: float = Field(ge=0.0, le=1.0)
    comparisons: list[FocusQualityComparison]


def load_evidence_samples(path: Path) -> list[FocusQualitySample]:
    text = path.read_text(encoding="utf-8")
    matches = list(re.finditer(r"^## (FQ-\d{3}) - (.+)$", text, flags=re.MULTILINE))
    samples: list[FocusQualitySample] = []
    for index, match in enumerate(matches):
        start = match.start()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        samples.append(
            FocusQualitySample(
                sample_id=match.group(1),
                title=match.group(2).strip(),
                evidence_package=text[start:end].strip(),
            )
        )
    return samples


def load_owner_judgments(path: Path) -> dict[str, FocusQualityJudgment]:
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))
    judgments: dict[str, FocusQualityJudgment] = {}
    for row in rows:
        sample_id = _required(row, "sample_id")
        judgments[sample_id] = FocusQualityJudgment(
            sample_id=sample_id,
            grounding=_label(_required(row, "owner_grounding")),
            relevance=_label(_required(row, "owner_relevance")),
            specificity=_label(_required(row, "owner_specificity")),
            actionability=_label(_required(row, "owner_actionability")),
            notes=row.get("strict_notes") or row.get("严格审核依据") or row.get("owner_notes") or "n/a",
        )
    return judgments


def run_focus_quality_judge(
    samples: Sequence[FocusQualitySample],
    provider: ModelProvider,
    *,
    judge_version: JudgeVersion = "v1",
) -> list[FocusQualityJudgment]:
    judgments: list[FocusQualityJudgment] = []
    for sample in samples:
        if judge_version == "grounding_v2":
            action = _generate_grounding_first_action(
                sample,
                provider,
                grounding_context=_grounding_judge_context(sample),
            )
        elif judge_version == "grounding_v2_revised":
            action = _generate_grounding_first_action(
                sample,
                provider,
                grounding_context=_grounding_v2_revised_context(sample),
            )
        elif judge_version == "v1_revised":
            action = _generate_final_action(
                sample,
                provider,
                context=_v1_revised_judge_context(sample),
            )
        else:
            action = _generate_final_action(sample, provider)
        result = action.result
        judgments.append(
            FocusQualityJudgment(
                sample_id=sample.sample_id,
                grounding=_label(str(result["grounding"])),
                relevance=_label(str(result["relevance"])),
                specificity=_label(str(result["specificity"])),
                actionability=_label(str(result["actionability"])),
                notes=str(result["notes"]).strip(),
            )
        )
    return judgments


def _generate_grounding_first_action(
    sample: FocusQualitySample,
    provider: ModelProvider,
    *,
    grounding_context: list[dict[str, Any]],
):
    grounding_action = _generate_final_action(
        sample,
        provider,
        context=grounding_context,
        repair_schema=(
            '{"action":"final","result":{"grounding":"pass|fail|unsure",'
            '"notes":"short evidence-scope note"},"reason":"grounding judged"}'
        ),
    )
    grounding = _label(str(grounding_action.result["grounding"]))
    action = _generate_final_action(
        sample,
        provider,
        context=_judge_context(sample, locked_grounding=grounding),
    )
    result = dict(action.result)
    result["grounding"] = grounding
    return action.model_copy(update={"result": result})


def _generate_final_action(
    sample: FocusQualitySample,
    provider: ModelProvider,
    *,
    context: list[dict[str, Any]] | None = None,
    repair_schema: str | None = None,
):
    context = context or _judge_context(sample)
    repair_schema = repair_schema or (
        '{"action":"final","result":{"grounding":"pass|fail|unsure",'
        '"relevance":"pass|fail|unsure","specificity":"pass|fail|unsure",'
        '"actionability":"pass|fail|unsure","notes":"short evidence-based note"},'
        '"reason":"focus quality judged"}'
    )
    try:
        action = parse_action(provider.generate(context))
        if action.action == "final":
            return action
        error = f"{sample.sample_id} returned call_tool, but this judge task has no tools."
    except (TypeError, ValueError, ValidationError) as exc:
        error = f"{sample.sample_id} returned invalid StructuredAction: {type(exc).__name__}."

    retry_context = [
        *context,
        {
            "type": "schema_repair_feedback",
            "instruction": (
                f"{error} Retry once. Return only {repair_schema}"
            ),
        },
    ]
    retry_action = parse_action(provider.generate(retry_context))
    if retry_action.action != "final":
        raise ValueError(f"{sample.sample_id} returned non-final judge action after repair")
    return retry_action


def compare_focus_quality(
    *,
    owner: dict[str, FocusQualityJudgment],
    judge: Sequence[FocusQualityJudgment],
    model: str,
    judge_version: JudgeVersion = "v1",
) -> FocusQualityCalibrationReport:
    comparisons = [
        FocusQualityComparison(sample_id=item.sample_id, owner=owner[item.sample_id], judge=item)
        for item in judge
        if item.sample_id in owner
    ]
    dimensions: list[DimensionAgreement] = []
    for dimension in DIMENSIONS:
        owner_values = [getattr(item.owner, dimension) for item in comparisons]
        judge_values = [getattr(item.judge, dimension) for item in comparisons]
        matches = sum(1 for left, right in zip(owner_values, judge_values, strict=True) if left == right)
        total = len(comparisons)
        dimensions.append(
            DimensionAgreement(
                dimension=dimension,
                exact_matches=matches,
                total=total,
                agreement_rate=matches / total if total else 0.0,
                cohen_kappa=cohen_kappa(owner_values, judge_values),
            )
        )
    exact_all = sum(
        1
        for item in comparisons
        if all(getattr(item.owner, dimension) == getattr(item.judge, dimension) for dimension in DIMENSIONS)
    )
    return FocusQualityCalibrationReport(
        model=model,
        judge_version=judge_version,
        sample_size=len(comparisons),
        dimensions=dimensions,
        exact_all_dimensions=exact_all,
        exact_all_dimensions_rate=exact_all / len(comparisons) if comparisons else 0.0,
        comparisons=comparisons,
    )


def cohen_kappa(owner_values: Sequence[str], judge_values: Sequence[str]) -> float:
    if len(owner_values) != len(judge_values):
        raise ValueError("kappa inputs must have the same length")
    total = len(owner_values)
    if total == 0:
        return 0.0
    observed = sum(
        1 for owner, judge in zip(owner_values, judge_values, strict=True) if owner == judge
    ) / total
    owner_counts = Counter(owner_values)
    judge_counts = Counter(judge_values)
    expected = sum((owner_counts[label] / total) * (judge_counts[label] / total) for label in set(owner_counts) | set(judge_counts))
    if expected == 1.0:
        return 1.0 if observed == 1.0 else 0.0
    return (observed - expected) / (1.0 - expected)


def write_judgments_csv(path: Path, judgments: Sequence[FocusQualityJudgment]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=[
                "sample_id",
                "judge_grounding",
                "judge_relevance",
                "judge_specificity",
                "judge_actionability",
                "judge_notes",
            ],
        )
        writer.writeheader()
        for item in judgments:
            writer.writerow(
                {
                    "sample_id": item.sample_id,
                    "judge_grounding": item.grounding,
                    "judge_relevance": item.relevance,
                    "judge_specificity": item.specificity,
                    "judge_actionability": item.actionability,
                    "judge_notes": item.notes,
                }
            )


def render_calibration_markdown(report: FocusQualityCalibrationReport) -> str:
    lines = [
        "# Focus Quality Auto-Judge Calibration",
        "",
        f"Model: `{report.model}`",
        f"Judge version: `{report.judge_version}`",
        f"Samples: {report.sample_size}",
        "",
        "| Dimension | Matches | Agreement | Cohen's kappa |",
        "|---|---:|---:|---:|",
    ]
    for item in report.dimensions:
        lines.append(
            f"| {item.dimension} | {item.exact_matches}/{item.total} | "
            f"{item.agreement_rate:.3f} | {item.cohen_kappa:.3f} |"
        )
    lines.extend(
        [
            "",
            (
                f"All four dimensions exact match: {report.exact_all_dimensions}/"
                f"{report.sample_size} ({report.exact_all_dimensions_rate:.3f})."
            ),
            "",
            "## Disagreements",
            "",
        ]
    )
    disagreements = [
        item
        for item in report.comparisons
        if any(getattr(item.owner, dimension) != getattr(item.judge, dimension) for dimension in DIMENSIONS)
    ]
    if not disagreements:
        lines.append("No disagreements.")
    else:
        lines.extend(
            [
                "| Sample | Dimension | Owner | Judge | Judge note |",
                "|---|---|---|---|---|",
            ]
        )
        for item in disagreements:
            for dimension in DIMENSIONS:
                owner_value = getattr(item.owner, dimension)
                judge_value = getattr(item.judge, dimension)
                if owner_value != judge_value:
                    lines.append(
                        f"| {item.sample_id} | {dimension} | {owner_value} | "
                        f"{judge_value} | {item.judge.notes} |"
                    )
    lines.append("")
    return "\n".join(lines)


def _judge_context(
    sample: FocusQualitySample,
    *,
    locked_grounding: FocusLabel | None = None,
) -> list[dict[str, Any]]:
    grounding_instruction = (
        f"Grounding has already been judged as `{locked_grounding}`. Reuse that exact value."
        if locked_grounding is not None
        else "Grounding=pass only when cited requirement and code evidence really support the focus claim/question."
    )
    return [
        {
            "type": "focus_quality_judge_rubric",
            "instruction": (
                "Evaluate one AI code review focus using only the supplied requirement text, "
                "EV-HUNK diff excerpts, focus text, and counter-evidence. Do not use repository "
                "knowledge outside the package. Return exactly one final StructuredAction JSON. "
                "The result must contain grounding, relevance, specificity, actionability, notes. "
                "Each label must be pass, fail, or unsure. Grounding=pass only when cited "
                "requirement and code evidence really support the focus claim/question. "
                f"{grounding_instruction} "
                "Relevance=pass when the focus addresses the current PR requirement/change. "
                "Specificity=pass when it names a concrete behavior, scenario, file, or code path. "
                "Actionability=pass when a reviewer can perform a clear next check."
            ),
        },
        {
            "type": "focus_quality_evidence_package",
            "sample_id": sample.sample_id,
            "title": sample.title,
            "content": sample.evidence_package,
        },
    ]


def _grounding_judge_context(sample: FocusQualitySample) -> list[dict[str, Any]]:
    return [
        {
            "type": "focus_quality_grounding_v2_rubric",
            "instruction": (
                "Judge ONLY grounding for one AI code review focus using only the supplied "
                "requirement text, EV-HUNK diff excerpts, focus text, and counter-evidence. "
                "Return exactly one final StructuredAction JSON with result.grounding and "
                "result.notes. Labels: pass, fail, unsure. Grounding=pass only when the cited "
                "requirement and code evidence directly support the specific focus claim/question. "
                "Apply these rules strictly: claim scope must not exceed evidence scope; release "
                "notes, changelogs, and documentation support intent or public contract but do not "
                "prove implementation correctness unless the focus is about documentation; tests "
                "prove tested paths only and do not prove absence of bypasses; related evidence is "
                "not supporting evidence; evidence conflict overrides plausibility; noisy unrelated "
                "hunks must not inflate grounding. If a focus asks about all endpoints, all code "
                "paths, all imports, full equivalence, no bypass, or fully ensuring behavior, require "
                "broad evidence or mark fail/unsure."
            ),
        },
        {
            "type": "focus_quality_evidence_package",
            "sample_id": sample.sample_id,
            "title": sample.title,
            "content": sample.evidence_package,
        },
    ]


def _grounding_v2_revised_context(sample: FocusQualitySample) -> list[dict[str, Any]]:
    return [
        {
            "type": "focus_quality_grounding_v2_revised_rubric",
            "instruction": (
                "Judge ONLY grounding for one AI code review focus using only the supplied "
                "requirement text, EV-HUNK diff excerpts, focus text, and counter-evidence. "
                "Return exactly one final StructuredAction JSON with result.grounding and "
                "result.notes. Labels: pass, fail, unsure. Grounding asks whether the cited "
                "Requirement + Evidence are sufficient to reasonably raise this Review Focus "
                "for human verification; the evidence does not need to prove or answer the Focus "
                "in advance. Pass when a real requirement and a real changed behavior directly "
                "trigger a concrete review question, including a consistency check across analogous "
                "endpoints, callers, code paths, imports, or boundary cases. A question about broader "
                "scope may pass when the cited local change gives a specific reason to inspect that "
                "scope. Do not require repository-wide proof merely because the Focus asks whether "
                "similar paths were missed. Fail when the premise conflicts with evidence, the cited "
                "evidence is merely topically related, the Focus invents an unrelated mechanism or "
                "behavior, or no cited code change triggers the question. Use unsure only when the "
                "package is genuinely ambiguous about whether the cited change triggers the Focus; "
                "do not use unsure merely because the answer requires further review. Counter-evidence "
                "is context for judging whether the question is reasonable, not a requirement that "
                "the concern already be proven. Do not use repository knowledge outside the package."
            ),
        },
        {
            "type": "focus_quality_evidence_package",
            "sample_id": sample.sample_id,
            "title": sample.title,
            "content": sample.evidence_package,
        },
    ]


def _v1_revised_judge_context(sample: FocusQualitySample) -> list[dict[str, Any]]:
    return [
        {
            "type": "focus_quality_judge_v1_revised_rubric",
            "instruction": (
                "Evaluate one AI code review focus using only the supplied requirement text, "
                "EV-HUNK diff excerpts, focus text, and counter-evidence. Judge all four "
                "dimensions in the same judgment and return exactly one final StructuredAction "
                "JSON. The result must contain grounding, relevance, specificity, actionability, "
                "and notes. Each label must be pass, fail, or unsure. Grounding asks whether the "
                "cited Requirement + Evidence are sufficient to reasonably raise this Review Focus "
                "for human verification; the evidence does not need to prove or answer the Focus "
                "in advance. Pass Grounding when a real requirement and real changed behavior "
                "directly trigger a concrete review question, including consistency checks across "
                "analogous endpoints, callers, code paths, imports, or boundary cases. Do not "
                "require repository-wide proof merely because the Focus asks whether similar paths "
                "were missed. Fail Grounding when the premise conflicts with evidence, the evidence "
                "is merely topically related, the Focus invents an unrelated mechanism or behavior, "
                "or no cited code change triggers the question. Use Grounding=unsure only for genuine "
                "ambiguity, not merely because further review is required. Relevance=pass when the "
                "focus addresses the current PR requirement/change. Specificity=pass when it names "
                "a concrete behavior, scenario, file, or code path. Actionability=pass when a reviewer "
                "can perform a clear next check. Do not use repository knowledge outside the package."
            ),
        },
        {
            "type": "focus_quality_evidence_package",
            "sample_id": sample.sample_id,
            "title": sample.title,
            "content": sample.evidence_package,
        },
    ]


def _required(row: dict[str, str], key: str) -> str:
    value = row.get(key, "").strip()
    if not value:
        raise ValueError(f"missing required column {key}")
    return value


def _label(value: str) -> FocusLabel:
    normalized = value.strip().lower()
    if normalized not in {"pass", "fail", "unsure"}:
        raise ValueError(f"invalid focus quality label: {value}")
    return normalized  # type: ignore[return-value]
