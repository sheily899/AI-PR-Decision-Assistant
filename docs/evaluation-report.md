# Task 10 核心消融报告

> This is a deterministic offline proxy computed from real Agent Session outputs; it is not a real Reviewer timing experiment.

| Case | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---|---:|---:|---:|---:|
| case-001 | Diff-only | 0.091 | 1.000 | 0.000 | 1.000 |
| case-001 | Requirement+Diff | 0.182 | 1.000 | 0.178 | 1.000 |
| case-002 | Diff-only | 0.000 | 1.000 | 0.000 | 1.000 |
| case-002 | Requirement+Diff | 0.231 | 1.000 | 0.000 | 1.000 |

## 聚合指标

| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | Schema Failure Rate |
|---|---:|---:|---:|---:|---:|
| Diff-only | 0.045 | 1.000 | 0.000 | 1.000 | 0.000 |
| Requirement+Diff | 0.206 | 1.000 | 0.089 | 1.000 | 0.000 |

## 证据审计

- case-001 / Diff-only: 8/8 条 Diff 路径与行号证据有效。
- case-001 / Requirement+Diff: 8/8 条 Diff 路径与行号证据有效。
- case-002 / Diff-only: 2/2 条 Diff 路径与行号证据有效。
- case-002 / Requirement+Diff: 2/2 条 Diff 路径与行号证据有效。

核心假设代理判断：**not_supported**。

成功运行：4/4。
Pipeline 保守降级：case-001:diff_only, case-002:requirement_diff。
评估未过 Release Gate：case-001:diff_only, case-001:requirement_diff, case-002:diff_only, case-002:requirement_diff。
失败运行：无。
Pipeline 保守降级表示低置信度或反证失败的候选被移出 Top Review Focus，体现“宁可少说、不乱说”；它不同于运行失败，也不同于评估指标未过门槛。

## 样本量限制

- Only two small public Showcase cases are included.
- Scores are deterministic lexical proxies over real Agent Session outputs.
- Provider token counts, monetary cost, and end-to-end latency are not captured yet.
- No real Reviewer timing experiment was performed.

这些代理结果不能替代真实 Reviewer 时间实验，也不能证明节省 30% 时间。
