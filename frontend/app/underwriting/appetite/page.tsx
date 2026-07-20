import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Underwriting appetite — CodeTrials" };

export default function UnderwritingAppetitePage() {
  return (
    <>
      <SiteHeader active="/underwriting" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="appetite" />
        <h1 className="text-3xl font-semibold text-slate-950">Insurer-Controlled Appetite</h1>
        <p className="mt-4 text-slate-700">
          Deterministic appetite compilation, referral reasons, recommendations, and condition
          templates. Human underwriters retain every binding decision.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
