import { HashChip, ProofChip, RiskBadge } from "@/components/badges";
import { Card } from "@/components/ui/card";
import type { IncidentSummary } from "@/lib/data/types";

const STAGES = ["detected", "correlated", "response planned", "proof bound"];

/** Detection → response → proof timeline for one ADR incident. */
export function IncidentTimeline({ incident }: { incident: IncidentSummary }) {
  return (
    <Card elevated>
      <div className="mb-3 flex flex-wrap items-center gap-2">
        <span className="font-mono text-sm text-ink">{incident.incident_id}</span>
        <span className="text-ink-secondary">{incident.incident_category.replace(/_/g, " ")}</span>
        <span className="ml-auto flex items-center gap-2">
          <RiskBadge risk={incident.severity_bucket} />
          <ProofChip status={incident.proof_status} />
        </span>
      </div>

      <ol className="relative ml-2 border-l border-border pl-5">
        {STAGES.map((stage, i) => (
          <li key={stage} className="mb-3 last:mb-0">
            <span className="absolute -left-[5px] mt-1.5 h-2.5 w-2.5 rounded-full bg-cyan" />
            <div className="text-sm font-medium text-ink">{stage}</div>
            <div className="text-xs text-ink-muted">
              {i === 0
                ? `${incident.detection_categories.length} detection categories`
                : i === 1
                  ? `${incident.timeline_event_count} timeline events`
                  : i === 2
                    ? `response plan: ${incident.response_plan_status}`
                    : `result: ${incident.response_result_status}`}
            </div>
          </li>
        ))}
      </ol>

      <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-border pt-3">
        <span className="text-xs text-ink-muted">Detections</span>
        {incident.detection_categories.map((d) => (
          <span
            key={d}
            className="rounded-full border border-border bg-bg-secondary px-2 py-0.5 font-mono text-[11px] text-ink-secondary"
          >
            {d}
          </span>
        ))}
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-2">
        <span className="text-xs text-ink-muted">Linked session</span>
        {incident.session_hashes.map((h) => (
          <HashChip key={h} value={h} />
        ))}
      </div>
    </Card>
  );
}
