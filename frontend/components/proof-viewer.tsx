"use client";

import { Ban, Check, ShieldAlert, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { HashChip, ProofChip } from "@/components/badges";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { sampleProofs } from "@/lib/data/demo";
import { cn } from "@/lib/utils";

function publicSafeJson(proof: (typeof sampleProofs)[number]): string {
  return JSON.stringify(
    {
      proof_id: proof.proof_id,
      status: proof.status,
      signature_status: proof.signature_status,
      artifact_hashes: Object.fromEntries(proof.artifact_hashes.map((a) => [a.name, a.hash])),
      label: "local_demo",
    },
    null,
    2,
  );
}

/** Public-safe proof viewer. Supports sample valid + tampered proofs. */
export function ProofViewer() {
  const [key, setKey] = useState(sampleProofs[0].key);
  const proof = sampleProofs.find((p) => p.key === key) ?? sampleProofs[0];
  const valid = proof.status === "valid";

  return (
    <div className="grid gap-5 lg:grid-cols-[1fr_360px]">
      <div>
        <div className="mb-4 flex gap-2">
          {sampleProofs.map((p) => (
            <button
              key={p.key}
              type="button"
              onClick={() => setKey(p.key)}
              className={cn(
                "rounded-lg border px-3 py-1.5 text-sm",
                p.key === key
                  ? "border-cyan/50 bg-panel-elevated text-ink"
                  : "border-border text-ink-secondary hover:text-ink",
              )}
            >
              {p.title}
            </button>
          ))}
        </div>

        <Card elevated>
          <div className="flex items-center gap-3">
            {valid ? (
              <ShieldCheck className="h-8 w-8 text-cyan" aria-hidden />
            ) : (
              <ShieldAlert className="h-8 w-8 text-crit" aria-hidden />
            )}
            <div>
              <div className="flex items-center gap-2">
                <ProofChip status={proof.status} />
                <span className="text-sm text-ink-muted">signature: {proof.signature_status}</span>
              </div>
              <div className="mt-1 font-mono text-sm text-ink">{proof.proof_id}</div>
            </div>
          </div>

          <div className="mt-5 grid gap-5 sm:grid-cols-2">
            <div>
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-good">
                What this proof verifies
              </p>
              {proof.verifies.length ? (
                <ul className="space-y-1.5">
                  {proof.verifies.map((v) => (
                    <li key={v} className="flex items-start gap-2 text-sm text-ink-secondary">
                      <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-good" aria-hidden />
                      {v}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-crit">Nothing — verification failed.</p>
              )}
            </div>
            <div>
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-warn">
                What it does not verify
              </p>
              <ul className="space-y-1.5">
                {proof.does_not_verify.map((v) => (
                  <li key={v} className="flex items-start gap-2 text-sm text-ink-secondary">
                    <Ban className="mt-0.5 h-3.5 w-3.5 shrink-0 text-warn" aria-hidden />
                    {v}
                  </li>
                ))}
              </ul>
            </div>
          </div>

          <div className="mt-5 border-t border-border pt-3">
            <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-ink-muted">
              Limitations
            </p>
            <ul className="space-y-1 text-sm text-ink-muted">
              {proof.limitations.map((l) => (
                <li key={l}>· {l}</li>
              ))}
            </ul>
          </div>
        </Card>
      </div>

      <div className="grid gap-4">
        <Card>
          <CardHeader>
            <CardTitle>Bound artifact hashes</CardTitle>
          </CardHeader>
          <CardBody className="flex flex-col gap-2">
            {proof.artifact_hashes.map((a) => (
              <div key={a.name} className="flex items-center justify-between gap-3">
                <span className="text-sm text-ink-secondary">{a.name}</span>
                <HashChip value={a.hash} />
              </div>
            ))}
          </CardBody>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Public-safe JSON</CardTitle>
            <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[10px] text-ink-muted">
              local_demo
            </span>
          </CardHeader>
          <pre className="overflow-x-auto rounded-lg border border-border bg-bg-secondary p-3 font-mono text-xs text-ink-secondary">
            {publicSafeJson(proof)}
          </pre>
        </Card>
      </div>
    </div>
  );
}
