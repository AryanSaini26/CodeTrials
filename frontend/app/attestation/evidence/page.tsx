import { AttestationSurface } from "@/components/attestation-surface";

export default function EvidencePage() {
  return (
    <AttestationSurface
      title="Normalized runtime evidence"
      description="Inspect provider-neutral claims, nonce and workload-key bindings, measurements, certificate status, freshness, debug state, TCB state, and limitations."
      facts={["Raw evidence is normalized offline.", "Hardware-backed is an explicit claim.", "Missing provider claims remain visible limitations."]}
    />
  );
}
