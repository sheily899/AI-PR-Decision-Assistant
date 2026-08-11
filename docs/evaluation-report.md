# Task 10 核心消融报告（n=11，L3 Diff-only 对照）

**状态：** 当前有效结果，2026-08-11。
**评估性质：** 基于真实 Agent Session 输出的确定性离线代理评分；不是 Reviewer 用时实验。

## 评估条件

本报告覆盖 11 个公开 Python PR case 的配对运行，共 22 个 session；统计独立样本量仍为
`n=11`，不是 22。

| 运行臂 | 有效输入等级 | 来源等级 | 输入 |
|---|---|---|---|
| Diff-only | L3 | L2 | 同一 case 的 Diff；不向用户需求通道提供作者 requirement 文本 |
| Requirement+Diff | L2 | L2 | PR 标题/描述形式的 requirement 文本与同一份 Diff |

`source_input_level` 表示冻结 case 的来源 provenance；`input_level` 表示本次实际提供给
Agent 的有效上下文。两者不能互换。当前数据集不含真实 L1 正式需求文档 case，详见
`docs/requirement-input-audit.md`。

## 聚合指标

| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---:|---:|---:|---:|
| Diff-only（L3） | 0.025 | 0.388 | 0.019 | 1.000 |
| Requirement+Diff（L2） | 0.245 | 0.662 | 0.167 | 1.000 |

22/22 session 完整生成，`failed_cases=[]`。9/22 个 session 发生保守降级；这表示低置信度
候选未进入 Top Review Focus，不等同于运行失败。所有 case 仍低于既定 release gate，
因此核心假设代理结论为 **`not_supported`**。

Requirement+Diff 在本轮四项指标中均高于 L3 Diff-only，但这一结果仅支持方向性观察：在当前
公开 L2 PR 上下文样本中，较完整的需求/变更描述文本可能提供增量信息。它不支持“L1 正式需求
文档必然优于仅有 Diff”的更强主张，也不构成统计显著结论。

## 工具链路观察

本轮 Change Mapper 产生 7 次 accepted 工具调用：

- Diff-only：`check_control_nearby` 4 次，`find_callers` 1 次；
- Requirement+Diff：`check_control_nearby` 2 次。

这证明修复后的 bounded-tools 链路在真实 L3/L2 session 中可以参与运行；但本实验没有设置
同输入、显式禁用工具的 no-tools 对照，且模型调用未固定 seed 或模型版本。因此不能将本轮指标
差异归因于工具，也不能据此宣称 bounded-tools 已带来指标增益。该问题应由 D4 受控消融回答。

## 指标与样本限制

- 只有 11 个公开 case；结果是方向性证据，不是统计显著结论。
- Requirement+Diff 仅为 L2 PR 上下文，非 L1 正式需求文档。
- Focus Recall@3 是词法匹配代理，不能完整表示语义质量；case-008 与 case-011 已展示语义
  部分命中但词法低估的情形。
- Mapping Precision 已按 mapping claim 实际引用的文件评分；它不评价 selector 提供但模型未
  采信的候选 evidence。
- Provider token、成本与端到端延迟尚未被可靠采集；没有进行真实 Reviewer 用时实验。

## 历史版本与可复核产物

此前将 Diff-only session 错记为 L2 的重跑结果已被本报告替代，但保留在独立目录以支持审计，
不得再作为 L3 对照的最终结果引用。当前有效产物为：

- `storage/evaluation/sessions-pro-toolloop-final-l3/`
- `storage/evaluation/evaluation-report-pro-toolloop-final-l3.json`
- `docs/evaluation-report-pro-toolloop-final-l3.md`

原始来源等级与有效运行等级的修正记录见 ADR-008。
