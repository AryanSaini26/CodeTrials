import { TransactionSurface } from "@/components/transaction-surface";

export default function CompensationPage() {
  return <TransactionSurface title="Saga compensation" description="Inspect dependency-aware compensating operations, retries, residual state, and signed receipts." facts={["Successful compensation results are reused.", "Residual or irreversible state becomes a manual recovery package."]} />;
}
