import { ReportCard } from "@/components/report-card";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";
import { sampleReports } from "@/lib/data/demo";

export const metadata = {
  title: "Sample reports — CodeTrials",
  description: "Source-free, buyer-ready reports: assessment, sensor, ADR, trust, review, proof.",
};

export default function ReportsPage() {
  return (
    <>
      <SiteHeader active="/reports" />
      <main className="mx-auto max-w-content px-5 py-10">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-ink-muted">Reports</p>
        <h1 className="mt-2 max-w-2xl text-balance text-4xl font-bold">
          Deliverables security teams can actually use.
        </h1>
        <p className="mt-3 max-w-2xl text-ink-secondary">
          Every report is source-free and clearly labeled. Samples show structure and evidence, not
          private data — and make no customer, revenue, production, or compliance claims.
        </p>

        <div className="mt-6">
          <SourceFreeBanner />
        </div>

        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {sampleReports.map((report) => (
            <ReportCard key={report.key} report={report} />
          ))}
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
