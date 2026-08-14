from pr_decision.agents.risk import (
    RiskPipelineDiagnostics,
    RiskSynthesizer,
    _generate_candidates,
)
from pr_decision.brief_renderer import render_risk_brief
from pr_decision.model_provider import FakeProvider
from pr_decision.models import Claim, CodeEvidence, MappingResult, RequirementSet
from pr_decision.quality_gate import validate_candidate


def requirements() -> RequirementSet:
    return RequirementSet(
        claims=[
            Claim(
                value="Only administrators can issue refunds.",
                confidence=0.95,
                basis="explicit",
                evidence_ids=["REQ-001"],
            )
        ]
    )


def mapping() -> MappingResult:
    return MappingResult(
        claims=[
            Claim(
                value="The refund handler changed.",
                confidence=0.9,
                basis="tool_observed",
                evidence_ids=["REQ-001", "EV-HUNK-001"],
            )
        ],
        evidence=[
            CodeEvidence(
                evidence_id="EV-HUNK-001",
                file_path="refunds.py",
                line_start=10,
                line_end=12,
                source="diff",
                excerpt_hash="sha256:" + "a" * 64,
            )
        ],
        coverage_status="covered",
    )


def focus(
    *,
    value: str = "The changed refund path may not preserve the administrator check.",
    confidence: float = 0.85,
    review_status: str = "passed",
    attention_priority: str = "P1",
    security_severity: str = "not_applicable",
) -> dict:
    return {
        "focus_id": "FOCUS-001",
        "claim": {
            "value": value,
            "confidence": confidence,
            "basis": "inferred",
            "evidence_ids": ["REQ-001", "EV-HUNK-001"],
        },
        "reviewer_question": "Does the changed path still enforce the administrator check?",
        "counter_evidence": ["A shared authorization guard may already cover this path."],
        "review_status": review_status,
        "attention_priority": attention_priority,
        "security_severity": security_severity,
    }


def final_action(*items: dict) -> dict:
    return {
        "action": "final",
        "result": {"top_review_focus": list(items)},
        "reason": "The bounded synthesis and falsification review are complete.",
    }


def multi_requirements() -> RequirementSet:
    return RequirementSet(
        claims=[
            Claim(
                value="Only administrators can issue refunds.",
                confidence=0.95,
                basis="explicit",
                evidence_ids=["REQ-001"],
            ),
            Claim(
                value="The refund path must remain auditable.",
                confidence=0.92,
                basis="explicit",
                evidence_ids=["REQ-002"],
            ),
            Claim(
                value="Existing refund semantics should remain stable.",
                confidence=0.91,
                basis="explicit",
                evidence_ids=["REQ-003"],
            ),
            Claim(
                value="The review should surface the likely caller path.",
                confidence=0.90,
                basis="explicit",
                evidence_ids=["REQ-004"],
            ),
        ]
    )


def test_risk_synthesizer_emits_traceable_focus_without_security_tool() -> None:
    result = RiskSynthesizer(provider=FakeProvider([final_action(focus())])).run(
        requirements=requirements(), mapping=mapping()
    )

    assert result.status == "completed"
    assert result.risk_assessment is not None
    item = result.risk_assessment.top_review_focus[0]
    assert item.claim.evidence_ids == ["REQ-001", "EV-HUNK-001"]
    assert item.reviewer_question.startswith("Does")
    assert item.counter_evidence
    assert item.review_status == "passed"
    assert item.security_severity == "not_applicable"
    assert result.metrics.tool_calls == 0


def test_candidate_generator_varies_by_coverage_status() -> None:
    base_requirements = requirements()
    expectations = {
        "covered": ("仍完整满足", "P1"),
        "not_assessable": ("足以确认", "P1"),
        "uncovered": ("遗漏", "P0"),
    }

    for coverage_status, (expected_phrase, expected_priority) in expectations.items():
        candidate = _generate_candidates(
            base_requirements, mapping().model_copy(update={"coverage_status": coverage_status})
        )[0]

        assert expected_phrase in candidate.reviewer_question
        assert candidate.attention_priority == expected_priority
        assert candidate.claim.evidence_ids == ["REQ-001", "EV-HUNK-001"]
        assert candidate.verified is True


def test_risk_prompt_explicitly_combines_evidence_from_separate_inputs() -> None:
    provider = FakeProvider([final_action(focus())])
    separate_mapping = mapping()
    separate_mapping.claims[0].evidence_ids = ["EV-HUNK-001"]

    result = RiskSynthesizer(provider=provider).run(
        requirements=requirements(), mapping=separate_mapping
    )

    assert result.status == "completed"
    prompt = provider.contexts[0][0]["content"]["system_prompt"]
    assert "Select the two evidence types independently from the two top-level inputs" in prompt
    assert "They do not need to coexist in any upstream claim" in prompt
    assert '["REQ-001", "EV-HUNK-001"]' in prompt


def test_risk_synthesizer_fills_missing_focus_from_verified_candidates() -> None:
    synthesizer = RiskSynthesizer(provider=FakeProvider([final_action()]))

    result = synthesizer.run(
        requirements=multi_requirements(),
        mapping=mapping().model_copy(update={"coverage_status": "not_assessable"}),
    )

    assert result.status == "completed"
    assert result.risk_assessment is not None
    assert len(result.risk_assessment.top_review_focus) == 3
    assert result.risk_assessment.top_review_focus[0].reviewer_question.startswith("现有证据是否足以确认")
    assert result.risk_assessment.top_review_focus[0].claim.evidence_ids == [
        "REQ-001",
        "EV-HUNK-001",
    ]
    assert synthesizer._last_diagnostics == RiskPipelineDiagnostics(
        candidate_count=4,
        verified_candidate_count=4,
        selected_candidate_count=3,
        limitation_count=0,
    )


def test_model_can_request_threat_classification_through_structured_action() -> None:
    provider = FakeProvider(
        [
            {
                "action": "call_tool",
                "tool_name": "classify_threat_category",
                "arguments": {
                    "finding": "A caller may bypass the administrator permission check.",
                    "likelihood": "high",
                    "impact": "high",
                },
                "reason": "The candidate concerns an authorization boundary.",
            },
            final_action(
                focus(attention_priority="P2", security_severity="high")
            ),
        ]
    )

    result = RiskSynthesizer(provider=provider).run(
        requirements=requirements(), mapping=mapping()
    )

    assert result.risk_assessment is not None
    item = result.risk_assessment.top_review_focus[0]
    assert [event.action for event in result.trace] == ["call_tool", "final"]
    assert item.attention_priority == "P2"
    assert item.security_severity == "high"


def test_low_confidence_and_failed_falsification_only_enter_limitations() -> None:
    low_confidence = focus(confidence=0.59)
    failed_review = focus(
        value="Existing control evidence disproves this candidate.",
        review_status="failed",
    )
    failed_review["focus_id"] = "FOCUS-002"
    result = RiskSynthesizer(
        provider=FakeProvider([final_action(low_confidence, failed_review)])
    ).run(requirements=requirements(), mapping=mapping())

    assert result.risk_assessment is not None
    assert result.risk_assessment.top_review_focus == []
    assert [item.reason for item in result.risk_assessment.limitations] == [
        "confidence_below_0.60",
        "counter_evidence_failed",
    ]
    assert result.risk_assessment.claims == []
    assert result.risk_assessment.reviewer_questions == []


def test_risk_brief_is_rendered_deterministically_from_structured_output() -> None:
    result = RiskSynthesizer(provider=FakeProvider([final_action(focus())])).run(
        requirements=requirements(), mapping=mapping()
    )

    assert result.risk_assessment is not None
    brief = render_risk_brief(requirements(), mapping(), result.risk_assessment)

    assert "# 审阅决策简报" in brief
    assert "## 需求理解" in brief
    assert "## 相关代码" in brief
    assert "## 建议重点确认" in brief
    assert "refunds.py:10-12" in brief
    assert "Does the changed path still enforce" in brief
    assert "需确认" in brief
    assert "FOCUS-001" not in brief
    assert "not_assessable" not in brief


def test_risk_brief_hides_internal_gate_reasons_and_experimental_constraints() -> None:
    low_confidence = focus(confidence=0.59)
    result = RiskSynthesizer(
        provider=FakeProvider([final_action(low_confidence)])
    ).run(requirements=requirements(), mapping=mapping())

    assert result.risk_assessment is not None
    brief = render_risk_brief(requirements(), mapping(), result.risk_assessment)

    assert "## 限制说明" in brief
    assert "置信度不足" in brief
    assert "confidence_below_0.60" not in brief
    assert "代码派生约束" not in brief


def test_task7_risk_contract_passes_the_existing_quality_gate() -> None:
    result = RiskSynthesizer(provider=FakeProvider([final_action(focus())])).run(
        requirements=requirements(), mapping=mapping()
    )

    assert result.risk_assessment is not None
    candidate = {
        "input_level": "L1",
        "mapping": mapping().model_dump(mode="json"),
        "risk": result.risk_assessment.model_dump(mode="json"),
    }

    validated = validate_candidate(candidate)

    assert len(validated["risk"]["top_review_focus"]) == 1


def test_risk_synthesizer_repairs_unknown_evidence_and_preserves_failure() -> None:
    invented = focus()
    invented["claim"]["evidence_ids"] = ["REQ-001", "EV-INVENTED"]
    result = RiskSynthesizer(
        provider=FakeProvider([final_action(invented), final_action(focus())])
    ).run(requirements=requirements(), mapping=mapping())

    assert result.status == "completed"
    assert result.risk_assessment is not None
    assert result.trace[0].failure_category == "final_output_contract"
    assert "unknown evidence" in result.trace[0].validation_error
    assert result.metrics.repair_retries == 1
