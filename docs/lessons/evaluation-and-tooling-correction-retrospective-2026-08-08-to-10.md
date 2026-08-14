# 2026-08-08 至 2026-08-10：评估、工具与推理链路复盘

## 目的与范围

本文复盘本项目在 2026-08-08 至 2026-08-10 的实现、评估和纠偏工作。它回答的不是“做了哪些 commit”，而是：问题在哪一层出现、由谁发现、采用了什么处理方案、该方案又暴露了什么新的限制，以及这些限制会怎样影响项目结论。

范围包括 Phase 1/2/3 MVP 垂直切片、Task 9/10 的数据集和评估、n=11 扩样后的 error analysis、Change Mapper 的工具接线与引导排查。本文以 Git 提交、`evaluation-report.md`、`error-analysis-2026-08-09.md`、`architecture-decisions.md` 和测试为事实来源；没有证据的推断均标为“未证实”。它不替代 `SPEC.md` 或 ADR。

## 一页结论

这两天最大的收获不是让指标变高，而是把四类原先混在一起的现象分开了：模型能力缺口、评分口径错误、工具运行时接线错误，以及模型虽可调用工具却没有稳定形成有效调用的行为缺口。

1. n=2 扩到 n=11 后，Requirement+Diff 的核心结论仍为 `not_supported`。这不是失败掩盖，而是样本量变大后更可信的负面证据。
2. Mapping Precision 的原始口径把“selector 提供的候选证据”误当成“模型 claim 实际采信的证据”，修复后分数上升；这是一项测量纠偏，不能解释为模型能力提升。
3. evaluation 曾没有把 `repo_root` 传给 Change Mapper，导致此前 22 组所谓 bounded-tools session 实际不能访问代码工具。修复并重生成后，工具变为技术上可用，但实际调用仍为 0，故不能将修复前后的差异归因于工具价值。
4. 对工具提示、工具选择优先级与参数格式做了有界修复。它们提升了可诊断性和部分“考虑调用工具”的行为，但截至本轮结束，没有得到一条由 Change Mapper 触发、参数被接受并返回有效结果的 `find_callers`/`check_control_nearby` trace。
5. 因而 D4 的 no-tools vs bounded-tools 消融不能直接启动或解读；在 Phase 2 先证明 bounded-tools 组确实产生有效 tool trace 后，才有可判定的对照基础。

## 时间线：事实、处理与结果

| 时间/提交 | 发现或目标 | 涉及 Agent / 模块 | 采取的处理 | 结果与新增认识 |
|---|---|---|---|---|
| 08-08 `c15ba69` 至 08-09 `2f2135a` | 建立需求理解、Diff 映射、只读工具、风险综合的 MVP 垂直链路 | Requirement Interpreter、Change Mapper、Risk Synthesizer、ToolLoop、只读工具 | 先以 StructuredAction、Pydantic、trace、质量门禁和 FakeProvider 建立可测的最小链路 | 建立了可审计基础，但“工具被注册”尚未等价于“工具被有效使用” |
| 08-09 `2f710eb`、`227ba7c` | 建立 2 个公开 showcase 和 Task 10 核心消融 | 数据集、evaluation runner、metrics | 冻结 Ground Truth、执行 dataset validator、从 Agent session 评分 | n=2 仅能给方向性证据；最初结论 `not_supported`，证据强度弱 |
| 08-09 `bec02a6`、`9c0752b` | 接入 DeepSeek StructuredAction 时出现输出不稳定 | Provider、三 Agent、ToolLoop、tool trace | 接入 Provider；为无效最终结构化输出增加一次修复重试 | 修复重试只覆盖 StructuredAction/final output，不覆盖工具参数；这一边界后来成为重要限制 |
| 08-09 `90ee09d`、`0072f13` | 评估需要以真实落盘 Agent session 评分，并区分运行状态 | evaluation dataset/runner、报告 | 从 session 读取产物；区分 failed、conservative degradation、below release gate | 防止将“运行失败”“保守降级”“未过指标门槛”混成一个失败结论 |
| 08-09 `47c1e39` | 将数据从 n=2 扩至 n=11，避免挑选支持假设的案例 | Benchmark manifest、validator、Ground Truth、Task 10 runner | 新增 9 个真实公开 Python PR，覆盖迁移、bug 修复、新功能、重构和安全场景；复用 Task 9 validator | 原始 Requirement+Diff 指标为 0.271 / 0.455 / 0.158 / 1.000；Mapping Precision 从 n=2 的 1.000 降至 0.455，暴露样本不足掩盖的问题 |
| 08-10 `4e77681` | error analysis 发现 Mapping Precision 分母错误 | evaluation metrics/runner | TDD：按 claim 实际引用的文件评分，不再按 `mapping.evidence` 的候选文件评分；重算已有 session | 口径修复后 Requirement+Diff Mapping Precision 0.455 → 0.547。该变化是测量纠偏，而非模型变强 |
| 08-10 `b49d8cf`、`a2f20eb` | evaluation 中 Change Mapper 没有 `repo_root`，代码工具实际上不可用 | `evaluation/sessions.py`、repository snapshot、Change Mapper | TDD：按 manifest base SHA 创建只读临时 snapshot，传入 `repo_root`，用后清理；获确认后重生成 22 session | 工具从“不可用”变为“技术可用”。重生后核心指标为 0.324 / 0.557 / 0.139 / 1.000，结论仍 `not_supported`；但 `tool_calls=0`，工具价值仍不能判断 |
| 08-10 `fc4e34b` | case-003 的 Risk Synthesizer 声称不能混用需求和 hunk 证据，与 case-011 矛盾 | Risk Synthesizer prompt、evidence 组合逻辑 | 对照输入和 StructuredAction，确认不是代码强制限制；明确 prompt 中跨输入 evidence 的组合约束 | case-003 局部复验成功。它修复的是单个推理歧义，不能外推为聚合指标提升 |
| 08-10 `bd77345` | Focus Recall@3 词法匹配低估部分语义命中 | metrics 解释层、evaluation report、ADR | 只做局限性披露，不改变评分逻辑 | case-008/011 说明低分同时可能包含真实遗漏和措辞不同；当前指标只能作确定性词法代理，不能等价于语义质量 |
| 08-10 `cb3e5e7` | 工具技术可用但 22 个 session 均零调用；需要区分“权衡后不用”和“未被引导考虑” | Change Mapper prompt、StructuredAction reason | 对 3 个代表性 case 读完整 trace，补充 caller-impact / nearby-control 的具体触发条件 | 证据倾向于模型第一轮经常直接 `final`，未显式考虑取证；小范围复验显示引导部分生效，但不稳定 |
| 08-10 `5cb3713`、`6788e43` | case-011 对 path traversal/symlink 场景选错 `find_callers`，且 symbol 格式错误 | Change Mapper prompt、`find_callers`、`check_control_nearby` | 明确裸标识符要求；增加“路径/权限/校验优先 nearby-control”的决策优先级 | 工具选择的语义边界更清晰；后续 case-011 不再错选 callers，但仍可能直接 `final`，未形成有效调用 |
| 08-10 `ee0c7c2`、`998e08a` | 需要排除“所有真实 case 恰好都无需 nearby-control”的可能 | 合成 fixture、`check_control_nearby`、Change Mapper | 构造仅用于机制验证的 path/admin/control-missing fixture；直接工具测试确认正确参数可返回受限观察 | 模型两次选择 `check_control_nearby`，但均因参数 schema 不匹配 degraded；说明工具实现可用，调用参数构造是缺口 |
| 08-10 `1086c03`、`6d9a777` | 两个工具都缺乏可执行的参数契约，错误只能显示笼统 `invalid_symbol` | ToolLoop、Change Mapper、`find_callers`、`check_control_nearby` | TDD：为注册工具引入 Pydantic 参数契约、模型可见的自然语言说明和正反例、执行前本地校验及具体 rejected trace | 错误变得可解释，错误参数不再进入 handler；但合成 case 仍直接 final，case-011 又被 base-SHA snapshot 获取失败阻断，因此仍无 accepted 有效 trace；该线索按止损条件关闭 |

## 问题全景：根因、影响、解决方案和剩余边界

| 问题 | 出现位置 | 证据/症状 | 用户推动的解决方案 | 已完成处理 | 影响 | 当前状态 |
|---|---|---|---|---|---|---|
| 样本量过小 | Benchmark / Task 10 | n=2 时 Mapping Precision 1.000；扩到 n=11 后降为 0.455 | 不为“好看”挑案，扩到 10–15 个多类型公开 PR，保留负面结果 | n=11、统一 validator、冻结标注后运行 | 原有正面直觉不再可靠；结论证据从极弱提升为方向性 | 已改善；n=11 仍不具统计显著性 |
| Mapping Precision 测量对象错误 | `evaluation/runner.py` / metrics | evidence 候选的噪音文件被算入预测分母；case-003/004/011 是反例 | 先写能区分“候选证据”与“claim 采信证据”的失败测试，只修评分口径 | 以 claim 引用文件集合计算分子与分母，并逐 case 重算 | 修复前后的分数不可直接当作模型进步；所有证据覆盖类指标需审查“提供”和“采信”的区别 | 已修复；成为其他指标的审计原则 |
| bounded-tools 基线虚假 | `evaluation/sessions.py` | 22 组 session 创建 Change Mapper 时未传 `repo_root`，工具均不可访问 | 不只传路径；按 SPEC 只读边界基于 base SHA 取临时 snapshot，验证真实 trace | 新增 repository snapshot，传入 mapper，用后清理；用户确认后重生成 22 组 | 修复前所谓 bounded-tools 其实近似 no-tools，不能用于 D4 比较 | 接线已修复；工具实际使用未被证明 |
| 工具可用但零调用 | Change Mapper 的模型决策 / prompt | 重生成 22 组后 tool_calls 仍为 0；多数首轮直接 final | 先诊断 reason，不把零调用草率解释为“工具无效”；再只做小范围 prompt 复验 | 将抽象的“可用工具”改成条件化触发引导 | 限制 D4：没有处理差异就没有工具价值的因果证据 | 未解决；部分 case 开始考虑工具，但不稳定 |
| 工具选择边界模糊 | Change Mapper prompt | 路径 traversal/symlink 场景 case-011 选了 callers 而非 nearby-control | 增加优先级规则，而不是堆叠泛化触发词 | 路径/输入/权限/校验问题优先 nearby-control；调用影响问题优先 callers | 避免把“局部控制是否存在”误变成“谁调用这个函数” | 局部改善；不能保证模型一定调用 |
| 工具参数构造不符合 schema | ToolLoop 与两个工具接口 | `StaticResource.url_for`、`url_for()` 导致 callers 失败；nearby-control 缺 `line_start/end` 或用 `path` | 不再对单工具补 prompt：把 schema、正反例和本地错误反馈下沉到注册工具层 | `ToolArgumentContract` 注入模型上下文；本地校验失败输出具体原因 | 从不可诊断的降级变为可审计的 rejected trace；避免无效 handler 执行 | 已修复可观测性；尚未验证模型能在同次 run 自行修正参数 |
| 修复重试范围不足 | ToolLoop | 已有一次 retry 只适用于 StructuredAction/final，不适用 call_tool 参数 | 如实说明，不能把最终输出修复机制假定为工具调用修复机制 | 未扩展 retry；避免未验证的复杂行为变更 | 参数错误会结束该 agent run，而非在同轮恢复 | 已知限制，Phase 2 决策项 |
| 外部 snapshot 获取不稳定 | evaluation repository snapshot / Git 网络 | case-011 最后一次验证在 `git fetch --depth 1` 获取 base SHA 时失败 | 不把外部失败解释为模型/提示/参数契约成功或失败 | 记录失败边界并停止重试，遵守单轮验证止损 | 阻止对 case-011 做决定性复验；也说明可复现实验依赖远端 Git 可用性 | 未解决的基础设施风险 |
| Risk Synthesizer 跨输入 evidence 误解 | Risk Synthesizer prompt | case-003 声称无法组合 EV-REQ-INPUT 和 EV-HUNK，其他 case 可成功 | 对比成功/失败输入；先判断 prompt 还是代码 | 明确来自 Requirement 和 Mapping 的 evidence 可独立选择并合用 | 若未修复，会人为减少 grounded focus，污染风险层结果 | 已局部修复和复验；不外推到其他指标 |
| Focus Recall@3 指标语义低估 | `metrics.py` 的词法代理 | case-008/011 的部分语义命中因措辞不同被计低 | 只披露局限性，不借文档任务偷偷改指标 | 报告和 ADR 写明 lexicographic proxy；Phase 2 才验证 embedding/LLM judge | 低分不能全部归咎系统遗漏，也不能被当作语义成功 | 未修复，且应保留历史词法口径用于可比性 |
| Requirement 理解过粗 | Requirement Interpreter | 能识别宽泛目标，却漏 bytes/print、custom equality 等细粒度验收语义 | 不通过临时 prompt 或放宽门槛掩盖；单列 Phase 2 能力建设 | error analysis 归类并写入路线图 | Requirement Recall 低的主要真实能力风险之一，向下游 mapping/focus 传导 | 未解决，明确不属于本轮 MVP 修复 |
| 质量检查环境漂移 | Python 环境 / Ruff | 全量测试可跑但 Ruff 模块缺失，出现“未运行”而非“通过” | 发现即处理：安装/定位 Ruff 后补跑，而不是带着未知继续 | Ruff 可运行，收尾按 pytest + Ruff 验证 | 没有 lint 结果时不能声称代码规范已验证 | 已处理；应把开发依赖安装纳入环境准备检查 |
| 报告文案硬编码 n=2 | evaluation runner / tests | 扩样后限制说明仍写死 2，测试也固化这个数字 | 将文案改为读取实际 sample size，测试验证一致性 | 动态生成 “Only N…” 文案并泛化断言 | 防止 D2/D3 扩样导致报告与实际样本量不一致 | 已修复 |

## 指标变化应如何解释

以下表格故意同时保留三个阶段。它避免把评分口径变化、重新生成导致的模型波动、以及工具接线变化混为一个“系统提升”。

| 阶段 | Diff-only：Requirement Recall / Mapping Precision / Focus Recall@3 / Evidence Validity | Requirement+Diff：Requirement Recall / Mapping Precision / Focus Recall@3 / Evidence Validity | 可作出的结论 |
|---|---|---|---|
| 原始 n=11 | 0.029 / 0.455 / 0.039 / 1.000 | 0.271 / 0.455 / 0.158 / 1.000 | 扩样后核心假设已不被支持；但 Mapping Precision 口径随后被证明有误 |
| Mapping Precision 口径修复后 | 0.029 / 0.506 / 0.039 / 1.000 | 0.271 / 0.547 / 0.158 / 1.000 | 仅说明原口径低估了 claim 的定位准确度，不说明模型变好 |
| `repo_root` 修复并重生成 22 session 后 | 0.023 / 0.544 / 0.029 / 1.000 | 0.324 / 0.557 / 0.139 / 1.000 | 会话重新生成带来数值变化；由于工具调用仍为 0，不能归因于 bounded tools |

三阶段下 `hypothesis_status` 均为 `not_supported`。n=11 是方向性证据，不是统计显著结论；Focus Recall@3 又是词法代理，不能被陈述为真实语义召回率。

## 过程复盘：做对了什么

### 1. 没有为结论挑数据或改阈值

扩样的目标是提高结论可信度，而不是使指标满足 Release Gate。数据源、SHA、License、Ground Truth 冻结、泄漏校验仍复用统一 validator；新样本带来的 Mapping Precision 下跌被保留并记录。这避免了最危险的评估偏差：用案例选择修饰产品结论。

### 2. 把“模型问题”前置为可证伪假设

error analysis 没有直接调整 prompt。它先用 case 级 Ground Truth、`requirement.json`、`mapping.json`、`risk.json` 和 trace，将问题分为错误 hunk、possible caller 过度信任、置信度压制、真实需求漏识别、下游传播或 Ground Truth 歧义。正是这种分层，才发现 Mapping Precision 和 repo_root 是评估/接线问题，而不是 Requirement/Change Mapper 的纯能力问题。

### 3. 每个独立 bug 都使用局部回归证据

Mapping Precision、repo_root、Risk Synthesizer evidence 组合、工具参数契约均先有失败测试或复现证据，再小范围修复。尤其是 repo_root 修复后没有立刻宣称工具有效，而是先重生成 session、检查 trace，得到零调用这一反直觉结果。

### 4. 对“已知未知”进行文档化，而不是用成功叙事覆盖

Focus 词法代理、工具零调用、参数重试范围、snapshot 获取失败和 Requirement Interpreter 的细粒度能力不足，都被写入报告、ADR 或 SPEC。此举让“当前不能证明什么”成为交付物的一部分，而不是口头备注。

### 5. 把外部模型调用视为需要显式授权的边界

真实 case 发送至 DeepSeek 前取得授权；base-SHA snapshot 仅作为只读工具上下文，不执行目标仓库代码。失败的 snapshot 获取也被归类为外部依赖问题，未被用来替代模型结论。

## 本轮暴露出的流程缺口

### 1. “可注册”不等于“可使用”，应形成三层验收

工具相关验收此前主要确认了：工具实现可调用、工具注册进 Agent、evaluation 能传入 repo root。实际还缺两层：模型是否在合适场景考虑工具，以及调用是否接受参数并返回可用观察。后续任何工具能力都应明确报告以下状态：

| 层级 | 必须的证据 | 当前 Change Mapper 工具状态 |
|---|---|---|
| 实现可用 | 直接工具测试以合法参数返回受限、只读结果 | 已满足 |
| 接线可用 | evaluation 的只读 snapshot 与 `repo_root` 可用 | 已满足 |
| 模型有效使用 | 真实 Agent trace 中 `call_tool` 参数 accepted 且工具返回有意义结果 | 未满足 |

在第三层满足前，不应进行或解读 no-tools vs bounded-tools 消融。

### 2. 修复后重跑的触发条件需要更严格

评分口径改变时，仅重算既有 session 是正确的；模型输入或执行环境改变时，重生成 session 才有意义。但“工具接线已修复”不足以自动授权大规模重跑——还需先有小范围 accepted trace，证明新基线真的与旧基线产生了处理差异。否则 22 次外部调用只会消耗成本，并增加随机波动而不增加可解释性。

### 3. 测试与静态检查应在环境准备阶段被当作依赖

“pytest 已通过但 Ruff 未运行”不是部分完成，而是质量状态未知。未来 runbook 应先验证 Python、项目 editable install、Ruff/pytest 版本和 API key/snapshot 网络可用性，再开始真实模型批量运行；否则问题会在成本更高的阶段出现。

### 4. trace 的字段与临时诊断脚本必须对齐

正式 `tool-trace.jsonl` 已有 `arguments` 等字段；曾经“无法复原 invalid_symbol 参数”的原因是临时诊断没有读取/打印已有字段，而非正式 pipeline 漏记录。临时脚本也应复用正式 trace schema 或显式读取完整字段，避免制造观察盲区。

## 对各 Agent/模块的责任边界复盘

| 对象 | 本轮表现 | 不应承担的责任 | 后续重点 |
|---|---|---|---|
| Requirement Interpreter | 宽泛需求识别可用，细粒度验收语义多次漏失 | 不负责读代码或决定最终风险 | Phase 2 建立精细验收语义数据集与人工基线 |
| Change Mapper | 能在 Requirement+Diff 下显著高于 Diff-only 的 Requirement Recall；工具取证决策和参数构造不稳定 | 不负责最终风险裁决或完整安全扫描 | 先证明一次有效工具闭环，再决定是否改进工具调用重试/策略 |
| Risk Synthesizer | 曾有跨输入 evidence 组合歧义，已局部修复 | 不应为上游遗漏独自背负 Focus Recall 低分 | 保持反证与 evidence 约束；不要把 Focus 词法低分全归因于该 Agent |
| Diff Selector / evidence | 选择的候选 hunk 是上下文供给，不是模型预测 | 不应因候选噪音被直接扣 Mapping Precision | 审计其他“提供的证据”与“claim 采信的证据”混淆风险 |
| ToolLoop / StructuredAction | 已建立动作循环、参数契约和具体 rejected trace | 不能被假定自动修复工具参数 | 若 Phase 2 继续，独立设计工具参数纠错回合并评估成本/稳定性 |
| Evaluation runner | 已能从 session 评分、动态样本量文案、创建只读 snapshot | 不应把未调用工具的 session 当成 bounded-tools 效果 | 对每次消融增加实际 tool trace 覆盖审计 |
| Dataset validator / Ground Truth | 扩样保持 provenance、SHA、License、泄漏校验与标注冻结原则 | 不保证 n=11 具有统计显著性 | 后续 D3 可在同一规则下扩至 20–30，保留类型分层 |
| 外部基础设施 | DeepSeek 调用可在授权后执行；远端 Git snapshot 可能失败 | 不应被解释成模型能力证据 | 为 Phase 2 设计 snapshot 预取/缓存和失败分类，不在当前 MVP 顺手扩展 |

## 明确不应得出的结论

- 不应说“Mapping Precision 从 0.455 提升到 0.557，模型因工具而变强”。其中前一部分变化来自评分口径，后一部分来自重生成；而且实际工具调用为 0。
- 不应说“工具已经验证有效”。当前只验证了工具实现和 evaluation 接线；没有有效的模型驱动调用 trace。
- 不应说“Focus Recall@3 很低，因此 Risk Synthesizer 很差”。它包含上游错误传播和词法低估两种成分。
- 不应说“22/22 session 成功，因此系统满足 Release Gate”。session 成功、保守降级和指标是否过 Gate 是不同维度。
- 不应说“n=11 证明了统计显著的失败/成功”。它只加强了方向性判断。
- 不应因 case-011 的 snapshot 获取失败，推断参数契约或 prompt 成功/失败。

## 下一阶段的有序入口

本轮收尾后，不应继续在同一条工具 prompt 线上反复微调。Phase 2 的优先顺序应为：

1. 先在受控小样本中获得至少一条 accepted、有效、可审计的 Change Mapper tool trace；必要时单独设计工具参数纠错回合，并以成本、成功率和错误恢复测试验证。
2. 只有第一步达成后，才授权重生成 11 cases × 2 modes 的 22 组 session，再执行 D4 的 no-tools vs bounded-tools 消融；报告工具调用覆盖率以及指标差异。
3. 建立 Requirement Interpreter 的细粒度验收语义集与人工复核基线，优先解决 bytes/print、custom equality 等真实遗漏。
4. 在人工基线、rubric/阈值和一致性检查准备完毕后，引入 Focus 的语义评估，并与现有词法指标并列报告过渡期结果。
5. 若要扩展到 D3，继续使用同一 manifest/validator/标注冻结规范；将样本量提升视为证据改进，而不是指标优化手段。

## 可复核证据索引

| 主题 | 主要证据 |
|---|---|
| n=11 指标、三阶段对比和词法指标限制 | `docs/evaluation-report.md` |
| case 级差异、H1/H2/H3 审核包 | `docs/error-analysis-2026-08-09.md` |
| 评估纠偏、D4 边界和工具排查完整链路 | `docs/architecture-decisions.md` ADR-006、ADR-007 |
| 现行边界与已知限制 | `SPEC.md` 第 9、11、13 节 |
| 数据集扩样与评估纠偏提交 | `47c1e39`、`4e77681`、`b49d8cf`、`a2f20eb` |
| 推理和工具引导提交 | `fc4e34b`、`cb3e5e7`、`5cb3713`、`6788e43`、`1086c03` |
| 本轮文档收尾提交 | `bd77345`、`2f2f8b0`、`998e08a`、`6d9a777` |

## 复盘结语

本轮最有价值的结果是把“架构看起来合理”变成了一组可被推翻、被修正、也被保留限制的工程事实：更大的样本没有支持核心假设；评分口径曾经错误；工具接线曾经失效；接线修复后模型又没有稳定使用工具；即使开始选择工具，参数契约仍可能阻断调用。每一步都没有把不利结果隐藏成成功叙事。

这使当前 MVP 的负面结论更可信，也为下一阶段留下了清晰、可验证且成本受控的入口。
