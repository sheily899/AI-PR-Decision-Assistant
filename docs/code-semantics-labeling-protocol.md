# Code-derived Constraint Blind-labeling Protocol

## Purpose

This protocol creates Ground Truth for the standalone `CodeSemanticReconciler` experiment. A label records a behavior constraint directly visible in an initial PR Diff; it is not an author requirement, a confirmed defect, or a Risk Synthesizer conclusion.

## Allowed and prohibited material

The annotator may read only the case's `input.patch` and its changed-file paths and line ranges. Do not read:

- any `storage/` session, experiment result, `code-semantics.json`, Brief, trace, evaluation report, or model output;
- PR review comments, post-merge discussion, security advisory text, or repository runtime output;
- another annotator's code-semantics labels.

## Label contract

Add `ground_truth.code_semantics` to the case JSON. A completed annotation must use `status: "blind_frozen"`, set the current `frozen_at` date, declare `annotation_basis: ["initial_patch"]`, and keep both `review_comments_used` and `generated_outputs_used` false.

Each constraint needs a `GT-CDC-###` ID, one concrete behavior statement, a changed `file_path`, an inclusive changed-Diff line range, and a short rationale. Prefer one testable semantic consequence per constraint. Do not create broad quality labels, implementation restatements without a behavioral consequence, or labels solely because a changed line looks important.

The dataset validator rejects a completed constraint whose file or line range does not belong to a changed Diff hunk. It also rejects a pending annotation that already contains constraints, so a case is either genuinely pending or genuinely frozen.

## Current split

| Status | Cases | Reason |
|---|---|---|
| `blind_frozen` | case-001–case-011 | case-003 and case-005–case-011 were labeled from raw Diff by the main agent before it viewed their code-semantics outputs. case-001, case-002, and case-004 were labeled by fresh, output-blind agents that received only their raw Diff. |
| `pending_blind_annotation` | None | The validator reports zero pending labels. |

## Completion gate

All 11 cases are now `blind_frozen`, so the label set may be used as an n=11 benchmark for the standalone code-semantics experiment. This does not establish any Risk improvement: Risk must remain unchanged until a separate, pre-registered consumption ablation is designed and run.
