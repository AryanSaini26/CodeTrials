import { ChangeEvidenceGraph } from "@/components/change/change-evidence-graph";
import { ChangeShell } from "@/components/change/change-shell";
import {
  AgentContextPanel,
  AssuranceProofPanel,
  ScannerEvidencePanel,
} from "@/components/change/panels";

export const metadata = {
  title: "Evidence Graph — CodeTrials Change Assurance",
  description:
    "Agent → Change → Tool/MCP → Scanner Evidence → ADR → Trust → Policy Decision → Proof.",
};

export default function ChangeEvidencePage() {
  return (
    <ChangeShell
      active="/change/evidence"
      title="Agentic Change Evidence Graph"
      description="A graph-first view of source-free change assurance evidence."
      showRail={false}
    >
      <ChangeEvidenceGraph />
      <div className="mt-5 grid gap-4 lg:grid-cols-3">
        <AgentContextPanel />
        <ScannerEvidencePanel />
        <AssuranceProofPanel />
      </div>
    </ChangeShell>
  );
}
