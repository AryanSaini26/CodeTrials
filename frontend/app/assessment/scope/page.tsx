import {
  AssessmentScopePanel,
  AssessmentNextActionRail,
} from "@/components/assessment/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Assessment scope — CodeTrials",
  description:
    "Guided, source-free assessment scope: which evidence source categories are enabled and the per-area scope depth. Source-free mode is required; success criteria are bucketed.",
};

export default function AssessmentPage() {
  return (
    <>
      <SiteHeader active="/assessment" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Assessment scope</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Guided, source-free assessment scope: which evidence source categories are enabled and the per-area scope depth. Source-free mode is required; success criteria are bucketed.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <AssessmentScopePanel />
          <AssessmentNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
