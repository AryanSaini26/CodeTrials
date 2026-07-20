import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Portfolio dependencies — CodeTrials" };

export default function PortfolioDependenciesPage() {
  return (
    <>
      <SiteHeader active="/portfolio-risk" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="dependencies" />
        <h1 className="text-3xl font-semibold text-slate-950">Dependency Concentration</h1>
        <p className="mt-4 text-slate-700">
          Shared model, cloud, identity, MCP, CI, data-provider, and critical-library concentration
          buckets.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
