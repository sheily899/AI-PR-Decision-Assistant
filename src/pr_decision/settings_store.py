from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ProviderName = Literal["openai", "anthropic", "deepseek", "zhipu"]
AgentName = Literal["requirement", "mapping", "risk"]


class SettingsModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ModelTarget(SettingsModel):
    provider: ProviderName
    model: str = Field(min_length=1)


class AgentTargetOverrides(SettingsModel):
    requirement: ModelTarget | None = None
    mapping: ModelTarget | None = None
    risk: ModelTarget | None = None


class ProviderCredentialUpdate(SettingsModel):
    api_key: str | None = Field(default=None, min_length=1)
    clear_key: bool = False


class ProviderCredentialStatus(SettingsModel):
    configured: bool
    masked_key: str | None = None


class ProviderCatalogEntry(SettingsModel):
    label: str = Field(min_length=1)
    suggested_models: list[str] = Field(default_factory=list)


class ModelSettingsUpdate(SettingsModel):
    default_target: ModelTarget
    agent_targets: AgentTargetOverrides
    provider_credentials: dict[ProviderName, ProviderCredentialUpdate] = Field(default_factory=dict)


class StoredModelSettings(SettingsModel):
    default_target: ModelTarget = Field(
        default_factory=lambda: ModelTarget(provider="deepseek", model="deepseek-v4-pro")
    )
    agent_targets: AgentTargetOverrides = Field(default_factory=AgentTargetOverrides)
    provider_credentials: dict[ProviderName, str] = Field(default_factory=dict)


class ModelSettingsView(SettingsModel):
    default_target: ModelTarget
    agent_targets: AgentTargetOverrides
    providers: dict[ProviderName, ProviderCredentialStatus]
    catalog: dict[ProviderName, ProviderCatalogEntry]


PROVIDER_CATALOG: dict[ProviderName, ProviderCatalogEntry] = {
    "openai": ProviderCatalogEntry(
        label="OpenAI",
        suggested_models=["gpt-5", "gpt-5-mini", "gpt-4.1"],
    ),
    "anthropic": ProviderCatalogEntry(
        label="Claude",
        suggested_models=["claude-sonnet-4-5", "claude-opus-4-1", "claude-haiku-3-5"],
    ),
    "deepseek": ProviderCatalogEntry(
        label="DeepSeek",
        suggested_models=["deepseek-v4-pro", "deepseek-v4-flash"],
    ),
    "zhipu": ProviderCatalogEntry(
        label="智谱",
        suggested_models=["glm-4.5", "glm-4.5-flash", "glm-z1-airx"],
    ),
}


class InvalidModelSettingsError(ValueError):
    """Raised when the local model settings are incomplete or inconsistent."""


class LocalSettingsStore:
    def __init__(self, path: Path = Path("storage/local-settings/model-settings.json")) -> None:
        self._path = path

    def load(self) -> StoredModelSettings:
        if not self._path.is_file():
            return StoredModelSettings()
        return StoredModelSettings.model_validate_json(self._path.read_text(encoding="utf-8"))

    def save(self, settings: StoredModelSettings) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._path.write_text(settings.model_dump_json(indent=2) + "\n", encoding="utf-8")


def apply_settings_update(
    current: StoredModelSettings, update: ModelSettingsUpdate
) -> StoredModelSettings:
    credentials = dict(current.provider_credentials)
    for provider, credential_update in update.provider_credentials.items():
        if credential_update.clear_key:
            credentials.pop(provider, None)
        if credential_update.api_key is not None:
            credentials[provider] = credential_update.api_key
    updated = StoredModelSettings(
        default_target=update.default_target,
        agent_targets=update.agent_targets,
        provider_credentials=credentials,
    )
    validate_settings(updated)
    return updated


def validate_settings(settings: StoredModelSettings) -> None:
    referenced_providers = {settings.default_target.provider}
    for agent in ("requirement", "mapping", "risk"):
        target = getattr(settings.agent_targets, agent)
        if target is not None:
            referenced_providers.add(target.provider)
    missing = sorted(provider for provider in referenced_providers if provider not in settings.provider_credentials)
    if missing:
        raise InvalidModelSettingsError(
            "Missing saved API key for provider(s): " + ", ".join(missing)
        )


def settings_view(settings: StoredModelSettings) -> ModelSettingsView:
    return ModelSettingsView(
        default_target=settings.default_target,
        agent_targets=settings.agent_targets,
        providers={
            provider: ProviderCredentialStatus(
                configured=provider in settings.provider_credentials,
                masked_key=mask_secret(settings.provider_credentials.get(provider)),
            )
            for provider in PROVIDER_CATALOG
        },
        catalog=PROVIDER_CATALOG,
    )


def mask_secret(value: str | None) -> str | None:
    if not value:
        return None
    if len(value) <= 4:
        return "*" * len(value)
    return "•" * max(4, len(value) - 4) + value[-4:]
