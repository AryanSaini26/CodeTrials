import { ShieldAlert, ShieldCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import {
  exchangePilotDemo,
  type ExchangePilotDemo,
  type PilotDecision,
} from "@/lib/data/exchange-pilot";
import { type Tone } from "@/lib/design/tokens";

const DECISION_TONE: Record<PilotDecision, Tone> = {
  admit: "good",
  approval_required: "warn",
  refuse: "crit",
  insufficient_evidence: "info",
};

const DOMAIN_TONE: Record<string, Tone> = {
  vendor: "info",
  enterprise: "good",
  shared: "muted",
};

export function BilateralPanel({ d = exchangePilotDemo }: { d?: ExchangePilotDemo }) {
  return (
    <Card id="bilateral" className="lg:col-span-2">
      <CardHeader>
        <CardTitle>Bilateral pilot flow</CardTitle>
        <Badge tone={d.no_shared_signing_secret ? "good" : "crit"}>
          {d.no_shared_signing_secret ? "no shared secret" : "shared secret"}
        </Badge>
      </CardHeader>
      <ol className="mt-2 space-y-2">
        {d.stages.map((stage) => (
          <li
            key={stage.key}
            className="flex items-start gap-3 rounded-lg border border-border bg-bg-secondary p-3"
          >
            <Badge tone={DOMAIN_TONE[stage.domain] ?? "muted"}>{stage.domain}</Badge>
            <div>
              <p className="text-sm font-semibold">{stage.label}</p>
              <p className="text-[13px] text-ink-secondary">{stage.detail}</p>
            </div>
          </li>
        ))}
      </ol>
      <p className="mt-3 text-[13px] text-ink-muted">
        The vendor holds a private key; the enterprise verifies with the public key only.
      </p>
    </Card>
  );
}

export function DecisionsPanel({ d = exchangePilotDemo }: { d?: ExchangePilotDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Admission decisions</CardTitle>
      </CardHeader>
      <div className="space-y-2 text-[13px]">
        <Row label="MCP read tool">
          <Badge tone={DECISION_TONE[d.mcp_decision]}>{d.mcp_decision}</Badge>
        </Row>
        <Row label="GitHub PR write">
          <Badge tone={DECISION_TONE[d.github_decision]}>{d.github_decision}</Badge>
        </Row>
        <Row label="Passport verified (public key only)">
          <Badge tone={d.passport_verified_public_key_only ? "good" : "crit"}>
            {d.passport_verified_public_key_only ? "yes" : "no"}
          </Badge>
        </Row>
        <Row label="Receipt verified (public key only)">
          <Badge tone={d.receipt_verified_public_key_only ? "good" : "crit"}>
            {d.receipt_verified_public_key_only ? "yes" : "no"}
          </Badge>
        </Row>
      </div>
    </Card>
  );
}

export function PilotAttackPanel({ d = exchangePilotDemo }: { d?: ExchangePilotDemo }) {
  return (
    <Card id="attack" className="lg:col-span-2">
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
            <Badge tone="muted">{c.outcome}</Badge>
          </div>
        ))}
      </div>
    </Card>
  );
}

export function PerformancePanel({ d = exchangePilotDemo }: { d?: ExchangePilotDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Observed vs. target</CardTitle>
      </CardHeader>
      <div className="space-y-2 text-[13px]">
        <Row label="Verify p95 (observed)">
          <span className="font-mono text-ink-secondary">
            {d.performance.observed_verify_p95_ms} ms
          </span>
        </Row>
        <Row label="Verify p95 (target)">
          <span className="font-mono text-ink-muted">
            {d.performance.target_verify_p95_ms} ms
          </span>
        </Row>
      </div>
      <p className="mt-3 text-[13px] text-ink-muted">
        Targets are engineering goals reported separately from observed values, which are never
        fabricated. The reference Ed25519 is dev/pilot signing only.
      </p>
    </Card>
  );
}

function Row({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <span className="text-ink-muted">{label}</span>
      <span>{children}</span>
    </div>
  );
}
