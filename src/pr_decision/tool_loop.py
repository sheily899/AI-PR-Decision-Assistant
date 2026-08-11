from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from time import monotonic
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from pr_decision.model_provider import ModelProvider
from pr_decision.structured_action import CallToolAction, FinalAction, parse_action
from pr_decision.tool_trace import TraceEvent

ToolHandler = Callable[[dict[str, Any]], Any]
ToolPreflight = Callable[[dict[str, Any]], None]


class ToolArgumentValidationError(ValueError):
    """Raised when a model action does not satisfy a registered tool contract."""


class ToolPreflightError(ToolArgumentValidationError):
    """Raised when deterministic evidence checks reject a valid-format tool request."""


@dataclass(frozen=True)
class ToolArgumentContract:
    schema: type[BaseModel]
    usage: str
    correct_example: dict[str, Any]
    incorrect_examples: list[dict[str, Any]]

    def validate(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        try:
            return self.schema.model_validate(arguments).model_dump(mode="json")
        except ValidationError as error:
            received = json.dumps(arguments, ensure_ascii=False, sort_keys=True)
            expected = json.dumps(self.correct_example, ensure_ascii=False, sort_keys=True)
            detail = _validation_error_detail(error)
            raise ToolArgumentValidationError(
                f"Invalid arguments for `{tool_name}`. {self.usage} "
                f"Received {received}. Use {expected}. Validation detail: {detail}"
            ) from error


@dataclass(frozen=True)
class RegisteredTool:
    handler: ToolHandler
    contract: ToolArgumentContract | None = None
    preflight: ToolPreflight | None = None

    def validate_arguments(self, tool_name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        validated_arguments = (
            arguments
            if self.contract is None
            else self.contract.validate(tool_name, arguments)
        )
        if self.preflight is not None:
            self.preflight(validated_arguments)
        return validated_arguments


class ToolLoopMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")

    structured_action_attempts: int = Field(ge=0)
    schema_validation_failures: int = Field(ge=0)
    schema_validation_failure_rate: float = Field(ge=0.0, le=1.0)
    repair_retries: int = Field(ge=0)
    repair_retry_rate: float = Field(ge=0.0, le=1.0)
    tool_argument_repairs: int = Field(default=0, ge=0)
    tool_argument_repair_rate: float = Field(default=0.0, ge=0.0, le=1.0)
    tool_preflight_rejections: int = Field(default=0, ge=0)
    tool_calls: int = Field(ge=0)


class ToolLoopResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["completed", "degraded"]
    final_result: dict[str, Any] | None = None
    limitation: str | None = None
    trace: list[TraceEvent]
    metrics: ToolLoopMetrics


class ToolLoop:
    def __init__(
        self,
        *,
        provider: ModelProvider,
        tools: dict[str, ToolHandler | RegisteredTool],
        max_tool_calls: int = 3,
        max_tool_argument_repairs: int = 1,
    ) -> None:
        if max_tool_calls < 0:
            raise ValueError("max_tool_calls must be non-negative")
        if max_tool_argument_repairs < 0:
            raise ValueError("max_tool_argument_repairs must be non-negative")
        self.provider = provider
        self.tools = {
            name: tool if isinstance(tool, RegisteredTool) else RegisteredTool(handler=tool)
            for name, tool in tools.items()
        }
        self.max_tool_calls = max_tool_calls
        self.max_tool_argument_repairs = max_tool_argument_repairs

    def run(
        self,
        initial_context: dict[str, Any],
        *,
        final_validator: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
    ) -> ToolLoopResult:
        context = [{"type": "input", "content": _with_tool_contracts(initial_context, self.tools)}]
        trace: list[TraceEvent] = []
        attempts = failures = retries = tool_argument_repairs = tool_preflight_rejections = tool_calls = 0
        next_attempt_is_repair = False

        while True:
            started = monotonic()
            payload = self.provider.generate(context)
            attempts += 1
            try:
                action = parse_action(payload)
            except ValidationError as error:
                failures += 1
                trace.append(
                    TraceEvent(
                        sequence=len(trace) + 1,
                        action=None,
                        schema_valid=False,
                        repair_retry=next_attempt_is_repair,
                        failure_category="structured_action_schema",
                        validation_error=_validation_error_detail(error),
                        policy_result="not_applicable",
                        elapsed_ms=_elapsed_ms(started),
                    )
                )
                if retries == 0:
                    retries = 1
                    next_attempt_is_repair = True
                    context.append(
                        {
                            "type": "schema_repair",
                            "content": "Return one valid project-defined StructuredAction.",
                        }
                    )
                    continue
                return _result("degraded", None, "StructuredAction Schema repair failed.", trace, attempts, failures, retries, tool_argument_repairs, tool_preflight_rejections, tool_calls)

            repair_retry = next_attempt_is_repair
            next_attempt_is_repair = False
            if isinstance(action, FinalAction):
                if final_validator is not None:
                    try:
                        final_result = final_validator(action.result)
                    except (ValidationError, ValueError) as error:
                        failures += 1
                        detail = _validation_error_detail(error)
                        trace.append(
                            TraceEvent(
                                sequence=len(trace) + 1,
                                action="final",
                                reason=action.reason,
                                schema_valid=False,
                                repair_retry=repair_retry,
                                failure_category=(
                                    "final_output_schema"
                                    if isinstance(error, ValidationError)
                                    else "final_output_contract"
                                ),
                                validation_error=detail,
                                policy_result="rejected",
                                elapsed_ms=_elapsed_ms(started),
                            )
                        )
                        if retries == 0:
                            retries = 1
                            next_attempt_is_repair = True
                            context.append(
                                {
                                    "type": "schema_repair",
                                    "content": (
                                        "Correct the final result and return one valid "
                                        "project-defined StructuredAction. Validation error: "
                                        + detail
                                    ),
                                }
                            )
                            continue
                        return _result(
                            "degraded",
                            None,
                            "Final result Schema repair failed.",
                            trace,
                            attempts,
                            failures,
                            retries,
                            tool_argument_repairs,
                            tool_preflight_rejections,
                            tool_calls,
                        )
                else:
                    final_result = action.result
                trace.append(_trace_for_final(action, len(trace) + 1, repair_retry, started))
                return _result("completed", final_result, None, trace, attempts, failures, retries, tool_argument_repairs, tool_preflight_rejections, tool_calls)

            rejection = self._policy_rejection(action, tool_calls)
            if rejection:
                trace.append(_trace_for_call(action, len(trace) + 1, repair_retry, started, "rejected"))
                return _result("degraded", None, rejection, trace, attempts, failures, retries, tool_argument_repairs, tool_preflight_rejections, tool_calls)

            try:
                registered_tool = self.tools[action.tool_name]
                validated_arguments = registered_tool.validate_arguments(
                    action.tool_name, action.arguments
                )
            except ToolArgumentValidationError as error:
                detail = str(error)
                if isinstance(error, ToolPreflightError):
                    tool_preflight_rejections += 1
                trace.append(
                    _trace_for_call(
                        action,
                        len(trace) + 1,
                        repair_retry,
                        started,
                        "rejected",
                        detail,
                    )
                )
                if tool_argument_repairs < self.max_tool_argument_repairs:
                    tool_argument_repairs += 1
                    next_attempt_is_repair = True
                    context.append(
                        {
                            "type": "tool_result",
                            "tool_name": action.tool_name,
                            "status": "rejected",
                            "summary": (
                                "Your previous tool arguments were rejected. Correct the "
                                "arguments using this feedback, then return one valid "
                                "project-defined StructuredAction. Validation error: " + detail
                            ),
                        }
                    )
                    continue
                return _result(
                    "degraded",
                    None,
                    "Tool argument repair budget exhausted. " + detail,
                    trace,
                    attempts,
                    failures,
                    retries,
                    tool_argument_repairs,
                    tool_preflight_rejections,
                    tool_calls,
                )
            # Registered tools are boundary code; contain their failures as a safe degradation.
            except Exception as error:  # noqa: BLE001
                trace.append(_trace_for_call(action, len(trace) + 1, repair_retry, started, "rejected"))
                return _result("degraded", None, f"Tool execution failed: {type(error).__name__}.", trace, attempts, failures, retries, tool_argument_repairs, tool_preflight_rejections, tool_calls)
            try:
                tool_result = registered_tool.handler(validated_arguments)
            # Registered tools are boundary code; contain their failures as a safe degradation.
            except Exception as error:  # noqa: BLE001
                trace.append(_trace_for_call(action, len(trace) + 1, repair_retry, started, "rejected"))
                return _result("degraded", None, f"Tool execution failed: {type(error).__name__}.", trace, attempts, failures, retries, tool_argument_repairs, tool_preflight_rejections, tool_calls)
            tool_calls += 1
            summary = _summarize(tool_result)
            trace.append(_trace_for_call(action, len(trace) + 1, repair_retry, started, "accepted", summary))
            context.append({"type": "tool_result", "tool_name": action.tool_name, "summary": summary})

    def _policy_rejection(self, action: CallToolAction, tool_calls: int) -> str | None:
        if action.tool_name not in self.tools:
            return f"Model requested unknown tool: {action.tool_name}."
        if tool_calls >= self.max_tool_calls:
            return "Tool call budget exhausted."
        return None


def _trace_for_final(action: FinalAction, sequence: int, repair_retry: bool, started: float) -> TraceEvent:
    return TraceEvent(sequence=sequence, action="final", reason=action.reason, schema_valid=True, repair_retry=repair_retry, policy_result="accepted", elapsed_ms=_elapsed_ms(started))


def _with_tool_contracts(
    initial_context: dict[str, Any], tools: dict[str, RegisteredTool]
) -> dict[str, Any]:
    content = dict(initial_context)
    contracts = [
        {
            "tool_name": name,
            "argument_format": tool.contract.usage,
            "correct_example": tool.contract.correct_example,
            "incorrect_examples": tool.contract.incorrect_examples,
        }
        for name, tool in tools.items()
        if tool.contract is not None
    ]
    if contracts:
        content["tool_contracts"] = contracts
    return content


def _trace_for_call(action: CallToolAction, sequence: int, repair_retry: bool, started: float, policy_result: Literal["accepted", "rejected"], summary: str | None = None) -> TraceEvent:
    return TraceEvent(sequence=sequence, action="call_tool", tool_name=action.tool_name, arguments=action.arguments, reason=action.reason, schema_valid=True, repair_retry=repair_retry, policy_result=policy_result, tool_result_summary=summary, elapsed_ms=_elapsed_ms(started))


def _result(status: Literal["completed", "degraded"], final_result: dict[str, Any] | None, limitation: str | None, trace: list[TraceEvent], attempts: int, failures: int, retries: int, tool_argument_repairs: int, tool_preflight_rejections: int, tool_calls: int) -> ToolLoopResult:
    return ToolLoopResult(status=status, final_result=final_result, limitation=limitation, trace=trace, metrics=ToolLoopMetrics(structured_action_attempts=attempts, schema_validation_failures=failures, schema_validation_failure_rate=_rate(failures, attempts), repair_retries=retries, repair_retry_rate=_rate(retries, attempts), tool_argument_repairs=tool_argument_repairs, tool_argument_repair_rate=_rate(tool_argument_repairs, attempts), tool_preflight_rejections=tool_preflight_rejections, tool_calls=tool_calls))


def _summarize(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)[:500]


def _rate(numerator: int, denominator: int) -> float:
    return numerator / denominator if denominator else 0.0


def _elapsed_ms(started: float) -> float:
    return max(0.0, (monotonic() - started) * 1000)


def _validation_error_detail(error: ValidationError | ValueError) -> str:
    if isinstance(error, ValidationError):
        return error.json(include_url=False, include_input=False)
    return str(error)
