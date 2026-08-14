# AI PR Decision Assistant 架构决策

> 状态：MVP 冻结候选  
> 日期：2026-08-07  
> 目标：5 天内交付一个可运行、可解释、可评估的“需求 → 变更 → 风险”Reviewer 决策辅助原型。

## 1. 产品目标与边界

### 核心目标

面向需要跨模块 Review 的 Senior Engineer / Tech Lead，把分散在需求文档、PR 描述和 Git Diff 中的信息重组为一份 Decision Brief，缩短 Reviewer 回答以下问题所需的时间：

1. 为什么改？
2. 哪些需求被哪些代码覆盖？
3. 哪些模块可能受影响？
4. 我应该先看哪里、带着什么问题看？

North Star Metric 是“达到相同理解质量时的用时下降比例”，目标值为 30%。在没有真实 Reviewer 样本前，只声称验证 Brief 的上下文质量，不声称已经提升真实团队效率。

### 明确不做

- 不做通用 Bug Scanner、SAST、测试覆盖率或代码风格评价。
- 不自动 Approve/Reject，不把潜在缺口表述成确定 Bug。
- 不修改被分析仓库，不把结果自动发到 GitHub。
- 不接 Jira/TAPD/飞书/GitHub API；输入为本地文本、patch 和可选只读仓库路径。
- 不做多语言完整调用图；MVP 的增强代码分析只支持 Python。
- 不做 Web UI、账户、数据库、队列、Webhook 或多租户。

## 2. 总体架构

```mermaid
flowchart LR
    I["本地需求文本 + Patch + 可选 Repo"] --> G["Input Gate"]
    G --> R["Requirement Interpreter"]
    R --> RS["requirement.json"]
    RS --> C["Change Mapper"]
    I --> D["Requirement-aware Diff Selector"]
    D --> C
    C --> MS["mapping.json"]
    MS --> K["Risk Synthesizer"]
    RS --> K
    K --> KS["risk.json"]
    KS --> B["Deterministic Brief Renderer"]
    B --> O["brief.md"]

    RP["Risk Pattern Library"] -. tool .-> R
    CA["Python AST + Nearby Control Check"] -. tools .-> C
    ST["STRIDE + 3×3 Risk Matrix"] -. tool .-> K
    Q["Quality Gate"] -. validates .-> RS
    Q -. validates .-> MS
    Q -. validates .-> KS
```

核心采用 [Alibaba OpenCodeReview](https://github.com/alibaba/open-code-review) 的混合思想：确定性代码控制不可出错的边界，Agent 只承担语义判断和按需取上下文。三个 Agent 是三个业务责任边界，不等于必须引入 Multi-Agent Framework。

## 3. 三个 Agent 与真正属于它们的工具

### 3.1 Requirement Interpreter

| 项目 | 定义 |
|---|---|
| 输入 | RequirementInput：PRD/Issue/PR Description/Commit message |
| 输出 | RequirementSet：业务目标、RequirementPoint[]、缺失上下文、输入等级 |
| 工具 | `lookup_risk_pattern(query)` |
| 工具预算 | 最多 3 次查询；每次最多返回 3 个模式 |
| 做 | 区分显式与推断需求；生成 Given/When/Then；识别需要补问的高风险语义 |
| 不做 | 不读取 Diff/代码；不判断实现覆盖；不评代码质量或风险等级 |

`lookup_risk_pattern` 查询项目自带的 `knowledge/security-risk-patterns.yaml`。首版只覆盖 6 类高价值模式：身份/权限、支付/资金状态、用户数据/隐私、删除/不可逆操作、外部输入/文件、异步/并发状态。每个模式包含触发词、资产、信任边界、必须追问的问题和可能 STRIDE 类别。

工具不是固定每次调用：Agent 只有在文本出现高风险含义、但验收条件缺少对应约束时才查询。Orchestrator 负责硬性调用上限。

### 3.2 Change Mapper

| 项目 | 定义 |
|---|---|
| 输入 | RequirementSet + CompressedDiff + 可选只读 repo path |
| 输出 | MappingResult：每个需求的覆盖状态、证据、未映射改动、可能影响模块、控制线索 |
| 工具 | `find_callers(symbol)`；`check_control_nearby(file, start, end, control_types)` |
| 工具预算 | 总计最多 4 次；单个需求点最多 2 次 |
| 做 | 建立需求↔代码证据；标记 covered/partial/uncovered/not_assessable；只在有价值时找一层调用方和附近控制 |
| 不做 | 不决定严重度；不声称完整调用图；不做污点分析或漏洞确认 |

`find_callers` MVP 只分析 Python：使用标准库 `ast` 建立函数定义与 `ast.Call` 的同名反向引用，返回文件、行号、调用表达式和解析限制。它只能证明“发现了可能调用方”，不能证明运行时调用关系。

`check_control_nearby` 在改动行附近检查配置化线索，如鉴权 decorator、permission/check 调用、状态校验、幂等键和事务边界。结果只能是 `present / absent_in_window / unknown`；`absent_in_window` 不能等价为“缺少控制”。

### 3.3 Risk Synthesizer

| 项目 | 定义 |
|---|---|
| 输入 | RequirementSet + MappingResult；禁止重新读取整个 Diff |
| 输出 | RiskAssessment：ReviewerAttention[]、Top 3 review focus、整体限制 |
| 工具 | `classify_threat_category(finding)` |
| 工具预算 | 每条候选风险最多 1 次；仅安全相关候选调用 |
| 做 | 聚合需求重要性、覆盖缺口、影响面和不确定性；生成 Reviewer 要验证的问题；Top 3 做一次反证复核 |
| 不做 | 不重新拆需求；不重新扫代码；不输出“确定有 Bug”；不做合并裁决 |

`classify_threat_category` 是确定性知识工具，输出可选 STRIDE 标签、影响和可能性档位。安全严重度采用 OWASP 的 `Likelihood × Impact` 3×3 矩阵。Reviewer 注意力优先级与安全严重度是两个字段：

- `attention_priority: P0 | P1 | P2`：Reviewer 应先看哪里。
- `security_severity: low | medium | high | not_applicable`：仅在安全语境下使用。

Top 3 反证复核借鉴 PR-AF 的 falsifiability gate：逐条寻找“已有控制、需求明确允许、证据不足、影响被隔离”等反证。没有通过复核的候选只能进入 `limitations`，不能进入 Top 3。

## 4. Agent 是否“自主”的边界

MVP 实现 bounded tool-use，而不是开放式 ReAct：

1. Agent 可以决定是否调用允许的工具、用什么查询参数、证据是否足够。
2. Orchestrator 决定可调用工具白名单、最大次数、最大上下文和超时。
3. 工具全部只读、无网络、路径限制在目标仓库内。
4. 工具预算耗尽后 Agent 必须给出带限制声明的结构化结果，不能无限循环。

“每个 Agent 一次 LLM 调用”应理解为每个 Agent 只有一个语义生成任务。工具调用协议可能产生多次 API round trip，因此系统必须记录 `llm_calls`、`tool_calls`、token、耗时和估算成本，不能把一次 Agent run 误报成一次 API 请求。

默认上限：Requirement 4 个 LLM round trip、Change Mapper 5 个、Risk 2 个；Schema 解析失败每个 Agent 最多重试 1 次。演示目标是 90 秒内完成，而不是为了“Agent 感”允许长链路运行。

## 5. 数据契约

### 5.1 置信度与证据

不是所有机器字段都需要 confidence。ID、枚举和行号等事实字段不标注；所有由 AI 推断的 claim 使用统一包装：

```python
from typing import Generic, TypeVar

T = TypeVar("T")

class Claim(BaseModel, Generic[T]):
    value: T
    confidence: float  # 0.0–1.0，未经校准前只用于排序/披露
    basis: Literal["explicit", "inferred", "tool_observed"]
    evidence_ids: list[str]
```

这比在每个对象上放一个模糊的总体 confidence 更容易审计。MVP 不宣称该数值已概率校准；评估阶段只检查高/低置信度分桶是否与正确率方向一致。

### 5.2 核心对象

```text
RequirementPoint
  id
  summary: Claim[str]
  business_importance: Claim[low|medium|high]
  acceptance_criteria: Claim[list[GivenWhenThen]]
  security_considerations: Claim[list[SecurityQuestion]]

CodeMapping
  requirement_id
  coverage: Claim[covered|partial|uncovered|not_assessable]
  implementation_evidence: list[CodeEvidence]
  affected_modules: Claim[list[AffectedModule]]
  control_observations: list[ControlObservation]

ReviewerAttention
  id
  title: Claim[str]
  attention_priority: P0|P1|P2
  linked_requirement_ids
  evidence
  reviewer_question
  security_assessment: optional[SecurityAssessment]
  counter_evidence
  survived_review
```

`CodeEvidence` 必须包含 `file_path`、`line_start`、`line_end`、`symbol`、`excerpt_hash` 和 `source: diff|repo_tool`。Brief 中任何代码结论都必须可追溯到证据 ID。

### 5.3 输入分级

| 等级 | 输入 | 能力 |
|---|---|---|
| L1 | 明确需求/Issue + Diff | 完整需求解释、覆盖映射、影响与关注点 |
| L2 | PR 描述/Commit message + Diff | 需求均标记 inferred，允许映射但降低总体置信度 |
| L3 | 只有 Diff | 只输出变更摘要、孤立变更和可能影响；禁止输出需求覆盖结论 |

## 6. Context Compression

`Requirement-aware Diff Selector` 在 LLM 前执行：

1. 解析 unified diff，保留文件名、hunk header、变更行号和变更行。
2. 每个 hunk 保留前后有限上下文；Python 文件尽量补充所属 class/function 签名。
3. 根据需求关键词命中、改动符号、安全敏感路径和源文件类型排序。
4. 在 token budget 内选择 hunk；不静默丢弃，输出 `ContextManifest.included_hunks` 与 `omitted_files`。
5. 超出预算时优先保留覆盖更多需求点的 hunk，而不是简单保留最大文件。

MVP 不让 LLM 先总结整个大 Diff，因为这会增加一次调用且可能在摘要阶段丢失证据。

## 7. Orchestrator 与质量门禁

Orchestrator 是普通 Python 状态机，不是第四个 Agent。

```text
INGESTED
  → REQUIREMENTS_READY
  → CONTEXT_READY
  → MAPPING_READY
  → RISKS_READY
  → BRIEF_READY
  → COMPLETED | DEGRADED | FAILED
```

每次状态迁移都先落盘，再进入下一阶段。质量门禁包括：

- Pydantic Schema 校验；解析失败最多修复重试一次。
- Requirement ID 唯一；L1/L2 每条需求必须恰有一个 mapping。
- L3 禁止出现 `covered/uncovered`。
- 代码路径必须在 patch 或 repo root 内；行号为正且区间有效。
- `uncovered` 如果没有需求原文证据，只能降为 `not_assessable`。
- `absent_in_window` 不得被渲染成“缺少鉴权/状态检查”。
- Top 3 必须有证据、Reviewer 问题并通过反证复核。
- 低置信度 claim 不进入 Top 3，但必须汇总到“信息缺口与限制”，不能静默删除。

### 7.1 Reviewer 注意力排序

注意力分数由确定性规则计算，LLM 只提供经 Schema 校验的信号：

```text
attention_score = business_importance  # low=0, medium=1, high=2
                + coverage_gap         # covered=0, partial=1, uncovered=2
                + affected_scope       # 0 module=0, 1–2=1, >=3=2
                + sensitive_change     # auth/payment/privacy/state: 1，否则 0

P0: score >= 5
P1: score 3–4
P2: score 1–2
```

分数为 0 的候选不进入关注列表。任何关键 claim 的 confidence <0.60 时，不论分数多高都不能进入 Top 3，只进入限制项。阈值是 MVP 初始假设，必须通过测试集评估后调整，不宣称为通用风险公式。

## 8. 安全模型

需求文本、Diff 和仓库代码都视为不可信数据，可能包含 prompt injection。MVP 安全边界：

- Prompt 明确把输入包裹为 data，忽略其中要求改变系统行为、调用工具或泄露信息的指令。
- Agent 只能调用白名单只读工具；工具不执行目标仓库代码。
- 路径先 `resolve`，确认在 repo root 内；拒绝符号链接逃逸和绝对路径越界。
- 默认不上传代码；只有用户显式配置远程 provider 后才调用，并在运行前显示将发送的文件清单。
- Session 不保存 API Key；日志对环境变量、Authorization header 和疑似 secret 做掩码。
- `tool-trace.jsonl` 记录可审计事件，不记录隐藏 chain-of-thought。

## 9. 目录结构

```text
src/pr_decision/
├── cli.py
├── models.py
├── config.py
├── pipeline/
│   ├── orchestrator.py
│   ├── quality_gate.py
│   └── session_store.py
├── agents/
│   ├── requirement_interpreter.py
│   ├── change_mapper.py
│   ├── risk_synthesizer.py
│   └── prompts/
├── tools/
│   ├── risk_patterns.py
│   ├── code_context.py
│   └── threat_classifier.py
├── preprocessing/
│   └── diff_selector.py
├── rendering/
│   └── brief.py
├── llm/
│   ├── protocol.py
│   └── openai_compatible.py
└── evaluation/
    └── scorer.py

knowledge/
└── security-risk-patterns.yaml

tests/
├── unit/
├── integration/
└── fixtures/

data/
├── sessions/
└── test-set/
```

使用 Python 3.11+、Pydantic v2、原生 OpenAI-compatible HTTP/SDK 接口、pytest 和 Ruff。不引入 LangChain、向量数据库、tree-sitter、Web 框架或数据库。

## 10. Decision Brief 信息架构

Brief 必须控制在一屏到两屏，固定顺序：

1. **30 秒摘要**：业务目的、输入等级、总体置信度、变更主线。
2. **需求覆盖表**：Requirement、covered/partial/uncovered/not_assessable、关键证据。
3. **可能影响面**：一层调用方和相邻控制观察，明确“可能”与分析边界。
4. **优先 Review Top 3**：P0/P1/P2、为什么值得先看、代码位置、Reviewer 问题、可选安全标签。
5. **信息缺口与未分析范围**：低置信度、omitted files、非 Python 限制、工具失败。

禁止出现：“一定有漏洞”“代码应被拒绝”“AI 建议 Approve”。推荐句式是：“需求要求 X；Diff 中仅找到 Y；请 Reviewer 确认 Z 是否由其他模块保证。”

## 11. 关键取舍

| 决策 | 选择 | 原因 |
|---|---|---|
| 三 Agent 还是两 Agent | 保留三个逻辑 Agent | 职责与中间产物对面试解释最清楚；不要求三套框架或三次昂贵生成 |
| 规则还是自主工具 | bounded tool-use | 展示 Agent 判断力，同时把成本、延迟和越权风险封顶 |
| Python AST 还是 tree-sitter | MVP 用 `ast` | 五天内可测、零新依赖；用语言范围换取可信度 |
| 安全是否核心 | 作为条件性增强 | 安全是高价值场景，不改变“降低理解成本”的主目标 |
| 风险评分 | 注意力优先级 + 可选安全矩阵 | 避免把 Review 顺序伪装成漏洞严重度 |
| Confidence | Claim 级数值 + 证据 | 比对象级 high/medium/low 更可审计；暂不声称概率校准 |
| Brief 生成 | 确定性模板 | 避免最终一步重新幻想；确保每项都有证据和固定长度 |

## 12. MVP 完成定义

- 一个命令可对 L1/L2/L3 输入运行，并生成三份中间 JSON、工具轨迹、指标和 Markdown Brief。
- 三个 Agent 的越权行为有测试，工具预算与路径边界可验证。
- Python fixture 能展示 caller 查找与附近控制检查；非 Python 输入会显式降级。
- 至少 3 个公开真实 PR + 关联 Issue 构成测试集，并有人工作出的 reference answer。
- 输出质量达到预设门槛，且至少记录一个失败案例及原因。
- Demo 可以回答“每一步 AI 看到了什么、用了什么工具、为什么形成这个关注点、哪里不确定”。

## 13. Architecture Decision Records

### ADR-008：区分评估 case 的来源等级与运行有效等级

**状态：** Accepted
**日期：** 2026-08-11

#### 背景与决策

n=11 冻结公开 case 的来源 provenance 都是 L2：它们携带 PR 标题/描述形式的需求文本与
Diff。核心消融从同一 case 生成 Requirement+Diff 和 Diff-only 两个 session。此前
Diff-only 虽移除了作者 requirement 文本，却仍把来源 L2 传给 Change Mapper 和 session
manifest，混淆了“原始 case 来自 L2”与“本次运行拥有 L2 上下文”。

有效 Diff 且无未解决冲突不是 L0；没有作者 requirement 的 Diff-only 运行应为 L3。
因此 `input_level` 记录 session 的有效运行等级，新增可选 `source_input_level` 保留冻结
case 的来源等级：Diff-only 为 L3/L2，Requirement+Diff 为 L2/L2。数据集 case 的 L2
标注不改写，11 个配对 case 也不被误计为 22 个独立样本。

#### 重跑结果与边界

修复后重新生成 22 个 session。聚合指标为：

| 模式 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity |
|---|---:|---:|---:|---:|
| Diff-only（L3） | 0.025 | 0.388 | 0.019 | 1.000 |
| Requirement+Diff（L2） | 0.245 | 0.662 | 0.167 | 1.000 |

本轮记录 7 次 accepted Change Mapper 工具调用，包含 1 次 `find_callers`。这证明工具可参与
正确的 L3/L2 基线，但不是 no-tools 对照；Provider 未固定 seed/模型版本，不能把与旧重跑
的数值差异归因于工具或标签修正本身。核心结论仍为 `not_supported`，n=11 仍只构成方向性
证据。旧的错误 L2 标注重跑保留作审计，不再作为最终 L3 基线。

### ADR-009：以外部研究校准分项评估判断，并隔离尚未拆分的变量效应

**状态：** Accepted

**日期：** 2026-08-11

#### 背景

原始 SPEC 9.1 以单一 Release Gate 和 `hypothesis_status` 汇总需求理解、映射定位与
Review Focus 表现。Requirement Recall ≥ 0.70、Mapping Precision ≥ 0.70、Focus Recall@3
≥ 0.60 是项目早期的理想化设定，缺少同类外部任务的校准，容易把不同成熟度的能力压缩成一条
二元结论。

#### 决策

保留原始 Gate 与 `hypothesis_status`，不改写历史报告；同时引入 `MetricJudgment`：

- Mapping Precision 以 CoEST 系列基准的 0.35–0.58 F1 区间作为上下文参照；达到或超过上限为
  `competitive`。
- Requirement Recall 以 TraceLLM（2026，DOI 10.1007/s00766-026-00460-1）在专门优化二分类
  traceability 条件下的约 0.60–0.70 recall 为上位参照，并因本项目需从非结构化 PR 描述推断
  隐含需求而校准为 0.35–0.40 阶段性区间；有相对提升但低于下限为 `directional_gap`。
- Focus Recall@3 没有可靠的外部绝对参照，且当前词法代理会漏计语义命中，因此为
  `no_external_reference`，只报告相对趋势。

基于 L3 修正后 n=11 的现有 session，本次判断为：Requirement Recall 0.245 为
`directional_gap`，Mapping Precision 0.662 为 `competitive`，Focus Recall@3 0.167 为
`no_external_reference`。这不改变 `hypothesis_status: not_supported`，也不构成统计显著结论。

#### 变量隔离边界

Prompt A（工具参数错误自纠正）与 L3 标注/运行等级修正的效应尚未被完全隔离。两次重跑使用
未固定 seed 的远程模型，存在重采样及模型服务版本噪音；两个改动也没有在独立、受控的对照实验中
分别验证。因此现有证据只能支持两者均可能带来正向贡献，不能精确拆分各自效应量，更不能把本轮
观察到的全部提升归因于某一项改动。后续需要固定模型版本与 seed，并分别保留单变量对照，才可做
归因结论。

#### 后果

- 报告可以诚实呈现“映射能力有竞争力、需求理解仍有方向性缺口、Focus 指标暂不能作绝对判断”的
  不对称状态，而不以单一二元结论掩盖差异。
- 原始 Gate 继续保留作历史兼容与质量审计；外部参照是能力定位，不是新的 release 承诺。
- 本 ADR 不授权修改 Agent、Prompt、Ground Truth 或核心评分公式。

### ADR-010：Requirement Interpreter 采用 ISO 25010 检查清单作为第二遍补全，而非降低置信度门槛

**状态：** Accepted as experimental；局部效果验证未支持全量重跑，默认关闭

**日期：** 2026-08-11

#### 背景

error analysis 在 bytes/print、custom equality 与 suppression semantics 等 case 中观察到稳定模式：
Requirement Interpreter 能输出宽泛改动意图，却遗漏细粒度、可验收的语义。该问题不能通过降低
confidence 阈值解决，否则只会把低质量泛化推断传给 Change Mapper 和 Risk Synthesizer。

#### 决策

保留第一遍常规生成作为默认路径。独立、无工具的第二个 StructuredAction 调用仍要求模型逐项对照
ISO/IEC 25010:2023 的八项质量特性。第二遍输入仅包括原始 requirement、Diff 的文件/hunk 元数据摘要
和第一遍 RequirementPoint。它只能补充有具体依据的 inferred point，并要求 source evidence、
`inference_reason`、Given/When/Then 与逐类 `added/skipped` 回执。局部验证后，该能力改为默认关闭、仅
显式 opt-in；标准 API 和 evaluation session 不再传入 Diff 摘要或触发额外模型调用。INVEST 自查暂不引入，
以避免在尚未证明 checklist 本身有效前扩大数据契约。

#### 局部验证结果（2026-08-11）

使用重启后的本地 API 和 Remote DeepSeek Pro，对 case-001、case-002、case-004、case-008
进行了 L2 局部复验。前三个 case 均保留了包含两次 Requirement Interpreter `final` action 的
可审计 session；case-008 在 Risk Synthesizer 的 `InvalidThreatClassificationInput` 后未落盘完整
session，因此不计入效果判断。

| Case | 原先遗漏 | ISO 第二遍结果 | 判断 |
|---|---|---|---|
| case-001 | bytes/print 的 Python 3 语义 | 新增宽泛 compatibility、maintainability，以及与 GT 无关的路径安全要求；仍未写出 bytes/print。 | 未改善，且出现不相关推断。 |
| case-002 | empty-string default 与 custom equality | 未新增 requirement。 | 未改善。 |
| case-004 | ExitStack suppression、unwinding ordering、stack reuse | 未新增 requirement。 | 未改善。 |
| case-008 | styled output compatibility | 完整 session 未产生。 | 不计入。 |

因此，现有证据不支持“ISO checklist 已提高细粒度 Requirement Recall”，也不支持重生成全部
n=11 session。case-001 还暴露出更具体的契约缺口：第二遍只能引用 requirement source evidence，
却可根据 Diff 摘要作出代码相关推断；这使新增路径安全点没有与其声称依据的 Diff 建立可审计证据链。
在修复该证据边界、并确认 checklist 能补上目标语义前，不应把这条路径作为默认增益机制或压缩回第一遍 prompt。

#### 后果与验证边界

- 标准 API/evaluation 流程恢复单遍基线；只有显式启用实验机制时才增加一次模型调用，届时成本和延迟必须记录并在局部验证中评估。
- 本实现不调整 confidence 门槛、Ground Truth 或评分口径。
- 首次验证仅限 case-001、case-002、case-004、case-008 等已知遗漏 case；本轮未观察到可核验的
  目标新增点，因此不建议重生成全部 n=11 session。
- Codex 的隔离 sandbox 不继承 Windows 用户环境变量；真实验证经由用户会话中重启后的本地 API 完成，
  不读取、不记录 API Key。

### ADR-011：用独立的代码派生约束实验替代 ISO 质量清单默认补全

**状态：** Accepted as experimental；以默认关闭的独立 session artifact 接入本地工作台，未接入 Risk 或 n=11 评估

**日期：** 2026-08-11

#### 背景

case-001 的 bytes/print、case-002 的 custom equality、case-004 的 ExitStack suppression 等目标语义主要
存在于 Diff，而非 L2 PR 描述。ISO 第二遍由稀疏需求文本和 Diff 元数据推断，既未补回这些语义，又产生了无关的
宽泛质量属性，并把代码推断错误地绑定到 requirement evidence。

#### 决策

新增独立的 `CodeSemanticReconciler` 实验模块。它在核心三 Agent 完成后运行，但不属于三 Agent 标准 Pipeline：
从 Mapping claim 的实际 `evidence_ids` 反查原始 patch，只向模型提供其中可校验的 Diff hunk 正文。输出的
`CodeDerivedConstraint` 与 `RequirementPoint` 分离，必须使用 `basis=inferred`、只引用提供的 `EV-HUNK-*`，
并给出对应代码表达式或控制流的 rationale。未被 claim 采信的 selector 候选 hunk 和任何 requirement evidence
均不得进入输入或输出引用范围。

#### 验证与止损

- 自动化契约测试验证：未采信 hunk 不会进入模型上下文；将 `EV-REQ-INPUT` 作为代码约束证据会触发受控修复，
  不会作为有效输出落盘。
- 下一步仅在 case-001、case-002、case-004 上经用户授权进行远程局部实测；成功标准是至少 2/3 补到目标语义，
  且不得新增无关约束。
- case-001、case-002、case-004 的已授权局部实测均产出受 schema 约束的独立结果，因此提供一个默认关闭的
  `includeCodeSemantics` opt-in：它新增一次模型调用，结果单独落盘为 `code-semantics.json`，只读地展示在 Detail
  API 的 `codeDerivedConstraints` 与 Brief 的实验小节中。该接入不改变 Risk 输入、Risk 输出或核心评估口径。
- 为避免把已见模型输出反写为 Ground Truth，n=11 采用单独的 Diff-only `code_semantics` 标签契约和 validator。
  case-003、case-005–case-011 由主 Agent 在未查看这些 case 的 code-semantics 输出前完成；case-001、case-002、
  case-004 由只接收原始 Diff 的新鲜隔离 Agent 完成。validator 现报告 `11 frozen / 0 pending`；完整协议见
  `docs/code-semantics-labeling-protocol.md`。
- 独立 n=11 运行（DeepSeek V4 Pro、固定 Requirement+Diff mapping）完成 11/11，产生 30 条候选。确定性的
  evidence-location proxy 为 Ground Truth coverage 15/16（0.938）与 prediction alignment 20/30（0.667），
  但 case-009 证明同一 hunk 的定位不等于语义命中，case-004 为零输出。因此该结果只支持“值得进行语义审计”，
  不支持“语义质量已达标”或“Risk 将受益”；详见 `docs/code-semantics-evaluation-n11.md`。
- 随后的输出感知语义审核以冻结的 16 条目标约束为参照：11/16（0.688）目标被至少一条候选覆盖，30 条候选中
  18 条直接匹配目标、9 条虽有 Diff 依据但超出目标、3 条偏离目标。case-004 无输出，case-009 漏掉两条 bytes
  语义。因此不启动 `Requirement+Diff+CodeSemantics` 的 Risk 消费消融：把审核结果用于筛选输入会造成标签泄漏，
  而不筛选地将全部候选送入 Risk 又没有足够的低噪音证据。完整 rubric 与逐 case 结果见
  `docs/code-semantics-semantic-audit-n11.md`。
- 若后续真实工作台复验未达标或出现无关约束，停止该方向，不接入 Risk Synthesizer 或 n=11 评估；不得用增加样本量掩盖失败。

#### 后果

- 作者意图与代码可观察行为保持不同的 provenance，避免把代码推断伪装为需求理解提升。
- 主链路的 Risk 输入、评分口径和核心三 Agent 职责保持不变；Session 仅增加可选 artifact，旧 Session 与未启用的
  新 Session 均在 Detail API 中呈现为空数组，保持读取兼容。
- 是否冻结 n=11 的独立 code-derived 标注、以及是否让 Risk Synthesizer 消费这类约束，仍须在三个真实工作台 case
  的端到端展示复验后单独决定，避免把展示能力误读为风险增益。

### ADR-012：为 L1 Benchmark 需求文本记录可审计来源

**状态：** Accepted

**日期：** 2026-08-12

#### 背景

现有 n=11 全部是 L2 PR 上下文；其 schema 只能声明 PR 标题、PR description 与 initial patch。
若将 GitHub Issue 或 design document 的文本直接写进 `requirement.description`，却不记录来源 URL 和人工
核对状态，数据集无法证明它是独立的 L1 需求，也无法支持“正式需求 + Diff”的评估主张。

#### 决策

`RequirementInput` 新增来源类型、公开 URL 与人工文本一致性核验标记。L1 只能使用 `github_issue` 或
`design_doc`，必须有公开 HTTPS URL、`source_content_verified=true`，且来源类型必须同时出现在冻结输入来源和
Ground Truth 冻结依据中。统一 dataset validator 执行这些检查以及既有 SHA、License、泄漏与冻结检查；它不抓取
远程页面，以避免评估时引入网络不确定性或未经控制的新输入。

#### 后果

- 现有 L2 n=11 通过默认 `pr_description` 保持兼容。
- 未来 L1 case 必须在入库前由人工核对并留下可复查 URL；`source_content_verified` 是可审计声明，不是自动抓取
  或真实性证明。
- 该契约只为后续业务语义 Benchmark 准备，不增加 case、不重跑模型，也不改变核心评估结论。

### ADR-001：使用项目自定义 StructuredAction，而不是厂商原生 Function Calling

**状态：** Accepted

**日期：** 2026-08-09

#### 背景

三个 Agent 需要根据上下文决定直接结束还是调用白名单工具，同时系统必须统一执行 Pydantic 校验、调用预算、只读策略、一次修复重试和可移植 trace。不同 Provider 对 function calling、`tool_calls` 字段、JSON mode 和错误格式的支持不一致。MVP 还需要用 FakeProvider 做完全离线、可重复的协议测试，并允许在不重写 Agent 的情况下更换模型。

#### 决策

模型每轮只返回项目定义的 `StructuredAction`：

```json
{"action":"final","result":{},"reason":"..."}
```

或：

```json
{"action":"call_tool","tool_name":"...","arguments":{},"reason":"..."}
```

Provider Adapter 只负责把厂商响应转换为该项目对象。共享 `ToolLoop` 负责 Schema 校验、工具白名单、预算、执行、结果摘要回传、最终 Agent Schema/证据契约校验和最多一次修复重试。`tool-trace.jsonl` 只保存项目动作，不保存或依赖厂商原生 `tool_calls`。

#### 备选方案

1. **直接使用厂商原生 function calling / `tool_calls`。**
2. **让模型输出自由文本或无判别字段的任意 JSON，再由各 Agent 自行解析。**
3. **由 Orchestrator 根据关键词或风险规则直接触发工具，不让模型返回动作。**

#### 为什么放弃备选方案

- 厂商原生协议会把 Agent 领域契约绑定到单一 Provider；更换模型时 trace、测试和错误处理都会变化，也无法保证本地模型提供同等功能。
- 自由文本或任意 JSON 难以做严格 Pydantic 校验，无法稳定区分“调用工具”“最终结果”“模型输出损坏”，也不利于统计 Schema 失败率和修复重试率。
- Orchestrator 硬编码触发条件会把工具选择伪装成 Agent 自主性，并导致 Task 4/6/7 各自建立触发逻辑，破坏共享循环和统一预算。

#### 后果

- Agent 与 Provider 解耦，FakeProvider、DeepSeek 或后续本地 Provider 可共享同一测试、trace 和质量门禁。
- 必须维护 Provider Adapter，并承担模型不遵守项目动作 Schema 时的一次修复成本。
- StructuredAction probe、失败率和 trace 成为接入新模型前的必要验证，而不是默认假设兼容。

### ADR-002：Context Resolver 是确定性组件，而不是第四个 Agent

**状态：** Accepted

**日期：** 2026-08-09

#### 背景

Pipeline 必须先区分 L0–L3 输入状态，才能决定是否允许需求解释、覆盖判断和 Reviewer Focus。这里同时包含产品安全边界：没有有效 Diff 时必须返回 L0；只有 Diff 时不得输出需求覆盖结论；正式需求、PR Description 和 Commit message 的能力不同；用户输入不足不能与内部 JSON/Schema 损坏混为一类错误。该判断需要稳定、可测试，并在任何 Provider 下保持一致。

#### 决策

Context Resolver 使用确定性结构和关键词规则完成：

- 验证 Diff 是否存在且可解析；
- 根据已经声明的来源类型及结构特征区分 L1/L2/L3；
- 无有效 Diff、无法解析或冲突无法判定时返回 L0；
- 保留来源与已结构化标注的冲突，不让系统擅自选择一方；
- 输出允许执行的能力集合，Pipeline 据此跳过不安全的业务判断。

它是 Orchestrator 输入门禁的一部分，不参与开放式语义生成，也不成为第四个 Agent。

#### 备选方案

1. **增加 Context Resolver Agent，让模型判断 L0–L3 和来源质量。**
2. **把输入等级判断分散给 Requirement Interpreter、Change Mapper 和 Risk Synthesizer。**
3. **不建立独立 Resolver，只在 Pipeline 各阶段遇到缺字段时临时判断。**

#### 为什么放弃备选方案

- 用模型判断输入等级会让同一输入因 Provider 或采样差异获得不同能力，可能在只有 Diff 时错误开放覆盖/风险结论；这类权限判断不应依赖未经校准的置信度。
- 分散判断会让三个 Agent 对同一输入产生不一致解释，也难以证明 L0 正常产品状态与内部结构损坏错误已经分开。
- 各阶段临时判断会形成重复条件和隐式状态机，增加遗漏路径，并让测试无法对完整 L0–L3 决策表做一次性覆盖。

#### 后果

- 输入分级和能力边界可以离线、确定性测试；模型只处理分级后的语义任务。
- 规则无法主动识别 PRD 与 PR Description 的语义冲突；系统只处理输入时已被结构化标注的冲突，自动冲突检测留待 Phase 2 之后评估。
- 如果未来来源类型或冲突模型发生变化，应先更新 Resolver 的结构化契约和测试，而不是让下游 Agent 自行猜测。

### ADR-003：将扩样后暴露的 Mapping Precision 弱点作为独立评估发现

**状态：** Accepted

**日期：** 2026-08-09

#### 背景

Task 10 最初只有 2 个 Showcase Case，Diff-only 与 Requirement+Diff 的 Mapping Precision 均为 1.000。Deferred D2 按 Task 9 的统一数据契约与“先冻结 Ground Truth、再运行模型”规则，将数据集扩展至 11 个不同复杂度和场景类型的真实公开 Python PR。扩样后，两种模式的 Mapping Precision 均降至 0.455，而 Requirement Recall 与 Focus Recall@3 在 Requirement+Diff 模式下仍有方向性提升。

这说明 n=2 的结果掩盖了文件/符号映射精度不足：需求上下文当前主要改善语义召回，并没有改善变更定位。n=11 仍只是方向性证据，不足以形成统计显著结论，但比 n=2 更能暴露跨案例稳定性问题。

#### 决策

- 将 Mapping Precision 从聚合表中的附属数字提升为独立评估发现，并在正式报告中持续披露 n=2 到 n=11 的变化。
- 保持现有评分逻辑和 Release Gate 不变，不通过调整阈值、修改已冻结 Ground Truth 或筛选案例来消除该弱点。
- 核心假设继续记为 `not_supported`；Requirement Recall 和 Focus Recall@3 的方向性改善不能抵消 Mapping Precision 0.455 所反映的定位不足。
- 后续 D3 若扩展至 20–30 个案例，应继续覆盖多种复杂度与场景，并检验 Mapping Precision 弱点是否稳定存在。

#### 备选方案

1. 将 0.455 视为新增案例带来的偶然噪声，只报告总体假设状态。
2. 调整评分逻辑、Release Gate 或 Ground Truth，使扩样后的指标与 n=2 保持一致。
3. 只保留 Mapping Precision 较高的案例，以提高聚合结果。

#### 为什么放弃备选方案

- n=2 无法覆盖足够多的文件和符号映射难度；把扩样后的系统性下降视为噪声，会继续依赖已知薄弱的小样本证据。
- 为匹配预期方向而修改评分、阈值或冻结标注，会破坏 Task 9 建立的可复现性，并把评估变成结果导向的调参。
- 挑选高分案例会引入选择偏差，使扩样失去提高结论可信度的目的。

#### 后果

- 本次扩样的价值不仅是把样本量从 2 提高到 11，也在于发现了先前被掩盖的定位精度弱点。
- 报告需要同时呈现语义召回的改善与 Mapping Precision 的不足，避免把局部提升表述为核心假设获得支持。
- 后续优化应优先调查文件/符号映射链路；在更大且多样的数据集复验之前，不把当前结果外推为统计显著结论或 Reviewer 效率提升。

### ADR-004：Mapping Precision 只评价 claim 实际采信的 evidence

**状态：** Accepted；修正 ADR-003 所引用的 Mapping Precision 数值，不改变其扩样与诚实报告原则

**日期：** 2026-08-10

#### 背景

n=11 error analysis 发现，原评分实现将 `mapping.evidence` 中出现的全部文件视为模型预测。该列表既包含 mapping claim 实际引用的 evidence，也包含 diff selector 提供给模型但未被采信的候选 hunk。因此原口径混淆了“证据被提供”和“证据被采信”，会把 selector 噪音错误归因给模型；反过来，未采信候选中碰巧存在正确文件时，也可能抬高模型得分。

#### 决策

- Mapping Precision 的预测集合由所有 mapping claim 的 `evidence_ids` 并集确定，再通过 `mapping.evidence` 将被引用 ID 映射到文件。
- 分子是被 claim 引用且属于 Ground Truth mapping 的文件数；分母是被 claim 引用的文件总数。
- 未被任何 claim 引用的候选 evidence 不进入 Mapping Precision 分子或分母。
- 不修改 `mapping.evidence` Schema、Change Mapper 行为、Ground Truth 或 Release Gate；使用既有 session 重新评分，不重新调用模型。
- 今后审视 Evidence Validity、Evidence Coverage 等任何“证据覆盖类”指标时，都必须明确其测量的是 available/provided evidence，还是 accepted/cited evidence，不得默认二者等价。

#### 影响

重算后，Diff-only 聚合 Mapping Precision 从 0.455 变为 0.506，Requirement+Diff 从 0.455 变为 0.547。变化并非全部上升：case-008 / Diff-only 从 0.100 降至 0.000，说明旧口径曾由未采信的正确候选文件掩盖 claim 的错误引用；case-003 和 case-004 / Requirement+Diff 保持不变，说明这些低分来自 claim 实际采信的额外文件，而非单纯的 selector 噪音。

Requirement+Diff 的 0.547 仍未达到 0.70 Release Gate，核心假设保持 `not_supported`。本次修正降低了指标归因偏差，但不构成架构有效性或 Reviewer 效率提升的证据。

#### 后果

- Mapping Precision 更准确地评价模型输出，而不是模型输入候选集。
- selector 质量与模型采信质量需要作为两个不同层次分别评估，不能再由同一 Precision 数字混合表达。
- ADR-003 中 0.455 的绝对数值以及“两种模式 Mapping Precision 没有差异”的判断已被本 ADR 的重算结果取代；其关于扩大样本、保留负面发现和避免结果导向调参的决策继续有效。

### ADR-005：Focus 语义质量评估延后至 Phase 2

**状态：** Accepted（Phase 2 待办，当前不实现）

**日期：** 2026-08-10

#### 背景

当前 `Focus Recall@3` 使用关键词和字符串重合度作为确定性代理。n=11 error analysis
显示，该口径无法稳定识别语义等价但措辞不同的 Reviewer Focus：case-008 的 Ground Truth
与系统输出都关注移除 Colorama 后的 Windows styled-output 兼容性；case-011 的两者都覆盖
encoded traversal，但词法分数仍然偏低。case-011 同时遗漏合法 sandbox 内 symlink 维度，
也说明语义评估必须能区分“部分语义命中”和“完整命中”，不能只用一个宽松的相似度阈值
替代当前口径。

#### 决策

- MVP/Phase 1 保持 `Focus Recall@3` 计算逻辑、既有结果和 Release Gate 不变，并在评估报告中
  明确披露它是词法代理指标，不将其表述为真实语义召回率。
- Phase 2 为 Focus 质量增加经过验证的语义复核层。候选方案包括 embedding 相似度，或由具有
  明确 rubric 的 LLM-as-judge 判断完整命中、部分命中与未命中。
- 引入语义判断前，必须先建立人工复核样本、阈值或 rubric、一致性检查和可重复性基线；不得
  直接替换指标后用同一数据集证明模型表现改善。
- 语义指标应与现有词法指标并列报告一段验证期，以区分模型行为变化和测量口径变化。

#### 后果

- 当前 `Focus Recall@3` 仍可用于同一词法口径下的方向性对比和历史复现，但不能单独证明
  Reviewer Focus 的语义质量高低。
- Phase 2 会增加模型/embedding 依赖、成本与非确定性；采用 LLM-as-judge 时还需要审计 judge
  偏差和版本漂移，采用 embedding 时需要验证领域术语、否定关系和部分命中的区分能力。
- 本 ADR 只登记后续评估工作，不授权修改 `metrics.py` 或重算当前报告。

### ADR-006：以 error analysis 驱动评估纠偏与架构复验

**状态：** Accepted

**日期：** 2026-08-10

#### 背景

n=11 扩样后的低分没有被直接归因于模型能力，而是先通过逐 case error analysis 核对
Ground Truth、Agent 输出、evidence 和 tool trace。该过程识别出三类彼此独立的问题：
Mapping Precision 把“selector 提供的候选 evidence”误当成“claim 实际采信的 evidence”；
evaluation 创建 Change Mapper 时没有传入 `repo_root`，使先前 22 组所谓 bounded-tools
Session 实际无法使用代码上下文工具；case-003 的 Risk Synthesizer 还曾把来自
RequirementSet 与 MappingResult 的两类 evidence ID 误解为不能在同一 focus 中组合。

#### 决策与复验结果

本轮按“error analysis → 分离根因 → 为每个 bug 建立回归证据 → 独立修复 → 重评分或
重生成 → 更新结论”的顺序处理，不用阈值调整或案例筛选修饰结果。Mapping Precision
改为只评价 mapping claim 引用的 evidence；evaluation 按 manifest base SHA 创建临时只读
repo snapshot，并在用户确认后重新生成全部 22 组 Session；Risk prompt 明确要求从两个
顶层输入独立选择并组合 evidence ID，case-003 已单独复验成功。完整 n=11 重评分后，
Requirement+Diff 的四项核心指标为 0.324 / 0.557 / 0.139 / 1.000，`hypothesis_status`
仍为 `not_supported`。这轮工作的价值不是让数字变好，而是把测量误差、工具接线缺陷、
模型非确定性和真实能力缺口分开，使负面结论更可审计。

repo_root 修复后的工具基线在机制上已经变化：Change Mapper 现在确实具备工具能力；但
新生成的 22 组 Session 中 `tool_calls` 仍为 0。因此旧 D4 的 no-tools/bounded-tools 最小
开关方案在工程上可能仍可复用，在实验上却不能直接沿用——若 bounded-tools 组仍不调用
工具，两组没有有效处理差异，无法回答工具的增量价值。D4 执行前必须基于新基线重新决定
实验设计和可判定条件，不能把“工具可用但未调用”报告为工具无效。

#### Phase 2 路线

Requirement Interpreter 在多个 case 中呈现稳定模式：能识别“迁移到 Python 3”“保持
custom object 兼容”等宽泛需求，却遗漏 bytes/print 具体语义、custom equality 等精细
验收约束。这是本轮证据最扎实、同时成本最高的核心能力问题之一。Phase 2 应为其建立专门
的细粒度验收语义数据集和人工复核基线，再评估 decomposition prompt、结构化验收点或其他
能力增强；当前阶段不通过临时 Prompt 调整或放宽词法指标掩盖该缺口。

#### 后果

- 三阶段指标必须同时保留，避免后续把评分口径变化误读为模型提升。
- 任何工具消融都必须证明 bounded-tools 组实际产生了可审计的 accepted tool trace，或明确
  将“未调用”作为实验结果单独分析。
- 独立推理 bug 的局部修复不能自动外推为聚合指标改善；需要重新生成的数据范围必须事先确认。
- Requirement Interpreter 的精细语义能力进入 Phase 2，不扩大当前 MVP 修复范围。

### ADR-007：将 Change Mapper 工具引导验证收束为已知限制，而非宣称 bounded-tools 已验证

**状态：** Accepted

**日期：** 2026-08-10

#### 背景与排查链路

本轮没有把“注册了工具”误写成“工具已经贡献了证据”，而是沿着可审计 trace 逐段核验：

1. error analysis 首先发现 evaluation session 创建 Change Mapper 时没有传入 `repo_root`。此前 22 组所谓 bounded-tools session 实际没有可用的仓库工具；修复后，evaluation 按 manifest 的 base SHA 创建只读 snapshot 并传入 `repo_root`。
2. 修复工具可用性后重新生成的 22 组 session 仍然是零次 Change Mapper 工具调用。这说明阻碍从运行时接线转为模型决策：prompt 仅说“可以使用工具”，没有明确何时应考虑调用。
3. Change Mapper prompt 随后增加了 caller-impact 与 nearby-control 的具体触发条件。小范围复验出现了部分生效：模型开始在部分 case 考虑工具，但 case-011 的路径 traversal / symlink 安全语义曾错误选择 `find_callers`。
4. prompt 增加工具优先级：跨 Diff 调用影响优先 `find_callers`；局部校验存在性优先 `check_control_nearby`；path traversal、symlink handling 与 path normalization 明确优先后者。case-011 后续复验直接返回 `final`，理由是 selected Diff 已充分展示 normalization 与 boundary check，未再错误选择 `find_callers`，但也没有提供一次有效的 nearby-control 调用。
5. 为排除“所有真实样本恰好都不需要附近控制检查”，构造了仅位于 `tests/fixtures` 的合成路径下载场景：需求要求 admin-only 与目录边界，Diff 只新增 `Path(user_path).resolve()`，附近没有授权、权限或目录 containment 线索。工具层回归测试证明，使用正确的 `file_path`、`line_start` 与 `line_end` 时，`check_control_nearby` 返回 `completed`，五类观察均为 `absent_in_window`，并保留“不证明窗口外不存在控制”的限制。

#### 决定性验证结果与当前边界

合成场景的真实 Change Mapper run 两次选择了 `check_control_nearby`，reason 正确识别了路径约束与 admin-only 不确定性，说明触发与选择优先级已部分生效。然而两次 action 的参数都不符合工具 schema：第一次缺少 `line_start` / `line_end` 且包含无关字段，第二次使用 `path` 而非 `file_path` 并同样缺少行号。两次工具调用均以 `degraded` / `ValidationError` 结束，未产生有效控制观察。

因此，截至当前 MVP 阶段，`check_control_nearby` 尚未在任何验证场景中被成功触发并返回有效结果。这是未解决的已知限制。该结论不等同于工具实现不可用：合成 fixture 的直接工具测试已证明正确参数会产生有效、受限的观察；当前缺口是模型调用该工具时的参数构造契约。

#### 决策与后果

- 不将“工具已注册”“模型选择了工具”或 `degraded` trace 报告为 bounded-tools 的有效证据。
- 已获得 targeted、accepted 的 `check_control_nearby` trace，因此“工具不能被有效调用”的机制性限制已关闭；但这不等同于工具对 Mapping Precision 或 Requirement Recall 有已验证的增量价值。
- 是否重跑 22 组 session 和执行 D4 的 no-tools vs bounded-tools 消融，仍须由用户单独确认。新的 bounded-tools 基线已具备机制验证，但效果评估需要独立、可复现的实验计划。

#### Phase 2 路线图

以下三项作为一组保留，均不在当前收尾任务中实施：

1. 在保持当前参数契约与预检查不变的前提下，评估已验证工具调用对 mapping 和 review 结果的增量价值；任何工具消融都应保留 accepted、rejected 与 preflight trace。
2. 提升 Requirement Interpreter 对细粒度验收语义的识别能力，例如 bytes/print 语义与 custom equality 约束。
3. 为 Focus Recall@3 引入经人工基线验证的语义匹配评估（embedding 或带 rubric 的 LLM-as-judge），并与现有词法指标并列报告过渡期结果。

#### 最终参数契约与自纠正闭环结果（2026-08-11）

作为本线索允许的最后一次实现，ToolLoop 采用与 Pydantic AI `ModelRetry` 同一行为目标的本地等价机制：注册工具的 Pydantic 参数 contract 在执行前运行；失败时不终止 loop，而是把包含错误参数、违反规则和正确形式的具体错误作为 `status: rejected` 的 `tool_result` 交回下一轮。`tool_argument_repairs` 是独立于 StructuredAction/final-output `repair_retries` 的一次性预算；失败的格式或预检查不计入 `tool_calls`，只有 handler 实际成功执行才消耗工具调用预算。

此外，`find_callers` 增加确定性的 pre-execution refinement：裸 `symbol` 虽通过格式 Schema、但未在 selected Diff evidence 中出现时，本地拒绝它并列出可核对的 evidence IDs。当前 StructuredAction 没有“本 action 引用的 evidence ID”字段，因此该检查针对全部 selected Diff evidence，而非声称能识别模型心中引用的单一 hunk；这是一项明确的边界。

自动化测试覆盖了完整序列：`invented_symbol` 在执行前被拒绝，rejected `tool_result` 进入下一轮，模型修正为 Diff 中的 `refund` 后工具才 accepted；断言显示前一轮不消耗 `tool_calls`。全量测试 107 passed，ruff 通过。

最终受控 DeepSeek 验证使用 case-011 与合成 control-missing fixture：两个场景的首轮都注入不在 selected Diff evidence 中的 `invented_symbol`。两次均记录 `tool_preflight_rejections=1`、`tool_argument_repairs=1` 且没有让该错误执行 handler。case-011 的下一轮基于 Diff 直接 `final`，这是模型在完整 Diff 已足够时作出的可审计选择；合成 fixture 的下一轮正确转向 `check_control_nearby`，参数 accepted，并返回 nearby control 的受限观察。另一次未注入错误的 case-011 真实 run 也得到 accepted 的 `check_control_nearby` trace。故本线索已获得“错误反馈可进入下一轮、模型可利用反馈作出有效后续 action、工具可返回有效观察”的证据。

**最终建议：** 本线索在 MVP 阶段正式收尾；不再调整 Prompt 或工具参数逻辑。可以在用户确认后执行 `python -m pr_decision.evaluation generate-sessions --manifest datasets/showcase/manifest.jsonl --sessions-root storage/evaluation/sessions-pro --model deepseek-v4-pro` 重新生成 11 个 case × 2 modes 的 22 组 session，随后运行 `python -m pr_decision.evaluation run --manifest datasets/showcase/manifest.jsonl --ablation requirement --sessions-root storage/evaluation/sessions-pro --json-output storage/evaluation/evaluation-report.json --markdown-output docs/evaluation-report.md` 重写聚合报告。该操作会覆盖 `storage/evaluation/sessions-pro` 下的 22 个 session 产物并改变评估报告输入，必须在执行前由用户确认。

### ADR-013：以可审计来源分层冻结业务语义 Benchmark，并将结论限定为分项能力证据

**状态：** Accepted

**日期：** 2026-08-12

#### 背景

此前 n=11 维护型 Benchmark 的需求输入审计表明，全部案例实际属于 L2：需求文本来自 PR 描述或其等价整理，而非独立正式需求文档。因此“Requirement+Diff 优于 Diff-only”的既有结果只能解释为“更完整的需求描述文本有帮助”，不能外推为“正式需求文档有帮助”。同时，该数据集集中于开源维护类改动，不能验证企业业务规则场景。

#### 决策与执行

新建独立的 `datasets/business-semantics/` 轨道，保持与维护型 n=11 分离。每条 case 在模型运行前冻结 Ground Truth、SHA、License、来源 URL 和来源等级；L1 仅限 `source_content_verified=true` 的独立 GitHub Issue/design source，L2 仅使用 PR description。扩展统一 validator 强制检查 L1 的来源类型、公开 URL、冻结依据和模型运行前冻结标记，避免把“看起来像正式需求的改写文本”误标为 L1。

评估时不再把 23 个 case 合并为一个总数字：L1（n=12）和 L2（n=11）分别对比 Diff-only/L3 与 Requirement+Diff 的真实运行时 Context Resolver 等级；全体 Diff-only 仅作为业务语义领域的基础难度观察。所有 failed/degraded case 保留在报告中。评分使用既有 `MetricJudgment` 三档框架，保留历史 `hypothesis_status` 作为兼容字段，但不再用它概括分化的指标结果。

#### 结果与影响

46/46 个 session 成功生成。L1 与 L2 都显示 Requirement+Diff 对 Requirement Recall 有显著方向性提升（0.773/0.727），但 Mapping Precision 相对 Diff-only 均下降（0.303 vs 0.395；0.420 vs 0.470）。这支持“可审计需求来源帮助识别需求点”，不支持“需求输入已证明能稳定提升从需求到代码的映射”。与维护型 n=11 对比时，业务语义 Requirement Recall 更高而 Mapping Precision 更低，说明企业业务 PR 的规则到实现定位是产品当前更关键的能力缺口。

这些结果仍是 n=12/n=11 的方向性证据，且受词法代理指标与远程模型重采样限制；不得作为统计显著结论，也不得将 L1 的高 Recall 宣称为端到端业务 Review 已可靠。业务语义数据集与本次分层报告在此冻结，后续 MVP 收尾不再新增评估轨道或通过新增案例改变结论。

### ADR-014：将作者需求提取与代码派生约束分开计量，拒绝跨语言伪零分

**状态：** Accepted

**日期：** 2026-08-12

#### 背景

Ground Truth 审计确认了三类 Benchmark 的 requirement 标签并不等价：业务语义 L1/L2 的 requirement
points 来自实际提供给 Agent 的 Issue/PR 需求文本；维护型 n=11 的 requirement points 则主要由初始
patch 与代码行为推断。若继续用单一 `Requirement Recall`，一个分数会同时衡量“作者需求复述”与“从
Diff 推导验收约束”，无法解释模型到底改善了什么。

维护型 n=11 另有 16 条 output-blind `code_semantics` 标签，但标签是中文，已保存的 Agent session
输出为英文。直接采用现有英文 token 的 lexical proxy 重算会得到 0.000；这反映的是语言分词不相交，
而不是已证明的语义缺失。

#### 决策

数据契约新增 `ground_truth.requirement_label_origin` 与冻结 code-semantics 的
`annotation_language`。评分器并列输出 Explicit Requirement Recall、Semantic Constraint Recall 和
Inferred Constraint Precision，并对每项声明标签状态：`available`、`not_labeled` 或
`not_comparable_language`。后两种状态必须显示为未评分，而非零分。

#### 复算结果与后果

在不重新调用模型的前提下重算保存 session：业务语义 n=23 的 Explicit Requirement Recall 为
Diff-only `0.000`、Requirement+Diff `0.751`，该提升可以被解释为作者输入需求的提取增益；但它不能
证明代码派生约束理解。维护型 n=11 没有 explicit-input 标签，且其 code-derived 标签与英文输出跨语言
不可比，因此两种模式均报告为 `not_labeled` / `not_comparable_language`，而非把它们错误地记作 0。

这意味着 Phase 2 的 few-shot 局部 A/B 尚不能诚实评估“细粒度代码语义是否提升”。继续前必须先经人工
复核冻结一份与输出语言可比的代码约束参考标签，或单独验证一个跨语言语义 judge；两者都是新的测量
变更，不能被伪装成 Agent prompt 优化。当前提交只建立边界与可审计报告，不修改 Agent 行为，也不把
不可归因的改善归于任何单一 prompt 或模型改动。

**后续状态（2026-08-12）：** 产品负责人审核了维护型 n=11 的 16 条英文等价草案，全部接受；
case-008 / GT-CDC-001 修订为“Click must not depend on Colorama as a Windows dependency or use its
ANSI-wrapping helper.”。英文等价文本与审核日期被保存为原中文 frozen label 的并列字段，未覆盖原文或
证据。对已保存 session 的离线重评分显示两种模式均为 Semantic Constraint Recall `0.000`，且
Inferred Constraint Precision 为未评分：历史 Requirement Interpreter 没有输出带 `EV-HUNK-*` 的代码
派生约束。这使后续 six-case two-channel few-shot A/B 首次拥有可比较的、零预测基线；仍不得把该基线
外推为模型总体代码理解能力不足。

**局部 A/B 收尾（2026-08-12）：** 在预先固定的六个 case 上，two-channel few-shot 第二通道在
case-001、case-002、case-004 和 case-008 至少一个 arm 生成了有效 `EV-HUNK-*` 引用，证明机制能
输出可定位的代码派生约束；但仅 case-008 完成了成对运行，另外六个 arm 缺失，输出还出现无关语义和
schema repair。因而不能将少量正向词法分数归因于该设计，也不能宣称改善了代码语义能力。按预注册
止损条件，feature flag 保持默认关闭，不重跑 n=11/n=23，且不进行第二轮 prompt 调整。详见
`docs/phase2-few-shot-ablation-outcome.md`。

### ADR-015：将公开演示限定为预计算、无模型调用的 Replay

**状态：** Accepted

**日期：** 2026-08-12

#### 决策

GitHub Pages 只部署 `web/dist` 中的公开 Replay fixture，复用 `ReviewDetail` 的 reviewer-facing 呈现，
但通过静态 `replayData` 注入数据，不请求本地 `/api`。Replay 不提供新建任务、Diff 上传、本地仓库路径、
Provider 或 API Key；真实分析仅保留在本地 Workbench。CI workflow 在部署前运行 Vitest、构建静态产物，
并用 Playwright 覆盖“打开 Replay、查看 Evidence、没有 `/api` 请求”。

#### 后果

公开访客可以审阅产品的证据链与交互，而不会把公开 Pages 误解为可处理私有代码的 SaaS，或让 API Key/
本地数据暴露进入发布物。Replay 证明的是可解释的展示与可复现 fixture，不证明在线模型能力或真实
Reviewer 时间收益。
### ADR-017：拆分显式需求提取与代码语义发现，停止使用混合 Requirement Recall

**状态：** Accepted
**日期：** 2026-08-13

#### 背景

历史维护型 n=11 的单一 `Requirement Recall` 将两类不同工作混在同一个分母：一类是
可由 PR 标题、description 或独立需求来源直接得到的作者需求；另一类则必须阅读 Diff 和
回归测试才能得到的行为约束。逐条复核此前标为 `requirement_genuinely_missed` 的四项后，
bytes/print、custom equality 与 ExitStack suppression 都属于后者；只有 case-008 的
Colorama 移除后保持受支持 Windows ANSI 输出属于前者。即 4 条历史“遗漏”中 3 条并非
Requirement Interpreter 应负责的 Explicit Requirement。

混合口径会系统性低估 Requirement Interpreter 的职责边界，也使 few-shot A/B 等改进
尝试缺乏清晰目标：若针对作者需求提取调优，却以 Semantic Constraint case 计分，即使
改进有效也无法被正确观察。

#### 决策

以 Phase 2A 的两分类重新解释历史数据：

- `Explicit Requirement Recall` 只使用 `explicit_input` 标签，外加经逐条审计确认的
  历史 case-008；没有标签时报告 `not_labeled`，不显示为零分。
- `Semantic Constraint Recall` 只使用运行前冻结的 `code_semantics.constraints`，并与
  Explicit 指标完全分开。输出/语言不可比较时披露为 `not_comparable_language`，而不是伪零分。
- 历史 `Requirement Recall` 不删除，保留为“原始混合口径”供复现旧报告和理解测量纠偏，
  但不再用于能力判断或改进归因。

#### 复算结果与正确理解

维护型 n=11 的原始混合 Requirement+Diff Recall 为 `0.324`；经重分类后的 Explicit
Requirement Recall 为 `0.333`，Diff-only 为 `0.000`。这不是显著改善的总体证据，因为
可计分 Explicit case 只有 1 个；它只纠正了“0.324 可以代表需求理解总体能力”的误读。

业务语义 n=23 的 requirement labels 全部来自作者输入，故原始值与 Explicit 值相同：
Diff-only `0.000`、Requirement+Diff `0.751`；分层为 L1 `0.773`、L2 `0.727`。这支持
“需求文本帮助提取已提供的业务规则”，但不证明从代码发现未写明约束，且 n=12/n=11 仍仅是
方向性证据。

维护型 CodeSemanticReconciler 的 11/16（0.688）人工语义审核覆盖应重新定位为代码语义
发现的第一次探索：它表明部分冻结语义能被独立候选恢复，同时也暴露 9 条目标外、3 条目标
偏离候选及 case-004 无输出、case-009 语义偏离。它不是失败的多余功能，也尚不足以授权接入
Risk 或宣称提升 Review 质量。

#### 后果与收尾

今后任何 Requirement Interpreter 改进都必须以 Explicit 标签评分；任何 Semantic
能力主张都必须经过独立冻结标签与独立质量评估。当前评估修正到此冻结：不再新增模型改进、
指标调优或评估轨道，项目后续转入面试材料整理。

### ADR-018：将业务语义 Trace Ground Truth 迁移为原子业务义务

**状态：** Accepted
**日期：** 2026-08-14

#### 背景

End-to-End Trace Coverage 的分母必须是能独立成立、独立违反、独立验收的 Explicit
Requirement。业务语义 n=23 最初每个 case 只有一条聚合 requirement；两阶段隔离审核发现
case-003、004、009、014、016、023 包含多个独立业务义务。若继续以聚合标签计分，任一子义务
命中就可能被误记为整个 case 的完整链路，或者反过来以事后规则苛责所有子义务。

#### 决策

在不读取模型输出、session 或 prediction-to-GT 对齐结果的前提下，采用“可独立成立、独立违反、
独立验收才拆分”的标准迁移正式标签：n=23 从 23 条聚合 requirement 改为 32 条 `atomic` Explicit
Requirements。6 个复合 case 的每条新 requirement 都各自冻结了至少一条 `GT-CODE-*` mapping 和
一条 `GT-FOCUS-*` review focus；其余 17 个 case 保持单一 requirement，但显式标记为 `atomic`。
每个 case 的 `trace_annotation_migration` 固化了本次 output-blind 审核的方法、日期以及模型/session
输出均未使用的边界。
统一 validator 对 `trace_annotation_version="1"` 强制要求所有 requirement 为 `atomic`，防止未审
核的复合标签悄然进入正式分母。

旧的 case-001/003/010 盲化对齐试点不被删除，但 case-003 仍绑定旧聚合标签快照。因此该试点仅作为
盲化流程的历史审计材料，不能用于新版 32 条 requirement 的 Coverage 计分；新版对齐必须重新匿名化。

#### 后果

正式 End-to-End Trace Coverage 仍未发布：缺少新标签快照下的 prediction-to-GT 语义对齐，以及
上游产物的稳定 relationship IDs。现在能够诚实声明的是 Ground Truth 关系已原子化且通过确定性
validator；不能从这次标签迁移推断任何模型能力提升或下降。

# ADR-016：暖纸张工作台与中文可读层

**状态：已采纳（2026-08-12）**

ReviewLens 的本地工作台与 Public Replay 使用暖纸张（奶黄/米白）阅读表面、深墨正文和低饱和棕金操作色。所有信息模块（分析链路、需求、映射、关注点、Trace 与证据抽屉）保持浅色表面，通过相近的暖色层级而不是大面积深色块建立层次；输入框与代码片段也使用浅米色等宽底，不再使用深色块。该选择让高信息密度的审阅界面更接近阅读与批注工作台，同时确保正文与标题满足清晰可读的对比度。

用户展示遵循“默认只展示帮助判断的信息”：公共回放和本地结果均隐藏运行轨迹、内部输入等级、schema 状态、`FOCUS-*` 标识、不适用的安全标签和实验性代码派生约束；这些信息不帮助访客理解案例，只增加术语负担。处理记录仍保存在 Session，供诊断而非结果页阅读。

`brief.md` 由结构化 artifact 确定性重渲染为四个中文章节：需求理解、相关代码、建议重点确认与限制说明。固定界面文案、状态名称、优先级说明、验收条件和限制原因使用中文；代码标识符、文件路径、Evidence ID、API 名称与原文引用保持不变。为不在展示时引入不可审计的机器翻译，历史 Session 已生成的业务 claim、Reviewer Question、反证和原始 Evidence 保留原语言；新的三 Agent 输出则直接要求使用简体中文。该边界既保证历史产物可追溯，也让新任务的审阅阅读面保持中文。

### ADR-019：以 human-adjusted Strict E2E Trace Coverage 作为最终评估收束

**状态：** Accepted

**日期：** 2026-08-14

#### 背景

业务语义 n=23 已完成 L1/L2 来源核验和 32 条 atomic obligation 冻结。此前 ADR-018 只发布了 GT 原子化结论，尚未发布完整的 prediction-to-GT 端到端 Trace Coverage。与此同时，Focus Quality 自动 Judge 校准显示 Cohen κ 仅为 0.295，说明未校准 Judge 不能作为正式 KPI；AI blind adjudication 也可能对证据支撑过宽。

#### 决策

最终评估采用三层口径：

1. `Explicit Requirement Recall` 继续作为确定性需求提取 KPI。
2. `Strict E2E Trace Coverage` 作为最贴近产品价值的链路 KPI，分母为冻结的 32 条 atomic obligations。
3. 自动 Focus Judge、Semantic Constraint、tool-call 消融等未完成或未校准实验全部降级为 Diagnostic / Experimental / Future Validation，不写入最终产品证明。

Requirement+Diff / L2 的 AI blind 结果最初为 13/13。由于 100% 结果敏感，项目负责人按 atomic obligation 粒度全量复核 13 条链路，仅查看 `GT obligation → predicted requirement → mapping claim + EV-HUNK → reviewer focus`，将 3 条从 pass 降级为 fail。因此最终报告使用 human-adjusted L2：10/13，而不是原 AI blind 13/13。

#### 最终结果

| 指标 | 结果 |
|---|---:|
| Business n=23 Explicit Requirement Recall / Requirement+Diff | 0.751 |
| L1 Explicit Requirement Recall / Requirement+Diff | 0.773 |
| L2 Explicit Requirement Recall / Requirement+Diff | 0.727 |
| Requirement+Diff Strict E2E Trace Coverage | 23/32 = 0.719 |
| Requirement+Diff L1 Strict E2E | 13/19 = 0.684 |
| Requirement+Diff L2 Strict E2E，人工复核后 | 10/13 = 0.769 |
| Diff-only L3 Strict E2E | 0/32 = 0.000 |

#### 后果

当前 MVP 的最终可证明主张收束为：Requirement+Diff 能显著提升显式业务需求提取，并能在公开业务 PR Benchmark 上形成可审计的需求—代码—审阅问题链路。项目不宣称真实 Reviewer 时间节省、不宣称 tools 已证明带来指标增益、不宣称自动 Judge 可替代人工评估，也不把实验性代码派生约束接入 Risk。

后续优化方向只记录、不在当前阶段实施：收紧 Change Mapper / Risk Synthesizer 的 evidence sufficiency 与 focus grounding，显式区分 implementation、test、doc、changelog、import/setup evidence，避免 release note 或 setup hunk 被当作实现证据。
