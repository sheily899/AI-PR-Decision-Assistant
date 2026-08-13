# GT Atomicity 抽查记录

日期：2026-08-14

范围：Agent A 的 23 条审核中抽查 10 条，包括全部 3 条 `atomic`，以及 7 条高风险
`composite`。本次只读取 Agent A 文件中携带的冻结需求文本、GT statement 与拆分建议；未读取
session、预测输出或反向索引。

## 判定标准修正

Agent A 使用了“能否独立观察/测试”作为主要拆分标准。该标准过细：同一业务规则的 HTTP method、
API 入口、字段或输出维度通常只是参数化 acceptance criteria，不应各自成为 Coverage 分母。

正式审核应使用：

> 只有当两个子句表达不同的业务义务，且一项可以成立而另一项失败时仍构成不同产品结论，才拆成
> 独立 requirement。同一义务的枚举值、接口变体和测试矩阵留在 acceptance criteria 中。

该约束避免通过列出更多方法、角色或输出字段人为扩大某个 case 的权重。

## 抽查结果

| Case | Agent A | 抽查结论 | 建议 |
|---|---|---|---|
| case-001 | composite→2 | 需修改 | codename 与 human-readable name 是同一“重命名后权限身份一致”规则的两个输出字段，应保留一条 requirement，并作为两个 acceptance criteria。 |
| case-003 | composite→3 | 接受 | 新能力、类型隔离、既有折扣计算语义是三项独立业务义务，应拆为 3 条。 |
| case-005 | composite→4 | 需修改 | DELETE/PUT/PATCH 是同一只读授权规则的方法矩阵，不应拆三条；建议拆为“只读 token 拒绝管理写操作”和“允许的 execution 仍可写”两条。 |
| case-006 | composite→2 | 需修改 | creation/rename 是同一防信息泄露规则的两个入口，应保留一条 requirement，以两个入口作 acceptance criteria。 |
| case-010 | composite→2 | 接受 | 创建新 workflow action 与发送 notification 是两个可独立失败、对 Reviewer 有不同定位意义的义务。 |
| case-012 | atomic | 接受 | 同一 retry identity 条件下只允许一个逻辑消息，是单一幂等性义务。 |
| case-014 | composite→4 | 部分接受 | 应拆独立权限规则，但 export/delete 共享同一 owner-only policy，可合并为一条并以操作矩阵验收；建议共 3 条：禁止编辑、owner-only export/delete、super-admin-only unarchive。 |
| case-018 | atomic | 接受 | 单一 workflow-state role authorization 决策。 |
| case-019 | atomic | 接受 | fallback 不得阻塞后续 intended policy 是一个完整因果不变量，不应拆成两个孤立动作。 |
| case-021 | composite→2 | 接受 | 必发 RETURN_REQUESTED 与有条件发 RETURN_RECEIVED 是两个不同事件义务；下游提前触发是第二条的验收目的。 |

## 汇总

- 直接接受：6/10；
- 需要修改：3/10；
- 部分接受：1/10；
- 7 条 composite 样本中有 4 条存在过度拆分，比例为 57%。

因此不能直接把 Agent A 的 23 条结果写回正式 GT。`20 composite / 3 atomic` 更可能同时包含真实的
聚合标签问题和 rubric 过度细分偏差，不能解释为“现有 20 条一定需要拆分”。

## 下一步门禁

1. 先把上述“业务义务 vs 参数化验收维度”规则加入 atomicity rubric；
2. 让 Agent A 在仍不读取模型输出的条件下，按修订 rubric 重审全部 23 条；
3. 对重审后的全部 composite 做第二标注者复核，重点检查是否因方法、角色、字段或 API 入口而过拆；
4. 只有争议解决后，才迁移正式 GT、重建 mapping/focus 关系并计算 Coverage。

本抽查不修改任何正式数据标签，也不改变 Agent B 的匿名对齐结果。
