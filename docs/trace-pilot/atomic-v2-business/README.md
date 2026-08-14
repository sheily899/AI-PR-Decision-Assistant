# 业务语义 Atomic V2 对齐试点

本目录是面向产品定位的 End-to-End Trace Coverage 盲化试点包。它只抽取
`datasets/business-semantics/` 中业务规则更明确的 L1 case：

- Saleor 促销/结算规则：checkout/order promotion predicates、规则类型隔离、折扣语义；
- Saleor 退款/支付状态：transaction-based refund status 与 charge balance reporting。

抽样目标是验证 ReviewLens 在“正式需求文档 + 业务 Diff”场景下，是否能形成：

```text
Explicit Requirement -> Correct Code Evidence -> Supported Review Focus
```

这比历史 `docs/trace-pilot/atomic-v2/` 试点更贴近产品定位。旧目录保留为机制验证与审计历史，
其中针对旧第 7 条的人工判断仍维持原语境，不迁移到本目录。

## 文件说明

| 文件 | 用途 |
|---|---|
| `blind-package.json` | 匿名化的 GT、候选 requirement/mapping/focus 与原始证据。 |
| `blind-responses.json` | 空白回收表；每条 GT requirement 需要填写 requirement、mapping 与 focus 三段对齐。 |
| `rubric-v2.md` | 当前冻结的 6 维 PASS / FAIL / UNSURE 盲审标准。 |
| `maintainer-source-index.json` | 维护者反向索引，包含 case 与运行模式，不得交给盲审者。 |
| `gt-atomicity-review.json` | 当前 n=23 的原子性审核表；不用于本次 prediction-to-GT 对齐。 |

## 可重复生成

```powershell
$env:PYTHONPATH = 'src'
.\.venv\Scripts\python.exe -m pr_decision.evaluation.trace_coverage `
  --project-root . `
  --template docs/trace-alignment-pilot-atomic-v2-business-template.json `
  --output-dir docs/trace-pilot/atomic-v2-business `
  --seed trace-pilot-atomic-v2-business
```

本目录当前包含 4 个匿名 session、10 条原子 GT requirement 判断。它仍是标注准备物，
不是正式指标结果；只有回收并冻结独立语义对齐后，才能计算 End-to-End Trace Coverage。

## 当前裁决状态

`blind-responses-independent-agent-draft.json` 是一次隔离子 Agent 三环草案。该裁决者被限制只能读取
`blind-package.json` 与 `blind-responses.json`，并按固定 rubric 逐 GT requirement 判断
requirement、mapping 与 focus 三环。结果显示 10 条原子判断中仅 1 条形成完整 E2E trace。

下一轮裁决使用 `rubric-v2.md`：它将旧的三环判断拆分为 Requirement Match、Mapping Relevance、
Mapping Evidence Sufficiency、Focus Quality、Focus Grounding 与 Strict E2E 聚合，避免让 Mapping
失败自动污染 Focus Quality 判断。

`blind-responses-independent-agent-v2-draft.json` 是按 `rubric-v2.md` 重新裁决的隔离子 Agent 草案。
V2 结果仍显示 Strict E2E 为 1/10，但能进一步区分：Requirement Match 4/10、Mapping Relevance
5/10、Mapping Evidence Sufficiency 2/10、Focus Quality 2/10、Focus Grounding 1/10。

以上 draft 文件只能作为 AI adjudication 和后续人工复核材料；它们不是 human-calibrated KPI，也不能
直接替代正式盲审冻结结果。
