import { ControlTowerNextActionRail, ControlValidationGrid } from "@/components/control-tower/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Control Validation — CodeTrials",
  description:
    "Continuous control validation: whether proof-before-merge, MCP auth, gateway policy, identity freshness, and more are passing.",
};

export default function ControlTowerControlsPage() {
  return (
    <>
      <SiteHeader active="/control-tower" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Control validation</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Fifteen continuous controls are validated against the posture snapshot — passing, warning,
          failing, or missing evidence — linked to source-free artifact hashes.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-[1.4fr_1fr]">
          <ControlValidationGrid />
          <ControlTowerNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
