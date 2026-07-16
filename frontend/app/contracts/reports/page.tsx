import {
  ContractOverviewPanel,
  TrendTimeline,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Reports — CodeTrials",
  description:
    "Weekly, executive, and quarterly business review reports support recurring enterprise sales. Categories, buckets, counts, hashes, and signatures only — no fabricated savings, ROI, or incident prevention.",
};

export default function ContractsPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Assurance reports</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Weekly, executive, and quarterly business review reports support recurring enterprise sales. Categories, buckets, counts, hashes, and signatures only — no fabricated savings, ROI, or incident prevention.</p>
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
