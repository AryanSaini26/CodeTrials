import { BlastRadiusSimulatorPanel, ExposurePathPanel } from "@/components/exposure/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Blast-Radius Simulator — CodeTrials",
  description:
    "Safe, deterministic, non-exploitative blast-radius simulation for compromised agents, stale authorizations, poisoned MCP tools, and control gaps.",
};

export default function ExposureBlastRadiusPage() {
  return (
    <>
      <SiteHeader active="/exposure" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Blast-radius simulator</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Simulate what a compromised agent, stale authorization, poisoned MCP tool, or missing
          control could reach — before it causes damage. Simulations are safe and non-exploitative:
          no live systems are touched and no exploit payloads are generated.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <BlastRadiusSimulatorPanel />
          <ExposurePathPanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
