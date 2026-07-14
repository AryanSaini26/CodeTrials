import { Radar } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { exposurePrComment } from "@/lib/data/exposure";

export function ExposureHero() {
  return (
    <div className="grid items-center gap-8 md:grid-cols-[1.05fr_.95fr]">
      <div>
        <span className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
          <Radar className="h-3.5 w-3.5 text-cyan" /> Agentic exposure management
        </span>
        <h1 className="text-balance text-4xl font-bold sm:text-5xl">
          What can this AI coding agent reach — and what could it break?
        </h1>
        <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
          CodeTrials builds a source-free exposure graph across the agent, its delegated authority,
          MCP tools, GitHub/CI permissions, and changes — then simulates blast radius, finds the
          controls that stop it, and proves the result. It is not a cloud scanner and not an
          IAM/PAM: it never scans real clouds or networks, and it never applies remediation.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button href="/exposure/graph" size="lg">
            View the Exposure Graph
          </Button>
          <Button href="/exposure/blast-radius" size="lg" variant="ghost">
            Simulate blast radius
          </Button>
        </div>
        <p className="mt-6 font-mono text-[13px] text-cyan">
          Agent → Delegation → Credential → MCP Tool → GitHub/CI → Change → Control → Proof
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
          {exposurePrComment}
        </pre>
      </Card>
    </div>
  );
}
