from __future__ import annotations

import os
import stat
import subprocess
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory


class RepositorySnapshotError(RuntimeError):
    """Raised when an evaluation repository snapshot cannot be prepared safely."""


@contextmanager
def repository_snapshot(repo_url: str, base_sha: str) -> Iterator[Path]:
    """Yield a temporary read-only checkout of one validated public base SHA."""
    with TemporaryDirectory(prefix="reviewlens-evaluation-") as temporary_directory:
        root = Path(temporary_directory) / "repository"
        try:
            _run_git("init", "--quiet", str(root))
            _run_git("-C", str(root), "config", "core.longpaths", "true")
            _run_git("-C", str(root), "remote", "add", "origin", repo_url)
            _run_git(
                "-C",
                str(root),
                "fetch",
                "--quiet",
                "--depth",
                "1",
                "origin",
                base_sha,
            )
            _run_git("-C", str(root), "checkout", "--quiet", "--detach", "FETCH_HEAD")
            actual_sha = _run_git("-C", str(root), "rev-parse", "HEAD").stdout.strip()
            if actual_sha != base_sha:
                raise RepositorySnapshotError("Repository snapshot SHA mismatch.")
            _set_file_writes(root, enabled=False)
            yield root
        except subprocess.CalledProcessError as error:
            raise RepositorySnapshotError("Could not prepare repository snapshot.") from error
        finally:
            if root.exists():
                _set_file_writes(root, enabled=True)


def _run_git(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *arguments],
        check=True,
        capture_output=True,
        text=True,
        timeout=120,
    )


def _set_file_writes(root: Path, *, enabled: bool) -> None:
    for directory, names, files in os.walk(root, followlinks=False):
        directory_path = Path(directory)
        names[:] = [name for name in names if not (directory_path / name).is_symlink()]
        for name in files:
            path = directory_path / name
            if path.is_symlink():
                continue
            mode = path.stat().st_mode
            if enabled:
                path.chmod(mode | stat.S_IWUSR)
            else:
                path.chmod(mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
