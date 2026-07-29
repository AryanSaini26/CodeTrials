import { TransactionSurface } from "@/components/transaction-surface";
export default function Page() { return <TransactionSurface title="Execution gate" description="Inspect the fail-closed decision, missing approvals, active guards, and reason codes." facts={["The gate does not execute plans.", "Stale or inconclusive evidence cannot silently allow."]} />; }
