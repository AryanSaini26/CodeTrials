import { ExposureHero } from "@/components/exposure/hero";
import {
  BlastRadiusSimulatorPanel,
  ControlChokepointPanel,
  CounterfactualPolicySimulator,
  ExposureNextActionRail,
  ExposurePathPanel,
  ExposureProofPanel,
  ExposureRemediationPlan,
  ExposureScorecard,
} from "@/components/exposure/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Agentic Exposure Management — CodeTrials",
  description:
    "Source-free exposure graph and blast-radius simulator for AI coding agents: paths, choke points, policy simulation, remediation, and a signed proof.",
};

export default function ExposureOverviewPage() {
  return (
    <>
      <SiteHeader active="/exposure" />
      <main className="mx-auto max-w-content px-5 py-10">
        <ExposureHero />
        <div className="mt-8">
          <SourceFreeBanner />
        </div>
        <section className="mt-10 grid gap-4 lg:grid-cols-3">
          <ExposureScorecard />
          <BlastRadiusSimulatorPanel />
          <ExposureProofPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <ExposurePathPanel />
          <ControlChokepointPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <CounterfactualPolicySimulator />
          <ExposureRemediationPlan />
          <ExposureNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
