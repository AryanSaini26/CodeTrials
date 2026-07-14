import {
  AccessReviewPanel,
  IdentityLimitationsCard,
  TemporalValidityPanel,
} from "@/components/identity/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Access Review & Revocation — CodeTrials",
  description:
    "Source-free access review and dry-run, confirm-gated revocation planning for AI coding agents. Recommends only — never grants or revokes real access.",
};

export default function IdentityReviewPage() {
  return (
    <>
      <SiteHeader active="/identity" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Access review &amp; revocation</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          A periodic, source-free access review and a dry-run, confirm-gated revocation plan. The
          plan is never executed live — it recommends rotation, scope reduction, or expiry for an
          out-of-band operator.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-3">
          <TemporalValidityPanel />
          <AccessReviewPanel />
          <IdentityLimitationsCard />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
