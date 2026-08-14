# Risk-Only Candidate-Verify-Rank E2E Adjudication

Date: 2026-08-14

Status: AI blind adjudication diagnostic. This is not a human-calibrated KPI.

## Fixed Sample

This run uses the same fixed Business Atomic V2 sample defined in
`docs/trace-pilot/atomic-v2-business/fixed-sample-and-failure-taxonomy.md`:

- `case-003 / diff_only`
- `case-003 / requirement_diff`
- `case-004 / diff_only`
- `case-004 / requirement_diff`

These 4 blind items contain 10 atomic GT requirement judgments. The GT requirements, predicted
requirements, and predicted mappings were held fixed from the historical sessions. Only Risk
Synthesizer was rerun, using the Candidate -> Verify -> Rank implementation.

## Mechanical Diff

| blind_id | GT same | Requirement same | Mapping same | Old focus count | New focus count |
|---|---:|---:|---:|---:|---:|
| BLIND-001 | yes | yes | yes | 3 | 3 |
| BLIND-002 | yes | yes | yes | 0 | 2 |
| BLIND-003 | yes | yes | yes | 0 | 0 |
| BLIND-004 | yes | yes | yes | 0 | 3 |

This confirms the comparison isolates Risk Synthesizer behavior. Requirement and Mapping outputs did
not change.

## V2 Rubric Results

| Dimension | Previous Pass | Previous Unsure | Previous Fail | New Pass | New Unsure | New Fail | Delta |
|---|---:|---:|---:|---:|---:|---:|---|
| Requirement Match | 4 | 1 | 5 | 4 | 1 | 5 | unchanged |
| Mapping Relevance | 5 | 1 | 4 | 5 | 0 | 5 | roughly unchanged; one unsure became fail |
| Mapping Evidence Sufficiency | 2 | 2 | 6 | 2 | 2 | 6 | unchanged |
| Focus Quality | 2 | 0 | 8 | 5 | 0 | 5 | +3 pass |
| Focus Grounding | 1 | 1 | 8 | 2 | 0 | 8 | +1 pass |
| Strict E2E | 1 | 0 | 9 | 2 | 0 | 8 | +1 pass |

## Interpretation

The Candidate -> Verify -> Rank change improved the Risk layer on the fixed sample, but the
improvement is bounded:

- It recovered review focus output for `BLIND-002` and `BLIND-004`, where the historical Risk output
  had no focus items.
- It improved Focus Quality from `2/10` to `5/10`, meaning more questions were directionally useful
  for Reviewer attention.
- It improved Strict E2E from `1/10` to `2/10`, because only one of those newly better focus chains
  also had enough grounding evidence to close the full trace.
- It did not improve Requirement Match or Mapping Evidence Sufficiency, as expected, because this run
  deliberately held Requirement Interpreter and Change Mapper outputs fixed.

The remaining bottleneck is not simply "Risk asks no question." The narrower issue is that several
questions are now useful but still not sufficiently grounded in code evidence, especially when the
fixed Mapping evidence itself is thin or aimed at the wrong semantic target.

## Per-Requirement Strict E2E

| Sample | strict_e2e | Main blocker |
|---|---|---|
| BIZ-E2E-001 | fail | Focus asks the wrong scope for price predicates and reward-type validation. |
| BIZ-E2E-002 | pass | Full chain closed for mixed catalogue and checkout/order rule-type rejection. |
| BIZ-E2E-003 | fail | Mapping evidence and focus grounding rely on too-thin discount semantics evidence. |
| BIZ-E2E-004 | fail | Requirement and mapping miss transaction-based refund status. |
| BIZ-E2E-005 | fail | Requirement and mapping miss refunded-value balance reporting; focus is directionally useful but ungrounded. |
| BIZ-E2E-006 | fail | Diff-only output does not recover the promotion predicate/reward-type requirement. |
| BIZ-E2E-007 | fail | Diff-only output does not recover the mixed rule-type requirement. |
| BIZ-E2E-008 | fail | Diff-only output does not recover discount calculation semantics. |
| BIZ-E2E-009 | fail | Focus quality improved, but grounding lacks transaction computation evidence. |
| BIZ-E2E-010 | pass | Full chain closed for refunded-value balance reporting. |

## Boundary

This result should be used as a small fixed-sample diagnostic, not a final product KPI. It isolates
the Risk Synthesizer change well, but it uses only 10 atomic GT judgments from 2 business cases.
