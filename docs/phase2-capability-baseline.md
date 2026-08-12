# Phase 2 Requirement Capability Baseline

## Scope

This checkpoint re-scores saved sessions only. It does not call a provider, alter an Agent prompt, or create a new
dataset. Its purpose is to separate what the existing evaluation can measure from what it cannot.

## Result

| Benchmark | Sample | Mode | Explicit Requirement Recall | Semantic Constraint Recall | Inferred Constraint Precision | Interpretation |
|---|---:|---|---:|---:|---:|---|
| Business semantics | 23 | Diff-only | 0.000 | not scored | not scored | Explicit labels are available; code-derived labels are not frozen. |
| Business semantics | 23 | Requirement+Diff | 0.751 | not scored | not scored | Directional evidence that supplied author requirements are extracted more completely. |
| Maintenance | 11 | Diff-only | not scored | not scored | not scored | No explicit-input labels; frozen code constraints are Chinese while saved Agent output is English. |
| Maintenance | 11 | Requirement+Diff | not scored | not scored | not scored | Same label limitation; a lexical 0 would be a language artifact. |

The full deterministic outputs are retained in
`storage/evaluation/phase2-maintenance-baseline.json` and
`storage/evaluation/phase2-business-baseline.json`.

## Updated reviewed-label baseline (2026-08-12)

The owner reviewed all 16 English-equivalent drafts and accepted them, with one wording revision for
case-008 / GT-CDC-001. The n=11 saved sessions were then rescored without a provider call:

| Mode | Semantic Constraint Recall | Inferred Constraint Precision | Interpretation |
|---|---:|---:|---|
| Diff-only | 0.000 | not scored | No Requirement Interpreter claim cites `EV-HUNK-*`; there is no predicted code-derived constraint. |
| Requirement+Diff | 0.000 | not scored | Same output-structure limitation. The supplied requirement text did not create an inferred, Diff-cited constraint channel. |

This is now a valid English-label baseline, not a cross-language artifact. It does **not** prove either mode lacks
general code understanding; it proves that the current Requirement Interpreter output contract produces no scoreable
code-derived constraints in these saved sessions.

## Decision gate for the next implementation step

The measurement gate is now satisfied through owner-reviewed English-equivalent labels. The next permitted step is a
pre-registered six-case local A/B for a two-channel Requirement Interpreter candidate. It must compare against the
0.000 / no-prediction baseline above, keep the current Agent as control, and avoid a full n=11 or n=23 regeneration
unless the local gate is met.
