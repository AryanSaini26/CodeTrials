import { AttestationSurface } from "@/components/attestation-surface";

export default function VerifierPage() {
  return (
    <AttestationSurface
      title="Offline verifier result"
      description="Verify eight native v4.8 artifact types without a CodeTrials server, private key, source checkout, or network call."
      facts={["Fixture signatures are labeled test-only.", "Ed25519 uses embedded public material.", "Tampered payloads are rejected."]}
    />
  );
}
