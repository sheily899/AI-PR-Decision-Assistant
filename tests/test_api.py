from pathlib import Path

from fastapi.testclient import TestClient

from pr_decision.api import app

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
