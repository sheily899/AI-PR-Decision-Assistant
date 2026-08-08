# AI Agent 调研幻觉 — 已验证的教训

## 确认的幻觉模式
AI Agent 在调研开源项目时会产生一种危险幻觉：**真实项目名 + 编造的技术细节**。

因为项目名是真实的，整份报告看起来可信度极高，但实际技术细节（schema 结构、文件路径、功能描述）可能是凭空编造的。

## 已确认的案例
| 项目 | Agent 声称 | 核实结果 |
|------|-----------|---------|
| microsoft/hve-core | "per-file 风险统计 schema 设计项目" | 实际是 Copilot 通用 prompt/agent/skill 框架，与 CR schema 无关 |
| OrodruinLabs/nazgul | 存在且有 checkpoint/resume | 完全搜不到，高度怀疑虚构 |
| AGI-Eval/PRDbench | "Criteria/detailed_test_plan.json" 格式 | 实际文件结构是 data/{id}/evaluation/*.in，格式不符 |

## 规则
1. 任何写进项目文档/面试材料的具体技术点，必须来自 **亲自验证过内容** 的真实项目
2. 已确认可信的来源与具体可迁移点统一记录在 `docs/open-source-reuse-research.md`；同名项目必须同时记录 owner，不能只写项目名
3. BDD/Gherkin 是行业标准，不依赖特定开源项目背书，可以直接用
4. 面试时不要引用未核实项目的"技术细节"——一旦面试官追问或自己去查，会非常被动

## 建议做法
所有外部引用必须在文档中标注核实状态（已验证 / 未验证只能当灵感）。

## 本轮新增纠错

- 会话分目录和跨轮复用上下文来自 `spencermarx/open-code-review`，不是 `alibaba/open-code-review`。
- `alibaba/open-code-review` 可迁移的是“确定性工程约束 + Agent 动态检索”的混合架构。
- PR-Agent 当前仓库是 `The-PR-Agent/pr-agent`，主分支 License 为 MIT。
- Greptile 核心引擎不是可直接迁移的开源模块；confidence 只能作为产品模式参考，不能写成代码复用。
