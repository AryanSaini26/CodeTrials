import { ArrowRight } from "lucide-react";
import { HashChip, ProofChip, RiskBadge } from "@/components/badges";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import {
  assessmentDemo,
  type AssessmentDemo,
  type ReviewStatus,
} from "@/lib/data/assessment";
import { type Tone } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

const REVIEW_TONE: Record<ReviewStatus, Tone> = {
  new: "info",
  triaged: "cyan",
  accepted_risk: "warn",
  needs_fix: "crit",
  false_positive: "muted",
  fixed: "good",
  deferred: "muted",
  insufficient_evidence: "warn",
};

const CONNECTOR_TONE: Record<string, Tone> = {
  validated: "good",
  configured: "cyan",
  warning: "warn",
  optional_missing: "muted",
  not_configured: "crit",
  blocked: "crit",
};

export function AssessmentScopePanel({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Assessment scope</CardTitle>
        <HashChip value={d.assessment_hash} label="scope" />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        Deployment <span className="font-mono text-ink">{d.deployment_mode_bucket}</span> · privacy{" "}
        <span className="font-mono text-ink">{d.privacy_profile}</span>
      </p>
      <p className="mt-2 text-xs text-ink-muted">
        Install mode <span className="font-mono">{d.install_mode_bucket}</span>. Source-free scope;
        categories and buckets only.
      </p>
    </Card>
  );
}

export function ConnectionPlanPanel({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  const missing = d.connectors.filter(
    (c) => c.required && c.connection_status_bucket !== "validated").length;
  return (
    <Card>
      <CardHeader>
        <CardTitle>Connection plan</CardTitle>
        <Badge tone={missing === 0 ? "good" : "crit"}>
          {missing === 0 ? "ready" : `${missing} required missing`}
        </Badge>
      </CardHeader>
      <div className="grid grid-cols-1 gap-1.5 text-sm sm:grid-cols-2">
        {d.connectors.map((c) => (
          <div
            key={c.evidence_source_category}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12px] text-ink-secondary">
              {c.evidence_source_category}
              {c.required ? "*" : ""}
            </span>
            <Badge tone={CONNECTOR_TONE[c.connection_status_bucket] ?? "muted"}>
              {c.connection_status_bucket}
            </Badge>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">
        Status buckets and env-variable names only — never URLs, repo names, identities, or tokens.
      </p>
    </Card>
  );
}

export function ConnectorDoctorGrid({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return <ConnectionPlanPanel d={d} />;
}

export function AssessmentRunTimeline({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Assessment run</CardTitle>
        <Badge tone={d.run.state === "assessment_complete" ? "good" : "warn"}>{d.run.state}</Badge>
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        {d.run.modules_ran}/{d.run.module_count} v3.x modules orchestrated. Not a new detection
        engine — CodeTrials composes the existing signed proofs.
      </p>
    </Card>
  );
}

export function FindingRiskCard({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Top findings</CardTitle>
        <span className="text-xs text-ink-muted">{d.findings.length} findings</span>
      </CardHeader>
      <div className="space-y-1.5 text-sm">
        {d.findings.map((f) => (
          <div
            key={f.finding_hash}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12px] text-ink-secondary">{f.finding_category}</span>
            <RiskBadge risk={f.priority_bucket} />
          </div>
        ))}
      </div>
    </Card>
  );
}

export function FindingReviewBoard({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Finding review</CardTitle>
        <span className="text-xs text-ink-muted">source-free review</span>
      </CardHeader>
      <div className="space-y-1.5 text-sm">
        {d.findings.map((f) => (
          <div
            key={f.finding_hash}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12px] text-ink-secondary">
              {f.finding_category} · {f.owner_category}
            </span>
            <Badge tone={REVIEW_TONE[f.review_status_bucket]}>{f.review_status_bucket}</Badge>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">
        Status buckets and note categories only — no raw notes or real identities. Updates are
        dry-run and confirm-gated.
      </p>
    </Card>
  );
}

export function RemediationRoadmapPanel({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Remediation roadmap</CardTitle>
        <span className="text-xs text-ink-muted">7 / 30 / 60 day + continuous</span>
      </CardHeader>
      <div className="space-y-1.5 text-sm">
        {d.remediation.map((r) => (
          <div
            key={`${r.window}-${r.remediation_category}`}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12px] text-ink-secondary">
              {r.window}: {r.remediation_category}
            </span>
            <RiskBadge risk={r.priority_bucket} />
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">Links finding and evidence hashes. No fake ROI.</p>
    </Card>
  );
}

export function EvidencePackagePanel({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Evidence package</CardTitle>
        <ProofChip status={d.proof.proof_status} />
      </CardHeader>
      <div className="space-y-1.5">
        {d.proof.covered.map((c) => (
          <div key={c.name} className="flex items-center justify-between text-sm">
            <span className="text-ink-secondary">{c.name}</span>
            <HashChip value={c.hash} />
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">Source-free artifact hashes only.</p>
    </Card>
  );
}

export function AssessmentProofPanel({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Assessment proof</CardTitle>
        <ProofChip status={d.proof.proof_status} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        Signs the recorded source-free assessment evidence — not global runtime safety.
      </p>
      <div className="mt-3">
        <HashChip value={d.proof.signature} label="signature" />
      </div>
    </Card>
  );
}

export function AssessmentReportPreview({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Assessment report</CardTitle>
        <Badge tone="cyan">buyer-ready</Badge>
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        Executive summary, methodology, what CodeTrials collected and refused to collect, top risks,
        remediation, and proof verification. Source-free; no fabricated claims.
      </p>
      <p className="mt-2 text-xs text-ink-muted">Proof status {d.proof.proof_status}.</p>
    </Card>
  );
}

export function ExecutiveSummaryPreview({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Executive summary</CardTitle>
        <Badge tone="cyan">{d.success.success_state}</Badge>
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        A concise, source-free summary for leadership. Next step: continuous monitoring pilot.
      </p>
    </Card>
  );
}

export function SecurityReviewPackagePanel({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Security review package</CardTitle>
        <HashChip value={d.security_review.hash} label="package" />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        {d.security_review.document_count} source-free documents: privacy model, no-source-code
        policy, local deployment, secrets handling, retention/deletion, least-privilege GitHub
        permissions, proof/threat model, and a checklist.
      </p>
      <p className="mt-2 text-xs text-ink-muted">No compliance or certification claims.</p>
    </Card>
  );
}

export function PilotSuccessSummaryPanel({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Pilot success</CardTitle>
        <Badge tone={d.success.renewal_signal_bucket === "strong" ? "good" : "warn"}>
          renewal {d.success.renewal_signal_bucket}
        </Badge>
      </CardHeader>
      <div className="grid grid-cols-1 gap-1 text-sm sm:grid-cols-2">
        {d.success.metrics.map((m) => (
          <div
            key={m.name}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="text-[12px] text-ink-secondary">{m.name}</span>
            <span className="font-mono text-[11px] text-ink">{m.bucket}</span>
          </div>
        ))}
      </div>
      <p className="mt-3 text-xs text-ink-muted">
        Honest buckets only — no fabricated ROI, money saved, or customer claims.
      </p>
    </Card>
  );
}

export function RenewalProposalPanel() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Continuous monitoring</CardTitle>
        <Badge tone="cyan">renewal path</Badge>
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        The assessment sets a source-free baseline; the Control Tower keeps it current with weekly
        snapshots, drift detection, control validation, and signed continuous evidence.
      </p>
    </Card>
  );
}

export function AssessmentNextActionRail({ d = assessmentDemo }: { d?: AssessmentDemo }) {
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

export function AssessmentSourceFreeBanner() {
  return <SourceFreeBanner />;
}

export function AssessmentDemoTimeline({ d = assessmentDemo }: { d?: AssessmentDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Demo timeline</CardTitle>
        <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[11px] text-ink-muted">
          local_demo
        </span>
      </CardHeader>
      <ol className="space-y-2 text-sm text-ink-secondary">
        {d.workflow.map((s, i) => (
          <li key={s.key} className={cn("flex items-center gap-2")}>
            <span className="font-mono text-[11px] text-cyan">{i + 1}</span>
            <span className="font-semibold text-ink">{s.label}</span>
            <span className="text-xs text-ink-muted">{s.detail}</span>
          </li>
        ))}
      </ol>
    </Card>
  );
}
