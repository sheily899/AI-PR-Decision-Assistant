import argparse
from collections.abc import Sequence
from pathlib import Path

from pr_decision.model_provider import FakeProvider, probe_provider
from pr_decision.pipeline import run_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="reviewlens")
    commands = parser.add_subparsers(dest="command", required=True)
    analyze = commands.add_parser("analyze", help="analyze a local smoke case")
    analyze.add_argument("--case", type=Path, required=True)
    analyze.add_argument("--output", type=Path, required=True)
    commands.add_parser("probe-provider", help="probe the offline FakeProvider")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = build_parser().parse_args(argv)
    if arguments.command == "analyze":
        run_pipeline(arguments.case, arguments.output)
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


if __name__ == "__main__":
    raise SystemExit(main())
