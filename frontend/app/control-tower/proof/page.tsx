import { ControlTowerHero } from "@/components/control-tower/hero";
import {
  ControlTowerNextActionRail,
  ControlTowerProofPanel,
} from "@/components/control-tower/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Control Tower Proof — CodeTrials",
  description:
    "The signed, source-free continuous-monitoring proof: verified generically over the evidence bundle hash and posture snapshot.",
};

export default function ControlTowerProofPage() {
  return (
    <>
      <SiteHeader active="/control-tower" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Signed continuous proof</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          An HMAC-signed attestation over the Control Tower evidence bundle hash and the posture
          snapshot. It proves the recorded posture over time — not global runtime safety — and never
          exports or remediates.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ControlTowerProofPanel />
          <ControlTowerNextActionRail />
        </section>
        <section className="mt-8">
          <ControlTowerHero />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
