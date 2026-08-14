import { ChangeEvent, FormEvent, useEffect, useMemo, useState } from "react";
import { ReviewDetail } from "./ReviewDetail";
import { REPLAY_CASES, replayCaseFromHash } from "./replayData";
import { SettingsPage } from "./SettingsPage";

type SourceKind = "prd" | "jira" | "tapd" | "feishu" | "github_issue" | "commit_message";
type InputLevel = "L0" | "L1" | "L2" | "L3";
type ExecutionMode = "local" | "remote";

interface RequirementSourceDraft {
  id: string;
  kind: SourceKind;
  title: string;
  body: string;
}

interface PreflightResult {
  inputLevel: InputLevel;
  capabilities: string[];
  missingInformation: string[];
  safeRecommendations: string[];
}

interface ApiError {
  error?: { message?: string; details?: string[] };
}

interface ReviewDraft {
  title: string;
  description: string;
  patch: string;
  repoPath: string;
  sources: RequirementSourceDraft[];
  includeCodeSemantics: boolean;
}

const REVIEW_DRAFT_STORAGE_KEY = "reviewlens.review-draft.v1";
const SOURCE_OPTIONS: Array<{ value: SourceKind; label: string }> = [
  { value: "prd", label: "PRD" },
  { value: "jira", label: "Jira" },
  { value: "tapd", label: "TAPD" },
  { value: "feishu", label: "飞书" },
  { value: "github_issue", label: "GitHub Issue" },
  { value: "commit_message", label: "Commit 信息" },
];

const LEVEL_COPY: Record<InputLevel, { title: string; detail: string }> = {
  L0: {
    title: "输入需要补充",
    detail: "请先补齐有效 Diff 或必要上下文，再开始分析。",
  },
  L1: {
    title: "L1 · 正式需求上下文",
    detail: "系统会按正式需求与 Diff 共同生成审阅结论。",
  },
  L2: {
    title: "L2 · 作者描述上下文",
    detail: "系统会从作者描述中推断需求，并显式标注推断性质。",
  },
  L3: {
    title: "L3 · 仅基于 Diff 审阅",
    detail: "系统可以总结变更与风险，但不会下需求覆盖结论。",
  },
};

export function App() {
  const [hash, setHash] = useState(() => window.location.hash);
  const [reviewRoute, setReviewRoute] = useState<string | null>(() => reviewIdFromHash());
  const [replayRoute, setReplayRoute] = useState(() => replayCaseFromHash());

  useEffect(() => {
    const syncRoute = () => {
      setHash(window.location.hash);
      setReviewRoute(reviewIdFromHash());
      setReplayRoute(replayCaseFromHash());
    };
    window.addEventListener("hashchange", syncRoute);
    return () => window.removeEventListener("hashchange", syncRoute);
  }, []);

  if (reviewRoute) {
    return (
      <ReviewDetail
        reviewId={reviewRoute}
        onBack={() => {
          window.location.hash = "new-review";
        }}
      />
    );
  }

  if (replayRoute) {
    return (
      <ReviewDetail
        reviewId={replayRoute.detail.reviewId}
        replayDetail={replayRoute.detail}
        onBack={() => {
          window.location.hash = "replay";
        }}
      />
    );
  }

  if (hash === "#settings") {
    return <SettingsPage />;
  }

  if (hash === "#replay") {
    return <ReplayCatalogue />;
  }

  return (
    <NewReview
      onReviewCreated={(reviewId) => {
        window.location.hash = `reviews/${reviewId}`;
      }}
    />
  );
}

function ReplayCatalogue() {
  return (
    <main className="replay-catalogue">
      <header className="replay-catalogue-header">
        <div>
          <p className="eyebrow">公开示例</p>
          <h1>审阅示例目录</h1>
          <p>
            这些案例使用预先生成的公开结果，帮助你快速了解 ReviewLens 如何整理需求、
            证据与待确认事项。
          </p>
        </div>
        <a className="replay-workbench-link" href="#new-review">
          打开本地工作台
        </a>
      </header>
      <section className="replay-catalogue-list" aria-label="公开审阅示例">
        {REPLAY_CASES.map((item) => (
          <article className="replay-entry" key={item.id}>
            <div className="replay-entry-copy">
              <p className="replay-entry-meta">
                <span>{item.id}</span>
                <span>公开案例</span>
              </p>
              <h2>{item.title}</h2>
              <p>查看整理后的审阅重点、相关代码位置和可追溯的来源信息。</p>
            </div>
            <div className="replay-entry-actions">
              <a className="replay-open-link" href={`#replay/${item.id}`}>
                查看示例
              </a>
              <a className="replay-source-link" href={item.sourceUrl} target="_blank" rel="noreferrer">
                来源 PR →
              </a>
            </div>
          </article>
        ))}
      </section>
    </main>
  );
}

function NewReview({ onReviewCreated }: { onReviewCreated: (reviewId: string) => void }) {
  const [draft] = useState<ReviewDraft>(() => loadReviewDraft());
  const [title, setTitle] = useState(draft.title);
  const [description, setDescription] = useState(draft.description);
  const [patch, setPatch] = useState(draft.patch);
  const [repoPath, setRepoPath] = useState(draft.repoPath);
  const [sources, setSources] = useState<RequirementSourceDraft[]>(draft.sources);
  const [executionMode, setExecutionMode] = useState<ExecutionMode>("remote");
  const [remoteConsent, setRemoteConsent] = useState(false);
  const [includeCodeSemantics, setIncludeCodeSemantics] = useState(draft.includeCodeSemantics);
  const [preflight, setPreflight] = useState<PreflightResult | null>(null);
  const [isChecking, setIsChecking] = useState(false);
  const [isStarting, setIsStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    saveReviewDraft({ title, description, patch, repoPath, sources, includeCodeSemantics });
  }, [description, includeCodeSemantics, patch, repoPath, sources, title]);

  const requestBody = useMemo(
    () => ({
      title,
      description,
      patch,
      repoPath: repoPath.trim() || null,
      executionMode,
      remoteModelConsent: remoteConsent,
      includeCodeSemantics,
      sources: sources
        .filter((source) => source.title.trim() || source.body.trim())
        .map(({ kind, title: sourceTitle, body }) => ({
          kind,
          title: sourceTitle,
          body,
          acceptanceCriteria: [],
          constraints: [],
        })),
    }),
    [description, executionMode, includeCodeSemantics, patch, remoteConsent, repoPath, sources, title],
  );

  const canStart = preflight !== null && preflight.inputLevel !== "L0" && !isStarting;

  async function checkReadiness() {
    setIsChecking(true);
    setError(null);
    try {
      const response = await fetch("/api/reviews/preflight", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(requestBody),
      });
      if (!response.ok) throw await apiError(response);
      setPreflight((await response.json()) as PreflightResult);
    } catch (reason) {
      setPreflight(null);
      setError(messageFrom(reason));
    } finally {
      setIsChecking(false);
    }
  }

  async function startReview(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canStart) return;
    setIsStarting(true);
    setError(null);
    try {
      const response = await fetch("/api/reviews", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(requestBody),
      });
      if (!response.ok) throw await apiError(response);
      window.localStorage.removeItem(REVIEW_DRAFT_STORAGE_KEY);
      onReviewCreated(((await response.json()) as { reviewId: string }).reviewId);
    } catch (reason) {
      setError(messageFrom(reason));
    } finally {
      setIsStarting(false);
    }
  }

  function addSource() {
    setPreflight(null);
    setSources((current) => [
      ...current,
      { id: crypto.randomUUID(), kind: "prd", title: "", body: "" },
    ]);
  }

  function updateSource(id: string, update: Partial<RequirementSourceDraft>) {
    setPreflight(null);
    setSources((current) =>
      current.map((source) => (source.id === id ? { ...source, ...update } : source)),
    );
  }

  function removeSource(id: string) {
    setPreflight(null);
    setSources((current) => current.filter((source) => source.id !== id));
  }

  async function importPatch(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    if (!file) return;
    setPatch(await file.text());
    setPreflight(null);
  }

  return (
    <div className="app-shell">
      <aside className="sidebar" aria-label="审阅导航">
        <a className="brand" href="#new-review" aria-label="ReviewLens 首页">
          <span className="brand-mark">RL</span>
          <span>ReviewLens</span>
        </a>
        <nav>
          <a className="nav-item active" href="#new-review" aria-current="page">
            <span aria-hidden="true">+</span> 新建审阅
          </a>
          <a className="nav-item" href="#settings">
            <span aria-hidden="true">⚙</span> 模型设置
          </a>
          <span className="nav-item muted">
            <span aria-hidden="true">○</span> 本地历史记录
          </span>
        </nav>
        <p className="local-note">
          本地工作台
          <br />
          API Key 不会进入浏览器。
        </p>
      </aside>

      <main className="main-content" id="new-review">
        <header className="page-header">
          <div>
            <p className="eyebrow">审阅工作台</p>
            <h1>创建审阅任务</h1>
            <p className="lede">提供你已有的上下文；开始前，ReviewLens 会先说明本次分析的边界。</p>
          </div>
          <span className="server-chip">
            <span className="status-dot" /> 本地 API
          </span>
        </header>

        <form onSubmit={startReview} className="review-layout">
          <section className="form-column" aria-label="审阅输入">
            <section className="panel">
              <div className="panel-heading">
                <p className="section-index">01</p>
                <div>
                  <h2>PR 基本信息</h2>
                  <p>标题和描述帮助界定变更；Diff 仍为必填输入。</p>
                </div>
              </div>
              <label htmlFor="review-title">
                PR 标题 <span className="optional">可选</span>
              </label>
              <input
                id="review-title"
                value={title}
                onChange={(event) => {
                  setTitle(event.target.value);
                  setPreflight(null);
                }}
                placeholder="例如：新增管理员退款权限控制"
              />
              <label htmlFor="review-description">
                PR 描述 <span className="optional">可选</span>
              </label>
              <textarea
                id="review-description"
                value={description}
                onChange={(event) => {
                  setDescription(event.target.value);
                  setPreflight(null);
                }}
                placeholder="这次变更要解决什么问题？如有预期行为或验收说明，请一并提供。"
                rows={5}
              />
            </section>

            <section className="panel">
              <div className="panel-heading source-heading">
                <p className="section-index">02</p>
                <div>
                  <h2>需求来源</h2>
                  <p>如有 PRD、Issue 等正式需求，可在此补充。它们是分析上下文，不是内部审阅字段。</p>
                </div>
                <button className="text-button" type="button" onClick={addSource}>
                  + 添加来源
                </button>
              </div>
              {sources.length === 0 ? (
                <p className="empty-source">暂无额外来源。信息充分的 PR 描述仍可支持 L2 审阅。</p>
              ) : null}
              {sources.map((source, index) => (
                <SourceCard
                  key={source.id}
                  source={source}
                  index={index}
                  onChange={updateSource}
                  onRemove={removeSource}
                />
              ))}
            </section>

            <section className="panel diff-panel">
              <div className="panel-heading">
                <p className="section-index">03</p>
                <div>
                  <h2>
                    Unified Diff <span className="required">必填</span>
                  </h2>
                  <p>粘贴 patch，或导入文本 `.diff` / `.patch` 文件。系统会将它作为纯文本处理。</p>
                </div>
              </div>
              <textarea
                className="code-input"
                id="review-diff"
                aria-label="Unified Diff"
                value={patch}
                onChange={(event) => {
                  setPatch(event.target.value);
                  setPreflight(null);
                }}
                placeholder={"diff --git a/path.py b/path.py\n..."}
                rows={14}
                spellCheck={false}
              />
              <div className="input-footer">
                <label className="file-button" htmlFor="patch-file">
                  导入 patch
                  <input
                    id="patch-file"
                    type="file"
                    accept=".diff,.patch,.txt,text/plain"
                    onChange={importPatch}
                  />
                </label>
                <span>{patch ? `已加载 ${patch.split("\n").length} 行` : "尚未加载 patch"}</span>
              </div>
            </section>

            <section className="panel compact-panel">
              <div className="panel-heading">
                <p className="section-index">04</p>
                <div>
                  <h2>可选仓库上下文</h2>
                  <p>仅可使用本地、只读的 Python 仓库路径进行补充分析。</p>
                </div>
              </div>
              <label htmlFor="repo-path">
                本地仓库路径 <span className="optional">可选</span>
              </label>
              <input
                id="repo-path"
                value={repoPath}
                onChange={(event) => {
                  setRepoPath(event.target.value);
                  setPreflight(null);
                }}
                placeholder="D:\\work\\service"
              />
            </section>

            <section className="panel compact-panel">
              <div className="panel-heading">
                <p className="section-index">05</p>
                <div>
                  <h2>模型边界</h2>
                  <p>API Key 保留在本地后端；模型与 Key 请在“模型设置”中维护。</p>
                </div>
              </div>
              <fieldset className="provider-choice">
                <legend>分析模型</legend>
                <label className="provider-unavailable">
                  <input type="radio" name="execution-mode" checked={executionMode === "local"} disabled /> 本地模型{" "}
                  <span>即将支持</span>
                </label>
                <label>
                  <input
                    type="radio"
                    name="execution-mode"
                    checked={executionMode === "remote"}
                    onChange={() => {
                      setExecutionMode("remote");
                      setPreflight(null);
                    }}
                  />{" "}
                  远程模型
                </label>
              </fieldset>
              <p className="privacy-note">
                远程分析会使用本地后端已保存的模型设置；前端不会回显明文 Key。<a href="#settings">去模型设置</a>
              </p>
              <label className="consent">
                <input
                  type="checkbox"
                  checked={remoteConsent}
                  onChange={(event) => {
                    setRemoteConsent(event.target.checked);
                    setPreflight(null);
                  }}
                />
                我同意将本次审阅输入发送给已配置的远程模型。
              </label>
              <label className="consent experimental-option">
                <input
                  type="checkbox"
                  checked={includeCodeSemantics}
                  onChange={(event) => {
                    setIncludeCodeSemantics(event.target.checked);
                    setPreflight(null);
                  }}
                />
                启用实验性代码派生约束
                <span>将额外调用一次模型；发现不是作者需求或风险结论。</span>
              </label>
            </section>
          </section>

          <aside className="readiness-panel" aria-live="polite">
            <p className="eyebrow">输入就绪度</p>
            <ReadinessSummary preflight={preflight} isChecking={isChecking} />
            <button
              type="button"
              className="secondary-action"
              onClick={checkReadiness}
              disabled={isChecking}
            >
              {isChecking ? "正在检查本地上下文…" : "检查输入就绪度"}
            </button>
            {error ? (
              <p className="error-message" role="alert">
                {error}
              </p>
            ) : null}
            <div className="readiness-rule" />
            <p className="readiness-caption">
              预检查不会创建 RequirementSet、Evidence、映射或风险结论；这些内部产物只会在任务开始后生成。
            </p>
            <button type="submit" className="primary-action" disabled={!canStart}>
              {isStarting ? "正在开始分析…" : "开始分析"}
            </button>
          </aside>
        </form>
      </main>
    </div>
  );
}

function SourceCard({
  source,
  index,
  onChange,
  onRemove,
}: {
  source: RequirementSourceDraft;
  index: number;
  onChange: (id: string, update: Partial<RequirementSourceDraft>) => void;
  onRemove: (id: string) => void;
}) {
  return (
    <fieldset className="source-card">
      <legend>来源 {index + 1}</legend>
      <div className="source-row">
        <label>
          类型
          <select
            aria-label={`来源 ${index + 1} 类型`}
            value={source.kind}
            onChange={(event) => onChange(source.id, { kind: event.target.value as SourceKind })}
          >
            {SOURCE_OPTIONS.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
        <button type="button" className="remove-button" onClick={() => onRemove(source.id)}>
          移除
        </button>
      </div>

      <label>
        标题 <span className="optional">可选</span>
        <input
          value={source.title}
          onChange={(event) => onChange(source.id, { title: event.target.value })}
          placeholder="参考资料标题或工单标题"
        />
      </label>

      <label>
        内容
        <textarea
          aria-label="内容"
          value={source.body}
          onChange={(event) => onChange(source.id, { body: event.target.value })}
          rows={4}
          placeholder="粘贴需求文本或 Issue 详情。"
        />
      </label>
    </fieldset>
  );
}

function ReadinessSummary({
  preflight,
  isChecking,
}: {
  preflight: PreflightResult | null;
  isChecking: boolean;
}) {
  if (isChecking) {
    return (
      <div className="readiness-state">
        <span className="status-dot pending" />
        <h2>正在检查输入</h2>
        <p>正在检查本地 API 的上下文边界。</p>
      </div>
    );
  }

  if (!preflight) {
    return (
      <div className="readiness-state">
        <span className="status-dot neutral" />
        <h2>尚未检查</h2>
        <p>加载 Diff 后，再检查分析边界。</p>
      </div>
    );
  }

  const copy = LEVEL_COPY[preflight.inputLevel];
  return (
    <div className={`readiness-state level-${preflight.inputLevel.toLowerCase()}`}>
      <span className="level-badge">{preflight.inputLevel}</span>
      <h2>{copy.title}</h2>
      <p>{copy.detail}</p>
      {preflight.missingInformation.length ? (
        <ul>
          {preflight.missingInformation.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      ) : null}
      {preflight.safeRecommendations.length ? (
        <ul className="recommendations">
          {preflight.safeRecommendations.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      ) : null}
    </div>
  );
}

function loadReviewDraft(): ReviewDraft {
  const empty: ReviewDraft = {
    title: "",
    description: "",
    patch: "",
    repoPath: "",
    sources: [],
    includeCodeSemantics: false,
  };

  try {
    const value = JSON.parse(window.localStorage.getItem(REVIEW_DRAFT_STORAGE_KEY) ?? "null");
    if (!value || typeof value !== "object") return empty;
    return {
      title: typeof value.title === "string" ? value.title : "",
      description: typeof value.description === "string" ? value.description : "",
      patch: typeof value.patch === "string" ? value.patch : "",
      repoPath: typeof value.repoPath === "string" ? value.repoPath : "",
      sources: Array.isArray(value.sources) ? value.sources.filter(isRequirementSourceDraft) : [],
      includeCodeSemantics: value.includeCodeSemantics === true,
    };
  } catch {
    return empty;
  }
}

function saveReviewDraft(draft: ReviewDraft) {
  try {
    window.localStorage.setItem(REVIEW_DRAFT_STORAGE_KEY, JSON.stringify(draft));
  } catch {
    // Keep the current form usable if browser storage is unavailable.
  }
}

function isRequirementSourceDraft(value: unknown): value is RequirementSourceDraft {
  return (
    typeof value === "object" &&
    value !== null &&
    typeof (value as RequirementSourceDraft).id === "string" &&
    typeof (value as RequirementSourceDraft).kind === "string" &&
    typeof (value as RequirementSourceDraft).title === "string" &&
    typeof (value as RequirementSourceDraft).body === "string"
  );
}

function reviewIdFromHash(): string | null {
  const match = window.location.hash.match(/^#reviews\/([^/]+)$/);
  return match ? decodeURIComponent(match[1]) : null;
}

async function apiError(response: Response): Promise<Error> {
  const payload = (await response.json().catch(() => ({}))) as ApiError;
  return new Error(
    payload.error?.details?.join(" ") ||
      payload.error?.message ||
      `本地 API 返回了 ${response.status}。`,
  );
}

function messageFrom(reason: unknown): string {
  return reason instanceof Error ? reason.message : "无法连接本地 API。";
}
