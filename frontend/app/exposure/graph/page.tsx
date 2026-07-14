import { AgenticExposureGraph } from "@/components/exposure/exposure-graph";
import { ExposurePathPanel, ExposureScorecard } from "@/components/exposure/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Exposure Graph — CodeTrials",
  description:
    "The Agentic Exposure Graph: agent, delegation, credential, MCP tool, GitHub/CI, change, control, and signed proof.",
};

export default function ExposureGraphPage() {
  return (
    <>
      <SiteHeader active="/exposure" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Agentic Exposure Graph</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Agent → Delegation → Credential → MCP Tool → GitHub/CI → Change → Control → Proof. Click
          any node to inspect it. Everything shown is source-free: categories, buckets, and hashes.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8">
          <AgenticExposureGraph />
        </section>
        <section className="mt-6 grid gap-4 lg:grid-cols-2">
          <ExposureScorecard />
          <ExposurePathPanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
