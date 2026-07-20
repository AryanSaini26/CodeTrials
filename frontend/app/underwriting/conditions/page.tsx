import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = { title: "Underwriting conditions — CodeTrials" };

export default function UnderwritingConditionsPage() {
  return (
    <>
      <SiteHeader active="/underwriting" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="conditions" />
        <h1 className="text-3xl font-semibold text-slate-950">Required Controls</h1>
        <p className="mt-4 text-slate-700">
          Source-free condition status, covenant signals, recommended review actions, and signed
          change receipts.
        </p>
      </main>
      <SiteFooter />
    </>
  );
}
