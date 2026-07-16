// Bundled source-free `local_demo` AI Agent Assurance Contract fixtures. Deterministic; no external
// calls. Mirrors the backend contract pipeline: objective categories, result statuses, buckets, and
// hashes only — never source, diffs, prompts, logs, repo names, URLs, identities, or secrets.

import type { ProofStatus } from "@/lib/design/tokens";

export type ObjectiveStatus =
  | "met"
  | "at_risk"
  | "breached"
  | "insufficient_evidence"
  | "not_applicable";

export type ContractStatus =
  | "healthy"
  | "at_risk"
  | "breached"
  | "insufficient_evidence"
  | "expired";

export interface ContractObjective {
  objective_id: string;
  category: string;
  status: ObjectiveStatus;
  severity_bucket: string;
  confidence_bucket: string;
  evidence_freshness: string;
}

export interface LedgerPoint {
  period_bucket: string;
  contract_status: ContractStatus;
}

export interface ContractsDemo {
  contract_id: string;
  profile: string;
  contract_status: ContractStatus;
  term: { start: string; end: string; review_frequency: string };
  objective_summary: { met: number; at_risk: number; breached: number; insufficient: number };
  objectives: ContractObjective[];
  trend: { direction: string; categories: string[]; history: LedgerPoint[] };
  exceptions: { objective_category: string; risk_acceptance_bucket: string; expiry_date: string;
    approval_category: string }[];
  remediation: { objective_id: string; category: string; status: string; severity_bucket: string }[];
  proof: { proof_status: ProofStatus; signature: string; manifest_hash: string;
    covered: { name: string; hash: string }[] };
  renewal: { renewal_state: string; run_count: number;
    expansion_options: { expansion_category: string; basis: string }[] };
  next_actions: string[];
}

export const contractsDemo: ContractsDemo = {
  contract_id: "contract_9c3e71b4f0a2",
  profile: "continuous-assurance",
  contract_status: "at_risk",
  term: { start: "2026-08-01", end: "2027-07-31", review_frequency: "monthly" },
  objective_summary: { met: 9, at_risk: 1, breached: 1, insufficient: 1 },
  objectives: [
    { objective_id: "CT-AUTH-001", category: "agent_authorization", status: "met",
      severity_bucket: "low", confidence_bucket: "high", evidence_freshness: "current" },
    { objective_id: "CT-CHANGE-001", category: "agentic_change", status: "at_risk",
      severity_bucket: "high", confidence_bucket: "high", evidence_freshness: "current" },
    { objective_id: "CT-EXPO-001", category: "exposure_path", status: "breached",
      severity_bucket: "critical", confidence_bucket: "high", evidence_freshness: "current" },
    { objective_id: "CT-SCAN-001", category: "scanner_evidence", status: "insufficient_evidence",
      severity_bucket: "medium", confidence_bucket: "unknown", evidence_freshness: "missing" },
    { objective_id: "CT-MCP-001", category: "mcp_trust", status: "met",
      severity_bucket: "low", confidence_bucket: "high", evidence_freshness: "current" },
    { objective_id: "CT-CTRL-001", category: "control_validation", status: "met",
      severity_bucket: "low", confidence_bucket: "high", evidence_freshness: "current" },
  ],
  trend: {
    direction: "degraded",
    categories: ["degraded", "newly_breached"],
    history: [
      { period_bucket: "w-3", contract_status: "healthy" },
      { period_bucket: "w-2", contract_status: "healthy" },
      { period_bucket: "w-1", contract_status: "at_risk" },
      { period_bucket: "now", contract_status: "breached" },
    ],
  },
  exceptions: [
    { objective_category: "mcp_permission", risk_acceptance_bucket: "medium",
      expiry_date: "2026-11-01", approval_category: "jointly_approved" },
  ],
  remediation: [
    { objective_id: "CT-EXPO-001", category: "exposure_path", status: "planned",
      severity_bucket: "critical" },
    { objective_id: "CT-CHANGE-001", category: "agentic_change", status: "in_progress",
      severity_bucket: "high" },
  ],
  proof: {
    proof_status: "valid",
    signature: "ctsig_a4d2c9018f3b",
    manifest_hash: "ctman_5e0d72a1",
    covered: [
      { name: "result", hash: "ctres_2c9a" },
      { name: "compiled_plan", hash: "ctplan_9b7c" },
      { name: "previous_run", hash: "ctprev_6c5b" },
    ],
  },
  renewal: {
    renewal_state: "candidate",
    run_count: 4,
    expansion_options: [
      { expansion_category: "add_identity_coverage", basis: "surface_not_currently_covered" },
      { expansion_category: "add_exposure_coverage", basis: "surface_not_currently_covered" },
    ],
  },
  next_actions: [
    "remediate_breached_exposure_objective",
    "refresh_missing_scanner_evidence",
    "verify_assurance_proof",
    "review_renewal_readiness",
  ],
};

export const contractProofComment = `## CodeTrials Continuous Assurance — weekly evaluation

- Contract status: \`at_risk\`
- Objectives: 9 met · 1 at risk · 1 breached · 1 insufficient
- Trend: \`degraded\`
- Proof: \`valid\`

Source-free: objective categories, result statuses, buckets, and hashes only. No source, prompts, logs, diffs, identities, or secrets. local_demo.
`;
