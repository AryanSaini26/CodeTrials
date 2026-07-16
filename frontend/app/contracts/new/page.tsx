import {
  ContractOverviewPanel,
  ObjectiveScorecard,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "New contract — CodeTrials",
  description:
    "Convert a completed assessment into a proposed assurance contract. CodeTrials recommends only objectives backed by a supported evidence adapter; activation is always explicit and implies no agreement. Source-free scope with categories and count buckets.",
};

export default function ContractsPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">New assurance contract</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Convert a completed assessment into a proposed assurance contract. CodeTrials recommends only objectives backed by a supported evidence adapter; activation is always explicit and implies no agreement. Source-free scope with categories and count buckets.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ContractOverviewPanel />
          <ObjectiveScorecard />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
