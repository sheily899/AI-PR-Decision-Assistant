from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Literal

from pydantic import Field, ValidationError, model_validator

from pr_decision.diff_parser import DiffParseError, parse_unified_diff
from pr_decision.models import StrictModel

SHA_PATTERN = r"^[0-9a-f]{40}$"
HASH_PATTERN = r"^[0-9a-f]{64}$"
PUBLIC_HTTPS_URL_PATTERN = r"^https://[^\s]+$"
GITHUB_ISSUE_URL_PATTERN = r"^https://github\.com/[^/]+/[^/]+/issues/[0-9]+$"
RequirementSourceType = Literal["pr_description", "github_issue", "design_doc"]


class DatasetValidationError(ValueError):
    """Raised when a frozen dataset violates its provenance or label contract."""


class LicenseRecord(StrictModel):
    spdx_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    url: str = Field(pattern=r"^https://github\.com/")


class PublicSource(StrictModel):
    repo_url: str = Field(pattern=r"^https://github\.com/")
    pr_url: str = Field(pattern=r"^https://github\.com/.+/pull/[0-9]+$")
    base_sha: str = Field(pattern=SHA_PATTERN)
    head_sha: str = Field(pattern=SHA_PATTERN)
    pr_state: Literal["open", "merged", "closed"]
    license: LicenseRecord
    verified_at: str = Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


class RequirementInput(StrictModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)
    source_type: RequirementSourceType = "pr_description"
    source_url: str | None = Field(default=None, pattern=PUBLIC_HTTPS_URL_PATTERN)
    source_content_verified: bool = False


class FrozenInput(StrictModel):
    requirement: RequirementInput
    patch: str = Field(min_length=1)
    input_sources: list[
        Literal["pr_title", "pr_description", "github_issue", "design_doc", "initial_patch"]
    ] = Field(
        min_length=2
    )
    review_comments_included: Literal[False]
    generated_outputs_included: Literal[False]


class RequirementLabel(StrictModel):
    evidence_id: str = Field(min_length=1)
    statement: str = Field(min_length=1)
    atomicity: Literal["atomic", "composite", "pending_independent_review"] = (
        "pending_independent_review"
    )


class MappingLabel(StrictModel):
    evidence_id: str = Field(min_length=1)
    file_path: str = Field(min_length=1)
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    requirement_evidence_ids: list[str] = Field(min_length=1)
    summary: str = Field(min_length=1)


class FocusLabel(StrictModel):
    evidence_id: str | None = Field(default=None, pattern=r"^GT-FOCUS-[0-9]{3}$")
    question: str = Field(min_length=1)
    evidence_ids: list[str] = Field(min_length=2)


class CodeDerivedConstraintLabel(StrictModel):
    """A frozen, Diff-only behavior label for the standalone semantic experiment."""

    constraint_id: str = Field(pattern=r"^GT-CDC-[0-9]{3}$")
    statement: str = Field(min_length=1)
    file_path: str = Field(min_length=1)
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    rationale: str = Field(min_length=1)
    english_equivalent: str | None = Field(default=None, min_length=1)
    english_equivalent_reviewed_at: str | None = Field(
        default=None, pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$"
    )

    @model_validator(mode="after")
    def require_complete_english_equivalent(self) -> CodeDerivedConstraintLabel:
        if (self.english_equivalent is None) != (self.english_equivalent_reviewed_at is None):
            raise ValueError(
                "English-equivalent code semantics labels require text and a review date together"
            )
        return self


class CodeSemanticsAnnotation(StrictModel):
    """Separates output-blind semantic labels from the original requirement labels."""

    status: Literal["blind_frozen", "pending_blind_annotation"] = "pending_blind_annotation"
    frozen_at: str | None = Field(default=None, pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
    annotation_basis: list[Literal["initial_patch"]] = Field(default_factory=lambda: ["initial_patch"])
    review_comments_used: Literal[False] = False
    generated_outputs_used: Literal[False] = False
    annotation_language: Literal["en", "zh"] | None = None
    constraints: list[CodeDerivedConstraintLabel] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_complete_frozen_labels(self) -> CodeSemanticsAnnotation:
        if self.status == "blind_frozen" and (
            self.frozen_at is None or not self.constraints or self.annotation_language is None
        ):
            raise ValueError("blind-frozen code semantics labels require a date and constraints")
        if self.status == "pending_blind_annotation" and (
            self.frozen_at is not None or self.constraints or self.annotation_language is not None
        ):
            raise ValueError("pending code semantics labels must not contain frozen constraints")
        return self


class TraceAnnotationMigration(StrictModel):
    """Records an output-blind post-freeze migration of GT trace relationships."""

    migrated_at: str = Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
    method: Literal["isolated_gt_atomicity_review_v2"]
    model_outputs_used: Literal[False]
    session_outputs_used: Literal[False]


class GroundTruth(StrictModel):
    trace_annotation_version: Literal["1"] | None = None
    trace_annotation_migration: TraceAnnotationMigration | None = None
    requirement_label_origin: Literal["explicit_input", "code_derived"]
    requirement_points: list[RequirementLabel] = Field(min_length=1)
    mapping: list[MappingLabel] = Field(min_length=1)
    review_focus: list[FocusLabel] = Field(min_length=1, max_length=3)
    known_limitations: list[str] = Field(min_length=1)
    code_semantics: CodeSemanticsAnnotation = Field(default_factory=CodeSemanticsAnnotation)


class FreezeRecord(StrictModel):
    frozen_at: str = Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
    frozen_before_model_run: Literal[True]
    review_comments_used: Literal[False]
    generated_outputs_used: Literal[False]
    basis: list[
        Literal["pr_title", "pr_description", "github_issue", "design_doc", "initial_patch"]
    ] = Field(
        min_length=2
    )


class ShowcaseCase(StrictModel):
    schema_version: Literal[1]
    case_id: str = Field(pattern=r"^case-[0-9]{3}$")
    source: PublicSource
    input_level: Literal["L1", "L2", "L3"]
    size_bucket: Literal["small", "medium", "large"]
    scenario_tags: list[str] = Field(min_length=1)
    input: FrozenInput
    ground_truth: GroundTruth
    freeze: FreezeRecord

    @model_validator(mode="after")
    def require_auditable_l1_requirement_source(self) -> ShowcaseCase:
        if self.input_level != "L1":
            return self

        requirement = self.input.requirement
        if requirement.source_type == "pr_description":
            raise ValueError("L1 requirement source_type must not be pr_description")
        if requirement.source_url is None:
            raise ValueError("L1 requirement source_url is required")
        if requirement.source_type == "github_issue" and not re.fullmatch(
            GITHUB_ISSUE_URL_PATTERN, requirement.source_url
        ):
            raise ValueError("github_issue source_url must be a public GitHub Issue URL")
        if not requirement.source_content_verified:
            raise ValueError("L1 requirement source content must be manually verified")
        if requirement.source_type not in self.input.input_sources:
            raise ValueError("L1 requirement source_type must appear in input_sources")
        if requirement.source_type not in self.freeze.basis:
            raise ValueError("L1 requirement source_type must appear in freeze.basis")
        return self


class ManifestEntry(StrictModel):
    case_id: str = Field(pattern=r"^case-[0-9]{3}$")
    case_path: str = Field(pattern=r"^case-[0-9]{3}\.json$")
    case_sha256: str = Field(pattern=HASH_PATTERN)
    repo_url: str = Field(pattern=r"^https://github\.com/")
    pr_url: str = Field(pattern=r"^https://github\.com/.+/pull/[0-9]+$")
    base_sha: str = Field(pattern=SHA_PATTERN)
    head_sha: str = Field(pattern=SHA_PATTERN)
    license_spdx: str = Field(min_length=1)
    input_level: Literal["L1", "L2", "L3"]
    size_bucket: Literal["small", "medium", "large"]
    scenario_tags: list[str] = Field(min_length=1)


class DatasetValidationReport(StrictModel):
    case_count: int
    case_ids: list[str]
    distinct_repositories: int
    review_comments_in_inputs: Literal[0] = 0
    code_semantics_frozen_cases: int = Field(ge=0)
    code_semantics_pending_cases: int = Field(ge=0)


def load_validated_cases(manifest_path: Path) -> list[ShowcaseCase]:
    entries = _load_manifest_entries(manifest_path)
    cases: list[ShowcaseCase] = []
    for entry in entries:
        case_path = _resolve_case_path(manifest_path.parent, entry.case_path)
        try:
            raw_text = case_path.read_text(encoding="utf-8")
            raw_case = json.loads(raw_text)
        except (OSError, json.JSONDecodeError) as error:
            raise DatasetValidationError(f"{entry.case_id}: case file is invalid") from error
        if _contains_review_comment_data(raw_case):
            raise DatasetValidationError(
                f"{entry.case_id}: Review Comment data must not enter model input"
            )
        digest = hashlib.sha256(case_path.read_bytes()).hexdigest()
        if digest != entry.case_sha256:
            raise DatasetValidationError(f"{entry.case_id}: case SHA-256 mismatch")
        try:
            case = ShowcaseCase.model_validate(raw_case)
        except ValidationError as error:
            details = "; ".join(item["msg"] for item in error.errors())
            raise DatasetValidationError(
                f"{entry.case_id}: ground truth or case schema is invalid: {details}"
            ) from error
        _validate_case(entry, case)
        cases.append(case)
    if len(cases) == 2 and cases[0].scenario_tags == cases[1].scenario_tags:
        raise DatasetValidationError("showcase cases must cover different scenarios")
    return cases


def validate_manifest(manifest_path: Path) -> DatasetValidationReport:
    cases = load_validated_cases(manifest_path)
    return DatasetValidationReport(
        case_count=len(cases),
        case_ids=[case.case_id for case in cases],
        distinct_repositories=len({case.source.repo_url for case in cases}),
        code_semantics_frozen_cases=sum(
            case.ground_truth.code_semantics.status == "blind_frozen" for case in cases
        ),
        code_semantics_pending_cases=sum(
            case.ground_truth.code_semantics.status == "pending_blind_annotation"
            for case in cases
        ),
    )


def _load_manifest_entries(manifest_path: Path) -> list[ManifestEntry]:
    try:
        raw_entries = [
            json.loads(line)
            for line in manifest_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        entries = [ManifestEntry.model_validate(item) for item in raw_entries]
    except (OSError, json.JSONDecodeError, ValidationError) as error:
        raise DatasetValidationError("manifest is invalid") from error
    if not entries:
        raise DatasetValidationError("manifest must contain at least one case")
    if len({item.case_id for item in entries}) != len(entries):
        raise DatasetValidationError("manifest case IDs must be unique")
    return entries


def _resolve_case_path(root: Path, relative_path: str) -> Path:
    candidate = (root / relative_path).resolve(strict=True)
    try:
        candidate.relative_to(root.resolve(strict=True))
    except ValueError as error:
        raise DatasetValidationError("case path escapes the manifest directory") from error
    return candidate


def _contains_review_comment_data(value: object) -> bool:
    if isinstance(value, dict):
        allowed_declarations = {"review_comments_included", "review_comments_used"}
        if any(
            "review_comment" in str(key).casefold()
            and str(key).casefold() not in allowed_declarations
            for key in value
        ):
            return True
        return any(_contains_review_comment_data(item) for item in value.values())
    if isinstance(value, list):
        return any(_contains_review_comment_data(item) for item in value)
    return False


def _validate_case(entry: ManifestEntry, case: ShowcaseCase) -> None:
    comparisons = {
        "case_id": (entry.case_id, case.case_id),
        "repo_url": (entry.repo_url, case.source.repo_url),
        "pr_url": (entry.pr_url, case.source.pr_url),
        "base_sha": (entry.base_sha, case.source.base_sha),
        "head_sha": (entry.head_sha, case.source.head_sha),
        "license_spdx": (entry.license_spdx, case.source.license.spdx_id),
        "input_level": (entry.input_level, case.input_level),
        "size_bucket": (entry.size_bucket, case.size_bucket),
        "scenario_tags": (entry.scenario_tags, case.scenario_tags),
    }
    for field, (manifest_value, case_value) in comparisons.items():
        if manifest_value != case_value:
            raise DatasetValidationError(f"{case.case_id}: manifest {field} mismatch")
    try:
        hunks = parse_unified_diff(case.input.patch)
    except DiffParseError as error:
        raise DatasetValidationError(f"{case.case_id}: initial patch is invalid") from error
    patch_paths = {hunk.file_path for hunk in hunks}
    requirement_ids = {item.evidence_id for item in case.ground_truth.requirement_points}
    mapping_ids = {item.evidence_id for item in case.ground_truth.mapping}
    for mapping in case.ground_truth.mapping:
        if mapping.line_end < mapping.line_start or mapping.file_path not in patch_paths:
            raise DatasetValidationError(f"{case.case_id}: mapping evidence is invalid")
        if not set(mapping.requirement_evidence_ids) <= requirement_ids:
            raise DatasetValidationError(
                f"{case.case_id}: mapping requirement evidence is invalid"
            )
    allowed_focus_ids = requirement_ids | mapping_ids
    for focus in case.ground_truth.review_focus:
        cited = set(focus.evidence_ids)
        if not cited <= allowed_focus_ids:
            raise DatasetValidationError(f"{case.case_id}: focus cites unknown evidence")
        if not cited & requirement_ids or not cited & mapping_ids:
            raise DatasetValidationError(
                f"{case.case_id}: focus requires requirement and code evidence"
            )
    _validate_trace_relationships(case, requirement_ids, mapping_ids)
    _validate_code_semantics_labels(case, hunks)


def _validate_trace_relationships(
    case: ShowcaseCase, requirement_ids: set[str], mapping_ids: set[str]
) -> None:
    if case.ground_truth.trace_annotation_version is None:
        return

    if case.ground_truth.trace_annotation_migration is None:
        raise DatasetValidationError(
            f"{case.case_id}: trace-annotated requirements require an output-blind migration record"
        )

    if any(
        requirement.atomicity != "atomic"
        for requirement in case.ground_truth.requirement_points
    ):
        raise DatasetValidationError(
            f"{case.case_id}: trace-annotated requirements must be independently atomic"
        )

    focus_ids = [focus.evidence_id for focus in case.ground_truth.review_focus]
    if any(focus_id is None for focus_id in focus_ids):
        raise DatasetValidationError(
            f"{case.case_id}: trace-annotated focus requires a stable GT-FOCUS evidence_id"
        )
    if len(focus_ids) != len(set(focus_ids)):
        raise DatasetValidationError(f"{case.case_id}: trace focus evidence_id must be unique")
    if len(requirement_ids) != len(case.ground_truth.requirement_points):
        raise DatasetValidationError(f"{case.case_id}: trace requirement evidence_id must be unique")
    if len(mapping_ids) != len(case.ground_truth.mapping):
        raise DatasetValidationError(f"{case.case_id}: trace mapping evidence_id must be unique")

    mapped_requirement_ids = {
        requirement_id
        for mapping in case.ground_truth.mapping
        for requirement_id in mapping.requirement_evidence_ids
    }
    focused_requirement_ids = {
        evidence_id
        for focus in case.ground_truth.review_focus
        for evidence_id in focus.evidence_ids
        if evidence_id in requirement_ids
    }
    if mapped_requirement_ids != requirement_ids or focused_requirement_ids != requirement_ids:
        raise DatasetValidationError(
            f"{case.case_id}: every requirement must reach mapping and focus"
        )

    mappings_by_id = {mapping.evidence_id: mapping for mapping in case.ground_truth.mapping}
    for focus in case.ground_truth.review_focus:
        cited_requirement_ids = set(focus.evidence_ids) & requirement_ids
        cited_mapping_ids = set(focus.evidence_ids) & mapping_ids
        supported_requirement_ids = {
            requirement_id
            for mapping_id in cited_mapping_ids
            for requirement_id in mappings_by_id[mapping_id].requirement_evidence_ids
        }
        if not cited_requirement_ids <= supported_requirement_ids:
            raise DatasetValidationError(
                f"{case.case_id}: focus trace relationship is inconsistent"
            )


def _validate_code_semantics_labels(case: ShowcaseCase, hunks: list) -> None:
    annotation = case.ground_truth.code_semantics
    if annotation.status != "blind_frozen":
        return
    for constraint in annotation.constraints:
        if constraint.line_end < constraint.line_start:
            raise DatasetValidationError(f"{case.case_id}: code semantics line range is invalid")
        if not any(
            hunk.file_path == constraint.file_path
            and hunk.new_start <= constraint.line_start <= constraint.line_end
            and constraint.line_end <= hunk.new_start + max(1, hunk.new_count) - 1
            for hunk in hunks
        ):
            raise DatasetValidationError(
                f"{case.case_id}: code semantics label must cite a changed Diff range"
            )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    print(validate_manifest(args.manifest).model_dump_json(indent=2))
    return 0
