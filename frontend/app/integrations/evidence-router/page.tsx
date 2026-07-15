import {
  EcsEventPreview,
  ExportProofPanel,
  FindingEvidencePanel,
  IntegrationDemoTimeline,
  OcsfEventPreview,
} from "@/components/integrations/panels";
import { EvidenceRoutingGraph } from "@/components/integrations/routing-graph";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Evidence Router — CodeTrials",
  description:
    "The source-free routing pipeline: finding to evidence to normalization to destination preview to privacy check to signed export proof.",
};

export default function EvidenceRouterPage() {
  return (
    <>
      <SiteHeader active="/integrations" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Evidence routing pipeline</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          CodeTrials normalizes a source-free finding, links its proof-backed evidence, and previews
          destination-specific alerts, tickets, and events. Categories, buckets, and hashes only.
        </p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8"><EvidenceRoutingGraph /></section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <FindingEvidencePanel />
          <OcsfEventPreview />
          <EcsEventPreview />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <ExportProofPanel />
          <IntegrationDemoTimeline />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
