import { GitHubIssuePreview } from "@/components/integrations/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "GitHub workflows — CodeTrials",
  description:
    "Source-free GitHub issue, check-run, and PR comment previews. No repo names, SHAs, or URLs. Reuses v3.3/v3.4 helpers; no live calls.",
};

export default function IntegrationsGitHubPage() {
  return (
    <>
      <SiteHeader active="/integrations" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">GitHub workflows</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Findings become source-free GitHub check-run, issue, and PR comment previews, reusing the
          v3.3/v3.4 helpers. No live calls; preview only.
        </p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <GitHubIssuePreview />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
