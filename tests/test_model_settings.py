from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from pr_decision.api import app
from pr_decision.model_provider import FakeProvider
from pr_decision.review_service import ReviewTaskService


@pytest.fixture
def settings_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    service = ReviewTaskService(
        sessions_root=tmp_path / "sessions",
        settings_path=tmp_path / "settings" / "model-settings.json",
        provider_factory=lambda _: FakeProvider([]),
        run_in_background=False,
    )
    monkeypatch.setattr(app.state, "review_service", service, raising=False)
    return TestClient(app)


def test_model_settings_api_masks_saved_keys(settings_client: TestClient) -> None:
    response = settings_client.put(
        "/api/settings/models",
        json={
            "defaultTarget": {"provider": "deepseek", "model": "deepseek-v4-pro"},
            "agentTargets": {
                "requirement": {"provider": "openai", "model": "gpt-5.1"},
                "mapping": None,
                "risk": {"provider": "anthropic", "model": "claude-sonnet-5"},
            },
            "providerCredentials": {
                "deepseek": {"apiKey": "deepseek-secret-1234"},
                "openai": {"apiKey": "openai-secret-5678"},
                "anthropic": {"apiKey": "anthropic-secret-9012"},
            },
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["providers"]["deepseek"]["configured"] is True
    assert body["providers"]["deepseek"]["maskedKey"].endswith("1234")
    assert "secret" not in body["providers"]["deepseek"]["maskedKey"]
    assert body["defaultTarget"] == {"provider": "deepseek", "model": "deepseek-v4-pro"}
    assert body["agentTargets"]["requirement"] == {"provider": "openai", "model": "gpt-5.1"}

    fetched = settings_client.get("/api/settings/models")
    assert fetched.status_code == 200
    fetched_body = fetched.json()
    assert fetched_body["providers"]["openai"]["configured"] is True
    assert "openai-secret-5678" not in str(fetched_body)


def test_model_settings_api_rejects_target_without_saved_provider_key(
    settings_client: TestClient,
) -> None:
    response = settings_client.put(
        "/api/settings/models",
        json={
            "defaultTarget": {"provider": "openai", "model": "gpt-5.1"},
            "agentTargets": {"requirement": None, "mapping": None, "risk": None},
            "providerCredentials": {},
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "MODEL_SETTINGS_INVALID"


def test_model_settings_can_clear_a_saved_provider_key(settings_client: TestClient) -> None:
    first = settings_client.put(
        "/api/settings/models",
        json={
            "defaultTarget": {"provider": "deepseek", "model": "deepseek-v4-pro"},
            "agentTargets": {"requirement": None, "mapping": None, "risk": None},
            "providerCredentials": {"deepseek": {"apiKey": "deepseek-secret-1234"}},
        },
    )
    assert first.status_code == 200

    cleared = settings_client.put(
        "/api/settings/models",
        json={
            "defaultTarget": {"provider": "openai", "model": "gpt-5.1"},
            "agentTargets": {"requirement": None, "mapping": None, "risk": None},
            "providerCredentials": {
                "openai": {"apiKey": "openai-secret-5678"},
                "deepseek": {"clearKey": True},
            },
        },
    )

    assert cleared.status_code == 200
    body = cleared.json()
    assert body["providers"]["deepseek"]["configured"] is False
    assert body["providers"]["deepseek"]["maskedKey"] is None

