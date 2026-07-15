import { PagerDutyPreview } from "@/components/integrations/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Incident response — CodeTrials",
  description:
    "Source-free PagerDuty event and incident-handoff previews with a recommended response category. No service IDs, routing keys, URLs, or users.",
};

export default function IntegrationsIncidentResponsePage() {
  return (
    <>
      <SiteHeader active="/integrations" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Incident response</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Proof failures and critical exposure become source-free PagerDuty event and incident
          handoff previews with a recommended response category. Preview only; never a live page.
        </p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <PagerDutyPreview />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
