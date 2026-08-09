# Task 10 核心消融报告

> This is a deterministic offline proxy computed from real Agent Session outputs; it is not a real Reviewer timing experiment.

| Case | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---|---:|---:|---:|---:|
| case-001 | Diff-only | 0.091 | 1.000 | 0.000 | 1.000 |
| case-001 | Requirement+Diff | 0.182 | 1.000 | 0.178 | 1.000 |
| case-002 | Diff-only | 0.000 | 1.000 | 0.000 | 1.000 |
| case-002 | Requirement+Diff | 0.231 | 1.000 | 0.000 | 1.000 |
| case-003 | Diff-only | 0.059 | 0.250 | 0.000 | 1.000 |
| case-003 | Requirement+Diff | 0.235 | 0.250 | 0.000 | 1.000 |
| case-004 | Diff-only | 0.000 | 0.333 | 0.000 | 1.000 |
| case-004 | Requirement+Diff | 0.462 | 0.333 | 0.143 | 1.000 |
| case-005 | Diff-only | 0.059 | 0.500 | 0.000 | 1.000 |
| case-005 | Requirement+Diff | 0.118 | 0.500 | 0.235 | 1.000 |
| case-006 | Diff-only | 0.000 | 0.333 | 0.429 | 1.000 |
| case-006 | Requirement+Diff | 0.467 | 0.333 | 0.214 | 1.000 |
| case-007 | Diff-only | 0.000 | 0.500 | 0.000 | 1.000 |
| case-007 | Requirement+Diff | 0.188 | 0.500 | 0.158 | 1.000 |
| case-008 | Diff-only | 0.000 | 0.100 | 0.000 | 1.000 |
| case-008 | Requirement+Diff | 0.200 | 0.100 | 0.312 | 1.000 |
| case-009 | Diff-only | 0.062 | 0.333 | 0.000 | 1.000 |
| case-009 | Requirement+Diff | 0.188 | 0.333 | 0.214 | 1.000 |
| case-010 | Diff-only | 0.000 | 0.250 | 0.000 | 1.000 |
| case-010 | Requirement+Diff | 0.286 | 0.250 | 0.125 | 1.000 |
| case-011 | Diff-only | 0.053 | 0.400 | 0.000 | 1.000 |
| case-011 | Requirement+Diff | 0.421 | 0.400 | 0.158 | 1.000 |

## 聚合指标

| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | Schema Failure Rate |
|---|---:|---:|---:|---:|---:|
| Diff-only | 0.029 | 0.455 | 0.039 | 1.000 | 0.023 |
| Requirement+Diff | 0.271 | 0.455 | 0.158 | 1.000 | 0.023 |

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
Pipeline 保守降级：case-001:diff_only, case-002:requirement_diff, case-003:diff_only, case-005:diff_only, case-007:requirement_diff。
评估未过 Release Gate：case-001:diff_only, case-001:requirement_diff, case-002:diff_only, case-002:requirement_diff, case-003:diff_only, case-003:requirement_diff, case-004:diff_only, case-004:requirement_diff, case-005:diff_only, case-005:requirement_diff, case-006:diff_only, case-006:requirement_diff, case-007:diff_only, case-007:requirement_diff, case-008:diff_only, case-008:requirement_diff, case-009:diff_only, case-009:requirement_diff, case-010:diff_only, case-010:requirement_diff, case-011:diff_only, case-011:requirement_diff。
失败运行：无。
Pipeline 保守降级表示低置信度或反证失败的候选被移出 Top Review Focus，体现“宁可少说、不乱说”；它不同于运行失败，也不同于评估指标未过门槛。

## Mapping Precision：扩样后暴露的独立弱点

- n=2 时，Diff-only 与 Requirement+Diff 的 Mapping Precision 都是 1.000；扩展到 n=11 后，两种模式都降至 0.455。原有两个 Showcase Case 因样本过小，没有覆盖足够多的文件/符号映射难度，因而掩盖了定位精度弱点。
- Requirement+Diff 提升了 Requirement Recall 和 Focus Recall@3，但没有改善 Mapping Precision。现有证据因此只支持“需求上下文有助于语义召回”，不支持“需求上下文同时改善变更定位”的更强结论。
- 该变化不是通过调整 Ground Truth、评分逻辑或 Release Gate 得出的；扩样遵循先冻结标注、再运行模型的流程，并保留了不同复杂度与场景类型的公开 PR。
- Mapping Precision 0.455 是核心假设继续判定为 `not_supported` 的重要原因之一。后续 D3 应继续检验该弱点是否稳定存在，而不是通过筛选案例或修改阈值消除它。

## 样本量限制

- Only 11 public cases; results are directional, not statistically significant.
- Scores are deterministic lexical proxies over real Agent Session outputs.
- Provider token counts, monetary cost, and end-to-end latency are not captured yet.
- No real Reviewer timing experiment was performed.

这些代理结果不能替代真实 Reviewer 时间实验，也不能证明节省 30% 时间。

## n=2 到 n=11 的方向变化

- 核心判断仍为 `not_supported`，与 n=2 的方向一致，没有发生 supported/not_supported 反转。
- Diff-only / Requirement+Diff 的 Requirement Recall 从 0.045 / 0.206 变为 0.029 / 0.271；Focus Recall@3 从 0.000 / 0.089 变为 0.039 / 0.158。
- Requirement+Diff 的相对优势在扩样后仍存在，但绝对指标未达到 Release Gate：Requirement Recall 0.271 < 0.70，Mapping Precision 0.455 < 0.70，Focus Recall@3 0.158 < 0.60。
- 22/22 运行完成，Evidence Validity 为 1.000，unsupported-claim rate 为 0；5 组运行触发保守降级，但没有运行失败。
- n=11 时单个案例仍可使未加权案例均值移动约 0.09，因此任何置信区间都会较宽。这是比 n=2 更可信的方向性证据，但仍不是统计显著结论，也不能外推为 Reviewer 效率提升。
