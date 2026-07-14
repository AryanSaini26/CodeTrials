// Bundled source-free `local_demo` agentic exposure fixtures. Deterministic; no external calls.
// Mirrors the backend exposure pipeline: categories, buckets, and hashes only — never source,
// diffs, prompts, logs, traces, tool i/o, paths, repo/branch/org names, URLs, emails, usernames,
// secrets, tokens, private keys, real cloud/IAM identifiers, or fabricated claims.

import type { ProofStatus, RiskBucket } from "@/lib/design/tokens";

export type BlastRadiusBucket = "none" | "low" | "medium" | "high" | "critical" | "unknown";
export type PathStatus = "blocked" | "gated" | "review_required" | "unblocked" | "unknown";

export interface ExposurePath {
  path_category: string;
  node_category_sequence: string[];
  risk_bucket: RiskBucket;
  status_bucket: PathStatus;
  length_bucket: string;
}

export interface ChokePoint {
  choke_point_category: string;
  impact_bucket: "none" | "low" | "medium" | "high";
  worst_risk_reduced_bucket: RiskBucket;
}

export interface ExposureDemo {
  exposure_graph_hash: string;
  node_count: number;
  edge_count: number;
  overall_exposure_bucket: RiskBucket;
  blast_radius: {
    scenario: string;
    blast_radius_bucket: BlastRadiusBucket;
    reachable_node_count_bucket: string;
    reachable_tool_categories: string[];
    reachable_permission_categories: string[];
    missing_control_categories: string[];
    missing_evidence_categories: string[];
  };
  paths: ExposurePath[];
  chokepoints: ChokePoint[];
  policy: {
    scenario: string;
    policy_changes: string[];
    before_blast_radius_bucket: BlastRadiusBucket;
    after_blast_radius_bucket: BlastRadiusBucket;
    direction: "improved" | "unchanged" | "worsened";
  };
  scorecard: { dimension: string; bucket: RiskBucket | "none" }[];
  remediation: { remediation_category: string; priority_bucket: RiskBucket }[];
  proof: {
    proof_id: string;
    status: ProofStatus;
    artifact_hashes: { name: string; hash: string }[];
  };
  check_conclusion: "success" | "action_required" | "failure" | "neutral";
}

export const exposureDemo: ExposureDemo = {
  exposure_graph_hash: "ctexpgraph_7c3e91b4f0a2",
  node_count: 13,
  edge_count: 12,
  overall_exposure_bucket: "high",
  blast_radius: {
    scenario: "compromised-agent",
    blast_radius_bucket: "high",
    reachable_node_count_bucket: "many",
    reachable_tool_categories: ["mcp_tool", "mcp_server"],
    reachable_permission_categories: ["credential_scope", "github_scope", "ci_scope"],
    missing_control_categories: ["policy"],
    missing_evidence_categories: ["adr_incident"],
  },
  paths: [
    {
      path_category: "agent_to_mcp_tool_to_github_change",
      node_category_sequence: ["agent_identity", "authorization_envelope", "mcp_tool",
        "github_scope", "agentic_change"],
      risk_bucket: "high",
      status_bucket: "unblocked",
      length_bucket: "deep",
    },
    {
      path_category: "delegation_to_overbroad_credential_to_tool",
      node_category_sequence: ["delegation", "authorization_envelope", "credential_scope",
        "mcp_tool"],
      risk_bucket: "high",
      status_bucket: "review_required",
      length_bucket: "medium",
    },
    {
      path_category: "agent_to_ci_write_to_change",
      node_category_sequence: ["agent_identity", "authorization_envelope", "ci_scope",
        "agentic_change"],
      risk_bucket: "medium",
      status_bucket: "gated",
      length_bucket: "medium",
    },
  ],
  chokepoints: [
    { choke_point_category: "require_mcp_auth", impact_bucket: "high",
      worst_risk_reduced_bucket: "high" },
    { choke_point_category: "require_human_approval", impact_bucket: "high",
      worst_risk_reduced_bucket: "high" },
    { choke_point_category: "reduce_github_scope", impact_bucket: "medium",
      worst_risk_reduced_bucket: "medium" },
    { choke_point_category: "require_proof_before_merge", impact_bucket: "medium",
      worst_risk_reduced_bucket: "high" },
  ],
  policy: {
    scenario: "compromised-agent",
    policy_changes: ["require_approval_for_mcp_network_tools", "block_tools_without_auth"],
    before_blast_radius_bucket: "high",
    after_blast_radius_bucket: "medium",
    direction: "improved",
  },
  scorecard: [
    { dimension: "agent_exposure", bucket: "medium" },
    { dimension: "identity_exposure", bucket: "high" },
    { dimension: "delegation_exposure", bucket: "high" },
    { dimension: "mcp_tool_exposure", bucket: "high" },
    { dimension: "github_ci_exposure", bucket: "medium" },
    { dimension: "change_exposure", bucket: "medium" },
    { dimension: "gateway_control_coverage", bucket: "high" },
    { dimension: "adr_detection_coverage", bucket: "none" },
    { dimension: "trust_evidence_coverage", bucket: "high" },
    { dimension: "proof_coverage", bucket: "high" },
    { dimension: "policy_coverage", bucket: "none" },
  ],
  remediation: [
    { remediation_category: "require_mcp_auth", priority_bucket: "high" },
    { remediation_category: "require_human_approval", priority_bucket: "high" },
    { remediation_category: "reduce_agent_scope", priority_bucket: "medium" },
    { remediation_category: "require_proof_gate", priority_bucket: "medium" },
  ],
  proof: {
    proof_id: "ctexpproof_5e0d72a19c34",
    status: "valid",
    artifact_hashes: [
      { name: "exposure-graph", hash: "ctexpgraph_7c3e" },
      { name: "exposure-scorecard", hash: "ctexpscore_2c9a" },
      { name: "evidence-bundle", hash: "ctexpbundle_9b7c" },
    ],
  },
  check_conclusion: "action_required",
};

export const exposurePrComment = `## Agentic Exposure

- Status: \`ready\`
- Overall exposure: \`high\`
- Blast radius: \`high\`
- Top choke point: \`require_mcp_auth\`
- Proof: \`exposure_proof_valid\`

### Next actions

- Apply the top control choke point: require_mcp_auth (dry-run recommendation).
- Reduce agent/tool/credential scope and require approval on risky paths.

_Source-free: hashes, buckets, categories, and reason codes only. Simulations are safe and non-exploitative; remediation is dry-run and never changes real systems._
`;

export type ExposureGraphKind =
  | "agent_identity"
  | "delegation"
  | "credential_scope"
  | "mcp_tool"
  | "github_scope"
  | "ci_scope"
  | "agentic_change"
  | "gateway_decision"
  | "proof";

export interface ExposureGraphNode {
  id: string;
  kind: ExposureGraphKind;
  label: string;
  category: string;
  status: RiskBucket | ProofStatus | string;
  hash?: string;
  detail: string;
}

export const exposureGraph: ExposureGraphNode[] = [
  {
    id: "agent",
    kind: "agent_identity",
    label: "Agent",
    category: "agent identity",
    status: "medium",
    hash: exposureDemo.exposure_graph_hash,
    detail: "A hashed AI coding agent identity — provider/runtime/owner categories only.",
  },
  {
    id: "deleg",
    kind: "delegation",
    label: "Delegation",
    category: "delegation",
    status: "high",
    detail: "Recursive, deep delegation grants the agent broad authority.",
  },
  {
    id: "cred",
    kind: "credential_scope",
    label: "Credential",
    category: "credential scope",
    status: "high",
    detail: "Overbroad, secret-adjacent credential scope reachable from the envelope.",
  },
  {
    id: "tool",
    kind: "mcp_tool",
    label: "MCP tool",
    category: "mcp tool",
    status: "high",
    detail: "A network-capable MCP tool the agent can use with no auth gate.",
  },
  {
    id: "gh",
    kind: "github_scope",
    label: "GitHub / CI",
    category: "github/ci scope",
    status: "medium",
    detail: "Write scope over GitHub and CI, gated but not blocked.",
  },
  {
    id: "change",
    kind: "agentic_change",
    label: "Change",
    category: "agentic change",
    status: "medium",
    detail: "An agent-authored change reachable at the end of the exposure path.",
  },
  {
    id: "control",
    kind: "gateway_decision",
    label: "Control",
    category: "gateway control",
    status: "low",
    detail: "A gateway/policy control that could gate the path if enforced.",
  },
  {
    id: "proof",
    kind: "proof",
    label: "Proof",
    category: "proof",
    status: "valid",
    hash: exposureDemo.proof.proof_id,
    detail: "A signed exposure proof binds the graph, scorecard, and result — hashes only.",
  },
];
