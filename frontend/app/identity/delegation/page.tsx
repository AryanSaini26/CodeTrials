import { DelegationPanel, ScopeRiskPanel } from "@/components/identity/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Delegation & Scope — CodeTrials",
  description:
    "Source-free delegation chain and scope risk for AI coding agents: recursive/overbroad delegation and scope risk categories as buckets.",
};

export default function IdentityDelegationPage() {
  return (
    <>
      <SiteHeader active="/identity" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Delegation &amp; scope risk</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Who or what delegated authority to the agent, and whether its scope is overbroad,
          recursive, or secret-adjacent — represented as risk buckets, never delegator names or
          scope text.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <DelegationPanel />
          <ScopeRiskPanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
