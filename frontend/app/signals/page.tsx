import { Radio } from "lucide-react";
import {
  SignalConformancePanel,
  SignalDecisionPanel,
  SignalFlowPanel,
  SignalReliabilityPanel,
} from "@/components/signals/panels";
import { Card } from "@/components/ui/card";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { signalsDemo, signalsNarrative } from "@/lib/data/signals";

export const metadata = {
  title: "Continuous Agent Assurance Signals — CodeTrials",
  description:
    "Continuous evidence-backed trust updates for admitted AI agents: a vendor emits one signed trust-status event, an independent enterprise verifies it and its own local policy attenuates or revokes access — with no shared signing secret. Source-free; the transmitter reports facts, only local policy changes access.",
};

export default function SignalsPage() {
  return (
    <>
      <SiteHeader active="/signals" />
      <main className="mx-auto max-w-content px-5 py-10">
        <div className="grid items-center gap-8 md:grid-cols-[1.05fr_.95fr]">
          <div>
            <span className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
              <Radio className="h-3.5 w-3.5 text-cyan" /> Continuous Agent Assurance Signals (v4.4)
            </span>
            <h1 className="text-balance text-4xl font-bold sm:text-5xl">
              When an admitted agent stops being trustworthy, every relying party revokes — and
              proves why.
            </h1>
            <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
              A vendor emits one signed, standards-aligned trust-status event (an RFC 8417 Security
              Event Token) when an agent&rsquo;s security posture changes. Independent enterprise
              receivers verify it with the vendor&rsquo;s public key and apply their own local policy
              to attenuate or revoke access, with a signed response receipt. CodeTrials supplies
              evidence-backed facts — it is not an identity provider, event bus, SIEM, gateway, CA,
              or registry; the transmitter reports facts and only local policy changes access.
            </p>
            <p className="mt-6 font-mono text-[13px] text-cyan">
              Evidence change → Assurance Event → Signed SET → Stream → Receiver → Local Policy →
              Permit Impact → Receipt
            </p>
          </div>
          <Card elevated className="animate-proof-pulse">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
                Signal preview
              </span>
              <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[11px] text-ink-muted">
                local_demo
              </span>
            </div>
            <pre className="max-h-[320px] overflow-auto whitespace-pre-wrap rounded-lg border border-border bg-bg-secondary p-3 text-[12.5px] leading-relaxed text-ink-secondary">
              {signalsNarrative}
            </pre>
          </Card>
        </div>
        <div className="mt-8">
          <SourceFreeBanner />
        </div>
        <section className="mt-10 grid gap-4 lg:grid-cols-3">
          <SignalFlowPanel />
          <SignalDecisionPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <SignalConformancePanel />
          <SignalReliabilityPanel />
        </section>
        <section className="mt-4">
          <Card>
            <h2 className="text-base font-semibold">Next actions</h2>
            <ul className="mt-2 space-y-1 text-[13px] text-ink-secondary">
              {signalsDemo.next_actions.map((action) => (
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
