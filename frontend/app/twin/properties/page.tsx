import { TransactionSurface } from "@/components/transaction-surface";
export default function Page() { return <TransactionSurface title="Reviewed properties" description="Inspect safety, temporal, authorization, transaction, and information-flow properties." facts={["Properties carry explicit assumptions.", "Automatic property weakening is prohibited."]} />; }
