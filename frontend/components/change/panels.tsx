import { ArrowRight, ShieldCheck } from "lucide-react";
import { HashChip, ProofChip, RiskBadge } from "@/components/badges";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { Badge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { changeDemo, type ChangeDemo, type Recommendation } from "@/lib/data/change";
import { TONE_CLASS, type Tone } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

const REC_TONE: Record<Recommendation, Tone> = {
  approve_with_evidence: "good",
  require_human_review: "warn",
  block_until_fixed: "crit",
  insufficient_evidence: "muted",
};

function scannerTone(status: string): Tone {
  if (status === "passed") return "good";
  if (status === "warning") return "warn";
  if (status === "failed" || status === "error") return "crit";
  return "muted";
}

export function ChangeRiskCard({ change = changeDemo }: { change?: ChangeDemo }) {
  const tone = REC_TONE[change.recommendation];
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Change assurance</CardTitle>
        <HashChip value={change.change_hash} label="change" />
      </CardHeader>
      <div className={cn("text-2xl font-bold", TONE_CLASS[tone].text)}>{change.recommendation}</div>
      <p className="mt-1 text-sm text-ink-muted">
        {change.decision_state} · confidence {change.confidence_bucket}
      </p>
      <div className="mt-3 grid grid-cols-2 gap-2 text-sm">
        <div className="rounded-lg border border-border bg-panel px-3 py-2">
          <div className="text-ink-muted">Agent</div>
          <div className="font-mono text-[13px] text-ink">{change.agent_category}</div>
        </div>
        <div className="rounded-lg border border-border bg-panel px-3 py-2">
          <div className="text-ink-muted">Type · size</div>
          <div className="text-ink">
            {change.change_type_category} · {change.change_size_bucket}
          </div>
        </div>
      </div>
    </Card>
  );
}

export function ScannerEvidencePanel({ change = changeDemo }: { change?: ChangeDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Scanner evidence</CardTitle>
        <span className="text-xs text-ink-muted">
          status ingested — CodeTrials does not run or replace scanners
        </span>
      </CardHeader>
      <div className="scroll-x overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr>
              <th>Scanner</th>
              <th>Status</th>
              <th>Highest severity</th>
              <th>Issues</th>
            </tr>
          </thead>
          <tbody>
            {change.scanners.map((s) => (
              <tr key={s.scanner_category}>
                <td className="font-mono text-[13px] text-ink">{s.scanner_category}</td>
                <td>
                  <Badge tone={scannerTone(s.scanner_status_bucket)}>{s.scanner_status_bucket}</Badge>
                </td>
                <td>
                  <RiskBadge risk={s.highest_severity_bucket} />
                </td>
                <td className="text-ink-secondary">{s.issue_count_bucket}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

export function AgentContextPanel({ change = changeDemo }: { change?: ChangeDemo }) {
  const c = change.context;
  const rows: [string, string][] = [
    ["MCP posture", c.mcp_posture_bucket],
    ["Gateway decision", c.gateway_decision_bucket],
    ["ADR detection", c.adr_detection_bucket],
    ["Trust gap", c.trust_gap_bucket],
    ["Tools", c.tool_categories.join(", ")],
    ["Permissions", c.permission_categories.join(", ")],
  ];
  return (
    <Card>
      <CardHeader>
        <CardTitle>Agent / tool / MCP context</CardTitle>
      </CardHeader>
      <CardBody>
        <table className="w-full text-sm">
          <tbody>
            {rows.map(([k, v]) => (
              <tr key={k}>
                <td className="text-ink-muted">{k}</td>
                <td className="text-right font-mono text-[13px] text-ink">{v}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <div className="mt-3 flex flex-wrap gap-2 border-t border-border pt-3">
          {c.linked_proof_hashes.map((h) => (
            <HashChip key={h} value={h} label="proof" />
          ))}
        </div>
      </CardBody>
    </Card>
  );
}

export function CoactiveChangeRiskPanel({ change = changeDemo }: { change?: ChangeDemo }) {
  const k = change.conflicts;
  const rows: [string, string][] = [
    ["Same-agent overlap", k.same_agent_overlap_bucket],
    ["Cross-agent overlap", k.cross_agent_overlap_bucket],
    ["Dependency conflict", k.dependency_conflict_bucket],
    ["CI conflict", k.ci_conflict_bucket],
  ];
  return (
    <Card>
      <CardHeader>
        <CardTitle>Co-active change risk</CardTitle>
        <RiskBadge risk={k.overall_bucket} />
      </CardHeader>
      <CardBody>
        {k.present ? (
          <table className="w-full text-sm">
            <tbody>
              {rows.map(([label, v]) => (
                <tr key={label}>
                  <td className="text-ink-muted">{label}</td>
                  <td className="text-right">
                    <RiskBadge risk={v as never} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        ) : (
          <p className="text-ink-secondary">No overlapping agent-authored changes detected.</p>
        )}
      </CardBody>
    </Card>
  );
}

export function PolicyDecisionCard({ change = changeDemo }: { change?: ChangeDemo }) {
  const tone = REC_TONE[change.recommendation];
  const groups: [string, string[]][] = [
    ["Review signals", change.policy.review_signals],
    ["Blocking signals", change.policy.blocking_signals],
    ["Insufficient reasons", change.policy.insufficient_reasons],
  ];
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle>Policy decision</CardTitle>
        <Badge tone={tone} dot>
          {change.recommendation}
        </Badge>
      </CardHeader>
      <CardBody>
        <p className="mb-3 text-ink-muted">
          {change.decision_state} · confidence {change.confidence_bucket}
        </p>
        {groups.map(([label, items]) =>
          items.length ? (
            <div key={label} className="mb-2">
              <div className="text-xs uppercase tracking-wide text-ink-muted">{label}</div>
              <div className="mt-1 flex flex-wrap gap-1.5">
                {items.map((i) => (
                  <span
                    key={i}
                    className="rounded-full border border-border bg-bg-secondary px-2 py-0.5 font-mono text-[11px] text-ink-secondary"
                  >
                    {i}
                  </span>
                ))}
              </div>
            </div>
          ) : null,
        )}
      </CardBody>
    </Card>
  );
}

export function AssuranceProofPanel({ change = changeDemo }: { change?: ChangeDemo }) {
  return (
    <Card elevated>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <ShieldCheck className="h-4 w-4 text-cyan" aria-hidden />
          Change assurance proof
        </CardTitle>
        <ProofChip status={change.proof.status} />
      </CardHeader>
      <CardBody>
        <div className="mb-3 font-mono text-sm text-ink">{change.proof.proof_id}</div>
        <div className="flex flex-col gap-2">
          {change.proof.artifact_hashes.map((a) => (
            <div key={a.name} className="flex items-center justify-between gap-3">
              <span className="text-sm text-ink-secondary">{a.name}</span>
              <HashChip value={a.hash} />
            </div>
          ))}
        </div>
        <p className="mt-3 border-t border-border pt-3 text-xs text-ink-muted">
          HMAC-signed; verifiable offline. Tampering any bound artifact invalidates it.
        </p>
      </CardBody>
    </Card>
  );
}

export function ChangeRecommendationRail({ change = changeDemo }: { change?: ChangeDemo }) {
  const tone = REC_TONE[change.recommendation];
  const next: Record<Recommendation, string> = {
    approve_with_evidence: "Merge with the signed evidence attached to the PR.",
    require_human_review: "Route to a human reviewer with the linked evidence and proof.",
    block_until_fixed: "Address the blocking signals, refresh scanner evidence, and re-run.",
    insufficient_evidence: "Connect scanner evidence and agentic context, then re-evaluate.",
  };
  return (
    <aside className="flex flex-col gap-3" aria-label="Recommendation">
      <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted">Recommendation</p>
      <Card className="p-3.5">
        <Badge tone={tone} dot>
          {change.recommendation}
        </Badge>
        <p className="mt-2 text-[13px] leading-snug text-ink-secondary">
          {next[change.recommendation]}
        </p>
        <div className="mt-2 flex items-center justify-between">
          <span className="font-mono text-[11px] text-ink-muted">{change.decision_state}</span>
          <ArrowRight className="h-3.5 w-3.5 text-cyan" aria-hidden />
        </div>
      </Card>
    </aside>
  );
}

export function ChangeCheckPreview({ change = changeDemo }: { change?: ChangeDemo }) {
  const tone: Tone =
    change.check_conclusion === "success"
      ? "good"
      : change.check_conclusion === "failure"
        ? "crit"
        : change.check_conclusion === "action_required"
          ? "warn"
          : "muted";
  return (
    <Card>
      <CardHeader>
        <CardTitle>GitHub check</CardTitle>
        <Badge tone={tone}>{change.check_conclusion}</Badge>
      </CardHeader>
      <CardBody>
        <p className="font-mono text-[13px] text-ink-secondary">CodeTrials Change Assurance</p>
        <p className="mt-1">Change assurance: {change.recommendation}. Source-free; local_demo.</p>
      </CardBody>
    </Card>
  );
}

export function ChangeArtifactHashList({ change = changeDemo }: { change?: ChangeDemo }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Artifact hash list</CardTitle>
        <span className="text-xs text-ink-muted">public-safe hashes only</span>
      </CardHeader>
      <CardBody>
        <div className="flex flex-col gap-2">
          {change.proof.artifact_hashes.map((artifact) => (
            <div
              key={artifact.name}
              className="flex items-center justify-between gap-3 rounded-lg border border-border bg-panel px-3 py-2"
            >
              <span className="text-sm text-ink-secondary">{artifact.name}</span>
              <HashChip value={artifact.hash} />
            </div>
          ))}
        </div>
      </CardBody>
    </Card>
  );
}

export function ChangeSourceFreeBanner() {
  return <SourceFreeBanner />;
}

export function ChangeLimitationsCard() {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Limitations</CardTitle>
      </CardHeader>
      <CardBody>
        <ul className="space-y-2 text-sm text-ink-secondary">
          <li>CodeTrials records scanner status as evidence; it does not run or replace scanners.</li>
          <li>The proof verifies local source-free artifacts; it does not certify code correctness.</li>
          <li>Data is deterministic local_demo/sample data, not customer or production data.</li>
        </ul>
      </CardBody>
    </Card>
  );
}

export function ChangeDemoTimeline({ change = changeDemo }: { change?: ChangeDemo }) {
  const steps = [
    ["Record", "Source-free change hash and agent category created."],
    ["Scanner evidence", `${change.scanner_overall} scanner status ingested as evidence.`],
    ["Context", `${change.context.mcp_posture_bucket} MCP posture and Gateway decision linked.`],
    ["Policy", `${change.recommendation} from transparent reason buckets.`],
    ["Proof", `${change.proof.status} signed proof binds the public-safe artifacts.`],
  ];
  return (
    <Card>
      <CardHeader>
        <CardTitle>Demo timeline</CardTitle>
        <Badge tone="info">local_demo</Badge>
      </CardHeader>
      <CardBody>
        <ol className="space-y-3">
          {steps.map(([label, detail], index) => (
            <li key={label} className="flex gap-3">
              <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-cyan/40 bg-cyan/10 font-mono text-xs text-cyan">
                {index + 1}
              </span>
              <span>
                <span className="block text-sm font-semibold text-ink">{label}</span>
                <span className="text-sm text-ink-secondary">{detail}</span>
              </span>
            </li>
          ))}
        </ol>
      </CardBody>
    </Card>
  );
}
