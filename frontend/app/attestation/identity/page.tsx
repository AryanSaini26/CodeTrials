import { AttestationSurface } from "@/components/attestation-surface";

export default function IdentityPage() {
  return (
    <AttestationSurface
      title="Attested workload identity"
      description="Bind an ephemeral workload public key to the verified runtime, deployment, Passport, Agent Card, delegated authority, audience, and validity."
      facts={["Private workload key bytes never serialize.", "Cross-binding key reuse is prohibited.", "Rotation and revocation are explicit."]}
    />
  );
}
