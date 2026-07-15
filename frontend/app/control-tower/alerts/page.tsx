import { AlertExportPreview, TicketExportPreview } from "@/components/control-tower/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Alerts & Tickets — CodeTrials",
  description:
    "Source-free alert and ticket export previews for Slack/Jira/Linear/PagerDuty and more — dry-run, confirm-gated, never calling an external service.",
};

export default function ControlTowerAlertsPage() {
  return (
    <>
      <SiteHeader active="/control-tower" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Alerts &amp; tickets</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Source-free alert and ticket previews carry categories and buckets only — no destinations,
          webhook URLs, channels, or tokens. Exports are dry-run and confirm-gated; CodeTrials never
          opens a real ticket or sends a real event.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <AlertExportPreview />
          <TicketExportPreview />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
