# Focus Quality Judge V1 Against Revised Owner Labels

Date: 2026-08-14

Scope: the same 30 evidence packages, `deepseek-v4-pro`, and provider parameters used by the
other calibration runs. The only comparison change is that the existing V1 Judge was scored
against the revised owner labels established by the product-correct Grounding definition:

> Requirement + Evidence are sufficient to reasonably raise the Review Focus for human
> verification; they do not need to prove or answer the Focus in advance.

The V1 Judge prompt itself was intentionally left unchanged. This run therefore tests whether the
original one-call Judge naturally aligns with the revised human standard; it does not test another
prompt revision.

## Result

| Run | Grounding matches | Agreement | Cohen's kappa | All-dimension exact match |
|---|---:|---:|---:|---:|
| V1, original owner labels | 18/30 | 0.600 | 0.394 | 13/30 |
| V2 strict, original owner labels | 17/30 | 0.567 | 0.311 | 12/30 |
| V2 revised, revised owner labels | 20/30 | 0.667 | 0.242 | 17/30 |
| V1, revised owner labels | 19/30 | 0.633 | 0.295 | 15/30 |

The V1 run scored slightly fewer raw Grounding matches than V2 revised, but obtained a higher
kappa. Label distribution explains much of that difference:

| Source | Pass | Fail | Unsure |
|---|---:|---:|---:|
| Revised owner labels | 18 | 12 | 0 |
| V1 Judge | 16 | 12 | 2 |
| V2 revised Judge | 24 | 6 | 0 |

V1 remained more conservative and its label distribution happened to be closer to the owner
distribution. V2 revised learned the expanded “reasonable review question” allowance, but applied
it too broadly and became pass-biased.

## V1 Grounding Disagreements

| Sample | Owner | V1 | Interpretation |
|---|---|---|---|
| FQ-004 | fail | pass | Missed direct evidence conflict: tests expect 405 rather than the Focus's 403 premise. |
| FQ-005 | pass | fail | Required broader proof despite direct leakage-avoidance behavior in the cited change. |
| FQ-007 | fail | pass | Treated a different idempotency mechanism as support for the required identifiers. |
| FQ-008 | pass | fail | Did not accept a real endpoint permission patch as grounds for an analogous-endpoint check. |
| FQ-009 | pass | fail | Did not accept a real archived-state mixin guard as grounds for checking its consumers. |
| FQ-011 | pass | fail | Required the documentation to prove the API behavior instead of allowing a contract check. |
| FQ-012 | pass | unsure | Recognized relevance but did not accept the new CTE path plus parity requirement as sufficient. |
| FQ-015 | pass | fail | Required evidence of an actual bypass although the Focus reasonably asks whether bypass is possible. |
| FQ-019 | fail | pass | Missed that the Focus's “removed check” premise conflicts with the retained guarded check. |
| FQ-022 | fail | pass | Accepted an invented exclusive-access mechanism for an ordering-only fix. |
| FQ-027 | fail | unsure | Did not fully reject a generic backward-compatibility claim unsupported by a requirement. |

## Interpretation

The V1 result does not overturn the previous conclusion. Its higher kappa than V2 revised reflects
better class balance, not reliable understanding of the revised Grounding boundary. V1 remains too
strict on legitimate reviewer questions while still accepting several evidence conflicts or invented
mechanisms.

Remote model sampling was not seeded, so individual differences between runs include resampling
noise. The experiments support a directional comparison of rubric behavior, not a precise estimate
of each prompt's independent effect.

## Decision

Neither V1 nor V2 revised is sufficiently calibrated to generate a formal Focus Quality KPI.
The revised owner definition remains authoritative; automated Judge output remains diagnostic.
No additional Judge prompt iteration is recommended for the MVP.
