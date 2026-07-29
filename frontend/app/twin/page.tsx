import { TransactionSurface } from "@/components/transaction-surface";

export const metadata = { title: "Operational Twin — CodeTrials" };

export default function TwinPage() {
  return (
    <TransactionSurface
      title="Verify agent workflows before consequential execution."
      description="Inspect the bounded model, reviewed properties, state-space results, counterexamples, signed envelope, and runtime conformance without exposing source or production payloads."
      facts={[
        "All verification assumptions and bounds remain visible.",
        "Simulation is never presented as proof.",
        "Material binding changes invalidate the Operational Envelope.",
        "Runtime observations calibrate models but cannot weaken properties.",
      ]}
    />
  );
}
