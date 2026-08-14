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
