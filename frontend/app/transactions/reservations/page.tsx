import { TransactionSurface } from "@/components/transaction-surface";

export default function ReservationsPage() {
  return <TransactionSurface title="Reservations, leases, and fencing" description="Track exclusive resource claims, bounded lease renewal, expiry, and monotonically increasing fencing tokens." facts={["Stale coordinators cannot commit.", "Conflict and deadlock evidence is source-free."]} />;
}
