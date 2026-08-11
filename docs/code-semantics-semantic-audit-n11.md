# Code-derived Constraint Semantic Audit - n=11

**Audit date:** 2026-08-11

**Scope:** A post-run, output-aware audit of the 30 standalone `CodeDerivedConstraint` candidates
against the frozen `ground_truth.code_semantics` labels. It is exploratory evidence, not a
pre-registered confirmatory metric and must not be used to filter candidates before a downstream
evaluation.

## Rubric

Each candidate was classified using its statement, cited Diff evidence, and the frozen label:

- **target match:** expresses a frozen target constraint, or a directly testable behavior that
  operationalizes it;
- **related but target-external:** factually supported by the cited Diff, but does not recover a
  frozen target constraint; sending it to Risk would still add reviewer attention;
- **target-divergent:** discusses a different semantic path from the frozen target, so same-hunk
  location must not be treated as a hit;
- **missed:** a frozen target has no candidate that expresses it.

The labels are intentionally sparse. Therefore the audit does not call a target-external candidate
incorrect merely because it lacks a matching label; it instead treats it as unproven incremental
input for Risk.

## Results

| Case | Frozen targets | Target-match candidates | Related but target-external | Target-divergent | Missed targets | Audit note |
|---|---:|---:|---:|---:|---:|---|
| case-001 | 1 | 1 | 3 | 0 | 0 | Bytes migration is recovered; exception and print migration facts are extra. |
| case-002 | 1 | 1 | 0 | 0 | 0 | Correctly preserves non-string custom-equality behavior. |
| case-003 | 2 | 1 | 2 | 0 | 1 | Local import movement is recovered; the non-empty pager-command condition is not. |
| case-004 | 1 | 0 | 0 | 0 | 1 | No constraint was emitted. |
| case-005 | 1 | 1 | 0 | 0 | 0 | Finalizer close order is recovered. |
| case-006 | 1 | 2 | 0 | 0 | 0 | Both implementation and CRLF regression behavior express the frozen concern. |
| case-007 | 1 | 3 | 1 | 0 | 0 | Output format and escaping are recovered; deleted-test commentary is not a usable constraint. |
| case-008 | 2 | 4 | 1 | 0 | 0 | Dependency and echo behavior are recovered; documentation migration is extra. |
| case-009 | 2 | 0 | 0 | 3 | 2 | Candidates focus on `None` handling, not empty bytes / binary newline behavior. |
| case-010 | 2 | 1 | 2 | 0 | 1 | Yield-before-failure is recovered; global stress-test collection is not. |
| case-011 | 2 | 4 | 0 | 0 | 0 | Normalization and containment behavior are recovered, including tests. |
| **Total** | **16** | **18** | **9** | **3** | **5** | **Target coverage: 11/16 (0.688); target-match candidate share: 18/30 (0.600).** |

## Interpretation

This audit confirms that code-derived constraints can recover important fine-grained behavior in
several cases, especially case-002, case-006, case-007, case-008, and case-011. It also confirms
that evidence-location coverage is insufficient as a quality proxy: case-009 is anchored in a
nearby hunk but misses both frozen bytes semantics, and case-004 has no output.

Nine target-external and three target-divergent candidates would be new inputs to Risk Synthesizer.
Their factual plausibility is not enough to assume they improve reviewer prioritization; they can
consume Top-3 capacity or introduce a misleading focus. Since no acceptance threshold was
pre-registered before the output-aware audit, these counts are decision evidence rather than a
claim of statistical performance.

## Closed-loop decision

The planned `Requirement+Diff+CodeSemantics` Risk consumption ablation is **not started**. There
is no safe evidence that forwarding all 30 candidates improves the Risk stage, and filtering them
using this Ground Truth audit would leak evaluation labels into the experimental input.

`CodeDerivedConstraint` remains a default-off, read-only artifact. A future consumption experiment
requires a pre-registered semantic-quality gate that is independent of the n=11 scoring labels,
plus a fixed-session `without` versus `with` Risk comparison that reports unsupported-claim rate,
Top-3 semantic quality, and added-focus rate.
