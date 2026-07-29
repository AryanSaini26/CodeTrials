import { TransactionSurface } from "@/components/transaction-surface";
export default function Page() { return <TransactionSurface title="Formal backend results" description="Compare native, TLC, Apalache, Alloy, Z3, and experimental Maude results." facts={["Backend disagreement requires review.", "Unavailable tools remain explicit."]} />; }
