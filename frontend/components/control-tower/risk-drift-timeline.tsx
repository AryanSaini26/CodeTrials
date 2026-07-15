"use client";

import { useState } from "react";
import { HashChip } from "@/components/badges";
import { Badge } from "@/components/ui/badge";
import { controlTowerDemo, type SnapshotPoint } from "@/lib/data/control-tower";
import { riskTone, TONE_CLASS, type RiskBucket } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";

/** Source-free risk-drift timeline: successive posture snapshots with drift severity. */
export function RiskDriftTimeline() {
  const points = controlTowerDemo.history;
  const [selected, setSelected] = useState<SnapshotPoint>(points[points.length - 1]);

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_260px]">
      <div className="rounded-2xl border border-border bg-panel p-5">
        <div className="flex items-end justify-between gap-3">
          {points.map((point) => {
            const tone = riskTone(point.overall_risk_bucket);
            const height = { low: 28, medium: 52, high: 76, critical: 100, unknown: 20 }[
              point.overall_risk_bucket
            ];
            const active = point.hash === selected.hash;
            return (
              <button
                key={point.hash}
                type="button"
                onClick={() => setSelected(point)}
                className="flex flex-1 flex-col items-center gap-2"
              >
                <div
                  className={cn(
                    "w-full rounded-t-lg border-t-2 transition-all",
                    TONE_CLASS[tone].bg,
                    TONE_CLASS[tone].border,
                    active && "ring-2 ring-cyan",
                  )}
                  style={{ height }}
                />
                <span className="text-[11px] text-ink-muted">{point.period_bucket}</span>
                <Badge tone={tone}>{point.overall_risk_bucket}</Badge>
              </button>
            );
          })}
        </div>
        <p className="mt-4 border-t border-border pt-3 text-xs text-ink-muted">
          Each bar is a source-free posture snapshot. Height and color show overall risk; click one
          to inspect its drift. Buckets and hashes only.
        </p>
      </div>
      <aside className="rounded-2xl border border-border bg-panel-elevated p-4">
        <div className="text-[11px] uppercase tracking-wide text-ink-muted">snapshot</div>
        <h3 className="mt-0.5 text-lg font-semibold text-ink">{selected.period_bucket}</h3>
        <div className="mt-2 flex flex-wrap gap-2">
          <Badge tone={riskTone(selected.overall_risk_bucket)} dot>
            risk {selected.overall_risk_bucket}
          </Badge>
          <Badge
            tone={riskTone((selected.drift_severity_bucket === "none"
              ? "low"
              : selected.drift_severity_bucket) as RiskBucket)}
            dot
          >
            drift {selected.drift_severity_bucket}
          </Badge>
        </div>
        <div className="mt-3">
          <HashChip value={selected.hash} label="snapshot" />
        </div>
        <p className="mt-4 border-t border-border pt-3 text-xs text-ink-muted">
          Source-free: categories, buckets, and hashes only — no source, names, URLs, or secrets.
        </p>
      </aside>
    </div>
  );
}
