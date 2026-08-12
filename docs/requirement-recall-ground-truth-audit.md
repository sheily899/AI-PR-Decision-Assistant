# Requirement Recall 的 Ground Truth 构造审计

**审计范围：** 只读检查 `datasets/business-semantics/`、`datasets/showcase/` 及已生成评估报告；不修改代码、数据、模型参数或 session。

## 审计结论

当前三组 Benchmark 的 Requirement Recall **不能直接横向解释为模型需求理解能力差异**。根本原因是 Ground Truth 的构造口径不对称：

- 业务语义 L1：12/12 条 Ground Truth requirement 与实际输入的 `input.requirement.description` **逐字相同**。
- 业务语义 L2：11/11 条同样 **逐字相同**。
- 开源维护型 L2：11/11 条都**不是**输入 description 的直接提取；冻结记录明确允许参考 `initial_patch`，并把代码行为、回归测试语义或隐含兼容约束写为 requirement。输入 description 对这些 GT 的平均词法覆盖仅 **0.257**。

因此，业务语义 Requirement+Diff 的 0.773 / 0.727 很大程度上测量了“模型是否复现已提供的同一句需求文本”；维护型的 0.245 测量的则是“模型能否从 PR 描述和 Diff 推断出人工以代码行为重述的隐含约束”。这不是同一难度、也不是同一标注目标。

## 分类规则

本审计把每条冻结 requirement 按**构造来源**标记，而不把数据集的 L1/L2 输入来源等级误当成标注来源：

- `explicit_direct`：GT statement 与该 run 实际提供的 requirement description 完全相同；它可追溯到 Issue/design source（L1）或 PR description（L2）。
- `inferred_from_patch_or_behavior`：GT 不是 requirement 输入的直接摘录，且冻结依据包含 `initial_patch`；其语义需要从 Diff、测试或实现行为重建。
- `mixed_or_rephrased`：文本输入有部分对应，但 GT 将输入与代码行为约束合并/重述。本数据集中未发现独立于上述两类的 case。

这里的 `explicit` / `inferred` 是**标注构造方式**，不是 Agent 输出 `Claim.basis` 字段；后者不能反推出 Ground Truth 的来源。

## 构成比例

| 组别 | Case / GT 条数 | `explicit_direct` | `inferred_from_patch_or_behavior` | `mixed_or_rephrased` | GT 与输入逐字相同 | 平均输入 description 长度 | 输入对 GT 的平均词法覆盖 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 业务语义 L1 | 12 / 12 | 12（100%） | 0（0%） | 0（0%） | 12/12 | 162.8 字符 | 1.000 |
| 业务语义 L2 | 11 / 11 | 11（100%） | 0（0%） | 0（0%） | 11/11 | 143.3 字符 | 1.000 |
| 开源维护型 L2 | 11 / 11 | 0（0%） | 11（100%） | 0（0%） | 0/11 | 505.8 字符 | 0.257 |

业务语义 L1 的 12 个 direct case 分别来自 2 个 `design_doc` 与 10 个经 `source_content_verified` 的 GitHub Issue；业务语义 L2 的 11 个 direct case 来自 PR description。两者虽都属于 direct 标签，但**输入来源质量**不同：L1 可审计地独立于 PR，L2 则随 PR 提供。

维护型的 11 个 case 都在 `freeze.basis` 中包含 `initial_patch`。其中 case-001、002、011 的 `known_limitations` 更直接说明：详细期望由 initial patch / regression test 重建，或 PR body 为空；其余 case 虽没有逐条注明“推断”，但文本差异和同一冻结依据表明 GT 仍不是从输入 requirement 的直接摘录。

## 每条 Ground Truth 的审计标记

### 业务语义 L1（全部 `explicit_direct`）

| case | 外部来源 | Ground Truth requirement 构造 | 标记 |
|---|---|---|---|
| 001–002 | design doc / Django ticket | 与输入 description 完全相同 | `explicit_direct` |
| 003–006 | GitHub Issue | 与输入 description 完全相同 | `explicit_direct` |
| 011–016 | GitHub Issue | 与输入 description 完全相同 | `explicit_direct` |

### 业务语义 L2（全部 `explicit_direct`）

| case | 输入来源 | Ground Truth requirement 构造 | 标记 |
|---|---|---|---|
| 007–010 | PR description | 与输入 description 完全相同 | `explicit_direct` |
| 017–023 | PR description | 与输入 description 完全相同 | `explicit_direct` |

### 开源维护型 L2（全部 `inferred_from_patch_or_behavior`）

| case | 输入的简要主题 | 冻结 GT 的代码/行为补全 | 标记 |
|---|---|---|---|
| 001 | Python 3 migration | bytes 与 print 兼容语义 | `inferred_from_patch_or_behavior` |
| 002 | `Closes #3298` | custom equality 与 empty-string default 约束 | `inferred_from_patch_or_behavior` |
| 003 | lazy import `shutil` | 仅在执行路径导入的性能约束 | `inferred_from_patch_or_behavior` |
| 004 | 转发 exception information | ExitStack suppression 语义 | `inferred_from_patch_or_behavior` |
| 005 | StreamMixer race | 并发 cleanup 下的关闭顺序约束 | `inferred_from_patch_or_behavior` |
| 006 | Windows LF output | 输出编码路径的 LF-only 保证 | `inferred_from_patch_or_behavior` |
| 007 | multiline Fish help | newline-delimited record protocol | `inferred_from_patch_or_behavior` |
| 008 | remove Colorama | Windows ANSI 输出兼容边界 | `inferred_from_patch_or_behavior` |
| 009 | empty bytes in echo | binary message 不转文本、不跳过行为 | `inferred_from_patch_or_behavior` |
| 010 | pager test flakiness | timing-dependent cleanup 与 stress 条件 | `inferred_from_patch_or_behavior` |
| 011 | static paths | version URL、normalization 和 symlink escape 边界 | `inferred_from_patch_or_behavior` |

## 典型案例

### 业务 L1：case-005（NetBox object permissions）

输入描述与 GT 都是“只拥有 script-view 权限或只读 API token 的用户，对 Script REST 的 DELETE/PUT/PATCH 必须得到 403”。因此 Requirement Recall 对该 case 主要奖励模型复现已输入的权限规则；它不要求模型先从 Diff 推断该规则。这是合理的“正式需求被理解”测试，但不与维护型的隐含语义推断测试同构。

### 业务 L2：case-020（Medusa refund/capture）

PR description 与 GT 都是“零或负的退款/捕获金额必须失败，不能把零当作全额退款”。它检验 PR 描述是否被抽取，而非模型从金额判断实现中发现一条未写明的验收约束。其高 Recall 不能单独证明对支付语义的深层推断。

### 维护型 L2：case-002（Click empty string check）

输入只有“Fix speculative empty string check — Closes #3298.”，GT 则要求“不能对任意 default object 调用字符串相等比较，并保持 empty-string default 的 help rendering”。这个 GT 需要结合 Diff 与回归测试重建；它正是此前 error analysis 中“custom equality”遗漏的例子。低 Recall 更直接反映从稀薄输入推断精细代码语义的难度，也反映标注比业务数据严格得多。

### 维护型 L2：case-011（aiohttp static paths）

输入已写出 normalize path、reject traversal 和 symlink，但 GT 额外覆盖 version URL generation。该例不是完全无文本依据，却将输入与实现范围扩展为更宽的行为契约，属于 `inferred_from_patch_or_behavior`，显示维护型轨道并非只做“字符串复述”。

## 对已报告 Recall 差异的解释

| 组别 | Requirement+Diff Recall | 当前可支持的解释 |
|---|---:|---|
| 业务 L1 | 0.773 | 模型较常复现/表达已提供的正式来源规则；数值受 100% direct GT 口径显著抬高。 |
| 业务 L2 | 0.727 | 模型较常复现/表达已提供的 PR 描述规则；同样受 100% direct GT 口径显著抬高。 |
| 维护型 L2 | 0.245 | 模型较少从 PR 描述与 Diff 表达出人工冻结的细粒度隐含代码行为；数值混合了真实理解难度与更严格的 inferred GT 口径。 |

结论：三组差异**主要不能归因于模型能力或业务领域难度**。已核实的、足以解释大部分差异的混杂变量是 Ground Truth 的 direct/inferred 构造方式。任务难度仍可能有贡献：维护型包含 bytes/print、custom equality、ExitStack suppression 等技术细节；业务语义包含权限、状态流转与支付规则。但在没有统一标注口径或每 case 双标签（direct requirement extraction 与 code-derived semantic constraints）之前，无法将剩余差异定量分解为“领域难度”或“模型能力”。

## 对最终结论的影响

1. 应撤回或改写“业务语义 Requirement Recall 高于维护型，说明模型更擅长理解业务规则”的表述。更准确的说法是：**业务语义轨道在 direct requirement extraction 口径下得分更高；维护型轨道在 code-derived semantic inference 口径下得分更低。两者不可直接比较。**
2. “真实 L1 比 L2 更有价值”的结论应收窄为：在当前 direct-GT 设计下，L1 对输入规则复现的增量略高（0.773 vs 0.727），但这不是对 L1 相对 L2 的净能力效应，更不是端到端 Review 增益证据。
3. 业务语义 Benchmark 仍有价值：它可靠覆盖了 L1/L2 来源可追溯性，并测试系统能否使用作者提供的明确业务规则；但它尚未单独测试“从 Diff 推导未写明的业务约束”。
4. 维护型 Benchmark 仍有价值：它暴露 Requirement Interpreter 的细粒度代码语义缺口；但它不应被标成纯 L2 PR-description extraction 基线。
5. 本审计不授权修改数据集、指标或模型。若未来进入 Phase 2，应先为每个 case 区分并冻结两套标签：`explicit_requirement_points`（只来自 requirement input）与 `code_derived_constraints`（允许依据 Diff/测试），再分别报告 extraction recall 与 semantic-inference recall；在此之前不宜用一个 Requirement Recall 跨轨道比较。
