import { ChangeShell } from "@/components/change/change-shell";
import {
  AssuranceProofPanel,
  ChangeArtifactHashList,
  ChangeLimitationsCard,
} from "@/components/change/panels";

export const metadata = {
  title: "Proof — CodeTrials Change Assurance",
  description: "Signed source-free proof, artifact hashes, and limitations.",
};

export default function ChangeProofPage() {
  return (
    <ChangeShell
      active="/change/proof"
      title="Change assurance proof"
      description="Verify the source-free evidence chain without exposing source, diffs, prompts, logs, or private identifiers."
    >
      <div className="grid gap-4 lg:grid-cols-2">
        <AssuranceProofPanel />
        <ChangeArtifactHashList />
        <ChangeLimitationsCard />
      </div>
    </ChangeShell>
  );
}
