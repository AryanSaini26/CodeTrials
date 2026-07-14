import { ExposureNextActionRail, ExposureRemediationPlan } from "@/components/exposure/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Exposure Remediation — CodeTrials",
  description:
    "A source-free, dry-run, confirm-gated remediation plan that recommends control changes but never changes real systems.",
};

export default function ExposureRemediationPage() {
  return (
    <>
      <SiteHeader active="/exposure" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Exposure remediation</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          A prioritized, source-free remediation plan derived from the choke points and missing
          coverage. It is always a dry-run and confirm-gated — it recommends control changes but
          never grants, revokes, blocks, or remediates real systems.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ExposureRemediationPlan />
          <ExposureNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
