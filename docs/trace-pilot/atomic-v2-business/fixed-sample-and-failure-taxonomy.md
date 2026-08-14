# Business Atomic V2 Fixed Sample and Failure Taxonomy

Date: 2026-08-14

Status: fixed diagnostic sample for follow-up Risk Synthesizer comparisons. This is not a
human-calibrated KPI.

## Purpose

This file fixes the exact sample set used by the Business Atomic V2 blind adjudication pilot. All
follow-up comparisons must reuse the same 10 atomic GT requirements below. Do not compare a new run
against a different sample set, because that would mix model behavior with sample selection effects.

The pilot contains 4 anonymous blind items and 10 atomic GT requirement judgments. The 4 blind items
come from 2 business-semantics cases, each evaluated in both `diff_only` and `requirement_diff`
modes.

The maintainer-only mapping below may be used to audit sample identity. It must not be shown to blind
adjudicators.

## Fixed Test Cases

| Sample ID | blind_id | case_id | mode | GT requirement | Scenario |
|---|---|---|---|---|---|
| BIZ-E2E-001 | BLIND-001 | case-003 | requirement_diff | GT-REQ-001: Promotion rules may use checkout/order price predicates and reward types. | Promotion rules / checkout pricing |
| BIZ-E2E-002 | BLIND-001 | case-003 | requirement_diff | GT-REQ-002: Catalogue and checkout/order promotion rule types must not be mixed. | Promotion rule type isolation |
| BIZ-E2E-003 | BLIND-001 | case-003 | requirement_diff | GT-REQ-003: Applicable promotion rules must preserve the documented discount calculation semantics. | Discount calculation semantics |
| BIZ-E2E-004 | BLIND-002 | case-004 | diff_only | GT-REQ-001: An order must expose refund status NONE, PARTIAL, or FULL according to its transactions. | Refund status |
| BIZ-E2E-005 | BLIND-002 | case-004 | diff_only | GT-REQ-002: Payment and charge balance reporting must not treat refunded value as still charged. | Payment balance integrity |
| BIZ-E2E-006 | BLIND-003 | case-003 | diff_only | GT-REQ-001: Promotion rules may use checkout/order price predicates and reward types. | Promotion rules / checkout pricing |
| BIZ-E2E-007 | BLIND-003 | case-003 | diff_only | GT-REQ-002: Catalogue and checkout/order promotion rule types must not be mixed. | Promotion rule type isolation |
| BIZ-E2E-008 | BLIND-003 | case-003 | diff_only | GT-REQ-003: Applicable promotion rules must preserve the documented discount calculation semantics. | Discount calculation semantics |
| BIZ-E2E-009 | BLIND-004 | case-004 | requirement_diff | GT-REQ-001: An order must expose refund status NONE, PARTIAL, or FULL according to its transactions. | Refund status |
| BIZ-E2E-010 | BLIND-004 | case-004 | requirement_diff | GT-REQ-002: Payment and charge balance reporting must not treat refunded value as still charged. | Payment balance integrity |

## Current V2 Blind Result

The current V2 blind adjudication result is recorded in
`blind-responses-independent-agent-v2-draft.json` and summarized in
`independent-agent-v2-adjudication-record.md`.

| Dimension | Pass | Unsure | Fail | Total |
|---|---:|---:|---:|---:|
| Requirement Match | 4 | 1 | 5 | 10 |
| Mapping Relevance | 5 | 1 | 4 | 10 |
| Mapping Evidence Sufficiency | 2 | 2 | 6 | 10 |
| Focus Quality | 2 | 0 | 8 | 10 |
| Focus Grounding | 1 | 1 | 8 | 10 |
| Strict E2E | 1 | 0 | 9 | 10 |

## Mapping Evidence Sufficiency Failures

Six of ten atomic requirements failed Mapping Evidence Sufficiency. They fall into three recurring
patterns.

| Sample ID | Status | Failure type | Short explanation |
|---|---|---|---|
| BIZ-E2E-003 | fail | related-but-too-thin evidence | The cited discount hunk is relevant but mostly a narrow docstring/comment change, not enough to show preservation of full discount semantics. |
| BIZ-E2E-004 | fail | wrong semantic target | The prediction drifted toward null/undefined checks and did not map the refund-status obligation. |
| BIZ-E2E-005 | fail | wrong semantic target | The mapping did not address payment or charge balance reporting with refunded value deducted. |
| BIZ-E2E-006 | fail | peripheral/changelog evidence | The cited evidence is too shallow for checkout/order predicate and reward-type implementation. |
| BIZ-E2E-007 | fail | peripheral/changelog evidence | The cited evidence does not show the validation path that rejects mixed rule types. |
| BIZ-E2E-008 | fail | unrelated or insufficient evidence | The cited evidence does not support downstream discount calculation semantics. |

Two additional cases were `unsure`, not `fail`:

| Sample ID | Status | Pattern | Short explanation |
|---|---|---|---|
| BIZ-E2E-001 | unsure | partial implementation evidence | Evidence shows order predicate input, but not enough to confirm price predicate and reward-type coverage. |
| BIZ-E2E-009 | unsure | missing resolver/calculation context | Evidence shows fields/enums/status definitions, but not enough to confirm transaction-based computation. |

## Focus Quality Failures

Eight of ten atomic requirements failed Focus Quality. They fall into three recurring patterns.

| Sample ID | Status | Failure type | Short explanation |
|---|---|---|---|
| BIZ-E2E-001 | fail | wrong review question scope | The focus asks about catalogue data leakage and empty checkout, not the core price predicate and reward-type obligation. |
| BIZ-E2E-004 | fail | no focus produced | No predicted focus was available for this GT requirement. |
| BIZ-E2E-005 | fail | no focus produced | No predicted focus was available for this GT requirement. |
| BIZ-E2E-006 | fail | no focus produced | No predicted focus was available for this GT requirement. |
| BIZ-E2E-007 | fail | no focus produced | No predicted focus was available for this GT requirement. |
| BIZ-E2E-008 | fail | no focus produced | No predicted focus was available for this GT requirement. |
| BIZ-E2E-009 | fail | no focus produced | No predicted focus was available for this GT requirement. |
| BIZ-E2E-010 | fail | no focus produced | No predicted focus was available for this GT requirement. |

The two Focus Quality passes were:

| Sample ID | Status | Short explanation |
|---|---|---|
| BIZ-E2E-002 | pass | The focus asks whether mixed catalogue and checkout/order rule types can bypass segregation. |
| BIZ-E2E-003 | pass | The focus asks about discount semantics, reward types, and stacking-rule test coverage. |

## Comparison Rule

Any future Risk Synthesizer comparison must use the same 10 `Sample ID` rows above and must report:

- the same six adjudication dimensions;
- the same `pass` / `unsure` / `fail` label set;
- the same strict aggregation rule from `rubric-v2.md`;
- whether the compared output comes from the same frozen sessions or newly generated sessions.

If newly generated sessions are used, the report must state that model resampling is an additional
variable. If only historical sessions are used, the report must state that it evaluates scoring and
adjudication behavior only, not a newly generated model output.
