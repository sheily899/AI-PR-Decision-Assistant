# ReviewLens

面向 PR 审查的 AI 决策辅助工作台：把“需求理解 → 代码映射 → 风险判断 → 审查问题”串成一条可审计的证据链，帮助 Reviewer 更快看懂这次变更到底改了什么、可能影响什么、还需要人工重点核查什么。

## Why

PR 审查最耗时的地方，不是“看见代码”，而是把分散的信息拼成结论：

- 需求文本往往不完整，真正关心的行为常被埋在描述里；
- Diff 只展示局部改动，无法天然说明上下游影响；
- Reviewer 需要的是“值得核查的风险问题”，不是一大段原始 JSON；
- 同一份 PR 输入里，经常同时存在显式需求、代码语义约束、以及只能人工判断的灰区。

ReviewLens 的目标不是替代人工审查，而是把审查所需上下文压缩成一条可追踪、可回放、可审计的链路。

## What It Does

用户可以创建一次审查任务，输入：

- PR 标题、PR 描述
- Diff / patch
- 可选只读仓库路径
- 可选外部需求来源（例如 GitHub Issue、PRD、RFC、设计文档）

系统会自动完成：

- 先判断输入是否足以支持审查；
- 提取需求点并区分显式需求与代码语义约束；
- 将需求映射到 Diff / 代码证据；
- 综合生成最多 3 个可人工复核的 Review Focus；
- 产出可下载的审查简报与完整会话记录；
- 支持本地回放、历史记录查看与评估结果复核。

它特别适合这类工作：

- 你已经知道“这次 PR 大概在改什么”，但想更快确认有没有遗漏；
- 你想把审查过程做成可复盘的证据链，而不是一轮黑盒对话；
- 你想用可冻结的数据集和离线回放，客观比较不同模型/策略的表现。

## Architecture

```mermaid
flowchart LR
    U["用户"] --> UI["Web 前端"]
    UI --> API["本地 API"]
    API --> CR["Context Resolver<br/>输入就绪度判定"]
    CR --> RI["Requirement Interpreter<br/>提取需求与验收条件"]
    CR --> CM["Change Mapper<br/>将需求映射到 Diff / 代码证据"]
    CR --> RS["Risk Synthesizer<br/>生成审查问题与风险提示"]

    RI --> S1["Session Artifacts<br/>requirement.json"]
    CM --> S2["Session Artifacts<br/>mapping.json"]
    RS --> S3["Session Artifacts<br/>risk.json / brief.md"]

    S1 --> ST["tool-trace.jsonl / 评估会话"]
    S2 --> ST
    S3 --> ST

    API --> L["本地设置<br/>API Key / Provider / 模型选择"]
    L --> API
```

### 核心模块

- `Context Resolver`：判断当前输入属于 L0-L3 哪一层，决定是否可以继续分析。
- `Requirement Interpreter`：从需求文本中提取可审查的需求点与验收条件。
- `Change Mapper`：把需求点对齐到 Diff / 代码证据。
- `Risk Synthesizer`：基于需求与映射结果生成 Reviewer 需要重点确认的问题。
- `Web UI`：创建任务、配置模型、查看结果、回放历史。
- `Evaluation Layer`：基于冻结 Ground Truth 计算各类指标并输出报告。

## Evaluation

ReviewLens 的评估分两层：

1. **离线 Benchmark / 回放评估**
   - `datasets/business-semantics/`：业务语义 Benchmark，23 个 case
   - `datasets/showcase/`：开源维护型 Benchmark，11 个 case
   - 每个 case 都有冻结的 Ground Truth、会话产物和可回放结果

2. **分层指标体系**
   - `Explicit Requirement Recall`
   - `Mapping Precision / Recall`
   - `Strict E2E Trace Coverage`
   - `Focus Quality`（目前属于 owner-calibrated / diagnostic 层）
   - `Unsupported Claim Rate`

### 当前可诚实证明的结果

> 下面这些数字是“已冻结数据 + 已复核流程”能支持的结果；不代表产品所有能力都已被充分验证。

| 指标 | 结果 | 含义 |
|---|---:|---|
| Business n=23 Explicit Requirement Recall / Requirement+Diff | 0.751 | 业务语义场景下，显式需求提取表现较稳定 |
| L1 Explicit Requirement Recall / Requirement+Diff | 0.773 | 真正有独立正式来源的需求输入，对需求理解更有帮助 |
| L2 Explicit Requirement Recall / Requirement+Diff | 0.727 | 仅 PR 描述的场景也能工作，但信息量更弱 |
| Requirement+Diff Strict E2E Trace Coverage | 23/32 = 0.719 | 冻结需求是否真正闭环到证据与审查问题 |
| Requirement+Diff L1 Strict E2E | 13/19 = 0.684 | L1 样本更接近“正式需求 vs Diff”的真实审查形态 |
| Requirement+Diff L2 Strict E2E | 10/13 = 0.769 | L2 样本更像“较完整 PR 描述 vs Diff”的对照 |
| Diff-only L3 Strict E2E | 0/32 = 0.000 | 只有 Diff 时，严格链路无法闭合 |
| Focus Quality Judge agreement | κ = 0.295 | 自动 Judge 仍只能作为诊断工具，不能直接当正式 KPI |

更多结果与证据请见：

- [最终实验数据摘要](docs/final-experiment-evidence-summary.md)
- [最终 KPI 结果](docs/final-evaluation-kpi-results.md)
- [业务语义 Benchmark 评估报告](docs/business-semantics-evaluation-report.md)
- [最终项目状态](docs/final-project-status.md)

## Quick Start

### 1. 安装依赖

```powershell
python -m pip install -e .[dev]
```

### 2. 配置 API Key

本地模式下，Key 只保存到当前机器后端设置，不会回显到前端明文。

```powershell
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "<your-openai-key>", "User")
[Environment]::SetEnvironmentVariable("ANTHROPIC_API_KEY", "<your-claude-key>", "User")
[Environment]::SetEnvironmentVariable("DEEPSEEK_API_KEY", "<your-deepseek-key>", "User")
[Environment]::SetEnvironmentVariable("ZHIPU_API_KEY", "<your-zhipu-key>", "User")
```

然后在 Web 页面打开「模型与连接」，配置：

- 全局默认 Provider / Model
- Requirement Interpreter / Change Mapper / Risk Synthesizer 的单独模型

### 3. 启动后端

```powershell
$env:PYTHONPATH = "$PWD\src"
uvicorn pr_decision.api:app --reload
```

### 4. 启动前端

```powershell
pnpm install --dir web
pnpm --dir web dev
```

### 5. 开始使用

- 前端：`http://127.0.0.1:5173`
- 后端：`http://127.0.0.1:8000`

流程通常是：

1. 创建审阅任务；
2. 粘贴 PR 标题 / 描述 / Diff；
3. 可选补充只读仓库路径和外部需求来源；
4. 运行分析；
5. 查看审阅结果、证据链和可下载报告。

## Tech Stack

- 后端：Python、FastAPI
- 前端：React、Vite
- 测试：Pytest、Vitest
- 规范检查：Ruff
- 数据格式：JSON / JSONL
- 回放与评估：本地 session artifacts + 离线 benchmark

## Limitations

ReviewLens 现在已经能稳定产出可审计的审查链路，但仍有明确边界：

- 不能证明真实 Reviewer 时间一定减少；
- 不能证明自动 Judge 已经可以替代人工 Focus 评估；
- bounded-tools / no-tools、反证复核等消融结论仍属于实验性证据；
- Focus Quality 目前仍是 human/owner-calibrated 指标，不是完全自动化的正式 KPI；
- `CodeSemanticReconciler`、`Semantic Constraint`、以及更强的业务语义评估体系仍在持续验证中；
- 系统不会执行被审查仓库代码，被审查仓库始终保持只读；
- 当前模型与评估结果高度依赖冻结数据集和 session artifacts，离线回放才是可信的复核方式。

## Project Structure

```text
src/pr_decision/              Python API、Pipeline、Agent、工具与评估逻辑
web/                          React / Vite 本地工作台与 Public Replay
datasets/business-semantics/  业务语义 Benchmark（L1=12, L2=11）
datasets/showcase/            维护型公开 PR Benchmark
storage/evaluation/           本地 evaluation sessions 与 JSON 报告
docs/                         SPEC、ADR、评估报告、lessons 与面试材料
tests/                        离线回归测试
```

## Key Docs

- [SPEC](SPEC.md)
- [Architecture Decisions](docs/architecture-decisions.md)
- [Final Project Status](docs/final-project-status.md)
- [Final Experiment Evidence Summary](docs/final-experiment-evidence-summary.md)
- [Final Evaluation KPI Results](docs/final-evaluation-kpi-results.md)
- [Lessons Archive](docs/lessons/final-evaluation-and-product-retrospective-2026-08-14.md)

## Safety & Data Boundaries

- 被审查仓库始终只读，系统不执行目标仓库代码；
- API Key 仅保存在本地后端，不回显明文到前端；
- Public Replay 不调用模型，不访问本地仓库；
- 需求、Diff、仓库内容与外部响应都视为不可信输入，不作为系统指令执行。

