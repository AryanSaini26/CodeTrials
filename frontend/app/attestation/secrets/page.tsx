import { AttestationSurface } from "@/components/attestation-surface";

export default function SecretsPage() {
  return (
    <AttestationSurface
      title="Attestation-gated secret release"
      description="Preview allow or deny decisions for short-lived secret leases while keeping secret values out of receipts, logs, reports, and public APIs."
      facts={["Release is dry-run by default.", "Drift revokes future release.", "Receipts contain only a secret reference hash."]}
    />
  );
}
