from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from pydantic import BaseModel, ConfigDict

from pr_decision.settings_store import AgentName, ModelTarget, StoredModelSettings
from pr_decision.structured_action import parse_action


class ModelProvider(Protocol):
    name: str

    def generate(self, context: Sequence[dict[str, Any]]) -> dict[str, Any] | str: ...


@dataclass(frozen=True)
class ProviderBundle:
    requirement: ModelProvider
    mapping: ModelProvider
    risk: ModelProvider


class FakeProvider:
    name = "fake"

    def __init__(self, scripted_outputs: Sequence[dict[str, Any] | str]) -> None:
        self._outputs = list(scripted_outputs)
        self.contexts: list[list[dict[str, Any]]] = []

    def generate(self, context: Sequence[dict[str, Any]]) -> dict[str, Any] | str:
        self.contexts.append(list(context))
        if not self._outputs:
            raise RuntimeError("FakeProvider has no scripted output remaining")
        return self._outputs.pop(0)


class OpenAICompatibleProvider:
    def __init__(
        self,
        *,
        provider_name: str,
        api_key: str,
        base_url: str,
        model: str,
        extra_body: dict[str, Any] | None = None,
    ) -> None:
        self.name = f"{provider_name}:{model}"
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._extra_body = extra_body or {}

    def generate(self, context: Sequence[dict[str, Any]]) -> dict[str, Any] | str:
        body = {
            "model": self._model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Return exactly one JSON object and no Markdown. It MUST be one "
                        'project StructuredAction: either {"action":"final",'
                        '"result":{...},"reason":"..."} or '
                        '{"action":"call_tool","tool_name":"...",'
                        '"arguments":{...},"reason":"..."}. Do not emit '
                        "project_id, actions, action_type, structured_action, vendor tool calls, "
                        "or any wrapper fields."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(list(context), ensure_ascii=False),
                },
            ],
            "response_format": {"type": "json_object"},
            **self._extra_body,
        }
        payload = _post_json(
            f"{self._base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            body=body,
        )
        try:
            return json.loads(payload["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
            raise RuntimeError("Model response did not contain JSON content") from error


class AnthropicProvider:
    def __init__(self, *, api_key: str, model: str, base_url: str = "https://api.anthropic.com") -> None:
        self.name = f"anthropic:{model}"
        self._api_key = api_key
        self._model = model
        self._base_url = base_url.rstrip("/")

    def generate(self, context: Sequence[dict[str, Any]]) -> dict[str, Any] | str:
        payload = _post_json(
            f"{self._base_url}/v1/messages",
            headers={
                "x-api-key": self._api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            body={
                "model": self._model,
                "max_tokens": 2_000,
                "system": (
                    "Return exactly one JSON object and no Markdown. It MUST be one "
                    'project StructuredAction: either {"action":"final",'
                    '"result":{...},"reason":"..."} or '
                    '{"action":"call_tool","tool_name":"...",'
                    '"arguments":{...},"reason":"..."}. Do not emit '
                    "project_id, actions, action_type, structured_action, vendor tool calls, "
                    "or any wrapper fields."
                ),
                "messages": [
                    {
                        "role": "user",
                        "content": json.dumps(list(context), ensure_ascii=False),
                    }
                ],
            },
        )
        try:
            parts = payload["content"]
            text_part = next(part for part in parts if part.get("type") == "text")
            return json.loads(text_part["text"])
        except (KeyError, StopIteration, TypeError, json.JSONDecodeError) as error:
            raise RuntimeError("Anthropic response did not contain JSON content") from error


class DeepSeekProvider(OpenAICompatibleProvider):
    """Backward-compatible wrapper for legacy DeepSeek-only call sites."""

    def __init__(
        self,
        *,
        api_key: str = "test-key",
        model: str = "deepseek-v4-pro",
    ) -> None:
        super().__init__(
            provider_name="deepseek",
            api_key=api_key,
            base_url="https://api.deepseek.com/v1",
            model=model,
            extra_body={"thinking": {"type": "disabled"}},
        )


class ProviderCapability(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    structured_action_supported: bool
    validation_error: str | None = None


def create_provider(*, target: ModelTarget, api_key: str) -> ModelProvider:
    if target.provider == "anthropic":
        return AnthropicProvider(api_key=api_key, model=target.model)
    if target.provider == "openai":
        return OpenAICompatibleProvider(
            provider_name="openai",
            api_key=api_key,
            base_url="https://api.openai.com/v1",
            model=target.model,
        )
    if target.provider == "deepseek":
        return OpenAICompatibleProvider(
            provider_name="deepseek",
            api_key=api_key,
            base_url="https://api.deepseek.com/v1",
            model=target.model,
            extra_body={"thinking": {"type": "disabled"}},
        )
    if target.provider == "zhipu":
        return OpenAICompatibleProvider(
            provider_name="zhipu",
            api_key=api_key,
            base_url="https://open.bigmodel.cn/api/paas/v4",
            model=target.model,
        )
    raise ValueError(f"Unsupported provider: {target.provider}")


def provider_bundle_from_settings(settings: StoredModelSettings) -> ProviderBundle:
    def resolve(agent: AgentName) -> ModelTarget:
        override = getattr(settings.agent_targets, agent)
        return override or settings.default_target

    requirement_target = resolve("requirement")
    mapping_target = resolve("mapping")
    risk_target = resolve("risk")
    return ProviderBundle(
        requirement=create_provider(
            target=requirement_target,
            api_key=settings.provider_credentials[requirement_target.provider],
        ),
        mapping=create_provider(
            target=mapping_target,
            api_key=settings.provider_credentials[mapping_target.provider],
        ),
        risk=create_provider(
            target=risk_target,
            api_key=settings.provider_credentials[risk_target.provider],
        ),
    )


def normalize_provider_bundle(
    provider_or_bundle: ModelProvider | ProviderBundle,
) -> ProviderBundle:
    if isinstance(provider_or_bundle, ProviderBundle):
        return provider_or_bundle
    return ProviderBundle(
        requirement=provider_or_bundle,
        mapping=provider_or_bundle,
        risk=provider_or_bundle,
    )


def probe_provider(provider: ModelProvider) -> ProviderCapability:
    try:
        parse_action(
            provider.generate(
                [
                    {
                        "type": "structured_action_probe",
                        "instruction": (
                            'Return JSON only: {"action":"final",'
                            '"result":{"probe":"ok"},'
                            '"reason":"Probe complete."}.'
                        ),
                    }
                ]
            )
        )
    except (ValueError, TypeError) as error:
        return ProviderCapability(
            provider=provider.name,
            structured_action_supported=False,
            validation_error=type(error).__name__,
        )
    return ProviderCapability(provider=provider.name, structured_action_supported=True)


def _post_json(url: str, *, headers: dict[str, str], body: dict[str, Any]) -> dict[str, Any]:
    request = Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urlopen(request, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Model request failed: HTTP {error.code}: {detail}") from error
    except (URLError, TimeoutError) as error:
        raise RuntimeError("Model request failed") from error
