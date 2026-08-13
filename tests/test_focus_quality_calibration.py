from __future__ import annotations

from pathlib import Path

from pr_decision.evaluation.focus_quality import (
    cohen_kappa,
    compare_focus_quality,
    load_evidence_samples,
    load_owner_judgments,
    render_calibration_markdown,
    run_focus_quality_judge,
    write_judgments_csv,
)
from pr_decision.model_provider import FakeProvider


def test_load_evidence_samples_splits_focus_packages(tmp_path: Path) -> None:
    evidence = tmp_path / "evidence.md"
    evidence.write_text(
        "# Export\n\n"
        "## FQ-001 - business / case-001\n\nEV-REQ-INPUT original text:\n\n```text\nA\n```\n\n"
        "## FQ-002 - maintenance / case-008\n\nEV-REQ-INPUT original text:\n\n```text\nB\n```\n",
        encoding="utf-8",
    )

    samples = load_evidence_samples(evidence)

    assert [item.sample_id for item in samples] == ["FQ-001", "FQ-002"]
    assert "```text\nA\n```" in samples[0].evidence_package
    assert "FQ-002" not in samples[0].evidence_package


def test_focus_quality_judge_runs_provider_and_compares_owner_labels(tmp_path: Path) -> None:
    evidence = tmp_path / "evidence.md"
    evidence.write_text(
        "## FQ-001 - business / case-001\n\nFocus claim / reviewer question:\n\n```text\nQ\n```\n",
        encoding="utf-8",
    )
    owner_csv = tmp_path / "owner.csv"
    owner_csv.write_text(
        "sample_id,owner_grounding,owner_relevance,owner_specificity,owner_actionability,strict_notes\n"
        "FQ-001,pass,pass,fail,unsure,manual note\n",
        encoding="utf-8",
    )
    provider = FakeProvider(
        [
            {
                "action": "final",
                "result": {
                    "grounding": "pass",
                    "relevance": "fail",
                    "specificity": "fail",
                    "actionability": "unsure",
                    "notes": "judge note",
                },
                "reason": "judged",
            }
        ]
    )

    samples = load_evidence_samples(evidence)
    owner = load_owner_judgments(owner_csv)
    judge = run_focus_quality_judge(samples, provider)
    report = compare_focus_quality(owner=owner, judge=judge, model="fake")

    assert judge[0].grounding == "pass"
    assert provider.contexts[0][0]["type"] == "focus_quality_judge_rubric"
    assert report.sample_size == 1
    assert report.exact_all_dimensions == 0
    assert report.dimensions[0].dimension == "grounding"
    assert report.dimensions[0].agreement_rate == 1.0
    assert report.dimensions[1].dimension == "relevance"
    assert report.dimensions[1].agreement_rate == 0.0

    output_csv = tmp_path / "judge.csv"
    write_judgments_csv(output_csv, judge)
    assert "judge_grounding" in output_csv.read_text(encoding="utf-8")

    markdown = render_calibration_markdown(report)
    assert "| relevance | 0/1 | 0.000 |" in markdown
    assert "FQ-001" in markdown


def test_cohen_kappa_scores_agreement_beyond_chance() -> None:
    assert cohen_kappa(["pass", "fail"], ["pass", "fail"]) == 1.0
    assert round(cohen_kappa(["pass", "pass", "fail"], ["pass", "fail", "fail"]), 3) == 0.4


def test_focus_quality_judge_repairs_non_final_structured_action(tmp_path: Path) -> None:
    evidence = tmp_path / "evidence.md"
    evidence.write_text(
        "## FQ-001 - business / case-001\n\nFocus claim / reviewer question:\n\n```text\nQ\n```\n",
        encoding="utf-8",
    )
    provider = FakeProvider(
        [
            {
                "action": "call_tool",
                "tool_name": "judge",
                "arguments": {
                    "grounding": "pass",
                    "relevance": "pass",
                    "specificity": "pass",
                    "actionability": "pass",
                },
            },
            {
                "action": "final",
                "result": {
                    "grounding": "pass",
                    "relevance": "pass",
                    "specificity": "pass",
                    "actionability": "pass",
                    "notes": "repaired",
                },
                "reason": "focus quality judged",
            },
        ]
    )

    judgments = run_focus_quality_judge(load_evidence_samples(evidence), provider)

    assert judgments[0].notes == "repaired"
    assert provider.contexts[1][-1]["type"] == "schema_repair_feedback"


def test_grounding_v2_judges_grounding_first_and_locks_the_value(tmp_path: Path) -> None:
    evidence = tmp_path / "evidence.md"
    evidence.write_text(
        "## FQ-001 - business / case-001\n\nFocus claim / reviewer question:\n\n```text\nQ\n```\n",
        encoding="utf-8",
    )
    provider = FakeProvider(
        [
            {
                "action": "final",
                "result": {
                    "grounding": "fail",
                    "notes": "claim scope exceeds evidence scope",
                },
                "reason": "grounding judged",
            },
            {
                "action": "final",
                "result": {
                    "grounding": "pass",
                    "relevance": "pass",
                    "specificity": "pass",
                    "actionability": "pass",
                    "notes": "second pass wanted pass but must be locked",
                },
                "reason": "focus quality judged",
            },
        ]
    )

    judgments = run_focus_quality_judge(
        load_evidence_samples(evidence),
        provider,
        judge_version="grounding_v2",
    )

    assert judgments[0].grounding == "fail"
    assert provider.contexts[0][0]["type"] == "focus_quality_grounding_v2_rubric"
    assert "Grounding has already been judged as `fail`" in provider.contexts[1][0]["instruction"]


def test_grounding_v2_revised_judges_whether_evidence_can_reasonably_raise_focus(
    tmp_path: Path,
) -> None:
    evidence = tmp_path / "evidence.md"
    evidence.write_text(
        "## FQ-008 - business / case-013\n\n"
        "Requirement: protect private-project metadata.\n\n"
        "EV-HUNK-001: adds HasProjectPerm to the epics endpoint.\n\n"
        "Focus: verify the same permission is applied across analogous endpoints.\n",
        encoding="utf-8",
    )
    provider = FakeProvider(
        [
            {
                "action": "final",
                "result": {
                    "grounding": "pass",
                    "notes": "the local permission patch reasonably triggers a consistency check",
                },
                "reason": "grounding judged",
            },
            {
                "action": "final",
                "result": {
                    "grounding": "fail",
                    "relevance": "pass",
                    "specificity": "pass",
                    "actionability": "pass",
                    "notes": "grounding remains locked",
                },
                "reason": "focus quality judged",
            },
        ]
    )

    judgments = run_focus_quality_judge(
        load_evidence_samples(evidence),
        provider,
        judge_version="grounding_v2_revised",
    )

    assert judgments[0].grounding == "pass"
    rubric = provider.contexts[0][0]
    assert rubric["type"] == "focus_quality_grounding_v2_revised_rubric"
    assert "reasonably raise" in rubric["instruction"]
    assert "does not need to prove or answer" in rubric["instruction"]
    assert "analogous endpoints" in rubric["instruction"]


def test_v1_revised_uses_new_grounding_definition_in_one_model_call(tmp_path: Path) -> None:
    evidence = tmp_path / "evidence.md"
    evidence.write_text(
        "## FQ-008 - business / case-013\n\n"
        "Requirement: protect private-project metadata.\n\n"
        "EV-HUNK-001: adds HasProjectPerm to the epics endpoint.\n\n"
        "Focus: verify the same permission is applied across analogous endpoints.\n",
        encoding="utf-8",
    )
    provider = FakeProvider(
        [
            {
                "action": "final",
                "result": {
                    "grounding": "pass",
                    "relevance": "pass",
                    "specificity": "pass",
                    "actionability": "pass",
                    "notes": "the change reasonably raises a consistency check",
                },
                "reason": "focus quality judged",
            }
        ]
    )

    judgments = run_focus_quality_judge(
        load_evidence_samples(evidence),
        provider,
        judge_version="v1_revised",
    )

    assert judgments[0].grounding == "pass"
    assert len(provider.contexts) == 1
    rubric = provider.contexts[0][0]
    assert rubric["type"] == "focus_quality_judge_v1_revised_rubric"
    assert "reasonably raise" in rubric["instruction"]
    assert "does not need to prove or answer" in rubric["instruction"]
    assert "all four dimensions in the same judgment" in rubric["instruction"]
