import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Portfolio risk — CodeTrials" };

export default function PortfolioRiskPage() {
  return (
    <>
      <SiteHeader active="/portfolio-risk" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="portfolio" />
        <h1 className="text-3xl font-semibold text-slate-950">Portfolio Concentration</h1>
        <p className="mt-4 text-slate-700">
          Source-free accumulation and concentration views by dependency, authority, action profile,
          and exposure buckets. No actuarial or capital-model claim.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
