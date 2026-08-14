# Mapping Candidate Evidence E2E Adjudication

Date: 2026-08-14

Status: AI blind adjudication diagnostic. This is not a human-calibrated KPI.

## Fixed Sample

This run uses the same fixed Business Atomic V2 sample defined in
`docs/trace-pilot/atomic-v2-business/fixed-sample-and-failure-taxonomy.md`:

- `case-003 / diff_only`
- `case-003 / requirement_diff`
- `case-004 / diff_only`
- `case-004 / requirement_diff`

These 4 blind items contain 10 atomic GT requirement judgments.

For this comparison, historical `RequirementSet` outputs were held fixed. Change Mapper was rerun
with behavior-oriented hunk selection and `evidence_kind` hints. Risk Synthesizer used the already
fixed Candidate -> Verify -> Rank implementation and was not otherwise changed.

## Mechanical Diff

Compared with `atomic-v2-business-risk-only-cvr`, the fixed GT and predicted requirements remained
unchanged. Predicted mappings changed for all 4 blind items.

| blind_id | GT same | Requirement same | Mapping same | Previous focus count | New focus count |
|---|---:|---:|---:|---:|---:|
| BLIND-001 | yes | yes | no | 3 | 3 |
| BLIND-002 | yes | yes | no | 2 | 0 |
| BLIND-003 | yes | yes | no | 0 | 0 |
| BLIND-004 | yes | yes | no | 3 | 3 |

## V2 Rubric Results

| Dimension | Risk-only Pass | Risk-only Unsure | Risk-only Fail | Mapping-CVR Pass | Mapping-CVR Unsure | Mapping-CVR Fail | Delta |
|---|---:|---:|---:|---:|---:|---:|---|
| Requirement Match | 4 | 1 | 5 | 5 | 0 | 5 | +1 pass |
| Mapping Relevance | 5 | 0 | 5 | 5 | 3 | 2 | fewer hard failures |
| Mapping Evidence Sufficiency | 2 | 2 | 6 | 5 | 0 | 5 | +3 pass |
| Focus Quality | 5 | 0 | 5 | 4 | 0 | 6 | -1 pass |
| Focus Grounding | 2 | 0 | 8 | 4 | 0 | 6 | +2 pass |
| Strict E2E | 2 | 0 | 8 | 4 | 0 | 6 | +2 pass |

## Interpretation

The Change Mapper change produced a meaningful improvement on the fixed sample:

- Mapping Evidence Sufficiency improved from `2/10` to `5/10`.
- Focus Grounding improved from `2/10` to `4/10`, because Risk received stronger code evidence.
- Strict E2E improved from `2/10` to `4/10`.
- The improvement came from the `requirement_diff` arm, not from `diff_only`. Diff-only still failed
  because its fixed Requirement outputs did not recover the business obligations.

This supports the hypothesis that the previous bottleneck was not just Risk asking weak questions:
Change Mapper often supplied relevant but insufficient evidence. Prioritizing behavioral
implementation/test hunks and making evidence kind explicit helped Risk close more chains.

## Per-Requirement Strict E2E

| Sample | strict_e2e | Main blocker or pass reason |
|---|---|---|
| BIZ-E2E-001 | fail | Mapping improved, but focus still asks about catalogue-data dependency instead of price predicates and reward-type validation. |
| BIZ-E2E-002 | pass | Mixed catalogue and checkout/order rule-type rejection closed end to end. |
| BIZ-E2E-003 | pass | Discount calculation semantics now cite checkout discount recalculation evidence and close end to end. |
| BIZ-E2E-004 | fail | Diff-only requirement remains the wrong semantic target. |
| BIZ-E2E-005 | fail | Diff-only requirement remains the wrong semantic target. |
| BIZ-E2E-006 | fail | Diff-only output does not recover the promotion predicate/reward-type requirement. |
| BIZ-E2E-007 | fail | Diff-only output does not recover the mixed rule-type requirement. |
| BIZ-E2E-008 | fail | Diff-only output does not recover discount calculation semantics. |
| BIZ-E2E-009 | pass | Refund status now cites model, migration, update logic, and tests strongly enough to close the chain. |
| BIZ-E2E-010 | pass | Refunded-value balance reporting remains fully closed. |

## Boundary

This is still a small diagnostic, not a final KPI. It isolates the Change Mapper change better than
a full session rerun because the Requirement outputs were fixed and only 10 atomic GT judgments were
adjudicated.
