import { IdentityHero } from "@/components/identity/hero";
import { IdentityLimitationsCard, IdentityProofPanel } from "@/components/identity/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Identity Proof — CodeTrials",
  description:
    "The signed, source-free agent authorization proof: verified generically over the evidence bundle hash and policy decision.",
};

export default function IdentityProofPage() {
  return (
    <>
      <SiteHeader active="/identity" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Signed authorization proof</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          An HMAC-signed attestation over the identity evidence bundle hash and the policy decision.
          It proves what evidence backed the decision — not global runtime safety — and never grants
          or revokes real access.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <IdentityProofPanel />
          <IdentityLimitationsCard />
        </section>
        <section className="mt-8">
          <IdentityHero />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
