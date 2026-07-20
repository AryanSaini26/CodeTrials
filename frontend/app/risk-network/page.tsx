import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Agent Risk Data Network — CodeTrials" };

export default function RiskNetworkPage() {
  return (
    <>
      <SiteHeader active="/risk-network" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="risk-network" />
        <h1 className="text-3xl font-semibold text-slate-950">Consent-Based Risk Network</h1>
        <p className="mt-4 text-slate-700">
          Opt-in contribution consent, outbound-field preview, deidentification, withdrawal records,
          cohort privacy, and provenance labels.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
