# Code-derived Constraint Experiment - n=11

**Run date:** 2026-08-11

**Provider:** DeepSeek V4 Pro

**Scope:** standalone `CodeSemanticReconciler` only; Risk Synthesizer was not run, modified, or evaluated.

## Fixed inputs and method

Each case used its frozen initial patch and the existing `Requirement+Diff` mapping from
`storage/evaluation/sessions-pro-toolloop-final-l3/{case_id}/requirement_diff/mapping.json`.
The reconciler received only hunk text actually cited by that mapping. Outputs are stored locally in
`storage/experiments/code-semantics-n11/{case_id}/code-derived-constraints.json`.

The n=11 `ground_truth.code_semantics` labels were frozen separately before this run. The runner
completed all 11 cases and emitted 30 constraints in total.

## Evidence-location proxy

The following is deliberately a narrow deterministic proxy:

- a Ground Truth label is *evidence-covered* when at least one predicted constraint cites a mapping
  hunk whose file and line range overlaps that label;
- a prediction is *evidence-aligned* when at least one of its cited mapping hunks overlaps any
  Ground Truth label.

It does **not** assert that the prediction's statement has the same semantic meaning as the label.
It is an audit of whether the standalone reconciler is looking in the right changed-code area.

| Case | Frozen labels | Predicted constraints | GT evidence-covered | Predictions evidence-aligned |
|---|---:|---:|---:|---:|
| case-001 | 1 | 4 | 1 | 2 |
| case-002 | 1 | 1 | 1 | 1 |
| case-003 | 2 | 3 | 2 | 2 |
| case-004 | 1 | 0 | 0 | 0 |
| case-005 | 1 | 1 | 1 | 1 |
| case-006 | 1 | 2 | 1 | 1 |
| case-007 | 1 | 4 | 1 | 3 |
| case-008 | 2 | 5 | 2 | 3 |
| case-009 | 2 | 3 | 2 | 3 |
| case-010 | 2 | 3 | 1 | 2 |
| case-011 | 2 | 4 | 2 | 2 |
| **Total** | **16** | **30** | **15 (0.938)** | **20 (0.667)** |

## Interpretation and audit findings

The evidence proxy is encouraging only as a localization result: 15 of 16 frozen constraints have a
predicted constraint anchored in the same changed-code region. It is not a semantic recall or precision
score. In particular, case-009's predictions cite the `echo` hunk but discuss `None` and generic pattern
matching rather than the frozen empty-bytes behavior; counting that as a semantic hit would overstate the
result. Case-004 emits no constraints at all, and case-010 does not clearly recover the frozen global
stress-test-collection constraint.

The output is therefore sufficient to justify a focused human semantic audit or a separately designed
semantic judge, but insufficient to claim an aggregate semantic-quality score, Requirement Recall
improvement, Review Focus improvement, or Risk reduction.

## Decision boundary

`CodeDerivedConstraint` remains a default-off, read-only experimental artifact. The n=11 run does not
authorize its use as Risk Synthesizer input. Any consumption experiment must pre-register an explicit
semantic matching rubric and compare identical core sessions with and without this input.
