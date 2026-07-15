import { Share2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { integrationsPrComment } from "@/lib/data/integrations";

export function IntegrationCenterHero() {
  return (
    <div className="grid items-center gap-8 md:grid-cols-[1.05fr_.95fr]">
      <div>
        <span className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
          <Share2 className="h-3.5 w-3.5 text-cyan" /> Enterprise Evidence Router
        </span>
        <h1 className="text-balance text-4xl font-bold sm:text-5xl">
          Route proof-backed agentic risk evidence into the tools you already use.
        </h1>
        <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
          The Evidence Router takes source-free findings from Control Tower, Exposure, Identity, MCP
          Trust, Change, Live, Gateway, ADR, and Trust Center, normalizes them into OCSF/ECS events,
          and previews destination-specific alerts, tickets, and events. It is not a SIEM, SOAR, or
          ticketing system: every export is preview-first and dry-run/confirm-gated — it never sends
          a real event or opens a real ticket by default.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button href="/integrations/evidence-router" size="lg">
            See the routing pipeline
          </Button>
          <Button href="/integrations/proof" size="lg" variant="ghost">
            View the export proof
          </Button>
        </div>
        <p className="mt-6 font-mono text-[13px] text-cyan">
          Finding → Evidence → Normalize → Destination Preview → Privacy Check → Export Proof
        </p>
      </div>
      <Card elevated className="animate-proof-pulse">
        <div className="mb-2 flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
            GitHub PR comment preview
          </span>
          <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[11px] text-ink-muted">
            local_demo
          </span>
        </div>
        <pre className="max-h-[320px] overflow-auto whitespace-pre-wrap rounded-lg border border-border bg-bg-secondary p-3 text-[12.5px] leading-relaxed text-ink-secondary">
          {integrationsPrComment}
        </pre>
      </Card>
    </div>
  );
}
