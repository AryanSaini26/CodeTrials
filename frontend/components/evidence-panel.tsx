import { HashChip, ProofChip } from "@/components/badges";
import { Card, CardBody, CardHeader, CardTitle } from "@/components/ui/card";
import type { EvidenceSummary } from "@/lib/data/types";
import type { ProofStatus } from "@/lib/design/tokens";

export function EvidencePanel({ evidence }: { evidence: EvidenceSummary }) {
  return (
    <div className="grid gap-4">
      <Card>
        <CardHeader>
          <CardTitle>Proof status</CardTitle>
          <span className="text-xs text-ink-muted">verified generically — one code path per area</span>
        </CardHeader>
        <CardBody className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {evidence.proofs.map((p) => (
            <div
              key={p.area}
              className="flex items-center justify-between rounded-lg border border-border bg-panel px-3 py-2"
            >
              <span className="text-sm capitalize text-ink">{p.area}</span>
              <ProofChip status={p.status as ProofStatus} />
            </div>
          ))}
        </CardBody>
      </Card>

      <div className="grid gap-4 sm:grid-cols-3">
        {[
          { label: "Event store", value: evidence.event_store_status },
          { label: "Replay", value: evidence.replay_status },
          { label: "Export", value: evidence.export_status },
        ].map((item) => (
          <Card key={item.label}>
            <div className="text-xs uppercase tracking-wide text-ink-muted">{item.label}</div>
            <div className="mt-1 text-lg font-semibold capitalize text-good">{item.value}</div>
          </Card>
        ))}
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Artifact hashes</CardTitle>
        </CardHeader>
        <CardBody className="flex flex-wrap gap-2">
          {evidence.artifact_hashes.map((h) => (
            <HashChip key={h} value={h} />
          ))}
        </CardBody>
      </Card>
    </div>
  );
}
