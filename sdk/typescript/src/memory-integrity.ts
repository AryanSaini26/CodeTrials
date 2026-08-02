export const MEMORY_INTEGRITY_API_AREAS = [
  "objects", "origins", "provenance", "authority", "temporal-validity",
  "causal-state", "writes", "retrieval", "context-packs", "transactions",
  "sharing", "monitoring", "repair", "forgetting", "influence", "backends",
  "benchmarks", "readiness",
] as const;

export type MemoryIntegrityArea = (typeof MEMORY_INTEGRITY_API_AREAS)[number];

export interface MemoryGoldenVector {
  artifact_type: "codetrials-memory-golden-vector";
  schema_version: "5.1";
  vector_id: string;
  context_pack_hash: string;
  memory_policy_hash: string;
  included_memory_hashes: string[];
  decision: string;
  canonical_hash: string;
}

/** HTTP client matching the source-free Python v5.1 Memory Integrity API. */
export class MemoryIntegrityClient {
  constructor(
    private readonly baseUrl = "http://127.0.0.1:8765",
    private readonly token?: string,
  ) {}

  areas(): readonly MemoryIntegrityArea[] { return MEMORY_INTEGRITY_API_AREAS; }
  readiness(): Promise<Record<string, unknown>> { return this.get("/api/memory/v1/readiness"); }
  area(name: MemoryIntegrityArea): Promise<Record<string, unknown>> {
    return this.get(`/api/memory/v1/${name}`);
  }
  verify(name: MemoryIntegrityArea, payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.request(`/api/memory/v1/${name}`, { method: "POST", body: JSON.stringify(payload) });
  }
  pilotAppliance(): Promise<Record<string, unknown>> { return this.get("/api/memory/v1/pilot-appliance"); }
  commercialOffer(): Promise<Record<string, unknown>> { return this.get("/api/memory/v1/commercial-offer"); }

  private get(path: string): Promise<Record<string, unknown>> { return this.request(path, { method: "GET" }); }
  private async request(path: string, init: RequestInit): Promise<Record<string, unknown>> {
    const headers = new Headers(init.headers);
    headers.set("Accept", "application/json");
    if (init.body !== undefined) headers.set("Content-Type", "application/json");
    if (this.token !== undefined) headers.set("Authorization", `Bearer ${this.token}`);
    const response = await fetch(`${this.baseUrl}${path}`, { ...init, headers });
    if (!response.ok) throw new Error(`CodeTrials Memory Integrity API returned ${response.status}`);
    return (await response.json()) as Record<string, unknown>;
  }
}
