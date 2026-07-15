import { ControlTowerHero } from "@/components/control-tower/hero";
import {
  AlertExportPreview,
  ControlTowerNextActionRail,
  ControlTowerProofPanel,
  ControlValidationGrid,
  MobilizationPlanPanel,
  PolicySloPanel,
  PostureSnapshotCard,
  TicketExportPreview,
  TriagePriorityBoard,
  WeeklyDigestPreview,
} from "@/components/control-tower/panels";
import { RiskDriftTimeline } from "@/components/control-tower/risk-drift-timeline";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Control Tower — CodeTrials",
  description:
    "Continuous agentic exposure management: posture snapshots, risk drift, control validation, policy SLOs, triage, remediation, digests, and a signed proof.",
};

export default function ControlTowerOverviewPage() {
  return (
    <>
      <SiteHeader active="/control-tower" />
      <main className="mx-auto max-w-content px-5 py-10">
        <ControlTowerHero />
        <div className="mt-8">
          <SourceFreeBanner />
        </div>
        <section className="mt-10">
          <RiskDriftTimeline />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <PostureSnapshotCard />
          <PolicySloPanel />
          <ControlTowerProofPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <ControlValidationGrid />
          <TriagePriorityBoard />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <MobilizationPlanPanel />
          <WeeklyDigestPreview />
          <ControlTowerNextActionRail />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <AlertExportPreview />
          <TicketExportPreview />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
