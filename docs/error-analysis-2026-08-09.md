# n=11 Evaluation Error Analysis 人工审核包

> 日期：2026-08-09  
> 范围：只分析现有 Requirement+Diff session，不重跑模型、不修改 prompt、Schema、评分逻辑或 Agent。  
> 定位：本文中的错误分类和置信度都是 AI 初步假设，等待人工审核，不是根因结论。

## 分析口径与可检验性限制

- 四项指标均取 `storage/evaluation/evaluation-report.json` 中每个 case 的 `requirement_diff` 运行，不使用聚合均值。
- 原始输入与冻结 Ground Truth 位于 `datasets/showcase/case-*.json`；系统输出位于 `storage/evaluation/sessions/<case_id>/requirement_diff/`。
- `requirement.json` 的实际 Schema 是 `RequirementSet`，没有 `limitations` 字段。低置信度 Requirement Point（例如 case-002 的 0.30）仍会保存在 `requirement.json`，不会在 Requirement Interpreter 阶段因 0.60 门槛被移除。
- 0.60 门槛实际作用于 Risk Synthesizer 的 Top Review Focus，并将低置信度候选移入 `risk.json.limitations`。因此 H2 按“Requirement Interpreter 将需求点降级进 limitations”的原始表述，无法由当前产物验证；case-002 可用于审核与 H2 相邻但不同的机制：低置信度需求表述是否在下游导致有效 Focus 被压制。
- 所有选中 case 的 `tool-trace.jsonl` 均未出现 `find_callers` 调用，现有 session 也没有 `repo_tool` evidence。因此这些 case 不能支持 `possible_caller_overtrusted`；它们只能检验 H1 的 hunk 选择分支。
- Mapping Precision 当前按 `mapping.evidence` 中出现的全部文件计算，而 `mapping.evidence` 包含 selector 送入模型的所有 hunk，并不等同于 mapping claim 实际引用的文件。人工审核时需要区分“selector 过宽”“模型过度引用”与“Ground Truth mapping 范围偏窄”。

## 第一步：案例选择

| case_id | 仓库与场景类型 | Requirement Recall | Mapping Precision | Focus Recall@3 | Evidence Validity | 挑选理由 |
|---|---|---:|---:|---:|---:|---|
| case-001 | ScanNet；Python 3 迁移、binary compatibility | 0.182 | 1.000 | 0.178 | 1.000 | Mapping 对照组；用于判断低 Requirement/Focus 是否在 Mapping 正确时仍出现。 |
| case-002 | Click；CLI help、custom object compatibility bugfix | 0.231 | 1.000 | 0.000 | Mapping 对照组；唯一清晰展示 0.30 候选被 Risk 0.60 gate 移入 limitations 的案例，用于校正 H2。 |
| case-003 | Click；lazy-import refactor、import performance | 0.235 | 0.250 | 0.000 | Mapping 明显偏低；同时 Risk 输出空 Top 3，可直接检验 H1 与 H3。 |
| case-004 | Click；resource lifecycle、exception propagation、新行为 | 0.462 | 0.333 | 0.143 | 选中组中 Requirement Recall 较高，便于观察上游相对完整时 Mapping/Focus 是否仍失败。 |
| case-008 | Click；dependency removal、Windows terminal compatibility | 0.200 | 0.100 | 0.312 | 全部 n=11 中最低 Mapping Precision，同时 Focus 相对较好，可分离 Mapping 与 Focus 问题。 |
| case-010 | Click；pager concurrency、stress testing、test reliability | 0.286 | 0.250 | 0.125 | Mapping claim 把辅助改动描述成根因修复，适合检验 `wrong_hunk_selected` 的下游影响。 |
| case-011 | aiohttp；directory traversal security、path normalization | 0.421 | 0.400 | 0.158 | 跨仓库安全场景；Requirement 相对较好，且 claim 引用范围与 Mapping Precision 计分范围明显不同。 |

选择集包含 5 个低 Mapping Precision case 和 2 个 Mapping Precision=1.000 的对照 case，覆盖 3 个仓库；没有依据 H1/H2/H3 是否成立筛除反例。

## 第二步：逐 case 人工审核包

### case-001 — Python 3 迁移 / binary compatibility（对照）

**指标：** Requirement Recall 0.182；Mapping Precision 1.000；Focus Recall@3 0.178；Evidence Validity 1.000。

**材料路径**

- 原始 requirement 与 diff：`datasets/showcase/case-001.json` 的 `input.requirement`、`input.patch`
- Ground Truth：同文件的 `ground_truth`
- 系统输出：`storage/evaluation/sessions/case-001/requirement_diff/{requirement,mapping,risk}.json`

**相关内容与明确差异**

1. Ground Truth Requirement 是“loading/export 使用 Python 3-compatible byte and print semantics”；系统 Requirement 只有“The SensorData Python scripts shall be migrated to work under Python 3.x.”（confidence 0.60）。系统没有识别 bytes 与 print 两个具体语义。
   - AI 初步分类：`requirement_genuinely_missed`
   - 置信度：高
2. Ground Truth Focus 分别要求核对 bytes consumers，以及是否仍有遗漏的 Python 2 print；系统 Top 3 是“整个 codebase 是否替换所有 Python 2 constructs”“是否运行 acceptance tests”“是否有 string/bytes 或 integer division 差异”。只有第三项部分触及 bytes，且额外引入 Ground Truth 未要求的 integer division。
   - AI 初步分类：`other`（上游需求粒度丢失后被下游放大，不是置信度 gate，也不能单独归责于 Risk 排序）
   - 置信度：高
3. Mapping Precision 为 1.000，所有 evidence 都在 Ground Truth 文件 `SensReader/python/SensorData.py`。该 case 不支持“Mapping 低导致 Focus 低”的充分因果解释。
   - AI 初步分类：`other`（对 H1/H3 的对照证据）
   - 置信度：高

### case-002 — CLI help / custom object compatibility（对照）

**指标：** Requirement Recall 0.231；Mapping Precision 1.000；Focus Recall@3 0.000；Evidence Validity 1.000。

**材料路径**

- 原始 requirement 与 diff：`datasets/showcase/case-002.json`
- 系统输出：`storage/evaluation/sessions/case-002/requirement_diff/{requirement,mapping,risk}.json`

**相关内容与明确差异**

1. Ground Truth Requirement 是“保留 empty-string default，同时避免对任意对象调用 string equality”；系统只输出“fix a speculative empty string check”（confidence 0.30），没有识别 custom equality 与显示兼容性。
   - AI 初步分类：`requirement_genuinely_missed`
   - 置信度：高
2. Ground Truth Mapping 包含 `src/click/core.py` 的 type guard 和 `tests/test_options.py` 的 custom equality regression test；系统 evidence 覆盖同两个文件，Mapping Precision 1.000，但 mapping claim 只引用 `EV-HUNK-001`，没有把 regression test 纳入 claim。
   - AI 初步分类：`other`（文件级 metric 正确，但 claim 级证据覆盖不完整）
   - 置信度：高
3. `risk.json` 将唯一候选以 `confidence_below_0.60` 移入 limitations，Top 3 为空。该候选仍是模糊的“fix speculative empty string check”，现有落盘产物没有保存一个具体匹配 Ground Truth 的 reviewer question，因此不能直接证明是“方向正确的具体推断”被门禁误杀。
   - AI 初步分类：`valid_inference_over_suppressed`
   - 置信度：低
4. 本例证明 0.60 gate 位于 Risk 阶段而非 Requirement Interpreter；低置信度 Requirement Point 仍完整落盘。
   - AI 初步分类：`other`（H2 的机制位置与现有实现不一致）
   - 置信度：高

### case-003 — lazy-import refactor / import performance

**指标：** Requirement Recall 0.235；Mapping Precision 0.250；Focus Recall@3 0.000；Evidence Validity 1.000。

**材料路径**

- 原始 requirement、diff、Ground Truth：`datasets/showcase/case-003.json`
- 系统输出：`storage/evaluation/sessions/case-003/requirement_diff/{requirement,mapping,risk}.json`
- 决策轨迹：同目录 `tool-trace.jsonl`

**相关内容与明确差异**

1. Ground Truth Mapping 只标注 `src/click/_termui_impl.py`；系统 evidence 同时包含 `_termui_impl.py`、`formatting.py`、`testing.py` 和 `tests/test_imports.py`。系统 claim 逐一引用 10 个 hunks，而 trace 说明这些文件都包含 shutil lazy-import 相关改动。
   - AI 初步分类：`ground_truth_ambiguous`（Ground Truth 可能只标了核心实现文件，未覆盖同一需求下的其他真实改动）
   - 置信度：高
2. Ground Truth Focus 要求检查所有引用 shutil 的 conditional paths 是否在使用前导入；系统 Risk 输出空 Top 3。
   - AI 初步分类：`downstream_propagation`
   - 置信度：高
3. Risk trace 声称“requirements 只有 EV-REQ-INPUT、mapping evidence 是 EV-HUNK-*，因此无法构造同时引用二者的 focus”。但输入契约允许一个 focus 同时引用 `EV-REQ-INPUT` 与任一 `EV-HUNK-*`，其他 case 也成功这样做。
   - AI 初步分类：`downstream_propagation`（Risk Synthesizer 独立推理错误，直接构成 H3 的反证候选）
   - 置信度：高
4. `omitted_files` 为空，说明 Mapping Precision 低不是 token budget 不足导致相关 hunk 被排除；本例更像 selector 全收、claim 全引与 Ground Truth 范围不一致。
   - AI 初步分类：`other`
   - 置信度：高

### case-004 — resource lifecycle / exception propagation

**指标：** Requirement Recall 0.462；Mapping Precision 0.333；Focus Recall@3 0.143；Evidence Validity 1.000。

**材料路径**

- 原始 requirement、diff、Ground Truth：`datasets/showcase/case-004.json`
- 系统输出：`storage/evaluation/sessions/case-004/requirement_diff/{requirement,mapping,risk}.json`

**相关内容与明确差异**

1. Ground Truth Requirement 强调 active exception information、ExitStack suppression semantics；系统识别 exception forwarding、新 helper 和 tests，但没有识别 suppression semantics、unwinding ordering 或 stack reuse。
   - AI 初步分类：`requirement_genuinely_missed`
   - 置信度：高
2. Ground Truth Mapping 只标注 `src/click/core.py`；系统 evidence 还包含 `CHANGES.rst` 和 `tests/test_context.py`，并把 tests 作为独立 mapping claim。测试与变更日志确实属于该 PR，但 Ground Truth 的 mapping 定义更窄。
   - AI 初步分类：`ground_truth_ambiguous`
   - 置信度：中
3. Ground Truth Focus 是 nested resource unwinding 的 suppression、ordering、reuse；系统 Top 3 关注 exception info 是否传递、两个入口是否一致、测试是否覆盖 normal/exception flows，没有提出 suppression/order/reuse。
   - AI 初步分类：`other`（上游漏掉关键语义后传导到 Risk，不足以证明 Risk 自身独立失败）
   - 置信度：高

### case-008 — Colorama removal / Windows terminal compatibility

**指标：** Requirement Recall 0.200；Mapping Precision 0.100；Focus Recall@3 0.312；Evidence Validity 1.000。

**材料路径**

- 原始 requirement、diff、Ground Truth：`datasets/showcase/case-008.json`
- 系统输出：`storage/evaluation/sessions/case-008/requirement_diff/{requirement,mapping,risk}.json`

**相关内容与明确差异**

1. Ground Truth Mapping 只标注 `src/click/_compat.py`；系统 evidence 覆盖 10 个文件，包括 changelog、docs、example、dependency metadata、多个 source/test 文件，并且单个 mapping claim 引用了全部 19 个 hunks。
   - AI 初步分类：`wrong_hunk_selected`（更准确地说是 selector/claim 均未收窄，而不是 token 不足时选错）
   - 置信度：高
2. 系统 Requirement 只说删除 Colorama、Windows 11 有原生 ANSI；Ground Truth 还要求 supported Windows 上继续保持 styled terminal output。兼容行为作为验收目标没有被明确提取。
   - AI 初步分类：`requirement_genuinely_missed`
   - 置信度：高
3. Ground Truth Focus 要求核对支持平台上的 styled output 与 stream behavior；系统 Focus 问旧 Windows、ANSI support 和手动引入 Colorama fallback。两者语义高度重叠，但 lexical Focus Recall 只有 0.312。
   - AI 初步分类：`other`（lexical proxy 对语义等价表述低估，属于指标敏感性问题）
   - 置信度：高

### case-010 — pager concurrency / stress testing

**指标：** Requirement Recall 0.286；Mapping Precision 0.250；Focus Recall@3 0.125；Evidence Validity 1.000。

**材料路径**

- 原始 requirement、diff、Ground Truth：`datasets/showcase/case-010.json`
- 系统输出：`storage/evaluation/sessions/case-010/requirement_diff/{requirement,mapping,risk}.json`

**相关内容与明确差异**

1. Ground Truth Mapping 将核心行为定位到 `tests/test_utils.py:285-530`；系统 evidence 还包含 `pyproject.toml`、`src/click/_compat.py`、`tests/test_stream_lifecycle.py`，且首个 mapping claim 将 `EV-HUNK-002/004/006` 共同描述为 root-cause fix。
   - AI 初步分类：`wrong_hunk_selected`
   - 置信度：高
2. Mapping trace 把“删除 unused MAC constant/import”和“移除 workaround comment/skip”解释成 pager flakiness 的实际修复证据；这些 hunk 至多是清理或测试调整，不能单独证明 pipe behavior 被修复。
   - AI 初步分类：`wrong_hunk_selected`
   - 置信度：高
3. Ground Truth Focus 要求判断测试是否真正消除 race，且不掩盖 subprocess failure、resource leak 或 output-order defect；系统首要 Focus 转而询问 `_compat.py` 是否处理 pager pipe 中未送达 bytes，建立在上述错误 mapping 上。
   - AI 初步分类：`other`（错误 mapping 的下游放大，支持 H3 而非独立 Risk 排序错误）
   - 置信度：高

### case-011 — directory traversal security / path normalization

**指标：** Requirement Recall 0.421；Mapping Precision 0.400；Focus Recall@3 0.158；Evidence Validity 1.000。

**材料路径**

- 原始 requirement、diff、Ground Truth：`datasets/showcase/case-011.json`
- 系统输出：`storage/evaluation/sessions/case-011/requirement_diff/{requirement,mapping,risk}.json`

**相关内容与明确差异**

1. Ground Truth Mapping 是 `aiohttp/web_urldispatcher.py` 与 `tests/test_web_urldispatcher.py`；系统 `mapping.evidence` 还包含 changelog 和两份文档，造成文件级 precision 0.400。但系统 mapping claim 实际只引用 `EV-HUNK-002/003/006`，正好对应实现和测试，没有引用文档/changelog hunks。
   - AI 初步分类：`other`（当前 Mapping Precision 把“被提供的 evidence”当成“模型预测 mapping”，导致 selector 噪声被计入模型错误）
   - 置信度：高
2. Ground Truth Focus 同时要求检查 encoded/platform-specific traversal 与合法 sandbox 内 symlink 不被阻断；系统 Focus 只问 encoded traversal，虽然 Requirement 明确包含 `follow_symlinks`。
   - AI 初步分类：`downstream_propagation`（上游已有 symlink 语义，Risk 排序时独立丢失）
   - 置信度：高
3. 系统 Focus 与 Ground Truth 在 encoded traversal 上语义直接重合，但 Focus Recall@3 只有 0.158，表明词法指标可能显著低估语义命中。
   - AI 初步分类：`other`（指标敏感性问题）
   - 置信度：高

## 假设覆盖情况（待人工确认）

- **H1：部分获得候选证据，但原始机制描述不完整。** case-008/010 显示 selector 把大量辅助 hunk 送入上下文，模型又过度引用；然而所有入选 case 的 `omitted_files` 都为空，不能支持“token 预算不足时选错”这一特定说法。`possible_caller_overtrusted` 在当前数据中没有调用证据。
- **H2：按原表述与实际实现不一致。** Requirement Interpreter 没有 0.60 limitations gate。case-002 展示的是低置信度 Requirement 进入下游后，Risk Focus 被 0.60 gate 移除；是否属于“合理推断被过度压制”仍需人工判断其候选内容是否足够具体。
- **H3：同时存在支持与反证候选。** case-010 支持上游 mapping 错误向下游放大；case-003 和 case-011 则显示上游已有必要信息、Risk 仍独立输出空 Focus 或遗漏 symlink 维度，可能证伪“不是 Risk 自身问题”的强版本。
- **潜在 H4：评估口径混入系统性测量误差。** case-003/004/011 的 Mapping Precision 会把 selector 提供但 claim 未引用的文件算作预测；case-008/011 的 Focus 问题与 Ground Truth 语义接近但 lexical recall 很低。该类差异出现频率不低，应在人工审核后单独决定是否属于 metric definition、Ground Truth coverage，或真实模型错误；本文不调整评分逻辑。

## 第三步：逐差异汇总表

| case_id | 差异描述（一句话） | AI 初步分类 | AI 置信度 | 人工审核 |
|---|---|---|---|---|
| case-001 | GT 要求 bytes/print 具体语义，系统只识别笼统 Python 3 migration。 | `requirement_genuinely_missed` | 高 | |
| case-001 | GT 的两个精确 Focus 被替换为 codebase/tests/bytes+division 等宽泛问题。 | `other`（上游语义丢失的下游放大） | 高 | |
| case-001 | Mapping=1.000 但 Requirement/Focus 仍低，不支持 Mapping 低是 Focus 低的充分原因。 | `other`（对照证据） | 高 | |
| case-002 | GT 的 custom equality 与 empty-string display 语义未被系统 Requirement 识别。 | `requirement_genuinely_missed` | 高 | |
| case-002 | evidence 覆盖实现和测试，但 mapping claim 没有引用 regression-test hunk。 | `other`（claim 级证据覆盖不完整） | 高 | |
| case-002 | 0.30 候选被 Risk gate 移除，但候选本身过于模糊，是否属于误杀不明确。 | `valid_inference_over_suppressed` | 低 | |
| case-002 | 0.60 gate 实际不在 Requirement Interpreter，而在 Risk Top Focus。 | `other`（H2 机制位置不符） | 高 | |
| case-003 | GT 只标 `_termui_impl.py`，系统引用四个均含 lazy-import 改动的文件。 | `ground_truth_ambiguous` | 高 | |
| case-003 | GT 有明确 Focus，但系统 Top 3 为空。 | `downstream_propagation` | 高 | |
| case-003 | Risk 错误声称 EV-REQ 与 EV-HUNK 无法组合引用。 | `downstream_propagation` | 高 | |
| case-003 | omitted_files 为空，低 Mapping Precision 不是 token 不足造成的遗漏。 | `other` | 高 | |
| case-004 | 系统漏掉 suppression semantics、unwinding ordering 与 stack reuse。 | `requirement_genuinely_missed` | 高 | |
| case-004 | GT 只标核心实现，系统还把相关 tests/changelog 计入 mapping。 | `ground_truth_ambiguous` | 中 | |
| case-004 | Risk Focus 没有覆盖 suppression/order/reuse，和上游遗漏一致。 | `other`（上游语义丢失的下游放大） | 高 | |
| case-008 | 系统 mapping claim 不加区分地引用 10 个文件、19 个 hunks。 | `wrong_hunk_selected` | 高 | |
| case-008 | 系统 Requirement 漏掉“移除 Colorama 后保持 styled output”这一验收目标。 | `requirement_genuinely_missed` | 高 | |
| case-008 | 系统 Focus 与 GT 语义接近，但 lexical Focus Recall 只有 0.312。 | `other`（指标敏感性） | 高 | |
| case-010 | 系统把配置、辅助测试和 `_compat.py` 清理共同当作 pager root-cause mapping。 | `wrong_hunk_selected` | 高 | |
| case-010 | trace 将删除 import/constant/comment/skip 解释为实际行为修复证据。 | `wrong_hunk_selected` | 高 | |
| case-010 | 错误 mapping 被放大成“未送达 bytes”Focus，偏离 GT 的 race/资源/输出顺序。 | `other`（错误 mapping 的下游放大） | 高 | |
| case-011 | claim 只引用正确实现/测试，但 metric 仍把未引用 docs/changelog 文件计入预测。 | `other`（Mapping metric 归因问题） | 高 | |
| case-011 | Requirement 已包含 follow_symlinks，Risk Focus 却漏掉合法 symlink 不应被阻断。 | `downstream_propagation` | 高 | |
| case-011 | encoded traversal 语义实际命中，但 lexical Focus Recall 只有 0.158。 | `other`（指标敏感性） | 高 | |

