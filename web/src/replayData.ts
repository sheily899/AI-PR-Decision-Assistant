import type { Detail } from "./ReviewDetail";

export interface ReplayCase {
  id: string;
  title: string;
  sourceUrl: string;
  detail: Detail;
}

export const REPLAY_CASES: ReplayCase[] = [{
  id: "case-001",
  title: "Python 3 SensorData 迁移",
  sourceUrl: "https://github.com/ScanNet/ScanNet/pull/27",
  detail: {
    reviewId: "replay-case-001", status: "complete", inputLevel: "L2", limitations: ["这是预先生成的公开示例；不会调用模型，也不会读取你的本地仓库。"], briefAvailable: false,
    events: [
      { sequence: 1, status: "complete", phase: "requirement_interpretation", message: "已理解 Python 3 迁移目标。" },
      { sequence: 2, status: "complete", phase: "change_mapping", message: "已定位与字节处理和打印语句相关的改动。" },
      { sequence: 3, status: "complete", phase: "risk_synthesis", message: "已根据证据整理需要确认的问题。" },
      { sequence: 4, status: "complete", phase: "complete", message: "示例结果已准备完成。" },
    ],
    requirements: [{ requirementId: "REQ-001", statement: "SensorData loading and export paths should use Python 3-compatible byte and print semantics.", confidence: 0.82, basis: "inferred", acceptanceCriteria: ["Binary payloads remain bytes after loading.", "Export paths use Python 3 print calls."] }],
    mapping: {
      claims: [{ value: "Sensor binary joins switch from text strings to bytes, while invalid compression types now raise ValueError.", confidence: 0.84, basis: "inferred", evidenceIds: ["EV-001"] }, { value: "Export helpers replace Python 2 print statements with Python 3 print calls.", confidence: 0.81, basis: "inferred", evidenceIds: ["EV-002"] }],
      evidence: [{ evidenceId: "EV-001", filePath: "SensReader/python/SensorData.py", lineStart: 15, lineEnd: 56, source: "diff", excerpt: "-    self.color_data = ''.join(...)\n+    self.color_data = b''.join(...)\n-       raise\n+       raise ValueError(\"invalid type\")" }, { evidenceId: "EV-002", filePath: "SensReader/python/SensorData.py", lineStart: 76, lineEnd: 116, source: "diff", excerpt: "-    print 'exporting', len(self.frames)//frame_skip\n+    print('exporting', len(self.frames)//frame_skip)" }], coverageStatus: "partially evidenced", omittedFiles: [],
    },
    focus: [{ focusId: "FOCUS-001", statement: "Verify byte consumers after the migration.", confidence: 0.78, basis: "inferred", evidenceIds: ["EV-001"], reviewerQuestion: "Do all consumers of color_data, depth_data, and sensor_name expect bytes after the Python 3 migration?", counterEvidence: ["The replay contains only the PR Diff, not all downstream call sites."], reviewStatus: "open", attentionPriority: "P1", securitySeverity: "not_applicable" }, { focusId: "FOCUS-002", statement: "Verify remaining Python 2 print syntax in export paths.", confidence: 0.75, basis: "inferred", evidenceIds: ["EV-002"], reviewerQuestion: "Do the converted export methods cover every remaining Python 2 print statement in this script?", counterEvidence: ["The bounded Diff cannot prove absence outside the shown file."], reviewStatus: "open", attentionPriority: "P2", securitySeverity: "not_applicable" }],
    codeDerivedConstraints: [], trace: [{ sequence: 1, action: "final", toolName: null, reason: "公开示例使用预生成结果。", schemaValid: true, repairRetry: false, policyResult: "not_applicable", toolResultSummary: null }],
  },
}];

export function replayCaseFromHash(): ReplayCase | null {
  const match = window.location.hash.match(/^#replay\/([^/]+)$/);
  return match ? REPLAY_CASES.find((item) => item.id === decodeURIComponent(match[1])) ?? null : null;
}
