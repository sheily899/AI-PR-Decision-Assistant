import json
from pathlib import Path

import pytest

from pr_decision.context_resolver import ContextResolver, InvalidContextStateError
from pr_decision.models import ContextInput, DegradedContext, ResolvedContext
from pr_decision.pipeline import run_pipeline

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "context_levels.json"


def context_cases() -> list[dict]:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    return [
        {**case, "patch": case.get("patch", fixture["patch"])}
        for case in fixture["cases"]
    ]


def context_input(case: dict) -> ContextInput:
    return ContextInput.model_validate(
        {
            "patch": case["patch"],
            "sources": case["sources"],
            "conflicts": case.get("conflicts", []),
        }
    )


@pytest.mark.parametrize(
    "case",
    context_cases(),
    ids=lambda case: case["name"],
)
def test_fixture_classifies_context_levels_with_structural_rules(case: dict) -> None:
    result = ContextResolver().resolve(context_input(case))

    assert result.input_level == case["expected_level"]


def test_unresolved_conflict_preserves_sources_and_skips_business_capabilities() -> None:
    case = next(
        item for item in context_cases() if item["name"] == "unresolved_structured_conflict"
    )

    result = ContextResolver().resolve(context_input(case))

    assert isinstance(result, DegradedContext)
    assert result.conflicts[0].source_ids == ["SRC-PRD", "SRC-PR"]
    assert "different replacement behavior" in result.conflicts[0].description
    assert result.missing_information
    assert result.safe_recommendations
    assert "capabilities" not in result.model_dump()


def test_l3_excludes_requirement_coverage_capability() -> None:
    case = next(item for item in context_cases() if item["name"] == "diff_only")

    result = ContextResolver().resolve(context_input(case))

    assert isinstance(result, ResolvedContext)
    assert result.input_level == "L3"
    assert "assess_requirement_coverage" not in result.capabilities


def test_invalid_internal_context_state_fails_explicitly() -> None:
    with pytest.raises(InvalidContextStateError):
        ContextResolver().resolve({"patch": 123, "sources": []})


def test_pipeline_returns_l0_and_skips_business_outputs_for_unresolved_conflict(
    tmp_path: Path,
) -> None:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    conflict_case = next(
        item for item in fixture["cases"] if item["name"] == "unresolved_structured_conflict"
    )
    case_path = tmp_path / "conflict.json"
    case_path.write_text(
        json.dumps(
            {
                "source": {
                    "pr_url": "https://example.test/pull/1",
                    "base_sha": "base",
                    "head_sha": "head",
                },
                "patch": fixture["patch"],
                "context": {
                    "sources": conflict_case["sources"],
                    "conflicts": conflict_case["conflicts"],
                },
            }
        ),
        encoding="utf-8",
    )
    output_dir = tmp_path / "output"

    run_pipeline(case_path, output_dir)

    assert {path.name for path in output_dir.iterdir()} == {"result.json"}
    result = json.loads((output_dir / "result.json").read_text(encoding="utf-8"))
    assert result["input_level"] == "L0"
    assert result["conflicts"][0]["source_ids"] == ["SRC-PRD", "SRC-PR"]
    assert "coverage" not in result
    assert "risk" not in result


def test_pipeline_handles_diff_only_input_as_l3(tmp_path: Path) -> None:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    case_path = tmp_path / "diff-only.json"
    case_path.write_text(
        json.dumps(
            {
                "source": {
                    "pr_url": "https://example.test/pull/2",
                    "base_sha": "base",
                    "head_sha": "head",
                },
                "patch": fixture["patch"],
                "context": {"sources": [], "conflicts": []},
            }
        ),
        encoding="utf-8",
    )
    output_dir = tmp_path / "output"

    run_pipeline(case_path, output_dir)

    mapping = json.loads((output_dir / "mapping.json").read_text(encoding="utf-8"))
    assert mapping["coverage_status"] == "not_assessable"
