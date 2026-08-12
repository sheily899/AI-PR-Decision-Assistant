# 业务语义 Benchmark 扩充候选（第二批）

**状态：候选研究，未入库。** 本清单用于把现有业务语义轨道从 6 个 L1、4 个 L2 扩充到两个等级均不少于 11 个的候选池。它不是 manifest、冻结需求或 Ground Truth；任何条目只有在后续逐字冻结需求、人工核对来源、冻结 Ground Truth 并通过统一 `validate_dataset` 后，才可入库。

## 目标与口径

- 当前有效集：L1 = 6、L2 = 4；因此最少需要新增 L1 = 5、L2 = 7。
- 本轮找到 6 个可审计 L1 候选和 7 个 L2 候选。多出的 1 个 L1 是为了吸收 open PR 在正式入库前关闭、替代或变更 SHA 的风险。
- L1 的来源均是独立于 PR description 的公开 GitHub Issue，且本轮已读取其正文。正式入库仍须把冻结的需求文本逐字与该来源核对，再将 `source_content_verified` 设为真。
- L2 只允许以 PR description 冻结需求；即使 PR 叙述很详细，也不能据此声称“正式需求文档 + Diff”的结论。
- 每仓库最多两条；不读取或使用 Review Comment、机器人总结或模型输出作为需求或标注依据。

## 候选总表

| ID | 等级候选 | 仓库 / 语言 | 业务语义类型 | PR 状态 | License | 独立需求来源 |
| --- | --- | --- | --- | --- | --- | --- |
| E01 | L1 | NetBox / Python | 对象权限、API 写入安全 | merged | Apache-2.0 | Issue #21988 |
| E02 | L1 | Zulip / Python/TS | 幂等、消息去重 | open | Apache-2.0 | Issue #31219 |
| E03 | L1 | Taiga / Python | 私有项目访问控制、数据泄露 | merged | MPL-2.0 | Issue #246 |
| E04 | L1 | Taiga / Python | 归档状态、工作流权限边界 | merged | MPL-2.0 | Issue #213 |
| E05 | L1 | OpenFGA / Go | 授权关系、递归状态正确性 | merged | Apache-2.0 | Issue #3195 |
| E06 | L1 | Medusa / TypeScript | 支付/退款幂等、金额完整性 | merged | MIT（企业材料除外） | Issue #16012 |
| E07 | L2 | Logto / TypeScript | Passkey 绑定与权限校验 | merged | MPL-2.0 | 无可用独立来源 |
| E08 | L2 | ERPNext / Python | 审批工作流角色限制 | merged | GPL-3.0 | 外部工单未读，不计 L1 |
| E09 | L2 | Wagtail / Python | CMS 权限策略注册边界 | merged | BSD-3-Clause | 无可用独立来源 |
| E10 | L2 | Medusa / TypeScript | 退款/捕获金额边界 | merged | MIT（企业材料除外） | 无可用独立来源 |
| E11 | L2 | Medusa / TypeScript | 退货状态流转、事件语义 | merged | MIT（企业材料除外） | 无可用独立来源 |
| E12 | L2 | Paperless-ngx / Python | 停用用户、权限过滤 | merged | GPL-3.0 | 无可用独立来源 |
| E13 | L2 | Sentry / Python/TS | 组织级权限、批量删除 | merged | FSL-1.1-Apache-2.0 | 无可用独立来源 |

## L1 候选：来源已读的需求证据

### E01 — NetBox #22696：嵌套对象引用不得绕过对象查看权限

- PR：[netbox-community/netbox#22696](https://github.com/netbox-community/netbox/pull/22696)，已合并；`base_sha` `6c501413ee403613817c01709d3004cf243c9880`，`head_sha` `e713b4fd0738c12c8182e2ad8e4fd4c8d860dcc9`；9 files，+131/-14。
- 来源：[Issue #21988](https://github.com/netbox-community/netbox/issues/21988)。Issue 说明低权限用户即便无法直接读取 Device Type，也可通过创建 Device 的嵌套属性解析获得受保护对象；要求嵌套解析执行同等对象级权限检查，且不能泄露对象是否存在。
- 冻结方向：嵌套 API 写入不得成为对象查看权限的旁路。

### E02 — Zulip #36213：网络重试不得重复发送消息

- PR：[zulip/zulip#36213](https://github.com/zulip/zulip/pull/36213)，**open**；`base_sha` `9b302b8b385c75b01f80f9573be0519c7ddbc4b4`，`head_sha` `86ec60550e0db5e968aef5a275fc6f503c3e4ba0`；21 files，+1889/-20。
- 来源：[Issue #31219](https://github.com/zulip/zulip/issues/31219)。Issue 要求客户端提交 `(local_id, queue_id)` 作为消息请求的唯一标识，服务端记住该标识并在相同请求重试时防止重复消息。
- 冻结方向：网络失败重试时，同一逻辑消息最多持久化一次。
- 入库前置：重新确认仍为可用 PR，并重新获取 base/head SHA；若关闭未合并则剔除。

### E03 — Taiga #249：私有项目的筛选数据不得向未授权方泄露

- PR：[taigaio/taiga-back#249](https://github.com/taigaio/taiga-back/pull/249)，已合并；`base_sha` `4b023d8414fc675780c6aae9d541b538c5c71369`，`head_sha` `2bd4a3c9a63a41974425c4b58b40135f81a086b4`；12 files，+88/-17。
- 来源：[Issue #246](https://github.com/taigaio/taiga-back/issues/246)。Issue 明确描述未认证调用者能读取私有项目成员名单及内部工作流配置；期望 `filters_data` 与普通私有资源读取一致地执行可见性/成员权限检查。
- 冻结方向：私有项目的成员与工作流元数据不应通过辅助筛选接口泄露。

### E04 — Taiga #216：归档项目不可编辑，仅所有者可导出/删除

- PR：[taigaio/taiga-back#216](https://github.com/taigaio/taiga-back/pull/216)，已合并；`base_sha` `1c506ed2f51b33379c6951505929b12d13946022`，`head_sha` `a4b910d8d857dcb5ae5fab95c61a619203b4fd33`；17 files，+119/-44。
- 来源：[Issue #213](https://github.com/taigaio/taiga-back/issues/213)。Issue 要求超级管理员归档项目后，任何用户（不受原权限影响）均不可编辑；仅项目所有者可导出和删除；解除归档只允许超级管理员。
- 冻结方向：归档状态覆盖常规编辑权限，并保留明确的例外操作与角色。

### E05 — OpenFGA #3225：授权关系的递归解析不得丢失有效路径

- PR：[openfga/openfga#3225](https://github.com/openfga/openfga/pull/3225)，已合并；`base_sha` `1586caae409045a87c1c9894114417daa27ef0f8`，`head_sha` `5e6758a128ed9c4e00a031c502a45f84b07c00c4`；6 files，+199/-31。
- 来源：[Issue #3195](https://github.com/openfga/openfga/issues/3195)。Issue 给出授权模型、关系 tuple 与请求：同一用户经有效递归关系应获得 `true`，但 CheckV2 错误返回 `false`，而 CheckV1 正确返回 `true`。
- 冻结方向：递归关系展开时，只能忽略正在展开的同一递归边；不得丢弃其他独立且能满足授权的路径。

### E06 — Medusa #16097：并发支付操作不能突破金额上限

- PR：[medusajs/medusa#16097](https://github.com/medusajs/medusa/pull/16097)，已合并；`base_sha` `f5c21193304728f3cba093bce6efcd724eb1236c`，`head_sha` `49f4e97f1c2e471cae31b88ee40333319fb45897`；5 files，+340/-5。
- 来源：[Issue #16012](https://github.com/medusajs/medusa/issues/16012)。Issue 描述 concurrent capture/refund、促销额度以及单属性使用次数的 check-then-act 竞争：金额或额度上限必须在并发下仍成立。
- License 说明：仓库 `LICENSE` 声明除 Enterprise Edition 材料外为 MIT；正式入库前必须确认 diff 未触及 Enterprise Edition。
- 冻结方向：同一支付/预算的并发操作不得导致超额 capture、超额 refund 或超限促销使用。

## L2 候选：仅可冻结 PR description

| ID | PR 与 SHA | 需求可冻结的业务规则（仅来自 PR description） | 备注 |
| --- | --- | --- | --- |
| E07 | [Logto #9021](https://github.com/logto-io/logto/pull/9021)；`522531e69ce089239cb3ab6f92423efa705f6afb` → `9ea0d8817ef48183a3750915579621bfe5f5ee05`；2 files，+321/-9 | Passkey Account API 必须校验调用方权限与 passkey 绑定关系。 | 仅 PR 需求文本；L2。 |
| E08 | [ERPNext #55667](https://github.com/frappe/erpnext/pull/55667)；`a403e85918a8981e733392ddbf9b8fb0d46e2ac4` → `cdcf6a7851b936274551cc2f0df0d36b20449854`；2 files，+81/-9 | 工作流状态可设置“仅允许某角色编辑”，不满足角色不得修改。 | 外部 support ticket 未读取；L2。 |
| E09 | [Wagtail #14461](https://github.com/wagtail/wagtail/pull/14461)；`c83ea1a4695089c0bbf45eace0c16c964ef8bba1` → `262ac9faf544a10a8ee6cd204f7837486e588e9d`；6 files，+65/-27 | 可选应用的启动/导入顺序不得让 fallback permission policy 覆盖后续正确的自定义策略。 | PR 本身有完整复现，但无独立需求来源；L2。 |
| E10 | [Medusa #16036](https://github.com/medusajs/medusa/pull/16036)；`efa072f0286a6313127b31248b8a5bc791cabcb7` → `15351654f006f8361c0a969b33cae68e023304e9`；5 files，+123/-5 | refund/capture 的金额必须为正数；`0` 不得被解释为全额退款。 | 金额边界；L2。 |
| E11 | [Medusa #15856](https://github.com/medusajs/medusa/pull/15856)；`8df11805fc51f4818647da433021c4fa7f6004f1` → `270e7dbe42c5d2eed56135edba4ac4e0f0858661`；3 files，+115/-18 | 仅请求退货时只能发出 `RETURN_REQUESTED`；只有 `receive_now=true` 时才可发出 `RETURN_RECEIVED`，避免过早退款/库存动作。 | 状态流转；L2。 |
| E12 | [Paperless-ngx #13623](https://github.com/paperless-ngx/paperless-ngx/pull/13623)；`02e6c49c628409c4037351413788ff0536fb5910` → `2d7c14e61998534fa321f4c784adabf1a27fa041`；6 files，+144/-4 | Auto-login 与权限过滤都必须拒绝 inactive user。 | 用户生命周期与权限；L2。 |
| E13 | [Sentry #115886](https://github.com/getsentry/sentry/pull/115886)；`9fc3e623a7b319917200e005d744ea33058f1c90` → `d6a77f3ed2a45b72277138d070596cd1fa07cf10`；3 files，+89/-4 | 拥有组织级管理员权限的用户应能批量删除 Session Replay；项目解析失败时不应产生误导性可操作状态。 | 仓库为 FSL-1.1-Apache-2.0，入库前须确认该 License 对数据集使用可接受；L2。 |

## 正式入库前的硬性复核清单

1. 对 E02 重新读取 PR 状态和 base/head SHA；若 closed 且未合并，移出本轮。
2. 对 E06/E10/E11 确认 diff 不包含 Enterprise Edition 材料；否则排除或按其实际许可处理。
3. 对 E13 明确接受或排除 FSL-1.1-Apache-2.0；不因其可公开访问而跳过 License 决策。
4. 从 L1 的 Issue（不是 PR）逐字冻结 `requirement`；再进行独立 Ground Truth 标注，过程中不读 review comments、不跑模型。
5. 对每个入库 case 再次校验 SHA、License、PR merge 状态，并使用扩展后的统一 validator。

## 当前结论

候选数量已满足“最终 L1 与 L2 均至少 11”的数量要求：若 E02 保持可用，采用 E01–E06 可使 L1 从 6 增至 12；采用 E07–E13 可使 L2 从 4 增至 11。这里的结论只是**候选池容量**，不是数据集规模已经扩大；正式规模仍是 6 L1 + 4 L2，直到完成上述冻结与统一校验。
