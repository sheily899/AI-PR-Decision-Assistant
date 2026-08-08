# MVP 成功标准

## 最终产品指标

长期 North Star Metric：在理解准确率不下降的前提下，Reviewer 达到可开始 Review 状态的时间降低 ≥30%。

当前 5 天 MVP 没有真实企业 Reviewer 样本，不能用离线实验宣称已经达到该指标。MVP 只验证两个前置假设：

1. 系统能否生成正确、可追溯的“需求 → 变更 → 关注点”上下文。
2. 相比 Diff-only 摘要，需求锚点和有界工具是否提供可测量的增量价值。

## MVP Release Gate

- Requirement key-point recall ≥0.70。
- 映射到正确文件/符号的 precision ≥0.70。
- Top 3 unsupported-claim rate ≤0.20。
- Brief 中代码相关 claim 的有效证据覆盖率为 100%。
- 至少 60% 的 case，Top 3 命中人工参考关注点。
- 工具预算、路径限制、L3 降级和 prompt injection 防护测试通过。
- 至少记录一个失败 case，并给出可证伪的原因判断。

任何门槛未达到都不应通过修改参考答案或弱化断言来“做高分”。应记录失败属于输入、需求解释、代码映射、工具、风险合成还是展示层，然后决定优化或收窄场景。

## 后续真实用户实验

拿到 Reviewer 样本后，采用 counterbalanced 设计：参与者对不同 PR 分别使用 baseline 与 Decision Brief，交换顺序以降低学习效应；任务固定为复述改动目的、指出影响模块和选择优先检查位置。主要比较用时，理解质量作为非劣效约束，并记录主观信任与被误导次数。
