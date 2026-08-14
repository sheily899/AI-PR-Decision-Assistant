# Business Atomic V2 Blind Rubric

Date: 2026-08-14

Status: frozen for the next business trace blind adjudication run.

This rubric evaluates each atomic GT requirement independently. It separates understanding,
localization, evidence sufficiency, review-question quality, and grounding before computing the
strict end-to-end result.

## Isolation Controls

- The adjudicator may read only `blind-package.json`, `blind-responses.json`, and this rubric.
- The adjudicator must not read `maintainer-source-index.json`, dataset cases, generated sessions,
  source code outside the anonymous evidence package, historical scores, expected conclusions, model
  identity, or prior adjudication drafts.
- The adjudicator must use only evidence included in the anonymous package. If required evidence is
  absent, the result must be `unsure` or `fail`; outside repository knowledge is not allowed.
- Every GT requirement must be judged separately. A strong overall brief must not cause blanket pass
  decisions.
- Each dimension must be judged independently. A `fail` in Mapping must not automatically force a
  `fail` in Focus Quality; strict aggregation happens only after all dimensions are judged.
- Every judgment must include `status`, `prediction_ids`, `evidence_ids`, and a concise reason.

## Labels

Use only these labels:

| Label | Meaning |
|---|---|
| `pass` | The package provides enough evidence for this dimension. |
| `fail` | The candidate is absent, contradicted, clearly unrelated, or unsupported for this dimension. |
| `unsure` | The package contains partial overlap, but the evidence is insufficient for a confident pass/fail. |

## Dimensions

### 1. Requirement Match

Determines whether a predicted requirement expresses the same business obligation or acceptance
behavior as the GT requirement.

| Status | Rule |
|---|---|
| `pass` | Candidate statement plus acceptance criteria express the same GT business obligation, allowing different wording. |
| `fail` | Candidate misses the GT, conflicts with it, or only states a broad neighboring goal. |
| `unsure` | Candidate partially overlaps, but the package does not show enough to confirm it contains the GT's core obligation. |

### 2. Mapping Relevance

Determines whether the cited code is located in a code path that implements or affects the GT
business obligation.

| Status | Rule |
|---|---|
| `pass` | Cited code is clearly on an implementation, validation, schema, test, or affected path for the GT obligation. |
| `fail` | Cited code is clearly unrelated to the GT obligation. |
| `unsure` | Cited code may be related, but the anonymous evidence lacks enough context to decide. |

### 3. Mapping Evidence Sufficiency

Determines whether cited evidence is strong enough to show how the code implements, validates, or
affects the GT obligation.

| Status | Rule |
|---|---|
| `pass` | Evidence is sufficient to support the mapping claim for this GT obligation. |
| `fail` | Evidence only shows related files, changelog, comments, docs, peripheral code, or unrelated tests; it cannot support the claim. |
| `unsure` | Evidence is relevant but misses key context needed to confirm the implementation or impact. |

### 4. Focus Quality

Determines whether the reviewer question itself accurately checks the risk, behavior, or acceptance
point that the GT requirement cares about.

| Status | Rule |
|---|---|
| `pass` | The focus asks a concrete and relevant reviewer question about the GT risk, behavior, or acceptance point. |
| `fail` | The question is generic, off-topic, checks the wrong risk, or contradicts the GT. |
| `unsure` | The question is directionally related, but it is unclear whether it covers the GT's core risk. |

### 5. Focus Grounding

Determines whether the focus cites enough requirement and code evidence to justify why the reviewer
should check that question.

| Status | Rule |
|---|---|
| `pass` | Focus cites requirement evidence and code evidence that together support asking this review question. |
| `fail` | Focus may be a good question, but its cited evidence cannot support why this question follows from the current PR. |
| `unsure` | Evidence is incomplete or unclear, but not clearly wrong. |

## Strict E2E Aggregation

Strict E2E is computed after the five dimensions are judged. The adjudicator may provide the computed
field, but must not use it to influence the dimension labels.

```text
strict_e2e = pass
  if Requirement Match == pass
  AND Mapping Evidence Sufficiency == pass
  AND Focus Quality == pass
  AND Focus Grounding == pass

strict_e2e = fail
  if any of those four core dimensions is fail

strict_e2e = unsure
  otherwise
```

`Mapping Relevance` is a diagnostic dimension. It helps distinguish "wrong location" from "right area
but insufficient evidence" but does not by itself close the strict E2E chain.

## Output Shape

Return one JSON array. For every `blind_id` and GT requirement, include:

```json
{
  "blind_id": "BLIND-001",
  "judgments": {
    "GT-REQ-001": {
      "requirement_match": {
        "status": "pass",
        "prediction_ids": ["PRED-REQ-001"],
        "evidence_ids": ["REQ-SOURCE"],
        "reason": "..."
      },
      "mapping_relevance": {
        "status": "pass",
        "prediction_ids": ["PRED-MAP-001"],
        "evidence_ids": ["EV-HUNK-001"],
        "reason": "..."
      },
      "mapping_evidence_sufficiency": {
        "status": "unsure",
        "prediction_ids": ["PRED-MAP-001"],
        "evidence_ids": ["EV-HUNK-001"],
        "reason": "..."
      },
      "focus_quality": {
        "status": "pass",
        "prediction_ids": ["PRED-FOCUS-001"],
        "evidence_ids": ["REQ-SOURCE", "EV-HUNK-001"],
        "reason": "..."
      },
      "focus_grounding": {
        "status": "fail",
        "prediction_ids": ["PRED-FOCUS-001"],
        "evidence_ids": ["REQ-SOURCE", "EV-HUNK-001"],
        "reason": "..."
      },
      "strict_e2e": {
        "status": "fail",
        "reason": "Focus Grounding failed."
      }
    }
  },
  "notes": "..."
}
```
