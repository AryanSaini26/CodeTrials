import {
  ContractOverviewPanel,
  ContractNextActionRail,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Contract overview — CodeTrials",
  description:
    "The current assurance posture: contract status, objective summary, and term. CodeTrials composes existing v3.x/v4.0 evidence into measurable objectives; it introduces no new detector.",
};

export default function ContractsPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Contract overview</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">The current assurance posture: contract status, objective summary, and term. CodeTrials composes existing v3.x/v4.0 evidence into measurable objectives; it introduces no new detector.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ContractOverviewPanel />
          <ContractNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
