from pathlib import Path

from pr_decision.agents.change_mapper import ChangeMapper
from pr_decision.model_provider import FakeProvider
from pr_decision.models import Claim, RequirementSet

FIXTURE_REPO = Path(__file__).parent / "fixtures" / "code_repo"
PATCH = """diff --git a/service.py b/service.py
--- a/service.py
+++ b/service.py
@@ -1,2 +1,3 @@ def refund(order):
 def refund(order):
+    validate(order)
     return order
"""


def requirements() -> RequirementSet:
    return RequirementSet(
        claims=[
            Claim(
                value="Validate refunds and preserve control behavior.",
                confidence=1.0,
                basis="explicit",
                evidence_ids=["REQ-001"],
            )
        ]
    )


def final_action() -> dict:
    return {
        "action": "final",
        "result": {
            "coverage_status": "covered",
            "claims": [
                {
                    "value": "The refund change is mapped to the selected Diff.",
                    "confidence": 0.85,
                    "basis": "tool_observed",
                    "evidence_ids": ["REQ-001", "EV-HUNK-001"],
                }
            ],
        },
        "reason": "The bounded observations are sufficient.",
    }


def test_change_mapper_registers_tools_in_the_shared_action_loop() -> None:
    provider = FakeProvider(
        [
            {
                "action": "call_tool",
                "tool_name": "find_callers",
                "arguments": {"symbol": "refund"},
                "reason": "Inspect possible one-level callers.",
            },
            {
                "action": "call_tool",
                "tool_name": "check_control_nearby",
                "arguments": {
                    "file_path": "controls.py",
                    "line_start": 2,
                    "line_end": 4,
                    "window": 1,
                },
                "reason": "Observe nearby controls without inferring a vulnerability.",
            },
            final_action(),
        ]
    )

    result = ChangeMapper(provider=provider, repo_root=FIXTURE_REPO).run(
        requirements=requirements(),
        patch=PATCH,
        input_level="L1",
        max_tokens=100,
    )

    assert result.status == "completed"
    assert [event.action for event in result.trace] == ["call_tool", "call_tool", "final"]
    assert [event.tool_name for event in result.trace[:2]] == [
        "find_callers",
        "check_control_nearby",
    ]
    assert result.metrics.tool_calls == 2
    assert result.mapping is not None
    assert any(item.source == "repo_tool" for item in result.mapping.evidence)


def test_change_mapper_can_finish_without_tools_even_when_they_are_registered() -> None:
    provider = FakeProvider([final_action()])
    result = ChangeMapper(
        provider=provider,
        repo_root=FIXTURE_REPO,
    ).run(
        requirements=requirements(),
        patch=PATCH,
        input_level="L1",
        max_tokens=100,
    )

    assert [event.action for event in result.trace] == ["final"]
    assert result.metrics.tool_calls == 0


def test_change_mapper_prompt_defines_when_to_consider_each_tool() -> None:
    provider = FakeProvider([final_action()])

    ChangeMapper(provider=provider, repo_root=FIXTURE_REPO).run(
        requirements=requirements(),
        patch=PATCH,
        input_level="L1",
        max_tokens=100,
    )

    prompt = provider.contexts[0][0]["content"]["system_prompt"]
    assert "Before returning `final`, explicitly decide whether either registered tool" in prompt
    assert "public or reused Python function, method, or class" in prompt
    assert all(
        trigger in prompt
        for trigger in (
            "authorization",
            "permissions",
            "state transitions",
            "idempotency",
            "transactions",
            "input/file/path validation",
        )
    )
    assert "state why the selected Diff evidence is sufficient without caller or control" in prompt


def test_change_mapper_prompt_documents_find_callers_symbol_contract() -> None:
    provider = FakeProvider([final_action()])

    ChangeMapper(provider=provider, repo_root=FIXTURE_REPO).run(
        requirements=requirements(),
        patch=PATCH,
        input_level="L1",
        max_tokens=100,
    )

    prompt = provider.contexts[0][0]["content"]["system_prompt"]
    assert "directly from known evidence" in prompt
    assert "Never invent or guess a symbol" in prompt
    assert '{"symbol": "refund"}' in prompt
    assert '{"symbol": "PaymentService.refund()"}' in prompt


def test_change_mapper_preflight_rejects_symbol_absent_from_selected_diff_before_tool_call() -> None:
    provider = FakeProvider(
        [
            {
                "action": "call_tool",
                "tool_name": "find_callers",
                "arguments": {"symbol": "invented_symbol"},
                "reason": "Inspect callers for the changed function.",
            },
            {
                "action": "call_tool",
                "tool_name": "find_callers",
                "arguments": {"symbol": "refund"},
                "reason": "Retry with the function name present in the Diff.",
            },
            final_action(),
        ]
    )

    result = ChangeMapper(provider=provider, repo_root=FIXTURE_REPO).run(
        requirements=requirements(),
        patch=PATCH,
        input_level="L1",
        max_tokens=100,
    )

    assert result.status == "completed"
    assert result.metrics.tool_calls == 1
    assert result.metrics.tool_argument_repairs == 1
    assert result.metrics.tool_preflight_rejections == 1
    assert result.trace[0].policy_result == "rejected"
    assert result.trace[0].tool_result_summary is not None
    assert "invented_symbol" in result.trace[0].tool_result_summary
    assert "EV-HUNK-001" in result.trace[0].tool_result_summary
    assert result.trace[1].tool_name == "find_callers"
    assert result.trace[1].arguments == {"symbol": "refund"}
    assert result.trace[1].policy_result == "accepted"
    repair_context = provider.contexts[1][-1]
    assert repair_context["type"] == "tool_result"
    assert repair_context["status"] == "rejected"
    assert "invented_symbol" in repair_context["summary"]


def test_change_mapper_exposes_registered_tool_contracts_to_the_model() -> None:
    provider = FakeProvider([final_action()])

    ChangeMapper(provider=provider, repo_root=FIXTURE_REPO).run(
        requirements=requirements(),
        patch=PATCH,
        input_level="L1",
        max_tokens=100,
    )

    contracts = provider.contexts[0][0]["content"]["tool_contracts"]
    by_name = {item["tool_name"]: item for item in contracts}
    assert by_name["find_callers"]["correct_example"] == {"symbol": "url_for"}
    assert by_name["check_control_nearby"]["correct_example"] == {
        "file_path": "aiohttp/web_urldispatcher.py",
        "line_start": 573,
        "line_end": 586,
        "window": 5,
    }
    assert by_name["check_control_nearby"]["incorrect_examples"]


def test_change_mapper_prompt_prioritizes_control_checks_for_path_security() -> None:
    provider = FakeProvider([final_action()])

    ChangeMapper(provider=provider, repo_root=FIXTURE_REPO).run(
        requirements=requirements(),
        patch=PATCH,
        input_level="L1",
        max_tokens=100,
    )

    prompt = " ".join(provider.contexts[0][0]["content"]["system_prompt"].split())
    assert "Decide which material uncertainty must be resolved first" in prompt
    assert "path traversal, symlink handling, or path normalization" in prompt
    assert "prioritize `check_control_nearby` over `find_callers`" in prompt
    assert "call both only when both uncertainties remain material" in prompt


def test_non_python_tool_input_degrades_safely_without_aborting_the_loop() -> None:
    provider = FakeProvider(
        [
            {
                "action": "call_tool",
                "tool_name": "check_control_nearby",
                "arguments": {
                    "file_path": "notes.txt",
                    "line_start": 1,
                    "line_end": 1,
                },
                "reason": "Request an observation for an unsupported file.",
            },
            final_action(),
        ]
    )

    result = ChangeMapper(provider=provider, repo_root=FIXTURE_REPO).run(
        requirements=requirements(),
        patch=PATCH,
        input_level="L1",
        max_tokens=100,
    )

    assert result.status == "completed"
    assert result.trace[0].policy_result == "accepted"
    assert '"status": "degraded"' in result.trace[0].tool_result_summary
    assert result.limitations == ["path_policy_rejected"]
