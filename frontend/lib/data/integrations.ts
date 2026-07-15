// Bundled source-free `local_demo` Evidence Router fixtures. Deterministic; no external calls.
// Mirrors the backend routing pipeline: categories, buckets, and hashes only — never source, diffs,
// prompts, logs, traces, tool i/o, paths, repo/branch/org names, URLs, emails, usernames, secrets,
// tokens, private keys, webhook URLs, destination identifiers, or fake claims.

import type { ProofStatus, RiskBucket } from "@/lib/design/tokens";

export type RouteState =
  | "route_ready"
  | "route_suppressed"
  | "route_requires_review"
  | "route_blocked_by_privacy"
  | "route_insufficient_evidence";

export interface DestinationProfile {
  name: string;
  destination_category: string;
  supports_alerts: boolean;
  supports_tickets: boolean;
  supports_incidents: boolean;
  preview_only: boolean;
  required_secret_env_names: string[];
}

export interface RoutingStage {
  key: string;
  label: string;
  detail: string;
  hash?: string;
}

export interface IntegrationsDemo {
  finding_hash: string;
  source_system_category: string;
  finding_category: string;
  severity_bucket: RiskBucket;
  proof_status_bucket: ProofStatus;
  route_state: RouteState;
  routing_policy: string;
  destination_profile: string;
  destination_category: string;
  stages: RoutingStage[];
  profiles: DestinationProfile[];
  ocsf: { event_schema_category: string; severity_id: number; payload_hash: string };
  ecs: { event_schema_category: string; namespace: string; payload_hash: string };
  slack: { alert_category: string; severity_bucket: RiskBucket; block_count: number;
    payload_hash: string };
  jira: { ticket_category: string; priority_bucket: RiskBucket; remediation_category: string;
    payload_hash: string };
  linear: { ticket_category: string; priority_bucket: RiskBucket; payload_hash: string };
  github: { check_conclusion: string; label_categories: string[]; payload_hash: string };
  pagerduty: { incident_category: string; urgency_bucket: string; response_category: string;
    payload_hash: string };
  siem: { splunk_hash: string; elastic_hash: string; datadog_hash: string; webhook_hash: string };
  export_proof: {
    proof_status: string;
    export_mode_bucket: string;
    signature: string;
    covered: { name: string; hash: string }[];
  };
  health: {
    state: string;
    blocking_failure_count: number;
    advisory_issue_count: number;
    checks: { name: string; status: string; severity: string }[];
  };
  next_actions: string[];
}

export const integrationsDemo: IntegrationsDemo = {
  finding_hash: "erfind_9c3e71b4f0a2",
  source_system_category: "control_tower",
  finding_category: "risk_drift",
  severity_bucket: "critical",
  proof_status_bucket: "valid",
  route_state: "route_ready",
  routing_policy: "critical_to_security_alert",
  destination_profile: "slack-security",
  destination_category: "chatops",
  stages: [
    { key: "finding", label: "Finding", detail: "control_tower · risk_drift · critical",
      hash: "erfind_9c3e" },
    { key: "evidence", label: "Evidence", detail: "linked 8/11 sources · coverage high",
      hash: "erev_2c9a" },
    { key: "normalize", label: "Normalize", detail: "OCSF + ECS · codetrials namespace",
      hash: "erocsf_5e0d" },
    { key: "preview", label: "Destination preview", detail: "Slack · Jira · GitHub · SIEM",
      hash: "erprev_7b1c" },
    { key: "privacy", label: "Privacy check", detail: "source-free · passed" },
    { key: "proof", label: "Export proof", detail: "route_proof_valid · signed",
      hash: "erproof_a4d2" },
  ],
  profiles: [
    { name: "slack-security", destination_category: "chatops", supports_alerts: true,
      supports_tickets: false, supports_incidents: false, preview_only: true,
      required_secret_env_names: ["CODETRIALS_SLACK_BOT_TOKEN"] },
    { name: "jira-engineering", destination_category: "ticketing", supports_alerts: false,
      supports_tickets: true, supports_incidents: false, preview_only: true,
      required_secret_env_names: ["CODETRIALS_JIRA_API_TOKEN"] },
    { name: "linear-engineering", destination_category: "ticketing", supports_alerts: false,
      supports_tickets: true, supports_incidents: false, preview_only: true,
      required_secret_env_names: ["CODETRIALS_LINEAR_API_KEY_ENV"] },
    { name: "github-check", destination_category: "github", supports_alerts: false,
      supports_tickets: false, supports_incidents: false, preview_only: true,
      required_secret_env_names: ["CODETRIALS_GITHUB_TOKEN_ENV"] },
    { name: "pagerduty-security", destination_category: "incident_response", supports_alerts: true,
      supports_tickets: false, supports_incidents: true, preview_only: true,
      required_secret_env_names: ["CODETRIALS_PAGERDUTY_ROUTING_KEY_ENV"] },
    { name: "splunk-hec", destination_category: "siem", supports_alerts: true,
      supports_tickets: false, supports_incidents: false, preview_only: true,
      required_secret_env_names: ["CODETRIALS_SPLUNK_HEC_TOKEN_ENV"] },
    { name: "elastic-ecs", destination_category: "siem", supports_alerts: true,
      supports_tickets: false, supports_incidents: false, preview_only: true,
      required_secret_env_names: ["CODETRIALS_ELASTIC_API_KEY_ENV"] },
    { name: "datadog-event", destination_category: "siem", supports_alerts: true,
      supports_tickets: false, supports_incidents: false, preview_only: true,
      required_secret_env_names: ["CODETRIALS_DATADOG_API_KEY_ENV"] },
    { name: "generic-webhook", destination_category: "generic_webhook", supports_alerts: true,
      supports_tickets: false, supports_incidents: false, preview_only: true,
      required_secret_env_names: ["CODETRIALS_WEBHOOK_URL_ENV"] },
  ],
  ocsf: { event_schema_category: "ocsf_detection_finding", severity_id: 5,
    payload_hash: "erocsf_5e0d72a1" },
  ecs: { event_schema_category: "ecs_event", namespace: "codetrials", payload_hash: "erecs_1a2b3c4d" },
  slack: { alert_category: "agentic_risk_alert", severity_bucket: "critical", block_count: 8,
    payload_hash: "erslack_9f8e7d" },
  jira: { ticket_category: "agentic_risk_remediation", priority_bucket: "critical",
    remediation_category: "require_proof_before_merge", payload_hash: "erjira_6c5b4a" },
  linear: { ticket_category: "agentic_risk_remediation", priority_bucket: "critical",
    payload_hash: "erlin_3d2e1f" },
  github: { check_conclusion: "failure", label_categories: ["security", "agentic-risk", "critical"],
    payload_hash: "ergh_8a7b6c" },
  pagerduty: { incident_category: "agentic_risk_incident", urgency_bucket: "high",
    response_category: "block_and_review", payload_hash: "erpd_5f4e3d" },
  siem: { splunk_hash: "ersplunk_2b1a", elastic_hash: "erelastic_4d3c",
    datadog_hash: "erdd_6f5e", webhook_hash: "erwh_8h7g" },
  export_proof: {
    proof_status: "route_proof_valid",
    export_mode_bucket: "preview",
    signature: "ersig_a4d2c9018f3b",
    covered: [
      { name: "finding", hash: "erfind_9c3e" },
      { name: "routing_evidence", hash: "erev_2c9a" },
      { name: "routing_decision", hash: "erdec_7b1c" },
      { name: "normalized_event", hash: "erocsf_5e0d" },
      { name: "preview_payload", hash: "erslack_9f8e" },
      { name: "privacy_validation", hash: "erpriv_1c2d" },
    ],
  },
  health: {
    state: "route_ready",
    blocking_failure_count: 0,
    advisory_issue_count: 1,
    checks: [
      { name: "config valid", status: "pass", severity: "blocking" },
      { name: "profile valid", status: "pass", severity: "blocking" },
      { name: "finding valid", status: "pass", severity: "blocking" },
      { name: "evidence linked", status: "pass", severity: "advisory" },
      { name: "preview generated", status: "pass", severity: "advisory" },
      { name: "export proof valid", status: "pass", severity: "advisory" },
      { name: "secret env names configured", status: "warn", severity: "advisory" },
      { name: "live export disabled by default", status: "pass", severity: "blocking" },
      { name: "mock transport healthy", status: "pass", severity: "advisory" },
    ],
  },
  next_actions: [
    "verify_export_proof",
    "wire_previews_into_your_own_transports_dry_run_first",
    "confirm_required_secret_env_names_are_configured",
  ],
};

export const integrationsPrComment = `## CodeTrials Evidence Router — agentic risk finding

- Source system: \`control_tower\`
- Finding category: \`risk_drift\`
- Severity bucket: \`critical\`
- Proof status: \`valid\`
- Finding hash: \`erfind_9c3e71b4f0a2\`

Source-free preview: categories, buckets, and hashes only. Preview only; not a live send. Exports are dry-run and confirm-gated.
`;
