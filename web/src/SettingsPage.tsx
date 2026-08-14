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
const REVIEW_STEPS: Array<{ id: AgentName; label: string; description: string }> = [
  {
    id: "requirement",
    label: "理解需求",
    description: "从需求说明中提炼本次变更需要满足的规则。",
  },
  {
    id: "mapping",
    label: "定位相关代码",
    description: "把需求关联到本次 Diff 中值得查看的代码位置。",
  },
  {
    id: "risk",
    label: "整理审阅重点",
    description: "根据需求与代码证据，生成需要人工确认的问题。",
  },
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
        setAgentTargets({
          requirement: payload.agentTargets.requirement ?? payload.defaultTarget,
          mapping: payload.agentTargets.mapping ?? payload.defaultTarget,
          risk: payload.agentTargets.risk ?? payload.defaultTarget,
        });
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
  const providersNeedingConnection = PROVIDERS.filter((provider) =>
    Object.values(agentTargets).some((target) => target?.provider === provider) &&
    !settings?.providers[provider].configured,
  );
  const configuredProviderCount = PROVIDERS.filter(
    (provider) => settings?.providers[provider].configured,
  ).length;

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
            <span aria-hidden="true">⚙</span> 模型与连接
          </a>
          <span className="nav-item muted">
            <span aria-hidden="true">○</span> 本地历史记录
          </span>
        </nav>
        <p className="local-note">
          本地工作台
          <br />
          选择模型后即可连接。
        </p>
      </aside>
      <main className="main-content">
        <header className="page-header">
          <div>
            <p className="eyebrow">本地工作台</p>
            <h1>选择审阅模型</h1>
            <p className="lede">为三个审阅步骤选择模型。首次选择某个模型时，可直接在下方连接它的官方 API。</p>
          </div>
          <span className="server-chip">
            <span className="status-dot" /> 本机模式
          </span>
        </header>
        <form className="settings-layout" onSubmit={saveSettings}>
          <section className="settings-column">
            <section className="panel model-setup-panel">
              <div className="panel-heading">
                <div>
                  <h2>审阅流程</h2>
                  <p>模型各司其职；你只需要按审阅步骤选择即可。</p>
                </div>
              </div>
              <div className="agent-settings-stack">
                {REVIEW_STEPS.map((step, index) => {
                  const current = agentTargets[step.id] ?? defaultTarget;
                  return (
                    <AgentModelSelect
                      key={step.id}
                      step={step}
                      index={index + 1}
                      target={current}
                      catalog={catalog}
                      onChange={(target) =>
                        setAgentTargets((previous) => ({ ...previous, [step.id]: target }))
                      }
                    />
                  );
                })}
              </div>

              {providersNeedingConnection.length > 0 ? (
                <div className="connection-stack" aria-live="polite">
                  {providersNeedingConnection.map((provider) => (
                    <ProviderConnection
                      key={provider}
                      provider={provider}
                      label={catalog?.[provider]?.label ?? provider}
                      apiKey={draftKeys[provider]}
                      onApiKeyChange={(apiKey) =>
                        setDraftKeys((previous) => ({ ...previous, [provider]: apiKey }))
                      }
                    />
                  ))}
                </div>
              ) : null}
            </section>

            <details className="provider-management">
              <summary>管理已连接的 Provider（{configuredProviderCount}）</summary>
              <p>可更新或移除已保存的 API Key。未连接的 Provider 会在选择模型时出现。</p>
              <div className="provider-management-list">
                {PROVIDERS.filter((provider) => settings?.providers[provider].configured).map((provider) => (
                  <fieldset className="provider-management-row" key={provider}>
                    <legend>{catalog?.[provider]?.label ?? provider}</legend>
                    <p className="provider-status">
                      {settings?.providers[provider].configured
                        ? `已配置：${settings.providers[provider].maskedKey}`
                        : "尚未配置"}
                    </p>
                    <label htmlFor={`key-${provider}`}>更新 API Key</label>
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
                      placeholder="留空表示不修改"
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
                      移除此 Provider 的 Key
                    </label>
                  </fieldset>
                ))}
              </div>
            </details>
          </section>

          <aside className="readiness-panel">
            <p className="eyebrow">配置状态</p>
            <div className="readiness-state">
              <span className={`status-dot ${isLoading ? "pending" : "neutral"}`} />
              <h2>{isLoading ? "正在读取设置" : "等待保存"}</h2>
              <p>{isLoading ? "正在确认已连接的官方 Provider。" : "保存后，新的模型选择将在下一次审阅中生效。"}</p>
            </div>
            <button className="primary-action" type="submit" disabled={!canSave}>
              {isSaving ? "正在保存…" : "保存并应用"}
            </button>
            {savedMessage ? <p className="created-message">{savedMessage}</p> : null}
            {error ? <p className="error-message">{error}</p> : null}
            <div className="readiness-rule" />
            <p className="readiness-caption">
              API Key 不会以明文显示；你可以随时在“管理已连接的 Provider”中更新或移除它。
            </p>
          </aside>
        </form>
      </main>
    </div>
  );
}

function AgentModelSelect({
  step,
  index,
  target,
  catalog,
  onChange,
}: {
  step: { id: AgentName; label: string; description: string };
  index: number;
  target: ModelTarget;
  catalog: ModelSettingsResponse["catalog"] | undefined;
  onChange: (target: ModelTarget) => void;
}) {
  return (
    <section className="agent-model-row" aria-labelledby={`${step.id}-label`}>
      <div className="step-copy">
        <span className="step-index">0{index}</span>
        <div>
          <h3 id={`${step.id}-label`}>{step.label}</h3>
          <p>{step.description}</p>
        </div>
      </div>
      <label className="model-picker" htmlFor={`${step.id}-target`}>
        <span>使用模型</span>
        <select
          id={`${step.id}-target`}
          aria-label={`${step.label}使用的模型`}
          value={serializeTarget(target)}
          onChange={(event) => onChange(parseTarget(event.target.value))}
        >
          {PROVIDERS.map((provider) => (
            <optgroup key={provider} label={catalog?.[provider]?.label ?? provider}>
              {modelsForProvider(catalog, provider, target).map((model) => (
                <option key={`${provider}:${model}`} value={serializeTarget({ provider, model })}>
                  {catalog?.[provider]?.label ?? provider} · {model}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
      </label>
    </section>
  );
}

function ProviderConnection({
  provider,
  label,
  apiKey,
  onApiKeyChange,
}: {
  provider: ProviderName;
  label: string;
  apiKey: string;
  onApiKeyChange: (apiKey: string) => void;
}) {
  return (
    <section className="connection-panel" aria-labelledby={`connect-${provider}`}>
      <div>
        <p className="eyebrow">需要连接</p>
        <h3 id={`connect-${provider}`}>连接 {label}</h3>
        <p>输入官方 API Key 后，所选模型会在保存时一并启用。</p>
      </div>
      <label htmlFor={`connect-key-${provider}`}>
        {label} API Key
        <input
          id={`connect-key-${provider}`}
          aria-label={`${label} API Key`}
          type="password"
          autoComplete="off"
          value={apiKey}
          onChange={(event) => onApiKeyChange(event.target.value)}
          placeholder="粘贴 API Key"
        />
      </label>
    </section>
  );
}

function modelsForProvider(
  catalog: ModelSettingsResponse["catalog"] | undefined,
  provider: ProviderName,
  selected: ModelTarget,
): string[] {
  const suggested = catalog?.[provider]?.suggestedModels ?? [];
  return provider === selected.provider && !suggested.includes(selected.model)
    ? [selected.model, ...suggested]
    : suggested;
}

function serializeTarget(target: ModelTarget): string {
  return `${target.provider}::${target.model}`;
}

function parseTarget(value: string): ModelTarget {
  const [provider, ...modelParts] = value.split("::");
  return { provider: provider as ProviderName, model: modelParts.join("::") };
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
