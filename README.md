# AI PR Decision Assistant

一个本地优先、证据可追溯的 PR Review 决策辅助工具，用三 Agent Pipeline 帮助 Reviewer 更快建立“需求 → 变更 → 风险”上下文，但不替代人工 Review 或输出 Approve/Reject。

## 当前范围

当前 MVP 已实现 CLI、结构化 Session、三个 Agent、项目自定义 `StructuredAction` 循环、只读 Python 代码工具、两个公开 Showcase，以及 Diff-only vs Requirement+Diff 核心消融。前端、连接器、数据库和部署仍属于 Deferred。

## 安装

```powershell
python -m pip install -e .[dev]
```

API Key 不写入仓库或 Session。只有在用户明确授权远程 Provider 后，才可将公开评估输入发送给外部模型。

## 本地 Review 工作台（D7a）

先在一个终端启动本地 API：

```powershell
uvicorn pr_decision.api:app --reload
```

再在另一个终端启动 React 工作台：

```powershell
pnpm install --dir web
pnpm dev --dir web
```

当前页面支持创建 Review、输入需求来源/统一 Diff/可选只读仓库路径，并调用本地预检查展示 L0–L3 边界。L0 会阻断任务启动；远程 Provider 必须在页面中对本次输入明确授权。分析过程与结果工作台将在 D7b 接入，浏览器不保存 API Key。

## 当前可运行命令

```powershell
# 用公开 smoke fixture 跑通本地纵向 Pipeline
python -m pr_decision.cli analyze --case tests/fixtures/real_pr_smoke.json --output storage/sessions/smoke

# StructuredAction Provider 能力探测（默认离线 FakeProvider）
python -m pr_decision.cli probe-provider

# 测试与质量检查
python -m pytest tests/ -v
python -m ruff check src tests scripts

# 校验冻结的 Showcase 数据集
python scripts/validate_dataset.py datasets/showcase/manifest.jsonl

# 生成 Task 8 action/Schema 能力报告
python -m pr_decision.evaluation trace-report --cases tests/fixtures/autonomy_cases.json

# 基于已生成的真实 Agent Session 运行核心消融
python -m pr_decision.evaluation run --manifest datasets/showcase/manifest.jsonl --ablation requirement
```

运行产物保存在本地 `storage/`，Session 原始输入和模型响应不提交 Git。

## SPEC 12.2 目标命令对照

以下命令直接对应 `SPEC.md` 第 12.2 节。目标接口与当前实现的差异必须显式保留，不能把尚未实现的命令写成可用功能。

```powershell
# 本地分析（目标接口，随脚手架落地）
python -m pr_decision.cli analyze --requirement <file> --diff <patch> --repo <readonly_repo>

# 测试与质量检查
pytest tests/ -v
ruff check src/

# 前端静态构建
npm run build --prefix web
```

| SPEC 12.2 命令 | 当前状态 |
|---|---|
| `analyze --requirement ... --diff ... --repo ...` | 目标接口尚未落地；当前 CLI 使用 `analyze --case ... --output ...` |
| `pytest tests/ -v` | 已实现；推荐使用 `python -m pytest tests/ -v` 绑定当前解释器 |
| `ruff check src/` | 已实现；当前门禁同时检查 `src tests scripts` |
| `npm run build --prefix web` | Deferred；当前仓库没有已完成的 Web 前端 |

## 输出

一次完整 Session 包含：

- `requirement.json`：需求解释及证据；
- `mapping.json`：需求到 Diff/只读仓库证据的映射；
- `risk.json`：经过置信度和反证门禁的 Reviewer Focus；
- `brief.md`：从结构化产物确定性渲染的 Decision Brief；
- `tool-trace.jsonl`：项目动作协议、校验、工具结果摘要和修复重试；
- `metrics.json`：StructuredAction 尝试、Schema 失败、修复重试和工具调用统计。

## 评估结论

Task 10 现使用 11 个公开 Python PR Case、22 份真实 DeepSeek V4 Pro Agent Session 比较 Diff-only 与 Requirement+Diff。修复 evaluation repo-root 后重新生成全部 Session，Requirement+Diff 的聚合 Requirement Recall 从 0.023 提升到 0.324，Focus Recall@3 从 0.029 提升到 0.139，Mapping Precision 从 0.544 变为 0.557。三项指标仍未达到 Release Gate，因此结论保持 `not_supported`，不能宣称已经提升 Reviewer 效率。本轮模型在工具已注册的情况下仍选择 0 次工具调用；这些变化不能归因于工具。n=11 仍只构成方向性证据，不是统计显著结论。

详见 [核心消融报告](docs/evaluation-report.md) 和 [5 分钟 Demo 大纲](docs/demo-narrative.md)。

## 已知限制

以下内容直接引用 `SPEC.md` 第 13 节：

- Python AST 的同名调用只能提供可能调用方，无法证明动态运行时关系；
- 不同 Provider/模型的结构化 JSON 与自主 action 决策稳定性不同，需通过 Schema 失败率、重试率和 action trace 评估；
- L2/L3 输入的结论依赖作者描述或 Diff，应明显降级；
- 系统不主动检测 PRD 与 PR Description 之间的语义冲突，仅处理输入时已被结构化标注的冲突；自动冲突检测留待 Phase 2 之后评估；
- 置信度未经概率校准，只可用于排序和披露；
- 当前离线指标是 Reviewer 时间的代理指标，不能替代真实用户研究；
- Evaluation session 生成器按 manifest 的公开仓库与 base SHA 创建临时只读 snapshot，供 Change Mapper 的 callers/control 工具读取；不执行目标代码，单个 case 的两种模式完成后即清理 snapshot；
- Phase 2 候选：tree-sitter、多语言支持、真实连接器/Bot、历史上下文检索、真实 Reviewer 实验、持久化与协作能力。

以下内容直接引用 `tasks/plan.md` 的 Open Questions：

- `confidence < 0.60`、attention 权重、工具预算和超时均是初始假设，需按前两个真实 Case 校准。
- 合理的 Schema 失败率/重试率阈值尚未知；Task 8 先报告，不在计划阶段虚构 gate。
- 不同本地模型的 JSON 与 action reason 质量需要 provider probe 选择，不能预先假定 Ollama 或任一模型必然稳定。
- STRIDE/3×3 风险矩阵的颗粒度是否足够，只能由安全相关 Case 检查。
- Requirement Recall 与 unsupported claim 哪些可确定性评分、哪些需人工 rubric，在 Task 10 固化。

此外，Phase 2 Checkpoint 已记录一个仍开放的只读边界问题：当前路径校验与实际 `read_text` 之间仍存在外部进程并发替换文件的理论 TOCTOU 窗口；在接入可并发变化或不受控仓库前，应重新评估稳定快照或平台级 no-follow 读取。

## 架构文档

- [架构与 ADR](docs/architecture-decisions.md)
- [模型能力报告](docs/model-capability-report.md)
- [核心消融报告](docs/evaluation-report.md)
- [5 分钟 Demo 大纲](docs/demo-narrative.md)
