# ReviewLens Context

ReviewLens（AI PR Decision Assistant）帮助 Reviewer 更快理解一次 PR 的业务意图、代码变更和优先验证点。它是决策辅助工具，不是 Bug Scanner、SAST 或自动裁决器。

## 核心问题

传统 AI Review 偏向判断代码是否正确；本项目先重组“为什么改、改动覆盖什么、可能影响哪里、该先验证什么”的上下文，降低 Reviewer 的理解成本。

## 固定分析链路

```text
需求上下文 → Requirement Interpreter → Change Mapper → Risk Synthesizer → Decision Brief
```

`Context Resolver` 只在链路前规范化输入和决定降级策略，不是第四个 Agent。

| Agent | 负责 | 不负责 |
|---|---|---|
| Requirement Interpreter | 从需求文本提取业务目标、需求点、验收条件和信息缺口 | 读取代码、判断实现或风险 |
| Change Mapper | 将需求点关联到 Diff/代码证据，说明覆盖与可能影响 | 判定最终风险或完整安全扫描 |
| Risk Synthesizer | 将缺口、影响和不确定性排序为 Reviewer 关注问题 | 重做需求/代码分析、确认 Bug、Approve/Reject |

## 输出原则

- Decision Brief 基于经校验的结构化中间产物生成，而非直接由单个 Prompt 产出。
- 每个推断性 claim 都应说明来源、置信度和证据；代码结论必须能定位到文件与行号。
- Top Review Focus 最多三项，表达为“Reviewer 应验证的问题”，而不是断言代码一定有问题。
- 低置信度或证据不足的内容只进入限制说明。
- `attention_priority` 表示审查顺序；`security_severity` 仅在安全语境下表示可能严重度，两者不可混用。

## 安全语境

权限、支付、隐私数据、删除、外部输入和状态并发等需求可触发额外追问与检查。安全结论必须保持启发式、证据化和条件性，不得夸大为漏洞确认。

详细范围、技术选择、数据集、评估与交付标准见 `SPEC.md`。
