import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Claims evidence — CodeTrials" };

export default function ClaimsEvidencePage() {
  return (
    <>
      <SiteHeader active="/claims-evidence" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="claims" />
        <h1 className="text-3xl font-semibold text-slate-950">Claims Evidence Package</h1>
        <p className="mt-4 text-slate-700">
          Factual timelines, artifact hashes, control state, recovery facts, and unknowns. No legal
          or policy causation conclusion.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
