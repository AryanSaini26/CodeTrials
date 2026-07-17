import { ShieldAlert, ShieldCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { signalsDemo, type SignalDecision, type SignalsDemo } from "@/lib/data/signals";
import { type Tone } from "@/lib/design/tokens";

const DECISION_TONE: Record<SignalDecision, Tone> = {
  no_change: "good",
  re_evaluate: "info",
  narrow_future_permits: "warn",
  require_human_approval: "warn",
  revoke_active_permits: "crit",
  suspend_passport: "crit",
  suspend_issuer: "crit",
};

const DOMAIN_TONE: Record<string, Tone> = {
  vendor: "info",
  enterprise: "good",
  shared: "muted",
};

export function SignalFlowPanel({ d = signalsDemo }: { d?: SignalsDemo }) {
  return (
    <Card id="flow" className="lg:col-span-2">
      <CardHeader>
        <CardTitle>Signal exchange flow</CardTitle>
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
        The transmitter reports facts; only the enterprise&rsquo;s local policy changes access.
      </p>
    </Card>
  );
}

export function SignalDecisionPanel({ d = signalsDemo }: { d?: SignalsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Receiver decision</CardTitle>
        <Badge tone={DECISION_TONE[d.local_decision]}>{d.local_decision}</Badge>
      </CardHeader>
      <div className="space-y-2 text-[13px]">
        <Row label="Event">
          <span className="font-mono text-ink-secondary">{d.event_type}</span>
        </Row>
        <Row label="Event verified (public key)">
          <Badge tone={d.event_verified ? "good" : "crit"}>{d.event_verified ? "yes" : "no"}</Badge>
        </Row>
        <Row label="Local status">
          <span className="text-ink-secondary">
            {d.previous_local_status} → {d.new_local_status}
          </span>
        </Row>
        <Row label="Permit revoked">
          <Badge tone={d.permit_revoked ? "crit" : "good"}>{d.permit_revoked ? "yes" : "no"}</Badge>
        </Row>
        <Row label="Replay blocked">
          <Badge tone={d.replay_blocked ? "good" : "crit"}>{d.replay_blocked ? "yes" : "no"}</Badge>
        </Row>
        <Row label="Response receipt verified">
          <Badge tone={d.response_receipt_verified ? "good" : "crit"}>
            {d.response_receipt_verified ? "yes" : "no"}
          </Badge>
        </Row>
      </div>
    </Card>
  );
}

export function SignalConformancePanel({ d = signalsDemo }: { d?: SignalsDemo }) {
  return (
    <Card id="conformance" className="lg:col-span-2">
      <CardHeader>
        <CardTitle>Conformance &amp; adversarial suite</CardTitle>
        <Badge tone={d.adversarial.all_blocked && d.conformance.all_passed ? "good" : "crit"}>
          {d.conformance.passed}/{d.conformance.total} · {d.adversarial.blocked}/
          {d.adversarial.total} blocked
        </Badge>
      </CardHeader>
      <div className="grid gap-2 sm:grid-cols-2">
        {d.adversarial.cases.map((c) => (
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
          </div>
        ))}
      </div>
    </Card>
  );
}

export function SignalReliabilityPanel({ d = signalsDemo }: { d?: SignalsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Observed vs. target</CardTitle>
      </CardHeader>
      <div className="space-y-2 text-[13px]">
        <Row label="Receiver verify p95 (observed)">
          <span className="font-mono text-ink-secondary">
            {d.reliability.observed_receiver_verify_p95_ms} ms
          </span>
        </Row>
        <Row label="Receiver verify p95 (target)">
          <span className="font-mono text-ink-muted">
            {d.reliability.target_receiver_verify_p95_ms} ms
          </span>
        </Row>
      </div>
      <p className="mt-3 text-[13px] text-ink-muted">
        Targets are engineering goals reported separately from observed values, which are never
        fabricated.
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
