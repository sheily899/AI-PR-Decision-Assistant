# 最终实验数据摘要

日期：2026-08-14

本文只汇总已经实际完成、可追溯到冻结数据或人工复核记录的实验结果。没有执行、没有形成有效对照、或只能作为诊断的实验，不作为产品证明。

## 可以证明的产品能力

ReviewLens 的核心产品主张不是“自动发现所有 Bug”，而是帮助 Reviewer 建立一条可审计链路：

```text
作者需求 / PR 描述 → 相关代码证据 → 有证据支撑的审阅问题
```

当前数据最多能够诚实证明：

1. 提供需求文本后，系统能更好地提取作者已经表达的业务规则。
2. Requirement+Diff 比 Diff-only 更容易形成端到端审阅链路。
3. 系统输出是结构化、可审计、可复核的；评估过程能发现并修正不合理的“漂亮数字”。
4. 系统还不能证明真实 Reviewer 节省时间、工具调用带来稳定指标增益，或自动 Judge 足以替代人工质量评估。

## 最终 KPI 数据

| 指标 | 当前结果 | 数据来源 | 是否可用于展示 | 解释 |
|---|---:|---|---|---|
| Business n=23 Explicit Requirement Recall / Requirement+Diff | 0.751 | `docs/business-semantics-evaluation-report.md` | 是 | 提供作者需求后，显式业务规则提取明显优于 Diff-only。 |
| L1 Explicit Requirement Recall / Requirement+Diff | 0.773 | `docs/business-semantics-evaluation-report.md` | 是 | 真实核验过的 GitHub Issue / 正式来源文本能帮助需求理解。 |
| L2 Explicit Requirement Recall / Requirement+Diff | 0.727 | `docs/business-semantics-evaluation-report.md` | 是 | 详细 PR description 也能提供有效需求上下文，但弱于真正 L1。 |
| Requirement+Diff Strict E2E Trace Coverage | 23/32 = 0.719 | `docs/final-evaluation-kpi-results.md` | 是，需注明口径 | 32 条原子业务义务中，23 条形成完整链路；L2 已人工复核修正。 |
| Requirement+Diff L1 Strict E2E | 13/19 = 0.684 | `docs/final-evaluation-kpi-results.md` | 是，需注明未来仍建议人工复核 | L1 端到端链路较强，但多义务 case 仍暴露 Focus 覆盖不足。 |
| Requirement+Diff L2 Strict E2E | 10/13 = 0.769 | `docs/trace-pilot/business-trace-v2/human-review-l2-overrides.json` | 是 | 原 AI blind 13/13 经过 13 条全量人工复核后修正为 10/13。 |
| Diff-only L3 Strict E2E | 0/32 = 0.000 | `docs/final-evaluation-kpi-results.md` | 是，作为 baseline | 只有 Diff、无作者需求时，严格的“需求→代码→Focus”链路无法闭合。 |
| Human/Owner Focus Quality Judge agreement | Grounding 19/30；κ = 0.295 | `docs/focus-quality-judge-v1-revised-owner-outcome-2026-08-14.md` | 否，诊断用 | 自动 Judge 尚不能作为正式 Focus Quality KPI。 |
| Semantic Constraint Coverage | business n=23 未标注；维护型曾有 11/16 evidence-covered 诊断 | `docs/phase2-capability-baseline.md` | 否，实验性 | 代码派生语义约束是独立能力，不能混回 Requirement Recall。 |

## 剔除或降级的实验

| 实验 / 指标 | 最终处理 | 原因 |
|---|---|---|
| no-tools vs bounded-tools D4 | 未作为证明数据 | 虽然工具链路、repo_root、参数校验、自纠正机制已修复，但尚未完成稳定的“工具调用 → 有效结果 → 改善 Mapping”的可归因消融。 |
| no-falsification vs with-falsification D4 | 未作为证明数据 | 未形成完整可复现实验，不纳入最终产品证明。 |
| Focus Recall@3 lexical proxy | 降级为诊断指标 | 词法匹配会低估语义等价问题，也可能被关键词重合刷分。 |
| 自动 LLM Judge Focus Quality | 降级为诊断指标 | 与 owner labels 的一致性不足，κ = 0.295，不能当正式 KPI。 |
| CodeSemanticReconciler / CodeDerivedConstraint | 实验性保留，不接入 Risk | 只证明了部分 evidence-covered，未证明语义正确或能改善 Risk。 |
| ISO 25010 第二遍补全 | 未作为产品能力证明 | 局部验证没有稳定提升，且暴露证据契约与目标相关性问题。 |
| Few-shot / two-channel Requirement Interpreter | 未作为产品能力证明 | 局部 A/B 没有达到扩展 gate，不能归因或全量重跑。 |
| 工具调用次数 | 不作为质量指标 | 工具是否被调用不等于工具是否带来审阅质量增益。 |

## 对产品能力的最终解释

可以用于 README / 面试的最稳妥表述：

> ReviewLens 在 23 个公开业务语义 PR 上，使用冻结的 L1/L2 需求来源和 32 条原子业务义务进行评估。Requirement+Diff 模式在显式需求提取上达到 0.751，并在人工修正后的 Strict E2E Trace Coverage 中闭合 23/32 条需求→代码→审阅问题链路；Diff-only L3 baseline 为 0/32。这说明系统的价值主要来自把作者需求、代码证据和审阅问题组织成可审计链路，而不是一段不可追溯的普通 LLM 评论。

不能宣称：

- 已经减少真实 Reviewer 审阅时间；
- 已经证明 bounded tools 相比 no-tools 有稳定指标增益；
- 自动 Judge 可以替代人工评价 Focus Quality；
- 系统能自动发现所有隐含业务约束或安全漏洞；
- 系统可以给出 Approve / Reject 结论。

