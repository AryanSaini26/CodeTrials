import { IdentityHero } from "@/components/identity/hero";
import {
  AccessReviewPanel,
  AuthorizationEnvelopePanel,
  DelegationPanel,
  IdentityDecisionCard,
  IdentityLimitationsCard,
  IdentityProofPanel,
  ScopeRiskPanel,
  TemporalValidityPanel,
} from "@/components/identity/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Agent Identity & Authorization — CodeTrials",
  description:
    "Source-free authorization evidence for AI coding agents: identity, delegation, scope, temporal validity, policy, and a signed proof.",
};

export default function IdentityOverviewPage() {
  return (
    <>
      <SiteHeader active="/identity" />
      <main className="mx-auto max-w-content px-5 py-10">
        <IdentityHero />
        <div className="mt-8">
          <SourceFreeBanner />
        </div>
        <section className="mt-10 grid gap-4 lg:grid-cols-3">
          <IdentityDecisionCard />
          <AuthorizationEnvelopePanel />
          <IdentityProofPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <DelegationPanel />
          <ScopeRiskPanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <TemporalValidityPanel />
          <AccessReviewPanel />
          <IdentityLimitationsCard />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
