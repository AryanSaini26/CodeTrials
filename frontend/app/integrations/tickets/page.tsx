import {
  GitHubIssuePreview,
  JiraTicketPreview,
  LinearTicketPreview,
} from "@/components/integrations/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Ticketing previews — CodeTrials",
  description:
    "Source-free Jira, Linear, and GitHub issue previews with remediation categories and acceptance criteria. No project keys, team IDs, repo names, URLs, or users.",
};

export default function IntegrationsTicketsPage() {
  return (
    <>
      <SiteHeader active="/integrations" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Ticketing</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Engineering-remediation findings become source-free Jira, Linear, and GitHub issue previews
          with a recommended remediation category and acceptance criteria. Preview only.
        </p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-3">
          <JiraTicketPreview />
          <LinearTicketPreview />
          <GitHubIssuePreview />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
