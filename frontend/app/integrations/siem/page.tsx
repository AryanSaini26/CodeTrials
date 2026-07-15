import {
  EcsEventPreview,
  OcsfEventPreview,
  SiemEventPreview,
} from "@/components/integrations/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "SIEM previews — CodeTrials",
  description:
    "Source-free Splunk HEC, Elastic ECS, Datadog, and generic webhook previews with payload hashes. No HEC tokens, API keys, indices, or URLs.",
};

export default function IntegrationsSiemPage() {
  return (
    <>
      <SiteHeader active="/integrations" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">SIEM &amp; observability</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          OCSF/ECS-normalized events become source-free Splunk, Elastic, Datadog, and generic webhook
          previews. CodeTrials complements your SIEM; it never becomes one.
        </p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <OcsfEventPreview />
          <EcsEventPreview />
        </section>
        <section className="mt-4"><SiemEventPreview /></section>
      </main>
      <SiteFooter />
    </>
  );
}
