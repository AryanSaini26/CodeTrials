import { TransactionSurface } from "@/components/transaction-surface";

export default function PreconditionsPage() {
  return <TransactionSurface title="Resource preconditions" description="Verify source-free versions and expected states immediately before each effect." facts={["Concurrent changes block stale execution.", "ETag, generation, SHA, CAS, and state-category checks are explicit."]} />;
}
