import { GitPullRequest } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { changePrComment } from "@/lib/data/change";

export function AgenticChangeHero() {
  return (
    <div className="grid items-center gap-8 md:grid-cols-[1.05fr_.95fr]">
      <div>
        <span className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
          <GitPullRequest className="h-3.5 w-3.5 text-cyan" /> Agentic change assurance
        </span>
        <h1 className="text-balance text-4xl font-bold sm:text-5xl">
          Can we trust this AI-agent-authored change — and prove why?
        </h1>
        <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
          CodeTrials is the source-free change assurance layer. It does not replace Snyk, SonarQube,
          Semgrep, GitHub Code Scanning, CodeQL, or Dependabot — it combines their status with agent
          telemetry, MCP/tool context, ADR/Trust evidence, co-active change risk, a policy decision,
          and a signed proof.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button href="/change/evidence" size="lg">
            View the Evidence Graph
          </Button>
          <Button href="/change/policy" size="lg" variant="ghost">
            See the policy decision
          </Button>
        </div>
        <p className="mt-6 font-mono text-[13px] text-cyan">
          Agent → Change → Tool/MCP → Scanner Evidence → ADR → Trust → Policy → Proof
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
          {changePrComment}
        </pre>
      </Card>
    </div>
  );
}

export function ChangePrCommentPreview() {
  return (
    <pre className="overflow-auto whitespace-pre-wrap rounded-xl border border-border bg-bg-secondary p-4 text-[13px] leading-relaxed text-ink-secondary">
      {changePrComment}
    </pre>
  );
}
