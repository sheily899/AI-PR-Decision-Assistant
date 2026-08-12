from __future__ import annotations

import argparse
from pathlib import Path

from pr_decision.evaluation.runner import run_requirement_ablation
from pr_decision.evaluation.sessions import generate_requirement_sessions
from pr_decision.evaluation.trace_report import build_trace_report, render_markdown


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m pr_decision.evaluation")
    subparsers = parser.add_subparsers(dest="command", required=True)
    trace_report = subparsers.add_parser("trace-report")
    trace_report.add_argument("--cases", type=Path, required=True)
    trace_report.add_argument(
        "--output", type=Path, default=Path("docs/model-capability-report.md")
    )
    run = subparsers.add_parser("run")
    run.add_argument("--manifest", type=Path, required=True)
    run.add_argument("--ablation", choices=["requirement"], required=True)
    run.add_argument(
        "--sessions-root", type=Path, default=Path("storage/evaluation/sessions")
    )
    run.add_argument(
        "--json-output",
        type=Path,
        default=Path("storage/evaluation/evaluation-report.json"),
    )
    generate = subparsers.add_parser("generate-sessions")
    generate.add_argument("--manifest", type=Path, required=True)
    generate.add_argument(
        "--sessions-root", type=Path, default=Path("storage/evaluation/sessions")
    )
    generate.add_argument(
        "--model", choices=["deepseek-v4-flash", "deepseek-v4-pro"], default="deepseek-v4-flash"
    )
    generate.add_argument("--case-id", action="append", dest="case_ids")
    generate.add_argument("--enable-code-derived-constraints", action="store_true")
    run.add_argument(
        "--markdown-output",
        type=Path,
        default=Path("docs/evaluation-report.md"),
    )
    args = parser.parse_args()

    if args.command == "run":
        report = run_requirement_ablation(
            args.manifest,
            sessions_root=args.sessions_root,
            json_output=args.json_output,
            markdown_output=args.markdown_output,
        )
        print(report.model_dump_json(indent=2))
        return 0

    if args.command == "generate-sessions":
        for output in generate_requirement_sessions(
            args.manifest,
            args.sessions_root,
            model=args.model,
            case_ids=set(args.case_ids) if args.case_ids else None,
            enable_code_derived_constraints=args.enable_code_derived_constraints,
        ):
            print(output)
        return 0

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
