"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { assessmentDemo, type WorkflowStep } from "@/lib/data/assessment";
import { cn } from "@/lib/utils";

/**
 * Source-free assessment workflow stepper:
 * Scope → Connect → Run → Review → Remediate → Report → Proof → Renew.
 */
export function AssessmentWorkflowStepper() {
  const steps = assessmentDemo.workflow;
  const [selected, setSelected] = useState<WorkflowStep>(steps[0]);

  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_260px]">
      <div className="rounded-2xl border border-border bg-panel p-5">
        <div className="flex flex-wrap items-stretch gap-2">
          {steps.map((step, index) => {
            const active = step.key === selected.key;
            return (
              <div key={step.key} className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setSelected(step)}
                  className={cn(
                    "min-w-[104px] rounded-xl border px-3 py-2 text-left transition",
                    active
                      ? "border-cyan bg-bg-secondary"
                      : "border-border bg-bg-secondary/40 hover:border-cyan/50",
                  )}
                >
                  <div className="text-[13px] font-semibold text-ink">{step.label}</div>
                  <div className="mt-0.5 font-mono text-[10.5px] text-ink-muted">
                    {step.phase_bucket}
                  </div>
                </button>
                {index < steps.length - 1 ? (
                  <span className="font-mono text-cyan">→</span>
                ) : null}
              </div>
            );
          })}
        </div>
        <p className="mt-4 text-[13px] text-ink-secondary">
          Every phase is source-free: categories, buckets, and hashes only. No source, prompts,
          logs, diffs, names, URLs, or identities leave your environment.
        </p>
      </div>
      <div className="rounded-2xl border border-border bg-panel p-5">
        <div className="flex items-center justify-between">
          <span className="text-sm font-semibold text-ink">{selected.label}</span>
          <Badge tone="cyan">{selected.phase_bucket}</Badge>
        </div>
        <p className="mt-2 text-[13px] text-ink-secondary">{selected.detail}</p>
      </div>
    </div>
  );
}
