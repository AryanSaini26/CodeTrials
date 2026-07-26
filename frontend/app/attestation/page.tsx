import { AttestationSurface } from "@/components/attestation-surface";

export const metadata = { title: "Runtime Attestation — CodeTrials" };

export default function AttestationPage() {
  return (
    <AttestationSurface
      title="Verify the runtime before granting agent access."
      description="Follow tested artifacts from provenance through a signed runtime manifest, offline evidence appraisal, workload identity, protected action, execution receipt, and continuous drift enforcement."
      facts={[
        "Fixture and software-emulated flows never claim hardware backing.",
        "Every protected decision fails closed on missing, stale, substituted, or revoked bindings.",
        "Public views contain hashes, categories, status, and reason codes—not secret values.",
        "A paid real-runtime pilot remains human commercial evidence, not a technical test result.",
      ]}
    />
  );
}
