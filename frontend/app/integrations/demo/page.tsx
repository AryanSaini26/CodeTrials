import {
  ExportProofPanel,
  IntegrationDemoTimeline,
  IntegrationHealthCard,
} from "@/components/integrations/panels";
import { EvidenceRoutingGraph } from "@/components/integrations/routing-graph";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Integration demo — CodeTrials",
  description:
    "A local_demo walkthrough of the Evidence Router: finding to evidence to normalization to previews to signed export proof. Deterministic; no external calls.",
};

export default function IntegrationsDemoPage() {
  return (
    <>
      <SiteHeader active="/integrations" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Evidence Router demo</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          A source-free <span className="font-mono">local_demo</span> walkthrough. Deterministic and
          fully offline — no external calls, no fake customers, revenue, or compliance claims.
        </p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8"><EvidenceRoutingGraph /></section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <IntegrationDemoTimeline />
          <ExportProofPanel />
          <IntegrationHealthCard />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
