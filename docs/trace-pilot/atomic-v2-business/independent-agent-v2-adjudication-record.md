# Business Atomic V2 Blind Adjudication Draft V2

Date: 2026-08-14

Status: draft AI adjudication under `rubric-v2.md`. This is not a human-calibrated KPI.

## Protocol

The adjudicator was allowed to read only:

- `blind-package.json`
- `blind-responses.json`
- `rubric-v2.md`

It was forbidden from reading the maintainer index, dataset cases, sessions, historical reports,
old adjudication drafts, source code, model identity, or expected conclusions. The V2 rubric requires
independent PASS / FAIL / UNSURE judgments for Requirement Match, Mapping Relevance, Mapping Evidence
Sufficiency, Focus Quality, and Focus Grounding before deriving Strict E2E.

## Draft Results

| Dimension | Pass | Unsure | Fail | Total |
|---|---:|---:|---:|---:|
| Requirement Match | 4 | 1 | 5 | 10 |
| Mapping Relevance | 5 | 1 | 4 | 10 |
| Mapping Evidence Sufficiency | 2 | 2 | 6 | 10 |
| Focus Quality | 2 | 0 | 8 | 10 |
| Focus Grounding | 1 | 1 | 8 | 10 |
| Strict E2E | 1 | 0 | 9 | 10 |

## Interpretation

The V2 split gives a more useful failure map than the previous three-stage draft. It shows that the
business pilot is not simply failing at requirement understanding: four of ten requirements matched,
five mappings were at least relevant, and two focus questions were judged high quality. The strict
chain still closed for only one requirement because evidence sufficiency and focus grounding remain
the narrowest stages.

This draft should be treated as an AI-adjudicated diagnostic result. It is suitable for prioritizing
the next evaluation and product narrative, but it cannot be presented as a human-calibrated KPI until
owner or independent human calibration is performed.
