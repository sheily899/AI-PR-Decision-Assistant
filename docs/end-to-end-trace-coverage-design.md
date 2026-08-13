# End-to-End Trace Coverage：契约与可计算性验证

日期：2026-08-14

状态：设计、可计算性审计与机械 annotation checkpoint 已完成；尚未冻结原子性/语义对齐，尚未实现评分器或修改 Agent。

## 1. 指标边界

`End-to-End Trace Coverage` 要回答的不是“每个 Agent 各自表现如何”，而是：

> 冻结的显式需求中，有多少真正形成了“需求被识别 → 找到支持它的代码证据 →
> 生成由该需求与代码共同触发的 Review Focus”的完整链路？

主指标的分母固定为冻结的 Explicit Requirement，不使用模型输出数量：

```text
End-to-End Trace Coverage = 完整链路的 GT Explicit Requirement 数
                            ─────────────────────────────
                            全部 GT Explicit Requirement 数
```

任何一环失败，该 GT Requirement 的 `trace_complete` 都为 `false`。多生成 requirement、
mapping 或 focus 不能扩大分母，也不能直接提高得分。

本指标不包含 Semantic Constraint。后者保持独立实验指标，不能重新混入 Explicit
Requirement 的链路覆盖率。

## 2. 契约设计

### 2.1 冻结 GT 链：`TraceGroundTruth`

该契约描述数据集本身的正确链路，不引用任何模型输出：

```json
{
  "trace_annotation_version": "1",
  "case_id": "case-003",
  "label_scope": "explicit_requirement",
  "requirements": [
    {
      "gt_requirement_id": "GT-REQ-001",
      "statement": "...",
      "atomicity": "atomic | composite",
      "gt_mapping_ids": ["GT-CODE-001"],
      "gt_focus_ids": ["GT-FOCUS-001"]
    }
  ],
  "mappings": [
    {
      "gt_mapping_id": "GT-CODE-001",
      "gt_requirement_ids": ["GT-REQ-001"],
      "file_path": "path/to/file.py",
      "line_start": 1,
      "line_end": 10,
      "support_relation": "supports"
    }
  ],
  "focuses": [
    {
      "gt_focus_id": "GT-FOCUS-001",
      "gt_requirement_ids": ["GT-REQ-001"],
      "gt_mapping_ids": ["GT-CODE-001"],
      "question": "..."
    }
  ],
  "frozen_before_model_run": true
}
```

约束：

- 每个 `gt_requirement_id` 必须至少连接一个 GT mapping；
- 每个 GT focus 必须同时连接 Requirement 和 Mapping；
- 引用必须无悬空 ID；
- `atomicity=composite` 的需求不能直接用于细粒度漏斗解释；应先拆成原子需求，或明确
  只报告 case 级主链覆盖；
- GT focus 必须具有稳定 ID，不能依赖数组下标作为长期标识；
- 所有关系必须在模型运行前冻结，不能根据输出补写“更容易匹配”的 GT 内容。

### 2.2 预测链：`PredictedTrace`

系统产物需要保留上游稳定 ID，不能只复制文本：

```json
{
  "predicted_requirement_id": "REQ-1",
  "mapping_claim_ids": ["MAP-1"],
  "focus_ids": ["FOCUS-1"],
  "requirement_evidence_ids": ["EV-REQ-INPUT"],
  "code_evidence_ids": ["EV-HUNK-005"]
}
```

必要条件：

- Mapping claim 必须显式保存其消费的 `predicted_requirement_id`；
- Risk focus 必须显式保存其消费的 requirement ID 和 mapping claim ID；
- evidence IDs 仍需保留，但不能代替语义关系 ID；
- `EV-REQ-INPUT` 只表示“来自整份需求输入”，不能证明它对应哪一条 GT Requirement；
- `EV-HUNK-*` 只表示位置存在，不能证明该 hunk 支持某条 requirement。

这些字段属于未来评分所需的关系契约。本轮不修改 Agent 或 Schema。

### 2.3 预测到 GT 的对齐：`TraceAlignment`

GT ID 与模型 ID 不同，必须有显式对齐记录：

```json
{
  "case_id": "case-003",
  "mode": "requirement_diff",
  "session_fingerprint": "sha256:...",
  "gt_requirement_id": "GT-REQ-001",
  "predicted_requirement_ids": ["REQ-1", "REQ-2", "REQ-3"],
  "requirement_match": "matched | missed | ambiguous",
  "supported_mapping_claim_ids": ["MAP-1", "MAP-2"],
  "supported_focus_ids": ["FOCUS-1", "FOCUS-2"],
  "alignment_basis": "frozen_rule | blinded_human_adjudication",
  "notes": "..."
}
```

不能使用以下捷径：

- 不能因为两个 claim 都引用 `EV-REQ-INPUT` 就判定为同一需求；
- 不能因为 mapping 文件路径命中 GT 文件就认定语义支持成立；
- 不能使用当前 `lexical_recall` 阈值作为确定性语义对齐；
- 不能让同一个模型 Judge 同时生成输出并决定自己是否命中 GT；
- 不能在看见某一模式表现后，针对该模式调整对齐关系。

如果采用人工对齐，必须将 Diff-only 与 Requirement+Diff 的输出匿名化、随机排序后审核，
固定 rubric 并保存 `session_fingerprint`。计算过程可以是确定性的，但结论应诚实称为
“frozen human-adjudicated GT metric”，不能伪装成无需人工判断的纯自动指标。

## 3. 逐需求判定结构

```json
{
  "gt_requirement_id": "GT-REQ-001",
  "requirement_detected": true,
  "mapping_supported": true,
  "focus_generated": true,
  "focus_evidence_complete": true,
  "focus_grounding_status": "pass | fail | not_reviewed",
  "trace_complete": true,
  "failure_stage": null
}
```

判定规则：

```text
trace_complete =
    requirement_detected
    AND mapping_supported
    AND focus_generated
    AND focus_evidence_complete
```

其中：

- `requirement_detected`：存在已对齐到该 GT Requirement 的系统 requirement；
- `mapping_supported`：已对齐的 mapping claim 引用了正确代码范围，且关系标注确认代码
  对该 requirement 是 `supports`，不是“同 PR 中相关”；
- `focus_generated`：Top 3 中存在已对齐到该 GT Requirement 的 focus；
- `focus_evidence_complete`：该 focus 沿同一预测链引用 Requirement 与实际采信的 Code
  Evidence；
- `focus_grounding_status` 不进入 Level A 主公式。若要求其为 `pass`，指标应另称
  `Owner-Validated E2E Trace Coverage`，属于 Level B。

`failure_stage` 取第一个失败阶段：

```text
requirement_missed | mapping_missing | mapping_unsupported |
focus_missing | focus_evidence_incomplete
```

## 4. n=23 GT 关系审计

对 `datasets/business-semantics/` 全部 23 个 case 的静态审计结果：

| 检查项 | 结果 |
|---|---:|
| case 总数 | 23 |
| 所有 GT Requirement 至少被一个 GT Mapping 引用 | 23/23 |
| 所有 GT Requirement 至少被一个 GT Focus 引用 | 23/23 |
| 所有 GT Focus 同时引用 GT Requirement 与 GT Code | 23/23 |
| GT Focus 中不存在悬空 GT Code ID | 23/23 |
| 含多条 GT Requirement 的 case | 0/23 |
| 含多条 GT Mapping 的 case | 0/23 |
| 每个 case 恰好 1 Requirement / 1 Mapping / 1 Focus | 23/23 |

结论：现有 GT 已经有显式的 `GT-REQ → GT-CODE → GT-Focus` 主链，数据结构不是三张
互不关联的列表。但它只验证了单链、聚合标签场景，没有覆盖多 requirement、多 mapping、
多 focus 的真实多对多关系。

当前 `FocusLabel` 没有稳定 focus ID；其身份只能由数组位置隐式表示。正式实现前应增加
`GT-FOCUS-*`，否则后续插入或重排 focus 会改变关系含义。

## 5. 三个 case 的可计算性验证

### 5.1 case-001：L1，模型重命名与权限一致性

GT 链：

```text
GT-REQ-001
  → GT-CODE-001 django/contrib/auth/management/__init__.py
  → 当前唯一 GT Focus
```

Requirement+Diff session：

- Requirement Interpreter 输出 `R1`，文本与 GT Requirement 高度一致；
- Mapping claim 引用 `EV-HUNK-004`，该 hunk 对应 GT 文件；
- `F1` 同时引用 `EV-REQ-INPUT` 与 `EV-HUNK-004`。

判断：该 case 的完整链在人工阅读下清晰成立，适合作为正向 contract fixture。但当前
产物没有 `R1 → mapping claim → F1` 的显式关系字段；如果不增加对齐标注，代码只能通过
复制文本和 evidence ID 推断，仍不属于严格确定性计算。

Diff-only session 只产生低置信度通用占位需求，且没有 Top Focus，应在
`requirement_missed` 阶段停止。这说明漏斗能够区分“有真实需求输入”带来的链路增益。

### 5.2 case-003：L1，促销规则、类型隔离与折扣语义

GT 只有一条复合需求：

```text
predicates + catalogue/order 类型隔离 + discount semantics
```

Requirement+Diff session 将其拆为 `REQ-1`、`REQ-2`、`REQ-3`，并生成三条 mapping 和
三个 focus。GT mapping 却只标注一个文件位置。

判断：该 case 可以计算“聚合 GT 主链是否至少走通一次”，但不能诚实计算三个子需求各自
的 E2E Coverage。如果把任意一个子 claim 命中当作整个 GT Requirement 完成，会高估
Coverage；如果要求三个全部命中，又是在事后为复合 GT 发明判定规则。

正式计算前必须二选一：

1. 将 `GT-REQ-001` 在不参考模型输出的前提下拆为三个原子 GT Requirement，并分别冻结
   mapping/focus 关系；这是推荐方案；
2. 保留复合标签，但只报告 case-level `composite_trace_covered`，不得与原子 requirement
   Coverage 混合聚合。

### 5.3 case-010：L2，审批状态重入与通知

GT 链是一条原子业务规则，系统也输出一个 requirement、一个 mapping 和一个 focus。
mapping 引用了实现与测试两个 hunk，focus 同时引用 Requirement 与两段 Code Evidence。

判断：语义链清晰，适合作为 L2 正向 fixture。但系统 requirement 的 statement 只写
“重新进入审批时发送邮件”，更细的“历史 completed action 不得阻止新 action”出现在
acceptance criteria 中。仅比较 statement 会误判遗漏；正式对齐必须把 requirement point
的 statement 与 acceptance criteria 作为一个整体判断。

Diff-only 同样只产生通用低置信度占位需求且无 Top Focus，应在第一阶段停止。

## 6. 三步验证结论

### 已确认

- `TraceGroundTruth` 可以复用现有 `requirement_evidence_ids` 和 focus `evidence_ids`；
- n=23 的 GT 主链 23/23 结构完整，无悬空引用；
- case-001 与 case-010 能作为单需求正向 fixture；
- case-003 证明复合 GT 会破坏逐 requirement 的严格解释；
- Diff-only session 在三个样本中都没有形成 GT 对应 Top Focus，漏斗定义能够表达这种失败。

### 尚未满足

- GT focus 缺少稳定 ID；
- 所有 n=23 case 都只有一条聚合 GT requirement，未验证多对多链路；
- Mapping/Risk 没有保存上游 requirement/mapping ID；
- 系统输出与 GT 之间没有冻结的语义对齐关系；
- 当前 lexical matching 只能作为 diagnostic proxy，不能支撑“确定性 E2E”主张。

### 对下一步的约束

正式实现评分器前，应先完成一个独立的 annotation checkpoint：

1. 为 GT focus 增加稳定 ID；
2. 审计并拆分复合 GT requirements，过程不得查看模型输出；
3. 冻结每条原子 GT Requirement 的 mapping/focus 关系；
4. 决定 prediction-to-GT 对齐采用可验证规则还是盲化人工裁决；
5. 先在 case-001、case-003、case-010 上冻结 alignment fixture；
6. fixture 通过双人或 owner 二次复核后，再实现指标函数。

在这些关系补齐前，可以展示“结构化 Evidence Link Completeness”，但不能称为
`End-to-End Trace Coverage`，因为前者只证明链条字段存在，后者要求每一环在语义上正确。

## 7. Annotation checkpoint 实施结果

2026-08-14 已完成不会引入事后语义判断的机械部分：

- `RequirementLabel.atomicity`、`FocusLabel.evidence_id` 与
  `ground_truth.trace_annotation_version` 已加入统一数据契约，并保持旧轨道向后兼容；
- 业务语义 n=23 已全部启用 trace v1，每个现有 GT Focus 获得稳定 `GT-FOCUS-001`；
- validator 已强制检查 ID 唯一性、Requirement→Mapping/Focus 可达性，以及 Focus 引用 Mapping
  与 Requirement 的关系一致性；
- case-001、case-003、case-010 的 Diff-only/Requirement+Diff 共六条 session 已生成
  `docs/trace-alignment-pilot-template.json`，模板绑定三份 artifact 的组合 SHA-256，并只记录现有
  predicted IDs；
- Mapping claim 仍无稳定 ID，模板明确记录 `mapping_claim_ids_available=false`，未使用数组下标伪造
  标识。

尚未完成且不得越界解释的部分：

- 23 条 GT requirement 的 `atomicity` 当前均为 `pending_independent_review`。这是刻意的测量门禁：
  当前执行者已看过部分模型输出，不能把事后拆分结果包装成 output-blind 冻结标签；
- 六条 pilot template 的状态均为 `pending_blind_adjudication`，没有 `matched/missed`、mapping support
  或 focus support 结论；
- 因此当前仍不能计算或发布正式 End-to-End Trace Coverage。下一步必须由未接触对应模型输出的
  独立标注者先基于需求来源与初始 patch 审核原子性，再对匿名化 session 做语义对齐；若无法满足
  该隔离条件，应停止在结构完整性报告，而不是降低冻结标准。

### 7.1 盲化裁决包

六条 pilot 已生成可重复、固定 seed 的盲化包，位于 `docs/trace-pilot/`。裁决者只应收到
`blind-package.json` 与 `blind-responses.json`：其中 case、运行模式、原始系统 ID、session 路径和
fingerprint 均被隐藏，A/B 顺序按固定 seed 随机化。`maintainer-source-index.json` 单独保存反向映射，
不得交给裁决者；`gt-atomicity-review.json` 又是另一条隔离轨道，只能由未查看模型输出的 GT 标注者
填写。回收 validator 要求每个 `BLIND-*` 恰好一份答卷，并拒绝任何不在对应包内的 prediction ID。

当前执行者没有填写任何语义结论。该产物完成的是“可以开始独立标注”的实验基础设施，不是指标结果。
