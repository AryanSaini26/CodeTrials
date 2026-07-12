import { ShieldCheck } from "lucide-react";

/** Persistent banner reminding that the product is source-free. */
export function SourceFreeBanner({ label = "local_demo" }: { label?: string }) {
  return (
    <div className="flex flex-wrap items-center gap-2 rounded-xl border border-border bg-bg-secondary px-3.5 py-2 text-[13px] text-ink-secondary">
      <ShieldCheck className="h-4 w-4 text-cyan" aria-hidden />
      <span className="font-semibold text-ink">Source-free mode</span>
      <span className="text-ink-muted">
        No source code, prompts, diffs, logs, repo names, URLs, or secrets are stored or shown.
      </span>
      <span className="ml-auto rounded-full border border-border px-2 py-0.5 font-mono text-[11px] text-ink-muted">
        {label}
      </span>
    </div>
  );
}
