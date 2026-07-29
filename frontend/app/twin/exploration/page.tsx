import { TransactionSurface } from "@/components/transaction-surface";
export default function Page() { return <TransactionSurface title="State-space exploration" description="Inspect visited states, transitions, coverage, bounds, deadlocks, and starvation candidates." facts={["Finite exhaustion is distinct from bounded checking.", "BFS produces shortest-step native counterexamples."]} />; }
