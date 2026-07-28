export interface TransactionGoldenVector {
    canonical_hash: string;
    payload: {
        schema_version: "4.9";
        transaction_id: string;
        plan_hash: string;
        step_id: string;
        outcome: string;
    };
}
export declare function hasTransactionGoldenShape(value: unknown): value is TransactionGoldenVector;
