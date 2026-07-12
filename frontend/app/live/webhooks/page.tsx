import { LiveShell } from "@/components/live/live-shell";
import { LiveAssuranceRunGraph, WebhookStatusPanel } from "@/components/live/panels";

export const metadata = {
  title: "Live webhooks — CodeTrials",
  description: "Webhook verification and source-free normalization for live pilot events.",
};

export default function LiveWebhooksPage() {
  return (
    <LiveShell
      active="/live/webhooks"
      title="Webhook verification"
      description="Verify deliveries, deduplicate events, and normalize GitHub payloads into safe buckets."
      showRail={false}
    >
      <div className="grid gap-4 lg:grid-cols-[0.9fr_1.1fr]">
        <WebhookStatusPanel />
        <LiveAssuranceRunGraph />
      </div>
    </LiveShell>
  );
}
