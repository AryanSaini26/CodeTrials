import { LiveShell } from "@/components/live/live-shell";
import {
  CiBridgePanel,
  GitHubAppSetupPanel,
  LivePilotReadinessCard,
  WebhookStatusPanel,
} from "@/components/live/panels";

export const metadata = {
  title: "Live readiness — CodeTrials",
  description: "Source-free readiness checks for CodeTrials live GitHub and CI pilots.",
};

export default function LiveReadinessPage() {
  return (
    <LiveShell
      active="/live/readiness"
      title="Live pilot readiness"
      description="Blocking and advisory checks for the local bridge, GitHub setup, CI template, and previews."
    >
      <div className="grid gap-4 lg:grid-cols-2">
        <LivePilotReadinessCard />
        <GitHubAppSetupPanel />
        <WebhookStatusPanel />
        <CiBridgePanel />
      </div>
    </LiveShell>
  );
}
