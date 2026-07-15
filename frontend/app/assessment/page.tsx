import { AssessmentHero } from "@/components/assessment/hero";
import {
  AssessmentNextActionRail,
  AssessmentProofPanel,
  AssessmentReportPreview,
  AssessmentRunTimeline,
  AssessmentScopePanel,
  ConnectionPlanPanel,
  FindingReviewBoard,
  PilotSuccessSummaryPanel,
  RemediationRoadmapPanel,
  SecurityReviewPackagePanel,
} from "@/components/assessment/panels";
import { AssessmentWorkflowStepper } from "@/components/assessment/workflow-stepper";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "AI Coding Agent Security Assessment — CodeTrials",
  description:
    "A source-free paid pilot and AI coding-agent security assessment: scope, connect, run, review, remediate, report, proof, and a continuous-monitoring renewal path. Self-hosted; no source, prompts, logs, or identities exposed.",
};

export default function AssessmentOverviewPage() {
  return (
    <>
      <SiteHeader active="/assessment" />
      <main className="mx-auto max-w-content px-5 py-10">
        <AssessmentHero />
        <div className="mt-8">
          <SourceFreeBanner />
        </div>
        <section className="mt-10">
          <AssessmentWorkflowStepper />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <AssessmentScopePanel />
          <ConnectionPlanPanel />
          <AssessmentRunTimeline />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <FindingReviewBoard />
          <RemediationRoadmapPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <AssessmentReportPreview />
          <AssessmentProofPanel />
          <SecurityReviewPackagePanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <PilotSuccessSummaryPanel />
          <AssessmentNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
