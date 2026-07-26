import { AttestationSurface } from "@/components/attestation-surface";

export default function ReferencesPage() {
  return (
    <AttestationSurface
      title="Reference values and endorsements"
      description="Review explicit local trust registries, lifecycle state, conflicts, endorsements, and the signed Reference Appraisal Bundle."
      facts={["Trust never expands automatically.", "Revoked and expired references fail closed.", "CoRIM remains an experimental projection."]}
    />
  );
}
