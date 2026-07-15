"use client";

import { useState } from "react";
import { HashChip } from "@/components/badges";
import { Badge } from "@/components/ui/badge";
import { integrationsDemo, type RoutingStage } from "@/lib/data/integrations";
import { cn } from "@/lib/utils";

/**
 * Source-free evidence routing graph:
 * Finding → Evidence → Normalize → Destination Preview → Privacy Check → Export Proof.
 */
export function EvidenceRoutingGraph() {
  const stages = integrationsDemo.stages;
  const [selected, setSelected] = useState<RoutingStage>(stages[0]);

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_260px]">
      <div className="rounded-2xl border border-border bg-panel p-5">
        <div className="flex flex-wrap items-stretch gap-2">
          {stages.map((stage, index) => {
            const active = stage.key === selected.key;
            return (
              <div key={stage.key} className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setSelected(stage)}
                  className={cn(
                    "min-w-[128px] rounded-xl border px-3 py-2 text-left transition",
                    active
                      ? "border-cyan bg-bg-secondary"
                      : "border-border bg-bg-secondary/40 hover:border-cyan/50",
                  )}
                >
                  <div className="text-[13px] font-semibold text-ink">{stage.label}</div>
                  <div className="mt-0.5 font-mono text-[10.5px] text-ink-muted">{stage.key}</div>
                </button>
                {index < stages.length - 1 ? (
                  <span className="font-mono text-cyan">→</span>
                ) : null}
              </div>
            );
          })}
        </div>
        <p className="mt-4 text-[13px] text-ink-secondary">
          Every stage is source-free: categories, buckets, and hashes only. No source, names, URLs,
          channels, or tokens ever leave CodeTrials.
        </p>
      </div>
      <div className="rounded-2xl border border-border bg-panel p-5">
        <div className="flex items-center justify-between">
          <span className="text-sm font-semibold text-ink">{selected.label}</span>
          <Badge tone="cyan">{selected.key}</Badge>
        </div>
        <p className="mt-2 text-[13px] text-ink-secondary">{selected.detail}</p>
        {selected.hash ? (
          <div className="mt-3">
            <HashChip value={selected.hash} label="hash" />
          </div>
        ) : (
          <p className="mt-3 font-mono text-[11px] text-ink-muted">source-free · passed</p>
        )}
      </div>
    </div>
  );
}
