import { TransactionSurface } from "@/components/transaction-surface";

export default function ReceiptsPage() {
  return <TransactionSurface title="Transaction outcome receipts" description="Verify signed step, prepare, commit, compensation, reconciliation, and final outcome evidence offline." facts={["Bundles detect substitution and truncation.", "Receipts contain hashes, categories, states, limitations, and signatures—not source."]} />;
}
