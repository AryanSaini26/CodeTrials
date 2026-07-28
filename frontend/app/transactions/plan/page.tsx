import { TransactionSurface } from "@/components/transaction-surface";

export default function PlanPage() {
  return <TransactionSurface title="Immutable transaction plan" description="Inspect dependencies, retries, branches, compensation, invariants, and final-state expectations before freezing." facts={["Approved plans are hash-bound and signed.", "Plan changes invalidate approvals and permits."]} />;
}
