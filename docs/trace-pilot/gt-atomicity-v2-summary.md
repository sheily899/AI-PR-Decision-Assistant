# End-to-End Trace Coverage：GT Atomicity V2 审核汇总

日期：2026-08-14

状态：两阶段隔离审核完成；尚未修改正式 Ground Truth，等待 owner 裁决两条争议。

## 隔离协议

- Agent A 只读取原始需求/冻结 GT 空白审核表，未读取旧审核、抽查、session、模型输出或对齐结果；
- Agent B 只读取由 Agent A V2 的 composite 子集生成的复核包，未读取旧结果、数据集、session 或模型输出；
- 主流程只做字段、引用、数量和允许值校验，没有改写两位 Agent 的语义判断。

## 总体结果

| 阶段 | 结果 |
|---|---:|
| Agent A：atomic | 17 |
| Agent A：composite | 6 |
| Agent B：agree | 4 |
| Agent B：disagree | 2 |
| Agent B：unsure | 0 |

修订 rubric 将旧审核的 `3 atomic / 20 composite` 收敛为 `17 atomic / 6 composite`，表明“不拆 HTTP
method、API 入口、角色、枚举/状态值和输出字段”的规则有效抑制了过度拆分。

## Composite 复核

| Case | Agent A 拆分数 | Agent B | 结论摘要 |
|---|---:|---|---|
| case-003 | 2 | disagree | B 认为“支持 checkout/order predicates 与 reward types”是独立能力义务，不能只作为类型隔离的验收范围。 |
| case-004 | 2 | agree | 退款状态呈现与余额核算是独立业务结果；状态枚举保留为验收值。 |
| case-009 | 2 | agree | 减少重复权限推导是性能义务，保持授权结果等价是正确性义务。 |
| case-014 | 3 | disagree | B 认为 owner-only export 与 owner-only delete 是可独立违反的不同业务操作，应分开。 |
| case-016 | 3 | agree | capture、refund、promotion use 是各自具有独立限额的业务操作；竞态只是共同失效机制。 |
| case-023 | 2 | agree | 批量删除授权与 unresolved project 资格排除可独立成立或失败。 |

## 待 owner 裁决

### case-003

Agent A 建议 2 条：

1. catalogue 与 checkout/order rule types 不得混用；
2. applicable rules 必须保持既有 discount calculation semantics。

Agent B 建议 3 条：在上述两条之外，增加“允许使用 checkout/order price predicates 与 reward types”。

建议采用 Agent B 的 3 条方案。理由是“是否接受新 predicate/reward 类型”与“是否拒绝跨类型混用”可以
分别失败；前者是正向功能能力，后者是配置有效性约束，不属于同一义务的参数化入口。

### case-014

Agent A 建议 3 条：禁止编辑、owner-only export/delete、super-admin-only unarchive。

Agent B 建议 4 条：将 owner-only export 与 owner-only delete 再拆开。

建议采用 Agent A 的 3 条方案。虽然 export/delete 在代码上可以独立失败，但原始需求用同一角色、同一
archived 状态和同一处置授权表达二者；按修订 rubric，它们更像同一业务义务的操作矩阵。若拆开，会与
此前明确不拆 HTTP methods/API entries 的原则不一致。

## 确认后的预期分母

若采用上述建议：17 条 atomic 保持 17；4 条无争议 composite 的拆分数为 2+2+3+2；case-003 为 3；
case-014 为 3。最终 n=23 将形成 **32 条原子 Explicit Requirements**。

该数字只是待确认的 GT 结构数量，不是模型得分，也不应在正式迁移前用于 Coverage 计算。
