from __future__ import annotations

import json
import os
from collections.abc import Sequence
from typing import Any, Protocol
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from pydantic import BaseModel, ConfigDict

from pr_decision.structured_action import parse_action


class ModelProvider(Protocol):
    name: str

    def generate(self, context: Sequence[dict[str, Any]]) -> dict[str, Any] | str: ...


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


class DeepSeekProvider:
    """OpenAI-compatible DeepSeek adapter returning only project action payloads."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str = "deepseek-v4-flash",
    ) -> None:
        self._api_key = api_key or os.environ.get("DEEPSEEK_API_KEY")
        if not self._api_key:
            raise ValueError("DEEPSEEK_API_KEY is required")
        if model not in {"deepseek-v4-flash", "deepseek-v4-pro"}:
            raise ValueError("DeepSeek model is not supported")
        self.name = model
        self._model = model

    def generate(self, context: Sequence[dict[str, Any]]) -> dict[str, Any] | str:
        body = json.dumps(
            {
                "model": self._model,
                "messages": [
                    {
                        "role": "system",
                        "content": (
                            "Return exactly one JSON object and no Markdown. It MUST be one "
                            "project StructuredAction: either {\"action\":\"final\","
                            "\"result\":{...},\"reason\":\"...\"} or "
                            "{\"action\":\"call_tool\",\"tool_name\":\"...\","
                            "\"arguments\":{...},\"reason\":\"...\"}. Do not emit "
                            "project_id, actions, action_type, structured_action, vendor tool calls, "
                            "or any wrapper fields."
                        ),
                    },
                    {
                        "role": "user",
                        "content": json.dumps(list(context), ensure_ascii=False),
                    }
                ],
                "response_format": {"type": "json_object"},
                "thinking": {"type": "disabled"},
            }
        ).encode("utf-8")
        request = Request(
            "https://api.deepseek.com/v1/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {self._api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")[:500]
            raise RuntimeError(f"DeepSeek request failed: HTTP {error.code}: {detail}") from error
        except (URLError, TimeoutError) as error:
            raise RuntimeError("DeepSeek request failed") from error
        try:
            return json.loads(payload["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as error:
            raise RuntimeError("DeepSeek response did not contain JSON content") from error


class ProviderCapability(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    structured_action_supported: bool
    validation_error: str | None = None


def probe_provider(provider: ModelProvider) -> ProviderCapability:
    try:
        parse_action(
            provider.generate(
                [
                    {
                        "type": "structured_action_probe",
                        "instruction": (
                            "Return JSON only: {\"action\":\"final\","
                            "\"result\":{\"probe\":\"ok\"},"
                            "\"reason\":\"Probe complete.\"}."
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
