# n=11 全量重跑对比：Change Mapper 工具链路修复后

> **已被当前 L3 对照结果替代（2026-08-11）。** 本文所称“重跑结果”仍将 Diff-only
> session 记录为 L2，因而不是有效的 L3 Diff-only 基线。保留本文仅用于审计工具链路
> 修复前后的历史重跑；当前结论与数字以 `docs/evaluation-report.md` 和
> `docs/evaluation-report-pro-toolloop-final-l3.md` 为准。

## 后续口径修正

修复后，11 个 Diff-only session 的 `input_level` 为 L3、`source_input_level` 为 L2；11 个
Requirement+Diff session 则为 L2/L2。最新聚合结果如下：

| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---:|---:|---:|---:|
| Diff-only（L3） | 0.025 | 0.388 | 0.019 | 1.000 |
| Requirement+Diff（L2） | 0.245 | 0.662 | 0.167 | 1.000 |

新的 L3 重跑也观察到 7 次 accepted Change Mapper 工具调用（`check_control_nearby` 6 次，
`find_callers` 1 次）。这些事实不改变本文的原有方法论限制：不同重跑之间存在模型采样波动，
不能把前后数字差异归因于工具；工具增益仍须通过 D4 的 no-tools 对照验证。

## 范围与可比性

- 旧基线：`storage/evaluation/sessions-pro` 与
  `storage/evaluation/evaluation-report-pro.json`。
- 重跑结果：`storage/evaluation/sessions-pro-toolloop-final` 与
  `storage/evaluation/evaluation-report-pro-toolloop-final.json`。
- 两组均覆盖同一份 n=11 公开 Benchmark/Showcase manifest、两个核心模式
  （Diff-only、Requirement+Diff），共 22 个 session。旧 session 被完整保留，
  未被覆盖。

本次重跑验证的是：修复后的 evaluation 流程确实让 Change Mapper 能取得只读
repository snapshot，并在真实 session 中执行工具。它**不是** no-tools 与
bounded-tools 的受控消融：两轮均会重新调用模型，模型输出存在随机性，且本轮还包含
prompt、snapshot 和 ToolLoop 机制修复。因此，下表的前后差异不能归因于工具本身；
工具的因果增益仍须通过 D4 的同输入、同模型、显式禁用工具的对照实验验证。

## 聚合指标对比

| 模式 | 指标 | 原始版本 | 工具链路修复后重跑 | 变化 |
|---|---|---:|---:|---:|
| Diff-only | Requirement Recall | 0.028 | 0.013 | -0.015 |
| Diff-only | Mapping Precision | 0.455 | 0.439 | -0.015 |
| Diff-only | Focus Recall@3 | 0.052 | 0.006 | -0.045 |
| Diff-only | Evidence Validity | 1.000 | 1.000 | +0.000 |
| Requirement+Diff | Requirement Recall | 0.272 | 0.298 | +0.027 |
| Requirement+Diff | Mapping Precision | 0.455 | 0.532 | +0.077 |
| Requirement+Diff | Focus Recall@3 | 0.142 | 0.148 | +0.006 |
| Requirement+Diff | Evidence Validity | 1.000 | 1.000 | +0.000 |

两阶段的核心假设代理结论均为 `not_supported`。Requirement+Diff 在修复后重跑中
的 Requirement Recall、Mapping Precision 与 Focus Recall@3 均高于原始版本，
但 n=11 仍仅构成方向性证据，且这不是控制变量的工具消融，不能将增长解读为
bounded-tools 的独立效果。

## 工具执行覆盖

| 阶段 | Change Mapper `check_control_nearby` | Change Mapper `find_callers` | 其他 Agent 工具调用 |
|---|---:|---:|---:|
| 原始 22 组 session | 0 | 0 | `lookup_risk_pattern` accepted 1 次 |
| 修复后 22 组 session | accepted 14 次 | 0 | `lookup_risk_pattern` accepted 1 次 |

修复后 `check_control_nearby` 覆盖了 8 个 case：

- Diff-only：case-011（2 次）。
- Requirement+Diff：case-002、case-004、case-005（3 次）、case-006（2 次）、
  case-008、case-009、case-010、case-011（2 次）。

14 次 Change Mapper 调用均为 `accepted` 并产生工具结果；本轮没有出现工具参数
预检查拒绝或参数修正重试。`find_callers` 仍未被模型选中，因此其在真实评估中的
有效使用尚未得到本轮数据验证。

## 成本与质量门禁

| 模式 | 原始平均 inference calls | 重跑平均 inference calls | 原始平均 tool calls | 重跑平均 tool calls | 重跑 schema failure rate |
|---|---:|---:|---:|---:|---:|
| Diff-only | 3 | 3 | 0 | 0 | 0.000 |
| Requirement+Diff | 3 | 4 | 0 | 1（报告按整数均值显示） | 0.000 |

重跑的 22 个 session 全部完整产出；没有 failed case。保守降级和 release gate
不通过仍需在正式报告中披露，不能将“运行完成”误写为“指标已通过门禁”。

## 结论

这次重跑解决了一个关键基线真实性问题：此前所谓 bounded-tools session 的
Change Mapper 实际没有工具调用；现在至少已经有真实的
`call_tool → accepted → tool result` 轨迹。它足以作为后续 D4 的 bounded-tools
基线数据来源，但不足以证明 bounded-tools 带来指标增益。下一步应在该修复后基线
上设计 no-tools 对照，并保持同一批 case、相同评分口径和相同质量门禁。

所有结论仍受 n=11、L2 需求输入、词法 Focus Recall@3 代理指标以及模型随机性的
限制；它们是方向性证据，不是统计显著结论。
