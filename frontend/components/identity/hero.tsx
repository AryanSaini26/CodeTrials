import { Fingerprint } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { identityPrComment } from "@/lib/data/identity";

export function IdentityHero() {
  return (
    <div className="grid items-center gap-8 md:grid-cols-[1.05fr_.95fr]">
      <div>
        <span className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
          <Fingerprint className="h-3.5 w-3.5 text-cyan" /> Agent identity &amp; authorization
        </span>
        <h1 className="text-balance text-4xl font-bold sm:text-5xl">
          Was this AI coding agent authorized — and can we prove why?
        </h1>
        <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
          CodeTrials is the source-free authorization evidence layer for AI coding agents. It does
          not replace Okta, Microsoft Entra, HashiCorp Vault, Delinea, CyberArk, or cloud IAM — it
          binds agent identity, delegation, scope, temporal validity, a policy decision, and a
          signed proof so you can answer whether an agent was authorized at this time.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button href="/identity/authorization" size="lg">
            View the Identity Graph
          </Button>
          <Button href="/identity/proof" size="lg" variant="ghost">
            See the signed proof
          </Button>
        </div>
        <p className="mt-6 font-mono text-[13px] text-cyan">
          Agent → Claim → Delegation → Envelope → Scope → Temporal → Policy → Proof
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
          {identityPrComment}
        </pre>
      </Card>
    </div>
  );
}
