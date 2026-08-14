# Final Project Status

日期：2026-08-14

## 当前阶段结论

ReviewLens 当前已经具备一个本地优先、证据可追溯的 AI Code Review 工作台 MVP。它可以接收需求文本、PR 描述、Diff 和可选只读仓库路径，输出结构化的需求理解、代码映射、Review Focus、证据定位、限制说明和 Brief。

最终实验数据已经足够支撑当前 MVP 的面试展示，不再建议继续新增数据集、扩大评估轨道或继续做 prompt 调优。后续应转入材料整理和演示稳定性。

## 可证明的能力边界

| 结论 | 证据 |
|---|---|
| Requirement+Diff 能显著提升显式业务需求提取 | business n=23 Explicit Requirement Recall = 0.751；L1 = 0.773；L2 = 0.727 |
| Requirement+Diff 能形成可审计端到端链路 | human-adjusted Strict E2E Trace Coverage = 23/32 = 0.719 |
| Diff-only 不适合证明完整需求链路 | Diff-only L3 Strict E2E = 0/32 |
| 自动 Judge 还不能替代人工质量评估 | Focus grounding agreement 19/30，Cohen κ = 0.295 |
| 代码语义约束发现仍是实验方向 | business n=23 未冻结 semantic constraints；维护型 11/16 只代表 evidence-covered 诊断 |

## 不再纳入当前阶段的实验

- no-tools vs bounded-tools 效果消融；
- no-falsification vs with-falsification 效果消融；
- ISO 25010 第二遍补全；
- few-shot / two-channel Requirement Interpreter；
- CodeDerivedConstraint 接入 Risk；
- 自动 LLM Judge 作为正式 Focus Quality KPI；
- Reviewer time reduction / preference / acceptance rate。

这些都可以作为 Phase 2 方向，但当前 MVP 不再继续展开。

## 当前最适合展示的故事线

1. 产品问题：Reviewer 读 PR 时最难的是重建“需求为什么改、代码改到哪里、我该重点查什么”。
2. 产品方案：ReviewLens 把普通 LLM 评论变成结构化、可审计的 `Requirement → Evidence → Review Focus` 链路。
3. 数据纪律：用公开 PR、冻结 GT、L1/L2 来源核验、atomic obligation 和 blind adjudication，避免为了好看挑数。
4. 核心结果：Requirement+Diff 在 32 条业务义务中闭合 23 条严格链路；Diff-only baseline 为 0。
5. 边界诚实：不声称自动判 Bug、不声称节省真实 Reviewer 时间、不把自动 Judge 当人类评估。

