import { ArrowRight } from "lucide-react";
import { HashChip, ProofChip, RiskBadge } from "@/components/badges";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import {
  controlTowerDemo,
  type ControlStatus,
  type ControlTowerDemo,
  type SloStatus,
} from "@/lib/data/control-tower";
import { riskTone, TONE_CLASS, type RiskBucket, type Tone } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

const CONTROL_TONE: Record<ControlStatus, Tone> = {
  passing: "good",
  warning: "warn",
  failing: "crit",
  missing_evidence: "info",
  not_applicable: "muted",
  unknown: "muted",
};

const SLO_TONE: Record<SloStatus, Tone> = {
  met: "good",
  at_risk: "warn",
  breached: "crit",
  missing_evidence: "info",
  unknown: "muted",
};

export function PostureSnapshotCard({ ct = controlTowerDemo }: { ct?: ControlTowerDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Posture snapshot</CardTitle>
        <HashChip value={ct.snapshot_hash} label="snapshot" />
      </CardHeader>
      <div className={cn("text-2xl font-bold", TONE_CLASS[riskTone(ct.overall_risk_bucket)].text)}>
        {ct.overall_risk_bucket} risk
      </div>
      <p className="mt-1 text-sm text-ink-muted">
        period {ct.period_bucket} · {ct.source_categories_present.length} source(s) present
      </p>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {ct.source_categories_present.map((s) => (
          <span key={s} className="rounded border border-border bg-panel px-1.5 py-0.5 font-mono text-[11px] text-ink-secondary">
            {s}
          </span>
        ))}
      </div>
    </Card>
  );
}

export function ControlValidationGrid({ ct = controlTowerDemo }: { ct?: ControlTowerDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Control validation</CardTitle>
        <span className="text-xs text-ink-muted">
          {ct.controls.filter((c) => c.status === "failing").length} failing
        </span>
      </CardHeader>
      <div className="grid grid-cols-1 gap-1.5 text-sm sm:grid-cols-2">
        {ct.controls.map((c) => (
          <div
            key={c.control_category}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[11.5px] text-ink-secondary">{c.control_category}</span>
            <Badge tone={CONTROL_TONE[c.status]} dot>
              {c.status}
            </Badge>
          </div>
        ))}
      </div>
    </Card>
  );
}

export function PolicySloPanel({ ct = controlTowerDemo }: { ct?: ControlTowerDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Policy SLOs</CardTitle>
        <span className="text-xs text-ink-muted">
          {ct.slos.filter((s) => s.status === "breached").length} breached
        </span>
      </CardHeader>
      <ul className="space-y-1.5 text-sm">
        {ct.slos.map((s) => (
          <li
            key={s.slo_category}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[11.5px] text-ink-secondary">{s.slo_category}</span>
            <Badge tone={SLO_TONE[s.status]} dot>
              {s.status}
            </Badge>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-xs text-ink-muted">
        Status buckets only — never fake exact percentages.
      </p>
    </Card>
  );
}

export function TriagePriorityBoard({ ct = controlTowerDemo }: { ct?: ControlTowerDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Triage priority</CardTitle>
        <RiskBadge risk={ct.triage.top_priority_bucket} />
      </CardHeader>
      <ul className="space-y-1.5 text-sm">
        {ct.triage.items.map((i) => (
          <li
            key={i.signal_category}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[11.5px] text-ink-secondary">{i.signal_category}</span>
            <div className="flex items-center gap-1.5">
              <RiskBadge risk={i.priority_bucket} />
              <span className="text-[11px] text-ink-muted">conf {i.confidence_bucket}</span>
            </div>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-xs text-ink-muted">
        Bucketed priority; missing evidence lowers confidence. No fake precision.
      </p>
    </Card>
  );
}

export function MobilizationPlanPanel({ ct = controlTowerDemo }: { ct?: ControlTowerDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Mobilization plan</CardTitle>
        <Badge tone="info" dot>
          dry-run
        </Badge>
      </CardHeader>
      <ul className="space-y-1.5 text-sm">
        {ct.mobilization.actions.map((a) => (
          <li
            key={a.mobilization_category}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[11.5px] text-ink-secondary">
              {a.mobilization_category}
            </span>
            <span className="text-[11px] text-ink-muted">{a.owner_category}</span>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-xs text-ink-muted">
        Maps risk to owner categories — confirm-gated and never executed live.
      </p>
    </Card>
  );
}

export function WeeklyDigestPreview({ ct = controlTowerDemo }: { ct?: ControlTowerDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Weekly risk digest</CardTitle>
        <Badge tone="cyan">weekly</Badge>
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        What changed: <span className="font-mono text-ink">{ct.trends.risk_direction}</span>. Top new
        risks and control failures summarized for AppSec/platform/security leadership.
      </p>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {ct.drift.findings.slice(0, 3).map((f) => (
          <span key={f.drift_category} className="rounded-lg border border-border bg-panel px-2 py-1 font-mono text-[11.5px] text-ink-secondary">
            {f.drift_category}
          </span>
        ))}
      </div>
      <p className="mt-2 text-xs text-ink-muted">No production, revenue, or customer claims.</p>
    </Card>
  );
}

export function MonthlyReportPreview({ ct = controlTowerDemo }: { ct?: ControlTowerDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Monthly control report</CardTitle>
        <Badge tone="violet">monthly</Badge>
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        A monthly source-free summary of control health, SLO status, and posture trends over the
        recurring snapshot cadence.
      </p>
      <div className="mt-3 grid grid-cols-3 gap-2 text-center text-sm">
        <div className="rounded-lg border border-border bg-panel px-2 py-2">
          <div className="text-ink-muted">controls</div>
          <div className="font-semibold text-crit">
            {ct.controls.filter((c) => c.status === "failing").length} failing
          </div>
        </div>
        <div className="rounded-lg border border-border bg-panel px-2 py-2">
          <div className="text-ink-muted">SLOs</div>
          <div className="font-semibold text-crit">
            {ct.slos.filter((s) => s.status === "breached").length} breached
          </div>
        </div>
        <div className="rounded-lg border border-border bg-panel px-2 py-2">
          <div className="text-ink-muted">trend</div>
          <div className="font-semibold text-warn">{ct.trends.risk_direction}</div>
        </div>
      </div>
    </Card>
  );
}

export function AlertExportPreview({ ct = controlTowerDemo }: { ct?: ControlTowerDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Alert preview</CardTitle>
        <RiskBadge risk={ct.alert_preview.severity_bucket} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        Profile <span className="font-mono text-ink">{ct.alert_preview.alert_profile}</span> ·{" "}
        {ct.alert_preview.summary_category}
      </p>
      <p className="mt-2 text-xs text-ink-muted">
        Categories and buckets only — no destinations, webhook URLs, channels, or tokens. Export is
        dry-run and confirm-gated; it never calls an external service.
      </p>
    </Card>
  );
}

export function TicketExportPreview({ ct = controlTowerDemo }: { ct?: ControlTowerDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Ticket preview</CardTitle>
        <RiskBadge risk={ct.ticket_preview.priority_bucket} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        Profile <span className="font-mono text-ink">{ct.ticket_preview.ticket_profile}</span>
      </p>
      <div className="mt-2 flex flex-wrap gap-1.5">
        {ct.ticket_preview.remediation_categories.map((c) => (
          <span key={c} className="rounded-lg border border-border bg-panel px-2 py-1 font-mono text-[11.5px] text-ink-secondary">
            {c}
          </span>
        ))}
      </div>
      <p className="mt-2 text-xs text-ink-muted">
        Never opens a real ticket — dry-run and confirm-gated.
      </p>
    </Card>
  );
}

export function ControlTowerProofPanel({ ct = controlTowerDemo }: { ct?: ControlTowerDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Signed continuous proof</CardTitle>
        <ProofChip status={ct.proof.status} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        A signed proof binds the posture snapshot, drift, controls, SLO status, and evidence bundle.
        Verified generically — it attests the recorded posture over time, not global runtime safety,
        and never exports or remediates.
      </p>
      <ul className="mt-3 space-y-1">
        {ct.proof.artifact_hashes.map((a) => (
          <li key={a.name} className="flex items-center justify-between text-sm">
            <span className="text-ink-muted">{a.name}</span>
            <HashChip value={a.hash} />
          </li>
        ))}
      </ul>
    </Card>
  );
}

export function ControlTowerNextActionRail({ ct = controlTowerDemo }: { ct?: ControlTowerDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>What this is — and is not</CardTitle>
      </CardHeader>
      <ul className="space-y-1.5 text-sm text-ink-secondary">
        <li>Source-free continuous agentic-risk evidence — categories, buckets, hashes only.</li>
        <li>Not a SIEM/SOAR or ticketing system; monitoring is local and fixture-first.</li>
        <li>No background daemon; exports and remediation are dry-run and confirm-gated.</li>
        <li>Proof attests recorded posture over time, not global runtime safety.</li>
      </ul>
      <div className="mt-3 flex items-center gap-2 text-xs text-ink-muted">
        <span>Worst drift</span>
        <ArrowRight className="h-3 w-3" />
        <RiskBadge risk={ct.drift.worst_severity_bucket === "none" ? "low" : ct.drift.worst_severity_bucket as RiskBucket} />
      </div>
    </Card>
  );
}

export function ControlTowerSourceFreeBanner() {
  return <SourceFreeBanner />;
}
