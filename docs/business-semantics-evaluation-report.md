# Task 10 核心消融报告

> This is a deterministic offline proxy computed from real Agent Session outputs; it is not a real Reviewer timing experiment.

> **2026-08-13 口径说明。** 本轨道所有冻结 requirement label 均为
> `explicit_input`，因此历史 `Requirement Recall` 与修正后的
> `Explicit Requirement Recall` 数值相同；它衡量的是作者已提供规则的提取，
> 不衡量从 Diff 发现未写明约束的能力。

## 分层 Explicit Requirement Recall

| 子集 | Diff-only Explicit Recall | Requirement+Diff Explicit Recall | 原始混合口径 | 解释 |
|---|---:|---:|---:|---|
| L1（n=12） | 0.000 | 0.773 | 0.773 | 经核验的独立需求来源帮助提取显式规则。 |
| L2（n=11） | 0.000 | 0.727 | 0.727 | PR 描述同样帮助提取显式规则。 |
| 全部（n=23） | 0.000 | 0.751 | 0.751 | 方向性证据，非统计显著结论。 |

业务语义 Benchmark 尚未冻结可与输出比较的 `code_semantics.constraints`，故其
Semantic Constraint Recall 为 `not_labeled`，而不是 0。高 Explicit Recall 不能被
误读为系统已证明能从 Diff 发现隐含业务约束。

| Case | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---|---:|---:|---:|---:|
| case-001 | Diff-only | 0.048 | 0.200 | 0.000 | 1.000 |
| case-001 | Requirement+Diff | 1.000 | 1.000 | 0.250 | 1.000 |
| case-002 | Diff-only | 0.000 | 1.000 | 0.000 | 1.000 |
| case-002 | Requirement+Diff | 0.938 | 0.333 | 0.235 | 1.000 |
| case-003 | Diff-only | 0.043 | 0.000 | 0.000 | 1.000 |
| case-003 | Requirement+Diff | 0.826 | 0.000 | 0.250 | 1.000 |
| case-004 | Diff-only | 0.000 | 0.000 | 0.000 | 1.000 |
| case-004 | Requirement+Diff | 0.682 | 0.167 | 0.000 | 1.000 |
| case-005 | Diff-only | 0.000 | 0.167 | 0.000 | 1.000 |
| case-005 | Requirement+Diff | 1.000 | 0.500 | 0.222 | 1.000 |
| case-006 | Diff-only | 0.000 | 0.000 | 0.056 | 1.000 |
| case-006 | Requirement+Diff | 1.000 | 0.100 | 0.222 | 1.000 |
| case-007 | Diff-only | 0.000 | 0.000 | 0.000 | 1.000 |
| case-007 | Requirement+Diff | 1.000 | 0.250 | 0.000 | 1.000 |
| case-008 | Diff-only | 0.105 | 0.000 | 0.000 | 1.000 |
| case-008 | Requirement+Diff | 0.842 | 0.000 | 0.235 | 1.000 |
| case-009 | Diff-only | 0.000 | 1.000 | 0.000 | 1.000 |
| case-009 | Requirement+Diff | 0.636 | 0.200 | 0.125 | 1.000 |
| case-010 | Diff-only | 0.050 | 0.500 | 0.000 | 1.000 |
| case-010 | Requirement+Diff | 0.300 | 0.500 | 0.211 | 1.000 |
| case-011 | Diff-only | 0.053 | 1.000 | 0.000 | 1.000 |
| case-011 | Requirement+Diff | 0.211 | 0.250 | 0.267 | 1.000 |
| case-012 | Diff-only | 0.000 | 0.091 | 0.000 | 1.000 |
| case-012 | Requirement+Diff | 1.000 | 0.000 | 0.200 | 1.000 |
| case-013 | Diff-only | 0.000 | 0.083 | 0.000 | 1.000 |
| case-013 | Requirement+Diff | 0.800 | 0.500 | 0.214 | 1.000 |
| case-014 | Diff-only | 0.000 | 1.000 | 0.000 | 1.000 |
| case-014 | Requirement+Diff | 0.056 | 0.250 | 0.071 | 1.000 |
| case-015 | Diff-only | 0.000 | 1.000 | 0.067 | 1.000 |
| case-015 | Requirement+Diff | 1.000 | 0.200 | 0.267 | 1.000 |
| case-016 | Diff-only | 0.000 | 0.200 | 0.111 | 1.000 |
| case-016 | Requirement+Diff | 0.765 | 0.333 | 0.167 | 1.000 |
| case-017 | Diff-only | 0.000 | 1.000 | 0.000 | 1.000 |
| case-017 | Requirement+Diff | 0.727 | 0.500 | 0.182 | 1.000 |
| case-018 | Diff-only | 0.077 | 0.500 | 0.000 | 1.000 |
| case-018 | Requirement+Diff | 0.308 | 0.500 | 0.364 | 1.000 |
| case-019 | Diff-only | 0.000 | 0.167 | 0.000 | 1.000 |
| case-019 | Requirement+Diff | 0.947 | 1.000 | 0.333 | 1.000 |
| case-020 | Diff-only | 0.000 | 0.500 | 0.000 | 1.000 |
| case-020 | Requirement+Diff | 0.462 | 0.000 | 0.067 | 1.000 |
| case-021 | Diff-only | 0.048 | 1.000 | 0.000 | 1.000 |
| case-021 | Requirement+Diff | 0.857 | 1.000 | 0.091 | 1.000 |
| case-022 | Diff-only | 0.083 | 0.167 | 0.000 | 1.000 |
| case-022 | Requirement+Diff | 0.917 | 0.333 | 0.273 | 1.000 |
| case-023 | Diff-only | 0.000 | 0.333 | 0.000 | 1.000 |
| case-023 | Requirement+Diff | 1.000 | 0.333 | 0.188 | 1.000 |

## 聚合指标

| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | Schema Failure Rate |
|---|---:|---:|---:|---:|---:|
| Diff-only | 0.022 | 0.431 | 0.010 | 1.000 | 0.072 |
| Requirement+Diff | 0.751 | 0.359 | 0.193 | 1.000 | 0.063 |

## Requirement capability labels

These scores keep author-provided requirements separate from Diff-derived semantic constraints. `not_labeled` and `not_comparable_language` are disclosure states, not zero scores.

| Mode | Explicit Requirement Recall | Explicit Label Status | Semantic Constraint Recall | Inferred Constraint Precision | Code-derived Label Status |
|---|---:|---|---:|---:|---|
| Diff-only | 0.000 | available | not scored | not scored | not_labeled |
| Requirement+Diff | 0.751 | available | not scored | not scored | not_labeled |

### 评分口径修正

上方聚合表中的 `Requirement Recall` 仅作为历史混合口径保留。下方能力判断优先使用 `Explicit Requirement Recall`；必须依赖 Diff 的代码语义约束另行报告，不能再作为 Requirement Interpreter 的失败。

## 分项能力判断

| 指标 | 当前值（Requirement+Diff） | Diff-only 基线 | 相对趋势 | 判断层级 | 外部参照区间 | 参照依据 |
|---|---:|---:|---|---|---|---|
| explicit_requirement_recall | 0.751 | 0.000 | improved | `competitive` | 0.35-0.40 | TraceLLM (Alturayeif et al., 2026, DOI 10.1007/s00766-026-00460-1): optimized binary traceability recall is approximately 0.60-0.70; this harder PR-intent task uses a calibrated 0.35-0.40 phase target. |
  - 0.751 reaches or exceeds the reference upper bound 0.40.
| mapping_precision | 0.359 | 0.431 | regressed | `directional_gap` | 0.35-0.58 | CoEST traceability benchmarks (Albergate, EasyClinic, SMOS, eTour, iTrust): best reported F1 commonly falls around 0.35-0.58; used as a contextual reference, not as an identical precision measure. |
  - 0.359 is regressed relative to the baseline 0.431, but remains 0.000 below the reference lower bound 0.35.
| focus_recall_at_3 | 0.193 | 0.010 | improved | `no_external_reference` | 无可靠绝对参照 | No reliable external academic reference was identified; current Focus Recall@3 is a lexical proxy and may undercount semantic matches. |
  - Report the relative trend only; do not make an absolute pass/fail judgment.

## 证据审计

- case-001 / Diff-only: 8/8 条 Diff 路径与行号证据有效。
- case-001 / Requirement+Diff: 8/8 条 Diff 路径与行号证据有效。
- case-002 / Diff-only: 5/5 条 Diff 路径与行号证据有效。
- case-002 / Requirement+Diff: 5/5 条 Diff 路径与行号证据有效。
- case-003 / Diff-only: 15/15 条 Diff 路径与行号证据有效。
- case-003 / Requirement+Diff: 12/12 条 Diff 路径与行号证据有效。
- case-004 / Diff-only: 36/36 条 Diff 路径与行号证据有效。
- case-004 / Requirement+Diff: 36/36 条 Diff 路径与行号证据有效。
- case-005 / Diff-only: 13/13 条 Diff 路径与行号证据有效。
- case-005 / Requirement+Diff: 13/13 条 Diff 路径与行号证据有效。
- case-006 / Diff-only: 27/27 条 Diff 路径与行号证据有效。
- case-006 / Requirement+Diff: 27/27 条 Diff 路径与行号证据有效。
- case-007 / Diff-only: 6/6 条 Diff 路径与行号证据有效。
- case-007 / Requirement+Diff: 6/6 条 Diff 路径与行号证据有效。
- case-008 / Diff-only: 8/8 条 Diff 路径与行号证据有效。
- case-008 / Requirement+Diff: 4/4 条 Diff 路径与行号证据有效。
- case-009 / Diff-only: 7/7 条 Diff 路径与行号证据有效。
- case-009 / Requirement+Diff: 9/9 条 Diff 路径与行号证据有效。
- case-010 / Diff-only: 2/2 条 Diff 路径与行号证据有效。
- case-010 / Requirement+Diff: 2/2 条 Diff 路径与行号证据有效。
- case-011 / Diff-only: 17/17 条 Diff 路径与行号证据有效。
- case-011 / Requirement+Diff: 17/17 条 Diff 路径与行号证据有效。
- case-012 / Diff-only: 12/12 条 Diff 路径与行号证据有效。
- case-012 / Requirement+Diff: 14/14 条 Diff 路径与行号证据有效。
- case-013 / Diff-only: 14/14 条 Diff 路径与行号证据有效。
- case-013 / Requirement+Diff: 14/14 条 Diff 路径与行号证据有效。
- case-014 / Diff-only: 57/57 条 Diff 路径与行号证据有效。
- case-014 / Requirement+Diff: 57/57 条 Diff 路径与行号证据有效。
- case-015 / Diff-only: 33/33 条 Diff 路径与行号证据有效。
- case-015 / Requirement+Diff: 33/33 条 Diff 路径与行号证据有效。
- case-016 / Diff-only: 9/9 条 Diff 路径与行号证据有效。
- case-016 / Requirement+Diff: 9/9 条 Diff 路径与行号证据有效。
- case-017 / Diff-only: 10/10 条 Diff 路径与行号证据有效。
- case-017 / Requirement+Diff: 10/10 条 Diff 路径与行号证据有效。
- case-018 / Diff-only: 5/5 条 Diff 路径与行号证据有效。
- case-018 / Requirement+Diff: 5/5 条 Diff 路径与行号证据有效。
- case-019 / Diff-only: 14/14 条 Diff 路径与行号证据有效。
- case-019 / Requirement+Diff: 14/14 条 Diff 路径与行号证据有效。
- case-020 / Diff-only: 7/7 条 Diff 路径与行号证据有效。
- case-020 / Requirement+Diff: 7/7 条 Diff 路径与行号证据有效。
- case-021 / Diff-only: 8/8 条 Diff 路径与行号证据有效。
- case-021 / Requirement+Diff: 8/8 条 Diff 路径与行号证据有效。
- case-022 / Diff-only: 8/8 条 Diff 路径与行号证据有效。
- case-022 / Requirement+Diff: 8/8 条 Diff 路径与行号证据有效。
- case-023 / Diff-only: 5/5 条 Diff 路径与行号证据有效。
- case-023 / Requirement+Diff: 5/5 条 Diff 路径与行号证据有效。

核心假设代理判断：**not_supported**。

成功运行：46/46。
Pipeline 保守降级：case-001:diff_only, case-002:diff_only, case-003:diff_only, case-004:diff_only, case-005:diff_only, case-007:diff_only, case-008:diff_only, case-009:diff_only, case-010:diff_only, case-011:diff_only, case-013:diff_only, case-014:diff_only, case-017:diff_only, case-018:diff_only, case-019:diff_only, case-020:diff_only, case-021:diff_only, case-022:diff_only, case-023:diff_only。
评估未过 Release Gate：case-001:diff_only, case-001:requirement_diff, case-002:diff_only, case-002:requirement_diff, case-003:diff_only, case-003:requirement_diff, case-004:diff_only, case-004:requirement_diff, case-005:diff_only, case-005:requirement_diff, case-006:diff_only, case-006:requirement_diff, case-007:diff_only, case-007:requirement_diff, case-008:diff_only, case-008:requirement_diff, case-009:diff_only, case-009:requirement_diff, case-010:diff_only, case-010:requirement_diff, case-011:diff_only, case-011:requirement_diff, case-012:diff_only, case-012:requirement_diff, case-013:diff_only, case-013:requirement_diff, case-014:diff_only, case-014:requirement_diff, case-015:diff_only, case-015:requirement_diff, case-016:diff_only, case-016:requirement_diff, case-017:diff_only, case-017:requirement_diff, case-018:diff_only, case-018:requirement_diff, case-019:diff_only, case-019:requirement_diff, case-020:diff_only, case-020:requirement_diff, case-021:diff_only, case-021:requirement_diff, case-022:diff_only, case-022:requirement_diff, case-023:diff_only, case-023:requirement_diff。
失败运行：无。
Pipeline 保守降级表示低置信度或反证失败的候选被移出 Top Review Focus，体现“宁可少说、不乱说”；它不同于运行失败，也不同于评估指标未过门槛。

## 样本量限制

- Only 23 public cases; results are directional, not statistically significant.
- Scores are deterministic lexical proxies over real Agent Session outputs.
- Provider token counts, monetary cost, and end-to-end latency are not captured yet.
- No real Reviewer timing experiment was performed.

这些代理结果不能替代真实 Reviewer 时间实验，也不能证明节省 30% 时间。
