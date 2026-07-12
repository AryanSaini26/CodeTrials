import Link from "next/link";
import { AgentRiskGraph } from "@/components/demo/agent-risk-graph";
import { ThreatTimeline } from "@/components/demo/threat-timeline";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { Card } from "@/components/ui/card";
import { threatSteps } from "@/lib/data/demo";

export const metadata = {
  title: "Interactive threat demo — CodeTrials",
  description:
    "Follow one risky AI-agent session from tool call to signed proof — source-free at every step.",
};

export default function DemoPage() {
  return (
    <>
      <SiteHeader active="/demo" />
      <main className="mx-auto max-w-content px-5 py-10">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-ink-muted">
          Interactive threat demo
        </p>
        <h1 className="mt-2 max-w-3xl text-balance text-4xl font-bold sm:text-5xl">
          Follow one risky AI-agent session from tool call to signed proof.
        </h1>
        <p className="mt-3 max-w-2xl text-ink-secondary">
          Each step shows what happened, why it matters, what CodeTrials captured, and — just as
          important — what it refused to store.
        </p>

        <div className="mt-6">
          <SourceFreeBanner />
        </div>

        <div className="mt-8 grid gap-3 sm:grid-cols-2">
          <Card className="flex items-center justify-between gap-3">
            <div>
              <h3 className="text-base font-semibold text-ink">Guided: risky agent session</h3>
              <p className="mt-1 text-sm text-ink-secondary">
                Step through all eight stages of the session.
              </p>
            </div>
            <Link href="/demo/risky-agent-session" className="shrink-0 text-cyan hover:underline">
              Open →
            </Link>
          </Card>
          <Card className="flex items-center justify-between gap-3">
            <div>
              <h3 className="text-base font-semibold text-ink">MCP / tool access risk</h3>
              <p className="mt-1 text-sm text-ink-secondary">
                Focus on the network tool-call risk chain.
              </p>
            </div>
            <Link href="/demo/mcp-tool-risk" className="shrink-0 text-cyan hover:underline">
              Open →
            </Link>
          </Card>
        </div>

        <section className="mt-12">
          <h2 className="mb-5 text-2xl">The threat timeline</h2>
          <ThreatTimeline steps={threatSteps} />
        </section>

        <section className="mt-14">
          <h2 className="mb-2 text-2xl">The CodeTrials Evidence Graph</h2>
          <p className="mb-5 max-w-2xl text-ink-secondary">
            Agent → Tool → Permission → Decision → Incident → Trust Gap → Proof. Click any node to
            inspect its category, status, and evidence hash.
          </p>
          <AgentRiskGraph />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
