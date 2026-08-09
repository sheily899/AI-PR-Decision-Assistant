# Task 10 核心消融报告

> This is a deterministic offline proxy computed from real Agent Session outputs; it is not a real Reviewer timing experiment.

| Case | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---|---:|---:|---:|---:|
| case-001 | Diff-only | 0.000 | 1.000 | 0.174 | 1.000 |
| case-001 | Requirement+Diff | 0.182 | 1.000 | 0.000 | 1.000 |
| case-002 | Diff-only | 0.000 | 1.000 | 0.143 | 1.000 |
| case-002 | Requirement+Diff | 0.154 | 1.000 | 0.214 | 1.000 |
| case-003 | Diff-only | 0.000 | 1.000 | 0.000 | 1.000 |
| case-003 | Requirement+Diff | 0.353 | 0.250 | 0.118 | 1.000 |
| case-004 | Diff-only | 0.000 | 0.333 | 0.000 | 1.000 |
| case-004 | Requirement+Diff | 0.538 | 0.333 | 0.143 | 1.000 |
| case-005 | Diff-only | 0.059 | 1.000 | 0.000 | 1.000 |
| case-005 | Requirement+Diff | 0.118 | 1.000 | 0.176 | 1.000 |
| case-006 | Diff-only | 0.067 | 0.000 | 0.000 | 1.000 |
| case-006 | Requirement+Diff | 0.533 | 0.333 | 0.214 | 1.000 |
| case-007 | Diff-only | 0.000 | 0.500 | 0.000 | 1.000 |
| case-007 | Requirement+Diff | 0.375 | 1.000 | 0.158 | 1.000 |
| case-008 | Diff-only | 0.000 | 0.000 | 0.000 | 1.000 |
| case-008 | Requirement+Diff | 0.333 | 0.143 | 0.250 | 1.000 |
| case-009 | Diff-only | 0.125 | 0.500 | 0.000 | 1.000 |
| case-009 | Requirement+Diff | 0.250 | 0.333 | 0.143 | 1.000 |
| case-010 | Diff-only | 0.000 | 0.250 | 0.000 | 1.000 |
| case-010 | Requirement+Diff | 0.357 | 0.333 | 0.062 | 1.000 |
| case-011 | Diff-only | 0.000 | 0.400 | 0.000 | 1.000 |
| case-011 | Requirement+Diff | 0.368 | 0.400 | 0.053 | 1.000 |

## 聚合指标

| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | Schema Failure Rate |
|---|---:|---:|---:|---:|---:|
| Diff-only | 0.023 | 0.544 | 0.029 | 1.000 | 0.068 |
| Requirement+Diff | 0.324 | 0.557 | 0.139 | 1.000 | 0.000 |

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
Pipeline 保守降级：case-001:requirement_diff, case-003:diff_only, case-004:diff_only, case-005:diff_only, case-006:diff_only, case-007:diff_only, case-009:diff_only, case-010:diff_only。
评估未过 Release Gate：case-001:diff_only, case-001:requirement_diff, case-002:diff_only, case-002:requirement_diff, case-003:diff_only, case-003:requirement_diff, case-004:diff_only, case-004:requirement_diff, case-005:diff_only, case-005:requirement_diff, case-006:diff_only, case-006:requirement_diff, case-007:diff_only, case-007:requirement_diff, case-008:diff_only, case-008:requirement_diff, case-009:diff_only, case-009:requirement_diff, case-010:diff_only, case-010:requirement_diff, case-011:diff_only, case-011:requirement_diff。
失败运行：无。
Pipeline 保守降级表示低置信度或反证失败的候选被移出 Top Review Focus，体现“宁可少说、不乱说”；它不同于运行失败，也不同于评估指标未过门槛。

## 样本量限制

- Only 11 public cases; results are directional, not statistically significant.
- Scores are deterministic lexical proxies over real Agent Session outputs.
- Provider token counts, monetary cost, and end-to-end latency are not captured yet.
- No real Reviewer timing experiment was performed.

这些代理结果不能替代真实 Reviewer 时间实验，也不能证明节省 30% 时间。

## Evaluation repo-root 修复后的全量重生成

2026-08-10 按 manifest 的公开仓库与 base SHA 为每个 case 创建临时只读 snapshot，并重新生成全部 22 组 DeepSeek V4 Pro Session。Snapshot 仅供只读 callers/control 工具读取，不执行目标代码，单个 case 的两种模式结束后立即清理。

| 模式 | Requirement Recall（旧→新） | Mapping Precision（旧→新） | Focus Recall@3（旧→新） | Evidence Validity | Unsupported-claim rate |
|---|---:|---:|---:|---:|---:|
| Diff-only | 0.029 → 0.023 | 0.506 → 0.544 | 0.039 → 0.029 | 1.000 | 0.000 |
| Requirement+Diff | 0.271 → 0.324 | 0.547 → 0.557 | 0.158 → 0.139 | 1.000 | 0.000 |

- 最终 22/22 Session 成功，`failed_cases=[]`；8 组包含低置信度或反证失败候选，作为 Pipeline 保守降级保留。
- 首轮生成在 `case-009:diff_only` 的 Risk Agent 降级处停止；恢复运行时 `case-011:requirement_diff` 首次也发生 Risk Agent 降级。两组均在不修改 Prompt、Schema 或 Risk 逻辑的独立重试后成功。最终报告只评分完整 Session，但生成重试事实在此保留。
- 22 组最终 Session 的 `tool_calls` 总数为 0。Change Mapper 工具已经注册且受控真实 case 验证证明 `check_control_nearby` 可产生 accepted trace 与 `repo_tool` evidence，但本轮模型没有请求 callers/control 工具。
- 因为所有 Agent 都被完整重新调用，而实际工具调用为 0，旧→新指标变化包含模型重跑波动，不能归因于 repo-root 或工具增量价值。
- Requirement+Diff 仍未达到 Requirement Recall 0.70、Mapping Precision 0.70、Focus Recall@3 0.60 的 Release Gate，核心判断继续为 `not_supported`。n=11 仍只是方向性证据，不是统计显著结论。
