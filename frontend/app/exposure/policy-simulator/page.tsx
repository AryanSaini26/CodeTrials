import { CounterfactualPolicySimulator, ExposureScorecard } from "@/components/exposure/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Counterfactual Policy Simulator — CodeTrials",
  description:
    "Simulate a policy change's effect on the exposure blast radius before applying it. No live policy is applied.",
};

export default function ExposurePolicySimulatorPage() {
  return (
    <>
      <SiteHeader active="/exposure" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Counterfactual policy simulator</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Try a policy change — require MCP auth, block unauthenticated tools, require a valid
          identity envelope — and see the before/after blast radius. No live policy is ever applied.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <CounterfactualPolicySimulator />
          <ExposureScorecard />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
