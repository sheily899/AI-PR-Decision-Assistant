# Product Positioning

## What It Is
AI 辅助的 PR 上下文增强器 — 帮助 Reviewer 更快理解"这次改动在做什么、为什么这样做、风险在哪里、是否与需求一致"，不替代 Reviewer 做出判断。

## Core User
负责高质量合并决策的 Senior Engineer / Tech Lead，尤其是需要 Review 不熟悉代码区域的场景。存在于中大型研发团队（代码复杂度已超过个人认知范围）。

## Target PR Types (Priority Order)
1. **新增功能 PR**（最高优先级）— 天然存在"需求→实现是否匹配"问题
2. **跨模块改动 PR** — 需要判断影响范围
3. **复杂 Bug Fix PR**（第二阶段）— 需求输入弱，难度更高
4. ❌ Refactor PR — 无业务需求锚点
5. ❌ 简单修改（typo、配置）— 直接过滤

## NOT Doing
- 通用 Bug 扫描、安全漏洞检测、自动修改代码
- 多轮对话、实时 Webhook、Git 平台集成、用户系统
- PR 过大检测、代码质量评价、SOLID、测试覆盖
- 补充验证（推断缺失 vs 直接说"有问题"之间的界限要守住）

## Core Principle
**输出决策依据，不输出最终裁决。** 每个结论附带证据引用（文件路径 + 行号），标注置信度。
低置信度发现禁止进入 Decision Brief 的 Top 3，但必须进入“信息缺口与限制”，避免静默隐藏分析边界。
