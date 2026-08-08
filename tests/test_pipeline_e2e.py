import json
from pathlib import Path

from pr_decision.models import MappingResult, RequirementSet, RiskAssessment
from pr_decision.pipeline import run_pipeline
from pr_decision.session_store import SessionStore

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CASE_PATH = PROJECT_ROOT / "tests" / "fixtures" / "real_pr_smoke.json"


def test_fake_e2e_persists_a_complete_repeatable_session(tmp_path: Path) -> None:
    core_output = tmp_path / "core"
    run_pipeline(CASE_PATH, core_output)
    case = json.loads(CASE_PATH.read_text(encoding="utf-8"))
    requirement = RequirementSet.model_validate_json(
        (core_output / "requirement.json").read_text(encoding="utf-8")
    )
    mapping = MappingResult.model_validate_json(
        (core_output / "mapping.json").read_text(encoding="utf-8")
    )
    risk = RiskAssessment.model_validate_json(
        (core_output / "risk.json").read_text(encoding="utf-8")
    )
    brief = (core_output / "brief.md").read_text(encoding="utf-8")
    requirement_text = (
        f"# {case['requirement']['title']}\n\n{case['requirement']['description']}\n"
    )

    first = tmp_path / "session-one"
    second = tmp_path / "session-two"
    for output_dir in (first, second):
        SessionStore(output_dir).persist(
            session_id="fake-e2e",
            input_level="L1",
            requirement_text=requirement_text,
            patch=case["patch"],
            requirement=requirement,
            mapping=mapping,
            risk=risk,
            brief=brief,
        )

    expected_files = {
        "manifest.json",
        "input/requirement.md",
        "input/change.patch",
        "requirement.json",
        "mapping.json",
        "risk.json",
        "brief.md",
        "tool-trace.jsonl",
        "metrics.json",
    }
    assert {
        path.relative_to(first).as_posix() for path in first.rglob("*") if path.is_file()
    } == expected_files
    assert (first / "tool-trace.jsonl").read_text(encoding="utf-8") == ""
    metrics = json.loads((first / "metrics.json").read_text(encoding="utf-8"))
    assert metrics == {"status": "not_collected", "available_from": "Task 3"}

    for relative_path in expected_files:
        assert (first / relative_path).read_bytes() == (second / relative_path).read_bytes()

