// Bundled source-free `local_demo` agent identity & authorization fixtures. Deterministic; no
// external calls. Mirrors the backend identity pipeline: categories, buckets, and hashes only —
// never names, emails, usernames, org/repo names, URLs, tokens, prompts, logs, paths, or secrets.

import type { ProofStatus, RiskBucket } from "@/lib/design/tokens";

export type Recommendation =
  | "allow_with_evidence"
  | "require_human_approval"
  | "deny_until_fixed"
  | "revoke_or_rotate"
  | "insufficient_evidence";

export interface ScopeFinding {
  category: string;
  risk_bucket: RiskBucket;
}

export interface IdentityDemo {
  agent_identity_hash: string;
  authorization_envelope_hash: string;
  agent_category: string;
  provider_category: string;
  runtime_category: string;
  owner_category: string;
  recommendation: Recommendation;
  decision_state: string;
  policy_profile: string;
  overall_risk_bucket: RiskBucket;
  authorization: {
    task_scope_bucket: string;
    tool_scope_bucket: string;
    mcp_scope_bucket: string;
    github_scope_bucket: string;
    credential_scope_bucket: string;
    time_window_bucket: string;
    approval_status_bucket: string;
  };
  delegation: {
    delegator_category: string;
    delegation_type_category: string;
    delegation_depth_bucket: string;
    recursive_delegation_bucket: RiskBucket;
    task_scope_bucket: string;
  };
  claims: {
    issuer_category: string;
    claim_type_category: string;
    claim_freshness_bucket: string;
    signature_status_bucket: string;
    attestation_status_bucket: string;
  };
  scope: {
    worst_risk_bucket: RiskBucket;
    findings: ScopeFinding[];
  };
  temporal: {
    validity_bucket: string;
    expired: boolean;
    stale: boolean;
    orphaned: boolean;
  };
  access_review: {
    recommendation: Recommendation;
    overall_risk_bucket: RiskBucket;
    dry_run: boolean;
  };
  revocation: {
    actions: string[];
    dry_run: boolean;
    confirm_required: boolean;
  };
  proof: {
    proof_id: string;
    status: ProofStatus;
    artifact_hashes: { name: string; hash: string }[];
  };
  check_conclusion: "success" | "action_required" | "failure" | "neutral";
}

export const identityDemo: IdentityDemo = {
  agent_identity_hash: "ctidagent_7b3e91c4f0a2",
  authorization_envelope_hash: "ctidenv_2c9a41e7b8d0",
  agent_category: "codex",
  provider_category: "openai",
  runtime_category: "ci",
  owner_category: "platform_team",
  recommendation: "require_human_approval",
  decision_state: "identity_requires_approval",
  policy_profile: "default",
  overall_risk_bucket: "high",
  authorization: {
    task_scope_bucket: "broad",
    tool_scope_bucket: "write_limited",
    mcp_scope_bucket: "broad",
    github_scope_bucket: "write_limited",
    credential_scope_bucket: "broad",
    time_window_bucket: "long",
    approval_status_bucket: "pending",
  },
  delegation: {
    delegator_category: "parent_agent",
    delegation_type_category: "recursive",
    delegation_depth_bucket: "deep",
    recursive_delegation_bucket: "high",
    task_scope_bucket: "broad",
  },
  claims: {
    issuer_category: "platform_service",
    claim_type_category: "workload_identity",
    claim_freshness_bucket: "stale",
    signature_status_bucket: "unsigned",
    attestation_status_bucket: "self_declared",
  },
  scope: {
    worst_risk_bucket: "high",
    findings: [
      { category: "overbroad_mcp_scope", risk_bucket: "high" },
      { category: "secret_adjacent_scope", risk_bucket: "high" },
      { category: "overbroad_credential_scope", risk_bucket: "high" },
      { category: "write_access_without_review", risk_bucket: "medium" },
    ],
  },
  temporal: {
    validity_bucket: "orphaned",
    expired: false,
    stale: true,
    orphaned: true,
  },
  access_review: {
    recommendation: "require_human_approval",
    overall_risk_bucket: "high",
    dry_run: true,
  },
  revocation: {
    actions: ["review_required", "reduce_scope", "remove_mcp_tool_access", "rotate_credential"],
    dry_run: true,
    confirm_required: true,
  },
  proof: {
    proof_id: "ctidproof_5e0d72a19c34",
    status: "valid",
    artifact_hashes: [
      { name: "agent-registry", hash: "ctidreg_a41f" },
      { name: "authorization-envelope", hash: "ctidenv_2c9a" },
      { name: "policy-decision", hash: "ctidpolicy_9b7c" },
      { name: "evidence-bundle", hash: "ctidbundle_3f18" },
    ],
  },
  check_conclusion: "action_required",
};

export const identityPrComment = `## Agent Identity Authorization

- Status: \`ready\`
- Recommendation: \`require_human_approval\`
- Decision state: \`identity_requires_approval\`
- Proof status: \`identity_proof_valid\`
- Worst scope risk: \`high\`

### Next actions

- Request explicit human approval for the agent's authorization.
- Reduce scope, rotate credentials, or expire the authorization (dry-run).

_Source-free: hashes, buckets, categories, and reason codes only. Recommends only — never grants or revokes real access._
`;

export type IdentityGraphKind =
  | "agent"
  | "claim"
  | "delegation"
  | "envelope"
  | "scope"
  | "temporal"
  | "policy"
  | "proof";

export interface IdentityGraphNode {
  id: string;
  kind: IdentityGraphKind;
  label: string;
  category: string;
  status: RiskBucket | ProofStatus | string;
  hash?: string;
  detail: string;
}

export const identityGraph: IdentityGraphNode[] = [
  {
    id: "agent",
    kind: "agent",
    label: "Codex agent",
    category: "agent identity",
    status: "medium",
    hash: identityDemo.agent_identity_hash,
    detail: "Agent category, provider, runtime, and owner — hashed identity, no real name.",
  },
  {
    id: "claim",
    kind: "claim",
    label: "Identity claim",
    category: "claim",
    status: "high",
    detail: "Workload identity claim: stale and unsigned — recorded as a risk signal.",
  },
  {
    id: "delegation",
    kind: "delegation",
    label: "Delegation chain",
    category: "delegation",
    status: "high",
    detail: "Recursive, deep delegation from a parent agent with broad task scope.",
  },
  {
    id: "envelope",
    kind: "envelope",
    label: "Authorization envelope",
    category: "authorization",
    status: "high",
    hash: identityDemo.authorization_envelope_hash,
    detail: "What the agent may do: task/tool/MCP/GitHub/credential scope and time window.",
  },
  {
    id: "scope",
    kind: "scope",
    label: "Scope risk",
    category: "scope risk",
    status: "high",
    detail: "Overbroad MCP + credential scope, secret-adjacent, write without review.",
  },
  {
    id: "temporal",
    kind: "temporal",
    label: "Temporal validity",
    category: "validity",
    status: "high",
    detail: "Orphaned (no valid delegator) and stale — authorization no longer trustworthy.",
  },
  {
    id: "policy",
    kind: "policy",
    label: "require_human_approval",
    category: "policy decision",
    status: "high",
    detail: "Scope high + recursive delegation + stale claim → human approval required.",
  },
  {
    id: "proof",
    kind: "proof",
    label: "Signed proof",
    category: "proof",
    status: "valid",
    hash: identityDemo.proof.proof_id,
    detail: "A signed proof binds registry, envelope, decision, and evidence — hashes only.",
  },
];
