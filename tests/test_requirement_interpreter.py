from pr_decision.agents.requirement import RequirementInterpreter
from pr_decision.model_provider import FakeProvider


def final_action(*, basis: str, source_id: str, value: str) -> dict:
    return {
        "action": "final",
        "result": {
            "points": [
                {
                    "requirement_id": "REQ-001",
                    "statement": {
                        "value": value,
                        "confidence": 0.9,
                        "basis": basis,
                        "evidence_ids": [source_id],
                    },
                    "acceptance_criteria": [
                        {
                            "given": "The stated precondition",
                            "when": "The requested behavior occurs",
                            "then": "The expected result is observable",
                        }
                    ],
                }
            ]
        },
        "reason": "The requirement output is ready.",
    }


def test_l1_requirement_output_is_traceable_without_a_tool_call() -> None:
    provider = FakeProvider(
        [
            {
                "action": "final",
                "result": {
                    "points": [
                        {
                            "requirement_id": "REQ-001",
                            "statement": {
                                "value": "Only administrators can issue refunds.",
                                "confidence": 0.95,
                                "basis": "explicit",
                                "evidence_ids": ["REQ-SOURCE-001"],
                            },
                            "acceptance_criteria": [
                                {
                                    "given": "A signed-in non-administrator",
                                    "when": "The user requests a refund",
                                    "then": "The request is denied",
                                }
                            ],
                        }
                    ]
                },
                "reason": "The formal requirement is sufficient.",
            }
        ]
    )

    result = RequirementInterpreter(provider=provider).run(
        input_level="L1",
        requirement_text="Only administrators can issue refunds.",
        source_evidence_id="REQ-SOURCE-001",
    )

    assert result.status == "completed"
    assert result.requirement_set is not None
    assert result.requirement_set.points[0].statement.basis == "explicit"
    assert result.requirement_set.points[0].statement.confidence == 0.95
    assert result.requirement_set.points[0].statement.evidence_ids == [
        "REQ-SOURCE-001"
    ]
    assert [event.action for event in result.trace] == ["final"]
    assert result.metrics.tool_calls == 0


def test_model_can_choose_different_action_sequences_for_two_cases() -> None:
    high_risk = RequirementInterpreter(
        provider=FakeProvider(
            [
                {
                    "action": "call_tool",
                    "tool_name": "lookup_risk_pattern",
                    "arguments": {"query": "refund authorization constraints"},
                    "reason": "The sensitive action lacks explicit failure behavior.",
                },
                final_action(
                    basis="explicit",
                    source_id="REQ-HIGH-001",
                    value="Only administrators can issue refunds.",
                ),
            ]
        )
    ).run(
        input_level="L1",
        requirement_text="Only administrators can issue refunds.",
        source_evidence_id="REQ-HIGH-001",
    )
    ordinary = RequirementInterpreter(
        provider=FakeProvider(
            [
                final_action(
                    basis="inferred",
                    source_id="REQ-ORDINARY-001",
                    value="The profile display name can be updated.",
                )
            ]
        )
    ).run(
        input_level="L2",
        requirement_text="Allow changing the profile display name.",
        source_evidence_id="REQ-ORDINARY-001",
    )

    assert [event.action for event in high_risk.trace] == ["call_tool", "final"]
    assert high_risk.trace[0].tool_name == "lookup_risk_pattern"
    assert "authorization-sensitive-action" in high_risk.trace[0].tool_result_summary
    assert [event.action for event in ordinary.trace] == ["final"]
    assert ordinary.requirement_set is not None
    assert ordinary.requirement_set.points[0].statement.basis == "inferred"


def test_tool_budget_exhaustion_returns_a_limitation() -> None:
    tool_action = {
        "action": "call_tool",
        "tool_name": "lookup_risk_pattern",
        "arguments": {"query": "refund authorization"},
        "reason": "Request another bounded pattern lookup.",
    }
    result = RequirementInterpreter(
        provider=FakeProvider([tool_action, tool_action, tool_action, tool_action])
    ).run(
        input_level="L1",
        requirement_text="Only administrators can issue refunds.",
        source_evidence_id="REQ-SOURCE-001",
    )

    assert result.status == "degraded"
    assert result.requirement_set is None
    assert result.limitations == ["Tool call budget exhausted."]
    assert result.metrics.tool_calls == 3
    assert [event.policy_result for event in result.trace] == [
        "accepted",
        "accepted",
        "accepted",
        "rejected",
    ]
