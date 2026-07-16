import {
  ContractProofPanel,
  RenewalPanel,
} from "@/components/contracts/panels";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Readiness — CodeTrials",
  description:
    "The v4.1 Continuous Assurance surface: contract engine, evidence adapters, run engine, accountability, signed proof, reports, renewal, API, SDK, and benchmarks. Source-free throughout.",
};

export default function ContractsPage() {
  return (
    <>
      <SiteHeader active="/contracts" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Contracts readiness</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">The v4.1 Continuous Assurance surface: contract engine, evidence adapters, run engine, accountability, signed proof, reports, renewal, API, SDK, and benchmarks. Source-free throughout.</p>
        <div className="mt-6"><SourceFreeBanner /></div>
        <section className="mt-8 grid gap-4 lg:grid-cols-2">
          <ContractProofPanel />
          <RenewalPanel />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
