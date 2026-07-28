import { TransactionSurface } from "@/components/transaction-surface";

export default function ChaosPage() {
  return <TransactionSurface title="Chaos and adversarial results" description="Review deterministic recovery behavior across coordinator, participant, network, journal, approval, and compensation faults." facts={["14 required chaos scenarios.", "11 adversarial transaction scenarios."]} />;
}
