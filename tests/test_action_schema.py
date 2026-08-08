import pytest
from pydantic import ValidationError

from pr_decision.structured_action import CallToolAction, FinalAction, parse_action


def test_parses_project_defined_call_tool_action() -> None:
    action = parse_action(
        {
            "action": "call_tool",
            "tool_name": "lookup",
            "arguments": {"query": "payments"},
            "reason": "Need bounded supporting evidence.",
        }
    )

    assert action == CallToolAction(
        action="call_tool",
        tool_name="lookup",
        arguments={"query": "payments"},
        reason="Need bounded supporting evidence.",
    )


def test_parses_project_defined_final_action_from_json_text() -> None:
    action = parse_action(
        '{"action":"final","result":{"answer":"done"},"reason":"Enough evidence."}'
    )

    assert action == FinalAction(
        action="final",
        result={"answer": "done"},
        reason="Enough evidence.",
    )


def test_rejects_vendor_native_tool_call_fields() -> None:
    with pytest.raises(ValidationError):
        parse_action(
            {
                "action": "call_tool",
                "tool_name": "lookup",
                "arguments": {},
                "reason": "Need evidence.",
                "tool_calls": [{"vendor": "native"}],
            }
        )

