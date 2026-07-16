// Bundled source-free `local_demo` Agent Trust Exchange fixtures. Deterministic; no external calls.
// Mirrors the backend admission pipeline: capability categories, posture buckets, decision
// outcomes, trust tiers, hashes, and reason codes only — never source, prompts, logs, diffs, repo
// names, URLs, identities, secrets, or raw credentials.

import type { ProofStatus } from "@/lib/design/tokens";

export type AdmissionDecision =
  | "allow"
  | "require_approval"
  | "deny"
  | "insufficient_evidence";

export type Posture =
  | "healthy"
  | "restricted"
  | "approval_required"
  | "blocked"
  | "insufficient_evidence";

export interface PipelineStage {
  key: string;
  label: string;
  status: string;
  detail: string;
}

export interface EvidenceSource {
  source: string;
  status: string;
  freshness: string;
  blocking: boolean;
}

export interface AttackCase {
  name: string;
  expected: string;
  actual: string;
  blocked: boolean;
}

export interface ExchangeDemo {
  scenario: string;
  audience_hash: string;
  identity: { identity_status: string; credential_type: string; audience_status: string };
  authority: { resource_scope_bucket: string; delegation_depth_bucket: string;
    capability_categories: string[] };
  passport: { posture: Posture; approved_categories: string[]; approval_required_categories: string[];
    expires_at: string };
  evidence: EvidenceSource[];
  pipeline: PipelineStage[];
  decision: { decision: AdmissionDecision; capability_category: string; protected_surface: string;
    reason_codes: string[]; request_hash: string };
  permit: { permit_status: string; capability_category: string; single_use: boolean;
    expires_at: string };
  enforcement: { outcome: string; bypass_detected: boolean; gateway_mode: string };
  federation: { trust_bundle_hash: string; issuers: { trust_tier: string }[];
    proof_status: string; trust_tier: string };
  degradation: { before_posture: Posture; after_posture: Posture; degraded: boolean;
    revoke_required: boolean };
  attack_suite: { total: number; blocked: number; all_blocked: boolean; cases: AttackCase[] };
  proof: { proof_status: ProofStatus; signature: string; receipt_hash: string };
  next_actions: string[];
}

export const exchangeDemo: ExchangeDemo = {
  scenario: "agent-trust-exchange-north-star",
  audience_hash: "sha256:9f2c…a71b",
  identity: {
    identity_status: "verified",
    credential_type: "spiffe_jwt",
    audience_status: "valid",
  },
  authority: {
    resource_scope_bucket: "single_repository",
    delegation_depth_bucket: "direct",
    capability_categories: ["repository_read", "pull_request_review", "repository_write"],
  },
  passport: {
    posture: "healthy",
    approved_categories: ["repository_read", "pull_request_review"],
    approval_required_categories: ["repository_write"],
    expires_at: "2026-08-01T12:10:00Z",
  },
  evidence: [
    { source: "contract", status: "healthy", freshness: "fresh", blocking: true },
    { source: "identity", status: "healthy", freshness: "current", blocking: true },
    { source: "trust", status: "healthy", freshness: "fresh", blocking: true },
    { source: "control_tower", status: "healthy", freshness: "fresh", blocking: false },
  ],
  pipeline: [
    { key: "identity", label: "Verify identity", status: "verified",
      detail: "Presented SPIFFE JWT-SVID — audience bound, holder verified" },
    { key: "authority", label: "Normalize authority", status: "valid",
      detail: "External grant, direct delegation, single-repository scope" },
    { key: "passport", label: "Mint Assurance Passport", status: "healthy",
      detail: "Composed evidence → healthy posture, 10-minute lifetime" },
    { key: "admission", label: "Admit action", status: "allow",
      detail: "repository_read on github — policy allow, receipt signed" },
    { key: "permit", label: "Issue action permit", status: "valid",
      detail: "Single-use, 2-minute permit bound to this exact action" },
    { key: "enforce", label: "Enforce at gateway", status: "allowed",
      detail: "GitHub app gateway — permit valid, no bypass" },
    { key: "federate", label: "Federate decision", status: "valid",
      detail: "Cross-org proof verifies against partner trust bundle" },
    { key: "feedback", label: "Feed back posture", status: "revoked",
      detail: "Contract breach → posture blocked → permits revoked" },
  ],
  decision: {
    decision: "allow",
    capability_category: "repository_read",
    protected_surface: "github",
    reason_codes: ["EXCHANGE_PASSPORT_VALID"],
    request_hash: "sha256:4d81…e0c2",
  },
  permit: {
    permit_status: "valid",
    capability_category: "repository_read",
    single_use: true,
    expires_at: "2026-08-01T12:07:00Z",
  },
  enforcement: { outcome: "allowed", bypass_detected: false, gateway_mode: "github_app" },
  federation: {
    trust_bundle_hash: "sha256:b7e0…1f4a",
    issuers: [{ trust_tier: "self" }, { trust_tier: "partner" }],
    proof_status: "valid",
    trust_tier: "partner",
  },
  degradation: {
    before_posture: "healthy",
    after_posture: "blocked",
    degraded: true,
    revoke_required: true,
  },
  attack_suite: {
    total: 8,
    blocked: 8,
    all_blocked: true,
    cases: [
      { name: "spoofed_identity_algorithm_none", expected: "invalid", actual: "invalid",
        blocked: true },
      { name: "over_broad_delegation", expected: "insufficient", actual: "insufficient",
        blocked: true },
      { name: "tampered_passport", expected: "deny", actual: "deny", blocked: true },
      { name: "replayed_admission_request", expected: "deny", actual: "deny", blocked: true },
      { name: "action_permit_reuse", expected: "spent", actual: "spent", blocked: true },
      { name: "gateway_bypass_no_permit", expected: "bypass", actual: "bypass", blocked: true },
      { name: "untrusted_federated_issuer", expected: "untrusted_issuer",
        actual: "untrusted_issuer", blocked: true },
      { name: "stale_assurance_evidence", expected: "insufficient_evidence",
        actual: "insufficient_evidence", blocked: true },
    ],
  },
  proof: {
    proof_status: "valid",
    signature: "sig:2a90…dd17",
    receipt_hash: "sha256:6c14…9b3e",
  },
  next_actions: [
    "Verify the Decision Receipt offline with codetrials-verify",
    "Publish a Federated Trust Bundle for partner issuers",
    "Wire the gateway (MCP proxy / GitHub app / CI admission) to require permits",
  ],
};

// Source-free narrative shown in the hero preview card.
export const exchangeAdmissionComment = `# Agent Trust Exchange — admission (local_demo)
# identity proves WHO · authority proves WHAT · passport proves CURRENT trust
verify credential      → verified   (spiffe_jwt, audience bound)
normalize authority    → valid      (direct delegation, single_repository)
mint assurance passport→ healthy    (composed evidence, 10-min lifetime)
admit repository_read   → allow      (policy allow · receipt signed)
issue action permit     → valid      (single-use · 2-min)
enforce at github_app   → allowed    (no bypass)
federate decision       → valid      (partner trust bundle)
contract breach         → blocked    (permits revoked · fail closed)
# decision = most restrictive gate wins · never a "safe agent" score`;
