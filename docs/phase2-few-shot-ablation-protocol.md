# Phase 2 two-channel few-shot local A/B protocol

## Question

Can a feature-flagged Requirement Interpreter second pass produce useful, Diff-cited code-derived constraints
without degrading the existing author-requirement channel?

## Fixed candidate and control

- **Control:** current Requirement Interpreter behavior; its saved n=11 sessions establish a semantic-constraint
  baseline of `0.000` Recall with no inferred-constraint precision denominator.
- **Candidate:** `enable_code_derived_constraints=True`. The first pass is unchanged. The second pass receives only
  selected Diff hunks, is guided by two bounded examples, and may emit zero or more `basis=inferred` points that cite
  only `EV-HUNK-*`. It is not the default product path.
- **Provider:** DeepSeek V4 Pro; one candidate run per arm. This is a directional experiment; remote sampling noise
  prevents attribution of small differences to the prompt alone.

## Fixed six-case sample

| Case | Frozen target | Reason for inclusion |
|---|---|---|
| case-001 | bytes preservation | Python 3 binary-data semantics |
| case-002 | custom equality guard | fine-grained type/equality acceptance constraint |
| case-004 | context-manager cleanup return | lifecycle and exception propagation |
| case-006 | encoded completion output | Windows newline/byte semantics |
| case-008 | Colorama removal policy | dependency and terminal behavior boundary |
| case-011 | symlink containment | path normalization and security boundary |

Each case runs both Diff-only (L3) and Requirement+Diff (L2) arms. New sessions are stored only under
`storage/evaluation/sessions-phase2-few-shot/`; the historical baseline is never overwritten.

## Measurements and stop rule

1. Semantic Constraint Recall and Inferred Constraint Precision are calculated only against the owner-reviewed
   English-equivalent labels.
2. The candidate must create at least one valid `EV-HUNK-*`-cited constraint in at least three of six cases in at
   one arm, and must not introduce an unsupported or non-Diff-cited constraint.
3. A full n=11 regeneration is eligible only if the candidate's Semantic Constraint Recall is above the 0.000 control
   baseline **and** every candidate constraint is evidence-valid. Precision remains descriptive because six cases are
   directional evidence, not a statistical test.
4. Any schema degradation, invalid evidence citation, or failure to meet the gate ends this line of prompt work. The
   result must be documented; no second prompt iteration is permitted in this experiment.

## Outcome (2026-08-12)

The fixed run completed only 6 of 12 arms, with just case-008 forming a matched Diff-only / Requirement+Diff pair.
Four of the six fixed cases produced at least one valid `EV-HUNK-*`-cited constraint in one completed arm, so the
mechanism can produce evidence-grounded output. However, completed outputs included clearly irrelevant constraints,
semantic precision was low, schema repairs occurred, and the incomplete arms prevent an attributable A/B result.

The gate is therefore **not met**. The feature flag remains off by default; no n=11/n=23 regeneration or second prompt
iteration is allowed under this protocol. The complete audit is in `docs/phase2-few-shot-ablation-outcome.md`.
