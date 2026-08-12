# 业务语义 Benchmark 分层评估报告

> 本报告基于 DeepSeek V4 Pro 生成的真实三 Agent Session，使用既有的确定性词法代理指标重新评分。它不是人工 Reviewer 时间实验，也不是统计显著性检验。

## 评估范围与纪律

- 数据集：`datasets/business-semantics/manifest.jsonl`，23 个冻结的公开 PR case。
- Session：`storage/evaluation/sessions-business-semantics/`，每个 case 的 Diff-only 与 Requirement+Diff 独立运行，共 46/46 个完整 Session。
- L1：12 个 case；Requirement+Diff 的需求文本来自经人工核验并冻结的独立 GitHub Issue/design source。
- L2：11 个 case；Requirement+Diff 的需求文本为 PR description。
- Diff-only：两个子集均按运行时 Context Resolver 判定为 L3；Requirement+Diff 的运行时等级与数据集声明完全一致（12 个 L1、11 个 L2）。
- 所有 46 个 Session 都通过现有 schema、evidence 和质量门禁读取；无 failed case。保留了 19 个保守降级 run，全部位于 Diff-only（L1 8 个、L2 11 个），没有因低置信度而从统计中剔除。

样本量提醒：L1 子集 n=12、L2 子集 n=11，均只是方向性证据，不能作为统计显著结论。Focus Recall@3 仍是词法代理，不能等同于语义命中率。

## 分层结果

| 子集 | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | Schema Failure Rate |
|---|---|---:|---:|---:|---:|---:|
| L1（n=12） | Diff-only / L3 | 0.012 | 0.395 | 0.019 | 1.000 | 0.096 |
| L1（n=12） | Requirement+Diff / L1 | 0.773 | 0.303 | 0.197 | 1.000 | 0.083 |
| L2（n=11） | Diff-only / L3 | 0.033 | 0.470 | 0.000 | 1.000 | 0.045 |
| L2（n=11） | Requirement+Diff / L2 | 0.727 | 0.420 | 0.188 | 1.000 | 0.041 |
| 全部（n=23） | Diff-only / L3 | 0.022 | 0.431 | 0.010 | 1.000 | 0.072 |

### L1：正式需求文档 vs Diff（n=12）

| 指标 | Requirement+Diff | Diff-only | 相对趋势 | 分项判断 | 外部参照 |
|---|---:|---:|---|---|---|
| Requirement Recall | 0.773 | 0.012 | improved (+0.761) | `competitive` | TraceLLM 校准阶段目标 0.35–0.40 |
| Mapping Precision | 0.303 | 0.395 | regressed (-0.092) | `directional_gap` | CoEST contextual range 0.35–0.58 |
| Focus Recall@3 | 0.197 | 0.019 | improved (+0.178) | `no_external_reference` | 无可靠绝对外部参照；词法代理 |
| Evidence Validity | 1.000 | 1.000 | unchanged | 不适用三档能力判断 | 现有 evidence audit |

正式、独立来源的需求文本带来了非常大的 Requirement Recall 增量，但没有同步提升 Mapping Precision；映射反而下降 0.092。故这批数据支持“正式需求文本明显帮助识别需求点”，不支持“正式需求文本已证明能稳定改善需求到代码的映射”。

### L2：PR 描述 vs Diff（n=11）

| 指标 | Requirement+Diff | Diff-only | 相对趋势 | 分项判断 | 外部参照 |
|---|---:|---:|---|---|---|
| Requirement Recall | 0.727 | 0.033 | improved (+0.694) | `competitive` | TraceLLM 校准阶段目标 0.35–0.40 |
| Mapping Precision | 0.420 | 0.470 | regressed (-0.050) | `directional_gap` | CoEST contextual range 0.35–0.58 |
| Focus Recall@3 | 0.188 | 0.000 | improved (+0.188) | `no_external_reference` | 无可靠绝对外部参照；词法代理 |
| Evidence Validity | 1.000 | 1.000 | unchanged | 不适用三档能力判断 | 现有 evidence audit |

L2 的方向与 L1 一致：PR description 也大幅改善需求点识别和词法 Focus 覆盖，但没有改善、且轻微降低了 Mapping Precision。它与原开源维护型 n=11 同构，因而可用于跨领域比较；但受远程模型无固定 seed 的重采样噪音影响，不能把微小差异解释为精确效应量。

### 全部业务语义 case 的 Diff-only 基线（n=23）

该组不是“需求输入消融的结论组”，而是业务语义改动在无作者需求时的基础难度观察。为复用既有分项框架，以下以原开源维护型 n=11 的 Diff-only/L3 数值作为相对基线；不将其解释为业务场景的绝对达标线。

| 指标 | 业务语义 Diff-only | 维护型 Diff-only | 相对趋势 | 分项判断 |
|---|---:|---:|---|---|
| Requirement Recall | 0.022 | 0.025 | regressed (-0.003) | `directional_gap` |
| Mapping Precision | 0.431 | 0.388 | improved (+0.043) | `directional_gap` |
| Focus Recall@3 | 0.010 | 0.019 | regressed (-0.009) | `no_external_reference` |
| Evidence Validity | 1.000 | 1.000 | unchanged | 不适用三档能力判断 |

无需求输入时，两条轨道的 Requirement Recall 和 Focus Recall@3 都极低；业务语义的 Mapping Precision 略高，但不足以抵消前两项的低值。因此没有证据表明业务 PR 在 Diff-only 条件下整体更容易或更难，只能说其需求识别同样高度依赖作者提供的语义上下文。

## 跨轨道对比

原开源维护型 Benchmark 采用最新可比的 `evaluation-report-pro-toolloop-final-l3.json`（n=11，运行时 Diff-only=L3）的结果。该对照和业务语义 session 均使用当前评分口径；它仍是不同批次的远程模型运行，不能用于严格的因果归因。

| 轨道 / 子集 | 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---|---:|---:|---:|---:|
| 原开源维护型（n=11） | Diff-only | 0.025 | 0.388 | 0.019 | 1.000 |
| 原开源维护型（n=11） | Requirement+Diff / L2 | 0.245 | 0.662 | 0.167 | 1.000 |
| 业务语义 L1（n=12） | Diff-only | 0.012 | 0.395 | 0.019 | 1.000 |
| 业务语义 L1（n=12） | Requirement+Diff / L1 | 0.773 | 0.303 | 0.197 | 1.000 |
| 业务语义 L2（n=11） | Diff-only | 0.033 | 0.470 | 0.000 | 1.000 |
| 业务语义 L2（n=11） | Requirement+Diff / L2 | 0.727 | 0.420 | 0.188 | 1.000 |

### 回答三个产品问题

1. **业务规则类改动是否更容易被识别？** 结论是分化的，而不是单向的。业务语义 L1/L2 的 Requirement+Diff Requirement Recall（0.773/0.727）明显高于维护型 L2（0.245）；但 Mapping Precision（0.303/0.420）明显低于维护型（0.662）。因此，模型在业务语义文本下更容易复述或识别规则，却更难把规则准确落到正确代码文件；不能把高 Recall 表述为端到端审查能力更强。

2. **真实 L1 的增量价值是否比 L2 更明显？** 只对需求点识别而言，是：L1 的 Requirement Recall 增量为 +0.761，高于 L2 的 +0.694。但这一优势没有延伸到 Mapping Precision（L1 -0.092，L2 -0.050）或 Focus Recall@3（L1 +0.178，L2 +0.188）。所以可以主张“真实 L1 对需求识别具有更强的方向性增益”，不能主张“L1 对整体 Review 结果有更强、已验证的增益”。

3. **对企业业务 PR 定位意味着什么？** 业务语义轨道验证了产品最关键的一半价值：当用户提供真实、可审计的需求来源时，Requirement Interpreter 能识别更多明确规则。但业务 PR 的“规则 → 实现位置”仍是当前瓶颈，且比维护型 Benchmark 更弱。MVP 应被定位为带证据链的审查准备工作台，帮助 Reviewer 查看需求与变更，而不是宣称已可靠完成企业业务规则覆盖判断。

## 工具与质量观察

46 个 session 的累计 StructuredAction schema failure rate 为 13/160（8.125%）；评分阶段没有失败。Change Mapper 实际发生 9 次 accepted 工具调用：`check_control_nearby` 8 次、`find_callers` 1 次。该观察证明工具在业务语义轨道中会被触发，但本报告没有 no-tools 对照，不能据此主张工具带来指标增益。

## 局限与最终数据评估边界

- n=12 与 n=11 都只是方向性证据，非统计显著结论。
- Requirement Recall 与 Focus Recall@3 均为词法代理；尤其 Focus 的语义命中可能被低估。
- “L1/L2”是需求来源可审计等级，不是需求质量、Diff 难度或模型输出正确性的完整排序。
- 跨轨道比较包含不同仓库、不同改动大小与远程模型重采样噪音；不能精确归因给来源等级或领域本身。
- 业务语义 Benchmark 在此冻结为独立评估轨道；后续不再通过新增 case 改变本报告结论。
