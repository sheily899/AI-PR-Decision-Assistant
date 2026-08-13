# Focus Quality Judge v2 Outcome

Date: 2026-08-14

Scope: Same 30 Focus Quality calibration samples used by the v1 auto-judge run.

## What Changed

The v2 experiment introduced a Grounding-first judge flow:

1. First model call judges only grounding with stricter evidence-scope rules.
2. Second model call judges relevance, specificity, and actionability while reusing the locked
   grounding label from the first call.

The v2 grounding rubric explicitly added the findings from
`docs/focus-quality-grounding-disagreement-analysis-2026-08-14.md`:

- claim scope must not exceed evidence scope;
- release notes/changelogs/docs do not prove implementation correctness;
- tests prove tested paths only;
- merely related evidence is not supporting evidence;
- evidence conflict overrides plausibility;
- noisy unrelated hunks must not inflate grounding.

## Result

| Run | Grounding matches | Grounding agreement | Grounding Cohen's kappa | All-dimension exact match |
|---|---:|---:|---:|---:|
| v1 auto judge | 18/30 | 0.600 | 0.394 | 13/30 |
| grounding_v2 | 17/30 | 0.567 | 0.311 | 12/30 |

The Grounding-first v2 experiment did not improve grounding agreement. It slightly reduced both
agreement rate and Cohen's kappa.

## Interpretation

This is a useful negative result. The previous error analysis correctly identified evidence-scope
discipline as the central failure mode, but simply adding stricter rubric text and splitting
grounding into a first-stage call was not enough to make the LLM judge reliable.

The v2 run introduced a new kind of over-conservatism. It correctly fixed some v1 false positives
such as release-note-only or broad-scope claims, but it also turned several owner-pass or
owner-unsure cases into fail. Examples include:

- FQ-001: owner judged the cited implementation hunk sufficient, while v2 failed grounding.
- FQ-005: owner judged the client-side leakage-avoidance hunk sufficient for the focus, while v2
  required broader server-side proof.
- FQ-015: owner judged the direct role-gating check sufficient, while v2 treated absence of bypass
  proof as grounding failure.
- FQ-021: owner judged exception propagation evidence sufficient, while v2 demanded more complete
  propagation proof.

The lesson is that a short rubric cannot reliably encode the human boundary between:

- evidence supporting a local review question;
- evidence proving a global absence or end-to-end guarantee;
- evidence being insufficient but still worth asking a reviewer to inspect.

## Decision

For the MVP, automated Focus Quality judging remains diagnostic only. It should not be used as a
formal KPI generator.

The honest final metric position is:

- deterministic evidence metrics and owner-reviewed labels can support final evaluation claims;
- Focus Quality can be reported as human/owner-calibrated on this 30-sample set;
- LLM Judge scores can be shown as a calibration experiment that found the boundary of automation,
  not as independent proof of product quality.

Further automation would require a heavier calibration design, such as more labeled examples,
few-shot judge calibration, adjudicated multi-rater labels, or a judge model trained/fine-tuned for
evidence-grounded review evaluation. That is Phase 2 work, not MVP scope.
