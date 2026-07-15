import { PostureSnapshotCard, TriagePriorityBoard } from "@/components/control-tower/panels";
import { RiskDriftTimeline } from "@/components/control-tower/risk-drift-timeline";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Risk Drift — CodeTrials",
  description:
    "What changed in AI-agent risk posture since the last snapshot: source-free drift categories and severity buckets, compared by hash.",
};

export default function ControlTowerDriftPage() {
  return (
    <>
      <SiteHeader active="/control-tower" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Risk drift</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Comparing the current snapshot to the previous one surfaces what got worse — new high-risk
          agents, untrusted tools, unblocked paths, proof failures — as drift categories and
          severity buckets. Compared by hash, never by raw content.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8">
          <RiskDriftTimeline />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <PostureSnapshotCard />
          <TriagePriorityBoard />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
