import { ExchangeHero } from "@/components/exchange/hero";
import {
  AttackSuitePanel,
  DecisionPanel,
  ExchangeNextActionRail,
  ExchangePipelinePanel,
  FederationPanel,
  PassportPanel,
} from "@/components/exchange/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Agent Trust Exchange — CodeTrials",
  description:
    "The zero-trust admission layer for AI agents: verify identity, delegated authority, and current security posture, then admit or refuse the specific action with a signed, independently verifiable receipt. Source-free; verifies existing credentials, never a new IdP, CA, or gateway.",
};

export default function ExchangeOverviewPage() {
  return (
    <>
      <SiteHeader active="/exchange" />
      <main className="mx-auto max-w-content px-5 py-10">
        <ExchangeHero />
        <div className="mt-8">
          <SourceFreeBanner />
        </div>
        <section className="mt-10 grid gap-4 lg:grid-cols-3">
          <ExchangePipelinePanel />
          <PassportPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <DecisionPanel />
          <FederationPanel />
          <ExchangeNextActionRail />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <AttackSuitePanel />
          <ExchangeNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
