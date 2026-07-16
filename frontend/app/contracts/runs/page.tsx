import {
  ContractOverviewPanel,
  TrendTimeline,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Runs — CodeTrials",
  description:
    "Deterministic, idempotent assurance evaluations over the existing evidence, hash-chained in a source-free result ledger. The same evidence produces the same result hash.",
};

export default function ContractsPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Assurance runs</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Deterministic, idempotent assurance evaluations over the existing evidence, hash-chained in a source-free result ledger. The same evidence produces the same result hash.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ContractOverviewPanel />
          <TrendTimeline />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
