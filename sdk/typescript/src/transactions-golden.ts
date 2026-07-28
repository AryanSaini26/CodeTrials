// Source-free v4.9 cross-language golden vector contract.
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

export function hasTransactionGoldenShape(value: unknown): value is TransactionGoldenVector {
  if (typeof value !== "object" || value === null) return false;
  const candidate = value as Record<string, unknown>;
  return typeof candidate.canonical_hash === "string" && typeof candidate.payload === "object";
}
