import {
  AlertExportPreview,
  ControlTowerProofPanel,
  ControlValidationGrid,
  MobilizationPlanPanel,
  PolicySloPanel,
  PostureSnapshotCard,
  TriagePriorityBoard,
  WeeklyDigestPreview,
} from "@/components/control-tower/panels";
import { RiskDriftTimeline } from "@/components/control-tower/risk-drift-timeline";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Control Tower Demo — CodeTrials",
  description:
    "A source-free local_demo walkthrough of continuous agentic exposure management: snapshot, drift, controls, SLOs, triage, mobilization, digest, and proof.",
};

export default function ControlTowerDemoPage() {
  return (
    <>
      <SiteHeader active="/control-tower" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Control Tower demo</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          A deterministic <span className="font-mono">local_demo</span> walkthrough — snapshot,
          drift, controls, SLOs, triage, mobilization, weekly digest, and a signed proof.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8">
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
          <AlertExportPreview />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
