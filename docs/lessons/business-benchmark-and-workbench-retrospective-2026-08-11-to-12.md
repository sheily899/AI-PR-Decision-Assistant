# 2026-08-11 至 2026-08-12：业务语义 Benchmark、实验边界与本地工作台复盘

## 目的与范围

本文承接 [evaluation-and-tooling-correction-retrospective-2026-08-08-to-10.md](evaluation-and-tooling-correction-retrospective-2026-08-08-to-10.md)，复盘后续尚未集中归档的工作：业务语义 Benchmark、工具参数自纠正闭环、Requirement Interpreter 的 ISO 实验、独立代码语义通道、Local Review Workbench、Public Replay 与结果可读性。

它不把 commit 数量当作进度，也不把一次模型运行的分数变化当成能力提升。每项均区分：问题在哪一层、用户提出的解决思路、实际处理、处理后出现的新问题、对产品结论的影响，以及当前应采取的下一步。

## 一页结论

本轮完成了两件不同性质的工作：

1. **把“需求输入是否真的有业务语义”从假设变为可审计事实。** 原 n=11 开源维护型数据几乎都只是 L2 PR 描述，不能支撑“正式需求文档优于 Diff”的强主张。新增的业务语义轨道冻结为 23 个 case（L1=12、L2=11），并逐条记录来源、URL、SHA、License 与 Ground Truth 冻结纪律。它证明真实 L1/L2 文本能显著帮助需求点识别，但还没有证明规则能更准确映射到代码。
2. **把 MVP 从“可评估的 Agent pipeline”推进到“可体验的本地审阅工作台”。** 用户可以输入 PR 信息、Diff、需求来源和只读仓库路径，查看审阅结果并下载 Brief；但本地服务重启后，内存中的任务索引会清空，旧 URL 会返回 404。这是历史任务恢复功能缺失，不是 Session 丢失。

最重要的克制结论：当前产品可以诚实地展示为“用需求与证据帮助人工 Review 的本地工作台”，不能展示为“已证明工具调用或代码语义实验带来整体指标增益”的系统。

## 全景复盘表

| 问题 / 目标 | 出现位置 | 用户推动的解决方案 | 实际处理 | 后续发现 | 产品 / 评估影响 | 当前状态 |
|---|---|---|---|---|---|---|
| 原 n=11 的“需求”来源不明，可能被误写成 L1 | `datasets/showcase`、manifest、报告措辞 | 逐 case 审计 requirement 文本，区分原始 PR 描述、人工改写与独立正式来源 | 形成 `requirement-input-audit.md`；确认原轨道是 L2/L3，不是可证明的 L1 | “Requirement+Diff”原先只能解释为“更完整的需求描述文本 vs Diff”，不能解释为“正式需求文档 vs Diff” | 防止过强产品主张 | 已纠正并写入报告与 SPEC |
| L1 输入无法被验证其真实来源 | `evaluation/dataset.py`、统一 validator | 给 RequirementInput 增加 `source_type`、`source_url`；L1 必须可审计 | 复用 Task 9 的统一 validator；L1 检查来源类型、公开 URL、冻结前标注与来源一致性记录 | “有 Issue 链接”不等于文本已逐字核验；未读正文的候选必须降为 L2 | 数据集声明从口头判断变为可执行契约 | 已实现；成为业务轨道入库门槛 |
| 原数据偏向 Click 等维护型库，缺少权限、状态、折扣、数据完整性等业务规则 | Benchmark 代表性 | 分仓库搜索真实公开 PR；每仓库最多 1–2 个；优先有 Issue/design 来源 | 建立独立 `datasets/business-semantics/`；最终冻结 23 case，L1=12、L2=11 | 外部正式业务来源在开源生态稀缺；开放 PR 的 SHA 会变，入库前必须重新核验状态与 SHA | 产品定位首次有“业务规则 PR”证据轨道；但不能与维护型轨道混合出总分 | 已冻结；按计划不再继续扩样 |
| L1/L2 运行等级与数据集声明可能混淆 | Context Resolver、evaluation session | 不复用 manifest 预设等级；每次运行记录真实 input_level | Diff-only 统一按 L3，Requirement+Diff 按实际 L1/L2；同步修正历史 L3 标注 | 旧报告曾把“只有代码”误标为 L2，导致基线解释错误 | 确保消融比较的是实际输入，而非数据集标签 | 已修复并重跑相关报告 |
| 业务语义中高 Requirement Recall 容易被误解为整体 Review 能力强 | `business-semantics-evaluation-report.md` | L1、L2、Diff-only 分层，不合成一个总数字；保留全部 degradation | L1 Requirement Recall 0.773、L2 0.727；但 Mapping Precision 分别 0.303、0.420，低于维护型轨道 0.662 | 模型能复述/提取规则，不等于能把规则定位到实现位置 | 产品价值应表述为“需求理解增益”，而不是“端到端规则覆盖已可靠” | 已报告；是当前能力边界 |
| 工具参数错误只会失败，模型拿不到可执行反馈 | ToolLoop、Change Mapper 工具契约 | “把字条递回去”：具体错误作为观察结果；独立一次重试预算；失败不占成功调用额度 | 增加 `ToolArgumentContract`、具体错误、`tool_argument_repairs`、`tool_preflight_rejections`；先验证再调用 handler | 初次只解决格式错误；格式正确但编造 symbol 仍会浪费调用 | 工具失败由不可诊断降级变为可审计、可恢复的循环 | 已实现；机制已由受控 live trace 验证 |
| `find_callers` 可被格式合法但无关的 symbol 触发 | Change Mapper 执行前边界 | 在真正调用前，用模型已选 Diff evidence 做确定性核对 | symbol 未出现在 selected hunk 时返回明确 `tool_result(status=rejected)`，不消耗实际 tool call | StructuredAction 尚无“本 action 对应哪个 evidence”的细粒度字段，只能在所有 selected hunks 内核对 | 降低无效 AST 扫描与 token 浪费；不证明调用一定相关 | 已实现，仍有精度边界 |
| “工具修复”是否已能产生真实有效 trace 不明确 | Change Mapper、DeepSeek 运行、工具 trace | 受控验证合成路径安全 fixture 与 case-011，不再只看代码单测 | 观察到 rejected → 反馈 → 下一轮决策；合成 case 取得 accepted `check_control_nearby`，业务语义 session 共 9 次 accepted 调用（nearby 8、callers 1） | 模型未必会在下一轮修正同一工具参数，也可能合理改用另一路或 final；应以 trace 而非 reason 文案判断 | 可以证明工具机制可被使用；尚无 no-tools 对照，不能证明指标增益 | 机制通过；效果未验证 |
| ISO 25010 第二遍看似能补 Recall，但可能混入无依据推断 | Requirement Interpreter | 先用两遍结构做 3–5 个已知遗漏 case 的局部验证，不降低 confidence 阈值 | 作为 opt-in 实验实现；第二遍必须标 inferred、保留理由与依据 | 局部验证未补回目标细粒度语义；且出现“基于 Diff 摘要推断、却只能引用需求证据”的证据契约缺口 | 若默认启用会制造不可审计的表面 Recall 改善 | 已止损：默认关闭，不重跑 n=11/n=23 |
| Requirement Interpreter 的细粒度语义仍漏识别 | Requirement Interpreter、上游输入 | 记录 bytes/print、custom equality、suppression 等遗漏，不用低置信度门槛掩盖 | 将其归入 Phase 2 核心能力问题；不在本轮继续堆 prompt | ISO 清单不适合替代具体代码/领域理解；少量 few-shot 也尚无可信增益 | 下游 Mapping 与 Risk 会继承“问题没被提出”的上游缺口 | 未解决；优先于泛化 prompt 调整 |
| 代码派生约束可能污染 Risk，且没有独立语义正确性证明 | `CodeSemanticReconciler`、Risk 输入 | 先独立 artifact 与 feature flag，再冻结盲标；不直接接入 Risk | 仅消费 Mapper 实际引用的 `EV-HUNK-*`；输出 `code-semantics.json` 与可选 API 字段；冻结 n=11 语义标签 | 11/11 生成 30 条候选，evidence-aligned 20/30；case-009 证明“同一 hunk 不等于同一语义”，case-004 无输出 | 接入 Risk 会混合约束质量、消费策略与远程重采样，n=11 无法归因 | 默认关闭、不进 Risk、不进用户结果页 |
| two-channel few-shot 没有完整成对实验，却容易产生“有一点提升”的叙事 | Phase 2 实验与报告 | 预注册局部 A/B、设置扩展门槛与止损条件 | 仅 case-008 完成完整配对；其 Recall 0.453→0.559、Precision 0.284→0.340 | 单一远程抽样无法分离需求输入、第二通道和采样噪音；其他 arm 缺失或 degraded | 不可据此重跑全量或宣称细粒度代码语义能力提升 | 已正式收尾；保留实验，不继续迭代 |
| 结果页呈现了 JSON/trace/实验内容与英文内部术语 | Local Workbench、`ReviewDetail`、Brief | 结果应像审阅工作台，不像 Agent 调试台；固定信息中文、隐藏无助判断的内部字段 | 先后隐藏 processing record、实验性 code constraints、`FOCUS-*`、内部 gate 枚举和不适用安全标签；Brief 固定为四章 | 历史模型已经生成的英文 claim 不能安全地在展示层自动翻译，否则会引入不可审计语义变体 | 提升可读性但不改变结构化审计源；新任务要求 Agent 直接输出中文 | 已解决；历史文本保留原文 |
| Public Replay 初始案例偏维护型，难体现业务定位 | `web/src/replayData.ts`、Public Replay | 用已冻结的业务语义 case 替换 showcase | 以 Saleor 促销规则与折扣计算案例作为公开回放；保持纯静态、无 API/模型/本地仓库读取 | Replay 展示的是预计算产品体验，不是在线能力或实时评估 | Demo 与产品定位一致，且不暴露用户数据 | 已实现 |
| 表单刷新后草稿丢失 | React 工作台 | 保存用户正在编辑的信息，但绝不保存 Key/授权或分析产物 | localStorage 仅保存标题、描述、来源、Diff、可选仓库路径；成功创建任务后清除 | 浏览器草稿恢复不等于服务器任务恢复 | 降低输入丢失成本，不扩大数据外泄面 | 已实现 |
| 本地服务器重启后旧 Review URL 返回 404 | `ReviewTaskService` 的内存任务索引 | 当前只诊断，不假装是数据丢失 | 证实完整 Session 仍在 `storage/sessions/{id}`，但 `ReviewTaskService` 启动时未扫描、重建 `_tasks` / `_artifacts` / brief 路径 | “本地历史记录”页面与可重启体验的规格存在缺口；浏览器缓存不能修复 | 用户无法从旧链接继续查看结果；并不影响已下载 Brief 或 Session 文件 | 未解决；应作为独立恢复功能，不与当前 UI 修复混做 |
| 用户环境中 pnpm 配置与预期不兼容 | 前端开发环境 | 先定位命令与 pnpm 配置，不把启动失败归咎前端代码 | 修复 `onlyBuiltDependencies` 配置写法，使用适配当前 pnpm 的运行方式 | Node/pnpm 全局环境仍是本地前置条件，不能由项目代码完全消除 | 影响本地体验启动，不影响已构建静态 Replay | 已缓解；README/runbook 应持续明确版本与命令 |

## 指标与产品主张：哪些话现在可以说，哪些不能说

| 可以有证据支持的陈述 | 不应作出的陈述 | 原因 |
|---|---|---|
| 当作者提供经核验的 L1 Issue 或 L2 PR 描述时，Requirement Interpreter 的需求点识别较 Diff-only 显著提高（业务轨道为方向性证据）。 | “系统已可靠完成企业业务规则到代码的端到端审查。” | L1/L2 的 Mapping Precision 没有同步提升，业务 L1 映射还低于外部参照区间下限。 |
| `check_control_nearby` / `find_callers` 的接线、参数契约、预检查和受控自纠正机制可以产生 accepted trace。 | “bounded-tools 已被证明提高 Mapping Precision 或 Focus Recall。” | 尚未有固定 seed、同批 no-tools 对照及足够样本的效果实验。 |
| Evidence Validity 保持 1.000，输出的代码证据可定位。 | “证据锚定就代表推断语义正确。” | case-009 已表明同一 hunk 可以被生成无关约束；evidence-aligned 是代理指标。 |
| Local Workbench 提供本地输入、明确远程授权、结构化 Session 与可下载 Brief。 | “服务重启后本地历史任务可以从列表或 URL 无缝恢复。” | 当前任务状态仅存在进程内存，重启后详情路由找不到 ID。 |
| 结果页以中文呈现可读的固定语义，隐藏内部实现状态。 | “所有历史结果已经被可靠翻译为中文。” | 为保护审计语义，旧模型生成的英文业务句子保留原文；只有新运行直接要求中文。 |

## 因果链：为什么“高 Requirement Recall”还不足以证明产品成功

```text
正式 / 详细需求文本
        │
        ▼
Requirement Interpreter：更容易抽取显式规则
        │  （业务 L1/L2 Recall 高）
        ▼
Change Mapper：需要将每条规则落到正确实现与影响范围
        │  （当前业务 Mapping Precision 较弱）
        ▼
Risk Synthesizer：只能基于上游需求与映射排序人工问题
        │
        ▼
Reviewer：核实问题，而不是接受系统结论
```

因此本轮最重要的产品洞察是：**需求文本是必要的输入增益，但不是端到端质量保证。** 当前最值得投入的能力瓶颈是“精细验收语义的理解与规则—实现映射”，而不是继续扩数据集、继续调整 Release Gate，或把未验证的代码语义实验直接接入 Risk。

## 用户决策中最有价值的部分

1. **要求先审计再宣称 L1。** 这阻止了把人工整理后的 PR 描述误包装为正式需求文档，直接提升了研究结论的可信度。
2. **要求每一步保留失败 case 与停止条件。** ISO、代码语义、工具自纠正都没有因“可能有用”而被直接全量化；这是控制远程模型成本与假阳性叙事的关键。
3. **要求把测试、Ruff、commit 作为每个小任务的收尾。** 它把“看上去可以”变成可回退检查点，也让数据集入库与后续模型运行可以分开定位问题。
4. **坚持把用户界面与内部 Agent 产物分层。** Reviewer 需要的是需求、代码位置、待确认问题和限制；trace、枚举、实验推断仍保存，但不干扰决策面。

## 下一步建议（按依赖顺序）

1. **先实现本地历史任务恢复。** 启动时扫描 `storage/sessions` 中完整 artifact，重建只读历史条目与 Detail/Brief 路径；不重新调用模型、不重新解析用户输入。它是当前“可体验工作台”最直接的可靠性缺口。
2. **再决定是否进行 bounded-tools 效果消融。** 机制层面已能产生 accepted trace，但正式实验需固定 Provider/版本、尽可能固定 seed 或重复采样，并预先定义 no-tools 对照与样本量；否则无法把波动归因给工具。
3. **把 Requirement Interpreter 的细粒度理解作为 Phase 2 的独立研究问题。** 先重构目标标签或引入经过验证的语义 judge，再测试 few-shot、领域示例或新模型；不以降低 confidence 门槛制造 Recall。
4. **保持代码派生约束实验关闭。** 只有在先验证“约束语义正确性”且获得完整配对效果证据后，才讨论让 Risk 消费它；当前接入只会污染排序并破坏因果解释。

## 最终状态盘点

- **已可交付：** 本地三 Agent 审阅链路、明确远程授权、可审计 Session、业务语义 L1/L2 Benchmark、分层评估报告、预计算 Public Replay、中文优先的 Reviewer 结果与 Brief。
- **已验证但尚未证明效果：** Change Mapper 的只读工具机制、参数自纠正与 accepted tool trace。
- **已止损的实验：** ISO 25010 默认补全、CodeSemanticReconciler 接入 Risk、two-channel few-shot 扩展。
- **明确待办：** 重启后的历史任务恢复；精细需求语义理解；语义化 Focus 指标；工具效果的严格 no-tools vs bounded-tools 消融。

这份盘点的意图不是把未完成项包装成路线图亮点，而是让下一位开发者或 Agent 清楚知道：哪些结论已经有数据、哪些只证明了机制、哪些应停止投入，避免重复经历同一轮“看似有提升、实则不能归因”的问题。
