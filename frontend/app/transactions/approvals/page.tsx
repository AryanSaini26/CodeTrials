import { TransactionSurface } from "@/components/transaction-surface";

export default function ApprovalsPage() {
  return <TransactionSurface title="Irreversible approval boundaries" description="Review the approver, scope, plan hash, step set, expiry, conditions, and signature before crossing an irreversible boundary." facts={["Approvals cannot be reused after a plan change.", "Irreversible effects are never automatically compensated."]} />;
}
