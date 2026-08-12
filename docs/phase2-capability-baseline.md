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

## Decision gate for the next implementation step

Do **not** run the six-case few-shot A/B yet. There is no comparable frozen reference for its intended target:
fine-grained code-derived constraints. A positive change in the historical mixed Requirement Recall would not prove
that few-shot examples improved that target.

Before the A/B, choose exactly one measurement path:

1. Produce and human-review an English-equivalent frozen reference for the existing 16 maintenance constraints; or
2. design and validate a separate cross-language semantic judge against a human-reviewed sample.

Only after one path is accepted can the candidate prompt be tested on the preselected six cases. This is a measurement
gate, not a claim that the Agent change failed.
