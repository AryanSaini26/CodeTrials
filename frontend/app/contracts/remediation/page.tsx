import {
  RemediationPanel,
  ContractNextActionRail,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Remediation — CodeTrials",
  description:
    "Remediation commitments turn findings into accountable follow-through without changing any customer system automatically. Statuses only; no live action is performed.",
};

export default function ContractsPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Remediation commitments</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">Remediation commitments turn findings into accountable follow-through without changing any customer system automatically. Statuses only; no live action is performed.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <RemediationPanel />
          <ContractNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
