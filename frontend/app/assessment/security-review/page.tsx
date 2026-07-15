import {
  SecurityReviewPackagePanel,
  AssessmentNextActionRail,
} from "@/components/assessment/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Security review package — CodeTrials",
  description:
    "A source-free security review package that unblocks buyer approval: privacy model, no-source-code policy, local deployment, secrets handling, retention/deletion, least-privilege GitHub permissions, proof/threat model, and a checklist. No compliance or certification claims.",
};

export default function AssessmentPage() {
  return (
    <>
      <SiteHeader active="/assessment" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Security review package</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">A source-free security review package that unblocks buyer approval: privacy model, no-source-code policy, local deployment, secrets handling, retention/deletion, least-privilege GitHub permissions, proof/threat model, and a checklist. No compliance or certification claims.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <SecurityReviewPackagePanel />
          <AssessmentNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
