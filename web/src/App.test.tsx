import "@testing-library/jest-dom/vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";

const VALID_PATCH = `diff --git a/service.py b/service.py
--- a/service.py
+++ b/service.py
@@ -1 +1,2 @@
 def refund(order):
+    return order.refund()
`;

const L3_PREFLIGHT = {
  inputLevel: "L3",
  capabilities: ["summarize_changes"],
  missingInformation: [],
  safeRecommendations: [],
};

describe("App", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
    window.location.hash = "new-review";
  });

  afterEach(() => {
    cleanup();
  });

  it("从新建审阅页进入模型与连接时，会打开设置页", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          defaultTarget: { provider: "deepseek", model: "deepseek-v4-pro" },
          agentTargets: { requirement: null, mapping: null, risk: null },
          providers: {
            openai: { configured: false, maskedKey: null },
            anthropic: { configured: false, maskedKey: null },
            deepseek: { configured: true, maskedKey: "sk-·····234" },
            zhipu: { configured: false, maskedKey: null },
          },
          catalog: {
            openai: { label: "OpenAI", suggestedModels: [] },
            anthropic: { label: "Anthropic", suggestedModels: [] },
            deepseek: { label: "DeepSeek", suggestedModels: [] },
            zhipu: { label: "智谱", suggestedModels: [] },
          },
        }),
        { status: 200 },
      ),
    );

    render(<App />);

    await user.click(screen.getAllByRole("link", { name: /模型与连接/ })[0]);

    expect(await screen.findByRole("heading", { name: "设置审阅模型" })).toBeInTheDocument();
  });

  it("填写 Diff 后可以检查输入就绪度，并展示中文的 L3 提示", async () => {
    const user = userEvent.setup();
    const fetchMock = vi
      .spyOn(window, "fetch")
      .mockResolvedValue(new Response(JSON.stringify(L3_PREFLIGHT), { status: 200 }));

    render(<App />);

    await user.type(screen.getByLabelText("Unified Diff"), VALID_PATCH);
    await user.click(screen.getByRole("button", { name: "检查输入就绪度" }));

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/reviews/preflight",
      expect.objectContaining({ method: "POST" }),
    );
    expect(await screen.findByText("L3 · 仅基于 Diff 审阅")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "开始分析" })).toBeDisabled();
  });

  it("L0 时保持开始分析按钮禁用", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          ...L3_PREFLIGHT,
          inputLevel: "L0",
          missingInformation: ["需要有效 Diff。"],
        }),
        { status: 200 },
      ),
    );

    render(<App />);

    await user.click(screen.getByRole("button", { name: "检查输入就绪度" }));
    expect(await screen.findByText("输入需要补充")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "开始分析" })).toBeDisabled();
  });

  it("远程分析需要用户明确授权", async () => {
    const user = userEvent.setup();
    const fetchMock = vi
      .spyOn(window, "fetch")
      .mockResolvedValue(new Response(JSON.stringify(L3_PREFLIGHT), { status: 200 }));

    render(<App />);

    await user.click(
      screen.getByRole("checkbox", {
        name: /我同意将本次审阅输入发送给已配置的远程模型/i,
      }),
    );
    await user.click(screen.getByRole("button", { name: "检查输入就绪度" }));

    const [, init] = fetchMock.mock.calls[0];
    expect(JSON.parse(String(init?.body))).toMatchObject({
      executionMode: "remote",
      remoteModelConsent: true,
    });
  });

  it("页面不再展示本地模型入口，只保留远程授权", () => {
    render(<App />);

    expect(screen.getByText("模型授权")).toBeInTheDocument();
    expect(screen.queryByText(/本地模型/)).not.toBeInTheDocument();
    expect(
      screen.getByRole("checkbox", {
        name: /我同意将本次审阅输入发送给已配置的远程模型/i,
      }),
    ).toBeInTheDocument();
  });

  it("勾选远程授权后，才能创建审阅", async () => {
    const user = userEvent.setup();
    const fetchMock = vi
      .spyOn(window, "fetch")
      .mockResolvedValueOnce(new Response(JSON.stringify(L3_PREFLIGHT), { status: 200 }))
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ reviewId: "review-123" }), { status: 202 }),
      );

    render(<App />);

    await user.type(screen.getByLabelText("Unified Diff"), VALID_PATCH);
    await user.click(
      screen.getByRole("checkbox", {
        name: /我同意将本次审阅输入发送给已配置的远程模型/i,
      }),
    );
    await user.click(screen.getByRole("button", { name: "检查输入就绪度" }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "开始分析" })).toBeEnabled();
    });
    await user.click(screen.getByRole("button", { name: "开始分析" }));

    expect(fetchMock).toHaveBeenNthCalledWith(
      2,
      "/api/reviews",
      expect.objectContaining({ method: "POST" }),
    );
    expect(window.location.hash).toBe("#reviews/review-123");
  });

  it("页面不再展示实验性代码派生约束", async () => {
    const user = userEvent.setup();
    const fetchMock = vi
      .spyOn(window, "fetch")
      .mockResolvedValue(new Response(JSON.stringify(L3_PREFLIGHT), { status: 200 }));

    render(<App />);

    await user.type(screen.getByLabelText("Unified Diff"), VALID_PATCH);
    expect(screen.queryByText(/启用实验性代码派生约束/)).not.toBeInTheDocument();

    await user.click(
      screen.getByRole("checkbox", {
        name: /我同意将本次审阅输入发送给已配置的远程模型/i,
      }),
    );
    await user.click(screen.getByRole("button", { name: "检查输入就绪度" }));

    const [, init] = fetchMock.mock.calls[0];
    expect(JSON.parse(String(init?.body))).toMatchObject({
      executionMode: "remote",
      remoteModelConsent: true,
    });
    expect(JSON.parse(String(init?.body))).not.toHaveProperty("includeCodeSemantics");
  });

  it("变更需求来源后要重新检查", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "fetch").mockResolvedValue(
      new Response(JSON.stringify(L3_PREFLIGHT), { status: 200 }),
    );

    render(<App />);

    await user.type(screen.getByLabelText("Unified Diff"), VALID_PATCH);
    await user.click(
      screen.getByRole("checkbox", {
        name: /我同意将本次审阅输入发送给已配置的远程模型/i,
      }),
    );
    await user.click(screen.getByRole("button", { name: "检查输入就绪度" }));
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "开始分析" })).toBeEnabled();
    });
    await user.click(screen.getByRole("button", { name: /添加来源/ }));
    await user.type(screen.getByRole("textbox", { name: "内容" }), "退款授权要求");
    expect(screen.getByRole("button", { name: "开始分析" })).toBeDisabled();
  });

  it("公开回放不调用本地 API", async () => {
    window.location.hash = "replay/case-003";
    const fetchMock = vi.spyOn(window, "fetch");

    render(<App />);

    expect(await screen.findByText("示例结果")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "审阅结果" })).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });

  it("刷新后会恢复未提交的本地草稿，但不恢复远程授权", async () => {
    const user = userEvent.setup();
    const first = render(<App />);

    await user.type(screen.getByLabelText(/PR 标题/), "订单促销规则");
    await user.type(screen.getByLabelText("Unified Diff"), VALID_PATCH);
    await user.click(
      screen.getByRole("checkbox", {
        name: /我同意将本次审阅输入发送给已配置的远程模型/i,
      }),
    );

    first.unmount();
    cleanup();
    render(<App />);

    expect(screen.getByLabelText(/PR 标题/)).toHaveValue("订单促销规则");
    expect(screen.getByLabelText("Unified Diff")).toHaveValue(VALID_PATCH);
    expect(
      screen.getByRole("checkbox", {
        name: /我同意将本次审阅输入发送给已配置的远程模型/i,
      }),
    ).not.toBeChecked();
  });
});
