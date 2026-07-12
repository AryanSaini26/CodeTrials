import { HashChip, RiskBadge } from "@/components/badges";
import { ConsoleShell } from "@/components/console/console-shell";
import { Badge } from "@/components/ui/badge";
import { consoleState } from "@/lib/data/demo";

export const metadata = { title: "Sessions — CodeTrials console" };

export default function SessionsPage() {
  const sessions = [...consoleState.sessions].sort((a, b) => {
    const rank: Record<string, number> = { critical: 4, high: 3, medium: 2, low: 1, unknown: 0 };
    return (rank[b.risk_bucket] ?? 0) - (rank[a.risk_bucket] ?? 0);
  });
  return (
    <ConsoleShell
      active="/console/sessions"
      title="Agent sessions"
      description="Source-free session summaries, sorted by risk. Categories, buckets, and hashes only."
    >
      <div className="scroll-x overflow-x-auto rounded-2xl border border-border">
        <table className="w-full text-sm">
          <thead>
            <tr>
              <th>Session</th>
              <th>Agent</th>
              <th>Sources</th>
              <th>Tools</th>
              <th>Permissions</th>
              <th>Data</th>
              <th>Risk</th>
              <th>Privacy</th>
              <th>ADR</th>
              <th>Proof</th>
            </tr>
          </thead>
          <tbody>
            {sessions.map((s) => (
              <tr key={s.session_hash}>
                <td>
                  <HashChip value={s.session_hash} />
                </td>
                <td className="font-mono text-[13px] text-ink">{s.agent_category}</td>
                <td className="text-ink-secondary">{s.source_systems.join(", ")}</td>
                <td className="text-ink-secondary">{s.tool_categories.join(", ")}</td>
                <td className="text-ink-secondary">{s.permission_categories.join(", ")}</td>
                <td className="text-ink-secondary">{s.data_labels.join(", ")}</td>
                <td>
                  <RiskBadge risk={s.risk_bucket} />
                </td>
                <td>
                  <Badge tone={s.privacy_decision === "rejected" ? "warn" : "good"}>
                    {s.privacy_decision}
                  </Badge>
                </td>
                <td className="text-ink-secondary">{s.adr_detection_count}</td>
                <td>
                  <HashChip value={s.proof_link} label="proof" />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </ConsoleShell>
  );
}
