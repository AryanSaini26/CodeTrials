import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Agent Risk Underwriting — CodeTrials",
  description: "Source-free AI-agent underwriting evidence workflow overview.",
};

export default function UnderwritingPage() {
  return (
    <>
      <SiteHeader active="/underwriting" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="underwriting" />
        <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Agent Risk Intelligence
          </p>
          <h1 className="mt-2 text-3xl font-semibold text-slate-950">
            Technical underwriting evidence, not insurance decisions.
          </h1>
          <p className="mt-4 max-w-3xl text-slate-700">
            Review source-free submissions, exposure, incidents, evidence graphs, appetite
            recommendations, conditions, portfolio concentration, covenants, renewal changes, claims
            evidence, and opt-in aggregate benchmarks.
          </p>
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
