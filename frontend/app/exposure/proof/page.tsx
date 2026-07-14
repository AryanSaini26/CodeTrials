import { ExposureHero } from "@/components/exposure/hero";
import { ExposureNextActionRail, ExposureProofPanel } from "@/components/exposure/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Exposure Proof — CodeTrials",
  description:
    "The signed, source-free agentic exposure proof: verified generically over the evidence bundle hash and scorecard.",
};

export default function ExposureProofPage() {
  return (
    <>
      <SiteHeader active="/exposure" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Signed exposure proof</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          An HMAC-signed attestation over the exposure evidence bundle hash and the scorecard. It
          proves what evidence backed the exposure result — not global runtime safety — and never
          applies remediation.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ExposureProofPanel />
          <ExposureNextActionRail />
        </section>
        <section className="mt-8">
          <ExposureHero />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
