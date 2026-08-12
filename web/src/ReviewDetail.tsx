import { useEffect, useState } from "react";

export type TaskStatus = "waiting_input" | "running" | "complete" | "conservative_degradation" | "failed";

interface ClaimView { value: string; confidence: number; basis: string; evidenceIds: string[]; }
interface EvidenceView { evidenceId: string; filePath: string; lineStart: number; lineEnd: number; source: string; excerpt: string | null; }
interface FocusView { focusId: string; statement: string; confidence: number; basis: string; evidenceIds: string[]; reviewerQuestion: string; counterEvidence: string[]; reviewStatus: string; attentionPriority: string; securitySeverity: string; }
interface TraceView { sequence: number; action: string | null; toolName: string | null; reason: string | null; schemaValid: boolean; repairRetry: boolean; policyResult: string; toolResultSummary: string | null; }
interface CodeDerivedConstraintView { constraintId: string; statement: string; confidence: number; evidenceIds: string[]; rationale: string; }
export interface Detail { reviewId: string; status: TaskStatus; inputLevel: string; limitations: string[]; briefAvailable: boolean; events: Array<{ sequence: number; status: string; phase: string; message: string }>; requirements: Array<{ requirementId: string; statement: string; confidence: number; basis: string; acceptanceCriteria: string[] }>; mapping: { claims: ClaimView[]; evidence: EvidenceView[]; coverageStatus: string | null; omittedFiles: string[] }; focus: FocusView[]; codeDerivedConstraints: CodeDerivedConstraintView[]; trace: TraceView[]; }

const PHASE_LABELS: Record<string, string> = {
  queued: "Queued", requirement_interpretation: "Requirement understanding", change_mapping: "Change mapping", risk_synthesis: "Risk synthesis", code_semantic_reconciliation: "Code semantics", complete: "Decision brief", degraded: "Conservative stop", failed: "Analysis unavailable", context_resolution: "Input required",
};

export function ReviewDetail({ reviewId, onBack, replayDetail }: { reviewId: string; onBack: () => void; replayDetail?: Detail }) {
  const [detail, setDetail] = useState<Detail | null>(replayDetail ?? null);
  const [error, setError] = useState<string | null>(null);
  const [selectedEvidence, setSelectedEvidence] = useState<EvidenceView | null>(null);

  useEffect(() => {
    if (replayDetail) return;
    if (detail && detail.status !== "running") return;
    let active = true;
    async function load() {
      try {
        const response = await fetch(`/api/reviews/${reviewId}/detail`);
        if (!response.ok) throw new Error("This local Review task could not be opened.");
        const value = await response.json() as Detail;
        if (active) { setDetail(value); setError(null); }
      } catch (reason) { if (active) setError(reason instanceof Error ? reason.message : "The local API could not be reached."); }
    }
    void load();
    const timer = window.setInterval(() => { void load(); }, 1000);
    return () => { active = false; window.clearInterval(timer); };
  }, [reviewId, detail?.status, replayDetail]);

  if (error) return <main className="detail-shell"><button className="back-link" onClick={onBack}>← New review</button><div className="empty-detail"><h1>Review unavailable</h1><p>{error}</p></div></main>;
  if (!detail) return <main className="detail-shell"><p className="eyebrow">LOCAL REVIEW</p><div className="loading-detail"><span className="status-dot pending" /> Loading the local task…</div></main>;

  const codeDerivedConstraints = detail.codeDerivedConstraints ?? [];
  const isTerminal = detail.status !== "running";
  return <main className="detail-shell">
    <header className="detail-header">
      <div><button className="back-link" onClick={onBack}>← {replayDetail ? "Replay catalogue" : "New review"}</button><p className="eyebrow">{replayDetail ? "PUBLIC REPLAY" : "LOCAL REVIEW"} · {detail.inputLevel}</p><h1>{isTerminal ? "Review decision brief" : "Analysis in progress"}</h1><p className="lede">{statusCopy(detail.status)} This workbench shows validated artifacts, not raw model JSON.</p></div>
      <div className="detail-actions">{detail.briefAvailable && !replayDetail ? <a className="download-button" href={`/api/reviews/${reviewId}/brief`}>Download Brief ↓</a> : null}<span className={`task-status status-${detail.status}`}>{detail.status.replace("_", " ")}</span></div>
    </header>

    <section className="timeline-panel" aria-label="Analysis progress"><p className="eyebrow">ANALYSIS CHAIN</p><ol className="phase-timeline">{detail.events.map((event) => <li key={event.sequence}><span className={event.status === "running" ? "timeline-dot active" : "timeline-dot"} /><div><strong>{PHASE_LABELS[event.phase] ?? event.phase}</strong><p>{event.message}</p></div></li>)}</ol></section>

    {detail.status === "running" ? <section className="progress-panel"><span className="status-dot pending" /><div><h2>Working locally</h2><p>The page checks the task status while the three-stage analysis produces auditable artifacts. You can keep this tab open.</p></div></section> : null}
    {detail.status === "waiting_input" || detail.status === "failed" || detail.status === "conservative_degradation" ? <Limitations limitations={detail.limitations} status={detail.status} /> : null}

    {detail.requirements.length > 0 ? <section className="result-section"><SectionHeading index="01" title="Requirement understanding" detail="Requirements are separated by source basis and acceptance conditions." /><div className="requirement-grid">{detail.requirements.map((item) => <article className="requirement-card" key={item.requirementId}><div className="card-meta"><span>{item.requirementId}</span><Basis basis={item.basis} /><span>{Math.round(item.confidence * 100)}% confidence</span></div><h3>{item.statement}</h3>{item.acceptanceCriteria.map((criterion) => <p key={criterion}>{criterion}</p>)}</article>)}</div></section> : null}

    {detail.mapping.claims.length > 0 ? <section className="result-section"><SectionHeading index="02" title="Change mapping" detail={detail.mapping.coverageStatus ? `Coverage status: ${detail.mapping.coverageStatus}.` : ""} /><div className="mapping-grid"><div>{detail.mapping.claims.map((claim) => <article className="mapping-claim" key={claim.value}><Basis basis={claim.basis} /><p>{claim.value}</p><EvidenceLinks ids={claim.evidenceIds} evidence={detail.mapping.evidence} onSelect={setSelectedEvidence} /></article>)}</div><aside className="mapping-summary"><span>Evidence locations</span><strong>{detail.mapping.evidence.length}</strong><p>{detail.mapping.omittedFiles.length ? `${detail.mapping.omittedFiles.length} files were omitted by the bounded selector.` : "No files were omitted by the selector."}</p></aside></div></section> : null}

    {codeDerivedConstraints.length > 0 ? <section className="result-section"><SectionHeading index="03" title="Code-derived constraints" detail="Experimental · derived from cited Diff evidence; not author requirements or risk conclusions." /><div className="constraint-stack">{codeDerivedConstraints.map((item) => <article className="constraint-card" key={item.constraintId}><div className="card-meta"><span>{item.constraintId}</span><Basis basis="inferred" /><span>{Math.round(item.confidence * 100)}% confidence</span></div><h3>{item.statement}</h3><p><strong>Why:</strong> {item.rationale}</p><EvidenceLinks ids={item.evidenceIds} evidence={detail.mapping.evidence} onSelect={setSelectedEvidence} /></article>)}</div></section> : null}

    {detail.focus.length > 0 ? <section className="result-section"><SectionHeading index="04" title="Top review focus" detail="These are questions for a reviewer to verify, not confirmed defects." /><div className="focus-stack">{detail.focus.map((item) => <article className="focus-card" key={item.focusId}><div className="focus-topline"><span className={`priority priority-${item.attentionPriority}`}>{item.attentionPriority}</span><span className="security-label">Security: {item.securitySeverity.replace("_", " ")}</span><span className="focus-id">{item.focusId}</span></div><h3>{item.statement}</h3><p className="review-question">{item.reviewerQuestion}</p><EvidenceLinks ids={item.evidenceIds} evidence={detail.mapping.evidence} onSelect={setSelectedEvidence} /><p className="counter-evidence"><strong>Counter-evidence considered:</strong> {item.counterEvidence.join("; ")}</p></article>)}</div></section> : null}

    {detail.trace.length > 0 ? <section className="result-section trace-section"><SectionHeading index="04" title="Analysis trace" detail="A readable record of structured decisions and bounded tool outcomes." /><div className="trace-list">{detail.trace.map((item) => <article className="trace-row" key={item.sequence}><span className="trace-sequence">{String(item.sequence).padStart(2, "0")}</span><div><strong>{item.action === "call_tool" ? `Tool · ${item.toolName ?? "unknown"}` : "Structured output"}</strong><p>{item.reason ?? "No reasoning note was recorded."}</p>{item.toolResultSummary ? <p className="trace-result">{item.toolResultSummary}</p> : null}</div><span className={item.schemaValid ? "trace-valid" : "trace-invalid"}>{item.schemaValid ? "validated" : "repaired / rejected"}</span></article>)}</div></section> : null}

    {selectedEvidence ? <EvidenceDrawer evidence={selectedEvidence} onClose={() => setSelectedEvidence(null)} /> : null}
  </main>;
}

function SectionHeading({ index, title, detail }: { index: string; title: string; detail: string }) { return <div className="result-heading"><p className="section-index">{index}</p><div><h2>{title}</h2><p>{detail}</p></div></div>; }
function Basis({ basis }: { basis: string }) { return <span className={`basis basis-${basis}`}>{basis.replace("_", " ")}</span>; }
function EvidenceLinks({ ids, evidence, onSelect }: { ids: string[]; evidence: EvidenceView[]; onSelect: (item: EvidenceView) => void }) { const byId = new Map(evidence.map((item) => [item.evidenceId, item])); return <div className="evidence-links">{ids.map((id) => { const item = byId.get(id); return item ? <button key={id} type="button" onClick={() => onSelect(item)}>{item.filePath}:{item.lineStart}–{item.lineEnd}</button> : <span key={id}>{id}</span>; })}</div>; }
function Limitations({ limitations, status }: { limitations: string[]; status: TaskStatus }) { return <section className="limitation-panel" aria-label="Analysis limitations"><p className="eyebrow">{status === "failed" ? "RUNTIME LIMITATION" : "CONSERVATIVE LIMITATION"}</p><h2>{status === "waiting_input" ? "More input is required" : status === "failed" ? "Analysis did not complete" : "Review output is deliberately limited"}</h2>{limitations.length ? <ul>{limitations.map((item) => <li key={item}>{item}</li>)}</ul> : <p>No additional detail was recorded.</p>}</section>; }
function EvidenceDrawer({ evidence, onClose }: { evidence: EvidenceView; onClose: () => void }) { return <aside className="evidence-drawer" role="dialog" aria-modal="true" aria-label="Code evidence"><div className="drawer-header"><div><p className="eyebrow">EVIDENCE · {evidence.source}</p><h2>{evidence.filePath}:{evidence.lineStart}–{evidence.lineEnd}</h2></div><button onClick={onClose} aria-label="Close evidence">×</button></div>{evidence.excerpt ? <pre>{evidence.excerpt}</pre> : <p className="drawer-empty">This evidence was observed from read-only repository context; no Diff excerpt is available.</p>}</aside>; }
function statusCopy(status: TaskStatus) { if (status === "complete") return "Analysis is complete and its local artifacts are available for review."; if (status === "conservative_degradation") return "Analysis completed with explicit limitations; no unsupported conclusion is promoted."; if (status === "waiting_input") return "The analysis is paused until the input boundary is repaired."; if (status === "failed") return "The local runtime could not complete this task; original inputs remain local."; return "The local pipeline is interpreting requirements, mapping changes, and synthesizing review focus."; }
