import { ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { exchangeAdmissionComment } from "@/lib/data/exchange";

export function ExchangeHero() {
  return (
    <div className="grid items-center gap-8 md:grid-cols-[1.05fr_.95fr]">
      <div>
        <span className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
          <ShieldCheck className="h-3.5 w-3.5 text-cyan" /> Agent Trust Exchange
        </span>
        <h1 className="text-balance text-4xl font-bold sm:text-5xl">
          Admit AI agents to GitHub, CI, and MCP only when they are provably trustworthy right now.
        </h1>
        <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
          The Agent Trust Exchange verifies who an agent is, who authorized it, and whether its
          current security posture is good enough — then admits or refuses the specific action and
          hands back a signed, independently verifiable receipt. Identity proves who; authority
          proves what; the Assurance Passport proves whether the agent is currently trustworthy
          enough to admit. CodeTrials verifies existing credentials — it is not a new identity
          provider, certificate authority, OAuth replacement, or API gateway, and it never issues a
          &ldquo;safe agent&rdquo; score, security guarantee, or compliance certification.
          Source-free: no
          source, prompts, logs, identities, secrets, or raw credentials.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button href="#admission" size="lg">
            Walk the admission pipeline
          </Button>
          <Button href="#attack-suite" size="lg" variant="ghost">
            See the attack suite
          </Button>
        </div>
        <p className="mt-6 font-mono text-[13px] text-cyan">
          Verify identity → Normalize authority → Mint passport → Admit → Permit → Enforce → Prove
        </p>
      </div>
      <Card elevated className="animate-proof-pulse">
        <div className="mb-2 flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
            Admission preview
          </span>
          <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[11px] text-ink-muted">
            local_demo
          </span>
        </div>
        <pre className="max-h-[320px] overflow-auto whitespace-pre-wrap rounded-lg border border-border bg-bg-secondary p-3 text-[12.5px] leading-relaxed text-ink-secondary">
          {exchangeAdmissionComment}
        </pre>
      </Card>
    </div>
  );
}
