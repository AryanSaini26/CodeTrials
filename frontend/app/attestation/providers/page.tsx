import { AttestationSurface } from "@/components/attestation-surface";

export default function ProvidersPage() {
  return (
    <AttestationSurface
      title="Provider compatibility"
      description="Review explicit capability status for TPM, AWS Nitro, Google Cloud, Azure, SPIFFE/SPIRE, NVIDIA GPU, Confidential Containers, fixtures, and software emulation."
      facts={["Status distinguishes native, offline, delegated, fixture, experimental, and unsupported.", "Live collection is disabled by default.", "Restricted vendor SDK components are not redistributed."]}
    />
  );
}
