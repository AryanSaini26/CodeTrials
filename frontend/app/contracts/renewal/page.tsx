import {
  RenewalPanel,
  ContractNextActionRail,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Renewal — CodeTrials",
  description:
    "Renewal readiness is evidence-backed: runs completed, evidence freshness, trends, remediation progress, proof validity. Expansion options are based on real uncovered surfaces.",
};

export default function ContractsPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Renewal & expansion</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Renewal readiness is evidence-backed: runs completed, evidence freshness, trends, remediation progress, proof validity. Expansion options are based on real uncovered surfaces.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <RenewalPanel />
          <ContractNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
