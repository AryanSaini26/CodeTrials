// Bundled source-free `local_demo` Control Tower fixtures. Deterministic; no external calls.
// Mirrors the backend continuous-monitoring pipeline: categories, buckets, and hashes only — never
// source, diffs, prompts, logs, traces, tool i/o, paths, repo/branch/org names, URLs, emails,
// usernames, secrets, tokens, private keys, SIEM/webhook destinations, cloud ids, or fake claims.

import type { ProofStatus, RiskBucket } from "@/lib/design/tokens";

export type DriftSeverity = "none" | "low" | "medium" | "high" | "critical" | "unknown";
export type ControlStatus =
  | "passing"
  | "warning"
  | "failing"
  | "missing_evidence"
  | "not_applicable"
  | "unknown";
export type SloStatus = "met" | "at_risk" | "breached" | "missing_evidence" | "unknown";

export interface SnapshotPoint {
  period_bucket: string;
  overall_risk_bucket: RiskBucket;
  drift_severity_bucket: DriftSeverity;
  hash: string;
}

export interface ControlTowerDemo {
  snapshot_hash: string;
  previous_snapshot_hash: string;
  period_bucket: string;
  overall_risk_bucket: RiskBucket;
  source_categories_present: string[];
  source_categories_missing: string[];
  drift: {
    worst_severity_bucket: DriftSeverity;
    findings: { drift_category: string; drift_severity_bucket: DriftSeverity }[];
  };
  controls: { control_category: string; status: ControlStatus }[];
  slos: { slo_category: string; status: SloStatus }[];
  trends: { risk_direction: string; categories: string[] };
  triage: { item_count: number; top_priority_bucket: RiskBucket;
    items: { signal_category: string; priority_bucket: RiskBucket; confidence_bucket: string }[] };
  mobilization: { action_count: number;
    actions: { mobilization_category: string; owner_category: string; priority_bucket: RiskBucket }[] };
  alert_preview: { alert_profile: string; severity_bucket: RiskBucket; summary_category: string };
  ticket_preview: { ticket_profile: string; priority_bucket: RiskBucket;
    remediation_categories: string[] };
  history: SnapshotPoint[];
  proof: {
    proof_id: string;
    status: ProofStatus;
    artifact_hashes: { name: string; hash: string }[];
  };
  check_conclusion: "success" | "action_required" | "failure" | "neutral";
}

export const controlTowerDemo: ControlTowerDemo = {
  snapshot_hash: "ctsnap_7c3e91b4f0a2",
  previous_snapshot_hash: "ctsnap_2c9a41e7b8d0",
  period_bucket: "weekly",
  overall_risk_bucket: "high",
  source_categories_present: [
    "exposure", "identity", "mcp_trust", "change", "gateway", "adr", "trust"],
  source_categories_missing: ["live", "sensor", "redteam"],
  drift: {
    worst_severity_bucket: "critical",
    findings: [
      { drift_category: "new_proof_failure", drift_severity_bucket: "critical" },
      { drift_category: "new_untrusted_mcp_tool", drift_severity_bucket: "high" },
      { drift_category: "new_unblocked_exposure_path", drift_severity_bucket: "high" },
      { drift_category: "new_stale_authorization", drift_severity_bucket: "medium" },
    ],
  },
  controls: [
    { control_category: "proof_before_merge", status: "failing" },
    { control_category: "mcp_auth_required", status: "warning" },
    { control_category: "mcp_trusted_tools_only", status: "failing" },
    { control_category: "gateway_policy_enforced", status: "passing" },
    { control_category: "identity_envelope_fresh", status: "warning" },
    { control_category: "authorization_not_expired", status: "passing" },
    { control_category: "no_orphaned_agents", status: "passing" },
    { control_category: "adr_detection_enabled", status: "passing" },
    { control_category: "trust_evidence_fresh", status: "passing" },
    { control_category: "scanner_evidence_present", status: "missing_evidence" },
    { control_category: "live_bridge_config_valid", status: "missing_evidence" },
    { control_category: "privacy_guard_active", status: "passing" },
    { control_category: "fake_claim_guard_active", status: "passing" },
    { control_category: "proof_verification_passing", status: "failing" },
  ],
  slos: [
    { slo_category: "no_critical_unblocked_exposure_paths", status: "breached" },
    { slo_category: "no_stale_high_risk_authorization", status: "at_risk" },
    { slo_category: "no_untrusted_mcp_network_tool", status: "breached" },
    { slo_category: "no_agentic_pr_without_proof", status: "at_risk" },
    { slo_category: "no_failed_scanner_promoted_to_approve", status: "met" },
    { slo_category: "no_proof_older_than_freshness_bucket", status: "met" },
    { slo_category: "all_public_artifacts_source_free", status: "met" },
  ],
  trends: {
    risk_direction: "risk_worsened",
    categories: ["risk_worsened", "evidence_fresh", "proof_stale", "control_degraded"],
  },
  triage: {
    item_count: 5,
    top_priority_bucket: "critical",
    items: [
      { signal_category: "new_proof_failure", priority_bucket: "critical", confidence_bucket: "high" },
      { signal_category: "no_critical_unblocked_exposure_paths", priority_bucket: "critical",
        confidence_bucket: "high" },
      { signal_category: "new_untrusted_mcp_tool", priority_bucket: "high", confidence_bucket: "high" },
      { signal_category: "proof_before_merge", priority_bucket: "high", confidence_bucket: "high" },
      { signal_category: "scanner_evidence_present", priority_bucket: "medium",
        confidence_bucket: "low" },
    ],
  },
  mobilization: {
    action_count: 4,
    actions: [
      { mobilization_category: "require_proof_before_merge", owner_category: "appsec_team",
        priority_bucket: "critical" },
      { mobilization_category: "block_untrusted_tool", owner_category: "appsec_team",
        priority_bucket: "high" },
      { mobilization_category: "require_mcp_auth", owner_category: "appsec_team",
        priority_bucket: "high" },
      { mobilization_category: "schedule_followup_snapshot", owner_category: "platform_team",
        priority_bucket: "low" },
    ],
  },
  alert_preview: {
    alert_profile: "security-team",
    severity_bucket: "critical",
    summary_category: "posture_changed",
  },
  ticket_preview: {
    ticket_profile: "engineering",
    priority_bucket: "critical",
    remediation_categories: ["require_proof_before_merge", "block_untrusted_tool", "require_mcp_auth"],
  },
  history: [
    { period_bucket: "w-3", overall_risk_bucket: "low", drift_severity_bucket: "none",
      hash: "ctsnap_a1" },
    { period_bucket: "w-2", overall_risk_bucket: "medium", drift_severity_bucket: "low",
      hash: "ctsnap_b2" },
    { period_bucket: "w-1", overall_risk_bucket: "medium", drift_severity_bucket: "medium",
      hash: "ctsnap_c3" },
    { period_bucket: "now", overall_risk_bucket: "high", drift_severity_bucket: "critical",
      hash: "ctsnap_7c3e" },
  ],
  proof: {
    proof_id: "ctproof_5e0d72a19c34",
    status: "valid",
    artifact_hashes: [
      { name: "posture-snapshot", hash: "ctsnap_7c3e" },
      { name: "risk-drift", hash: "ctdrift_2c9a" },
      { name: "evidence-bundle", hash: "ctevidence_9b7c" },
    ],
  },
  check_conclusion: "failure",
};

export const controlTowerPrComment = `## Control Tower

- Status: \`ready\`
- Worst drift: \`critical\`
- SLO breaches: \`2\`
- Proof: \`control_tower_proof_valid\`

### Next actions

- Remediate the breached policy SLO(s) and re-snapshot.
- Restore the failing continuous control(s).
- Mobilize the top triage items (dry-run) and schedule a follow-up snapshot.

_Source-free: categories, buckets, and hashes only. Monitoring is local; exports and remediation are dry-run and confirm-gated._
`;
