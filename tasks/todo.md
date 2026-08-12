# ReviewLens MVP Task Checklist

> 单人 Must-have：5.05 人日；原有 0.3 人日风险缓冲需重新评估。所有 Deferred 都不进入 5 天排期。

## Phase 1: 垂直骨架与 Agent 基础设施

- [x] **Task 1：真实公开 PR smoke 纵向骨架**（S，预计：0.25 人日）
  - 描述：以小型公开 Python PR 的真实 patch 跑 stub 三 Agent 至 `brief.md`。
  - 验收：①有效 Diff 时四份产物生成；②Brief 有需求/位置/问题；③缺少有效 Diff 或输入无法解析时，Pipeline 输出 `input_level=L0` 的降级结果（列出缺失信息与安全建议），不生成覆盖、风险或 Reviewer Focus 结论，且不视为程序错误；④内部上游结构化状态缺失或无法通过 Pydantic 校验时，Pipeline 显式失败。
  - 验证：`python -m pr_decision.cli analyze --case tests/fixtures/real_pr_smoke.json --output storage/sessions/smoke`；人工核对 patch。
  - 依赖：无；文件：`pyproject.toml`、models、pipeline、cli、real_pr_smoke fixture。

- [x] **Task 2：SessionStore 与最小质量门禁**（M，预计：0.35 人日）
  - 描述：落盘、验证 evidence/L3/confidence/Top 3，并固定 fake E2E；Trace/Metrics 在本任务只建立占位产物，真实内容由 Task 3 填充。
  - 验收：①Session 含输入副本、三阶段产物、Brief 及明确的 Trace/Metrics 占位；②候选字段中的非法 evidence、L3 coverage 与低置信度/不完整 Top 3 被拒绝；③离线 E2E 字节级可重复。
  - 验证：`pytest tests/test_pipeline_e2e.py tests/test_quality_gate.py -v`。
  - 依赖：Task 1；文件：session store、quality gate、两份 tests。

- [x] **Task 3：StructuredAction 循环、trace 与 Provider probe**（M，预计：0.75 人日）
  - 描述：定义项目动作协议，统一验证—执行—回传循环；不使用厂商原生 `tool_calls` 作为领域契约；安全策略违规返回可追溯的 `degraded` 结果。
  - 验收：①FakeProvider 支持 final/call_tool，未知工具与预算耗尽安全降级；②trace 保存 action/tool/arguments/reason/校验/重试/时序，不保存厂商字段；③每次报告 Schema 失败率与重试率，SessionStore 可落盘真实观测结果。
  - 验证：`pytest tests/test_tool_loop.py tests/test_action_schema.py -v`；`python -m pr_decision.cli probe-provider`。
  - 依赖：Task 2；文件：structured action、tool loop、trace、provider、test。

### Checkpoint: Phase 1

- [ ] 真实 patch 已在主链路中；StructuredAction 已使 Agent 决策与厂商协议解耦。
- [ ] 当前只证明链路存在，不宣称优于 Diff-only。

## Phase 2: 三 Agent 的真实最小能力

- [x] **Task 4：Requirement Agent 注册风险模式工具**（M，预计：0.40 人日）
  - 描述：生成可追溯需求/Gherkin，由模型经 StructuredAction 决定是否查风险模式。
  - 验收：①L1/L2 可追溯；②充分/不足输入 action 可不同；③最多 3 次并可降级。
  - 验证：`pytest tests/test_requirement_interpreter.py -v`；检查 trace。
  - 依赖：Task 3；文件：agent、prompt、tool、patterns、test。

- [x] **Task 5：Diff Selection 与基础 Change Mapping**（M，预计：0.50 人日）
  - 描述：解析/压缩 Diff，输出可回查 coverage 与 evidence，不写临时触发器。
  - 验收：①evidence/omitted 可查；②L1/L2 有 mapping、L3 降级；③选择确定性。
  - 验证：`pytest tests/test_diff_mapping.py -v`；抽查行号。
  - 依赖：Task 2、Task 4；文件：parser、selector、agent、prompt、test。

- [x] **Task 5a：Context Resolver 完整 L0–L3 输入分级**（M，预计：0.35 人日）
  - 描述：在 Task 4/5 的需求来源与 Diff 能力基础上，完整区分 L0–L3、保留冲突来源，并将 L0 的基础降级扩展为可复现的输入分级结果。
  - 验收：①正式需求文档与 PR Description/Commit/Diff 输入按 L1–L3 分级；②缺少有效 Diff、不可解析输入或无法判定的冲突进入 L0；③L0 跳过业务判断，仅输出缺失信息和安全建议；④输入不足不与内部 Schema/阶段状态错误混同。
  - 验证：`pytest tests/test_context_resolver.py -v`。
  - 依赖：Task 4、Task 5；文件：context resolver、models、pipeline、context resolver test。

- [x] **Task 6：Change Mapper 注册 callers/control 工具**（M，预计：0.45 人日）
  - 描述：将 AST callers 与附近控制作为 Task 3 循环工具，而非固定条件触发。
  - 验收：①callers 有限制；②control 仅观察枚举；③越界/非 Python 降级。
  - 验证：`pytest tests/test_code_tools.py tests/test_change_mapper_tools.py -v`；确认 repo 未变。
  - 依赖：Task 3、Task 5；文件：两个 tool、path guard、mapper、test。

- [x] **Task 7：Risk Agent 注册 threat 工具并反证复核**（M，预计：0.45 人日）
  - 描述：生成 Top 3；安全候选由模型决定是否分类，反证失败/低置信项降级。
  - 验收：①Top 3 有证据/问题/反证；②priority 与 severity 分离；③低置信进 limitations。
  - 验证：`pytest tests/test_risk_synthesizer.py tests/test_risk_tools.py -v`。
  - 依赖：Task 3、Task 4、Task 5；文件：risk agent、prompt、classifier、renderer、test。

### Checkpoint: Phase 2

- [ ] 各 Agent 均通过 StructuredAction 自主决定工具，外部代码只限制安全边界。
- [ ] 若 action 没有带来证据增益或 Schema 失败不可接受，先修主链路。

## Phase 3: 自主性、Showcase 与评估

- [x] **Task 8：验证 action 序列差异与 Schema 失败率**（M，预计：0.50 人日）
  - 描述：用同类充分/不足 Case 验证 action 序列差异；只验证，不重构已有工具。
  - 验收：①充分/不足 Case 调用不同；②按 Agent 报失败率/重试/预算；③错误分类明确。
  - 验证：`pytest tests/test_agent_autonomy.py -v`；`python -m pr_decision.evaluation trace-report --cases tests/fixtures/autonomy_cases.json`。
  - 依赖：Task 4、Task 6、Task 7；文件：cases、test、trace report、capability report。

- [x] **Task 9：冻结两个真实 Showcase 与 Ground Truth**（M，预计：0.45 人日）
  - 描述：正式核验 smoke Case 和第二个 Case 的来源、SHA、License 与参考答案。
  - 验收：①两个 Case 可运行且来源完整；②Ground Truth 覆盖四类字段；③答案先于模型冻结。
  - 验证：`python scripts/validate_dataset.py datasets/showcase/manifest.jsonl`；人工复核 PR/SHA。
  - 依赖：Task 1、Task 8；文件：两个 Case、manifest、validator。

- [x] **Task 10：基础评分与 Diff-only 核心消融**（M，预计：0.60 人日）
  - 描述：计算质量、搜索范围、成本和 Schema 失败率，至少完成 Requirement+Diff 对比 Diff-only。
  - 验收：①逐 Case/聚合报告；②保留失败/退化 Case；③不声称 30% 时间提升。
  - 验证：`python -m pr_decision.evaluation run --manifest datasets/showcase/manifest.jsonl --ablation requirement`；`pytest tests/test_evaluation.py -v`。
  - 依赖：Task 8、Task 9；文件：metrics、runner、test、report、evaluation gitkeep。

### Checkpoint: Phase 3

- [x] 真实 PR、动作 trace 和核心消融共同证明/证伪产品假设。
- [ ] 仅当 0.3 人日缓冲尚在时，才启动 Deferred。

## Phase 2 / Deferred（不进入 5 天排期）

- [ ] **D1：Showcase 扩至 4 个**（M，0.5 人日）— 验收：4 个 provenance/Ground Truth 完整；验证：dataset validator；依赖：Task 9；文件：2 个 Case、manifest。
- [x] **D2：Benchmark 扩至 10–15 个**（M，1.0 人日）— 已冻结 11 个公开 Python PR Case；SHA/License/Ground Truth/泄漏校验与 22 组 DeepSeek V4 Pro Session 完整；validator + runner 通过，结论保持 `not_supported`。
- [ ] **D3：Benchmark 扩至 20–30 个**（M，1.0 人日）— 验收：数量/分桶/失败 Case 完整；验证：validator + report；依赖：D2；文件：manifest、artifacts、report。
- [ ] **D4：补齐 no-tools 与 no-falsification 消融**（M，0.5 人日）— 验收：质量成本同报；验证：`--ablation all`；依赖：Task 10、D2；文件：runner、metrics、tests、report。
- [ ] **D5：Stress Corpus 50–100 个**（M，1.0 人日）— 验收：可追溯/失败分类；验证：stress runner；依赖：D2；文件：stress manifest、collector、runner。
- [x] **D6a：本地 Review API 与输入预检查**（M，1.0 人日）— 验收：稳定合同、L0–L3、只读路径、无 Key 浏览器暴露；验证：API contract tests；依赖：Task 10。
- [x] **D6b：本地运行状态、Session 与报告下载**（M，1.0 人日）— 验收：真实 Pipeline/Session 一致、SSE/轮询状态、Brief 下载；验证：API integration tests；依赖：D6a。
- [x] **D7a：React 新建 Review 与输入就绪度**（M，1.0 人日）— 验收：需求来源/Diff/仓库输入、L0–L3 引导、授权提示；验证：前端 build、组件测试、响应式手测；依赖：D6a。
- [x] **D7b：React 分析进度与结果工作台**（L，1.5 人日）— 已提供任务详情轮询、阶段时间线、需求/映射/Focus/Trace、Diff Evidence 抽屉、Brief 下载与 failed/degraded 披露；验证：API contract、前端组件测试、TypeScript、生产构建；依赖：D6b、D7a。
- [x] **D8：Replay 复用、Playwright 与 GitHub Pages**（M，1.0 人日）— 公开只读 Replay 复用结果视图，通过静态 fixture 展示 Evidence 与 Trace；Pages workflow 不注入 Key 或真实分析数据；Vitest、静态构建与 Replay Playwright 路径已验证。依赖：D7b、D1。

## Final Review Questions

- [ ] 用 Task 8/10 的真实数据校准 confidence 0.60、工具预算、action/schema 失败率和 priority 权重。
- [ ] 检查不同 Provider 的 StructuredAction 兼容性，而非假设 Ollama 或任一模型必然稳定。
- [ ] 在任何 Deferred 前确认核心消融是否支持产品假设。
