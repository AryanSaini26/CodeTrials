import { ExportProofPanel, FindingEvidencePanel } from "@/components/integrations/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Export proof — CodeTrials",
  description:
    "A signed source-free export proof over exactly what would be routed: finding, evidence, decision, normalized event, preview payload, and privacy validation hashes.",
};

export default function IntegrationsProofPage() {
  return (
    <>
      <SiteHeader active="/integrations" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Export proof</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          The export proof signs the hashes of exactly what would be routed — finding, evidence,
          decision, normalized event, preview payload, and privacy validation. It verifies what would
          be routed, not global runtime safety, and it never delivers anything.
        </p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ExportProofPanel />
          <FindingEvidencePanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
