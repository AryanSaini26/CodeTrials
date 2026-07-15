import { Radar } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { controlTowerPrComment } from "@/lib/data/control-tower";

export function ControlTowerHero() {
  return (
    <div className="grid items-center gap-8 md:grid-cols-[1.05fr_.95fr]">
      <div>
        <span className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
          <Radar className="h-3.5 w-3.5 text-cyan" /> Continuous agentic exposure management
        </span>
        <h1 className="text-balance text-4xl font-bold sm:text-5xl">
          What changed in our AI-agent risk posture — and can we prove it?
        </h1>
        <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
          The Control Tower snapshots agentic risk posture over time, detects drift, validates
          controls, tracks policy SLOs, prioritizes remediation, and produces signed continuous
          evidence. It is not a SIEM/SOAR or ticketing system: monitoring is local, and exports and
          remediation are dry-run and confirm-gated — it never opens a real ticket or sends an event.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button href="/control-tower/drift" size="lg">
            View the risk drift
          </Button>
          <Button href="/control-tower/proof" size="lg" variant="ghost">
            See the signed proof
          </Button>
        </div>
        <p className="mt-6 font-mono text-[13px] text-cyan">
          Snapshot → Drift → Control Failure → SLO Breach → Triage → Mobilization → Proof
        </p>
      </div>
      <Card elevated className="animate-proof-pulse">
        <div className="mb-2 flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
            PR comment preview
          </span>
          <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[11px] text-ink-muted">
            local_demo
          </span>
        </div>
        <pre className="max-h-[320px] overflow-auto whitespace-pre-wrap rounded-lg border border-border bg-bg-secondary p-3 text-[12.5px] leading-relaxed text-ink-secondary">
          {controlTowerPrComment}
        </pre>
      </Card>
    </div>
  );
}
