import { TONE_CLASS } from "@/lib/design/tokens";
import { cn } from "@/lib/utils";
import { heroConsoleRows } from "@/lib/data/demo";

/** The live-looking security-console card used in the hero. Source-free by construction. */
export function ConsoleCard() {
  return (
    <div className="animate-proof-pulse rounded-2xl border border-border bg-panel-elevated p-4 text-sm">
      <div className="mb-3 flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wide text-ink-muted">
          Live agent action
        </span>
        <span className="rounded-full border border-border px-2 py-0.5 font-mono text-[11px] text-ink-muted">
          local_demo
        </span>
      </div>
      <dl className="divide-y divide-border/70">
        {heroConsoleRows.map((row) => (
          <div key={row.k} className="flex items-center justify-between gap-3 py-2">
            <dt className="text-ink-muted">{row.k}</dt>
            <dd className={cn("font-medium", TONE_CLASS[row.tone].text)}>
              {row.tone === "cyan" || row.k === "Proof" || row.k === "Agent" ? (
                <span className="font-mono text-[13px]">{row.v}</span>
              ) : (
                row.v
              )}
            </dd>
          </div>
        ))}
      </dl>
    </div>
  );
}
