import {
  AssessmentReportPreview,
  ExecutiveSummaryPreview,
} from "@/components/assessment/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Assessment reports — CodeTrials",
  description:
    "Buyer-ready assessment report and executive summary. Reads like a paid deliverable while carrying categories, buckets, hashes, and signatures only — no fabricated customer, revenue, compliance, or ROI claims.",
};

export default function AssessmentPage() {
  return (
    <>
      <SiteHeader active="/assessment" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Assessment reports</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Buyer-ready assessment report and executive summary. Reads like a paid deliverable while carrying categories, buckets, hashes, and signatures only — no fabricated customer, revenue, compliance, or ROI claims.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <AssessmentReportPreview />
          <ExecutiveSummaryPreview />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
