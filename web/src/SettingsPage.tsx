import { FormEvent, useEffect, useMemo, useState } from "react";

type ProviderName = "openai" | "anthropic" | "deepseek" | "zhipu";
type AgentName = "requirement" | "mapping" | "risk";

interface ModelTarget {
  provider: ProviderName;
  model: string;
}

interface AgentTargets {
  requirement: ModelTarget | null;
  mapping: ModelTarget | null;
  risk: ModelTarget | null;
}

interface ProviderStatus {
  configured: boolean;
  maskedKey: string | null;
}

interface ProviderCatalogEntry {
  label: string;
  suggestedModels: string[];
}

interface ModelSettingsResponse {
  defaultTarget: ModelTarget;
  agentTargets: AgentTargets;
  providers: Record<ProviderName, ProviderStatus>;
  catalog: Record<ProviderName, ProviderCatalogEntry>;
}

interface ApiError {
  error?: { message?: string; details?: string[] };
}

const PROVIDERS: ProviderName[] = ["openai", "anthropic", "deepseek", "zhipu"];
const AGENTS: Array<{ id: AgentName; label: string }> = [
  { id: "requirement", label: "Requirement Interpreter" },
  { id: "mapping", label: "Change Mapper" },
  { id: "risk", label: "Risk Synthesizer" },
];

export function SettingsPage() {
  const [settings, setSettings] = useState<ModelSettingsResponse | null>(null);
  const [defaultTarget, setDefaultTarget] = useState<ModelTarget>({
    provider: "deepseek",
    model: "deepseek-v4-pro",
  });
  const [agentTargets, setAgentTargets] = useState<AgentTargets>({
    requirement: null,
    mapping: null,
    risk: null,
  });
  const [draftKeys, setDraftKeys] = useState<Record<ProviderName, string>>({
    openai: "",
    anthropic: "",
    deepseek: "",
    zhipu: "",
  });
  const [clearKeys, setClearKeys] = useState<Record<ProviderName, boolean>>({
    openai: false,
    anthropic: false,
    deepseek: false,
    zhipu: false,
  });
  const [isLoading, setIsLoading] = useState(true);
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [savedMessage, setSavedMessage] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setIsLoading(true);
      setError(null);
      try {
        const response = await fetch("/api/settings/models");
        if (!response.ok) throw await apiError(response);
        const payload = (await response.json()) as ModelSettingsResponse;
        if (cancelled) return;
        setSettings(payload);
        setDefaultTarget(payload.defaultTarget);
        setAgentTargets(payload.agentTargets);
      } catch (reason) {
        if (!cancelled) setError(messageFrom(reason));
      } finally {
        if (!cancelled) setIsLoading(false);
      }
    }
    load();
    return () => {
      cancelled = true;
    };
  }, []);

  const canSave = settings !== null && !isSaving;
  const catalog = settings?.catalog;

  const body = useMemo(
    () => ({
      defaultTarget,
      agentTargets,
      providerCredentials: Object.fromEntries(
        PROVIDERS.flatMap((provider) => {
          const apiKey = draftKeys[provider].trim();
          const clearKey = clearKeys[provider];
          if (!apiKey && !clearKey) return [];
          return [[provider, { ...(apiKey ? { apiKey } : {}), clearKey }]];
        }),
      ),
    }),
    [agentTargets, clearKeys, defaultTarget, draftKeys],
  );

  async function saveSettings(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSave) return;
    setIsSaving(true);
    setError(null);
    setSavedMessage(null);
    try {
      const response = await fetch("/api/settings/models", {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      if (!response.ok) throw await apiError(response);
      const payload = (await response.json()) as ModelSettingsResponse;
      setSettings(payload);
      setDefaultTarget(payload.defaultTarget);
      setAgentTargets(payload.agentTargets);
      setDraftKeys({ openai: "", anthropic: "", deepseek: "", zhipu: "" });
      setClearKeys({ openai: false, anthropic: false, deepseek: false, zhipu: false });
      setSavedMessage("本地模型设置已保存。API Key 只保存在本机后端。");
    } catch (reason) {
      setError(messageFrom(reason));
    } finally {
      setIsSaving(false);
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar" aria-label="审阅导航">
        <a className="brand" href="#new-review" aria-label="ReviewLens 首页">
          <span className="brand-mark">RL</span>
          <span>ReviewLens</span>
        </a>
        <nav>
          <a className="nav-item" href="#new-review">
            <span aria-hidden="true">+</span> 新建审阅
          </a>
          <a className="nav-item active" href="#settings" aria-current="page">
            <span aria-hidden="true">⚙</span> 模型设置
          </a>
          <span className="nav-item muted">
            <span aria-hidden="true">○</span> 本地历史记录
          </span>
        </nav>
        <p className="local-note">
          本地设置
          <br />
          Key 不会回传到浏览器。
        </p>
      </aside>
      <main className="main-content">
        <header className="page-header">
          <div>
            <p className="eyebrow">本地模型设置</p>
            <h1>配置模型与 API Key</h1>
            <p className="lede">
              这些凭据仅保存在当前机器的本地后端。前端只显示是否已配置与脱敏后的状态。
            </p>
          </div>
          <span className="server-chip">
            <span className="status-dot" /> 仅本机可用
          </span>
        </header>
        <form className="settings-layout" onSubmit={saveSettings}>
          <section className="settings-column">
            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h2>全局默认模型</h2>
                  <p>默认模型会被三个 Agent 共用；只有单独覆盖时，才会使用专属模型。</p>
                </div>
              </div>
              <ModelTargetEditor
                target={defaultTarget}
                catalog={catalog}
                prefix="default"
                labelPrefix="全局默认"
                onChange={setDefaultTarget}
              />
            </section>

            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h2>按 Agent 单独指定</h2>
                  <p>留空则跟随全局默认模型。这里只改模型绑定，不改任何 Agent 业务逻辑。</p>
                </div>
              </div>
              <div className="agent-settings-stack">
                {AGENTS.map((agent) => {
                  const current = agentTargets[agent.id];
                  const enabled = current !== null;
                  return (
                    <fieldset className="agent-override-card" key={agent.id}>
                      <legend>{agent.label}</legend>
                      <label className="consent">
                        <input
                          type="checkbox"
                          checked={enabled}
                          onChange={(event) => {
                            setAgentTargets((previous) => ({
                              ...previous,
                              [agent.id]: event.target.checked ? { ...defaultTarget } : null,
                            }));
                          }}
                        />
                        单独指定该 Agent 的模型
                      </label>
                      {enabled ? (
                        <ModelTargetEditor
                          target={current}
                          catalog={catalog}
                          prefix={agent.id}
                          labelPrefix={agent.label}
                          onChange={(target) =>
                            setAgentTargets((previous) => ({ ...previous, [agent.id]: target }))
                          }
                        />
                      ) : (
                        <p className="empty-source">当前跟随全局默认模型。</p>
                      )}
                    </fieldset>
                  );
                })}
              </div>
            </section>

            <section className="panel">
              <div className="panel-heading">
                <div>
                  <h2>Provider 凭据</h2>
                  <p>留空表示不修改；勾选清除后，会删除当前本机保存的该 Provider Key。</p>
                </div>
              </div>
              <div className="provider-settings-grid">
                {PROVIDERS.map((provider) => (
                  <fieldset className="provider-card" key={provider}>
                    <legend>{catalog?.[provider]?.label ?? provider}</legend>
                    <p className="provider-status">
                      {settings?.providers[provider].configured
                        ? `已配置：${settings.providers[provider].maskedKey}`
                        : "尚未配置"}
                    </p>
                    <label htmlFor={`key-${provider}`}>新的 API Key</label>
                    <input
                      id={`key-${provider}`}
                      aria-label={`${catalog?.[provider]?.label ?? provider} API Key`}
                      type="password"
                      autoComplete="off"
                      value={draftKeys[provider]}
                      onChange={(event) =>
                        setDraftKeys((previous) => ({
                          ...previous,
                          [provider]: event.target.value,
                        }))
                      }
                      placeholder="留空表示保持不变"
                    />
                    <label className="consent">
                      <input
                        type="checkbox"
                        checked={clearKeys[provider]}
                        onChange={(event) =>
                          setClearKeys((previous) => ({
                            ...previous,
                            [provider]: event.target.checked,
                          }))
                        }
                      />
                      清除这个 Provider 的本地 Key
                    </label>
                  </fieldset>
                ))}
              </div>
            </section>
          </section>

          <aside className="readiness-panel">
            <p className="eyebrow">保存状态</p>
            <div className="readiness-state">
              <span className={`status-dot ${isLoading ? "pending" : "neutral"}`} />
              <h2>{isLoading ? "正在读取本地设置" : "准备保存配置"}</h2>
              <p>
                默认模型：{defaultTarget.provider} / {defaultTarget.model}
              </p>
            </div>
            <button className="primary-action" type="submit" disabled={!canSave}>
              {isSaving ? "正在保存…" : "保存本地设置"}
            </button>
            {savedMessage ? <p className="created-message">{savedMessage}</p> : null}
            {error ? <p className="error-message">{error}</p> : null}
            <div className="readiness-rule" />
            <p className="readiness-caption">
              浏览器不会重新读取已保存的明文 Key。保存完成后，界面只保留脱敏状态。
            </p>
          </aside>
        </form>
      </main>
    </div>
  );
}

function ModelTargetEditor({
  target,
  catalog,
  prefix,
  labelPrefix,
  onChange,
}: {
  target: ModelTarget;
  catalog: ModelSettingsResponse["catalog"] | undefined;
  prefix: string;
  labelPrefix: string;
  onChange: (target: ModelTarget) => void;
}) {
  const datalistId = `${prefix}-${target.provider}-models`;
  const suggestions = catalog?.[target.provider]?.suggestedModels ?? [];
  return (
    <div className="target-editor">
      <label htmlFor={`${prefix}-provider`}>{labelPrefix} Provider</label>
      <select
        id={`${prefix}-provider`}
        value={target.provider}
        onChange={(event) =>
          onChange({
            provider: event.target.value as ProviderName,
            model: "",
          })
        }
      >
        {PROVIDERS.map((provider) => (
          <option key={provider} value={provider}>
            {catalog?.[provider]?.label ?? provider}
          </option>
        ))}
      </select>

      <label htmlFor={`${prefix}-model`}>{labelPrefix} 模型</label>
      <input
        id={`${prefix}-model`}
        list={datalistId}
        value={target.model}
        onChange={(event) => onChange({ ...target, model: event.target.value })}
        placeholder="输入模型名，或从建议里选择"
      />
      <datalist id={datalistId}>
        {suggestions.map((model) => (
          <option key={model} value={model} />
        ))}
      </datalist>
    </div>
  );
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
