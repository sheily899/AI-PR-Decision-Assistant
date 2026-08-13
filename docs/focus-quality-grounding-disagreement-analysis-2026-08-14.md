# Focus Quality Grounding Disagreement Analysis

Date: 2026-08-14

Scope: 12 grounding disagreements from the 30-sample Focus Quality auto-judge calibration run.

Inputs:

- Owner labels: `storage/evaluation/focus-quality-owner-labels-from-user.csv`
- Auto-judge output: `storage/evaluation/focus-quality-calibration-2026-08-14.json`
- Evidence packages: `docs/focus-quality-evidence-export-2026-08-13.md`

This is an error analysis of the judge calibration layer only. It does not modify Agents,
prompts, models, datasets, thresholds, or product behavior.

## Executive Summary

The DeepSeek V4 Pro judge matched owner grounding labels on 18/30 samples. The remaining 12
grounding disagreements are not random. Most disagreements come from one boundary issue:

> The auto judge often treats evidence as sufficient when it is merely relevant, or fails to
> consistently enforce that the review claim's scope must be no broader than the cited evidence.

This supports the proposed rule `claim scope <= evidence scope` as the right next hypothesis to
test before attempting another full judge automation pass.

However, the disagreements also show that this rule is not enough by itself. Some cases require
separate rules for evidence type strength, such as "release notes do not prove implementation",
"tests prove only tested paths", and "dependency metadata does not prove repository-wide import
removal".

## Category Summary

| Category | Count | Samples | What it means |
|---|---:|---|---|
| Scope exceeds evidence | 6 | FQ-005, FQ-008, FQ-009, FQ-015, FQ-017, FQ-030 | The focus asks about all paths, all endpoints, bypasses, or full enforcement while the evidence shows only a narrower path. |
| Evidence merely related | 4 | FQ-002, FQ-011, FQ-012, FQ-025 | The cited evidence is on-topic but does not prove the specific claim. |
| Evidence conflict | 1 | FQ-019 | The cited evidence contradicts the focus premise. |
| Wrong or noisy evidence citation | 1 | FQ-029 | The focus is partly about real changes, but the cited evidence set includes unrelated hunks and broadens the claim. |
| Other | 0 | None | No grounding disagreement required a new category in this sample. |

## Item-Level Analysis

| Sample | Owner grounding | Judge grounding | Primary category | Evidence-based diagnosis | Would `claim scope <= evidence scope` help? |
|---|---|---|---|---|---|
| FQ-002 | fail | pass | Evidence merely related | The cited hunk is a release note saying unnecessary rollbacks were avoided. It does not show migration planner implementation or tests. The judge treated product/release-note relevance as implementation support. | Partly. A stronger rule is also needed: release notes/changelogs can support intent, but not implementation correctness. |
| FQ-005 | pass | fail | Scope exceeds evidence | The cited client-side hunk directly shows a generic permission-denied conflict message that avoids leaking archived state. The judge required server-side response evidence too. This is a stricter interpretation of full leakage prevention than the owner label used. | Yes, but in the opposite direction: the rubric must distinguish "this focus asks about the shown client handling" from "this focus proves full end-to-end leakage prevention". |
| FQ-008 | unsure | fail | Scope exceeds evidence | The evidence shows `check_permissions` added for a shown epics endpoint, but the focus asks about authenticated non-members, unauthenticated users, metadata leakage, and broader endpoint behavior. | Yes. The evidence supports a narrow endpoint-level permission-check question, not broad cross-endpoint behavior. |
| FQ-009 | unsure | pass | Scope exceeds evidence | The cited mixin has an archive-state edit guard, but the focus asks whether issues, tasks, wikis, and all relevant operations are consistently blocked. The judge accepted the mixin as if all endpoints were proven to use it. | Yes. This is a clean `claim scope > evidence scope` failure. |
| FQ-011 | unsure | fail | Evidence merely related | The documentation discusses partial payment/refund states and provider behavior, but does not directly specify API response fields or mismatched-state error handling. | Partly. Scope matters, but the stronger issue is evidence type: internal/provider documentation does not prove API response contract. |
| FQ-012 | unsure | fail | Evidence merely related | The hunk establishes a new shared-CTE provider path. It does not show equivalence tests or guards proving visible results match the old path. | Yes. Equivalence claims require comparative evidence, not just the presence of a new path. |
| FQ-015 | pass | unsure | Scope exceeds evidence | The cited code checks `state.allow_edit` against user roles. The judge hesitated because bypass through other edit paths is not proven. The owner judged the directly cited access-control check sufficient. | Yes. The rubric should separate "the shown check implements role gating here" from "no bypass exists anywhere". |
| FQ-017 | unsure | pass | Scope exceeds evidence | The evidence shows one method rejects `amount <= 0`; the focus asks whether all code paths reject zero and negative refund requests. The judge treated a local guard as global proof. | Yes. This is another clean `claim scope > evidence scope` failure. |
| FQ-019 | fail | pass | Evidence conflict | The owner notes the focus premise says an empty-string check was removed, while the diff actually adds an `isinstance(..., str)` guard and retains empty-string handling. The judge interpreted the changed condition as supporting the focus. | No, not primarily. This needs an evidence-conflict rule: if the focus premise contradicts the diff, grounding must fail. |
| FQ-025 | unsure | pass | Evidence merely related | Dependency metadata and changelog show Colorama removal from declared dependency surfaces, but do not prove every import or usage is gone across the repository. | Yes. The focus asks repo-wide absence; evidence proves declared dependency removal only. |
| FQ-029 | unsure | fail | Wrong or noisy evidence citation | The focus concerns Python 3 bytes and print compatibility. Some cited hunks support that, but the evidence set also includes cosmetic/error-handling hunks, and the question expands to "all affected" and "any remaining" runtime errors. | Yes, plus an evidence-selection rule: unrelated cited hunks should not count as support and can lower grounding. |
| FQ-030 | unsure | pass | Scope exceeds evidence | Tests validate several `_clean_predicates` invalid/missing predicate paths, but the focus asks whether any code paths can bypass catalogue/order segregation. The judge treated tested validation paths as proof against all bypasses. | Yes. Tests support tested paths only; they do not prove absence of untested bypasses. |

## What This Tells Us

The main failure pattern is not that the judge lacks general code understanding. It often understands
the topic correctly. The weakness is stricter: it does not reliably distinguish these three states:

1. Evidence is relevant to the focus.
2. Evidence supports the specific focus claim.
3. Evidence proves the full scope implied by words like "all", "every", "any", "no bypass", or
   "fully ensure".

For KPI purposes, only the second and third states should pass grounding, depending on the claim's
wording. The current judge frequently upgrades state 1 into state 2 or 3.

## Recommended Rule Additions for a Grounding-First Judge v2

These rules should be tested on the same 30-sample calibration set before using any LLM judge score
as a KPI:

1. Claim scope must not exceed evidence scope.
   If a focus asks about all endpoints, all code paths, all imports, no bypasses, or full
   equivalence, the cited evidence must include broad implementation coverage, explicit tests, or
   repository-wide proof. A single local hunk is insufficient.

2. Evidence type strength must be explicit.
   Changelogs, release notes, and documentation can support intent or public contract, but they do
   not prove implementation correctness unless the focus is explicitly about documentation quality.

3. Tests prove tested paths only.
   A test hunk can ground a focus about the tested scenario. It cannot ground a claim that no other
   path bypasses the behavior.

4. Related evidence is not supporting evidence.
   A hunk in the same feature area should be treated as `insufficient_evidence` unless it directly
   supports the claim/question.

5. Evidence conflict overrides plausibility.
   If the cited diff contradicts the focus premise, grounding must be `unsupported` even if the
   question is relevant and actionable.

6. Noisy evidence should not help grounding.
   If the focus cites multiple hunks and only some are relevant, the judge should evaluate whether
   the actually supporting hunks are enough. Unrelated hunks must not inflate grounding.

## Decision Implication

The current auto judge should remain a diagnostic tool, not a formal Focus Quality KPI generator.
The calibration experiment is still valuable because it identified a concrete, testable failure mode:
the judge lacks a reliable evidence-scope discipline.

The next defensible step is a narrow Grounding-first Judge v2 experiment. Success should be judged
primarily by whether grounding agreement and Cohen's kappa improve on these same 30 samples. If that
does not improve substantially, Focus Quality should remain human-calibrated for the MVP and should
not be automated for interview-facing KPI claims.
