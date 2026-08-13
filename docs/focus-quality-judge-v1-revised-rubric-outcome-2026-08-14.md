# Focus Quality Judge V1 Revised Rubric Outcome

Date: 2026-08-14

Scope: the same 30 evidence packages, revised owner labels, `deepseek-v4-pro`, and provider
parameters used by the preceding calibration experiments.

## Experimental Variable

`v1_revised` uses one model call to judge Grounding, Relevance, Specificity, and Actionability
together. Its Grounding definition is the revised product definition:

> Requirement + Evidence are sufficient to reasonably raise the Review Focus for human
> verification; they do not need to prove or answer the Focus in advance.

This differs from `grounding_v2_revised`, which judges Grounding in a separate first call, locks
that label, and then makes a second call for the remaining dimensions. Existing V1 and V2 behavior
was preserved.

## Result

| Run | Structure | Grounding matches | Agreement | Cohen's kappa | All-dimension exact match |
|---|---|---:|---:|---:|---:|
| V1 with revised owner labels | one call, old Grounding text | 19/30 | 0.633 | 0.295 | 15/30 |
| V2 revised | two calls, revised Grounding text | 20/30 | 0.667 | 0.242 | 17/30 |
| V1 revised | one call, revised Grounding text | 22/30 | 0.733 | 0.375 | 20/30 |

`v1_revised` is the strongest of the three observed configurations. Judging all four dimensions
together may provide useful semantic context that is lost when Grounding is isolated and locked
before Relevance, Specificity, and Actionability are considered. This is a directional inference,
not a precise causal estimate, because the remote model was not run with a fixed seed.

## Remaining Grounding Errors

All eight Grounding disagreements were false positives (`owner=fail`, `Judge=pass`):

| Sample | Failure mode |
|---|---|
| FQ-002 | Treated a release note as sufficient evidence for migration-planner behavior. |
| FQ-003 | Treated a changelog announcement as sufficient to raise unsupported catalogue-data and empty-checkout concerns. |
| FQ-007 | Accepted evidence for a different idempotency mechanism and identifier contract. |
| FQ-016 | Missed that the Focus premise conflicts with the explicit `fallback=False` behavior. |
| FQ-018 | Accepted test scaffolding without evidence of the event-emission gate named by the Focus. |
| FQ-019 | Missed that the empty-string check remained and was guarded, rather than removed. |
| FQ-022 | Accepted an invented exclusive-access mechanism for an ordering-only race fix. |
| FQ-027 | Accepted generic backward-compatibility language without a corresponding requirement. |

Label distribution confirms the remaining permissive bias:

| Source | Pass | Fail |
|---|---:|---:|
| Revised owner labels | 18 | 12 |
| V1 revised Judge | 26 | 4 |

The Judge no longer rejected any owner-pass Grounding sample in this run, but achieved that recall
by accepting two thirds of the owner-fail samples. For a reliability metric, that false-positive
pattern is material: a plausible but unsupported Focus must not receive formal KPI credit.

## Operational Note

The first run attempt stopped before producing results because DeepSeek returned malformed JSON on
the first sample. A complete retry with identical parameters succeeded for all 30 samples. This is
remote response-format noise, not a Grounding classification result; no partial outputs were mixed
into the completed run.

## Decision

`v1_revised` is the preferred experimental Judge configuration if automated diagnostics are needed:
it is cheaper than the two-call V2 structure and produced better observed agreement. It still does
not meet the standard for an automated formal KPI because Grounding kappa is only 0.375 and all
remaining Grounding errors are false positives.

The authoritative Focus Quality result remains owner/human-calibrated. Automated Judge output
remains diagnostic, and no further Judge prompt iteration is recommended for the MVP.
