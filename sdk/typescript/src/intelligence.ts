// CodeTrials Intelligence SDK (TypeScript) — minimal advisory/pack client.
//
// Consume the CodeTrials Intelligence Network: list signed advisories and packs,
// download a pack, fetch drift, and submit a privacy-safe aggregate contribution.
//
//   import { IntelligenceClient } from "@codetrials/intelligence";
//
//   const client = new IntelligenceClient({ baseUrl: "http://localhost:8900" });
//   const advisories = await client.listAdvisories();
//   const pack = await client.getPack("agent-ci-weakening-2026-07");

export interface Advisory {
  id: string;
  title: string;
  severity: string;
  confidence: string;
  signature: string;
  [key: string]: unknown;
}

export interface Pack {
  pack_id: string;
  version: string;
  advisory_ids: string[];
  contents: Record<string, string>;
  signature: string;
  [key: string]: unknown;
}

export interface IntelligenceOptions {
  baseUrl: string;
  token?: string;
}

export class IntelligenceClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: IntelligenceOptions) {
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
      throw new Error(`GET ${path} failed: ${response.status}`);
    }
    return (await response.json()) as T;
  }

  private async post<T>(path: string, body: unknown): Promise<T> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(body),
    });
    if (!response.ok) {
      throw new Error(`POST ${path} failed: ${response.status}`);
    }
    return (await response.json()) as T;
  }

  listAdvisories(): Promise<Advisory[]> {
    return this.get<Advisory[]>("/api/intelligence/v1/advisories");
  }

  getAdvisory(id: string): Promise<Advisory> {
    return this.get<Advisory>(`/api/intelligence/v1/advisories/${id}`);
  }

  listPacks(): Promise<Pack[]> {
    return this.get<Pack[]>("/api/intelligence/v1/packs");
  }

  getPack(packId: string): Promise<Pack> {
    return this.get<Pack>(`/api/intelligence/v1/packs/${packId}`);
  }

  async downloadPack(packId: string): Promise<Record<string, string>> {
    const pack = await this.getPack(packId);
    return pack.contents;
  }

  drift(): Promise<unknown[]> {
    return this.get<unknown[]>("/api/intelligence/v1/drift");
  }

  simulate(packId: string, window = "90d"): Promise<unknown> {
    return this.post("/api/intelligence/v1/simulate", { pack_id: packId, window });
  }

  submitContribution(payload: Record<string, unknown>): Promise<unknown> {
    return this.post("/api/intelligence/v1/contributions", payload);
  }
}
