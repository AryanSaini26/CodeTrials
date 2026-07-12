import { ArrowRight } from "lucide-react";
import { RiskBadge } from "@/components/badges";
import { Card } from "@/components/ui/card";
import type { RecommendedAction } from "@/lib/data/types";
import type { RiskBucket } from "@/lib/design/tokens";

const RANK: Record<string, number> = { critical: 4, high: 3, medium: 2, low: 1, info: 0 };

function asRisk(severity: string): RiskBucket {
  return (["low", "medium", "high", "critical"].includes(severity) ? severity : "unknown") as RiskBucket;
}

/** Right-rail list of recommended next actions, most-severe first. */
export function RecommendedActionRail({ actions }: { actions: RecommendedAction[] }) {
  const sorted = [...actions].sort(
    (a, b) => (RANK[b.severity_bucket] ?? 0) - (RANK[a.severity_bucket] ?? 0),
  );
  return (
    <aside className="flex flex-col gap-3" aria-label="Recommended next actions">
      <p className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
        Recommended next action
      </p>
      {sorted.map((action) => (
        <Card key={`${action.action_category}-${action.artifact_hash ?? ""}`} className="p-3.5">
          <div className="mb-1.5 flex items-center justify-between gap-2">
            <span className="text-[13px] font-semibold text-ink">
              {action.action_category.replace(/_/g, " ")}
            </span>
            {action.severity_bucket !== "info" ? (
              <RiskBadge risk={asRisk(action.severity_bucket)} />
            ) : null}
          </div>
          <p className="text-[13px] leading-snug text-ink-secondary">{action.public_safe_summary}</p>
          <div className="mt-2 flex items-center justify-between">
            <span className="font-mono text-[11px] text-ink-muted">{action.reason_code}</span>
            <ArrowRight className="h-3.5 w-3.5 text-cyan" aria-hidden />
          </div>
        </Card>
      ))}
    </aside>
  );
}
