# 业务语义 Benchmark 候选清单

**状态：候选研究，未入库。** 本文件不构成 Benchmark manifest、冻结需求或
Ground Truth。任何一项只有在人工逐字核对独立来源、冻结标注并通过统一
`validate_dataset` 后，才可以成为正式 case。

## 审计口径

本轮的目标不是继续收集“能看懂 Diff”的库维护改动，而是寻找带有明确业务规则的
真实公开 PR：权限、状态流转、支付/退款、数据完整性、幂等性、API 兼容或文件访问
安全。检索覆盖 8 个公开仓库，形成 11 个候选；每个仓库最多 2 项。

- **L1 候选**：找到独立于 PR description 的公开 Issue、Trac ticket、RFC 或治理
  工单，且其中包含可核对的规则、边界或验收行为。这里的“候选”不是最终 L1：正式
  入库时仍须按数据集契约填写 `source_type`、`source_url` 与
  `source_content_verified=true`，并把冻结文本逐字核对到该来源。
- **L2**：只有 PR description，或关联来源没有实质规则文本；可作为“PR 描述 + Diff”
  的业务语义对照，但不能支撑“正式需求文档 + Diff”的主张。
- **待核验**：外部工单链接存在，但本次无法公开读取其正文；不得先按 L1 计数。

SHA 均为 GitHub REST API 在 2026-08-12 返回的 PR `base.sha` 与 `head.sha`；许可证
来自仓库 License API 或仓库 `LICENSE` 文件。`open` 仅说明 PR 尚未合并，并不改变其
作为可复现公开候选的事实；正式入库前应再次确认 SHA 和讨论未被关闭/替代。

## 候选概览

| ID | 仓库 / 语言 | 业务语义类型 | 独立来源等级 | PR 状态 | 许可证 |
| --- | --- | --- | --- | --- | --- |
| B01 | Django / Python | 权限、数据完整性 | L1 候选 | merged | BSD-3-Clause |
| B02 | Django / Python | 状态流转、数据完整性 | L1 候选 | merged | BSD-3-Clause |
| B03 | Saleor / Python | 促销规则、价格计算、API 兼容 | L1 候选 | merged | BSD-3-Clause |
| B04 | Saleor / Python | 退款状态、数据完整性、API | L1 候选 | open | BSD-3-Clause |
| B05 | NetBox / Python | 对象权限、API 写入安全 | L1 候选 | merged | Apache-2.0 |
| B06 | Zulip / Python/TypeScript | 频道隐私、权限、安全 | L1 候选 | open | Apache-2.0 |
| B07 | Wagtail / Python | 审批工作流、状态流转 | L1 候选，已剔除 | closed / unmerged | BSD-3-Clause |
| B08 | Wagtail / Python | 审批幂等性、并发状态流转 | L2 | open | BSD-3-Clause |
| B09 | pretix / Python | 部分付款与退款、状态流转 | L2 | merged | AGPL-3.0 + 附加条款 |
| B10 | OpenProject / Ruby | 对象权限、可见性一致性 | 待核验（外部工单） | open | GPL-3.0 |
| B11 | Frappe / Python | 审批工作流、状态重入、通知 | 待核验（外部工单） | merged | MIT |

这批候选跨 8 个仓库；即使后续只选其中 10 个，也不会再出现 n=11 中 9/11 集中于
Click 的仓库偏倚。

## 逐项核验记录

### B01 — Django：模型重命名后的权限一致性

- PR：[django/django#19405](https://github.com/django/django/pull/19405) — “Renamed permissions upon model renaming”；已合并。
- `base_sha`: `5e06b970956af4854e970e74990cb971ba31c96b`
- `head_sha`: `538c5564e21d02fa76046f75b1f8dac58241c4f1`
- License：BSD-3-Clause。
- 语义：**权限 + 数据完整性**。模型名称改变后，权限名称/codename 不应继续指向旧模型语义。
- 独立来源：[Django Trac #27489](https://code.djangoproject.com/ticket/27489)。来源提出“renaming a model does not rename permission name/codename”的缺口；PR 明确链接该 ticket。
- L1 判断：**L1 候选**。入库时需要人工读取 ticket 全文，冻结“哪些权限标识必须随模型重命名保持一致”的文本，而不是从 PR 实现反推。

### B02 — Django：向后迁移不应回滚无关应用状态

- PR：[django/django#3562](https://github.com/django/django/pull/3562) — “Avoid unnecessary rollbacks in related apps when migrating backwards”；已合并。
- `base_sha`: `e7b9a58b081299b30f807d5c66f7a5d1940efe4c`
- `head_sha`: `ab2819aa7b09d36d9ff24830a9825aa52b87fdb4`
- License：BSD-3-Clause。
- 语义：**状态流转 + 数据完整性**。迁移回退的影响边界不应扩展到不相关应用，避免不必要状态回滚/数据损失。
- 独立来源：[Django Trac #23410](https://code.djangoproject.com/ticket/23410)。ticket 讨论向后迁移可能影响全局 state、带来数据丢失的边界；PR 明确引用该 ticket。
- L1 判断：**L1 候选**。适合检验“变更影响范围”和“回滚状态边界”，但不是终端用户支付场景，入库时应保持该适用范围的诚实表述。

### B03 — Saleor：订单/结账促销规则与价格边界

- PR：[saleor/saleor#14696](https://github.com/saleor/saleor/pull/14696) — “Add checkout and order promotions”；已合并。
- `base_sha`: `7b6b4d8657219e69d73f29fa278903850e784c44`
- `head_sha`: `b7f51152621af94b0a807eb5ba0f969a23d5b13d`
- License：BSD-3-Clause。
- 语义：**价格/促销业务规则 + 数据完整性 + GraphQL API**。
- 独立来源：[Saleor RFC Issue #13330](https://github.com/saleor/saleor/issues/13330)。它明确规定：catalogue discount 与 checkout/order discount 不得混用；同一 promotion 不得混合两类规则；多条规则适用时选择用户节省最多的规则；voucher/manual discount 的互斥关系；价格条件的税价语义。
- L1 判断：**强 L1 候选**。这是目前最贴近“业务规则 + 多条验收约束”定位的来源之一，优先人工审核。

### B04 — Saleor：退款状态不能把退款订单显示为全额已扣款

- PR：[saleor/saleor#19587](https://github.com/saleor/saleor/pull/19587) — “Fix paymentStatus for transaction-based refunds”；open。
- `base_sha`: `224bf29fb39fd14645a5adfda42008ea5fb8d799`
- `head_sha`: `7580cf1771c8968a70fa141fbe3564140e3ef298`
- License：BSD-3-Clause。
- 语义：**退款状态 + 数据完整性 + API 兼容**。
- 独立来源：[Saleor Issue #14279](https://github.com/saleor/saleor/issues/14279)。其验收标准规定 `refundStatus` 的 NONE/PARTIAL/FULL 三种业务状态，以及“全部交易退款”“部分交易退款”“未退款”的分别语义。
- L1 判断：**强 L1 候选**。PR 尚未合并，正式入库前须确认该 PR 不是被后续替代，并重新锁定 base/head。

### B05 — NetBox：只读权限/只读 token 不能删除或修改 Script

- PR：[netbox-community/netbox#22777](https://github.com/netbox-community/netbox/pull/22777) — “Enforce object permissions on Script REST API write operations”；已合并。
- `base_sha`: `fca786bdf25a4a9937b0db8a18ba410fd8f248b6`
- `head_sha`: `499784114cf56d850fcab2dd1bfd09d2073c53d5`
- License：Apache-2.0。
- 语义：**权限 + API 写入安全**。
- 独立来源：[NetBox Issue #22745](https://github.com/netbox-community/netbox/issues/22745)。它给出复现、期望和观察到的行为：仅有 view 权限的用户及 `write_enabled=False` token 对 DELETE/PUT/PATCH 均应得到 403；实际却可硬删除或修改记录。
- L1 判断：**强 L1 候选**。规则、角色、操作集合和可验证预期均完整，是优先级最高的权限案例。

### B06 — Zulip：私有/归档频道名称不能通过错误信息泄露

- PR：[zulip/zulip#38290](https://github.com/zulip/zulip/pull/38290) — “Add `PERMISSION_DENIED` error for stream creation”；open。
- `base_sha`: `b48c91ea832cec46f8c144210b529af9922438d0`
- `head_sha`: `794ee448f28d698bc9ca7840d1dff30710d9f064`
- License：Apache-2.0。
- 语义：**频道隐私 + 权限 + 安全/API 兼容**。
- 独立来源：[Zulip Issue #32138](https://github.com/zulip/zulip/issues/32138)。来源虽从错误信息改进出发，但明确要求不能泄露当前用户不可访问频道的任何属性；PR 还指向公开的 API/design discussion。
- L1 判断：**L1 候选（较窄）**。规则明确但需求篇幅较短；正式冻结时应只写“不可泄露不可见频道存在/属性”的安全语义，不能把实现错误码当成完整需求。

### B07 — Wagtail：无内容改动的保存不应重置审批工作流

- PR：[wagtail/wagtail#13592](https://github.com/wagtail/wagtail/pull/13592) — “Fix workflow reset when saving without changes”；在 2026-08-12 入库复核时为 closed 且未合并。
- `base_sha`: `3ae5870c81b332b6807d30d722bd0b8cf214dd26`
- `head_sha`: `7322f0b12d56653bb68555e5469427e7375a7011`
- License：BSD-3-Clause。
- 语义：**审批工作流 + 状态流转**。
- 独立来源：[Wagtail Issue #13563](https://github.com/wagtail/wagtail/issues/13563)。它列出三步审批、保存未改动 draft 后再 approve 的复现，并明确期望是发布/进入下一步而非回到第一步；同时解释“无用户可见内容变化不应产生新 revision”的业务直觉。
- L1 判断：**L1 候选，但本轮已剔除**。其来源仍适合评估精细状态语义；但由于 PR 已关闭且未合并，不将其作为当前可复现 Benchmark case。

### B08 — Wagtail：重复审批请求的并发/幂等保护

- PR：[wagtail/wagtail#14460](https://github.com/wagtail/wagtail/pull/14460) — “Fix workflow action race: guard concurrent POSTs and lock submit buttons”；open。
- `base_sha`: `84ef5ffd4af7e18b9876c98a32653b43c0f5c053`
- `head_sha`: `941677071c049890bc920ea47308e7f1edbe102d`
- License：BSD-3-Clause。
- 语义：**幂等性 + 并发状态流转**。重复 Approve/网络重试不能把已发布页面回退为 draft，也不能触发 500。
- 独立来源：未发现独立 Issue/RFC；业务约束来自 PR description 本身。
- L1 判断：**L2**。业务含量很高，仍值得保留作 L2 对照；不得把它用于 L1 主张。

### B09 — pretix：部分付款与退款的状态/兼容性

- PR：[pretix/pretix#952](https://github.com/pretix/pretix/pull/952) — “Partial payments and refunds”；已合并。
- `base_sha`: `edb913855d65ebc60136217b2b2af098272e7e3d`
- `head_sha`: `df90787aac1eb6ae3f4e6bd347a9ec67d14ff9cc`
- License：AGPL-3.0，带仓库 LICENSE 所列附加条款；入库前需再次进行许可证适用性审查。
- 语义：**支付/退款 + 状态流转 + provider/API 兼容**。
- 独立来源：[pretix Issue #571](https://github.com/pretix/pretix/issues/571) 存在，但正文为空；实质规则只在 PR 的迁移/兼容清单中出现。
- L1 判断：**L2**。该项目场景非常贴近产品定位，但独立来源不足，不能“升级”为 L1。

### B10 — OpenProject：权限派生优化必须保持可见性结果不变

- PR：[opf/openproject#24668](https://github.com/opf/openproject/pull/24668) — “Collapse repeated permission derivations into one shared CTE”；open。
- `base_sha`: `36d730dca55d092336b5f6d806e9b2a56eecd70c`
- `head_sha`: `2b1fc7ef48e24565363e392ae28a3e9fa57c8230`
- License：GPL-3.0。
- 语义：**对象权限 + 可见性数据完整性**。优化重复 permission derivation 时，admin/anonymous/member、public/private 等矩阵中的可见对象集合必须保持相同。
- 独立来源：[OpenProject work package OP-18140](https://community.openproject.org/work_packages/OP-18140)（PR 直接引用）。
- L1 判断：**待核验**。链接是独立治理工单，但本次未能可靠读取工单正文，不能把 PR 的长说明回填为“正式需求”。若该工单公开且包含性能目标与权限不变式，可升级为 L1 候选。

### B11 — Frappe：工作流重入审批状态时应再次发送通知

- PR：[frappe/frappe#41691](https://github.com/frappe/frappe/pull/41691) — “send workflow email when a document re-enters an approval state”；已合并。
- `base_sha`: `2844ebeca32946fa89bb4d17a6c1a427adfe9614`
- `head_sha`: `67feb6bb9d0755f99bba11f237c8417498dc331b`
- License：MIT。
- 语义：**审批工作流 + 状态重入 + 通知完整性**。同一文档重新进入审批状态时，不应因仅按状态去重而漏掉新的 action/email。
- 独立来源：PR 指向 [Frappe Support ticket #75798](https://support.frappe.io/helpdesk/tickets/75798?view=VIEW-HD+Ticket-70177)，但本次未能公开核对正文。
- L1 判断：**待核验**。工单若需要登录或正文不是公开可审计的，必须降级为 L2 或排除。

## 推荐人工筛选顺序

优先审核 **B03、B04、B05、B07、B01、B06**：它们分别覆盖电商促销、退款、API
授权、审批状态、权限一致性、隐私边界，且已找到可公开核对的独立来源。B02 可作为
数据完整性/迁移类补充；B08/B09 则明确保留为 L2 对照。B10/B11 在来源正文可审计前
不应进入任何 L1 统计。

## 对后续 Benchmark 主张的约束

本轮并未证明“有 7 个正式 L1 case”，只证明“找到了 7 个有充分公开独立来源、值得
人工冻结的 L1 候选”。只有完成以下步骤后，才可声称 L1：

1. 从独立来源摘取并冻结 requirement 文本，而不是复述 PR 或观察 Diff；
2. 人工核对 `source_url` 与冻结文本，并设置 `source_content_verified=true`；
3. 在模型运行前冻结 Ground Truth，并填写 `input_sources` / `freeze.basis`；
4. 使用同一套 `validate_dataset` 核验 provenance、SHA、License、冻结顺序与泄漏。

因此，这份清单的价值是为下一步建立**业务语义、来源可审计且仓库分散**的候选池，
不是在未核验前扩大样本量或提高任何评估指标。
