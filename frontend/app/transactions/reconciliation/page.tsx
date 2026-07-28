import { TransactionSurface } from "@/components/transaction-surface";

export default function ReconciliationPage() {
  return <TransactionSurface title="Unknown-outcome reconciliation" description="Probe participants, classify what actually happened, and authorize only a proven-safe repair action." facts={["Possible effects block automatic retry.", "Operator resolutions are evidence-bound."]} />;
}
