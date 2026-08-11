import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { ReviewDetail } from "./ReviewDetail";

const completedDetail = {
  reviewId: "review-1", status: "complete", inputLevel: "L1", limitations: [], briefAvailable: true,
  events: [{ sequence: 1, status: "complete", phase: "complete", message: "Analysis completed." }],
  requirements: [{ requirementId: "REQ-001", statement: "Only administrators may refund.", confidence: .9, basis: "explicit", acceptanceCriteria: ["Given a user; when a refund is requested; then deny it."] }],
  mapping: { claims: [{ value: "refund delegates to the order.", confidence: .8, basis: "inferred", evidenceIds: ["EV-1"] }], evidence: [{ evidenceId: "EV-1", filePath: "service.py", lineStart: 2, lineEnd: 2, source: "diff", excerpt: "@@ -1 +1,2 @@\n+    return order.refund()" }], coverageStatus: "covered", omittedFiles: [] },
  codeDerivedConstraints: [{ constraintId: "CDC-001", statement: "The helper returns bytes.", confidence: .92, evidenceIds: ["EV-1"], rationale: "The return value is encoded before returning." }],
  focus: [{ focusId: "FOCUS-001", statement: "Verify authorization.", confidence: .8, basis: "inferred", evidenceIds: ["EV-1"], reviewerQuestion: "Does every entry point validate administrator access?", counterEvidence: ["No nearby guard was observed."], reviewStatus: "passed", attentionPriority: "P1", securitySeverity: "high" }],
  trace: [{ sequence: 1, action: "final", toolName: null, reason: "Mapped the changed function.", schemaValid: true, repairRetry: false, policyResult: "not_applicable", toolResultSummary: null }],
};

describe("ReviewDetail", () => {
  beforeEach(() => vi.restoreAllMocks());
  afterEach(() => cleanup());

  it("renders a reviewer-facing completed workspace and opens Diff evidence", async () => {
    const user = userEvent.setup();
    vi.spyOn(window, "fetch").mockResolvedValue(new Response(JSON.stringify(completedDetail), { status: 200 }));
    render(<ReviewDetail reviewId="review-1" onBack={vi.fn()} />);

    expect(await screen.findByText("Review decision brief")).toBeInTheDocument();
    expect(screen.getByText("Only administrators may refund.")).toBeInTheDocument();
    expect(screen.getByText("Security: high")).toBeInTheDocument();
    expect(screen.getByText("Code-derived constraints")).toBeInTheDocument();
    expect(screen.getByText("The helper returns bytes.")).toBeInTheDocument();
    await user.click(screen.getAllByRole("button", { name: /service\.py:2/ })[0]);
    expect(screen.getByRole("dialog", { name: "Code evidence" })).toHaveTextContent("return order.refund()");
  });

  it("discloses a conservative degradation instead of rendering a successful conclusion", async () => {
    vi.spyOn(window, "fetch").mockResolvedValue(new Response(JSON.stringify({ ...completedDetail, status: "conservative_degradation", briefAvailable: false, limitations: ["A required artifact could not be validated."], requirements: [], mapping: { claims: [], evidence: [], coverageStatus: null, omittedFiles: [] }, focus: [], trace: [] }), { status: 200 }));
    render(<ReviewDetail reviewId="review-2" onBack={vi.fn()} />);

    expect(await screen.findByText("Review output is deliberately limited")).toBeInTheDocument();
    expect(screen.getByText("A required artifact could not be validated.")).toBeInTheDocument();
    expect(screen.queryByText("Top review focus")).not.toBeInTheDocument();
  });

  it("shows a safe failure state when the local analysis fails", async () => {
    vi.spyOn(window, "fetch").mockResolvedValue(new Response(JSON.stringify({ ...completedDetail, status: "failed", briefAvailable: false, limitations: ["The local analysis runtime was unavailable."], requirements: [], mapping: { claims: [], evidence: [], coverageStatus: null, omittedFiles: [] }, focus: [], trace: [] }), { status: 200 }));
    render(<ReviewDetail reviewId="review-3" onBack={vi.fn()} />);

    expect(await screen.findByText("Analysis did not complete")).toBeInTheDocument();
  });
});
