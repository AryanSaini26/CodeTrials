import { LiveShell } from "@/components/live/live-shell";
import { LiveAssuranceRunGraph, LivePilotReadinessCard } from "@/components/live/panels";

export const metadata = {
  title: "Live runs — CodeTrials",
  description: "Source-free live assurance run timeline for CodeTrials pilots.",
};

export default function LiveRunsPage() {
  return (
    <LiveShell
      active="/live/runs"
      title="Live assurance runs"
      description="Follow the event → assurance → preview → proof lifecycle without source material."
      showRail={false}
    >
      <div className="grid gap-4 lg:grid-cols-[1.1fr_0.9fr]">
        <LiveAssuranceRunGraph />
        <LivePilotReadinessCard />
      </div>
    </LiveShell>
  );
}
