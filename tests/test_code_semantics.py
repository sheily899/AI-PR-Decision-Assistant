import json
from pathlib import Path

import pytest

from pr_decision.agents.change_mapper import ChangeMapper
from pr_decision.agents.code_semantics import CodeSemanticReconciler
from pr_decision.model_provider import FakeProvider
from pr_decision.models import Claim, RequirementSet

PATCH = """diff --git a/service.py b/service.py
--- a/service.py
+++ b/service.py
@@ -10,2 +10,3 @@ def emit(value):
 def emit(value):
+    return value.encode("utf-8")
     return value
diff --git a/docs/guide.md b/docs/guide.md
--- a/docs/guide.md
+++ b/docs/guide.md
@@ -1,1 +1,2 @@
 # Guide
+This unrelated documentation hunk must not reach the semantic reconciler.
"""


def _requirements() -> RequirementSet:
    return RequirementSet(
        claims=[
            Claim(
                value="Port the helper to Python 3.",
                confidence=0.8,
                basis="inferred",
                evidence_ids=["EV-REQ-INPUT"],
            )
        ]
    )


def _mapping_action() -> dict:
    return {
        "action": "final",
        "reason": "The changed helper is mapped to the selected code.",
        "result": {
            "coverage_status": "covered",
            "claims": [
                {
                    "value": "emit now encodes the returned value as UTF-8 bytes.",
                    "confidence": 0.9,
                    "basis": "inferred",
                    "evidence_ids": ["EV-REQ-INPUT", "EV-HUNK-001"],
                }
            ],
        },
    }


def _constraint_action() -> dict:
    return {
        "action": "final",
        "reason": "The selected hunk directly establishes the return-value constraint.",
        "result": {
            "constraints": [
                {
                    "constraint_id": "CDC-001",
                    "statement": {
                        "value": "The updated helper returns UTF-8 encoded bytes rather than text.",
                        "confidence": 0.88,
                        "basis": "inferred",
                        "evidence_ids": ["EV-HUNK-001"],
                    },
                    "rationale": "The changed line calls encode(\"utf-8\") before returning the value.",
                }
            ]
        },
    }


def test_reconciler_uses_only_claimed_diff_hunks_and_preserves_code_provenance() -> None:
    mapping = ChangeMapper(provider=FakeProvider([_mapping_action()])).run(
        requirements=_requirements(),
        patch=PATCH,
        input_level="L2",
        max_tokens=100,
    ).mapping
    assert mapping is not None
    provider = FakeProvider([_constraint_action()])

    result = CodeSemanticReconciler(provider=provider).run(mapping=mapping, patch=PATCH)

    assert result.status == "completed"
    assert result.constraints[0].statement.evidence_ids == ["EV-HUNK-001"]
    assert result.constraints[0].statement.basis == "inferred"
    context = provider.contexts[0][0]["content"]
    assert [hunk["evidence_id"] for hunk in context["claimed_diff_hunks"]] == ["EV-HUNK-001"]
    assert "unrelated documentation" not in context["claimed_diff_hunks"][0]["excerpt"]


def test_reconciler_rejects_a_requirement_source_as_code_constraint_evidence() -> None:
    mapping = ChangeMapper(provider=FakeProvider([_mapping_action()])).run(
        requirements=_requirements(),
        patch=PATCH,
        input_level="L2",
        max_tokens=100,
    ).mapping
    assert mapping is not None
    invalid = _constraint_action()
    invalid["result"]["constraints"][0]["statement"]["evidence_ids"] = ["EV-REQ-INPUT"]
    result = CodeSemanticReconciler(
        provider=FakeProvider([invalid, _constraint_action()])
    ).run(mapping=mapping, patch=PATCH)

    assert result.status == "completed"
    assert result.constraints[0].statement.evidence_ids == ["EV-HUNK-001"]
    assert result.metrics.repair_retries == 1
    assert result.trace[0].failure_category == "final_output_contract"


def test_reconciler_prompt_shows_the_exact_nested_output_contract() -> None:
    mapping = ChangeMapper(provider=FakeProvider([_mapping_action()])).run(
        requirements=_requirements(),
        patch=PATCH,
        input_level="L2",
        max_tokens=100,
    ).mapping
    assert mapping is not None
    provider = FakeProvider([_constraint_action()])

    CodeSemanticReconciler(provider=provider).run(mapping=mapping, patch=PATCH)

    prompt = provider.contexts[0][0]["content"]["system_prompt"]
    assert '"constraint_id": "CDC-001"' in prompt
    assert '"statement": {' in prompt
    assert '"rationale":' in prompt
    assert '"constraints": []' in prompt
    assert 'Do not use `id`, `description`, or a top-level `evidence_ids`' in prompt


def test_cli_requires_explicit_consent_before_loading_the_remote_provider(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from pr_decision import cli

    case_path = tmp_path / "case.json"
    case_path.write_text(json.dumps({"input": {"patch": PATCH}}), encoding="utf-8")
    mapping_path = tmp_path / "mapping.json"
    mapping = ChangeMapper(provider=FakeProvider([_mapping_action()])).run(
        requirements=_requirements(), patch=PATCH, input_level="L2", max_tokens=100
    ).mapping
    assert mapping is not None
    mapping_path.write_text(mapping.model_dump_json(), encoding="utf-8")
    monkeypatch.setattr(
        cli,
        "DeepSeekProvider",
        lambda **_: pytest.fail("provider must not be created without consent"),
    )

    with pytest.raises(SystemExit):
        cli.main(
            [
                "reconcile-code-semantics",
                "--case",
                str(case_path),
                "--mapping",
                str(mapping_path),
                "--output",
                str(tmp_path / "output"),
            ]
        )
    assert "--remote-consent" in capsys.readouterr().err
