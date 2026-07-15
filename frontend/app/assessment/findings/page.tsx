import {
  FindingRiskCard,
  FindingReviewBoard,
} from "@/components/assessment/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Findings — CodeTrials",
  description:
    "Findings collected across the platform, deduped by hash and category, with a priority bucket assigned. Source-free: categories, buckets, and hashes only.",
};

export default function AssessmentPage() {
  return (
    <>
      <SiteHeader active="/assessment" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Findings</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Findings collected across the platform, deduped by hash and category, with a priority bucket assigned. Source-free: categories, buckets, and hashes only.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <FindingRiskCard />
          <FindingReviewBoard />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
