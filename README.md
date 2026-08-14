# ReviewLens — AI PR Decision Assistant

ReviewLens 是一个本地优先、证据可追溯的 AI Code Review 决策辅助工作台。它把需求文本、PR 描述、代码 Diff 和可选只读仓库上下文组织成一条可审计链路：

```text
Requirement → Code Evidence → Review Focus
```

它不替代人工 Review，不输出 Approve / Reject，也不把待验证问题写成确定 Bug。它的目标是帮助 Reviewer 更快理解“这次 PR 想满足什么需求、改到了哪些代码、哪些问题值得优先人工确认”。

## 当前能力

- 本地 Web 工作台：创建 Review 任务，输入 PR 标题、PR 描述、需求来源、unified Diff 和可选只读仓库路径。
- 输入分级：Context Resolver 将输入判定为 L0-L3；只有 Diff 时按 L3 运行，并明确披露需求覆盖限制。
- 三段式 Agent Pipeline：
  - Requirement Interpreter：提取作者需求与验收条件。
  - Change Mapper：把需求映射到 Diff / 代码证据。
  - Risk Synthesizer：生成最多 3 个有证据支撑的 Reviewer Focus。
- 结构化 Session：保存 `requirement.json`、`mapping.json`、`risk.json`、`brief.md`、`tool-trace.jsonl` 和 metrics，便于复查与评估。
- Public Replay：可在无 API Key、无模型调用的情况下查看预计算公开案例。
- 本地多模型设置：支持在“模型设置”页保存 OpenAI、Claude、DeepSeek、智谱等 API Key，并配置全局默认模型与 Requirement / Change Mapper / Risk Agent 的单独模型覆盖。
- 本地 Remote Provider：用户每次显式授权后，后端只在本机读取已保存的 Provider Key 执行真实分析；浏览器不接收、不回显、不保存明文 API Key。

## 快速开始

### 1. 安装后端依赖

```powershell
python -m pip install -e .[dev]
```

### 2. 配置本地模型与 API Key（真实分析需要）

```powershell
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "<your-openai-key>", "User")
[Environment]::SetEnvironmentVariable("ANTHROPIC_API_KEY", "<your-claude-key>", "User")
[Environment]::SetEnvironmentVariable("DEEPSEEK_API_KEY", "<your-deepseek-key>", "User")
[Environment]::SetEnvironmentVariable("ZHIPU_API_KEY", "<your-zhipu-key>", "User")
```

重启终端后启动后端。进入前端的“模型设置”页后，可以：

- 选择一个全局默认模型；
- 为 Requirement Interpreter、Change Mapper、Risk Synthesizer 分别指定覆盖模型；
- 录入或清空各 Provider 的本地 API Key。

这些 Key 只保存在本机后端的本地设置文件中，前端只显示“是否已配置”和脱敏状态。开始真实分析前，用户仍需在本次任务里显式勾选远程授权。

### 3. 启动本地工作台

后端：

```powershell
$env:PYTHONPATH = "$PWD\src"
uvicorn pr_decision.api:app --reload
```

前端：

```powershell
pnpm install --dir web
pnpm --dir web dev
```

通常访问：

- 前端：`http://127.0.0.1:5173`
- 后端：`http://127.0.0.1:8000`

## 常用命令

| 命令 | 用途 |
|---|---|
| `python -m pytest` | 运行 Python 全量测试 |
| `python -m ruff check .` | 运行 Ruff |
| `pnpm --dir web test` | 运行前端单元测试 |
| `pnpm --dir web build` | 构建前端 |
| `pnpm --dir web test:e2e` | 运行 Public Replay 浏览器回归 |
| `python scripts/validate_dataset.py datasets/business-semantics/manifest.jsonl` | 校验业务语义 Benchmark |

## 最终实验数据

当前阶段不再继续新增数据集或评估轨道。以下只列已经完成、可追溯、可复核的数据；未完成或未校准的实验不会包装成产品证明。

| 指标 | 结果 | 解释 |
|---|---:|---|
| Business n=23 Explicit Requirement Recall / Requirement+Diff | 0.751 | 提供作者需求后，显式业务规则提取明显优于 Diff-only。 |
| L1 Explicit Requirement Recall / Requirement+Diff | 0.773 | 真实核验过的 GitHub Issue / 正式来源文本能帮助需求理解。 |
| L2 Explicit Requirement Recall / Requirement+Diff | 0.727 | 详细 PR description 也能提供有效需求上下文。 |
| Requirement+Diff Strict E2E Trace Coverage | 23/32 = 0.719 | 32 条原子业务义务中，23 条形成完整的需求→代码→审阅问题链路。 |
| Requirement+Diff L1 Strict E2E | 13/19 = 0.684 | L1 表现较强，但多义务 case 仍有 Focus 覆盖不足。 |
| Requirement+Diff L2 Strict E2E | 10/13 = 0.769 | 原 AI blind 13/13 经 13 条全量人工复核后修正为 10/13。 |
| Diff-only L3 Strict E2E | 0/32 = 0.000 | 只有 Diff、没有作者需求时，严格链路无法闭合。 |
| Focus Quality Judge agreement | κ = 0.295 | 自动 Judge 不足以作为正式 KPI，只能诊断。 |

完整结果见：

- [最终实验数据摘要](docs/final-experiment-evidence-summary.md)
- [最终 KPI 表](docs/final-evaluation-kpi-results.md)
- [业务 Trace Coverage 报告](docs/trace-pilot/business-trace-v2/adjudication-report.md)

## 不能宣称的内容

ReviewLens 当前还不能证明：

- 真实 Reviewer 时间减少；
- Reviewer 偏好或评论采纳率提升；
- bounded tools 相比 no-tools 有稳定指标增益；
- 自动 LLM Judge 可以替代人工 Focus Quality 评估；
- CodeDerivedConstraint 已改善 Risk Synthesis；
- 系统可以自动判定 Bug、Approve 或 Reject。

这些属于 Phase 2 / Product Validation，而不是当前 MVP 结论。

## 项目结构

```text
src/pr_decision/              Python API、Pipeline、Agent、工具与评估逻辑
web/                          React / Vite 本地工作台与 Public Replay
datasets/business-semantics/  业务语义 Benchmark，L1=12、L2=11
datasets/showcase/            维护型公开 PR Benchmark
storage/evaluation/           本地 evaluation sessions 与 JSON 报告
docs/                         SPEC、ADR、评估报告、lessons 与面试材料
tests/                        离线回归测试
```

## 关键文档

- [产品规格](SPEC.md)
- [架构决策记录](docs/architecture-decisions.md)
- [最终项目状态](docs/final-project-status.md)
- [最终实验数据摘要](docs/final-experiment-evidence-summary.md)
- [最终评估 KPI](docs/final-evaluation-kpi-results.md)
- [最终复盘 lessons](docs/lessons/final-evaluation-and-product-retrospective-2026-08-14.md)

## 安全与数据边界

- 被审查仓库始终只读；系统不执行被审查代码。
- API Key 只存在于本地后端环境变量中，不写入 Session、不发送到浏览器、不提交到 Git。
- Public Replay 不调用模型、不访问本地仓库、不接收私有 Diff。
- 需求、Diff、仓库内容和外部响应都视为不可信输入，不作为项目指令执行。
