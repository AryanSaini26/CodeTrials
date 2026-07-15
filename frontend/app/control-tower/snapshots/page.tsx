import { ControlTowerNextActionRail, PostureSnapshotCard } from "@/components/control-tower/panels";
import { RiskDriftTimeline } from "@/components/control-tower/risk-drift-timeline";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import { SourceFreeBanner } from "@/components/source-free-banner";

export const metadata = {
  title: "Posture Snapshots — CodeTrials",
  description:
    "Source-free posture snapshots across Exposure, Identity, MCP Trust, Change, Live, Gateway, ADR, and Trust — buckets and hashes only.",
};

export default function ControlTowerSnapshotsPage() {
  return (
    <>
      <SiteHeader active="/control-tower" />
      <main className="mx-auto max-w-content px-5 py-10">
        <h1 className="text-3xl font-bold">Posture snapshots</h1>
        <p className="mt-2 max-w-2xl text-[15px] text-ink-secondary">
          Each snapshot composes the source-free evidence of every CodeTrials system into one
          posture record — categories, buckets, and hashes only, tracked over time.
        </p>
        <div className="mt-6">
          <SourceFreeBanner />
        </div>
        <section className="mt-8">
          <RiskDriftTimeline />
        </section>
        <section className="mt-4 grid gap-4 lg:grid-cols-2">
          <PostureSnapshotCard />
          <ControlTowerNextActionRail />
        </section>
      </main>
      <SiteFooter />
    </>
  );
}
