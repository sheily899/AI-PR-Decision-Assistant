# Focus Quality Owner Calibration Labels

Date: 2026-08-13

Scope: 30 real Review Focus samples from saved evaluation sessions. This is an owner/human calibration sheet, not a reviewer study. Do not use it to claim real reviewer validation.

## Rubric

Fill each owner column with `pass`, `fail`, or `unsure`.

| Dimension | Pass | Fail |
|---|---|---|
| Grounding | The cited Requirement + Evidence are sufficient to reasonably raise the Review Focus for human verification; they do not need to prove or answer it in advance. | Evidence conflicts with the Focus premise, is merely topically related, cites the wrong behavior, or gives no concrete reason to raise the question. |
| Relevance | The focus addresses the current PR requirement/change. | Generic advice, unrelated speculation, or outside current evidence. |
| Specificity | The question names a concrete behavior, scenario, file, or code path. | Too broad to guide review. |
| Actionability | A reviewer can perform a clear next check. | The next step is unclear or rhetorical. |

Hard rule: if `Grounding=fail`, do not treat high scores in the other columns as KPI evidence.

Grounding scope rule: a real local change may support asking whether analogous endpoints, callers,
code paths, imports, or boundary cases are consistent. The wider scope is a review target, not a
claim that the evidence has already proven repository-wide behavior. Use `unsure` only when it is
genuinely ambiguous whether the cited change triggers the question, not merely because further
review is required to answer it.

## Sample Balance

| Track | Input level | Mode | Count |
|---|---|---|---:|
| business | L1 | diff_only | 2 |
| business | L1 | requirement_diff | 10 |
| business | L2 | requirement_diff | 9 |
| maintenance | L2 | diff_only | 1 |
| maintenance | L2 | requirement_diff | 8 |

Note: business L2 Diff-only produced no available Top Review Focus in the saved sessions, so the 30th sample is filled from another saved Requirement+Diff focus instead of inventing a missing baseline item.

## Labels

### FQ-001 - business / case-001 / requirement_diff

- Input level: `L1`
- Scenario: permission_consistency, model_rename, data_integrity
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-004`
- Code locations: `django/contrib/auth/management/__init__.py:110-193`

Claim:

> When a Django model is renamed, the related default permission codenames and human-readable names are renamed consistently so they do not retain the old model identity.

Reviewer question:

> Does the code in EV-HUNK-004 correctly implement the renaming of default permission codenames and human-readable names for the renamed model, as required by EV-REQ-INPUT?

Counter-evidence / limitation note:

> EV-HUNK-004 may only update the codename field but not the human-readable name. | The rename operation might only apply to custom permissions and not default ones.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-002 - business / case-002 / requirement_diff

- Input level: `L1`
- Scenario: migration_state, rollback_scope, data_integrity
- Focus index: 1
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-003`
- Code locations: `docs/releases/1.7.2.txt:68-73`

Claim:

> Migrating an app to a named migration must unapply later migrations in that app without rolling back dependent migrations in other apps.

Reviewer question:

> Does the migration planner correctly restrict rollback scope to the target app, even when other apps have dependencies on the migrations being unapplied?

Counter-evidence / limitation note:

> No explicit guard against cross-app dependency violation in the planning logic | The test cases focus on simple linear dependencies, not complex webs

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-003 - business / case-003 / requirement_diff

- Input level: `L1`
- Scenario: promotion_rules, checkout_pricing, api_validation
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001`
- Code locations: `CHANGELOG.md:16-22`

Claim:

> Checkout/order predicates correctly identify eligible promotions without requiring catalogue-level data

Reviewer question:

> Does the implementation of checkout/order predicates (e.g., in EV-HUNK-001) rely on any catalogue-level data that would violate the requirement, and how are edge cases like empty checkouts handled?

Counter-evidence / limitation note:

> No explicit guard against catalogue data leakage in predicate evaluation found yet.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-004 - business / case-005 / requirement_diff

- Input level: `L1`
- Scenario: object_permissions, api_write_security, authorization
- Focus index: 1
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-005, EV-HUNK-006, EV-HUNK-010`
- Code locations: `netbox/extras/api/views.py:307-350; netbox/extras/api/views.py:355-403; netbox/extras/tests/test_api.py:1502-1704`

Claim:

> Users with only script-view permission and read-only API tokens receive 403 for DELETE, PUT, PATCH on Script REST endpoints; execution writable endpoint remains accessible.

Reviewer question:

> Do the implemented permission checks in views.py (EV-HUNK-005, EV-HUNK-006) correctly enforce 403 for DELETE/PUT/PATCH while allowing execution for script-view users with read-only tokens?

Counter-evidence / limitation note:

> Check if any view action bypasses permissions due to viewset-level configuration (EV-HUNK-005, EV-HUNK-006).

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-005 - business / case-006 / requirement_diff

- Input level: `L1`
- Scenario: channel_privacy, authorization, information_disclosure
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-002`
- Code locations: `web/src/stream_create.ts:415-429`

Claim:

> The code changes may inadvertently reveal channel existence, name, or archived state when a name conflict occurs with an inaccessible channel.

Reviewer question:

> Does the error handling in stream_create.ts (EV-HUNK-002) avoid leaking any information about the existing channel (e.g., its name or archived status) when responding with a permission-denied error?

Counter-evidence / limitation note:

> The exception message in zerver/lib/exceptions.py (EV-HUNK-004) might include channel name. | The existing test cases in EV-HUNK-012 through EV-HUNK-019 may already verify that no information is leaked.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-006 - business / case-011 / requirement_diff

- Input level: `L1`
- Scenario: object_permissions, nested_api_write, authorization
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001`
- Code locations: `docs/integrations/rest-api.md:168-176`

Claim:

> Enforce object permissions for nested API references

Reviewer question:

> Does the implementation in rest-api.md (EV-HUNK-001) correctly enforce view permissions when resolving nested objects?

Counter-evidence / limitation note:

> No code evidence confirms permission check in nested resolution

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-007 - business / case-012 / requirement_diff

- Input level: `L1`
- Scenario: idempotency, message_delivery, network_retry
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-003`
- Code locations: `docs/subsystems/idempotency.md:1-133`

Claim:

> A retried send request with the same local_id and queue_id must not persist a second logical message.

Reviewer question:

> Does the idempotency logic correctly check for an existing persisted message on retry, and prevent duplicate insertion?

Counter-evidence / limitation note:

> No explicit check found in code snippets | Potential race condition if two requests arrive simultaneously

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-008 - business / case-013 / requirement_diff

- Input level: `L1`
- Scenario: private_project, authorization, information_disclosure
- Focus index: 1
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001`
- Code locations: `taiga/projects/epics/api.py:148-154`

Claim:

> check_permissions using HasProjectPerm in filter-data endpoints prevents unauthorized access to private-project member/workflow metadata

Reviewer question:

> Does the HasProjectPerm implementation correctly differentiate between authenticated non-members and unauthenticated users across all endpoints (epics, issues, tasks, user stories), and are there any edge cases where metadata might leak?

Counter-evidence / limitation note:

> No evidence of 401 vs 403 distinction enforcement across all modified endpoints | Potential inconsistencies in permission checks if HasProjectPerm is not uniformly applied

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-009 - business / case-014 / requirement_diff

- Input level: `L1`
- Scenario: archived_project, workflow_state, role_permissions
- Focus index: 1
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001`
- Code locations: `taiga/base/api/mixins.py:287-315`

Claim:

> Prevent edits to archived projects

Reviewer question:

> Does the archive check in mixins.py correctly prevent all edit operations (e.g., CRUD on issues, tasks, wikis) for archived projects?

Counter-evidence / limitation note:

> EV-HUNK-001 only shows the base mixin check; it may not be consistently applied across all entity endpoints

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-010 - business / case-007 / requirement_diff

- Input level: `L2`
- Scenario: workflow_idempotency, concurrent_requests, state_transition
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-004, EV-HUNK-005`
- Code locations: `wagtail/admin/views/generic/mixins.py:590-600; wagtail/admin/views/pages/edit.py:867-883`

Claim:

> Guard concurrent workflow approval actions: A duplicate approval POST or retry must not revert a just-published page to draft or crash after the workflow task has already completed.

Reviewer question:

> Has the code in EV-HUNK-004 and EV-HUNK-005 properly handled concurrency control to prevent duplicate approval POSTs from reverting a published page to draft or causing a crash?

Counter-evidence / limitation note:

> EV-HUNK-002 and EV-HUNK-006 only add template UI elements and do not address server-side idempotency. | EV-HUNK-003 tests a new reject action but does not explicitly test duplicate approval scenario.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-011 - business / case-008 / requirement_diff

- Input level: `L2`
- Scenario: partial_payments, refunds, provider_compatibility
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001`
- Code locations: `doc/development/api/payment_2.0.rst:1-127`

Claim:

> System must support partial payment and refund workflows across orders, payment providers, refunds, API responses, and order changes, accurately reflecting pending, underpaid, and overpaid balances.

Reviewer question:

> Does the API documentation (EV-HUNK-001) clearly specify how partial payment and refund states—including pending, underpaid, and overpaid balances—must be reflected in API responses, and does it define error handling for mismatched states?

Counter-evidence / limitation note:

> The mapping shows that key implementation files (e.g., models, services, payment providers) are omitted (omitted_files), so the API documentation might not be fully aligned with actual behavior. | Test coverage (EV-HUNK-004) might reveal scenarios where the system does not correctly reflect balances, but no specific test evidence is directly cited for misreporting.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-012 - business / case-009 / requirement_diff

- Input level: `L2`
- Scenario: object_permissions, visibility_parity, feature_flag
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001`
- Code locations: `app/models/projects/scopes/allowed_to.rb:68-83`

Claim:

> The feature-flagged shared CTE optimization does not alter visible work-package and project results.

Reviewer question:

> Is there any direct test or guard ensuring that the new CTE code path produces identical results to the old non-CTE code path?

Counter-evidence / limitation note:

> The mapping claim explicitly states equivalence, but no direct regression test passing both paths is cited.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-013 - business / case-010 / requirement_diff

- Input level: `L2`
- Scenario: approval_workflow, state_reentry, notification_integrity
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001, EV-HUNK-002`
- Code locations: `frappe/workflow/doctype/workflow/test_workflow.py:115-176; frappe/workflow/doctype/workflow_action/workflow_action.py:452-466`

Claim:

> Send a workflow email when a document re-enters approval.

Reviewer question:

> Does the workflow email logic correctly identify re-entry cases and trigger a new notification without suppression by completed historical actions?

Counter-evidence / limitation note:

> Test coverage may not include all edge cases, e.g., concurrent modifications.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-014 - business / case-017 / requirement_diff

- Input level: `L2`
- Scenario: passkey, account_api, authorization
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001`
- Code locations: `packages/core/src/routes/account/mfa-verifications.test.ts:6-14`

Claim:

> Verify authorization and passkey-to-account binding before allowing the operation.

Reviewer question:

> Does the implementation actually verify both authorization and passkey-to-account binding before proceeding with the operation?

Counter-evidence / limitation note:

> Code evidence in EV-HUNK-001 may only set up test data without performing binding checks.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-015 - business / case-018 / requirement_diff

- Input level: `L2`
- Scenario: approval_workflow, role_permissions, state_transition
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-003`
- Code locations: `erpnext/controllers/accounts_controller.py:3881-3892`

Claim:

> Restrict workflow editing to an allowed role.

Reviewer question:

> Can a user without the allowed role bypass the restriction and edit the workflow?

Counter-evidence / limitation note:

> Test cases may only cover positive scenarios and not negative role-based access attempts.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-016 - business / case-019 / requirement_diff

- Input level: `L2`
- Scenario: permission_policy, application_startup, cms
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001`
- Code locations: `wagtail/contrib/redirects/permissions.py:8-27`

Claim:

> An optional application that imports permissions before app readiness registers a fallback policy that prevents the intended policy from being registered later.

Reviewer question:

> Does the fallback permission policy registered in wagtail/contrib/redirects/permissions.py (EV-HUNK-001) block later registration of intended policies?

Counter-evidence / limitation note:

> The fallback policy may be designed to be overridable. | Later registration might be explicitly supported in the code logic.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-017 - business / case-020 / requirement_diff

- Input level: `L2`
- Scenario: refunds, payment_validation, amount_boundary
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-007`
- Code locations: `packages/modules/payment/src/services/payment-module.ts:936-950`

Claim:

> Reject refund requests with zero or negative amounts

Reviewer question:

> Does the refund rejection logic correctly handle zero and negative amounts in all code paths?

Counter-evidence / limitation note:

> No counter-evidence observed in the provided diffs. | Manual review of EV-HUNK-007 shows explicit checks for amount > 0.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-018 - business / case-021 / requirement_diff

- Input level: `L2`
- Scenario: returns, state_transition, event_integrity
- Focus index: 1
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-007`
- Code locations: `packages/core/core-flows/src/order/workflows/return/create-complete-return.ts:22-29`

Claim:

> RETURN_RECEIVED event is emitted only when receive_now is true, preventing premature downstream processing.

Reviewer question:

> Does the code in EV-HUNK-007 properly gate the RETURN_RECEIVED emission on receive_now being true?

Counter-evidence / limitation note:

> The diff excerpt in EV-HUNK-007 only shows partial logic and may not encompass all event emission paths. | Other integration test diffs (e.g., EV-HUNK-004, EV-HUNK-005) test scenarios where receive_now is false, which could reveal edge cases not captured in EV-HUNK-007.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-019 - maintenance / case-002 / requirement_diff

- Input level: `L2`
- Scenario: cli_help_rendering, custom_object_compatibility
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001, EV-HUNK-002`
- Code locations: `src/click/core.py:3110-3116; tests/test_options.py:1259-1294`

Claim:

> The system shall remove or modify a speculative empty string check that causes an issue, as referenced in issue #3298.

Reviewer question:

> Does the removal of the empty string check in core.py correctly handle edge cases where empty strings might be valid inputs, without introducing regressions?

Counter-evidence / limitation note:

> The diff shows only removal of a check without adding alternative validation, which may silently accept invalid empty strings. | Test additions in EV-HUNK-002 focus on non-empty defaults, lacking explicit empty string test cases.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-020 - maintenance / case-003 / requirement_diff

- Input level: `L2`
- Scenario: lazy_import_refactor, import_performance
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001`
- Code locations: `src/click/_termui_impl.py:17-22`

Claim:

> Implement or fix lazy import of the shutil module so that it is not eagerly loaded until necessary.

Reviewer question:

> Does this change effectively defer shutil import to only when needed, avoiding startup overhead?

Counter-evidence / limitation note:

> No existing or added import of shutil at module level in _termui_impl.py | Lazy import may be within function bodies

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-021 - maintenance / case-004 / requirement_diff

- Input level: `L2`
- Scenario: resource_lifecycle, exception_propagation, new_behavior
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001, EV-HUNK-002, EV-HUNK-003`
- Code locations: `CHANGES.rst:22-29; src/click/core.py:483-497; src/click/core.py:618-643`

Claim:

> Context.close and Context.__exit__ must forward exception information to __exit__ methods of resources registered via Context.with_resource.

Reviewer question:

> Does the implementation correctly forward exception type, value, and traceback to the __exit__ of resources registered via Context.with_resource in both normal and error scenarios?

Counter-evidence / limitation note:

> No direct log or test showing traceback forwarding path | Potential edge case when multiple resources are registered

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-022 - maintenance / case-005 / requirement_diff

- Input level: `L2`
- Scenario: concurrency_bugfix, resource_cleanup
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001`
- Code locations: `src/click/testing.py:99-116`

Claim:

> Fix a race condition in click.testing.StreamMixer finalization occurring in multi-threaded contexts.

Reviewer question:

> Does the new finalization logic in src/click/testing.py ensure exclusive access to shared resources when used concurrently, considering no explicit synchronization is visible in the diff?

Counter-evidence / limitation note:

> The diff does not show any use of threading.Lock or similar synchronization primitives.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-023 - maintenance / case-006 / requirement_diff

- Input level: `L2`
- Scenario: windows_compatibility, shell_completion, newline_encoding
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-002, EV-HUNK-005`
- Code locations: `src/click/shell_completion.py:43-55; tests/test_shell_completion.py:372-391`

Claim:

> Shell completion scripts generated by Click should use Unix (LF) line endings to ensure they work correctly on Windows.

Reviewer question:

> Does the diff ensure that the generated completion scripts contain only LF line endings, and are there any other code paths that might still introduce CRLF on Windows?

Counter-evidence / limitation note:

> The mapping evidence only shows changes in shell_completion.py and tests; no evidence verifies behavior on an actual Windows system. | The diff does not include modifications to any file-writing utilities or wrappers that might affect line endings elsewhere.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-024 - maintenance / case-007 / requirement_diff

- Input level: `L2`
- Scenario: shell_completion_bugfix, multiline_help, protocol_format
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-002`
- Code locations: `src/click/shell_completion.py:423-437`

Claim:

> Fish shell completion shall support multiline help strings by escaping newlines and converting tabs to spaces.

Reviewer question:

> Does the implementation handle edge cases such as help strings with only newlines or consecutive tabs?

Counter-evidence / limitation note:

> Test coverage may not include help strings with only special characters.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-025 - maintenance / case-008 / requirement_diff

- Input level: `L2`
- Scenario: dependency_removal, windows_terminal, compatibility_policy
- Focus index: 1
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-007, EV-HUNK-018, EV-HUNK-019, EV-HUNK-001`
- Code locations: `pyproject.toml:14-19; uv.lock:175-180; uv.lock:218-223`

Claim:

> Remove the colorama dependency from the project, as ANSI escape codes are natively supported in Windows 11 Terminal and cmd.exe.

Reviewer question:

> Has the dependency been completely removed from all build configurations (pyproject.toml, uv.lock) and are all imports and usages of colorama stripped from the codebase?

Counter-evidence / limitation note:

> EV-HUNK-009 shows import of _default_text_stdout from click._compat still present after changes related to colorama removal. | EV-HUNK-012 still imports strip_ansi from click._compat which was previously colorama-based.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-026 - maintenance / case-009 / requirement_diff

- Input level: `L2`
- Scenario: binary_output_bugfix, empty_value, regression_test
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-001, EV-HUNK-003, EV-HUNK-006`
- Code locations: `CHANGES.rst:10-17; src/click/utils.py:287-301; tests/test_utils.py:98-107`

Claim:

> The system must handle empty byte strings in the echo function without raising an exception when newline is enabled (nl=True).

Reviewer question:

> Does the implementation correctly handle empty byte strings in the echo function when nl=True, as evidenced by tests and source changes?

Counter-evidence / limitation note:

> EV-HUNK-001 covers a changelog entry rather than code behavior | EV-HUNK-003 covers a refactor of out parameter type narrowing, not directly testing empty byte strings

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-027 - business / case-006 / diff_only

- Input level: `L1`
- Scenario: channel_privacy, authorization, information_disclosure
- Focus index: 1
- Priority: `P2`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-DIFF-ONLY-INPUT, EV-HUNK-002`
- Code locations: `web/src/stream_create.ts:415-429`

Claim:

> The inferred system evolution maintains backward compatibility, as the diff updates channel creation settings safely.

Reviewer question:

> Does the change in web/src/stream_create.ts altering channel creation settings preserve existing user workflows without breaking client interactions?

Counter-evidence / limitation note:

> No explicit test cases covering regression scenarios for the updated UI behavior. | The diff does not include versioning or feature flags that would allow gradual rollout.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-028 - business / case-015 / diff_only

- Input level: `L1`
- Scenario: authorization_graph, recursive_relation, correctness
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-DIFF-ONLY-INPUT, EV-HUNK-001`
- Code locations: `CHANGELOG.md:14-20`

Claim:

> The change introduces functionality to convert a UUID from its standard string format to a base64url encoded string without padding.

Reviewer question:

> Does the base64url encoding correctly handle all valid UUID formats, including mixed case and different hyphen positions?

Counter-evidence / limitation note:

> The regex ^[A-Za-z0-9_-]{22}$ may reject valid base64url strings that include characters outside of that set, like period or tilde. | The acceptance criteria assume a 22-character output, but base64url encoding of 16 bytes results in exactly 22 characters; any deviation could indicate truncation or incorrect encoding.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-029 - maintenance / case-001 / diff_only

- Input level: `L2`
- Scenario: python3_migration, binary_data_compatibility
- Focus index: 1
- Priority: `P1`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-DIFF-ONLY-INPUT, EV-HUNK-001, EV-HUNK-002, EV-HUNK-003, EV-HUNK-004, EV-HUNK-005, EV-HUNK-006, EV-HUNK-007, EV-HUNK-008`
- Code locations: `SensReader/python/SensorData.py:1-3; SensReader/python/SensorData.py:15-29; SensReader/python/SensorData.py:34-40`

Claim:

> The change updates string literals and byte-string joins to be compatible with Python 3, where 'c' format returns bytes and print is a function.

Reviewer question:

> Does the change fully ensure Python 3 compatibility for all affected string formatting and printing operations, and are there any remaining instances that could cause runtime errors?

Counter-evidence / limitation note:

> EV-HUNK-001: removal of blank line may be cosmetic with no functional impact | EV-HUNK-002, EV-HUNK-003: changes focus on error handling, not string formatting

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |

### FQ-030 - business / case-003 / requirement_diff

- Input level: `L1`
- Scenario: promotion_rules, checkout_pricing, api_validation
- Focus index: 2
- Priority: `P0`
- Security: `not_applicable`
- Review status: `not_assessable`
- Evidence IDs: `EV-REQ-INPUT, EV-HUNK-005`
- Code locations: `saleor/graphql/discount/tests/test_validators.py:63-588`

Claim:

> Catalogue-level and checkout/order-level rule types are not mixed within the same promotion evaluation context

Reviewer question:

> Are there any code paths where the segregation of rule types (catalogue vs. checkout/order) can be bypassed or where a mixed configuration might inadvertently be accepted?

Counter-evidence / limitation note:

> Validation logic may still be under test; check for edge-case bypasses.

| owner_grounding | owner_relevance | owner_specificity | owner_actionability | owner_notes |
|---|---|---|---|---|
|  |  |  |  |  |
