import { LiveShell } from "@/components/live/live-shell";
import { CheckPreviewCard, CiBridgePanel, PrCommentPreviewCard } from "@/components/live/panels";

export const metadata = {
  title: "Live CI bridge — CodeTrials",
  description: "Dry-run GitHub Actions bridge for CodeTrials live assurance pilots.",
};

export default function LiveCiPage() {
  return (
    <LiveShell
      active="/live/ci"
      title="CI bridge"
      description="Generate observe-only, comment-only, check-required, or strict-gate workflows."
    >
      <div className="grid gap-4 lg:grid-cols-3">
        <CiBridgePanel />
        <CheckPreviewCard />
        <PrCommentPreviewCard />
      </div>
    </LiveShell>
  );
}
