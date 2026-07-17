import { ShieldCheck } from "lucide-react";
import {
  BilateralPanel,
  DecisionsPanel,
  PerformancePanel,
  PilotAttackPanel,
} from "@/components/exchange/pilot-panels";
import { Card } from "@/components/ui/card";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { exchangePilotDemo, pilotNarrative } from "@/lib/data/exchange-pilot";

export const metadata = {
  title: "External Agent Trust Pilot — CodeTrials",
  description:
    "The bilateral v4.3 pilot: a vendor issues a public-key-signed Assurance Passport and an independent enterprise verifies it and admits a specific GitHub or MCP action — with no shared signing secret. Source-free; verifies existing credentials, never a new IdP, CA, or gateway.",
};

export default function ExchangePilotPage() {
  return (
    <>
      <SiteHeader active="/exchange" />
      <main className="mx-auto max-w-content px-5 py-10">
        <div className="grid items-center gap-8 md:grid-cols-[1.05fr_.95fr]">
          <div>
            <span className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
              <ShieldCheck className="h-3.5 w-3.5 text-cyan" /> External Agent Trust Pilot (v4.3)
            </span>
            <h1 className="text-balance text-4xl font-bold sm:text-5xl">
              Two organizations. One signed decision. No shared secret.
            </h1>
            <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
              A coding-agent vendor issues a public-key-signed Assurance Passport; an independent
              enterprise verifies it with only the vendor&rsquo;s public key and admits, refuses, or
              requires approval for a specific GitHub or MCP action. CodeTrials verifies existing
              credentials — it is not a new identity provider, certificate authority, OAuth
              replacement, or gateway. Source-free: hashes, buckets, and reason codes only.
            </p>
            <p className="mt-6 font-mono text-[13px] text-cyan">
              Vendor signs (private key) → Enterprise verifies (public key) → Admit → Permit → Prove
            </p>
          </div>
          <Card elevated className="animate-proof-pulse">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
                Bilateral preview
              </span>
              <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[11px] text-ink-muted">
                local_demo
              </span>
            </div>
            <pre className="max-h-[320px] overflow-auto whitespace-pre-wrap rounded-lg border border-border bg-bg-secondary p-3 text-[12.5px] leading-relaxed text-ink-secondary">
              {pilotNarrative}
            </pre>
          </Card>
        </div>
        <div className="mt-8">
          <SourceFreeBanner />
        </div>
        <section className="mt-10 grid gap-4 lg:grid-cols-3">
          <BilateralPanel />
          <DecisionsPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <PilotAttackPanel />
          <PerformancePanel />
        </section>
        <section className="mt-4">
          <Card>
            <h2 className="text-base font-semibold">Next actions</h2>
            <ul className="mt-2 space-y-1 text-[13px] text-ink-secondary">
              {exchangePilotDemo.next_actions.map((action) => (
                <li key={action}>— {action}</li>
              ))}
            </ul>
          </Card>
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
