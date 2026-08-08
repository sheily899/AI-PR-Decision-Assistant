# AI PR Decision Assistant — 5 天 MVP 实施计划

> 目标：完成从规格、工程实现到离线评估的闭环，而不是做一个功能齐全的 Code Review 平台。  
> 架构依据见 `docs/architecture-decisions.md`，开源来源见 `docs/open-source-reuse-research.md`。

## 交付结果

第 5 天结束时，应能现场运行：

```powershell
python -m pr_decision.cli analyze `
  --requirement data/test-set/case-001/requirement.md `
  --diff data/test-set/case-001/change.patch `
  --repo D:\path\to\readonly-repo `
  --output data/sessions/demo-001
```

并得到：

- `requirement.json`：需求点、Gherkin 验收条件、安全补问、claim 置信度。
- `mapping.json`：需求覆盖、代码证据、一层调用方、附近控制观察。
- `risk.json`：注意力优先级、Reviewer 问题、可选 STRIDE/风险矩阵、反证复核。
- `brief.md`：一到两屏的 Reviewer Decision Brief。
- `tool-trace.jsonl` 与 `metrics.json`：工具调用、token、延迟、成本和降级信息。

## Day 1：冻结契约并跑通无 LLM 骨架

### 任务

- 建立 Python 3.11+ 项目、CLI、Pydantic models 和 session store。
- 实现 InputLevel 判定、状态机和 QualityGate 基础规则。
- 用 fixture + fake LLM 跑通三个 Agent 占位输出到 Brief。
- 建立 `knowledge/security-risk-patterns.yaml` 的 6 类最小模式库。

### 验收

- `python -m pr_decision.cli --help` 可运行。
- E2E 测试能生成完整 session 文件树。
- 每一步的 JSON 可单独通过 Pydantic 校验。

### 当天不做

不接真实模型，不调 prompt，不找真实 PR。先证明契约和数据流成立。

## Day 2：Requirement Interpreter + Change Mapper 主链路

### 任务

- 实现 OpenAI-compatible LLM protocol 和一个 provider adapter。
- 实现 `lookup_risk_pattern` 与 Requirement Interpreter bounded tool-use。
- 实现 unified diff parser、token budget 和 requirement-aware hunk 排序。
- 实现 Change Mapper 的结构化输出；先基于 Diff 证据完成覆盖映射。

### 验收

- 对一个 L1 case 产生可追溯 RequirementPoint 和 CodeMapping。
- omitted files、tool budget、Schema retry 都有测试。
- 所有 AI claim 都有 confidence、basis 和 evidence IDs。

### Checkpoint A

如果需求提取或映射仍不稳定，暂停增加安全工具，先修主链路。安全增强不得挤占核心目标。

## Day 3：三件窄而真的 Agent 工具

### 任务

- `find_callers`：Python `ast` 一层同名调用方。
- `check_control_nearby`：鉴权、权限、状态、幂等、事务的配置化附近检查。
- `classify_threat_category`：STRIDE 标签 + low/medium/high 的 3×3 矩阵。
- Risk Synthesizer：Top 3 排序、反证复核和确定性 Brief renderer。
- 增加 prompt injection、路径越界、工具预算、非 Python 降级测试。

### 验收

- Agent 自己决定是否调用工具，但不能突破调用上限。
- `absent_in_window` 不会被渲染成“缺少安全控制”。
- P0/P1/P2 与 security severity 在 Schema 和页面上明确分离。

### Checkpoint B

若 AST 精度不足，只支持 fixture 中的 Python 常见调用写法并披露限制；不临时引入 tree-sitter 或完整 code graph。

## Day 4：真实 Case 与离线评估

### 测试集选择

选择 3–5 个 Python 开源项目 PR，必须满足：

- Feature 或跨模块变更，不是 typo/refactor-only。
- 有可公开读取的 Issue/PR description，能作为需求输入。
- Diff 规模在 MVP token budget 可控范围，至少一个 case 故意超过预算。
- 至少一个权限/数据/状态相关 case，至少一个普通业务 case，避免测试集全是安全问题。

### 参考答案

每个 case 人工填写：

- `purpose_key_points`
- `requirement_points`
- `requirement_to_code`
- `affected_modules`
- `review_focus`
- `known_limitations`

参考答案必须依据 Issue、PR、代码和维护者讨论，不把模型输出反向抄成 ground truth。

### 评估指标

| 能力 | 指标 | MVP 门槛 |
|---|---|---|
| 需求理解 | Requirement key-point recall | ≥ 0.70 |
| 映射定位 | 正确文件/符号 precision | ≥ 0.70 |
| 覆盖缺口 | unsupported-claim rate | ≤ 0.20，比追求高 recall 更重要 |
| 影响范围 | 一层 caller precision | ≥ 0.70（仅 Python 可评 case） |
| Review 导航 | Top 3 中命中参考关注点的 case 比例 | ≥ 0.60 |
| 可追溯性 | Brief claim 有有效 evidence 的比例 | 100% |
| 成本 | p50 latency / token / 估算费用 | 记录基线，不预设虚假最优值 |

同时做三个 ablation：

1. Diff only vs Requirement + Diff：验证需求锚点的增量价值。
2. 无工具 vs bounded tools：验证工具是否提高证据质量，而不是只增加成本。
3. 无反证复核 vs 有反证复核：比较 Top 3 的 unsupported-claim rate。

### 验收

- 评估命令可重复运行，逐 case 输出得分与聚合结果。
- 至少保存一个失败案例，并归因为输入、需求解释、映射、工具、风险排序或 Brief 展示之一。

## Day 5：收口、Demo 与面试叙事

### 任务

- 根据 Day 4 结果只修最高影响的问题，不继续加功能。
- 写 `docs/evaluation-report.md`：假设、样本、方法、结果、失败、限制、下一步。
- 完成 README 的 3 分钟 Quickstart、示例 Brief 和架构图。
- 准备 5 分钟 Demo 与 10 分钟追问素材。

### Demo 叙事

1. 现有 AI Review 在回答“代码对不对”，本项目先回答“这段代码为什么存在、覆盖什么、先看哪里”。
2. 展示同一 case 的 `requirement.json → mapping.json → risk.json → brief.md`。
3. 展示一次按需工具调用，以及工具没有被调用的普通业务 case。
4. 展示一个模型候选被反证复核降级的例子。
5. 展示评估结果与失败 case，明确没有真实 Reviewer 样本时不能声称 30% 效率提升。

## 时间不够时的砍项顺序

从上到下依次砍，主链路不动：

1. 多 provider；始终只保留一个 OpenAI-compatible adapter。
2. L2/L3 的精细 prompt；保留确定性降级说明即可。
3. `check_control_nearby` 的模式数量；保留 auth/permission/state/idempotency 四类。
4. 测试集从 5 个减到 3 个；不得减少到只有 1 个。
5. Risk Agent 的多次工具查询；保留一次确定性 STRIDE 分类。

绝不砍：中间产物、证据引用、质量门禁、失败案例、评估报告。它们是该项目区别于“一段 Prompt Demo”的核心。

## 主要风险与止损条件

| 风险 | 预警 | 止损 |
|---|---|---|
| 需求输入质量太差 | 多数点只能 inferred | 收窄到有明确关联 Issue 的 L1 case |
| Agent 工具循环成本过高 | 单 case > 2 分钟或工具重复查询 | 降低预算；由 Orchestrator 提前终止并披露 |
| Python caller 误报 | 同名函数导致 precision < 0.7 | 限制到模块/类范围，低置信结果不进 Top 3 |
| 安全能力喧宾夺主 | 普通业务 case 也大量出现 STRIDE | 只有明确安全信号才分类；默认 `not_applicable` |
| Brief 太长 | 超过两屏、Top 3 外信息抢注意力 | 固定模板、限制条目、其余只留在 JSON |
| 评估结论站不住 | reference answer 与模型输出互相污染 | 先写参考答案再运行模型，记录出处 |

## Phase 2，而非五天范围

- tree-sitter 多语言符号图与更可靠的跨文件调用分析。
- GitHub/Jira/TAPD/飞书连接器和 Bot 工作流。
- 真实 Reviewer 的 counterbalanced time-on-task 实验。
- Confidence calibration、多模型路由和团队级风险模式学习。
- Web UI、历史对比与跨轮复用。
