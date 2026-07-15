import {
  AssessmentDemoTimeline,
  AssessmentProofPanel,
  PilotSuccessSummaryPanel,
} from "@/components/assessment/panels";
import { AssessmentWorkflowStepper } from "@/components/assessment/workflow-stepper";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Assessment demo — CodeTrials",
  description:
    "A local_demo walkthrough of the AI coding-agent security assessment: scope to connect to run to review to remediate to report to proof to renew. Deterministic; no external calls.",
};

export default function AssessmentDemoPage() {
  return (
    <>
      <SiteHeader active="/assessment" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Assessment demo</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          A source-free <span className="font-mono">local_demo</span> / {" "}
          <span className="font-mono">pilot_candidate</span> walkthrough. Deterministic and fully
          offline — no external calls, no fabricated customers, revenue, compliance, or ROI claims.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8">
          <AssessmentWorkflowStepper />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <AssessmentDemoTimeline />
          <AssessmentProofPanel />
          <PilotSuccessSummaryPanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
