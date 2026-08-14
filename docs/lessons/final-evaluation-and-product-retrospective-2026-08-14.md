# 最终评估与产品收束复盘

日期：2026-08-14

范围：本复盘覆盖此前未完整沉淀的最后一段工作：业务语义 Benchmark、原子 GT、Strict E2E Trace Coverage、Focus Quality 校准、前端展示收敛和最终 KPI 整理。它不重复已经在早期 lessons 中完整复盘过的 repo_root、Mapping Precision 口径、ToolLoop 参数自纠正等细节，除非这些问题在最终评估中再次产生影响。

## 一句话总结

这轮最大的收获不是“把指标做漂亮”，而是把产品能证明什么、不能证明什么切开了：ReviewLens 当前最有说服力的能力是 **Requirement+Diff 能把作者需求、代码证据和审阅问题组织成可审计链路**；尚未证明的是真实用户效率提升、工具调用增益和自动 Judge 可替代人工质量评估。

## 关键问题—解决—新问题复盘

| 阶段 | 出现的问题 | 所在模块 / Agent | 你的解决方案 / 决策 | 又遇到的问题 | 最终处理 | 影响 |
|---|---|---|---|---|---|---|
| 数据定位 | 原 n=11 维护型 Benchmark 基本都是 L2/PR 描述，不能支撑“正式需求文档 L1 优于 Diff-only”的强主张 | Dataset / Evaluation | 新建 `datasets/business-semantics/`，按 source_type/source_url/source_content_verified 区分 L1/L2 | 公开开源项目中真正独立、可核验的业务需求来源稀缺 | 最终扩到 n=23：L1=12，L2=11 | 产品定位从“开源维护型 PR”转向更贴近业务规则的 PR 审查 |
| GT 粒度 | 每个 case 一条聚合 requirement 会掩盖多个独立业务义务 | Dataset / Validator | 引入 atomic GT obligation；只有可独立成立、独立违反、独立验收才拆分 | 拆太细会变成枚举 HTTP method/角色/字段，拆太粗会高估 Coverage | 两阶段隔离审核，冻结 32 条 atomic obligations | Strict E2E 分母更可信，避免“一条命中覆盖全部” |
| Trace Coverage | 分阶段指标好看，但不能证明完整链路闭合 | Evaluation Layer | 设计五维盲审：Requirement Match、Mapping Relevance、Mapping Evidence Sufficiency、Focus Quality、Focus Grounding；程序聚合 Strict E2E | 第一次正式 AI blind 裁决给出 L2 13/13，非常敏感 | 对 L2 13 条全量人工复核，修正为 10/13 | 最终 KPI 更诚实：Requirement+Diff 23/32 = 0.719 |
| Diff-only 分级 | Diff-only 曾被 source_input_level 混淆为 L2 | Evaluation sessions / Trace package | 明确 runtime input_level：Diff-only 始终 L3；source_input_level 只记录原始 case 来源 | 盲包构造一度把 case 原需求文本塞给 Diff-only | 修复为读取 session 实际 `input/requirement.md`，并加测试 | 避免 Diff-only 评估偷看到需求，baseline 才成立 |
| L2 13/13 反常 | AI blind adjudicator 把方向相关 evidence 判为足够支持 | Blind adjudication / Evaluation | 13 条 L2 obligation 全量人工复核 | 发现 case-017、019、021 三条应降级 | 新增 `human-review-l2-overrides.json`，报告改为 10/13 | 证明评估系统能拒绝过度漂亮数字 |
| Mapping / Focus 证据不足 | 有些 mapping 引用 release note、changeset、import/test setup；focus 虽合理但证据支撑不足 | Change Mapper / Risk Synthesizer | 先记录优化方向，不在当前阶段改产品 | 若立即改 Agent，会污染最终评估收束 | 写入最终 KPI 结果的 future direction | 明确下一阶段改进点：evidence sufficiency gate |
| Focus Quality 自动化 | LLM Judge 与 owner labels 一致性不足 | Evaluation / LLM-as-Judge | 用 30 条真实 Focus 做 owner calibration，再跑固定 Judge | κ 只有 0.295，说明 Judge 仍会接受证据冲突或拒绝合理问题 | Focus Quality 自动 Judge 降级为诊断，不进最终 KPI | 避免把自动评分包装成“Reviewer Study” |
| CodeDerivedConstraint | 独立模块能产出候选，但未证明能改善 Risk | CodeSemanticReconciler | 保留为实验 artifact，不接入 Risk | evidence-covered 不等于语义正确；接入 Risk 会混入变量 | 不作为最终 KPI，只作为 Phase 2 方向 | 产品结果页不再展示该模块，避免误导用户 |
| ISO 25010 / few-shot | 想提升 Requirement Recall，但局部实验没有稳定增益 | Requirement Interpreter | 停止全量推广，先拆清 Explicit vs Semantic | 第二遍补全有证据契约问题，few-shot A/B 不能可靠归因 | 不纳入最终证明 | 保护主链路稳定，不用临时 prompt 追数字 |
| README / 对外展示 | README 出现乱码且旧 n=11 表述过期 | Documentation | 重写 README，聚焦当前产品、运行方式、最终可证明指标 | SPEC 和部分 ADR 也有旧编码问题，但整份修复风险大 | README 立即修；SPEC 编码清理留作单独任务 | 对外展示恢复可读，面试材料更稳定 |

## 模块级影响

| 模块 | 当前状态 | 还存在的边界 |
|---|---|---|
| Requirement Interpreter | 在业务语义 n=23 上，Requirement+Diff Explicit Recall = 0.751 | 不证明能从 Diff 自动发现未写明代码语义约束 |
| Change Mapper | 能产出 requirement → evidence 的结构化 mapping；工具机制已具备可审计 trace | Support-aware mapping 仍需更严格地区分 implementation/test/doc/changelog/import evidence |
| Risk Synthesizer | 能生成 reviewer-facing focus，并在 Requirement+Diff 中闭合 23/32 条严格链路 | Top Focus 覆盖多义务 case 不稳定；Focus Grounding 有时接受不充分证据 |
| ToolLoop / Tools | 参数 schema、自纠正、只读 snapshot 和 accepted trace 机制已建立 | 尚未完成 no-tools vs bounded-tools 的指标增益证明 |
| Evaluation Layer | 已从单一二元 hypothesis_status 转向 Explicit Recall + Strict E2E + 人工校准分层 | 自动 Judge 和部分 AI blind 结果不能单独作为最终 KPI |
| Frontend / Brief | 本地 Workbench 与 replay 采用浅色中文可读展示，隐藏内部调试噪音 | 历史 session 的英文 claim 不做不可审计机器翻译；新任务要求 Agent 直接中文输出 |

## 最终可展示数据

| 能力 | 结果 | 证明强度 |
|---|---:|---|
| 显式业务需求提取，Requirement+Diff，n=23 | 0.751 | 强方向性证据 |
| L1 正式需求来源提取 | 0.773 | 当前最能支撑“正式需求文档有帮助”的证据 |
| L2 PR 描述提取 | 0.727 | 证明详细 PR 描述也有效，但不是正式文档证据 |
| Requirement+Diff Strict E2E Trace Coverage | 23/32 = 0.719 | 最贴近产品价值的链路指标 |
| L2 Strict E2E，经人工复核 | 10/13 = 0.769 | 修正 AI blind 过宽后的可信结果 |
| Diff-only L3 Strict E2E | 0/32 = 0.000 | 有效 baseline，说明没有作者需求时严格链路无法闭合 |
| Focus Quality 自动 Judge | κ = 0.295 | 只能诊断，不可展示为产品 KPI |

## 面试表达建议

可以说：

> 我没有只用一个“模型打分”来证明产品，而是把 PR Review 拆成需求理解、代码映射、审阅问题生成和证据闭环。最终在 23 个业务语义 PR、32 条原子业务义务上，Requirement+Diff 闭合了 23 条 Strict E2E trace；Diff-only baseline 为 0。这说明产品真正的价值不是替代 Reviewer，而是把需求和代码证据组织成可复核的审阅决策链。

不要说：

- “系统已经证明能减少 30% Review 时间”；
- “工具调用已经证明提升 Mapping”；
- “Focus Quality 自动 Judge 已经可用作正式 KPI”；
- “L2 全部 100% 通过”；
- “CodeDerivedConstraint 已改善 Risk”。

## 后续优化方向（只记录，不在当前阶段实施）

1. 为 Change Mapper / Risk Synthesizer 增加 evidence sufficiency gate。
2. 显式区分 implementation、test、doc、changelog、import/setup evidence。
3. Top Review Focus 必须引用能支撑具体 reviewer question 的 evidence；release note / changeset 只能作为背景，不能单独支撑实现 mapping。
4. 若未来继续做工具消融，必须基于 accepted tool trace 和稳定重跑 session，而不是工具调用次数。
5. 若未来继续做 Focus Quality 自动化，必须先提升与人工标签的一致性，否则继续作为诊断。

