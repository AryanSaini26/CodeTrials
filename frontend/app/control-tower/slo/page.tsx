import { ControlTowerNextActionRail, PolicySloPanel } from "@/components/control-tower/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Policy SLOs — CodeTrials",
  description:
    "Agentic policy SLOs: met, at-risk, or breached — status buckets only, never fake exact percentages.",
};

export default function ControlTowerSloPage() {
  return (
    <>
      <SiteHeader active="/control-tower" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Policy SLOs</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Policy health objectives — no critical unblocked paths, no untrusted MCP network tool, no
          agentic PR without proof — evaluated as met/at-risk/breached status buckets.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-[1.4fr_1fr]">
          <PolicySloPanel />
          <ControlTowerNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
