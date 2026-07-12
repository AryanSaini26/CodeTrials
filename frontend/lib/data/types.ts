// Source-free view-model types. Every field is a category, bucket, hash, reason code, or status.
// No raw content ever appears here. Mirrors the backend console-state shape (v2.9), reduced.

import type { ProofStatus, RiskBucket } from "@/lib/design/tokens";

export type Severity = RiskBucket;
export type SetupStatus = "healthy" | "warning" | "missing";

export interface SetupComponent {
  key: string;
  label: string;
  status: SetupStatus;
}

export interface SessionSummary {
  session_hash: string;
  agent_category: string;
  source_systems: string[];
  tool_categories: string[];
  permission_categories: string[];
  data_labels: string[];
  risk_bucket: RiskBucket;
  privacy_decision: "accepted" | "rejected";
  gateway_decision: string;
  adr_detection_count: number;
  proof_link: string;
}

export interface IncidentSummary {
  incident_id: string;
  incident_category: string;
  severity_bucket: Severity;
  status: string;
  session_hashes: string[];
  detection_categories: string[];
  timeline_event_count: number;
  response_plan_status: string;
  response_result_status: string;
  proof_status: ProofStatus;
}

export interface TrustSummary {
  trust_score_bucket: RiskBucket | "high" | "medium" | "low" | "unknown";
  gap_count: number;
  critical_gap_count: number;
  gaps: { gap_category: string; severity: Severity }[];
  framework_mapping_status: string;
  questionnaire_readiness: string;
  audit_package_status: string;
}

export interface EvidenceSummary {
  proofs: { area: string; status: ProofStatus }[];
  event_store_status: string;
  replay_status: string;
  export_status: string;
  artifact_hashes: string[];
}

export interface RecommendedAction {
  action_category: string;
  severity_bucket: Severity | "info";
  reason_code: string;
  public_safe_summary: string;
  artifact_hash?: string;
}

export interface ConsoleState {
  mode: string;
  setup: { components: SetupComponent[]; overall_status: string };
  sessions: SessionSummary[];
  incidents: IncidentSummary[];
  trust: TrustSummary;
  evidence: EvidenceSummary;
  recommended_next_actions: RecommendedAction[];
  proofs: { state: string; valid_count: number; invalid_count: number };
}

export interface DemoStep {
  n: number;
  key: string;
  title: string;
  what_happened: string;
  why_it_matters: string;
  captured: string[];
  refused: string[];
  evidence_hash: string;
  proof_status: ProofStatus;
  risk_bucket: RiskBucket;
}

export type GraphNodeKind =
  | "agent"
  | "session"
  | "tool"
  | "permission"
  | "data_label"
  | "decision"
  | "incident"
  | "trust"
  | "proof";

export interface EvidenceGraphNode {
  id: string;
  kind: GraphNodeKind;
  label: string;
  category: string;
  status: RiskBucket | ProofStatus;
  hash?: string;
  detail: string;
}

export interface SampleReport {
  key: string;
  title: string;
  audience: string;
  proves: string;
  label: "sample" | "local_demo";
}

export interface SampleProof {
  key: string;
  title: string;
  proof_id: string;
  status: ProofStatus;
  signature_status: "verified" | "invalid" | "unsigned";
  verifies: string[];
  does_not_verify: string[];
  limitations: string[];
  artifact_hashes: { name: string; hash: string }[];
}
