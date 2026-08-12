import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { App } from "./App";

const VALID_PATCH = `diff --git a/service.py b/service.py
--- a/service.py
+++ b/service.py
@@ -1 +1,2 @@
 def refund(order):
+    return order.refund()
`;

describe("App", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.location.hash = "new-review";
  });

  it("sends only user-provided inputs to the local preflight endpoint", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.spyOn(window, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          inputLevel: "L3",
          capabilities: ["summarize_changes", "synthesize_review_focus"],
          missingInformation: [],
          safeRecommendations: [],
          repository: null,
        }),
        { status: 200 },
      ),
    );
    render(<App />);

    await user.type(screen.getByLabelText("Unified Diff"), VALID_PATCH);
    await user.click(screen.getByRole("button", { name: "Check readiness" }));

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/reviews/preflight",
      expect.objectContaining({ method: "POST" }),
    );
    expect(await screen.findByText("L3 · Diff-only review")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Start review" })).toBeEnabled();
  });

  it("keeps review start blocked when preflight reports L0", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          inputLevel: "L0",
          capabilities: [],
          missingInformation: ["A valid unified Diff is required."],
          safeRecommendations: ["Provide a parseable unified Diff."],
          repository: null,
        }),
        { status: 200 },
      ),
    );
    render(<App />);

    await user.click(screen.getByRole("button", { name: "Check readiness" }));

    expect(await screen.findByText("Input needs attention")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Start review" })).toBeDisabled();
  });

  it("requires an explicit consent control before marking a remote run as approved", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.spyOn(window, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          inputLevel: "L3",
          capabilities: ["summarize_changes"],
          missingInformation: [],
          safeRecommendations: [],
          repository: null,
        }),
        { status: 200 },
      ),
    );
    render(<App />);

    await user.click(screen.getByRole("radio", { name: "Remote provider" }));
    const consent = screen.getByRole("checkbox", { name: /I approve sending/i });
    expect(consent).not.toBeChecked();
    await user.click(consent);
    await user.click(screen.getByRole("button", { name: "Check readiness" }));

    const [, init] = fetchMock.mock.calls[0];
    expect(JSON.parse(String(init?.body))).toMatchObject({
      executionMode: "remote",
      remoteModelConsent: true,
    });
  });

  it("defaults to the available remote provider and disables the unconfigured local option", () => {
    render(<App />);

    expect(screen.getByRole("radio", { name: /Local provider.*Not configured/i })).toBeDisabled();
    expect(screen.getByRole("radio", { name: "Remote provider" })).toBeChecked();
    expect(screen.getByRole("checkbox", { name: /I approve sending/i })).not.toBeChecked();
  });

  it("creates a review only after an L1-L3 readiness result", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.spyOn(window, "fetch")
      .mockResolvedValueOnce(new Response(JSON.stringify({
        inputLevel: "L3", capabilities: ["summarize_changes"], missingInformation: [], safeRecommendations: [],
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ reviewId: "review-123" }), { status: 202 }));
    render(<App />);

    await user.type(screen.getByLabelText("Unified Diff"), VALID_PATCH);
    await user.click(screen.getByRole("button", { name: "Check readiness" }));
    await user.click(await screen.findByRole("button", { name: "Start review" }));

    expect(fetchMock).toHaveBeenCalledWith("/api/reviews", expect.objectContaining({ method: "POST" }));
    expect(window.location.hash).toBe("#reviews/review-123");
  });

  it("keeps code-derived constraints off by default and sends the explicit opt-in", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.spyOn(window, "fetch")
      .mockResolvedValueOnce(new Response(JSON.stringify({
        inputLevel: "L3", capabilities: ["summarize_changes"], missingInformation: [], safeRecommendations: [],
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({
        inputLevel: "L3", capabilities: ["summarize_changes"], missingInformation: [], safeRecommendations: [],
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ reviewId: "review-experimental" }), { status: 202 }));
    render(<App />);

    await user.type(screen.getByLabelText("Unified Diff"), VALID_PATCH);
    expect(screen.getByRole("checkbox", { name: /Enable experimental code-derived constraints/i })).not.toBeChecked();
    await user.click(screen.getByRole("button", { name: "Check readiness" }));
    await user.click(screen.getByRole("checkbox", { name: /Enable experimental code-derived constraints/i }));
    await user.click(screen.getByRole("button", { name: "Check readiness" }));
    await user.click(await screen.findByRole("button", { name: "Start review" }));

    const [, init] = fetchMock.mock.calls[2];
    expect(JSON.parse(String(init?.body))).toMatchObject({ includeCodeSemantics: true });
  });

  it("routes a newly created review to its live detail workspace", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "fetch")
      .mockResolvedValueOnce(new Response(JSON.stringify({
        inputLevel: "L3", capabilities: ["summarize_changes"], missingInformation: [], safeRecommendations: [],
      }), { status: 200 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ reviewId: "review-456", status: "running" }), { status: 202 }));
    render(<App />);

    await user.type(screen.getByLabelText("Unified Diff"), VALID_PATCH);
    await user.click(screen.getByRole("button", { name: "Check readiness" }));
    await user.click(await screen.findByRole("button", { name: "Start review" }));

    expect(window.location.hash).toBe("#reviews/review-456");
  });

  it("requires a new readiness check after changing a requirement source", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "fetch").mockResolvedValue(new Response(JSON.stringify({
      inputLevel: "L3", capabilities: ["summarize_changes"], missingInformation: [], safeRecommendations: [],
    }), { status: 200 }));
    render(<App />);

    await user.type(screen.getByLabelText("Unified Diff"), VALID_PATCH);
    await user.click(screen.getByRole("button", { name: "Check readiness" }));
    expect(await screen.findByRole("button", { name: "Start review" })).toBeEnabled();
    await user.click(screen.getByRole("button", { name: /Add source/ }));
    await user.type(screen.getByRole("textbox", { name: "Content" }), "Refund authorization requirement");

    expect(screen.getByRole("button", { name: "Start review" })).toBeDisabled();
  });

  it("opens a public replay without calling the local API", async () => {
    window.location.hash = "replay/case-001";
    const fetchMock = vi.spyOn(window, "fetch");

    render(<App />);

    expect(await screen.findByText(/PUBLIC REPLAY/)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Review decision brief" })).toBeInTheDocument();
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
