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
| Diff-only | 0.029 | 0.506 | 0.039 | 1.000 | 0.023 |
| Requirement+Diff | 0.271 | 0.547 | 0.158 | 1.000 | 0.023 |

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

## 扩样后的 Mapping Precision

- n=2 时，Diff-only 与 Requirement+Diff 的 Mapping Precision 都是 1.000；扩展到 n=11 并按 claim 实际采信的 evidence 修正评分后，两种模式分别为 0.506 / 0.547。原有两个 Showcase Case 因样本过小，没有覆盖足够多的文件映射难度。
- Requirement+Diff 的 Mapping Precision 比 Diff-only 高 0.041，但两者都低于 0.70 Release Gate；n=11 不足以证明这一区间差异稳定存在。
- 扩样遵循先冻结标注、再运行模型的流程；本次口径修正没有调整 Ground Truth、评分阈值或案例选择。
- Mapping Precision 仍是核心假设判定为 `not_supported` 的重要原因之一。后续 D3 应继续检验，而不是通过筛选案例或修改阈值消除低分。

## 样本量限制

- Only 11 public cases; results are directional, not statistically significant.
- Scores are deterministic lexical proxies over real Agent Session outputs.
- Provider token counts, monetary cost, and end-to-end latency are not captured yet.
- No real Reviewer timing experiment was performed.

这些代理结果不能替代真实 Reviewer 时间实验，也不能证明节省 30% 时间。

## Mapping Precision 评分口径修正

Mapping Precision 现在只统计 mapping claim 实际引用的 evidence 所对应的文件。`mapping.evidence` 中由 diff selector 提供、但没有被任何 claim 引用的候选文件不再进入分子或分母。此次修正只重新评分现有 n=11 sessions，没有重新调用模型，也没有修改 Ground Truth、Change Mapper、Schema 或 Release Gate。

| Case | Diff-only 修正前 | Diff-only 修正后 | Δ | Requirement+Diff 修正前 | Requirement+Diff 修正后 | Δ |
|---|---:|---:|---:|---:|---:|---:|
| case-001 | 1.000 | 1.000 | +0.000 | 1.000 | 1.000 | +0.000 |
| case-002 | 1.000 | 1.000 | +0.000 | 1.000 | 1.000 | +0.000 |
| case-003 | 0.250 | 0.250 | +0.000 | 0.250 | 0.250 | +0.000 |
| case-004 | 0.333 | 1.000 | +0.667 | 0.333 | 0.333 | +0.000 |
| case-005 | 0.500 | 0.500 | +0.000 | 0.500 | 0.500 | +0.000 |
| case-006 | 0.333 | 0.333 | +0.000 | 0.333 | 0.500 | +0.167 |
| case-007 | 0.500 | 0.500 | +0.000 | 0.500 | 0.500 | +0.000 |
| case-008 | 0.100 | 0.000 | -0.100 | 0.100 | 0.100 | +0.000 |
| case-009 | 0.333 | 0.333 | +0.000 | 0.333 | 0.500 | +0.167 |
| case-010 | 0.250 | 0.250 | +0.000 | 0.250 | 0.333 | +0.083 |
| case-011 | 0.400 | 0.400 | +0.000 | 0.400 | 1.000 | +0.600 |
| **聚合** | **0.455** | **0.506** | **+0.052** | **0.455** | **0.547** | **+0.092** |

- case-003 与 case-004 / Requirement+Diff 没有改善：这些 claim 本身引用了额外文件，低分不能归因于未采信的 selector 噪音。
- case-008 / Diff-only 从 0.100 降至 0.000：claim 实际引用的文件均不在 Ground Truth mapping 中；旧口径因候选 evidence 中恰好存在正确文件而掩盖了该错误。
- case-011 / Requirement+Diff 从 0.400 升至 1.000：claim 只采信了 Ground Truth 中的实现和测试文件，未采信的 changelog/docs 不再被错误计入分母。
- Requirement+Diff 的修正后 Mapping Precision 0.547 仍低于 0.70 Release Gate，核心判断继续为 `not_supported`。n=11 仍只是方向性证据，不是统计显著结论。

## n=2 到 n=11 的方向变化

- 核心判断仍为 `not_supported`，与 n=2 的方向一致，没有发生 supported/not_supported 反转。
- Diff-only / Requirement+Diff 的 Requirement Recall 从 0.045 / 0.206 变为 0.029 / 0.271；Focus Recall@3 从 0.000 / 0.089 变为 0.039 / 0.158；修正后的 Mapping Precision 从 1.000 / 1.000 变为 0.506 / 0.547。
- Requirement+Diff 的相对优势在扩样后仍存在，但绝对指标未达到 Release Gate：Requirement Recall 0.271 < 0.70，Mapping Precision 0.547 < 0.70，Focus Recall@3 0.158 < 0.60。
- 22/22 运行完成，Evidence Validity 为 1.000，unsupported-claim rate 为 0；5 组运行触发保守降级，但没有运行失败。
- n=11 时单个案例仍可使未加权案例均值移动约 0.09，因此任何置信区间都会较宽。这是比 n=2 更可信的方向性证据，但仍不是统计显著结论，也不能外推为 Reviewer 效率提升。
