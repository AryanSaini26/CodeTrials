// CodeTrials Continuous Agent Red Team SDK (TypeScript).
//
// Drive the red-team validation flow against a local/self-hosted CodeTrials Red Team API: build the
// attack surface, list the catalog, generate a suite, run it, evaluate and score it, get the
// remediation plan, and fetch/verify the proof.
//
//   import { RedteamClient } from "@codetrials/redteam";
//
//   const client = new RedteamClient({ baseUrl: "http://localhost:8080" });
//   const suite = await client.generateRedteamSuite("github-mcp-ci");
//   const run = await client.runRedteamSuite(suite);
//   const evaluation = await client.evaluateRedteamRun();
//
// Responses carry only categories, buckets, decisions, reason codes, hashes, and signatures. All
// operations are local/fixture-based; there are no real attacks and no real network access.

export interface RedteamOptions {
  baseUrl: string;
  token?: string;
}

export class RedteamClient {
  private baseUrl: string;
  private token?: string;

  constructor(options: RedteamOptions) {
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
      throw new Error(`redteam API error ${response.status}`);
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
      throw new Error(`redteam API error ${response.status}`);
    }
    return (await response.json()) as T;
  }

  buildRedteamSurface(inventory: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/redteam/v1/surface/build", { inventory });
  }

  listRedteamCatalog(): Promise<Record<string, unknown>> {
    return this.get("/api/redteam/v1/catalog");
  }

  generateRedteamSuite(profile = "github-mcp-ci"): Promise<Record<string, unknown>> {
    return this.post("/api/redteam/v1/suites", { profile });
  }

  runRedteamSuite(suite: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/redteam/v1/runs", { suite });
  }

  evaluateRedteamRun(): Promise<Record<string, unknown>> {
    return this.post("/api/redteam/v1/evaluate");
  }

  scoreRedteamRun(runId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/redteam/v1/scores/${runId}`);
  }

  getRedteamRemediationPlan(runId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/redteam/v1/remediations/${runId}`);
  }

  getRedteamProof(proofId = "latest"): Promise<Record<string, unknown>> {
    return this.get(`/api/redteam/v1/proofs/${proofId}`);
  }

  verifyRedteamProof(proof: Record<string, unknown>): Promise<Record<string, unknown>> {
    return this.post("/api/redteam/v1/proofs/latest/verify", proof);
  }

  getRedteamMetrics(): Promise<Record<string, unknown>> {
    return this.get("/api/redteam/v1/metrics");
  }
}
