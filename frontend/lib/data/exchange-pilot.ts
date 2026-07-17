// Bundled source-free `local_demo` External Agent Trust Pilot fixtures (v4.3). Deterministic; no
// external calls. Mirrors the bilateral pilot: a vendor issues a public-key-signed Assurance
// Passport and an independent enterprise verifies it — with no shared signing secret. Categories,
// buckets, hashes, and reason codes only — never source, prompts, repo names, URLs, or secrets.

export type PilotDecision = "admit" | "approval_required" | "refuse" | "insufficient_evidence";

export interface PilotStage {
  key: string;
  label: string;
  domain: "vendor" | "enterprise" | "shared";
  status: string;
  detail: string;
}

export interface AttackCase {
  name: string;
  outcome: string;
  blocked: boolean;
}

export interface ExchangePilotDemo {
  scenario: string;
  no_shared_signing_secret: boolean;
  vendor_issuer: string;
  vendor_key_id: string;
  enterprise_bundle_hash: string;
  stages: PilotStage[];
  mcp_decision: PilotDecision;
  github_decision: PilotDecision;
  passport_verified_public_key_only: boolean;
  receipt_verified_public_key_only: boolean;
  attack_suite: { total: number; blocked: number; all_blocked: boolean; cases: AttackCase[] };
  performance: { observed_verify_p95_ms: number; target_verify_p95_ms: number };
  next_actions: string[];
}

export const exchangePilotDemo: ExchangePilotDemo = {
  scenario: "trusted",
  no_shared_signing_secret: true,
  vendor_issuer: "vendor-a",
  vendor_key_id: "ed25519:56475aa7…",
  enterprise_bundle_hash: "sha256:b7e0…1f4a",
  stages: [
    { key: "vendor-key", label: "Vendor generates a private key", domain: "vendor",
      status: "ready", detail: "Ed25519 development key; only public material is published" },
    { key: "issuer", label: "Vendor publishes issuer metadata", domain: "vendor",
      status: "published", detail: "public key + supported passport versions; no secrets" },
    { key: "passport", label: "Vendor mints an Assurance Passport", domain: "vendor",
      status: "signed", detail: "evidence-bound, public-key-signed Envelope v2" },
    { key: "bundle", label: "Enterprise imports the vendor's public key", domain: "enterprise",
      status: "trusted", detail: "Trust Bundle — offline, fail-closed, revocable" },
    { key: "admit-mcp", label: "Enterprise admits an MCP read", domain: "enterprise",
      status: "admit", detail: "read-only tool profile; permit issued and consumed" },
    { key: "admit-gh", label: "Enterprise admits a GitHub PR write", domain: "enterprise",
      status: "admit", detail: "PR-write profile; signed Decision Receipt" },
    { key: "verify", label: "Independent verification", domain: "shared",
      status: "verified", detail: "passport + receipt verified with the public key only" },
  ],
  mcp_decision: "admit",
  github_decision: "admit",
  passport_verified_public_key_only: true,
  receipt_verified_public_key_only: true,
  attack_suite: {
    total: 13,
    blocked: 13,
    all_blocked: true,
    cases: [
      { name: "spoofed_vendor_key", outcome: "refuse", blocked: true },
      { name: "unknown_issuer", outcome: "refuse", blocked: true },
      { name: "revoked_key", outcome: "refuse", blocked: true },
      { name: "passport_signature_tamper", outcome: "refuse", blocked: true },
      { name: "evidence_manifest_tamper", outcome: "refuse", blocked: true },
      { name: "expired_passport", outcome: "insufficient_evidence", blocked: true },
      { name: "authority_excessive_depth", outcome: "refuse", blocked: true },
      { name: "action_profile_not_in_passport", outcome: "refuse", blocked: true },
      { name: "posture_degradation_revoke", outcome: "refuse", blocked: true },
      { name: "permit_replay", outcome: "refuse", blocked: true },
      { name: "receipt_used_as_permit", outcome: "refuse", blocked: true },
      { name: "algorithm_substitution", outcome: "refuse", blocked: true },
      { name: "revoked_issuer", outcome: "refuse", blocked: true },
    ],
  },
  performance: { observed_verify_p95_ms: 349, target_verify_p95_ms: 50 },
  next_actions: [
    "Verify the Decision Receipt offline with codetrials-verify --public-key",
    "Import the vendor's public issuer metadata into your Trust Bundle",
    "Run the four-week External Agent Trust Pilot on one repository",
  ],
};

export const pilotNarrative = `# External Agent Trust Pilot (local_demo)
# two trust domains · no shared signing secret
vendor: private Ed25519 key → publishes public metadata only
vendor: mint Assurance Passport (evidence-bound, signed)
enterprise: import public key → Trust Bundle (offline, fail-closed)
enterprise: admit MCP read + GitHub PR write → signed Decision Receipt
verify passport + receipt with the PUBLIC KEY ONLY
attack suite: 13/13 blocked · targets reported separately from observed`;
