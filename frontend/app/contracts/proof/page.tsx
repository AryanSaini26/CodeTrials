import {
  ContractProofPanel,
  ContractOverviewPanel,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Proof — CodeTrials",
  description:
    "A signed proof over the evidence manifest attests recorded source-free assurance evidence — not global runtime safety. Independently verifiable offline with codetrials-verify.",
};

export default function ContractsPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Assurance proof</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">A signed proof over the evidence manifest attests recorded source-free assurance evidence — not global runtime safety. Independently verifiable offline with codetrials-verify.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ContractProofPanel />
          <ContractOverviewPanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
