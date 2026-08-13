# Task 10 核心消融报告

> This is a deterministic offline proxy computed from real Agent Session outputs; it is not a real Reviewer timing experiment.

> **2026-08-13 口径修正。** 本报告保留历史 `Requirement Recall` 以便追溯，
> 但它混合了作者输入的需求与必须从 Diff 推断的实现语义。正式能力结论改用
> `Explicit Requirement Recall`；代码语义约束另行报告，不再作为 Requirement
> Interpreter 的失败。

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

## 需求理解口径修正：历史值与修正值

| 轨道 / 模式 | 原始混合 Requirement Recall（历史保留） | Explicit Requirement Recall（修正后） | 可计分 Explicit 样本 | 正确解读 |
|---|---:|---:|---:|---|
| 维护型 n=11 / Diff-only | 0.023 | 0.000 | 1（case-008） | 没有作者需求输入时，未复现该显式目标。 |
| 维护型 n=11 / Requirement+Diff | 0.324 | 0.333 | 1（case-008） | 对唯一经审计的显式需求有方向性提升；n=1 不能支持泛化结论。 |

其余维护型 case，以及 case-004 中未在输入文本直接表达的 suppression / unwind / reuse
细节，均属 `Semantic Constraint`，不再进入 Requirement Interpreter 的 Explicit Recall
分母。修正不会“自动提高”数字：本轨道显式样本极少，0.333 是唯一 case 的真实词法代理值。

## Semantic Constraint Recall：独立能力维度

维护型 n=11 有 16 条运行前冻结的 `code_semantics.constraints`。独立
CodeSemanticReconciler 的人工语义审核发现 **11/16（0.688）** 个冻结目标至少被一个
候选约束恢复；但 30 条候选中还有 9 条相关但目标外、3 条目标偏离，case-004 无输出，
case-009 是“同一 hunk 不等于同一语义”的反例。

因此 11/16 是代码语义发现这一独立、更难能力维度的早期探索结果，不是被否定的冗余功能，
也不是可直接宣称的生产语义 Recall。它尚未证明候选接入 Risk 能改善 Top-3 或不引入噪音。

## Requirement capability labels

These scores keep author-provided requirements separate from Diff-derived semantic constraints. `not_labeled` and `not_comparable_language` are disclosure states, not zero scores.

| Mode | Explicit Requirement Recall | Explicit Label Status | Semantic Constraint Recall | Inferred Constraint Precision | Code-derived Label Status |
|---|---:|---|---:|---:|---|
| Diff-only | 0.000 | available | 0.000 | not scored | available |
| Requirement+Diff | 0.333 | available | 0.000 | not scored | available |

### 评分口径修正

上方聚合表中的 `Requirement Recall` 仅作为历史混合口径保留。下方能力判断优先使用 `Explicit Requirement Recall`；必须依赖 Diff 的代码语义约束另行报告，不能再作为 Requirement Interpreter 的失败。

## 分项能力判断

| 指标 | 当前值（Requirement+Diff） | Diff-only 基线 | 相对趋势 | 判断层级 | 外部参照区间 | 参照依据 |
|---|---:|---:|---|---|---|---|
| explicit_requirement_recall | 0.333 | 0.000 | improved | `directional_gap` | 0.35-0.40 | TraceLLM (Alturayeif et al., 2026, DOI 10.1007/s00766-026-00460-1): optimized binary traceability recall is approximately 0.60-0.70; this harder PR-intent task uses a calibrated 0.35-0.40 phase target. |
  - 0.333 is improved relative to the baseline 0.000, but remains 0.017 below the reference lower bound 0.35.
| mapping_precision | 0.557 | 0.544 | improved | `directional_gap` | 0.35-0.58 | CoEST traceability benchmarks (Albergate, EasyClinic, SMOS, eTour, iTrust): best reported F1 commonly falls around 0.35-0.58; used as a contextual reference, not as an identical precision measure. |
  - 0.557 is improved relative to the baseline 0.544, but remains 0.000 below the reference lower bound 0.35.
| focus_recall_at_3 | 0.139 | 0.029 | improved | `no_external_reference` | 无可靠绝对参照 | No reliable external academic reference was identified; current Focus Recall@3 is a lexical proxy and may undercount semantic matches. |
  - Report the relative trend only; do not make an absolute pass/fail judgment.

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
