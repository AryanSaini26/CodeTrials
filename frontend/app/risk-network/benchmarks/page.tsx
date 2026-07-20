import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Risk network benchmarks — CodeTrials" };

export default function RiskNetworkBenchmarksPage() {
  return (
    <>
      <SiteHeader active="/risk-network" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="benchmarks" />
        <h1 className="text-3xl font-semibold text-slate-950">Aggregate Benchmarks</h1>
        <p className="mt-4 text-slate-700">
          Privacy-thresholded aggregate reports with sample size, participant count, provenance,
          suppression rules, selection bias, missing-data limitations, and no default validity claim.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
