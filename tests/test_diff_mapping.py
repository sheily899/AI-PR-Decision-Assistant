import hashlib

import pytest

from pr_decision.agents.change_mapper import ChangeMapper
from pr_decision.diff_parser import DiffParseError, parse_unified_diff
from pr_decision.diff_selector import select_hunks
from pr_decision.model_provider import FakeProvider
from pr_decision.models import Claim, RequirementSet

PATCH = """diff --git a/src/payments.py b/src/payments.py
--- a/src/payments.py
+++ b/src/payments.py
@@ -10,2 +10,3 @@ def refund():
 def refund():
+    check_permission()
     send_money()
diff --git a/docs/readme.md b/docs/readme.md
--- a/docs/readme.md
+++ b/docs/readme.md
@@ -1,2 +1,10 @@
 # Guide
+This deliberately long documentation paragraph consumes the remaining deterministic selection budget.
+Another long documentation line describes unrelated formatting and usage details for readers.
+A third unrelated documentation line ensures this hunk is omitted rather than silently discarded.
"""


def requirement_set(*, basis: str = "explicit") -> RequirementSet:
    return RequirementSet(
        claims=[
            Claim(
                value="Refunds require a permission check.",
                confidence=1.0,
                basis=basis,
                evidence_ids=["REQ-001"],
            )
        ]
    )


def mapping_action(*, coverage_status: str = "covered", basis: str = "tool_observed") -> dict:
    return {
        "action": "final",
        "result": {
            "coverage_status": coverage_status,
            "claims": [
                {
                    "value": "The selected refund hunk adds a permission check.",
                    "confidence": 0.9,
                    "basis": basis,
                    "evidence_ids": ["REQ-001", "EV-HUNK-001"],
                }
            ],
        },
        "reason": "The selected hunk is sufficient for a basic mapping.",
    }


def mapping_provider(*, coverage_status: str = "covered") -> FakeProvider:
    return FakeProvider([mapping_action(coverage_status=coverage_status)])


def test_l1_mapping_has_retraceable_evidence_and_records_omitted_files() -> None:
    result = ChangeMapper(provider=mapping_provider()).run(
        requirements=requirement_set(),
        patch=PATCH,
        input_level="L1",
        max_tokens=60,
    )

    assert result.status == "completed"
    assert result.mapping is not None
    assert result.mapping.coverage_status == "covered"
    assert result.mapping.omitted_files == ["docs/readme.md"]
    evidence = result.mapping.evidence[0]
    assert evidence.file_path == "src/payments.py"
    assert evidence.line_start == 10
    assert evidence.line_end == 12
    selected_excerpt = """@@ -10,2 +10,3 @@ def refund():
 def refund():
+    check_permission()
     send_money()"""
    assert selected_excerpt in PATCH
    assert evidence.excerpt_hash == "sha256:" + hashlib.sha256(
        selected_excerpt.encode("utf-8")
    ).hexdigest()


def test_l2_requirement_receives_a_mapping() -> None:
    result = ChangeMapper(provider=mapping_provider()).run(
        requirements=requirement_set(basis="inferred"),
        patch=PATCH,
        input_level="L2",
        max_tokens=60,
    )

    assert result.status == "completed"
    assert result.mapping is not None
    assert result.mapping.claims[0].basis == "tool_observed"


def test_l3_mapping_uses_not_assessable() -> None:
    result = ChangeMapper(
        provider=mapping_provider(coverage_status="not_assessable")
    ).run(
        requirements=requirement_set(),
        patch=PATCH,
        input_level="L3",
        max_tokens=60,
    )

    assert result.mapping is not None
    assert result.mapping.coverage_status == "not_assessable"


def test_change_mapper_repairs_basis_and_coverage_field_mixup_once() -> None:
    result = ChangeMapper(
        provider=FakeProvider(
            [mapping_action(basis="not_assessable"), mapping_action()]
        )
    ).run(
        requirements=requirement_set(),
        patch=PATCH,
        input_level="L1",
        max_tokens=60,
    )

    assert result.status == "completed"
    assert result.mapping is not None
    assert result.mapping.claims[0].basis == "tool_observed"
    assert result.trace[0].failure_category == "final_output_schema"
    assert "basis" in result.trace[0].validation_error
    assert result.metrics.repair_retries == 1


def test_hunk_selection_is_deterministic_for_the_same_input() -> None:
    hunks = parse_unified_diff(PATCH)

    first = select_hunks(hunks, requirement_set(), max_tokens=60)
    second = select_hunks(hunks, requirement_set(), max_tokens=60)

    assert first == second
    assert [hunk.file_path for hunk in first.selected_hunks] == ["src/payments.py"]


def test_hunk_selection_prefers_behavioral_evidence_over_changelog_overlap() -> None:
    patch = """diff --git a/CHANGELOG.md b/CHANGELOG.md
--- a/CHANGELOG.md
+++ b/CHANGELOG.md
@@ -1,2 +1,3 @@
 # Changelog
+Promotion rules now support checkout order predicate reward type discount semantics and mixed catalogue checkout rule validation.
diff --git a/src/promotions.py b/src/promotions.py
--- a/src/promotions.py
+++ b/src/promotions.py
@@ -10,2 +10,5 @@ def clean_predicates(promotion_type, catalogue_predicate, order_predicate):
 def clean_predicates(promotion_type, catalogue_predicate, order_predicate):
+    if promotion_type == "ORDER" and catalogue_predicate:
+        raise ValidationError("catalogue predicate is invalid for order promotions")
     return True
diff --git a/tests/test_promotions.py b/tests/test_promotions.py
--- a/tests/test_promotions.py
+++ b/tests/test_promotions.py
@@ -1,2 +1,5 @@
 def test_mixed_predicates_are_rejected():
+    with pytest.raises(ValidationError):
+        clean_predicates("ORDER", catalogue_predicate={"sku": "A"}, order_predicate={})
     assert True
"""
    requirements = RequirementSet(
        claims=[
            Claim(
                value="Catalogue and checkout/order promotion rule types must not be mixed.",
                confidence=1.0,
                basis="explicit",
                evidence_ids=["REQ-001"],
            )
        ]
    )

    selection = select_hunks(parse_unified_diff(patch), requirements, max_tokens=140)

    assert [hunk.file_path for hunk in selection.selected_hunks] == [
        "src/promotions.py",
        "tests/test_promotions.py",
    ]
    assert selection.omitted_files == ["CHANGELOG.md"]


def test_change_mapper_context_labels_selected_hunk_evidence_kind() -> None:
    patch = """diff --git a/CHANGELOG.md b/CHANGELOG.md
--- a/CHANGELOG.md
+++ b/CHANGELOG.md
@@ -1,2 +1,3 @@
 # Changelog
+Refund balances now account for refunded value.
diff --git a/src/refunds.py b/src/refunds.py
--- a/src/refunds.py
+++ b/src/refunds.py
@@ -10,2 +10,4 @@ def total_balance(charged, refunded):
 def total_balance(charged, refunded):
+    if refunded:
+        return charged - refunded
     return charged
diff --git a/tests/test_refunds.py b/tests/test_refunds.py
--- a/tests/test_refunds.py
+++ b/tests/test_refunds.py
@@ -1,2 +1,4 @@
 def test_refunded_value_is_not_charged():
+    assert total_balance(100, 30) == 70
     assert True
"""
    provider = mapping_provider()

    ChangeMapper(provider=provider).run(
        requirements=requirement_set(),
        patch=patch,
        input_level="L1",
        max_tokens=220,
    )

    selected_hunks = provider.contexts[0][0]["content"]["selected_hunks"]
    evidence_kinds = {item["file_path"]: item["evidence_kind"] for item in selected_hunks}
    assert evidence_kinds["CHANGELOG.md"] == "weak_context"
    assert evidence_kinds["src/refunds.py"] == "implementation"
    assert evidence_kinds["tests/test_refunds.py"] == "test"


def test_parser_rejects_a_traversal_target_path() -> None:
    malicious_patch = """diff --git a/a.py b/../../secret.py
--- a/a.py
+++ b/../../secret.py
@@ -1 +1 @@
-old
+new
"""

    with pytest.raises(DiffParseError, match="safe relative path"):
        parse_unified_diff(malicious_patch)


def test_parser_accepts_a_standard_deleted_file_hunk() -> None:
    deleted_file_patch = """diff --git a/src/obsolete.py b/src/obsolete.py
deleted file mode 100644
--- a/src/obsolete.py
+++ /dev/null
@@ -1,2 +0,0 @@
-legacy_one()
-legacy_two()
"""

    hunks = parse_unified_diff(deleted_file_patch)

    assert hunks[0].file_path == "src/obsolete.py"
    assert hunks[0].new_start == 0
    assert hunks[0].new_count == 0
