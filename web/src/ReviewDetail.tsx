import { useEffect, useState } from "react";

export type TaskStatus = "waiting_input" | "running" | "complete" | "conservative_degradation" | "failed";

interface ClaimView { value: string; confidence: number; basis: string; evidenceIds: string[]; }
interface EvidenceView { evidenceId: string; filePath: string; lineStart: number; lineEnd: number; source: string; excerpt: string | null; }
interface FocusView { focusId: string; statement: string; confidence: number; basis: string; evidenceIds: string[]; reviewerQuestion: string; counterEvidence: string[]; reviewStatus: string; attentionPriority: string; securitySeverity: string; }
interface TraceView { sequence: number; action: string | null; toolName: string | null; reason: string | null; schemaValid: boolean; repairRetry: boolean; policyResult: string; toolResultSummary: string | null; }
interface CodeDerivedConstraintView { constraintId: string; statement: string; confidence: number; evidenceIds: string[]; rationale: string; }
export interface Detail { reviewId: string; status: TaskStatus; inputLevel: string; limitations: string[]; briefAvailable: boolean; events: Array<{ sequence: number; status: string; phase: string; message: string }>; requirements: Array<{ requirementId: string; statement: string; confidence: number; basis: string; acceptanceCriteria: string[] }>; mapping: { claims: ClaimView[]; evidence: EvidenceView[]; coverageStatus: string | null; omittedFiles: string[] }; focus: FocusView[]; codeDerivedConstraints: CodeDerivedConstraintView[]; trace: TraceView[]; }

const PHASE_LABELS: Record<string, string> = { queued: "已创建", requirement_interpretation: "需求理解", change_mapping: "代码映射", risk_synthesis: "风险综合", code_semantic_reconciliation: "代码语义", complete: "决策简报", degraded: "保守降级", failed: "分析不可用", context_resolution: "等待补充输入" };

export function ReviewDetail({ reviewId, onBack, replayDetail }: { reviewId: string; onBack: () => void; replayDetail?: Detail }) {
  const [detail, setDetail] = useState<Detail | null>(replayDetail ?? null);
  const [error, setError] = useState<string | null>(null);
  const [selectedEvidence, setSelectedEvidence] = useState<EvidenceView | null>(null);

  useEffect(() => {
    if (replayDetail || (detail && detail.status !== "running")) return;
    let active = true;
    async function load() {
      try {
        const response = await fetch(`/api/reviews/${reviewId}/detail`);
        if (!response.ok) throw new Error("无法打开这项本地审阅任务。");
        const value = await response.json() as Detail;
        if (active) { setDetail(value); setError(null); }
      } catch (reason) { if (active) setError(reason instanceof Error ? reason.message : "无法连接本地 API。"); }
    }
    void load();
    const timer = window.setInterval(() => { void load(); }, 1000);
    return () => { active = false; window.clearInterval(timer); };
  }, [reviewId, detail?.status, replayDetail]);

  if (error) return <main className="detail-shell"><button className="back-link" onClick={onBack}>← 新建审阅</button><div className="empty-detail"><h1>审阅不可用</h1><p>{error}</p></div></main>;
  if (!detail) return <main className="detail-shell"><p className="eyebrow">本地审阅</p><div className="loading-detail"><span className="status-dot pending" /> 正在加载本地任务…</div></main>;

  const isTerminal = detail.status !== "running";
  const constraints = detail.codeDerivedConstraints ?? [];
  return <main className="detail-shell">
    <header className="detail-header"><div><button className="back-link" onClick={onBack}>← {replayDetail ? "回放案例目录" : "新建审阅"}</button><p className="eyebrow">{replayDetail ? "公开回放" : "本地审阅"} · {detail.inputLevel}</p><h1>{isTerminal ? "审阅决策简报" : "正在分析"}</h1><p className="lede">{statusCopy(detail.status)} 本工作台展示经过校验的产物，而非模型原始 JSON。</p></div><div className="detail-actions">{detail.briefAvailable && !replayDetail ? <a className="download-button" href={`/api/reviews/${reviewId}/brief`}>下载 Brief →</a> : null}<span className={`task-status status-${detail.status}`}>{taskStatusLabel(detail.status)}</span></div></header>
    <section className="timeline-panel" aria-label="分析进度"><p className="eyebrow">分析链路</p><ol className="phase-timeline">{detail.events.map((event) => <li key={event.sequence}><span className={event.status === "running" ? "timeline-dot active" : "timeline-dot"} /><div><strong>{PHASE_LABELS[event.phase] ?? event.phase}</strong><p>{event.message}</p></div></li>)}</ol></section>
    {detail.status === "running" ? <section className="progress-panel"><span className="status-dot pending" /><div><h2>正在本地处理</h2><p>页面会持续检查任务状态；三阶段分析正在生成可审计产物，你可以保持此页面开启。</p></div></section> : null}
    {detail.status === "waiting_input" || detail.status === "failed" || detail.status === "conservative_degradation" ? <Limitations limitations={detail.limitations} status={detail.status} /> : null}
    {detail.requirements.length > 0 ? <section className="result-section"><SectionHeading index="01" title="需求理解" detail="需求点按来源依据与验收条件展示。" /><div className="requirement-grid">{detail.requirements.map((item) => <article className="requirement-card" key={item.requirementId}><div className="card-meta"><span>{item.requirementId}</span><Basis basis={item.basis} /><span>{Math.round(item.confidence * 100)}% 置信度</span></div><h3>{item.statement}</h3>{item.acceptanceCriteria.map((criterion) => <p key={criterion}>{criterion}</p>)}</article>)}</div></section> : null}
    {detail.mapping.claims.length > 0 ? <section className="result-section"><SectionHeading index="02" title="代码映射" detail={detail.mapping.coverageStatus ? `覆盖状态：${detail.mapping.coverageStatus}。` : ""} /><div className="mapping-grid"><div>{detail.mapping.claims.map((claim) => <article className="mapping-claim" key={claim.value}><Basis basis={claim.basis} /><p>{claim.value}</p><EvidenceLinks ids={claim.evidenceIds} evidence={detail.mapping.evidence} onSelect={setSelectedEvidence} /></article>)}</div><aside className="mapping-summary"><span>证据位置</span><strong>{detail.mapping.evidence.length}</strong><p>{detail.mapping.omittedFiles.length ? `受限选择器省略了 ${detail.mapping.omittedFiles.length} 个文件。` : "选择器未省略文件。"}</p></aside></div></section> : null}
    {constraints.length > 0 ? <section className="result-section"><SectionHeading index="03" title="代码派生约束" detail="实验性：仅从已引用的 Diff 证据派生；不是作者需求或风险结论。" /><div className="constraint-stack">{constraints.map((item) => <article className="constraint-card" key={item.constraintId}><div className="card-meta"><span>{item.constraintId}</span><Basis basis="inferred" /><span>{Math.round(item.confidence * 100)}% 置信度</span></div><h3>{item.statement}</h3><p><strong>依据：</strong>{item.rationale}</p><EvidenceLinks ids={item.evidenceIds} evidence={detail.mapping.evidence} onSelect={setSelectedEvidence} /></article>)}</div></section> : null}
    {detail.focus.length > 0 ? <section className="result-section"><SectionHeading index="04" title="优先审阅问题" detail="这些是供 Reviewer 核实的问题，并非已确认缺陷。" /><div className="focus-stack">{detail.focus.map((item) => <article className="focus-card" key={item.focusId}><div className="focus-topline"><span className={`priority priority-${item.attentionPriority}`}>{item.attentionPriority}</span><span className="security-label">安全等级：{securitySeverityLabel(item.securitySeverity)}</span><span className="focus-id">{item.focusId}</span></div><h3>{item.statement}</h3><p className="review-question">{item.reviewerQuestion}</p><EvidenceLinks ids={item.evidenceIds} evidence={detail.mapping.evidence} onSelect={setSelectedEvidence} /><p className="counter-evidence"><strong>已考虑的反证：</strong>{item.counterEvidence.join("；")}</p></article>)}</div></section> : null}
    {detail.trace.length > 0 ? <section className="result-section trace-section"><SectionHeading index="05" title="分析轨迹" detail="结构化决策与有界工具结果的可读记录。" /><div className="trace-list">{detail.trace.map((item) => <article className="trace-row" key={item.sequence}><span className="trace-sequence">{String(item.sequence).padStart(2, "0")}</span><div><strong>{item.action === "call_tool" ? `工具 · ${item.toolName ?? "未知工具"}` : "结构化输出"}</strong><p>{item.reason ?? "没有记录推理说明。"}</p>{item.toolResultSummary ? <p className="trace-result">{item.toolResultSummary}</p> : null}</div><span className={item.schemaValid ? "trace-valid" : "trace-invalid"}>{item.schemaValid ? "已校验" : "已修复 / 已拒绝"}</span></article>)}</div></section> : null}
    {selectedEvidence ? <EvidenceDrawer evidence={selectedEvidence} onClose={() => setSelectedEvidence(null)} /> : null}
  </main>;
}

function SectionHeading({ index, title, detail }: { index: string; title: string; detail: string }) { return <div className="result-heading"><p className="section-index">{index}</p><div><h2>{title}</h2><p>{detail}</p></div></div>; }
function Basis({ basis }: { basis: string }) { return <span className={`basis basis-${basis}`}>{basis === "explicit" ? "明确" : basis === "inferred" ? "推断" : basis.replace("_", " ")}</span>; }
function EvidenceLinks({ ids, evidence, onSelect }: { ids: string[]; evidence: EvidenceView[]; onSelect: (item: EvidenceView) => void }) { const byId = new Map(evidence.map((item) => [item.evidenceId, item])); return <div className="evidence-links">{ids.map((id) => { const item = byId.get(id); return item ? <button key={id} type="button" onClick={() => onSelect(item)}>{item.filePath}:{item.lineStart}–{item.lineEnd}</button> : <span key={id}>{id}</span>; })}</div>; }
function Limitations({ limitations, status }: { limitations: string[]; status: TaskStatus }) { return <section className="limitation-panel" aria-label="分析限制"><p className="eyebrow">{status === "failed" ? "运行限制" : "保守限制"}</p><h2>{status === "waiting_input" ? "需要补充更多输入" : status === "failed" ? "分析未完成" : "审阅输出已按限制收敛"}</h2>{limitations.length ? <ul>{limitations.map((item) => <li key={item}>{item}</li>)}</ul> : <p>没有记录额外细节。</p>}</section>; }
function EvidenceDrawer({ evidence, onClose }: { evidence: EvidenceView; onClose: () => void }) { return <aside className="evidence-drawer" role="dialog" aria-modal="true" aria-label="代码证据"><div className="drawer-header"><div><p className="eyebrow">证据 · {evidence.source}</p><h2>{evidence.filePath}:{evidence.lineStart}–{evidence.lineEnd}</h2></div><button onClick={onClose} aria-label="关闭代码证据">×</button></div>{evidence.excerpt ? <pre>{evidence.excerpt}</pre> : <p className="drawer-empty">该证据来自只读仓库上下文；没有可展示的 Diff 片段。</p>}</aside>; }
function statusCopy(status: TaskStatus) { if (status === "complete") return "分析已完成，本地产物可供审阅。"; if (status === "conservative_degradation") return "分析已完成但存在明确限制；不会提升未经支持的结论。"; if (status === "waiting_input") return "分析已暂停，等待修复输入边界。"; if (status === "failed") return "本地运行时未能完成任务；原始输入仍保留在本地。"; return "本地 Pipeline 正在理解需求、映射变更并综合审阅关注点。"; }
function taskStatusLabel(status: TaskStatus) { return { waiting_input: "等待输入", running: "分析中", complete: "已完成", conservative_degradation: "保守降级", failed: "失败" }[status]; }
function securitySeverityLabel(value: string) { return { low: "低", medium: "中", high: "高", not_applicable: "不适用" }[value] ?? value; }
