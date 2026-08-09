# Task 10 核心消融报告

> This is a deterministic offline proxy computed from real Agent Session outputs; it is not a real Reviewer timing experiment.

| Case | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---|---:|---:|---:|---:|
| case-001 | Diff-only | 0.000 | 1.000 | 0.174 | 1.000 |
| case-001 | Requirement+Diff | 0.182 | 1.000 | 0.000 | 1.000 |
| case-002 | Diff-only | 0.000 | 1.000 | 0.143 | 1.000 |
| case-002 | Requirement+Diff | 0.154 | 1.000 | 0.214 | 1.000 |
| case-003 | Diff-only | 0.000 | 1.000 | 0.000 | 1.000 |
| case-003 | Requirement+Diff | 0.353 | 0.250 | 0.118 | 1.000 |
| case-004 | Diff-only | 0.000 | 0.333 | 0.000 | 1.000 |
| case-004 | Requirement+Diff | 0.538 | 0.333 | 0.143 | 1.000 |
| case-005 | Diff-only | 0.059 | 1.000 | 0.000 | 1.000 |
| case-005 | Requirement+Diff | 0.118 | 1.000 | 0.176 | 1.000 |
| case-006 | Diff-only | 0.067 | 0.000 | 0.000 | 1.000 |
| case-006 | Requirement+Diff | 0.533 | 0.333 | 0.214 | 1.000 |
| case-007 | Diff-only | 0.000 | 0.500 | 0.000 | 1.000 |
| case-007 | Requirement+Diff | 0.375 | 1.000 | 0.158 | 1.000 |
| case-008 | Diff-only | 0.000 | 0.000 | 0.000 | 1.000 |
| case-008 | Requirement+Diff | 0.333 | 0.143 | 0.250 | 1.000 |
| case-009 | Diff-only | 0.125 | 0.500 | 0.000 | 1.000 |
| case-009 | Requirement+Diff | 0.250 | 0.333 | 0.143 | 1.000 |
| case-010 | Diff-only | 0.000 | 0.250 | 0.000 | 1.000 |
| case-010 | Requirement+Diff | 0.357 | 0.333 | 0.062 | 1.000 |
| case-011 | Diff-only | 0.000 | 0.400 | 0.000 | 1.000 |
| case-011 | Requirement+Diff | 0.368 | 0.400 | 0.053 | 1.000 |

## 聚合指标

| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | Schema Failure Rate |
|---|---:|---:|---:|---:|---:|
| Diff-only | 0.023 | 0.544 | 0.029 | 1.000 | 0.068 |
| Requirement+Diff | 0.324 | 0.557 | 0.139 | 1.000 | 0.000 |

## 证据审计

- case-001 / Diff-only: 8/8 条 Diff 路径与行号证据有效。
- case-001 / Requirement+Diff: 8/8 条 Diff 路径与行号证据有效。
- case-002 / Diff-only: 2/2 条 Diff 路径与行号证据有效。
- case-002 / Requirement+Diff: 2/2 条 Diff 路径与行号证据有效。
- case-003 / Diff-only: 10/10 条 Diff 路径与行号证据有效。
- case-003 / Requirement+Diff: 10/10 条 Diff 路径与行号证据有效。
- case-004 / Diff-only: 5/5 条 Diff 路径与行号证据有效。
- case-004 / Requirement+Diff: 5/5 条 Diff 路径与行号证据有效。
- case-005 / Diff-only: 3/3 条 Diff 路径与行号证据有效。
- case-005 / Requirement+Diff: 3/3 条 Diff 路径与行号证据有效。
- case-006 / Diff-only: 5/5 条 Diff 路径与行号证据有效。
- case-006 / Requirement+Diff: 5/5 条 Diff 路径与行号证据有效。
- case-007 / Diff-only: 4/4 条 Diff 路径与行号证据有效。
- case-007 / Requirement+Diff: 4/4 条 Diff 路径与行号证据有效。
- case-008 / Diff-only: 19/19 条 Diff 路径与行号证据有效。
- case-008 / Requirement+Diff: 19/19 条 Diff 路径与行号证据有效。
- case-009 / Diff-only: 6/6 条 Diff 路径与行号证据有效。
- case-009 / Requirement+Diff: 6/6 条 Diff 路径与行号证据有效。
- case-010 / Diff-only: 7/7 条 Diff 路径与行号证据有效。
- case-010 / Requirement+Diff: 7/7 条 Diff 路径与行号证据有效。
- case-011 / Diff-only: 6/6 条 Diff 路径与行号证据有效。
- case-011 / Requirement+Diff: 6/6 条 Diff 路径与行号证据有效。

核心假设代理判断：**not_supported**。

成功运行：22/22。
Pipeline 保守降级：case-001:requirement_diff, case-003:diff_only, case-004:diff_only, case-005:diff_only, case-006:diff_only, case-007:diff_only, case-009:diff_only, case-010:diff_only。
评估未过 Release Gate：case-001:diff_only, case-001:requirement_diff, case-002:diff_only, case-002:requirement_diff, case-003:diff_only, case-003:requirement_diff, case-004:diff_only, case-004:requirement_diff, case-005:diff_only, case-005:requirement_diff, case-006:diff_only, case-006:requirement_diff, case-007:diff_only, case-007:requirement_diff, case-008:diff_only, case-008:requirement_diff, case-009:diff_only, case-009:requirement_diff, case-010:diff_only, case-010:requirement_diff, case-011:diff_only, case-011:requirement_diff。
失败运行：无。
Pipeline 保守降级表示低置信度或反证失败的候选被移出 Top Review Focus，体现“宁可少说、不乱说”；它不同于运行失败，也不同于评估指标未过门槛。

## 样本量限制

- Only 11 public cases; results are directional, not statistically significant.
- Scores are deterministic lexical proxies over real Agent Session outputs.
- Provider token counts, monetary cost, and end-to-end latency are not captured yet.
- No real Reviewer timing experiment was performed.

这些代理结果不能替代真实 Reviewer 时间实验，也不能证明节省 30% 时间。

## 指标局限性

`Focus Recall@3` 当前是词法匹配代理指标：它依据关键词和字符串重合度判断系统
Reviewer Focus 是否命中 Ground Truth，不具备语义等价判断能力。因此，低分既可能表示
系统遗漏了目标关注点，也可能只是系统使用了不同措辞；该指标不应被直接解释为 Reviewer
Focus 的语义召回率。

- case-008 的 Ground Truth 要求核对移除 Colorama 初始化和依赖钩子后，受支持的 Windows
  terminal 是否仍保持 styled output 与 stream behavior；系统问题则询问仅依赖 Windows
  ANSI support 是否会破坏 styled output。两者关注同一兼容性风险，但措辞不同，词法匹配
  只能计入部分命中。
- case-011 的 Ground Truth 要求检查 encoded 或 platform-specific traversal；系统问题明确
  询问 encoded traversal（如 `..%2f..%2f`）能否在 resolution 前被拒绝。这一维度语义命中，
  但词法重合有限；同时系统确实遗漏了 Ground Truth 中“合法 sandbox 内 symlink 不应被
  阻断”的另一维度，说明该 case 同时包含真实遗漏与词法低估，不能把低分全部归因于模型，
  也不能把语义部分命中表述为完整命中。

在 Phase 2 引入并验证语义相似度评估前，本报告继续保留现有确定性分数以保证历史可比性，
但将其限定为方向性词法代理，不据此单独判断 Focus 的真实语义质量。

## 修复前后三阶段对比

2026-08-10 按 manifest 的公开仓库与 base SHA 为每个 case 创建临时只读 snapshot，并重新生成全部 22 组 DeepSeek V4 Pro Session。Snapshot 仅供只读 callers/control 工具读取，不执行目标代码，单个 case 的两种模式结束后立即清理。下表区分评分口径修正和 Session 重生成，避免把测量变化、模型重跑波动和工具效果混为一谈。

| 阶段 | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | hypothesis_status |
|---|---|---:|---:|---:|---:|---|
| 原始版本 | Diff-only | 0.029 | 0.455 | 0.039 | 1.000 | `not_supported` |
| 原始版本 | Requirement+Diff | 0.271 | 0.455 | 0.158 | 1.000 | `not_supported` |
| Mapping Precision 口径修复后 | Diff-only | 0.029 | 0.506 | 0.039 | 1.000 | `not_supported` |
| Mapping Precision 口径修复后 | Requirement+Diff | 0.271 | 0.547 | 0.158 | 1.000 | `not_supported` |
| repo_root 修复并重新生成 22 组 Session 后 | Diff-only | 0.023 | 0.544 | 0.029 | 1.000 | `not_supported` |
| repo_root 修复并重新生成 22 组 Session 后 | Requirement+Diff | 0.324 | 0.557 | 0.139 | 1.000 | `not_supported` |

- 最终 22/22 Session 成功，`failed_cases=[]`；8 组包含低置信度或反证失败候选，作为 Pipeline 保守降级保留。
- 首轮生成在 `case-009:diff_only` 的 Risk Agent 降级处停止；恢复运行时 `case-011:requirement_diff` 首次也发生 Risk Agent 降级。两组均在不修改 Prompt、Schema 或 Risk 逻辑的独立重试后成功。最终报告只评分完整 Session，但生成重试事实在此保留。
- 22 组最终 Session 的 `tool_calls` 总数为 0。Change Mapper 工具已经注册且受控真实 case 验证证明 `check_control_nearby` 可产生 accepted trace 与 `repo_tool` evidence，但本轮模型没有请求 callers/control 工具。
- 因为所有 Agent 都被完整重新调用，而实际工具调用为 0，旧→新指标变化包含模型重跑波动，不能归因于 repo-root 或工具增量价值。
- Mapping Precision 口径修复使 Diff-only 从 0.455 上调至 0.506、Requirement+Diff 从 0.455 上调至 0.547；这是“只评价 claim 实际采信 evidence”带来的测量归因修正，不是模型能力提升。
- 最新 Requirement+Diff 指标仍未达到 Requirement Recall 0.70、Mapping Precision 0.70、Focus Recall@3 0.60 的 Release Gate；Evidence Validity 保持 1.000。因此三个阶段的 `hypothesis_status` 均为 `not_supported`，本轮修复没有改变结论方向，只提高了结论的可解释性和数据可信度。n=11 仍只是方向性证据，不是统计显著结论。
- error analysis 在多个 case 中还观察到 Requirement Interpreter 能识别宽泛目标，却遗漏精细验收语义，例如 Python 3 迁移中的 bytes/print 具体语义和 CLI custom object 的 equality 约束。这一模式证据较扎实，但涉及语义理解能力、标注与评估口径的联合改进，列入 Phase 2，不在本轮调整 Prompt 或实现。
