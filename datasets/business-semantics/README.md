# Business Semantics Benchmark

This is an independent Benchmark track for publicly available PRs with business-rule semantics:
authorization, approval state transitions, payment/refund integrity, promotion calculation,
API compatibility, concurrency/idempotency, and privacy boundaries.

It is deliberately separate from `datasets/showcase/`, the open-source-maintenance PR Benchmark.
Neither manifest may be appended to the other during evaluation: they answer different questions
and must report their metrics independently.

The 10 cases here were frozen on 2026-08-12 before any model evaluation. Cases 001–006 are
L1 cases backed by the independently auditable source recorded in `input.requirement`; cases
007–010 are L2 cases whose requirement input is the PR description. Wagtail #13592 was excluded
after the intake recheck found that its PR had closed without merging. Every case excludes review
comments and generated outputs. Validate only this track with:

```powershell
$env:PYTHONPATH = 'src'
python scripts/validate_dataset.py datasets/business-semantics/manifest.jsonl
```

This intake establishes dataset integrity only. It intentionally contains no evaluation session,
model output, or aggregate performance claim.
