from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

WINDOWS_DRIVE = re.compile(r"^[A-Za-z]:[/\\]")


class PathPolicyError(ValueError):
    """Raised when a requested path violates the read-only repository boundary."""


class PathGuard:
    def __init__(self, repo_root: Path) -> None:
        if repo_root.is_symlink():
            raise PathPolicyError("repository root must not be a symbolic link")
        try:
            resolved_root = repo_root.resolve(strict=True)
        except OSError as error:
            raise PathPolicyError("repository root is unavailable") from error
        if not resolved_root.is_dir():
            raise PathPolicyError("repository root must be a directory")
        self.root = resolved_root

    def resolve_python_file(self, relative_path: str) -> Path:
        normalized = relative_path.replace("\\", "/")
        path = PurePosixPath(normalized)
        if path.is_absolute() or WINDOWS_DRIVE.match(relative_path):
            raise PathPolicyError("absolute paths are outside the repository boundary")
        if not normalized or ".." in path.parts:
            raise PathPolicyError("path traversal is outside the repository boundary")
        if path.suffix.casefold() != ".py":
            raise PathPolicyError("only Python source files are allowed")

        candidate = self.root
        for part in path.parts:
            candidate = candidate / part
            if candidate.is_symlink():
                raise PathPolicyError("symbolic link paths are not allowed")
        try:
            resolved = candidate.resolve(strict=True)
            resolved.relative_to(self.root)
        except (OSError, ValueError) as error:
            raise PathPolicyError("path is unavailable or outside the repository root") from error
        if not resolved.is_file():
            raise PathPolicyError("path must reference a regular file")
        return resolved
