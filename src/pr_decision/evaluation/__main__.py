from __future__ import annotations

import argparse
from pathlib import Path

from pr_decision.evaluation.trace_report import build_trace_report, render_markdown


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m pr_decision.evaluation")
    subparsers = parser.add_subparsers(dest="command", required=True)
    trace_report = subparsers.add_parser("trace-report")
    trace_report.add_argument("--cases", type=Path, required=True)
    trace_report.add_argument(
        "--output", type=Path, default=Path("docs/model-capability-report.md")
    )
    args = parser.parse_args()

    project_root = _find_project_root(args.cases.resolve())
    report = build_trace_report(args.cases, project_root=project_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(render_markdown(report), encoding="utf-8")
    print(report.model_dump_json(indent=2))
    return 0


def _find_project_root(path: Path) -> Path:
    for candidate in (path, *path.parents):
        if (candidate / "pyproject.toml").is_file():
            return candidate
    raise ValueError("Could not locate the project root for the cases file")


if __name__ == "__main__":
    raise SystemExit(main())
