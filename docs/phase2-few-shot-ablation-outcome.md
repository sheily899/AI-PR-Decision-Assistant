# Phase 2 two-channel few-shot 局部 A/B：收尾结果

> 运行日期：2026-08-12。该报告是 `docs/phase2-few-shot-ablation-protocol.md` 的预注册实验结果，
> 不是完整 n=11 评估，也不是可用于发布的能力结论。

## 结论

本轮**不满足**扩展到完整 n=11 的条件。实现证明了 feature-flagged 第二通道能够在部分
case 生成引用 Diff hunk 的代码派生约束，但没有得到足够完整、成对、语义精确的证据，因而
不能证明它提升了代码语义理解，也不应改变默认 Agent 路径或重跑全量 session。

这不是“没有任何效果”：在 6 个预先固定的 case 中，case-001、case-002、case-004 和
case-008 至少一个运行臂生成了这类约束，且所有实际引用的 `EV-HUNK-*` 都通过了证据有效性
校验。问题在于，生成约束与冻结语义标签的匹配精度仍偏低，且只有 case-008 有完整的两臂配对。

## 预注册样本与运行完整性

| Case | Frozen target | Diff-only | Requirement+Diff | 可作成对比较？ |
|---|---|---|---|---|
| case-001 | bytes preservation | 未完成（Change Mapper degraded） | 完成 | 否 |
| case-002 | custom equality guard | 未完成（Change Mapper degraded） | 完成，保守降级 | 否 |
| case-004 | context-manager cleanup return | 未完成；原始失败原因未保留 | 完成 | 否 |
| case-006 | encoded completion output | 未完成；原始失败原因未保留 | 未完成；原始失败原因未保留 | 否 |
| case-008 | Colorama removal policy | 完成 | 完成 | **是** |
| case-011 | symlink containment | 未完成（Risk Synthesizer degraded） | 完成，但未生成代码派生约束 | 否 |

因此实际完成的是 6/12 个 arm，而不是 6 个完整配对。生成器在逐 case 恢复运行时会重写
`generation-report.json`；case-004 和 case-006 的原始失败类型没有被持久化。这是本次实验的
可观测性限制，不能用“FileNotFoundError”倒推为模型或 Agent 的失败原因。

## 代码语义指标（仅描述已完成 arm）

| Case / arm | 生成的代码派生约束数 | Semantic Constraint Recall | Inferred Constraint Precision | Diff 证据有效性 |
|---|---:|---:|---:|---:|
| case-001 / Requirement+Diff | 4 | 0.158 | 0.079 | 1.000 |
| case-002 / Requirement+Diff | 1 | 0.458 | 0.458 | 1.000 |
| case-004 / Requirement+Diff | 2 | 0.143 | 0.119 | 1.000 |
| case-008 / Diff-only | 4 | 0.453 | 0.284 | 1.000 |
| case-008 / Requirement+Diff | 4 | 0.559 | 0.340 | 1.000 |
| case-011 / Requirement+Diff | 0 | 0.000 | 未评分 | 1.000 |

这些分数是 owner-reviewed 英文等价标签上的确定性词法代理，不是人工语义判定。它们尤其不应
跨不同 completed-case 集合聚合比较：Diff-only 只有 case-008，Requirement+Diff 有五个 case。

## 机制门与效果门

| 预注册条件 | 观察结果 | 判断 |
|---|---|---|
| 至少 3/6 个 case 产生有效 hunk-cited constraint | 4/6：001、002、004、008 | 机制层面通过 |
| 约束必须引用有效 Diff 证据 | 已完成 arm 的所有 `EV-HUNK-*` 引用均有效 | 通过 |
| 可证明超过 0.000 的基线并可归因 | 有生成，但仅一个 matched pair；无法作臂间归因 | 不通过 |
| 不引入无关语义 | case-001 的异常处理/print 条目、case-008 的终端样式/提示符条目显示明显噪音；Precision 仅 0.079–0.458 | 不通过 |
| 无 schema degradation | 已完成 session 存在 schema repair；case-002 同时是保守降级 | 不通过 |

case-008 唯一完整配对中，Semantic Constraint Recall 从 0.453 升至 0.559，Precision 从
0.284 升至 0.340。但单个远程模型抽样结果不足以分离 Requirement+Diff 内容、第二通道和
抽样噪音，不能视为普遍增益。

## 收尾决定

- `enable_code_derived_constraints` 保持默认关闭，保留为实验性 feature flag。
- 不重跑 n=11 或 n=23；不做第二轮 prompt 迭代，遵守预注册止损条件。
- 后续若重启这一能力方向，应先补齐批量生成的失败原因持久化，再设计独立的语义相关性
  judge 或更严格的候选筛选；这将是新的 Phase 2 实验，而非本轮补丁。
