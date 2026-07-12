import { ConsoleShell } from "@/components/console/console-shell";
import { TrustScoreCard } from "@/components/trust-score-card";
import { consoleState } from "@/lib/data/demo";

export const metadata = { title: "Trust — CodeTrials console" };

export default function TrustPage() {
  return (
    <ConsoleShell
      active="/console/trust"
      title="Trust Center"
      description="Governance posture summarized from Trust Center evidence. Readiness/mapping only — not a certification."
      showRail={false}
    >
      <TrustScoreCard trust={consoleState.trust} />
    </ConsoleShell>
  );
}
