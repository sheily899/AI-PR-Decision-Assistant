# ReviewLens — AI PR Decision Assistant

ReviewLens 是一个本地优先、证据可追溯的 AI Code Review 工作台。它将需求文本、代码 Diff
和可选的只读仓库上下文组织为“需求 → 变更 → 风险”的审查链路，帮助 Reviewer 更快建立
判断上下文；它不替代人工 Review，也不会输出 Approve/Reject。

## 当前能力

- 本地 Web 工作台：创建 Review 任务，输入 PR 标题、描述、需求来源和 unified Diff；Diff 是唯一硬必填项。
- 输入分级：Context Resolver 将输入判定为 L0–L3。只有 Diff 时按 L3 运行并禁止需求覆盖结论；缺少可解析 Diff 时停留在 L0 并提示补充信息。
- 三阶段可审计分析：Requirement Interpreter 默认执行常规生成；ISO/IEC 25010:2023 检查清单补全保留为默认关闭的实验机制（局部验证未显示增益）。随后由 Change Mapper、Risk Synthesizer 产出结构化 JSON、Decision Brief、工具轨迹和指标。
- 可选代码语义实验：在创建任务页显式勾选后，系统会额外从已采信的 Diff 证据派生 `CodeDerivedConstraint`，并以独立只读区域和 Brief 小节展示；它不是作者需求，不进入 Risk Synthesizer，也不改变核心评估口径。
- 只读仓库辅助：可选提供本地 Python 仓库路径，工具只读取 snapshot/代码文本，不执行或修改被审查代码。
- 结果工作台：显示需求摘要、变更映射、Review Focus、证据定位、限制和 Tool Trace；完成后可导出 `brief.md`。
- 远程模型需显式授权：当前可用执行方式为 Remote DeepSeek V4 Pro；浏览器不接收、不保存 API Key，服务端从本机环境变量读取。Local Provider 在 UI 中标为即将支持，不能启动真实分析。

## 快速开始

### 公开 Replay（无需 API Key）

GitHub Pages 发布的是只读 Replay：它只包含经筛选的公开 PR fixture 与预计算结果，**不会**调用模型、
读取本地仓库、接收 Diff 或访问任何 API Key。部署完成后可从仓库的 Pages 地址打开
`#replay/case-001`；本地开发时可运行 `pnpm dev --dir web` 后访问同一路由。

真实分析仍只在本地 Workbench 中执行，且 Remote Provider 必须在每次运行前由用户明确授权。

仓库已提供 `.github/workflows/deploy-replay.yml`：推送到 `master` 后会运行前端测试、构建
`web/dist` 并部署至 GitHub Pages。首次启用时，在 GitHub repository Settings → Pages 中把
Source 设为 **GitHub Actions**；该 workflow 不使用也不需要任何模型或 API Key secret。

### 1. 安装后端依赖

```powershell
python -m pip install -e .[dev]
```

### 2. 配置远程模型（可选）

真实分析目前使用本机的 `DEEPSEEK_API_KEY`。不要将 Key 写入仓库、Session 或前端。

```powershell
[Environment]::SetEnvironmentVariable("DEEPSEEK_API_KEY", "<your-key>", "User")
```

重启终端后启动服务；在页面中选择 Remote provider 并勾选本次授权，才会发送本次输入给远程模型。

### 3. 启动本地工作台

在两个终端中分别运行：

```powershell
# 后端（http://127.0.0.1:8000）
uvicorn pr_decision.api:app --reload
```

```powershell
# 前端（通常为 http://127.0.0.1:5173）
pnpm install --dir web
pnpm dev --dir web
```

打开前端后，创建一次 Review：粘贴 unified Diff，按需补充 PR 描述、PRD/Jira/Issue 文本和只读仓库路径。系统先执行 preflight；L0 不会启动分析，L3 会明确披露其需求覆盖限制。

## 常用命令

| 命令 | 用途 |
|---|---|
| `python -m pytest -q` | 运行 Python 全量测试 |
| `python -m ruff check .` | 运行 Ruff 检查 |
| `pnpm test --dir web` | 运行前端测试 |
| `pnpm build --dir web` | 构建前端 |
| `pnpm test:e2e --dir web` | 对公开 Replay 执行 Playwright 浏览器回归 |
| `python scripts/validate_dataset.py datasets/showcase/manifest.jsonl` | 校验冻结 Benchmark 数据集 |
| `python -m pr_decision.evaluation run --manifest datasets/showcase/manifest.jsonl --ablation requirement --sessions-root storage/evaluation/sessions-pro-toolloop-final-l3 --json-output storage/evaluation/evaluation-report-pro-toolloop-final-l3.json --markdown-output docs/evaluation-report.md` | 以现有 L3/L2 n=11 Session 重评分，不调用模型 |

## 评估状态（n=11）

当前核心比较是同一批 11 个公开 Python PR 的 Diff-only（L3）与 Requirement+Diff（L2）。
这是对真实 Agent Session 的确定性离线代理评分，不是 Reviewer 时间实验，也不足以构成统计显著结论。

| 指标 | Diff-only | Requirement+Diff | 分项判断 |
|---|---:|---:|---|
| Requirement Recall | 0.025 | 0.245 | `directional_gap`：相对提升，但低于 0.35–0.40 阶段性参照区间 |
| Mapping Precision | 0.388 | 0.662 | `competitive`：达到 CoEST 上下文参照区间 0.35–0.58 的上限以上 |
| Focus Recall@3 | 0.019 | 0.167 | `no_external_reference`：仅报告趋势，词法匹配可能低估语义命中 |
| Evidence Validity | 1.000 | 1.000 | 证据有效性约束通过 |

历史 `hypothesis_status` 仍为 `not_supported`：分项结果不能被压缩成“整体已经证实有效”。
完整指标、来源与限制见 [evaluation-report.md](docs/evaluation-report.md)。

## 重要边界

- n=11 只提供方向性证据；模型服务未固定 seed，Prompt A 工具自纠正与 L3 运行等级修正的效应尚未被独立拆分。
- Requirement 输入的现有 Benchmark 主要是 L2 PR 描述，不能把结论表述为“正式需求文档（L1）必然优于 Diff-only”。
- `find_callers` / `check_control_nearby` 的调用链已具备可审计机制，但 bounded-tools 的指标增益仍需要独立 no-tools 对照验证。
- Focus Recall@3 目前使用词法代理；语义相似度评估属于 Phase 2。
- 被审查仓库始终只读；ReviewLens 不执行其中代码。

## 项目结构

```text
src/pr_decision/       Python API、Pipeline、Agent、工具与质量门禁
web/                   React/Vite 本地 Review 工作台
datasets/showcase/     冻结的公开 PR Benchmark 与 manifest
storage/               本地 Session 和评估产物（不提交原始输入/模型响应）
docs/                  SPEC、ADR、评估报告和设计文档
tests/                 离线回归测试与 fixture
```

## 文档

- [产品规格](SPEC.md)
- [架构决策记录](docs/architecture-decisions.md)
- [n=11 核心评估报告](docs/evaluation-report.md)
- [需求输入审计](docs/requirement-input-audit.md)
- [Demo 叙事](docs/demo-narrative.md)

## 许可证与贡献

这是一个本地优先的 MVP。提交前请运行 Python 测试与 Ruff；不要提交 API Key、私有 Diff、Session 原始输入或模型原始响应。
