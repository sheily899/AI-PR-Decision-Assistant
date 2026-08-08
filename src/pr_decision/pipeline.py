from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from pr_decision.context_resolver import ContextResolver, InvalidContextStateError
from pr_decision.models import (
    Claim,
    CodeEvidence,
    ContextInput,
    DegradedContext,
    DegradedResult,
    MappingResult,
    RequirementSet,
    RequirementSource,
    ResolvedContext,
    RiskAssessment,
)


class MissingUpstreamStateError(RuntimeError):
    """Raised when a pipeline stage has no validated output from its predecessor."""


class InvalidUpstreamStateError(RuntimeError):
    """Raised when a pipeline stage receives malformed structured state."""


class InvalidCaseError(ValueError):
    """Raised when a smoke case lacks the minimum local inputs."""


class StubRequirementInterpreter:
    def run(
        self,
        requirement: dict[str, Any] | None,
        *,
        input_level: str = "L1",
    ) -> RequirementSet:
        if not requirement:
            if input_level != "L3":
                raise InvalidCaseError("case is missing requirement context")
            return RequirementSet(
                claims=[
                    Claim(
                        value="No explicit requirement context was provided; analyze the Diff only.",
                        confidence=1.0,
                        basis="explicit",
                        evidence_ids=["CONTEXT-L3-DIFF-ONLY"],
                    )
                ]
            )
        title = str(requirement.get("title", "")).strip()
        description = str(requirement.get("description", "")).strip()
        if not title or not description:
            raise InvalidCaseError("requirement title and description are required")
        return RequirementSet(
            claims=[
                Claim(
                    value=f"{title}: {description}",
                    confidence=1.0,
                    basis="inferred" if input_level == "L2" else "explicit",
                    evidence_ids=["REQ-SOURCE-001"],
                )
            ]
        )


class StubChangeMapper:
    def run(
        self,
        requirements: RequirementSet | dict[str, Any] | None,
        patch: str,
        *,
        input_level: str = "L1",
    ) -> MappingResult:
        if requirements is None:
            raise MissingUpstreamStateError("Change Mapper requires a RequirementSet")
        requirements = _validate_upstream_state(requirements, RequirementSet, "Change Mapper")
        evidence = _extract_first_added_line(patch)
        return MappingResult(
            claims=[
                Claim(
                    value=f"The change touches {evidence.file_path} for the stated requirement.",
                    confidence=0.95,
                    basis="tool_observed",
                    evidence_ids=[evidence.evidence_id, *requirements.claims[0].evidence_ids],
                )
            ],
            evidence=[evidence],
            coverage_status=(
                "not_assessable" if input_level == "L3" else "covered"
            ),
        )


class StubRiskSynthesizer:
    def run(
        self,
        requirements: RequirementSet | dict[str, Any] | None,
        mapping: MappingResult | dict[str, Any] | None,
    ) -> RiskAssessment:
        if requirements is None:
            raise MissingUpstreamStateError("Risk Synthesizer requires a RequirementSet")
        if mapping is None:
            raise MissingUpstreamStateError("Risk Synthesizer requires a MappingResult")
        requirements = _validate_upstream_state(requirements, RequirementSet, "Risk Synthesizer")
        mapping = _validate_upstream_state(mapping, MappingResult, "Risk Synthesizer")
        evidence_ids = [
            *requirements.claims[0].evidence_ids,
            mapping.evidence[0].evidence_id,
        ]
        return RiskAssessment(
            claims=[
                Claim(
                    value="The Python 3 migration should be checked against binary-data behavior.",
                    confidence=0.75,
                    basis="inferred",
                    evidence_ids=evidence_ids,
                )
            ],
            reviewer_questions=[
                Claim(
                    value="Do the byte-handling changes preserve decompression and image export behavior?",
                    confidence=0.75,
                    basis="inferred",
                    evidence_ids=evidence_ids,
                )
            ],
            attention_priority="P1",
            security_severity="not_applicable",
        )


def run_pipeline(case_path: Path, output_dir: Path) -> None:
    try:
        case = _load_case(case_path)
    except InvalidCaseError as error:
        _write_degraded_result(output_dir, str(error))
        return

    context = _resolve_case_context(case)
    if isinstance(context, DegradedContext):
        _write_result(output_dir, context)
        return

    requirement = _requirement_for_stub(case, context)
    requirements = StubRequirementInterpreter().run(
        requirement,
        input_level=context.input_level,
    )
    mapping = StubChangeMapper().run(
        requirements,
        case["patch"],
        input_level=context.input_level,
    )
    risk = StubRiskSynthesizer().run(requirements, mapping)

    output_dir.mkdir(parents=True, exist_ok=True)
    _write_model(output_dir / "requirement.json", requirements)
    _write_model(output_dir / "mapping.json", mapping)
    _write_model(output_dir / "risk.json", risk)
    (output_dir / "brief.md").write_text(
        render_brief(requirements, mapping, risk), encoding="utf-8"
    )


def render_brief(
    requirements: RequirementSet,
    mapping: MappingResult,
    risk: RiskAssessment,
) -> str:
    evidence = mapping.evidence[0]
    return (
        "# Decision Brief\n\n"
        "## Requirement\n\n"
        f"{requirements.claims[0].value}\n\n"
        "## Code location\n\n"
        f"`{evidence.file_path}:{evidence.line_start}`\n\n"
        "## Reviewer question\n\n"
        f"{risk.reviewer_questions[0].value}\n"
    )


def _load_case(case_path: Path) -> dict[str, Any]:
    try:
        case = json.loads(case_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise InvalidCaseError(f"unable to load case: {error}") from error
    source = case.get("source", {})
    required_source_fields = ("pr_url", "base_sha", "head_sha")
    if any(not source.get(field) for field in required_source_fields):
        raise InvalidCaseError("case source requires pr_url, base_sha, and head_sha")
    return case


def _write_degraded_result(output_dir: Path, missing_information: str) -> None:
    result = DegradedResult(
        input_level="L0",
        missing_information=[missing_information],
        safe_recommendations=[
            "Provide a parseable analysis case with a valid unified Diff before requesting business judgment.",
            "Do not infer coverage, risk, or Reviewer Focus until the missing input is available.",
        ],
    )
    _write_result(output_dir, result)


def _write_result(output_dir: Path, result: BaseModel) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_model(output_dir / "result.json", result)


def _resolve_case_context(case: dict[str, Any]) -> ResolvedContext | DegradedContext:
    try:
        context_input = ContextInput.model_validate(
            {
                "patch": case.get("patch"),
                "sources": _context_sources(case),
                "conflicts": _context_conflicts(case),
            }
        )
        return ContextResolver().resolve(context_input)
    except (ValidationError, InvalidCaseError, InvalidContextStateError) as error:
        return DegradedContext(
            missing_information=[f"Unable to parse analysis context: {error}"],
            safe_recommendations=[
                "Provide valid structured sources, conflict annotations, and a unified Diff.",
                "Do not infer coverage, risk, or Reviewer Focus until the input is valid.",
            ],
        )


def _context_sources(case: dict[str, Any]) -> list[dict[str, Any]]:
    if "context" in case:
        context = case["context"]
        if not isinstance(context, dict):
            raise InvalidCaseError("case context must be an object")
        return context.get("sources", [])

    requirement = case.get("requirement")
    if requirement is None:
        return []
    if not isinstance(requirement, dict):
        raise InvalidCaseError("case requirement must be an object")
    title = str(requirement.get("title", "")).strip()
    body = str(requirement.get("description", "")).strip()
    if not title or not body:
        raise InvalidCaseError("requirement title and description are required")
    return [
        RequirementSource(
            source_id="REQ-SOURCE-001",
            kind="pr_description",
            title=title,
            body=body,
        ).model_dump(mode="json")
    ]


def _context_conflicts(case: dict[str, Any]) -> list[dict[str, Any]]:
    context = case.get("context")
    if context is None:
        return []
    if not isinstance(context, dict):
        raise InvalidCaseError("case context must be an object")
    return context.get("conflicts", [])


def _requirement_for_stub(
    case: dict[str, Any],
    context: ResolvedContext,
) -> dict[str, str] | None:
    requirement = case.get("requirement")
    if isinstance(requirement, dict):
        return requirement
    if not context.sources:
        return None
    title = " / ".join(source.title for source in context.sources if source.title)
    description = "\n".join(source.body for source in context.sources if source.body)
    return {
        "title": title or "Structured requirement context",
        "description": description or "No requirement body was provided.",
    }


def _validate_upstream_state(
    value: RequirementSet | MappingResult | dict[str, Any],
    model_type: type[RequirementSet | MappingResult],
    stage_name: str,
) -> RequirementSet | MappingResult:
    try:
        return model_type.model_validate(value)
    except ValidationError as error:
        raise InvalidUpstreamStateError(
            f"{stage_name} received an invalid {model_type.__name__}"
        ) from error


def _extract_first_added_line(patch: str) -> CodeEvidence:
    file_match = re.search(r"^\+\+\+ b/(.+)$", patch, re.MULTILINE)
    hunk_pattern = re.compile(
        r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@[^\r\n]*",
        re.MULTILINE,
    )
    hunks = list(hunk_pattern.finditer(patch))
    if not file_match or not hunks:
        raise InvalidCaseError("case patch must contain a unified diff with a target file and hunk")

    for index, hunk_match in enumerate(hunks):
        target_line = int(hunk_match.group(1))
        hunk_end = hunks[index + 1].start() if index + 1 < len(hunks) else len(patch)
        hunk_text = patch[hunk_match.end() : hunk_end].lstrip("\r\n")
        for line in hunk_text.splitlines():
            if line.startswith("+") and not line.startswith("+++"):
                excerpt = line[1:]
                digest = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
                return CodeEvidence(
                    evidence_id="EV-001",
                    file_path=file_match.group(1),
                    line_start=target_line,
                    line_end=target_line,
                    source="diff",
                    excerpt_hash=f"sha256:{digest}",
                )
            if not line.startswith("-") and not line.startswith("\\"):
                target_line += 1

    raise InvalidCaseError("case patch does not contain an added line")


def _write_model(
    path: Path,
    model: BaseModel,
) -> None:
    path.write_text(model.model_dump_json(indent=2) + "\n", encoding="utf-8")
