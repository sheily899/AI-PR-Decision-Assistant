from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Literal

from pydantic import Field

from pr_decision.diff_parser import ParsedHunk, parse_unified_diff
from pr_decision.model_provider import ModelProvider
from pr_decision.models import CodeDerivedConstraint, CodeEvidence, MappingResult, StrictModel
from pr_decision.tool_loop import ToolLoop, ToolLoopMetrics
from pr_decision.tool_trace import TraceEvent

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "code_semantics.md"


class CodeDerivedConstraintOutput(StrictModel):
    constraints: list[CodeDerivedConstraint] = Field(default_factory=list)


class CodeSemanticResult(StrictModel):
    status: Literal["completed", "degraded"]
    constraints: list[CodeDerivedConstraint] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    trace: list[TraceEvent] = Field(default_factory=list)
    metrics: ToolLoopMetrics


class CodeSemanticReconciler:
    """Experimental, standalone reconciliation of mapped code behavior."""

    def __init__(self, *, provider: ModelProvider) -> None:
        self._loop = ToolLoop(provider=provider, tools={}, max_tool_calls=0)

    def run(self, *, mapping: MappingResult, patch: str) -> CodeSemanticResult:
        claimed_hunks = _claimed_diff_hunks(mapping, patch)
        if not claimed_hunks:
            return CodeSemanticResult(
                status="completed",
                limitations=["No mapping-claimed Diff hunk was available for semantic reconciliation."],
                metrics=_empty_metrics(),
            )

        allowed_ids = {hunk["evidence_id"] for hunk in claimed_hunks}

        def validate_final(payload: dict) -> dict:
            output = CodeDerivedConstraintOutput.model_validate(payload)
            for constraint in output.constraints:
                if constraint.statement.basis != "inferred":
                    raise ValueError("code-derived constraints must use inferred basis")
                if not set(constraint.statement.evidence_ids) <= allowed_ids:
                    raise ValueError("code-derived constraints may cite only claimed Diff evidence")
            return output.model_dump(mode="json")

        loop_result = self._loop.run(
            {
                "system_prompt": PROMPT_PATH.read_text(encoding="utf-8"),
                "claimed_diff_hunks": claimed_hunks,
            },
            final_validator=validate_final,
        )
        if loop_result.status == "degraded":
            return CodeSemanticResult(
                status="degraded",
                limitations=[loop_result.limitation or "Code semantic reconciliation was limited."],
                trace=loop_result.trace,
                metrics=loop_result.metrics,
            )
        output = CodeDerivedConstraintOutput.model_validate(loop_result.final_result)
        return CodeSemanticResult(
            status="completed",
            constraints=output.constraints,
            trace=loop_result.trace,
            metrics=loop_result.metrics,
        )


def _claimed_diff_hunks(mapping: MappingResult, patch: str) -> list[dict[str, str | int]]:
    cited_ids = {evidence_id for claim in mapping.claims for evidence_id in claim.evidence_ids}
    raw_hunks = parse_unified_diff(patch)
    resolved: list[dict[str, str | int]] = []
    for evidence in mapping.evidence:
        if evidence.source != "diff" or evidence.evidence_id not in cited_ids:
            continue
        hunk = next((item for item in raw_hunks if _matches_evidence(item, evidence)), None)
        if hunk is not None:
            resolved.append(
                {
                    "evidence_id": evidence.evidence_id,
                    "file_path": evidence.file_path,
                    "line_start": evidence.line_start,
                    "line_end": evidence.line_end,
                    "excerpt": hunk.excerpt,
                }
            )
    return resolved


def _matches_evidence(hunk: ParsedHunk, evidence: CodeEvidence) -> bool:
    digest = "sha256:" + hashlib.sha256(hunk.excerpt.encode("utf-8")).hexdigest()
    return (
        hunk.file_path == evidence.file_path
        and max(1, hunk.new_start) == evidence.line_start
        and max(1, hunk.new_start + max(1, hunk.new_count) - 1) == evidence.line_end
        and digest == evidence.excerpt_hash
    )


def _empty_metrics() -> ToolLoopMetrics:
    return ToolLoopMetrics(
        structured_action_attempts=0,
        schema_validation_failures=0,
        schema_validation_failure_rate=0.0,
        repair_retries=0,
        repair_retry_rate=0.0,
        tool_calls=0,
    )
