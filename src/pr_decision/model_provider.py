from __future__ import annotations

from collections.abc import Sequence
from typing import Any, Protocol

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


class ProviderCapability(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    structured_action_supported: bool
    validation_error: str | None = None


def probe_provider(provider: ModelProvider) -> ProviderCapability:
    try:
        parse_action(provider.generate([{"type": "structured_action_probe"}]))
    except (ValueError, TypeError) as error:
        return ProviderCapability(
            provider=provider.name,
            structured_action_supported=False,
            validation_error=type(error).__name__,
        )
    return ProviderCapability(provider=provider.name, structured_action_supported=True)

