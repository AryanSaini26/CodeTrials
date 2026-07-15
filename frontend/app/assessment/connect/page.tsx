import {
  ConnectionPlanPanel,
  ConnectorDoctorGrid,
} from "@/components/assessment/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Connection planning — CodeTrials",
  description:
    "A source-free connection plan for evidence sources. Missing optional connectors are warnings; missing required connectors block the assessment. No URLs, repo names, identities, or tokens.",
};

export default function AssessmentPage() {
  return (
    <>
      <SiteHeader active="/assessment" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Connection planning</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">A source-free connection plan for evidence sources. Missing optional connectors are warnings; missing required connectors block the assessment. No URLs, repo names, identities, or tokens.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ConnectionPlanPanel />
          <ConnectorDoctorGrid />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
