import {
  IntegrationHealthCard,
  IntegrationNextActionRail,
} from "@/components/integrations/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Integration readiness — CodeTrials",
  description:
    "Source-free integration health: blocking versus advisory checks, secret env-name presence, and live-export-disabled-by-default. Never prints secret values.",
};

export default function IntegrationsReadinessPage() {
  return (
    <>
      <SiteHeader active="/integrations" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Integration readiness</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Health separates blocking from advisory issues and confirms live exports are disabled by
          default. It reports env-variable-name presence only — never secret values.
        </p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <IntegrationHealthCard />
          <IntegrationNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
