import type { TransactionGoldenVector } from "./transactions-golden.js";
export declare const TRANSACTION_API_AREAS: readonly ["intents", "plans", "participants", "preconditions", "reservations", "approvals", "transactions", "steps", "compensation", "reconciliation", "receipts", "chaos", "conformance", "readiness"];
export type TransactionArea = (typeof TRANSACTION_API_AREAS)[number];
export declare class TransactionsClient {
    private readonly baseUrl;
    private readonly token?;
    constructor(baseUrl?: string, token?: string | undefined);
    areas(): readonly TransactionArea[];
    readiness(): Promise<Record<string, unknown>>;
    area(name: TransactionArea): Promise<Record<string, unknown>>;
    verify(payload: Record<string, unknown>): Promise<Record<string, unknown>>;
    private get;
    private request;
}
export type { TransactionGoldenVector };
