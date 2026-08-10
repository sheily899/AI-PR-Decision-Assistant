from __future__ import annotations

import ast
import hashlib
from pathlib import Path
from typing import Any, Literal

from pydantic import Field, ValidationError

from pr_decision.models import CodeEvidence, StrictModel
from pr_decision.path_guard import PathGuard, PathPolicyError
from pr_decision.tool_loop import ToolArgumentContract

CONTROL_TERMS = {
    "authorization": ("authorize", "authenticated", "authentication", "auth"),
    "permission": ("permission", "role", "admin", "allowed"),
    "state": ("state", "status", "transition"),
    "idempotency": ("idempotent", "idempotency", "dedup"),
    "transaction": ("transaction", "atomic", "commit", "rollback"),
}


class NearbyControlArgs(StrictModel):
    file_path: str = Field(min_length=1)
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    window: int = Field(default=5, ge=0, le=50)


NEARBY_CONTROL_CONTRACT = ToolArgumentContract(
    schema=NearbyControlArgs,
    usage=(
        "Use `file_path` for a Python file from selected Diff evidence, and integer `line_start` "
        "and `line_end` from that evidence. `window` is optional (0-50). Do not use `path`, "
        "symbol`, evidence IDs, or requirement text in place of file and line fields."
    ),
    correct_example={
        "file_path": "aiohttp/web_urldispatcher.py",
        "line_start": 573,
        "line_end": 586,
        "window": 5,
    },
    incorrect_examples=[
        {
            "arguments": {"path": "aiohttp/web_urldispatcher.py", "symbol": "url_for"},
            "why": "uses unsupported fields and omits line bounds",
        },
        {
            "arguments": {"file_path": "aiohttp/web_urldispatcher.py"},
            "why": "omits required line_start and line_end",
        },
    ],
)


class ControlObservation(StrictModel):
    category: Literal["authorization", "permission", "state", "idempotency", "transaction"]
    status: Literal["present", "absent_in_window", "unknown"]
    line_numbers: list[int] = Field(default_factory=list)


class NearbyControlTool:
    def __init__(self, repo_root: Path) -> None:
        self._guard = PathGuard(repo_root)

    def __call__(self, arguments: dict[str, Any]) -> dict[str, Any]:
        try:
            request = NearbyControlArgs.model_validate(arguments)
            if request.line_end < request.line_start:
                raise ValueError("invalid line range")
            path = self._guard.resolve_python_file(request.file_path)
            source = path.read_text(encoding="utf-8")
        except PathPolicyError:
            return _unknown_result("path_policy_rejected")
        except (ValidationError, ValueError, OSError, UnicodeError) as error:
            return _unknown_result(type(error).__name__)

        lines = source.splitlines()
        if request.line_start > len(lines):
            return _unknown_result("line_range_outside_file")
        start = max(1, request.line_start - request.window)
        end = min(len(lines), request.line_end + request.window)
        excerpt_lines = lines[start - 1 : end]
        excerpt = "\n".join(excerpt_lines)
        try:
            ast.parse(source, filename=request.file_path)
        except SyntaxError:
            return _unknown_result("python_parse_failed")

        observations = []
        lowered_lines = [line.casefold() for line in excerpt_lines]
        for category, terms in CONTROL_TERMS.items():
            matches = [
                start + index
                for index, line in enumerate(lowered_lines)
                if any(term in line for term in terms)
            ]
            observations.append(
                ControlObservation(
                    category=category,
                    status="present" if matches else "absent_in_window",
                    line_numbers=matches,
                ).model_dump(mode="json")
            )
        digest = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
        locator = f"{request.file_path}:{start}:{end}:{excerpt}"
        evidence_id = hashlib.sha256(locator.encode("utf-8")).hexdigest()[:12]
        evidence = CodeEvidence(
            evidence_id=f"EV-REPO-{evidence_id}",
            file_path=request.file_path,
            line_start=start,
            line_end=max(start, end),
            source="repo_tool",
            excerpt_hash=f"sha256:{digest}",
        )
        return {
            "status": "completed",
            "observations": observations,
            "limitations": [
                "absent_in_window does not prove that a control is absent elsewhere."
            ],
            "evidence": [evidence.model_dump(mode="json")],
        }


def _unknown_result(reason: str) -> dict[str, Any]:
    return {
        "status": "degraded",
        "observations": [
            ControlObservation(category=category, status="unknown").model_dump(mode="json")
            for category in CONTROL_TERMS
        ],
        "limitations": [reason],
        "evidence": [],
    }
