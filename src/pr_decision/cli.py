import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from pr_decision.agents.code_semantics import CodeSemanticReconciler
from pr_decision.brief_renderer import render_risk_brief
from pr_decision.model_provider import DeepSeekProvider, FakeProvider, probe_provider
from pr_decision.models import MappingResult, RequirementSet, RiskAssessment
from pr_decision.pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="reviewlens")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="analyze a local smoke case")
    analyze.add_argument("--case", type=Path, required=True)
    analyze.add_argument("--output", type=Path, required=True)
    reconcile = commands.add_parser(
        "reconcile-code-semantics",
        help="run the isolated code-derived constraint experiment with a remote provider",
    )
    reconcile.add_argument("--case", type=Path, required=True)
    reconcile.add_argument("--mapping", type=Path, required=True)
    reconcile.add_argument("--output", type=Path, required=True)
    reconcile.add_argument(
        "--model",
        choices=("deepseek-v4-flash", "deepseek-v4-pro"),
        default="deepseek-v4-pro",
    )
    reconcile.add_argument("--remote-consent", action="store_true")
    rerender = commands.add_parser(
        "rerender-brief",
        help="rebuild a saved Chinese Brief from existing validated Session artifacts",
    )
    rerender.add_argument("--session", type=Path, required=True)
    commands.add_parser("probe-provider", help="probe the offline FakeProvider")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    arguments = parser.parse_args(argv)
    if arguments.command == "analyze":
        run_pipeline(arguments.case, arguments.output)
    elif arguments.command == "reconcile-code-semantics":
        if not arguments.remote_consent:
            parser.error("--remote-consent is required before sending claimed Diff hunks to a remote provider")
        _run_code_semantic_experiment(
            case_path=arguments.case,
            mapping_path=arguments.mapping,
            output_dir=arguments.output,
            model=arguments.model,
        )
    elif arguments.command == "rerender-brief":
        _rerender_brief(arguments.session)
    elif arguments.command == "probe-provider":
        capability = probe_provider(
            FakeProvider(
                [
                    {
                        "action": "final",
                        "result": {"probe": "ok"},
                        "reason": "StructuredAction probe completed.",
                    }
                ]
            )
        )
        print(capability.model_dump_json(indent=2))
        return 0 if capability.structured_action_supported else 1
    return 0


def _run_code_semantic_experiment(
    *,
    case_path: Path,
    mapping_path: Path,
    output_dir: Path,
    model: str,
) -> None:
    case = json.loads(case_path.read_text(encoding="utf-8"))
    patch = case["input"]["patch"]
    mapping = MappingResult.model_validate_json(mapping_path.read_text(encoding="utf-8"))
    result = CodeSemanticReconciler(provider=DeepSeekProvider(model=model)).run(
        mapping=mapping,
        patch=patch,
    )
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "code-derived-constraints.json").write_text(
        result.model_dump_json(indent=2),
        encoding="utf-8",
    )
    (output_dir / "tool-trace.jsonl").write_text(
        "".join(f"{event.model_dump_json()}\n" for event in result.trace),
        encoding="utf-8",
    )
    print(result.model_dump_json(indent=2))


def _rerender_brief(session_dir: Path) -> None:
    """Rewrite only brief.md; no model, Diff parsing, or repository access occurs."""
    try:
        requirements = RequirementSet.model_validate_json(
            (session_dir / "requirement.json").read_text(encoding="utf-8")
        )
        mapping = MappingResult.model_validate_json(
            (session_dir / "mapping.json").read_text(encoding="utf-8")
        )
        risk = RiskAssessment.model_validate_json(
            (session_dir / "risk.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError) as error:
        raise SystemExit(f"cannot rerender Brief from {session_dir}: {error}") from error
    (session_dir / "brief.md").write_text(
        render_risk_brief(requirements, mapping, risk), encoding="utf-8"
    )


if __name__ == "__main__":
    raise SystemExit(main())
