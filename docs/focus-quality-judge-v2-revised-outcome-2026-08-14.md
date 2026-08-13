# Focus Quality Judge V2 Revised Rubric Outcome

Date: 2026-08-14

Scope: the same 30 Focus Quality evidence packages, the same `deepseek-v4-pro` model,
and the same provider parameters used by the earlier calibration runs. No Agent, product
prompt, dataset, confidence threshold, or Review Focus output was changed.

## Revised Definition

Grounding now asks:

> Are the cited Requirement and Evidence sufficient to reasonably raise this Review Focus
> for human verification?

It no longer asks whether the evidence already proves or answers the Focus. A concrete local
change may therefore ground a consistency check across analogous endpoints, callers, code paths,
imports, or boundary cases. The wider scope is the target of review, not a claim that repository-wide
behavior has already been proven.

The owner labels for FQ-008, FQ-009, FQ-011, FQ-012, FQ-017, FQ-020, FQ-023, FQ-025,
FQ-029, and FQ-030 were revised from `unsure` to `pass` under this definition. All other owner
labels and all Relevance, Specificity, and Actionability labels were preserved.

## Calibration Result

| Run | Owner rubric | Grounding matches | Agreement | Cohen's kappa | All-dimension exact match |
|---|---|---:|---:|---:|---:|
| V1 | original | 18/30 | 0.600 | 0.394 | 13/30 |
| V2 strict | original | 17/30 | 0.567 | 0.311 | 12/30 |
| V2 revised | revised | 20/30 | 0.667 | 0.242 | 17/30 |

The V2 revised Judge matched 8 of the 10 owner labels changed by the new definition. This shows
that the model partially understood the intended distinction between evidence that reasonably
triggers a review question and evidence that already proves the answer.

However, the revised Judge also became too permissive. It produced `pass` for 24/30 samples while
the owner rubric produced `pass` for 18/30. The 10 remaining Grounding disagreements were:

| Sample | Owner | Judge | Main issue |
|---|---|---|---|
| FQ-002 | fail | pass | Release-note evidence does not expose the migration-planner behavior being questioned. |
| FQ-004 | fail | pass | The cited tests conflict with the Focus premise: they expect 405 rather than 403. |
| FQ-006 | fail | pass | Documentation describes the rule but supplies no implementation evidence for enforcement. |
| FQ-007 | fail | pass | Requirement and evidence use different idempotency mechanisms and identifiers. |
| FQ-011 | pass | fail | The Judge still required API implementation proof instead of recognizing a reasonable contract check. |
| FQ-016 | fail | pass | The Focus premise conflicts with the code's explicit `fallback=False` behavior. |
| FQ-019 | fail | pass | The Focus says the empty-string check was removed, while the evidence shows it was retained behind a type guard. |
| FQ-020 | pass | fail | The Judge still treated missing proof of the replacement import location as a Grounding failure. |
| FQ-022 | fail | pass | The Focus invents an exclusive-access mechanism not supported by the ordering-only fix. |
| FQ-027 | fail | pass | The Focus expands a permission-error parsing change into generic backward compatibility without a concrete requirement. |

## Why Kappa Fell While Exact Matches Rose

The revised owner labels contain 18 `pass` and 12 `fail` labels; the Judge contains 24 `pass` and
6 `fail`. Because both distributions are now dominated by `pass`, chance agreement is higher.
Cohen's kappa therefore penalizes the Judge's strong pass bias even though raw agreement improved
from 17/30 to 20/30. Both values are necessary: agreement shows improved literal matching, while
kappa exposes that the Judge still does not reliably distinguish supported review questions from
plausible but ungrounded ones.

## Decision

The revised Grounding definition is the correct product definition and should be retained for human
calibration. The automatic Judge is still diagnostic only and must not generate a formal KPI.

For the MVP:

- report Focus Quality as owner/human-calibrated on this fixed 30-sample set;
- report this Judge experiment as calibration evidence, including the negative result;
- do not claim automated Reviewer validation or an automated Focus Quality KPI;
- do not iterate another rubric version in the current phase.

The next formal metric should be deterministic End-to-End Trace Coverage, with Unsupported Claim
Rate as its reliability guardrail. Those metrics use frozen Ground Truth and do not depend on an
uncalibrated LLM Judge.
