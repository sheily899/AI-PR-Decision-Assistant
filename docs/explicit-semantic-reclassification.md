# 历史 `requirement_genuinely_missed` 的显式需求 / 代码语义约束重分类

**审计日期：** 2026-08-13
**范围：** 只读复核 `docs/error-analysis-2026-08-09.md` 中逐项标记为
`requirement_genuinely_missed` 的差异，并回查对应的冻结输入、初始 Diff 和
Ground Truth。未修改数据集、模型、Prompt、session 或指标。
**分类口径：** 采用 SPEC 9.1.1 的 Phase 2 双通道口径：`Explicit Requirement`
只可由标题、PR description 或独立需求来源文本得出；`Semantic Constraint`
必须阅读初始 Diff / hunk 才能得出。这里审计的是“**被遗漏的具体语义**”，不是
笼统地给包含多个语义的整条历史 GT 贴单一标签。

## 审计对象与边界

历史 error analysis 只在原开源维护型 n=11 中记录了四条
`requirement_genuinely_missed`：case-001（bytes / print）、case-002（custom
equality）、case-004（suppression）、case-008（Windows ANSI compatibility）。

业务语义 Benchmark 的 23 个 case 均已在
`docs/requirement-recall-ground-truth-audit.md` 中审计为 `explicit_direct`，且没有
被历史 error analysis 标为 `requirement_genuinely_missed` 的逐条记录。因此，本次没有
可重分类的业务语义遗漏项；这不是“业务语义不存在遗漏”的能力结论，只表示没有一个
同口径的已记录遗漏对象可供复核。

## 逐条重分类

| Case / 原始遗漏语义 | 输入文本中的可见依据 | Diff / hunk 依据 | 重分类 | 是否应计入 Requirement Interpreter 的 Explicit Recall 分母 | 判断与理由 |
|---|---|---|---|---|---|
| `case-001` / `bytes` 保持二进制数据、导出路径改用 Python 3 `print` | 标题：`migrate to python 3`；描述：`Make the SensorData Python scripts work under Python 3.x.`。文本没有出现 `bytes`、`color_data`、`depth_data`、`sensor_name` 或 `print`。 | `SensReader/python/SensorData.py:18-19` 将 `''.join(...)` 改为 `b''.join(...)`；`:76-116` 将 Python 2 print statement 改为 `print(...)`。 | **Semantic Constraint** | **否** | “能在 Python 3 运行”是宽泛目标；把它具体化为二进制载荷类型与所有导出路径的 print 语义，必须读取 hunk。历史 GT 将两者合为“Python 3-compatible byte and print semantics”，因此历史 Recall 低不能归因于只读需求文本的提取失败。 |
| `case-002` / 非字符串默认值不得触发 custom equality，同时保留 empty-string 默认值显示 | 标题：`Fix speculative empty string check`；描述仅为：`Closes #3298.`。没有出现 default object、`__eq__`、类型守卫或 help rendering 行为。 | `src/click/core.py:3114` 新增 `isinstance(default_value, str)`；`tests/test_options.py:1259-1294` 构造 `_StrictEq.__eq__` 在与字符串比较时抛错的回归测试。 | **Semantic Constraint** | **否** | 标题只给出缺陷主题；“何种对象比较会出错、为何需先判断 `str`、空字符串显示仍要保持”只能由实现与回归测试重建。它应转入 Semantic Constraint 发现能力，而不是计作 Requirement Interpreter 漏掉的显式需求。 |
| `case-004` / `ExitStack` suppression semantics、nested unwinding ordering 与 stack reuse | 标题：`Forward exception information to resources registered in a context`；描述明确说把 `Context.close` / `Context.__exit__` 的异常转交给 `with_resource` 注册资源，并新增 `_close_with_exception_info`。这足以支持“转交 active exception information”，但没有出现 suppression、return value、nested unwinding ordering 或 reuse。 | `src/click/core.py:487-494` 将 cleanup 返回值回传给 context-manager protocol；`:618-638` 将异常三元组交给 `ExitStack.__exit__`，随后重建 `ExitStack`。`tests/test_context.py:423+` 覆盖嵌套资源、异常吞没与重新使用。 | **Semantic Constraint**（针对历史遗漏部分） | **否** | 此 case 的历史 GT 是混合表述：其中“资源收到异常信息”是 Explicit Requirement，且历史系统已经识别；真正被标为遗漏的是 suppression / ordering / reuse。这些细节不在需求文本，必须读实现与测试，不能计入 Explicit Recall 分母。 |
| `case-008` / 移除 Colorama 后，在受支持 Windows 上仍保持 ANSI styled terminal output | 标题：`Remove colorama`；描述明确说已测试 `echo`、`prompt` 等输出工具，样式正常；最新 Windows 支持 ANSI；若支持旧 Windows，应用仍可自带 Colorama 并调用 `colorama.init()`。 | `pyproject.toml:14-19` 删除 Windows Colorama dependency；`src/click/_compat.py:511-562` 删除包装逻辑；`src/click/utils.py:321-328` 保留既有 ANSI strip policy；相应 tests / docs 说明行为边界。 | **Explicit Requirement** | **是** | “移除 Colorama”来自标题；“样式继续正常工作、以新版 Windows 为支持边界”在描述中直接陈述。将其合理改写为“停止依赖/初始化 Colorama，同时在受支持 Windows 保持 ANSI 样式输出”，不需要先看代码。故这一遗漏才应作为 Requirement Interpreter 的显式需求遗漏候选。 |

## 混合 Ground Truth 的处理原则

`case-004` 说明历史的单条 `ground_truth.requirement_points` 可以把输入可见的作者目标和
Diff 才能确认的实现语义合在一起。新的分类不追溯改写历史数据，而是在后续评分时把它们
拆开：

- **Explicit 通道：** “`with_resource` 注册的资源应收到活动异常信息”。
- **Semantic 通道：** “`ExitStack.__exit__` 的 suppression 返回值、嵌套 unwind 行为与
  stack reuse 必须保持正确”。

否则，一条已经被 Requirement Interpreter 正确提取的作者需求，会被未提取的代码语义
拖低，造成虚假的 Requirement Recall 失败。

## 汇总

| 审计范围 | 原始 `requirement_genuinely_missed` 数 | Explicit Requirement | Semantic Constraint | 不适用 / 未记录 |
|---|---:|---:|---:|---:|
| 开源维护型 n=11 | 4 | 1 | 3 | 0 |
| 业务语义 Benchmark | 0 | 0 | 0 | 0 |
| **总计** | **4** | **1（25%）** | **3（75%）** | **0** |

预期得到的方向成立：多数（3/4）历史“Requirement Interpreter 漏掉”的案例，实际属于
`Semantic Constraint`，不应进入 Requirement Interpreter 的 Explicit Recall 分母。

这份结论也有一个重要的保留：它**不**表示系统已经具备这些代码语义发现能力。相反，
它将问题归位为另一个可独立评估的能力通道：系统是否能从 Diff 发现并表述这些行为约束。
在该通道以冻结 `code_semantics.constraints` 进行单独评分前，不能用历史混合的
Requirement Recall 同时否定或证明任何一方能力。

## 可复核来源

- 历史遗漏分类：`docs/error-analysis-2026-08-09.md`（case-001、002、004、008）。
- 冻结维护型输入与 Ground Truth：`datasets/showcase/case-001.json`、`case-002.json`、
  `case-004.json`、`case-008.json`。
- GT 构造方式审计：`docs/requirement-recall-ground-truth-audit.md`。
- 冻结代码语义标签及英文等价文本：`docs/phase2-code-semantics-en-review.md`。
