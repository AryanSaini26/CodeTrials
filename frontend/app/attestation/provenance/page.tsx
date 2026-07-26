import { AttestationSurface } from "@/components/attestation-surface";

export default function ProvenancePage() {
  return (
    <AttestationSurface
      title="Build-to-runtime provenance"
      description="Appraise SLSA v1, in-toto 1.2, OCI, and linked SBOM projections before a runtime is eligible for identity or access."
      facts={["Artifact digest is content-addressed.", "Builder and predicate policy fail closed.", "Results are signed and source-free."]}
    />
  );
}
