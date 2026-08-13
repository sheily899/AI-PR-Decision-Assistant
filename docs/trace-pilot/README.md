# End-to-End Trace Pilot 标注说明

本目录用于 case-001、case-003、case-010 的小范围、盲化语义对齐试验。它尚不是正式 KPI，
也不得与 n=23 聚合报告混合。

## 标签快照边界

本目录的现有 `case-003` 材料绑定的是原子性迁移前的单条聚合 `GT-REQ-001` 快照。2026-08-14
后，正式业务语义 Ground Truth 已将该 case 拆为三条原子 requirement，并将 n=23 总数从 23 条
迁移为 32 条。因此本目录中的旧 trial 只能保留为“旧聚合标签下的盲化流程可行性记录”，不能用于
新版逐 requirement `End-to-End Trace Coverage` 的语义对齐或计分。新版对齐必须重新生成匿名化包。

## 文件边界

| 文件 | 使用者 | 说明 |
|---|---|---|
| `blind-package.json` | 独立裁决者 | 六条随机化样本；只包含冻结 GT、候选输出及相关代码证据。 |
| `blind-responses.json` | 独立裁决者 | 空白回收表；不得预填命中结论。 |
| `gt-atomicity-review.json` | 未查看模型输出的 GT 标注者 | 只审核冻结 requirement 是否原子；不得与 session 输出一起打开。 |
| `maintainer-source-index.json` | 数据维护者 | `BLIND-*` 到 case/mode/session fingerprint 的反向索引。**不得交给裁决者。** |

## 裁决规则

对每条 `GT-REQ-*` 分别填写：

- `requirement_matches`：哪些 `PRED-REQ-*` 在语义上识别了该 GT requirement；
- `supported_mapping_ids`：哪些 `PRED-MAP-*` 的实际代码证据支持该 GT requirement；
- `supported_focus_ids`：哪些 `PRED-FOCUS-*` 同时由该 requirement 与正确 mapping 触发；
- `notes`：给出可复核理由。空数组表示未命中，不得用猜测补齐。

`PRED-MAP-*` 是本标注包内的临时 ID，因为当前正式 Mapping artifact 尚无稳定 claim ID；它不能
回写成生产 ID，也不能跨 session 使用。

## 可重复生成

```powershell
python -m pr_decision.evaluation.trace_coverage `
  --project-root . `
  --template docs/trace-alignment-pilot-template.json `
  --output-dir docs/trace-pilot `
  --seed trace-pilot-v1
```

重新生成会覆盖空白回收表。已有人工裁决结果必须先另行保存并通过 validator 校验。
