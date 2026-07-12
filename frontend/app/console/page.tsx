import Link from "next/link";
import { ConsoleShell } from "@/components/console/console-shell";
import { RiskBadge } from "@/components/badges";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import { consoleState } from "@/lib/data/demo";

export const metadata = {
  title: "Console — CodeTrials",
  description: "One console for setup, sessions, incidents, trust, and evidence. Source-free.",
};

const TILES = [
  { href: "/console/setup", label: "Setup", body: "What is connected and healthy." },
  { href: "/console/sessions", label: "Sessions", body: "Source-free agent sessions by risk." },
  { href: "/console/incidents", label: "Incidents", body: "ADR incidents, critical first." },
  { href: "/console/trust", label: "Trust", body: "Score, gaps, and framework mapping." },
  { href: "/console/evidence", label: "Evidence", body: "Proofs, event store, replay, exports." },
];

export default function ConsoleOverview() {
  return (
    <ConsoleShell
      active="/console"
      title="Console overview"
      description="Setup, sessions, incidents, trust, and evidence — summarized from existing CodeTrials artifacts."
    >
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {TILES.map((t) => (
          <Link key={t.href} href={t.href}>
            <Card className="h-full transition-colors hover:border-cyan/40">
              <CardHeader>
                <CardTitle>{t.label}</CardTitle>
              </CardHeader>
              <CardBody>{t.body}</CardBody>
            </Card>
          </Link>
        ))}
        <Card className="h-full" elevated>
          <CardHeader>
            <CardTitle>Highest-risk session</CardTitle>
            <RiskBadge risk={consoleState.sessions[0].risk_bucket} />
          </CardHeader>
          <CardBody>
            <span className="font-mono text-[13px] text-ink">
              {consoleState.sessions[0].session_hash}
            </span>
            <span className="mt-1 block">
              privacy decision: {consoleState.sessions[0].privacy_decision}
            </span>
          </CardBody>
        </Card>
      </div>
    </ConsoleShell>
  );
}
