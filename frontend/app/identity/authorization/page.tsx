import { IdentityGraph } from "@/components/identity/identity-graph";
import {
  AuthorizationEnvelopePanel,
  IdentityClaimsPanel,
  IdentityDecisionCard,
} from "@/components/identity/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Identity Graph — CodeTrials",
  description:
    "The Agent Identity Graph: agent, claim, delegation, authorization envelope, scope, temporal validity, policy, and signed proof.",
};

export default function IdentityAuthorizationPage() {
  return (
    <>
      <SiteHeader active="/identity" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Agent Identity Graph</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Agent → Claim → Delegation → Envelope → Scope → Temporal → Policy → Proof. Click any node
          to inspect it. Everything shown is source-free: categories, buckets, and hashes only.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8">
          <IdentityGraph />
        </section>
        <section className="mt-6 grid gap-4 lg:grid-cols-3">
          <IdentityDecisionCard />
          <AuthorizationEnvelopePanel />
          <IdentityClaimsPanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
