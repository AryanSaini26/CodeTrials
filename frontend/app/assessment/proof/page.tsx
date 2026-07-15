import {
  AssessmentProofPanel,
  EvidencePackagePanel,
} from "@/components/assessment/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Assessment proof — CodeTrials",
  description:
    "A signed assessment proof over the evidence bundle. It attests the recorded source-free assessment evidence — not global runtime safety — and never exports or remediates.",
};

export default function AssessmentPage() {
  return (
    <>
      <SiteHeader active="/assessment" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Assessment proof</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">A signed assessment proof over the evidence bundle. It attests the recorded source-free assessment evidence — not global runtime safety — and never exports or remediates.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <AssessmentProofPanel />
          <EvidencePackagePanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
