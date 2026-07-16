import { ArrowRight } from "lucide-react";
import { HashChip, ProofChip } from "@/components/badges";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import {
  contractsDemo,
  type ContractsDemo,
  type ContractStatus,
  type ObjectiveStatus,
} from "@/lib/data/contracts";
import { type Tone } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

const STATUS_TONE: Record<ObjectiveStatus, Tone> = {
  met: "good",
  at_risk: "warn",
  breached: "crit",
  insufficient_evidence: "info",
  not_applicable: "muted",
};

const CONTRACT_TONE: Record<ContractStatus, Tone> = {
  healthy: "good",
  at_risk: "warn",
  breached: "crit",
  insufficient_evidence: "info",
  expired: "muted",
};

const CONTRACT_BAR: Record<ContractStatus, string> = {
  healthy: "bg-good",
  at_risk: "bg-warn",
  breached: "bg-crit",
  insufficient_evidence: "bg-info",
  expired: "bg-ink-muted",
};

export function ContractOverviewPanel({ d = contractsDemo }: { d?: ContractsDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Contract overview</CardTitle>
        <Badge tone={CONTRACT_TONE[d.contract_status]}>{d.contract_status}</Badge>
      </CardHeader>
      <div className="mt-1 flex items-center gap-2">
        <HashChip value={d.contract_id} label="contract" />
        <span className="text-xs text-ink-muted">
          {d.profile} · review {d.term.review_frequency}
        </span>
      </div>
      <div className="mt-3 grid grid-cols-4 gap-2 text-center text-sm">
        <div className="rounded-lg border border-border bg-panel py-2">
          <div className="text-good">{d.objective_summary.met}</div>
          <div className="text-[10px] text-ink-muted">met</div>
        </div>
        <div className="rounded-lg border border-border bg-panel py-2">
          <div className="text-warn">{d.objective_summary.at_risk}</div>
          <div className="text-[10px] text-ink-muted">at risk</div>
        </div>
        <div className="rounded-lg border border-border bg-panel py-2">
          <div className="text-crit">{d.objective_summary.breached}</div>
          <div className="text-[10px] text-ink-muted">breached</div>
        </div>
        <div className="rounded-lg border border-border bg-panel py-2">
          <div className="text-info">{d.objective_summary.insufficient}</div>
          <div className="text-[10px] text-ink-muted">insufficient</div>
        </div>
      </div>
    </Card>
  );
}

export function ObjectiveScorecard({ d = contractsDemo }: { d?: ContractsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Objective scorecard</CardTitle>
        <span className="text-xs text-ink-muted">{d.objectives.length} objectives</span>
      </CardHeader>
      <div className="space-y-1.5 text-sm">
        {d.objectives.map((o) => (
          <div
            key={o.objective_id}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12px] text-ink-secondary">
              {o.objective_id} · {o.category}
            </span>
            <Badge tone={STATUS_TONE[o.status]}>{o.status}</Badge>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">
        Result statuses and buckets only — composes existing evidence; no new detector.
      </p>
    </Card>
  );
}

export function TrendTimeline({ d = contractsDemo }: { d?: ContractsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Trend</CardTitle>
        <Badge tone={d.trend.direction === "improved" ? "good" : "warn"}>
          {d.trend.direction}
        </Badge>
      </CardHeader>
      <div className="flex items-end justify-between gap-2">
        {d.trend.history.map((p) => {
          const height = { healthy: 24, at_risk: 56, breached: 92, insufficient_evidence: 40,
            expired: 40 }[p.contract_status];
          return (
            <div key={p.period_bucket} className="flex flex-1 flex-col items-center gap-1">
              <div
                className={cn("w-full rounded-t", CONTRACT_BAR[p.contract_status])}
                style={{ height }}
              />
              <span className="font-mono text-[10px] text-ink-muted">{p.period_bucket}</span>
            </div>
          );
        })}
      </div>
      <p className="mt-3 text-xs text-ink-muted">
        Source-free status buckets over the result ledger (hash-chained).
      </p>
    </Card>
  );
}

export function ExceptionsPanel({ d = contractsDemo }: { d?: ContractsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Exceptions</CardTitle>
        <span className="text-xs text-ink-muted">{d.exceptions.length} active</span>
      </CardHeader>
      <div className="space-y-1.5 text-sm">
        {d.exceptions.map((e) => (
          <div
            key={e.objective_category}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12px] text-ink-secondary">
              {e.objective_category} · risk {e.risk_acceptance_bucket}
            </span>
            <Badge tone="muted">exp {e.expiry_date}</Badge>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">
        Categories and dates only — no free-form notes or identities.
      </p>
    </Card>
  );
}

export function RemediationPanel({ d = contractsDemo }: { d?: ContractsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Remediation</CardTitle>
        <span className="text-xs text-ink-muted">{d.remediation.length} commitments</span>
      </CardHeader>
      <div className="space-y-1.5 text-sm">
        {d.remediation.map((r) => (
          <div
            key={r.objective_id}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12px] text-ink-secondary">
              {r.objective_id} · {r.category}
            </span>
            <Badge tone={r.status === "planned" ? "info" : "warn"}>{r.status}</Badge>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">Commitments only — no live action is performed.</p>
    </Card>
  );
}

export function ContractProofPanel({ d = contractsDemo }: { d?: ContractsDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Assurance proof</CardTitle>
        <ProofChip status={d.proof.proof_status} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        Signs recorded source-free assurance evidence — not global runtime safety. Independently
        verifiable with <span className="font-mono">codetrials-verify</span>.
      </p>
      <div className="mt-3 space-y-1.5">
        {d.proof.covered.map((c) => (
          <div key={c.name} className="flex items-center justify-between text-sm">
            <span className="text-ink-secondary">{c.name}</span>
            <HashChip value={c.hash} />
          </div>
        ))}
      </div>
      <div className="mt-3">
        <HashChip value={d.proof.signature} label="signature" />
      </div>
    </Card>
  );
}

export function RenewalPanel({ d = contractsDemo }: { d?: ContractsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Renewal readiness</CardTitle>
        <Badge tone={d.renewal.renewal_state === "strong_candidate" ? "good" : "cyan"}>
          {d.renewal.renewal_state}
        </Badge>
      </CardHeader>
      <p className="text-sm text-ink-muted">{d.renewal.run_count} runs completed.</p>
      <div className="mt-3 space-y-1.5 text-sm">
        {d.renewal.expansion_options.map((o) => (
          <div key={o.expansion_category} className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5">
            <span className="font-mono text-[12px] text-ink-secondary">{o.expansion_category}</span>
            <Badge tone="muted">{o.basis}</Badge>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">
        Evidence-backed — no fabricated ROI, savings, or incident-prevention claims.
      </p>
    </Card>
  );
}

export function ContractNextActionRail({ d = contractsDemo }: { d?: ContractsDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Next actions</CardTitle>
      </CardHeader>
      <ul className="space-y-2 text-sm text-ink-secondary">
        {d.next_actions.map((a) => (
          <li key={a} className="flex items-start gap-2">
            <ArrowRight className="mt-0.5 h-4 w-4 shrink-0 text-cyan" />
            <span className="font-mono text-[12.5px]">{a}</span>
          </li>
        ))}
      </ul>
    </Card>
  );
}

export function ContractSourceFreeBanner() {
  return <SourceFreeBanner />;
}
