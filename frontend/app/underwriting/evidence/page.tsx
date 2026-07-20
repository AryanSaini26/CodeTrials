import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Underwriting evidence — CodeTrials" };

export default function UnderwritingEvidencePage() {
  return (
    <>
      <SiteHeader active="/underwriting" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="evidence" />
        <h1 className="text-3xl font-semibold text-slate-950">Underwriting Evidence Graph</h1>
        <p className="mt-4 text-slate-700">
          Evidence quality, freshness, conflicts, limitations, source hashes, and verification
          instructions without private artifacts.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
