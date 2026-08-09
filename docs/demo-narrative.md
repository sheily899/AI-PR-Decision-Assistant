# AI PR Decision Assistant：5 分钟 Demo 叙事大纲

> 目标：展示一个可运行、可追溯、愿意承认不确定性的 Reviewer 决策辅助系统；不把它包装成自动 Bug Scanner，也不宣称已经节省 30% Review 时间。

## 0:00–0:45｜问题定义

- Senior Engineer / Tech Lead Review 跨模块 PR 时，真正昂贵的是建立上下文：为什么改、需求在哪里、Diff 覆盖了什么、先看哪里。
- 需求往往散落在 PRD、Issue、PR Description、Commit message 和 Diff 中；只展示 Diff 会迫使 Reviewer 自己重建需求链。
- 产品定位：降低 Reviewer 理解“需求 → 变更 → 风险”的上下文成本，不替代人工 Review，不输出 Approve/Reject。
- 成功标准不是“模型找出多少 Bug”，而是输出是否有证据、是否能明确告诉 Reviewer 下一步要验证什么。

## 0:45–1:40｜Agent 边界与 Workflow 设计

- **Context Resolver（确定性，不是 Agent）**：先判定 L0–L3 和允许能力。只有 Diff 时不得声称需求覆盖；没有有效 Diff 时返回正常 L0 产品状态，而不是程序异常。
- **Requirement Interpreter**：只解释需求、显式/推断 basis、验收条件和信息缺口；不读代码。
- **Change Mapper**：只建立需求到 Diff/只读仓库证据的映射；不决定风险严重度。
- **Risk Synthesizer**：只从上游结构化产物生成最多三个 Reviewer Focus，并进行反证复核；不重新扫完整 Diff。
- 三个 Agent 共用项目自定义 `StructuredAction`：模型决定 `final` 或 `call_tool`，Orchestrator 负责白名单、预算、Schema、只读执行与 trace。
- Brief 不再调用模型，而是从校验后的 JSON 确定性渲染，避免最后一步重新幻想。
- 强调只读边界：不执行、导入或修改被审查仓库代码；远程 Provider 必须得到用户授权。

## 1:40–3:05｜真实 Case：ScanNet PR #27 完整 Trace

### Case 设置

- 公开 PR：`https://github.com/ScanNet/ScanNet/pull/27`。
- 目标：将 SensorData Python 脚本迁移到 Python 3。
- 输入等级：L2；输入包含 PR 标题/描述和初始 Patch，但没有完整 PRD。
- 模型：DeepSeek V4 Pro；Session 状态 `complete`。

### StructuredAction 序列

| 顺序 | Agent | Action | 工具调用 | Reason 要点 | 耗时 |
|---:|---|---|---:|---|---:|
| 1 | Requirement Interpreter | `final` | 0 | 输入只有高层目标，因此以 L2/inferred 解释迁移范围；没有调用 risk-pattern 工具 | 2.844s |
| 2 | Change Mapper | `final` | 0 | 从 8 个 Diff evidence 中识别 bytes join、显式 `ValueError` 和 Python 3 print 转换 | 3.297s |
| 3 | Risk Synthesizer | `final` | 0 | 生成 3 个带需求与代码 evidence 的 Reviewer 问题；因没有测试证据，review status 保持 `not_assessable` | 7.937s |

### 如何讲“自主性”而不过度声称

- Requirement Interpreter 已注册 `lookup_risk_pattern`，Risk Synthesizer 已注册 `classify_threat_category`，但模型判断本 Case 不需要调用并直接 `final`；“不调用工具”也是有界动作选择。
- 这份已落盘 Session 生成于 evaluation repo-root 修复之前，当时 Change Mapper 的 callers/control 工具没有注册；不要把它的零调用解释成模型主动拒绝工具。修复后的 session generator 会按 manifest base SHA 准备临时只读 snapshot，但现有 22 组 Session 在明确批准重生成前仍保留原始观测。
- 三步均通过 StructuredAction Schema，0 次 Schema failure、0 次 repair retry；trace 保存 action、reason、校验与耗时，不保存隐藏 chain-of-thought。
- 可现场打开：`manifest.json` → `tool-trace.jsonl` → `requirement.json` → `mapping.json` → `risk.json` → `brief.md`，展示每个 Reviewer Focus 如何回查 evidence。
- Task 8 的不足输入 Fixture 展示了 `schema_invalid → call_tool → call_tool → final` 等多动作序列，但使用的是 FakeProvider；它证明协议和循环能承载自主动作差异，不单独证明真实模型能力。

## 3:05–4:05｜核心消融结果

- 评估问题：Requirement+Diff 是否比 Diff-only 更有助于建立 Review 上下文？
- 两个公开 Showcase，各运行 Diff-only 与 Requirement+Diff，共四份真实 Agent Session。
- Runner 只从 `requirement.json`、`mapping.json`、`risk.json` 取得模型候选；原始 Patch 仅用于证据路径/行号审计，Ground Truth 仅用于评分。

| 聚合指标 | Diff-only | Requirement+Diff |
|---|---:|---:|
| Requirement Recall | 0.045 | 0.206 |
| Focus Recall@3 | 0.000 | 0.089 |
| Mapping Precision | 1.000 | 1.000 |
| Evidence Validity | 1.000 | 1.000 |

- Requirement+Diff 有方向性提升，但 Requirement Recall 和 Focus Recall@3 仍远低于 Release Gate。
- 结论必须说 `not_supported`，不能把“局部变好”讲成“核心假设已验证”。
- 状态拆开讲：4/4 Session 成功；2/4 因 `confidence_below_0.60` 发生 Pipeline 保守降级；4/4 指标未过 Release Gate；0 个运行失败。
- “宁可少说、不乱说”是当前可信度特征，不等于当前输出质量已经足够。

## 4:05–5:00｜诚实的局限性与 Open Questions

### 已知限制

- Python AST 同名调用只能说明“可能调用方”，不能证明动态运行时关系。
- L2/L3 依赖作者描述或 Diff，结论必须明显降级。
- Confidence 未经概率校准，只用于排序和披露。
- 当前只有两个 Showcase，统计力不足；离线指标不能替代真实 Reviewer 时间实验。
- 系统不主动检测 PRD 与 PR Description 的语义冲突，只处理已经结构化标注的冲突。
- 当前路径校验与 `read_text` 之间仍有理论 TOCTOU 窗口；不受控并发仓库需要稳定快照或平台级 no-follow。

### Open Questions

- `confidence < 0.60`、attention 权重、工具预算和超时应该如何基于更多真实 Case 校准？
- 什么 Schema 失败率/重试率才是 Provider 可接受边界？
- 不同本地模型的 JSON、action reason 和 evidence discipline 是否稳定？
- STRIDE/3×3 对真正的安全 Case 是否足够？
- 哪些指标可以确定性计算，哪些必须由 Reviewer rubric 或真实用户实验判断？

### 收尾句要点

- 已证明：链路可运行、证据可追溯、模型错误可观察、低置信度会被保守降级。
- 尚未证明：跨模型稳定性、通用质量提升、Reviewer 时间节省 30%。
- 下一阶段应优先扩充 Benchmark、加入真实 Reviewer rubric/时间实验，并根据数据校准 confidence 与工具预算，而不是先扩张更多 Agent 或工具。
