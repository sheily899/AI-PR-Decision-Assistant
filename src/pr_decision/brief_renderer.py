"""Deterministic, Reviewer-facing rendering for validated Session artifacts."""

from pr_decision.models import MappingResult, RequirementSet, RiskAssessment


def render_risk_brief(
    requirements: RequirementSet,
    mapping: MappingResult,
    risk: RiskAssessment,
) -> str:
    """Render a concise Chinese Brief without exposing internal gate state."""
    evidence = {item.evidence_id: item for item in mapping.evidence}
    lines = ["# 审阅决策简报", "", "## 需求理解"]
    points = requirements.points or []
    if points:
        for point in points:
            lines.append(f"- {point.statement.value}")
            for criterion in point.acceptance_criteria:
                lines.append(
                    f"  - 验收条件：前提：{criterion.given}；当：{criterion.when}；则：{criterion.then}。"
                )
    else:
        lines.extend(f"- {claim.value}" for claim in requirements.claims)

    lines.extend(["", "## 相关代码"])
    for claim in mapping.claims:
        locations = _locations(claim.evidence_ids, evidence)
        lines.append(f"- {claim.value}")
        if locations:
            lines.append(f"  - 依据：{', '.join(locations)}")

    lines.extend(["", "## 建议重点确认"])
    if not risk.top_review_focus:
        lines.append("当前没有足够证据形成建议重点确认项。")
    for item in risk.top_review_focus:
        lines.extend(
            [
                f"### 优先级：{item.attention_priority}",
                item.claim.value,
                f"- 请确认：{item.reviewer_question}",
                f"- 需确认的反向证据：{'；'.join(item.counter_evidence)}",
            ]
        )
        locations = _locations(item.claim.evidence_ids, evidence)
        if locations:
            lines.append(f"- 代码依据：{', '.join(locations)}")
        if item.security_severity != "not_applicable":
            lines.append(f"- 条件性安全严重度：{_security_severity_label(item.security_severity)}")

    if risk.limitations:
        lines.extend(["", "## 限制说明"])
        for item in risk.limitations:
            lines.append(f"- {item.claim.value}：{_limitation_label(item.reason)}")

    return "\n".join(lines) + "\n"


def _locations(evidence_ids: list[str], evidence: dict) -> list[str]:
    return [
        f"{item.file_path}:{item.line_start}-{item.line_end}"
        for evidence_id in evidence_ids
        if (item := evidence.get(evidence_id)) is not None
    ]


def _limitation_label(reason: str) -> str:
    return {
        "confidence_below_0.60": "置信度不足，未列入建议重点确认。",
        "counter_evidence_failed": "已有反向证据，未列入建议重点确认。",
    }[reason]


def _security_severity_label(value: str) -> str:
    return {"low": "低", "medium": "中", "high": "高"}[value]
