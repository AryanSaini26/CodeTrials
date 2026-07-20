import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Underwriting records — CodeTrials" };

export default function UnderwritingRecordsPage() {
  return (
    <>
      <SiteHeader active="/underwriting" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="records" />
        <h1 className="text-3xl font-semibold text-slate-950">Signed Evidence Records</h1>
        <p className="mt-4 text-slate-700">
          Offline-verifiable underwriting records for technical evidence, exposure, incidents,
          covenants, portfolio risk, claims evidence, and consented contributions.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
