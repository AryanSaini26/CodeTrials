import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Underwriting submissions — CodeTrials" };

export default function UnderwritingSubmissionsPage() {
  return (
    <>
      <SiteHeader active="/underwriting" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="submission" />
        <h1 className="text-3xl font-semibold text-slate-950">Agent Risk Submissions</h1>
        <p className="mt-4 text-slate-700">
          Source-free submission status, completeness, scope binding, and requested evidence review.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
