import { ConsoleShell } from "@/components/console/console-shell";
import { IncidentTimeline } from "@/components/incident-timeline";
import { consoleState } from "@/lib/data/demo";

export const metadata = { title: "Incidents — CodeTrials console" };

export default function IncidentsPage() {
  const incidents = [...consoleState.incidents].sort((a, b) => {
    const rank: Record<string, number> = { critical: 4, high: 3, medium: 2, low: 1, unknown: 0 };
    return (rank[b.severity_bucket] ?? 0) - (rank[a.severity_bucket] ?? 0);
  });
  return (
    <ConsoleShell
      active="/console/incidents"
      title="ADR incidents"
      description="Agent incidents correlated by ADR, critical first. Detection → response → proof."
    >
      <div className="grid gap-4">
        {incidents.map((incident) => (
          <IncidentTimeline key={incident.incident_id} incident={incident} />
        ))}
      </div>
    </ConsoleShell>
  );
}
