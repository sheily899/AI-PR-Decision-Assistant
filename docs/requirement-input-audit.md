# Requirement Input Provenance Audit (n=11)

**审计日期：** 2026-08-11
**范围：** `datasets/showcase/manifest.jsonl` 与全部 `datasets/showcase/case-*.json`。本审计只读取冻结数据、数据契约和可公开核对的 PR 页面；不运行 Context Resolver，不修改代码、数据或既有评估结果。

## 审计口径

本审计区分两个常被混在一起的概念：

- **实际提供给 requirement 通道的文本**：每个 case 的 `input.requirement.title` 和 `input.requirement.description`。Patch 是独立输入，不应被称为需求文档。
- **Ground Truth 的冻结依据**：`freeze.basis` / `input_sources` 中的 `initial_patch` 只说明标注冻结时可参考初始 Diff；它不使 requirement 文本变成正式需求文档。

等级按数据集设计层面的来源判断，而非 Context Resolver 的运行时分类：

- **L1**：独立于 PR 的正式需求记录（例如 PRD、设计文档或 Issue）实际被提供为 requirement 文本，且可以追溯到该外部来源。
- **L2**：PR 标题、PR description 等作者随 PR 提供的上下文；可以详细，但不是独立正式需求文档。
- **L3**：只有标题、commit 或 Diff 等极少上下文，未提供可用的需求说明。

“逐字核验”只在本次审计能够将冻结 description 与公开 PR 页面直接对应时标为“已核验”。对公开页面未能取得完整 body 的 case，本审计保守地记录为“数据集声明为 PR description，逐字性未独立复核”，不把这一缺口推断为改写，也不把它当作已证明的一字不改。

## 逐 case 结果

| case_id | requirement 文本来源类型 | 实际等级 | 是否真实 L1 | 字数 / 信息量级别 | 审计依据 |
| --- | --- | --- | --- | --- | --- |
| case-001 | PR 标题 + 一句简短说明；数据集声明为 `pr_title` / `pr_description`。 | L2（弱） | 否 | 约 77 字符；极短 | `known_limitations` 明确称 PR description 很短，细化兼容性预期由 initial patch 推断。没有独立需求文档。公开 [PR #27](https://github.com/ScanNet/ScanNet/pull/27) 可核对标题；本次未能逐字核验 body。 |
| case-002 | PR 标题 + `Closes #3298.`；没有把 Issue #3298 的正文作为 requirement 输入。 | L2（弱） | 否 | 约 48 字符；极短 | `input_sources` 为 PR title/description/patch；冻结说明称详细期望由 patch 与回归测试重建。即使 PR 指向 Issue，Issue 内容并未入库为需求文本。公开 [PR #3299](https://github.com/pallets/click/pull/3299)。 |
| case-003 | PR 标题 + 性能/动机说明段；数据集声明为 PR title/description。 | L2 | 否 | 约 243 字符；短 | 冻结依据为 PR title、description 与 patch；无 Issue、PRD 或 design doc 来源字段。公开 [PR #3023](https://github.com/pallets/click/pull/3023) 的 body 本次抓取未能稳定返回，故不声称已逐字复核。 |
| case-004 | PR 标题 + 原始 PR description。 | L2 | 否 | 约 482 字符；中等 | 与公开 [PR #3058](https://github.com/pallets/click/pull/3058) 的标题和正文逐字对应；内容说明 `Context.close` / `__exit__` 的异常信息转发与测试变更，但并非独立需求文档。 |
| case-005 | PR 标题 + 原始 PR description（含复现、关联链接和模板文字）。 | L2 | 否 | 约 1,117 字符；长 | 与公开 [PR #2991](https://github.com/pallets/click/pull/2991) 的正文对应。它是信息量较高的 PR 上下文，不是 L1 文档。 |
| case-006 | PR 标题 + 较长 PR description（含 CRLF 问题背景和模板文字）；数据集声明为 PR description。 | L2 | 否 | 约 1,233 字符；长 | 元数据和冻结依据均为 PR title/description/patch，未列出独立文档。本次公开页面抓取未保留可逐字比对的完整 body，故只确认其数据集声明的来源。公开 [PR #3466](https://github.com/pallets/click/pull/3466)。 |
| case-007 | PR 标题 + 原始 PR description（含 Issue 引用与 Fish 行为说明）。 | L2 | 否 | 约 556 字符；中等 | 与公开 [PR #3504](https://github.com/pallets/click/pull/3504) 的正文对应。关联 Issue 只被提及，Issue 本文没有作为 requirement 输入。 |
| case-008 | PR 标题 + Windows/Colorama 行为说明；数据集声明为 PR description。 | L2 | 否 | 约 455 字符；中等 | 冻结来源只有 PR title/description/patch；无外部正式文档。本次公开页面抓取未获得可逐字核验的完整正文。公开 [PR #3505](https://github.com/pallets/click/pull/3505)。 |
| case-009 | PR 标题 + 原始 PR description（含空 bytes 行为、Issue 链接和模板文字）。 | L2 | 否 | 约 831 字符；长 | 与公开 [PR #3493](https://github.com/pallets/click/pull/3493) 的正文对应；仍属于 PR 提供的变更说明。 |
| case-010 | PR 标题 + 原始 PR description（含 pager 测试不稳定性的背景与复现信息）。 | L2 | 否 | 约 881 字符；长 | 与公开 [PR #3499](https://github.com/pallets/click/pull/3499) 的正文对应；不是独立需求文档。 |
| case-011 | PR 标题 + **基于标题和 initial patch 冻结的重建说明**；不是原始 PR description。 | L2（重建，非独立来源） | 否 | 约 169 字符；短 | `input_sources` 与 `freeze.basis` 只列 `pr_title` / `initial_patch`。`known_limitations` 明确写明公开 PR body 为空，需求细节由标题和 patch 在模型运行前冻结；公开 [PR #8079](https://github.com/aio-libs/aiohttp/pull/8079) 也显示无 description。它不是 L3 的“只有 Diff”，因为实际仍提供了一段自然语言 requirement；但也不是原始 PR description，更不是 L1。 |

## 汇总

| 分类 | case 数 | case_id |
| --- | ---: | --- |
| 真实 L1：独立正式需求文档实际进入 requirement 输入 | 0 / 11 | — |
| L2：PR 标题 / description 作为 requirement 输入 | 10 / 11 | case-001 至 case-010 |
| L2（数据集重建）：标题 + patch 冻结出的 requirement 说明 | 1 / 11 | case-011 |
| L3：只提供标题、commit 或 Diff，未提供 requirement 说明 | 0 / 11 | — |
| 本次可逐字与公开 PR body 核对的原始 PR description | 5 / 11 | case-004、case-005、case-007、case-009、case-010 |
| 数据集记录为 PR description、但本次未取得完整公开 body 作逐字复核 | 5 / 11 | case-001、case-002、case-003、case-006、case-008 |
| 明确不是原始 PR description 的重建文本 | 1 / 11 | case-011 |

所有 case 的 manifest 与 case 文件都声明 `input_level: "L2"`。这一审计结论不是复用该字段或运行时判定得出的：逐个查看 `input.requirement`、`input_sources`、`freeze.basis` 和 `known_limitations` 后，未发现任何外部 Issue 正文、PRD、design doc 或其他独立正式需求记录被放入 requirement 文本。对 case-011，数据集自身还明确披露了该文本来自标题和 patch 的冻结重建。

## 配对运行的有效输入等级补充（2026-08-11）

本审计的 “L2 11/11” 是**冻结数据集 case 的来源等级**，不是每个消融运行臂实际拥有的
上下文等级。修复 evaluation session 标注后，同一 case 的两个运行臂应按下表解释：

| 运行臂 | `source_input_level` | `input_level` | 解释 |
|---|---|---|---|
| Requirement+Diff | L2 | L2 | 使用冻结的 PR 标题/描述 requirement 文本与 Diff |
| Diff-only | L2 | L3 | 仅使用同一份 Diff；不提供作者 requirement 文本 |

因此，原始 case 中 “L3 为 0/11” 仍然正确；同时，当前核心消融中的 Diff-only **运行条件**
为 L3 11/11。此前一轮 session 曾错误把该运行臂落盘为 L2，已被修复后重跑结果替代。该差异
必须在解释数据集 provenance 与解释实验处理条件时明确区分。

## 对核心消融结论的影响

当前 n=11 的 Requirement+Diff 对照**不支撑**下列强主张：

> 正式需求文档（L1）相比仅有 Diff 是否更有帮助。

因为样本中不存在真正的 L1 requirement 输入，且 case-011 的说明甚至由同一份 patch 参与冻结，不能被视为与 Diff 独立的需求来源。

当前证据所能支撑的、应在报告中使用的较准确表述是：

> 在这组以 PR 标题与 PR description 为主、信息量从极短到较长不等的公开 PR 样本中，**更完整的需求/变更描述文本加上 Diff**，相对于仅有 Diff，是否提供了额外帮助。

其中 case-011 应单独理解为“标题与 patch 预先冻结出的自然语言变更意图 + Diff”这一较弱、且与 Diff 非完全独立的条件。它不应被用来增强“外部正式需求文档”的论证。

因此，这份数据集目前可审计地回答的是 PR 上下文是否有增量价值，而不是 L1 正式需求文档是否有增量价值。是否接受这一披露并调整现有报告措辞，或另行补充少量真实、独立 L1 文档 case，留待后续产品与评估决策；本审计不作处理决定。

## 可复核位置

- 数据集契约：`src/pr_decision/evaluation/dataset.py` 中 `RequirementInput` 只含 `title`、`description`，而 `FrozenInput.patch` 是单独字段。
- 单 case 证据：`datasets/showcase/case-001.json` 至 `datasets/showcase/case-011.json` 的 `input.requirement`、`input.input_sources`、`freeze.basis`、`ground_truth.known_limitations`。
- 清单：`datasets/showcase/manifest.jsonl` 的 `input_level` 和 PR URL。
