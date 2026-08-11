import json
from pathlib import Path

from pr_decision.agents.change_mapper import MappingFinalOutput
from pr_decision.model_provider import DeepSeekProvider, FakeProvider, probe_provider
from pr_decision.models import (
    Claim,
    CodeEvidence,
    MappingResult,
    RequirementSet,
    RiskAssessment,
)
from pr_decision.session_store import SessionStore
from pr_decision.tool_loop import RegisteredTool, ToolArgumentContract, ToolLoop
from pr_decision.tools.python_callers import FindCallersArgs


def _validate_mapping_final(payload):
    return MappingFinalOutput.model_validate(payload).model_dump(mode="json")


def test_deepseek_provider_returns_project_json_without_vendor_tool_calls(monkeypatch) -> None:
    class Response:
        def read(self) -> bytes:
            return b'{"choices":[{"message":{"content":"{\\"action\\":\\"final\\",\\"result\\":{\\"ok\\":true},\\"reason\\":\\"Done.\\"}"}}]}'

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

    observed_urls: list[str] = []

    def open_request(request, **_kwargs):
        observed_urls.append(request.full_url)
        return Response()

    monkeypatch.setattr("pr_decision.model_provider.urlopen", open_request)
    provider = DeepSeekProvider(api_key="test-key")

    assert provider.generate([{"type": "input", "content": {}}]) == {
        "action": "final",
        "result": {"ok": True},
        "reason": "Done.",
    }
    assert observed_urls == ["https://api.deepseek.com/v1/chat/completions"]


def test_fake_provider_calls_a_tool_then_returns_final_result() -> None:
    provider = FakeProvider(
        [
            {
                "action": "call_tool",
                "tool_name": "lookup",
                "arguments": {"query": "payments"},
                "reason": "Need evidence.",
            },
            {
                "action": "final",
                "result": {"answer": "review payment handling"},
                "reason": "Evidence is sufficient.",
            },
        ]
    )
    loop = ToolLoop(
        provider=provider,
        tools={"lookup": lambda arguments: {"match": arguments["query"]}},
        max_tool_calls=2,
    )

    result = loop.run({"task": "review"})

    assert result.status == "completed"
    assert result.final_result == {"answer": "review payment handling"}
    assert result.metrics.model_dump() == {
        "structured_action_attempts": 2,
        "schema_validation_failures": 0,
        "schema_validation_failure_rate": 0.0,
        "repair_retries": 0,
        "repair_retry_rate": 0.0,
        "tool_argument_repairs": 0,
        "tool_argument_repair_rate": 0.0,
        "tool_preflight_rejections": 0,
        "tool_calls": 1,
    }
    assert [event.action for event in result.trace] == ["call_tool", "final"]
    assert result.trace[0].tool_result_summary == '{"match": "payments"}'
    assert all(event.elapsed_ms >= 0 for event in result.trace)


def test_retries_one_schema_failure_then_completes() -> None:
    provider = FakeProvider(
        [
            {"action": "call_tool", "tool_name": "lookup"},
            {
                "action": "final",
                "result": {"answer": "repaired"},
                "reason": "Schema repaired.",
            },
        ]
    )

    result = ToolLoop(provider=provider, tools={}).run({})

    assert result.status == "completed"
    assert result.metrics.schema_validation_failures == 1
    assert result.metrics.repair_retries == 1
    assert result.metrics.schema_validation_failure_rate == 0.5
    assert result.metrics.repair_retry_rate == 0.5
    assert result.trace[0].schema_valid is False
    assert result.trace[1].repair_retry is True


def test_degrades_after_schema_repair_also_fails() -> None:
    provider = FakeProvider([{"bad": 1}, {"still_bad": 2}])

    result = ToolLoop(provider=provider, tools={}).run({})

    assert result.status == "degraded"
    assert result.final_result is None
    assert "Schema" in result.limitation
    assert result.metrics.schema_validation_failures == 2
    assert result.metrics.repair_retries == 1


def test_retries_invalid_final_schema_and_preserves_first_error_details() -> None:
    provider = FakeProvider(
        [
            {
                "action": "final",
                "result": {
                    "claims": [
                        {
                            "value": "Maps the requirement.",
                            "confidence": 0.8,
                            "basis": "not_assessable",
                            "evidence_ids": ["EV-HUNK-001"],
                        }
                    ],
                    "coverage_status": "covered",
                },
                "reason": "Initial result.",
            },
            {
                "action": "final",
                "result": {
                    "claims": [
                        {
                            "value": "Maps the requirement.",
                            "confidence": 0.8,
                            "basis": "explicit",
                            "evidence_ids": ["EV-HUNK-001"],
                        }
                    ],
                    "coverage_status": "covered",
                },
                "reason": "Corrected field placement.",
            },
        ]
    )

    result = ToolLoop(provider=provider, tools={}).run(
        {}, final_validator=_validate_mapping_final
    )

    assert result.status == "completed"
    assert result.metrics.schema_validation_failures == 1
    assert result.metrics.repair_retries == 1
    assert result.trace[0].failure_category == "final_output_schema"
    assert "basis" in result.trace[0].validation_error
    assert "literal_error" in result.trace[0].validation_error
    assert result.trace[1].repair_retry is True
    repair_instruction = provider.contexts[1][-1]
    assert repair_instruction["type"] == "schema_repair"
    assert "basis" in repair_instruction["content"]
    assert "literal_error" in repair_instruction["content"]


def test_retries_final_contract_failure_without_erasing_fabricated_evidence() -> None:
    provider = FakeProvider(
        [
            {
                "action": "final",
                "result": {"evidence_ids": ["EV-INVENTED"]},
                "reason": "Initial result.",
            },
            {
                "action": "final",
                "result": {"evidence_ids": ["EV-HUNK-001"]},
                "reason": "Corrected evidence.",
            },
        ]
    )

    def validate_evidence(payload):
        if payload["evidence_ids"] != ["EV-HUNK-001"]:
            raise ValueError("risk focus cites unknown evidence: EV-INVENTED")
        return payload

    result = ToolLoop(provider=provider, tools={}).run(
        {}, final_validator=validate_evidence
    )

    assert result.status == "completed"
    assert result.trace[0].failure_category == "final_output_contract"
    assert result.trace[0].validation_error == (
        "risk focus cites unknown evidence: EV-INVENTED"
    )
    assert result.metrics.schema_validation_failures == 1
    assert result.metrics.repair_retries == 1


def test_degrades_when_model_requests_an_unknown_tool() -> None:
    provider = FakeProvider(
        [
            {
                "action": "call_tool",
                "tool_name": "unknown",
                "arguments": {},
                "reason": "Try an unavailable tool.",
            }
        ]
    )

    result = ToolLoop(provider=provider, tools={}).run({})

    assert result.status == "degraded"
    assert "unknown tool" in result.limitation
    assert result.trace[0].policy_result == "rejected"


def test_registered_tool_rejects_invalid_symbol_with_actionable_feedback() -> None:
    contract = ToolArgumentContract(
        schema=FindCallersArgs,
        usage="symbol must be a bare Python identifier without a dot or parentheses.",
        correct_example={"symbol": "url_for"},
        incorrect_examples=[
            {"arguments": {"symbol": "StaticResource.url_for"}, "why": "class prefix"},
            {"arguments": {"symbol": "url_for()"}, "why": "call expression"},
        ],
    )

    for invalid_symbol in ("StaticResource.url_for", "url_for()"):
        provider = FakeProvider(
            [
                {
                    "action": "call_tool",
                    "tool_name": "find_callers",
                    "arguments": {"symbol": invalid_symbol},
                    "reason": "Inspect callers.",
                },
                {
                    "action": "call_tool",
                    "tool_name": "find_callers",
                    "arguments": {"symbol": invalid_symbol},
                    "reason": "The prior correction did not resolve the format error.",
                },
            ]
        )
        result = ToolLoop(
            provider=provider,
            tools={
                "find_callers": RegisteredTool(
                    handler=lambda arguments: {"unexpected": arguments},
                    contract=contract,
                )
            },
        ).run({"task": "review"})

        assert result.status == "degraded"
        assert result.trace[0].policy_result == "rejected"
        assert invalid_symbol in result.limitation
        assert "bare Python identifier" in result.limitation
        assert '{"symbol": "url_for"}' in result.limitation
        assert "invalid_symbol" not in result.limitation
        tool_contract = provider.contexts[0][0]["content"]["tool_contracts"][0]
        assert tool_contract["correct_example"] == {"symbol": "url_for"}
        assert len(tool_contract["incorrect_examples"]) == 2


def test_retries_invalid_tool_arguments_without_consuming_tool_call_budget() -> None:
    provider = FakeProvider(
        [
            {
                "action": "call_tool",
                "tool_name": "find_callers",
                "arguments": {"symbol": "StaticResource.url_for"},
                "reason": "Inspect callers for the changed method.",
            },
            {
                "action": "call_tool",
                "tool_name": "find_callers",
                "arguments": {"symbol": "url_for"},
                "reason": "Retry with the bare identifier from the feedback.",
            },
            {
                "action": "final",
                "result": {"answer": "caller evidence collected"},
                "reason": "The tool observation is sufficient.",
            },
        ]
    )
    loop = ToolLoop(
        provider=provider,
        tools={
            "find_callers": RegisteredTool(
                handler=lambda arguments: {"symbol": arguments["symbol"]},
                contract=ToolArgumentContract(
                    schema=FindCallersArgs,
                    usage="symbol must be a bare Python identifier.",
                    correct_example={"symbol": "url_for"},
                    incorrect_examples=[],
                ),
            )
        },
        max_tool_calls=1,
    )

    result = loop.run({"task": "review StaticResource.url_for"})

    assert result.status == "completed"
    assert result.metrics.tool_calls == 1
    assert result.metrics.tool_argument_repairs == 1
    assert [event.policy_result for event in result.trace] == [
        "rejected",
        "accepted",
        "accepted",
    ]
    assert result.trace[1].repair_retry is True
    repair_context = provider.contexts[1][-1]
    assert repair_context["type"] == "tool_result"
    assert repair_context["status"] == "rejected"
    assert "StaticResource.url_for" in repair_context["summary"]
    assert '{"symbol": "url_for"}' in repair_context["summary"]


def test_degrades_after_one_invalid_tool_argument_repair_attempt() -> None:
    provider = FakeProvider(
        [
            {
                "action": "call_tool",
                "tool_name": "find_callers",
                "arguments": {"symbol": "StaticResource.url_for"},
                "reason": "Inspect callers.",
            },
            {
                "action": "call_tool",
                "tool_name": "find_callers",
                "arguments": {"symbol": "url_for()"},
                "reason": "Attempted correction.",
            },
        ]
    )
    loop = ToolLoop(
        provider=provider,
        tools={
            "find_callers": RegisteredTool(
                handler=lambda arguments: {"unexpected": arguments},
                contract=ToolArgumentContract(
                    schema=FindCallersArgs,
                    usage="symbol must be a bare Python identifier.",
                    correct_example={"symbol": "url_for"},
                    incorrect_examples=[],
                ),
            )
        },
    )

    result = loop.run({"task": "review"})

    assert result.status == "degraded"
    assert result.metrics.tool_calls == 0
    assert result.metrics.tool_argument_repairs == 1
    assert len(provider.contexts) == 2
    assert result.trace[1].repair_retry is True
    assert "repair budget exhausted" in result.limitation


def test_degrades_when_tool_budget_is_exhausted() -> None:
    tool_action = {
        "action": "call_tool",
        "tool_name": "lookup",
        "arguments": {},
        "reason": "Need another observation.",
    }
    provider = FakeProvider([tool_action, tool_action])

    result = ToolLoop(
        provider=provider,
        tools={"lookup": lambda arguments: arguments},
        max_tool_calls=1,
    ).run({})

    assert result.status == "degraded"
    assert "budget" in result.limitation
    assert result.metrics.tool_calls == 1


def test_probe_reports_structured_action_capability() -> None:
    capability = probe_provider(
        FakeProvider(
            [
                {
                    "action": "final",
                    "result": {"probe": "ok"},
                    "reason": "Probe complete.",
                }
            ]
        )
    )

    assert capability.structured_action_supported is True
    assert capability.provider == "fake"


def test_session_store_persists_real_trace_and_metrics(tmp_path: Path) -> None:
    loop_result = ToolLoop(
        provider=FakeProvider(
            [{"action": "final", "result": {"ok": True}, "reason": "Done."}]
        ),
        tools={},
    ).run({})
    claim = Claim(
        value="A claim",
        confidence=1.0,
        basis="explicit",
        evidence_ids=["EV-001"],
    )
    evidence = CodeEvidence(
        evidence_id="EV-001",
        file_path="src/example.py",
        line_start=1,
        line_end=1,
        source="diff",
        excerpt_hash="sha256:" + "a" * 64,
    )
    output_dir = tmp_path / "session"

    SessionStore(output_dir).persist(
        session_id="with-observability",
        input_level="L1",
        requirement_text="Requirement",
        patch="diff",
        requirement=RequirementSet(claims=[claim]),
        mapping=MappingResult(claims=[claim], evidence=[evidence]),
        risk=RiskAssessment(
            claims=[claim],
            reviewer_questions=[claim],
            attention_priority="P2",
            security_severity="not_applicable",
        ),
        brief="Brief",
        tool_trace=loop_result.trace,
        metrics=loop_result.metrics,
    )

    trace_line = json.loads((output_dir / "tool-trace.jsonl").read_text(encoding="utf-8"))
    metrics = json.loads((output_dir / "metrics.json").read_text(encoding="utf-8"))
    assert trace_line["action"] == "final"
    assert "tool_calls" not in trace_line
    assert metrics["structured_action_attempts"] == 1
