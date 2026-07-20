import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Underwriting covenants — CodeTrials" };

export default function CovenantsPage() {
  return (
    <>
      <SiteHeader active="/covenants" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="covenants" />
        <h1 className="text-3xl font-semibold text-slate-950">Continuous Covenants</h1>
        <p className="mt-4 text-slate-700">
          Continuous condition monitoring, material-change referrals, remediation status, and signed
          change receipts without policy action automation.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
