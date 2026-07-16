import { ContractHero } from "@/components/contracts/hero";
import {
  ContractNextActionRail,
  ContractOverviewPanel,
  ContractProofPanel,
  ExceptionsPanel,
  ObjectiveScorecard,
  RemediationPanel,
  RenewalPanel,
  TrendTimeline,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Continuous Assurance — CodeTrials",
  description:
    "AI Agent Assurance Contracts: continuously prove the agreed AI-agent security outcomes are met, with signed evidence, remediation commitments, and renewal proof. Source-free; composes existing evidence, not a new detector.",
};

export default function ContractsOverviewPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <ContractHero />
        <div className="mt-8">
          <SourceFreeBanner />
        </div>
        <section className="mt-10 grid gap-4 lg:grid-cols-3">
          <ContractOverviewPanel />
          <TrendTimeline />
          <ContractProofPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <ObjectiveScorecard />
          <RemediationPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <ExceptionsPanel />
          <RenewalPanel />
          <ContractNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
