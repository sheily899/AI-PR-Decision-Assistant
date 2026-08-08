from __future__ import annotations

import re

from pydantic import ValidationError

from pr_decision.diff_parser import DiffParseError, parse_unified_diff
from pr_decision.models import (
    ContextInput,
    DegradedContext,
    RequirementSource,
    ResolvedContext,
    SourceConflict,
)

FORMAL_SOURCE_KINDS = {"prd", "jira", "tapd", "feishu", "github_issue"}
DETAIL_SOURCE_KINDS = {"pr_description", "commit_message"}
ENGLISH_DETAIL_MARKERS = re.compile(
    r"\b(acceptance|constraint|given|when|then|must|shall|should|required)\b",
    re.IGNORECASE,
)
CHINESE_DETAIL_MARKERS = ("验收", "约束", "必须", "应当", "需要", "给定", "前提", "预期")


class InvalidContextStateError(RuntimeError):
    """Raised for malformed internal Context Resolver state."""


class ContextResolver:
    def resolve(
        self,
        context: ContextInput | dict,
    ) -> ResolvedContext | DegradedContext:
        if not isinstance(context, ContextInput):
            try:
                context = ContextInput.model_validate(context)
            except ValidationError as error:
                raise InvalidContextStateError(
                    "Context Resolver received malformed internal state"
                ) from error

        _validate_conflict_references(context.sources, context.conflicts)
        try:
            parse_unified_diff(context.patch)
        except DiffParseError as error:
            return DegradedContext(
                sources=context.sources,
                conflicts=context.conflicts,
                missing_information=[f"A valid unified Diff is required: {error}"],
                safe_recommendations=[
                    "Provide a parseable unified Diff before requesting business judgment.",
                    "Do not infer coverage, risk, or Reviewer Focus from incomplete input.",
                ],
            )

        unresolved = [conflict for conflict in context.conflicts if not conflict.resolvable]
        if unresolved:
            return DegradedContext(
                sources=context.sources,
                conflicts=context.conflicts,
                missing_information=[
                    f"Unresolved source conflict {item.conflict_id}: {item.description}"
                    for item in unresolved
                ],
                safe_recommendations=[
                    "Clarify the conflicting sources without silently choosing one as fact."
                ],
            )

        level = _classify_level(context.sources)
        return ResolvedContext(
            input_level=level,
            sources=context.sources,
            conflicts=context.conflicts,
            capabilities=_capabilities(level),
        )


def _classify_level(sources: list[RequirementSource]) -> str:
    if any(source.kind in FORMAL_SOURCE_KINDS for source in sources):
        return "L1"
    if any(_is_detailed(source) for source in sources):
        return "L2"
    return "L3"


def _is_detailed(source: RequirementSource) -> bool:
    if source.kind not in DETAIL_SOURCE_KINDS or not source.body.strip():
        return False
    if source.acceptance_criteria or source.constraints:
        return True
    return bool(ENGLISH_DETAIL_MARKERS.search(source.body)) or any(
        marker in source.body for marker in CHINESE_DETAIL_MARKERS
    )


def _capabilities(level: str) -> list[str]:
    if level == "L1":
        return [
            "interpret_requirements",
            "assess_requirement_coverage",
            "synthesize_review_focus",
        ]
    if level == "L2":
        return [
            "infer_requirements",
            "assess_requirement_coverage",
            "synthesize_review_focus",
        ]
    return ["summarize_changes", "synthesize_review_focus"]


def _validate_conflict_references(
    sources: list[RequirementSource],
    conflicts: list[SourceConflict],
) -> None:
    source_ids = [source.source_id for source in sources]
    if len(source_ids) != len(set(source_ids)):
        raise InvalidContextStateError("Context sources contain duplicate source_id values")
    known_ids = set(source_ids)
    for conflict in conflicts:
        if len(set(conflict.source_ids)) != 2 or not set(conflict.source_ids) <= known_ids:
            raise InvalidContextStateError(
                f"Conflict {conflict.conflict_id} references invalid sources"
            )
