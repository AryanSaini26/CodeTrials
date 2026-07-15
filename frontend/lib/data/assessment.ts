// Bundled source-free `local_demo` / `pilot_candidate` AI Coding Agent Security Assessment fixtures.
// Deterministic; no external calls. Mirrors the backend pilot/assessment pipeline: categories,
// buckets, and hashes only — never source, diffs, prompts, logs, traces, tool i/o, paths,
// repo/branch/org names, URLs, emails, usernames, secrets, tokens, private keys, or fake claims.

import type { ProofStatus, RiskBucket } from "@/lib/design/tokens";

export type ReviewStatus =
  | "new"
  | "triaged"
  | "accepted_risk"
  | "needs_fix"
  | "false_positive"
  | "fixed"
  | "deferred"
  | "insufficient_evidence";

export interface WorkflowStep {
  key: string;
  label: string;
  detail: string;
  phase_bucket: string;
}

export interface ConnectorStatus {
  evidence_source_category: string;
  required: boolean;
  connection_status_bucket: string;
}

export interface AssessmentFinding {
  finding_hash: string;
  source_system_category: string;
  finding_category: string;
  risk_bucket: RiskBucket;
  priority_bucket: RiskBucket;
  remediation_category: string;
  owner_category: string;
  review_status_bucket: ReviewStatus;
}

export interface AssessmentDemo {
  assessment_hash: string;
  deployment_mode_bucket: string;
  privacy_profile: string;
  install_mode_bucket: string;
  workflow: WorkflowStep[];
  connectors: ConnectorStatus[];
  run: { state: string; modules_ran: number; module_count: number };
  findings: AssessmentFinding[];
  remediation: { window: string; remediation_category: string; priority_bucket: RiskBucket }[];
  proof: { proof_status: ProofStatus; signature: string; covered: { name: string; hash: string }[] };
  security_review: { document_count: number; hash: string };
  success: {
    success_state: string;
    renewal_signal_bucket: string;
    metrics: { name: string; bucket: string }[];
  };
  next_actions: string[];
}

export const assessmentDemo: AssessmentDemo = {
  assessment_hash: "asmt_9c3e71b4f0a2",
  deployment_mode_bucket: "local_self_hosted",
  privacy_profile: "source_free",
  install_mode_bucket: "docker_compose",
  workflow: [
    { key: "scope", label: "Scope", detail: "8 evidence source categories enabled",
      phase_bucket: "scope" },
    { key: "connect", label: "Connect", detail: "required connectors validated",
      phase_bucket: "connect" },
    { key: "run", label: "Run", detail: "7/7 modules orchestrated", phase_bucket: "run" },
    { key: "review", label: "Review findings", detail: "critical findings triaged",
      phase_bucket: "review" },
    { key: "remediate", label: "Remediate", detail: "7/30/60-day roadmap",
      phase_bucket: "remediation" },
    { key: "report", label: "Report", detail: "buyer-ready report + executive summary",
      phase_bucket: "report" },
    { key: "proof", label: "Proof", detail: "signed assessment proof", phase_bucket: "evidence" },
    { key: "renew", label: "Renew", detail: "continuous monitoring proposal",
      phase_bucket: "renewal" },
  ],
  connectors: [
    { evidence_source_category: "github_app", required: true,
      connection_status_bucket: "validated" },
    { evidence_source_category: "github_actions", required: false,
      connection_status_bucket: "validated" },
    { evidence_source_category: "scanner_evidence", required: false,
      connection_status_bucket: "configured" },
    { evidence_source_category: "mcp_inventory", required: false,
      connection_status_bucket: "validated" },
    { evidence_source_category: "agent_identity", required: true,
      connection_status_bucket: "validated" },
    { evidence_source_category: "control_tower", required: true,
      connection_status_bucket: "validated" },
    { evidence_source_category: "exposure", required: false,
      connection_status_bucket: "validated" },
    { evidence_source_category: "trust_center", required: false,
      connection_status_bucket: "optional_missing" },
    { evidence_source_category: "adr", required: false,
      connection_status_bucket: "optional_missing" },
    { evidence_source_category: "gateway", required: false,
      connection_status_bucket: "validated" },
    { evidence_source_category: "evidence_router", required: false,
      connection_status_bucket: "validated" },
  ],
  run: { state: "assessment_complete", modules_ran: 7, module_count: 7 },
  findings: [
    { finding_hash: "afind_1a2b3c", source_system_category: "exposure",
      finding_category: "critical_exposure_path", risk_bucket: "critical",
      priority_bucket: "critical", remediation_category: "reduce_agent_scope",
      owner_category: "security_team", review_status_bucket: "needs_fix" },
    { finding_hash: "afind_4d5e6f", source_system_category: "change",
      finding_category: "proof_failure", risk_bucket: "critical", priority_bucket: "critical",
      remediation_category: "require_proof_before_merge", owner_category: "appsec_team",
      review_status_bucket: "triaged" },
    { finding_hash: "afind_7g8h9i", source_system_category: "mcp_trust",
      finding_category: "untrusted_mcp_tool", risk_bucket: "high", priority_bucket: "high",
      remediation_category: "remove_untrusted_tool", owner_category: "appsec_team",
      review_status_bucket: "new" },
    { finding_hash: "afind_0j1k2l", source_system_category: "identity",
      finding_category: "stale_authorization", risk_bucket: "high", priority_bucket: "high",
      remediation_category: "expire_stale_authorization", owner_category: "platform_team",
      review_status_bucket: "accepted_risk" },
  ],
  remediation: [
    { window: "first_7_days", remediation_category: "require_proof_before_merge",
      priority_bucket: "critical" },
    { window: "first_7_days", remediation_category: "reduce_agent_scope",
      priority_bucket: "critical" },
    { window: "first_30_days", remediation_category: "remove_untrusted_tool",
      priority_bucket: "high" },
    { window: "first_30_days", remediation_category: "expire_stale_authorization",
      priority_bucket: "high" },
  ],
  proof: {
    proof_status: "valid",
    signature: "asig_a4d2c9018f3b",
    covered: [
      { name: "run", hash: "arun_5e0d" },
      { name: "findings", hash: "afnd_2c9a" },
      { name: "evidence_bundle", hash: "aevd_9b7c" },
    ],
  },
  security_review: { document_count: 18, hash: "asr_6c5b4a" },
  success: {
    success_state: "renewal_candidate",
    renewal_signal_bucket: "strong",
    metrics: [
      { name: "critical_findings_bucket", bucket: "few" },
      { name: "control_failures_bucket", bucket: "few" },
      { name: "proof_coverage_bucket", bucket: "high" },
      { name: "findings_reviewed_bucket", bucket: "several" },
      { name: "renewal_signal_bucket", bucket: "strong" },
    ],
  },
  next_actions: [
    "review_remaining_new_findings",
    "verify_assessment_proof",
    "share_security_review_package",
    "propose_continuous_monitoring_pilot",
  ],
};

export const assessmentReportSummary = `## CodeTrials AI Coding Agent Security Assessment

- Scope: \`ai_coding_agent_security_assessment\`
- Deployment: \`local_self_hosted\`
- Privacy: \`source_free\`
- Proof: \`assessment_proof_valid\`

### Top risks

- \`critical_exposure_path\` (priority \`critical\`)
- \`proof_failure\` (priority \`critical\`)
- \`untrusted_mcp_tool\` (priority \`high\`)

Source-free: categories, buckets, and hashes only. No fabricated customer, revenue, compliance, or ROI claims. local_demo / pilot_candidate.
`;
