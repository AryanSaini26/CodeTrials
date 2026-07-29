import { TransactionSurface } from "@/components/transaction-surface";
export default function Page() { return <TransactionSurface title="Calibration" description="Inspect observed transition, latency, and failure distributions." facts={["Observed rates are not future probabilities.", "Model updates require explicit approval."]} />; }
