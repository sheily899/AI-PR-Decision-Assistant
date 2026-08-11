from pr_decision.models import CodeDerivedConstraint, MappingResult, RiskAssessment


def render_risk_brief(
    risk: RiskAssessment,
    mapping: MappingResult,
    code_derived_constraints: list[CodeDerivedConstraint] | None = None,
) -> str:
    """Render validated data only; no model or reviewed-repository execution occurs."""
    evidence = {item.evidence_id: item for item in mapping.evidence}
    lines = ["## Top Review Focus"]
    if not risk.top_review_focus:
        lines.append("No focus met the confidence and falsification gates.")
    for item in risk.top_review_focus:
        locations = [
            f"{evidence[evidence_id].file_path}:{evidence[evidence_id].line_start}-{evidence[evidence_id].line_end}"
            for evidence_id in item.claim.evidence_ids
            if evidence_id in evidence
        ]
        lines.extend(
            [
                f"### {item.focus_id} · {item.attention_priority}",
                item.claim.value,
                f"Evidence: {', '.join(locations)}",
                f"Reviewer question: {item.reviewer_question}",
                f"Counter-evidence: {'; '.join(item.counter_evidence)}",
                f"Review status: {item.review_status}",
                f"Security severity: {item.security_severity}",
            ]
        )
    if risk.limitations:
        lines.append("## Limitations")
        lines.extend(
            f"- {item.claim.value} ({item.reason})" for item in risk.limitations
        )
    if code_derived_constraints:
        lines.append("## Code-derived Constraints (Experimental)")
        for item in code_derived_constraints:
            locations = [
                f"{evidence[evidence_id].file_path}:{evidence[evidence_id].line_start}-{evidence[evidence_id].line_end}"
                for evidence_id in item.statement.evidence_ids
                if evidence_id in evidence
            ]
            lines.extend([f"### {item.constraint_id}", item.statement.value, f"Evidence: {', '.join(locations)}", f"Rationale: {item.rationale}"])
    return "\n".join(lines) + "\n"
