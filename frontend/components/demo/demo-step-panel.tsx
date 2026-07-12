import { Ban, Check } from "lucide-react";
import { HashChip, ProofChip, RiskBadge } from "@/components/badges";
import { Card } from "@/components/ui/card";
import type { DemoStep } from "@/lib/data/types";

/** Detail panel for one threat-demo step: what happened, why it matters, captured vs refused. */
export function DemoStepPanel({ step }: { step: DemoStep }) {
  return (
    <Card elevated className="animate-fade-up">
      <div className="mb-3 flex items-center gap-3">
        <span className="font-mono text-sm text-cyan">
          {String(step.n).padStart(2, "0")}
        </span>
        <h3 className="text-lg font-semibold text-ink">{step.title}</h3>
        <span className="ml-auto flex items-center gap-2">
          <RiskBadge risk={step.risk_bucket} />
          <ProofChip status={step.proof_status} />
        </span>
      </div>

      <p className="text-sm text-ink-secondary">
        <span className="font-semibold text-ink">What happened. </span>
        {step.what_happened}
      </p>
      <p className="mt-2 text-sm text-ink-secondary">
        <span className="font-semibold text-ink">Why it matters. </span>
        {step.why_it_matters}
      </p>

      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-good">
            CodeTrials captured
          </p>
          <ul className="space-y-1.5">
            {step.captured.map((c) => (
              <li key={c} className="flex items-center gap-2 text-sm text-ink-secondary">
                <Check className="h-3.5 w-3.5 shrink-0 text-good" aria-hidden />
                <span className="font-mono text-[13px]">{c}</span>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-crit">
            CodeTrials refused to store
          </p>
          <ul className="space-y-1.5">
            {step.refused.map((r) => (
              <li key={r} className="flex items-center gap-2 text-sm text-ink-secondary">
                <Ban className="h-3.5 w-3.5 shrink-0 text-crit" aria-hidden />
                {r}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="mt-4 flex items-center gap-2 border-t border-border pt-3">
        <span className="text-xs text-ink-muted">Linked evidence</span>
        <HashChip value={step.evidence_hash} />
      </div>
    </Card>
  );
}
