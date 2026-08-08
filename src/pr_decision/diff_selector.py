from __future__ import annotations

import re

from pydantic import Field

from pr_decision.diff_parser import ParsedHunk
from pr_decision.models import RequirementSet, StrictModel

TERM_PATTERN = re.compile(r"[A-Za-z_][A-Za-z0-9_]{2,}")
SENSITIVE_PATH_TERMS = ("auth", "payment", "permission", "security", "billing")


class DiffSelection(StrictModel):
    selected_hunks: list[ParsedHunk]
    omitted_files: list[str] = Field(default_factory=list)
    estimated_tokens: int = Field(ge=0)


def select_hunks(
    hunks: list[ParsedHunk],
    requirements: RequirementSet,
    *,
    max_tokens: int,
) -> DiffSelection:
    if max_tokens < 1:
        raise ValueError("max_tokens must be positive")
    requirement_terms = {
        term.casefold()
        for claim in requirements.claims
        for term in TERM_PATTERN.findall(claim.value)
    }
    ranked = sorted(
        hunks,
        key=lambda hunk: (-_score(hunk, requirement_terms), hunk.index),
    )
    selected: list[ParsedHunk] = []
    omitted: list[str] = []
    used_tokens = 0
    for hunk in ranked:
        hunk_tokens = estimate_tokens(hunk.excerpt)
        if used_tokens + hunk_tokens <= max_tokens:
            selected.append(hunk)
            used_tokens += hunk_tokens
        elif hunk.file_path not in omitted:
            omitted.append(hunk.file_path)
    selected.sort(key=lambda hunk: hunk.index)
    return DiffSelection(
        selected_hunks=selected,
        omitted_files=omitted,
        estimated_tokens=used_tokens,
    )


def estimate_tokens(text: str) -> int:
    """Return a deterministic, dependency-free approximation for context budgeting."""
    return max(1, (len(text.encode("utf-8")) + 3) // 4)


def _score(hunk: ParsedHunk, requirement_terms: set[str]) -> int:
    searchable = f"{hunk.file_path} {hunk.section} {hunk.excerpt}".casefold()
    overlap = sum(term in searchable for term in requirement_terms)
    source_signal = 2 if hunk.file_path.endswith(".py") else 0
    sensitive_signal = 2 if any(term in searchable for term in SENSITIVE_PATH_TERMS) else 0
    return overlap * 10 + source_signal + sensitive_signal
