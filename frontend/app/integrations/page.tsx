import { IntegrationCenterHero } from "@/components/integrations/hero";
import {
  DestinationProfileGrid,
  EcsEventPreview,
  ExportProofPanel,
  FindingEvidencePanel,
  GitHubIssuePreview,
  IntegrationHealthCard,
  IntegrationNextActionRail,
  JiraTicketPreview,
  OcsfEventPreview,
  PagerDutyPreview,
  SiemEventPreview,
  SlackAlertPreview,
} from "@/components/integrations/panels";
import { EvidenceRoutingGraph } from "@/components/integrations/routing-graph";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Integration Center — CodeTrials",
  description:
    "Route source-free, proof-backed agentic risk evidence into SIEM, SOAR, ticketing, ChatOps, GitHub, and incident-response workflows via OCSF/ECS normalization and dry-run, confirm-gated previews.",
};

export default function IntegrationsOverviewPage() {
  return (
    <>
      <SiteHeader active="/integrations" />
      <main className="mx-auto max-w-content px-5 py-10">
        <IntegrationCenterHero />
        <div className="mt-8">
          <SourceFreeBanner />
        </div>
        <section className="mt-10">
          <EvidenceRoutingGraph />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <FindingEvidencePanel />
          <OcsfEventPreview />
          <EcsEventPreview />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <DestinationProfileGrid />
          <SlackAlertPreview />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <JiraTicketPreview />
          <GitHubIssuePreview />
          <PagerDutyPreview />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-3">
          <SiemEventPreview />
          <ExportProofPanel />
          <IntegrationHealthCard />
        </section>
        <section className="mt-4">
          <IntegrationNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
