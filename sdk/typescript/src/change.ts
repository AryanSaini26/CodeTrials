// CodeTrials Agentic Change Assurance SDK (TypeScript).
//
// Talks to the local/self-hosted `/api/change/v1/*` API. Responses contain source-free summaries:
// states, recommendations, categories, buckets, hashes, proof status, and labels. Artifact bodies
// and private data are omitted.

export interface ChangeOptions {
  baseUrl: string;
  token?: string;
}

export class ChangeClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: ChangeOptions) {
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

  private async get(path: string): Promise<Record<string, unknown>> {
    const response = await fetch(`${this.baseUrl}${path}`, { headers: this.headers() });
    if (!response.ok) {
      throw new Error(`GET ${path} failed: ${response.status}`);
    }
    return (await response.json()) as Record<string, unknown>;
  }

  private async post(
    path: string,
    payload?: Record<string, unknown>,
  ): Promise<Record<string, unknown>> {
    const response = await fetch(`${this.baseUrl}${path}`, {
      method: "POST",
      headers: this.headers(),
      body: JSON.stringify(payload ?? {}),
    });
    if (!response.ok) {
      throw new Error(`POST ${path} failed: ${response.status}`);
    }
    return (await response.json()) as Record<string, unknown>;
  }

  ingestChangeRecord(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/change/v1/record", payload);
  }

  ingestScannerEvidence(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/change/v1/scanner-evidence", payload);
  }

  linkAgenticContext(changeHash = ""): Promise<Record<string, unknown>> {
    return this.post("/api/change/v1/context/link", { change_hash: changeHash });
  }

  analyzeConflicts(payload: Record<string, unknown> = {}): Promise<Record<string, unknown>> {
    return this.post("/api/change/v1/conflicts/analyze", payload);
  }

  evaluatePolicy(): Promise<Record<string, unknown>> {
    return this.post("/api/change/v1/policy/evaluate");
  }

  buildEvidenceBundle(): Promise<Record<string, unknown>> {
    return this.post("/api/change/v1/evidence/build");
  }

  exportProvenance(): Promise<Record<string, unknown>> {
    return this.post("/api/change/v1/provenance/export");
  }

  verifyChangeProof(proof: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/change/v1/proof/verify", proof);
  }

  generateChangeReport(): Promise<Record<string, unknown>> {
    return this.get("/api/change/v1/report");
  }

  getRecommendation(): Promise<Record<string, unknown>> {
    return this.get("/api/change/v1/recommendation");
  }
}
