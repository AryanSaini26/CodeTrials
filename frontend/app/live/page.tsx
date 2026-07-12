import {
  CheckPreviewCard,
  CiBridgePanel,
  GitHubAppSetupPanel,
  LivePilotHero,
  LivePilotReadinessCard,
  PrCommentPreviewCard,
  WebhookStatusPanel,
} from "@/components/live/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Live GitHub + CI Pilot Bridge — CodeTrials",
  description:
    "Source-free live GitHub App and CI bridge for Agentic Change Assurance pilots.",
};

export default function LiveOverviewPage() {
  return (
    <>
      <SiteHeader active="/live" />
      <main className="mx-auto max-w-content px-5 py-10">
        <LivePilotHero />
        <div className="mt-8">
          <SourceFreeBanner label="pilot_candidate" />
        </div>
        <section className="mt-10 grid gap-4 lg:grid-cols-3">
          <GitHubAppSetupPanel />
          <WebhookStatusPanel />
          <CiBridgePanel />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <CheckPreviewCard />
          <PrCommentPreviewCard />
        </section>
        <section className="mt-4">
          <LivePilotReadinessCard />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
