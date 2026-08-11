# Implementation Plan: ReviewLens 5-Day MVP

## Overview

单人 5 人日交付并验证最小假设：需求锚点、需求—变更映射和带证据的关注点，是否比只看 Diff 更有助于 Reviewer 建立上下文。Must-have 合计 **5.05 人日**，原有 **0.3 人日**风险缓冲需在排期时重新评估。仅承诺 1–2 个真实 Showcase、CLI/Markdown 和核心消融；前端、部署、Stress 和数据集扩容均为 Deferred。

## Architecture Decisions

- Task 1 是使用一个真实公开 PR smoke fixture 的完整纵向骨架，不先完成任一 Agent。
- Agent 不依赖任何厂商的原生 `tool_calls` 字段。每轮模型输出项目自定义 `StructuredAction`：`{action, tool_name?, arguments?, reason}`；Orchestrator 只校验、限额、执行和回传。
- `tool-trace.jsonl` 保存项目动作序列、Schema 校验结果、重试与工具结果摘要，保证换模型后格式不变。
- 先建有界动作循环（Task 3），再由 Task 4/6/7 注册工具；禁止先写确定性触发逻辑、后续再重构成 Agent。
- 默认接入可替换的本地 Provider；FakeProvider 保障测试。远程 Provider 必须由用户显式授权。
- 被审查仓库只读；Brief 由校验后的结构化中间产物确定性渲染。

### Dependency Graph

```text
T1 真实 PR smoke 骨架
 └─ T2 SessionStore + QualityGate
     └─ T3 StructuredAction 循环 + trace + provider probe
         ├─ T4 Requirement Agent + risk-pattern tool
         ├─ T5 Diff selection + base mapping
         │   └─ T6 Python callers/control tools 注册到循环
         └─ T7 Risk Agent + threat tool 注册到循环
             └─ T8 自主 action 序列与 Schema 失败率验证
                 └─ T9 两个 Showcase 正式冻结
                     └─ T10 指标与 Diff-only 消融
```

### Must-have Boundary（5 天）

- 三 Agent 到 `brief.md` 的可运行 CLI、会话落盘、质量门禁和只读边界；
- `StructuredAction` 驱动的四个有界工具，及自主性/Schema 失败率证据；
- 一个真实 PR smoke fixture、两个精标 Showcase；
- 基础可计算指标与 Diff-only vs Requirement+Diff 消融；
- Markdown 展示与 README 级运行说明。

### Deferred Boundary（Phase 2，不占 5 天）

- Showcase 扩至 4 个；Benchmark 10–15 个、20–30 个；Stress 50–100 个；
- no-tools、no-falsification 两组完整消融，置信度校准与真实 Reviewer 实验；
- FastAPI、React/Vite/Tailwind、Playwright、GitHub Pages/Cloudflare Pages；
- tree-sitter、多语言、连接器/Bot、RAG、数据库和 LangGraph。

## Task List

### Phase 1: 垂直骨架与 Agent 基础设施（1.35 人日）

#### Task 1: 用真实公开 PR smoke fixture 跑通纵向骨架

**描述：** 选取一个小型公开 Python PR 的初始 patch 作为 smoke fixture；用 stub Agent 顺序产出 `requirement.json`、`mapping.json`、`risk.json` 和 `brief.md`，尽早暴露真实 Diff 格式问题。

**验收标准：**
- [ ] 单命令生成四份产物，Brief 同时包含需求、代码位置和 Reviewer 问题。
- [ ] Fixture 保存 PR URL、base/head SHA；正式 License/provenance 审计留给 Task 9。
- [ ] 有效 Diff 时生成四份产物；缺少有效 Diff 或输入无法解析时，Pipeline 输出 `input_level=L0` 的降级结果，列出缺失信息与安全建议，不生成覆盖、风险或 Reviewer Focus 结论，且不视为程序错误。
- [ ] 内部上游结构化状态缺失，或上游 JSON 无法通过 Pydantic Schema 校验时，Pipeline 显式失败；该系统错误不得与用户未提供有效 Diff 的正常 L0 状态混同。

**验证方式：** `python -m pr_decision.cli analyze --case tests/fixtures/real_pr_smoke.json --output storage/sessions/smoke`；人工核对 Brief 与原始 patch。  
**依赖：** 无  
**涉及文件：** `pyproject.toml`、`src/pr_decision/models.py`、`src/pr_decision/pipeline.py`、`src/pr_decision/cli.py`、`tests/fixtures/real_pr_smoke.json`  
**规模评级：** S（2 个核心实现文件；其余为入口/配置/Fixture）  
**预计：** 0.25 人日

#### Task 2: 建立 SessionStore 与最小质量门禁

**描述：** 在骨架外加入状态落盘及确定性门禁，校验证据、L3 降级、置信度和 Top 3，避免后续 Agent 以自由文本绕过契约。Task 2 只为 Trace 与 Metrics 建立明确占位产物，真实 StructuredAction 记录及失败率/重试率由 Task 3 填充；门禁先校验候选字典中已出现的字段，正式 Agent Schema 在 Task 5/5a/7 接入同一门禁。

**验收标准：**
- [ ] Session 包含 manifest、输入副本、三阶段 JSON、Brief、空 `tool-trace.jsonl` 和标记 `available_from=Task 3` 的占位 metrics。
- [ ] 非法证据、L3 覆盖结论、低置信度 Top 3 被拒绝或降级。
- [ ] Fake E2E 离线可重复运行。

**验证方式：** `pytest tests/test_pipeline_e2e.py tests/test_quality_gate.py -v`。  
**依赖：** Task 1  
**涉及文件：** `src/pr_decision/session_store.py`、`src/pr_decision/quality_gate.py`、`tests/test_pipeline_e2e.py`、`tests/test_quality_gate.py`  
**规模评级：** M（4 个文件）  
**预计：** 0.35 人日

#### Task 3: 建立 StructuredAction 有界循环、可移植 Trace 与能力探测

**描述：** 定义 `final | call_tool` 的 Pydantic `StructuredAction`，实现验证—执行—回传循环、一次 Schema 修复重试、统一 trace 与 Provider capability probe。未知工具、预算耗尽、工具失败或连续 Schema 无效均安全终止为带限制说明的 `degraded` 结果；内部编程错误不伪装为模型结论。Task 3 同时为 SessionStore 增加可选 Trace/Metrics 参数，未提供时继续保持 Task 2 占位行为。此任务是后续所有工具调用的唯一基础设施。

**验收标准：**
- [ ] FakeProvider 可输出 action、执行工具、回传结果或终止；未知工具/超预算被拒绝。
- [ ] trace 记录 `{action, tool_name, arguments, reason}`、Schema 校验结果、重试和时序，不保存厂商原始 `tool_calls`。
- [ ] 每次运行报告 Schema 校验失败率与修复重试率；超过一次重试后降级。

**验证方式：** `pytest tests/test_tool_loop.py tests/test_action_schema.py -v`；运行 `python -m pr_decision.cli probe-provider`。  
**依赖：** Task 2  
**涉及文件：** `src/pr_decision/structured_action.py`、`src/pr_decision/tool_loop.py`、`src/pr_decision/tool_trace.py`、`src/pr_decision/model_provider.py`、`src/pr_decision/session_store.py`、`src/pr_decision/cli.py`、`tests/test_tool_loop.py`、`tests/test_action_schema.py`  
**规模评级：** M（8 个文件）  
**预计：** 0.75 人日

### Checkpoint: Phase 1 — 真实输入与可移植 Agent 骨架

- [x] 真实公开 patch 已在 Day 1 进入主链路，非合成 Diff 假设已被尽早检验。
- [x] `StructuredAction` 已把模型选择工具与厂商协议解耦；Schema 失败率可观察。
- [x] 当前仅证明“需求→映射→关注点”的表达路径成立，尚未证明优于 Diff-only。

#### 执行记录（2026-08-08，Phase 1 轻量审查）

- **通过**：真实公开 PR patch 已进入 CLI 主链路。证据：`tests/fixtures/real_pr_smoke.json` 保存 PR URL、base/head SHA 和 unified diff；`tests/test_task1_pipeline.py::test_cli_generates_four_schema_valid_artifacts_and_review_brief` 验证真实 patch 生成四份核心产物及可回查代码位置。审查时重跑 Task 1 验证，结果 `5 passed`；CLI 生成 `requirement.json`、`mapping.json`、`risk.json` 和 `brief.md`。
- **通过**：`StructuredAction` 已与厂商原生 tool-call 协议解耦，Schema 失败率可观察。证据：`src/pr_decision/structured_action.py` 定义项目自有 `final | call_tool` 判别联合；`src/pr_decision/tool_loop.py` 统一执行校验、一次修复重试、工具限额和 trace/metrics；`tests/test_action_schema.py::test_rejects_vendor_native_tool_call_fields` 证明厂商 `tool_calls` 字段被拒绝。Task 3 验证结果 `10 passed`，`probe-provider` 报告 `structured_action_supported=true`。
- **通过**：Phase 1 仅证明“需求→映射→关注点”表达路径，未宣称优于 Diff-only。证据：`src/pr_decision/pipeline.py` 仍使用三个 Stub Agent 连接结构化产物；Phase 1 没有消融评估实现或测试。
- **Architecture Decisions 核对**：`src/` 中不存在绕过 `StructuredAction` 的厂商原生 `tool_calls` 调用；Task 4/6/7 尚未实现，因此不存在其自建确定性工具触发逻辑。Phase 1 也未实现 Task 6 的 callers/control 工具或 `path_guard`，路径越界、符号链接与 repo 只读边界专项审查在本 Phase **不适用**，应在 Task 6 Checkpoint 执行。
- **已修复的阻断项**：`src/pr_decision/quality_gate.py` 现将 `confidence < 0.60` 的条目从 `top_review_focus` 移入结构化 `risk.limitations`，并标记 `limitation_reason=confidence_below_0.60`；不修改调用方原始候选对象。`tests/test_quality_gate.py::test_downgrades_low_confidence_top_review_focus_to_limitations` 作为回归测试，已确认修复前失败、修复后通过。
- **验证摘要**：Task 1 `5 passed`；Task 2 `7 passed`；Task 3 `10 passed`；全量 `22 passed`；`probe-provider` 报告 `structured_action_supported=true`；`ruff check src tests` 输出 `All checks passed!`。
- **结论**：Checkpoint 三项逐条通过，低置信度降级阻断已解除，Phase 1 可进入 Phase 2。

### Phase 2: 三 Agent 的真实最小能力（2.15 人日）

#### Task 4: 将 Requirement Interpreter 接入统一动作循环

**描述：** 生成可追溯 RequirementPoint/Gherkin，并将 `lookup_risk_pattern` 注册到 Task 3 循环；模型而非确定性关键词规则决定是否查询。

**验收标准：**
- [ ] L1/L2 输出包含 basis、confidence 和需求来源证据。
- [ ] 高风险且约束不足与信息充分的普通输入允许产生不同 action 序列。
- [ ] 工具预算最多 3 次，耗尽后输出限制说明。

**验证方式：** `pytest tests/test_requirement_interpreter.py -v`；检查两个 Case 的 trace。  
**依赖：** Task 3  
**涉及文件：** `src/pr_decision/models.py`、`src/pr_decision/agents/__init__.py`、`src/pr_decision/agents/requirement.py`、`src/pr_decision/prompts/requirement.md`、`src/pr_decision/tools/__init__.py`、`src/pr_decision/tools/risk_patterns.py`、`knowledge/security-risk-patterns.yaml`、`tests/test_requirement_interpreter.py`  
**规模评级：** M（8 个文件）  
**预计：** 0.40 人日

#### Task 5: 实现 Requirement-aware Diff Selection 与基础映射

**描述：** 解析 unified diff、选择受预算约束的 hunk，并由 Change Mapper 输出覆盖状态与可回查 CodeEvidence；此阶段不写临时工具触发器。

**验收标准：**
- [ ] evidence 可回查原 patch，超预算内容进入 `omitted_files`。
- [ ] L1/L2 需求获得 mapping；L3 使用 `not_assessable`。
- [ ] 相同输入的 hunk 选择确定性一致。

**验证方式：** `pytest tests/test_diff_mapping.py -v`；人工抽查 evidence 行号。  
**依赖：** Task 2、Task 4  
**涉及文件：** `src/pr_decision/models.py`、`src/pr_decision/diff_parser.py`、`src/pr_decision/diff_selector.py`、`src/pr_decision/agents/change_mapper.py`、`src/pr_decision/prompts/change_mapper.md`、`tests/test_diff_mapping.py`  
**规模评级：** M（6 个文件）  
**预计：** 0.50 人日

#### Task 5a: 收敛 Context Resolver 的完整 L0–L3 输入分级

**描述：** 基于 Task 4 对需求来源的处理和 Task 5 对 Diff 可用性的处理，完整实现 `Context Resolver` 的 L0–L3 分级、来源冲突保留与能力决策。Task 1 只实现“无有效 Diff 时返回基础 L0 降级结果”的最小行为；本任务才负责正式需求文档识别、L1/L2/L3 的细粒度区分及全链路一致性。

**验收标准：**
- [ ] 正式需求文档配合 PR Description/Diff 分类为 L1；详细 PR Description 或 Commit message 配合 Diff 分类为 L2；PR 标题、简短 Commit 信息或仅 Diff 分类为 L3。
- [ ] 缺少有效 Diff、输入无法解析、或冲突无法判定时分类为 L0；L0 仅输出缺失信息与安全建议，并跳过业务判断。
- [ ] 输入不足导致的 L0 不抛出系统错误；内部 Schema 校验失败或阶段状态缺失仍显式失败，二者具有可区分的错误/结果类型。
- [ ] PRD 与 PR Description 冲突时保留来源与冲突说明，不擅自选择一方作为事实。

**验证方式：** `pytest tests/test_context_resolver.py -v`。  
**依赖：** Task 4、Task 5  
**涉及文件：** `SPEC.md`、`src/pr_decision/context_resolver.py`、`src/pr_decision/models.py`、`src/pr_decision/pipeline.py`、`tests/fixtures/context_levels.json`、`tests/test_context_resolver.py`  
**规模评级：** M（6 个文件）  
**预计：** 0.35 人日

#### Task 6: 将 Python callers 与 nearby-control 工具注册到 Change Mapper

**描述：** 用 `ast` 实现一层可能调用方和附近控制观察，并作为 Task 3 中的受限工具提供给 Change Mapper，而非按外部条件固定调用。

**验收标准：**
- [ ] callers 返回位置、表达式和“可能调用方”限制。
- [ ] control 只返回 present/absent_in_window/unknown，不确认漏洞。
- [ ] 路径越界、符号链接和非 Python 输入安全降级。

**验证方式：** `pytest tests/test_code_tools.py tests/test_change_mapper_tools.py -v`；确认 fixture repo 无变化。  
**依赖：** Task 3、Task 5  
**涉及文件：** `src/pr_decision/tools/python_callers.py`、`src/pr_decision/tools/control_nearby.py`、`src/pr_decision/path_guard.py`、`src/pr_decision/agents/change_mapper.py`、`src/pr_decision/prompts/change_mapper.md`、`tests/test_code_tools.py`、`tests/test_change_mapper_tools.py`、`tests/fixtures/code_repo/service.py`、`tests/fixtures/code_repo/controls.py`、`tests/fixtures/code_repo/notes.txt`  
**规模评级：** M（10 个文件）  
**预计：** 0.45 人日

#### Task 7: 将 Risk Synthesizer 与 threat tool 注册到统一循环

**描述：** 综合上游产物生成最多三个 Reviewer 问题；安全候选由模型决定是否请求 threat 分类，随后用反证复核降级不充分候选。

**验收标准：**
- [ ] Top 3 含 evidence、reviewer_question、counter_evidence 与复核状态。
- [ ] attention priority 与 security severity 分离，普通业务默认 `not_applicable`。
- [ ] confidence `<0.60` 或反证失败候选只进入 limitations。

**验证方式：** `pytest tests/test_risk_synthesizer.py tests/test_risk_tools.py -v`。  
**依赖：** Task 3、Task 4、Task 5  
**涉及文件：** `src/pr_decision/agents/risk.py`、`src/pr_decision/prompts/risk.md`、`src/pr_decision/tools/threat_classifier.py`、`src/pr_decision/brief_renderer.py`、`tests/test_risk_synthesizer.py`  
**规模评级：** M（5 个文件）  
**预计：** 0.45 人日

### Checkpoint: Phase 2 — 真实 Agent 而非伪装 Workflow

- [x] 三个 Agent 都通过同一 `StructuredAction` 协议决定工具调用；没有“高风险关键词即调用”的外部触发器。
- [x] 当前 PR 证据可支撑关注点，普通 Case 不被强行安全化。
- [x] 若 action 序列没有信息价值或 Schema 失败率不可接受，先修 Action/Prompt，不新增功能。

#### 执行记录（2026-08-09，Task 4–7 轻量审查）

- **通过**：三个 Agent 均通过同一个 `ToolLoop` 消费项目自定义 `StructuredAction`。证据：`src/pr_decision/agents/requirement.py:35-38`、`src/pr_decision/agents/change_mapper.py:76-79`、`src/pr_decision/agents/risk.py:51-56` 只注册工具和调用共享循环；`src/pr_decision/tool_loop.py:56-113` 统一解析、白名单校验、预算控制、执行和回传。`tests/test_action_schema.py::test_rejects_vendor_native_tool_call_fields` 证明厂商原生 `tool_calls` 被拒绝；源码搜索未发现厂商原生 tool-call 调用。
- **通过**：工具调用由模型 action 决定，没有 Agent 外部的“高风险关键词即调用”触发器。`tests/test_requirement_interpreter.py::test_model_can_choose_different_action_sequences_for_two_cases`、`tests/test_change_mapper_tools.py::test_change_mapper_can_finish_without_tools_even_when_they_are_registered`、`tests/test_risk_synthesizer.py::test_risk_synthesizer_emits_traceable_focus_without_security_tool` 分别证明工具已注册时模型仍可直接 final；Task 7 的关键词规则只在模型显式调用 `classify_threat_category` 后做分类，不负责触发调用。
- **通过**：Reviewer Focus 必须同时引用需求和代码证据，普通 Case 不被强行安全化。证据：`src/pr_decision/agents/risk.py:118-136` 校验 evidence ID 归属；`src/pr_decision/agents/risk.py:138-158` 在没有 threat tool 结果时强制 `security_severity=not_applicable`；对应 `tests/test_risk_synthesizer.py::test_risk_synthesizer_emits_traceable_focus_without_security_tool` 和 `::test_model_can_request_threat_classification_through_structured_action` 均通过。
- **通过**：低置信度和反证失败候选不会进入 Top 3。证据：`src/pr_decision/agents/risk.py:160-177` 将 `confidence < 0.60` 与 `review_status=failed` 分别降级为结构化 limitation；`src/pr_decision/quality_gate.py:71-89` 对进入共享门禁的低置信度候选再次降级；`tests/test_risk_synthesizer.py::test_low_confidence_and_failed_falsification_only_enter_limitations` 与 `tests/test_quality_gate.py::test_downgrades_low_confidence_top_review_focus_to_limitations` 均通过。
- **通过（当前阶段证据范围）**：FakeProvider 用例已证明 action 序列可以随上下文变化，工具结果能增加可追溯 evidence，Schema 失败可观测且仅修复一次；本轮未观察到不可接受的失败率。Task 8 仍负责用正式 autonomy cases 独立验证 action 信息增益和按 Agent 汇总失败率，本记录不提前宣称真实 Provider 已达标。
- **安全专项通过**：`src/pr_decision/path_guard.py:14-47` 拒绝 symlink 根、绝对路径、`..`、非 Python 文件及解析后不在 repo root 内的路径；`src/pr_decision/tools/python_callers.py:72-91` 使用 `followlinks=False`、过滤目录 symlink，并仅执行 `read_text` 与 `ast.parse`；nearby-control 同样只读。`tests/test_code_tools.py` 覆盖路径越界、绝对路径、symlink、非 Python 降级和扫描前后 fixture hash 不变。本轮 Phase 2 定向测试 `54 passed`，全量测试 `60 passed`，Ruff `All checks passed!`。
- **可记录到 Open Questions、非 Phase 3 阻断项**：当前路径校验与实际 `read_text` 之间仍存在外部进程并发替换文件的理论 TOCTOU 窗口，现有测试覆盖静态 symlink，不覆盖句柄级 no-follow。Phase 3 使用冻结离线 fixture，可继续；在接入可并发变化或不受控仓库前，应重新评估稳定快照或平台级 no-follow 读取。
- **结论**：未发现必须在进入下一 Phase 前修复的问题；Phase 2 可以进入 Phase 3。

### Phase 3: 自主性证据、Showcase 与核心评估（1.55 人日）

#### Task 8: 独立验证 action 序列差异与 Schema 失败率

**描述：** 用同类型、信息充分度不同的两个 Case 验证模型在统一动作协议中能产生不同 action 序列；该任务只验证既有循环，不重构 Task 4/6/7。

**验收标准：**
- [ ] trace 能显示至少一个充分 Case 零调用或少调用、一个不足 Case 多调用，且 reason 可读。
- [ ] 报告每个 Agent 的 Schema 失败率、修复重试率、工具调用次数和预算耗尽次数。
- [ ] 失败时区分模型 JSON 不合法、工具参数不合法和工具结果不足，不用固定规则伪造差异。

**验证方式：** `pytest tests/test_agent_autonomy.py -v`；`python -m pr_decision.evaluation trace-report --cases tests/fixtures/autonomy_cases.json`。  
**依赖：** Task 4、Task 6、Task 7  
**涉及文件：** `tests/fixtures/autonomy_cases.json`、`tests/test_agent_autonomy.py`、`src/pr_decision/evaluation/trace_report.py`、`docs/model-capability-report.md`  
**规模评级：** M（4 个文件）  
**预计：** 0.50 人日

#### Task 9: 正式冻结两个 Showcase 与 Ground Truth

**描述：** 将 smoke Case 和一个不同场景 Case 固定为公开 Showcase，核验来源、SHA、License、初始 patch 与轻量参考答案，防止在最后一天才接触真实数据。

**验收标准：**
- [ ] 两个 Case 都有来源、SHA、License、场景标签和可运行输入。
- [ ] Ground Truth 覆盖 requirement points、mapping、review focus、known limitations。
- [ ] 参考答案在模型结果前冻结，Review Comment 不进入输入。

**验证方式：** `python scripts/validate_dataset.py datasets/showcase/manifest.jsonl`；人工复核 PR 页面及 SHA。  
**依赖：** Task 1、Task 8  
**涉及文件：** `datasets/showcase/case-001.json`、`datasets/showcase/case-002.json`、`datasets/showcase/manifest.jsonl`、`scripts/validate_dataset.py`  
**规模评级：** M（4 个文件）  
**预计：** 0.45 人日

#### Task 10: 实现基础评分与核心消融

**描述：** 为两个 Showcase 计算 Requirement Recall、Mapping Precision、Evidence Validity、Focus Recall@3、Search Space Reduction、成本和 Schema 失败率；必须完成 Diff-only vs Requirement+Diff，其余两组只在有缓冲时做。

**验收标准：**
- [x] 单命令生成逐 Case 与聚合 JSON/Markdown，Evidence Validity 可确定性复核。
- [x] 报告核心消融、失败/退化 Case 与样本量限制。
- [x] 不将离线代理指标表述为 Reviewer 已节省 30% 时间。

**验证方式：** `python -m pr_decision.evaluation run --manifest datasets/showcase/manifest.jsonl --ablation requirement`；`pytest tests/test_evaluation.py -v`。  
**依赖：** Task 8、Task 9  
**涉及文件：** `src/pr_decision/evaluation/dataset.py`、`src/pr_decision/evaluation/metrics.py`、`src/pr_decision/evaluation/runner.py`、`src/pr_decision/evaluation/sessions.py`、`tests/test_dataset_validator.py`、`tests/test_evaluation.py`、`docs/evaluation-report.md`、`storage/evaluation/evaluation-report.json`
**规模评级：** M（核心实现、校验接口、测试与报告）
**预计：** 0.60 人日

### Checkpoint: Phase 3 — 核心假设验证

- [x] 有真实 PR、trace 和指标证明系统不是仅将固定 Workflow 包装成 Agent。
- [x] 用数据比较 Requirement+Diff 与 Diff-only；未提升时如实写“假设未获支持”。
- [x] 只在剩余 0.3 人日明确存在时启动任何 Deferred 工作。

#### 执行记录（2026-08-09，Task 8–10 轻量审查）

- **不通过**：真实 PR、trace 与指标尚未共同证明系统不是固定 Workflow。Task 8 的 `src/pr_decision/evaluation/trace_report.py:122-147` 确实让三个真实 Agent 通过共享 `ToolLoop` 运行，`docs/model-capability-report.md` 也展示充分 Case 零调用、不足 Case 多调用；但输入动作来自 `FakeProvider` 的预写脚本，报告已明确声明其“不建立本地模型能力”。更关键的是，Task 10 的 `src/pr_decision/evaluation/runner.py:143-193` 没有消费 Agent、Trace 或结构化阶段产物，而是直接将原始 requirement/Diff 拼成词法候选，并从全部 diff hunk 自行构造 mapping/evidence。因此当前指标不能与 Task 8 trace 组成产品假设证据。**必须在进入下一 Phase 前修复**：让两组消融走同一三 Agent/`StructuredAction` 评估入口，仅改变 requirement 是否提供，并评分其结构化输出；FakeProvider 结果只能标为协议/fixture 回归，不能冒充模型能力。
- **通过（结论表达），但实现存在阻断缺口**：`docs/evaluation-report.md` 和 `storage/evaluation/evaluation-report.json` 已逐 Case/聚合比较 Diff-only 与 Requirement+Diff；Requirement+Diff 的 Focus Recall@3 代理值为 `0.204`，未达到 `0.60` gate，报告如实写为 `not_supported`，并披露两个小 Case、词法代理和未做真实 Reviewer 时间实验。然而 `src/pr_decision/evaluation/runner.py:128-140` 绕过 Task 9 的 manifest SHA、Pydantic Schema 与 Review Comment 泄漏校验，且 `runner.py:69-76,105` 任一 Case 异常会中断整批、`failed_cases` 永远硬编码为空，不满足“保留失败 Case”。**必须在进入下一 Phase 前修复**：复用冻结数据集的单一验证/加载接口，并将每个 Case 的执行异常结构化记录到 `failed_cases` 后继续聚合；补 tampered SHA、非法 Schema、路径逃逸和单 Case 失败不中断批次的测试。
- **通过**：未启动 Deferred。`git diff --name-only 70a7134..227ba7c` 仅包含 Task 8–10 的 autonomy fixtures/report、两个 Showcase/manifest/validator、evaluation runner/metrics/tests 与对应文档；`web/`、`datasets/benchmark/`、`scripts/collect_github_cases.py` 和 API adapter 均不存在。
- **Architecture Decisions 通过**：源码中没有厂商原生 `tool_calls` 调用；`src/pr_decision/model_provider.py` 只返回项目 payload，`src/pr_decision/structured_action.py` 定义并严格解析 `StructuredAction`，`tests/test_action_schema.py::test_rejects_vendor_native_tool_call_fields` 通过。Task 4/6/7 仍只向共享 `ToolLoop` 注册工具，未发现 Agent 外部确定性触发器。`src/pr_decision/agents/risk.py:160-176` 与 `src/pr_decision/quality_gate.py:71-89` 双层降级 `confidence < 0.60` 的候选；对应两条回归测试均通过，低置信度结论不会进入 Top 3。
- **安全专项通过（限定范围）**：`src/pr_decision/path_guard.py:14-47` 拒绝 symlink root/组件、绝对路径、`..`、非 Python 文件及解析后越界路径；`scripts/validate_dataset.py:168-175` 和 `src/pr_decision/evaluation/runner.py:134-139` 均先 `resolve(strict=True)` 再执行 `relative_to(root)`，manifest symlink/路径逃逸会被拦截。`tests/test_code_tools.py` 的路径越界、绝对路径、symlink 与只读 hash 测试全部通过；源码未发现执行被审查仓库代码的路径。Phase 2 已记录的读取时 TOCTOU 理论窗口仍是 Open Question，不因 Phase 3 扩大。
- **可以记录到 Open Questions**：Windows 当前环境直接运行 `pytest` 时，`tests/test_dataset_validator.py` 无法导入仓库根目录下的 `scripts` 包；同一解释器使用 `python -m pytest` 时定向 `36 passed`、全量 `69 passed`。这属于测试入口/打包可移植性，不影响运行逻辑，可在后续把 validator 移入可安装的 `pr_decision` 包后消除。
- **验证摘要**：Task 8 trace 命令成功，充分 Case 三 Agent 均 `0` 次工具调用，不足 Case 分别为 `2/2/1` 次，Requirement Agent Schema failure/repair retry rate 均为 `0.200`；Task 9 validator 输出 `case_count=2`、`distinct_repositories=2`、`review_comments_in_inputs=0`；Task 10 输出 `sample_size=2`、四个 degraded run、`hypothesis_status=not_supported`；Phase 3 与硬约束定向测试 `36 passed`，全量 `69 passed`，Ruff `All checks passed!`。
- **结论**：Phase 3 当前**不可以进入下一阶段**；必须先修复评估未走真实 Agent/StructuredAction 产物、未复用冻结数据校验以及失败 Case 无法保留这组 Task 10 问题，再重跑本 Checkpoint。

#### 执行记录（2026-08-09，Phase 3 阻断修复后复审）

- **通过**：四份消融 Session 均由 DeepSeek V4 Pro 通过同一三 Agent/`StructuredAction` 链路生成，分别包含真实 `requirement.json`、`mapping.json`、`risk.json`、trace 与 metrics；`src/pr_decision/evaluation/runner.py` 只从这些结构化产物取得候选内容，原始 patch 仅用于 evidence 路径/行号审计。四份 Session 共 12 次 StructuredAction 推理，最终运行均为 0 次 Schema 失败、0 次修复重试；这组数字保留为真实观测，不用重试成功掩盖首次失败。
- **通过**：核心消融已基于真实 Agent 产物重算。Diff-only / Requirement+Diff 的聚合 Requirement Recall 为 `0.045 / 0.206`，Focus Recall@3 为 `0.000 / 0.089`，Mapping Precision 与 Evidence Validity 均为 `1.000`。Requirement+Diff 虽有局部提升，但仍未达到 release gates，报告如实给出 `hypothesis_status=not_supported`。四次 Session 均成功完成且 `failed_cases=[]`；其中 `case-001:diff_only` 与 `case-002:requirement_diff` 因低置信度候选进入 limitations 而发生 Pipeline 保守降级，四次运行则都因指标不足而未过 Release Gate。这三种状态在报告中分别呈现。
- **通过**：Task 9 校验逻辑已迁入可安装的 `src/pr_decision/evaluation/dataset.py`，validator 脚本、Session 生成器和 runner 共用 `load_validated_cases`，不再各自实现校验。回归测试覆盖 manifest SHA 篡改、非法 Session Schema、缺失 Session 后继续批次，并将失败结构化记录为 case/mode/error type/message。
- **Architecture Decisions 通过**：真实 Provider 仍只返回项目 `StructuredAction`，不存在厂商原生 `tool_calls` 旁路；Task 4/6/7 的工具仍注册在共享 `ToolLoop`；`confidence < 0.60` 仍由 Risk Agent 与 QualityGate 降级，不进入 Top 3。最终结果修复也注册在同一循环，`failure_category` 区分 `final_output_schema`（字段/枚举错误）与 `final_output_contract`（例如未知 evidence），首次错误详情和重试次数会持久化到 trace/metrics。
- **通过**：没有启动 no-tools、no-falsification 或任何其他 Deferred 工作。运行 session 继续保持本地且由 `.gitignore` 排除。
- **验证摘要**：DeepSeek V4 Pro probe 返回 `structured_action_supported=true`；四份 Session 生成成功；Task 10 原验证命令输出 `sample_size=2`、`failed_cases=[]`、`hypothesis_status=not_supported`；Task 10 验证测试 `6 passed`，全量测试 `78 passed`，Ruff `All checks passed!`。
- **结论**：Checkpoint 三项全部通过，原 Phase 3 阻断项已解除，**可以进入下一阶段**。

### Phase 2 / Deferred Tasks（不进入 5 天排期）

#### Deferred D1: Showcase 扩至 4 个

**描述：** 新增两个不同复杂度公开 PR。  
**验收标准：** 4 个 Case 均有 provenance/Ground Truth；覆盖普通、跨模块和安全条件场景；无泄漏。  
**验证方式：** `python scripts/validate_dataset.py datasets/showcase/manifest.jsonl`。  
**依赖：** Task 9  
**涉及文件：** 两个新增 Case、`datasets/showcase/manifest.jsonl`  
**规模评级：** M  
**预计：** 0.5 人日

#### Deferred D2: Benchmark 扩至 10–15 个

**描述：** 建立公开 PR 采集/冻结流程和轻量标注。  
**验收标准：** SHA/License 完整；批量评估可运行；按输入等级分桶。  
**验证方式：** dataset validator 与 evaluation runner。  
**依赖：** Task 10、D1  
**完成状态：** 已完成。沿用 Task 9 统一 manifest 与 validator，将数据集扩至 11 个公开 Python PR Case；22 组 DeepSeek V4 Pro Session 全部完成，聚合结论保持 `not_supported`。
**涉及文件：** `datasets/showcase/manifest.jsonl`、`datasets/showcase/case-003.json` 至 `case-011.json`、evaluation report
**规模评级：** M  
**预计：** 1.0 人日

#### Deferred D3: Benchmark 扩至 20–30 个

**描述：** 增补规模/等级/失败分布。  
**验收标准：** 总数与分桶达标；聚合报告更新；失败 Case 被保留。  
**验证方式：** validator 与聚合报告。  
**依赖：** D2  
**涉及文件：** benchmark manifest、Case artifact 组、evaluation report  
**规模评级：** M  
**预计：** 1.0 人日

#### Deferred D4: 补齐两组消融

**描述：** 运行 no-tools 与 no-falsification。  
**验收标准：** 三组配置可重复；质量和成本同报；不删失败。  
**验证方式：** `--ablation all`。  
**依赖：** Task 10、D2  
**涉及文件：** runner、metrics、tests、report  
**规模评级：** M  
**预计：** 0.5 人日

#### Deferred D5: Stress Corpus 50–100 个

**描述：** 验证 token budget、降级、吞吐和成本。  
**验收标准：** 50–100 可追溯 Case；批量不中断；失败分类可见。  
**验证方式：** stress runner。  
**依赖：** D2  
**涉及文件：** stress manifest、collector、runner  
**规模评级：** M  
**预计：** 1.0 人日

#### Deferred D6a: 本地 Review API 与输入预检查

**描述：** 为真实交互定义稳定的本地 FastAPI 合同。`preflight` 只执行确定性输入校验与 Context Resolver；创建 Review 的接口只接受标题、描述、需求来源、unified Diff、可选本地只读仓库路径和本次远程模型授权，不接收内部 `RequirementSet`、Evidence、conflicts 或模型 Key。
**验收标准：** 统一错误结构；有效 Diff 可得到 L1/L2/L3；缺失/非法 Diff 与未解决冲突返回 L0 且不调用模型；仓库路径经只读边界校验；浏览器请求中没有 API Key。
**验证方式：** `pytest tests/test_api.py -v`；API contract tests 覆盖 L0-L3、路径逃逸与远程模型未授权。
**依赖：** Task 10
**涉及文件：** `src/pr_decision/api.py`、API Pydantic models、Context Resolver adapter、`tests/test_api.py`
**规模评级：** M
**预计：** 1.0 人日

#### Deferred D6b: 本地运行状态、Session 与报告下载

**描述：** 在不改变现有 Agent 职责的前提下，创建本地 Review 任务并将 Pipeline 产物落入 SessionStore。提供状态读取、阶段事件（SSE，轮询可降级）和 `brief.md` 下载；运行状态必须区分 waiting input、running、complete、conservative degradation 与 failed。
**验收标准：** 从 API 发起的完整运行与 CLI/Pipeline 使用同一结构化产物和质量门禁；用户能在失败/降级后回到原输入；Session 中保留输入、三个 Agent 产物、trace、metrics 与 Brief；不执行被审查仓库代码。
**验证方式：** API integration test 使用 FakeProvider；人工本地运行验证事件顺序、降级状态和 Brief 下载。
**依赖：** D6a
**涉及文件：** API service、Session adapter、event model、`tests/test_api.py`、`tests/test_session_store.py`
**规模评级：** M
**预计：** 1.0 人日

#### Deferred D7a: React 新建 Review 与输入就绪度

**描述：** 建立本地 Review 工作台的列表页和新建页。用户可添加多张需求来源卡片、粘贴/上传 Diff、填写可选只读仓库路径，并在提交前看到 L0-L3 与可用能力；不暴露 JSON 或内部 schema 字段。
**验收标准：** 只有 Diff 可明确进入 L3；无效 Diff 不能提交；用户输入在 L0/网络失败时保留；远程模型运行前显示逐次授权提示；表单和错误可键盘访问。
**验证方式：** `npm run build --prefix web`；组件测试覆盖输入状态；浏览器手测 320/768/1024/1440px。
**依赖：** D6a
**涉及文件：** `web/src/pages/ReviewList.tsx`、`web/src/pages/NewReview.tsx`、form components、API client、styles、前端 tests
**规模评级：** M
**预计：** 1.0 人日

#### Deferred D7b: React 分析进度与结果工作台

**状态：** 已完成（2026-08-11）。本地详情 API 只读取并验证当前 Review 自己的持久化 Session artifacts；前端以轮询展示实时阶段，并在完成后以 reviewer-facing 视图呈现需求、映射、Focus、Evidence、Trace 和 Brief。失败、L0 等待输入及 conservative degradation 均不会伪装为成功结果。

**描述：** 实现同一 Review 详情页的分析中和完成态：阶段时间线、概览、需求理解、代码映射、Review Focus、Evidence Diff 抽屉、可读 Trace 与 Brief 导出。视觉为克制的开发者审查界面，不做聊天页或通用 AI 卡片墙。
**验收标准：** 不展示原始 JSON；Evidence 可定位至文件/行号/Diff 片段；P0/P1/P2 与 security severity 分离；limitations、L3 与 conservative degradation 明确可见；窄屏仍可查看代码证据。
**验证方式：** `npm run build --prefix web`；组件测试覆盖 complete/degraded/failed；浏览器手测键盘导航和 evidence drawer。
**依赖：** D6b、D7a
**涉及文件：** `web/src/pages/ReviewDetail.tsx`、result components、Trace view、Diff drawer、styles、前端 tests
**规模评级：** L（拆分为多个可独立测试组件）
**预计：** 1.5 人日

#### Deferred D8: Replay 复用、Playwright 与静态部署

**描述：** 让公开预计算 Showcase 复用结果工作台的只读渲染器；为本地真实流程和 Replay 建立浏览器回归。GitHub Pages 仅部署无 Key、无在线模型、无本地仓库访问的 Replay。
**验收标准：** Case 可切换、证据可定位、公开数据脱敏；本地 E2E 覆盖输入→预检查→分析状态→结果→Brief 下载；Pages 不包含 API Key、真实 session 或真实分析入口。
**验证方式：** Playwright、`npm run build --prefix web`、Pages workflow。
**依赖：** D7b、D1
**涉及文件：** demo data adapter、Playwright config/spec、Pages workflow、README 运行说明
**规模评级：** M
**预计：** 1.0 人日

## Risks and Mitigations

| 风险 | 影响 | 缓解方式 |
|---|---|---|
| 本地模型 StructuredAction 不稳定 | High | Task 3 早期 probe；记录失败率；FakeProvider 保证测试，必要时换 Provider 而不重写循环 |
| 真实 PR 与 Fixture 格式差异 | High | Task 1 Day 1 就使用公开 PR smoke fixture，Task 9 再做正式审计 |
| Tool loop 返工 | High | Task 3 先行；Task 4/6/7 只能注册工具，不得自建触发逻辑 |
| 5 天预算被复杂任务吞没 | High | Task 3=0.75、Task 5a=0.35、Task 8=0.5、Task 10=0.6 的独立估时；总计 5.05，需重新评估缓冲，Deferred 隔离 |
| AST 同名误报 | Medium | 只称可能调用方，保留解析限制，低置信度不进 Top 3 |
| 两个 Case 统计力不足 | High | 只判断方向性/可行性；不宣称通用效果，后续以 Benchmark 扩容 |
| Ground Truth 被模型污染 | High | Task 9 先冻结参考答案；Review Comment 不进输入 |

## Open Questions

- `confidence < 0.60`、attention 权重、工具预算和超时均是初始假设，需按前两个真实 Case 校准。
- 合理的 Schema 失败率/重试率阈值尚未知；Task 8 先报告，不在计划阶段虚构 gate。
- 不同本地模型的 JSON 与 action reason 质量需要 provider probe 选择，不能预先假定 Ollama 或任一模型必然稳定。
- STRIDE/3×3 风险矩阵的颗粒度是否足够，只能由安全相关 Case 检查。
- Requirement Recall 与 unsupported claim 哪些可确定性评分、哪些需人工 rubric，在 Task 10 固化。
