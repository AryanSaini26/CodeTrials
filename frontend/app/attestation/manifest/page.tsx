import { AttestationSurface } from "@/components/attestation-surface";

export default function ManifestPage() {
  return (
    <AttestationSurface
      title="Runtime Reference Manifest"
      description="Bind the agent image, executable dependencies, model, tools, configuration, policy, Passport, Agent Card, authority, platform, TCB, and validity window."
      facts={["Secret-valued configuration keys are excluded.", "Manifest drift is deterministic.", "The manifest is signed before appraisal."]}
    />
  );
}
