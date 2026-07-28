import { TransactionSurface } from "@/components/transaction-surface";

export default function BackendsPage() {
  return <TransactionSurface title="Durable backend compatibility" description="Compare native local execution with Temporal, Restate, DBOS, and Serverless Workflow mappings." facts={["Backends own scheduling and recovery.", "CodeTrials owns transaction semantics and evidence."]} />;
}
