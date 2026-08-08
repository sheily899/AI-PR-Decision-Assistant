from __future__ import annotations

import json
from pathlib import Path

from pr_decision.evaluation.metrics import EvidenceCandidate, audit_evidence
from pr_decision.evaluation.runner import run_requirement_ablation

ROOT = Path(__file__).parents[1]
MANIFEST = ROOT / "datasets" / "showcase" / "manifest.jsonl"


def test_requirement_ablation_writes_auditable_case_and_aggregate_reports(
    tmp_path: Path,
) -> None:
    json_output = tmp_path / "evaluation.json"
    markdown_output = tmp_path / "evaluation.md"

    report = run_requirement_ablation(
        MANIFEST,
        json_output=json_output,
        markdown_output=markdown_output,
    )

    persisted = json.loads(json_output.read_text(encoding="utf-8"))
    assert persisted == report.model_dump(mode="json")
    assert report.ablation == "requirement"
    assert report.sample_size == 2
    assert {run.mode for case in report.cases for run in case.runs} == {
        "diff_only",
        "requirement_diff",
    }
    assert all(
        0.0 <= value <= 1.0
        for case in report.cases
        for run in case.runs
        for value in (
            run.metrics.requirement_recall,
            run.metrics.mapping_precision,
            run.metrics.focus_recall_at_3,
            run.metrics.evidence_validity,
            run.metrics.search_space_reduction,
        )
    )
    assert all(
        audit.valid for case in report.cases for run in case.runs for audit in run.evidence_audit
    )
    assert report.aggregate.failed_cases == []
    assert report.aggregate.degraded_cases
    assert report.aggregate.hypothesis_status in {"supported", "not_supported"}

    markdown = markdown_output.read_text(encoding="utf-8")
    assert "deterministic offline proxy" in markdown
    assert "Diff-only" in markdown
    assert "Requirement+Diff" in markdown
    assert "## 聚合指标" in markdown
    assert "Schema Failure Rate" in markdown
    assert "## 证据审计" in markdown
    assert "样本量限制" in markdown
    assert "真实 Reviewer 时间实验" in markdown
    assert "节省 30%" not in markdown


def test_evidence_audit_rejects_unknown_file_and_out_of_hunk_line() -> None:
    patch = "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-old\n+new\n"

    audits = audit_evidence(
        patch,
        [
            EvidenceCandidate(evidence_id="E1", file_path="missing.py", line_start=1),
            EvidenceCandidate(evidence_id="E2", file_path="a.py", line_start=99),
        ],
    )

    assert [audit.valid for audit in audits] == [False, False]
    assert [audit.reason for audit in audits] == ["unknown_file", "line_outside_diff_hunk"]
