import {
  ObjectiveScorecard,
  ContractOverviewPanel,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Objectives — CodeTrials",
  description:
    "Each objective is evaluated to met, at-risk, breached, insufficient-evidence, or not-applicable using source-free evidence. Categories, buckets, and hashes only.",
};

export default function ContractsPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Objective scorecard</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Each objective is evaluated to met, at-risk, breached, insufficient-evidence, or not-applicable using source-free evidence. Categories, buckets, and hashes only.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ObjectiveScorecard />
          <ContractOverviewPanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
