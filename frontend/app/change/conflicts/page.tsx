import { ChangeShell } from "@/components/change/change-shell";
import { CoactiveChangeRiskPanel } from "@/components/change/panels";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata = {
  title: "Co-active Change Risk — CodeTrials Change Assurance",
  description: "Source-free overlap and conflict risk for concurrent AI-agent-authored changes.",
};

export default function ChangeConflictsPage() {
  return (
    <ChangeShell
      active="/change/conflicts"
      title="Co-active change risk"
      description="Detect whether overlapping AI-agent-authored changes should change the assurance decision."
    >
      <div className="grid gap-4 lg:grid-cols-[.9fr_1.1fr]">
        <CoactiveChangeRiskPanel />
        <Card>
          <CardHeader>
            <CardTitle>Conflict model</CardTitle>
          </CardHeader>
          <CardBody>
            <p>
              The demo tracks same-agent overlap, cross-agent overlap, dependency conflict, CI
              conflict, review collision, merge-order risk, and uncertainty as buckets only.
            </p>
            <p className="mt-3">
              It never displays raw diffs, file paths, branch names, repository names, or source
              code.
            </p>
          </CardBody>
        </Card>
      </div>
    </ChangeShell>
  );
}
