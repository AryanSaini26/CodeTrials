import { LiveShell } from "@/components/live/live-shell";
import { GitHubAppSetupPanel, LivePilotReadinessCard } from "@/components/live/panels";

export const metadata = {
  title: "Live GitHub App setup — CodeTrials",
  description: "Least-privilege GitHub App setup for CodeTrials live pilots.",
};

export default function LiveGitHubPage() {
  return (
    <LiveShell
      active="/live/github"
      title="GitHub App setup"
      description="Review the least-privilege observe-only pilot profile and source-free config boundary."
    >
      <div className="grid gap-4 lg:grid-cols-2">
        <GitHubAppSetupPanel />
        <LivePilotReadinessCard />
      </div>
    </LiveShell>
  );
}
