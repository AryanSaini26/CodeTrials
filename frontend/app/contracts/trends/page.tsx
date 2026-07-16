import {
  TrendTimeline,
  ObjectiveScorecard,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Trends — CodeTrials",
  description:
    "Source-free trends over the result ledger: improved, degraded, newly-breached, recovered, evidence-became-stale, evidence-restored. Status buckets only.",
};

export default function ContractsPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Trend history</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Source-free trends over the result ledger: improved, degraded, newly-breached, recovered, evidence-became-stale, evidence-restored. Status buckets only.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <TrendTimeline />
          <ObjectiveScorecard />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
