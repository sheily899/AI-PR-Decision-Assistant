from __future__ import annotations

import ast
import hashlib
import os
from pathlib import Path
from typing import Any

from pydantic import Field, ValidationError

from pr_decision.models import CodeEvidence, StrictModel
from pr_decision.path_guard import PathGuard, PathPolicyError
from pr_decision.tool_loop import ToolArgumentContract

MAX_FILES = 200
MAX_FILE_BYTES = 250_000


class FindCallersArgs(StrictModel):
    symbol: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")


FIND_CALLERS_CONTRACT = ToolArgumentContract(
    schema=FindCallersArgs,
    usage=(
        "`symbol` must be one bare Python function, method, or class identifier taken "
        "directly from known evidence; do not include a class/module prefix, dot, parentheses, "
        "signature, or multiple names."
    ),
    correct_example={"symbol": "url_for"},
    incorrect_examples=[
        {
            "arguments": {"symbol": "StaticResource.url_for"},
            "why": "class/module prefixes are not accepted",
        },
        {
            "arguments": {"symbol": "url_for()"},
            "why": "call expressions are not accepted",
        },
    ],
)


class _CallVisitor(ast.NodeVisitor):
    def __init__(self, symbol: str, source: str) -> None:
        self.symbol = symbol
        self.source = source
        self.scope: list[str] = []
        self.matches: list[dict[str, Any]] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Call(self, node: ast.Call) -> None:
        called_symbol = None
        if isinstance(node.func, ast.Name):
            called_symbol = node.func.id
        elif isinstance(node.func, ast.Attribute):
            called_symbol = node.func.attr
        if called_symbol == self.symbol:
            self.matches.append(
                {
                    "line_start": node.lineno,
                    "line_end": getattr(node, "end_lineno", node.lineno),
                    "caller_symbol": self.scope[-1] if self.scope else "<module>",
                    "expression": ast.get_source_segment(self.source, node) or self.symbol,
                    "certainty": "possible_caller",
                }
            )
        self.generic_visit(node)


class PythonCallersTool:
    def __init__(self, repo_root: Path) -> None:
        self._guard = PathGuard(repo_root)

    def __call__(self, arguments: dict[str, Any]) -> dict[str, Any]:
        try:
            symbol = FindCallersArgs.model_validate(arguments).symbol
        except ValidationError as error:
            return _degraded(_argument_error(error))

        callers: list[dict[str, Any]] = []
        evidence: list[dict[str, Any]] = []
        limitations: list[str] = [
            "Static Python AST observations are possible callers, not a complete runtime call graph."
        ]
        considered = 0
        stopped_at_limit = False
        for directory, names, files in os.walk(self._guard.root, followlinks=False):
            directory_path = Path(directory)
            names[:] = sorted(
                name for name in names if not (directory_path / name).is_symlink()
            )
            for name in sorted(files):
                if not name.endswith(".py"):
                    continue
                if considered >= MAX_FILES:
                    stopped_at_limit = True
                    break
                considered += 1
                relative_path = (directory_path / name).relative_to(self._guard.root).as_posix()
                try:
                    path = self._guard.resolve_python_file(relative_path)
                    if path.stat().st_size > MAX_FILE_BYTES:
                        limitations.append(f"Skipped oversized Python file: {relative_path}")
                        continue
                    source = path.read_text(encoding="utf-8")
                    tree = ast.parse(source, filename=relative_path)
                except (OSError, UnicodeError, SyntaxError, PathPolicyError):
                    limitations.append(f"Could not safely parse Python file: {relative_path}")
                    continue
                visitor = _CallVisitor(symbol, source)
                visitor.visit(tree)
                for match in visitor.matches:
                    caller = {"file_path": relative_path, **match}
                    callers.append(caller)
                    evidence.append(_evidence(relative_path, match))
            if stopped_at_limit:
                break
        if stopped_at_limit:
            limitations.append(f"Stopped after the bounded limit of {MAX_FILES} Python files.")
        callers.sort(key=lambda item: (item["file_path"], item["line_start"], item["expression"]))
        evidence.sort(key=lambda item: item["evidence_id"])
        return {
            "status": "completed",
            "callers": callers,
            "limitations": limitations,
            "evidence": evidence,
        }


def _evidence(file_path: str, match: dict[str, Any]) -> dict[str, Any]:
    excerpt = match["expression"]
    digest = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
    locator = f"{file_path}:{match['line_start']}:{excerpt}"
    evidence_id = hashlib.sha256(locator.encode("utf-8")).hexdigest()[:12]
    return CodeEvidence(
        evidence_id=f"EV-REPO-{evidence_id}",
        file_path=file_path,
        line_start=match["line_start"],
        line_end=match["line_end"],
        source="repo_tool",
        excerpt_hash=f"sha256:{digest}",
    ).model_dump(mode="json")


def _argument_error(error: ValidationError) -> str:
    error_types = {item["type"] for item in error.errors()}
    if "missing" in error_types:
        return "missing_symbol"
    if "extra_forbidden" in error_types:
        return "unexpected_arguments"
    if "string_type" in error_types:
        return "invalid_symbol_type"
    return "invalid_symbol_format"


def _degraded(reason: str) -> dict[str, Any]:
    return {
        "status": "degraded",
        "callers": [],
        "limitations": [reason],
        "evidence": [],
    }
