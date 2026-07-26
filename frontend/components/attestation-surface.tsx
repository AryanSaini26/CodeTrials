import Link from "next/link";

import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

const routes = [
  ["Provenance", "/attestation/provenance"],
  ["Runtime Manifest", "/attestation/manifest"],
  ["Evidence", "/attestation/evidence"],
  ["References", "/attestation/references"],
  ["Verifier", "/attestation/verifier"],
  ["Workload identity", "/attestation/identity"],
  ["Secret release", "/attestation/secrets"],
  ["Execution receipt", "/attestation/receipts"],
  ["Continuous drift", "/attestation/drift"],
  ["Provider compatibility", "/attestation/providers"],
] as const;

interface AttestationSurfaceProps {
  title: string;
  description: string;
  facts: readonly string[];
}

export function AttestationSurface({
  title,
  description,
  facts,
}: AttestationSurfaceProps) {
  return (
    <>
      <SiteHeader active="/attestation" />
      <main className="mx-auto max-w-content px-5 py-10">
        <SourceFreeBanner label="runtime attestation" />
        <section className="mt-8 rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
          <p className="text-sm font-semibold uppercase tracking-wide text-slate-500">
            Verifiable Agent Runtime · v4.8
          </p>
          <h1 className="mt-2 text-3xl font-semibold text-slate-950">{title}</h1>
          <p className="mt-4 max-w-3xl text-slate-700">{description}</p>
          <ul className="mt-6 grid gap-3 md:grid-cols-2">
            {facts.map((fact) => (
              <li key={fact} className="rounded-lg bg-slate-50 p-3 text-sm text-slate-700">
                {fact}
              </li>
            ))}
          </ul>
        </section>
        <nav aria-label="Attestation views" className="mt-8 flex flex-wrap gap-2">
          {routes.map(([label, href]) => (
            <Link
              key={href}
              href={href}
              className="rounded-full border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
            >
              {label}
            </Link>
          ))}
        </nav>
      </main>
      <SiteFooter />
    </>
  );
}
