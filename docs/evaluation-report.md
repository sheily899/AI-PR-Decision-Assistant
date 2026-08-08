# Task 10 核心消融报告

> 本报告是 deterministic offline proxy；不是模型能力或真实 Reviewer 时间实验。

| Case | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---|---:|---:|---:|---:|
| case-001 | Diff-only | 0.091 | 1.000 | 0.178 | 1.000 |
| case-001 | Requirement+Diff | 0.273 | 1.000 | 0.265 | 1.000 |
| case-002 | Diff-only | 0.538 | 1.000 | 0.143 | 1.000 |
| case-002 | Requirement+Diff | 0.538 | 1.000 | 0.143 | 1.000 |

## 聚合指标

| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | Schema Failure Rate |
|---|---:|---:|---:|---:|---:|
| Diff-only | 0.315 | 1.000 | 0.160 | 1.000 | 0.000 |
| Requirement+Diff | 0.406 | 1.000 | 0.204 | 1.000 | 0.000 |

## 证据审计

- case-001 / Diff-only: 8/8 条 Diff 路径与行号证据有效。
- case-001 / Requirement+Diff: 8/8 条 Diff 路径与行号证据有效。
- case-002 / Diff-only: 2/2 条 Diff 路径与行号证据有效。
- case-002 / Requirement+Diff: 2/2 条 Diff 路径与行号证据有效。

核心假设代理判断：**not_supported**。

退化运行：case-001:diff_only, case-001:requirement_diff, case-002:diff_only, case-002:requirement_diff；失败 Case：无。

## 样本量限制

- Only two small public Showcase cases are included.
- Scores are deterministic lexical proxies, not model-quality measurements.
- No real Reviewer timing experiment was performed.

这些代理结果不能替代真实 Reviewer 时间实验，也不能证明长期 North Star。
