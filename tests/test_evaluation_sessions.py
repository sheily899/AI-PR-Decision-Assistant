from __future__ import annotations

import json
import stat
import subprocess
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

import pr_decision.evaluation.repository_snapshot as snapshot_module
import pr_decision.evaluation.sessions as sessions_module
from pr_decision.evaluation.repository_snapshot import repository_snapshot
from pr_decision.evaluation.sessions import (
    _run_case,
    generate_requirement_sessions,
    resolve_evaluation_input_levels,
)
from pr_decision.model_provider import FakeProvider


def test_evaluation_mode_distinguishes_source_provenance_from_effective_input_level() -> None:
    assert sessions_module.evaluation_input_levels("L2", mode="requirement_diff") == (
        "L2",
        "L2",
    )
    assert sessions_module.evaluation_input_levels("L2", mode="diff_only") == ("L2", "L3")


def test_session_levels_are_resolved_from_the_actual_mode_inputs() -> None:
    case = {
        "input_level": "L1",
        "input": {
            "requirement": {
                "title": "Documented rule",
                "description": "The issue defines the expected access rule.",
                "source_type": "github_issue",
            },
            "patch": (
                "diff --git a/module.py b/module.py\n"
                "--- a/module.py\n"
                "+++ b/module.py\n"
                "@@ -1 +1 @@\n"
                "-old\n"
                "+new\n"
            ),
        },
    }

    assert resolve_evaluation_input_levels(case, mode="requirement_diff") == ("L1", "L1")
    assert resolve_evaluation_input_levels(case, mode="diff_only") == ("L1", "L3")


def test_evaluation_run_injects_repo_root_and_enables_change_mapper_tools(
    tmp_path: Path,
) -> None:
    repo_root = tmp_path / "repo"
    repo_root.mkdir()
    (repo_root / "module.py").write_text(
        "def guarded_action():\n    permission = True\n    return permission\n",
        encoding="utf-8",
    )
    provider = FakeProvider(
        [
            {
                "action": "final",
                "result": {
                    "points": [
                        {
                            "requirement_id": "REQ-001",
                            "statement": {
                                "value": "Preserve the guarded action.",
                                "confidence": 0.8,
                                "basis": "inferred",
                                "evidence_ids": ["EV-DIFF-ONLY-INPUT"],
                            },
                            "acceptance_criteria": [
                                {
                                    "given": "a guarded action",
                                    "when": "it is invoked",
                                    "then": "the permission remains enforced",
                                }
                            ],
                        }
                    ]
                },
                "reason": "Requirement extracted.",
            },
            {
                "action": "call_tool",
                "tool_name": "check_control_nearby",
                "arguments": {
                    "file_path": "module.py",
                    "line_start": 1,
                    "line_end": 3,
                },
                "reason": "Inspect the nearby permission control.",
            },
            {
                "action": "final",
                "result": {
                    "claims": [
                        {
                            "value": "The guarded action changed.",
                            "confidence": 0.8,
                            "basis": "inferred",
                            "evidence_ids": ["EV-HUNK-001"],
                        }
                    ],
                    "coverage_status": "not_assessable",
                },
                "reason": "Mapping completed after the tool observation.",
            },
            {
                "action": "final",
                "result": {"top_review_focus": []},
                "reason": "No supported focus was found.",
            },
        ]
    )
    case = {
        "case_id": "case-999",
        "input_level": "L2",
        "input": {
            "requirement": {
                "title": "Preserve guard",
                "description": "Keep the permission check near the changed action.",
            },
            "patch": (
                "diff --git a/module.py b/module.py\n"
                "--- a/module.py\n"
                "+++ b/module.py\n"
                "@@ -1,3 +1,3 @@\n"
                " def guarded_action():\n"
                "     permission = True\n"
                "-    return False\n"
                "+    return permission\n"
            ),
        },
    }
    output_dir = tmp_path / "session"

    _run_case(
        case,
        mode="diff_only",
        output_dir=output_dir,
        provider=provider,
        repo_root=repo_root,
    )

    trace = [
        json.loads(line)
        for line in (output_dir / "tool-trace.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    tool_events = [event for event in trace if event["action"] == "call_tool"]
    assert [event["tool_name"] for event in tool_events] == ["check_control_nearby"]
    assert tool_events[0]["arguments"] == {
        "file_path": "module.py",
        "line_start": 1,
        "line_end": 3,
    }
    assert tool_events[0]["policy_result"] == "accepted"
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["input_level"] == "L3"
    assert manifest["source_input_level"] == "L2"


def test_repository_snapshot_checks_out_base_sha_read_only_and_cleans_up(
    tmp_path: Path,
) -> None:
    source = tmp_path / "source"
    source.mkdir()
    _git(source, "init", "--quiet")
    _git(source, "config", "user.email", "test@example.com")
    _git(source, "config", "user.name", "Test User")
    tracked = source / "module.py"
    tracked.write_text("VALUE = 'base'\n", encoding="utf-8")
    _git(source, "add", "module.py")
    _git(source, "commit", "--quiet", "-m", "base")
    base_sha = _git(source, "rev-parse", "HEAD").stdout.strip()
    tracked.write_text("VALUE = 'head'\n", encoding="utf-8")
    _git(source, "commit", "--quiet", "-am", "head")

    with repository_snapshot(str(source), base_sha) as snapshot:
        snapshot_path = snapshot
        snapshot_file = snapshot / "module.py"
        assert snapshot_file.read_text(encoding="utf-8") == "VALUE = 'base'\n"
        assert snapshot_file.stat().st_mode & stat.S_IWUSR == 0

    assert not snapshot_path.exists()


def test_repository_snapshot_enables_git_long_paths_before_checkout(monkeypatch) -> None:
    commands: list[tuple[str, ...]] = []
    expected_sha = "a" * 40

    def fake_run_git(*arguments: str) -> SimpleNamespace:
        commands.append(arguments)
        if arguments[:2] == ("init", "--quiet"):
            Path(arguments[2]).mkdir()
        if arguments[-2:] == ("rev-parse", "HEAD"):
            return SimpleNamespace(stdout=f"{expected_sha}\n")
        return SimpleNamespace(stdout="")

    monkeypatch.setattr(snapshot_module, "_run_git", fake_run_git)
    monkeypatch.setattr(snapshot_module, "_set_file_writes", lambda *_args, **_kwargs: None)

    with repository_snapshot("https://github.com/example/project", expected_sha):
        pass

    assert any(command[-3:] == ("config", "core.longpaths", "true") for command in commands)


def test_session_generation_uses_one_temporary_base_snapshot_for_both_modes(
    tmp_path: Path, monkeypatch
) -> None:
    case = {
        "case_id": "case-001",
        "source": {"repo_url": "https://github.com/example/project", "base_sha": "a" * 40},
    }
    snapshot = tmp_path / "snapshot"
    observed: list[tuple[str, Path]] = []

    @contextmanager
    def fake_snapshot(repo_url: str, base_sha: str):
        assert repo_url == case["source"]["repo_url"]
        assert base_sha == case["source"]["base_sha"]
        snapshot.mkdir()
        try:
            yield snapshot
        finally:
            snapshot.rmdir()

    def fake_run_case(
        raw_case: dict,
        *,
        mode: str,
        output_dir: Path,
        provider,
        repo_root: Path,
        enable_code_derived_constraints: bool = False,
    ) -> None:
        assert raw_case == case
        assert output_dir.parent.name == case["case_id"]
        assert provider.name == "fake-model"
        assert repo_root.is_dir()
        assert enable_code_derived_constraints is False
        observed.append((mode, repo_root))

    monkeypatch.setattr(
        sessions_module,
        "load_validated_cases",
        lambda manifest_path: [SimpleNamespace(model_dump=lambda mode: case)],
    )
    monkeypatch.setattr(sessions_module, "repository_snapshot", fake_snapshot)
    monkeypatch.setattr(
        sessions_module,
        "DeepSeekProvider",
        lambda model: SimpleNamespace(name="fake-model"),
    )
    monkeypatch.setattr(
        sessions_module,
        "resolve_evaluation_input_levels",
        lambda _case, *, mode: ("L2", "L3" if mode == "diff_only" else "L2"),
    )
    monkeypatch.setattr(sessions_module, "_run_case", fake_run_case)

    outputs = generate_requirement_sessions(
        tmp_path / "manifest.jsonl", tmp_path / "sessions"
    )

    assert observed == [
        ("diff_only", snapshot),
        ("requirement_diff", snapshot),
    ]
    assert outputs == [
        tmp_path / "sessions" / "case-001" / "diff_only",
        tmp_path / "sessions" / "case-001" / "requirement_diff",
    ]
    assert not snapshot.exists()


def test_session_generation_can_target_cases_and_enable_code_constraints(
    tmp_path: Path, monkeypatch
) -> None:
    cases = [
        {"case_id": "case-001", "source": {"repo_url": "repo", "base_sha": "a" * 40}},
        {"case_id": "case-002", "source": {"repo_url": "repo", "base_sha": "b" * 40}},
    ]
    observed: list[tuple[str, str, bool]] = []

    @contextmanager
    def fake_snapshot(_repo_url: str, _base_sha: str):
        yield tmp_path

    def fake_run_case(
        raw_case: dict,
        *,
        mode: str,
        output_dir: Path,
        provider,
        repo_root: Path,
        enable_code_derived_constraints: bool = False,
    ) -> None:
        observed.append((raw_case["case_id"], mode, enable_code_derived_constraints))
        output_dir.mkdir(parents=True)
        for artifact in sessions_module.SESSION_ARTIFACTS:
            path = output_dir / artifact
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("{}", encoding="utf-8")

    monkeypatch.setattr(
        sessions_module,
        "load_validated_cases",
        lambda _manifest: [SimpleNamespace(model_dump=lambda mode, item=item: item) for item in cases],
    )
    monkeypatch.setattr(sessions_module, "repository_snapshot", fake_snapshot)
    monkeypatch.setattr(sessions_module, "DeepSeekProvider", lambda model: SimpleNamespace(name=model))
    monkeypatch.setattr(
        sessions_module,
        "resolve_evaluation_input_levels",
        lambda *_args, **_kwargs: ("L2", "L2"),
    )
    monkeypatch.setattr(sessions_module, "_run_case", fake_run_case)

    generate_requirement_sessions(
        tmp_path / "manifest.jsonl",
        tmp_path / "sessions",
        case_ids={"case-002"},
        enable_code_derived_constraints=True,
    )

    assert observed == [
        ("case-002", "diff_only", True),
        ("case-002", "requirement_diff", True),
    ]


def test_session_generation_records_one_failed_arm_and_continues_batch(
    tmp_path: Path, monkeypatch
) -> None:
    cases = [
        {
            "case_id": "case-001",
            "source": {"repo_url": "https://github.com/example/one", "base_sha": "a" * 40},
        },
        {
            "case_id": "case-002",
            "source": {"repo_url": "https://github.com/example/two", "base_sha": "b" * 40},
        },
    ]

    @contextmanager
    def fake_snapshot(_repo_url: str, _base_sha: str):
        snapshot = tmp_path / "snapshot"
        snapshot.mkdir(exist_ok=True)
        try:
            yield snapshot
        finally:
            snapshot.rmdir()

    def fake_run_case(raw_case: dict, *, mode: str, **_kwargs: object) -> None:
        if raw_case["case_id"] == "case-001" and mode == "diff_only":
            raise RuntimeError("simulated provider outage")

    monkeypatch.setattr(
        sessions_module,
        "load_validated_cases",
        lambda _manifest_path: [SimpleNamespace(model_dump=lambda mode, item=item: item) for item in cases],
    )
    monkeypatch.setattr(sessions_module, "repository_snapshot", fake_snapshot)
    monkeypatch.setattr(
        sessions_module,
        "DeepSeekProvider",
        lambda model: SimpleNamespace(name="fake-model"),
    )
    monkeypatch.setattr(
        sessions_module,
        "resolve_evaluation_input_levels",
        lambda _case, *, mode: ("L2", "L3" if mode == "diff_only" else "L2"),
    )
    monkeypatch.setattr(sessions_module, "_run_case", fake_run_case)

    outputs = generate_requirement_sessions(
        tmp_path / "manifest.jsonl", tmp_path / "sessions"
    )

    assert len(outputs) == 3
    report = json.loads(
        (tmp_path / "sessions" / "generation-report.json").read_text(encoding="utf-8")
    )
    assert report["attempted_arms"] == 4
    assert report["completed_arms"] == 3
    assert report["failed_cases"] == [
        {
            "case_id": "case-001",
            "mode": "diff_only",
            "error_type": "RuntimeError",
            "message": "simulated provider outage",
        }
    ]


def test_session_generation_resumes_without_overwriting_a_complete_arm(
    tmp_path: Path, monkeypatch
) -> None:
    case = {
        "case_id": "case-001",
        "source": {"repo_url": "https://github.com/example/one", "base_sha": "a" * 40},
    }
    existing = tmp_path / "sessions" / "case-001" / "diff_only"
    existing.mkdir(parents=True)
    (existing / "manifest.json").write_text("{}\n", encoding="utf-8")
    attempted_modes: list[str] = []

    @contextmanager
    def fake_snapshot(_repo_url: str, _base_sha: str):
        snapshot = tmp_path / "snapshot"
        snapshot.mkdir()
        try:
            yield snapshot
        finally:
            snapshot.rmdir()

    def fake_run_case(_case: dict, *, mode: str, **_kwargs: object) -> None:
        attempted_modes.append(mode)

    monkeypatch.setattr(
        sessions_module,
        "load_validated_cases",
        lambda _manifest_path: [SimpleNamespace(model_dump=lambda mode: case)],
    )
    monkeypatch.setattr(sessions_module, "repository_snapshot", fake_snapshot)
    monkeypatch.setattr(
        sessions_module,
        "DeepSeekProvider",
        lambda model: SimpleNamespace(name="fake-model"),
    )
    monkeypatch.setattr(
        sessions_module,
        "resolve_evaluation_input_levels",
        lambda _case, *, mode: ("L2", "L3" if mode == "diff_only" else "L2"),
    )
    monkeypatch.setattr(sessions_module, "_is_complete_session", lambda output: output == existing)
    monkeypatch.setattr(sessions_module, "_run_case", fake_run_case)

    outputs = generate_requirement_sessions(tmp_path / "manifest.jsonl", tmp_path / "sessions")

    assert attempted_modes == ["requirement_diff"]
    assert existing in outputs
    report = json.loads(
        (tmp_path / "sessions" / "generation-report.json").read_text(encoding="utf-8")
    )
    assert report["resumed_arms"] == 1


def _git(repository: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repository), *arguments],
        check=True,
        capture_output=True,
        text=True,
    )
