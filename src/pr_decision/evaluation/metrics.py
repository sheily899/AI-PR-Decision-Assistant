from __future__ import annotations

import re

from pydantic import Field

from pr_decision.diff_parser import ParsedHunk, parse_unified_diff
from pr_decision.models import StrictModel

TOKEN = re.compile(r"[A-Za-z][A-Za-z0-9_]+")
STOPWORDS = {"a", "an", "and", "for", "in", "is", "of", "on", "or", "the", "to", "with"}


class EvidenceCandidate(StrictModel):
    evidence_id: str = Field(min_length=1)
    file_path: str = Field(min_length=1)
    line_start: int = Field(ge=1)


class EvidenceAudit(StrictModel):
    evidence_id: str
    valid: bool
    reason: str


class MetricValues(StrictModel):
    requirement_recall: float = Field(ge=0, le=1)
    mapping_precision: float = Field(ge=0, le=1)
    focus_recall_at_3: float = Field(ge=0, le=1)
    evidence_validity: float = Field(ge=0, le=1)
    unsupported_claim_rate: float = Field(ge=0, le=1)
    search_space_reduction: float = Field(ge=0, le=1)


def tokens(text: str) -> set[str]:
    return {item.casefold() for item in TOKEN.findall(text)} - STOPWORDS


def lexical_recall(reference: str, candidate: str) -> float:
    expected = tokens(reference)
    if not expected:
        return 1.0
    return len(expected & tokens(candidate)) / len(expected)


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def audit_evidence(patch: str, evidence: list[EvidenceCandidate]) -> list[EvidenceAudit]:
    hunks = parse_unified_diff(patch)
    paths = {hunk.file_path for hunk in hunks}
    audits: list[EvidenceAudit] = []
    for item in evidence:
        if item.file_path not in paths:
            audits.append(
                EvidenceAudit(evidence_id=item.evidence_id, valid=False, reason="unknown_file")
            )
            continue
        in_hunk = any(
            hunk.file_path == item.file_path
            and hunk.new_start <= item.line_start <= _hunk_end(hunk)
            for hunk in hunks
        )
        audits.append(
            EvidenceAudit(
                evidence_id=item.evidence_id,
                valid=in_hunk,
                reason="valid" if in_hunk else "line_outside_diff_hunk",
            )
        )
    return audits


def _hunk_end(hunk: ParsedHunk) -> int:
    return hunk.new_start + max(hunk.new_count, 1) - 1
