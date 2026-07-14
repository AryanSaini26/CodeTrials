import { ArrowRight } from "lucide-react";
import { HashChip, ProofChip, RiskBadge } from "@/components/badges";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { Badge } from "@/components/ui/badge";
import { Card, CardHeader, CardTitle } from "@/components/ui/card";
import { exposureDemo, type ExposureDemo, type PathStatus } from "@/lib/data/exposure";
import { riskTone, TONE_CLASS, type Tone } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

const STATUS_TONE: Record<PathStatus, Tone> = {
  blocked: "good",
  gated: "info",
  review_required: "warn",
  unblocked: "crit",
  unknown: "muted",
};

export function ExposureScorecard({ exposure = exposureDemo }: { exposure?: ExposureDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Exposure scorecard</CardTitle>
        <RiskBadge risk={exposure.overall_exposure_bucket} />
      </CardHeader>
      <div className="grid grid-cols-2 gap-2 text-sm">
        {exposure.scorecard.map((dim) => (
          <div
            key={dim.dimension}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12px] text-ink-secondary">{dim.dimension}</span>
            <Badge tone={dim.bucket === "none" ? "muted" : riskTone(dim.bucket)} dot>
              {dim.bucket}
            </Badge>
          </div>
        ))}
      </div>
      <p className="mt-2 text-xs text-ink-muted">
        Low/medium/high/critical/unknown buckets only — no exact scores.
      </p>
    </Card>
  );
}

export function ExposurePathPanel({ exposure = exposureDemo }: { exposure?: ExposureDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Top exposure paths</CardTitle>
        <span className="text-xs text-ink-muted">bounded-depth, source-free</span>
      </CardHeader>
      <ul className="space-y-2 text-sm">
        {exposure.paths.map((path) => (
          <li key={path.path_category} className="rounded-lg border border-border bg-panel px-3 py-2">
            <div className="flex items-center justify-between">
              <span className="font-mono text-[12.5px] text-ink">{path.path_category}</span>
              <Badge tone={STATUS_TONE[path.status_bucket]} dot>
                {path.status_bucket}
              </Badge>
            </div>
            <div className="mt-1.5 flex flex-wrap items-center gap-1 text-[11px] text-ink-muted">
              {path.node_category_sequence.map((cat, i) => (
                <span key={`${cat}-${i}`} className="inline-flex items-center gap-1">
                  {i > 0 ? <ArrowRight className="h-3 w-3" /> : null}
                  <span className="font-mono">{cat}</span>
                </span>
              ))}
            </div>
          </li>
        ))}
      </ul>
    </Card>
  );
}

export function BlastRadiusSimulatorPanel({ exposure = exposureDemo }: { exposure?: ExposureDemo }) {
  const b = exposure.blast_radius;
  return (
    <Card>
      <CardHeader>
        <CardTitle>Blast-radius simulation</CardTitle>
        <RiskBadge risk={b.blast_radius_bucket === "none" ? "low" : b.blast_radius_bucket} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        Scenario <span className="font-mono text-ink">{b.scenario}</span> reaches{" "}
        <span className="font-mono text-ink">{b.reachable_node_count_bucket}</span> nodes.
      </p>
      <div className="mt-3 grid gap-2 text-sm">
        <Row label="Reachable tools" values={b.reachable_tool_categories} />
        <Row label="Reachable permissions" values={b.reachable_permission_categories} />
        <Row label="Missing controls" values={b.missing_control_categories} tone="warn" />
        <Row label="Missing evidence" values={b.missing_evidence_categories} tone="warn" />
      </div>
      <p className="mt-2 text-xs text-ink-muted">
        Safe, deterministic, non-exploitative — no live systems, no exploit payloads.
      </p>
    </Card>
  );
}

function Row({ label, values, tone = "muted" }: { label: string; values: string[]; tone?: Tone }) {
  return (
    <div className="rounded-lg border border-border bg-panel px-3 py-2">
      <div className="text-ink-muted">{label}</div>
      <div className="mt-1 flex flex-wrap gap-1">
        {values.length === 0 ? (
          <span className="text-ink-muted">none</span>
        ) : (
          values.map((v) => (
            <span
              key={v}
              className={cn("rounded border px-1.5 py-0.5 font-mono text-[11px]", TONE_CLASS[tone].border, TONE_CLASS[tone].text)}
            >
              {v}
            </span>
          ))
        )}
      </div>
    </div>
  );
}

export function ControlChokepointPanel({ exposure = exposureDemo }: { exposure?: ExposureDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Control choke points</CardTitle>
        <span className="text-xs text-ink-muted">ranked by bucketed impact</span>
      </CardHeader>
      <ul className="space-y-1.5 text-sm">
        {exposure.chokepoints.map((c) => (
          <li
            key={c.choke_point_category}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12.5px] text-ink-secondary">
              {c.choke_point_category}
            </span>
            <Badge tone={c.impact_bucket === "high" ? "cyan" : "info"} dot>
              impact {c.impact_bucket}
            </Badge>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-xs text-ink-muted">Recommends only — never executes a control.</p>
    </Card>
  );
}

export function CounterfactualPolicySimulator({ exposure = exposureDemo }: { exposure?: ExposureDemo }) {
  const p = exposure.policy;
  const tone: Tone = p.direction === "improved" ? "good" : p.direction === "worsened" ? "crit" : "muted";
  return (
    <Card>
      <CardHeader>
        <CardTitle>Counterfactual policy simulation</CardTitle>
        <Badge tone={tone} dot>
          {p.direction}
        </Badge>
      </CardHeader>
      <div className="flex items-center gap-3 text-lg font-bold">
        <span className={TONE_CLASS[riskTone(p.before_blast_radius_bucket === "none" ? "low" : p.before_blast_radius_bucket)].text}>
          {p.before_blast_radius_bucket}
        </span>
        <ArrowRight className="h-4 w-4 text-ink-muted" />
        <span className={TONE_CLASS[riskTone(p.after_blast_radius_bucket === "none" ? "low" : p.after_blast_radius_bucket)].text}>
          {p.after_blast_radius_bucket}
        </span>
      </div>
      <div className="mt-3 flex flex-wrap gap-1.5">
        {p.policy_changes.map((c) => (
          <span
            key={c}
            className="rounded-lg border border-border bg-panel px-2 py-1 font-mono text-[12px] text-ink-secondary"
          >
            {c}
          </span>
        ))}
      </div>
      <p className="mt-2 text-xs text-ink-muted">
        Counterfactual only — no live policy is applied.
      </p>
    </Card>
  );
}

export function ExposureRemediationPlan({ exposure = exposureDemo }: { exposure?: ExposureDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Remediation plan</CardTitle>
        <Badge tone="info" dot>
          dry-run
        </Badge>
      </CardHeader>
      <ul className="space-y-1.5 text-sm">
        {exposure.remediation.map((r) => (
          <li
            key={r.remediation_category}
            className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-1.5"
          >
            <span className="font-mono text-[12.5px] text-ink-secondary">
              {r.remediation_category}
            </span>
            <RiskBadge risk={r.priority_bucket} />
          </li>
        ))}
      </ul>
      <p className="mt-2 text-xs text-ink-muted">
        Confirm-gated and never executed live — it never changes real systems.
      </p>
    </Card>
  );
}

export function ExposureProofPanel({ exposure = exposureDemo }: { exposure?: ExposureDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Signed exposure proof</CardTitle>
        <ProofChip status={exposure.proof.status} />
      </CardHeader>
      <p className="text-sm text-ink-secondary">
        A signed proof binds the exposure graph, scorecard, and result. Verified generically — it
        attests the recorded evidence, not global runtime safety, and never remediates.
      </p>
      <ul className="mt-3 space-y-1">
        {exposure.proof.artifact_hashes.map((a) => (
          <li key={a.name} className="flex items-center justify-between text-sm">
            <span className="text-ink-muted">{a.name}</span>
            <HashChip value={a.hash} />
          </li>
        ))}
      </ul>
    </Card>
  );
}

export function ExposureNextActionRail({ exposure = exposureDemo }: { exposure?: ExposureDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>What this is — and is not</CardTitle>
      </CardHeader>
      <ul className="space-y-1.5 text-sm text-ink-secondary">
        <li>Source-free agentic exposure evidence — hashes, buckets, categories, reason codes.</li>
        <li>Not a cloud scanner or IAM/PAM; it never scans real clouds, networks, or providers.</li>
        <li>Simulations are safe and non-exploitative — no live systems, no exploit payloads.</li>
        <li>Remediation is dry-run and confirm-gated — it never changes real systems.</li>
      </ul>
      <div className="mt-3 flex items-center gap-2 text-xs text-ink-muted">
        <span>Overall exposure</span>
        <RiskBadge risk={exposure.overall_exposure_bucket} />
      </div>
    </Card>
  );
}

export function ExposureSourceFreeBanner() {
  return <SourceFreeBanner />;
}
