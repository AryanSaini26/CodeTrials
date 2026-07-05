// CodeTrials Enterprise Agent Security Gateway SDK (TypeScript).
//
// Drive the enterprise flow against a local/self-hosted CodeTrials Enterprise API: init, status,
// integrations, build/fetch inventory, evaluate policy and events, fetch the audit log, verify a
// proof, and read deployment health.
//
//   import { EnterpriseClient } from "@codetrials/enterprise";
//
//   const client = new EnterpriseClient({ baseUrl: "http://localhost:8080" });
//   await client.initEnterprise();
//   const inventory = await client.buildEnterpriseInventory();
//   const result = await client.evaluateEnterpriseEvents({
//     mcp_inventory: { tools: [] }, profile: "github-mcp-ci",
//   });
//
// Responses carry only categories, buckets, labels, decisions, reason codes, hashes, and
// signatures. All operations are local/fixture-based; no real credentials, no real network access.

export interface EnterpriseOptions {
  baseUrl: string;
  token?: string;
}

export class EnterpriseClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: EnterpriseOptions) {
    this.baseUrl = options.baseUrl.replace(/\/$/, "");
    this.token = options.token;
  }

  private headers(): Record<string, string> {
    const headers: Record<string, string> = { "Content-Type": "application/json" };
    if (this.token) {
      headers["Authorization"] = `Bearer ${this.token}`;
    }
    return headers;
  }

  private async get<T>(path: string): Promise<T> {
    const response = await fetch(`${this.baseUrl}${path}`, { headers: this.headers() });
    if (!response.ok) {
      throw new Error(`enterprise API error ${response.status}`);
    }
    return (await response.json()) as T;
  }

  private async post<T>(path: string, payload?: Record<string, unknown>): Promise<T> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(payload ?? {}),
    });
    if (!response.ok) {
      throw new Error(`enterprise API error ${response.status}`);
    }
    return (await response.json()) as T;
  }

  initEnterprise(): Promise<Record<string, unknown>> {
    return this.post("/api/enterprise/v1/init");
  }

  getEnterpriseStatus(): Promise<Record<string, unknown>> {
    return this.get("/api/enterprise/v1/status");
  }

  buildEnterpriseInventory(): Promise<Record<string, unknown>> {
    return this.post("/api/enterprise/v1/inventory/build");
  }

  getEnterpriseInventory(): Promise<Record<string, unknown>> {
    return this.get("/api/enterprise/v1/inventory");
  }

  evaluateEnterpriseEvents(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/enterprise/v1/evaluate-events", payload);
  }

  buildEnterpriseAuditLog(): Promise<Record<string, unknown>> {
    return this.get("/api/enterprise/v1/audit-log");
  }

  getEnterpriseReport(): Promise<Record<string, unknown>> {
    return this.get("/api/enterprise/v1/inventory");
  }

  verifyEnterpriseProof(proof: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/enterprise/v1/proof/verify", proof);
  }

  getEnterpriseHealth(): Promise<Record<string, unknown>> {
    return this.get("/api/enterprise/v1/health");
  }
}
