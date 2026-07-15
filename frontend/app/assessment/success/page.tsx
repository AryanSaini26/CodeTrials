import {
  PilotSuccessSummaryPanel,
  RenewalProposalPanel,
} from "@/components/assessment/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Pilot success — CodeTrials",
  description:
    "Honest, bucketed pilot success measurement and a continuous-monitoring renewal proposal. No fabricated ROI, exact money saved, or customer claims.",
};

export default function AssessmentPage() {
  return (
    <>
      <SiteHeader active="/assessment" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Pilot success</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Honest, bucketed pilot success measurement and a continuous-monitoring renewal proposal. No fabricated ROI, exact money saved, or customer claims.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <PilotSuccessSummaryPanel />
          <RenewalProposalPanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
