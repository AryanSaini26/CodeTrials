import { MobilizationPlanPanel, TriagePriorityBoard } from "@/components/control-tower/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Triage & Mobilization — CodeTrials",
  description:
    "Prioritize what to fix first from drift, control failures, and SLO breaches, then map to owner categories in a dry-run mobilization plan.",
};

export default function ControlTowerTriagePage() {
  return (
    <>
      <SiteHeader active="/control-tower" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Triage &amp; mobilization</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Bucketed priority (never fake precision) across drift, failing controls, and breached
          SLOs, mapped to owner categories in a dry-run, confirm-gated mobilization plan.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <TriagePriorityBoard />
          <MobilizationPlanPanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
