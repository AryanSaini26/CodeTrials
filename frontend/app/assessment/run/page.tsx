import {
  AssessmentRunTimeline,
  FindingRiskCard,
} from "@/components/assessment/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Assessment run — CodeTrials",
  description:
    "The run orchestrates the existing v3.x proof systems (Change Assurance, Live GitHub/CI, MCP Trust, Identity, Exposure, Control Tower, Evidence Router) in a buyer-friendly sequence. It is not a new detection engine.",
};

export default function AssessmentPage() {
  return (
    <>
      <SiteHeader active="/assessment" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Assessment run</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">The run orchestrates the existing v3.x proof systems (Change Assurance, Live GitHub/CI, MCP Trust, Identity, Exposure, Control Tower, Evidence Router) in a buyer-friendly sequence. It is not a new detection engine.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <AssessmentRunTimeline />
          <FindingRiskCard />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
