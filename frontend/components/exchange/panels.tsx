import { ArrowRight, ShieldAlert, ShieldCheck } from "lucide-react";
import { HashChip, ProofChip } from "@/components/badges";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import {
  type AdmissionDecision,
  exchangeDemo,
  type ExchangeDemo,
  type Posture,
} from "@/lib/data/exchange";
import { type Tone } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

const DECISION_TONE: Record<AdmissionDecision, Tone> = {
  allow: "good",
  require_approval: "warn",
  deny: "crit",
  insufficient_evidence: "info",
};

const POSTURE_TONE: Record<Posture, Tone> = {
  healthy: "good",
  restricted: "warn",
  approval_required: "warn",
  blocked: "crit",
  insufficient_evidence: "info",
};

function statusTone(status: string): Tone {
  if (["verified", "valid", "allow", "healthy", "allowed"].includes(status)) return "good";
  if (["require_approval", "restricted", "revoked"].includes(status)) return "warn";
  if (["deny", "blocked", "invalid", "bypass"].includes(status)) return "crit";
  return "info";
}

export function ExchangePipelinePanel({ d = exchangeDemo }: { d?: ExchangeDemo }) {
  return (
    <Card id="admission" className="lg:col-span-2">
      <CardHeader>
        <CardTitle>Admission pipeline</CardTitle>
        <Badge tone={DECISION_TONE[d.decision.decision]}>{d.decision.decision}</Badge>
      </CardHeader>
      <ol className="mt-2 space-y-2">
        {d.pipeline.map((stage) => (
          <li
            key={stage.key}
            className="flex items-start gap-3 rounded-lg border border-border bg-bg-secondary p-3"
          >
            <Badge tone={statusTone(stage.status)}>{stage.status}</Badge>
            <div>
              <p className="text-sm font-semibold">{stage.label}</p>
              <p className="text-[13px] text-ink-secondary">{stage.detail}</p>
            </div>
          </li>
        ))}
      </ol>
      <p className="mt-3 text-[13px] text-ink-muted">
        Every gate fails closed — the most restrictive decision always wins.
      </p>
    </Card>
  );
}

export function PassportPanel({ d = exchangeDemo }: { d?: ExchangeDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Assurance Passport</CardTitle>
        <Badge tone={POSTURE_TONE[d.passport.posture]}>{d.passport.posture}</Badge>
      </CardHeader>
      <p className="text-[13px] text-ink-secondary">
        Composes existing CodeTrials evidence into a short-lived, signed posture — never a
        &ldquo;safe agent&rdquo; score.
      </p>
      <div className="mt-3 space-y-2">
        {d.evidence.map((source) => (
          <div key={source.source} className="flex items-center justify-between text-[13px]">
            <span className="font-mono text-ink-secondary">{source.source}</span>
            <span className="flex items-center gap-2">
              <Badge tone={statusTone(source.status)}>{source.status}</Badge>
              <span className="text-ink-muted">{source.freshness}</span>
            </span>
          </div>
        ))}
      </div>
      <div className="mt-3 flex flex-wrap gap-1">
        {d.passport.approved_categories.map((c) => (
          <Badge key={c} tone="good">
            {c}
          </Badge>
        ))}
        {d.passport.approval_required_categories.map((c) => (
          <Badge key={c} tone="warn">
            {c} · approval
          </Badge>
        ))}
      </div>
    </Card>
  );
}

export function DecisionPanel({ d = exchangeDemo }: { d?: ExchangeDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Decision &amp; permit</CardTitle>
        <ProofChip status={d.proof.proof_status} />
      </CardHeader>
      <dl className="space-y-2 text-[13px]">
        <Row label="Decision">
          <Badge tone={DECISION_TONE[d.decision.decision]}>{d.decision.decision}</Badge>
        </Row>
        <Row label="Capability">
          <span className="font-mono text-ink-secondary">{d.decision.capability_category}</span>
        </Row>
        <Row label="Surface">
          <span className="font-mono text-ink-secondary">{d.decision.protected_surface}</span>
        </Row>
        <Row label="Permit">
          <Badge tone={statusTone(d.permit.permit_status)}>
            {d.permit.permit_status} · single-use
          </Badge>
        </Row>
        <Row label="Enforcement">
          <Badge tone={statusTone(d.enforcement.outcome)}>
            {d.enforcement.gateway_mode} · {d.enforcement.outcome}
          </Badge>
        </Row>
        <Row label="Request">
          <HashChip value={d.decision.request_hash} />
        </Row>
        <Row label="Receipt">
          <HashChip value={d.proof.receipt_hash} />
        </Row>
      </dl>
      <div className="mt-2 flex flex-wrap gap-1">
        {d.decision.reason_codes.map((code) => (
          <Badge key={code} tone="muted">
            {code}
          </Badge>
        ))}
      </div>
    </Card>
  );
}

export function FederationPanel({ d = exchangeDemo }: { d?: ExchangeDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Federation &amp; degradation</CardTitle>
        <Badge tone={statusTone(d.federation.proof_status)}>{d.federation.proof_status}</Badge>
      </CardHeader>
      <p className="text-[13px] text-ink-secondary">
        A cross-org proof verifies offline against the relying party&rsquo;s own trust bundle — no
        global registry.
      </p>
      <dl className="mt-3 space-y-2 text-[13px]">
        <Row label="Trust bundle">
          <HashChip value={d.federation.trust_bundle_hash} />
        </Row>
        <Row label="Issuers">
          <span className="flex gap-1">
            {d.federation.issuers.map((issuer, i) => (
              <Badge key={i} tone="info">
                {issuer.trust_tier}
              </Badge>
            ))}
          </span>
        </Row>
        <Row label="Proof tier">
          <Badge tone="info">{d.federation.trust_tier}</Badge>
        </Row>
      </dl>
      <div className="mt-3 rounded-lg border border-border bg-bg-secondary p-3 text-[13px]">
        <p className="font-semibold">Posture degradation</p>
        <p className="text-ink-secondary">
          {d.degradation.before_posture} → {d.degradation.after_posture} ·{" "}
          {d.degradation.revoke_required ? "permits revoked" : "permits retained"}
        </p>
      </div>
    </Card>
  );
}

export function AttackSuitePanel({ d = exchangeDemo }: { d?: ExchangeDemo }) {
  return (
    <Card id="attack-suite" className="lg:col-span-2">
      <CardHeader>
        <CardTitle>Adversarial attack suite</CardTitle>
        <Badge tone={d.attack_suite.all_blocked ? "good" : "crit"}>
          {d.attack_suite.blocked}/{d.attack_suite.total} blocked
        </Badge>
      </CardHeader>
      <div className="grid gap-2 sm:grid-cols-2">
        {d.attack_suite.cases.map((c) => (
          <div
            key={c.name}
            className="flex items-center gap-2 rounded-lg border border-border bg-bg-secondary p-2.5 text-[13px]"
          >
            {c.blocked ? (
              <ShieldCheck className="h-4 w-4 shrink-0 text-good" />
            ) : (
              <ShieldAlert className="h-4 w-4 shrink-0 text-crit" />
            )}
            <span className="font-mono text-ink-secondary">{c.name}</span>
            <Badge tone="muted">{c.actual}</Badge>
          </div>
        ))}
      </div>
    </Card>
  );
}

export function ExchangeNextActionRail({ d = exchangeDemo }: { d?: ExchangeDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Next actions</CardTitle>
      </CardHeader>
      <ul className="space-y-2">
        {d.next_actions.map((action) => (
          <li key={action} className="flex items-start gap-2 text-[13px] text-ink-secondary">
            <ArrowRight className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan" />
            {action}
          </li>
        ))}
      </ul>
    </Card>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className={cn("flex items-center justify-between gap-3")}>
      <dt className="text-ink-muted">{label}</dt>
      <dd>{children}</dd>
    </div>
  );
}
