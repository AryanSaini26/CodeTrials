import { ConsoleShell } from "@/components/console/console-shell";
import { EvidencePanel } from "@/components/evidence-panel";
import { consoleState } from "@/lib/data/demo";

export const metadata = { title: "Evidence — CodeTrials console" };

export default function EvidencePage() {
  return (
    <ConsoleShell
      active="/console/evidence"
      title="Evidence & proofs"
      description="Signed proofs, event-store integrity, replay, and exports. Hashes and signatures only."
      showRail={false}
    >
      <EvidencePanel evidence={consoleState.evidence} />
    </ConsoleShell>
  );
}
