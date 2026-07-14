import { ControlChokepointPanel, ExposureNextActionRail } from "@/components/exposure/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Control Choke Points — CodeTrials",
  description:
    "The controls that reduce the most risky exposure paths, ranked by bucketed impact. Recommends only — never executes a control.",
};

export default function ExposureChokepointsPage() {
  return (
    <>
      <SiteHeader active="/exposure" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Control choke points</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Which single controls would neutralize the most risky exposure paths — ranked by bucketed
          impact, never fake precision. Every recommendation is non-executing.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ControlChokepointPanel />
          <ExposureNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
