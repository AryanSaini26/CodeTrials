import { ChangeShell } from "@/components/change/change-shell";
import { ChangePrCommentPreview } from "@/components/change/hero";
import {
  AssuranceProofPanel,
  ChangeCheckPreview,
  PolicyDecisionCard,
} from "@/components/change/panels";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata = {
  title: "Policy Decision — CodeTrials Change Assurance",
  description: "Source-free policy decision, recommendation, PR comment, check result, and proof.",
};

export default function ChangePolicyPage() {
  return (
    <ChangeShell
      active="/change/policy"
      title="Policy decision"
      description="Why this AI-agent-authored change requires review, with evidence and proof."
    >
      <div className="grid gap-4 lg:grid-cols-2">
        <PolicyDecisionCard />
        <AssuranceProofPanel />
        <ChangeCheckPreview />
        <Card>
          <CardHeader>
            <CardTitle>PR comment preview</CardTitle>
          </CardHeader>
          <CardBody>
            <ChangePrCommentPreview />
          </CardBody>
        </Card>
      </div>
    </ChangeShell>
  );
}
