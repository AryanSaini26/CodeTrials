import { FileCheck2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { contractProofComment } from "@/lib/data/contracts";

export function ContractHero() {
  return (
    <div className="grid items-center gap-8 md:grid-cols-[1.05fr_.95fr]">
      <div>
        <span className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
          <FileCheck2 className="h-3.5 w-3.5 text-cyan" /> Continuous Assurance
        </span>
        <h1 className="text-balance text-4xl font-bold sm:text-5xl">
          Prove, every week, that the agreed AI-agent security outcomes are still being met.
        </h1>
        <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
          An AI Agent Assurance Contract turns a completed assessment into measurable, continuously
          evaluated objectives with signed evidence, remediation commitments, and renewal proof.
          CodeTrials composes the evidence the existing systems already produce — it is not a new
          detector, SIEM, IAM, or fleet manager, and it never guarantees security or fabricates ROI.
          Source-free: no source, prompts, logs, diffs, identities, or secrets.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button href="/contracts/objectives" size="lg">
            View the objective scorecard
          </Button>
          <Button href="/contracts/proof" size="lg" variant="ghost">
            See the signed proof
          </Button>
        </div>
        <p className="mt-6 font-mono text-[13px] text-cyan">
          Contract → Compile → Run → Results → Exceptions → Proof → Executive review → Renew
        </p>
      </div>
      <Card elevated className="animate-proof-pulse">
        <div className="mb-2 flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
            Weekly evaluation preview
          </span>
          <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[11px] text-ink-muted">
            local_demo
          </span>
        </div>
        <pre className="max-h-[320px] overflow-auto whitespace-pre-wrap rounded-lg border border-border bg-bg-secondary p-3 text-[12.5px] leading-relaxed text-ink-secondary">
          {contractProofComment}
        </pre>
      </Card>
    </div>
  );
}
