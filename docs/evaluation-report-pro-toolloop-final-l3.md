# Task 10 核心消融报告

> This is a deterministic offline proxy computed from real Agent Session outputs; it is not a real Reviewer timing experiment.

| Case | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---|---:|---:|---:|---:|
| case-001 | Diff-only | 0.000 | 1.000 | 0.000 | 1.000 |
| case-001 | Requirement+Diff | 0.273 | 1.000 | 0.087 | 1.000 |
| case-002 | Diff-only | 0.077 | 1.000 | 0.000 | 1.000 |
| case-002 | Requirement+Diff | 0.231 | 1.000 | 0.214 | 1.000 |
| case-003 | Diff-only | 0.000 | 0.250 | 0.000 | 1.000 |
| case-003 | Requirement+Diff | 0.118 | 0.333 | 0.176 | 1.000 |
| case-004 | Diff-only | 0.000 | 0.333 | 0.214 | 1.000 |
| case-004 | Requirement+Diff | 0.385 | 0.333 | 0.214 | 1.000 |
| case-005 | Diff-only | 0.000 | 0.500 | 0.000 | 1.000 |
| case-005 | Requirement+Diff | 0.118 | 1.000 | 0.235 | 1.000 |
| case-006 | Diff-only | 0.067 | 0.000 | 0.000 | 1.000 |
| case-006 | Requirement+Diff | 0.333 | 0.500 | 0.143 | 1.000 |
| case-007 | Diff-only | 0.000 | 0.500 | 0.000 | 1.000 |
| case-007 | Requirement+Diff | 0.312 | 0.500 | 0.211 | 1.000 |
| case-008 | Diff-only | 0.067 | 0.100 | 0.000 | 1.000 |
| case-008 | Requirement+Diff | 0.133 | 0.111 | 0.125 | 1.000 |
| case-009 | Diff-only | 0.062 | 0.333 | 0.000 | 1.000 |
| case-009 | Requirement+Diff | 0.188 | 0.500 | 0.143 | 1.000 |
| case-010 | Diff-only | 0.000 | 0.250 | 0.000 | 1.000 |
| case-010 | Requirement+Diff | 0.286 | 1.000 | 0.125 | 1.000 |
| case-011 | Diff-only | 0.000 | 0.000 | 0.000 | 1.000 |
| case-011 | Requirement+Diff | 0.316 | 1.000 | 0.158 | 1.000 |

## 聚合指标

| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | Schema Failure Rate |
|---|---:|---:|---:|---:|---:|
| Diff-only | 0.025 | 0.388 | 0.019 | 1.000 | 0.038 |
| Requirement+Diff | 0.245 | 0.662 | 0.167 | 1.000 | 0.000 |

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
Pipeline 保守降级：case-001:diff_only, case-002:diff_only, case-002:requirement_diff, case-003:diff_only, case-005:diff_only, case-006:diff_only, case-007:diff_only, case-008:diff_only, case-010:diff_only。
评估未过 Release Gate：case-001:diff_only, case-001:requirement_diff, case-002:diff_only, case-002:requirement_diff, case-003:diff_only, case-003:requirement_diff, case-004:diff_only, case-004:requirement_diff, case-005:diff_only, case-005:requirement_diff, case-006:diff_only, case-006:requirement_diff, case-007:diff_only, case-007:requirement_diff, case-008:diff_only, case-008:requirement_diff, case-009:diff_only, case-009:requirement_diff, case-010:diff_only, case-010:requirement_diff, case-011:diff_only, case-011:requirement_diff。
失败运行：无。
Pipeline 保守降级表示低置信度或反证失败的候选被移出 Top Review Focus，体现“宁可少说、不乱说”；它不同于运行失败，也不同于评估指标未过门槛。

## 样本量限制

- Only 11 public cases; results are directional, not statistically significant.
- Scores are deterministic lexical proxies over real Agent Session outputs.
- Provider token counts, monetary cost, and end-to-end latency are not captured yet.
- No real Reviewer timing experiment was performed.

这些代理结果不能替代真实 Reviewer 时间实验，也不能证明节省 30% 时间。
