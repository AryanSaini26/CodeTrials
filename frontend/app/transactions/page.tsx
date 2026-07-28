import { TransactionSurface } from "@/components/transaction-surface";

export const metadata = { title: "Verifiable Agent Transactions — CodeTrials" };

export default function TransactionsPage() {
  return (
    <TransactionSurface
      title="Make multi-system agent workflows recoverable and provable."
      description="Inspect the authorized intent, immutable plan, participant guarantees, durable decisions, compensation, reconciliation, and signed outcome evidence."
      facts={[
        "Guarantees are reported per effect and participant contract.",
        "Unknown outcomes must be reconciled before retry.",
        "Irreversible boundaries require plan-bound human approval.",
        "Signed receipt chains are independently verifiable offline.",
      ]}
    />
  );
}
