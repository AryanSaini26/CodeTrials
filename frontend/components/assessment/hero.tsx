import { ClipboardCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { assessmentReportSummary } from "@/lib/data/assessment";

export function AssessmentHero() {
  return (
    <div className="grid items-center gap-8 md:grid-cols-[1.05fr_.95fr]">
      <div>
        <span className="mb-3 inline-flex items-center gap-2 rounded-full border border-border bg-panel px-3 py-1 text-xs text-ink-secondary">
          <ClipboardCheck className="h-3.5 w-3.5 text-cyan" /> Paid pilot &amp; assessment
        </span>
        <h1 className="text-balance text-4xl font-bold sm:text-5xl">
          Run a source-free AI coding-agent security assessment — install, run, review, buy.
        </h1>
        <p className="mt-4 max-w-xl text-[15px] leading-relaxed text-ink-secondary">
          CodeTrials packages the platform into a self-hosted pilot appliance and a buyer-facing
          assessment: guided scope, connection planning, an orchestrated run over the existing v3.x
          proof systems, finding review, a remediation roadmap, signed evidence and proof, buyer
          reports, a security review package, pilot success metrics, and a continuous-monitoring
          renewal path. Source-free: it never sees source code, prompts, logs, diffs, repo names,
          URLs, secrets, or identities.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Button href="/assessment/run" size="lg">
            See the assessment run
          </Button>
          <Button href="/assessment/proof" size="lg" variant="ghost">
            View the signed proof
          </Button>
        </div>
        <p className="mt-6 font-mono text-[13px] text-cyan">
          Scope → Connect → Run → Review → Remediate → Report → Proof → Renew
        </p>
      </div>
      <Card elevated className="animate-proof-pulse">
        <div className="mb-2 flex items-center justify-between">
          <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
            Assessment report preview
          </span>
          <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[11px] text-ink-muted">
            pilot_candidate
          </span>
        </div>
        <pre className="max-h-[320px] overflow-auto whitespace-pre-wrap rounded-lg border border-border bg-bg-secondary p-3 text-[12.5px] leading-relaxed text-ink-secondary">
          {assessmentReportSummary}
        </pre>
      </Card>
    </div>
  );
}
