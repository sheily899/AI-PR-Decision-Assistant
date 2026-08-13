from __future__ import annotations

import argparse
from pathlib import Path

from pr_decision.evaluation.focus_quality import (
    compare_focus_quality,
    load_evidence_samples,
    load_owner_judgments,
    render_calibration_markdown,
    run_focus_quality_judge,
    write_judgments_csv,
)
from pr_decision.evaluation.runner import run_requirement_ablation
from pr_decision.evaluation.sessions import generate_requirement_sessions
from pr_decision.evaluation.trace_report import build_trace_report, render_markdown
from pr_decision.model_provider import DeepSeekProvider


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
    focus_quality = subparsers.add_parser("focus-quality-judge")
    focus_quality.add_argument("--evidence", type=Path, required=True)
    focus_quality.add_argument("--owner-labels", type=Path, required=True)
    focus_quality.add_argument(
        "--model", choices=["deepseek-v4-flash", "deepseek-v4-pro"], default="deepseek-v4-pro"
    )
    focus_quality.add_argument(
        "--judge-version",
        choices=["v1", "v1_revised", "grounding_v2", "grounding_v2_revised"],
        default="v1",
    )
    focus_quality.add_argument(
        "--judge-output",
        type=Path,
        default=Path("storage/evaluation/focus-quality-auto-judge.csv"),
    )
    focus_quality.add_argument(
        "--json-output",
        type=Path,
        default=Path("storage/evaluation/focus-quality-calibration.json"),
    )
    focus_quality.add_argument(
        "--markdown-output",
        type=Path,
        default=Path("docs/focus-quality-auto-judge-calibration.md"),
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

    if args.command == "focus-quality-judge":
        samples = load_evidence_samples(args.evidence)
        owner = load_owner_judgments(args.owner_labels)
        provider = DeepSeekProvider(model=args.model)
        judgments = run_focus_quality_judge(
            samples,
            provider,
            judge_version=args.judge_version,
        )
        report = compare_focus_quality(
            owner=owner,
            judge=judgments,
            model=args.model,
            judge_version=args.judge_version,
        )
        write_judgments_csv(args.judge_output, judgments)
        args.json_output.parent.mkdir(parents=True, exist_ok=True)
        args.json_output.write_text(report.model_dump_json(indent=2), encoding="utf-8")
        args.markdown_output.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_output.write_text(render_calibration_markdown(report), encoding="utf-8")
        print(report.model_dump_json(indent=2))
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
