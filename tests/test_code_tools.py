import hashlib
from pathlib import Path

import pytest

from pr_decision.path_guard import PathGuard, PathPolicyError
from pr_decision.tools.control_nearby import NearbyControlTool
from pr_decision.tools.python_callers import PythonCallersTool

FIXTURE_REPO = Path(__file__).parent / "fixtures" / "code_repo"
CONTROL_MISSING_REPO = Path(__file__).parent / "fixtures" / "control_check_missing_repo"


def fixture_hashes() -> dict[str, str]:
    return {
        path.relative_to(FIXTURE_REPO).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in FIXTURE_REPO.rglob("*")
        if path.is_file()
    }


def test_find_callers_returns_location_expression_and_static_limit() -> None:
    result = PythonCallersTool(FIXTURE_REPO)({"symbol": "refund"})

    assert result["status"] == "completed"
    assert result["callers"] == [
        {
            "file_path": "service.py",
            "line_start": 6,
            "line_end": 6,
            "caller_symbol": "process_refund",
            "expression": "refund(order)",
            "certainty": "possible_caller",
        }
    ]
    assert "runtime" in result["limitations"][0]


@pytest.mark.parametrize(
    ("arguments", "expected_limitation"),
    [
        ({}, "missing_symbol"),
        ({"symbol": 7}, "invalid_symbol_type"),
        ({"symbol": "PaymentService.refund"}, "invalid_symbol_format"),
        ({"symbol": "refund", "file_path": "service.py"}, "unexpected_arguments"),
    ],
)
def test_find_callers_reports_specific_argument_errors(
    arguments: dict[str, object], expected_limitation: str
) -> None:
    result = PythonCallersTool(FIXTURE_REPO)(arguments)

    assert result["status"] == "degraded"
    assert result["limitations"] == [expected_limitation]


def test_nearby_control_only_reports_bounded_observation_states() -> None:
    tool = NearbyControlTool(FIXTURE_REPO)

    present = tool(
        {"file_path": "controls.py", "line_start": 2, "line_end": 4, "window": 1}
    )
    absent = tool(
        {"file_path": "controls.py", "line_start": 8, "line_end": 9, "window": 0}
    )

    assert {item["status"] for item in present["observations"]} <= {
        "present",
        "absent_in_window",
        "unknown",
    }
    assert next(
        item for item in present["observations"] if item["category"] == "permission"
    )["status"] == "present"
    assert all(item["status"] == "absent_in_window" for item in absent["observations"])
    assert "does not prove" in absent["limitations"][0]


def test_control_missing_fixture_has_no_nearby_control_observations() -> None:
    result = NearbyControlTool(CONTROL_MISSING_REPO)(
        {"file_path": "file_service.py", "line_start": 12, "line_end": 14, "window": 2}
    )

    assert result["status"] == "completed"
    assert all(item["status"] == "absent_in_window" for item in result["observations"])


@pytest.mark.parametrize("unsafe_path", ["../outside.py", "C:/outside.py", "notes.txt"])
def test_path_guard_rejects_outside_absolute_and_non_python_paths(
    unsafe_path: str,
) -> None:
    with pytest.raises(PathPolicyError):
        PathGuard(FIXTURE_REPO).resolve_python_file(unsafe_path)


def test_path_guard_rejects_a_symbolic_link_component(monkeypatch: pytest.MonkeyPatch) -> None:
    original = Path.is_symlink

    def report_fixture_file_as_symlink(path: Path) -> bool:
        return path.name == "service.py" or original(path)

    monkeypatch.setattr(Path, "is_symlink", report_fixture_file_as_symlink)

    with pytest.raises(PathPolicyError, match="symbolic link"):
        PathGuard(FIXTURE_REPO).resolve_python_file("service.py")


def test_tools_leave_the_fixture_repo_unchanged() -> None:
    before = fixture_hashes()

    PythonCallersTool(FIXTURE_REPO)({"symbol": "refund"})
    NearbyControlTool(FIXTURE_REPO)(
        {"file_path": "controls.py", "line_start": 2, "line_end": 4}
    )

    assert fixture_hashes() == before
