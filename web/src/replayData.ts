import type { Detail } from "./ReviewDetail";

export interface ReplayCase {
  id: string;
  title: string;
  sourceUrl: string;
  detail: Detail;
}

export const REPLAY_CASES: ReplayCase[] = [{
  id: "case-001",
  title: "Python 3 SensorData migration",
  sourceUrl: "https://github.com/ScanNet/ScanNet/pull/27",
  detail: {
    reviewId: "replay-case-001", status: "complete", inputLevel: "L2", limitations: ["Public, precomputed fixture. This replay does not call a model or inspect a local repository."], briefAvailable: false,
    events: [
      { sequence: 1, status: "complete", phase: "requirement_interpretation", message: "Interpreted the supplied Python 3 migration description." },
      { sequence: 2, status: "complete", phase: "change_mapping", message: "Mapped binary-data and print changes to the supplied Diff." },
      { sequence: 3, status: "complete", phase: "risk_synthesis", message: "Prepared reviewer questions from validated evidence." },
      { sequence: 4, status: "complete", phase: "complete", message: "Precomputed Decision Brief ready." },
    ],
    requirements: [{ requirementId: "REQ-001", statement: "SensorData loading and export paths should use Python 3-compatible byte and print semantics.", confidence: 0.82, basis: "inferred", acceptanceCriteria: ["Binary payloads remain bytes after loading.", "Export paths use Python 3 print calls."] }],
    mapping: {
      claims: [{ value: "Sensor binary joins switch from text strings to bytes, while invalid compression types now raise ValueError.", confidence: 0.84, basis: "inferred", evidenceIds: ["EV-001"] }, { value: "Export helpers replace Python 2 print statements with Python 3 print calls.", confidence: 0.81, basis: "inferred", evidenceIds: ["EV-002"] }],
      evidence: [{ evidenceId: "EV-001", filePath: "SensReader/python/SensorData.py", lineStart: 15, lineEnd: 56, source: "diff", excerpt: "-    self.color_data = ''.join(...)\n+    self.color_data = b''.join(...)\n-       raise\n+       raise ValueError(\"invalid type\")" }, { evidenceId: "EV-002", filePath: "SensReader/python/SensorData.py", lineStart: 76, lineEnd: 116, source: "diff", excerpt: "-    print 'exporting', len(self.frames)//frame_skip\n+    print('exporting', len(self.frames)//frame_skip)" }], coverageStatus: "partially evidenced", omittedFiles: [],
    },
    focus: [{ focusId: "FOCUS-001", statement: "Verify byte consumers after the migration.", confidence: 0.78, basis: "inferred", evidenceIds: ["EV-001"], reviewerQuestion: "Do all consumers of color_data, depth_data, and sensor_name expect bytes after the Python 3 migration?", counterEvidence: ["The replay contains only the PR Diff, not all downstream call sites."], reviewStatus: "open", attentionPriority: "P1", securitySeverity: "not_applicable" }, { focusId: "FOCUS-002", statement: "Verify remaining Python 2 print syntax in export paths.", confidence: 0.75, basis: "inferred", evidenceIds: ["EV-002"], reviewerQuestion: "Do the converted export methods cover every remaining Python 2 print statement in this script?", counterEvidence: ["The bounded Diff cannot prove absence outside the shown file."], reviewStatus: "open", attentionPriority: "P2", securitySeverity: "not_applicable" }],
    codeDerivedConstraints: [], trace: [{ sequence: 1, action: "final", toolName: null, reason: "Precomputed replay artifact; no live model call.", schemaValid: true, repairRetry: false, policyResult: "not_applicable", toolResultSummary: null }],
  },
}];

export function replayCaseFromHash(): ReplayCase | null {
  const match = window.location.hash.match(/^#replay\/([^/]+)$/);
  return match ? REPLAY_CASES.find((item) => item.id === decodeURIComponent(match[1])) ?? null : null;
}
