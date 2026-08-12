from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pr_decision.api import _task_response, app
from pr_decision.model_provider import FakeProvider
from pr_decision.review_service import ReviewTaskService, ReviewTaskSnapshot

CLIENT = TestClient(app)
VALID_PATCH = """diff --git a/service.py b/service.py
index 1111111..2222222 100644
--- a/service.py
+++ b/service.py
@@ -1,2 +1,3 @@
 def refund(order):
+    return order.refund()
     return None
"""
FIXTURE_REPO = Path(__file__).parent / "fixtures" / "code_repo"


def test_task_response_hides_internal_confidence_gate_from_reviewers() -> None:
    response = _task_response(
        ReviewTaskSnapshot(
            review_id="review-1",
            status="conservative_degradation",
            input_level="L2",
            limitations=["confidence_below_0.60"],
        )
    )

    assert response.limitations == ["候选结论的置信度不足，因此未列入重点确认项。"]
    assert "confidence_below_0.60" not in " ".join(response.limitations)


def _scripted_provider() -> FakeProvider:
    return FakeProvider(
        [
            {
                "action": "final",
                "reason": "The supplied PRD states one explicit requirement.",
                "result": {
                    "points": [
                        {
                            "requirement_id": "REQ-001",
                            "statement": {
                                "value": "Only administrators may refund an order.",
                                "confidence": 0.9,
                                "basis": "explicit",
                                "evidence_ids": ["EV-REQ-INPUT"],
                            },
                            "acceptance_criteria": [
                                {
                                    "given": "a non-administrator",
                                    "when": "a refund is requested",
                                    "then": "the refund is denied",
                                }
                            ],
                        }
                    ]
                },
            },
            {
                "action": "final",
                "reason": "The changed refund function is the relevant implementation.",
                "result": {
                    "claims": [
                        {
                            "value": "refund now delegates to order.refund.",
                            "confidence": 0.8,
                            "basis": "inferred",
                            "evidence_ids": ["EV-HUNK-001"],
                        }
                    ],
                    "coverage_status": "covered",
                },
            },
            {
                "action": "final",
                "reason": "No candidate meets the review-focus gate.",
                "result": {"top_review_focus": []},
            },
            {
                "action": "final",
                "reason": "The cited Diff hunk shows the return behavior directly.",
                "result": {
                    "constraints": [
                        {
                            "constraint_id": "CDC-001",
                            "statement": {
                                "value": "The refund helper returns the result of order.refund().",
                                "confidence": 0.82,
                                "basis": "inferred",
                                "evidence_ids": ["EV-HUNK-001"],
                            },
                            "rationale": "The mapped hunk returns order.refund() directly.",
                        }
                    ]
                },
            },
        ]
    )


@pytest.fixture
def review_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    service = ReviewTaskService(
        sessions_root=tmp_path,
        provider_factory=lambda _: _scripted_provider(),
        run_in_background=False,
    )
    monkeypatch.setattr(app.state, "review_service", service, raising=False)
    return TestClient(app)


def test_preflight_accepts_diff_only_as_l3_without_requirement_coverage() -> None:
    response = CLIENT.post("/api/reviews/preflight", json={"patch": VALID_PATCH})

    assert response.status_code == 200
    body = response.json()
    assert body["inputLevel"] == "L3"
    assert "assess_requirement_coverage" not in body["capabilities"]
    assert body["repository"] is None


def test_preflight_returns_l0_for_an_invalid_diff() -> None:
    response = CLIENT.post("/api/reviews/preflight", json={"patch": "not a unified diff"})

    assert response.status_code == 200
    body = response.json()
    assert body["inputLevel"] == "L0"
    assert body["missingInformation"]
    assert body["safeRecommendations"]


def test_preflight_rejects_internal_artifacts_from_the_browser_contract() -> None:
    response = CLIENT.post(
        "/api/reviews/preflight",
        json={"patch": VALID_PATCH, "requirementSet": {"claims": []}},
    )

    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"]


def test_preflight_requires_explicit_consent_for_a_remote_model_run() -> None:
    response = CLIENT.post(
        "/api/reviews/preflight",
        json={"patch": VALID_PATCH, "executionMode": "remote"},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "REMOTE_MODEL_CONSENT_REQUIRED"


def test_code_semantics_benchmark_requires_explicit_remote_consent() -> None:
    response = CLIENT.post("/api/experiments/code-semantics/case-001", json={})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "REMOTE_MODEL_CONSENT_REQUIRED"


def test_preflight_accepts_a_read_only_local_repository_path() -> None:
    response = CLIENT.post(
        "/api/reviews/preflight",
        json={"patch": VALID_PATCH, "repoPath": str(FIXTURE_REPO)},
    )

    assert response.status_code == 200
    assert response.json()["repository"] == {"status": "available", "readOnly": True}


def test_preflight_rejects_a_non_directory_repository_path() -> None:
    response = CLIENT.post(
        "/api/reviews/preflight",
        json={"patch": VALID_PATCH, "repoPath": str(FIXTURE_REPO / "service.py")},
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "REPOSITORY_PATH_INVALID"


def test_create_review_runs_pipeline_persists_session_and_exposes_brief(
    review_client: TestClient, tmp_path: Path
) -> None:
    created = review_client.post(
        "/api/reviews",
        json={
            "patch": VALID_PATCH,
            "sources": [
                {
                    "kind": "prd",
                    "title": "Refund authorization",
                    "body": "Only administrators may refund an order.",
                }
            ],
        },
    )

    assert created.status_code == 202
    review_id = created.json()["reviewId"]
    assert created.json()["status"] == "complete"
    assert created.json()["sessionId"] == review_id

    status = review_client.get(f"/api/reviews/{review_id}")
    assert status.status_code == 200
    assert status.json()["briefAvailable"] is True
    assert (tmp_path / review_id / "requirement.json").is_file()
    assert (tmp_path / review_id / "mapping.json").is_file()
    assert (tmp_path / review_id / "risk.json").is_file()
    assert (tmp_path / review_id / "tool-trace.jsonl").is_file()

    events = review_client.get(f"/api/reviews/{review_id}/events")
    assert events.status_code == 200
    assert "event: status" in events.text
    assert '"status":"running"' in events.text
    assert '"status":"complete"' in events.text

    brief = review_client.get(f"/api/reviews/{review_id}/brief")
    assert brief.status_code == 200
    assert "attachment" in brief.headers["content-disposition"]
    assert "## 建议重点确认" in brief.text


def test_optional_code_semantics_persists_a_separate_artifact_and_detail_view(
    review_client: TestClient, tmp_path: Path
) -> None:
    created = review_client.post(
        "/api/reviews",
        json={
            "patch": VALID_PATCH,
            "includeCodeSemantics": True,
            "sources": [
                {
                    "kind": "prd",
                    "title": "Refund authorization",
                    "body": "Only administrators may refund an order.",
                }
            ],
        },
    )

    assert created.status_code == 202
    review_id = created.json()["reviewId"]
    assert (tmp_path / review_id / "code-semantics.json").is_file()

    detail = review_client.get(f"/api/reviews/{review_id}/detail")
    assert detail.status_code == 200
    assert detail.json()["codeDerivedConstraints"] == [
        {
            "constraintId": "CDC-001",
            "statement": "The refund helper returns the result of order.refund().",
            "confidence": 0.82,
            "evidenceIds": ["EV-HUNK-001"],
            "rationale": "The mapped hunk returns order.refund() directly.",
        }
    ]

    brief = review_client.get(f"/api/reviews/{review_id}/brief")
    assert "代码派生约束" not in brief.text


def test_completed_review_exposes_read_only_detail_artifacts_for_the_workbench(
    review_client: TestClient,
) -> None:
    created = review_client.post(
        "/api/reviews",
        json={
            "patch": VALID_PATCH,
            "sources": [{"kind": "prd", "body": "Only administrators may refund."}],
        },
    )

    detail = review_client.get(f"/api/reviews/{created.json()['reviewId']}/detail")

    assert detail.status_code == 200
    body = detail.json()
    assert body["status"] == "complete"
    assert body["requirements"][0]["statement"] == "Only administrators may refund an order."
    assert body["mapping"]["claims"][0]["value"] == "refund now delegates to order.refund."
    assert body["focus"] == []
    assert body["events"][-1]["phase"] == "complete"
    assert body["briefAvailable"] is True


def test_detail_uses_chinese_acceptance_criterion_connectors(
    review_client: TestClient,
) -> None:
    created = review_client.post(
        "/api/reviews",
        json={
            "patch": VALID_PATCH,
            "sources": [{"kind": "prd", "body": "Only administrators may refund."}],
        },
    )

    detail = review_client.get(f"/api/reviews/{created.json()['reviewId']}/detail")

    assert detail.status_code == 200
    assert detail.json()["requirements"][0]["acceptanceCriteria"] == [
        "前提：a non-administrator；当：a refund is requested；则：the refund is denied。"
    ]


def test_create_review_keeps_invalid_input_in_waiting_input_without_calling_provider(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    provider_calls = 0

    def provider_factory(_: object) -> FakeProvider:
        nonlocal provider_calls
        provider_calls += 1
        return _scripted_provider()

    service = ReviewTaskService(
        sessions_root=tmp_path,
        provider_factory=provider_factory,
        run_in_background=False,
    )
    monkeypatch.setattr(app.state, "review_service", service, raising=False)
    client = TestClient(app)

    created = client.post("/api/reviews", json={"patch": "not a unified diff"})

    assert created.status_code == 202
    assert created.json()["status"] == "waiting_input"
    assert provider_calls == 0
    status = client.get(f"/api/reviews/{created.json()['reviewId']}")
    assert status.json()["missingInformation"]


def test_create_review_reports_conservative_degradation_when_an_agent_cannot_validate_output(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    invalid_requirement = {
        "action": "final",
        "reason": "This intentionally fails the RequirementSet contract.",
        "result": {"points": []},
    }
    service = ReviewTaskService(
        sessions_root=tmp_path,
        provider_factory=lambda _: FakeProvider([invalid_requirement, invalid_requirement]),
        run_in_background=False,
    )
    monkeypatch.setattr(app.state, "review_service", service, raising=False)
    client = TestClient(app)

    created = client.post(
        "/api/reviews",
        json={
            "patch": VALID_PATCH,
            "sources": [{"kind": "prd", "body": "Only administrators may refund."}],
        },
    )

    assert created.status_code == 202
    assert created.json()["status"] == "conservative_degradation"
    assert created.json()["limitations"]
    assert created.json()["briefAvailable"] is False


def test_create_review_redacts_provider_failure_from_task_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def unavailable_provider(_: object) -> FakeProvider:
        raise RuntimeError("provider secret: should never reach the browser")

    service = ReviewTaskService(
        sessions_root=tmp_path,
        provider_factory=unavailable_provider,
        run_in_background=False,
    )
    monkeypatch.setattr(app.state, "review_service", service, raising=False)
    client = TestClient(app)

    created = client.post("/api/reviews", json={"patch": VALID_PATCH})

    assert created.status_code == 202
    assert created.json()["status"] == "failed"
    assert "secret" not in " ".join(created.json()["limitations"])


def test_create_review_stays_complete_when_only_risk_limitations_remain(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    focus = {
        "focus_id": "FOCUS-001",
        "claim": {
            "value": "The changed refund path may not preserve the administrator check.",
            "confidence": 0.59,
            "basis": "inferred",
            "evidence_ids": ["EV-REQ-INPUT", "EV-HUNK-001"],
        },
        "reviewer_question": "Does every entry point validate administrator access?",
        "counter_evidence": ["No nearby guard was observed."],
        "review_status": "passed",
        "attention_priority": "P1",
        "security_severity": "high",
    }
    provider = FakeProvider(
        [
            {
                "action": "final",
                "reason": "The supplied PRD states one explicit requirement.",
                "result": {
                    "points": [
                        {
                            "requirement_id": "REQ-001",
                            "statement": {
                                "value": "Only administrators may refund an order.",
                                "confidence": 0.9,
                                "basis": "explicit",
                                "evidence_ids": ["EV-REQ-INPUT"],
                            },
                            "acceptance_criteria": [
                                {
                                    "given": "a non-administrator",
                                    "when": "a refund is requested",
                                    "then": "the refund is denied",
                                }
                            ],
                        }
                    ]
                },
            },
            {
                "action": "final",
                "reason": "The changed refund function is the relevant implementation.",
                "result": {
                    "claims": [
                        {
                            "value": "refund now delegates to order.refund.",
                            "confidence": 0.8,
                            "basis": "inferred",
                            "evidence_ids": ["EV-HUNK-001"],
                        }
                    ],
                    "coverage_status": "covered",
                },
            },
            {
                "action": "final",
                "reason": "Review focus can be synthesized from the supplied evidence.",
                "result": {"top_review_focus": [focus]},
            },
            {
                "action": "final",
                "reason": "No code-derived constraints are required for this scenario.",
                "result": {"constraints": []},
            },
        ]
    )
    service = ReviewTaskService(
        sessions_root=tmp_path,
        provider_factory=lambda _: provider,
        run_in_background=False,
    )
    monkeypatch.setattr(app.state, "review_service", service, raising=False)
    client = TestClient(app)

    created = client.post(
        "/api/reviews",
        json={
            "patch": VALID_PATCH,
            "sources": [
                {
                    "kind": "prd",
                    "title": "Refund authorization",
                    "body": "Only administrators may refund an order.",
                }
            ],
        },
    )

    assert created.status_code == 202
    assert created.json()["status"] == "complete"
    assert created.json()["limitations"] == ["候选结论的置信度不足，因此未列入重点确认项。"]

    detail = client.get(f"/api/reviews/{created.json()['reviewId']}/detail")

    assert detail.status_code == 200
    assert detail.json()["status"] == "complete"
    assert detail.json()["limitations"] == ["候选结论的置信度不足，因此未列入重点确认项。"]
