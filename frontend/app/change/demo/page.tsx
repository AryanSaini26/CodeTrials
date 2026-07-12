import { ChangeShell } from "@/components/change/change-shell";
import { ChangePrCommentPreview } from "@/components/change/hero";
import {
  ChangeCheckPreview,
  ChangeDemoTimeline,
  ChangeLimitationsCard,
  ChangeSourceFreeBanner,
} from "@/components/change/panels";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";

export const metadata = {
  title: "Demo — CodeTrials Change Assurance",
  description: "A source-free local_demo walkthrough for Agentic Change Assurance.",
};

export default function ChangeDemoPage() {
  return (
    <ChangeShell
      active="/change/demo"
      title="Local demo walkthrough"
      description="A deterministic, source-free Agentic Change Assurance demo pack preview."
    >
      <div className="mb-5">
        <ChangeSourceFreeBanner />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <ChangeDemoTimeline />
        <ChangeCheckPreview />
        <Card>
          <CardHeader>
            <CardTitle>PR comment preview</CardTitle>
          </CardHeader>
          <CardBody>
            <ChangePrCommentPreview />
          </CardBody>
        </Card>
        <ChangeLimitationsCard />
      </div>
    </ChangeShell>
  );
}
