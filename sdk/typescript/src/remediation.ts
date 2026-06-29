// CodeTrials Verified Remediation SDK (TypeScript) — drive the remediation loop.
//
//   import { RemediationClient } from "@codetrials/runtime";
//
//   const client = new RemediationClient({ baseUrl: "http://localhost:8930" });
//   await client.importFindings("sarif", "codeql.sarif");
//   const findings = await client.listFindings();
//   const proof = await client.getRemediationProof(findings[0].finding_id as string);
//   if (client.verifyRemediationProof(proof)) { /* trusted */ }

export interface RemediationOptions {
  baseUrl: string;
  token?: string;
}

export class RemediationClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: RemediationOptions) {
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

  private async post<T>(path: string, body: Record<string, unknown>): Promise<T> {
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

  async importFindings(format: string, path: string): Promise<Record<string, unknown>> {
    return this.post("/api/remediation/v1/import", { format, path });
  }

  async listFindings(): Promise<Array<Record<string, unknown>>> {
    return this.get("/api/remediation/v1/findings");
  }

  async showFinding(findingId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/remediation/v1/findings/${findingId}`);
  }

  async verifyFinding(findingId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/remediation/v1/findings/${findingId}/verify`, {});
  }

  async createRemediationPlan(findingId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/remediation/v1/findings/${findingId}/plan`, {});
  }

  async runRemediationAttempt(
    findingId: string,
    scenario = "safe",
  ): Promise<Record<string, unknown>> {
    return this.post(`/api/remediation/v1/findings/${findingId}/attempt`, { scenario });
  }

  async verifyPatch(findingId: string): Promise<Record<string, unknown>> {
    return this.post(`/api/remediation/v1/findings/${findingId}/verify-patch`, {});
  }

  async getRemediationProof(findingId: string): Promise<Record<string, unknown>> {
    return this.get(`/api/remediation/v1/findings/${findingId}/proof`);
  }

  verifyRemediationProof(proof: Record<string, unknown>): boolean {
    return proof["verified"] === true;
  }

  async getRemediationMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/remediation/v1/metrics");
  }
}
