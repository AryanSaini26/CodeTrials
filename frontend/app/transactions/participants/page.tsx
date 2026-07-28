import { TransactionSurface } from "@/components/transaction-surface";

export default function ParticipantsPage() {
  return <TransactionSurface title="Participant capabilities" description="Compare declared operations with observed conformance and the guarantees each participant can actually support." facts={["Declarations remain untrusted until tested.", "Unsupported capabilities fail closed."]} />;
}
