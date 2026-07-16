import {
  ExceptionsPanel,
  ContractNextActionRail,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Exceptions — CodeTrials",
  description:
    "Risk-acceptance exceptions carry objective category, risk bucket, dates, and approval category only — never free-form notes or identities. Expiry is tracked.",
};

export default function ContractsPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Exceptions</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Risk-acceptance exceptions carry objective category, risk bucket, dates, and approval category only — never free-form notes or identities. Expiry is tracked.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ExceptionsPanel />
          <ContractNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
