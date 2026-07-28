import type { TransactionGoldenVector } from "./transactions-golden.js";

export const TRANSACTION_API_AREAS = [
  "intents", "plans", "participants", "preconditions", "reservations", "approvals",
  "transactions", "steps", "compensation", "reconciliation", "receipts", "chaos",
  "conformance", "readiness",
] as const;

export type TransactionArea = (typeof TRANSACTION_API_AREAS)[number];

export class TransactionsClient {
  constructor(
    private readonly baseUrl = "http://127.0.0.1:8765",
    private readonly token?: string,
  ) {}

  areas(): readonly TransactionArea[] {
    return TRANSACTION_API_AREAS;
  }

  readiness(): Promise<Record<string, unknown>> {
    return this.get("/api/transactions/v1/readiness");
  }

  area(name: TransactionArea): Promise<Record<string, unknown>> {
    return this.get(`/api/transactions/v1/${name}`);
  }

  verify(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.request("/api/transactions/v1/receipts", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  }

  private get(path: string): Promise<Record<string, unknown>> {
    return this.request(path, { method: "GET" });
  }

  private async request(path: string, init: RequestInit): Promise<Record<string, unknown>> {
    const headers = new Headers(init.headers);
    headers.set("Accept", "application/json");
    if (init.body !== undefined) headers.set("Content-Type", "application/json");
    if (this.token !== undefined) headers.set("Authorization", `Bearer ${this.token}`);
    const response = await fetch(`${this.baseUrl}${path}`, { ...init, headers });
    if (!response.ok) throw new Error(`CodeTrials transaction API returned ${response.status}`);
    return (await response.json()) as Record<string, unknown>;
  }
}

export type { TransactionGoldenVector };
