from pr_decision.models import CodeDerivedConstraint, MappingResult, RiskAssessment


def render_risk_brief(
    risk: RiskAssessment,
    mapping: MappingResult,
    code_derived_constraints: list[CodeDerivedConstraint] | None = None,
) -> str:
    """Render validated data only; no model or reviewed-repository execution occurs."""
    evidence = {item.evidence_id: item for item in mapping.evidence}
    lines = ["## 优先审阅问题"]
    if not risk.top_review_focus:
        lines.append("没有关注点同时通过置信度与反证检查。")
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
                f"证据：{', '.join(locations)}",
                f"审阅者问题：{item.reviewer_question}",
                f"反证：{'; '.join(item.counter_evidence)}",
                f"审阅状态：{_review_status_label(item.review_status)}",
                f"安全等级：{_security_severity_label(item.security_severity)}",
            ]
        )
    if risk.limitations:
        lines.append("## 限制说明")
        lines.extend(
            f"- {item.claim.value} ({item.reason})" for item in risk.limitations
        )
    if code_derived_constraints:
        lines.append("## 代码派生约束（实验性）")
        for item in code_derived_constraints:
            locations = [
                f"{evidence[evidence_id].file_path}:{evidence[evidence_id].line_start}-{evidence[evidence_id].line_end}"
                for evidence_id in item.statement.evidence_ids
                if evidence_id in evidence
            ]
            lines.extend([f"### {item.constraint_id}", item.statement.value, f"证据：{', '.join(locations)}", f"依据：{item.rationale}"])
    return "\n".join(lines) + "\n"


def _review_status_label(value: str) -> str:
    return {"passed": "通过", "not_applicable": "不适用", "needs_review": "待核实"}.get(value, value)


def _security_severity_label(value: str) -> str:
    return {"low": "低", "medium": "中", "high": "高", "not_applicable": "不适用"}.get(value, value)
