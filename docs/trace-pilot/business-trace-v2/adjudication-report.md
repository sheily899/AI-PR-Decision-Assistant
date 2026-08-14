# Business Trace V2 Strict E2E Coverage Report

This report extends the original 10-item atomic pilot to all 23 business-semantics cases. It uses frozen atomic GT obligations, two arms per case, blind adjudication, five independent dimensions, and programmatic Strict E2E aggregation.

Scope: 23 cases × 2 arms = 46 blind items; 32 atomic GT obligations per arm = 64 obligation-level judgments.

Important controls: the blind package hides case IDs, arm labels, session fingerprints, and historical scores. Diff-only arms use the actual session requirement input (`No authored requirement was supplied...`) rather than the original case requirement text.

Adjudication note: the raw independent-agent response used `EV-DIFF-ONLY-INPUT` as a non-catalog placeholder in some evidence lists. For validation, `blind-responses-independent-agent-v2.validated.json` mechanically removes that placeholder only; statuses, reasons, prediction IDs, real evidence IDs, and strict labels are unchanged.

## Overall result

| Metric | Pass | Unsure | Fail | Total | Coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| Strict E2E | 26 | 0 | 38 | 64 | 0.406 |
| requirement_match | 30 | 0 | 34 | 64 | 0.469 |
| mapping_relevance | 33 | 28 | 3 | 64 | 0.516 |
| mapping_evidence_sufficiency | 33 | 0 | 31 | 64 | 0.516 |
| focus_quality | 28 | 1 | 35 | 64 | 0.438 |
| focus_grounding | 28 | 1 | 35 | 64 | 0.438 |

## Trace Coverage by arm and runtime input level

The table below is the original AI blind adjudication output after schema validation. The L2 Requirement+Diff group was later fully reviewed by the project owner because its 13/13 result was unusually sensitive.

| Arm | Runtime level | Strict pass | Unsure | Fail | Total obligations | Strict Trace Coverage |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| diff_only | L3 | 0 | 0 | 32 | 32 | 0.000 |
| requirement_diff | L1 | 13 | 0 | 6 | 19 | 0.684 |
| requirement_diff | L2 | 13 | 0 | 0 | 13 | 1.000 |

## Human-reviewed L2 adjustment

All 13 L2 Requirement+Diff obligations were manually rechecked at atomic-obligation granularity using only:

`GT obligation → predicted requirement → mapping claim + EV-HUNK → reviewer focus`

This review found that the original AI blind adjudicator was too permissive on three obligations, mainly treating directionally related evidence as sufficient grounding.

| Group | Original AI blind Strict E2E | Human-reviewed Strict E2E | Adjustment |
| --- | ---: | ---: | --- |
| requirement_diff / L2 | 13/13 = 1.000 | 10/13 = 0.769 | Downgraded 3 obligations from pass to fail |

| Case | GT obligation | Original | Human-reviewed | Main failed dimension | Reason |
| --- | --- | --- | --- | --- | --- |
| case-017 | GT-REQ-001 | pass | fail | focus_grounding | The focus evidence is too weak: cited hunks include test imports/mocks and a narrow delete path rather than evidence supporting the full authorization plus passkey-binding obligation. |
| case-019 | GT-REQ-001 | pass | fail | focus_quality | The focus reverses the premise: the diff avoids registering a fallback policy, but the focus asks as if the fallback policy is still registered and blocking later registration. |
| case-021 | GT-REQ-001 | pass | fail | mapping_evidence_sufficiency | The mapping cites a changeset/release-note hunk as primary support; the implementation condition appears elsewhere, so the mapping claim lacks sufficient implementation evidence. |

## Dimension breakdown by arm and runtime input level

### diff_only / L3

| Dimension | Pass | Unsure | Fail | Total | Pass rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| requirement_match | 0 | 0 | 32 | 32 | 0.000 |
| mapping_relevance | 3 | 28 | 1 | 32 | 0.094 |
| mapping_evidence_sufficiency | 3 | 0 | 29 | 32 | 0.094 |
| focus_quality | 2 | 1 | 29 | 32 | 0.062 |
| focus_grounding | 2 | 1 | 29 | 32 | 0.062 |

### requirement_diff / L1

| Dimension | Pass | Unsure | Fail | Total | Pass rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| requirement_match | 17 | 0 | 2 | 19 | 0.895 |
| mapping_relevance | 17 | 0 | 2 | 19 | 0.895 |
| mapping_evidence_sufficiency | 17 | 0 | 2 | 19 | 0.895 |
| focus_quality | 13 | 0 | 6 | 19 | 0.684 |
| focus_grounding | 13 | 0 | 6 | 19 | 0.684 |

### requirement_diff / L2

| Dimension | Pass | Unsure | Fail | Total | Pass rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| requirement_match | 13 | 0 | 0 | 13 | 1.000 |
| mapping_relevance | 13 | 0 | 0 | 13 | 1.000 |
| mapping_evidence_sufficiency | 13 | 0 | 0 | 13 | 1.000 |
| focus_quality | 13 | 0 | 0 | 13 | 1.000 |
| focus_grounding | 13 | 0 | 0 | 13 | 1.000 |

## Interpretation

- Requirement+Diff remains much stronger than Diff-only, but the original L2 13/13 result should not be reported as a final KPI. After full manual review, L2 Requirement+Diff is 10/13 rather than 13/13.
- Diff-only is correctly treated as L3 at runtime. Its Strict E2E coverage is lower because the system must infer business obligations from code changes alone.
- The biggest bottleneck remains evidence-grounded closure: the system often understands the requirement, but Mapping Evidence Sufficiency and Focus Grounding can still be too loose when the cited evidence is only a release note, import/test setup, or a directionally related but incomplete code path.
- This is still AI blind adjudication, not a human reviewer study. The result is a deterministic, auditable evaluation artifact suitable for internal capability tracking; external product claims still need human calibration.
