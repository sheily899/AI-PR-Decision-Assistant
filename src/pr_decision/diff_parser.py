from __future__ import annotations

import re
from pathlib import PurePosixPath

from pydantic import Field

from pr_decision.models import StrictModel

HUNK_HEADER = re.compile(
    r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@(?P<section>.*)$"
)
MAX_PATCH_BYTES = 1_000_000


class DiffParseError(ValueError):
    """Raised when untrusted patch text is not a bounded unified diff."""


class ParsedHunk(StrictModel):
    index: int = Field(ge=0)
    file_path: str = Field(min_length=1)
    old_start: int = Field(ge=0)
    old_count: int = Field(ge=0)
    new_start: int = Field(ge=0)
    new_count: int = Field(ge=0)
    section: str
    lines: list[str] = Field(min_length=1)

    @property
    def excerpt(self) -> str:
        return "\n".join(self.lines)


def parse_unified_diff(
    patch: str,
    *,
    max_patch_bytes: int = MAX_PATCH_BYTES,
) -> list[ParsedHunk]:
    if not isinstance(patch, str) or not patch.strip():
        raise DiffParseError("patch must be non-empty text")
    if len(patch.encode("utf-8")) > max_patch_bytes:
        raise DiffParseError("patch exceeds the parser byte limit")
    if "\x00" in patch:
        raise DiffParseError("patch contains a NUL byte")

    hunks: list[ParsedHunk] = []
    current_file: str | None = None
    current_header: re.Match[str] | None = None
    current_lines: list[str] = []

    def flush() -> None:
        nonlocal current_header, current_lines
        if current_header is None:
            return
        if current_file is None:
            raise DiffParseError("hunk appears before a target file")
        hunks.append(
            ParsedHunk(
                index=len(hunks),
                file_path=current_file,
                old_start=int(current_header.group(1)),
                old_count=int(current_header.group(2) or "1"),
                new_start=int(current_header.group(3)),
                new_count=int(current_header.group(4) or "1"),
                section=current_header.group("section").strip(),
                lines=current_lines,
            )
        )
        current_header = None
        current_lines = []

    for line in patch.splitlines():
        if line.startswith("diff --git "):
            flush()
            current_file = None
            continue
        if line.startswith("--- a/"):
            # A deleted file has no `+++ b/...` target. Keep its safe old path
            # so the deletion hunk remains a valid, attributable Diff record.
            current_file = _safe_patch_path(line[6:])
            continue
        if line.startswith("+++ b/"):
            current_file = _safe_patch_path(line[6:])
            continue
        header = HUNK_HEADER.match(line)
        if header:
            flush()
            current_header = header
            current_lines = [line]
            continue
        if current_header is not None:
            current_lines.append(line)

    flush()
    if not hunks:
        raise DiffParseError("patch contains no parseable hunks")
    return hunks


def _safe_patch_path(raw_path: str) -> str:
    path = PurePosixPath(raw_path)
    if path.is_absolute() or not raw_path or ".." in path.parts:
        raise DiffParseError("patch target path is not a safe relative path")
    return path.as_posix()
