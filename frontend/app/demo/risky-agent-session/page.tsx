import Link from "next/link";
import { ThreatTimeline } from "@/components/demo/threat-timeline";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { threatSteps } from "@/lib/data/demo";

export const metadata = {
  title: "Risky agent session — CodeTrials demo",
  description: "A guided walkthrough of one risky AI-agent session, source-free at every step.",
};

export default function RiskyAgentSessionPage() {
  return (
    <>
      <SiteHeader active="/demo" />
      <main className="mx-auto max-w-content px-5 py-10">
        <Link href="/demo" className="text-sm text-ink-secondary hover:text-ink">
          ← Interactive threat demo
        </Link>
        <p className="mt-4 text-xs font-semibold uppercase tracking-[0.14em] text-ink-muted">
          Guided demo · local_demo
        </p>
        <h1 className="mt-2 max-w-3xl text-balance text-4xl font-bold">
          A risky agent session, step by step.
        </h1>
        <p className="mt-3 max-w-2xl text-ink-secondary">
          One AI coding agent reads untrusted context, attempts a network tool call, and triggers a
          rejection, an incident, a trust gap, and a signed proof — with no private data stored.
        </p>

        <div className="mt-6">
          <SourceFreeBanner />
        </div>

        <div className="mt-8">
          <ThreatTimeline steps={threatSteps} />
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
