# Phase 2：维护型 n=11 代码语义英文等价标签审核包

## 用途与边界

本文件是对既有 16 条中文 `code_semantics` 冻结标签的**英文等价草案**，用于建立与历史英文
Agent 输出可比较的参考文本。它不是 Ground Truth，未修改 `datasets/`，不会启用任何新指标，也不应
被用于宣称模型表现改善。

每条草案必须保持原标签的事实范围：只描述 initial patch 能支持的行为约束；不得升级为作者需求、
确认 Bug 或安全漏洞。请逐条在最后一列填写 `accept`、`edit: ...` 或 `reject`。所有条目确认后，才可
将获接受的英文文本作为第二语言的冻结等价标签，并重新计算 Semantic Constraint 指标。

## 审核结论（2026-08-12）

审核结论：16/16 条接受。case-008 / GT-CDC-001 采用审核修订后的行为约束文本：
`Click must not depend on Colorama as a Windows dependency or use its ANSI-wrapping helper.`
所有英文等价标签已写回相应的 `code_semantics.constraints`，并记录
`english_equivalent_reviewed_at: 2026-08-12`；中文原标签、证据位置和初始冻结信息均未修改。

| Case | Constraint | Diff evidence | 中文冻结标签 | English-equivalent draft | 审核 |
|---|---|---|---|---|---|
| case-001 | GT-CDC-001 | `SensReader/python/SensorData.py:18-19` | 加载每个传感器帧时，`color_data` 与 `depth_data` 必须以 `bytes` 对象保存，且字节内容与从文件读取并 unpack 的数据一致。 | When loading each sensor frame, `color_data` and `depth_data` must be stored as `bytes`, preserving the byte content read and unpacked from the file. |  |
| case-002 | GT-CDC-001 | `src/click/core.py:3114` | 在生成 option 默认值的帮助文本时，只有 `default_value` 同时是 `str` 且等于空字符串，才会被格式化为 `""`；非字符串默认值不会因与空字符串比较而触发其自定义相等性逻辑。 | When formatting an option default in help text, only a `default_value` that is both a `str` and the empty string is rendered as `""`; a non-string default must not invoke custom equality logic through comparison with an empty string. |  |
| case-003 | GT-CDC-001 | `src/click/_termui_impl.py:247-254` | `shutil` is imported only inside code paths that need it, preserving lazy import behavior for progress rendering. | `shutil` must be imported only in the progress-rendering paths that need it, preserving lazy-import behavior. |  |
| case-003 | GT-CDC-002 | `src/click/_termui_impl.py:420-432` | Pager command lookup imports and calls `shutil.which` only after a non-empty command has been established. | Pager command lookup must import and call `shutil.which` only after establishing that the command is non-empty. |  |
| case-004 | GT-CDC-001 | `src/click/core.py:487-494` | 当 `Context` 的嵌套深度降至零时，`Context.__exit__` 必须将收到的 `exc_type`、`exc_value` 和 `tb` 传递给清理流程，并将该流程的 `bool` 或 `None` 返回值返回给 context-manager 协议。 | When `Context` nesting reaches zero, `Context.__exit__` must pass the received `exc_type`, `exc_value`, and `tb` to cleanup and return that cleanup operation's `bool` or `None` result to the context-manager protocol. |  |
| case-005 | GT-CDC-001 | `src/click/testing.py:99-116` | `StreamMixer` finalization closes stderr, then stdout, then the shared output stream in that predictable order. | `StreamMixer` finalization must close stderr, then stdout, then the shared output stream, in that order. |  |
| case-006 | GT-CDC-001 | `src/click/shell_completion.py:43-55` | Shell completion source and completion output are written as encoded bytes so Windows text streams do not translate LF to CRLF. | Shell-completion source and completion output must be written as encoded bytes so Windows text streams do not translate LF to CRLF. |  |
| case-007 | GT-CDC-001 | `src/click/shell_completion.py:423-437` | Fish completion records use a comma-delimited type/value prefix and only append help after a tab, with embedded newlines escaped and tabs replaced. | A Fish completion record must use a comma-delimited type/value prefix, append help only after a tab, escape embedded newlines, and replace embedded tabs. |  |
| case-008 | GT-CDC-001 | `pyproject.toml:14-19` | Click no longer declares Colorama as a Windows dependency or imports its ANSI wrapping helper. | Click must no longer declare Colorama as a Windows dependency or import Colorama's ANSI-wrapping helper. |  |
| case-008 | GT-CDC-002 | `src/click/utils.py:321-328` | `echo` strips ANSI output only when the existing stream policy requires it; it no longer wraps Windows streams through Colorama. | `echo` must strip ANSI output only when the existing stream policy requires it and must no longer wrap Windows streams through Colorama. |  |
| case-009 | GT-CDC-001 | `src/click/utils.py:287-301` | `echo` preserves `bytes` and `bytearray` values, including empty bytes, and appends a binary newline when `nl` is enabled. | `echo` must preserve `bytes` and `bytearray` values, including empty bytes, and append a binary newline when `nl` is enabled. |  |
| case-009 | GT-CDC-002 | `tests/test_utils.py:98-107` | Writing an empty bytes message to a binary stream produces a single newline byte sequence without raising. | Writing an empty bytes message to a binary stream must produce exactly one newline byte sequence and must not raise. |  |
| case-010 | GT-CDC-001 | `tests/test_utils.py:456-530` | A pager generator that yields output and then raises must propagate the exception while Click records the yielded write before the failure. | A pager generator that yields output and then raises must propagate the exception, while Click records the yielded write before the failure. |  |
| case-010 | GT-CDC-002 | `pyproject.toml:185-195` | The stress environment collects every stress-marked test across the suite rather than only stream lifecycle tests. | The stress environment must collect every stress-marked test across the suite, rather than only stream-lifecycle tests. |  |
| case-011 | GT-CDC-001 | `aiohttp/web_urldispatcher.py:573-586` | When `follow_symlinks` is enabled, static URL version lookup normalizes the unresolved path and verifies it remains relative to the static root before resolving it. | When `follow_symlinks` is enabled, static URL version lookup must normalize the unresolved path and verify that it remains relative to the static root before resolving it. |  |
| case-011 | GT-CDC-002 | `aiohttp/web_urldispatcher.py:645-657` | Static request handling applies the same normalize-and-containment check before resolving a path when `follow_symlinks` is enabled. | When `follow_symlinks` is enabled, static request handling must apply the same normalization-and-containment check before resolving a path. |  |

## Provenance checklist

- Source cases: `datasets/showcase/case-001.json` through `case-011.json`.
- Original constraints: `ground_truth.code_semantics.constraints`, status `blind_frozen`,
  language `zh`, frozen before any model run.
- Evidence basis: each row's listed `EV-HUNK-*`-anchored file and line range in the initial patch.
- This review package does not use PR review comments or generated model output to formulate a new constraint.

## Acceptance rule

An accepted English label must be a semantic translation, not a refinement. In particular, do not add requirements
about caller impact, security severity, alternative code paths, or behavior outside the stated evidence range. If a
translation needs such clarification to be evaluable, mark it `reject` rather than silently enlarging it.
