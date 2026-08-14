# Final Evaluation KPI Results

Date: 2026-08-14

This file consolidates the metrics that are actually available after the n=23 business trace audit. It keeps future optimization notes separate from current product claims. The L2 Strict E2E value uses the full manual review adjustment: 10/13, not the original AI-blind 13/13.

## Current KPI table

| Metric | Value | Denominator | Status | Interpretation |
|---|---:|---|---|---|
| Explicit Requirement Recall / business n=23 / Requirement+Diff | 0.751 | all explicit GT requirements | final KPI - deterministic | Author-provided business requirements are extracted much better when requirement text is supplied. |
| Explicit Requirement Recall / business L1 / Requirement+Diff | 0.773 | L1 explicit GT requirements | final KPI - deterministic | Best current evidence for formal requirement document plus Diff. |
| Explicit Requirement Recall / business L2 / Requirement+Diff | 0.727 | L2 explicit GT requirements | final KPI - deterministic | PR descriptions also support explicit requirement extraction, but this is weaker than true L1 evidence. |
| Strict E2E Trace Coverage / Requirement+Diff all | 23/32 = 0.719 | 32 atomic obligations | final KPI - human-reviewed adjustment | Full chain closes for 23/32 Requirement+Diff obligations after L2 human review adjustment. |
| Strict E2E Trace Coverage / Requirement+Diff L1 | 13/19 = 0.684 | 19 L1 atomic obligations | final KPI - AI blind adjudication, needs future human audit | True L1 path shows strong but imperfect full-chain closure; failures cluster in multi-obligation cases. |
| Strict E2E Trace Coverage / Requirement+Diff L2 human-reviewed | 10/13 = 0.769 | 13 L2 atomic obligations | final KPI - human-reviewed adjustment | The original AI blind 13/13 was too optimistic; full manual review downgrades three obligations. |
| Strict E2E Trace Coverage / Diff-only L3 | 0/32 = 0.000 | 32 atomic obligations | baseline KPI - deterministic grouping | Diff-only has no author requirement source, so the strict requirement-to-focus chain does not close. |
| Support-aware Mapping Evidence Sufficiency / Requirement+Diff AI blind | 30/32 = 0.938 | 32 Requirement+Diff atomic obligations | diagnostic KPI - needs L1/L2 human audit | AI blind scoring says mapping evidence is usually sufficient, but L2 manual review found at least one over-accepted changeset/release-note mapping. |
| Evidence-supported Focus Grounding / Requirement+Diff AI blind | 26/32 = 0.812 | 32 Requirement+Diff atomic obligations | diagnostic KPI - needs human calibration | Focus grounding is promising but known to be over-accepted by AI adjudication; use as diagnostic, not standalone claim. |
| Human/Owner-Calibrated Focus Quality Judge Agreement | 19/30 grounding matches; Cohen kappa 0.295 | 30 sampled focus items | not final KPI | Automated judge is not calibrated enough for formal Focus Quality KPI; owner labels remain authoritative. |
| Semantic Constraint Coverage | not scored for business n=23; maintenance CodeSemanticReconciler evidence-covered 11/16 | separate semantic labels | experimental only | This remains a separate harder capability and must not be mixed back into Explicit Requirement Recall. |
| Product/User Metrics | not yet validated | real reviewer studies required | future validation only | No current claim for reviewer time reduction, preference, acceptance rate, or production false-positive rate. |

## Human-adjusted Strict E2E summary

| Group | Pass | Unsure | Fail | Total | Coverage |
|---|---:|---:|---:|---:|---:|
| All arms | 23 | 0 | 41 | 64 | 0.359 |
| Requirement+Diff all | 23 | 0 | 9 | 32 | 0.719 |
| Requirement+Diff L1 | 13 | 0 | 6 | 19 | 0.684 |
| Requirement+Diff L2 human-reviewed | 10 | 0 | 3 | 13 | 0.769 |
| Diff-only L3 | 0 | 0 | 32 | 32 | 0.000 |

## Optimization direction parked for later

The current product should not be changed in this step. The evidence-backed future optimization direction is to tighten evidence sufficiency and focus grounding: distinguish implementation/test/doc/changelog/import evidence, prevent release-note or setup hunks from satisfying implementation mapping, and require Top Review Focus items to cite evidence that supports the actual reviewer question. This is a future Agent/Product change, not part of the current metric completion.

## What can be claimed now

The strongest honest claim is that Requirement+Diff improves structured business requirement extraction and closes an auditable full review trace for 23/32 business obligations after human adjustment. Diff-only L3 does not close the strict trace because no author requirement source is provided. Focus Quality automation remains diagnostic rather than a final KPI.
