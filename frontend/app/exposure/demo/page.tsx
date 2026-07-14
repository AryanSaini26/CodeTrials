import { AgenticExposureGraph } from "@/components/exposure/exposure-graph";
import {
  BlastRadiusSimulatorPanel,
  ControlChokepointPanel,
  CounterfactualPolicySimulator,
  ExposureProofPanel,
  ExposureRemediationPlan,
  ExposureScorecard,
} from "@/components/exposure/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Agentic Exposure Demo — CodeTrials",
  description:
    "A source-free local_demo walkthrough of the agentic exposure graph, blast-radius simulation, choke points, policy simulation, remediation, and proof.",
};

export default function ExposureDemoPage() {
  return (
    <>
      <SiteHeader active="/exposure" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Agentic exposure demo</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          A deterministic <span className="font-mono">local_demo</span> walkthrough — graph, blast
          radius, choke points, counterfactual policy simulation, remediation, and a signed proof.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8">
          <AgenticExposureGraph />
        </section>
        <section className="mt-6 grid gap-4 lg:grid-cols-3">
          <ExposureScorecard />
          <BlastRadiusSimulatorPanel />
          <ControlChokepointPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <CounterfactualPolicySimulator />
          <ExposureRemediationPlan />
          <ExposureProofPanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
