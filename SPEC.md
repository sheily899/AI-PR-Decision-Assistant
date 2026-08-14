# ReviewLens（AI PR Decision Assistant）— MVP Specification

> 状态：待用户确认后冻结
> 
> 版本：0.1
> 
> 目标周期：5 天

## 1. 产品目标

ReviewLens 是面向 PR Reviewer 的 AI 决策辅助工具。它将需求、代码变更和可能的审查风险组织成可追溯的 **Decision Brief**，帮助 Reviewer 更快从“这次改了什么”到“我可以从哪里开始判断”。

核心假设：相比仅阅读 Diff，需求锚点、变更映射和带证据的关注点能降低 Reviewer 重建业务上下文的成本。

### 目标用户

- 需要 Review 不熟悉模块的 Senior Engineer、Tech Lead；
- 准备合并决策、但需要先理解 PR 业务意图的 Reviewer；
- 面试中的目标能力画像：AI-native 产品、AI 解决方案、AI 运营岗位所需的需求拆解、AI 工作流、评估和工程落地能力。

### MVP 成功定义

对公开的 Python PR，系统能输出一份具备需求—代码证据链、最多三个优先关注点、置信度和限制说明的 Brief；并用可复现的离线评估证明它比 Diff-only 基线更有上下文增量价值。

## 2. 非目标

MVP 不做：

- 自动 Approve/Reject、自动修改代码、行级评论发布；
- 通用 Bug Scanner、SAST、完整漏洞检测、代码风格或测试覆盖率评分；
- 完整代码知识图谱、污点分析、全语言调用图；
- 真实 GitHub/Jira/TAPD/飞书连接器、Webhook、Bot、账户、多租户或队列；
- 面向任意私有 PR 的在线 SaaS；
- 全量历史知识库或默认 RAG；
- 以没有真实用户实验为前提宣称“Reviewer 时间已减少 30%”。

安全是权限、支付、隐私删除、不可逆操作、外部输入和异步状态等高风险需求的条件性增强视角，不是产品主线。

## 3. 用户旅程与运行模式

### 3.1 Public Replay Demo

面试官通过 GitHub Pages 访问静态站点，选择公开、预计算的 Showcase Case，查看输入上下文、三个阶段产物、代码证据、Decision Brief 和评估结果。

该模式不接受私有 Diff 上传、不调用在线模型、不需要 Token。

### 3.2 Local Analysis Workbench

本地用户通过 Review 工作台创建一次 Review 任务，而不是构造内部 JSON。用户可以填写 PR 标题和 PR Description，粘贴或上传 unified Diff，按需补充 PRD、Jira、Issue 等需求来源，并可提供一个本地只读 Python 仓库路径作为辅助上下文。`conflicts`、`RequirementSet`、Evidence、风险标签和 Session manifest 均由系统生成，前端不得要求用户填写这些内部字段。

Diff 是唯一的硬必填输入。用户只提供 Diff 时，系统允许以 L3 运行并明确限制需求覆盖判断；缺少可解析 Diff 或存在未解决来源冲突时，系统进入 L0，保留草稿并引导补充，不进入业务判断。Context Resolver 只披露输入完整性和可用能力；某项具体业务规则（例如权限规则）是否缺失，必须由后续 Requirement Interpreter 基于实际输入说明，不得在预检查阶段虚构结论。

本地 FastAPI 负责输入校验、Context Resolver 预检查、受控的 Pipeline 运行、Session 落盘和进度事件；浏览器只调用该本地服务。未提交的表单草稿保存在当前浏览器的本机存储中，以便刷新后恢复；草稿不包含 API Key、远程模型授权或分析产物，成功创建任务后自动清除。远程 Provider 只能在用户对本次运行明确确认将需求/Diff/可选仓库上下文发送至该服务后使用。模型 API Key 只保存在本机后端的本地设置存储中，绝不发送给浏览器、写入 Session 或提交到 Git。用户可以在设置页配置全局默认模型，并为 Requirement Interpreter、Change Mapper、Risk Synthesizer 分别指定模型覆盖；这些覆盖只改变模型绑定，不改变 Agent 业务逻辑或输出契约。

### 3.3 Reviewer 主流程

```text
创建 Review 任务：输入 PR 信息、需求来源、Diff 与可选只读仓库
  → 本地预检查：判断 L0-L3、来源冲突与可用能力
  → 需求理解：提取可验证需求点和信息缺口
  → 代码映射：关联 Diff/代码证据与受限工具观察
  → 风险综合：生成 Reviewer 应优先验证的问题与反证
  → 结果工作台：查看 Brief、证据定位、限制，并导出报告
```

### 3.4 Review 工作台信息架构

本地交互模式包含三个主页面；Replay 是复用结果工作台的只读模式，而不是另一套产品。实验性的代码派生约束可作为独立 Session artifact 保存，但不在 Reviewer 结果页呈现，直到其对审阅质量的增益被独立验证。

| 页面 | 核心内容 | 关键状态 |
|---|---|---|
| Review 列表 | 本地历史任务、标题、创建时间、输入等级、状态和最高关注优先级；新建入口 | 空列表、草稿、分析中、完成、保守降级、失败 |
| 新建 Review | PR 基本信息、可添加的需求来源卡片、Diff 粘贴/`.patch` 上传、可选本地仓库路径、输入就绪度 | L1/L2/L3 可继续；L0 阻断并给出可修正原因 |
| Review 详情 | 分析阶段时间线；完成后展示概览、需求理解、代码映射、Review Focus 和导出 | queued/running、needs_input、complete、conservative_degradation、failed |

结果页面面向 Reviewer 决策，而不是 JSON 调试：需求点显示来源与 `explicit`/`inferred`；代码映射显示文件、行号、Diff 片段和 Evidence；每个 Review Focus 必须分开显示审查优先级与条件性安全严重度、Reviewer Question、反证和限制。`tool-trace.jsonl` 先转为可读阶段/工具事件表，再允许技术用户下载原始产物。点击 Evidence 在只读 Diff 抽屉中定位片段；页面不渲染或执行输入、模型输出或仓库中的任何 HTML/代码。公共回放默认隐藏输入等级、内部运行轨迹、Schema/修复状态和“不适用”的安全标签，只保留能帮助理解审阅结论的内容。

视觉设计采用克制的暖纸张工作台：奶黄/米白作为阅读表面、深墨色作为正文、低饱和棕金作为操作强调色；表单、卡片、代码与 Diff 都使用浅暖色分层，以等宽字体、边框和留白区分代码，而非大面积深色底。不得采用通用聊天框、夸张渐变、过度圆角或以颜色单独表达风险状态；桌面端使用主内容与证据抽屉，窄屏改为全屏抽屉，并保持键盘可访问、状态文字和足够对比度。

面向用户的固定界面文案、状态与确定性 `brief.md` 模板使用中文。为避免在展示时使用不可靠的机器翻译而破坏可审计语义，本地工作台的三 Agent 对 Reviewer 可读的需求、映射与风险 prose 直接要求输出简体中文；代码标识符、文件路径、Evidence ID、API 名称与原文引用保持不变。

## 4. 输入与上下文分级

`Context Resolver` 是确定性编排组件，不是第四个 Agent。它规范化输入、标记来源、检测显著冲突并决定可执行能力。

| 等级 | 可用输入 | 允许输出 |
|---|---|---|
| L1 | PRD、Jira/TAPD/飞书需求条目或 GitHub Issue 等正式需求，配合 PR Description/Diff | 完整需求解释、覆盖映射、影响线索和 Reviewer 关注点 |
| L2 | 详细 PR Description 或 Commit message，配合 Diff | 推断需求映射，所有需求意图必须标记 `inferred` |
| L3 | PR 标题、简短 Commit 信息或仅 Diff | 变更摘要、孤立变更和可能影响；禁止输出“需求已覆盖/未覆盖”结论 |
| L0 | 无法解析、输入互相冲突且无法判定、或缺少有效 Diff | 停止业务判断，仅列出缺失信息和安全的处理建议 |

若 PRD 与 PR Description 冲突，保留来源和冲突说明，不擅自选择一方作为事实。

### 4.1 评估 Session 的输入等级

配对评估中，`input_level` 记录该运行实际向 Agent 提供的有效上下文等级；可选的
`source_input_level` 记录原始数据集 case 的来源等级。即使 Diff-only 与一个 L2 来源
case 配对，它在该运行中仍是 L3，不能被记录或解释为 L2。

## 5. 核心架构

```mermaid
flowchart LR
  UI["Local Review Workbench"] --> API["Local FastAPI Review API"]
  API --> B["Context Resolver"]
  A["Requirement / Issue / PR Description / Diff / optional repo path"] --> API
  B --> C["Requirement Interpreter"]
  C --> D["Change Mapper"]
  D --> E["Risk Synthesizer"]
  E --> F["Deterministic Brief Renderer"]
  F --> G["Decision Brief"]
  B --> H["Optional Context Provider"]
  H -. supplemental evidence .-> D
  C --> I["Session Store"]
  D --> I
  E --> I
  I --> J["Evaluation Runner / Replay Demo"]
  I --> UI
```

数据单向流动；后续 Agent 只能消费经校验的上游结构化产物与其被允许的上下文，不覆盖上游职责。所有不可出错的约束由确定性代码执行，LLM 只处理语义判断。

## 6. 三个 Agent

| Agent | 输入 | 输出 | 负责 | 不负责 |
|---|---|---|---|---|
| Requirement Interpreter | 规范化需求上下文 | `RequirementSet` | 业务目标、需求点、显式/推断来源、Given/When/Then 验收条件、高风险需求的追问 | 读取代码、判断实现覆盖、判断风险等级 |
| Change Mapper | `RequirementSet`、压缩 Diff、可选只读 repo | `MappingResult` | 需求—代码映射、覆盖状态、影响模块、一层调用方及附近控制线索 | 最终风险严重度、完整 SAST、完整调用图 |
| Risk Synthesizer | `RequirementSet`、`MappingResult` | `RiskAssessment` | 排序 Reviewer 关注点、解释为什么要人工检查、条件性安全分类和反证复核 | 重新分析原始需求或全量代码、判定确定 Bug、Approve/Reject |

Requirement Interpreter 对 L1/L2 输入默认执行单遍常规生成，产出显式/初步推断的 RequirementPoint。
ISO/IEC 25010:2023 检查清单第二遍仅作为显式 opt-in 的实验机制保留，不进入标准 API 或 evaluation
session。局部验证未显示其能补回目标细粒度语义，且暴露出“根据 Diff 摘要推断、却只能引用需求证据”的
可审计性缺口；因此未经新的、独立的证据契约与局部验证，不得将其设为默认、压缩回第一遍 prompt、触发
全量 n=11 重跑或宣称 Recall 提升。实验启用时，第二遍只能在存在具体依据时补充 requirement，并必须标注
`basis=inferred`、保留模型给出的 confidence、引用来源证据并给出 `inference_reason`；没有依据的类别必须
说明跳过理由，第二遍失败也不得丢弃第一遍结果。

为验证细粒度行为语义的遗漏原因，项目保留一个默认关闭、显式 opt-in 的实验性 `CodeSemanticReconciler`。
它在 Change Mapper 与 Risk Synthesizer 之后运行，但不是第四个核心 Agent：不修改 `RequirementSet`、`MappingResult`、
Risk 输入或评估口径。它仅接收 Change Mapper claim 已实际引用的 Diff hunk 正文及其 `EV-HUNK-*`，输出独立的
`CodeDerivedConstraint`。每条约束必须使用 `basis=inferred`、只引用输入的 Diff evidence，并用 rationale 指向具体代码
表达式或控制流；它不得被称为作者需求、确定 Bug 或安全漏洞。API 使用可选 `includeCodeSemantics` 请求字段；完成的
结果只写入独立 `code-semantics.json` 与 Detail API 的 `codeDerivedConstraints`。它不进入用户结果页或
`brief.md`，以免将尚未验证价值的实验性推断混入审阅结论。实验失败不得阻断核心三 Agent 的完成状态，也不得影响 Risk 输出。

### 6.1 有界工具

| 所属 Agent | 工具 | 使用边界 |
|---|---|---|
| Requirement Interpreter | `lookup_risk_pattern(query)` | 高风险语义存在但验收约束不足时按需调用；最多 3 次 |
| Change Mapper | `find_callers(symbol)` | 只支持 Python `ast` 的一层、可能调用方；不得声称运行时完整调用链 |
| Change Mapper | `check_control_nearby(...)` | 检查改动窗口附近的鉴权、权限、状态、幂等与事务线索；`absent_in_window` 不等于控制缺失 |
| Risk Synthesizer | `classify_threat_category(finding)` | 只对安全相关候选给出可选 STRIDE 与 3×3 Likelihood × Impact 标签 |

Agent 不依赖任何厂商原生 function-calling 字段。每轮模型都通过项目定义的 `StructuredAction` 选择继续推理、调用工具或输出最终结果：

```json
{
  "action": "call_tool",
  "tool_name": "find_callers",
  "arguments": {"symbol": "example"},
  "reason": "需要确认可能调用方"
}
```

Orchestrator 负责 `StructuredAction` 的 Schema 校验、工具白名单、只读路径、次数、超时和上下文预算；模型负责决定是否调用、调用哪个工具及调用次数。每个 Agent 的主语义任务只有一次；工具循环和 Schema 修复可能产生有限的额外模型 round trip，必须记录真实调用次数。

## 7. 输出、证据与质量门禁

每次运行在 `storage/sessions/{session_id}/` 保存：

```text
manifest.json
input/requirement.md
input/change.patch
requirement.json
mapping.json
risk.json
brief.md
tool-trace.jsonl
metrics.json
code-semantics.json (仅显式启用且实验完成时)
```

所有由 AI 推断的 claim 必须包含：

```json
{
  "value": "...",
  "confidence": 0.0,
  "basis": "explicit | inferred | tool_observed",
  "evidence_ids": ["EV-001"]
}
```

显式启用 ISO 25010 第二遍实验时，其新增的 RequirementPoint 额外包含非空 `inference_reason`；该字段
说明输入中的哪项具体事实支持该隐含约束，不得用于降低 confidence 门槛或把泛化质量属性伪装成需求。

`CodeDerivedConstraint` 包含 `constraint_id`、代码派生的 Claim 与非空 rationale。其 Claim 的 evidence_ids
只能是 Change Mapper claim 已实际采信、且已解析出正文的 `EV-HUNK-*`；不得引用 `EV-REQ-*` 或未采信的
selector 候选 hunk。

`code-semantics.json` 是独立的实验 artifact，包含约束、限制、该实验自己的 StructuredAction trace 与 metrics；
它不写入主 `tool-trace.jsonl`，避免将实验性步骤伪装成核心三 Agent 的执行记录。Detail API 始终可返回
`codeDerivedConstraints`（未启用或未完成时为空数组），以保持浏览器读取兼容。

代码证据必须至少包含 `file_path`、`line_start`、`line_end`、`source`（`diff` 或 `repo_tool`）和 excerpt hash。

质量门禁：

- Pydantic Schema 校验；`StructuredAction` 或最终结构化输出解析失败时，每个 Agent 最多修复重试一次；
- 路径必须在 patch 或指定 repo root 内，分析过程只读且绝不执行被审查代码；
- L3 不得输出 `covered` 或 `uncovered`；信息不足时使用 `not_assessable`；
- 每个 Top 3 项必须有代码/需求证据、Reviewer 问题和反证复核；
- 关键 claim confidence `< 0.60` 不得进入 Top 3，应进入限制说明；
- `attention_priority`（P0/P1/P2）与 `security_severity`（low/medium/high/not_applicable）必须分离；P0/P1/P2 不是漏洞等级；
- Brief 由模板从结构化产物确定性渲染，不再调用 LLM。

`tool-trace.jsonl` 使用项目自有格式记录 `action`、`tool_name`、`arguments`、`reason`、校验结果、修复重试和工具结果摘要，不保存或依赖厂商原始 tool-call 字段。每次运行必须汇总 `StructuredAction` 的 Schema 校验失败率与重试率；该指标用于识别当前 Provider/模型边界，MVP 不预设未经验证的通过阈值。

## 8. Context Compression 与可选 RAG

`Requirement-aware Diff Selector` 在 LLM 前解析 unified diff，保留 hunk、有限上下文、文件/行号和 Python 所属符号，并按需求关键词、变更符号、安全敏感路径和源文件信号排序。超过 token budget 的文件必须写入 `omitted_files`，不得静默丢弃。

MVP 默认使用 `NoopContextProvider`，不引入 RAG。当前 PR 分析优先使用精确 Diff、`rg` 与 AST，而不是将当前输入向量化后再检索。

未来仅在需要跨 PR、ADR、设计文档、历史事故复盘进行组织知识复用时，引入可替换的 Context Provider：

1. 少量文档：本地 BM25/`rg`；
2. 多源历史资料：带 metadata、版本、权限与引用的 Hybrid Retrieval；
3. 跨模块调用关系：AST/代码图谱优先，RAG 仅补充文档背景。

检索结果只能作为补充证据，不能直接生成 Risk Item；最终 Reviewer 关注点必须关联当前 PR 的可核验代码证据。

## 9. 数据集与评估

数据集分层，原始大仓库 clone、私有内容和运行 session 不提交 Git：

| 层级 | 数量目标 | 用途 | 标注 |
|---|---:|---|---|
| Showcase | 4 个 | 前端演示与面试叙事 | 精标 |
| Benchmark | 20–30 个 | 离线指标、回归与消融实验 | 轻量 Ground Truth |
| Stress | 50–100 个 | Diff 大小、降级、成本与边界测试 | 无需完整标注 |

每个公开案例通过 manifest 固定 repo、PR URL、base/head SHA、来源、License、输入等级、规模桶和场景标签。评估运行时使用初始 PR patch；维护者 Review Comment 只可作事后 Ground Truth，不得泄漏进输入。

为使 L1 业务语义案例可审计，`input.requirement` 额外记录 `source_type`（`pr_description`、
`github_issue` 或 `design_doc`）与可选 `source_url`。L1 必须使用非 `pr_description` 的来源类型、
提供公开 HTTPS `source_url`，并以 `source_content_verified=true` 记录人工核对后的“冻结需求文本
与该来源一致”声明；对应来源类型还必须同时出现在 `input_sources` 与 `freeze.basis`。validator
执行上述契约与既有 SHA、License、Ground Truth 冻结、Review Comment 泄漏校验，但不在评估期间
抓取远程页面或把外部页面内容作为模型输入。

核心消融的候选结果必须来自三 Agent 实际落盘的结构化 Session（`requirement.json`、
`mapping.json`、`risk.json`），不得从原始需求或 Diff 直接推导模型候选。原始 patch 仅用于
确定性复核代码证据的路径和行号，冻结 Ground Truth 仅用于评分。评估前复用数据集 manifest
的 SHA、Pydantic Schema、路径边界与 Review Comment 泄漏校验；单个 Session 缺失或非法时，
将其错误类型和消息记录进 `failed_cases` 并继续其他运行，不得中断整批评估。
报告必须区分三种状态：`failed_cases` 表示运行未完成；
`conservative_degradation_cases` 表示低置信度或反证失败候选被移入 limitations；
`below_release_gate_cases` 表示运行成功但离线指标未达到 Release Gate。三者不得混称为失败或降级。

### 9.1 MVP 指标

核心指标保留历史 Release Gate 与 `hypothesis_status`，以保证既有 evaluation session 的可追溯性；
但不再将单一二元 Gate 作为能力结论。报告必须同时生成逐指标的 `MetricJudgment`，并采用
`competitive`、`directional_gap` 或 `no_external_reference` 三档判断。

| 目的 | 指标 | 初始设定值（历史保留） | 外部参照校准后的分项判断 |
|---|---|---:|---|
| 需求理解 | Requirement key-point recall | ≥ 0.70 | TraceLLM（2026）在经专门优化的二分类 traceability 条件下 recall 约为 0.60–0.70；本项目从非结构化 PR 描述推断隐含需求，难度更高，阶段性参照区间为 0.35–0.40。达到/超过 0.40 为 `competitive`；相对 Diff-only 有提升但低于 0.35 为 `directional_gap`。 |
| 映射定位 | 正确文件/符号 precision | ≥ 0.70 | CoEST 系列 traceability 基准（Albergate、EasyClinic、SMOS、eTour、iTrust）最优方法 F1 常见于 0.35–0.58；仅作上下文参照，非与本 precision 完全等价。达到/超过 0.58 为 `competitive`；相对基线有提升但低于 0.35 为 `directional_gap`。 |
| 关注点质量 | Grounded Review Focus Recall@3 | ≥ 0.60 的 case 命中参考关注点 | 当前无可靠外部绝对参照，且词法匹配会低估语义命中；使用 `no_external_reference`，只报告相对趋势，不作绝对达标判断。 |
| 可追溯性 | Brief 中代码 claim 的有效证据覆盖率 | 100% | 继续作为完整性约束与质量门禁，不由 `MetricJudgment` 替代。 |
| 可信度 | Top 3 unsupported-claim rate | ≤ 0.20 | 继续作为安全性约束与质量门禁，不由 `MetricJudgment` 替代。 |
| 理解搜索范围 | Search Space Reduction | 与 Focus Recall 联合报告，不单独优化 | 继续联合报告。 |
| 工程代价 | latency、token、工具调用、估算成本 | 记录基线 | 继续记录基线。 |

原始 0.70/0.70/0.60 门槛是项目初始设定值；本次依据外部研究校准为分项参照，
并非删除历史阈值或事后改写既有 `hypothesis_status`。由于各任务定义、数据集与指标形式不完全相同，
外部区间仅用于能力定位，不能被解读为统计显著性结论。

#### 9.1.1 Requirement 标签与评分可比性契约（Phase 2）

`Requirement Recall` 不得继续混合两类不同来源的标签。每个 Ground Truth 必须声明
`requirement_label_origin`：`explicit_input` 表示作者提供的需求文本可直接支持该 requirement；
`code_derived` 表示标注来自初始 Diff/代码行为，不得反向叙述为作者需求。

评估报告在历史核心指标之外，必须并列展示：

| 能力 | 对应标签 | 报告规则 |
|---|---|---|
| Explicit Requirement Recall | `explicit_input` requirement points | 仅在存在作者输入标签时计分；没有标签时写作 `not_labeled`，不得显示 0。 |
| Semantic Constraint Recall | 运行前冻结的 `code_semantics.constraints` | 仅在标签来源、输出通道与自然语言可比较时计分。标签缺失写作 `not_labeled`；标签与输出语言不一致且未通过独立跨语言协议时写作 `not_comparable_language`，不得显示 0。 |
| Inferred Constraint Precision | 同一组 code-derived constraints 与 Agent 实际输出的 inferred constraints | 仅在 Semantic Constraint Recall 可比较时计分；用于暴露无关补充，而非奖励更长的输出。 |

`not_labeled` 和 `not_comparable_language` 是测量披露状态，不是模型失败。任何 few-shot、ISO 清单或
其他 Requirement Interpreter 改造，都必须先在这三项可比较的标签契约上预注册局部 A/B；不得用历史
混合 `Requirement Recall` 或跨语言词法分数宣称语义能力提升。

维护型 n=11 的中文 `code_semantics` 标签已于 2026-08-12 获得人工审核的英文等价文本；原中文、Diff
证据与初始冻结信息仍被保留。该轨道现在可以报告 Semantic Constraint Recall。其历史 session 的
0.000 是可比较的输出结构基线：Requirement Interpreter 尚未产出引用 `EV-HUNK-*` 的代码派生约束；
Inferred Constraint Precision 在没有预测时必须显示为未评分，而非 0。

候选 two-channel few-shot Requirement Interpreter 必须保持 feature flag 默认关闭；其局部 A/B 的固定案例、
指标和止损条件见 `docs/phase2-few-shot-ablation-protocol.md`。在该局部实验达到预注册门槛前，不得改变
默认 Agent 路径或重新生成全量 n=11/n=23 session。

2026-08-12 的固定 six-case 局部 A/B 未达到该门槛：虽然部分 case 生成了引用有效 `EV-HUNK-*` 的
代码派生约束，但只有一个完整成对 arm，且观察到无关语义与 schema repair，不能证明可归因的指标增益。
因此该 feature flag 继续默认关闭，不得据此重跑全量 n=11/n=23。审计结果见
`docs/phase2-few-shot-ablation-outcome.md`。

#### 9.1.2 End-to-End Trace Coverage 标注契约（Phase 2）

业务语义 Benchmark 可选择声明 `ground_truth.trace_annotation_version="1"`。启用后，统一
dataset validator 除既有来源、冻结和泄漏检查外，还必须验证：每个 GT Focus 具有稳定且唯一的
`GT-FOCUS-*` ID；每条 GT Requirement 同时进入至少一个 GT Mapping 与 GT Focus；每个 GT Focus
引用的 GT Mapping 确实声明支持该 Focus 引用的 GT Requirement。Requirement 标签另记录
`atomicity`（`atomic`、`composite` 或 `pending_independent_review`）。逐 requirement 的正式
End-to-End Trace Coverage 分母只接受 `atomic` 标签；`composite` 与
`pending_independent_review` 仅可用于审核中的数据，不得进入正式分母。

截至 2026-08-14，业务语义 n=23 已在不读取模型或 session 输出的隔离审核后迁移为 32 条
`atomic` Explicit Requirements；`trace_annotation_migration` 记录该 output-blind 迁移的方法、日期与
输入边界。每条 requirement 均冻结了至少一条 `GT-CODE-*` 和一条 `GT-FOCUS-*` 关系。此前基于
23 条聚合 requirement 的三 case 对齐试点属于历史标签快照，不能直接作为 32 条原子 requirement 的
正式 Coverage 计分依据。

Prediction-to-GT 对齐必须绑定 `requirement.json`、`mapping.json` 与 `risk.json` 的 session
fingerprint。待裁决模板不得预填语义命中；只有具备独立盲化裁决元数据的记录才可标记为
`blind_frozen`。当前 Mapping claim 尚无稳定 claim ID，因此不得使用数组下标冒充长期标识；在该
关系契约补齐前，可以报告结构化 Evidence Link Completeness，但不得发布正式 End-to-End Trace
Coverage KPI。详细定义见 `docs/end-to-end-trace-coverage-design.md`。

核心消融 Diff-only vs Requirement+Diff 在本阶段必须完成。其余两组（无工具 vs bounded tools、无反证复核 vs 有反证复核）属于 Deferred D4，不作为本阶段 Release Gate。

#### 9.2 Public Replay 与浏览器回归（D8）

Public Replay 仅发布经过筛选的公开 fixture 与预计算的、只读的 Decision Brief；它复用结果工作台的
展示层，但不得调用 `/api`、远程模型、Local Provider 或本地仓库，也不得接受用户 Diff、需求文本或
API Key。Replay 页以“示例结果”标识，并链接到公开 PR 来源；不得以内部输入等级、运行轨迹或原始产物状态干扰阅读。部署 workflow 必须在
GitHub Pages 上构建静态 `web/dist`，不注入模型密钥；浏览器回归至少验证 Replay 能展示 Evidence、
能打开代码片段且不产生 `/api/*` 请求。真实分析入口只保留在本地 Workbench。

长期 North Star 仍是：在理解准确率不下降的前提下，将 Reviewer 达到可开始 Review 状态的时间降低至少 30%。未完成真实 Reviewer 的 counterbalanced 实验前，不得对外宣称已达成。

## 10. 技术栈与可扩展边界

| 层 | MVP 选择 | 稳定扩展边界 |
|---|---|---|
| Backend | Python 3.11+、FastAPI、Pydantic v2、Uvicorn | `domain` 不依赖 Web/模型/存储；API 只是 adapter |
| LLM | FakeProvider 用于测试；本地设置页可配置 OpenAI / Claude / DeepSeek / 智谱等远程 Provider；支持全局默认模型与按 Agent 覆盖 | `ModelProvider` + `StructuredAction`；新增 Provider 或模型时不修改 Agent 业务逻辑；远程 Provider 需显式授权 |
| 代码分析 | Python 标准库 `ast`、只读文本搜索 | `CodeAnalysisTool`；Phase 2 可接 tree-sitter |
| 存储 | JSON/JSONL/Markdown 文件会话 | `SessionStore`；未来可接 SQLite/PostgreSQL |
| 需求来源 | 本地 Markdown 和公开 GitHub Fixture | `RequirementConnector`；未来可接 Jira/TAPD/飞书 |
| 补充上下文 | `NoopContextProvider` | `ContextProvider`；未来可接 BM25/Hybrid RAG |
| Frontend | React + TypeScript + Vite、Tailwind CSS、静态 Demo data | 前端只消费结构化 Brief/Trace，不含 Agent 业务逻辑 |
| 质量 | pytest、Ruff、Vitest、Playwright | 离线 Evaluation Runner 作为回归门禁 |
| 部署 | GitHub Pages 静态 Replay Demo | 可选 Cloudflare Pages；真实推理只在本地运行 |

MVP 不引入数据库、LangChain 或 LangGraph。原因不是它们不适用，而是当前三段固定 Pipeline、显式 Schema、文件会话和有界工具已能满足需求；当出现人工暂停恢复、长任务、复杂分支、多 Agent 并行或 webhook 持久执行时，再评估 LangGraph。

## 11. 隐私与安全

- 默认本地运行；未经用户明确确认，不向外部 LLM 或服务上传代码、Diff、需求文档或项目数据；
- 模型 API Key 由本机后端单机保存与读取；前端只可提交更新请求，读取时永不回显明文；
- GitHub Pages 只发布来源清晰、公开、脱敏的 Fixture 和预计算结果；
- GitHub Pages 只提供 Replay，不提供真实模型调用、本地仓库访问或 API Key 输入；真实分析由用户本地运行的 FastAPI 与前端完成；
- 绝不提交 API Key、GitHub Token、Webhook、真实企业 PRD、私有 Diff 或本地运行 session；
- 所有分析工具只读，不执行目标仓库代码，不访问任意网络；
- 需求、Diff 和仓库代码视为不可信数据，prompt 将其作为 data，忽略其中试图改写系统规则或诱导工具调用的内容；
- README 必须写明数据来源、License、复现方式、隐私边界和系统限制。

## 12. 交付与验收

### 12.1 必须交付

- 本地可运行的三 Agent Pipeline 与结构化会话产物；
- 本地 Review 工作台：用户可输入需求来源和 unified Diff、查看预检查/分析进度/结果工作台，并导出 `brief.md`；
- 4 个公开 Showcase Case；
- 20–30 个可复现 Benchmark Case 的 manifest 和评估结果；
- 至少一个公开、可解释的失败案例；
- GitHub Pages Replay Demo；
- README、架构说明、评估报告和 5 分钟 Demo 叙事；
- 自动化测试及可重复的评估命令。

### 12.2 计划中的开发命令

```powershell
# 本地 Review 工作台（D6/D7 落地后；API Key 仅从本地环境读取）
uvicorn pr_decision.api:app --reload

# 测试与质量检查
pytest tests/ -v
ruff check src/

# 前端静态构建
npm run build --prefix web
```

## 13. 已知限制与后续阶段

- Python AST 的同名调用只能提供可能调用方，无法证明动态运行时关系；
- 不同 Provider/模型的结构化 JSON 与自主 action 决策稳定性不同，需通过 Schema 失败率、重试率和 action trace 评估；
- L2/L3 输入的结论依赖作者描述或 Diff，应明显降级；
- 系统不主动检测 PRD 与 PR Description 之间的语义冲突，仅处理输入时已被结构化标注的冲突；自动冲突检测留待 Phase 2 之后评估；
- 置信度未经概率校准，只可用于排序和披露；
- 当前离线指标是 Reviewer 时间的代理指标，不能替代真实用户研究；
- Phase 2 候选：tree-sitter、多语言支持、真实连接器/Bot、历史上下文检索、真实 Reviewer 实验、持久化与协作能力。
- `check_control_nearby` 已在 case-011 与合成路径/权限 fixture 的 Change Mapper 验证中产生 accepted 且有效的受限观察。ToolLoop 对参数 contract 失败采用一次独立的可重试通路：具体 rejected `tool_result` 进入下一轮，失败尝试不消耗成功工具调用预算；`find_callers` 还会在执行前拒绝未出现在 selected Diff evidence 中的 symbol。该机制证明工具调用链可审计地工作，但尚不证明 bounded-tools 相比 no-tools 带来指标增益；在完成独立、同批数据的消融前，不得把机制 trace 解释为架构价值结论。
- Phase 2 联合待办：评估已验证工具调用对 mapping/review 质量的实际增益；建立 Requirement Interpreter 的细粒度验收语义能力基线；为 Focus Recall@3 引入经人工复核的语义匹配评估，并在过渡期与现有词法指标并列报告。

## 14. 后续文档同步

本规格确认后，需同步更新 `tasks/plan.md`、`docs/mvp-implementation-plan.md`、`docs/architecture-decisions.md` 和 README 中与 MVP 范围相关的表述；`CLAUDE.md` 保持不动。
