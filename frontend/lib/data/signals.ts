// Bundled source-free `local_demo` Continuous Agent Assurance Signals fixtures (v4.4). Deterministic;
// no external calls. Mirrors the signal-exchange flow: event categories, status buckets, hashes,
// reason codes, and signature status only — never raw tokens, endpoint URLs, source, repo names,
// identities, or secrets.

export type SignalDecision =
  | "no_change"
  | "re_evaluate"
  | "narrow_future_permits"
  | "require_human_approval"
  | "revoke_active_permits"
  | "suspend_passport"
  | "suspend_issuer";

export interface SignalStage {
  key: string;
  label: string;
  domain: "vendor" | "enterprise" | "shared";
  detail: string;
}

export interface SignalScenario {
  name: string;
  outcome: string;
  blocked: boolean;
}

export interface SignalsDemo {
  scenario: string;
  no_shared_signing_secret: boolean;
  event_type: string;
  event_verified: boolean;
  local_decision: SignalDecision;
  previous_local_status: string;
  new_local_status: string;
  permit_revoked: boolean;
  replay_blocked: boolean;
  response_receipt_verified: boolean;
  stages: SignalStage[];
  conformance: { total: number; passed: number; all_passed: boolean };
  adversarial: { total: number; blocked: number; all_blocked: boolean; cases: SignalScenario[] };
  reliability: { observed_receiver_verify_p95_ms: number; target_receiver_verify_p95_ms: number };
  next_actions: string[];
}

export const signalsDemo: SignalsDemo = {
  scenario: "evidence-degrades-after-admission",
  no_shared_signing_secret: true,
  event_type: "evidence-freshness-change",
  event_verified: true,
  local_decision: "revoke_active_permits",
  previous_local_status: "admitted",
  new_local_status: "revoked",
  permit_revoked: true,
  replay_blocked: true,
  response_receipt_verified: true,
  stages: [
    { key: "detect", label: "Vendor detects a posture change", domain: "vendor",
      detail: "evidence freshness fresh → stale" },
    { key: "sign", label: "Vendor signs a Security Event Token", domain: "vendor",
      detail: "RFC 8417 SET, public-key signed; no shared secret" },
    { key: "stream", label: "Delivered over a Shared-Signals stream", domain: "shared",
      detail: "dry-run by default; SSRF-protected" },
    { key: "verify", label: "Enterprise receiver verifies independently", domain: "enterprise",
      detail: "public key only — signature, issuer, audience, time, jti" },
    { key: "policy", label: "Local policy attenuates access", domain: "enterprise",
      detail: "most restrictive wins; only local policy changes access" },
    { key: "revoke", label: "Action Permit revoked", domain: "enterprise",
      detail: "reused v4.3 revocation store; vendor passport untouched" },
    { key: "prove", label: "Signed Signal Response Receipt", domain: "shared",
      detail: "verifiable offline; proves exactly why access changed" },
  ],
  conformance: { total: 12, passed: 12, all_passed: true },
  adversarial: {
    total: 11,
    blocked: 11,
    all_blocked: true,
    cases: [
      { name: "forged_issuer", outcome: "blocked", blocked: true },
      { name: "wrong_audience", outcome: "blocked", blocked: true },
      { name: "forged_signer_key", outcome: "blocked", blocked: true },
      { name: "event_replay", outcome: "blocked", blocked: true },
      { name: "stale_allow_after_revoke", outcome: "blocked", blocked: true },
      { name: "revoke_then_forged_recovery", outcome: "blocked", blocked: true },
      { name: "cross_tenant_subject_confusion", outcome: "blocked", blocked: true },
      { name: "ssrf_endpoint", outcome: "blocked", blocked: true },
      { name: "unverified_event_no_grant", outcome: "blocked", blocked: true },
      { name: "expired_event", outcome: "blocked", blocked: true },
      { name: "token_type_confusion", outcome: "blocked", blocked: true },
    ],
  },
  reliability: { observed_receiver_verify_p95_ms: 340, target_receiver_verify_p95_ms: 100 },
  next_actions: [
    "Verify the Signal Response Receipt offline with codetrials-verify --public-key",
    "Import the vendor transmitter metadata and open a restricted event stream",
    "Run the fourteen-day Continuous Agent Assurance Pilot on one protected workflow",
  ],
};

export const signalsNarrative = `# Continuous Agent Assurance Signals (local_demo)
# a fact-only trust update; only local policy changes access
evidence freshness   fresh → stale
sign Security Event Token (RFC 8417, public key)
deliver over Shared-Signals stream (dry-run, SSRF-safe)
enterprise verifies independently (public key only)
local policy          → revoke_active_permits
Action Permit         → revoked (vendor passport untouched)
replay of same event  → blocked
signed Response Receipt proves exactly why`;
