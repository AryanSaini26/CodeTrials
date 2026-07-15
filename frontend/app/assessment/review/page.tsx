import {
  FindingReviewBoard,
  AssessmentNextActionRail,
} from "@/components/assessment/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Finding review — CodeTrials",
  description:
    "A lightweight, source-free review workflow. Reviews carry status buckets, note categories, owner categories, and confidence buckets only — never raw notes or real identities. Updates are dry-run and confirm-gated.",
};

export default function AssessmentPage() {
  return (
    <>
      <SiteHeader active="/assessment" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Finding review</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">A lightweight, source-free review workflow. Reviews carry status buckets, note categories, owner categories, and confidence buckets only — never raw notes or real identities. Updates are dry-run and confirm-gated.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <FindingReviewBoard />
          <AssessmentNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
