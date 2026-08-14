from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator

from pr_decision.evaluation.dataset import load_validated_cases
from pr_decision.models import StrictModel


class BlindRequirement(StrictModel):
    requirement_id: str
    statement: str
    acceptance_criteria: list[dict[str, str]] = Field(default_factory=list)
    confidence: float | None = None
    basis: str | None = None
    evidence_ids: list[str] = Field(default_factory=list)


class BlindMapping(StrictModel):
    mapping_id: str
    claim: str
    evidence_ids: list[str]
    evidence_excerpts: list[str]
    confidence: float | None = None
    basis: str | None = None


class BlindFocus(StrictModel):
    focus_id: str
    claim: str
    reviewer_question: str
    evidence_ids: list[str]
    counter_evidence: list[str]
    confidence: float | None = None
    basis: str | None = None


class BlindGTFocus(StrictModel):
    focus_id: str
    question: str
    requirement_ids: list[str]
    mapping_ids: list[str]
    evidence_ids: list[str]


class BlindEvidence(StrictModel):
    evidence_id: str
    content: str


class BlindPilotItem(StrictModel):
    blind_id: str = Field(pattern=r"^BLIND-[0-9]{3}$")
    gt_requirements: list[BlindRequirement]
    gt_mappings: list[BlindMapping]
    gt_focus_questions: list[str]
    gt_focuses: list[BlindGTFocus] = Field(default_factory=list)
    predicted_requirements: list[BlindRequirement]
    predicted_mappings: list[BlindMapping]
    predicted_focuses: list[BlindFocus]
    evidence_catalog: list[BlindEvidence] = Field(default_factory=list)


class BlindPilotPackage(StrictModel):
    schema_version: Literal[1] = 1
    rubric_version: Literal["e2e-trace-pilot-v1", "business-trace-v2"] = (
        "e2e-trace-pilot-v1"
    )
    ground_truth_snapshot: Literal["aggregate_v1", "atomic_v2"]
    instructions: list[str]
    items: list[BlindPilotItem] = Field(min_length=1)


class BlindAdjudicationResponse(StrictModel):
    blind_id: str = Field(pattern=r"^BLIND-[0-9]{3}$")
    requirement_matches: dict[str, list[str]]
    supported_mapping_ids: dict[str, list[str]]
    supported_focus_ids: dict[str, list[str]]
    notes: str = Field(min_length=1)


TraceJudgmentStatus = Literal["pass", "fail", "unsure"]
TraceDimensionName = Literal[
    "requirement_match",
    "mapping_relevance",
    "mapping_evidence_sufficiency",
    "focus_quality",
    "focus_grounding",
]


class TraceDimensionJudgment(StrictModel):
    status: TraceJudgmentStatus
    prediction_ids: list[str]
    evidence_ids: list[str]
    reason: str = Field(min_length=1)


class TraceStrictE2EJudgment(StrictModel):
    status: TraceJudgmentStatus
    reason: str = Field(min_length=1)


class TraceRequirementJudgment(StrictModel):
    requirement_match: TraceDimensionJudgment
    mapping_relevance: TraceDimensionJudgment
    mapping_evidence_sufficiency: TraceDimensionJudgment
    focus_quality: TraceDimensionJudgment
    focus_grounding: TraceDimensionJudgment
    strict_e2e: TraceStrictE2EJudgment | None = None


class TraceV2AdjudicationResponse(StrictModel):
    blind_id: str = Field(pattern=r"^BLIND-[0-9]{3}$")
    judgments: dict[str, TraceRequirementJudgment]
    notes: str = Field(min_length=1)


class TraceV2AggregateSummary(StrictModel):
    total_requirements: int
    dimension_counts: dict[str, dict[TraceJudgmentStatus, int]]
    strict_e2e: dict[TraceJudgmentStatus, int]


class TraceAdjudication(StrictModel):
    adjudicator_id: str = Field(min_length=1)
    adjudicated_at: str = Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
    alignment_basis: Literal["blinded_human_adjudication"]
    requirement_matches: dict[str, list[str]]
    supported_mapping_claim_ids: dict[str, list[str]]
    supported_focus_ids: dict[str, list[str]]
    notes: str = Field(min_length=1)


class TraceAlignmentTemplate(StrictModel):
    """Pins a prediction-to-GT annotation task without pre-filling semantic judgments."""

    schema_version: Literal[1]
    status: Literal["pending_blind_adjudication", "blind_frozen"]
    ground_truth_snapshot: Literal["aggregate_v1", "atomic_v2"]
    case_id: str = Field(pattern=r"^case-[0-9]{3}$")
    mode: Literal["diff_only", "requirement_diff"]
    session_fingerprint: str = Field(pattern=r"^sha256:[0-9a-f]{64}$")
    gt_requirement_ids: list[str] = Field(min_length=1)
    gt_mapping_ids: list[str] = Field(min_length=1)
    gt_focus_ids: list[str] = Field(min_length=1)
    predicted_requirement_ids: list[str]
    predicted_focus_ids: list[str]
    mapping_claim_ids_available: bool
    adjudication: TraceAdjudication | None = None

    @model_validator(mode="after")
    def require_metadata_for_frozen_alignment(self) -> TraceAlignmentTemplate:
        if self.status == "blind_frozen" and self.adjudication is None:
            raise ValueError("blind-frozen alignment requires independent adjudication metadata")
        if self.status == "pending_blind_adjudication" and self.adjudication is not None:
            raise ValueError("pending alignment must not contain adjudication results")
        return self


def build_blind_pilot_package(
    project_root: Path,
    template_path: Path,
    *,
    seed: str,
    rubric_version: Literal["e2e-trace-pilot-v1", "business-trace-v2"] = (
        "e2e-trace-pilot-v1"
    ),
) -> BlindPilotPackage:
    templates = [
        TraceAlignmentTemplate.model_validate(item)
        for item in json.loads(template_path.read_text(encoding="utf-8"))
    ]
    for template in templates:
        _validate_atomic_gt_snapshot(project_root, template)
    snapshots = {template.ground_truth_snapshot for template in templates}
    if len(snapshots) != 1:
        raise ValueError("a blind pilot package must use exactly one GT snapshot")
    ordered = sorted(
        templates,
        key=lambda item: hashlib.sha256(
            f"{seed}:{item.case_id}:{item.mode}".encode()
        ).hexdigest(),
    )
    items = [
        _build_blind_item(project_root, template, seed, index)
        for index, template in enumerate(ordered, start=1)
    ]
    return BlindPilotPackage(
        rubric_version=rubric_version,
        ground_truth_snapshot=snapshots.pop(),
        instructions=[
            "Judge semantic alignment only from the frozen GT and evidence shown here.",
            "Do not infer the hidden input mode or use repository facts outside this package.",
            "A mapping passes only when its cited code evidence supports the matched GT requirement.",
            "A focus passes only when it is triggered by the matched requirement and supported mapping.",
        ],
        items=items,
    )


def validate_blind_adjudications(
    package: BlindPilotPackage,
    responses: list[BlindAdjudicationResponse],
) -> None:
    expected = {item.blind_id: item for item in package.items}
    actual = [response.blind_id for response in responses]
    if len(actual) != len(set(actual)) or set(actual) != set(expected):
        raise ValueError("each blind item requires exactly one response")

    for response in responses:
        item = expected[response.blind_id]
        gt_ids = {entry.requirement_id for entry in item.gt_requirements}
        if (
            set(response.requirement_matches) != gt_ids
            or set(response.supported_mapping_ids) != gt_ids
            or set(response.supported_focus_ids) != gt_ids
        ):
            raise ValueError("every GT requirement requires all three adjudication fields")
        _require_known_ids(
            response.requirement_matches,
            {entry.requirement_id for entry in item.predicted_requirements},
            "predicted requirement",
        )
        _require_known_ids(
            response.supported_mapping_ids,
            {entry.mapping_id for entry in item.predicted_mappings},
            "predicted mapping",
        )
        _require_known_ids(
            response.supported_focus_ids,
            {entry.focus_id for entry in item.predicted_focuses},
            "predicted focus",
        )


def build_empty_adjudication_responses(
    package: BlindPilotPackage,
) -> list[BlindAdjudicationResponse]:
    return [
        BlindAdjudicationResponse(
            blind_id=item.blind_id,
            requirement_matches={entry.requirement_id: [] for entry in item.gt_requirements},
            supported_mapping_ids={entry.requirement_id: [] for entry in item.gt_requirements},
            supported_focus_ids={entry.requirement_id: [] for entry in item.gt_requirements},
            notes="FILL_IN_BEFORE_SUBMISSION",
        )
        for item in package.items
    ]


def build_full_business_trace_template(
    manifest_path: Path,
    sessions_root: Path,
) -> list[TraceAlignmentTemplate]:
    cases = load_validated_cases(manifest_path)
    templates: list[TraceAlignmentTemplate] = []
    for case in cases:
        gt_requirement_ids = [
            requirement.evidence_id for requirement in case.ground_truth.requirement_points
        ]
        gt_mapping_ids = [mapping.evidence_id for mapping in case.ground_truth.mapping]
        gt_focus_ids = [
            focus.evidence_id
            for focus in case.ground_truth.review_focus
            if focus.evidence_id is not None
        ]
        for mode in ("diff_only", "requirement_diff"):
            session_path = sessions_root / case.case_id / mode
            requirement = _read_session_json(session_path, "requirement.json")
            risk = _read_session_json(session_path, "risk.json")
            templates.append(
                TraceAlignmentTemplate(
                    schema_version=1,
                    status="pending_blind_adjudication",
                    ground_truth_snapshot="atomic_v2",
                    case_id=case.case_id,
                    mode=mode,
                    session_fingerprint=_session_fingerprint(session_path),
                    gt_requirement_ids=gt_requirement_ids,
                    gt_mapping_ids=gt_mapping_ids,
                    gt_focus_ids=gt_focus_ids,
                    predicted_requirement_ids=[
                        f"PRED-REQ-{index:03d}"
                        for index, _ in enumerate(requirement.get("points", []), start=1)
                    ],
                    predicted_focus_ids=[
                        f"PRED-FOCUS-{index:03d}"
                        for index, _ in enumerate(risk.get("top_review_focus", []), start=1)
                    ],
                    mapping_claim_ids_available=True,
                    adjudication=None,
                )
            )
    return templates


def validate_trace_v2_adjudications(
    package: BlindPilotPackage,
    responses: list[TraceV2AdjudicationResponse],
) -> None:
    expected = {item.blind_id: item for item in package.items}
    actual = [response.blind_id for response in responses]
    if len(actual) != len(set(actual)) or set(actual) != set(expected):
        raise ValueError("each blind item requires exactly one response")

    for response in responses:
        item = expected[response.blind_id]
        gt_ids = {requirement.requirement_id for requirement in item.gt_requirements}
        if set(response.judgments) != gt_ids:
            raise ValueError("every GT requirement requires one five-dimension judgment")
        known_prediction_ids = {
            *(requirement.requirement_id for requirement in item.predicted_requirements),
            *(mapping.mapping_id for mapping in item.predicted_mappings),
            *(focus.focus_id for focus in item.predicted_focuses),
        }
        known_evidence_ids = {
            *(evidence.evidence_id for evidence in item.evidence_catalog),
            *(evidence_id for mapping in item.predicted_mappings for evidence_id in mapping.evidence_ids),
            *(evidence_id for focus in item.predicted_focuses for evidence_id in focus.evidence_ids),
        }
        for judgment in response.judgments.values():
            for dimension in _iter_dimension_judgments(judgment):
                unknown_predictions = set(dimension.prediction_ids) - known_prediction_ids
                if unknown_predictions:
                    raise ValueError(
                        f"unknown prediction ID: {min(unknown_predictions)}"
                    )
                unknown_evidence = set(dimension.evidence_ids) - known_evidence_ids
                if unknown_evidence:
                    raise ValueError(f"unknown evidence ID: {min(unknown_evidence)}")
            if (
                judgment.strict_e2e is not None
                and judgment.strict_e2e.status != _strict_e2e_status(judgment)
            ):
                raise ValueError("declared strict_e2e does not match computed status")


def aggregate_trace_v2_results(
    package: BlindPilotPackage,
    responses: list[TraceV2AdjudicationResponse],
) -> TraceV2AggregateSummary:
    validate_trace_v2_adjudications(package, responses)
    dimension_counts: dict[str, Counter[str]] = {
        name: Counter({"pass": 0, "fail": 0, "unsure": 0})
        for name in _DIMENSION_NAMES
    }
    strict_counts: Counter[str] = Counter({"pass": 0, "fail": 0, "unsure": 0})
    total = 0
    for response in responses:
        for judgment in response.judgments.values():
            total += 1
            for name, dimension in _named_dimension_judgments(judgment):
                dimension_counts[name][dimension.status] += 1
            strict_counts[_strict_e2e_status(judgment)] += 1
    return TraceV2AggregateSummary(
        total_requirements=total,
        dimension_counts={
            name: {status: counter[status] for status in ("pass", "fail", "unsure")}
            for name, counter in dimension_counts.items()
        },
        strict_e2e={status: strict_counts[status] for status in ("pass", "fail", "unsure")},
    )


def build_gt_atomicity_review(manifest_path: Path) -> list[dict]:
    rows: list[dict] = []
    for raw_line in manifest_path.read_text(encoding="utf-8").splitlines():
        entry = json.loads(raw_line)
        case = json.loads((manifest_path.parent / entry["case_path"]).read_text(encoding="utf-8"))
        for requirement in case["ground_truth"]["requirement_points"]:
            rows.append(
                {
                    "case_id": case["case_id"],
                    "gt_requirement_id": requirement["evidence_id"],
                    "source_type": case["input"]["requirement"]["source_type"],
                    "source_url": case["input"]["requirement"].get("source_url"),
                    "frozen_requirement_text": case["input"]["requirement"]["description"],
                    "gt_requirement_statement": requirement["statement"],
                    "gt_mapping_ids": [
                        mapping["evidence_id"]
                        for mapping in case["ground_truth"]["mapping"]
                        if requirement["evidence_id"] in mapping["requirement_evidence_ids"]
                    ],
                    "gt_focus_ids": [
                        focus["evidence_id"]
                        for focus in case["ground_truth"]["review_focus"]
                        if requirement["evidence_id"] in focus["evidence_ids"]
                    ],
                    "decision": None,
                    "proposed_atomic_requirements": [],
                    "review_notes": "",
                }
            )
    return rows


def write_trace_pilot_artifacts(
    project_root: Path,
    template_path: Path,
    output_dir: Path,
    *,
    seed: str,
    rubric_version: Literal["e2e-trace-pilot-v1", "business-trace-v2"] = (
        "e2e-trace-pilot-v1"
    ),
) -> None:
    package = build_blind_pilot_package(
        project_root, template_path, seed=seed, rubric_version=rubric_version
    )
    responses = build_empty_adjudication_responses(package)
    atomicity = build_gt_atomicity_review(
        project_root / "datasets" / "business-semantics" / "manifest.jsonl"
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    payloads = {
        "blind-package.json": package.model_dump(mode="json"),
        "blind-responses.json": [item.model_dump(mode="json") for item in responses],
        "gt-atomicity-review.json": atomicity,
        "maintainer-source-index.json": _build_maintainer_index(template_path, seed),
    }
    for name, payload in payloads.items():
        (output_dir / name).write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build blinded E2E trace pilot artifacts")
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--template", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--seed", required=True)
    parser.add_argument(
        "--rubric-version",
        choices=("e2e-trace-pilot-v1", "business-trace-v2"),
        default="e2e-trace-pilot-v1",
    )
    args = parser.parse_args()
    write_trace_pilot_artifacts(
        args.project_root.resolve(),
        args.template.resolve(),
        args.output_dir.resolve(),
        seed=args.seed,
        rubric_version=args.rubric_version,
    )
    return 0


def _require_known_ids(values: dict[str, list[str]], known: set[str], label: str) -> None:
    cited = {item for items in values.values() for item in items}
    unknown = cited - known
    if unknown:
        raise ValueError(f"unknown {label} ID: {min(unknown)}")


_DIMENSION_NAMES: tuple[TraceDimensionName, ...] = (
    "requirement_match",
    "mapping_relevance",
    "mapping_evidence_sufficiency",
    "focus_quality",
    "focus_grounding",
)


def _iter_dimension_judgments(
    judgment: TraceRequirementJudgment,
) -> list[TraceDimensionJudgment]:
    return [dimension for _, dimension in _named_dimension_judgments(judgment)]


def _named_dimension_judgments(
    judgment: TraceRequirementJudgment,
) -> list[tuple[TraceDimensionName, TraceDimensionJudgment]]:
    return [(name, getattr(judgment, name)) for name in _DIMENSION_NAMES]


def _strict_e2e_status(judgment: TraceRequirementJudgment) -> TraceJudgmentStatus:
    core = (
        judgment.requirement_match.status,
        judgment.mapping_evidence_sufficiency.status,
        judgment.focus_quality.status,
        judgment.focus_grounding.status,
    )
    if all(status == "pass" for status in core):
        return "pass"
    if any(status == "fail" for status in core):
        return "fail"
    return "unsure"


def _read_session_json(session_path: Path, artifact_name: str) -> dict:
    try:
        return json.loads((session_path / artifact_name).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(f"session artifact is missing or invalid: {session_path}") from error


def _session_fingerprint(session_path: Path) -> str:
    digest = hashlib.sha256()
    for artifact_name in ("manifest.json", "requirement.json", "mapping.json", "risk.json"):
        digest.update(artifact_name.encode())
        digest.update((session_path / artifact_name).read_bytes())
    return f"sha256:{digest.hexdigest()}"


def _build_blind_item(
    project_root: Path,
    template: TraceAlignmentTemplate,
    seed: str,
    index: int,
) -> BlindPilotItem:
    case_path = project_root / "datasets" / "business-semantics" / f"{template.case_id}.json"
    session_path = (
        project_root
        / "storage"
        / "evaluation"
        / "sessions-business-semantics"
        / template.case_id
        / template.mode
    )
    case = json.loads(case_path.read_text(encoding="utf-8"))
    session_requirement_text = (session_path / "input" / "requirement.md").read_text(
        encoding="utf-8"
    )
    requirement = json.loads((session_path / "requirement.json").read_text(encoding="utf-8"))
    mapping = json.loads((session_path / "mapping.json").read_text(encoding="utf-8"))
    risk = json.loads((session_path / "risk.json").read_text(encoding="utf-8"))
    evidence = {item["evidence_id"]: item for item in mapping["evidence"]}
    excerpts = _extract_evidence_excerpts(case["input"]["patch"], evidence)

    gt_requirements = [
        BlindRequirement(
            requirement_id=item["evidence_id"],
            statement=item["statement"],
        )
        for item in case["ground_truth"]["requirement_points"]
    ]
    gt_mappings = [
        BlindMapping(
            mapping_id=item["evidence_id"],
            claim=item["summary"],
            evidence_ids=[item["evidence_id"]],
            evidence_excerpts=[
                _extract_gt_mapping_excerpt(case["input"]["patch"], item)
            ],
        )
        for item in case["ground_truth"]["mapping"]
    ]
    gt_focuses = [
        BlindGTFocus(
            focus_id=item["evidence_id"],
            question=item["question"],
            requirement_ids=[
                evidence_id
                for evidence_id in item["evidence_ids"]
                if evidence_id.startswith("GT-REQ-")
            ],
            mapping_ids=[
                evidence_id
                for evidence_id in item["evidence_ids"]
                if evidence_id.startswith("GT-CODE-")
            ],
            evidence_ids=item["evidence_ids"],
        )
        for item in case["ground_truth"]["review_focus"]
    ]
    predicted_requirements = [
        BlindRequirement(
            requirement_id=f"PRED-REQ-{number:03d}",
            statement=item["statement"]["value"],
            acceptance_criteria=item.get("acceptance_criteria", []),
            confidence=item["statement"]["confidence"],
            basis=item["statement"]["basis"],
            evidence_ids=_alias_evidence_ids(item["statement"].get("evidence_ids", [])),
        )
        for number, item in enumerate(requirement.get("points", []), start=1)
    ]
    predicted_mappings = [
        BlindMapping(
            mapping_id=f"PRED-MAP-{number:03d}",
            claim=item["value"],
            evidence_ids=_alias_evidence_ids(item.get("evidence_ids", [])),
            evidence_excerpts=[
                excerpts[evidence_id]
                for evidence_id in item.get("evidence_ids", [])
                if evidence_id in excerpts
            ],
            confidence=item["confidence"],
            basis=item["basis"],
        )
        for number, item in enumerate(mapping.get("claims", []), start=1)
    ]
    predicted_focuses = [
        BlindFocus(
            focus_id=f"PRED-FOCUS-{number:03d}",
            claim=item["claim"]["value"],
            reviewer_question=item["reviewer_question"],
            evidence_ids=_alias_evidence_ids(item["claim"].get("evidence_ids", [])),
            counter_evidence=item.get("counter_evidence", []),
            confidence=item["claim"]["confidence"],
            basis=item["claim"]["basis"],
        )
        for number, item in enumerate(risk.get("top_review_focus", []), start=1)
    ]
    return BlindPilotItem(
        blind_id=f"BLIND-{index:03d}",
        gt_requirements=gt_requirements,
        gt_mappings=gt_mappings,
        gt_focus_questions=[item["question"] for item in case["ground_truth"]["review_focus"]],
        gt_focuses=gt_focuses,
        predicted_requirements=predicted_requirements,
        predicted_mappings=predicted_mappings,
        predicted_focuses=predicted_focuses,
        evidence_catalog=_build_evidence_catalog(
            requirement_text=session_requirement_text,
            evidence_excerpts=excerpts,
            requirement_points=requirement.get("points", []),
            mapping_claims=mapping.get("claims", []),
            focus_items=risk.get("top_review_focus", []),
        ),
    )


def _build_evidence_catalog(
    *,
    requirement_text: str,
    evidence_excerpts: dict[str, str],
    requirement_points: list[dict],
    mapping_claims: list[dict],
    focus_items: list[dict],
) -> list[BlindEvidence]:
    cited_ids = {"EV-REQ-INPUT"}
    cited_ids.update(
        evidence_id
        for point in requirement_points
        for evidence_id in point["statement"].get("evidence_ids", [])
    )
    cited_ids.update(
        evidence_id
        for claim in mapping_claims
        for evidence_id in claim.get("evidence_ids", [])
    )
    cited_ids.update(
        evidence_id
        for focus in focus_items
        for evidence_id in focus["claim"].get("evidence_ids", [])
    )
    catalog: list[BlindEvidence] = []
    for evidence_id in sorted(cited_ids):
        if evidence_id == "EV-REQ-INPUT":
            catalog.append(BlindEvidence(evidence_id="REQ-SOURCE", content=requirement_text))
        elif evidence_id in evidence_excerpts:
            catalog.append(
                BlindEvidence(evidence_id=evidence_id, content=evidence_excerpts[evidence_id])
            )
    return catalog


def _validate_atomic_gt_snapshot(
    project_root: Path,
    template: TraceAlignmentTemplate,
) -> None:
    """Reject a stale atomic template before it can mix GT snapshots in a blind package."""
    if template.ground_truth_snapshot != "atomic_v2":
        return

    case_path = project_root / "datasets" / "business-semantics" / f"{template.case_id}.json"
    ground_truth = json.loads(case_path.read_text(encoding="utf-8"))["ground_truth"]
    expected = {
        "requirement": [item["evidence_id"] for item in ground_truth["requirement_points"]],
        "mapping": [item["evidence_id"] for item in ground_truth["mapping"]],
        "focus": [item["evidence_id"] for item in ground_truth["review_focus"]],
    }
    actual = {
        "requirement": template.gt_requirement_ids,
        "mapping": template.gt_mapping_ids,
        "focus": template.gt_focus_ids,
    }
    if actual != expected:
        raise ValueError(
            "atomic_v2 template GT IDs do not match the current frozen trace annotation"
        )


def _build_maintainer_index(template_path: Path, seed: str) -> list[dict]:
    templates = [
        TraceAlignmentTemplate.model_validate(item)
        for item in json.loads(template_path.read_text(encoding="utf-8"))
    ]
    ordered = sorted(
        templates,
        key=lambda item: hashlib.sha256(
            f"{seed}:{item.case_id}:{item.mode}".encode()
        ).hexdigest(),
    )
    return [
        {
            "blind_id": f"BLIND-{index:03d}",
            "case_id": item.case_id,
            "mode": item.mode,
            "session_fingerprint": item.session_fingerprint,
            "ground_truth_snapshot": item.ground_truth_snapshot,
        }
        for index, item in enumerate(ordered, start=1)
    ]


def _alias_evidence_ids(evidence_ids: list[str]) -> list[str]:
    return ["REQ-SOURCE" if item == "EV-REQ-INPUT" else item for item in evidence_ids]


def _extract_evidence_excerpts(patch: str, evidence: dict[str, dict]) -> dict[str, str]:
    return {
        evidence_id: _extract_range(patch, item["file_path"], item["line_start"], item["line_end"])
        for evidence_id, item in evidence.items()
    }


def _extract_gt_mapping_excerpt(patch: str, mapping: dict) -> str:
    return _extract_range(
        patch, mapping["file_path"], mapping["line_start"], mapping["line_end"]
    )


def _extract_range(patch: str, file_path: str, line_start: int, line_end: int) -> str:
    from pr_decision.diff_parser import parse_unified_diff

    matching = [
        hunk.excerpt
        for hunk in parse_unified_diff(patch)
        if hunk.file_path == file_path
        and hunk.new_start <= line_end
        and hunk.new_start + max(1, hunk.new_count) - 1 >= line_start
    ]
    return "\n".join(matching)


if __name__ == "__main__":
    raise SystemExit(main())
