import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Accumulation scenarios — CodeTrials" };

export default function PortfolioScenariosPage() {
  return (
    <>
      <SiteHeader active="/portfolio-risk" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="scenarios" />
        <h1 className="text-3xl font-semibold text-slate-950">Accumulation Scenarios</h1>
        <p className="mt-4 text-slate-700">
          Non-actuarial stress scenarios with affected buckets, missing controls, mitigations, and
          recommended human investigation.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
