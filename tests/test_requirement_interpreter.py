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


def checklist_action(*, source_id: str) -> dict:
    characteristics = [
        "functional_suitability",
        "performance_efficiency",
        "compatibility",
        "usability",
        "reliability",
        "security",
        "maintainability",
        "portability",
    ]
    return {
        "action": "final",
        "result": {
            "additional_points": [
                {
                    "requirement_id": "REQ-ISO-SECURITY",
                    "statement": {
                        "value": "External path input must be normalized before file access.",
                        "confidence": 0.82,
                        "basis": "inferred",
                        "evidence_ids": [source_id],
                    },
                    "acceptance_criteria": [
                        {
                            "given": "An external path contains traversal segments",
                            "when": "The file path is resolved",
                            "then": "The resolved path remains within the allowed root",
                        }
                    ],
                    "inference_reason": "The diff changes file access for externally supplied paths.",
                }
            ],
            "checks": [
                {
                    "characteristic": characteristic,
                    "decision": "added" if characteristic == "security" else "skipped",
                    "reason": (
                        "External path handling implies a boundary-validation requirement."
                        if characteristic == "security"
                        else "No concrete evidence supports an additional constraint in this category."
                    ),
                    "requirement_ids": ["REQ-ISO-SECURITY"]
                    if characteristic == "security"
                    else [],
                }
                for characteristic in characteristics
            ],
        },
        "reason": "The ISO 25010 checklist review is complete.",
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


def test_iso_25010_checklist_adds_grounded_inferred_requirement_points() -> None:
    provider = FakeProvider(
        [
            final_action(
                basis="inferred",
                source_id="REQ-SOURCE-001",
                value="The change must support serving static resources.",
            ),
            checklist_action(source_id="REQ-SOURCE-001"),
        ]
    )

    result = RequirementInterpreter(
        provider=provider,
        enable_iso_25010_checklist=True,
    ).run(
        input_level="L2",
        requirement_text="Safely serve static files requested by users.",
        source_evidence_id="REQ-SOURCE-001",
        diff_summary="Changed static resource path resolution in web.py.",
    )

    assert result.status == "completed"
    assert result.requirement_set is not None
    added_point = result.requirement_set.points[1]
    assert added_point.statement.basis == "inferred"
    assert added_point.statement.confidence == 0.82
    assert added_point.inference_reason == "The diff changes file access for externally supplied paths."
    assert added_point.statement.evidence_ids == ["REQ-SOURCE-001"]
    assert len(provider.contexts) == 2
    checklist_context = provider.contexts[1][0]["content"]
    assert checklist_context["diff_summary"] == "Changed static resource path resolution in web.py."
    assert len(checklist_context["initial_points"]) == 1
    assert [event.action for event in result.trace] == ["final", "final"]


def test_iso_25010_checklist_is_disabled_by_default_even_with_a_diff_summary() -> None:
    provider = FakeProvider(
        [
            final_action(
                basis="inferred",
                source_id="REQ-SOURCE-001",
                value="The change must support serving static resources.",
            )
        ]
    )

    result = RequirementInterpreter(provider=provider).run(
        input_level="L2",
        requirement_text="Safely serve static files requested by users.",
        source_evidence_id="REQ-SOURCE-001",
        diff_summary="Changed static resource path resolution in web.py.",
    )

    assert result.status == "completed"
    assert result.requirement_set is not None
    assert len(result.requirement_set.points) == 1
    assert len(provider.contexts) == 1
    assert [event.action for event in result.trace] == ["final"]


def test_code_derived_constraint_pass_is_opt_in_and_cites_only_diff_evidence() -> None:
    provider = FakeProvider(
        [
            final_action(
                basis="inferred",
                source_id="REQ-SOURCE-001",
                value="The CLI must format option defaults safely.",
            ),
            {
                "action": "final",
                "result": {
                    "points": [
                        {
                            "requirement_id": "REQ-CODE-001",
                            "statement": {
                                "value": "Only string empty defaults are rendered as quoted empty values.",
                                "confidence": 0.83,
                                "basis": "inferred",
                                "evidence_ids": ["EV-HUNK-001"],
                            },
                            "acceptance_criteria": [
                                {
                                    "given": "a non-string default object",
                                    "when": "help text is formatted",
                                    "then": "custom equality with an empty string is not invoked",
                                }
                            ],
                            "inference_reason": "The selected hunk adds a string type guard before the empty-string comparison.",
                        }
                    ]
                },
                "reason": "The Diff supports one distinct code-derived constraint.",
            },
        ]
    )

    result = RequirementInterpreter(
        provider=provider,
        enable_code_derived_constraints=True,
    ).run(
        input_level="L2",
        requirement_text="Format CLI option defaults safely.",
        source_evidence_id="REQ-SOURCE-001",
        patch=(
            "diff --git a/core.py b/core.py\n--- a/core.py\n+++ b/core.py\n"
            "@@ -1 +1 @@\n-old\n+if isinstance(default_value, str) and default_value == \"\":\n"
        ),
    )

    assert result.status == "completed"
    assert result.requirement_set is not None
    assert len(result.requirement_set.points) == 2
    code_point = result.requirement_set.points[1]
    assert code_point.statement.evidence_ids == ["EV-HUNK-001"]
    assert code_point.inference_reason is not None
    assert len(provider.contexts) == 2


def test_code_derived_constraint_pass_rejects_requirement_evidence() -> None:
    provider = FakeProvider(
        [
            final_action(
                basis="inferred",
                source_id="REQ-SOURCE-001",
                value="The CLI must format option defaults safely.",
            ),
            {
                "action": "final",
                "result": {
                    "points": [
                        {
                            "requirement_id": "REQ-CODE-001",
                            "statement": {
                                "value": "An invalid code constraint.",
                                "confidence": 0.83,
                                "basis": "inferred",
                                "evidence_ids": ["REQ-SOURCE-001"],
                            },
                            "acceptance_criteria": [
                                {"given": "x", "when": "y", "then": "z"}
                            ],
                            "inference_reason": "Incorrect evidence source.",
                        }
                    ]
                },
                "reason": "Attempt a requirement-evidence constraint.",
            },
            {
                "action": "final",
                "result": {"points": []},
                "reason": "No Diff-only constraint remains after the evidence correction.",
            },
        ]
    )

    result = RequirementInterpreter(
        provider=provider,
        enable_code_derived_constraints=True,
    ).run(
        input_level="L2",
        requirement_text="Format CLI option defaults safely.",
        source_evidence_id="REQ-SOURCE-001",
        patch="diff --git a/core.py b/core.py\n--- a/core.py\n+++ b/core.py\n@@ -1 +1 @@\n-old\n+new\n",
    )

    assert result.status == "completed"
    assert result.requirement_set is not None
    assert len(result.requirement_set.points) == 1
    assert result.requirement_set.points[0].statement.evidence_ids == ["REQ-SOURCE-001"]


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
