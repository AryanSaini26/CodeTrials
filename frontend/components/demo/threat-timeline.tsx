"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useState } from "react";
import { DemoStepPanel } from "@/components/demo/demo-step-panel";
import { TONE_CLASS } from "@/lib/design/tokens";
import { riskTone } from "@/lib/design/tokens";
import type { DemoStep } from "@/lib/data/types";
import { cn } from "@/lib/utils";

/** Clickable threat timeline: follow one risky agent session from tool call to signed proof. */
export function ThreatTimeline({ steps }: { steps: DemoStep[] }) {
  const [active, setActive] = useState(0);
  const activeStep = steps[active];

  return (
    <div className="grid gap-6 lg:grid-cols-[300px_1fr]">
      <ol className="flex flex-col gap-2" aria-label="Threat timeline">
        {steps.map((step, i) => {
          const tone = riskTone(step.risk_bucket);
          const selected = i === active;
          return (
            <li key={step.key}>
              <button
                type="button"
                onClick={() => setActive(i)}
                aria-current={selected}
                className={cn(
                  "flex w-full items-center gap-3 rounded-xl border px-3.5 py-3 text-left transition-colors",
                  selected
                    ? "border-cyan/50 bg-panel-elevated"
                    : "border-border bg-panel hover:bg-panel-elevated",
                )}
              >
                <span className={cn("font-mono text-sm font-bold", TONE_CLASS[tone].text)}>
                  {String(step.n).padStart(2, "0")}
                </span>
                <span className={cn("text-sm", selected ? "text-ink" : "text-ink-secondary")}>
                  {step.title}
                </span>
                <span className={cn("ml-auto h-2 w-2 shrink-0 rounded-full", TONE_CLASS[tone].dot)} />
              </button>
            </li>
          );
        })}
      </ol>

      <AnimatePresence initial={false}>
        <motion.div
          key={activeStep.key}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.22 }}
        >
          <DemoStepPanel step={activeStep} />
          <div className="mt-4 flex items-center justify-between">
            <button
              type="button"
              onClick={() => setActive((a) => Math.max(0, a - 1))}
              disabled={active === 0}
              className="rounded-lg border border-border px-3 py-1.5 text-sm text-ink-secondary disabled:opacity-40"
            >
              ← Previous
            </button>
            <span className="text-xs text-ink-muted">{`Step ${active + 1} of ${steps.length}`}</span>
            <button
              type="button"
              onClick={() => setActive((a) => Math.min(steps.length - 1, a + 1))}
              disabled={active === steps.length - 1}
              className="rounded-lg border border-border px-3 py-1.5 text-sm text-ink-secondary disabled:opacity-40"
            >
              Next →
            </button>
          </div>
        </motion.div>
      </AnimatePresence>
    </div>
  );
}
