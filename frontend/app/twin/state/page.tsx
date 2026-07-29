import { TransactionSurface } from "@/components/transaction-surface";
export default function Page() { return <TransactionSurface title="State snapshot" description="Inspect typed variables, resource categories, causal metadata, unknowns, and expiry." facts={["Unknown is non-permissive.", "Snapshots bind to observed versions."]} />; }
