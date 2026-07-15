import { MonthlyReportPreview, WeeklyDigestPreview } from "@/components/control-tower/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Digests — CodeTrials",
  description:
    "Recurring weekly risk digests and monthly control reports for AppSec/platform/security leadership — no production, revenue, or customer claims.",
};

export default function ControlTowerDigestsPage() {
  return (
    <>
      <SiteHeader active="/control-tower" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Weekly &amp; monthly digests</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Executive-readable, source-free digests of what changed, top new risks, control failures,
          SLO breaches, and signed evidence — with no fabricated production, revenue, or customer
          claims.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <WeeklyDigestPreview />
          <MonthlyReportPreview />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
