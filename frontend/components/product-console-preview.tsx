import Link from "next/link";
import { HashChip, RiskBadge, StatusPill } from "@/components/badges";
import { consoleState } from "@/lib/data/demo";

/** A realistic, source-free snapshot of the product console (used on the landing page). */
export function ProductConsolePreview() {
  const sessions = consoleState.sessions.slice(0, 3);
  return (
    <div className="overflow-hidden rounded-2xl border border-border bg-panel">
      <div className="flex flex-wrap items-center gap-2 border-b border-border bg-bg-secondary px-4 py-3">
        <StatusPill label="Source-free" value="active" tone="cyan" />
        <StatusPill label="Privacy" value="enforced" tone="good" />
        <StatusPill label="Event store" value="verified" tone="good" />
        <StatusPill label="Linked proofs" value="valid" tone="cyan" />
        <span className="ml-auto rounded-full border border-border px-2.5 py-1 font-mono text-[11px] text-ink-muted">
          local_demo
        </span>
      </div>
      <div className="scroll-x overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wide text-ink-muted">
              <th className="px-4 py-2 font-medium">Session</th>
              <th className="px-4 py-2 font-medium">Agent</th>
              <th className="px-4 py-2 font-medium">Tools</th>
              <th className="px-4 py-2 font-medium">Risk</th>
              <th className="px-4 py-2 font-medium">Gateway</th>
            </tr>
          </thead>
          <tbody>
            {sessions.map((s) => (
              <tr key={s.session_hash} className="border-t border-border/70">
                <td className="px-4 py-2.5">
                  <HashChip value={s.session_hash} />
                </td>
                <td className="px-4 py-2.5 font-mono text-[13px] text-ink">{s.agent_category}</td>
                <td className="px-4 py-2.5 text-ink-secondary">{s.tool_categories.join(", ")}</td>
                <td className="px-4 py-2.5">
                  <RiskBadge risk={s.risk_bucket} />
                </td>
                <td className="px-4 py-2.5 text-ink-secondary">{s.gateway_decision}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="flex items-center justify-between border-t border-border px-4 py-2.5 text-xs text-ink-muted">
        <span>{consoleState.sessions.length} source-free sessions · 2 incidents</span>
        <Link href="/console" className="text-cyan hover:underline">
          Open console →
        </Link>
      </div>
    </div>
  );
}
