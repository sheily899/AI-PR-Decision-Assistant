# 开源复用调研

> 核验日期：2026-08-07  
> 目标：只迁移能支撑“需求 → 变更 → 风险 → Reviewer 决策简报”的模块与工程思想，不复制完整代码审查产品。

## 结论

本项目不从零设计，但也不直接 fork 任一现有 Reviewer。最合适的组合是：

| 来源 | 已核验能力 | 本项目迁移内容 | 落点 | 取舍 |
|---|---|---|---|---|
| [spencermarx/open-code-review](https://github.com/spencermarx/open-code-review) | 会话按目录保存共享上下文、每轮产物和最终结果；Apache-2.0 | “一次运行一份可检查会话”的存储模型 | `data/sessions/{session_id}/` 下保存输入、三步 JSON、工具轨迹、简报和运行指标 | 只迁移目录/状态思想，不迁移多 Reviewer 辩论和 Dashboard |
| [alibaba/open-code-review](https://github.com/alibaba/open-code-review) | 确定性工程负责文件选择、分组、规则匹配与定位；Agent 负责动态判断和上下文检索；Apache-2.0 | “确定性约束 × 有界 Agent”的混合架构 | Orchestrator、DiffSelector、QualityGate 用代码；Agent 只处理语义判断 | 不迁移其缺陷规则库、行级评论和通用 Bug Review 流程 |
| [The-PR-Agent/pr-agent](https://github.com/The-PR-Agent/pr-agent) | 按 token budget 扩展 hunk 上下文；超限后压缩、跳过或分块；当前主分支 MIT | Diff token budget、保留 hunk/行号、记录未处理文件、限制调用次数 | `preprocessing/diff_selector.py` 与 `ContextManifest` | 不照搬完整 provider/Git 平台抽象；MVP 不做多次大模型分块 Review |
| [Agent-Field/pr-af](https://github.com/Agent-Field/pr-af) | finding 先取调用方证据，再通过 falsifiability gate 尝试推翻 | 仅对 Top 3 关注点做反证式复核 | Risk Synthesizer 的 `counter_evidence` 与 `survived_review` 字段 | 仓库根目录未展示明确 License，且完整流程耗时 35–50 分钟；只借鉴公开设计思想，不复制代码 |
| [tree-sitter/py-tree-sitter](https://github.com/tree-sitter/py-tree-sitter) | 多语言增量解析 Python binding；MIT | 作为第二阶段多语言符号分析候选 | Phase 2 `CodeContextProvider` 实现 | 5 天 MVP 不引入；先用 Python 标准库 `ast`，减少依赖与语法适配成本 |
| [cucumber/gherkin](https://github.com/cucumber/gherkin) | Given/When/Then 的标准化可读需求格式；MIT | 验收标准的数据表达 | `AcceptanceCriterion(given, when, then)` | 只使用表达格式，不引入 Gherkin parser/compiler |
| [Microsoft STRIDE](https://learn.microsoft.com/en-us/azure/security/develop/threat-modeling-tool-threats) | 六类威胁帮助提出针对性安全问题 | 安全相关关注点的可选分类与追问模板 | `classify_threat_category` | 不强迫所有风险归类；非安全项为 `not_applicable` |
| [OWASP Risk Rating Methodology](https://owasp.org/www-community/OWASP_Risk_Rating_Methodology) | 风险 = Likelihood × Impact，并强调结合业务上下文 | 安全风险的轻量 3×3 矩阵 | Risk Synthesizer 的 `security_assessment` | 不使用 0–9 全量因子表；MVP 只保留 low/medium/high，避免虚假精确 |

## 必须纠正的旧结论

1. 会话文件树来自 `spencermarx/open-code-review`，不是 `alibaba/open-code-review`。两者同名但架构不同。
2. PR-Agent 当前仓库已迁移到 `The-PR-Agent/pr-agent`，主分支 License 为 MIT；不能继续写成 Qodo 私有项目或 Apache-2.0。
3. Greptile 的核心引擎并未提供可直接迁移的开源实现。“每条 finding 带 confidence”可以作为产品模式参考，但不能声称复用了 Greptile 模块。
4. PR-Agent 的实现并不是简单“按文件重要性排序”。当前代码会按主要语言组织文件、扩展 patch 上下文、统计 token，超限时压缩或拆分；本项目需要在此基础上额外加入面向需求的文件优先级。

## 维护状态快照

以下只用于判断 5 天内是否值得参考，不把 star 数当作技术质量证明：

| 项目 | 2026-08-07 可见状态 | 判断 |
|---|---|---|
| `alibaba/open-code-review` | GitHub 页面显示约 500 次提交、19.5k stars、29 个开放 PR；仓库与文档近期仍在更新 | 活跃、工业化程度高，适合参考边界和编排思想 |
| `The-PR-Agent/pr-agent` | 约 5,085 次提交、50 个开放 PR；已转为社区所有，当前主分支继续维护 | 成熟但体量大，只抽取 diff/token 处理思想 |
| `spencermarx/open-code-review` | README 显示 23 个 release，最新版本为 2026-05-06；当前 v2.1 使用内置 SQLite 状态引擎 | 活跃但相对年轻，session 结构可借鉴，避免绑定其完整运行时 |
| `Agent-Field/pr-af` | 约 89 次提交、4 个开放 issue、3 个开放 PR；公开说明单次运行约 35–50 分钟 | 早期且偏重型，只借鉴反证门禁，不作为依赖 |
| `tree-sitter/py-tree-sitter` | 约 392 次提交、11 个开放 issue、2 个开放 PR，提供主流平台 wheel | 成熟的 Phase 2 候选，MVP 暂不引入 |

维护状态会变化；真正引入依赖时必须再次核验 release、security advisory 和 Python 版本兼容性。

## 适合本项目的组合方式

### 1. 会话可追溯，而不是 Agent 聊天记录堆积

每一阶段只消费已校验的结构化输入，并保存最终结构化结果。工具调用只记录参数摘要、命中数量和证据，不保存模型隐藏推理。

```text
data/sessions/{session_id}/
├── manifest.json
├── input/
│   ├── requirement.md
│   └── change.patch
├── requirement.json
├── mapping.json
├── risk.json
├── tool-trace.jsonl
├── brief.md
└── metrics.json
```

### 2. 确定性代码守边界，Agent 处理不确定语义

- 代码负责：输入分级、token budget、路径限制、Schema 校验、证据行号校验、风险矩阵、Top K、落盘和重试上限。
- Agent 负责：需求语义、需求与代码关联、是否值得查工具、如何把多个信号组织成 Reviewer 问题。
- Agent 不负责：读取任意网络资源、修改目标仓库、自由决定优先级公式、给出 Approve/Reject。

### 3. 把 PR Compression 改造成 Requirement-aware Context Selection

文件优先级不是由 LLM 任意决定，而是由可解释信号排序：

```text
priority = 3 × requirement_keyword_hit
         + 2 × changed_symbol_hit
         + 2 × security_sensitive_path
         + 1 × non_test_source_file
```

按优先级选择改动 hunk，并保留少量上下文；无法纳入预算的文件进入 `omitted_files`，在简报限制项中显式披露。该公式只决定“给模型看什么”，不直接判断风险。

## License 与复用边界

- 当前计划主要复用设计模式并自行实现，不直接拷贝第三方源码。
- 若后续复制 MIT/Apache-2.0 项目的代码片段，必须保留原版权与 License notice，并在 `NOTICE` 中记录来源和文件。
- 未明确 License 的仓库只可作为公开产品思路参考，禁止复制源码。
- 每次升级第三方依赖前重新检查 License、维护状态和安全公告。

## 为什么不选择完整开源 Reviewer 作为底座

完整 Reviewer 的主目标通常是发现缺陷、生成行级评论或自动接入 Git 平台。直接改造会继承大量与本项目无关的 provider、Webhook、评论发布和规则系统，反而掩盖“需求上下文重组”的产品验证。当前更合理的复用粒度是算法和状态模型，而不是整个应用框架。
