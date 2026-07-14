import { HashChip, ProofChip, RiskBadge } from "@/components/badges";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { identityDemo, type IdentityDemo, type Recommendation } from "@/lib/data/identity";
import { riskTone, TONE_CLASS, type Tone } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

const REC_TONE: Record<Recommendation, Tone> = {
  allow_with_evidence: "good",
  require_human_approval: "warn",
  deny_until_fixed: "crit",
  revoke_or_rotate: "crit",
  insufficient_evidence: "muted",
};

export function IdentityDecisionCard({ identity = identityDemo }: { identity?: IdentityDemo }) {
  const tone = REC_TONE[identity.recommendation];
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Authorization decision</CardTitle>
        <HashChip value={identity.agent_identity_hash} label="agent" />
      </CardHeader>
      <div className={cn("text-2xl font-bold", TONE_CLASS[tone].text)}>
        {identity.recommendation}
      </div>
      <p className="mt-1 text-sm text-ink-muted">
        {identity.decision_state} · profile {identity.policy_profile} · overall risk{" "}
        {identity.overall_risk_bucket}
      </p>
      <div className="mt-3 grid grid-cols-2 gap-2 text-sm">
        <div className="rounded-lg border border-border bg-panel px-3 py-2">
          <div className="text-ink-muted">Agent</div>
          <div className="font-mono text-[13px] text-ink">{identity.agent_category}</div>
        </div>
        <div className="rounded-lg border border-border bg-panel px-3 py-2">
          <div className="text-ink-muted">Provider · runtime</div>
          <div className="text-ink">
            {identity.provider_category} · {identity.runtime_category}
          </div>
        </div>
      </div>
    </Card>
  );
}

export function AuthorizationEnvelopePanel({ identity = identityDemo }: { identity?: IdentityDemo }) {
  const auth = identity.authorization;
  const rows: [string, string][] = [
    ["task scope", auth.task_scope_bucket],
    ["tool scope", auth.tool_scope_bucket],
    ["mcp scope", auth.mcp_scope_bucket],
    ["github scope", auth.github_scope_bucket],
    ["credential scope", auth.credential_scope_bucket],
    ["time window", auth.time_window_bucket],
    ["approval", auth.approval_status_bucket],
  ];
  return (
    <Card>
      <CardHeader>
        <CardTitle>Authorization envelope</CardTitle>
        <HashChip value={identity.authorization_envelope_hash} label="env" />
      </CardHeader>
      <dl className="grid grid-cols-2 gap-2 text-sm">
        {rows.map(([label, value]) => (
          <div key={label} className="rounded-lg border border-border bg-panel px-3 py-2">
            <dt className="text-ink-muted">{label}</dt>
            <dd className="font-mono text-[13px] text-ink">{value}</dd>
          </div>
        ))}
      </dl>
    </Card>
  );
}

export function DelegationPanel({ identity = identityDemo }: { identity?: IdentityDemo }) {
  const d = identity.delegation;
  return (
    <Card>
      <CardHeader>
        <CardTitle>Delegation chain</CardTitle>
        <RiskBadge risk={d.recursive_delegation_bucket} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        {d.delegator_category} delegated via a{" "}
        <span className="font-mono text-ink">{d.delegation_type_category}</span> chain, depth{" "}
        {d.delegation_depth_bucket}, task scope {d.task_scope_bucket}.
      </p>
      <p className="mt-2 text-xs text-ink-muted">
        Recursive and overbroad delegation are represented as buckets — no delegator names, task
        text, repo names, or URLs.
      </p>
    </Card>
  );
}

export function ScopeRiskPanel({ identity = identityDemo }: { identity?: IdentityDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Scope risk</CardTitle>
        <RiskBadge risk={identity.scope.worst_risk_bucket} />
      </CardHeader>
      <ul className="space-y-1.5 text-sm">
        {identity.scope.findings.map((f) => (
          <li
            key={f.category}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12.5px] text-ink-secondary">{f.category}</span>
            <Badge tone={riskTone(f.risk_bucket)} dot>
              {f.risk_bucket}
            </Badge>
          </li>
        ))}
      </ul>
    </Card>
  );
}

export function TemporalValidityPanel({ identity = identityDemo }: { identity?: IdentityDemo }) {
  const t = identity.temporal;
  const tone: Tone = t.validity_bucket === "valid" ? "good" : "crit";
  return (
    <Card>
      <CardHeader>
        <CardTitle>Temporal validity</CardTitle>
        <Badge tone={tone} dot>
          {t.validity_bucket}
        </Badge>
      </CardHeader>
      <div className="grid grid-cols-3 gap-2 text-sm">
        {(["expired", "stale", "orphaned"] as const).map((key) => (
          <div key={key} className="rounded-lg border border-border bg-panel px-3 py-2 text-center">
            <div className="text-ink-muted">{key}</div>
            <div className={cn("font-semibold", t[key] ? "text-crit" : "text-good")}>
              {String(t[key])}
            </div>
          </div>
        ))}
      </div>
      <p className="mt-2 text-xs text-ink-muted">
        Validity buckets only — no timestamps, dates, or identifiers.
      </p>
    </Card>
  );
}

export function AccessReviewPanel({ identity = identityDemo }: { identity?: IdentityDemo }) {
  const r = identity.access_review;
  return (
    <Card>
      <CardHeader>
        <CardTitle>Access review</CardTitle>
        <Badge tone="info" dot>
          dry-run
        </Badge>
      </CardHeader>
      <div className={cn("text-lg font-semibold", TONE_CLASS[REC_TONE[r.recommendation]].text)}>
        {r.recommendation}
      </div>
      <p className="mt-1 text-sm text-ink-muted">overall risk {r.overall_risk_bucket}</p>
      <div className="mt-3">
        <div className="text-xs uppercase tracking-wide text-ink-muted">Revocation plan</div>
        <div className="mt-1.5 flex flex-wrap gap-1.5">
          {identity.revocation.actions.map((a) => (
            <span
              key={a}
              className="rounded-lg border border-border bg-panel px-2 py-1 font-mono text-[12px] text-ink-secondary"
            >
              {a}
            </span>
          ))}
        </div>
        <p className="mt-2 text-xs text-ink-muted">
          Recommends only — never grants or revokes real access. Confirm-gated and never executed
          live.
        </p>
      </div>
    </Card>
  );
}

export function IdentityProofPanel({ identity = identityDemo }: { identity?: IdentityDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Signed proof</CardTitle>
        <ProofChip status={identity.proof.status} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        A signed proof binds the registry, authorization envelope, policy decision, and evidence
        bundle. Verified generically — it attests the recorded evidence, not global runtime safety.
      </p>
      <ul className="mt-3 space-y-1">
        {identity.proof.artifact_hashes.map((a) => (
          <li key={a.name} className="flex items-center justify-between text-sm">
            <span className="text-ink-muted">{a.name}</span>
            <HashChip value={a.hash} />
          </li>
        ))}
      </ul>
    </Card>
  );
}

export function IdentityClaimsPanel({ identity = identityDemo }: { identity?: IdentityDemo }) {
  const c = identity.claims;
  const rows: [string, string][] = [
    ["issuer", c.issuer_category],
    ["claim type", c.claim_type_category],
    ["freshness", c.claim_freshness_bucket],
    ["signature", c.signature_status_bucket],
    ["attestation", c.attestation_status_bucket],
  ];
  return (
    <Card>
      <CardHeader>
        <CardTitle>Identity claims</CardTitle>
        <span className="text-xs text-ink-muted">stale / unsigned → risk signal</span>
      </CardHeader>
      <dl className="grid grid-cols-2 gap-2 text-sm">
        {rows.map(([label, value]) => (
          <div key={label} className="rounded-lg border border-border bg-panel px-3 py-2">
            <dt className="text-ink-muted">{label}</dt>
            <dd className="font-mono text-[13px] text-ink">{value}</dd>
          </div>
        ))}
      </dl>
    </Card>
  );
}

export function IdentityLimitationsCard() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>What this is — and is not</CardTitle>
      </CardHeader>
      <ul className="space-y-1.5 text-sm text-ink-secondary">
        <li>Source-free authorization evidence — hashes, buckets, categories, reason codes only.</li>
        <li>Not an IAM/SSO/PAM provider; complements Okta, Entra, Vault, Delinea, CyberArk.</li>
        <li>Recommends only — it never grants or auto-revokes real access.</li>
        <li>Proof attests recorded evidence and the decision, not global runtime safety.</li>
      </ul>
    </Card>
  );
}

export function IdentitySourceFreeBanner() {
  return <SourceFreeBanner />;
}
