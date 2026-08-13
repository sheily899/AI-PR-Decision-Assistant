from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from pr_decision.diff_parser import parse_unified_diff
from pr_decision.evaluation import metrics as metrics_module
from pr_decision.evaluation.dataset import DatasetValidationError
from pr_decision.evaluation.metrics import (
    EvidenceCandidate,
    MetricValues,
    audit_evidence,
    evaluate_requirement_capabilities,
)
from pr_decision.evaluation.runner import (
    SessionOutputs,
    _evaluate,
    explicit_requirement_points_for_case,
    run_requirement_ablation,
)
from pr_decision.models import (
    Claim,
    CodeEvidence,
    MappingResult,
    RequirementSet,
    ReviewFocus,
    RiskAssessment,
    RiskLimitation,
)
from pr_decision.tool_loop import ToolLoopMetrics

ROOT = Path(__file__).parents[1]
MANIFEST = ROOT / "datasets" / "showcase" / "manifest.jsonl"


def _write_sessions(root: Path, *, skip: tuple[str, str] | None = None) -> None:
    entries = [json.loads(line) for line in MANIFEST.read_text(encoding="utf-8").splitlines()]
    for entry in entries:
        case = json.loads((MANIFEST.parent / entry["case_path"]).read_text(encoding="utf-8"))
        hunk = parse_unified_diff(case["input"]["patch"])[0]
        for mode in ("diff_only", "requirement_diff"):
            if skip == (case["case_id"], mode):
                continue
            output = root / case["case_id"] / mode
            output.mkdir(parents=True)
            requirement_claim = Claim(
                value="Agent-produced requirement statement.",
                confidence=0.8,
                basis="inferred",
                evidence_ids=["EV-REQ-INPUT"],
            )
            evidence = CodeEvidence(
                evidence_id="EV-HUNK-001",
                file_path=hunk.file_path,
                line_start=max(1, hunk.new_start),
                line_end=max(1, hunk.new_start),
                source="diff",
                excerpt_hash="sha256:" + "a" * 64,
            )
            mapping_claim = Claim(
                value="Agent-produced mapping statement.",
                confidence=0.8,
                basis="inferred",
                evidence_ids=["EV-REQ-INPUT", "EV-HUNK-001"],
            )
            focus = ReviewFocus(
                focus_id="FOCUS-001",
                claim=Claim(
                    value="Agent-produced risk statement.",
                    confidence=0.8,
                    basis="inferred",
                    evidence_ids=["EV-REQ-INPUT", "EV-HUNK-001"],
                ),
                reviewer_question="Agent-produced reviewer question?",
                counter_evidence=["Check the supplied hunk."],
                review_status="passed",
                attention_priority="P2",
                security_severity="not_applicable",
            )
            conservatively_degraded = (
                case["case_id"], mode
            ) in {("case-001", "diff_only"), ("case-002", "requirement_diff")}
            limitations = (
                [
                    RiskLimitation(
                        claim=focus.claim.model_copy(update={"confidence": 0.59}),
                        reason="confidence_below_0.60",
                    )
                ]
                if conservatively_degraded
                else []
            )
            artifacts = {
                "requirement.json": RequirementSet(claims=[requirement_claim]),
                "mapping.json": MappingResult(
                    claims=[mapping_claim],
                    evidence=[evidence],
                    coverage_status="not_assessable" if mode == "diff_only" else "covered",
                ),
                "risk.json": RiskAssessment(
                    claims=[] if conservatively_degraded else [focus.claim],
                    reviewer_questions=[] if conservatively_degraded else [focus.claim],
                    attention_priority="P2",
                    security_severity="not_applicable",
                    top_review_focus=[] if conservatively_degraded else [focus],
                    limitations=limitations,
                ),
                "metrics.json": ToolLoopMetrics(
                    structured_action_attempts=4,
                    schema_validation_failures=1,
                    schema_validation_failure_rate=0.25,
                    repair_retries=1,
                    repair_retry_rate=0.25,
                    tool_calls=0,
                ),
            }
            for name, model in artifacts.items():
                (output / name).write_text(model.model_dump_json(), encoding="utf-8")
            (output / "manifest.json").write_text(
                json.dumps(
                    {
                        "session_id": f"{case['case_id']}-{mode}",
                        "input_level": "L3" if mode == "diff_only" else "L2",
                        "source_input_level": "L2",
                        "status": "complete",
                        "artifacts": list(artifacts),
                    }
                ),
                encoding="utf-8",
            )


def test_metric_judgments_use_external_ranges_and_relative_baseline() -> None:
    baseline = MetricValues(
        requirement_recall=0.025,
        mapping_precision=0.388,
        focus_recall_at_3=0.019,
        evidence_validity=1.0,
        unsupported_claim_rate=0.0,
        search_space_reduction=0.0,
    )
    candidate = baseline.model_copy(
        update={
            "requirement_recall": 0.245,
            "mapping_precision": 0.662,
            "focus_recall_at_3": 0.167,
        }
    )

    capabilities = metrics_module.RequirementCapabilityMetrics(
        explicit_requirement_recall=0.37,
        explicit_label_status="available",
        code_derived_label_status="not_labeled",
    )
    baseline_capabilities = capabilities.model_copy(
        update={"explicit_requirement_recall": 0.10}
    )

    judgments = metrics_module.judge_core_metrics(
        candidate,
        baseline,
        current_capabilities=capabilities,
        baseline_capabilities=baseline_capabilities,
    )

    assert [item.metric_name for item in judgments] == [
        "explicit_requirement_recall",
        "mapping_precision",
        "focus_recall_at_3",
    ]
    assert [item.judgment_level for item in judgments] == [
        "directional_gap",
        "competitive",
        "no_external_reference",
    ]
    assert judgments[0].reference_range == (0.35, 0.40)
    assert judgments[1].reference_range == (0.35, 0.58)
    assert judgments[2].reference_range is None


def test_evaluation_runner_uses_effective_input_level_from_session_manifest(tmp_path: Path) -> None:
    sessions_root = tmp_path / "sessions"
    _write_sessions(sessions_root)
    mapping_path = sessions_root / "case-001" / "diff_only" / "mapping.json"
    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    mapping["coverage_status"] = "covered"
    mapping_path.write_text(json.dumps(mapping), encoding="utf-8")

    report = run_requirement_ablation(
        MANIFEST,
        sessions_root=sessions_root,
        json_output=tmp_path / "report.json",
        markdown_output=tmp_path / "report.md",
    )

    assert [(item.case_id, item.mode) for item in report.aggregate.failed_cases] == [
        ("case-001", "diff_only")
    ]


def test_requirement_ablation_writes_auditable_case_and_aggregate_reports(
    tmp_path: Path,
) -> None:
    json_output = tmp_path / "evaluation.json"
    markdown_output = tmp_path / "evaluation.md"
    sessions_root = tmp_path / "sessions"
    _write_sessions(sessions_root)

    report = run_requirement_ablation(
        MANIFEST,
        sessions_root=sessions_root,
        json_output=json_output,
        markdown_output=markdown_output,
    )

    persisted = json.loads(json_output.read_text(encoding="utf-8"))
    assert persisted == report.model_dump(mode="json")
    assert report.ablation == "requirement"
    assert report.sample_size == len(report.cases)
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
    assert report.aggregate.conservative_degradation_cases == [
        "case-001:diff_only",
        "case-002:requirement_diff",
    ]
    assert len(report.aggregate.below_release_gate_cases) == report.sample_size * 2
    assert report.aggregate.hypothesis_status in {"supported", "not_supported"}
    assert (
        f"Only {report.sample_size} public cases; results are directional, not statistically significant."
        in report.limitations
    )

    markdown = markdown_output.read_text(encoding="utf-8")
    assert "deterministic offline proxy" in markdown
    assert "Diff-only" in markdown
    assert "Requirement+Diff" in markdown
    assert "## 聚合指标" in markdown
    assert "## 分项能力判断" in markdown
    assert "CoEST traceability benchmarks" in markdown
    assert "`directional_gap`" in markdown
    assert "Schema Failure Rate" in markdown
    assert "Requirement capability labels" in markdown
    assert "`not_labeled` and `not_comparable_language`" in markdown
    assert "## 证据审计" in markdown
    assert "样本量限制" in markdown
    assert "真实 Reviewer 时间实验" in markdown
    assert "不能证明节省 30%" in markdown
    assert "已节省 30%" not in markdown
    expected_runs = report.sample_size * 2
    assert f"成功运行：{expected_runs}/{expected_runs}" in markdown
    assert "Pipeline 保守降级：case-001:diff_only, case-002:requirement_diff" in markdown
    assert "评估未过 Release Gate" in markdown
    assert "失败运行：无" in markdown
    assert "宁可少说、不乱说" in markdown


def test_requirement_ablation_scores_only_the_explicit_case_subset(tmp_path: Path) -> None:
    sessions_root = tmp_path / "sessions"
    _write_sessions(sessions_root)

    report = run_requirement_ablation(
        MANIFEST,
        sessions_root=sessions_root,
        json_output=tmp_path / "report.json",
        markdown_output=tmp_path / "report.md",
        case_ids={"case-001", "case-003"},
    )

    assert report.sample_size == 2
    assert [case.case_id for case in report.cases] == ["case-001", "case-003"]
    assert report.aggregate.failed_cases == []


def test_requirement_ablation_aggregates_capability_metrics_by_mode(tmp_path: Path) -> None:
    sessions_root = tmp_path / "sessions"
    _write_sessions(sessions_root)

    report = run_requirement_ablation(
        MANIFEST,
        sessions_root=sessions_root,
        json_output=tmp_path / "report.json",
        markdown_output=tmp_path / "report.md",
    )

    capabilities = report.aggregate.requirement_capabilities_by_mode["diff_only"]
    assert capabilities.explicit_label_status == "available"
    assert capabilities.explicit_requirement_recall == 0.0
    assert capabilities.code_derived_label_status == "available"
    assert capabilities.semantic_constraint_recall is not None
    assert capabilities.inferred_constraint_precision is None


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


def test_metrics_are_computed_from_agent_session_outputs_not_raw_inputs(tmp_path: Path) -> None:
    sessions_root = tmp_path / "sessions"
    _write_sessions(sessions_root)

    report = run_requirement_ablation(
        MANIFEST,
        sessions_root=sessions_root,
        json_output=tmp_path / "report.json",
        markdown_output=tmp_path / "report.md",
    )

    assert all(
        run.metrics.requirement_recall < 1.0
        for case in report.cases
        for run in case.runs
    )
    assert all(run.cost.inference_calls == 4 for case in report.cases for run in case.runs)
    assert all(run.cost.schema_failures == 1 for case in report.cases for run in case.runs)


def test_mapping_precision_counts_only_files_cited_by_mapping_claims() -> None:
    patch = "".join(
        f"diff --git a/{path} b/{path}\n--- a/{path}\n+++ b/{path}\n"
        "@@ -1 +1 @@\n-old\n+new\n"
        for path in ("expected_a.py", "expected_b.py", "noise_c.py", "noise_d.py")
    )
    evidence = [
        CodeEvidence(
            evidence_id=f"EV-HUNK-{index:03d}",
            file_path=path,
            line_start=1,
            line_end=1,
            source="diff",
            excerpt_hash="sha256:" + f"{index:x}" * 64,
        )
        for index, path in enumerate(
            ("expected_a.py", "expected_b.py", "noise_c.py", "noise_d.py"),
            start=1,
        )
    ]
    requirement_claim = Claim(
        value="Change the two expected files.",
        confidence=0.8,
        basis="inferred",
        evidence_ids=["EV-REQ-INPUT"],
    )
    mapping_claim = Claim(
        value="The expected files implement the requirement.",
        confidence=0.8,
        basis="inferred",
        evidence_ids=["EV-REQ-INPUT", "EV-HUNK-001", "EV-HUNK-002"],
    )
    outputs = SessionOutputs(
        requirement=RequirementSet(claims=[requirement_claim]),
        mapping=MappingResult(
            claims=[mapping_claim], evidence=evidence, coverage_status="covered"
        ),
        risk=RiskAssessment(
            attention_priority="P2",
            security_severity="not_applicable",
        ),
        metrics=ToolLoopMetrics(
            structured_action_attempts=3,
            schema_validation_failures=0,
            schema_validation_failure_rate=0.0,
            repair_retries=0,
            repair_retry_rate=0.0,
            tool_calls=0,
        ),
    )
    case = {
        "input": {"patch": patch},
        "ground_truth": {
            "requirement_points": [{"statement": "Change the two expected files."}],
            "mapping": [
                {"file_path": "expected_a.py"},
                {"file_path": "expected_b.py"},
            ],
            "review_focus": [],
        },
    }

    result = _evaluate(case, "requirement_diff", outputs)

    assert result.metrics.mapping_precision == 1.0


def test_requirement_capabilities_separate_explicit_and_code_derived_labels() -> None:
    claims = [
        Claim(
            value="Only administrators may delete a script.",
            confidence=0.9,
            basis="explicit",
            evidence_ids=["EV-REQ-INPUT"],
        ),
        Claim(
            value="The delete handler must reject read-only API tokens.",
            confidence=0.8,
            basis="inferred",
            evidence_ids=["EV-HUNK-001"],
        ),
    ]

    metrics = evaluate_requirement_capabilities(
        claims,
        explicit_points=["Only administrators may delete a script."],
        code_derived_constraints=["The delete handler must reject read-only API tokens."],
    )

    assert metrics.explicit_requirement_recall == 1.0
    assert metrics.semantic_constraint_recall == 1.0
    assert metrics.inferred_constraint_precision == 1.0
    assert metrics.code_derived_label_status == "available"


def test_historical_reclassification_keeps_only_case_008_in_explicit_scoring() -> None:
    case_008 = json.loads((ROOT / "datasets/showcase/case-008.json").read_text(encoding="utf-8"))
    case_001 = json.loads((ROOT / "datasets/showcase/case-001.json").read_text(encoding="utf-8"))

    assert explicit_requirement_points_for_case(case_008) == [
        (
            "Click should stop depending on and initializing Colorama while continuing ANSI-styled "
            "terminal output on supported Windows versions."
        )
    ]
    assert explicit_requirement_points_for_case(case_001) is None


def test_requirement_capabilities_marks_missing_or_cross_language_labels_unscored() -> None:
    claims = [
        Claim(
            value="The handler must reject read-only API tokens.",
            confidence=0.8,
            basis="inferred",
            evidence_ids=["EV-HUNK-001"],
        )
    ]

    missing_explicit = evaluate_requirement_capabilities(
        claims,
        explicit_points=None,
        code_derived_constraints=None,
    )
    assert missing_explicit.explicit_requirement_recall is None
    assert missing_explicit.explicit_label_status == "not_labeled"
    assert missing_explicit.code_derived_label_status == "not_labeled"

    cross_language = evaluate_requirement_capabilities(
        claims,
        explicit_points=None,
        code_derived_constraints=["处理程序必须拒绝只读 API 令牌。"],
        code_derived_labels_comparable=False,
    )
    assert cross_language.semantic_constraint_recall is None
    assert cross_language.inferred_constraint_precision is None
    assert cross_language.code_derived_label_status == "not_comparable_language"


def test_requirement_capabilities_scores_human_reviewed_english_equivalents() -> None:
    claims = [
        Claim(
            value="Click must not depend on Colorama as a Windows dependency or use its ANSI-wrapping helper.",
            confidence=0.8,
            basis="inferred",
            evidence_ids=["EV-HUNK-001"],
        )
    ]

    metrics = evaluate_requirement_capabilities(
        claims,
        explicit_points=None,
        code_derived_constraints=[
            "Click must not depend on Colorama as a Windows dependency or use its ANSI-wrapping helper."
        ],
        code_derived_labels_comparable=True,
    )

    assert metrics.semantic_constraint_recall == 1.0
    assert metrics.inferred_constraint_precision == 1.0
    assert metrics.code_derived_label_status == "available"


def test_requirement_capabilities_leaves_precision_unscored_when_no_inferred_constraint() -> None:
    claims = [
        Claim(
            value="Only author-provided requirements are available.",
            confidence=0.8,
            basis="explicit",
            evidence_ids=["EV-REQ-INPUT"],
        )
    ]

    metrics = evaluate_requirement_capabilities(
        claims,
        explicit_points=None,
        code_derived_constraints=["Click must not depend on Colorama."],
    )

    assert metrics.semantic_constraint_recall == 0.0
    assert metrics.inferred_constraint_precision is None


def test_runner_uses_reviewed_english_equivalent_instead_of_chinese_constraint() -> None:
    outputs = SessionOutputs(
        requirement=RequirementSet(
            claims=[
                Claim(
                    value="No author requirement is available.",
                    confidence=0.8,
                    basis="explicit",
                    evidence_ids=["EV-REQ-INPUT"],
                )
            ]
        ),
        mapping=MappingResult(
            claims=[
                Claim(
                    value="Click no longer depends on Colorama.",
                    confidence=0.8,
                    basis="inferred",
                    evidence_ids=["EV-REQ-INPUT", "EV-HUNK-001"],
                )
            ],
            evidence=[
                CodeEvidence(
                    evidence_id="EV-HUNK-001",
                    file_path="pyproject.toml",
                    line_start=1,
                    line_end=1,
                    source="diff",
                    excerpt_hash="sha256:" + "a" * 64,
                )
            ],
            coverage_status="covered",
        ),
        risk=RiskAssessment(
            attention_priority="P2",
            security_severity="not_applicable",
        ),
        metrics=ToolLoopMetrics(
            structured_action_attempts=1,
            schema_validation_failures=0,
            schema_validation_failure_rate=0.0,
            repair_retries=0,
            repair_retry_rate=0.0,
            tool_calls=0,
        ),
    )
    case = {
        "input": {
            "patch": (
                "diff --git a/pyproject.toml b/pyproject.toml\n"
                "--- a/pyproject.toml\n+++ b/pyproject.toml\n@@ -1 +1 @@\n-Colorama\n+none\n"
            )
        },
        "ground_truth": {
            "requirement_label_origin": "code_derived",
            "requirement_points": [],
            "mapping": [],
            "review_focus": [],
            "code_semantics": {
                "status": "blind_frozen",
                "annotation_language": "zh",
                "constraints": [
                    {
                        "statement": "Click 不再依赖 Colorama。",
                        "english_equivalent": "Click must not depend on Colorama.",
                    }
                ],
            },
        },
    }

    result = _evaluate(case, "requirement_diff", outputs)

    assert result.requirement_capabilities.code_derived_label_status == "available"


def test_one_failed_session_is_recorded_without_aborting_other_runs(tmp_path: Path) -> None:
    sessions_root = tmp_path / "sessions"
    _write_sessions(sessions_root, skip=("case-002", "diff_only"))

    report = run_requirement_ablation(
        MANIFEST,
        sessions_root=sessions_root,
        json_output=tmp_path / "report.json",
        markdown_output=tmp_path / "report.md",
    )

    assert len(report.cases) == report.sample_size
    assert sum(len(case.runs) for case in report.cases) == report.sample_size * 2 - 1
    failure = report.aggregate.failed_cases[0]
    assert failure.case_id == "case-002"
    assert failure.mode == "diff_only"
    assert failure.error_type == "FileNotFoundError"


def test_invalid_session_schema_is_recorded_without_aborting_batch(tmp_path: Path) -> None:
    sessions_root = tmp_path / "sessions"
    _write_sessions(sessions_root)
    invalid_risk = sessions_root / "case-001" / "diff_only" / "risk.json"
    invalid_risk.write_text('{"top_review_focus":"not-a-list"}', encoding="utf-8")

    report = run_requirement_ablation(
        MANIFEST,
        sessions_root=sessions_root,
        json_output=tmp_path / "report.json",
        markdown_output=tmp_path / "report.md",
    )

    assert sum(len(case.runs) for case in report.cases) == report.sample_size * 2 - 1
    failure = report.aggregate.failed_cases[0]
    assert failure.case_id == "case-001"
    assert failure.mode == "diff_only"
    assert failure.error_type == "ValidationError"


def test_runner_reuses_dataset_validation_and_rejects_tampered_sha(tmp_path: Path) -> None:
    dataset = tmp_path / "dataset"
    shutil.copytree(MANIFEST.parent, dataset)
    manifest = dataset / "manifest.jsonl"
    entries = [json.loads(line) for line in manifest.read_text(encoding="utf-8").splitlines()]
    entries[0]["case_sha256"] = "0" * 64
    manifest.write_text(
        "\n".join(json.dumps(item) for item in entries) + "\n", encoding="utf-8"
    )

    with pytest.raises(DatasetValidationError, match="SHA-256 mismatch"):
        run_requirement_ablation(
            manifest,
            sessions_root=tmp_path / "sessions",
            json_output=tmp_path / "report.json",
            markdown_output=tmp_path / "report.md",
        )
