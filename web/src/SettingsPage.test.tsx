import "@testing-library/jest-dom/vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";

const SETTINGS_RESPONSE = {
  defaultTarget: { provider: "deepseek", model: "deepseek-v4-pro" },
  agentTargets: {
    requirement: { provider: "openai", model: "gpt-5" },
    mapping: null,
    risk: { provider: "anthropic", model: "claude-sonnet-4-5" },
  },
  providers: {
    openai: { configured: true, maskedKey: "••••5678" },
    anthropic: { configured: false, maskedKey: null },
    deepseek: { configured: true, maskedKey: "••••1234" },
    zhipu: { configured: false, maskedKey: null },
  },
  catalog: {
    openai: { label: "OpenAI", suggestedModels: ["gpt-5", "gpt-5-mini"] },
    anthropic: { label: "Claude", suggestedModels: ["claude-sonnet-4-5"] },
    deepseek: { label: "DeepSeek", suggestedModels: ["deepseek-v4-pro", "deepseek-v4-flash"] },
    zhipu: { label: "智谱", suggestedModels: ["glm-4.5"] },
  },
};

describe("SettingsPage", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.location.hash = "settings";
  });

  afterEach(() => {
    cleanup();
  });

  it("读取本地设置并只展示脱敏后的 key 状态", async () => {
    vi.spyOn(window, "fetch").mockResolvedValue(
      new Response(JSON.stringify(SETTINGS_RESPONSE), { status: 200 }),
    );

    render(<App />);

    expect(
      await screen.findByRole("heading", { name: "选择审阅模型" }),
    ).toBeInTheDocument();
    expect(screen.getByText("已配置：••••1234")).toBeInTheDocument();
    expect(screen.queryByText(/deepseek-secret/i)).not.toBeInTheDocument();
  });

  it("可为每个 Agent 直接选择模型，并在保存时提交对应绑定", async () => {
    const user = userEvent.setup();
    const fetchMock = vi
      .spyOn(window, "fetch")
      .mockResolvedValueOnce(new Response(JSON.stringify(SETTINGS_RESPONSE), { status: 200 }))
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            ...SETTINGS_RESPONSE,
            defaultTarget: { provider: "openai", model: "gpt-5-mini" },
            providers: {
              ...SETTINGS_RESPONSE.providers,
              openai: { configured: true, maskedKey: "••••9999" },
            },
          }),
          { status: 200 },
        ),
      );

    render(<App />);
    await screen.findByRole("heading", { name: "选择审阅模型" });

    await user.selectOptions(
      screen.getByLabelText("理解需求使用的模型"),
      "openai::gpt-5-mini",
    );
    await user.selectOptions(
      screen.getByLabelText("定位相关代码使用的模型"),
      "deepseek::deepseek-v4-flash",
    );
    await user.click(screen.getAllByText(/管理已连接的 Provider/)[0]);
    await user.type(screen.getByLabelText("OpenAI API Key"), "openai-secret-9999");
    await user.click(screen.getByRole("button", { name: "保存并应用" }));

    const [, saveRequest] = fetchMock.mock.calls[1];
    expect(JSON.parse(String(saveRequest?.body))).toMatchObject({
      agentTargets: {
        requirement: { provider: "openai", model: "gpt-5-mini" },
        mapping: { provider: "deepseek", model: "deepseek-v4-flash" },
      },
      providerCredentials: { openai: { apiKey: "openai-secret-9999", clearKey: false } },
    });

    await waitFor(() => {
      expect(
        screen.getByText("本地模型设置已保存。API Key 只保存在本机后端。"),
      ).toBeInTheDocument();
    });
    expect(screen.queryByDisplayValue("openai-secret-9999")).not.toBeInTheDocument();
    expect(screen.getByText("已配置：••••9999")).toBeInTheDocument();
  });

  it("用审阅步骤说明模型用途，并在选中未连接的模型后就地填写 Key", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "fetch").mockResolvedValue(
      new Response(JSON.stringify(SETTINGS_RESPONSE), { status: 200 }),
    );

    render(<App />);
    await screen.findByRole("heading", { name: "选择审阅模型" });

    expect(screen.getByText("理解需求")).toBeInTheDocument();
    expect(screen.getByText("定位相关代码")).toBeInTheDocument();
    expect(screen.getByText("整理审阅重点")).toBeInTheDocument();
    expect(screen.queryByText("Provider 凭据")).not.toBeInTheDocument();

    await user.selectOptions(
      screen.getByLabelText("定位相关代码使用的模型"),
      "anthropic::claude-sonnet-4-5",
    );

    expect(screen.getByRole("heading", { name: "连接 Claude" })).toBeInTheDocument();
    expect(screen.getByLabelText("Claude API Key")).toBeInTheDocument();
  });
});
