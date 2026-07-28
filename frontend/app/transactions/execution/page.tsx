import { TransactionSurface } from "@/components/transaction-surface";

export default function ExecutionPage() {
  return <TransactionSurface title="Durable execution" description="Follow prepare, commit, abort, journal, idempotency, inbox, outbox, and backend recovery decisions." facts={["Replay never reruns an LLM.", "Partial and uncertain commits never become silent success."]} />;
}
