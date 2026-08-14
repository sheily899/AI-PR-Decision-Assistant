from __future__ import annotations

import hashlib
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any, Literal

from pydantic import Field

from pr_decision.diff_parser import ParsedHunk, parse_unified_diff
from pr_decision.diff_selector import select_hunks
from pr_decision.model_provider import ModelProvider
from pr_decision.models import Claim, CodeEvidence, MappingResult, RequirementSet, StrictModel
from pr_decision.tool_loop import RegisteredTool, ToolLoop, ToolLoopMetrics, ToolPreflightError
from pr_decision.tool_trace import TraceEvent
from pr_decision.tools.control_nearby import NEARBY_CONTROL_CONTRACT, NearbyControlTool
from pr_decision.tools.python_callers import FIND_CALLERS_CONTRACT, PythonCallersTool

PROMPT_PATH = Path(__file__).resolve().parents[1] / "prompts" / "change_mapper.md"


class InvalidMappingOutputError(RuntimeError):
    """Raised when a completed Change Mapper result violates its output contract."""


class MappingFinalOutput(StrictModel):
    claims: list[Claim] = Field(min_length=1)
    coverage_status: Literal["covered", "uncovered", "not_assessable"]


class ChangeMappingResult(StrictModel):
    status: Literal["completed", "degraded"]
    mapping: MappingResult | None = None
    limitations: list[str] = Field(default_factory=list)
    trace: list[TraceEvent]
    metrics: ToolLoopMetrics


class ChangeMapper:
    def __init__(self, *, provider: ModelProvider, repo_root: Path | None = None) -> None:
        self._provider = provider
        self._repo_root = repo_root

    def run(
        self,
        *,
        requirements: RequirementSet,
        patch: str,
        input_level: Literal["L1", "L2", "L3"],
        max_tokens: int,
    ) -> ChangeMappingResult:
        selection = select_hunks(
            parse_unified_diff(patch),
            requirements,
            max_tokens=max_tokens,
        )
        if not selection.selected_hunks:
            return ChangeMappingResult(
                status="degraded",
                limitations=["No Diff hunk fit within the selection budget."],
                trace=[],
                metrics=ToolLoopMetrics(
                    structured_action_attempts=0,
                    schema_validation_failures=0,
                    schema_validation_failure_rate=0.0,
                    repair_retries=0,
                    repair_retry_rate=0.0,
                    tool_calls=0,
                ),
            )

        diff_evidence = _build_evidence(selection.selected_hunks)
        repo_evidence: list[CodeEvidence] = []
        tool_limitations: list[str] = []
        tools = self._tools(
            repo_evidence,
            tool_limitations,
            [
                (evidence.evidence_id, hunk.excerpt)
                for evidence, hunk in zip(diff_evidence, selection.selected_hunks, strict=True)
            ],
        )

        def validate_final(payload: dict[str, Any]) -> dict[str, Any]:
            output = MappingFinalOutput.model_validate(payload)
            _validate_mapping_contract(
                output,
                input_level,
                requirements,
                [*diff_evidence, *repo_evidence],
            )
            return output.model_dump(mode="json")

        loop_result = ToolLoop(
            provider=self._provider,
            tools=tools,
            max_tool_calls=3 if tools else 0,
        ).run(
            {
                "system_prompt": PROMPT_PATH.read_text(encoding="utf-8"),
                "input_level": input_level,
                "requirements": requirements.model_dump(mode="json"),
                "selected_hunks": [
                    {
                        "evidence_id": item.evidence_id,
                        "file_path": item.file_path,
                        "line_start": item.line_start,
                        "line_end": item.line_end,
                        "evidence_kind": _classify_evidence_kind(
                            item.file_path, hunk.excerpt
                        ),
                        "excerpt": hunk.excerpt,
                    }
                    for item, hunk in zip(diff_evidence, selection.selected_hunks, strict=True)
                ],
                "omitted_files": selection.omitted_files,
                "registered_tools": sorted(tools),
            },
            final_validator=validate_final,
        )
        if loop_result.status == "degraded":
            return ChangeMappingResult(
                status="degraded",
                limitations=_unique(
                    [
                        *tool_limitations,
                        loop_result.limitation or "Change mapping was limited.",
                    ]
                ),
                trace=loop_result.trace,
                metrics=loop_result.metrics,
            )

        evidence = [*diff_evidence, *repo_evidence]
        output = MappingFinalOutput.model_validate(loop_result.final_result)

        return ChangeMappingResult(
            status="completed",
            mapping=MappingResult(
                claims=output.claims,
                evidence=evidence,
                coverage_status=output.coverage_status,
                omitted_files=selection.omitted_files,
            ),
            limitations=_unique(tool_limitations),
            trace=loop_result.trace,
            metrics=loop_result.metrics,
        )

    def _tools(
        self,
        evidence: list[CodeEvidence],
        limitations: list[str],
        selected_hunks: list[tuple[str, str]],
    ) -> dict[str, RegisteredTool]:
        if self._repo_root is None:
            return {}
        return {
            "find_callers": RegisteredTool(
                handler=_recording_tool(
                    PythonCallersTool(self._repo_root), evidence, limitations
                ),
                contract=FIND_CALLERS_CONTRACT,
                preflight=_symbol_must_appear_in_selected_hunks(selected_hunks),
            ),
            "check_control_nearby": RegisteredTool(
                handler=_recording_tool(
                    NearbyControlTool(self._repo_root), evidence, limitations
                ),
                contract=NEARBY_CONTROL_CONTRACT,
            ),
        }


def _build_evidence(hunks: list[ParsedHunk]) -> list[CodeEvidence]:
    evidence: list[CodeEvidence] = []
    for index, hunk in enumerate(hunks, start=1):
        line_start = max(1, hunk.new_start)
        line_end = max(line_start, line_start + max(1, hunk.new_count) - 1)
        digest = hashlib.sha256(hunk.excerpt.encode("utf-8")).hexdigest()
        evidence.append(
            CodeEvidence(
                evidence_id=f"EV-HUNK-{index:03d}",
                file_path=hunk.file_path,
                line_start=line_start,
                line_end=line_end,
                source="diff",
                excerpt_hash=f"sha256:{digest}",
            )
        )
    return evidence


def _classify_evidence_kind(file_path: str, excerpt: str) -> str:
    normalized_path = file_path.casefold()
    normalized_excerpt = excerpt.casefold()
    if normalized_path.endswith((".md", ".rst", ".txt")):
        return "weak_context"
    if (
        "/test" in normalized_path
        or "/tests" in normalized_path
        or normalized_path.startswith("test_")
        or "test_" in normalized_path
        or "_test.py" in normalized_path
        or "assert " in normalized_excerpt
        or "pytest" in normalized_excerpt
    ):
        return "test"
    if normalized_path.endswith(".py") and any(
        token in normalized_excerpt
        for token in (
            "def ",
            "class ",
            "return ",
            "raise ",
            "if ",
            "elif ",
            "validate",
            "resolver",
            "calculate",
        )
    ):
        return "implementation"
    if normalized_path.endswith((".graphql", ".schema", ".json", ".yaml", ".yml")):
        return "schema_or_api"
    return "unknown"


def _validate_mapping_contract(
    output: MappingFinalOutput,
    input_level: Literal["L1", "L2", "L3"],
    requirements: RequirementSet,
    evidence: list[CodeEvidence],
) -> None:
    if input_level == "L3" and output.coverage_status != "not_assessable":
        raise ValueError("L3 mapping must use not_assessable")
    allowed_ids = {
        *(item.evidence_id for item in evidence),
        *(evidence_id for claim in requirements.claims for evidence_id in claim.evidence_ids),
    }
    code_evidence_ids = {item.evidence_id for item in evidence}
    for claim in output.claims:
        unknown_ids = set(claim.evidence_ids) - allowed_ids
        if unknown_ids:
            raise ValueError(
                "mapping claim cites unknown evidence: " + ", ".join(sorted(unknown_ids))
            )
        if not set(claim.evidence_ids) & code_evidence_ids:
            raise ValueError("mapping claim requires Diff evidence")


def _recording_tool(
    tool: Callable[[dict[str, Any]], dict[str, Any]],
    evidence: list[CodeEvidence],
    limitations: list[str],
) -> Callable[[dict[str, Any]], dict[str, Any]]:
    def invoke(arguments: dict[str, Any]) -> dict[str, Any]:
        result = tool(arguments)
        for raw_evidence in result.get("evidence", []):
            item = CodeEvidence.model_validate(raw_evidence)
            if item.evidence_id not in {existing.evidence_id for existing in evidence}:
                evidence.append(item)
        limitations.extend(str(item) for item in result.get("limitations", []))
        return result

    return invoke


def _symbol_must_appear_in_selected_hunks(
    selected_hunks: list[tuple[str, str]],
) -> Callable[[dict[str, Any]], None]:
    evidence_ids = [evidence_id for evidence_id, _ in selected_hunks]

    def validate(arguments: dict[str, Any]) -> None:
        symbol = str(arguments["symbol"])
        pattern = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(symbol)}(?![A-Za-z0-9_])")
        if any(pattern.search(excerpt) for _, excerpt in selected_hunks):
            return
        raise ToolPreflightError(
            f"The proposed symbol `{symbol}` was not found in selected Diff evidence "
            f"({', '.join(evidence_ids)}). Use only a bare function, method, or class name "
            "that appears in the selected Diff evidence."
        )

    return validate


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))
