# Model Capability Report

Provider: FakeProvider

Scope: Scripted actions verify the project protocol; this does not establish local model capability.

## Per-Agent Metrics

| Agent | Runs | Schema failure rate | Repair retry rate | Tool calls | Budget exhaustions |
|---|---:|---:|---:|---:|---:|
| change_mapper | 2 | 0.000 | 0.000 | 2 | 0 |
| requirement_interpreter | 2 | 0.200 | 0.200 | 2 | 0 |
| risk_synthesizer | 2 | 0.000 | 0.000 | 1 | 0 |

## Case Traces

### sufficient (sufficient)

- `requirement_interpreter`: actions=['final']; tool_calls=0; failure=none; reasons=['The explicit requirement is sufficient.']
- `change_mapper`: actions=['final']; tool_calls=0; failure=none; reasons=['The selected hunk directly supports the mapping.']
- `risk_synthesizer`: actions=['final']; tool_calls=0; failure=none; reasons=['The evidence supports one bounded reviewer question.']

### insufficient (insufficient)

- `requirement_interpreter`: actions=['schema_invalid', 'call_tool', 'call_tool', 'final']; tool_calls=2; failure=model_json_invalid; reasons=['1 validation errors', 'The brief requirement omits authorization behavior.', 'The brief requirement also omits failure and state behavior.', 'The bounded lookups expose the missing review constraints.']
- `change_mapper`: actions=['call_tool', 'call_tool', 'final']; tool_calls=2; failure=tool_result_insufficient; reasons=['Check whether the requested path can provide control evidence.', 'The first observation was insufficient, so inspect bounded callers.', 'The Diff and bounded caller lookup support a cautious mapping.']
- `risk_synthesizer`: actions=['call_tool', 'final']; tool_calls=1; failure=none; reasons=['The candidate concerns an authorization boundary.', 'The conditional classification supports a reviewer question, not a vulnerability claim.']
