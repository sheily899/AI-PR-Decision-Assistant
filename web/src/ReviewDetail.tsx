import { useEffect, useState } from "react";

export type TaskStatus = "waiting_input" | "running" | "complete" | "conservative_degradation" | "failed";
interface ClaimView { value: string; confidence: number; basis: string; evidenceIds: string[]; }
interface EvidenceView { evidenceId: string; filePath: string; lineStart: number; lineEnd: number; source: string; excerpt: string | null; }
interface FocusView { focusId: string; statement: string; confidence: number; basis: string; evidenceIds: string[]; reviewerQuestion: string; counterEvidence: string[]; reviewStatus: string; attentionPriority: string; securitySeverity: string; }
interface TraceView { sequence: number; action: string | null; toolName: string | null; reason: string | null; schemaValid: boolean; repairRetry: boolean; policyResult: string; toolResultSummary: string | null; }
interface CodeDerivedConstraintView { constraintId: string; statement: string; confidence: number; evidenceIds: string[]; rationale: string; }
export interface Detail { reviewId: string; status: TaskStatus; inputLevel: string; limitations: string[]; briefAvailable: boolean; events: Array<{ sequence: number; status: string; phase: string; message: string }>; requirements: Array<{ requirementId: string; statement: string; confidence: number; basis: string; acceptanceCriteria: string[] }>; mapping: { claims: ClaimView[]; evidence: EvidenceView[]; coverageStatus: string | null; omittedFiles: string[] }; focus: FocusView[]; codeDerivedConstraints: CodeDerivedConstraintView[]; trace: TraceView[]; }

const PHASE_LABELS: Record<string, string> = { queued: "已创建", requirement_interpretation: "理解需求", change_mapping: "定位代码", risk_synthesis: "整理审阅重点", code_semantic_reconciliation: "补充代码语义", complete: "已生成结果", degraded: "受限完成", failed: "分析不可用", context_resolution: "等待补充输入" };

export function ReviewDetail({ reviewId, onBack, replayDetail }: { reviewId: string; onBack: () => void; replayDetail?: Detail }) {
  const [detail, setDetail] = useState<Detail | null>(replayDetail ?? null);
  const [error, setError] = useState<string | null>(null);
  const [selectedEvidence, setSelectedEvidence] = useState<EvidenceView | null>(null);
  useEffect(() => {
    if (replayDetail || (detail && detail.status !== "running")) return;
    let active = true;
    async function load() { try { const response = await fetch(`/api/reviews/${reviewId}/detail`); if (!response.ok) throw new Error("无法打开这项审阅任务。"); const value = await response.json() as Detail; if (active) { setDetail(value); setError(null); } } catch (reason) { if (active) setError(reason instanceof Error ? reason.message : "无法连接本地服务。"); } }
    void load(); const timer = window.setInterval(() => { void load(); }, 1000); return () => { active = false; window.clearInterval(timer); };
  }, [reviewId, detail?.status, replayDetail]);
  if (error) return <main className="detail-shell"><button className="back-link" onClick={onBack}>返回</button><div className="empty-detail"><h1>暂时无法打开审阅</h1><p>{error}</p></div></main>;
  if (!detail) return <main className="detail-shell"><div className="loading-detail">正在加载审阅结果…</div></main>;
  const isTerminal = detail.status !== "running";
  const constraints = detail.codeDerivedConstraints ?? [];
  return <main className="detail-shell">
    <header className="detail-header"><div><button className="back-link" onClick={onBack}>返回{replayDetail ? "案例列表" : "新建审阅"}</button><p className="eyebrow">{replayDetail ? "示例结果" : "审阅结果"}</p><h1>{isTerminal ? "审阅结果" : "正在分析"}</h1><p className="lede">{statusCopy(detail.status)}</p></div><div className="detail-actions">{detail.briefAvailable && !replayDetail ? <a className="download-button" href={`/api/reviews/${reviewId}/brief`}>下载报告</a> : null}<span className={`task-status status-${detail.status}`}>{taskStatusLabel(detail.status)}</span></div></header>
    {!replayDetail ? <section className="timeline-panel" aria-label="分析进度"><p className="eyebrow">处理进度</p><ol className="phase-timeline">{detail.events.map((event) => <li key={event.sequence}><span className={event.status === "running" ? "timeline-dot active" : "timeline-dot"} /><div><strong>{PHASE_LABELS[event.phase] ?? event.phase}</strong><p>{event.message}</p></div></li>)}</ol></section> : null}
    {detail.status === "running" ? <section className="progress-panel"><div><h2>正在处理</h2><p>系统正在整理需求、定位变更并生成审阅问题。你可以留在此页面等待结果。</p></div></section> : null}
    {detail.status === "waiting_input" || detail.status === "failed" || detail.status === "conservative_degradation" ? <Limitations limitations={detail.limitations} status={detail.status} /> : null}
    {detail.requirements.length > 0 ? <section className="result-section"><SectionHeading title="需求理解" detail="本次变更需要满足的行为与验收条件。" /><div className="requirement-grid">{detail.requirements.map((item) => <article className="requirement-card" key={item.requirementId}><div className="card-meta"><Basis basis={item.basis} /></div><h3>{item.statement}</h3>{item.acceptanceCriteria.map((criterion) => <p key={criterion}>{criterion}</p>)}</article>)}</div></section> : null}
    {detail.mapping.claims.length > 0 ? <section className="result-section"><SectionHeading title="相关代码" detail="与本次需求有关的变更位置。" /><div className="mapping-grid"><div>{detail.mapping.claims.map((claim) => <article className="mapping-claim" key={claim.value}><p>{claim.value}</p><EvidenceLinks ids={claim.evidenceIds} evidence={detail.mapping.evidence} onSelect={setSelectedEvidence} /></article>)}</div><aside className="mapping-summary"><span>已定位证据</span><strong>{detail.mapping.evidence.length}</strong></aside></div></section> : null}
    {constraints.length > 0 ? <section className="result-section"><SectionHeading title="代码行为提示" detail="从本次改动中推断出的行为提示，供人工判断。" /><div className="constraint-stack">{constraints.map((item) => <article className="constraint-card" key={item.constraintId}><h3>{item.statement}</h3><p>{item.rationale}</p><EvidenceLinks ids={item.evidenceIds} evidence={detail.mapping.evidence} onSelect={setSelectedEvidence} /></article>)}</div></section> : null}
    {detail.focus.length > 0 ? <section className="result-section"><SectionHeading title="建议重点确认" detail="这些问题需要 Reviewer 核实，不代表已确认存在缺陷。" /><div className="focus-stack">{detail.focus.map((item) => <article className="focus-card" key={item.focusId}><div className="focus-topline"><span className={`priority priority-${item.attentionPriority}`}>{item.attentionPriority}</span>{item.securitySeverity !== "not_applicable" ? <span className="security-label">安全风险：{securitySeverityLabel(item.securitySeverity)}</span> : null}</div><h3>{item.statement}</h3><p className="review-question">{item.reviewerQuestion}</p><EvidenceLinks ids={item.evidenceIds} evidence={detail.mapping.evidence} onSelect={setSelectedEvidence} />{item.counterEvidence.length ? <p className="counter-evidence"><strong>需要留意：</strong>{item.counterEvidence.join("；")}</p> : null}</article>)}</div></section> : null}
    {selectedEvidence ? <EvidenceDrawer evidence={selectedEvidence} onClose={() => setSelectedEvidence(null)} /> : null}
  </main>;
}

function SectionHeading({ title, detail }: { title: string; detail: string }) { return <div className="result-heading"><div><h2>{title}</h2><p>{detail}</p></div></div>; }
function Basis({ basis }: { basis: string }) { return <span className={`basis basis-${basis}`}>{basis === "explicit" ? "来自需求" : basis === "inferred" ? "根据上下文推断" : "来自代码上下文"}</span>; }
function EvidenceLinks({ ids, evidence, onSelect }: { ids: string[]; evidence: EvidenceView[]; onSelect: (item: EvidenceView) => void }) { const byId = new Map(evidence.map((item) => [item.evidenceId, item])); return <div className="evidence-links">{ids.map((id) => { const item = byId.get(id); return item ? <button key={id} type="button" onClick={() => onSelect(item)}>{item.filePath}:{item.lineStart}–{item.lineEnd}</button> : null; })}</div>; }
function Limitations({ limitations, status }: { limitations: string[]; status: TaskStatus }) { return <section className="limitation-panel" aria-label="分析限制"><h2>{status === "waiting_input" ? "还需要补充信息" : status === "failed" ? "分析未完成" : "结果存在限制"}</h2>{limitations.length ? <ul>{limitations.map((item) => <li key={item}>{item}</li>)}</ul> : <p>没有记录额外说明。</p>}</section>; }
function EvidenceDrawer({ evidence, onClose }: { evidence: EvidenceView; onClose: () => void }) { return <aside className="evidence-drawer" role="dialog" aria-modal="true" aria-label="代码片段"><div className="drawer-header"><div><p className="eyebrow">代码位置</p><h2>{evidence.filePath}:{evidence.lineStart}–{evidence.lineEnd}</h2></div><button onClick={onClose} aria-label="关闭代码片段">×</button></div>{evidence.excerpt ? <pre>{evidence.excerpt}</pre> : <p className="drawer-empty">这条证据来自只读仓库上下文，未提供可展示的 Diff 片段。</p>}</aside>; }
function statusCopy(status: TaskStatus) { if (status === "complete") return "分析完成。以下内容用于帮助你更快开始审阅。"; if (status === "conservative_degradation") return "分析完成，但部分结论因信息不足而受到限制。"; if (status === "waiting_input") return "补充必要信息后即可继续分析。"; if (status === "failed") return "本地服务未能完成本次分析，输入仍保留在本地。"; return "正在整理本次变更的关键上下文。"; }
function taskStatusLabel(status: TaskStatus) { return { waiting_input: "等待补充", running: "分析中", complete: "已完成", conservative_degradation: "受限完成", failed: "未完成" }[status]; }
function securitySeverityLabel(value: string) { return { low: "低", medium: "中", high: "高" }[value] ?? value; }
