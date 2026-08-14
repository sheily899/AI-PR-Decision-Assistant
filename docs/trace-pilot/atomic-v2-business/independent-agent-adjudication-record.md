# Business Atomic V2 Blind Adjudication Draft

Date: 2026-08-14

Status: draft AI adjudication. This is not a human-calibrated KPI and must not be
reported as official End-to-End Trace Coverage.

## Isolation Protocol

- The adjudicator was instructed to read only `blind-package.json` and `blind-responses.json`.
- It was not allowed to read `maintainer-source-index.json`, dataset cases, sessions, source code,
  historical reports, prior scores, model identity, or expected conclusions.
- Judgments were evidence-closed: only GT, candidate outputs, and included EV evidence could be used.
- The rubric was fixed before judging and required per-GT decisions for requirement, mapping, and focus.
- Each judgment had to cite prediction IDs, evidence IDs, and one sentence of rationale.

## Draft Results

| Stage | Pass | Unsure | Fail | Total |
|---|---:|---:|---:|---:|
| Requirement match | 5 | 0 | 5 | 10 |
| Mapping supported | 3 | 2 | 5 | 10 |
| Focus supported | 1 | 1 | 8 | 10 |
| Full E2E trace complete | 1 | 0 | 9 | 10 |

The only fully passing chain is the mixed catalogue/order promotion-rule validation path in one
anonymized Saleor promotion sample. Several other requirements were detected, and some mappings were
supported, but the chain usually failed at the Top Review Focus stage.

## Interpretation

This draft supports a narrower and more honest claim than the earlier per-agent metrics: on this
small business-semantics pilot, the system can often recover explicit business requirements and
sometimes map them to useful code evidence, but it rarely carries the same requirement all the way
into an evidence-supported Reviewer Focus. The result should be used to prioritize trace-link and
Risk Synthesizer improvements, not as a final product KPI.

The old `atomic-v2` seventh judgment remains unchanged in its historical context and is not mixed
with this business-focused pilot.
