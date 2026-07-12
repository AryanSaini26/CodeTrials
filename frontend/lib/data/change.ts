// Bundled source-free `local_demo` change assurance fixtures. Deterministic; no external calls.
// Mirrors the backend change pipeline output (mcp-network-tool-review scenario): categories,
// buckets, and hashes only — never code, diffs, prompts, logs, paths, repo names, URLs, or secrets.

import type { ProofStatus, RiskBucket } from "@/lib/design/tokens";

export type Recommendation =
  | "approve_with_evidence"
  | "require_human_review"
  | "block_until_fixed"
  | "insufficient_evidence";

export interface ScannerEvidence {
  scanner_category: string;
  scanner_status_bucket: "passed" | "failed" | "warning" | "error" | "missing" | "unknown";
  highest_severity_bucket: RiskBucket;
  issue_count_bucket: "none" | "few" | "several" | "many" | "unknown";
}

export interface ChangeDemo {
  change_hash: string;
  pr_hash: string;
  agent_category: string;
  change_type_category: string;
  change_size_bucket: string;
  ci_status_bucket: string;
  recommendation: Recommendation;
  decision_state: string;
  confidence_bucket: RiskBucket;
  scanners: ScannerEvidence[];
  scanner_overall: "passed" | "failed" | "warning" | "missing";
  context: {
    mcp_posture_bucket: RiskBucket;
    gateway_decision_bucket: string;
    adr_detection_bucket: string;
    trust_gap_bucket: string;
    tool_categories: string[];
    permission_categories: string[];
    linked_proof_hashes: string[];
  };
  conflicts: {
    present: boolean;
    overall_bucket: RiskBucket;
    same_agent_overlap_bucket: RiskBucket;
    cross_agent_overlap_bucket: RiskBucket;
    dependency_conflict_bucket: RiskBucket;
    ci_conflict_bucket: RiskBucket;
  };
  policy: {
    review_signals: string[];
    blocking_signals: string[];
    insufficient_reasons: string[];
  };
  proof: {
    proof_id: string;
    status: ProofStatus;
    artifact_hashes: { name: string; hash: string }[];
  };
  check_conclusion: "success" | "action_required" | "failure" | "neutral";
}

export const changeDemo: ChangeDemo = {
  change_hash: "ctchg_9f2a4c71b0e8",
  pr_hash: "ctpr_3b71e0d94af2",
  agent_category: "claude_code",
  change_type_category: "bugfix",
  change_size_bucket: "medium",
  ci_status_bucket: "passed",
  recommendation: "require_human_review",
  decision_state: "change_requires_review",
  confidence_bucket: "medium",
  scanners: [
    { scanner_category: "snyk", scanner_status_bucket: "passed", highest_severity_bucket: "unknown", issue_count_bucket: "none" },
    { scanner_category: "sonarqube", scanner_status_bucket: "warning", highest_severity_bucket: "medium", issue_count_bucket: "several" },
    { scanner_category: "semgrep", scanner_status_bucket: "passed", highest_severity_bucket: "low", issue_count_bucket: "few" },
    { scanner_category: "github_code_scanning", scanner_status_bucket: "passed", highest_severity_bucket: "unknown", issue_count_bucket: "none" },
    { scanner_category: "dependabot", scanner_status_bucket: "passed", highest_severity_bucket: "low", issue_count_bucket: "few" },
  ],
  scanner_overall: "warning",
  context: {
    mcp_posture_bucket: "high",
    gateway_decision_bucket: "approval_required",
    adr_detection_bucket: "none",
    trust_gap_bucket: "none",
    tool_categories: ["network", "github"],
    permission_categories: ["network_access", "github_pr_create"],
    linked_proof_hashes: ["ctsensorpf_7ca4ab", "ctgwpf_a17f5b", "ctadrpf_c14e9d", "cttrustpf_88ad20"],
  },
  conflicts: {
    present: false,
    overall_bucket: "low",
    same_agent_overlap_bucket: "low",
    cross_agent_overlap_bucket: "low",
    dependency_conflict_bucket: "low",
    ci_conflict_bucket: "low",
  },
  policy: {
    review_signals: ["mcp_tool_risk", "gateway_decision", "scanner_warning"],
    blocking_signals: [],
    insufficient_reasons: [],
  },
  proof: {
    proof_id: "ctchgpf_7ca4ab67ebb0",
    status: "valid",
    artifact_hashes: [
      { name: "change_record", hash: "sha256:9f2a4c71b0e8" },
      { name: "scanner_evidence", hash: "sha256:a17f5b02c9e1" },
      { name: "agentic_context", hash: "sha256:c14e9d33f720" },
      { name: "policy_decision", hash: "sha256:7ca4ab67ebb0" },
    ],
  },
  check_conclusion: "action_required",
};

export type ChangeGraphKind =
  | "agent"
  | "change"
  | "tool"
  | "scanner"
  | "adr"
  | "trust"
  | "policy"
  | "proof";

export interface ChangeGraphNode {
  id: string;
  kind: ChangeGraphKind;
  label: string;
  category: string;
  status: RiskBucket | ProofStatus | string;
  hash?: string;
  detail: string;
}

export const changeGraph: ChangeGraphNode[] = [
  {
    id: "agent",
    kind: "agent",
    label: "Claude Code",
    category: "agent",
    status: "low",
    detail: "Agent category only — no identity, repo, or user.",
  },
  {
    id: "change",
    kind: "change",
    label: "Agentic change",
    category: "change",
    status: "medium",
    hash: changeDemo.change_hash,
    detail: "A source-free change record: type, size, CI, and hashes only.",
  },
  {
    id: "tool",
    kind: "tool",
    label: "MCP network tool",
    category: "tool / mcp",
    status: "high",
    detail: "Network-capable MCP tool call, MCP posture high.",
  },
  {
    id: "scanner",
    kind: "scanner",
    label: "Scanner evidence",
    category: "scanner status",
    status: "warning",
    detail: "Snyk/Sonar/Semgrep/GitHub/Dependabot status ingested as evidence — not run here.",
  },
  {
    id: "adr",
    kind: "adr",
    label: "ADR detection",
    category: "adr",
    status: "none",
    detail: "No ADR incident correlated for this change.",
  },
  {
    id: "trust",
    kind: "trust",
    label: "Trust gap",
    category: "trust",
    status: "none",
    detail: "No open critical trust gap linked to this change.",
  },
  {
    id: "policy",
    kind: "policy",
    label: "require_human_review",
    category: "policy decision",
    status: "medium",
    detail: "MCP high + gateway approval_required + scanner warning → human review.",
  },
  {
    id: "proof",
    kind: "proof",
    label: "Signed proof",
    category: "proof",
    status: "valid",
    hash: changeDemo.proof.proof_id,
    detail: "A signed proof binds record, scanner evidence, context, and policy — hashes only.",
  },
];

export const changePrComment = `## ⚠️ CodeTrials change assurance: \`require_human_review\`

**Why.** Review signals: mcp_tool_risk, gateway_decision, scanner_warning.

**Evidence summary**
- Scanner evidence: **warning** (highest severity medium)
- Agent / tool / MCP: agent **claude_code**, MCP posture **high**, gateway **approval_required**
- Co-active change risk: **low**
- Trust / ADR: trust gap **none**, ADR **none**
- Proof: **present** · confidence **medium**

**Privacy note.** Source-free — no source code, diffs, prompts, logs, paths, repo names, URLs, or secrets.

**Limitations.** CodeTrials records external scanner status as evidence; it does not run or replace scanners, and makes no confirmed-vulnerability or compliance claim. Data labeled \`local_demo\`.`;
