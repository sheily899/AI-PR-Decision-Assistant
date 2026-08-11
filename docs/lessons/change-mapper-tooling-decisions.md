# Change Mapper 工具链复盘：从“注册能力”到可审计的自纠正闭环

**范围：** 2026-08-08 至 2026-08-11 的 Change Mapper、只读代码工具、evaluation session 与 ToolLoop 改动。
**目的：** 记录工具能力为何一度被误判为可用、每次修复解决了什么、又暴露了什么，以及当前证据实际支持到什么强度。本文不是效果评估报告，也不把“工具被成功调用”表述为“工具已经提升 Review 质量”。

## 一句话结论

这条线索最终修复的不是单一 bug，而是一条分层失败链：**工具接线缺失 → Agent 缺少调用触发条件 → 工具选择边界不清 → 参数契约不清 → 错误反馈没有进入下一轮 → 格式合法但证据无关的调用仍会浪费执行预算**。截至 2026-08-11，链路已能产生 `call_tool → 本地预检查/Schema 反馈 → 模型下一轮决策 → accepted 工具结果 → final` 的可审计 trace；但尚未通过同批、可重复的对照证明工具对 Mapping Precision、Requirement Recall 或 Focus Recall@3 有增量价值。

## 影响链路

```text
Requirement Interpreter
        │ RequirementSet（可能遗漏细粒度验收语义）
        ▼
Change Mapper ── selected Diff evidence ──► ToolLoop ──► find_callers / check_control_nearby
        │                                      │                    │
        │                                      │                    └─ 只读 repo snapshot
        │                                      └─ 参数 contract、preflight、retry
        ▼
MappingResult / evidence
        ▼
Risk Synthesizer / Review Focus
        ▼
Evaluation session、tool-trace.jsonl、D4 bounded-tools 基线
```

工具链任何一层失效都会向下游传递：若工具根本不可用，bounded-tools 基线名不副实；若模型没有被引导调用，工具实现再正确也没有证据价值；若参数或反馈循环错误，trace 只能显示失败；若 Requirement Interpreter 给出的需求过粗，工具即使成功也可能围绕错误或不完整的问题收集上下文。

## 事件与修复总表

| 阶段 / 提交 | 发现的问题 | 用户提出的解决方向 | 实际修改的模块 | 对系统与评估的影响 | 修复后又发现的边界 / 新问题 |
| --- | --- | --- | --- | --- | --- |
| 初始工具能力（`13b144b`） | `find_callers`、`check_control_nearby` 已实现，但“有工具代码”被容易误读为“Agent 已使用工具”。 | 坚持工具必须只读、输出有限观察，不能以工具名替代证据。 | `tools/python_callers.py`、`tools/control_nearby.py`、`ToolLoop`。 | 奠定静态 caller 与 nearby control 观察能力。 | 工具注册不等于 evaluation 中可达，也不等于模型会主动调用。 |
| evaluation 接线（`b49d8cf`） | `evaluation/sessions.py` 创建 Change Mapper 时漏传 `repo_root`；此前 22 组 session 中工具技术上不可用。 | 按 manifest base SHA 建只读临时 snapshot，并把 `repo_root` 传入 Mapper。 | `evaluation/repository_snapshot.py`、`evaluation/sessions.py`。 | 旧 22 组的 Change Mapper 部分不是真实 bounded-tools 基线；任何工具消融解释都被削弱。 | 修复后重新生成的 session 仍为零工具调用：故障从“接线”转为“模型决策”。 |
| 调用意图与场景边界（`cb3e5e7`、`6788e43`） | Prompt 只笼统说可用工具，模型很少显式考虑调用；路径安全 case-011 曾优先选 `find_callers`，而核心不确定性是本地校验。 | 给出可判断触发条件与优先级：跨文件影响看 callers；权限、状态、路径、symlink、traversal 的局部校验优先 nearby control。 | `prompts/change_mapper.md`。 | 模型开始在目标场景下考虑工具，避免把接口影响与局部安全控制混为一谈。 | Prompt 只解决“是否/先用哪个”，不能保证参数结构正确。 |
| 参数描述与 trace 可审计性（`5cb3713`、`1086c03`） | case-011 的 `find_callers` 传入带类名前缀的 symbol，出现笼统 `invalid_symbol`；早期诊断还一度没有正确读取 trace arguments。 | 把工具输入要求写成明确的 Schema、正反例；正式 trace 保存实际 arguments。 | `tools/python_callers.py`、`tools/control_nearby.py`、`tool_loop.py`、`tool_trace.py`。 | 失败可区分为类名前缀、调用表达式、缺字段等，而不是一个不可行动的错误码。 | 具体错误只写入 trace，最初没有交回模型；“看得见失败”不等于“模型能纠正失败”。 |
| 自纠正机制诊断（`fda3c57` 前） | 参数校验异常会在 ToolLoop 中记录后立刻 `degraded`；final output 与 StructuredAction 才有 repair 通路。 | “把字条真的递出去”：将具体错误作为下一轮观察，单设一次参数修复预算，且失败尝试不占成功工具调用配额。 | 诊断定位在 `tool_loop.py` 的 `ToolArgumentValidationError` 分支。 | 证明此前并非模型不会利用反馈，而是模型根本没有第二轮机会。 | 需要避免把参数 retry 与 final-output retry 混在一起，也要避免无限循环。 |
| 独立参数 retry（`fda3c57`） | 错误信息不能进入后续 context。 | 以一次 `tool_argument_repairs` 预算提供类似 Pydantic AI `ModelRetry` 的行为：具体错误回传、第二次仍错才降级。 | `tool_loop.py`、`tests/test_tool_loop.py`。 | 参数错误不再消耗 `tool_calls`；受控 DeepSeek probe 实测 `StaticResource.url_for → url_for → accepted`。 | 首个实现使用自定义 `tool_argument_repair` context；虽已被模型实际利用，但语义与普通工具结果不完全统一。 |
| 执行前预检查与标准化回传（`391e454`） | 仅做格式 Schema 仍会放过“格式合法但编造”的 `invented_symbol`，让真实工具做无意义扫描。 | 在真正执行 `find_callers` 前，用确定性规则验证 symbol 是否出现在 selected Diff evidence；拒绝应作为明确 `tool_result(status=rejected)` 返回。 | `agents/change_mapper.py` 的 selected-hunk preflight；`tool_loop.py` 的 `RegisteredTool.preflight`、`ToolPreflightError`、指标；对应测试。 | 预检查不调用模型、不触碰 repo、不消耗工具调用预算；新增 `tool_preflight_rejections`，可量化原本会浪费的调用。 | 当前 StructuredAction 不含“本次 action 引用的 evidence_id”，所以预检查只能检验所有 selected hunks，不能证明模型意图对应某一个 hunk。 |
| 最终小范围 live 验证 | 需要区分“机制能工作”和“模型恰好不需要工具”。 | case-011 与路径/权限合成 fixture 均先注入 `invented_symbol`，后续交给 DeepSeek；保留完整 trace。 | 临时诊断包装器；不改生产代码、不重跑 22 组。 | 两个场景均出现 `tool_preflight_rejections=1`、`tool_argument_repairs=1`；合成 fixture 后续正确选择 `check_control_nearby` 并 accepted。自然 case-011 run 也已有 accepted nearby trace。 | case-011 的受控复验选择直接 final，说明模型可利用反馈作出后续决策，但不保证一定“改同一个工具参数再试”。这不是失败，而是应在 trace 中区分的策略选择。 |

## 根因分类：问题究竟出在哪一层

| 根因类别 | 具体位置 | 典型症状 | 为什么会误导判断 | 当前状态 |
| --- | --- | --- | --- | --- |
| 接线 / 生命周期 | `evaluation/sessions.py`、`repository_snapshot.py` | `repo_root=None`，Mapper 没有注册仓库工具。 | Trace 零调用很容易被误读为模型主动不用工具。 | 已修复；旧 session 不可再称真实 bounded-tools。 |
| Agent 决策引导 | `prompts/change_mapper.md` | 模型看 Diff 后直接 final，reason 未讨论 callers 或 controls。 | “工具可用”与“模型会考虑工具”被混为一谈。 | 已改善；不同 case 的触发仍应由 trace 检验。 |
| 工具选择策略 | Change Mapper prompt 与 Risk/路径语义 | 路径 traversal 选择 `find_callers` 而不是 `check_control_nearby`。 | 收集到的证据不回答真正不确定性，造成无效复杂度。 | 已明确局部安全语义优先 nearby control。 |
| 参数契约 | `FIND_CALLERS_CONTRACT`、`NEARBY_CONTROL_CONTRACT` | `StaticResource.url_for`、`url_for()`、`path` 替代 `file_path`、缺少行号。 | 工具失败被误归因给工具实现或模型完全不会调用工具。 | 已有 Schema、正反例与可读错误。 |
| 控制流 / 恢复 | `ToolLoop.run` | 参数错误后直接 return，模型没有看到错误。 | 有高质量错误消息却毫无纠正效果。 | 已改为独立、有上限的参数 retry。 |
| 预执行相关性 | Change Mapper 的 selected Diff evidence | 编造 symbol 的格式正确，仍可能触发全仓 AST 扫描。 | 工具调用次数看似增加，实际只增加噪音与 token 成本。 | 已对 `find_callers` 加 deterministic preflight。 |
| 观测与解释 | `tool-trace.jsonl`、诊断脚本、reason 文本 | arguments 曾未被诊断脚本读取；模型 final reason 偶尔称“未调用工具”但 trace 已有调用。 | 叙述文本可能与事实不一致，若只读 reason 会产生错误结论。 | 正式 trace 已保存 arguments；评估与人工审计应以 trace/metrics 为准，不以 reason 单独定论。 |
| 上游输入质量 | Requirement Interpreter / L2 requirement 文本 | 宽泛需求可被识别，细粒度验收语义遗漏。 | 即使工具链正确，Mapper 也可能查错问题或无法判断该查什么。 | 未在本线索解决；Phase 2 能力问题。 |

## 当前机制契约

### 成功路径

1. Change Mapper 获得 RequirementSet、selected Diff hunks 和可用只读 snapshot。
2. 模型输出 `call_tool`。
3. ToolLoop 先做参数 Schema 校验；`find_callers` 再做 selected-Diff symbol preflight。
4. 通过后才调用 handler，`tool_calls` 加一，并把受限观察作为 `tool_result` 回传。
5. Mapper 仅能把实际 evidence 纳入 MappingResult；Risk Synthesizer 再据此形成 reviewer focus。

### 可恢复失败路径

1. Schema 或 preflight 失败会记录 rejected trace，保留 arguments、reason 和具体反馈。
2. 反馈作为 `tool_result`（`status: rejected`）进入下一轮；`tool_argument_repairs` 最多一次，独立于 `repair_retries`。
3. 该失败不增加 `tool_calls`；模型可改正参数、换用更合适的工具，或有证据地直接 final。
4. 第二次参数错误才以明确的 repair-budget limitation 降级，防止无限循环。

这等价于采用“可重试模型反馈”作为一等循环，而不是把参数错误与不可恢复的工具执行失败混为一类；实现没有引入 Pydantic AI 依赖，而是保持现有 Provider 抽象下的同等行为契约。

## 用户决策为什么关键

这条线索的每一步高价值决策都来自对“表面通过”保持怀疑，而不是继续堆叠功能：

- 要求修复 `repo_root` 后不要立刻相信 bounded-tools 基线，继续检查 trace 是否真的调用工具。
- 要求区分“模型认真判断后不调用”与“Prompt 没把工具当作可认真考虑的选项”。
- 要求把模糊 `invalid_symbol` 改为可行动的参数错误，而非接受降级备注。
- 要求检查错误信息是否真的进入下一轮，而不是仅存在日志中。
- 要求错误修正预算独立于成功工具预算，避免为了容错牺牲有效调用机会。
- 要求在投入全量 22 组 session 成本前，先用 case-011 与合成 fixture 进行廉价、决定性的机制验证。

这些决策共同避免了两个常见误判：把“系统结构合理”当成“系统已经有效”，以及把“有一次成功 trace”当成“架构已被效果数据支持”。

## 当前可主张与不可主张

| 可以主张 | 不能主张 |
| --- | --- |
| Evaluation 可以提供只读 base-SHA 仓库上下文给 Change Mapper。 | 旧 22 组 session 是真实 bounded-tools 对照。 |
| Change Mapper 已在真实和合成场景中产生 accepted 的 `check_control_nearby` 观察。 | 工具调用已提升 Mapping Precision、Requirement Recall 或 Focus Recall@3。 |
| 参数错误可带具体反馈进入下一轮；模型至少一次实际利用反馈完成有效后续 action。 | 模型每次都能纠正参数，或每次都应重试同一工具。 |
| `find_callers` 的编造 symbol 可在执行前被 deterministic 地拦截。 | 预检查证明 symbol 与模型某一个意图中的 evidence hunk 精确对应。 |
| trace 和 metrics 可以审计调用、拒绝、修复与成功执行。 | 模型的 `reason` 文本在每次都完全忠实反映 trace。 |

## 后续顺序建议

1. **先冻结当前机制。** 不再为单个 case 调整 Prompt、工具策略或参数规则；本轮已经达到止损条件。
2. **经确认后重生成 11 × 2 session。** 旧 bounded-tools session 既缺 repo_root，又早于参数自纠正与 preflight，不适合作为最终基线。
3. **再决定 D4。** no-tools vs bounded-tools 的比较应以重生成 session 为前提，并同时报告 accepted tool calls、preflight rejection、参数 repair 与 degraded case；否则“没有提升”可能只是工具没有真正参与的假阴性。
4. **将效果判断与机制判断分开。** 若 D4 没有可见增益，应诚实评估 Phase 2 是否简化工具架构；不能因为机制已可用就保留复杂度。
5. **最后处理上游能力瓶颈。** Requirement Interpreter 的细粒度验收语义遗漏和 Focus Recall@3 的词法代理限制，会影响工具价值实验的解释力，但不是本次工具链的补丁目标。

## 可复核证据

- 架构决策与最终状态：[ADR-007](../architecture-decisions.md#adr-007将-change-mapper-工具引导验证收束为已知限制而非宣称-bounded-tools-已验证)。
- 当前限制与 Phase 2 边界：[SPEC 第 13 节](../../SPEC.md#13-已知限制与后续阶段)。
- 关键提交：`b49d8cf`（snapshot/repo_root）、`cb3e5e7`（调用引导）、`5cb3713` / `1086c03`（参数契约）、`fda3c57`（独立 retry）、`391e454`（preflight 与最终收尾）。
- 机制测试：`tests/test_tool_loop.py`、`tests/test_change_mapper_tools.py`；最终自动化验证为 `107 passed` 与 `ruff check src tests scripts` 通过。
