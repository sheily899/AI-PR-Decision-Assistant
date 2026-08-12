import json
from pathlib import Path

from pr_decision.evaluation.trace_report import (
    FailureCategory,
    build_trace_report,
    classify_failure,
    render_markdown,
)
from pr_decision.tool_trace import TraceEvent

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = PROJECT_ROOT / "tests" / "fixtures" / "autonomy_cases.json"


def test_sufficient_and_insufficient_cases_produce_different_action_sequences() -> None:
    report = build_trace_report(CASES_PATH, project_root=PROJECT_ROOT)

    sufficient = next(item for item in report.cases if item.case_id == "sufficient")
    insufficient = next(item for item in report.cases if item.case_id == "insufficient")

    assert all(agent.tool_calls == 0 for agent in sufficient.agents)
    assert all(agent.tool_calls > 0 for agent in insufficient.agents)
    assert all(
        reason
        for case in report.cases
        for agent in case.agents
        for reason in agent.reasons
    )


def test_report_aggregates_required_metrics_for_each_agent() -> None:
    report = build_trace_report(CASES_PATH, project_root=PROJECT_ROOT)

    assert {item.agent for item in report.agents} == {
        "requirement_interpreter",
        "change_mapper",
        "risk_synthesizer",
    }
    for metrics in report.agents:
        assert 0.0 <= metrics.schema_validation_failure_rate <= 1.0
        assert 0.0 <= metrics.repair_retry_rate <= 1.0
        assert metrics.tool_calls >= 1
        assert metrics.budget_exhaustions >= 0
    requirement_metrics = next(
        item for item in report.agents if item.agent == "requirement_interpreter"
    )
    assert requirement_metrics.schema_validation_failure_rate > 0
    assert requirement_metrics.repair_retry_rate > 0


def test_failure_classification_distinguishes_the_three_required_boundaries() -> None:
    invalid_model = [
        TraceEvent(
            sequence=1,
            action=None,
            schema_valid=False,
            validation_error="1 validation error",
            policy_result="not_applicable",
            elapsed_ms=0,
        )
    ]
    invalid_arguments = [
        TraceEvent(
            sequence=1,
            action="call_tool",
            tool_name="lookup",
            arguments={},
            reason="Inspect missing evidence.",
            schema_valid=True,
            policy_result="rejected",
            elapsed_ms=0,
        )
    ]
    insufficient_result = [
        TraceEvent(
            sequence=1,
            action="call_tool",
            tool_name="lookup",
            arguments={"query": "x"},
            reason="Inspect missing evidence.",
            schema_valid=True,
            policy_result="accepted",
            tool_result_summary=json.dumps(
                {"status": "degraded", "limitations": ["unsupported_input"]}
            ),
            elapsed_ms=0,
        )
    ]

    assert classify_failure(invalid_model, None) == FailureCategory.MODEL_JSON_INVALID
    assert (
        classify_failure(
            invalid_arguments,
            "Tool execution failed: InvalidRiskPatternQuery.",
        )
        == FailureCategory.TOOL_ARGUMENTS_INVALID
    )
    assert (
        classify_failure(insufficient_result, None)
        == FailureCategory.TOOL_RESULT_INSUFFICIENT
    )


def test_markdown_report_discloses_fake_provider_scope() -> None:
    report = build_trace_report(CASES_PATH, project_root=PROJECT_ROOT)

    markdown = render_markdown(report)

    assert "FakeProvider" in markdown
    assert "does not establish local model capability" in markdown
    assert "requirement_interpreter" in markdown
    assert "failure=model_json_invalid" in markdown


def test_reviewer_facing_agent_prompts_request_simplified_chinese() -> None:
    """The local workbench should receive readable Chinese prose, not a UI translation guess."""
    prompt_root = PROJECT_ROOT / "src" / "pr_decision" / "prompts"

    for filename in (
        "requirement.md",
        "change_mapper.md",
        "risk.md",
        "requirement_code_constraints.md",
    ):
        prompt = (prompt_root / filename).read_text(encoding="utf-8")
        assert "Simplified Chinese" in prompt
