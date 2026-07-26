import { AttestationSurface } from "@/components/attestation-surface";

export default function ReceiptsPage() {
  return (
    <AttestationSurface
      title="Attested Execution Receipt"
      description="Bind a protected tool call, model inference, or delegation to the workload identity, exact runtime, attestation result, Passport, permit, inputs, outputs, and policy."
      facts={["Receipts are signed and chainable.", "Permit replay is rejected.", "Independent offline verification is supported."]}
    />
  );
}
