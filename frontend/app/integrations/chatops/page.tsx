import { SlackAlertPreview } from "@/components/integrations/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "ChatOps previews — CodeTrials",
  description:
    "Source-free Slack Block Kit alert previews with a top-level text fallback. No channel IDs, user IDs, emails, or webhook URLs.",
};

export default function IntegrationsChatOpsPage() {
  return (
    <>
      <SiteHeader active="/integrations" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">ChatOps</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Critical findings become source-free Slack Block Kit alert previews with a top-level text
          fallback for accessibility. CodeTrials complements Slack; it is not a ChatOps product.
        </p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <SlackAlertPreview />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
