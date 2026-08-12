# Task 10 核心消融报告

> This is a deterministic offline proxy computed from real Agent Session outputs; it is not a real Reviewer timing experiment.

| Case | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---|---:|---:|---:|---:|
| case-001 | Diff-only | 0.000 | 1.000 | 0.000 | 1.000 |
| case-001 | Requirement+Diff | 0.273 | 1.000 | 0.000 | 1.000 |
| case-002 | Diff-only | 0.077 | 1.000 | 0.143 | 1.000 |
| case-002 | Requirement+Diff | 0.154 | 1.000 | 0.000 | 1.000 |
| case-003 | Diff-only | 0.059 | 0.250 | 0.000 | 1.000 |
| case-003 | Requirement+Diff | 0.235 | 0.250 | 0.000 | 1.000 |
| case-004 | Diff-only | 0.000 | 1.000 | 0.000 | 1.000 |
| case-004 | Requirement+Diff | 0.462 | 0.333 | 0.143 | 1.000 |
| case-005 | Diff-only | 0.059 | 0.500 | 0.000 | 1.000 |
| case-005 | Requirement+Diff | 0.118 | 0.500 | 0.235 | 1.000 |
| case-006 | Diff-only | 0.000 | 0.333 | 0.429 | 1.000 |
| case-006 | Requirement+Diff | 0.467 | 0.500 | 0.214 | 1.000 |
| case-007 | Diff-only | 0.000 | 0.500 | 0.000 | 1.000 |
| case-007 | Requirement+Diff | 0.188 | 0.500 | 0.158 | 1.000 |
| case-008 | Diff-only | 0.000 | 0.000 | 0.000 | 1.000 |
| case-008 | Requirement+Diff | 0.200 | 0.100 | 0.312 | 1.000 |
| case-009 | Diff-only | 0.062 | 0.333 | 0.000 | 1.000 |
| case-009 | Requirement+Diff | 0.188 | 0.500 | 0.214 | 1.000 |
| case-010 | Diff-only | 0.000 | 0.250 | 0.000 | 1.000 |
| case-010 | Requirement+Diff | 0.286 | 0.333 | 0.125 | 1.000 |
| case-011 | Diff-only | 0.053 | 0.400 | 0.000 | 1.000 |
| case-011 | Requirement+Diff | 0.421 | 1.000 | 0.158 | 1.000 |

## 聚合指标

| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | Schema Failure Rate |
|---|---:|---:|---:|---:|---:|
| Diff-only | 0.028 | 0.506 | 0.052 | 1.000 | 0.023 |
| Requirement+Diff | 0.272 | 0.547 | 0.142 | 1.000 | 0.023 |

## Requirement capability labels

These scores keep author-provided requirements separate from Diff-derived semantic constraints. `not_labeled` and `not_comparable_language` are disclosure states, not zero scores.

| Mode | Explicit Requirement Recall | Explicit Label Status | Semantic Constraint Recall | Inferred Constraint Precision | Code-derived Label Status |
|---|---:|---|---:|---:|---|
| Diff-only | not scored | not_labeled | not scored | not scored | not_comparable_language |
| Requirement+Diff | not scored | not_labeled | not scored | not scored | not_comparable_language |

## 分项能力判断

| 指标 | 当前值（Requirement+Diff） | Diff-only 基线 | 相对趋势 | 判断层级 | 外部参照区间 | 参照依据 |
|---|---:|---:|---|---|---|---|
| requirement_recall | 0.272 | 0.028 | improved | `directional_gap` | 0.35-0.40 | TraceLLM (Alturayeif et al., 2026, DOI 10.1007/s00766-026-00460-1): optimized binary traceability recall is approximately 0.60-0.70; this harder PR-intent task uses a calibrated 0.35-0.40 phase target. |
  - 0.272 is improved relative to the baseline 0.028, but remains 0.078 below the reference lower bound 0.35.
| mapping_precision | 0.547 | 0.506 | improved | `directional_gap` | 0.35-0.58 | CoEST traceability benchmarks (Albergate, EasyClinic, SMOS, eTour, iTrust): best reported F1 commonly falls around 0.35-0.58; used as a contextual reference, not as an identical precision measure. |
  - 0.547 is improved relative to the baseline 0.506, but remains 0.000 below the reference lower bound 0.35.
| focus_recall_at_3 | 0.142 | 0.052 | improved | `no_external_reference` | 无可靠绝对参照 | No reliable external academic reference was identified; current Focus Recall@3 is a lexical proxy and may undercount semantic matches. |
  - Report the relative trend only; do not make an absolute pass/fail judgment.

## 证据审计

- case-001 / Diff-only: 8/8 条 Diff 路径与行号证据有效。
- case-001 / Requirement+Diff: 8/8 条 Diff 路径与行号证据有效。
- case-002 / Diff-only: 2/2 条 Diff 路径与行号证据有效。
- case-002 / Requirement+Diff: 2/2 条 Diff 路径与行号证据有效。
- case-003 / Diff-only: 10/10 条 Diff 路径与行号证据有效。
- case-003 / Requirement+Diff: 10/10 条 Diff 路径与行号证据有效。
- case-004 / Diff-only: 5/5 条 Diff 路径与行号证据有效。
- case-004 / Requirement+Diff: 5/5 条 Diff 路径与行号证据有效。
- case-005 / Diff-only: 3/3 条 Diff 路径与行号证据有效。
- case-005 / Requirement+Diff: 3/3 条 Diff 路径与行号证据有效。
- case-006 / Diff-only: 5/5 条 Diff 路径与行号证据有效。
- case-006 / Requirement+Diff: 5/5 条 Diff 路径与行号证据有效。
- case-007 / Diff-only: 4/4 条 Diff 路径与行号证据有效。
- case-007 / Requirement+Diff: 4/4 条 Diff 路径与行号证据有效。
- case-008 / Diff-only: 19/19 条 Diff 路径与行号证据有效。
- case-008 / Requirement+Diff: 19/19 条 Diff 路径与行号证据有效。
- case-009 / Diff-only: 6/6 条 Diff 路径与行号证据有效。
- case-009 / Requirement+Diff: 6/6 条 Diff 路径与行号证据有效。
- case-010 / Diff-only: 7/7 条 Diff 路径与行号证据有效。
- case-010 / Requirement+Diff: 7/7 条 Diff 路径与行号证据有效。
- case-011 / Diff-only: 6/6 条 Diff 路径与行号证据有效。
- case-011 / Requirement+Diff: 6/6 条 Diff 路径与行号证据有效。

核心假设代理判断：**not_supported**。

成功运行：22/22。
Pipeline 保守降级：case-002:requirement_diff, case-003:diff_only, case-005:diff_only, case-007:requirement_diff。
评估未过 Release Gate：case-001:diff_only, case-001:requirement_diff, case-002:diff_only, case-002:requirement_diff, case-003:diff_only, case-003:requirement_diff, case-004:diff_only, case-004:requirement_diff, case-005:diff_only, case-005:requirement_diff, case-006:diff_only, case-006:requirement_diff, case-007:diff_only, case-007:requirement_diff, case-008:diff_only, case-008:requirement_diff, case-009:diff_only, case-009:requirement_diff, case-010:diff_only, case-010:requirement_diff, case-011:diff_only, case-011:requirement_diff。
失败运行：无。
Pipeline 保守降级表示低置信度或反证失败的候选被移出 Top Review Focus，体现“宁可少说、不乱说”；它不同于运行失败，也不同于评估指标未过门槛。

## 样本量限制

- Only 11 public cases; results are directional, not statistically significant.
- Scores are deterministic lexical proxies over real Agent Session outputs.
- Provider token counts, monetary cost, and end-to-end latency are not captured yet.
- No real Reviewer timing experiment was performed.

这些代理结果不能替代真实 Reviewer 时间实验，也不能证明节省 30% 时间。
