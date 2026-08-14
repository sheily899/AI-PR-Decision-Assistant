# 原子 GT 对齐试点（Atomic V2）

本目录是 `case-001`、`case-003`、`case-010` 的六个已生成 session，针对当前
**32 条原子 Explicit Requirement** 重建的匿名化语义对齐包。

它是正式 End-to-End Trace Coverage 计分前的标注准备物，而不是指标结果；其中不含
`matched`、`missed`、mapping 支持或 focus 支持的预填结论。

## 快照与隔离

- `blind-package.json` 的 `ground_truth_snapshot` 固定为 `atomic_v2`。
- case-003 在每种运行模式下都包含 `GT-REQ-001/002/003` 以及一对一的
  `GT-CODE-*`、`GT-FOCUS-*`，不再沿用旧单条聚合义务。
- `maintainer-source-index.json` 是唯一包含 `case_id`、运行模式与 session
  fingerprint 的反向索引；不得交给裁决者。
- 裁决者只能接收 `blind-package.json` 与 `blind-responses.json`，并仅根据包中
  冻结 GT、候选输出和代码证据完成语义对齐；不得推断隐藏模式或补充仓库外事实。

## 文件说明

| 文件 | 用途 |
|---|---|
| `blind-package.json` | 匿名化的 GT、候选 requirement/mapping/focus 与所引用证据。 |
| `blind-responses.json` | 空白回收表；每个 `BLIND-*` 的每条 GT requirement 必须填满三类对齐字段。 |
| `maintainer-source-index.json` | 维护者使用的反向索引，包含 GT 快照标识，不能提供给裁决者。 |
| `gt-atomicity-review.json` | 当前 32 条 GT 的独立原子性审核输入，不得与候选输出一同交给同一裁决者。 |

旧的 `docs/trace-pilot/` 顶层包固定为 `aggregate_v1` 历史快照，只用于保留旧流程的
可审计记录，不能用于本目录的原子 GT 计分。

## 可重复生成

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m pr_decision.evaluation.trace_coverage `
  --project-root . `
  --template docs/trace-alignment-pilot-atomic-v2-template.json `
  --output-dir docs/trace-pilot/atomic-v2 `
  --seed trace-pilot-atomic-v2
```

重新生成会覆盖本目录的空白回收表；任何已填写的独立裁决结果必须先另存并通过回收表校验。

## 当前裁决状态

`blind-responses-independent-agent-draft.json` 是一次只读取旧版盲包的隔离子 Agent 草案，便于复核
对齐工作流是否可执行。当前盲包已补齐完整 claim、`evidence_ids`、原始证据目录与 GT Focus 关系；
旧草案不再适用于增强包，不能用于正式 End-to-End Trace Coverage 计分。

用户对旧试点中第 7 条人工判断维持原判；该判断只适用于本目录的历史抽样语境。新的产品定位抽样
已单独放入 `docs/trace-pilot/atomic-v2-business/`，避免把维护/框架型样本与业务语义 pilot 混用。

## 审计所需字段

增强后的 `blind-package.json` 对每个匿名样本提供：

- 冻结的原子 GT Requirement、GT Mapping（含原始 Diff 片段）和带 requirement/code 关系的 GT Focus；
- Requirement Interpreter 的完整 statement、acceptance criteria、confidence、basis 与 `evidence_ids`；
- Change Mapper 的完整 claim、confidence、basis、`evidence_ids` 及其引用的原始 Diff 片段；
- Review Focus 的完整 claim、question、confidence、basis、`evidence_ids` 与 counter-evidence；
- `evidence_catalog`：所有候选实际引用的 `EV-HUNK-*` 原始 Diff 片段，以及 `REQ-SOURCE` 需求原文。

因此 owner 可以仅凭一个匿名 JSON，逐 requirement 标记 `pass`、`fail` 或 `unsure`，而无需访问仓库、
session 或反向索引。
