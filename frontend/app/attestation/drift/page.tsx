import { AttestationSurface } from "@/components/attestation-surface";

export default function DriftPage() {
  return (
    <AttestationSurface
      title="Continuous runtime drift"
      description="Compare signed runtime snapshots and classify expected rotation, approved updates, review, blocking changes, suspected compromise, or unavailable evidence."
      facts={["Blocking drift suspends identity.", "Future permits and secret release are revoked.", "Approved recovery requires fresh evidence."]}
    />
  );
}
