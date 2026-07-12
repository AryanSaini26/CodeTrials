import { ProofViewer } from "@/components/proof-viewer";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Proof viewer — CodeTrials",
  description:
    "A public-safe viewer for signed CodeTrials proofs — including a tamper demo. Hashes and " +
    "signatures only.",
};

export default function ProofPage() {
  return (
    <>
      <SiteHeader active="/proof" />
      <main className="mx-auto max-w-content px-5 py-10">
        <p className="text-xs font-semibold uppercase tracking-[0.14em] text-ink-muted">Proof</p>
        <h1 className="mt-2 max-w-2xl text-balance text-4xl font-bold">
          Signed, source-free evidence you can verify.
        </h1>
        <p className="mt-3 max-w-2xl text-ink-secondary">
          A proof binds the telemetry schema, event store, incident, and trust evidence into one
          signature. Switch to the tampered sample to see verification fail — any change breaks it.
        </p>

        <div className="mt-6">
          <SourceFreeBanner />
        </div>

        <div className="mt-8">
          <ProofViewer />
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
