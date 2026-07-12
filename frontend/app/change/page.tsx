import { AgenticChangeHero } from "@/components/change/hero";
import {
  AgentContextPanel,
  AssuranceProofPanel,
  ChangeCheckPreview,
  ChangeRiskCard,
  ScannerEvidencePanel,
} from "@/components/change/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Agentic Change Assurance — CodeTrials",
  description:
    "Source-free change assurance for AI-agent-authored software changes, scanner evidence, context, policy, and proof.",
};

export default function ChangeOverviewPage() {
  return (
    <>
      <SiteHeader active="/change" />
      <main className="mx-auto max-w-content px-5 py-10">
        <AgenticChangeHero />
        <div className="mt-8">
          <SourceFreeBanner />
        </div>
        <section className="mt-10 grid gap-4 lg:grid-cols-3">
          <ChangeRiskCard />
          <ScannerEvidencePanel />
          <AssuranceProofPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <AgentContextPanel />
          <ChangeCheckPreview />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
